#!/usr/bin/env python3
"""Unit tests for LCUS-2 (2-channel USB Type-C relay on shared COM port) in scripts/http_relay_server.py."""

import os
import sys
import threading
import time
import unittest
import contextlib
import io
import json
import signal
import urllib.request
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import http_relay_server as srv


class _RecordingSerial:
    def __init__(self, writes, port, baudrate, timeout=1):
        self.writes = writes
        self.port = port
        self.baudrate = baudrate

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def write(self, data):
        self.writes.append((self.port, bytes(data)))

    def flush(self):
        pass


class _ScriptedSerial:
    """Fake pyserial ghi lại mọi byte; `fail_write(data, call_index)` mô phỏng lỗi USB/COM."""

    def __init__(self, writes, fail_write=None):
        self.writes = writes
        self.fail_write = fail_write
        self.write_count = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def write(self, data):
        data = bytes(data)
        self.writes.append(data)
        self.write_count += 1
        if self.fail_write is not None and self.fail_write(data, self.write_count):
            raise OSError(f"scripted write failure #{self.write_count}")
        return len(data)

    def flush(self):
        pass

    def close(self):
        pass

    @property
    def in_waiting(self):
        return 0


def _scripted_serial(writes, fail_write=None):
    def factory(*args, **kwargs):
        return _ScriptedSerial(writes, fail_write=fail_write)

    return factory


ON_CH1 = srv.build_lcus_command(1, True)
OFF_CH1 = srv.build_lcus_command(1, False)
ON_CH2 = srv.build_lcus_command(2, True)
OFF_CH2 = srv.build_lcus_command(2, False)


class Lcus2HttpRelayServerTest(unittest.TestCase):
    def test_build_lcus_command_matches_channel_1_and_2_checksums(self):
        self.assertEqual(srv.build_lcus_command(1, True), b"\xA0\x01\x01\xA2")
        self.assertEqual(srv.build_lcus_command(1, False), b"\xA0\x01\x00\xA1")
        self.assertEqual(srv.build_lcus_command(2, True), b"\xA0\x02\x01\xA3")
        self.assertEqual(srv.build_lcus_command(2, False), b"\xA0\x02\x00\xA2")

        with self.assertRaises(ValueError):
            srv.build_lcus_command(0, True)
        with self.assertRaises(ValueError):
            srv.build_lcus_command(9, True)

    def test_lcus2_shared_com_port_dispatches_ch1_for_in_and_ch2_for_out(self):
        writes = []

        def fake_serial(port, baudrate, timeout=1):
            return _RecordingSerial(writes, port, baudrate, timeout)

        ctrl = srv.RelayController(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            pulse_sec=0.05,
        )
        self.assertEqual(ctrl.in_channel, 1)
        self.assertEqual(ctrl.out_channel, 2)

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=fake_serial), \
             patch.object(srv.time, "sleep"):
            code_in, body_in = ctrl.handle_command({"gate_type": "in", "action": "open"})
            code_out, body_out = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code_in, 200)
        self.assertTrue(body_in["ack"])
        self.assertEqual(body_in["channel"], 1)
        self.assertEqual(body_in["port"], "COM13")

        self.assertEqual(code_out, 200)
        self.assertTrue(body_out["ack"])
        self.assertEqual(body_out["channel"], 2)
        self.assertEqual(body_out["port"], "COM13")

        self.assertEqual(
            writes,
            [
                ("COM13", b"\xA0\x01\x01\xA2"),
                ("COM13", b"\xA0\x01\x00\xA1"),
                ("COM13", b"\xA0\x02\x01\xA3"),
                ("COM13", b"\xA0\x02\x00\xA2"),
            ],
        )

    def test_lcus1_two_separate_ports_defaults_both_to_channel_1(self):
        ctrl = srv.RelayController(token="secret", in_port="COM13", out_port="COM14")
        self.assertEqual(ctrl.in_channel, 1)
        self.assertEqual(ctrl.out_channel, 1)

    def test_lcus2_shared_port_serializes_concurrent_in_and_out_pulses(self):
        active = 0
        max_concurrent = 0
        guard = threading.Lock()

        class _SlowSerial:
            def __init__(self, port, baudrate, timeout=1):
                pass

            def __enter__(self):
                nonlocal active, max_concurrent
                with guard:
                    active += 1
                    max_concurrent = max(max_concurrent, active)
                return self

            def __exit__(self, exc_type, exc, tb):
                nonlocal active
                with guard:
                    active -= 1
                return False

            def write(self, data):
                time.sleep(0.02)

            def flush(self):
                pass

        ctrl = srv.RelayController(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            in_channel=1,
            out_channel=2,
            pulse_sec=0.05,
        )
        results = []

        def invoke(gate):
            results.append(ctrl.handle_command({"gate_type": gate, "action": "open"}))

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_SlowSerial):
            t1 = threading.Thread(target=invoke, args=("in",))
            t2 = threading.Thread(target=invoke, args=("out",))
            t1.start()
            t2.start()
            t1.join()
            t2.join()

        self.assertEqual(max_concurrent, 1)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(code == 200 and body["ack"] for code, body in results))

    def test_close_and_lock_actions_are_blocked_by_default(self):
        called = []

        def fake_executor(port, action, baudrate):
            called.append(action)
            return True, "SHOULD_NOT_RUN"

        ctrl = srv.RelayController(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            executor=fake_executor,
        )
        for action in ("close", "lock"):
            code, body = ctrl.handle_command({"gate_type": "in", "action": action})
            self.assertEqual(code, 403)
            self.assertFalse(body["ack"])
            self.assertIn("đã bị tắt", body["error"])
        self.assertEqual(called, [])
        self.assertFalse(ctrl.allow_close_actions)

    def test_close_action_allowed_only_when_explicitly_enabled(self):
        called = []

        def fake_executor(port, action, baudrate):
            called.append(action)
            return True, "OK"

        ctrl = srv.RelayController(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            executor=fake_executor,
            allow_close_actions=True,
        )
        code, body = ctrl.handle_command({"gate_type": "in", "action": "close"})
        self.assertEqual(code, 200)
        self.assertTrue(body["ack"])
        self.assertEqual(called, ["close"])


    # --- Auto-close làn RA (camera lane-state + CH2) ---

    def _auto_close_controller(self, **overrides):
        params = dict(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            in_channel=1,
            out_channel=1,
            out_close_channel=2,
            auto_close_enabled=True,
            auto_close_clear_sec=3.0,
            allowed_gate_types={"out"},
            pulse_sec=0.05,
        )
        params.update(overrides)
        return srv.RelayController(**params)

    def test_auto_close_arms_on_auto_open_and_pulses_close_channel_on_clear(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            self.assertEqual(code, 200)
            self.assertTrue(body["auto_close_armed"])
            armed_at = ctrl.auto_close_snapshot()["armed_at"]
            self.assertIsNotNone(armed_at)

            code2, b2 = ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": armed_at + 3.4,
                "empty_since": armed_at + 0.2,
                "clear_seconds": 3.2,
            })
            self.assertEqual(code2, 200)
            self.assertTrue(b2["closed"])
            self.assertEqual(b2["channel"], 2)
            self.assertFalse(ctrl.auto_close_snapshot()["armed"])
            self.assertEqual(ex.call_count, 2)
            self.assertEqual(ex.call_args_list[0].kwargs["channel"], 1)
            self.assertEqual(ex.call_args_list[1].kwargs["channel"], 2)

    def test_manual_open_does_not_arm_auto_close_and_clears_previous_arm(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            self.assertTrue(ctrl.auto_close_snapshot()["armed"])
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})
            self.assertEqual(code, 200)
            self.assertFalse(body["auto_close_armed"])
            self.assertFalse(ctrl.auto_close_snapshot()["armed"])
            code2, b2 = ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": time.time() + 5,
                "empty_since": time.time() - 1,
                "clear_seconds": 3.2,
            })
            self.assertFalse(b2["closed"])
            self.assertEqual(b2["reason"], "not_armed")
            self.assertEqual(ex.call_count, 2)  # 2 xung mo, khong co xung dong

    def test_clear_before_current_open_is_ignored(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            armed_at = ctrl.auto_close_snapshot()["armed_at"]
            code, body = ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": armed_at + 1.0,
                "empty_since": armed_at - 1.0,  # cua chu ky truoc
                "clear_seconds": 4.0,
            })
            self.assertEqual(code, 200)
            self.assertFalse(body["closed"])
            self.assertEqual(body["reason"], "stale_clear_before_open")
            self.assertTrue(ctrl.auto_close_snapshot()["armed"])
            self.assertEqual(ex.call_count, 1)

    def test_new_auto_open_supersedes_previous_cycle_clear(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            first = ctrl.auto_close_snapshot()["armed_at"]
            time.sleep(0.02)
            ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            second = ctrl.auto_close_snapshot()["armed_at"]
            self.assertGreater(second, first)
            code, body = ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": second + 1.0,
                "empty_since": first + 0.01,
                "clear_seconds": 3.5,
            })
            self.assertFalse(body["closed"])
            self.assertEqual(body["reason"], "stale_clear_before_open")
            self.assertEqual(ex.call_count, 2)

    def test_pause_cancels_arm_and_blocks_close_until_next_open(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            code, body = ctrl.handle_auto_close_control({"gate_type": "out", "action": "pause"})
            self.assertEqual(code, 200)
            self.assertTrue(body["auto_close"]["suspended"])
            self.assertFalse(ctrl.auto_close_snapshot()["armed"])

            ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": time.time() + 1.0,
                "empty_since": time.time(),
                "clear_seconds": 3.2,
            })
            self.assertEqual(ex.call_count, 1)
            ctrl.handle_auto_close_control({"gate_type": "out", "action": "resume"})
            self.assertFalse(ctrl.auto_close_snapshot()["suspended"])
            # resume KHONG tu arm lai chu ky da bi huy; phai co lenh mo moi.
            ctrl.handle_lane_state({
                "gate_type": "out",
                "state": "clear_confirmed",
                "observed_at": time.time() + 2.0,
                "empty_since": time.time(),
                "clear_seconds": 3.2,
            })
            self.assertEqual(ex.call_count, 1)

    def test_allowed_gate_types_blocks_entry_lane_relay_command(self):
        ctrl = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            code, body = ctrl.handle_command({"gate_type": "in", "action": "open"})
            self.assertEqual(code, 403)
            self.assertFalse(body["ack"])
            ex.assert_not_called()
            code2, _ = ctrl.handle_lane_state({"gate_type": "in", "state": "occupied", "observed_at": 1.0})
            self.assertEqual(code2, 422)

    def test_auto_close_disabled_or_too_short_clear_is_ignored(self):
        ctrl = self._auto_close_controller(auto_close_enabled=False)
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex:
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            self.assertEqual(code, 200)
            self.assertFalse(body["auto_close_armed"])
            now = time.time()
            code2, b2 = ctrl.handle_lane_state({
                "gate_type": "out", "state": "clear_confirmed",
                "observed_at": now + 3.0, "empty_since": now, "clear_seconds": 3.0,
            })
            self.assertFalse(b2["closed"])
            self.assertEqual(b2["reason"], "auto_close_disabled")
            self.assertEqual(ex.call_count, 1)

        ctrl2 = self._auto_close_controller()
        with patch.object(srv, "execute_serial_relay", return_value=(True, "COM13")) as ex2:
            ctrl2.handle_command({"gate_type": "out", "action": "open", "auto_close": True})
            armed_at = ctrl2.auto_close_snapshot()["armed_at"]
            code3, b3 = ctrl2.handle_lane_state({
                "gate_type": "out", "state": "clear_confirmed",
                "observed_at": armed_at + 2.0, "empty_since": armed_at + 0.1, "clear_seconds": 1.9,
            })
            self.assertFalse(b3["closed"])
            self.assertEqual(b3["reason"], "clear_too_short")
            self.assertEqual(ex2.call_count, 1)


class RelayOffGuaranteeTest(unittest.TestCase):
    """FR-P2-01 (C-05): ON luôn có OFF bảo đảm, cờ energized, /health, safe-deenergize."""

    def setUp(self):
        reset = getattr(srv, "_reset_energized_state", None)
        if reset is not None:
            reset()

    def tearDown(self):
        reset = getattr(srv, "_reset_energized_state", None)
        if reset is not None:
            reset()

    def _controller(self, **overrides):
        params = dict(
            token="secret",
            in_port="COM13",
            out_port="COM13",
            out_channel=1,
            pulse_sec=0.05,
        )
        params.update(overrides)
        return srv.RelayController(**params)

    def _get_health(self, controller):
        server = srv._ReusableThreadingHTTPServer(("127.0.0.1", 0), srv.make_handler(controller))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}/health"
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(url, timeout=5) as resp:
                return json.loads(resp.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_open_sleep_failure_still_sends_off_and_reports_failure(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes)), \
             patch.object(srv.time, "sleep", side_effect=RuntimeError("sleep interrupted")):
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code, 503)
        self.assertFalse(body["ack"])
        self.assertFalse(body["energized"])
        self.assertEqual(writes[0], ON_CH1)
        self.assertIn(OFF_CH1, writes[1:])
        self.assertEqual(srv.energized_snapshot(), [])

    def test_open_write_on_failure_still_attempts_off(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index == 1)), \
             patch.object(srv.time, "sleep"):
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code, 503)
        self.assertFalse(body["ack"])
        self.assertEqual(writes[0], ON_CH1)
        self.assertGreaterEqual(writes.count(OFF_CH1), 1)
        self.assertFalse(body["energized"])
        self.assertEqual(srv.energized_snapshot(), [])

    def test_open_off_failure_retries_keeps_energized_and_logs_critical(self):
        writes = []
        ctrl = self._controller()
        log = io.StringIO()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index >= 2)), \
             patch.object(srv.time, "sleep"), contextlib.redirect_stdout(log):
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code, 503)
        self.assertFalse(body["ack"])
        self.assertTrue(body["energized"])
        self.assertEqual(writes[0], ON_CH1)
        self.assertGreaterEqual(writes.count(OFF_CH1), 3)
        snap = srv.energized_snapshot()
        self.assertEqual([(e["port"], e["channel"]) for e in snap], [("COM13", 1)])
        self.assertIn("CRITICAL", log.getvalue())

        # Lần sau (shutdown/start) safe_deenergize_all vẫn thử OFF và xoá cờ khi thành công.
        writes2 = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes2)), \
             patch.object(srv.time, "sleep"):
            result = srv.safe_deenergize_all(baudrate=9600)

        self.assertEqual(writes2, [OFF_CH1])
        self.assertEqual(srv.energized_snapshot(), [])
        self.assertTrue(result["cleared"])
        self.assertFalse(result["failed"])

    def test_open_off_retry_succeeds_then_acks_and_clears_energized(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index == 2)), \
             patch.object(srv.time, "sleep"):
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code, 200)
        self.assertTrue(body["ack"])
        self.assertFalse(body["energized"])
        self.assertEqual(writes, [ON_CH1, OFF_CH1, OFF_CH1])
        self.assertEqual(srv.energized_snapshot(), [])

    def test_health_endpoint_exposes_energized_state(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index >= 2)), \
             patch.object(srv.time, "sleep"):
            code, _ = ctrl.handle_command({"gate_type": "out", "action": "open"})
        self.assertEqual(code, 503)

        payload = self._get_health(ctrl)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(len(payload["energized"]), 1)
        entry = payload["energized"][0]
        self.assertEqual(entry["port"], "COM13")
        self.assertEqual(entry["channel"], 1)
        self.assertIn("since", entry)

        with patch.object(srv.serial, "Serial", side_effect=_scripted_serial([])), \
             patch.object(srv.time, "sleep"):
            srv.safe_deenergize_all(baudrate=9600)
        self.assertEqual(self._get_health(ctrl)["energized"], [])

    def test_dry_run_succeeds_without_energizing(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "1"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes)):
            code, body = ctrl.handle_command({"gate_type": "out", "action": "open"})

        self.assertEqual(code, 200)
        self.assertTrue(body["ack"])
        self.assertIn("DRY_RUN", body["port"])
        self.assertEqual(writes, [])
        self.assertEqual(srv.energized_snapshot(), [])

    def test_safe_deenergize_all_dry_run_does_not_touch_serial(self):
        writes = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "1"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes)):
            result = srv.safe_deenergize_all(baudrate=9600, extra_channels=[("COM13", 1)])

        self.assertEqual(writes, [])
        self.assertTrue(result["cleared"])
        self.assertEqual(result["failed"], [])

    def test_main_dry_run_does_not_touch_serial(self):
        writes = []
        events = []

        class _FakeServer:
            def __init__(self, address, handler):
                pass

            def serve_forever(self):
                events.append("serve_forever")
                raise KeyboardInterrupt()

            def server_close(self):
                events.append("server_close")

        env = {
            "RELAY_DRY_RUN": "1",
            "RELAY_HTTP_HOST": "127.0.0.1",
            "RELAY_HTTP_PORT": "0",
            "RELAY_IN_PORT": "COM13",
            "RELAY_OUT_PORT": "COM13",
            "RELAY_IN_CHANNEL": "1",
            "RELAY_OUT_CHANNEL": "1",
            "RELAY_OUT_CLOSE_CHANNEL": "2",
            "RELAY_ALLOWED_GATE_TYPES": "out",
            "GATE_BARRIER_RELAY_TOKEN": "secret",
            "RELAY_ALLOW_CLOSE_ACTIONS": "0",
            "RELAY_ALLOW_AUTODETECT": "0",
            "RELAY_ALLOW_UNAUTHENTICATED": "0",
            "RELAY_AUTO_CLOSE_ENABLED": "0",
            "RELAY_AUTO_CLOSE_CLEAR_SEC": "3.0",
            "RELAY_BAUDRATE": "9600",
        }
        with patch.dict(os.environ, env), \
             patch.object(srv, "load_dotenv", lambda *a, **k: None), \
             patch.object(srv, "_ReusableThreadingHTTPServer", _FakeServer), \
             patch.object(srv, "_install_shutdown_signal_handlers", lambda: None), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes)):
            srv.main()

        self.assertEqual(writes, [])
        self.assertEqual(events, ["serve_forever", "server_close"])

    def test_safe_deenergize_all_without_serial_does_not_crash(self):
        writes = []
        ctrl = self._controller()
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index >= 2)), \
             patch.object(srv.time, "sleep"):
            ctrl.handle_command({"gate_type": "out", "action": "open"})
        self.assertEqual(len(srv.energized_snapshot()), 1)

        with patch.object(srv, "serial", None):
            result = srv.safe_deenergize_all(baudrate=9600)

        # Không crash; giữ cờ energized để lần shutdown/start sau còn thử lại.
        self.assertEqual(len(srv.energized_snapshot()), 1)
        self.assertTrue(result["failed"])
        self.assertFalse(result["cleared"])

    def test_main_deenergizes_on_start_and_stop(self):
        writes = []
        events = []
        writes_at_server_creation = []

        class _FakeServer:
            def __init__(self, address, handler):
                writes_at_server_creation.append(len(writes))
                events.append("server_created")
                self.address = address

            def serve_forever(self):
                events.append("serve_forever")
                raise KeyboardInterrupt()

            def server_close(self):
                events.append("server_close")

        env = {
            "RELAY_DRY_RUN": "0",
            "RELAY_HTTP_HOST": "127.0.0.1",
            "RELAY_HTTP_PORT": "0",
            "RELAY_IN_PORT": "COM13",
            "RELAY_OUT_PORT": "COM13",
            "RELAY_IN_CHANNEL": "1",
            "RELAY_OUT_CHANNEL": "1",
            "RELAY_OUT_CLOSE_CHANNEL": "2",
            "RELAY_ALLOWED_GATE_TYPES": "out",
            "GATE_BARRIER_RELAY_TOKEN": "secret",
            "RELAY_ALLOW_CLOSE_ACTIONS": "0",
            "RELAY_ALLOW_AUTODETECT": "0",
            "RELAY_ALLOW_UNAUTHENTICATED": "0",
            "RELAY_AUTO_CLOSE_ENABLED": "0",
            "RELAY_AUTO_CLOSE_CLEAR_SEC": "3.0",
            "RELAY_BAUDRATE": "9600",
        }
        with patch.dict(os.environ, env), \
             patch.object(srv, "load_dotenv", lambda *a, **k: None), \
             patch.object(srv, "_ReusableThreadingHTTPServer", _FakeServer), \
             patch.object(srv, "_install_shutdown_signal_handlers", lambda: None), \
             patch.object(srv.serial, "Serial", side_effect=_scripted_serial(writes)), \
             patch.object(srv.time, "sleep"):
            srv.main()

        # Kênh cấu hình COM13 CH1 (mở) + COM13 CH2 (đóng): OFF trước khi serve và OFF lần nữa khi dừng.
        self.assertEqual(writes, [OFF_CH1, OFF_CH2, OFF_CH1, OFF_CH2])
        self.assertEqual(writes_at_server_creation, [2])
        self.assertEqual(events[0], "server_created")
        self.assertIn("serve_forever", events)
        self.assertEqual(events[-1], "server_close")

    def test_main_without_serial_still_starts_and_stops(self):
        events = []

        class _FakeServer:
            def __init__(self, address, handler):
                events.append("server_created")

            def serve_forever(self):
                events.append("serve_forever")
                raise KeyboardInterrupt()

            def server_close(self):
                events.append("server_close")

        env = {
            "RELAY_DRY_RUN": "0",
            "RELAY_HTTP_PORT": "0",
            "RELAY_IN_PORT": "COM13",
            "RELAY_OUT_PORT": "COM13",
            "GATE_BARRIER_RELAY_TOKEN": "secret",
            "RELAY_ALLOW_CLOSE_ACTIONS": "0",
            "RELAY_ALLOW_AUTODETECT": "0",
            "RELAY_ALLOW_UNAUTHENTICATED": "0",
            "RELAY_AUTO_CLOSE_ENABLED": "0",
            "RELAY_AUTO_CLOSE_CLEAR_SEC": "3.0",
            "RELAY_BAUDRATE": "9600",
        }
        with patch.dict(os.environ, env), \
             patch.object(srv, "load_dotenv", lambda *a, **k: None), \
             patch.object(srv, "_ReusableThreadingHTTPServer", _FakeServer), \
             patch.object(srv, "_install_shutdown_signal_handlers", lambda: None), \
             patch.object(srv, "serial", None):
            srv.main()  # không được ném exception khi thiếu pyserial

        self.assertEqual(events, ["server_created", "serve_forever", "server_close"])

    def test_sigterm_handler_raises_keyboard_interrupt_for_cleanup(self):
        previous = signal.getsignal(signal.SIGTERM)
        try:
            srv._install_shutdown_signal_handlers()
            handler = signal.getsignal(signal.SIGTERM)
            self.assertTrue(callable(handler))
            with self.assertRaises(KeyboardInterrupt):
                handler(signal.SIGTERM, None)
        finally:
            signal.signal(signal.SIGTERM, previous)


class DirectRelayPulseFallbackTest(unittest.TestCase):
    """FR-01.4: trigger_pulse trong scripts/test_relay.py cũng phải bảo đảm OFF."""

    def setUp(self):
        import test_relay

        self.relay = test_relay

    def test_trigger_pulse_normal_writes_on_then_off(self):
        writes = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(self.relay.serial, "Serial", side_effect=_scripted_serial(writes)), \
             patch.object(self.relay.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            ok = self.relay.trigger_pulse("COM13", channel=1, duration=0.05)

        self.assertTrue(ok)
        self.assertEqual(writes, [ON_CH1, OFF_CH1])

    def test_trigger_pulse_sleep_failure_still_writes_off(self):
        writes = []
        sleep_calls = {"n": 0}

        def flaky_sleep(_seconds):
            sleep_calls["n"] += 1
            if sleep_calls["n"] == 2:
                raise RuntimeError("sleep interrupted")

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(self.relay.serial, "Serial", side_effect=_scripted_serial(writes)), \
             patch.object(self.relay.time, "sleep", side_effect=flaky_sleep), \
             contextlib.redirect_stdout(io.StringIO()):
            ok = self.relay.trigger_pulse("COM13", channel=1, duration=0.05)

        self.assertFalse(ok)
        self.assertEqual(writes[0], ON_CH1)
        self.assertIn(OFF_CH1, writes[1:])

    def test_trigger_pulse_off_failure_retries_and_returns_false(self):
        writes = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(self.relay.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index >= 2)), \
             patch.object(self.relay.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            ok = self.relay.trigger_pulse("COM13", channel=1, duration=0.05)

        self.assertFalse(ok)
        self.assertEqual(writes[0], ON_CH1)
        self.assertGreaterEqual(writes.count(OFF_CH1), 3)

    def test_trigger_pulse_off_retry_succeeds(self):
        writes = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(self.relay.serial, "Serial", side_effect=_scripted_serial(
                 writes, fail_write=lambda data, call_index: call_index == 2)), \
             patch.object(self.relay.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            ok = self.relay.trigger_pulse("COM13", channel=1, duration=0.05)

        self.assertTrue(ok)
        self.assertEqual(writes, [ON_CH1, OFF_CH1, OFF_CH1])

    def test_trigger_pulse_dry_run_does_not_touch_serial(self):
        writes = []
        with patch.dict(os.environ, {"RELAY_DRY_RUN": "1"}), \
             patch.object(self.relay.serial, "Serial", side_effect=_scripted_serial(writes)), \
             contextlib.redirect_stdout(io.StringIO()):
            ok = self.relay.trigger_pulse("COM13", channel=1, duration=0.05)

        self.assertTrue(ok)
        self.assertEqual(writes, [])

if __name__ == "__main__":
    unittest.main()
