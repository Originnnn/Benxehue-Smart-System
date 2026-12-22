#!/usr/bin/env python3
"""
EDGE PREFLIGHT CHECK - KIỂM TRA TIỀN VẬN HÀNH CỔNG BẾN XE HUẾ
==============================================================
Trả lời câu hỏi: "Cắm điện + nối dây là barie tự mở được chưa?"

Script kiểm tra TOÀN BỘ chuỗi phụ thuộc mà một lần quẹt thẻ phải đi qua:

    [Tem UHF] -> [S130L] -> [rfid_hardware_bridge.py] -> [Laravel API]
              -> [RfidEventProcessor] -> [GateBarrierService]
              -> [http_relay_server.py] -> [USB Relay CH340] -> [Barie]

Mỗi mắt xích được kiểm tra độc lập và báo ĐẠT / KHÔNG ĐẠT kèm cách khắc phục.
Chỉ khi TẤT CẢ đều ĐẠT thì "cắm điện là chạy".

Cách dùng:
    python scripts/edge_preflight_check.py
    python scripts/edge_preflight_check.py --gate in
    python scripts/edge_preflight_check.py --gate out
    python scripts/edge_preflight_check.py --skip-reader   # chưa có thiết bị

Hồ sơ làn (FR-P2-04): in = RFID_IN_01 / 192.168.1.116, out = RFID_OUT_01 / 192.168.1.191.
Override riêng làn bằng RFID_IN_* hoặc RFID_OUT_* (READER_CODE, TCP_HOST, TCP_PORT,
TRANSPORT, COM_PORT). Biến chung RFID_* chỉ được dùng khi RFID_GATE_TYPE trùng làn.
"""

import argparse
import json
import os
import socket
import sys
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urlparse

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import requests

from edge_env import load_dotenv
import rfid_hardware_bridge as bridge


def _configure_console_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()


class Check:
    """Một mắt xích trong chuỗi vận hành."""

    def __init__(self, name: str, passed: bool, detail: str, fix: str = ""):
        self.name = name
        self.passed = passed
        self.detail = detail
        self.fix = fix


def _tcp_reachable(host: str, port: int, timeout: float = 2.0) -> Tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"{host}:{port} mở"
    except OSError as exc:
        return False, f"{host}:{port} — {exc}"


# Hồ sơ mặc định theo làn (FR-P2-04). Biến riêng của làn có tiền tố
# RFID_IN_* / RFID_OUT_* (ví dụ RFID_OUT_READER_CODE, RFID_OUT_TCP_HOST,
# RFID_OUT_TCP_PORT, RFID_OUT_TRANSPORT, RFID_OUT_COM_PORT) luôn thắng.
# Biến chung RFID_* chỉ được dùng khi RFID_GATE_TYPE trùng làn đang kiểm tra.
GATE_PROFILES = {
    "in": {
        "reader_code": "RFID_IN_01",
        "rfid_tcp_host": "192.168.1.116",
        "rfid_tcp_port": 9090,
        "rfid_com_port": "COM3",
    },
    "out": {
        "reader_code": "RFID_OUT_01",
        "rfid_tcp_host": "192.168.1.191",
        "rfid_tcp_port": 9090,
        "rfid_com_port": "COM3",
    },
}


def _normalize_gate_type(gate_type: str) -> str:
    gate = (gate_type or "").strip().lower()
    if gate not in GATE_PROFILES:
        raise ValueError(f"gate_type không hợp lệ: {gate_type!r} (chỉ nhận 'in' hoặc 'out')")
    return gate


def _env_str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip()


def _parse_gate_type_list(raw: str) -> set:
    return {part.strip().lower() for part in (raw or "").split(",") if part.strip()}


def build_gate_profile(gate_type: str, env=None) -> dict:
    """Dựng hồ sơ kiểm tra đúng làn `gate_type` (FR-P2-04).

    Thứ tự ưu tiên cho reader_code / TCP host / port / transport / COM:
      1. Biến riêng làn: RFID_IN_* hoặc RFID_OUT_*.
      2. Biến chung RFID_* CHỈ KHI RFID_GATE_TYPE trùng làn đang kiểm tra.
      3. Mặc định của làn: in = RFID_IN_01/192.168.1.116,
         out = RFID_OUT_01/192.168.1.191.
    """
    gate = _normalize_gate_type(gate_type)
    src = os.environ if env is None else env
    defaults = GATE_PROFILES[gate]
    gate_upper = gate.upper()
    base = bridge.load_bridge_config(src)
    generic_lane = (src.get("RFID_GATE_TYPE") or "in").strip().lower()
    generic_allowed = generic_lane == gate

    def pick(suffix: str, generic_key: str, default: str) -> str:
        lane_raw = src.get(f"RFID_{gate_upper}_{suffix}")
        if lane_raw is not None and str(lane_raw).strip():
            return str(lane_raw).strip()
        if generic_allowed:
            generic_raw = src.get(generic_key)
            if generic_raw is not None and str(generic_raw).strip():
                return str(generic_raw).strip()
        return default

    tcp_port_raw = pick("TCP_PORT", "RFID_TCP_PORT", str(defaults["rfid_tcp_port"]))
    try:
        tcp_port = int(tcp_port_raw)
    except (TypeError, ValueError):
        raise ValueError(f"RFID_{gate_upper}_TCP_PORT không phải số nguyên: {tcp_port_raw!r}")

    profile = dict(base)
    profile.update(
        {
            "gate_type": gate,
            "reader_code": pick("READER_CODE", "RFID_READER_CODE", defaults["reader_code"]),
            "rfid_transport": pick("TRANSPORT", "RFID_TRANSPORT", "tcp").lower(),
            "rfid_tcp_host": pick("TCP_HOST", "RFID_TCP_HOST", defaults["rfid_tcp_host"]),
            "rfid_tcp_port": tcp_port,
            "rfid_com_port": pick("COM_PORT", "RFID_COM_PORT", defaults["rfid_com_port"]),
        }
    )
    return profile


def _backend_target(cfg: dict) -> Tuple[Optional[str], Optional[int], str]:
    """Tách scheme/host/port từ laravel_api_url; trả (host, port, lỗi)."""
    raw = (cfg.get("laravel_api_url") or "").strip()
    if not raw:
        return None, None, "LARAVEL_RFID_API_URL TRỐNG"
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        return None, None, f"scheme '{parsed.scheme}' không hợp lệ (chỉ http/https): {raw}"
    if not parsed.hostname:
        return None, None, f"URL thiếu host: {raw}"
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        return None, None, f"port không hợp lệ trong {raw}: {exc}"
    return parsed.hostname, port, ""


def _backend_base(cfg: dict) -> str:
    raw = (cfg.get("laravel_api_url") or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return raw.split("/api/v1/")[0]


def _relay_http_target() -> Tuple[str, int]:
    host = _env_str("RELAY_HTTP_HOST", "127.0.0.1") or "127.0.0.1"
    port_raw = _env_str("RELAY_HTTP_PORT", "8787") or "8787"
    try:
        port = int(port_raw)
    except ValueError:
        port = 8787
    # 0.0.0.0 là địa chỉ listen, không phải đích kết nối trên Windows.
    probe_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    return probe_host, port


def _whitelist_headers(cfg: dict) -> dict:
    return bridge.EdgeOfflineResolver()._auth_headers(
        device_code=cfg["reader_code"], raw_body=""
    )


def _whitelist_request(cfg: dict):
    """GET whitelist kèm HMAC của đúng làn; trả (data, lỗi_mô_tả)."""
    url = f"{_backend_base(cfg)}/api/v1/gate/offline-whitelist"
    try:
        resp = requests.get(url, headers=_whitelist_headers(cfg), timeout=5.0)
    except requests.exceptions.RequestException as exc:
        return None, f"Lỗi mạng — {exc}"
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    try:
        body = resp.json()
    except ValueError as exc:
        return None, f"JSON lỗi — {exc}"
    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        return None, "JSON không có object data"
    return data, ""


def check_backend_url_listen(cfg: dict) -> Check:
    """Xác nhận scheme/host/port của LARAVEL_RFID_API_URL thực sự listen (FR-04.4)."""
    host, port, error = _backend_target(cfg)
    if error:
        return Check(
            "URL backend listen",
            False,
            error,
            "Đặt LARAVEL_RFID_API_URL=http://127.0.0.1:8000/api/v1/rfid/event "
            "(hoặc URL HTTPS thật; HTTPS mặc định cổng 443).",
        )
    ok, detail = _tcp_reachable(host, port)
    if ok:
        return Check(
            "URL backend listen",
            True,
            f"{host}:{port} mở (tách từ LARAVEL_RFID_API_URL)",
        )
    return Check(
        "URL backend listen",
        False,
        f"Không kết nối được {host}:{port} — backend chưa listen ({detail})",
        "Chạy `php artisan serve --host=0.0.0.0 --port=8000` hoặc kiểm tra "
        "Nginx/PHP-FPM; sửa scheme/host/port trong LARAVEL_RFID_API_URL nếu trỏ nhầm.",
    )


def check_gate_api_key(cfg: dict) -> Check:
    key = cfg.get("gate_api_key") or ""
    if key:
        return Check("GATE_DEVICE_API_KEY", True, f"đã cấu hình ({len(key)} ký tự)")
    return Check(
        "GATE_DEVICE_API_KEY",
        False,
        "TRỐNG — VerifyGateDevice sẽ trả 401, bridge không gửi được sự kiện nào",
        "Đặt GATE_DEVICE_API_KEY=<chuỗi bí mật> trong kiosk_rental/.env "
        "(và cùng giá trị trong biến môi trường của service NSSM).",
    )


def check_backend_reachable(cfg: dict) -> Check:
    base = _backend_base(cfg)
    url = f"{base}/api/v1/gate/offline-whitelist"
    try:
        resp = requests.get(url, timeout=4.0)
    except requests.exceptions.RequestException as exc:
        return Check(
            "Backend Laravel phản hồi",
            False,
            f"Không kết nối được {base} — {exc}",
            "Chạy `php artisan serve --host=0.0.0.0 --port=8000` trong kiosk_rental/ "
            "hoặc bật Nginx/Apache; kiểm tra APP_URL trong .env.",
        )
    if resp.status_code == 401:
        return Check(
            "Backend Laravel phản hồi",
            True,
            f"HTTP 401 (đúng — endpoint yêu cầu xác thực thiết bị, backend đang chạy)",
        )
    if resp.status_code == 200:
        return Check("Backend Laravel phản hồi", True, "HTTP 200")
    return Check(
        "Backend Laravel phản hồi",
        False,
        f"HTTP {resp.status_code}",
        "Xem logs/laravel.log để biết chi tiết lỗi.",
    )


def check_backend_auth(cfg: dict) -> Check:
    """Gọi thật endpoint whitelist kèm HMAC để xác nhận khoá thiết bị đúng."""
    key = cfg.get("gate_api_key") or ""
    if not key:
        return Check(
            "Xác thực thiết bị với backend",
            False,
            "Bỏ qua — chưa có GATE_DEVICE_API_KEY",
            "Đặt GATE_DEVICE_API_KEY trước.",
        )
    base = _backend_base(cfg)
    url = f"{base}/api/v1/gate/offline-whitelist"
    headers = _whitelist_headers(cfg)
    try:
        resp = requests.get(url, headers=headers, timeout=5.0)
    except requests.exceptions.RequestException as exc:
        return Check("Xác thực thiết bị với backend", False, f"Lỗi mạng — {exc}")
    if resp.status_code == 200:
        return Check("Xác thực thiết bị với backend", True, "HTTP 200 — HMAC hợp lệ")
    if resp.status_code == 401:
        return Check(
            "Xác thực thiết bị với backend",
            False,
            "HTTP 401 — khoá thiết bị không khớp",
            "GATE_DEVICE_API_KEY trong .env của bridge phải TRÙNG với .env của Laravel. "
            "Nếu dùng GATE_DEVICE_KEYS_JSON thì thêm reader_code vào danh sách khoá.",
        )
    return Check(
        "Xác thực thiết bị với backend",
        False,
        f"HTTP {resp.status_code}",
        "Kiểm tra GATE_DEVICE_AUTH_ENABLED và GATE_DEVICE_TIMESTAMP_TOLERANCE "
        "(mặc định 30s; đồng hồ edge lệch quá 30s hoặc nonce bị replay cũng gây 401).",
    )


def check_barrier_driver() -> Check:
    driver = (_env_str("GATE_BARRIER_DRIVER", "cache") or "cache").lower()
    if driver == "http_relay":
        return Check("Driver barie", True, "http_relay — điều khiển relay thật")
    return Check(
        "Driver barie",
        False,
        f"'{driver}' — barie CHỈ mô phỏng trong cache, KHÔNG mở thật",
        "Đặt GATE_BARRIER_DRIVER=http_relay trong kiosk_rental/.env rồi "
        "`php artisan config:clear`.",
    )


def check_barrier_endpoints(gate_type: str) -> Check:
    gate = _normalize_gate_type(gate_type)
    env_name = f"GATE_BARRIER_{gate.upper()}_URL"
    url = _env_str(env_name)
    name = f"URL điều khiển barie làn {gate.upper()}"
    if not url:
        return Check(
            name,
            False,
            f"Thiếu {env_name}",
            f"Đặt {env_name}=http://127.0.0.1:8787/barrier trong kiosk_rental/.env.",
        )
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return Check(
            name,
            False,
            f"{env_name} không phải URL http(s) hợp lệ: {url}",
            f"Đặt {env_name}=http://127.0.0.1:8787/barrier.",
        )
    return Check(name, True, f"{env_name}={url}")


def check_hardware_gate_types(gate_type: str) -> Check:
    """Laravel (GateBarrierService) chỉ cho mở barie các làn trong danh sách này."""
    gate = _normalize_gate_type(gate_type)
    raw = _env_str("GATE_BARRIER_HARDWARE_GATE_TYPES")
    name = "Quyền barie phần cứng (Laravel)"
    allowed = _parse_gate_type_list(raw)
    if not raw:
        return Check(
            name,
            False,
            f"GATE_BARRIER_HARDWARE_GATE_TYPES TRỐNG — không xác nhận được Laravel cho phép làn {gate.upper()}",
            f"Đặt GATE_BARRIER_HARDWARE_GATE_TYPES={gate} (hoặc danh sách có '{gate}') "
            "trong kiosk_rental/.env rồi chạy `php artisan config:clear`.",
        )
    if gate not in allowed:
        return Check(
            name,
            False,
            f"GATE_BARRIER_HARDWARE_GATE_TYPES='{raw}' KHÔNG chứa '{gate}' — GateBarrierService sẽ chặn làn này",
            f"Thêm '{gate}' vào GATE_BARRIER_HARDWARE_GATE_TYPES (hiện '{raw}') nếu làn này "
            "thực sự được phép mở barie; sau đó chạy `php artisan config:clear`.",
        )
    return Check(name, True, f"GATE_BARRIER_HARDWARE_GATE_TYPES='{raw}' chứa '{gate}'")


def check_relay_health(gate_type: str) -> Check:
    """/health phải được gọi thật và allowed_gate_types phải chứa làn đang kiểm tra."""
    gate = _normalize_gate_type(gate_type)
    name = f"HTTP Relay /health & allowed_gate_types (làn {gate.upper()})"
    host, port = _relay_http_target()
    url = f"http://{host}:{port}/health"
    try:
        resp = requests.get(url, timeout=4.0)
    except requests.exceptions.RequestException as exc:
        return Check(
            name,
            False,
            f"Không gọi được {url} — {exc}",
            "Chạy `python scripts/http_relay_server.py` hoặc bật service NSSM BXH_HttpRelay.",
        )
    if resp.status_code != 200:
        return Check(
            name,
            False,
            f"GET {url} trả HTTP {resp.status_code}",
            "Kiểm tra relay server và cổng RELAY_HTTP_HOST/RELAY_HTTP_PORT trong .env.",
        )
    try:
        body = resp.json()
    except ValueError as exc:
        return Check(name, False, f"{url} không trả JSON — {exc}")
    if not isinstance(body, dict):
        return Check(name, False, f"{url} trả JSON không phải object")
    allowed_raw = body.get("allowed_gate_types")
    allowed = (
        _parse_gate_type_list(",".join(str(item) for item in allowed_raw))
        if isinstance(allowed_raw, list)
        else set()
    )
    if not isinstance(allowed_raw, list) or not allowed:
        return Check(
            name,
            False,
            f"{url} không trả allowed_gate_types — không xác nhận được quyền làn {gate.upper()}",
            "Cập nhật http_relay_server.py (bản có /health.allowed_gate_types) rồi khởi động lại relay.",
        )
    if gate not in allowed:
        return Check(
            name,
            False,
            f"/health.allowed_gate_types={sorted(allowed)} KHÔNG chứa '{gate}' — relay sẽ trả 403",
            f"Đặt RELAY_ALLOWED_GATE_TYPES có '{gate}' rồi khởi động lại service BXH_HttpRelay.",
        )
    env_raw = _env_str("RELAY_ALLOWED_GATE_TYPES")
    if not env_raw:
        return Check(
            name,
            False,
            "RELAY_ALLOWED_GATE_TYPES TRỐNG — không xác nhận được cấu hình relay theo làn "
            f"(/health báo allowed_gate_types={sorted(allowed)})",
            f"Đặt RELAY_ALLOWED_GATE_TYPES={gate} (hoặc danh sách có '{gate}') trong .env "
            "rồi khởi động lại service BXH_HttpRelay.",
        )
    if gate not in _parse_gate_type_list(env_raw):
        return Check(
            name,
            False,
            f"RELAY_ALLOWED_GATE_TYPES='{env_raw}' KHÔNG chứa '{gate}' "
            f"(lệch với /health={sorted(allowed)}) — sửa .env rồi khởi động lại relay",
            f"Thêm '{gate}' vào RELAY_ALLOWED_GATE_TYPES rồi khởi động lại service BXH_HttpRelay.",
        )
    return Check(name, True, f"{url} OK; allowed_gate_types={sorted(allowed)} chứa '{gate}'")


def check_relay_server() -> Check:
    host, port = _relay_http_target()
    ok, detail = _tcp_reachable(host, port)
    if ok:
        return Check("HTTP Relay Server", True, detail)
    return Check(
        "HTTP Relay Server",
        False,
        detail,
        "Chạy `python scripts/http_relay_server.py` hoặc bật service NSSM BXH_HttpRelay.",
    )


def check_relay_token() -> Check:
    token = _env_str("GATE_BARRIER_RELAY_TOKEN")
    allow_unauth = _env_str("RELAY_ALLOW_UNAUTHENTICATED", "0") == "1"
    if token:
        return Check("Token HTTP Relay", True, f"đã cấu hình ({len(token)} ký tự)")
    if allow_unauth:
        return Check(
            "Token HTTP Relay",
            True,
            "TRỐNG nhưng RELAY_ALLOW_UNAUTHENTICATED=1 (chỉ dùng khi thử nghiệm nội bộ)",
        )
    return Check(
        "Token HTTP Relay",
        False,
        "TRỐNG — relay server sẽ từ chối mọi lệnh mở barie (401)",
        "Đặt GATE_BARRIER_RELAY_TOKEN=<chuỗi bí mật> trong kiosk_rental/.env; "
        "relay server và Laravel phải dùng CÙNG giá trị.",
    )


def check_reader(cfg: dict) -> Check:
    if cfg["rfid_transport"] != "tcp":
        return Check(
            "Đầu đọc S130L",
            True,
            f"transport=serial ({cfg['rfid_com_port']}) — bỏ qua kiểm tra TCP",
        )
    ok, detail = _tcp_reachable(cfg["rfid_tcp_host"], cfg["rfid_tcp_port"])
    if ok:
        return Check("Đầu đọc S130L", True, detail)
    return Check(
        "Đầu đọc S130L",
        False,
        detail,
        f"Kiểm tra nguồn 12V, cáp RJ45, và IP thật của đầu đọc (đang cấu hình "
        f"{cfg['rfid_tcp_host']}:{cfg['rfid_tcp_port']}). Đổi bằng "
        f"RFID_{str(cfg.get('gate_type', 'in')).upper()}_TCP_HOST / "
        f"RFID_{str(cfg.get('gate_type', 'in')).upper()}_TCP_PORT trong .env.",
    )


def check_reader_code(cfg: dict) -> Check:
    """reader_code phải khớp bảng gate_readers, nếu không dashboard báo offline."""
    name = "Mã đầu đọc khớp CSDL"
    data, error = _whitelist_request(cfg)
    if data is None:
        return Check(
            name,
            False,
            f"Không đọc được whitelist để đối chiếu — {error}",
            "Sửa lỗi kết nối/xác thực backend trước.",
        )

    reader_lists = [
        data.get(key)
        for key in ("readers", "gate_readers")
        if isinstance(data.get(key), list)
    ]
    if not reader_lists:
        return Check(
            name,
            False,
            f"API không trả danh sách readers/gate_readers — không thể đối chiếu {cfg['reader_code']}",
            "Bổ sung readers (gate_readers) vào /api/v1/gate/offline-whitelist; "
            "preflight fail-closed khi không xác minh được.",
        )
    readers = [item for items in reader_lists for item in items]
    codes = set()
    for reader in readers:
        code = reader.get("reader_code") if isinstance(reader, dict) else reader
        if code is not None and str(code).strip():
            codes.add(str(code).strip())
    if not codes:
        return Check(
            name,
            False,
            "Danh sách readers/gate_readers rỗng — không thể đối chiếu "
            f"{cfg['reader_code']}",
            "Kiểm tra bảng gate_readers và API /api/v1/gate/offline-whitelist.",
        )
    if cfg["reader_code"] in codes:
        return Check("Mã đầu đọc khớp CSDL", True, f"{cfg['reader_code']} có trong gate_readers")
    return Check(
        name,
        False,
        f"{cfg['reader_code']} KHÔNG có trong gate_readers ({', '.join(sorted(codes))})",
        "Đặt RFID_<IN|OUT>_READER_CODE trùng mã trong bảng gate_readers "
        "(seed mặc định: RFID_IN_01 / RFID_OUT_01).",
    )


def check_rf_profile(cfg: dict) -> Check:
    if not cfg.get("rfid_configure_rf"):
        return Check(
            "Cấu hình vùng tần số",
            True,
            "RFID_S130L_CONFIGURE_RF=0 — bridge không tự đổi tần số (khuyến nghị khi mới lắp)",
        )
    try:
        profile = bridge.load_rf_profile()
        if profile is None:
            return Check("Cấu hình vùng tần số", True, "không bật")
        warnings = profile.validate()
        detail = f"region={profile.region}, power={profile.power_dbm} dBm"
        if warnings:
            return Check(
                "Cấu hình vùng tần số",
                False,
                f"{detail} — {'; '.join(warnings)}",
                "Chạy scripts/rfid_acceptance_check.py để biết mã vùng thực tế của máy.",
            )
        return Check("Cấu hình vùng tần số", True, detail)
    except (ValueError, TypeError) as exc:
        return Check(
            "Cấu hình vùng tần số",
            False,
            f"Cấu hình không hợp lệ — {exc}",
            "Kiểm tra RFID_S130L_RF_REGION / RFID_S130L_POWER_DBM trong .env.",
        )


def check_tags(cfg: dict) -> Check:
    """Thiếu danh sách tem active là FAIL — quẹt thẻ sẽ ra UNKNOWN."""
    name = "Tem RFID đã đăng ký"
    data, error = _whitelist_request(cfg)
    if data is None:
        return Check(
            name,
            False,
            f"Không đọc được whitelist — {error}",
            "Sửa lỗi kết nối/xác thực backend trước.",
        )

    tag_lists = [
        data.get(key)
        for key in ("rfid_tags", "tags")
        if isinstance(data.get(key), list)
    ]
    if not tag_lists:
        return Check(
            name,
            False,
            "API không trả danh sách tem (thiếu rfid_tags/tags) — không xác nhận được tem nào active",
            "Kiểm tra /api/v1/gate/offline-whitelist trả rfid_tags; "
            "đăng ký tem RFID active gắn với xe active.",
        )
    tags = [item for items in tag_lists for item in items]
    if not tags:
        return Check(
            name,
            False,
            "0 tem RFID active trong whitelist — quẹt thẻ sẽ ra UNKNOWN",
            "Đăng ký tem RFID active gắn với xe active rồi đồng bộ lại whitelist.",
        )
    return Check(name, True, f"{len(tags)} tem active trong whitelist")


def _print_report(gate: str, cfg: Optional[dict], checks: List[Check]) -> int:
    print("=" * 78)
    print("  KIỂM TRA TIỀN VẬN HÀNH CỔNG RFID — BẾN XE HUẾ")
    print("=" * 78)
    print(f"• Làn kiểm tra : {gate.upper()}")
    if cfg is not None:
        print(f"• Mã đầu đọc   : {cfg['reader_code']}")
        print(f"• Backend API  : {cfg['laravel_api_url']}")
        print(f"• Đầu đọc      : {cfg['rfid_transport']} {cfg['rfid_tcp_host']}:{cfg['rfid_tcp_port']}")
    print("-" * 78)

    for check in checks:
        marker = "ĐẠT    " if check.passed else "KHÔNG ĐẠT"
        print(f"[{marker}] {check.name}: {check.detail}")
        if not check.passed and check.fix:
            print(f"           -> Khắc phục: {check.fix}")

    failed = [c for c in checks if not c.passed]
    print("-" * 78)
    if not failed:
        print("KẾT LUẬN: ĐẠT — chuỗi vận hành đầy đủ, quẹt thẻ sẽ mở được barie.")
        return 0

    print(f"KẾT LUẬN: KHÔNG ĐẠT — còn {len(failed)} mắt xích chưa sẵn sàng:")
    for check in failed:
        print(f"  • {check.name}")
    print("\nCắm điện + nối dây là CHƯA đủ. Sửa hết các mục trên rồi chạy lại script này.")
    return 1


def run(gate_type: str, skip_reader: bool) -> int:
    env_source = load_dotenv()
    gate = _normalize_gate_type(gate_type)
    try:
        cfg = build_gate_profile(gate)
    except ValueError as exc:
        return _print_report(
            gate,
            None,
            [
                Check(
                    "Hồ sơ làn",
                    False,
                    str(exc),
                    "Kiểm tra RFID_<IN|OUT>_TCP_PORT (và các biến RFID_*_*) trong .env.",
                )
            ],
        )
    checks: List[Check] = [
        Check(
            "Nạp cấu hình .env",
            bool(env_source),
            env_source or "Không tìm thấy kiosk_rental/.env",
            "Tạo file kiosk_rental/.env từ .env.example rồi chạy `php artisan key:generate`.",
        ),
        check_gate_api_key(cfg),
        check_backend_url_listen(cfg),
        check_backend_reachable(cfg),
        check_backend_auth(cfg),
        check_barrier_driver(),
        check_barrier_endpoints(gate),
        check_hardware_gate_types(gate),
        check_relay_server(),
        check_relay_health(gate),
        check_relay_token(),
        check_reader_code(cfg),
        check_rf_profile(cfg),
        check_tags(cfg),
    ]
    if not skip_reader:
        checks.append(check_reader(cfg))
    return _print_report(gate, cfg, checks)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kiểm tra tiền vận hành toàn bộ chuỗi cổng RFID Bến xe Huế."
    )
    parser.add_argument("--gate", choices=["in", "out"], default="in", help="Làn cần kiểm tra")
    parser.add_argument(
        "--skip-reader",
        action="store_true",
        help="Bỏ qua kiểm tra TCP tới đầu đọc (khi thiết bị chưa về)",
    )
    parser.add_argument("--json", default="", help="Ghi kết quả ra file JSON")
    args = parser.parse_args()

    exit_code = run(args.gate, args.skip_reader)

    if args.json:
        try:
            cfg = build_gate_profile(args.gate)
        except ValueError:
            cfg = {}
        payload = {
            "gate_type": args.gate,
            "reader_code": cfg.get("reader_code", ""),
            "tcp_host": cfg.get("rfid_tcp_host", ""),
            "tcp_port": cfg.get("rfid_tcp_port", 0),
            "laravel_api_url": cfg.get("laravel_api_url", ""),
            "passed": exit_code == 0,
        }
        Path(args.json).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\n[REPORT] Đã ghi {args.json}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
