#!/usr/bin/env python3
"""
Characterization tests locking in current behavior of scripts/rfid_hardware_bridge.py
before refactoring to ReaderDriver + transports.
"""

import json
import sys
import unittest
from pathlib import Path
import requests

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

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

    def _auth_headers(self, device_code: str, raw_body: str = ""):
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Gate-Device-Code": device_code,
        }

    def resolve_offline(self, epc_code: str, gate_type: str, device_code: str):
        self.calls.append((epc_code, gate_type, device_code))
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


if __name__ == "__main__":
    unittest.main()
