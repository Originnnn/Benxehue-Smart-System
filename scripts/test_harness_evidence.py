#!/usr/bin/env python3
"""Regression tests for Phase 6 harness evidence (FR-P6-03) and Archify fallback (FR-P6-01).

Covers:
  1. scripts/verify_archify_evidence.py: real 15-diagram evidence passes;
     tampering (html hash, missing sidecar, candidate hash, stale delivery,
     stale browser-check, broken receipt chain, failed gate, diagnostics,
     min-diagrams) is detected.
  2. harness_check.ps1 -SelfTest: PASS-only -> exit 0, SKIPPED/WARN/ERROR/FAIL/
     empty -> exit 1; count parsers for PHP/Laravel, Flutter and Python unittest.
  3. End-to-end exit code: a harness run whose prerequisite is missing reports
     SKIPPED and exits 1 (and writes summary.json with exit_code=1).
  4. GitHub workflow contract: checkout recursive+lfs, harness All + Archify
     fallback, if: always() artifact upload, coverage job with pcov + clover +
     threshold.

Run from repo root:
    python -m unittest scripts.test_harness_evidence -v
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import verify_archify_evidence as vae  # noqa: E402

POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
HARNESS = ROOT / "scripts" / "harness_check.ps1"
VERIFIER = ROOT / "scripts" / "verify_archify_evidence.py"
WORKFLOW = ROOT / ".github" / "workflows" / "governance.yml"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_fixture(root: Path, name: str = "demo-erd", candidate_bytes: bytes = b'{"nodes": []}', html_bytes: bytes = b"<html>demo</html>"):
    """Build the minimal 4-sidecar evidence chain Archify emits (1 diagram)."""
    arch = root / "docs" / "architecture"
    arch.mkdir(parents=True, exist_ok=True)
    cand_dir = root / ".archify" / f"{name}-cand"
    cand_dir.mkdir(parents=True, exist_ok=True)
    (cand_dir / "candidate.json").write_bytes(candidate_bytes)
    html = arch / f"{name}.html"
    html.write_bytes(html_bytes)
    spec_sha = _sha(candidate_bytes)
    html_sha = _sha(html_bytes)
    receipt = "11111111-1111-1111-1111-111111111111"
    finalize = {
        "schemaVersion": 1, "ok": True, "command": "finalize", "status": "pass", "type": "erd",
        "specification": {
            "path": "C:\\Users\\someone\\repo\\.archify\\" + cand_dir.name + "\\candidate.json",
            "sha256": spec_sha, "bytes": len(candidate_bytes),
        },
        "artifact": {"path": "docs/architecture/" + name + ".html", "sha256": html_sha, "bytes": len(html_bytes)},
        "stages": {
            "validate": {"status": "pass", "exitCode": 0, "receipt": {}},
            "deliver": {"status": "pass", "exitCode": 0, "receipt": {"receiptId": receipt}},
            "check": {"status": "pass", "exitCode": 0, "receipt": {"deliveryReceiptId": receipt}},
            "browser-check": {"status": "pass", "exitCode": 0, "receipt": {"deliveryReceiptId": receipt}},
        },
        "browserCheck": {"requested": True, "ran": True},
    }
    summary = {
        "schemaVersion": 1, "ok": True, "command": "finalize", "status": "pass",
        "specification": {"sha256": spec_sha, "bytes": len(candidate_bytes)},
        "artifact": {"sha256": html_sha, "bytes": len(html_bytes)},
        "gates": {g: "pass" for g in ("validate", "deliver", "check", "browser-check")},
        "diagnostics": [],
    }
    delivery = {
        "schemaVersion": 1, "receiptId": receipt, "status": "current", "command": "deliver", "type": "erd",
        "specification": {"sha256": spec_sha, "bytes": len(candidate_bytes)},
        "artifact": {"sha256": html_sha, "bytes": len(html_bytes)},
    }
    browser = {
        "schemaVersion": 1, "ok": True, "command": "browser-check", "evidenceKind": "automated-browser",
        "status": "pass", "provenance": "current", "deliveryReceiptId": receipt,
        "artifact": {"sha256": html_sha, "bytes": len(html_bytes)}, "diagnostics": [],
    }
    for suffix, doc in ((".finalize.json", finalize), (".finalize-summary.json", summary), (".delivery.json", delivery), (".browser-check.json", browser)):
        (arch / f"{name}{suffix}").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return arch, html, cand_dir


def _patch_json(path: Path, mutate) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    mutate(doc)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


class ArchifyVerifierTests(unittest.TestCase):
    def test_valid_fixture_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            make_fixture(root)
            result = vae.verify(root, min_diagrams=1)
            self.assertTrue(result["ok"], result)
            self.assertEqual((result["diagrams"], result["passed"], result["failed"]), (1, 1, 0))

    def test_real_repo_has_15_valid_diagrams(self):
        result = vae.verify(ROOT)
        self.assertTrue(result["ok"], json.dumps([r for r in result["rows"] if r["errors"]], ensure_ascii=False)[:2000])
        self.assertGreaterEqual(result["diagrams"], 15)
        self.assertEqual(result["failed"], 0)
        self.assertEqual(result["passed"], result["diagrams"])

    def test_tampered_html_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _, html, _ = make_fixture(root)
            html.write_bytes(html.read_bytes() + b" ")
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("sha256(html)", " ".join(result["rows"][0]["errors"]))

    def test_missing_sidecar_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            arch, _, _ = make_fixture(root)
            (arch / "demo-erd.browser-check.json").unlink()
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("missing sidecar", " ".join(result["rows"][0]["errors"]))
            self.assertEqual(result["rows"][0]["info"]["sidecars"], 3)

    def test_changed_candidate_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _, _, cand_dir = make_fixture(root)
            (cand_dir / "candidate.json").write_bytes(b'{"nodes": [1]}')
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("candidate sha256", " ".join(result["rows"][0]["errors"]))

    def test_stale_delivery_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            arch, _, _ = make_fixture(root)
            _patch_json(arch / "demo-erd.delivery.json", lambda d: d.update({"status": "stale"}))
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("delivery: command/status", " ".join(result["rows"][0]["errors"]))

    def test_stale_browser_check_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            arch, _, _ = make_fixture(root)
            _patch_json(arch / "demo-erd.browser-check.json", lambda d: d.update({"provenance": "stale"}))
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("browser-check", " ".join(result["rows"][0]["errors"]))

    def test_broken_receipt_chain_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            arch, _, _ = make_fixture(root)
            _patch_json(arch / "demo-erd.browser-check.json", lambda d: d.update({"deliveryReceiptId": "other"}))
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            self.assertIn("deliveryReceiptId", " ".join(result["rows"][0]["errors"]))

    def test_failed_summary_gate_and_diagnostics_fail(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            arch, _, _ = make_fixture(root)
            _patch_json(arch / "demo-erd.finalize-summary.json", lambda d: d["gates"].update({"browser-check": "fail"}))
            _patch_json(arch / "demo-erd.browser-check.json", lambda d: d.update({"diagnostics": ["boom"]}))
            result = vae.verify(root, min_diagrams=1)
            self.assertFalse(result["ok"])
            joined = " ".join(result["rows"][0]["errors"])
            self.assertIn("gate browser-check", joined)
            self.assertIn("diagnostics", joined)

    def test_min_diagrams_and_empty_tree_fail(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            make_fixture(root)
            self.assertFalse(vae.verify(root, min_diagrams=2)["ok"])
        with tempfile.TemporaryDirectory() as td:
            self.assertFalse(vae.verify(Path(td))["ok"])

    def test_cli_real_repo_exit_zero(self):
        proc = subprocess.run(
            [sys.executable, str(VERIFIER)], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
        m = re.search(r"TOTAL: (\d+) PASS / (\d+) FAIL / (\d+) diagrams", proc.stdout)
        self.assertIsNotNone(m, proc.stdout[-1000:])
        self.assertEqual(m.group(2), "0")
        self.assertGreaterEqual(int(m.group(3)), 15)

    def test_cli_tampered_tree_exit_nonzero(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _, html, _ = make_fixture(root)
            html.write_bytes(html.read_bytes() + b"x")
            proc = subprocess.run(
                [sys.executable, str(VERIFIER), "--root", str(root)], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("FAIL", proc.stdout)


@unittest.skipUnless(POWERSHELL, "powershell/pwsh not available")
class HarnessGateTests(unittest.TestCase):
    def test_selftest_passes(self):
        proc = subprocess.run(
            [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HARNESS), "-SelfTest"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(proc.returncode, 0, (proc.stdout + proc.stderr)[-2000:])
        self.assertIn("failures=0", proc.stdout)
        self.assertIn("SKIPPED", proc.stdout)
        self.assertIn("WARN", proc.stdout)
        self.assertIn("ERROR", proc.stdout)

    def test_missing_backend_skips_and_exits_1_with_summary_log(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "scripts").mkdir(parents=True)
            shutil.copy2(HARNESS, root / "scripts" / "harness_check.ps1")
            proc = subprocess.run(
                [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts" / "harness_check.ps1"),
                 "-Service", "Backend", "-LogPath", "logs/harness/e2e"],
                cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(proc.returncode, 1, (proc.stdout + proc.stderr)[-2000:])
            self.assertIn("SKIPPED", proc.stdout)
            self.assertIn("HARNESS FAILED", proc.stdout)
            summary = json.loads((root / "logs" / "harness" / "e2e" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["exit_code"], 1)
            self.assertEqual(summary["results"][0]["status"], "SKIPPED")

    def test_missing_archify_verifier_skips_and_exits_1(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "scripts").mkdir(parents=True)
            shutil.copy2(HARNESS, root / "scripts" / "harness_check.ps1")
            proc = subprocess.run(
                [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts" / "harness_check.ps1"),
                 "-Service", "Archify", "-LogPath", "logs/harness/e2e-archify"],
                cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(proc.returncode, 1, (proc.stdout + proc.stderr)[-2000:])
            self.assertIn("SKIPPED", proc.stdout)


class WorkflowContractTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_checkout_is_recursive_and_lfs(self):
        self.assertGreaterEqual(self.text.count("submodules: recursive"), 2)
        self.assertGreaterEqual(self.text.count("lfs: true"), 2)

    def test_harness_job_runs_all_and_archify_and_uploads_always(self):
        self.assertIn("-Service All", self.text)
        self.assertIn("-Service Archify", self.text)
        self.assertIn("-LogPath logs/harness/all", self.text)
        self.assertIn("actions/upload-artifact@v4", self.text)
        self.assertIn("if: always()", self.text)
        self.assertIn("path: logs/harness/", self.text)
        self.assertIn("retention-days: 14", self.text)
        self.assertNotIn("C:\\Users\\vohun", self.text)

    def test_coverage_job_uses_pcov_clover_and_threshold(self):
        self.assertIn("coverage: pcov", self.text)
        self.assertIn("coverage-clover", self.text)
        self.assertIn("check_coverage_threshold.py", self.text)
        self.assertIn("logs/coverage/coverage-clover.xml", self.text)
        self.assertIn("pcov.enabled=1", self.text)

    def test_yaml_structure_when_pyyaml_available(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        doc = yaml.safe_load(self.text)
        self.assertEqual(set(doc["jobs"].keys()), {"governance", "harness", "coverage"})
        harness_steps = doc["jobs"]["harness"]["steps"]
        runs = " ".join(str(s.get("run", "")) for s in harness_steps)
        self.assertIn("-Service All", runs)
        self.assertIn("-Service Archify", runs)
        uploads = [s for s in harness_steps if "upload-artifact" in str(s.get("uses", ""))]
        self.assertEqual(len(uploads), 1)
        self.assertEqual(uploads[0].get("if"), "always()")
        cov_steps = doc["jobs"]["coverage"]["steps"]
        cov_runs = " ".join(str(s.get("run", "")) for s in cov_steps)
        self.assertIn("--coverage-clover", cov_runs)
        self.assertIn("check_coverage_threshold.py", cov_runs)
        setup_php = [s for s in cov_steps if "setup-php" in str(s.get("uses", ""))]
        self.assertEqual(setup_php[0]["with"]["coverage"], "pcov")


if __name__ == "__main__":
    unittest.main(verbosity=2)
