#!/usr/bin/env python3
"""
KIỂM TRA VÀ ĐIỀU KHIỂN MODULE RELAY USB - BẾN XE HUẾ
=====================================================
Script chuyên dụng để test đóng/ngắt hoặc phát xung kích mở cần Barie
tự động qua Module USB Relay (chuẩn LCUS-1 / LCUS-2 chip CH340).

Sử dụng:
    python scripts/test_relay.py                     # Tự động tìm cổng và phát xung 0.5s mở Barie
    python scripts/test_relay.py --port COM13        # Chỉ định cổng COM13
    python scripts/test_relay.py --action on         # Bật tiếp điểm liên tục
    python scripts/test_relay.py --action off        # Ngắt tiếp điểm
    python scripts/test_relay.py --channel 1         # Kênh 1 (mặc định)
"""


import sys


def _configure_console_encoding() -> None:
    """Force UTF-8 console output so Vietnamese log lines never crash on cp1258."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()

import sys
import time
import argparse
import os
import serial
import serial.tools.list_ports

# LỆNH ĐIỀU KHIỂN RELAY CHUẨN LCUS
RELAY_COMMANDS = {
    1: {
        "ON":  b"\xA0\x01\x01\xA2",
        "OFF": b"\xA0\x01\x00\xA1"
    },
    2: {
        "ON":  b"\xA0\x02\x01\xA3",
        "OFF": b"\xA0\x02\x00\xA2"
    }
}

RELAY_OFF_RETRIES = 3


def _send_off_with_retry(ser, cmd_off, retries=RELAY_OFF_RETRIES):
    """Ghi lệnh OFF có thử lại; trả (ok, lỗi cuối). Dùng trong finally của trigger_pulse."""
    last_err = ""
    for attempt in range(max(1, retries)):
        try:
            ser.write(cmd_off)
            ser.flush()
            return True, ""
        except Exception as exc:
            last_err = str(exc)
            if attempt + 1 < retries:
                try:
                    time.sleep(0.05)
                except Exception:
                    pass
    return False, last_err


def list_serial_ports():
    """Liệt kê toàn bộ các cổng COM đang kết nối trên máy tính."""
    ports = serial.tools.list_ports.comports()
    print("=" * 65)
    print("DANH SÁCH CỔNG SERIAL ĐANG KẾT NỐI:")
    print("=" * 65)
    if not ports:
        print("[CẢNH BÁO] Không tìm thấy thiết bị Serial/COM nào đang cắm!")
        return []
    for p in ports:
        print(f"• Cổng     : {p.device}")
        print(f"  Mô tả   : {p.description}")
        print(f"  Hardware: {p.hwid}")
        print("-" * 65)
    return ports

def auto_detect_relay_port():
    """Tìm cổng COM có gắn chip CH340 hoặc USB-Serial."""
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = (p.description or "").upper()
        hwid = (p.hwid or "").upper()
        if "CH340" in desc or "CH340" in hwid or "USB-SERIAL" in desc or "USB SERIAL" in desc:
            return p.device
    if ports:
        return ports[0].device
    return None

def trigger_pulse(port, baudrate=9600, channel=1, duration=0.5):
    """Phát xung kích mở Relay trong duration giây (mô phỏng nâng Barie).

    FR-P2-01: dù sleep/ghi ON/ghi OFF lỗi, LUÔN thử ghi OFF (retry) trước khi
    trả về để không để tiếp điểm ở trạng thái ON (kẹt barie).
    """
    cmds = RELAY_COMMANDS.get(channel, RELAY_COMMANDS[1])
    cmd_on = cmds["ON"]
    cmd_off = cmds["OFF"]

    print(f"\n[BẮT ĐẦU TEST XUNG RELAY]")
    print(f"• Cổng kết nối : {port}")
    print(f"• Baudrate     : {baudrate} bps")
    print(f"• Kênh Relay   : Kênh {channel}")
    print(f"• Thời lượng   : {duration} giây")
    print(f"• Mã HEX BẬT   : {cmd_on.hex().upper()}")
    print(f"• Mã HEX TẮT   : {cmd_off.hex().upper()}")
    print("-" * 65)

    if os.getenv("RELAY_DRY_RUN", "0") == "1":
        print(f"[DRY_RUN] trigger_pulse {port} CH{channel} duration={duration}s (không mở cổng serial).")
        return True

    ser = None
    pulse_error = ""
    off_ok = False
    off_err = ""
    try:
        ser = serial.Serial(port=port, baudrate=baudrate, timeout=1.0)
        try:
            time.sleep(0.1)

            # 1. Bật Relay
            print(f"[{time.strftime('%H:%M:%S')}] -> GỬI LỆNH ĐÓNG TIẾP ĐIỂM (BẬT RELAY)...")
            ser.write(cmd_on)
            ser.flush()
            print(f"[{time.strftime('%H:%M:%S')}] -> Tiếp điểm đã ĐÓNG (Nghe tiếng 'tạch' tại Relay). Đang giữ {duration}s...")
            time.sleep(duration)
        except Exception as exc:
            pulse_error = str(exc)
        finally:
            # 2. Tắt Relay — LUÔN chạy, kể cả khi sleep/ghi ON lỗi (try/finally).
            print(f"[{time.strftime('%H:%M:%S')}] -> GỬI LỆNH NGẮT TIẾP ĐIỂM (TẮT RELAY)...")
            if ser is not None:
                off_ok, off_err = _send_off_with_retry(ser, cmd_off)
            if not off_ok:
                print(f"[{time.strftime('%H:%M:%S')}] [CRITICAL] Không gửi được lệnh TẮT relay: {off_err}")
            else:
                try:
                    time.sleep(0.1)
                except Exception:
                    pass

        if not off_ok:
            raise RuntimeError(f"Gửi lệnh TẮT relay thất bại sau khi BẬT: {off_err}")
        if pulse_error:
            raise RuntimeError(pulse_error)

        # Đọc dữ liệu phản hồi nếu có
        try:
            if getattr(ser, "in_waiting", 0) > 0:
                resp = ser.read(ser.in_waiting)
                print(f"[{time.strftime('%H:%M:%S')}] <- Phản hồi từ mạch: {resp.hex().upper()}")
        except Exception:
            pass

        print(f"[{time.strftime('%H:%M:%S')}] [THÀNH CÔNG] Hoàn tất chu kỳ kích mở Barie an toàn!")
        return True

    except Exception as e:
        err_str = str(e)
        print(f"[LỖI TRUYỀN THÔNG] Không thể giao tiếp với {port}: {e}")
        if "31" in err_str or "PermissionError" in err_str:
            print("\n" + "=" * 65)
            print("▶ NGUYÊN NHÂN: Driver CH340 hiện tại (v3.9/2024) bị lỗi WinError 31")
            print("  (A device attached to the system is not functioning / SetCommState).")
            print("▶ GIẢI PHÁP SỬA LỖI 1-CLICK:")
            print("  Chạy file 'fix_relay_com13.bat' tại thư mục gốc để tự động cài driver")
            print("  v3.4 WHQL ổn định, hoặc chạy 'scripts/ch341_pilinux/CH341SER-master/SETUP.EXE'.")
            print("=" * 65 + "\n")
        return False
    finally:
        if ser is not None:
            try:
                ser.close()
            except Exception:
                pass

def set_state(port, baudrate=9600, channel=1, state="on"):
    """Bật hoặc tắt trạng thái tiếp điểm liên tục."""
    cmds = RELAY_COMMANDS.get(channel, RELAY_COMMANDS[1])
    cmd = cmds["ON"] if state.lower() == "on" else cmds["OFF"]
    
    if os.getenv("RELAY_DRY_RUN", "0") == "1":
        print(f"[DRY_RUN] set_state {port} CH{channel} -> {state.upper()} (không mở cổng serial).")
        return True

    ser = None
    try:
        ser = serial.Serial(port=port, baudrate=baudrate, timeout=1.0)
        time.sleep(0.1)
        print(f"[{time.strftime('%H:%M:%S')}] -> Gửi lệnh chuyển trạng thái sang [{state.upper()}] (Hex: {cmd.hex().upper()}) trên {port}...")
        ser.write(cmd)
        ser.flush()
        print(f"[{time.strftime('%H:%M:%S')}] [THÀNH CÔNG] Đã xác lập trạng thái {state.upper()}!")
        return True
    except Exception as e:
        err_str = str(e)
        print(f"[LỖI TRUYỀN THÔNG] Không thể giao tiếp với {port}: {e}")
        if "31" in err_str or "PermissionError" in err_str:
            print("\n" + "=" * 65)
            print("▶ NGUYÊN NHÂN: Driver CH340 hiện tại (v3.9/2024) bị lỗi WinError 31")
            print("  (A device attached to the system is not functioning / SetCommState).")
            print("▶ GIẢI PHÁP SỬA LỖI 1-CLICK:")
            print("  Chạy file 'fix_relay_com13.bat' tại thư mục gốc để tự động cài driver")
            print("  v3.4 WHQL ổn định, hoặc chạy 'scripts/ch341_pilinux/CH341SER-master/SETUP.EXE'.")
            print("=" * 65 + "\n")
        return False
    finally:
        if ser is not None:
            try:
                ser.close()
            except Exception:
                pass

def main():
    parser = argparse.ArgumentParser(description="Công cụ kiểm tra Module USB Relay Bến xe Huế")
    parser.add_argument("--port", type=str, default=None, help="Cổng COM (ví dụ: COM13)")
    parser.add_argument("--baudrate", type=int, default=9600, help="Baudrate (mặc định: 9600)")
    parser.add_argument("--channel", type=int, default=1, choices=[1, 2], help="Kênh Relay (1 hoặc 2)")
    parser.add_argument("--action", type=str, default="pulse", choices=["pulse", "on", "off", "scan"], help="Hành động test")
    parser.add_argument("--duration", type=float, default=0.5, help="Thời lượng xung (giây) cho action pulse")

    args = parser.parse_args()

    ports = list_serial_ports()
    if args.action == "scan":
        return

    port = args.port
    if not port:
        port = auto_detect_relay_port()
        if port:
            print(f"[AUTO-DETECT] Đã tự động nhận diện thiết bị Relay tại: {port}")
        else:
            print("[LỖI] Không tìm thấy cổng COM phù hợp. Vui lòng chỉ định bằng --port COMx")
            sys.exit(1)

    if args.action == "pulse":
        success = trigger_pulse(port, args.baudrate, args.channel, args.duration)
    elif args.action in ["on", "off"]:
        success = set_state(port, args.baudrate, args.channel, args.action)

    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
