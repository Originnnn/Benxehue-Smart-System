#!/usr/bin/env python3
"""CLI đối soát ALPR dead-letter — CHỈ ĐỌC, KHÔNG tự động POST/replay.

Sự kiện ALPR quá TTL 300s không được POST lại (tránh mở barie muộn) mà được
chuyển sang bảng ``offline_camera_events_dead_letter`` trong
``edge_offline_alpr_<camera>.db``. Script này đọc các DB đó ở chế độ read-only
và xuất báo cáo JSON/CSV để trực ban đối soát thủ công.

Nguyên tắc an toàn:
  * Không sửa DB, không xoá dead-letter; không chủ động tạo file cạnh DB
    (DB WAL đang mở được đọc qua -wal/-shm sẵn có; DB đã đóng đọc immutable).
  * Không gửi HTTP/POST, không gọi ngân hàng/hardware, không replay sự kiện.
  * DB thiếu bảng dead-letter hoặc hỏng → bỏ qua kèm cảnh báo ra stderr.

Cách dùng (chạy từ thư mục gốc repo):
    python scripts/review_alpr_dead_letters.py
    python scripts/review_alpr_dead_letters.py --format csv --out logs/dead_letters.csv
    python scripts/review_alpr_dead_letters.py --camera CAM_IN_01 --since 2026-12-19T00:00:00
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_QUEUE_DIR = REPO_ROOT / "ai_service" / "data" / "offline_queue"
DB_GLOB = "edge_offline_alpr_*.db"
DEAD_LETTER_TABLE = "offline_camera_events_dead_letter"
CAMERA_FILE_RE = re.compile(r"^edge_offline_alpr_(?P<camera>.+)\.db$", re.IGNORECASE)

# Thứ tự cột cố định cho cả JSON và CSV (theo plan P1 Task 2).
COLUMNS = [
    "camera_code",
    "failed_at",
    "reason",
    "http_status",
    "event_uuid",
    "detected_plate",
    "event_time",
    "gate_type",
    "snapshot_path",
]


def _configure_console_encoding() -> None:
    """Tránh UnicodeEncodeError trên console Windows cp1258 (PITFALL-EDGE-01)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()


def _warn(message: str) -> None:
    print(f"[CẢNH BÁO] {message}", file=sys.stderr)


def _camera_from_path(db_path: Path) -> str:
    match = CAMERA_FILE_RE.match(db_path.name)
    return match.group("camera") if match else db_path.stem


def _parse_iso_datetime(value) -> datetime | None:
    """Parse ISO-8601 (chấp nhận hậu tố Z); rỗng/không hợp lệ → None."""
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    if raw.endswith(("Z", "z")):
        raw = raw[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _as_local_naive(value: datetime) -> datetime:
    """Quy về giờ địa phương dạng naive để so sánh.

    Pipeline ghi ``datetime.now().isoformat()`` (naive, giờ địa phương). Nếu
    ``--since`` có timezone thì quy đổi về giờ địa phương trước khi so sánh.
    """
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def _connect_read_only(db_path: Path) -> sqlite3.Connection:
    """Mở SQLite chỉ đọc mà không tạo sidecar ``-wal``/``-shm`` mới.

    Pipeline ALPR dùng WAL. Với DB đang có writer mở, ``-wal``/``-shm`` đã tồn
    tại nên ``mode=ro`` đọc được cả nội dung chưa checkpoint mà không tạo thêm
    file. Với DB đã đóng/checkpoint (không còn sidecar), ``immutable=1`` cho
    SQLite đọc thẳng file chính mà không sinh ``-shm``/``-wal`` mới.
    """
    resolved = db_path.resolve()
    has_sidecar = any(Path(f"{resolved}{suffix}").exists() for suffix in ("-wal", "-shm"))
    params = "mode=ro" if has_sidecar else "mode=ro&immutable=1"
    uri = f"{resolved.as_uri()}?{params}"
    return sqlite3.connect(uri, uri=True)


def _decode_payload(raw_payload) -> dict:
    if isinstance(raw_payload, bytes):
        raw_payload = raw_payload.decode("utf-8", errors="replace")
    if not isinstance(raw_payload, str):
        return {}
    try:
        loaded = json.loads(raw_payload)
    except (TypeError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _sort_key(row: dict):
    failed_dt = _parse_iso_datetime(row.get("failed_at"))
    return (
        failed_dt is None,
        _as_local_naive(failed_dt) if failed_dt is not None else datetime.max,
        str(row.get("camera_code") or ""),
        str(row.get("event_uuid") or ""),
        str(row.get("reason") or ""),
    )


def discover_db_paths(directory) -> list[str]:
    """Tìm các file ``edge_offline_alpr_*.db`` trong thư mục (không đệ quy)."""
    dir_path = Path(directory)
    if not dir_path.is_dir():
        _warn(f"Không tìm thấy thư mục hàng đợi: {dir_path}")
        return []
    db_paths = sorted(str(path) for path in dir_path.glob(DB_GLOB) if path.is_file())
    if not db_paths:
        _warn(f"Không tìm thấy tệp {DB_GLOB} nào trong {dir_path} — không có dead-letter để đối soát.")
    return db_paths


def collect_dead_letters(db_paths: list[str], camera: str | None = None, since: datetime | None = None) -> list[dict]:
    """Đọc dead-letter từ các DB (chỉ đọc), trả list dict theo ``COLUMNS``.

    - ``camera``: lọc theo ``camera_code`` (không phân biệt hoa/thường). Lấy từ
      payload nếu có, nếu không thì suy ra từ tên file ``edge_offline_alpr_<cam>.db``.
    - ``since``: chỉ lấy bản ghi có ``failed_at`` >= mốc (giờ địa phương; mốc có
      timezone sẽ được quy đổi). Bản ghi không parse được ``failed_at`` bị loại.
    - DB thiếu bảng dead-letter / hỏng / không tồn tại: bỏ qua kèm cảnh báo stderr.

    Hàm không ghi DB và không gửi HTTP.
    """
    if since is not None and not isinstance(since, datetime):
        since = _parse_iso_datetime(since)
        if since is None:
            raise ValueError("since phải là datetime hoặc chuỗi ISO-8601 hợp lệ")

    camera_filter = camera.strip().lower() if isinstance(camera, str) and camera.strip() else None
    collected: list[dict] = []

    for raw_path in db_paths:
        db_path = Path(raw_path)
        if not db_path.is_file():
            _warn(f"Bỏ qua {raw_path}: không tìm thấy tệp.")
            continue
        try:
            conn = _connect_read_only(db_path)
        except sqlite3.Error as exc:
            _warn(f"Bỏ qua {raw_path}: không mở được SQLite ({exc}).")
            continue
        try:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if DEAD_LETTER_TABLE not in tables:
                _warn(f"Bỏ qua {raw_path}: thiếu bảng {DEAD_LETTER_TABLE}.")
                continue
            cursor = conn.execute(
                "SELECT payload_json, created_at, http_status, error_preview, reason, failed_at "
                f"FROM {DEAD_LETTER_TABLE} ORDER BY id ASC"
            )
            file_camera = _camera_from_path(db_path)
            file_rows: list[dict] = []
            for payload_json, _created_at, http_status, _error_preview, reason, failed_at in cursor.fetchall():
                payload = _decode_payload(payload_json)
                camera_code = payload.get("camera_code") or file_camera
                if camera_filter is not None and str(camera_code).strip().lower() != camera_filter:
                    continue
                if since is not None:
                    failed_dt = _parse_iso_datetime(failed_at)
                    if failed_dt is None or _as_local_naive(failed_dt) < _as_local_naive(since):
                        continue
                file_rows.append(
                    {
                        "camera_code": camera_code,
                        "failed_at": failed_at,
                        "reason": reason,
                        "http_status": http_status,
                        "event_uuid": payload.get("event_uuid"),
                        "detected_plate": payload.get("detected_plate"),
                        "event_time": payload.get("event_time"),
                        "gate_type": payload.get("gate_type"),
                        "snapshot_path": payload.get("snapshot_path"),
                    }
                )
            collected.extend(file_rows)
        except sqlite3.Error as exc:
            _warn(f"Bỏ qua {raw_path}: lỗi đọc SQLite ({exc}).")
            continue
        finally:
            conn.close()

    collected.sort(key=_sort_key)
    return collected


def format_json(rows: list[dict]) -> str:
    return json.dumps(rows, ensure_ascii=False, indent=2)


def format_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def _parse_since_arg(value: str) -> datetime:
    parsed = _parse_iso_datetime(value)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"mốc --since không hợp lệ (cần ISO-8601): {value!r}")
    return parsed


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="review_alpr_dead_letters.py",
        description=(
            "Đối soát ALPR dead-letter (CHỈ ĐỌC — không sửa DB, không tự động POST/replay). "
            "Sự kiện quá TTL 300s nằm lại dead-letter để trực ban đối soát thủ công."
        ),
    )
    parser.add_argument(
        "--dir",
        default=str(DEFAULT_QUEUE_DIR),
        help=f"Thư mục chứa {DB_GLOB} (mặc định: {DEFAULT_QUEUE_DIR}).",
    )
    parser.add_argument(
        "--camera",
        default=None,
        help="Lọc theo camera_code (không phân biệt hoa/thường), vd CAM_IN_01.",
    )
    parser.add_argument(
        "--since",
        default=None,
        type=_parse_since_arg,
        help="Chỉ lấy bản ghi có failed_at >= mốc ISO-8601 (vd 2026-12-19T00:00:00).",
    )
    parser.add_argument(
        "--format",
        choices=("json", "csv"),
        default="json",
        help="Định dạng xuất: json (mặc định) hoặc csv.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Ghi kết quả ra tệp UTF-8 thay vì stdout (không ghi gì ra stdout khi có --out).",
    )
    return parser


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    db_paths = discover_db_paths(args.dir)
    rows = collect_dead_letters(db_paths, camera=args.camera, since=args.since)
    output = format_csv(rows) if args.format == "csv" else format_json(rows) + "\n"

    if args.out:
        out_path = Path(args.out)
        if not out_path.parent.exists():
            out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8", newline="")
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
