#!/usr/bin/env python3
"""
Tests for scripts/rfid_acceptance_check.py — nghiệm thu tại chỗ đầu đọc S130L.

Kiểm tra: đối chiếu vùng tần số/công suất với giới hạn pháp lý VN, sinh biên bản
JSON/Markdown, và chạy end-to-end với simulator TCP (cả nhánh ĐẠT và KHÔNG ĐẠT).
"""

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
SIMULATORS_DIR = ROOT_DIR / "simulators"
for p in (str(SCRIPTS_DIR), str(SIMULATORS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import rfid_acceptance_check as acc
import rfid_hardware_bridge as bridge
from rfid_tcp_simulator import RfidTcpSimulatorServer, serve_s130l_commands


class AcceptanceReportTest(unittest.TestCase):
    def test_report_marks_all_passed_only_when_every_step_passes(self):
        report = acc.AcceptanceReport("127.0.0.1", 9090)
        self.assertFalse(report.all_passed)  # chưa có bước nào

        report.add("Bước 1", True, "ok")
        self.assertTrue(report.all_passed)

        report.add("Bước 2", False, "hỏng")
        self.assertFalse(report.all_passed)

    def test_report_serializes_to_json_and_markdown(self):
        report = acc.AcceptanceReport("192.168.1.190", 9090)
        report.add("Đọc vùng tần số", True, "Mã vùng 3 phủ dải VN", "region=3")
        report.add("Đọc công suất phát", False, "30 dBm vượt trần 20 dBm", "ant1=30")
        report.tags = [{"epc": "E28011606000020428B70001", "rssi": -58.0, "count": 3}]
        report.raw_frames = ["[tag_upload] RX AA120000"]

        payload = report.to_dict()
        self.assertEqual(payload["host"], "192.168.1.190")
        self.assertFalse(payload["all_passed"])
        self.assertEqual(len(payload["steps"]), 2)
        self.assertEqual(payload["tags"][0]["epc"], "E28011606000020428B70001")
        json.dumps(payload)  # phải serialize được

        markdown = report.to_markdown()
        self.assertIn("KHÔNG ĐẠT", markdown)
        self.assertIn("E28011606000020428B70001", markdown)
        self.assertIn("AA120000", markdown)
        self.assertIn("| 1 | Đọc vùng tần số | ✅ ĐẠT |", markdown)

    def test_markdown_escapes_pipe_in_detail(self):
        report = acc.AcceptanceReport("127.0.0.1", 9090)
        report.add("Bước", True, "a | b")
        self.assertIn("a \\| b", report.to_markdown())


class AcceptanceStepsTest(unittest.TestCase):
    def _run_against_simulator(self, region: int, power: int, seconds: float = 1.5):
        epc = "E28011606000020428B70001"

        def on_client(conn, _idx):
            serve_s130l_commands(
                conn, epc, rssi=-58, interval=0.2, region=region, power_dbm=power
            )

        srv = RfidTcpSimulatorServer(on_client=on_client)
        port = srv.start()
        report = acc.AcceptanceReport("127.0.0.1", port)
        transport = bridge.TcpTransport("127.0.0.1", port, connect_timeout=1.0, read_timeout=0.2)
        driver = bridge.S130LDriver(active_mode=True)
        try:
            transport.connect()
            acc.step_reader_info(report, transport)
            acc.step_rf_band(report, transport)
            acc.step_power(report, transport, 9.0)
            acc.step_read_tags(report, transport, driver, seconds)
        finally:
            transport.close()
            srv.stop()
        return report

    def test_acceptance_passes_with_compliant_region_and_power(self):
        report = self._run_against_simulator(region=18, power=20)
        self.assertTrue(report.all_passed, [s for s in report.steps if not s["passed"]])
        self.assertEqual(len(report.tags), 1)
        self.assertEqual(report.tags[0]["rssi"], -58.0)
        self.assertTrue(report.raw_frames)

    def test_acceptance_fails_when_region_does_not_cover_vn_band(self):
        report = self._run_against_simulator(region=0, power=20)
        self.assertFalse(report.all_passed)
        failed = {step["step"] for step in report.steps if not step["passed"]}
        self.assertEqual(failed, {"Đọc vùng tần số"})

    def test_acceptance_fails_when_power_exceeds_erp_limit(self):
        report = self._run_against_simulator(region=18, power=30)
        self.assertFalse(report.all_passed)
        failed = {step["step"] for step in report.steps if not step["passed"]}
        self.assertEqual(failed, {"Đọc công suất phát"})

    def test_acceptance_fails_when_no_tag_is_read(self):
        srv = RfidTcpSimulatorServer(on_client=lambda conn, _idx: time.sleep(1.0))
        port = srv.start()
        report = acc.AcceptanceReport("127.0.0.1", port)
        transport = bridge.TcpTransport("127.0.0.1", port, connect_timeout=1.0, read_timeout=0.2)
        try:
            transport.connect()
            acc.step_read_tags(report, transport, bridge.S130LDriver(), 0.6)
        finally:
            transport.close()
            srv.stop()
        self.assertFalse(report.all_passed)
        self.assertEqual(report.steps[-1]["step"], "Đọc thẻ thật")
        self.assertFalse(report.steps[-1]["passed"])

    def test_tcp_connect_step_reports_failure_on_closed_port(self):
        report = acc.AcceptanceReport("127.0.0.1", 1)
        self.assertFalse(acc.step_tcp_connect(report, "127.0.0.1", 1, 0.5))
        self.assertFalse(report.all_passed)


class AcceptanceCliTest(unittest.TestCase):
    def test_finish_writes_json_and_markdown_and_returns_exit_code(self):
        class _Args:
            out = ""

        with tempfile.TemporaryDirectory() as tmp:
            _Args.out = str(Path(tmp) / "bien-ban")
            report = acc.AcceptanceReport("127.0.0.1", 9090)
            report.add("Bước 1", True, "ok")

            code = acc._finish(report, _Args)
            self.assertEqual(code, 0)

            json_path = Path(tmp) / "bien-ban.json"
            md_path = Path(tmp) / "bien-ban.md"
            self.assertTrue(json_path.exists())
            self.assertTrue(md_path.exists())

            data = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertTrue(data["all_passed"])
            self.assertIn("ĐẠT", md_path.read_text(encoding="utf-8"))

            # Nhánh thất bại -> exit code 1
            report.add("Bước 2", False, "hỏng")
            self.assertEqual(acc._finish(report, _Args), 1)


if __name__ == "__main__":
    unittest.main()
