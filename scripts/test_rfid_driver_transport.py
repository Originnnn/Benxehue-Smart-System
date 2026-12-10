#!/usr/bin/env python3
"""
Unit & TCP Simulator integration tests for ReaderDriver, PK101USerialDriver,
SerialTransport, TcpTransport, and null RSSI handling.
"""

import json
import sys
import time
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
SIMULATORS_DIR = ROOT_DIR / "simulators"
for p in (str(SCRIPTS_DIR), str(SIMULATORS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import rfid_hardware_bridge as bridge
from rfid_tcp_simulator import RfidTcpSimulatorServer, build_a0_frame


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.content = json.dumps(payload).encode("utf-8")

    def json(self):
        return self._payload


class _FakeHmacResolver:
    def _auth_headers(self, device_code: str, raw_body: str = ""):
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Gate-Device-Code": device_code,
            "X-Gate-Signature": "sha256=dummy",
        }


class RfidDriverAndTransportTest(unittest.TestCase):
    def test_create_driver_defaults_to_pk101u_and_rejects_unknown(self):
        drv = bridge.create_driver(None)
        self.assertIsInstance(drv, bridge.PK101USerialDriver)
        self.assertEqual(drv.name, "pk101u")

        with self.assertRaises(ValueError):
            bridge.create_driver("unknown_driver")

    def test_pk101u_driver_returns_rfid_read_events_without_rssi(self):
        drv = bridge.PK101USerialDriver()
        epc = "E28011606000020428B70001"
        raw = build_a0_frame(epc)

        events = drv.parse_bytes(raw)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].epc, epc)
        self.assertIsNone(events[0].rssi)
        self.assertEqual(events[0].raw, raw)

        # Corrupted bytes -> empty list
        self.assertEqual(drv.parse_bytes(b"\xff\x00\xab\xcd"), [])

    def test_handle_rfid_scan_sends_null_rssi_preserves_hmac_and_tracks_stats(self):
        captured = {}

        def fake_post(url, data=None, headers=None, timeout=None):
            captured["raw_body"] = data
            captured["body"] = json.loads(data)
            captured["headers"] = headers
            return _FakeResponse(201, {"status": "success", "action": "recorded", "data": {"plate_number": "75B01234"}})

        cfg = bridge.load_bridge_config({"RFID_GATE_TYPE": "in", "RFID_READER_CODE": "RFID_IN_01"})
        stats = {"no_rssi_events": 0}
        res = bridge.handle_rfid_scan(
            "E28011606000020428B70001",
            rssi=None,
            config=cfg,
            offline_resolver=_FakeHmacResolver(),
            http_post=fake_post,
            stats=stats,
        )

        self.assertEqual(res["mode"], "online")
        self.assertIsNone(captured["body"]["rssi"])
        self.assertIn('"rssi": null', captured["raw_body"])
        self.assertEqual(captured["headers"]["X-Gate-Signature"], "sha256=dummy")
        self.assertEqual(stats["no_rssi_events"], 1)

    def test_tcp_transport_reads_sample_and_ignores_corrupted_frames(self):
        epc1 = "E28011606000020428B70011"
        epc2 = "E28011606000020428B70012"

        def on_client(conn, _idx):
            conn.sendall(build_a0_frame(epc1))
            time.sleep(0.05)
            conn.sendall(b"\x01\x02BAD_FRAME\x03")
            time.sleep(0.05)
            conn.sendall(f"{epc2}\r\n".encode("ascii"))
            time.sleep(0.1)

        srv = RfidTcpSimulatorServer(on_client=on_client)
        port = srv.start()
        try:
            transport = bridge.TcpTransport("127.0.0.1", port, connect_timeout=1.0, read_timeout=0.1)
            driver = bridge.create_driver("pk101u")
            transport.connect()

            parsed_epcs = []
            deadline = time.time() + 2.0
            while time.time() < deadline and len(parsed_epcs) < 2:
                try:
                    chunk = transport.read_available()
                except ConnectionError:
                    break
                if chunk:
                    for ev in driver.parse_bytes(chunk):
                        parsed_epcs.append(ev.epc)
                        self.assertIsNone(ev.rssi)
                time.sleep(0.02)

            transport.close()
            self.assertEqual(parsed_epcs, [epc1, epc2])
        finally:
            srv.stop()

    def test_tcp_transport_reconnects_after_disconnect_and_applies_backoff(self):
        epc_after_reconnect = "E28011606000020428B70099"

        def on_client(conn, idx):
            if idx == 1:
                # Simulate abrupt disconnect on first connection
                return
            conn.sendall(build_a0_frame(epc_after_reconnect))
            time.sleep(0.1)

        srv = RfidTcpSimulatorServer(on_client=on_client)
        port = srv.start()
        try:
            transport = bridge.TcpTransport(
                "127.0.0.1",
                port,
                connect_timeout=1.0,
                read_timeout=0.1,
                backoff_initial=0.05,
                backoff_max=0.2,
            )
            driver = bridge.create_driver("pk101u")
            transport.connect()

            # First read detects peer close -> raises ConnectionError
            with self.assertRaises(ConnectionError):
                for _ in range(10):
                    transport.read_available()
                    time.sleep(0.02)

            self.assertFalse(transport.is_connected)
            self.assertEqual(transport.next_backoff_delay(), 0.05)
            self.assertEqual(transport.next_backoff_delay(), 0.1)

            # Reconnect and receive frame on second connection
            transport.connect()
            received = []
            deadline = time.time() + 1.5
            while time.time() < deadline and not received:
                chunk = transport.read_available()
                if chunk:
                    received.extend(ev.epc for ev in driver.parse_bytes(chunk))
                time.sleep(0.02)

            transport.close()
            self.assertEqual(received, [epc_after_reconnect])
            self.assertGreaterEqual(srv.connection_count, 2)
        finally:
            srv.stop()


if __name__ == "__main__":
    unittest.main()
