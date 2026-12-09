"""
Load Testing and Performance Benchmark for Hue Bus Station Gate APIs
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
import os
import random
import sys
import time
from typing import Dict, List, Tuple
import requests


# Danh sách mã thẻ EPC và biển số xe mẫu thường xuyên qua cổng Bến xe Huế
SAMPLE_VEHICLES = [
    {"plate": "75B01234", "epc": "E28011606000021966554401", "type": "bus_45", "color": "red_white"},
    {"plate": "75B00888", "epc": "E28011606000021966554402", "type": "coach_29", "color": "silver"},
    {"plate": "43B05555", "epc": "E28011606000021966554403", "type": "sleeper_bus", "color": "blue"},
    {"plate": "37B09999", "epc": "E28011606000021966554404", "type": "bus_45", "color": "yellow"},
    {"plate": "29B03333", "epc": "E28011606000021966554405", "type": "minibus_16", "color": "white"},
    {"plate": "75A12345", "epc": "E28011606000021966554406", "type": "car", "color": "black"},
    {"plate": "43A67890", "epc": "E28011606000021966554407", "type": "car", "color": "white"},
    {"plate": "75B02468", "epc": "E28011606000021966554408", "type": "coach_29", "color": "green_white"},
]


class GateApiLoadTester:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        concurrency: int = 20,
        total_requests: int = 100,
        mix_ratio: float = 0.5, # 50% RFID, 50% Camera
        timeout: float = 3.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.rfid_endpoint = f"{self.base_url}/api/v1/rfid/event"
        self.camera_endpoint = f"{self.base_url}/api/v1/camera/event"
        self.concurrency = concurrency
        self.total_requests = total_requests
        self.mix_ratio = mix_ratio
        self.timeout = timeout

    def send_single_rfid(self, item: Dict) -> Dict:
        """Gửi 1 request RFID"""
        gate = random.choice(["in", "out"])
        payload = {
            "reader_code": f"RFID_{gate.upper()}_01",
            "gate_type": gate,
            "epc_code": item["epc"],
            "rssi": round(random.uniform(-68.0, -42.0), 1),
            "timestamp": datetime.now().isoformat(),
        }

        start_t = time.perf_counter()
        try:
            resp = requests.post(self.rfid_endpoint, json=payload, timeout=self.timeout)
            latency = (time.perf_counter() - start_t) * 1000.0  # ms
            data = resp.json() if resp.status_code in [200, 201] else {}
            action = data.get("action", "unknown")
            return {
                "api": "rfid",
                "status_code": resp.status_code,
                "latency_ms": latency,
                "success": resp.status_code in [200, 201],
                "action": action,
                "error": None,
            }
        except Exception as e:
            latency = (time.perf_counter() - start_t) * 1000.0
            return {
                "api": "rfid",
                "status_code": 0,
                "latency_ms": latency,
                "success": False,
                "action": "error",
                "error": str(e),
            }

    def send_single_camera(self, item: Dict) -> Dict:
        """Gửi 1 request Camera AI"""
        gate = random.choice(["in", "out"])
        payload = {
            "camera_code": f"CAM_{gate.upper()}_01",
            "gate_type": gate,
            "detected_plate": item["plate"],
            "plate_color": "yellow" if item["type"] != "car" else "white",
            "vehicle_type": item["type"],
            "detected_color": item["color"],
            "confidence": round(random.uniform(0.88, 0.98), 3),
            "snapshot_path": f"snapshots/load_{item['plate']}.jpg",
            "event_time": datetime.now().isoformat(),
        }

        start_t = time.perf_counter()
        try:
            resp = requests.post(self.camera_endpoint, json=payload, timeout=self.timeout)
            latency = (time.perf_counter() - start_t) * 1000.0
            data = resp.json() if resp.status_code in [200, 201] else {}
            action = data.get("action", "unknown")
            return {
                "api": "camera",
                "status_code": resp.status_code,
                "latency_ms": latency,
                "success": resp.status_code in [200, 201],
                "action": action,
                "error": None,
            }
        except Exception as e:
            latency = (time.perf_counter() - start_t) * 1000.0
            return {
                "api": "camera",
                "status_code": 0,
                "latency_ms": latency,
                "success": False,
                "action": "error",
                "error": str(e),
            }

    def run_benchmark(self) -> Dict:
        """Thực hiện bắn đồng thời (Concurrent Load Test)"""
        print(f"\n{'='*70}")
        print(f"BENCHMARK KIEM THU TAI APIS CONG BEN XE HUE (CONCURRENCY: {self.concurrency})")
        print(f"Tong so requests: {self.total_requests} | Ty le RFID/Camera: {int(self.mix_ratio*100)}% / {int((1-self.mix_ratio)*100)}%")
        print(f"{'='*70}\n")

        results = []
        overall_start = time.perf_counter()

        with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            futures = []
            for i in range(self.total_requests):
                item = random.choice(SAMPLE_VEHICLES)
                if random.random() < self.mix_ratio:
                    futures.append(executor.submit(self.send_single_rfid, item))
                else:
                    futures.append(executor.submit(self.send_single_camera, item))

            for f in as_completed(futures):
                results.append(f.result())

        total_time = time.perf_counter() - overall_start

        # Tổng hợp thống kê
        successes = [r for r in results if r["success"]]
        failures = [r for r in results if not r["success"]]
        recorded_count = sum(1 for r in successes if r["action"] == "recorded")
        dedup_count = sum(1 for r in successes if r["action"] == "ignored_duplicate")

        latencies = [r["latency_ms"] for r in successes]
        latencies.sort()

        if latencies:
            mean_lat = sum(latencies) / len(latencies)
            min_lat = latencies[0]
            max_lat = latencies[-1]
            median_lat = latencies[len(latencies) // 2]
            p95_lat = latencies[int(len(latencies) * 0.95)]
            p99_lat = latencies[int(len(latencies) * 0.99)]
        else:
            mean_lat = min_lat = max_lat = median_lat = p95_lat = p99_lat = 0.0

        throughput = len(results) / total_time if total_time > 0 else 0.0
        success_rate = (len(successes) / len(results) * 100.0) if results else 0.0

        report = {
            "timestamp": datetime.now().isoformat(),
            "target_url": self.base_url,
            "concurrency": self.concurrency,
            "total_requests": len(results),
            "successful_requests": len(successes),
            "failed_requests": len(failures),
            "success_rate_percent": round(success_rate, 2),
            "recorded_events": recorded_count,
            "deduplicated_events": dedup_count,
            "total_duration_seconds": round(total_time, 3),
            "throughput_req_per_sec": round(throughput, 2),
            "latency_ms": {
                "min": round(min_lat, 2),
                "mean": round(mean_lat, 2),
                "median": round(median_lat, 2),
                "p95": round(p95_lat, 2),
                "p99": round(p99_lat, 2),
                "max": round(max_lat, 2),
            }
        }

        self.print_summary(report)
        return report

    def print_summary(self, rep: Dict):
        print("\n" + "-"*50)
        print("KET QUA BENCHMARK TAI APIS:")
        print(f"- Tong so yeu cau:          {rep['total_requests']}")
        print(f"- Thanh cong (200/201):     {rep['successful_requests']} ({rep['success_rate_percent']}%)")
        print(f"- Su kien moi ghi nhan:     {rep['recorded_events']}")
        print(f"- Su kien trung da loc:     {rep['deduplicated_events']} (Sliding Window Dedup)")
        print(f"- Thoi gian hoan tat:       {rep['total_duration_seconds']} giay")
        print(f"- Throughput (Thong luong): {rep['throughput_req_per_sec']} requests/giay")
        print(f"- Do tre trung binh:        {rep['latency_ms']['mean']} ms")
        print(f"- Do tre P95:               {rep['latency_ms']['p95']} ms")
        print(f"- Do tre P99:               {rep['latency_ms']['p99']} ms")
        print("-"*50 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Cong cu kiem thu tai API cong Ben xe Hue")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base URL cua he thong Laravel")
    parser.add_argument("--concurrency", type=int, default=10, help="So luong threads dong thoi")
    parser.add_argument("--requests", type=int, default=50, help="Tong so requests gui")
    parser.add_argument("--out", default="simulators/benchmark_result.json", help="File JSON luu ket qua")
    args = parser.parse_args()

    tester = GateApiLoadTester(base_url=args.url, concurrency=args.concurrency, total_requests=args.requests)
    report = tester.run_benchmark()

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"[LOAD TEST] Da luu ket qua chi tiet vao: {args.out}")


if __name__ == "__main__":
    main()
