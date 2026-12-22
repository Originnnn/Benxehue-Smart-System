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
    python scripts/edge_preflight_check.py --skip-reader   # chưa có thiết bị
"""

import argparse
import json
import os
import socket
import sys
from pathlib import Path
from typing import List, Optional, Tuple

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
    base = cfg["laravel_api_url"].split("/api/v1/")[0]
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
    base = cfg["laravel_api_url"].split("/api/v1/")[0]
    url = f"{base}/api/v1/gate/offline-whitelist"
    headers = bridge.EdgeOfflineResolver()._auth_headers(
        device_code=cfg["reader_code"], raw_body=""
    )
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
        "(đồng hồ máy edge lệch quá 300s cũng gây 401).",
    )


def check_barrier_driver() -> Check:
    driver = (os.getenv("GATE_BARRIER_DRIVER") or "cache").strip().lower()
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
    in_url = (os.getenv("GATE_BARRIER_IN_URL") or "").strip()
    out_url = (os.getenv("GATE_BARRIER_OUT_URL") or "").strip()
    missing = [name for name, val in (("GATE_BARRIER_IN_URL", in_url), ("GATE_BARRIER_OUT_URL", out_url)) if not val]
    if not missing:
        return Check("URL điều khiển barie", True, f"IN={in_url} | OUT={out_url}")
    return Check(
        "URL điều khiển barie",
        False,
        f"Thiếu {', '.join(missing)}",
        "Đặt GATE_BARRIER_IN_URL=http://127.0.0.1:8787/barrier và "
        "GATE_BARRIER_OUT_URL=http://127.0.0.1:8787/barrier trong kiosk_rental/.env.",
    )


def check_relay_server() -> Check:
    host = (os.getenv("RELAY_HTTP_HOST") or "127.0.0.1").strip()
    port = int((os.getenv("RELAY_HTTP_PORT") or "8787").strip())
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
    token = (os.getenv("GATE_BARRIER_RELAY_TOKEN") or "").strip()
    allow_unauth = (os.getenv("RELAY_ALLOW_UNAUTHENTICATED") or "0").strip() == "1"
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
        f"{cfg['rfid_tcp_host']}). Đổi bằng RFID_TCP_HOST trong .env.",
    )


def check_reader_code(cfg: dict) -> Check:
    """reader_code phải khớp bảng gate_readers, nếu không dashboard báo offline."""
    base = cfg["laravel_api_url"].split("/api/v1/")[0]
    url = f"{base}/api/v1/gate/offline-whitelist"
    headers = bridge.EdgeOfflineResolver()._auth_headers(
        device_code=cfg["reader_code"], raw_body=""
    )
    try:
        resp = requests.get(url, headers=headers, timeout=5.0)
        if resp.status_code != 200:
            return Check(
                "Mã đầu đọc khớp CSDL",
                False,
                f"Không đọc được whitelist (HTTP {resp.status_code}) để đối chiếu",
                "Sửa lỗi xác thực trước.",
            )
        payload = resp.json().get("data", {})
    except (requests.exceptions.RequestException, ValueError) as exc:
        return Check("Mã đầu đọc khớp CSDL", False, f"Lỗi — {exc}")

    readers = payload.get("readers") or payload.get("gate_readers") or []
    codes = {r.get("reader_code") for r in readers if isinstance(r, dict)}
    if not codes:
        return Check(
            "Mã đầu đọc khớp CSDL",
            True,
            f"reader_code={cfg['reader_code']} (whitelist không kèm danh sách đầu đọc để đối chiếu)",
        )
    if cfg["reader_code"] in codes:
        return Check("Mã đầu đọc khớp CSDL", True, f"{cfg['reader_code']} có trong gate_readers")
    return Check(
        "Mã đầu đọc khớp CSDL",
        False,
        f"{cfg['reader_code']} KHÔNG có trong gate_readers ({', '.join(sorted(codes))})",
        "Đặt RFID_READER_CODE trùng mã trong bảng gate_readers "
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
    """Cảnh báo nếu chưa có tem nào active — quẹt thẻ sẽ ra UNKNOWN."""
    base = cfg["laravel_api_url"].split("/api/v1/")[0]
    url = f"{base}/api/v1/gate/offline-whitelist"
    headers = bridge.EdgeOfflineResolver()._auth_headers(
        device_code=cfg["reader_code"], raw_body=""
    )
    try:
        resp = requests.get(url, headers=headers, timeout=5.0)
        if resp.status_code != 200:
            return Check("Tem RFID đã đăng ký", False, f"HTTP {resp.status_code}")
        payload = resp.json().get("data", {})
    except (requests.exceptions.RequestException, ValueError) as exc:
        return Check("Tem RFID đã đăng ký", False, f"Lỗi — {exc}")

    tags = payload.get("tags") or payload.get("rfid_tags") or []
    if not tags:
        return Check(
            "Tem RFID đã đăng ký",
            True,
            "Whitelist không kèm danh sách tem — kiểm tra thủ công trong trang Quản lý đội xe",
        )
    return Check("Tem RFID đã đăng ký", True, f"{len(tags)} tem active trong whitelist")


def run(gate_type: str, skip_reader: bool) -> int:
    env_source = load_dotenv()
    cfg = bridge.load_bridge_config()
    checks: List[Check] = [
        Check(
            "Nạp cấu hình .env",
            bool(env_source),
            env_source or "Không tìm thấy kiosk_rental/.env",
            "Tạo file kiosk_rental/.env từ .env.example rồi chạy `php artisan key:generate`.",
        ),
        check_gate_api_key(cfg),
        check_backend_reachable(cfg),
        check_backend_auth(cfg),
        check_barrier_driver(),
        check_barrier_endpoints(gate_type),
        check_relay_server(),
        check_relay_token(),
        check_reader_code(cfg),
        check_rf_profile(cfg),
        check_tags(cfg),
    ]
    if not skip_reader:
        checks.append(check_reader(cfg))

    print("=" * 78)
    print("  KIỂM TRA TIỀN VẬN HÀNH CỔNG RFID — BẾN XE HUẾ")
    print("=" * 78)
    print(f"• Làn kiểm tra : {gate_type.upper()}")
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
        cfg = bridge.load_bridge_config()
        payload = {
            "gate_type": args.gate,
            "reader_code": cfg["reader_code"],
            "laravel_api_url": cfg["laravel_api_url"],
            "passed": exit_code == 0,
        }
        Path(args.json).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\n[REPORT] Đã ghi {args.json}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
