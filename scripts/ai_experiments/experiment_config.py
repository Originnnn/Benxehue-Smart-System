"""
Cấu hình đường dẫn dùng chung cho scripts/ai_experiments/.

Toàn bộ đường dẫn tuyệt đối kiểu C:/Users/... đã được loại bỏ. Mỗi đường dẫn có:
- Giá trị mặc định tương đối trong repo: external/ai_datasets/..., external/ai_field_videos/...
- Ghi đè bằng biến môi trường tương ứng (không cần sửa code).
- Các script đều nhận thêm tham số --data/--out/--videos (xem --help) và ưu tiên tham số CLI.

Đặt dữ liệu thật ở ngoài repo (ổ cứng/OneDrive) rồi export env, ví dụ:
    $env:AI_EXPERIMENTS_CLEAN_DIR = "D:\datasets\anh-xe-benxehue-clean"
    $env:AI_EXPERIMENTS_VIDEO_DIR = "D:\videos\cong_dem"
"""

import os
from pathlib import Path
from typing import Union

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def env_path(name: str, default_rel: str) -> Path:
    raw = os.getenv(name, "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return PROJECT_ROOT / default_rel


def describe_missing(path: Path, env_name: str, purpose: str) -> str:
    return (
        f"[ai_experiments] Không tìm thấy {purpose}: {path}\n"
        f"  → đặt biến môi trường {env_name} hoặc truyền tham số đường dẫn tương ứng (--help)."
    )


def require_path(path: Union[str, Path], env_name: str, purpose: str, kind: str = "dir") -> Path:
    target = Path(path).expanduser()
    exists = target.is_dir() if kind == "dir" else target.is_file()
    if not exists:
        raise SystemExit(describe_missing(target, env_name, purpose))
    return target


# Dữ liệu train/eval gốc (không nằm trong git do dung lượng)
DEFAULT_CLEAN_DIR_ENV = "AI_EXPERIMENTS_CLEAN_DIR"
DEFAULT_CLEAN_DIR = env_path(DEFAULT_CLEAN_DIR_ENV, "external/ai_datasets/anh-xe-benxehue-clean")
DEFAULT_RAW_DIR = env_path("AI_EXPERIMENTS_RAW_DIR", "external/ai_datasets/anh-xe-benxehue")
DEFAULT_SCAN_JSON = env_path("AI_EXPERIMENTS_SCAN_JSON", "external/ai_datasets/scan_results_v2.json")
DEFAULT_MANIFEST_CSV = env_path("AI_EXPERIMENTS_MANIFEST_CSV", "external/ai_datasets/export_manifest.csv")
DEFAULT_OUTPUT_DIR = env_path("AI_EXPERIMENTS_OUTPUT_DIR", "external/ai_datasets/anh-xe-benxehue-clean")

# Video thực địa (clip đêm)
DEFAULT_VID_DIR_ENV = "AI_EXPERIMENTS_VIDEO_DIR"
DEFAULT_VID_DIR = env_path(DEFAULT_VID_DIR_ENV, "external/ai_field_videos")

# Dataset dẫn xuất cho huấn luyện v3 nightboost / grouped split
DEFAULT_NIGHTBOOST_SRC = env_path(
    "AI_EXPERIMENTS_NIGHTBOOST_SRC",
    "external/ai_datasets/anh-xe-benxehue-clean/yolo_merged_gate_grouped",
)
DEFAULT_NIGHTBOOST_DST = env_path(
    "AI_EXPERIMENTS_NIGHTBOOST_DST",
    "external/ai_datasets/anh-xe-benxehue-clean/yolo_merged_gate_grouped_nightboost",
)
NIGHTBOOST_YAML = env_path(
    "AI_EXPERIMENTS_NIGHTBOOST_YAML",
    "external/ai_datasets/anh-xe-benxehue-clean/yolo_merged_gate_grouped_nightboost/data.yaml",
)
VCROP_GROUPED_YAML = env_path(
    "AI_EXPERIMENTS_VCROP_GROUPED_YAML",
    "external/ai_datasets/anh-xe-benxehue-clean/yolo_vcrop_grouped/data.yaml",
)
