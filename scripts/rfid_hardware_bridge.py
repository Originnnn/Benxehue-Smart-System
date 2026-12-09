#!/usr/bin/env python3
"""
RFID HARDWARE BRIDGE - BẾN XE HUẾ (PILOT TEST)
================================================
Cầu nối trung gian giữa Đầu đọc RFID UHF (qua cáp USB/RS485) 
và Phần mềm Laravel Backend + Module USB Relay kích mở Barie.

Cách hoạt động:
1. Lắng nghe gói tin mã thẻ EPC từ Cổng COM của cáp USB/RS485 (PK-101U).
2. Gửi HTTP POST lên API Laravel: http://127.0.0.1:8000/api/v1/rfid/event.
3. Nếu phần mềm xác nhận hợp lệ (status: success, xe có trong hệ thống):
   -> Kích mở Relay USB trong 0.5s để nâng cần Barie!
"""

import time
import json
import os
import requests
import serial
import serial.tools.list_ports
from edge_offline_resolver import EdgeOfflineResolver

def load_bridge_config(env=None):
    """Đọc cấu hình RFID & Relay từ biến môi trường (giữ nguyên mặc định cũ nếu chưa đặt)."""
    src = os.environ if env is None else env
    raw_gate = (src.get("RFID_GATE_TYPE") or "in").strip().lower()
    gate_type = raw_gate if raw_gate in ("in", "out") else "in"
    default_reader = "READER_OUT_01" if gate_type == "out" else "READER_IN_01"
    default_relay_port = (src.get("RELAY_OUT_PORT") or "COM14") if gate_type == "out" else (src.get("RELAY_IN_PORT") or "COM13")

    return {
        "laravel_api_url": (src.get("LARAVEL_RFID_API_URL") or "http://127.0.0.1:8000/api/v1/rfid/event").strip(),
        "gate_type": gate_type,
        "reader_code": (src.get("RFID_READER_CODE") or default_reader).strip(),
        "gate_api_key": (src.get("GATE_DEVICE_API_KEY") or "").strip(),
        "rfid_com_port": (src.get("RFID_COM_PORT") or "COM3").strip(),
        "rfid_baudrate": int((src.get("RFID_BAUDRATE") or "57600").strip()),
        "relay_com_port": (src.get("RELAY_COM_PORT") or default_relay_port).strip(),
        "relay_baudrate": int((src.get("RELAY_BAUDRATE") or "9600").strip()),
        "relay_http_url": (
            src.get("RFID_RELAY_HTTP_URL")
            or (src.get("GATE_BARRIER_OUT_URL") if gate_type == "out" else src.get("GATE_BARRIER_IN_URL"))
            or "http://127.0.0.1:8787/barrier"
        ).strip(),
        "relay_token": (src.get("GATE_BARRIER_RELAY_TOKEN") or "").strip(),
        "offline_allow_exit": (src.get("RFID_OFFLINE_ALLOW_EXIT") or "0").strip() == "1",
        "direct_relay_fallback": (src.get("RFID_DIRECT_RELAY_FALLBACK") or "0").strip() == "1",
    }


_CFG = load_bridge_config()

# CẤU HÌNH HỆ THỐNG
LARAVEL_API_URL = _CFG["laravel_api_url"]
GATE_TYPE = _CFG["gate_type"]               # "in" (Cổng Vào) hoặc "out" (Cổng Ra)
READER_CODE = _CFG["reader_code"]           # Mã đầu đọc cấu hình trong CSDL
GATE_API_KEY = _CFG["gate_api_key"]

# CẤU HÌNH CỔNG COM (Đọc từ biến môi trường, fallback đúng cổng mặc định)
RFID_COM_PORT = _CFG["rfid_com_port"]       # Cổng COM của cáp USB/RS485 (Đầu đọc PK-101U)
RFID_BAUDRATE = _CFG["rfid_baudrate"]       # Thường là 57600 hoặc 115200

RELAY_COM_PORT = _CFG["relay_com_port"]     # Cổng COM của Module USB Relay (CH340)
RELAY_BAUDRATE = _CFG["relay_baudrate"]

# Lệnh bật/tắt Relay USB (LCUS-1 tiêu chuẩn)
RELAY_CMD_ON  = b"\xA0\x01\x01\xA2"
RELAY_CMD_OFF = b"\xA0\x01\x00\xA1"

def auto_detect_relay_port():
    """Tự động tìm cổng COM của Relay chip CH340 hoặc USB-Serial."""
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = (p.description or "").upper()
        hwid = (p.hwid or "").upper()
        if "CH340" in desc or "CH340" in hwid or "USB-SERIAL" in desc or "USB SERIAL" in desc:
            return p.device
    return None

def trigger_barrier_relay(port_name=None, settle_sec=0.05):
    """Kích mở Barie trực tiếp qua đúng cổng COM chỉ định (không nhảy chéo sang cổng làn đối diện)."""
    target_port = (port_name or RELAY_COM_PORT or "").strip()
    if not target_port:
        print("[RELAY ERROR] Chưa cấu hình cổng COM Relay.")
        return False
    try:
        print(f"[RELAY] Đang kích mở Barie qua cổng {target_port}...")
        with serial.Serial(target_port, RELAY_BAUDRATE, timeout=1) as ser_relay:
            ser_relay.write(RELAY_CMD_ON)
            ser_relay.flush()
            time.sleep(0.5)
            ser_relay.write(RELAY_CMD_OFF)
            ser_relay.flush()
            if settle_sec > 0:
                time.sleep(settle_sec)
        print("[RELAY] -> ĐÃ MỞ BARIE THÀNH CÔNG (Cần tự nâng 90 độ)!")
        return True
    except Exception as e:
        print(f"[RELAY ERROR] Không thể kích Relay trên {target_port}: {e}")
        return False


def trigger_via_http_relay(
    gate_type,
    reason,
    *,
    relay_url=None,
    relay_token=None,
    timeout=3.0,
    http_post=None,
):
    """Gửi lệnh mở barie qua HTTP Relay Bridge (1 chủ sở hữu cổng COM)."""
    url = (relay_url or _CFG["relay_http_url"]).strip()
    token = _CFG["relay_token"] if relay_token is None else relay_token.strip()
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {"gate_type": gate_type, "action": "open", "reason": reason}
    post_fn = http_post or requests.post

    try:
        resp = post_fn(url, json=payload, headers=headers, timeout=timeout)
        body = resp.json() if resp.content else {}
        if resp.status_code == 200 and body.get("ack") is True:
            return True, str(body.get("port") or "http_relay")
        return False, f"HTTP {resp.status_code}: {body.get('error', '')}"
    except Exception as exc:
        return False, str(exc)


def handle_rfid_scan(
    epc_code,
    *,
    config=None,
    offline_resolver=None,
    http_post=None,
    relay_trigger=None,
):
    """Xử lý 1 lượt quét EPC: online chỉ để Laravel điều khiển barie; offline tuân thủ fail-safe."""
    cfg = config or _CFG
    gate_type = cfg["gate_type"]
    reader_code = cfg["reader_code"]
    post_fn = http_post or requests.post

    payload = {
        "reader_code": reader_code,
        "gate_type": gate_type,
        "epc_code": epc_code,
        "antenna_id": 1,
        "rssi": -48.5,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    raw_body = json.dumps(payload)
    req_headers = (
        offline_resolver._auth_headers(device_code=reader_code, raw_body=raw_body)
        if offline_resolver is not None
        else {"Content-Type": "application/json", "Accept": "application/json"}
    )

    try:
        resp = post_fn(
            cfg["laravel_api_url"],
            data=raw_body,
            headers=req_headers,
            timeout=2.0,
        )
        if resp.status_code >= 500:
            raise requests.exceptions.HTTPError(f"Server error HTTP {resp.status_code}")

        try:
            res_json = resp.json() if resp.content else {}
        except ValueError:
            res_json = {}

        if resp.status_code not in (200, 201):
            msg = res_json.get("message") or f"HTTP {resp.status_code}"
            print(f"-> [API ERROR HTTP {resp.status_code}] Không gửi được sự kiện RFID: {msg}")
            return {
                "mode": "online_error",
                "status_code": resp.status_code,
                "barrier_triggered_locally": False,
            }

        data = res_json.get("data", {}) if isinstance(res_json, dict) else {}
        plate = data.get("plate_number", "UNKNOWN") if isinstance(data, dict) else "UNKNOWN"
        print(f"-> Laravel API phản hồi [HTTP {resp.status_code}] ({res_json.get('action', '')}): {res_json.get('message', '')}")
        if plate != "UNKNOWN":
            print(f"-> Biển số [{plate}] — quyền mở barie do Laravel GateBarrierService quyết định.")
        else:
            print(f"-> CẢNH BÁO: Thẻ {epc_code} chưa được gán cho xe nào trong hệ thống!")

        return {
            "mode": "online",
            "status_code": resp.status_code,
            "plate_number": plate,
            "barrier_triggered_locally": False,
        }
    except requests.exceptions.RequestException as api_err:
        print(f"-> [MẤT MẠNG / LỖI SERVER] Kích hoạt cơ chế ngoại tuyến (Offline Edge Resolver): {api_err}")
        if gate_type == "out" and not cfg.get("offline_allow_exit", False):
            print("-> [OFFLINE EXIT HOLD] Không tự mở làn RA khi mất mạng — chờ trực ban xử lý thủ công.")
            return {
                "mode": "offline_exit_hold",
                "barrier_triggered_locally": False,
            }

        if offline_resolver is None:
            return {"mode": "offline_deny", "barrier_triggered_locally": False}

        offline_res = offline_resolver.resolve_offline(
            epc_code=epc_code,
            gate_type=gate_type,
            device_code=reader_code,
        )
        print(f"-> {offline_res.get('message')}")
        if offline_res.get("action") == "OPEN_BARRIER":
            reason = f"Offline RFID whitelist ({epc_code})"
            if relay_trigger is not None:
                ok, detail = relay_trigger(gate_type, reason)
            else:
                ok, detail = trigger_via_http_relay(
                    gate_type,
                    reason,
                    relay_url=cfg.get("relay_http_url"),
                    relay_token=cfg.get("relay_token"),
                )
                if not ok and cfg.get("direct_relay_fallback", False):
                    ok = trigger_barrier_relay(cfg.get("relay_com_port"))
                    detail = cfg.get("relay_com_port") if ok else detail
            return {
                "mode": "offline_open",
                "barrier_triggered_locally": bool(ok),
                "detail": detail,
            }

        return {
            "mode": "offline_deny",
            "barrier_triggered_locally": False,
        }

def parse_epc_from_raw(raw_bytes):
    """
    Trích xuất mã EPC từ gói tin nhị phân của đầu đọc PK-101U / RoyalRay.
    Định dạng gói tin: [Header: A0] [Length] [Address] [Command] [Data/EPC] [Checksum]
    """
    hex_str = raw_bytes.hex().upper()
    # Nếu gói tin dạng text đơn giản kết thúc bằng newline:
    text_data = raw_bytes.decode('ascii', errors='ignore').strip()
    if text_data.startswith("E2") and len(text_data) >= 16:
        return text_data
    
    # Nếu là gói tin chuẩn giao thức RoyalRay/Pegasus:
    if len(raw_bytes) >= 12 and raw_bytes[0] == 0xA0:
        # Trích xuất phần dữ liệu EPC (thường bắt đầu từ byte thứ 4 hoặc 5)
        epc_bytes = raw_bytes[4:-1]
        return epc_bytes.hex().upper()
    
    # Dự phòng: tìm chuỗi hex bắt đầu bằng tiền tố E2 (chuẩn EPC Gen 2)
    idx = hex_str.find("E2")
    if idx != -1 and len(hex_str) >= idx + 24:
        return hex_str[idx:idx+24]
        
    return None

def main():
    print("=" * 65)
    print("  HỆ THỐNG KIỂM SOÁT CỔNG BẾN XE HUẾ - RFID TEST STANDALONE")
    print("=" * 65)
    print(f"• API Backend : {LARAVEL_API_URL}")
    print(f"• Làn kiểm soát: {GATE_TYPE.upper()} | Mã đầu đọc: {READER_CODE}")
    print(f"• Cổng RFID   : {RFID_COM_PORT} ({RFID_BAUDRATE} bps)")
    print(f"• Cổng Relay  : {RELAY_COM_PORT}")
    print("-" * 65)

    # Liệt kê các cổng COM hiện có trên máy tính
    ports = [p.device for p in serial.tools.list_ports.comports()]
    print(f"[INFO] Các cổng COM đang cắm trên máy: {ports}")

    try:
        ser_rfid = serial.Serial(RFID_COM_PORT, RFID_BAUDRATE, timeout=0.1)
        print(f"[SUCCESS] Đã kết nối thành công đầu đọc RFID tại {RFID_COM_PORT}!")
    except Exception as e:
        print(f"[ERROR] Không thể mở cổng {RFID_COM_PORT}: {e}")
        print("-> Vui lòng kiểm tra cáp USB/RS485 đã cắm vào máy tính chưa.")
        return

    print("\n[READY] Đang chờ xe chạy qua quét thẻ... (Bấm Ctrl+C để dừng)\n")
    
    last_scan_time = {}
    offline_resolver = EdgeOfflineResolver()
    # Thử đồng bộ bộ đệm Whitelist từ server và bật luồng sync nền (30s / 15m)
    server_base = LARAVEL_API_URL.split("/api/v1/")[0]
    ok, msg = offline_resolver.update_whitelist_from_server(server_base)
    print(f"[OFFLINE CACHE] {msg}")
    offline_resolver.start_background_sync(
        server_base_url=server_base,
        sync_interval=30.0,
        whitelist_interval=900.0,
    )

    while True:
        try:
            if ser_rfid.in_waiting > 0:
                raw_data = ser_rfid.read(ser_rfid.in_waiting)
                epc_code = parse_epc_from_raw(raw_data)

                if epc_code:
                    now = time.time()
                    # Khử đọc trùng cục bộ 5 giây
                    if epc_code in last_scan_time and (now - last_scan_time[epc_code]) < 5:
                        continue
                    last_scan_time[epc_code] = now

                    print(f"[{time.strftime('%H:%M:%S')}] [RFID SCAN] Bắt được tem chip EPC: {epc_code}")
                    handle_rfid_scan(epc_code, config=_CFG, offline_resolver=offline_resolver)

            time.sleep(0.05)

        except KeyboardInterrupt:
            print("\n[STOP] Đã dừng chương trình lắng nghe RFID.")
            break
        except Exception as e:
            print(f"[EXCEPTION] {e}")
            time.sleep(1)

    offline_resolver.stop_background_sync()
    ser_rfid.close()

if __name__ == "__main__":
    main()
