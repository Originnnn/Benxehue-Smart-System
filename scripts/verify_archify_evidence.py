#!/usr/bin/env python3
"""Verify Archify evidence receipts committed under docs/architecture/.

This is the CI fallback for runners that do not have the global Archify CLI
installed (the local binary lives under C:\\Users\\vohun\\...). It does NOT
re-render diagrams; it verifies the evidence chain that Archify produced:

  .archify/<candidate>/candidate.json --sha256--> finalize.specification.sha256
  docs/architecture/<name>.html          --sha256--> finalize/delivery/browser-check artifact
  receiptId chain: delivery.receiptId == finalize deliver/check/browser receipts == browser-check
  4 sidecars per diagram: .finalize.json .finalize-summary.json .delivery.json .browser-check.json

The real CLI (node archify.mjs doctor / check / browser-check) is still used when
available; this verifier guarantees Archify never degrades to SKIP on CI.

Usage:
    python scripts/verify_archify_evidence.py
    python scripts/verify_archify_evidence.py --json
    python scripts/verify_archify_evidence.py --root <repo> --min-diagrams 15
Exit 0 only when every diagram passes and at least --min-diagrams were verified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SIDECAR_SUFFIXES = (
    ".finalize.json",
    ".finalize-summary.json",
    ".delivery.json",
    ".browser-check.json",
)
EXPECTED_GATES = ("validate", "deliver", "check", "browser-check")
DEFAULT_MIN_DIAGRAMS = 15


def _canonical_bytes(data: bytes) -> bytes:
    """Chuẩn hoá CRLF → LF cho hash receipt.

    Receipt Archify được tạo trên cây làm việc LF. Runner Windows mặc định
    ``core.autocrlf=true`` có thể checkout JSON/HTML thành CRLF → hash thay đổi
    dù nội dung không đổi. Hash chuẩn hoá theo LF để tái lập trên mọi checkout;
    đây chỉ là khác biệt EOL, không nới lỏng nội dung.
    """
    return data.replace(b"\r\n", b"\n")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(_canonical_bytes(path.read_bytes())).hexdigest()


def canonical_size(path: Path) -> int:
    return len(_canonical_bytes(path.read_bytes()))


def _parent_dir_name(win_or_posix_path: str) -> str:
    parts = [p for p in re.split(r"[\\/]", str(win_or_posix_path)) if p]
    return parts[-2] if len(parts) >= 2 else ""


def _load_json(path: Path, errors: list[str], label: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - report, never crash a diagram
        errors.append(f"{label}: invalid JSON ({exc.__class__.__name__}: {exc})")
        return None


def verify_diagram(arch_dir: Path, root: Path, html: Path):
    """Return (errors, info) for one diagram."""
    name = html.stem
    errors: list[str] = []
    info = {
        "name": name,
        "candidate": "",
        "spec_sha": "",
        "html_sha": "",
        "sidecars": 0,
        "browser_check": False,
    }

    paths = {s: arch_dir / f"{name}{s}" for s in SIDECAR_SUFFIXES}
    missing = [s for s, p in paths.items() if not p.is_file()]
    info["sidecars"] = len(SIDECAR_SUFFIXES) - len(missing)
    if missing:
        errors.append("missing sidecar(s): " + ", ".join(missing))
        return errors, info

    docs = {}
    for suffix, path in paths.items():
        doc = _load_json(path, errors, path.name)
        if doc is not None:
            docs[suffix] = doc
    if len(docs) != len(SIDECAR_SUFFIXES):
        return errors, info

    finalize = docs[".finalize.json"]
    summary = docs[".finalize-summary.json"]
    delivery = docs[".delivery.json"]
    browser = docs[".browser-check.json"]

    # --- finalize root flags + stage gates --------------------------------
    if finalize.get("ok") is not True or finalize.get("status") != "pass":
        errors.append("finalize: ok/status is not pass")
    if finalize.get("command") != "finalize":
        errors.append("finalize: command != finalize")
    stages = finalize.get("stages") or {}
    for stage in EXPECTED_GATES:
        st = stages.get(stage) or {}
        if st.get("status") != "pass":
            errors.append(f"finalize stage {stage}: status != pass")
        if st.get("exitCode") != 0:
            errors.append(f"finalize stage {stage}: exitCode != 0")
    if (finalize.get("browserCheck") or {}).get("ran") is not True:
        errors.append("finalize: browserCheck.ran != true")

    # --- summary gates -----------------------------------------------------
    if summary.get("ok") is not True or summary.get("status") != "pass":
        errors.append("finalize-summary: ok/status is not pass")
    gates = summary.get("gates") or {}
    for stage in EXPECTED_GATES:
        if gates.get(stage) != "pass":
            errors.append(f"finalize-summary: gate {stage} != pass")
    if summary.get("diagnostics"):
        errors.append("finalize-summary: non-empty diagnostics")

    # --- candidate specification hash chain -------------------------------
    spec = finalize.get("specification") or {}
    spec_sha = spec.get("sha256") or ""
    info["spec_sha"] = spec_sha
    cand_dir = _parent_dir_name(spec.get("path", ""))
    info["candidate"] = cand_dir
    candidate = root / ".archify" / cand_dir / "candidate.json"
    if not cand_dir or not candidate.is_file():
        errors.append(f"candidate.json not found for specification path ({cand_dir or '?'})")
    else:
        actual_spec = sha256_file(candidate)
        if actual_spec != spec_sha:
            errors.append("candidate sha256 != finalize.specification.sha256")
        if spec.get("bytes") is not None and spec.get("bytes") != canonical_size(candidate):
            errors.append("candidate bytes != finalize.specification.bytes")
        if (summary.get("specification") or {}).get("sha256") != spec_sha:
            errors.append("finalize-summary.specification.sha256 != finalize")
        if (delivery.get("specification") or {}).get("sha256") != spec_sha:
            errors.append("delivery.specification.sha256 != finalize")

    # --- artifact hash chain: html == all four receipts --------------------
    actual_html = sha256_file(html)
    html_bytes = canonical_size(html)
    info["html_sha"] = actual_html
    for label, doc in (("finalize", finalize), ("finalize-summary", summary), ("delivery", delivery), ("browser-check", browser)):
        art = doc.get("artifact") or {}
        if art.get("sha256") != actual_html:
            errors.append(f"{label}.artifact.sha256 != sha256(html)")
        if art.get("bytes") is not None and art.get("bytes") != html_bytes:
            errors.append(f"{label}.artifact.bytes != html size")

    # --- delivery / receipt id chain ---------------------------------------
    if delivery.get("command") != "deliver" or delivery.get("status") != "current":
        errors.append("delivery: command/status is not deliver/current")
    receipt_id = delivery.get("receiptId") or ""
    if not receipt_id:
        errors.append("delivery: missing receiptId")
    deliver_receipt = ((stages.get("deliver") or {}).get("receipt") or {}).get("receiptId")
    check_receipt = ((stages.get("check") or {}).get("receipt") or {}).get("deliveryReceiptId")
    bc_stage_receipt = ((stages.get("browser-check") or {}).get("receipt") or {}).get("deliveryReceiptId")
    if receipt_id != deliver_receipt:
        errors.append("delivery.receiptId != finalize.stages.deliver.receipt.receiptId")
    if check_receipt and check_receipt != receipt_id:
        errors.append("finalize.stages.check.receipt.deliveryReceiptId != delivery.receiptId")
    if bc_stage_receipt and bc_stage_receipt != receipt_id:
        errors.append("finalize.stages.browser-check.receipt.deliveryReceiptId != delivery.receiptId")
    if browser.get("deliveryReceiptId") != receipt_id:
        errors.append("browser-check.deliveryReceiptId != delivery.receiptId")

    # --- browser-check verdict ---------------------------------------------
    bc_ok = (
        browser.get("ok") is True
        and browser.get("status") == "pass"
        and browser.get("command") == "browser-check"
        and browser.get("evidenceKind") == "automated-browser"
        and browser.get("provenance") == "current"
    )
    info["browser_check"] = bool(bc_ok)
    if not bc_ok:
        errors.append("browser-check: ok/status/command/evidenceKind/provenance not pass")
    if browser.get("diagnostics"):
        errors.append("browser-check: non-empty diagnostics")

    return errors, info


def verify(root: Path, min_diagrams: int = DEFAULT_MIN_DIAGRAMS):
    arch_dir = root / "docs" / "architecture"
    htmls = sorted(arch_dir.glob("*.html")) if arch_dir.is_dir() else []
    rows = []
    total_errors = 0
    for html in htmls:
        errors, info = verify_diagram(arch_dir, root, html)
        rows.append({"info": info, "errors": errors})
        total_errors += len(errors)
    count_ok = len(htmls) >= min_diagrams
    ok = (total_errors == 0) and count_ok
    return {
        "ok": ok,
        "diagrams": len(htmls),
        "passed": sum(1 for r in rows if not r["errors"]),
        "failed": sum(1 for r in rows if r["errors"]),
        "errors": total_errors,
        "min_diagrams": min_diagrams,
        "rows": rows,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="repo root")
    parser.add_argument("--min-diagrams", type=int, default=DEFAULT_MIN_DIAGRAMS)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON only")
    args = parser.parse_args(argv)

    result = verify(Path(args.root).resolve(), args.min_diagrams)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    for row in result["rows"]:
        info = row["info"]
        status = "PASS" if not row["errors"] else "FAIL"
        print(
            f"{status} | {info['name']} | cand={info['candidate']} | "
            f"spec={info['spec_sha'][:8]}.. | html={info['html_sha'][:8]}.. | "
            f"sidecars={info['sidecars']}/4 | bc={info['browser_check']}"
        )
        for err in row["errors"]:
            print(f"  - {err}")
    print()
    print(
        f"TOTAL: {result['passed']} PASS / {result['failed']} FAIL / {result['diagrams']} diagrams "
        f"(min={result['min_diagrams']})"
    )
    if result["diagrams"] < result["min_diagrams"]:
        print(f"FAIL: only {result['diagrams']} diagrams found, expected >= {result['min_diagrams']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
