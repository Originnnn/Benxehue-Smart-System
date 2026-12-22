#!/usr/bin/env python3
"""Hồi quy FR-P2-04 (C-08): edge_preflight_check phải trung thực theo --gate.

Chạy: python -m unittest scripts.test_edge_preflight_check
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import edge_preflight_check as preflight
import rfid_hardware_bridge as bridge


WHITELIST_URL = "http://127.0.0.1:8000/api/v1/gate/offline-whitelist"
HEALTH_URL = "http://127.0.0.1:8787/health"
API_URL = "http://127.0.0.1:8000/api/v1/rfid/event"


def _base_env(**overrides):
    env = {
        "GATE_DEVICE_API_KEY": "test-device-key-not-a-secret",
        "GATE_BARRIER_DRIVER": "http_relay",
        "GATE_BARRIER_IN_URL": "http://127.0.0.1:8787/barrier",
        "GATE_BARRIER_OUT_URL": "http://127.0.0.1:8787/barrier",
        "GATE_BARRIER_HARDWARE_GATE_TYPES": "out",
        "GATE_BARRIER_RELAY_TOKEN": "test-relay-token-not-a-secret",
        "RELAY_ALLOWED_GATE_TYPES": "out",
        "RELAY_HTTP_HOST": "127.0.0.1",
        "RELAY_HTTP_PORT": "8787",
        "RFID_GATE_TYPE": "in",
        "RFID_READER_CODE": "RFID_IN_01",
        "RFID_TRANSPORT": "tcp",
        "RFID_TCP_HOST": "192.168.1.116",
        "RFID_TCP_PORT": "9090",
        "RFID_S130L_CONFIGURE_RF": "0",
    }
    env.update(overrides)
    return env


class _FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _FakeSocket:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeResolver:
    def _auth_headers(self, device_code="", raw_body=""):
        return {"Accept": "application/json", "X-Gate-Device-Code": device_code}


def _whitelist_body(readers=None, tags=None):
    """Body whitelist giả lập; mặc định có đủ 2 đầu đọc và 1 tem để test các check khác."""
    if readers is None:
        readers = [
            {"reader_code": "RFID_IN_01"},
            {"reader_code": "RFID_OUT_01"},
        ]
    if tags is None:
        tags = [{"epc_code": "TESTEPC0001"}]
    return {
        "status": "success",
        "data": {
            "vehicles": [],
            "rfid_tags": tags,
            "readers": readers,
        },
    }


def _run_preflight(
    gate,
    env,
    *,
    whitelist=None,
    health=None,
    socket_records=None,
    fail_addresses=None,
    skip_reader=False,
):
    whitelist = whitelist if whitelist is not None else _whitelist_body()
    health = health if health is not None else {
        "status": "ok",
        "allowed_gate_types": ["in", "out"],
    }
    calls = []
    records = socket_records if socket_records is not None else []
    fail = set(fail_addresses or [])

    def fake_get(url, **kwargs):
        calls.append(url)
        if url.endswith("/health"):
            return _FakeResponse(200, health)
        if "/offline-whitelist" in url:
            return _FakeResponse(200, whitelist)
        raise AssertionError(f"Unexpected GET {url}")

    def fake_connect(address, timeout=None):
        records.append(tuple(address))
        if tuple(address) in fail:
            raise OSError(f"mock refused {address}")
        return _FakeSocket()

    stdout = io.StringIO()
    with patch.dict(os.environ, env, clear=True), \
            patch.object(preflight, "load_dotenv", return_value="test.env (0 biến)"), \
            patch.object(preflight.requests, "get", side_effect=fake_get), \
            patch.object(preflight.socket, "create_connection", side_effect=fake_connect), \
            patch.object(bridge, "EdgeOfflineResolver", _FakeResolver), \
            contextlib.redirect_stdout(stdout):
        rc = preflight.run(gate, skip_reader)
    return rc, stdout.getvalue(), calls, records


def _check_with_whitelist(check_fn, data, *, reader_code="RFID_IN_01"):
    cfg = {
        "laravel_api_url": API_URL,
        "reader_code": reader_code,
    }
    body = {"status": "success", "data": data}
    with patch.dict(os.environ, _base_env(), clear=True), \
            patch.object(preflight.requests, "get", return_value=_FakeResponse(200, body)), \
            patch.object(bridge, "EdgeOfflineResolver", _FakeResolver):
        return check_fn(cfg)


class GateProfileTest(unittest.TestCase):
    def test_out_profile_ignores_generic_in_env_and_uses_out_defaults(self):
        env = {
            "RFID_GATE_TYPE": "in",
            "RFID_READER_CODE": "RFID_IN_01",
            "RFID_TCP_HOST": "192.168.1.116",
            "RFID_TCP_PORT": "9090",
        }
        with patch.dict(os.environ, env, clear=True):
            profile = preflight.build_gate_profile("out")

        self.assertEqual(profile["gate_type"], "out")
        self.assertEqual(profile["reader_code"], "RFID_OUT_01")
        self.assertEqual(profile["rfid_tcp_host"], "192.168.1.191")
        self.assertEqual(profile["rfid_tcp_port"], 9090)

    def test_in_profile_ignores_generic_out_env_and_uses_in_defaults(self):
        env = {
            "RFID_GATE_TYPE": "out",
            "RFID_READER_CODE": "RFID_OUT_01",
            "RFID_TCP_HOST": "192.168.1.191",
            "RFID_TCP_PORT": "9090",
        }
        with patch.dict(os.environ, env, clear=True):
            profile = preflight.build_gate_profile("in")

        self.assertEqual(profile["gate_type"], "in")
        self.assertEqual(profile["reader_code"], "RFID_IN_01")
        self.assertEqual(profile["rfid_tcp_host"], "192.168.1.116")
        self.assertEqual(profile["rfid_tcp_port"], 9090)

    def test_lane_specific_env_overrides_generic_and_defaults(self):
        env = _base_env(
            RFID_OUT_READER_CODE="RFID_OUT_99",
            RFID_OUT_TCP_HOST="10.0.0.9",
            RFID_OUT_TCP_PORT="19090",
            RFID_OUT_TRANSPORT="serial",
            RFID_OUT_COM_PORT="COM7",
            RFID_IN_READER_CODE="RFID_IN_77",
            RFID_IN_TCP_HOST="10.0.0.8",
            RFID_IN_TCP_PORT="19091",
        )
        with patch.dict(os.environ, env, clear=True):
            out_profile = preflight.build_gate_profile("out")
            in_profile = preflight.build_gate_profile("in")

        self.assertEqual(out_profile["reader_code"], "RFID_OUT_99")
        self.assertEqual(out_profile["rfid_tcp_host"], "10.0.0.9")
        self.assertEqual(out_profile["rfid_tcp_port"], 19090)
        self.assertEqual(out_profile["rfid_transport"], "serial")
        self.assertEqual(out_profile["rfid_com_port"], "COM7")
        self.assertEqual(in_profile["reader_code"], "RFID_IN_77")
        self.assertEqual(in_profile["rfid_tcp_host"], "10.0.0.8")
        self.assertEqual(in_profile["rfid_tcp_port"], 19091)
        self.assertEqual(in_profile["rfid_transport"], "tcp")
        self.assertEqual(in_profile["rfid_com_port"], "COM3")

    def test_invalid_gate_type_raises_value_error(self):
        with self.assertRaises(ValueError):
            preflight.build_gate_profile("sideways")


class StrictWhitelistChecksTest(unittest.TestCase):
    def test_check_tags_missing_list_fails(self):
        check = _check_with_whitelist(preflight.check_tags, {"vehicles": []})
        self.assertFalse(check.passed)
        self.assertIn("rfid_tags", check.detail)

    def test_check_tags_empty_list_fails(self):
        check = _check_with_whitelist(
            preflight.check_tags, {"vehicles": [], "rfid_tags": [], "tags": []}
        )
        self.assertFalse(check.passed)

    def test_check_tags_non_empty_passes(self):
        check = _check_with_whitelist(
            preflight.check_tags,
            {"vehicles": [], "rfid_tags": [{"epc_code": "TESTEPC0001"}]},
        )
        self.assertTrue(check.passed)
        self.assertIn("1 tem", check.detail)

    def test_reader_code_missing_readers_list_fails(self):
        check = _check_with_whitelist(
            preflight.check_reader_code,
            {"vehicles": [], "rfid_tags": [{"epc_code": "TESTEPC0001"}]},
        )
        self.assertFalse(check.passed)
        self.assertIn("readers", check.detail)

    def test_reader_code_empty_readers_list_fails(self):
        check = _check_with_whitelist(
            preflight.check_reader_code,
            {"vehicles": [], "readers": [], "gate_readers": []},
        )
        self.assertFalse(check.passed)

    def test_reader_code_matching_reader_passes(self):
        check = _check_with_whitelist(
            preflight.check_reader_code,
            {"vehicles": [], "readers": [{"reader_code": "RFID_IN_01"}]},
        )
        self.assertTrue(check.passed)

    def test_reader_code_gate_readers_alias_is_accepted(self):
        check = _check_with_whitelist(
            preflight.check_reader_code,
            {"vehicles": [], "gate_readers": [{"reader_code": "RFID_IN_01"}]},
        )
        self.assertTrue(check.passed)

    def test_reader_code_other_lane_reader_fails(self):
        check = _check_with_whitelist(
            preflight.check_reader_code,
            {"vehicles": [], "readers": [{"reader_code": "RFID_OUT_01"}]},
        )
        self.assertFalse(check.passed)
        self.assertIn("RFID_IN_01", check.detail)


class AllowedGateTypesTest(unittest.TestCase):
    def test_hardware_allowed_types_missing_gate_fails(self):
        with patch.dict(
            os.environ,
            _base_env(GATE_BARRIER_HARDWARE_GATE_TYPES="out"),
            clear=True,
        ):
            check = preflight.check_hardware_gate_types("in")
        self.assertFalse(check.passed)
        self.assertIn("out", check.detail)

    def test_hardware_allowed_types_missing_env_fails(self):
        env = _base_env()
        env.pop("GATE_BARRIER_HARDWARE_GATE_TYPES")
        with patch.dict(os.environ, env, clear=True):
            check = preflight.check_hardware_gate_types("in")
        self.assertFalse(check.passed)

    def test_hardware_allowed_types_contains_gate_passes(self):
        with patch.dict(
            os.environ,
            _base_env(GATE_BARRIER_HARDWARE_GATE_TYPES="in,out"),
            clear=True,
        ):
            check = preflight.check_hardware_gate_types("in")
        self.assertTrue(check.passed)

    def test_relay_health_ok_when_allowed_contains_gate(self):
        env = _base_env(RELAY_ALLOWED_GATE_TYPES="in,out")
        health = {"status": "ok", "allowed_gate_types": ["in", "out"]}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(200, health),
                ) as mocked_get:
            check = preflight.check_relay_health("in")

        self.assertTrue(check.passed)
        mocked_get.assert_called_once()
        self.assertEqual(mocked_get.call_args.args[0], HEALTH_URL)
        self.assertEqual(mocked_get.call_args.args[0], "http://127.0.0.1:8787/health")

    def test_relay_health_missing_gate_fails(self):
        env = _base_env(RELAY_ALLOWED_GATE_TYPES="in")
        health = {"status": "ok", "allowed_gate_types": ["out"]}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(200, health),
                ):
            check = preflight.check_relay_health("in")
        self.assertFalse(check.passed)
        self.assertIn("allowed_gate_types", check.detail)

    def test_relay_allowed_env_disagrees_with_health_fails(self):
        env = _base_env(RELAY_ALLOWED_GATE_TYPES="out")
        health = {"status": "ok", "allowed_gate_types": ["in", "out"]}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(200, health),
                ):
            check = preflight.check_relay_health("in")
        self.assertFalse(check.passed)

    def test_relay_health_missing_env_allowed_types_fails(self):
        env = _base_env()
        env.pop("RELAY_ALLOWED_GATE_TYPES")
        health = {"status": "ok", "allowed_gate_types": ["in", "out"]}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(200, health),
                ):
            check = preflight.check_relay_health("out")
        self.assertFalse(check.passed)

    def test_relay_health_unreachable_fails(self):
        env = _base_env()
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    side_effect=preflight.requests.exceptions.ConnectionError("refused"),
                ):
            check = preflight.check_relay_health("out")
        self.assertFalse(check.passed)
        self.assertTrue(check.fix)

    def test_relay_health_non_200_fails(self):
        env = _base_env()
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(503, {"status": "error"}),
                ):
            check = preflight.check_relay_health("out")
        self.assertFalse(check.passed)

    def test_relay_health_missing_allowed_field_fails(self):
        env = _base_env()
        with patch.dict(os.environ, env, clear=True), \
                patch.object(
                    preflight.requests,
                    "get",
                    return_value=_FakeResponse(200, {"status": "ok"}),
                ):
            check = preflight.check_relay_health("out")
        self.assertFalse(check.passed)


class BackendUrlListenTest(unittest.TestCase):
    def _check(self, url, *, fail=False):
        cfg = {"laravel_api_url": url}
        calls = []

        def fake_connect(address, timeout=None):
            calls.append(tuple(address))
            if fail:
                raise OSError("refused")
            return _FakeSocket()

        with patch.object(
            preflight.socket, "create_connection", side_effect=fake_connect
        ):
            return preflight.check_backend_url_listen(cfg), calls

    def test_explicit_port_is_socket_checked(self):
        check, calls = self._check(API_URL)
        self.assertTrue(check.passed)
        self.assertIn(("127.0.0.1", 8000), calls)

    def test_https_url_defaults_to_port_443(self):
        check, calls = self._check("https://benxehue.cloud/api/v1/rfid/event")
        self.assertTrue(check.passed)
        self.assertIn(("benxehue.cloud", 443), calls)

    def test_http_url_defaults_to_port_80(self):
        check, calls = self._check("http://benxehue.cloud/api/v1/rfid/event")
        self.assertTrue(check.passed)
        self.assertIn(("benxehue.cloud", 80), calls)

    def test_connection_failure_fails_with_fix(self):
        check, _ = self._check(API_URL, fail=True)
        self.assertFalse(check.passed)
        self.assertIn("LARAVEL_RFID_API_URL", check.fix)

    def test_missing_scheme_fails(self):
        check, _ = self._check("127.0.0.1:8000/api/v1/rfid/event")
        self.assertFalse(check.passed)


class BarrierEndpointsPerGateTest(unittest.TestCase):
    def test_out_endpoint_only_requires_out_url(self):
        env = {"GATE_BARRIER_OUT_URL": "http://127.0.0.1:8787/barrier"}
        with patch.dict(os.environ, env, clear=True):
            check = preflight.check_barrier_endpoints("out")
        self.assertTrue(check.passed)

    def test_in_endpoint_only_requires_in_url(self):
        env = {"GATE_BARRIER_IN_URL": "http://127.0.0.1:8787/barrier"}
        with patch.dict(os.environ, env, clear=True):
            check = preflight.check_barrier_endpoints("in")
        self.assertTrue(check.passed)

    def test_missing_current_gate_url_fails(self):
        env = {"GATE_BARRIER_IN_URL": "http://127.0.0.1:8787/barrier"}
        with patch.dict(os.environ, env, clear=True):
            check = preflight.check_barrier_endpoints("out")
        self.assertFalse(check.passed)
        self.assertIn("GATE_BARRIER_OUT_URL", check.detail)


class RunGateTruthTest(unittest.TestCase):
    def test_run_out_profiles_out_lane_and_never_probes_reader_in(self):
        env = _base_env()  # .env hiện tại: RFID_GATE_TYPE=in, host in .116
        rc, output, calls, conns = _run_preflight(
            "out",
            env,
            health={"status": "ok", "allowed_gate_types": ["out"]},
        )

        self.assertEqual(rc, 0, output)
        self.assertIn("RFID_OUT_01", output)
        self.assertNotIn("RFID_IN_01", output)
        self.assertIn(("192.168.1.191", 9090), conns)
        self.assertNotIn(("192.168.1.116", 9090), conns)
        self.assertIn(HEALTH_URL, calls)
        self.assertIn(WHITELIST_URL, calls)

    def test_run_in_profiles_in_lane_when_env_defaults_point_out(self):
        env = _base_env(
            RFID_GATE_TYPE="out",
            RFID_READER_CODE="RFID_OUT_01",
            RFID_TCP_HOST="192.168.1.191",
            GATE_BARRIER_HARDWARE_GATE_TYPES="in,out",
            RELAY_ALLOWED_GATE_TYPES="in,out",
        )
        rc, output, calls, conns = _run_preflight(
            "in",
            env,
            health={"status": "ok", "allowed_gate_types": ["in", "out"]},
        )

        self.assertEqual(rc, 0, output)
        self.assertIn("RFID_IN_01", output)
        self.assertNotIn("RFID_OUT_01", output)
        self.assertIn(("192.168.1.116", 9090), conns)
        self.assertNotIn(("192.168.1.191", 9090), conns)

    def test_run_gate_in_fails_when_only_out_is_allowed(self):
        env = _base_env()  # GATE_BARRIER_HARDWARE_GATE_TYPES=out, RELAY_ALLOWED_GATE_TYPES=out
        rc, output, _, _ = _run_preflight(
            "in",
            env,
            health={"status": "ok", "allowed_gate_types": ["out"]},
            skip_reader=True,
        )

        self.assertEqual(rc, 1, output)
        self.assertIn("KHÔNG ĐẠT", output)
        self.assertIn("allowed_gate_types", output)
        self.assertIn("GATE_BARRIER_HARDWARE_GATE_TYPES", output)

    def test_run_out_fails_when_whitelist_has_no_tags(self):
        whitelist = _whitelist_body(tags=[])
        rc, output, _, _ = _run_preflight(
            "out",
            _base_env(),
            whitelist=whitelist,
            health={"status": "ok", "allowed_gate_types": ["out"]},
            skip_reader=True,
        )

        self.assertEqual(rc, 1, output)
        self.assertIn("Tem RFID", output)

    def test_run_out_fails_when_whitelist_has_no_readers(self):
        whitelist = _whitelist_body(readers=[])
        rc, output, _, _ = _run_preflight(
            "out",
            _base_env(),
            whitelist=whitelist,
            health={"status": "ok", "allowed_gate_types": ["out"]},
            skip_reader=True,
        )

        self.assertEqual(rc, 1, output)
        self.assertIn("readers", output)

    def test_run_out_fails_when_backend_port_is_not_listening(self):
        # HTTP mock vẫn trả 200, nhưng socket tới cổng backend bị từ chối.
        rc, output, _, _ = _run_preflight(
            "out",
            _base_env(),
            health={"status": "ok", "allowed_gate_types": ["out"]},
            fail_addresses={("127.0.0.1", 8000)},
            skip_reader=True,
        )

        self.assertEqual(rc, 1, output)
        self.assertIn("URL backend listen", output)

    def test_run_out_fails_when_relay_health_not_ok(self):
        rc, output, _, _ = _run_preflight(
            "out",
            _base_env(),
            health={"status": "ok", "allowed_gate_types": ["out"]},
            skip_reader=True,
            fail_addresses={("127.0.0.1", 8787)},
        )

        self.assertEqual(rc, 1, output)
        self.assertIn("HTTP Relay", output)


class MainCliTest(unittest.TestCase):
    def test_main_json_written_for_out_profile(self):
        env = _base_env()
        whitelist = _whitelist_body()
        health = {"status": "ok", "allowed_gate_types": ["out"]}

        def fake_get(url, **kwargs):
            if url.endswith("/health"):
                return _FakeResponse(200, health)
            return _FakeResponse(200, whitelist)

        def fake_connect(address, timeout=None):
            return _FakeSocket()

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "report.json"
            argv = [
                "edge_preflight_check.py",
                "--gate",
                "out",
                "--skip-reader",
                "--json",
                str(out_path),
            ]
            stdout = io.StringIO()
            with (
                patch.dict(os.environ, env, clear=True),
                patch.object(sys, "argv", argv),
                patch.object(
                    preflight, "load_dotenv", return_value="test.env (0 biến)"
                ),
                patch.object(preflight.requests, "get", side_effect=fake_get),
                patch.object(
                    preflight.socket, "create_connection", side_effect=fake_connect
                ),
                patch.object(bridge, "EdgeOfflineResolver", _FakeResolver),
                contextlib.redirect_stdout(stdout),
            ):
                rc = preflight.main()

            self.assertEqual(rc, 0, stdout.getvalue())
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["gate_type"], "out")
            self.assertEqual(payload["reader_code"], "RFID_OUT_01")
            self.assertEqual(payload["tcp_host"], "192.168.1.191")
            self.assertEqual(payload["tcp_port"], 9090)
            self.assertTrue(payload["passed"])


if __name__ == "__main__":
    unittest.main()
