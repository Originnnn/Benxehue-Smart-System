#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FR-P6-02.5 — Cổng ngưỡng coverage PHP (clover) không được giảm.

Đọc clover XML do `phpunit --coverage-clover=...` sinh (PCOV local hoặc
`coverage: pcov` trên CI), đo line / method / class coverage trong phạm vi
`<source>` của kiosk_rental/phpunit.xml (thư mục app/) rồi so với ngưỡng floor
đã chốt trong docs/reports/COVERAGE_BASELINE.md.

Exit codes:
  0  mọi metric >= ngưỡng floor
  1  có metric dưới ngưỡng (coverage giảm) — CI phải fail
  2  thiếu/hỏng clover, hoặc clover rỗng/không có metric

Ví dụ:
  python scripts/check_coverage_threshold.py
  python scripts/check_coverage_threshold.py --clover logs/checkpoint/p6/coverage-clover.xml
  python scripts/check_coverage_threshold.py --clover coverage-clover.xml --json
  python scripts/check_coverage_threshold.py --min-lines 45.0 --min-methods 50.0 --min-classes 40.0

Ngưỡng mặc định (đơn vị %, khớp docs/reports/COVERAGE_BASELINE.md):
  lines   >= 83.00   (baseline 83.44%)
  methods >= 52.00   (baseline 52.32%)
  classes >= 87.00   (baseline 87.64%)

`--min-*` nhận % (0-100) hoặc phân số (0-1); CI không cần override.
Class 'covered' = class có >=1 statement hoặc >=1 method được cover (PHPUnit
clover không xuất coveredclasses ở cấp project, nên script tự đếm từ <class>).
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLOVER = ROOT / "coverage-clover.xml"

# Ngưỡng floor (%) chốt từ baseline đo ngày 2026-12-22 (xem docs/reports/COVERAGE_BASELINE.md).
# KHÔNG hạ các hằng số này nếu không cập nhật baseline + có review.
DEFAULT_MIN_LINES = 83.0
DEFAULT_MIN_METHODS = 52.0
DEFAULT_MIN_CLASSES = 87.0

EXIT_OK = 0
EXIT_BELOW = 1
EXIT_ERROR = 2


class CoverageError(RuntimeError):
    """Không đọc được clover hoặc clover không có metric."""


def _pct(covered: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round(covered * 100.0 / total, 2)


def _int_attr(attrs, key: str) -> int:
    raw = attrs.get(key)
    if raw is None:
        return 0
    try:
        return int(float(raw))
    except (TypeError, ValueError):
        return 0


def load_clover(path: Path) -> dict:
    if not path.is_file():
        raise CoverageError(f"không tìm thấy clover: {path}")
    try:
        root = ET.parse(str(path)).getroot()
    except (OSError, ET.ParseError) as exc:
        raise CoverageError(f"clover hỏng/không đọc được: {path} ({exc})") from exc
    project = root.find("project")
    if project is None:
        raise CoverageError("clover thiếu <project>")
    metrics = project.find("metrics")
    if metrics is None:
        raise CoverageError("clover thiếu <project><metrics>")

    statements = _int_attr(metrics.attrib, "statements")
    covered_statements = _int_attr(metrics.attrib, "coveredstatements")
    methods = _int_attr(metrics.attrib, "methods")
    covered_methods = _int_attr(metrics.attrib, "coveredmethods")

    class_nodes = project.findall(".//class") or root.findall(".//class")
    covered_classes = 0
    for cls in class_nodes:
        cm = cls.find("metrics")
        if cm is None:
            continue
        if _int_attr(cm.attrib, "coveredmethods") > 0 or _int_attr(cm.attrib, "coveredstatements") > 0:
            covered_classes += 1
    total_classes = len(class_nodes)

    if statements <= 0:
        raise CoverageError(
            "clover có 0 statements — test chưa chạy hoặc <source> không khớp app/; "
            "không dùng file rỗng để pass cổng coverage."
        )

    return {
        "clover": str(path),
        "generated": root.attrib.get("generated", ""),
        "files": len(project.findall(".//file")),
        "lines": {"covered": covered_statements, "total": statements, "percent": _pct(covered_statements, statements)},
        "methods": {"covered": covered_methods, "total": methods, "percent": _pct(covered_methods, methods)},
        "classes": {"covered": covered_classes, "total": total_classes, "percent": _pct(covered_classes, total_classes)},
    }


def _as_percent(value: float) -> float:
    """Nhận % (0-100) hoặc phân số (0-1); trả về %."""
    value = float(value)
    if 0.0 < value <= 1.0:
        return round(value * 100.0, 2)
    return round(value, 2)


def evaluate(metrics: dict, floors: dict) -> dict:
    result = {"ok": True, "metrics": {}}
    for name in ("lines", "methods", "classes"):
        m = metrics[name]
        floor = round(float(floors[name]), 2)
        margin = round(m["percent"] - floor, 2)
        ok = m["percent"] >= floor
        result["metrics"][name] = {**m, "floor": floor, "margin": margin, "ok": ok}
        if not ok:
            result["ok"] = False
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="FR-P6-02.5 — cổng ngưỡng coverage PHP từ clover (exit 1 nếu giảm dưới floor)",
    )
    parser.add_argument("--clover", default=str(DEFAULT_CLOVER), help="đường dẫn clover XML (mặc định: coverage-clover.xml ở repo root)")
    parser.add_argument("--min-lines", type=float, default=DEFAULT_MIN_LINES, help="floor line coverage %% (hoặc phân số 0-1)")
    parser.add_argument("--min-methods", type=float, default=DEFAULT_MIN_METHODS, help="floor method coverage %% (hoặc phân số 0-1)")
    parser.add_argument("--min-classes", type=float, default=DEFAULT_MIN_CLASSES, help="floor class coverage %% (hoặc phân số 0-1)")
    parser.add_argument("--json", action="store_true", help="in JSON (machine-readable) ra stdout")
    args = parser.parse_args(argv)

    floors = {
        "lines": _as_percent(args.min_lines),
        "methods": _as_percent(args.min_methods),
        "classes": _as_percent(args.min_classes),
    }
    clover_path = Path(args.clover)
    if not clover_path.is_absolute():
        clover_path = (ROOT / clover_path).resolve()

    try:
        metrics = load_clover(clover_path)
    except CoverageError as exc:
        payload = {"ok": False, "error": str(exc), "clover": str(clover_path), "thresholds": floors}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=1))
        else:
            print(f"[coverage-threshold] ERROR — {exc}", file=sys.stderr)
            print(f"[coverage-threshold] clover: {clover_path}", file=sys.stderr)
        return EXIT_ERROR

    result = evaluate(metrics, floors)
    payload = {
        "ok": result["ok"],
        "clover": metrics["clover"],
        "generated": metrics["generated"],
        "files": metrics["files"],
        "thresholds": floors,
        "metrics": result["metrics"],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
    else:
        print(f"[coverage-threshold] clover: {metrics['clover']}")
        print(f"[coverage-threshold] files={metrics['files']}  scope=kiosk_rental/app (phpunit.xml <source>)")
        print("[coverage-threshold] metric     measured     floor     margin   result")
        for name in ("lines", "methods", "classes"):
            m = result["metrics"][name]
            print(
                f"[coverage-threshold] {name:<10} {m['percent']:>7.2f}%  {m['floor']:>7.2f}%  {m['margin']:>+7.2f}  "
                f"{'PASS' if m['ok'] else 'FAIL'}  ({m['covered']}/{m['total']})"
            )
        print(
            "[coverage-threshold] PASS — coverage không giảm dưới ngưỡng baseline."
            if result["ok"]
            else "[coverage-threshold] FAIL — coverage giảm dưới ngưỡng baseline (xem docs/reports/COVERAGE_BASELINE.md)."
        )

    return EXIT_OK if result["ok"] else EXIT_BELOW


if __name__ == "__main__":
    sys.exit(main())
