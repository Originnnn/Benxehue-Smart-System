#!/usr/bin/env python3
"""
NẠP CẤU HÌNH .env CHO CÁC TIẾN TRÌNH EDGE (Windows Service / chạy tay)
=======================================================================
Các script edge (`rfid_hardware_bridge.py`, `http_relay_server.py`,
`rfid_acceptance_check.py`) chạy độc lập với Laravel nên KHÔNG tự có
`GATE_DEVICE_API_KEY`, `GATE_BARRIER_RELAY_TOKEN`... trong `os.environ`.

Module này đọc `kiosk_rental/.env` (hoặc `.env` ở gốc repo) và bơm vào
`os.environ` theo nguyên tắc **không ghi đè** biến đã tồn tại — nhờ vậy
biến do NSSM (`AppEnvironmentExtra`) hoặc shell gán vẫn có quyền ưu tiên cao nhất.
"""

import os
from typing import Dict, Optional

# Thư mục gốc repo (cha của scripts/)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_env_file(path: str) -> Dict[str, str]:
    """Đọc tối giản file .env kiểu Laravel: KEY=VALUE, bỏ comment, bỏ nháy bao ngoài."""
    values: Dict[str, str] = {}
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                if key.startswith("export "):
                    key = key[len("export "):].strip()
                if not key:
                    continue
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                values[key] = value
    except OSError:
        return {}
    return values


def candidate_env_paths() -> list:
    """Danh sách đường dẫn .env theo thứ tự ưu tiên."""
    return [
        os.path.join(REPO_ROOT, "kiosk_rental", ".env"),
        os.path.join(REPO_ROOT, ".env"),
        os.path.join(REPO_ROOT, "scripts", ".env"),
    ]


def load_dotenv(override: bool = False) -> Optional[str]:
    """Nạp .env đầu tiên tìm thấy vào os.environ.

    Trả về chuỗi mô tả nguồn đã nạp (kèm số biến) hoặc None nếu không có file.
    """
    for candidate in candidate_env_paths():
        if not os.path.isfile(candidate):
            continue
        loaded = 0
        for key, value in parse_env_file(candidate).items():
            if override or key not in os.environ:
                os.environ[key] = value
                loaded += 1
        return f"{candidate} ({loaded} biến)"
    return None
