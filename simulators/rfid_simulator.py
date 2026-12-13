#!/usr/bin/env python3
"""
RFID UHF Hardware Simulator for Hue Bus Station Smart Gate
===========================================================
Mô phỏng luồng phát sự kiện đọc thẻ RFID EPC Gen2 từ đầu đọc công nghiệp
hỗ trợ kiểm thử tải, lọc trùng và các kịch bản thực tế tại cổng bến.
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

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone

try:
    import requests
except ImportError:
    print("Vui lòng cài đặt requests: pip install requests")
    sys.exit(1)

# Danh sách 10 xe và mã thẻ RFID mẫu để test
MOCK_TAGS = [
    {"plate": "75B01234", "epc": "E28011700001A1230001", "type": "bus_45", "operator": "FUTA Bus Lines"},
    {"plate": "75B00567", "epc": "E28011700002B4560002", "type": "coach_29", "operator": "HTX Ô tô TT Huế"},
    {"plate": "43B00890", "epc": "E28011700003C7890003", "type": "sleeper_bus", "operator": "Tân Quang Dũng"},
    {"plate": "75F00123", "epc": "E28011700004D0120004", "type": "minibus_16", "operator": "Phi Long"},
    {"plate": "74B00456", "epc": "E28011700005E3450005", "type": "bus_45", "operator": "Hoàng Long"},
    {"plate": "37B00789", "epc": "E28011700006F6780006", "type": "sleeper_bus", "operator": "Phi Hiệp"},
    {"plate": "29B01011", "epc": "E28011700007A9010007", "type": "coach_29", "operator": "Hùng Cường"},
    {"plate": "51B01213", "epc": "E28011700008B2340008", "type": "bus_45", "operator": "FUTA Bus Lines"},
]

class RfidSimulator:
    def __init__(self, target_url="http://127.0.0.1:8000/api/v1/rfid/event"):
        self.target_url = target_url
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    def _generate_rssi(self, progress):
        """Mô phỏng RSSI cong theo hình parabol khi xe tiến vào tâm ăng-ten (0.0 -> 1.0)"""
        # Đỉnh cao nhất tại 0.5 (khoảng -42 dBm), ở xa khoảng -78 dBm
        peak = -42.0
        floor = -78.0
        normalized = 1.0 - abs(progress - 0.5) * 2.0  # 0 -> 1 -> 0
        return round(floor + (peak - floor) * normalized + random.uniform(-1.5, 1.5), 1)

    def send_packet(self, reader_code, gate_type, epc_code, rssi):
        payload = {
            "reader_code": reader_code,
            "gate_type": gate_type,
            "epc_code": epc_code,
            "antenna_id": 1,
            "rssi": rssi,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        try:
            start = time.perf_counter()
            response = requests.post(self.target_url, json=payload, headers=self.headers, timeout=2.0)
            latency = (time.perf_counter() - start) * 1000.0

            action = "OK"
            if response.status_code in [200, 201]:
                res_json = response.json()
                action = res_json.get("action", "recorded")
            
            return response.status_code, action, latency
        except requests.exceptions.RequestException as e:
            return 0, f"ERR: {str(e)}", 0.0

    def run_single(self, gate_type="in"):
        """Kịch bản 1: 1 xe chạy qua cổng với chùm 15 gói tin trong 2 giây"""
        car = random.choice(MOCK_TAGS)
        reader = "RFID_IN_01" if gate_type == "in" else "RFID_OUT_01"
        print(f"\n[SINGLE] Mô phỏng xe {car['plate']} (EPC: {car['epc']}) qua cổng [{gate_type.upper()}]...")

        packets = 15
        for i in range(packets):
            progress = i / float(packets - 1)
            rssi = self._generate_rssi(progress)
            code, action, lat = self.send_packet(reader, gate_type, car["epc"], rssi)
            print(f"  Gói {i+1:02d}/{packets:02d} | RSSI: {rssi:5.1f} dBm | Status: {code} ({action}) | Trễ: {lat:5.1f} ms")
            time.sleep(0.12)

    def run_platoon(self, gate_type="in"):
        """Kịch bản 2: Đoàn 3 xe khách nối đuôi nhau qua cổng cách nhau 1.5 giây"""
        cars = random.sample(MOCK_TAGS, 3)
        reader = "RFID_IN_01" if gate_type == "in" else "RFID_OUT_01"
        print(f"\n[PLATOON] Mô phỏng đoàn 3 xe nối đuôi qua cổng [{gate_type.upper()}]...")

        for idx, car in enumerate(cars):
            print(f"\n -> Xe {idx+1}/3: {car['plate']} (Nhà xe: {car['operator']})")
            for i in range(12):
                progress = i / 11.0
                rssi = self._generate_rssi(progress)
                code, action, lat = self.send_packet(reader, gate_type, car["epc"], rssi)
                print(f"     Gói {i+1:02d} | RSSI: {rssi:5.1f} dBm | {code} ({action}) | {lat:4.1f} ms")
                time.sleep(0.1)
            time.sleep(1.2)

    def run_noisy(self, gate_type="in"):
        """Kịch bản 3: Mô phỏng có tỷ lệ rớt gói/đọc sót 15% do mưa hoặc xe chạy nhanh"""
        car = random.choice(MOCK_TAGS)
        reader = "RFID_IN_01" if gate_type == "in" else "RFID_OUT_01"
        print(f"\n[NOISY] Mô phỏng nhiễu thời tiết xe {car['plate']}...")

        for i in range(15):
            progress = i / 14.0
            if random.random() < 0.20:
                print(f"  Gói {i+1:02d} | [BỊ SÓT / MISS DO NHIỄU SÓNG]")
                time.sleep(0.1)
                continue
            rssi = self._generate_rssi(progress) - 5.0  # RSSI suy hao do mưa
            code, action, lat = self.send_packet(reader, gate_type, car["epc"], rssi)
            print(f"  Gói {i+1:02d} | RSSI: {rssi:5.1f} dBm | Status: {code} ({action}) | {lat:4.1f} ms")
            time.sleep(0.12)


def main():
    parser = argparse.ArgumentParser(description="Bộ mô phỏng đầu đọc RFID UHF bến xe Huế")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/rfid/event", help="URL API endpoint")
    parser.add_argument("--mode", choices=["single", "platoon", "noisy"], default="single", help="Chế độ test")
    parser.add_argument("--gate", choices=["in", "out"], default="in", help="Cổng Vào hoặc Ra")
    args = parser.parse_args()

    sim = RfidSimulator(target_url=args.url)
    if args.mode == "single":
        sim.run_single(gate_type=args.gate)
    elif args.mode == "platoon":
        sim.run_platoon(gate_type=args.gate)
    elif args.mode == "noisy":
        sim.run_noisy(gate_type=args.gate)


if __name__ == "__main__":
    main()
