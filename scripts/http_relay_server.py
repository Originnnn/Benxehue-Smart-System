#!/usr/bin/env python3
"""
HTTP RELAY BRIDGE SERVICE FOR USB RELAY CH340 (LCUS-1 / LCUS-2)
===============================================================
Dịch vụ HTTP nhẹ tại trạm IPC bốt barie nhận lệnh từ Laravel `GateBarrierService`
(driver `http_relay`), xác thực Bearer Token và kích tiếp điểm Relay USB (CH340).
Hỗ trợ cả mạch LCUS-2 (2 relay trên 1 cổng USB Type-C / 1 cổng COM: CH1=Vào, CH2=Ra)
và cấu hình cũ 2 mạch LCUS-1 rời (2 cổng COM riêng).
"""

import hmac
import json
import os
import signal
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

def build_lcus_command(channel: int, state: bool) -> bytes:
    """Tạo khung lệnh 4 byte chuẩn LCUS (CH1..CH8): 0xA0 | ch | state | checksum."""
    ch = int(channel)
    if not 1 <= ch <= 8:
        raise ValueError(f"Kênh relay LCUS không hợp lệ: {channel} (chỉ hỗ trợ 1..8).")
    st = 1 if state else 0
    return bytes([0xA0, ch, st, (0xA0 + ch + st) & 0xFF])


RELAY_CMD_ON = build_lcus_command(1, True)
RELAY_CMD_OFF = build_lcus_command(1, False)
MAX_REQUEST_BODY_BYTES = 16384

# FR-P2-01: số lần thử ghi OFF trước khi bỏ cuộc (tối thiểu 2-3 lần theo yêu cầu).
RELAY_OFF_RETRIES = 3
RELAY_OFF_RETRY_DELAY_SEC = 0.05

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


_ENERGIZED_GUARD = threading.Lock()
# key = (PORT, channel) -> {"port", "channel", "since"}; "energized" = ON đã gửi và chưa xác nhận OFF.
_ENERGIZED: dict[tuple[str, int], dict] = {}


def _energized_key(port_name: str, channel: int) -> tuple[str, int]:
    return ((port_name or "").strip().upper(), int(channel))


def _mark_energized(port_name: str, channel: int) -> None:
    key = _energized_key(port_name, channel)
    with _ENERGIZED_GUARD:
        if key not in _ENERGIZED:
            _ENERGIZED[key] = {
                "port": (port_name or "").strip(),
                "channel": int(channel),
                "since": time.time(),
            }


def _mark_deenergized(port_name: str, channel: int) -> None:
    key = _energized_key(port_name, channel)
    with _ENERGIZED_GUARD:
        _ENERGIZED.pop(key, None)


def _is_energized(port_name: str, channel: int) -> bool:
    with _ENERGIZED_GUARD:
        return _energized_key(port_name, channel) in _ENERGIZED


def energized_snapshot() -> list[dict]:
    """Danh sách kênh relay còn đánh dấu energized (ON chưa được xác nhận OFF)."""
    with _ENERGIZED_GUARD:
        entries = [dict(entry) for entry in _ENERGIZED.values()]
    return sorted(entries, key=lambda e: (e["port"].upper(), e["channel"]))


def _reset_energized_state() -> None:
    """Xoá cờ energized trong bộ nhớ (dùng cho test; KHÔNG gửi lệnh tới phần cứng)."""
    with _ENERGIZED_GUARD:
        _ENERGIZED.clear()


def _format_exception(exc: Exception) -> str:
    text = str(exc).strip()
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _write_off_with_retry(
    ser,
    cmd_off: bytes,
    *,
    retries: int = RELAY_OFF_RETRIES,
    retry_delay_sec: float = RELAY_OFF_RETRY_DELAY_SEC,
) -> tuple[bool, str]:
    """Ghi lệnh OFF, thử lại tối thiểu `retries` lần trước khi bỏ cuộc."""
    attempts = max(1, int(retries))
    last_err = "OFF chưa được gửi"
    for attempt in range(attempts):
        try:
            ser.write(cmd_off)
            ser.flush()
            return True, ""
        except Exception as exc:
            last_err = _format_exception(exc)
            if attempt + 1 < attempts and retry_delay_sec > 0:
                try:
                    time.sleep(retry_delay_sec)
                except Exception:
                    pass
    return False, last_err


def _execute_open_pulse(
    ser,
    port_name: str,
    channel: int,
    cmd_on: bytes,
    cmd_off: bytes,
    *,
    pulse_sec: float,
    off_retries: int,
    off_retry_delay_sec: float,
) -> tuple[bool, str]:
    """Ghi ON, giữ xung, rồi LUÔN thử OFF kể cả khi sleep/ghi ON/ghi OFF lỗi (FR-P2-01)."""
    on_error = ""
    pulse_error = ""
    off_ok = False
    off_err = ""
    try:
        try:
            ser.write(cmd_on)
            ser.flush()
            _mark_energized(port_name, channel)
        except Exception as exc:
            on_error = _format_exception(exc)
            # Ghi ON lỗi giữa chừng vẫn có thể đã đóng tiếp điểm -> buộc phải OFF.
            _mark_energized(port_name, channel)
        else:
            try:
                time.sleep(pulse_sec)
            except Exception as exc:
                pulse_error = _format_exception(exc)
    finally:
        # try/finally: kể cả BaseException (KeyboardInterrupt/SystemExit) vẫn thử OFF.
        off_ok, off_err = _write_off_with_retry(
            ser, cmd_off, retries=off_retries, retry_delay_sec=off_retry_delay_sec
        )
        if off_ok:
            _mark_deenergized(port_name, channel)
        else:
            _mark_energized(port_name, channel)
            print(
                f"[HTTP_RELAY][CRITICAL] OFF thất bại sau {max(1, int(off_retries))} lần "
                f"trên {port_name}#CH{channel}: {off_err}. Tiếp điểm CÓ THỂ CÒN ON — "
                f"sẽ thử lại trong safe_deenergize_all() lúc shutdown/start.",
                flush=True,
            )

    if not off_ok:
        details = [f"OFF thất bại sau {max(1, int(off_retries))} lần: {off_err}"]
        if on_error:
            details.append(f"ON lỗi: {on_error}")
        if pulse_error:
            details.append(f"sleep lỗi: {pulse_error}")
        return False, "; ".join(details)
    if on_error:
        return False, f"Ghi ON thất bại: {on_error}"
    if pulse_error:
        return False, f"Xung mở lỗi: {pulse_error}"
    return True, port_name


def safe_deenergize_all(
    *,
    baudrate: int = 9600,
    extra_channels: Optional[list[tuple[str, int]]] = None,
    retries: int = RELAY_OFF_RETRIES,
    retry_delay_sec: float = RELAY_OFF_RETRY_DELAY_SEC,
) -> dict:
    """Gửi OFF an toàn tới mọi kênh đang energized (và kênh cấu hình nếu truyền extra_channels).

    Dùng khi service start/stop để không để tiếp điểm ON sau lỗi/restart. Không bao giờ
    ném exception: thiếu pyserial/cổng lỗi được ghi vào `failed` và cờ energized được
    giữ lại để lần sau thử tiếp.
    """
    targets: list[tuple[str, int]] = []
    seen: set[tuple[str, int]] = set()
    for entry in energized_snapshot():
        key = _energized_key(entry["port"], entry["channel"])
        if key not in seen:
            seen.add(key)
            targets.append((entry["port"], entry["channel"]))
    for port, channel in extra_channels or []:
        port_clean = (port or "").strip()
        if not port_clean:
            continue
        key = _energized_key(port_clean, channel)
        if key not in seen:
            seen.add(key)
            targets.append((port_clean, int(channel)))

    result: dict = {"attempted": [], "cleared": [], "failed": []}
    dry_run = os.getenv("RELAY_DRY_RUN", "0") == "1"
    for port, channel in targets:
        item = {"port": port, "channel": int(channel)}
        result["attempted"].append(dict(item))
        if dry_run:
            # Dry-run TUYỆT ĐỐI không được mở cổng COM thật (kể cả lúc start/stop).
            _mark_deenergized(port, channel)
            result["cleared"].append(dict(item))
            continue
        try:
            cmd_off = build_lcus_command(channel, False)
        except ValueError as exc:
            result["failed"].append({**item, "error": str(exc)})
            continue
        if serial is None:
            result["failed"].append({**item, "error": "Thư viện pyserial chưa được cài đặt."})
            continue
        ok = False
        err = ""
        try:
            with _get_port_lock(port):
                with serial.Serial(port, baudrate, timeout=1) as ser:
                    ok, err = _write_off_with_retry(
                        ser, cmd_off, retries=retries, retry_delay_sec=retry_delay_sec
                    )
        except Exception as exc:
            ok, err = False, _format_exception(exc)
        if ok:
            _mark_deenergized(port, channel)
            result["cleared"].append(dict(item))
        else:
            result["failed"].append({**item, "error": err})
            print(
                f"[HTTP_RELAY][CRITICAL] safe_deenergize_all: OFF thất bại trên "
                f"{port}#CH{channel}: {err}",
                flush=True,
            )
    return result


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
    channel: int = 1,
    allow_autodetect: bool = False,
    exclude_ports: Optional[set[str]] = None,
    settle_sec: float = 0.05,
    off_retries: int = RELAY_OFF_RETRIES,
    off_retry_delay_sec: float = RELAY_OFF_RETRY_DELAY_SEC,
) -> tuple[bool, str]:
    """Thực thi đóng/mở tiếp điểm Relay USB LCUS-1/LCUS-2 qua đúng cổng COM và kênh chỉ định.

    Bất biến an toàn (FR-P2-01): lệnh `open` ghi ON rồi LUÔN thử ghi OFF (try/finally +
    retry) trước khi trả kết quả, kể cả khi sleep/ghi ON/ghi OFF lỗi. Cờ `energized`
    được bật khi ON thành công và chỉ tắt khi OFF thành công; nếu OFF thất bại thì
    cờ còn bật để `safe_deenergize_all()` thử lại lúc shutdown/start.
    """
    try:
        cmd_on = build_lcus_command(channel, True)
        cmd_off = build_lcus_command(channel, False)
    except ValueError as exc:
        return False, str(exc)

    if os.getenv("RELAY_DRY_RUN", "0") == "1":
        return True, f"DRY_RUN:{port_name}:CH{int(channel)}:{action}"

    if serial is None:
        return False, "Thư viện pyserial chưa được cài đặt."

    if action == "auto":
        return True, f"AUTO_MODE:{port_name}:CH{int(channel)}"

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
                        ok, detail = _execute_open_pulse(
                            ser,
                            attempt_port,
                            int(channel),
                            cmd_on,
                            cmd_off,
                            pulse_sec=pulse_sec,
                            off_retries=off_retries,
                            off_retry_delay_sec=off_retry_delay_sec,
                        )
                    else:
                        ok, off_err = _write_off_with_retry(
                            ser,
                            cmd_off,
                            retries=off_retries,
                            retry_delay_sec=off_retry_delay_sec,
                        )
                        if ok:
                            _mark_deenergized(attempt_port, int(channel))
                            detail = attempt_port
                        else:
                            detail = (
                                f"OFF thất bại sau {max(1, int(off_retries))} lần: {off_err}"
                            )
                    if ok and settle_sec > 0:
                        try:
                            time.sleep(settle_sec)
                        except Exception:
                            pass
            if ok:
                return True, attempt_port
            last_err = detail
            if _is_energized(attempt_port, int(channel)):
                # OFF thất bại: không thử sang cổng khác khi tiếp điểm có thể còn ON.
                return False, detail
            continue
        except Exception as exc:
            last_err = _format_exception(exc)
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
        in_channel: int = 1,
        out_channel: Optional[int] = None,
        pulse_sec: float = 0.5,
        allow_close_actions: bool = False,
        out_close_channel: Optional[int] = None,
        auto_close_enabled: bool = False,
        auto_close_clear_sec: float = 3.0,
        allowed_gate_types: Optional[set] = None,
    ):
        self.token = token.strip()
        self.in_port = in_port
        self.out_port = out_port
        self.in_channel = int(in_channel)
        if out_channel is None:
            # Cùng 1 cổng COM (LCUS-2) -> mặc định kênh 2 cho làn RA; 2 cổng COM rời (LCUS-1) -> kênh 1.
            self.out_channel = 2 if in_port.strip().upper() == out_port.strip().upper() else 1
        else:
            self.out_channel = int(out_channel)
        self.pulse_sec = max(0.05, float(pulse_sec))
        self.baudrate = baudrate
        self._custom_executor = executor
        self.executor = executor or (lambda p, a, b: execute_serial_relay(p, a, baudrate=b))
        self.allow_unauthenticated = bool(allow_unauthenticated)
        self.allow_autodetect = bool(allow_autodetect)
        self.allow_close_actions = bool(allow_close_actions)
        # Cấu hình tự đóng làn RA: CH2 (mặc định None) là nút ĐÓNG, khác CH1/OUT_OPEN.
        # Chỉ coi là bật khi vừa có cờ vừa có kênh đóng hợp lệ.
        self.out_close_channel = int(out_close_channel) if out_close_channel is not None else None
        self.auto_close_enabled = bool(auto_close_enabled) and self.out_close_channel is not None
        self.auto_close_clear_sec = max(0.0, float(auto_close_clear_sec))
        self.auto_close_suspended = False
        if allowed_gate_types is None:
            self.allowed_gate_types = {"in", "out"}
        else:
            self.allowed_gate_types = {
                str(g).strip().lower() for g in allowed_gate_types if str(g).strip()
            }
        # Tuần tự hoá "kiểm tra trạng thái + phát xung" giữa các request đồng thời.
        self._state_lock = threading.RLock()
        self._auto_close_state = self._new_auto_close_state()

    @staticmethod
    def _new_auto_close_state() -> dict:
        return {
            "armed": False,
            "armed_at": None,
            "occupancy": "unknown",
            "last_observed_at": 0.0,
            "empty_since": None,
            "last_close_at": None,
            "last_close_ok": None,
            "last_error": None,
            "generation": 0,
        }

    def auto_close_snapshot(self) -> dict:
        with self._state_lock:
            st = dict(self._auto_close_state)
        st.update({
            "enabled": self.auto_close_enabled,
            "suspended": self.auto_close_suspended,
            "clear_seconds": self.auto_close_clear_sec,
            "out_close_channel": self.out_close_channel,
        })
        return st

    def configured_channels(self) -> list[tuple[str, int]]:
        """Các kênh relay cần gửi OFF an toàn khi service start/stop."""
        channels: list[tuple[str, int]] = []
        seen: set[tuple[str, int]] = set()
        for port, channel in (
            (self.in_port, self.in_channel),
            (self.out_port, self.out_channel),
            (self.out_port, self.out_close_channel),
        ):
            port_clean = (port or "").strip()
            if not port_clean or channel is None:
                continue
            key = (port_clean.upper(), int(channel))
            if key in seen:
                continue
            seen.add(key)
            channels.append((port_clean, int(channel)))
        return channels

    def _pulse_channel(self, gate_type: str, channel: int) -> tuple[bool, str]:
        """Phát xung OPEN (CH bất kỳ: kênh mở hoặc kênh đóng) qua cổng của làn."""
        port = self.in_port if gate_type == "in" else self.out_port
        if self._custom_executor is not None:
            # Seam cũ cho test: không có tham số channel, chỉ ghi nhận action "open".
            return self._custom_executor(port, "open", self.baudrate)
        other_port = self.out_port if gate_type == "in" else self.in_port
        exclude_ports = set() if other_port.strip().upper() == port.strip().upper() else {other_port}
        return execute_serial_relay(
            port,
            "open",
            baudrate=self.baudrate,
            pulse_sec=self.pulse_sec,
            channel=channel,
            allow_autodetect=self.allow_autodetect,
            exclude_ports=exclude_ports,
        )

    def _after_open(self, gate_type: str, requested_auto_close: bool, armed_at: float) -> None:
        """Ghi nhận một lệnh MỞ thành công; mở MỚI luôn thay thế/clear hẹn cũ."""
        if gate_type != "out":
            return
        st = self._auto_close_state
        st["generation"] += 1
        st["armed"] = False
        st["armed_at"] = None
        st["empty_since"] = None
        st["last_error"] = None
        if (
            requested_auto_close
            and self.auto_close_enabled
            and not self.auto_close_suspended
        ):
            st["armed"] = True
            st["armed_at"] = armed_at

    def handle_auto_close_control(self, payload: dict) -> tuple[int, dict]:
        """Tạm dừng / tiếp tục tự đóng (chỉ cho làn RA)."""
        gate_type = str(payload.get("gate_type", "out")).lower()
        action = str(payload.get("action", "")).lower()
        if gate_type != "out":
            return 422, {"ack": False, "error": "Tự đóng hiện chỉ hỗ trợ làn RA (gate_type=out)."}
        if action not in ("pause", "resume"):
            return 422, {"ack": False, "error": "action phải là 'pause' hoặc 'resume'."}
        with self._state_lock:
            self.auto_close_suspended = action == "pause"
            if action == "pause":
                st = self._auto_close_state
                st["armed"] = False
                st["armed_at"] = None
                st["empty_since"] = None
            snap = self.auto_close_snapshot()
        return 200, {
            "ack": True,
            "action": action,
            "auto_close": snap,
        }

    def handle_lane_state(self, payload: dict) -> tuple[int, dict]:
        """Nhận trạng thái hiện diện từ camera AI; đóng CH2 khi làn trống đủ điều kiện."""
        gate_type = str(payload.get("gate_type", "")).lower()
        state = str(payload.get("state", "")).lower()
        if gate_type != "out":
            return 422, {"ack": False, "error": "lane-state hiện chỉ hỗ trợ làn RA (gate_type=out)."}
        if state not in ("occupied", "clear_confirmed"):
            return 422, {"ack": False, "error": f"state không hợp lệ: {state}"}
        try:
            observed_at = float(payload["observed_at"])
        except (KeyError, TypeError, ValueError):
            return 422, {"ack": False, "error": "observed_at phải là số epoch giây."}

        with self._state_lock:
            st = self._auto_close_state
            if observed_at + 1e-6 < st["last_observed_at"]:
                return 200, {
                    "ack": True,
                    "closed": False,
                    "reason": "stale_lane_state",
                    "auto_close": self.auto_close_snapshot(),
                }
            st["last_observed_at"] = observed_at
            st["occupancy"] = "occupied" if state == "occupied" else "clear"

            if state == "occupied":
                return 200, {
                    "ack": True,
                    "closed": False,
                    "reason": "occupied",
                    "auto_close": self.auto_close_snapshot(),
                }

            try:
                empty_since = float(payload.get("empty_since"))
                clear_seconds = float(payload.get("clear_seconds"))
            except (TypeError, ValueError):
                return 422, {"ack": False, "error": "clear_confirmed cần empty_since và clear_seconds dạng số."}
            st["empty_since"] = empty_since

            def ignored(reason: str) -> tuple[int, dict]:
                return 200, {
                    "ack": True,
                    "closed": False,
                    "reason": reason,
                    "auto_close": self.auto_close_snapshot(),
                }

            if not self.auto_close_enabled:
                return ignored("auto_close_disabled")
            if self.auto_close_suspended:
                return ignored("auto_close_suspended")
            if not st["armed"]:
                return ignored("not_armed")
            # Chống race: clear_confirmed phải có mốc trống SAU lệnh mở hiện hành.
            if st["armed_at"] is None or empty_since < st["armed_at"] - 0.002:
                return ignored("stale_clear_before_open")
            if clear_seconds + 0.05 < self.auto_close_clear_sec:
                return ignored("clear_too_short")

            ok, detail = self._pulse_channel("out", self.out_close_channel)
            st["last_close_ok"] = bool(ok)
            st["last_error"] = None if ok else detail
            st["last_close_at"] = time.time()
            # Dù thành công hay lỗi: chỉ thử đóng một lần cho chu kỳ này.
            st["armed"] = False
            st["armed_at"] = None
            now_iso = datetime.now(timezone.utc).isoformat()
            if ok:
                return 200, {
                    "ack": True,
                    "closed": True,
                    "driver": "http_relay_auto_close",
                    "gate_type": "out",
                    "channel": self.out_close_channel,
                    "port": detail,
                    "ack_at": now_iso,
                    "auto_close": self.auto_close_snapshot(),
                }
            return 503, {
                "ack": False,
                "closed": False,
                "gate_type": "out",
                "channel": self.out_close_channel,
                "error": detail,
                "ack_at": now_iso,
                "auto_close": self.auto_close_snapshot(),
            }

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
        if gate_type not in self.allowed_gate_types:
            return 403, {
                "ack": False,
                "error": f"gate_type={gate_type} không được phép dùng relay (RELAY_ALLOWED_GATE_TYPES).",
            }
        if action not in ("open", "close", "lock", "auto"):
            return 422, {"ack": False, "error": f"action không hợp lệ: {action}"}
        if action in ("close", "lock") and not self.allow_close_actions:
            return 403, {
                "ack": False,
                "error": "Lệnh close/lock đã bị tắt để đảm bảo an toàn (RELAY_ALLOW_CLOSE_ACTIONS=0).",
            }

        with self._state_lock:
            armed_at = time.time()
            port = self.in_port if gate_type == "in" else self.out_port
            channel = self.in_channel if gate_type == "in" else self.out_channel
            if action == "open":
                # Cùng chuỗi xung ON -> chờ pulse_sec -> OFF như trước, áp cho kênh được chọn.
                ok, detail = self._pulse_channel(gate_type, channel)
            elif self._custom_executor is not None:
                ok, detail = self._custom_executor(port, action, self.baudrate)
            else:
                other_port = self.out_port if gate_type == "in" else self.in_port
                exclude_ports = (
                    set() if other_port.strip().upper() == port.strip().upper() else {other_port}
                )
                ok, detail = execute_serial_relay(
                    port,
                    action,
                    baudrate=self.baudrate,
                    pulse_sec=self.pulse_sec,
                    channel=channel,
                    allow_autodetect=self.allow_autodetect,
                    exclude_ports=exclude_ports,
                )
            now_iso = datetime.now(timezone.utc).isoformat()
            if ok:
                if action == "open":
                    self._after_open(gate_type, bool(payload.get("auto_close", False)), armed_at)
                response = {
                    "ack": True,
                    "driver": "http_relay",
                    "gate_type": gate_type,
                    "action": action,
                    "channel": channel,
                    "port": detail,
                    "ack_at": now_iso,
                    "energized": _is_energized(port, channel),
                }
                if gate_type == "out" and action == "open":
                    response["auto_close_armed"] = self._auto_close_state["armed"]
                    response["auto_close_generation"] = self._auto_close_state["generation"]
                return 200, response
            return 503, {
                "ack": False,
                "driver": "http_relay",
                "gate_type": gate_type,
                "action": action,
                "channel": channel,
                "error": detail,
                "ack_at": now_iso,
                "energized": _is_energized(port, channel),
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
                energized = energized_snapshot()
                self._send_json(200, {
                    "status": "ok",
                    "in_port": controller.in_port,
                    "out_port": controller.out_port,
                    "in_channel": controller.in_channel,
                    "out_channel": controller.out_channel,
                    "pulse_sec": controller.pulse_sec,
                    "allow_close_actions": controller.allow_close_actions,
                    "allowed_gate_types": sorted(controller.allowed_gate_types),
                    "auto_close": controller.auto_close_snapshot(),
                    "energized": energized,
                    "energized_count": len(energized),
                })
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self):
            if self.path not in ("/barrier", "/api/barrier", "/", "/lane-state", "/auto-close"):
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

            if not isinstance(payload, dict):
                payload = {}
            if self.path == "/lane-state":
                status_code, resp = controller.handle_lane_state(payload)
            elif self.path == "/auto-close":
                status_code, resp = controller.handle_auto_close_control(payload)
            else:
                status_code, resp = controller.handle_command(payload)
            self._send_json(status_code, resp)

        def log_message(self, format, *args):
            print(f"[HTTP_RELAY] {self.address_string()} - {format % args}", flush=True)

    return RelayRequestHandler


class _ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def _install_shutdown_signal_handlers() -> None:
    """Ép SIGINT/SIGTERM đi qua finally của main để gửi OFF an toàn trước khi thoát."""

    def _raise_keyboard_interrupt(signum, _frame):
        raise KeyboardInterrupt(f"signal {signum}")

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _raise_keyboard_interrupt)
        except (ValueError, OSError):
            # Không phải main thread (hoặc nền tảng không hỗ trợ) -> bỏ qua an toàn.
            pass


def main():
    load_dotenv()
    host = os.getenv("RELAY_HTTP_HOST", "127.0.0.1")
    port = int(os.getenv("RELAY_HTTP_PORT", "8787"))
    in_port = os.getenv("RELAY_IN_PORT", "COM13")
    out_port = os.getenv("RELAY_OUT_PORT", in_port)
    in_channel = int(os.getenv("RELAY_IN_CHANNEL", "1"))
    raw_out_ch = (os.getenv("RELAY_OUT_CHANNEL") or "").strip()
    out_channel = int(raw_out_ch) if raw_out_ch else None
    raw_close_ch = (os.getenv("RELAY_OUT_CLOSE_CHANNEL") or "").strip()
    out_close_channel = int(raw_close_ch) if raw_close_ch else None
    raw_allowed = (os.getenv("RELAY_ALLOWED_GATE_TYPES") or "in,out").strip()
    allowed_gate_types = {
        part.strip().lower() for part in raw_allowed.split(",") if part.strip()
    }
    pulse_sec = float(os.getenv("RELAY_PULSE_SEC", "0.5"))
    controller = RelayController(
        token=os.getenv("GATE_BARRIER_RELAY_TOKEN", ""),
        in_port=in_port,
        out_port=out_port,
        baudrate=int(os.getenv("RELAY_BAUDRATE", "9600")),
        allow_unauthenticated=(os.getenv("RELAY_ALLOW_UNAUTHENTICATED", "0") == "1"),
        allow_autodetect=(os.getenv("RELAY_ALLOW_AUTODETECT", "0") == "1"),
        in_channel=in_channel,
        out_channel=out_channel,
        pulse_sec=pulse_sec,
        allow_close_actions=(os.getenv("RELAY_ALLOW_CLOSE_ACTIONS", "0") == "1"),
        out_close_channel=out_close_channel,
        auto_close_enabled=(os.getenv("RELAY_AUTO_CLOSE_ENABLED", "0") == "1"),
        auto_close_clear_sec=float(os.getenv("RELAY_AUTO_CLOSE_CLEAR_SEC", "3.0")),
        allowed_gate_types=allowed_gate_types,
    )
    safety_channels = controller.configured_channels()
    # FR-P2-01: start an toàn — gửi OFF tới mọi kênh cấu hình + kênh còn energized.
    try:
        startup = safe_deenergize_all(
            baudrate=controller.baudrate, extra_channels=safety_channels
        )
        if startup["failed"]:
            print(
                f"[HTTP_RELAY] CANH BAO: safe-deenergize lúc start lỗi "
                f"{len(startup['failed'])} kênh (sẽ thử lại khi stop).",
                flush=True,
            )
    except Exception as exc:
        print(f"[HTTP_RELAY] CANH BAO: safe-deenergize lúc start lỗi: {exc}", flush=True)
    server = _ReusableThreadingHTTPServer((host, port), make_handler(controller))
    print(
        f"[HTTP_RELAY] Listening on http://{host}:{port} "
        f"(IN={controller.in_port}#CH{controller.in_channel}, "
        f"OUT={controller.out_port}#CH{controller.out_channel}, pulse={controller.pulse_sec}s, "
        f"allowed={sorted(controller.allowed_gate_types)}, "
        f"auto_close={controller.auto_close_enabled}/{controller.out_close_channel}),",
        flush=True,
    )
    if os.getenv("RELAY_AUTO_CLOSE_ENABLED", "0") == "1" and not controller.auto_close_enabled:
        print("[HTTP_RELAY] CANH BAO: RELAY_AUTO_CLOSE_ENABLED=1 nhung RELAY_OUT_CLOSE_CHANNEL chua hop le -> TAT auto-close.", flush=True)
    _install_shutdown_signal_handlers()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[HTTP_RELAY] Stopped.", flush=True)
    finally:
        try:
            # FR-P2-01: stop an toàn — OFF mọi kênh cấu hình + kênh còn energized.
            safe_deenergize_all(
                baudrate=controller.baudrate, extra_channels=safety_channels
            )
        except Exception as exc:
            print(f"[HTTP_RELAY] CANH BAO: safe-deenergize lúc stop lỗi: {exc}", flush=True)
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
