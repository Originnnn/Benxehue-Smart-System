"""
Verify SHA-256 của các file weights AI Service theo ai_service/weights/MANIFEST.json.

Mục đích: phát hiện sớm weights bị thay/thiếu/hỏng trước khi service chạy inference,
tránh trường hợp deploy nhầm model hoặc rollback thủ công sai file.

Cách dùng (thư viện):
    from verify_weights import verify_weights, WeightVerificationError
    verify_weights()                       # raise nếu lệch/thiếu
    verify_weights(allow_mismatch=True)    # chỉ cảnh báo (dev)

CLI: python scripts/verify_weights.py [--allow-mismatch] [--manifest ...] [--weights-dir ...]
"""

import hashlib
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("alpr.weights")

DEFAULT_WEIGHTS_DIR = Path(__file__).resolve().parent / "weights"
DEFAULT_MANIFEST_PATH = DEFAULT_WEIGHTS_DIR / "MANIFEST.json"

ALLOW_MISMATCH_ENV = "ALPR_WEIGHTS_ALLOW_MISMATCH"
SKIP_VERIFY_ENV = "ALPR_SKIP_WEIGHT_VERIFY"

# Các role bắt buộc phải có trên máy Edge; backup/rollback có thể thiếu ở dev.
OPTIONAL_ROLE_PREFIXES = ("rollback_",)


class WeightVerificationError(RuntimeError):
    """Raised khi weights lệch SHA-256, thiếu file bắt buộc hoặc manifest hỏng."""


def _truthy(value: Optional[str]) -> bool:
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def skip_verification_requested() -> bool:
    """True nếu env ALPR_SKIP_WEIGHT_VERIFY bật (dùng cho dev/không có weights)."""
    return _truthy(os.getenv(SKIP_VERIFY_ENV))


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(manifest_path: Optional[Path] = None) -> Dict[str, Any]:
    target = Path(manifest_path) if manifest_path else DEFAULT_MANIFEST_PATH
    if not target.is_file():
        raise WeightVerificationError(
            f"Không tìm thấy weights manifest: {target}. "
            f"Tạo từ release artifact hoặc bỏ kiểm tra bằng --no-verify-weights (dev)."
        )
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise WeightVerificationError(f"Manifest weights không đọc được ({target}): {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("weights"), list):
        raise WeightVerificationError(f"Manifest weights sai cấu trúc (thiếu mảng 'weights'): {target}")
    return data


def _is_optional(entry: Dict[str, Any]) -> bool:
    role = str(entry.get("role") or "")
    filename = str(entry.get("filename") or "")
    return filename.startswith("backup/") or any(role.startswith(p) for p in OPTIONAL_ROLE_PREFIXES)


def verify_weights(
    weights_dir: Optional[Path] = None,
    manifest_path: Optional[Path] = None,
    allow_mismatch: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """Đối chiếu từng file weights với SHA-256 trong manifest.

    Trả về danh sách kết quả (mỗi entry: filename, role, expected, actual, status).
    Raise WeightVerificationError nếu có file bắt buộc thiếu hoặc SHA lệch,
    trừ khi allow_mismatch=True (hoặc env ALPR_WEIGHTS_ALLOW_MISMATCH=1) — khi đó chỉ log WARNING.
    """
    manifest = load_manifest(manifest_path)
    base_dir = Path(weights_dir) if weights_dir else DEFAULT_WEIGHTS_DIR
    if allow_mismatch is None:
        allow_mismatch = _truthy(os.getenv(ALLOW_MISMATCH_ENV))

    results: List[Dict[str, Any]] = []
    failures: List[str] = []
    warnings: List[str] = []
    for entry in manifest["weights"]:
        filename = str(entry.get("filename") or "")
        expected = str(entry.get("sha256") or "").lower()
        target = base_dir / filename
        result: Dict[str, Any] = {
            "filename": filename,
            "role": entry.get("role"),
            "expected_sha256": expected,
            "actual_sha256": None,
            "status": "ok",
            "optional": _is_optional(entry),
        }
        if not filename:
            result["status"] = "invalid_entry"
            failures.append("Manifest có entry thiếu filename")
        elif not target.is_file():
            result["status"] = "missing_optional" if result["optional"] else "missing"
            if result["optional"]:
                warnings.append(f"Thiếu file tuỳ chọn (rollback/backup): {filename}")
            else:
                failures.append(f"Thiếu file weights bắt buộc: {filename}")
        else:
            actual = sha256_file(target)
            result["actual_sha256"] = actual
            if expected and actual != expected:
                result["status"] = "mismatch"
                failures.append(
                    f"SHA-256 lệch: {filename} expected={expected[:16]}... actual={actual[:16]}..."
                )
        results.append(result)

    for warning in warnings:
        logger.warning("[WEIGHTS] %s", warning)
    if failures:
        for failure in failures:
            logger.error("[WEIGHTS] %s", failure)
        summary = f"{len(failures)} lỗi weights: " + "; ".join(failures[:5])
        if allow_mismatch:
            logger.warning(
                "[WEIGHTS] BỎ QUA lỗi weights vì allow_mismatch/%s=1 (CHỈ dùng cho dev): %s",
                ALLOW_MISMATCH_ENV, summary,
            )
        else:
            raise WeightVerificationError(summary)
    return results


def describe_results(results: List[Dict[str, Any]]) -> str:
    lines = []
    for item in results:
        lines.append(
            f"  [{item['status']:>14}] {item['filename']} ({item.get('role') or '?'})"
        )
    return "\n".join(lines)
