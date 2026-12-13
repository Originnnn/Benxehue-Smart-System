"""
Benchmark PyTorch (.pt) vs ONNX Runtime (.onnx) for YOLOv8 Vehicle & Plate Detector
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import time
import os
import sys
from pathlib import Path
import numpy as np

# Ensure import from ai_service
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from detector import VehicleAndPlateDetector


def run_benchmark(iterations: int = 30):
    print("=" * 65)
    print("🚀 BẮT ĐẦU BENCHMARK: PYTORCH (.PT) VS ONNX RUNTIME (.ONNX)")
    print("=" * 65)

    # Tạo frame giả lập camera 2K (1920x1080)
    fake_frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)

    # 1. Benchmark PyTorch Backend
    print("\n[1/2] Đang khởi tạo và benchmark PyTorch (.pt)...")
    detector_pt = VehicleAndPlateDetector(prefer_onnx=False)
    print(f" -> Backend: {detector_pt.backend} | Vehicle Model: {detector_pt.vehicle_model_path}")

    # Warmup
    for _ in range(3):
        detector_pt.detect(fake_frame)

    latencies_pt = []
    for i in range(iterations):
        t0 = time.perf_counter()
        res_pt = detector_pt.detect(fake_frame)
        t1 = time.perf_counter()
        latencies_pt.append((t1 - t0) * 1000)

    avg_pt = np.mean(latencies_pt)
    min_pt = np.min(latencies_pt)
    fps_pt = 1000.0 / avg_pt if avg_pt > 0 else 0

    print(f" -> PyTorch Avg Latency: {avg_pt:.2f} ms | Min: {min_pt:.2f} ms | Est. FPS: {fps_pt:.1f}")

    # 2. Benchmark ONNX Runtime Backend
    print("\n[2/2] Đang khởi tạo và benchmark ONNX Runtime (.onnx)...")
    detector_onnx = VehicleAndPlateDetector(prefer_onnx=True)
    print(f" -> Backend: {detector_onnx.backend} | Vehicle Model: {detector_onnx.vehicle_model_path}")

    # Warmup
    for _ in range(3):
        detector_onnx.detect(fake_frame)

    latencies_onnx = []
    for i in range(iterations):
        t0 = time.perf_counter()
        res_onnx = detector_onnx.detect(fake_frame)
        t1 = time.perf_counter()
        latencies_onnx.append((t1 - t0) * 1000)

    avg_onnx = np.mean(latencies_onnx)
    min_onnx = np.min(latencies_onnx)
    fps_onnx = 1000.0 / avg_onnx if avg_onnx > 0 else 0

    print(f" -> ONNX Avg Latency:    {avg_onnx:.2f} ms | Min: {min_onnx:.2f} ms | Est. FPS: {fps_onnx:.1f}")

    speedup = ((avg_pt - avg_onnx) / avg_pt) * 100 if avg_pt > 0 else 0
    print("\n" + "=" * 65)
    print("📊 KẾT QUẢ ĐỐI CHỨNG:")
    print(f" - Độ trễ PyTorch:  {avg_pt:.2f} ms ({fps_pt:.1f} FPS)")
    print(f" - Độ trễ ONNX:     {avg_onnx:.2f} ms ({fps_onnx:.1f} FPS)")
    if speedup > 0:
        print(f" -> ONNX Runtime nhanh hơn PyTorch: {speedup:.1f}%!")
    else:
        print(f" -> Cả hai backend đều hoạt động ổn định trên CPU hiện tại.")
    print("=" * 65)


if __name__ == "__main__":
    run_benchmark(iterations=20)
