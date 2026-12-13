#!/usr/bin/env python3
"""
HTTP RELAY BRIDGE SERVICE FOR USB RELAY CH340 (COM13)
=====================================================
Dịch vụ HTTP nhẹ tại trạm IPC bốt barie nhận lệnh từ Laravel `GateBarrierService`
(driver `http_relay`), xác thực Bearer Token và kích tiếp điểm Relay USB (CH340).
"""

import hmac
import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional

from edge_env import load_dotenv

try:
    import serial
    import serial.tools.list_ports
except ImportError:  # pragma: no cover
    serial = None

RELAY_CMD_ON = b"\xA0\x01\x01\xA2"
RELAY_CMD_OFF = b"\xA0\x01\x00\xA1"
MAX_REQUEST_BODY_BYTES = 16384

_PORT_LOCKS_GUARD = threading.Lock()
_PORT_LOCKS: dict[str, threading.Lock] = {}


def _get_port_lock(port_name: str) -> threading.Lock:
    key = (port_name or "").strip().upper()
    with _PORT_LOCKS_GUARD:
        lock = _PORT_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _PORT_LOCKS[key] = lock
        return lock


def detect_ch340_port(exclude_ports: Optional[set[str]] = None) -> Optional[str]:
    if serial is None:
        return None
    excluded = {p.strip().upper() for p in (exclude_ports or set()) if p}
    for port in serial.tools.list_ports.comports():
        device = (port.device or "").strip()
        if not device or device.upper() in excluded:
            continue
        desc = (port.description or "").upper()
        hwid = (port.hwid or "").upper()
        if "CH340" in desc or "CH340" in hwid or "USB-SERIAL" in desc or "USB SERIAL" in desc:
            return device
    return None


def execute_serial_relay(
    port_name: str,
    action: str,
    baudrate: int = 9600,
    pulse_sec: float = 0.5,
    *,
    allow_autodetect: bool = False,
    exclude_ports: Optional[set[str]] = None,
    settle_sec: float = 0.05,
) -> tuple[bool, str]:
    """Thực thi đóng/mở tiếp điểm Relay USB LCUS-1 qua đúng cổng COM đã cấu hình."""
    if os.getenv("RELAY_DRY_RUN", "0") == "1":
        return True, f"DRY_RUN:{port_name}:{action}"

    if serial is None:
        return False, "Thư viện pyserial chưa được cài đặt."

    if action == "auto":
        return True, f"AUTO_MODE:{port_name}"

    if action not in ("open", "close", "lock"):
        return False, f"Hành động relay không hợp lệ: {action}"

    target_port = (port_name or "").strip()
    candidate_ports = [target_port] if target_port else []
    if allow_autodetect:
        detected = detect_ch340_port(exclude_ports=exclude_ports)
        if detected and detected.upper() != target_port.upper():
            candidate_ports.append(detected)

    last_err = f"Không mở được cổng {target_port}"
    for attempt_port in candidate_ports:
        try:
            with _get_port_lock(attempt_port):
                with serial.Serial(attempt_port, baudrate, timeout=1) as ser:
                    if action == "open":
                        ser.write(RELAY_CMD_ON)
                        ser.flush()
                        time.sleep(pulse_sec)
                        ser.write(RELAY_CMD_OFF)
                        ser.flush()
                    else:
                        ser.write(RELAY_CMD_OFF)
                        ser.flush()
                    if settle_sec > 0:
                        time.sleep(settle_sec)
            return True, attempt_port
        except Exception as exc:
            last_err = str(exc)
            continue
    return False, last_err


class RelayController:
    def __init__(
        self,
        token: str = "",
        in_port: str = "COM13",
        out_port: str = "COM14",
        baudrate: int = 9600,
        executor: Optional[Callable[[str, str, int], tuple[bool, str]]] = None,
        allow_unauthenticated: bool = False,
        allow_autodetect: bool = False,
    ):
        self.token = token.strip()
        self.in_port = in_port
        self.out_port = out_port
        self.baudrate = baudrate
        self._custom_executor = executor
        self.executor = executor or (lambda p, a, b: execute_serial_relay(p, a, baudrate=b))
        self.allow_unauthenticated = bool(allow_unauthenticated)
        self.allow_autodetect = bool(allow_autodetect)

    def verify_token(self, auth_header: str) -> bool:
        if not self.token:
            return self.allow_unauthenticated
        if not auth_header.startswith("Bearer "):
            return False
        incoming = auth_header[7:].strip()
        return hmac.compare_digest(self.token, incoming)

    def handle_command(self, payload: dict) -> tuple[int, dict]:
        gate_type = str(payload.get("gate_type", "in")).lower()
        action = str(payload.get("action", "open")).lower()
        if gate_type not in ("in", "out"):
            return 422, {"ack": False, "error": "gate_type phải là 'in' hoặc 'out'."}
        if action not in ("open", "close", "lock", "auto"):
            return 422, {"ack": False, "error": f"action không hợp lệ: {action}"}

        port = self.in_port if gate_type == "in" else self.out_port
        if self._custom_executor is not None:
            ok, detail = self._custom_executor(port, action, self.baudrate)
        else:
            exclude_ports = {self.out_port} if gate_type == "in" else {self.in_port}
            ok, detail = execute_serial_relay(
                port,
                action,
                baudrate=self.baudrate,
                allow_autodetect=self.allow_autodetect,
                exclude_ports=exclude_ports,
            )
        now_iso = datetime.now(timezone.utc).isoformat()
        if ok:
            return 200, {
                "ack": True,
                "driver": "http_relay",
                "gate_type": gate_type,
                "action": action,
                "port": detail,
                "ack_at": now_iso,
            }
        return 503, {
            "ack": False,
            "driver": "http_relay",
            "gate_type": gate_type,
            "action": action,
            "error": detail,
            "ack_at": now_iso,
        }


def make_handler(controller: RelayController):
    class RelayRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, data: dict):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self._send_json(200, {
                    "status": "ok",
                    "in_port": controller.in_port,
                    "out_port": controller.out_port,
                })
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self):
            if self.path not in ("/barrier", "/api/barrier", "/"):
                self._send_json(404, {"error": "Not found"})
                return

            auth_header = self.headers.get("Authorization", "")
            if not controller.verify_token(auth_header):
                self._send_json(401, {"ack": False, "error": "Unauthorized relay token."})
                return

            try:
                length = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                self._send_json(400, {"ack": False, "error": "Invalid Content-Length header."})
                return
            if length < 0:
                self._send_json(400, {"ack": False, "error": "Invalid Content-Length header."})
                return
            if length > MAX_REQUEST_BODY_BYTES:
                self._send_json(413, {"ack": False, "error": "Request body too large."})
                return
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json(400, {"ack": False, "error": "Invalid JSON body."})
                return

            status_code, resp = controller.handle_command(payload if isinstance(payload, dict) else {})
            self._send_json(status_code, resp)

        def log_message(self, format, *args):
            print(f"[HTTP_RELAY] {self.address_string()} - {format % args}", flush=True)

    return RelayRequestHandler


class _ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    load_dotenv()
    host = os.getenv("RELAY_HTTP_HOST", "127.0.0.1")
    port = int(os.getenv("RELAY_HTTP_PORT", "8787"))
    controller = RelayController(
        token=os.getenv("GATE_BARRIER_RELAY_TOKEN", ""),
        in_port=os.getenv("RELAY_IN_PORT", "COM13"),
        out_port=os.getenv("RELAY_OUT_PORT", "COM14"),
        baudrate=int(os.getenv("RELAY_BAUDRATE", "9600")),
        allow_unauthenticated=(os.getenv("RELAY_ALLOW_UNAUTHENTICATED", "0") == "1"),
        allow_autodetect=(os.getenv("RELAY_ALLOW_AUTODETECT", "0") == "1"),
    )
    server = _ReusableThreadingHTTPServer((host, port), make_handler(controller))
    print(f"[HTTP_RELAY] Listening on http://{host}:{port} (IN={controller.in_port}, OUT={controller.out_port})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[HTTP_RELAY] Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
