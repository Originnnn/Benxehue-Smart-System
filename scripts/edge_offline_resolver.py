#!/usr/bin/env python3
"""
EDGE OFFLINE RESOLVER - BẾN XE HUẾ
==================================
Bộ đệm và giải quyết sự kiện ngoại tuyến tại máy tính trạm IPC.
Đảm bảo Barie vẫn mở bình thường khi rớt mạng Internet và tự động
đồng bộ hàng đợi sự kiện (FIFO) khi kết nối phục hồi.
"""

import sqlite3
import os
import time
import uuid
import json
import hmac
import hashlib
import math
import secrets
import threading
import requests
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

DB_PATH = os.path.join(os.path.dirname(__file__), "gate_offline_cache.db")
DEFAULT_WHITELIST_MAX_AGE_SEC = 86400
DEFAULT_OFFLINE_OPEN_MIN_INTERVAL_SEC = 30
DEFAULT_OFFLINE_RSSI_MIN_DBM = -80.0
DEFAULT_RETRY_BACKOFF_SECONDS = (30, 60, 120, 300)
SYNC_BATCH_LIMIT = 50


def _read_whitelist_max_age_sec() -> int:
    """Đọc TTL snapshot whitelist từ env; thiếu/không hợp lệ → mặc định an toàn 86400s."""
    raw = os.getenv("OFFLINE_WHITELIST_MAX_AGE_SEC", "").strip()
    if not raw:
        return DEFAULT_WHITELIST_MAX_AGE_SEC
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_WHITELIST_MAX_AGE_SEC
    return value if value > 0 else DEFAULT_WHITELIST_MAX_AGE_SEC


def _snapshot_age_seconds(last_synced_at) -> float:
    """Tuổi snapshot (giây) từ last_synced_at ISO; rỗng/parse lỗi → None (coi như stale)."""
    if not isinstance(last_synced_at, str):
        return None
    raw = last_synced_at.strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        synced_dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if synced_dt.tzinfo is None:
        synced_dt = synced_dt.replace(tzinfo=timezone.utc)
    return max(0.0, (datetime.now(timezone.utc) - synced_dt).total_seconds())


def _read_offline_open_min_interval_sec() -> int:
    """Khoảng cách tối thiểu (giây) giữa 2 lần mở offline cho cùng EPC/biển số."""
    raw = os.getenv("OFFLINE_OPEN_MIN_INTERVAL_SEC", "").strip()
    if not raw:
        return DEFAULT_OFFLINE_OPEN_MIN_INTERVAL_SEC
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_OFFLINE_OPEN_MIN_INTERVAL_SEC
    return value if value > 0 else DEFAULT_OFFLINE_OPEN_MIN_INTERVAL_SEC


def _read_offline_rssi_min_dbm() -> float:
    """Ngưỡng RSSI tối thiểu (dBm) để cho phép mở offline; rỗng/sai → -80 dBm."""
    raw = os.getenv("OFFLINE_RSSI_MIN_DBM", "").strip()
    if not raw:
        return DEFAULT_OFFLINE_RSSI_MIN_DBM
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_OFFLINE_RSSI_MIN_DBM
    return value if math.isfinite(value) else DEFAULT_OFFLINE_RSSI_MIN_DBM


def _read_retry_backoff_seconds():
    """Chuỗi backoff (giây) cho row lỗi: env OFFLINE_RETRY_BACKOFF_SECONDS, vd '30,60,120,300'."""
    raw = os.getenv("OFFLINE_RETRY_BACKOFF_SECONDS", "").strip()
    if not raw:
        return DEFAULT_RETRY_BACKOFF_SECONDS
    try:
        values = tuple(sorted(int(part.strip()) for part in raw.split(",") if part.strip() != ""))
    except ValueError:
        return DEFAULT_RETRY_BACKOFF_SECONDS
    values = tuple(value for value in values if value >= 0)
    return values or DEFAULT_RETRY_BACKOFF_SECONDS


def _retry_backoff_for_attempt(retry_count: int) -> int:
    """Backoff tăng dần theo số lần thử lại, chốt ở mốc cuối (cap)."""
    schedule = _read_retry_backoff_seconds()
    index = min(max(retry_count, 1) - 1, len(schedule) - 1)
    return schedule[index]


@contextmanager
def _connect(db_path):
    """Mở SQLite connection và LUÔN đóng khi thoát (Windows không giữ lock file)."""
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def _gate_device_keys() -> dict:
    """Đọc map device_code -> HMAC key từ GATE_DEVICE_KEYS_JSON; JSON lỗi → {}."""
    raw = os.getenv("GATE_DEVICE_KEYS_JSON", "") or "{}"
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    if not isinstance(parsed, dict):
        return {}
    return {str(k): v for k, v in parsed.items() if isinstance(v, str) and v.strip()}


def _gate_device_key(device_code: str) -> str:
    """Key theo thiết bị nếu có trong GATE_DEVICE_KEYS_JSON, ngược lại shared key."""
    keys = _gate_device_keys()
    if device_code and device_code in keys:
        return keys[device_code]
    return os.getenv("GATE_DEVICE_API_KEY", "").strip()


class EdgeOfflineResolver:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.whitelist_max_age_sec = _read_whitelist_max_age_sec()
        self._sync_lock = threading.Lock()
        self._bg_thread = None
        self._bg_stop_event = None
        self._init_db()

    def _init_db(self):
        with _connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Bảng danh mục phương tiện & thẻ RFID hợp lệ (Snapshot Whitelist)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cached_whitelist (
                    epc_code TEXT PRIMARY KEY,
                    plate_number TEXT,
                    vehicle_type TEXT,
                    is_active INTEGER DEFAULT 1,
                    last_synced_at TEXT
                )
            """)
            # Bảng hàng đợi sự kiện lưu đệm khi mất mạng (Buffer Queue)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS buffered_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_uuid TEXT UNIQUE,
                    gate_type TEXT,
                    detected_plate TEXT,
                    epc_code TEXT,
                    device_code TEXT,
                    event_time TEXT,
                    offline_decision TEXT,
                    synced INTEGER DEFAULT 0,
                    created_at TEXT
                )
            """)
            # FR-P2-02: cột retry cho row lỗi (ALTER idempotent cho DB cũ).
            columns = {row[1] for row in cursor.execute("PRAGMA table_info(buffered_events)").fetchall()}
            if "retry_count" not in columns:
                cursor.execute("ALTER TABLE buffered_events ADD COLUMN retry_count INTEGER DEFAULT 0")
            if "next_retry_at" not in columns:
                cursor.execute("ALTER TABLE buffered_events ADD COLUMN next_retry_at TEXT")
            if "last_error" not in columns:
                cursor.execute("ALTER TABLE buffered_events ADD COLUMN last_error TEXT")
            # FR-P2-03: one-shot state cho mở barie offline (bền qua restart).
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS offline_open_log (
                    epc_code TEXT PRIMARY KEY,
                    plate_number TEXT,
                    gate_type TEXT,
                    event_uuid TEXT,
                    last_opened_at REAL NOT NULL,
                    created_at TEXT
                )
            """)
            conn.commit()

    def _auth_headers(self, device_code: str = "EDGE_IPC_01", raw_body: str = "") -> dict:
        """Header HMAC 3 thành phần (FR-P2-08) — không bao giờ gửi X-Gate-Api-Key tĩnh.

        - X-Gate-Timestamp: unix giây
        - X-Gate-Nonce: 32 hex ngẫu nhiên mỗi request (chống replay)
        - X-Gate-Signature: "sha256=" + HMAC_SHA256(key, f"{ts}.{nonce}.{raw_body}")
        - key: GATE_DEVICE_KEYS_JSON[device_code] nếu có, ngược lại GATE_DEVICE_API_KEY.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Gate-Device-Code": device_code,
        }
        api_key = _gate_device_key(device_code)
        if api_key:
            ts = str(int(time.time()))
            nonce = secrets.token_hex(16)
            sig = hmac.new(
                api_key.encode("utf-8"),
                f"{ts}.{nonce}.{raw_body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            headers["X-Gate-Timestamp"] = ts
            headers["X-Gate-Nonce"] = nonce
            headers["X-Gate-Signature"] = f"sha256={sig}"
        return headers

    def update_whitelist_from_server(self, server_base_url="http://127.0.0.1:8000"):
        """Tải bản snapshot Whitelist mới nhất từ Laravel API về lưu cục bộ.

        Snapshot là thay thế toàn bộ: chỉ khi phản hồi hợp lệ (HTTP 200, có
        rfid_tags là danh sách không rỗng, mỗi thẻ có epc_code) mới xoá snapshot
        cũ và ghi snapshot mới trong cùng một transaction. Mọi phản hồi lỗi /
        không hợp lệ đều giữ nguyên snapshot cũ (không xoá nhầm whitelist tốt).
        """
        url = f"{server_base_url.rstrip('/')}/api/v1/gate/offline-whitelist"
        try:
            resp = requests.get(url, headers=self._auth_headers(), timeout=4.0)
            if resp.status_code == 200:
                body = resp.json()
                data = body.get("data", {}) if isinstance(body, dict) else {}
                tags = data.get("rfid_tags") if isinstance(data, dict) else None
                vehicles_raw = data.get("vehicles", []) if isinstance(data, dict) else []

                # Danh sách rỗng / thiếu rfid_tags / thẻ thiếu epc_code: không xoá snapshot cũ.
                if not isinstance(tags, list) or not tags:
                    return False, "Phản hồi API không hợp lệ."
                for tag in tags:
                    if not isinstance(tag, dict):
                        return False, "Phản hồi API không hợp lệ."
                    epc = tag.get("epc_code")
                    if not isinstance(epc, str) or not epc.strip():
                        return False, "Phản hồi API không hợp lệ."

                vehicles = {
                    v["plate_number"]: v
                    for v in (vehicles_raw if isinstance(vehicles_raw, list) else [])
                    if isinstance(v, dict) and v.get("plate_number")
                }
                now_str = datetime.now(timezone.utc).isoformat()
                rows = []
                for tag in tags:
                    epc = tag["epc_code"].strip()
                    plate = tag.get("plate_number")
                    v_info = vehicles.get(plate, {})
                    v_type = v_info.get("vehicle_type", "coach_29")
                    is_act = 1 if v_info.get("is_active", True) else 0
                    rows.append((epc, plate, v_type, is_act, now_str))

                # Một transaction: DELETE toàn bộ snapshot cũ + INSERT snapshot mới.
                # Lỗi giữa chừng → rollback, snapshot cũ còn nguyên.
                with _connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM cached_whitelist")
                    cursor.executemany("""
                        INSERT OR REPLACE INTO cached_whitelist
                        (epc_code, plate_number, vehicle_type, is_active, last_synced_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, rows)
                    conn.commit()
                return True, f"Cập nhật thành công {len(rows)} thẻ RFID vào bộ nhớ đệm cục bộ."
        except Exception as e:
            return False, f"Không thể cập nhật whitelist: {e}"
        return False, "Phản hồi API không hợp lệ."

    def resolve_offline(self, epc_code=None, plate_number=None, gate_type="in",
                        device_code="EDGE_IPC_01", rssi=None):
        """
        Xử lý mở Barie ngoại tuyến khi mất mạng:
        Tra cứu trong SQLite cục bộ, ra quyết định và ghi nhận vào hàng đợi lưu đệm.

        FR-P2-03: bắt buộc RSSI >= OFFLINE_RSSI_MIN_DBM (mặc định -80 dBm); có EPC
        thì chỉ khớp đúng EPC (không fallback plate); mỗi EPC/biển số chỉ mở 1 lần
        trong OFFLINE_OPEN_MIN_INTERVAL_SEC (mặc định 30s), trạng thái lưu trong
        SQLite (offline_open_log) để restart không mở lặp.
        """
        now_dt = datetime.now(timezone.utc)
        now_epoch = time.time()
        event_time_str = now_dt.isoformat()
        event_uuid = str(uuid.uuid4())
        epc_norm = (epc_code or "").strip() or None
        plate_norm = (plate_number or "").strip() or None

        try:
            rssi_value = float(rssi) if rssi is not None else None
        except (TypeError, ValueError):
            rssi_value = None
        rssi_min = _read_offline_rssi_min_dbm()
        if rssi_value is None or not math.isfinite(rssi_value) or rssi_value < rssi_min:
            return {
                "action": "DENY",
                "decision": "DENY_WEAK_RSSI",
                "plate_number": plate_norm or "UNKNOWN",
                "event_uuid": event_uuid,
                "is_offline": True,
                "rssi": rssi_value,
                "message": (
                    f"[OFFLINE REJECT] RSSI không đạt ngưỡng an toàn "
                    f"({rssi_value if rssi_value is not None else 'không có'} < {rssi_min} dBm) - "
                    "từ chối mở barie!"
                ),
            }

        with _connect(self.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.cursor()
            target_vehicle = None

            # FR-P2-03.3: có EPC thì chỉ khớp EPC chính xác, tuyệt đối không fallback plate.
            if epc_norm:
                cursor.execute(
                    "SELECT epc_code, plate_number, vehicle_type, is_active, last_synced_at FROM cached_whitelist WHERE epc_code = ?",
                    (epc_norm,),
                )
                target_vehicle = cursor.fetchone()
            elif plate_norm:
                cursor.execute(
                    "SELECT epc_code, plate_number, vehicle_type, is_active, last_synced_at "
                    "FROM cached_whitelist WHERE plate_number = ? ORDER BY is_active DESC LIMIT 1",
                    (plate_norm,),
                )
                target_vehicle = cursor.fetchone()

            if target_vehicle and target_vehicle[3] == 1:
                # Xe hợp lệ có trong danh mục cục bộ
                plate = target_vehicle[1] or plate_norm or "UNKNOWN"
                snapshot_age = _snapshot_age_seconds(target_vehicle[4])
                if snapshot_age is None or snapshot_age > self.whitelist_max_age_sec:
                    # Fail-closed: snapshot rỗng/quá hạn/parse lỗi → không mở offline,
                    # không ghi buffered_events (không có sự kiện mở barie để đồng bộ sau).
                    conn.rollback()
                    return {
                        "action": "DENY",
                        "decision": "DENY_STALE_WHITELIST",
                        "plate_number": plate,
                        "event_uuid": event_uuid,
                        "is_offline": True,
                        "message": (
                            f"[OFFLINE REJECT] Snapshot whitelist cho xe [{plate}] đã quá hạn "
                            f"hoặc thiếu mốc đồng bộ (TTL {int(self.whitelist_max_age_sec)}s) - "
                            "từ chối mở barie, cần đồng bộ lại khi có mạng!"
                        ),
                    }

                # FR-P2-03.1 / 03.4 — one-shot theo EPC (hoặc biển số nếu không có EPC).
                open_key = epc_norm or f"PLATE:{plate}"
                min_interval = _read_offline_open_min_interval_sec()
                opened = cursor.execute(
                    "SELECT last_opened_at FROM offline_open_log WHERE epc_code = ?",
                    (open_key,),
                ).fetchone()
                if opened is not None:
                    try:
                        elapsed = now_epoch - float(opened[0])
                    except (TypeError, ValueError):
                        elapsed = float(min_interval)
                    if elapsed < min_interval:
                        conn.rollback()
                        return {
                            "action": "DENY",
                            "decision": "DENY_DUPLICATE_OPEN",
                            "plate_number": plate,
                            "event_uuid": event_uuid,
                            "is_offline": True,
                            "retry_after_seconds": max(1, int(math.ceil(min_interval - elapsed))),
                            "message": (
                                f"[OFFLINE REJECT] EPC [{open_key}] vừa mở barie offline "
                                f"{int(elapsed)}s trước (tối thiểu {min_interval}s) - chống mở lặp!"
                            ),
                        }

                decision = "ALLOW_ENTRY" if gate_type == "in" else "ALLOW_EXIT"

                # Lưu vào hàng đợi lưu đệm
                cursor.execute("""
                    INSERT INTO buffered_events 
                    (event_uuid, gate_type, detected_plate, epc_code, device_code, event_time, offline_decision, synced, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                """, (event_uuid, gate_type, plate, epc_norm, device_code, event_time_str, decision, event_time_str))
                cursor.execute("""
                    INSERT INTO offline_open_log
                    (epc_code, plate_number, gate_type, event_uuid, last_opened_at, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(epc_code) DO UPDATE SET
                        plate_number = excluded.plate_number,
                        gate_type = excluded.gate_type,
                        event_uuid = excluded.event_uuid,
                        last_opened_at = excluded.last_opened_at,
                        created_at = excluded.created_at
                """, (open_key, plate, gate_type, event_uuid, now_epoch, event_time_str))
                conn.commit()

                return {
                    "action": "OPEN_BARRIER",
                    "decision": decision,
                    "plate_number": plate,
                    "event_uuid": event_uuid,
                    "is_offline": True,
                    "rssi": rssi_value,
                    "message": f"[OFFLINE PASS] Xác thực cục bộ thành công xe [{plate}] - Mở barie!"
                }
            else:
                # Xe chưa đăng ký hoặc bị khóa
                conn.rollback()
                decision = "DENY_UNKNOWN"
                return {
                    "action": "DENY",
                    "decision": decision,
                    "plate_number": plate_norm or "UNKNOWN",
                    "event_uuid": event_uuid,
                    "is_offline": True,
                    "message": f"[OFFLINE REJECT] Thẻ {epc_code} không tồn tại trong bộ nhớ đệm bến!"
                }

    def sync_pending_events(self, server_base_url="http://127.0.0.1:8000"):
        """Đẩy sự kiện lưu đệm theo FIFO; chỉ đánh dấu synced=1 khi backend xác nhận.

        FR-P2-02: event_uuid phải nằm trong data.synced ∪ data.skipped mới được
        synced=1. Row lỗi/không được xác nhận giữ synced=0, tăng retry_count và
        đặt next_retry_at theo backoff (OFFLINE_RETRY_BACKOFF_SECONDS).
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        with _connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, event_uuid, gate_type, detected_plate, epc_code, device_code,
                       event_time, offline_decision, retry_count
                FROM buffered_events
                WHERE synced = 0 AND (next_retry_at IS NULL OR next_retry_at <= ?)
                ORDER BY id ASC LIMIT ?
            """, (now_iso, SYNC_BATCH_LIMIT))
            rows = cursor.fetchall()

        if not rows:
            return 0, "Không có sự kiện ngoại tuyến cần đồng bộ."

        payload_events = []
        for r in rows:
            payload_events.append({
                "event_uuid": r[1],
                "gate_type": r[2],
                "detected_plate": r[3],
                "epc_code": r[4],
                "device_code": r[5],
                "event_time": r[6],
                "offline_decision": r[7],
                "source_type": "offline_buffered"
            })

        url = f"{server_base_url.rstrip('/')}/api/v1/gate/sync-offline-events"
        raw_body = json.dumps({"events": payload_events})
        try:
            resp = requests.post(
                url,
                data=raw_body,
                headers=self._auth_headers(raw_body=raw_body),
                timeout=5.0,
            )
        except Exception as e:
            with _connect(self.db_path) as conn:
                self._mark_rows_for_retry(conn, rows, f"Lỗi kết nối: {e}")
            return -1, f"Lỗi kết nối khi đồng bộ: {e}"

        status_code = resp.status_code
        if status_code not in (200, 207):
            with _connect(self.db_path) as conn:
                self._mark_rows_for_retry(conn, rows, f"HTTP {status_code}")
            return -1, f"Đồng bộ thất bại (HTTP {status_code}) — giữ sự kiện, sẽ thử lại sau."

        try:
            body = resp.json()
        except (ValueError, AttributeError):
            body = None
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            with _connect(self.db_path) as conn:
                self._mark_rows_for_retry(conn, rows, "Phản hồi đồng bộ không hợp lệ")
            return -1, "Phản hồi đồng bộ không hợp lệ — giữ sự kiện để thử lại."

        def _uuids(items):
            found = set()
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get("event_uuid"):
                        found.add(str(item["event_uuid"]))
                    elif isinstance(item, str) and item:
                        found.add(item)
            return found

        synced_uuids = _uuids(data.get("synced"))
        skipped_uuids = _uuids(data.get("skipped"))
        error_messages = {}
        if isinstance(data.get("errors"), list):
            for item in data["errors"]:
                if isinstance(item, dict) and item.get("event_uuid"):
                    error_messages[str(item["event_uuid"])] = str(item.get("error") or "Lỗi đồng bộ")

        done_uuids = synced_uuids | skipped_uuids
        done_row_ids = [r[0] for r in rows if r[1] in done_uuids]
        retry_rows = [r for r in rows if r[1] not in done_uuids]

        with _connect(self.db_path) as conn:
            if done_row_ids:
                placeholders = ",".join(["?"] * len(done_row_ids))
                conn.execute(
                    f"UPDATE buffered_events SET synced = 1, next_retry_at = NULL, last_error = NULL "
                    f"WHERE id IN ({placeholders})",
                    done_row_ids,
                )
            if retry_rows:
                now_dt = datetime.now(timezone.utc)
                updates = []
                for r in retry_rows:
                    new_retry = int(r[8] or 0) + 1
                    delay = _retry_backoff_for_attempt(new_retry)
                    next_retry = (now_dt + timedelta(seconds=delay)).isoformat()
                    reason = error_messages.get(
                        r[1], "Backend không xác nhận trong data.synced ∪ data.skipped"
                    )
                    updates.append((new_retry, next_retry, reason, r[0]))
                conn.executemany(
                    "UPDATE buffered_events SET synced = 0, retry_count = ?, next_retry_at = ?, last_error = ? "
                    "WHERE id = ?",
                    updates,
                )
            conn.commit()

        matched_synced = sum(1 for r in rows if r[1] in synced_uuids)
        matched_skipped = sum(1 for r in rows if r[1] in skipped_uuids)
        remaining = len(retry_rows)
        done_count = matched_synced + matched_skipped
        if done_count == 0:
            return -1, (
                f"Đồng bộ thất bại: không có sự kiện nào được backend xác nhận "
                f"({remaining} sự kiện sẽ thử lại sau)."
            )
        message = (
            f"Đã đồng bộ {matched_synced} sự kiện (bỏ qua {matched_skipped} trùng lặp)"
            + (f", còn {remaining} sự kiện lỗi sẽ thử lại sau." if remaining else ".")
        )
        return done_count, message

    def _mark_rows_for_retry(self, conn, rows, reason: str):
        """Tăng retry_count + đặt next_retry_at theo backoff cho các row vẫn lỗi."""
        now_dt = datetime.now(timezone.utc)
        updates = []
        for r in rows:
            new_retry = int(r[8] or 0) + 1
            delay = _retry_backoff_for_attempt(new_retry)
            next_retry = (now_dt + timedelta(seconds=delay)).isoformat()
            updates.append((new_retry, next_retry, reason, r[0]))
        conn.executemany(
            "UPDATE buffered_events SET retry_count = ?, next_retry_at = ?, last_error = ? WHERE id = ?",
            updates,
        )
        conn.commit()

    def sync_pending_events_safe(self, server_base_url="http://127.0.0.1:8000"):
        """Thread-safe wrapper cho sync_pending_events."""
        with self._sync_lock:
            return self.sync_pending_events(server_base_url=server_base_url)

    def start_background_sync(
        self,
        server_base_url="http://127.0.0.1:8000",
        sync_interval: float = 30.0,
        whitelist_interval: float = 900.0,
    ):
        """Khởi chạy luồng nền định kỳ đồng bộ sự kiện offline và làm mới whitelist."""
        if self._bg_thread and self._bg_thread.is_alive():
            return self._bg_thread

        stop_event = threading.Event()
        self._bg_stop_event = stop_event

        def _worker():
            last_whitelist_sync = time.monotonic()
            while not stop_event.wait(sync_interval):
                synced, msg = self.sync_pending_events_safe(server_base_url=server_base_url)
                if synced > 0:
                    print(f"[OFFLINE SYNC] {msg}", flush=True)

                now_mono = time.monotonic()
                if (now_mono - last_whitelist_sync) >= whitelist_interval:
                    ok, wl_msg = self.update_whitelist_from_server(server_base_url=server_base_url)
                    if ok:
                        print(f"[OFFLINE CACHE] {wl_msg}", flush=True)
                    last_whitelist_sync = now_mono

        self._bg_thread = threading.Thread(target=_worker, name="edge-offline-sync", daemon=True)
        self._bg_thread.start()
        return self._bg_thread

    def stop_background_sync(self):
        """Dừng luồng nền đồng bộ offline."""
        if self._bg_stop_event:
            self._bg_stop_event.set()
        if self._bg_thread and self._bg_thread.is_alive():
            self._bg_thread.join(timeout=2.0)
