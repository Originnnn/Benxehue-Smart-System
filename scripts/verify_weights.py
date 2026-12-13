#!/usr/bin/env python3
"""CLI xác minh SHA-256 weights AI Service theo ai_service/weights/MANIFEST.json.

Ví dụ:
    python scripts/verify_weights.py
    python scripts/verify_weights.py --allow-mismatch        # dev/không có backup
    python scripts/verify_weights.py --manifest ai_service/weights/MANIFEST.json

Mã thoát: 0 = OK, 2 = lệch/thiếu, 1 = lỗi tham số.
"""

import argparse
import sys
from pathlib import Path

# Console Windows mặc định cp1258 không in được tiếng Việt khi bị redirect → ép UTF-8.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_service.verify_weights import (  # noqa: E402
    DEFAULT_MANIFEST_PATH,
    DEFAULT_WEIGHTS_DIR,
    WeightVerificationError,
    describe_results,
    verify_weights,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Xác minh SHA-256 weights AI Service theo MANIFEST.json")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST_PATH), help="Đường dẫn MANIFEST.json")
    parser.add_argument("--weights-dir", default=str(DEFAULT_WEIGHTS_DIR), help="Thư mục chứa weights")
    parser.add_argument(
        "--allow-mismatch",
        action="store_true",
        help="Chỉ cảnh báo khi SHA lệch/thiếu (CHỈ dùng dev, không dùng production)",
    )
    parser.add_argument("--quiet", action="store_true", help="Chỉ in các dòng lỗi")
    args = parser.parse_args(argv)

    try:
        results = verify_weights(
            weights_dir=Path(args.weights_dir),
            manifest_path=Path(args.manifest),
            allow_mismatch=args.allow_mismatch,
        )
    except WeightVerificationError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        print("[WEIGHTS] Kết quả xác minh:")
        print(describe_results(results))
        bad = [r for r in results if r["status"] not in ("ok", "missing_optional")]
        print(f"[OK] {len(results) - len(bad)}/{len(results)} weights khớp manifest (production v3 seed_42).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
