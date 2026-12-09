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
import threading
import requests
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(__file__), "gate_offline_cache.db")

class EdgeOfflineResolver:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._sync_lock = threading.Lock()
        self._bg_thread = None
        self._bg_stop_event = None
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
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
            conn.commit()

    def _auth_headers(self, device_code: str = "EDGE_IPC_01", raw_body: str = "") -> dict:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Gate-Device-Code": device_code,
        }
        api_key = os.getenv("GATE_DEVICE_API_KEY", "").strip()
        if api_key:
            ts = str(int(time.time()))
            sig = hmac.new(
                api_key.encode("utf-8"),
                f"{ts}.{raw_body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            headers["X-Gate-Timestamp"] = ts
            headers["X-Gate-Signature"] = f"sha256={sig}"
            headers["X-Gate-Api-Key"] = api_key
        return headers

    def update_whitelist_from_server(self, server_base_url="http://127.0.0.1:8000"):
        """Tải bản snapshot Whitelist mới nhất từ Laravel API về lưu cục bộ"""
        url = f"{server_base_url.rstrip('/')}/api/v1/gate/offline-whitelist"
        try:
            resp = requests.get(url, headers=self._auth_headers(), timeout=4.0)
            if resp.status_code == 200:
                data = resp.json().get("data", {})
                tags = data.get("rfid_tags", [])
                vehicles = {v["plate_number"]: v for v in data.get("vehicles", [])}
                now_str = datetime.now(timezone.utc).isoformat()

                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    for tag in tags:
                        epc = tag.get("epc_code")
                        plate = tag.get("plate_number")
                        v_info = vehicles.get(plate, {})
                        v_type = v_info.get("vehicle_type", "coach_29")
                        is_act = 1 if v_info.get("is_active", True) else 0

                        cursor.execute("""
                            INSERT OR REPLACE INTO cached_whitelist 
                            (epc_code, plate_number, vehicle_type, is_active, last_synced_at)
                            VALUES (?, ?, ?, ?, ?)
                        """, (epc, plate, v_type, is_act, now_str))
                    conn.commit()
                return True, f"Cập nhật thành công {len(tags)} thẻ RFID vào bộ nhớ đệm cục bộ."
        except Exception as e:
            return False, f"Không thể cập nhật whitelist: {e}"
        return False, "Phản hồi API không hợp lệ."

    def resolve_offline(self, epc_code=None, plate_number=None, gate_type="in", device_code="EDGE_IPC_01"):
        """
        Xử lý mở Barie ngoại tuyến khi mất mạng:
        Tra cứu trong SQLite cục bộ, ra quyết định và ghi nhận vào hàng đợi lưu đệm.
        """
        now_dt = datetime.now(timezone.utc)
        event_time_str = now_dt.isoformat()
        event_uuid = str(uuid.uuid4())

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            target_vehicle = None

            if epc_code:
                cursor.execute("SELECT epc_code, plate_number, vehicle_type, is_active FROM cached_whitelist WHERE epc_code = ?", (epc_code,))
                target_vehicle = cursor.fetchone()

            if not target_vehicle and plate_number:
                cursor.execute("SELECT epc_code, plate_number, vehicle_type, is_active FROM cached_whitelist WHERE plate_number = ?", (plate_number,))
                target_vehicle = cursor.fetchone()

            if target_vehicle and target_vehicle[3] == 1:
                # Xe hợp lệ có trong danh mục cục bộ
                plate = target_vehicle[1] or plate_number or "UNKNOWN"
                decision = "ALLOW_ENTRY" if gate_type == "in" else "ALLOW_EXIT"

                # Lưu vào hàng đợi lưu đệm
                cursor.execute("""
                    INSERT INTO buffered_events 
                    (event_uuid, gate_type, detected_plate, epc_code, device_code, event_time, offline_decision, synced, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                """, (event_uuid, gate_type, plate, epc_code, device_code, event_time_str, decision, event_time_str))
                conn.commit()

                return {
                    "action": "OPEN_BARRIER",
                    "decision": decision,
                    "plate_number": plate,
                    "event_uuid": event_uuid,
                    "is_offline": True,
                    "message": f"[OFFLINE PASS] Xác thực cục bộ thành công xe [{plate}] - Mở barie!"
                }
            else:
                # Xe chưa đăng ký hoặc bị khóa
                decision = "DENY_UNKNOWN"
                return {
                    "action": "DENY",
                    "decision": decision,
                    "plate_number": plate_number or "UNKNOWN",
                    "event_uuid": event_uuid,
                    "is_offline": True,
                    "message": f"[OFFLINE REJECT] Thẻ {epc_code} không tồn tại trong bộ nhớ đệm bến!"
                }

    def sync_pending_events(self, server_base_url="http://127.0.0.1:8000"):
        """Đẩy tất cả các sự kiện lưu đệm khi mất mạng lên máy chủ trung tâm"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, event_uuid, gate_type, detected_plate, epc_code, device_code, event_time, offline_decision
                FROM buffered_events WHERE synced = 0 ORDER BY id ASC LIMIT 50
            """)
            rows = cursor.fetchall()

            if not rows:
                return 0, "Không có sự kiện ngoại tuyến cần đồng bộ."

            payload_events = []
            row_ids = []
            for r in rows:
                row_ids.append(r[0])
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
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    synced_count = data.get("synced_count", 0)
                    skipped_count = data.get("skipped_count", 0)

                    # Đánh dấu đã đồng bộ
                    cursor.execute(f"UPDATE buffered_events SET synced = 1 WHERE id IN ({','.join(['?']*len(row_ids))})", row_ids)
                    conn.commit()

                    return synced_count, f"Đã đồng bộ {synced_count} sự kiện (bỏ qua {skipped_count} trùng lặp)."
            except Exception as e:
                return -1, f"Lỗi kết nối khi đồng bộ: {e}"

        return -1, "Đồng bộ thất bại."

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
