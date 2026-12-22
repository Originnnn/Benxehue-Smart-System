#!/usr/bin/env python3
"""
Characterization tests locking in current behavior of scripts/rfid_hardware_bridge.py
before refactoring to ReaderDriver + transports.
"""

import json
import hashlib
import hmac
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
import requests

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import edge_offline_resolver as offline
import rfid_hardware_bridge as bridge


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.content = json.dumps(payload).encode("utf-8")

    def json(self):
        return self._payload


class _FakeOfflineResolver:
    def __init__(self, action: str = "OPEN_BARRIER"):
        self.action = action
        self.calls = []
        self.rssi_calls = []

    def _auth_headers(self, device_code: str, raw_body: str = ""):
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Gate-Device-Code": device_code,
        }

    def resolve_offline(self, epc_code: str, gate_type: str, device_code: str, rssi=None):
        self.calls.append((epc_code, gate_type, device_code))
        self.rssi_calls.append(rssi)
        return {
            "action": self.action,
            "message": f"Mock offline {self.action}",
        }


class RfidBridgeCharacterizationTest(unittest.TestCase):
    def test_parse_a0_binary_frame(self):
        epc_hex = "E28011606000020428B70001"
        raw = bytes([0xA0, 0x0E, 0x01, 0x89]) + bytes.fromhex(epc_hex) + bytes([0x55])
        self.assertEqual(bridge.parse_epc_from_raw(raw), epc_hex)

    def test_parse_ascii_e2_frame(self):
        raw = b"E28011606000020428B70002\r\n"
        self.assertEqual(bridge.parse_epc_from_raw(raw), "E28011606000020428B70002")

    def test_parse_hex_e2_fallback(self):
        epc_hex = "E28011606000020428B70003"
        raw = b"\x02\x05" + bytes.fromhex(epc_hex) + b"\x03"
        self.assertEqual(bridge.parse_epc_from_raw(raw), epc_hex)

    def test_parse_garbage_returns_none(self):
        self.assertIsNone(bridge.parse_epc_from_raw(b"\x01\x02\x03\x04\x05"))
        self.assertIsNone(bridge.parse_epc_from_raw(b"INVALID"))

    def test_online_scan_delegates_barrier_to_laravel_and_keeps_payload_keys(self):
        captured = {}

        def fake_post(url, data=None, headers=None, timeout=None):
            captured["url"] = url
            captured["body"] = json.loads(data)
            captured["headers"] = headers
            return _FakeResponse(
                201,
                {
                    "status": "success",
                    "action": "recorded",
                    "message": "OK",
                    "data": {"plate_number": "75B01234"},
                },
            )

        cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "in", "RFID_READER_CODE": "RFID_IN_01"})
        res = bridge.handle_rfid_scan(
            "E28011606000020428B70001",
            config=cfg,
            offline_resolver=_FakeOfflineResolver(),
            http_post=fake_post,
        )

        self.assertEqual(res["mode"], "online")
        self.assertFalse(res["barrier_triggered_locally"])
        self.assertEqual(res["plate_number"], "75B01234")
        self.assertEqual(
            set(captured["body"].keys()),
            {"reader_code", "gate_type", "epc_code", "antenna_id", "rssi", "timestamp"},
        )
        self.assertEqual(captured["body"]["reader_code"], "RFID_IN_01")
        self.assertEqual(captured["body"]["gate_type"], "in")
        self.assertEqual(captured["body"]["epc_code"], "E28011606000020428B70001")

    def test_offline_gate_in_allows_whitelisted_and_triggers_relay(self):
        def failing_post(url, data=None, headers=None, timeout=None):
            raise requests.exceptions.ConnectionError("network down")

        relay_calls = []

        def fake_relay(gate_type, reason):
            relay_calls.append((gate_type, reason))
            return True, "COM13"

        cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "in", "RFID_READER_CODE": "RFID_IN_01"})
        res = bridge.handle_rfid_scan(
            "E28011606000020428B70001",
            config=cfg,
            offline_resolver=_FakeOfflineResolver(action="OPEN_BARRIER"),
            http_post=failing_post,
            relay_trigger=fake_relay,
        )

        self.assertEqual(res["mode"], "offline_open")
        self.assertTrue(res["barrier_triggered_locally"])
        self.assertEqual(len(relay_calls), 1)
        self.assertEqual(relay_calls[0][0], "in")

    def test_offline_gate_out_holds_barrier_by_default(self):
        def failing_post(url, data=None, headers=None, timeout=None):
            raise requests.exceptions.ConnectionError("network down")

        cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "out", "RFID_READER_CODE": "RFID_OUT_01"})
        res = bridge.handle_rfid_scan(
            "E28011606000020428B70001",
            config=cfg,
            offline_resolver=_FakeOfflineResolver(action="OPEN_BARRIER"),
            http_post=failing_post,
        )

        self.assertEqual(res["mode"], "offline_exit_hold")
        self.assertFalse(res["barrier_triggered_locally"])

    def test_offline_scan_forwards_rssi_to_resolver(self):
        def failing_post(url, data=None, headers=None, timeout=None):
            raise requests.exceptions.ConnectionError("network down")

        relay_calls = []

        def fake_relay(gate_type, reason):
            relay_calls.append((gate_type, reason))
            return True, "COM13"

        cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "in", "RFID_READER_CODE": "RFID_IN_01"})
        resolver = _FakeOfflineResolver(action="OPEN_BARRIER")
        res = bridge.handle_rfid_scan(
            "E28011606000020428B70001",
            rssi=-61.5,
            config=cfg,
            offline_resolver=resolver,
            http_post=failing_post,
            relay_trigger=fake_relay,
        )

        self.assertEqual(res["mode"], "offline_open")
        self.assertEqual(resolver.rssi_calls, [-61.5])


# ---------------------------------------------------------------------------
# Phase 2 — FR-P2-02 (offline sync truth), FR-P2-03 (one-shot + RSSI),
# FR-P2-08 client HMAC (nonce, per-device key, no static key) and
# FR-P2-01.4 (bridge direct relay always sends OFF). Temp SQLite + fake HTTP.
# ---------------------------------------------------------------------------


def _utc_iso(offset_sec: float = 0.0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=offset_sec)).isoformat()


def _seed_whitelist(db_path, epc="E28011606000020428B70001", plate="75B01234", active=1, synced_at=None):
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO cached_whitelist "
            "(epc_code, plate_number, vehicle_type, is_active, last_synced_at) VALUES (?, ?, ?, ?, ?)",
            (epc, plate, "coach_29", active, synced_at or _utc_iso()),
        )
        conn.commit()


def _buffer_event(db_path, event_uuid, epc="E28011606000020428B70001", plate="75B01234",
                  gate_type="in", decision="ALLOW_ENTRY"):
    now = _utc_iso()
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            "INSERT INTO buffered_events "
            "(event_uuid, gate_type, detected_plate, epc_code, device_code, event_time, "
            "offline_decision, synced, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)",
            (event_uuid, gate_type, plate, epc, "EDGE_IPC_01", now, decision, now),
        )
        conn.commit()


def _hmac_sig(key, ts, nonce, raw_body):
    digest = hmac.new(
        key.encode("utf-8"), f"{ts}.{nonce}.{raw_body}".encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"sha256={digest}"


class OfflineResolverPhase2Test(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.db_path = os.path.join(self._tmp.name, "gate_offline_cache.db")
        env_patcher = patch.dict(
            os.environ,
            {
                "OFFLINE_OPEN_MIN_INTERVAL_SEC": "30",
                "OFFLINE_RSSI_MIN_DBM": "-80",
                "OFFLINE_RETRY_BACKOFF_SECONDS": "30,60,120,300",
                "GATE_DEVICE_API_KEY": "unit-shared-key",
                "GATE_DEVICE_KEYS_JSON": "{}",
                "RELAY_DRY_RUN": "0",
            },
            clear=False,
        )
        env_patcher.start()
        self.addCleanup(env_patcher.stop)
        self.resolver = offline.EdgeOfflineResolver(db_path=self.db_path)
        _seed_whitelist(self.db_path)

    def _fetchall(self, sql, params=()):
        with closing(sqlite3.connect(self.db_path)) as conn:
            return conn.execute(sql, params).fetchall()

    def _resolve(self, **kwargs):
        kwargs.setdefault("epc_code", "E28011606000020428B70001")
        kwargs.setdefault("gate_type", "in")
        kwargs.setdefault("device_code", "RFID_IN_01")
        kwargs.setdefault("rssi", -60.0)
        return self.resolver.resolve_offline(**kwargs)

    # --- FR-P2-03 one-shot -------------------------------------------------

    def test_repeat_offline_scan_is_denied_once_and_does_not_buffer_or_reopen(self):
        first = self._resolve()
        self.assertEqual(first["action"], "OPEN_BARRIER")
        self.assertEqual(first["decision"], "ALLOW_ENTRY")
        self.assertEqual(first["plate_number"], "75B01234")

        second = self._resolve()
        self.assertEqual(second["action"], "DENY")
        self.assertEqual(second["decision"], "DENY_DUPLICATE_OPEN")
        self.assertNotEqual(second["event_uuid"], first["event_uuid"])
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 1)
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM offline_open_log")[0][0], 1)

        # Restart: one-shot state must persist in SQLite, not in process memory.
        restarted = offline.EdgeOfflineResolver(db_path=self.db_path)
        third = restarted.resolve_offline(
            epc_code="E28011606000020428B70001", gate_type="in",
            device_code="RFID_IN_01", rssi=-60.0,
        )
        self.assertEqual(third["decision"], "DENY_DUPLICATE_OPEN")
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 1)

        # After the interval, one more open is allowed (and buffered once).
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("UPDATE offline_open_log SET last_opened_at = ?", (time.time() - 31,))
            conn.commit()
        fourth = restarted.resolve_offline(
            epc_code="E28011606000020428B70001", gate_type="in",
            device_code="RFID_IN_01", rssi=-60.0,
        )
        self.assertEqual(fourth["action"], "OPEN_BARRIER")
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 2)

    def test_offline_open_min_interval_env_is_respected(self):
        with patch.dict(os.environ, {"OFFLINE_OPEN_MIN_INTERVAL_SEC": "60"}):
            self.assertEqual(self._resolve()["action"], "OPEN_BARRIER")
            with closing(sqlite3.connect(self.db_path)) as conn:
                conn.execute("UPDATE offline_open_log SET last_opened_at = ?", (time.time() - 45,))
                conn.commit()
            self.assertEqual(self._resolve()["decision"], "DENY_DUPLICATE_OPEN")
            with closing(sqlite3.connect(self.db_path)) as conn:
                conn.execute("UPDATE offline_open_log SET last_opened_at = ?", (time.time() - 61,))
                conn.commit()
            self.assertEqual(self._resolve()["action"], "OPEN_BARRIER")

    def test_missing_or_weak_rssi_denies_without_buffering(self):
        for weak in (None, -95.0, -80.001, float("nan")):
            res = self._resolve(rssi=weak)
            self.assertEqual(res["action"], "DENY", f"rssi={weak}")
            self.assertEqual(res["decision"], "DENY_WEAK_RSSI", f"rssi={weak}")

        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 0)
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM offline_open_log")[0][0], 0)

        # Boundary: exactly the threshold is accepted.
        allowed = self._resolve(rssi=-80.0)
        self.assertEqual(allowed["action"], "OPEN_BARRIER")

    def test_offline_rssi_threshold_env_is_respected(self):
        with patch.dict(os.environ, {"OFFLINE_RSSI_MIN_DBM": "-70"}):
            self.assertEqual(self._resolve(rssi=-75.0)["decision"], "DENY_WEAK_RSSI")
            self.assertEqual(self._resolve(rssi=-70.0)["action"], "OPEN_BARRIER")

    def test_epc_mismatch_never_falls_back_to_plate(self):
        res = self._resolve(epc_code="E28011606000020428B7FFFF", plate_number="75B01234")
        self.assertEqual(res["action"], "DENY")
        self.assertEqual(res["decision"], "DENY_UNKNOWN")
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 0)
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM offline_open_log")[0][0], 0)

    def test_without_epc_plate_fallback_still_works_and_is_one_shot(self):
        first = self._resolve(epc_code=None, plate_number="75B01234")
        self.assertEqual(first["action"], "OPEN_BARRIER")
        self.assertEqual(first["decision"], "ALLOW_ENTRY")
        second = self._resolve(epc_code=None, plate_number="75B01234")
        self.assertEqual(second["decision"], "DENY_DUPLICATE_OPEN")
        self.assertEqual(self._fetchall("SELECT COUNT(*) FROM buffered_events")[0][0], 1)

    # --- FR-P2-02 truthful sync + backoff ---------------------------------

    def test_partial_207_marks_only_explicit_synced_and_skipped_rows(self):
        u1, u2, u3 = "uuid-good", "uuid-skip", "uuid-error"
        for u in (u1, u2, u3):
            _buffer_event(self.db_path, u)
        body = {
            "status": "partial_success",
            "data": {
                "success": False,
                "synced_count": 1,
                "skipped_count": 1,
                "error_count": 1,
                "synced": [{"event_uuid": u1}],
                "skipped": [{"event_uuid": u2}],
                "errors": [{"event_uuid": u3, "error": "boom"}],
            },
        }
        calls = []

        def fake_post(url, data=None, headers=None, timeout=None):
            calls.append({"url": url, "data": data, "headers": headers})
            return _FakeResponse(207, body)

        with patch.object(offline.requests, "post", side_effect=fake_post):
            done, message = self.resolver.sync_pending_events("http://backend.test")

        self.assertEqual(done, 2)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["url"], "http://backend.test/api/v1/gate/sync-offline-events")
        flags = dict(self._fetchall("SELECT event_uuid, synced FROM buffered_events"))
        self.assertEqual(flags[u1], 1)
        self.assertEqual(flags[u2], 1)
        self.assertEqual(flags[u3], 0)
        self.assertEqual(self._fetchall("SELECT SUM(synced) FROM buffered_events")[0][0], 2)

        synced, retry_count, next_retry_at, last_error = self._fetchall(
            "SELECT synced, retry_count, next_retry_at, last_error "
            "FROM buffered_events WHERE event_uuid = ?", (u3,)
        )[0]
        self.assertEqual(synced, 0)
        self.assertEqual(retry_count, 1)
        self.assertIsNotNone(next_retry_at)
        self.assertIn("boom", last_error or "")
        self.assertGreaterEqual(
            (datetime.fromisoformat(next_retry_at) - datetime.now(timezone.utc)).total_seconds(), 25
        )

        # Before next_retry_at the failed row must NOT be resent; done rows are gone.
        with patch.object(offline.requests, "post", side_effect=AssertionError("must not resend before backoff")) as blocked:
            done_again, _ = self.resolver.sync_pending_events("http://backend.test")
        self.assertEqual(done_again, 0)
        self.assertFalse(blocked.called)

        # After the backoff window the failed row is retried alone and can succeed.
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                "UPDATE buffered_events SET next_retry_at = ? WHERE event_uuid = ?",
                (_utc_iso(-1), u3),
            )
            conn.commit()

        retried = []

        def retry_post(url, data=None, headers=None, timeout=None):
            retried.append([e["event_uuid"] for e in json.loads(data)["events"]])
            return _FakeResponse(200, {"status": "success", "data": {
                "synced": [{"event_uuid": u3}], "skipped": [], "errors": []
            }})

        with patch.object(offline.requests, "post", side_effect=retry_post):
            done3, _ = self.resolver.sync_pending_events("http://backend.test")
        self.assertEqual(done3, 1)
        self.assertEqual(retried, [[u3]])
        self.assertEqual(self._fetchall("SELECT SUM(synced) FROM buffered_events")[0][0], 3)

    def test_200_with_row_missing_from_synced_and_skipped_is_not_marked_synced(self):
        u1, u2 = "uuid-confirmed", "uuid-omitted"
        _buffer_event(self.db_path, u1)
        _buffer_event(self.db_path, u2)
        body = {"status": "success", "data": {
            "synced": [{"event_uuid": u1}], "skipped": [], "errors": []
        }}
        with patch.object(offline.requests, "post", return_value=_FakeResponse(200, body)):
            done, _ = self.resolver.sync_pending_events("http://backend.test")
        self.assertEqual(done, 1)
        flags = dict(self._fetchall("SELECT event_uuid, synced FROM buffered_events"))
        self.assertEqual(flags[u1], 1)
        self.assertEqual(flags[u2], 0)
        row = self._fetchall(
            "SELECT retry_count, next_retry_at FROM buffered_events WHERE event_uuid = ?", (u2,)
        )[0]
        self.assertEqual(row[0], 1)
        self.assertIsNotNone(row[1])

    def test_http_5xx_keeps_rows_and_schedules_retry(self):
        _buffer_event(self.db_path, "uuid-http-error")
        with patch.object(offline.requests, "post", return_value=_FakeResponse(500, {"status": "error"})):
            done, message = self.resolver.sync_pending_events("http://backend.test")
        self.assertLess(done, 0)
        synced, retry_count, next_retry_at, last_error = self._fetchall(
            "SELECT synced, retry_count, next_retry_at, last_error FROM buffered_events"
        )[0]
        self.assertEqual(synced, 0)
        self.assertEqual(retry_count, 1)
        self.assertIsNotNone(next_retry_at)
        self.assertIn("500", last_error or "")

        with patch.object(offline.requests, "post", side_effect=AssertionError("must not resend before backoff")) as blocked:
            done_again, _ = self.resolver.sync_pending_events("http://backend.test")
        self.assertEqual(done_again, 0)
        self.assertFalse(blocked.called)

    def test_connection_error_keeps_rows_and_schedules_retry(self):
        _buffer_event(self.db_path, "uuid-conn-error")

        def boom(*args, **kwargs):
            raise requests.exceptions.ConnectionError("network down")

        with patch.object(offline.requests, "post", side_effect=boom):
            done, message = self.resolver.sync_pending_events("http://backend.test")
        self.assertLess(done, 0)
        synced, retry_count, next_retry_at = self._fetchall(
            "SELECT synced, retry_count, next_retry_at FROM buffered_events"
        )[0]
        self.assertEqual(synced, 0)
        self.assertEqual(retry_count, 1)
        self.assertIsNotNone(next_retry_at)

    def test_retry_backoff_grows_and_caps(self):
        u = "uuid-backoff"
        _buffer_event(self.db_path, u)
        with patch.object(offline.requests, "post", return_value=_FakeResponse(500, {"status": "error"})):
            for expected_delay in (30, 60, 120, 300, 300):
                before = datetime.now(timezone.utc)
                done, _ = self.resolver.sync_pending_events("http://backend.test")
                self.assertLess(done, 0)
                synced, retry_count, next_retry_at = self._fetchall(
                    "SELECT synced, retry_count, next_retry_at FROM buffered_events WHERE event_uuid = ?", (u,)
                )[0]
                self.assertEqual(synced, 0)
                delay = (datetime.fromisoformat(next_retry_at) - before).total_seconds()
                self.assertGreaterEqual(delay, expected_delay - 2)
                self.assertLessEqual(delay, expected_delay + 5)
                with closing(sqlite3.connect(self.db_path)) as conn:
                    conn.execute(
                        "UPDATE buffered_events SET next_retry_at = ? WHERE event_uuid = ?",
                        (_utc_iso(-1), u),
                    )
                    conn.commit()
        self.assertEqual(retry_count, 5)

    def test_init_db_migrates_legacy_buffered_events_and_creates_open_log(self):
        legacy_path = os.path.join(self._tmp.name, "legacy_cache.db")
        with closing(sqlite3.connect(legacy_path)) as conn:
            conn.execute(
                "CREATE TABLE cached_whitelist (epc_code TEXT PRIMARY KEY, plate_number TEXT, "
                "vehicle_type TEXT, is_active INTEGER DEFAULT 1, last_synced_at TEXT)"
            )
            conn.execute(
                "CREATE TABLE buffered_events (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "event_uuid TEXT UNIQUE, gate_type TEXT, detected_plate TEXT, epc_code TEXT, "
                "device_code TEXT, event_time TEXT, offline_decision TEXT, "
                "synced INTEGER DEFAULT 0, created_at TEXT)"
            )
            conn.commit()

        offline.EdgeOfflineResolver(db_path=legacy_path)
        offline.EdgeOfflineResolver(db_path=legacy_path)  # idempotent second init

        with closing(sqlite3.connect(legacy_path)) as conn:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(buffered_events)").fetchall()}
            tables = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()}
        self.assertTrue({"retry_count", "next_retry_at"} <= cols)
        self.assertIn("offline_open_log", tables)

    # --- FR-P2-08 client HMAC protocol ------------------------------------

    def test_auth_headers_use_nonce_per_device_key_and_never_static_key(self):
        with patch.dict(os.environ, {
            "GATE_DEVICE_API_KEY": "unit-shared-key",
            "GATE_DEVICE_KEYS_JSON": json.dumps({"RFID_IN_01": "device-in-key"}),
        }, clear=False):
            headers = self.resolver._auth_headers(device_code="RFID_IN_01", raw_body='{"a":1}')
            fallback = self.resolver._auth_headers(device_code="RFID_OUT_01", raw_body='{"a":2}')
            again = self.resolver._auth_headers(device_code="RFID_IN_01", raw_body='{"a":1}')

        self.assertNotIn("X-Gate-Api-Key", headers)
        self.assertNotIn("X-Gate-Api-Key", fallback)
        self.assertEqual(headers["X-Gate-Device-Code"], "RFID_IN_01")
        ts, nonce = headers["X-Gate-Timestamp"], headers["X-Gate-Nonce"]
        self.assertTrue(ts.isdigit())
        self.assertLessEqual(abs(int(ts) - int(time.time())), 30)
        self.assertRegex(nonce, r"^[0-9a-f]{32}$")
        self.assertEqual(
            headers["X-Gate-Signature"], _hmac_sig("device-in-key", ts, nonce, '{"a":1}')
        )
        self.assertEqual(
            fallback["X-Gate-Signature"],
            _hmac_sig("unit-shared-key", fallback["X-Gate-Timestamp"], fallback["X-Gate-Nonce"], '{"a":2}'),
        )

        # Nonce must be fresh for every request (replay protection).
        self.assertNotEqual(again["X-Gate-Nonce"], nonce)
        self.assertEqual(
            again["X-Gate-Signature"],
            _hmac_sig("device-in-key", again["X-Gate-Timestamp"], again["X-Gate-Nonce"], '{"a":1}'),
        )

    def test_auth_headers_fall_back_to_shared_key_on_bad_device_keys_json(self):
        with patch.dict(os.environ, {
            "GATE_DEVICE_API_KEY": "unit-shared-key",
            "GATE_DEVICE_KEYS_JSON": "{not-valid-json",
        }, clear=False):
            headers = self.resolver._auth_headers(device_code="RFID_IN_01", raw_body="")
        self.assertEqual(
            headers["X-Gate-Signature"],
            _hmac_sig("unit-shared-key", headers["X-Gate-Timestamp"], headers["X-Gate-Nonce"], ""),
        )
        self.assertNotIn("X-Gate-Api-Key", headers)

    def test_auth_headers_omit_signature_when_no_key_is_configured(self):
        with patch.dict(os.environ, {
            "GATE_DEVICE_API_KEY": "",
            "GATE_DEVICE_KEYS_JSON": "{}",
        }, clear=False):
            headers = self.resolver._auth_headers(device_code="RFID_IN_01", raw_body="")
        self.assertNotIn("X-Gate-Signature", headers)
        self.assertNotIn("X-Gate-Api-Key", headers)

    def test_sync_request_signs_raw_body_with_fresh_nonce_and_no_static_key(self):
        captured = []

        def fake_post(url, data=None, headers=None, timeout=None):
            captured.append({"data": data, "headers": headers})
            payload = json.loads(data)
            return _FakeResponse(200, {"status": "success", "data": {
                "synced": [{"event_uuid": e["event_uuid"]} for e in payload["events"]],
                "skipped": [], "errors": [],
            }})

        env = {
            "GATE_DEVICE_API_KEY": "unit-shared-key",
            "GATE_DEVICE_KEYS_JSON": json.dumps({"EDGE_IPC_01": "edge-ipc-unit-key"}),
        }
        with patch.dict(os.environ, env, clear=False), patch.object(
            offline.requests, "post", side_effect=fake_post
        ):
            _buffer_event(self.db_path, "uuid-h1")
            self.resolver.sync_pending_events("http://backend.test")
            _buffer_event(self.db_path, "uuid-h2")
            self.resolver.sync_pending_events("http://backend.test")

        self.assertEqual(len(captured), 2)
        nonces = []
        for item in captured:
            headers = item["headers"]
            self.assertNotIn("X-Gate-Api-Key", headers)
            self.assertEqual(headers["X-Gate-Device-Code"], "EDGE_IPC_01")
            self.assertRegex(headers["X-Gate-Nonce"], r"^[0-9a-f]{32}$")
            nonces.append(headers["X-Gate-Nonce"])
            self.assertEqual(
                headers["X-Gate-Signature"],
                _hmac_sig("edge-ipc-unit-key", headers["X-Gate-Timestamp"], headers["X-Gate-Nonce"], item["data"]),
            )
        self.assertNotEqual(nonces[0], nonces[1])


class RfidBridgeOfflineRssiTest(unittest.TestCase):
    """Bridge -> resolver RSSI wiring proven end-to-end with a real SQLite temp DB."""

    EPC = "E28011606000020428B70001"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.db_path = os.path.join(self._tmp.name, "gate_offline_cache.db")
        env_patcher = patch.dict(
            os.environ,
            {
                "OFFLINE_OPEN_MIN_INTERVAL_SEC": "30",
                "OFFLINE_RSSI_MIN_DBM": "-80",
                "GATE_DEVICE_API_KEY": "unit-shared-key",
                "GATE_DEVICE_KEYS_JSON": "{}",
            },
            clear=False,
        )
        env_patcher.start()
        self.addCleanup(env_patcher.stop)
        self.resolver = offline.EdgeOfflineResolver(db_path=self.db_path)
        _seed_whitelist(self.db_path, epc=self.EPC, plate="75B01234")
        self.cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "in", "RFID_READER_CODE": "RFID_IN_01"})

    @staticmethod
    def _failing_post(url, data=None, headers=None, timeout=None):
        raise requests.exceptions.ConnectionError("network down")

    def _scan(self, rssi, relay_calls):
        def relay(gate_type, reason):
            relay_calls.append((gate_type, reason))
            return True, "COM13"

        return bridge.handle_rfid_scan(
            self.EPC,
            rssi=rssi,
            config=self.cfg,
            offline_resolver=self.resolver,
            http_post=self._failing_post,
            relay_trigger=relay,
        )

    def test_bridge_offline_weak_rssi_does_not_trigger_relay_or_buffer(self):
        relay_calls = []
        res = self._scan(-90.0, relay_calls)
        self.assertEqual(res["mode"], "offline_deny")
        self.assertFalse(res["barrier_triggered_locally"])
        self.assertEqual(relay_calls, [])
        with closing(sqlite3.connect(self.db_path)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM buffered_events").fetchone()[0], 0)

    def test_bridge_offline_valid_rssi_opens_once_then_duplicate_is_denied(self):
        relay_calls = []
        first = self._scan(-58.0, relay_calls)
        self.assertEqual(first["mode"], "offline_open")
        self.assertTrue(first["barrier_triggered_locally"])
        self.assertEqual(len(relay_calls), 1)

        second = self._scan(-58.0, relay_calls)
        self.assertEqual(second["mode"], "offline_deny")
        self.assertFalse(second["barrier_triggered_locally"])
        self.assertEqual(len(relay_calls), 1)
        with closing(sqlite3.connect(self.db_path)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM buffered_events").fetchone()[0], 1)


class RfidBridgeRelayOffSafetyTest(unittest.TestCase):
    """FR-P2-01.4: direct relay fallback must always attempt OFF (finally + retry)."""

    PORT = "COM13"

    def setUp(self):
        patcher = patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        bridge._RELAY_ENERGIZED_PORTS.discard(self.PORT)
        self.addCleanup(bridge._RELAY_ENERGIZED_PORTS.discard, self.PORT)

    def _serial_cls(self, created, *, fail_on=None, off_fail=False):
        class FakeSerial:
            def __init__(self, *args, **kwargs):
                self.args = args
                self.writes = []
                self.closed = False
                created.append(self)

            def write(self, data):
                self.writes.append(data)
                if fail_on is not None and data == fail_on:
                    raise OSError("write failed for ON")
                if off_fail and data == bridge.RELAY_CMD_OFF:
                    raise OSError("write failed for OFF")
                return len(data)

            def flush(self):
                return None

            def close(self):
                self.closed = True

        return FakeSerial

    def test_trigger_barrier_relay_sends_on_then_off_and_clears_energized(self):
        created = []
        with patch.object(bridge.serial, "Serial", side_effect=self._serial_cls(created)), \
                patch.object(bridge.time, "sleep") as sleep_mock:
            ok = bridge.trigger_barrier_relay(self.PORT, settle_sec=0.05)

        self.assertTrue(ok)
        self.assertEqual(created[0].writes, [bridge.RELAY_CMD_ON, bridge.RELAY_CMD_OFF])
        self.assertTrue(created[0].closed)
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertNotIn(self.PORT, bridge.get_energized_relays())

    def test_trigger_barrier_relay_sends_off_when_on_write_raises(self):
        created = []
        with patch.object(
            bridge.serial, "Serial", side_effect=self._serial_cls(created, fail_on=bridge.RELAY_CMD_ON)
        ), patch.object(bridge.time, "sleep"):
            ok = bridge.trigger_barrier_relay(self.PORT)

        self.assertFalse(ok)
        self.assertEqual(created[0].writes[0], bridge.RELAY_CMD_ON)
        self.assertIn(bridge.RELAY_CMD_OFF, created[0].writes)
        self.assertTrue(created[0].closed)
        self.assertNotIn(self.PORT, bridge.get_energized_relays())

    def test_trigger_barrier_relay_sends_off_when_sleep_raises(self):
        created = []
        sleep_calls = {"n": 0}

        def flaky_sleep(seconds):
            sleep_calls["n"] += 1
            if sleep_calls["n"] == 1:
                raise RuntimeError("sleep interrupted")

        with (
            patch.object(bridge.serial, "Serial", side_effect=self._serial_cls(created)),
            patch.object(bridge.time, "sleep", side_effect=flaky_sleep),
        ):
            ok = bridge.trigger_barrier_relay(self.PORT)

        self.assertFalse(ok)
        self.assertEqual(created[0].writes, [bridge.RELAY_CMD_ON, bridge.RELAY_CMD_OFF])
        self.assertNotIn(self.PORT, bridge.get_energized_relays())

    def test_trigger_barrier_relay_retries_off_and_keeps_energized_when_off_fails(self):
        created = []
        with patch.object(
            bridge.serial, "Serial", side_effect=self._serial_cls(created, off_fail=True)
        ), patch.object(bridge.time, "sleep"):
            ok = bridge.trigger_barrier_relay(self.PORT)

        self.assertFalse(ok)
        self.assertEqual(created[0].writes.count(bridge.RELAY_CMD_ON), 1)
        self.assertEqual(created[0].writes.count(bridge.RELAY_CMD_OFF), 3)
        self.assertIn(self.PORT, bridge.get_energized_relays())

        # Next attempt / shutdown retries OFF and clears the energized flag on success.
        healed = []
        with (
            patch.object(bridge.serial, "Serial", side_effect=self._serial_cls(healed)),
            patch.object(bridge.time, "sleep"),
        ):
            all_ok = bridge.safe_deenergize_all()
        self.assertTrue(all_ok)
        self.assertNotIn(self.PORT, bridge.get_energized_relays())
        self.assertEqual(healed[0].writes, [bridge.RELAY_CMD_OFF])

    def test_trigger_barrier_relay_dry_run_does_not_touch_serial(self):
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "1"}), patch.object(
            bridge.serial, "Serial", side_effect=AssertionError("serial must not open in dry run")
        ):
            self.assertTrue(bridge.trigger_barrier_relay(self.PORT))


if __name__ == "__main__":
    unittest.main()
