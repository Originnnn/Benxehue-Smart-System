#!/usr/bin/env python3
"""
Unit & TCP Simulator integration tests for ReaderDriver (S130L + PK-101U legacy),
SerialTransport, TcpTransport, RSSI extraction and CRC validation.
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
from rfid_tcp_simulator import (
    RfidTcpSimulatorServer,
    build_a0_frame,
    build_hopeland_frame,
    build_s130l_tag_frame,
    crc16_buydata,
)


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
    def test_create_driver_defaults_to_s130l_and_rejects_unknown(self):
        drv = bridge.create_driver(None)
        self.assertIsInstance(drv, bridge.S130LDriver)
        self.assertEqual(drv.name, "s130l")

        legacy = bridge.create_driver("pk101u")
        self.assertIsInstance(legacy, bridge.PK101USerialDriver)

        with self.assertRaises(ValueError):
            bridge.create_driver("unknown_driver")

    def test_crc16_buydata_matches_hopeland_reference(self):
        # Giá trị chuẩn CRC-16/BUYPASS cho "123456789"
        self.assertEqual(crc16_buydata(b"123456789"), 0xFEE8)
        self.assertEqual(bridge.crc16_buydata(b"123456789"), 0xFEE8)

    def test_bridge_config_defaults_to_tcp_transport_for_s130l(self):
        # S130L bản đang dùng là biến thể TCP/IP (RJ45) -> mặc định phải là tcp.
        cfg = bridge.load_bridge_config({})
        self.assertEqual(cfg["rfid_driver"], "s130l")
        self.assertEqual(cfg["rfid_transport"], "tcp")
        self.assertEqual(cfg["rfid_tcp_port"], 9090)
        self.assertIsInstance(bridge.create_transport(cfg), bridge.TcpTransport)

        # Vẫn cho phép quay lại bản RS232/RS485 khi cần.
        serial_cfg = bridge.load_bridge_config({"RFID_TRANSPORT": "serial"})
        self.assertEqual(serial_cfg["rfid_transport"], "serial")
        self.assertIsInstance(bridge.create_transport(serial_cfg), bridge.SerialTransport)

    def test_reader_code_defaults_match_gate_readers_table(self):
        # VehicleAndRfidSeeder + GateMonitorService::buildHardwareSnapshot dùng RFID_IN_01/RFID_OUT_01.
        # Lệch mã -> GateReader::updateOrCreate tạo bản ghi rác và dashboard báo offline.
        self.assertEqual(bridge.load_bridge_config({})["reader_code"], "RFID_IN_01")
        self.assertEqual(
            bridge.load_bridge_config({"RFID_GATE_TYPE": "out"})["reader_code"], "RFID_OUT_01"
        )

    def test_edge_env_parses_laravel_dotenv_without_overriding(self):
        import os
        import tempfile

        import edge_env

        with tempfile.TemporaryDirectory() as tmp:
            env_path = os.path.join(tmp, ".env")
            with open(env_path, "w", encoding="utf-8") as handle:
                handle.write(
                    "# comment\n"
                    "GATE_DEVICE_API_KEY=secret-from-file\n"
                    'GATE_BARRIER_RELAY_TOKEN="quoted-token"\n'
                    "export RELAY_HTTP_PORT=8787\n"
                    "EMPTY_VALUE=\n"
                    "MALFORMED_LINE\n"
                )
            parsed = edge_env.parse_env_file(env_path)
            self.assertEqual(parsed["GATE_DEVICE_API_KEY"], "secret-from-file")
            self.assertEqual(parsed["GATE_BARRIER_RELAY_TOKEN"], "quoted-token")
            self.assertEqual(parsed["RELAY_HTTP_PORT"], "8787")
            self.assertEqual(parsed["EMPTY_VALUE"], "")
            self.assertNotIn("MALFORMED_LINE", parsed)

            # Biến đã có trong os.environ phải được giữ nguyên (NSSM ưu tiên).
            os.environ["GATE_DEVICE_API_KEY"] = "from-nssm"
            try:
                for key, value in parsed.items():
                    if key not in os.environ:
                        os.environ[key] = value
                self.assertEqual(os.environ["GATE_DEVICE_API_KEY"], "from-nssm")
            finally:
                os.environ.pop("GATE_DEVICE_API_KEY", None)
                os.environ.pop("GATE_BARRIER_RELAY_TOKEN", None)
                os.environ.pop("RELAY_HTTP_PORT", None)
                os.environ.pop("EMPTY_VALUE", None)

    def test_edge_env_returns_none_when_no_env_file(self):
        import edge_env

        original = edge_env.candidate_env_paths
        edge_env.candidate_env_paths = lambda: ["C:/definitely/not/here/.env"]
        try:
            self.assertIsNone(edge_env.load_dotenv())
        finally:
            edge_env.candidate_env_paths = original

    def test_s130l_driver_extracts_epc_and_rssi_from_hopeland_frame(self):
        drv = bridge.S130LDriver()
        epc = "E28011606000020428B70001"
        raw = build_s130l_tag_frame(epc, rssi=-55)

        events = drv.parse_bytes(raw)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].epc, epc)
        self.assertEqual(events[0].rssi, -55.0)

    def test_s130l_driver_decodes_negative_rssi_and_tid(self):
        drv = bridge.S130LDriver()
        epc = "E28011606000020428B70002"
        raw = build_s130l_tag_frame(epc, rssi=-72, tid_hex="E280110520007001")

        events = drv.parse_bytes(raw)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].epc, epc)
        self.assertEqual(events[0].rssi, -72.0)

    def test_s130l_driver_rejects_frame_with_bad_crc(self):
        drv = bridge.S130LDriver()
        raw = bytearray(build_s130l_tag_frame("E28011606000020428B70003", rssi=-50))
        raw[-1] ^= 0xFF  # phá CRC
        self.assertEqual(drv.parse_bytes(bytes(raw)), [])

    def test_s130l_driver_handles_split_and_concatenated_frames(self):
        drv = bridge.S130LDriver()
        epc1 = "E28011606000020428B70011"
        epc2 = "E28011606000020428B70012"
        frame1 = build_s130l_tag_frame(epc1, rssi=-40)
        frame2 = build_s130l_tag_frame(epc2, rssi=-60)

        # Khung bị cắt làm 2 lần đọc
        self.assertEqual(drv.parse_bytes(frame1[:6]), [])
        events = drv.parse_bytes(frame1[6:] + frame2)
        self.assertEqual([e.epc for e in events], [epc1, epc2])
        self.assertEqual([e.rssi for e in events], [-40.0, -60.0])

    def test_s130l_driver_ignores_non_tag_frames(self):
        drv = bridge.S130LDriver()
        # Phản hồi lệnh (mtype=0x02) không phải sự kiện thẻ
        self.assertEqual(drv.parse_bytes(build_hopeland_frame(0x02, 0x10, b"\x00")), [])

    def test_s130l_driver_decodes_sdk_pid01_impinj_rssi_and_extra_tlvs(self):
        # Kiểm chứng công thức ConvertRssi2dB từ Hopeland RFIDReaderAPI.dll v4.50
        self.assertEqual(bridge.hopeland_raw_rssi_to_dbm(0), -105.0)
        self.assertAlmostEqual(bridge.hopeland_raw_rssi_to_dbm(50), -66.94, places=2)
        self.assertAlmostEqual(bridge.hopeland_raw_rssi_to_dbm(70), -51.97, places=2)

        drv = bridge.S130LDriver()
        epc = "E28011606000020428B70009"
        # Khung chứa nhiều TLV xen trước pid=0x01 (Result 1B, UTC 8B, Frequency 4B, Phase 1B)
        epc_bytes = bytes.fromhex(epc)
        payload = (
            len(epc_bytes).to_bytes(2, "big")
            + epc_bytes
            + b"\x30\x00\x01"
            + bytes([0x02, 0x00])                      # Result = 0 (1B)
            + bytes([0x07]) + bytes(8)                 # UTC (8B)
            + bytes([0x08, 0x00, 0x0E, 0x0D, 0x9E])    # Frequency (4B)
            + bytes([0x0A, 0x20])                      # Phase (1B)
            + bytes([0x01, 50])                        # Raw Impinj RSSI = 50 -> -66.94 dBm
        )
        events = drv.parse_bytes(build_hopeland_frame(0x12, 0x00, payload))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].epc, epc)
        self.assertAlmostEqual(events[0].rssi, -66.94, places=2)

        # Nếu có cả pid=0x01 và pid=0x11 (signed dBm trực tiếp), ưu tiên pid=0x11
        payload_both = payload + bytes([0x11, 0xC4])   # 0xC4 = -60 dBm
        events_both = drv.parse_bytes(build_hopeland_frame(0x12, 0x00, payload_both))
        self.assertEqual(events_both[0].rssi, -60.0)

    def test_s130l_answer_mode_emits_read_epc_command(self):
        drv = bridge.S130LDriver(active_mode=False)
        cmd = drv.start_command()
        self.assertIsNotNone(cmd)
        # Khớp từng byte với Frame_0010_10("1|1") của SDK Hopeland: AA 02 10 00 02 01 01 71 AD
        self.assertEqual(cmd, bytes.fromhex("AA02100002010171AD"))
        # Bitmask ăng-ten: 2 ăng-ten -> 0x03, 4 ăng-ten -> 0x0F
        self.assertEqual(bridge.S130LDriver(active_mode=False, antennas=2).start_command()[5], 0x03)
        self.assertEqual(bridge.S130LDriver(active_mode=False, antennas=4).start_command()[5], 0x0F)
        # Active Mode không gửi lệnh
        self.assertIsNone(bridge.S130LDriver(active_mode=True).start_command())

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

    def test_handle_rfid_scan_forwards_rssi_and_preserves_hmac(self):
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
            rssi=-58.0,
            config=cfg,
            offline_resolver=_FakeHmacResolver(),
            http_post=fake_post,
            stats=stats,
        )

        self.assertEqual(res["mode"], "online")
        self.assertEqual(captured["body"]["rssi"], -58.0)
        self.assertEqual(captured["headers"]["X-Gate-Signature"], "sha256=dummy")
        self.assertEqual(stats["no_rssi_events"], 0)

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

    def test_tcp_transport_reads_s130l_frames_and_ignores_corrupted_frames(self):
        epc1 = "E28011606000020428B70011"
        epc2 = "E28011606000020428B70012"

        def on_client(conn, _idx):
            conn.sendall(build_s130l_tag_frame(epc1, rssi=-45))
            time.sleep(0.05)
            conn.sendall(b"\x01\x02BAD_FRAME\x03")
            time.sleep(0.05)
            conn.sendall(build_s130l_tag_frame(epc2, rssi=-65))
            time.sleep(0.1)

        srv = RfidTcpSimulatorServer(on_client=on_client)
        port = srv.start()
        try:
            transport = bridge.TcpTransport("127.0.0.1", port, connect_timeout=1.0, read_timeout=0.1)
            driver = bridge.create_driver("s130l")
            transport.connect()

            parsed = []
            deadline = time.time() + 2.0
            while time.time() < deadline and len(parsed) < 2:
                try:
                    chunk = transport.read_available()
                except ConnectionError:
                    break
                if chunk:
                    parsed.extend(driver.parse_bytes(chunk))
                time.sleep(0.02)

            transport.close()
            self.assertEqual([e.epc for e in parsed], [epc1, epc2])
            self.assertEqual([e.rssi for e in parsed], [-45.0, -65.0])
        finally:
            srv.stop()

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

    def test_max_conducted_power_respects_vn_erp_limit(self):
        # 500 mW ERP = 26.99 dBm ERP; ăng-ten 9 dBi = 6.85 dBd -> 20 dBm conducted.
        self.assertEqual(bridge.max_conducted_power_dbm(9.0), 20)
        self.assertEqual(bridge.max_conducted_power_dbm(6.0), 23)
        # Ăng-ten gain càng cao thì công suất conducted cho phép càng thấp.
        self.assertLess(
            bridge.max_conducted_power_dbm(12.0),
            bridge.max_conducted_power_dbm(6.0),
        )

    def test_rf_profile_rejects_power_above_legal_cap(self):
        with self.assertRaises(ValueError) as ctx:
            bridge.RfProfile(region=0, power_dbm=30).validate()
        self.assertIn("vượt giới hạn pháp lý", str(ctx.exception))

        with self.assertRaises(ValueError):
            bridge.RfProfile(region=0, power_dbm=5).validate()  # dưới dải phần cứng

        # 20 dBm với ăng-ten 9 dBi + vùng VIE (18: 920–923 MHz) là hợp lệ hoàn toàn
        self.assertEqual(bridge.RfProfile(region=18, power_dbm=20).validate(), [])

    def test_rf_profile_warns_when_region_does_not_cover_vn_band(self):
        # Chỉ các vùng nằm hoàn toàn trong 918–923 MHz (như 18 = VIE 920–923) mới đạt hợp quy VN.
        self.assertTrue(bridge.region_covers_vn_band(18))   # VIE 920–923
        self.assertFalse(bridge.region_covers_vn_band(0))   # GB1 920–925 (vượt 923)
        self.assertFalse(bridge.region_covers_vn_band(3))   # FCC 902–928 (phát ngoài 918–923)
        self.assertFalse(bridge.region_covers_vn_band(4))   # ETSI 866–868

        warnings = bridge.RfProfile(region=0, power_dbm=20).validate()
        self.assertEqual(len(warnings), 1)
        self.assertIn("KHÔNG nằm trong dải hợp quy VN", warnings[0])

    def test_build_rf_profile_commands_are_valid_hopeland_frames(self):
        profile = bridge.RfProfile(region=18, power_dbm=20, antennas=2)
        commands = dict(bridge.build_rf_profile_commands(profile))

        self.assertEqual(
            set(commands),
            {"query_reader_info", "query_rf_band", "configure_rf_band", "configure_power", "query_power"},
        )
        for name, frame in commands.items():
            self.assertEqual(frame[0], 0xAA, name)
            self.assertEqual(
                bridge.crc16_buydata(frame[1:-2]),
                int.from_bytes(frame[-2:], "big"),
                f"CRC sai ở lệnh {name}",
            )

        # configure_rf_band: khớp từng byte với Frame_0010_03("18") của SDK: AA 02 03 00 01 12 3A 9C
        band = commands["configure_rf_band"]
        self.assertEqual(band, bytes.fromhex("AA02030001123A9C"))

        # configure_power: mtype=0x02, mid=0x01, payload = (ant, power) cho từng cổng
        power = commands["configure_power"]
        self.assertEqual((power[1], power[2]), (0x02, 0x01))
        self.assertEqual(power[5:9], bytes([1, 20, 2, 20]))

        # Với 1 ăng-ten 20 dBm: khớp Frame_0010_01("1,20") của SDK: AA 02 01 00 02 01 14 F6 28
        single_cmds = dict(bridge.build_rf_profile_commands(bridge.RfProfile(region=18, power_dbm=20, antennas=1)))
        self.assertEqual(single_cmds["configure_power"], bytes.fromhex("AA020100020114F628"))

        # Máy firmware chỉ có FCC (region=3) + khoá kênh Specified 36 (920.75 MHz) phải hợp quy VN (0 cảnh báo)
        fcc_locked = bridge.RfProfile(region=3, power_dbm=20, antennas=1, work_freq_channel=36)
        self.assertEqual(fcc_locked.validate(), [])
        locked_cmds = dict(bridge.build_rf_profile_commands(fcc_locked))
        self.assertEqual(locked_cmds["configure_work_freq"], bytes.fromhex("AA020500050001000124D600"))
        self.assertEqual(bridge.fcc_channel_to_mhz(36), 920.75)

    def test_load_rf_profile_is_opt_in_and_reads_env(self):
        self.assertIsNone(bridge.load_rf_profile({}))

        profile = bridge.load_rf_profile(
            {
                "RFID_S130L_CONFIGURE_RF": "1",
                "RFID_S130L_RF_REGION": "18",
                "RFID_S130L_POWER_DBM": "20",
                "RFID_S130L_ANTENNA_GAIN_DBI": "9",
                "RFID_S130L_ANTENNAS": "2",
            }
        )
        self.assertIsNotNone(profile)
        self.assertEqual(profile.region, 18)
        self.assertEqual(profile.power_dbm, 20)
        self.assertEqual(profile.antennas, 2)
        self.assertEqual(profile.legal_power_cap_dbm, 20)

        with self.assertRaises(ValueError):
            bridge.load_rf_profile({"RFID_S130L_CONFIGURE_RF": "1", "RFID_S130L_POWER_DBM": "30"})

    def test_apply_rf_profile_writes_commands_only_when_enabled(self):
        class _Recorder:
            def __init__(self):
                self.written = []

            def write(self, data):
                self.written.append(data)

        recorder = _Recorder()
        cfg_off = bridge.load_bridge_config({})
        self.assertFalse(bridge.apply_rf_profile(recorder, cfg_off))
        self.assertEqual(recorder.written, [])

        cfg_on = bridge.load_bridge_config(
            {"RFID_S130L_CONFIGURE_RF": "1", "RFID_S130L_RF_REGION": "18", "RFID_S130L_POWER_DBM": "20"}
        )
        self.assertTrue(bridge.apply_rf_profile(recorder, cfg_on))
        self.assertEqual(len(recorder.written), 5)
        self.assertTrue(all(frame[0] == 0xAA for frame in recorder.written))

    def test_apply_rf_profile_never_raises_on_illegal_power(self):
        class _Recorder:
            def __init__(self):
                self.written = []

            def write(self, data):
                self.written.append(data)

        recorder = _Recorder()
        cfg = bridge.load_bridge_config(
            {"RFID_S130L_CONFIGURE_RF": "1", "RFID_S130L_POWER_DBM": "30"}
        )
        # Không raise, không gửi lệnh — bridge phải tiếp tục chạy.
        self.assertFalse(bridge.apply_rf_profile(recorder, cfg))
        self.assertEqual(recorder.written, [])

    def test_tcp_transport_reconnects_after_disconnect_and_applies_backoff(self):
        epc_after_reconnect = "E28011606000020428B70099"

        def on_client(conn, idx):
            if idx == 1:
                # Simulate abrupt disconnect on first connection
                return
            conn.sendall(build_s130l_tag_frame(epc_after_reconnect, rssi=-50))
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
            driver = bridge.create_driver("s130l")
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

    def test_send_backend_heartbeat_derives_url_signs_hmac_and_handles_failure(self):
        captured = {}

        def fake_post(url, data=None, headers=None, timeout=None):
            captured["url"] = url
            captured["body"] = json.loads(data)
            captured["headers"] = headers
            return _FakeResponse(200, {"status": "success", "action": "heartbeat"})

        cfg = bridge.load_bridge_config(
            {
                "LARAVEL_RFID_API_URL": "http://127.0.0.1:8000/api/v1/rfid/event",
                "RFID_GATE_TYPE": "in",
                "RFID_READER_CODE": "RFID_IN_01",
                "RFID_TCP_HOST": "192.168.1.116",
                "RFID_TCP_PORT": "9090",
                "RFID_S130L_ANTENNAS": "1",
            }
        )
        ok = bridge.send_backend_heartbeat(
            cfg, offline_resolver=_FakeHmacResolver(), http_post=fake_post
        )
        self.assertTrue(ok)
        self.assertEqual(captured["url"], "http://127.0.0.1:8000/api/v1/rfid/heartbeat")
        self.assertEqual(captured["body"]["reader_code"], "RFID_IN_01")
        self.assertEqual(captured["body"]["gate_type"], "in")
        self.assertEqual(captured["body"]["ip_address"], "192.168.1.116")
        self.assertEqual(captured["body"]["port"], 9090)
        self.assertEqual(captured["body"]["antenna_count"], 1)
        self.assertEqual(captured["headers"]["X-Gate-Signature"], "sha256=dummy")

        # Khi server mất mạng -> trả False, không raise exception
        def broken_post(*args, **kwargs):
            raise bridge.requests.exceptions.ConnectionError("offline")

        self.assertFalse(
            bridge.send_backend_heartbeat(
                cfg, offline_resolver=_FakeHmacResolver(), http_post=broken_post
            )
        )


if __name__ == "__main__":
    unittest.main()
