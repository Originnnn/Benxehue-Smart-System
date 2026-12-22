#!/usr/bin/env python3
"""Unit tests for LCUS-2 (2-channel USB Type-C relay on shared COM port) in scripts/http_relay_server.py."""

import os
import sys
import threading
import time
import unittest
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

if __name__ == "__main__":
    unittest.main()
