#!/usr/bin/env python3
"""
HIGH-PERFORMANCE WEBCAM AI ALPR GATE CONTROLLER - BẾN XE HUẾ
============================================================
Kiến trúc Đa luồng Bất đồng bộ (Asynchronous Multi-threaded Architecture):
1. Threaded Camera Grabber: Đọc video ở luồng độc lập, đạt 30 FPS không giật trễ.
2. Async OCR Worker: Nhận diện chữ EasyOCR trong background thread, không chặn luồng hiển thị.
3. Decoupled Relay Actuator: Kích mở Relay COM13 trong background thread.
4. Smooth GUI Rendering: Đạt 25 - 30+ FPS liên tục trên CPU laptop.

Cách dùng:
    python scripts/test_webcam_alpr.py                  # Chạy tự động (Webcam 0 + Relay COM13)
    python scripts/test_webcam_alpr.py --cam 0          # Chỉ định camera ID
    python scripts/test_webcam_alpr.py --no-relay       # Chế độ thử nghiệm không kích relay
    python scripts/test_webcam_alpr.py --debounce 4.0   # Chống dội lặp lại 4 giây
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

import os
import sys
import time
import argparse
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import cv2
import numpy as np

# Tối ưu hóa số luồng CPU để tránh nghẽn luồng GUI chính (giữ 25-30 FPS)
cv2.setNumThreads(2)
try:
    import torch
    torch.set_num_threads(2)
except Exception:
    pass

# Đảm bảo import được các module từ thư mục gốc
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from ai_service.detector import VehicleAndPlateDetector
from ai_service.ocr_engine import PlateOcrEngine
from ai_service.plate_parser import PlateParser

# Import hàm điều khiển relay đã tạo
from scripts.test_relay import trigger_pulse, auto_detect_relay_port

# BẢNG ÁNH XẠ MÃ TỈNH THÀNH VIỆT NAM (Quy chuẩn CSGT)
PROVINCE_MAP = {
    "11": "Cao Bang", "12": "Lang Son", "14": "Quang Ninh", "15": "Hai Phong", "16": "Hai Phong",
    "17": "Thai Binh", "18": "Nam Dinh", "19": "Phu Tho", "20": "Thai Nguyen", "21": "Yen Bai",
    "22": "Tuyen Quang", "23": "Ha Giang", "24": "Lao Cai", "25": "Lai Chau", "26": "Son La",
    "27": "Dien Bien", "28": "Hoa Binh", "29": "Ha Noi", "30": "Ha Noi", "31": "Ha Noi", "32": "Ha Noi", "33": "Ha Noi",
    "34": "Hai Duong", "35": "Ninh Binh", "36": "Thanh Hoa", "37": "Nghe An", "38": "Ha Tinh",
    "43": "Da Nang", "47": "Dak Lak", "48": "Dak Nong", "49": "Lam Dong",
    "50": "TP. Ho Chi Minh", "51": "TP. Ho Chi Minh", "52": "TP. Ho Chi Minh", "53": "TP. Ho Chi Minh",
    "54": "TP. Ho Chi Minh", "55": "TP. Ho Chi Minh", "56": "TP. Ho Chi Minh", "57": "TP. Ho Chi Minh",
    "58": "TP. Ho Chi Minh", "59": "TP. Ho Chi Minh", "60": "Dong Nai", "61": "Binh Duong",
    "62": "Long An", "63": "Tien Giang", "64": "Vinh Long", "65": "Can Tho", "66": "Dong Thap",
    "67": "An Giang", "68": "Kien Giang", "69": "Ca Mau", "70": "Tay Ninh", "71": "Ben Tre",
    "72": "Ba Ria - Vung Tau", "73": "Quang Binh", "74": "Quang Tri", "75": "Thua Thien Hue",
    "76": "Quang Ngai", "77": "Binh Dinh", "78": "Phu Yen", "79": "Khanh Hoa", "81": "Gia Lai",
    "82": "Kon Tum", "83": "Soc Trang", "84": "Tra Vinh", "85": "Ninh Thuan", "86": "Binh Thuan",
    "88": "Vinh Phuc", "89": "Hung Yen", "90": "Ha Nam", "92": "Quang Nam", "93": "Binh Phuoc",
    "94": "Bac Lieu", "95": "Hau Giang", "97": "Bac Kan", "98": "Bac Giang", "99": "Bac Ninh"
}


class ThreadedCamera:
    """Luồng đọc Camera riêng biệt triệt tiêu hoàn toàn hiện tượng trễ đệm buffer (0-latency)."""

    def __init__(self, src=0, width=1280, height=720):
        self.src = src
        if sys.platform == "win32":
            self.cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(src)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.grabbed, self.frame = self.cap.read()
        self.read_lock = threading.Lock()
        self.stopped = False
        self.started = False

    def start(self):
        if self.started:
            return self
        self.started = True
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        return self

    def _update(self):
        while not self.stopped:
            grabbed, frame = self.cap.read()
            with self.read_lock:
                self.grabbed = grabbed
                self.frame = frame
            time.sleep(0.005)

    def read(self):
        with self.read_lock:
            if self.frame is not None:
                return self.grabbed, self.frame.copy()
            return self.grabbed, None

    def isOpened(self):
        return self.cap.isOpened()

    def release(self):
        self.stopped = True
        if hasattr(self, 'thread') and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.cap.release()


class WebcamAlprGate:
    def __init__(
        self,
        cam_id: int = 0,
        relay_port: str = None,
        enable_relay: bool = True,
        debounce_sec: float = 4.0,
        conf_thresh: float = 0.30
    ):
        self.cam_id = cam_id
        self.enable_relay = enable_relay
        self.debounce_sec = debounce_sec
        self.conf_thresh = conf_thresh if conf_thresh is not None else 0.18

        # Thiết lập cổng Relay
        if self.enable_relay:
            self.relay_port = relay_port or auto_detect_relay_port() or "COM13"
            print(f"[RELAY CONFIG] Cổng kích mở Barie: {self.relay_port}")
        else:
            self.relay_port = None
            print("[RELAY CONFIG] Chế độ mô phỏng thuần (Không kích Relay vật lý)")

        print("[AI INIT] Đang nạp mô hình phát hiện Biển số & Xe (YOLOv8 ONNX)...")
        self.detector = VehicleAndPlateDetector()

        print("[AI INIT] Đang nạp động cơ OCR ký tự (LPRNet-VN Production-Grade)...")
        self.ocr_engine = PlateOcrEngine(backend="auto")

        # Quản lý sự kiện và chống dội (Anti-Bounce)
        self.last_trigger_time = 0.0
        self.last_triggered_plate = ""
        self.is_relay_pulsing = False
        self.recent_plate_cache = {}  # plate -> last_time
        self.matched_vehicle_info = None  # Hồ sơ nhà xe từ CSDL Laravel

        # Quyết định kiểm soát cổng (Gate Access Control Decision)
        self.last_decision = None  # "approved" hoặc "rejected"
        self.last_decision_time = 0.0
        self.last_decision_plate = ""
        self.last_decision_reason = ""

        # Nạp danh bạ 340 xe hợp đồng thực tế của Bến xe Huế để đối soát tức thì (0ms)
        self.approved_vehicles_map = {}
        try:
            json_candidates = [
                os.path.join(os.path.dirname(__file__), "..", "kiosk_rental", "database", "data", "benxehue_real_vehicles.json"),
                os.path.join(os.path.dirname(__file__), "kiosk_rental", "database", "data", "benxehue_real_vehicles.json"),
                "kiosk_rental/database/data/benxehue_real_vehicles.json"
            ]
            for jc in json_candidates:
                if os.path.exists(jc):
                    import json
                    with open(jc, "r", encoding="utf-8") as f:
                        v_data = json.load(f)
                        for v in v_data.get("vehicles", []):
                            raw_p = v.get("plate_number", "")
                            clean_p = raw_p.replace("-", "").replace(".", "").replace(" ", "").upper()
                            self.approved_vehicles_map[clean_p] = {
                                "plate_number": raw_p,
                                "operator_name": v.get("operator_name", ""),
                                "vehicle_type": v.get("vehicle_type", "bus_45"),
                                "route_name": v.get("route_name", ""),
                            }
                    break
            print(f"[CONTRACT DB] Đã nạp thành công {len(self.approved_vehicles_map)} xe hợp đồng Bến xe Huế vào bộ nhớ đệm đối soát!")
        except Exception as e:
            print(f"[CONTRACT DB Warning] Không thể nạp tệp xe hợp đồng: {e}")

        # Khóa và trạng thái cho Async OCR Worker (Dùng RLock chống hoàn toàn Deadlock)
        self.state_lock = threading.RLock()
        self.is_ocr_busy = False
        self.last_ocr_time = 0.0
        self.ocr_interval = 0.08  # Tối ưu siêu tốc cho LPRNet ONNX DirectML (~1ms)
        self.latest_ocr_result = {
            "display_plate": "Dang quet...",
            "plate_number": "",
            "confidence": 0.0,
            "is_valid": False
        }

        # Cơ chế bỏ phiếu ổn định đa khung hình (Temporal Majority Voting)
        from collections import deque
        self.plate_vote_history = deque(maxlen=6)
        self.vote_threshold = 2  # Cần ít nhất 2 khung hình thống nhất cùng biển số để kích mở

        # ThreadPool cố định (tránh tạo luồng vô hạn làm tràn bộ nhớ và sập OS handles)
        self.thread_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="alpr_worker")

        # Luồng nhận diện loại xe bất đồng bộ (triệt tiêu tải nặng, giữ 25-30 FPS cho camera)
        self.cached_vehicles = []
        self.is_vehicle_detect_busy = False
        self.last_vehicle_detect_time = 0.0

    def detect_vehicle_async(self, frame_resized, scale_x, scale_y):
        """Chạy mô hình phân loại xe trong thread pool cố định để không chặn luồng hiển thị 30 FPS."""
        now = time.time()
        if self.is_vehicle_detect_busy or (now - self.last_vehicle_detect_time) < 1.0:
            return

        self.is_vehicle_detect_busy = True
        self.last_vehicle_detect_time = now

        def _worker():
            try:
                res = self.detector.detect(frame_resized, conf_threshold=0.35, detect_vehicles=True, detect_plates=False)
                new_v = []
                for v in res.get("vehicles", []):
                    vx1, vy1, vx2, vy2 = v["bbox"]
                    new_v.append({
                        "bbox": [int(vx1 * scale_x), int(vy1 * scale_y), int(vx2 * scale_x), int(vy2 * scale_y)],
                        "class_name": v.get("class_name", "vehicle"),
                        "confidence": v.get("confidence", 0.0)
                    })
                with self.state_lock:
                    self.cached_vehicles = new_v
            except Exception:
                pass
            finally:
                self.is_vehicle_detect_busy = False

        self.thread_pool.submit(_worker)

    def trigger_relay_async(self, plate: str):
        """Kích mở Relay trên thread pool cố định để không làm giật khung hình camera."""
        if not self.enable_relay or not self.relay_port:
            return

        def _worker():
            self.is_relay_pulsing = True
            print(f"\n[BARRIER TRIGGER] >>> XE HỢP LỆ [{plate}]: KÍCH MỞ BARIE QUA {self.relay_port} (0.5s) <<<")
            trigger_pulse(self.relay_port, baudrate=9600, channel=1, duration=0.5)
            self.is_relay_pulsing = False

        self.thread_pool.submit(_worker)

    def sync_event_to_laravel_async(self, plate: str, ocr_data: dict):
        """Gửi sự kiện xe vào cổng sang Backend Laravel Bến xe Huế (bất đồng bộ qua ThreadPool)."""
        def _worker():
            url = "http://127.0.0.1:8000/api/v1/camera/event"
            clean_plate = plate.replace("-", "").replace(".", "").replace(" ", "").upper()
            payload = {
                "camera_code": "CAM_IN_01",
                "gate_type": "in",
                "detected_plate": clean_plate,
                "plate_color": ocr_data.get("plate_color", "yellow") or "yellow",
                "confidence": round(float(ocr_data.get("confidence", 0.95)), 2),
                "event_time": datetime.now().isoformat(),
            }
            try:
                import requests
                print(f"[API SYNC] -> Đang gửi sự kiện [{clean_plate}] sang Backend Laravel (http://127.0.0.1:8000)...")
                resp = requests.post(url, json=payload, timeout=3.0)
                if resp.status_code in [200, 201]:
                    data = resp.json().get("data", {})
                    vehicle = data.get("vehicle")
                    allow_gate_open = data.get("allow_gate_open", False)
                    decision = data.get("decision", "UNKNOWN")
                    print(f"[API SYNC THÀNH CÔNG] -> Laravel HTTP {resp.status_code} | Biển: {clean_plate} | Quyết định: {decision} | Mở barie: {allow_gate_open}")
                    with self.state_lock:
                        if vehicle:
                            self.matched_vehicle_info = vehicle
                            op_name = vehicle.get("operator_name") or "Xe hợp đồng Bến xe Huế"
                            print(f"[API SYNC] -> KHỚP CSDL BẾN XE HUẾ: {op_name} (Xe: {vehicle.get('plate_number')})")
                            # Nếu lúc đầu đối soát cục bộ chưa có mà Backend xác nhận xe hợp đồng thì kích mở bổ sung
                            if getattr(self, "last_decision", "") != "approved" and allow_gate_open:
                                self.last_decision = "approved"
                                self.last_decision_time = time.time()
                                self.last_decision_plate = vehicle.get('plate_number', plate)
                                self.last_decision_reason = op_name
                                self.last_trigger_time = self.last_decision_time
                                self.trigger_relay_async(plate)
                        else:
                            self.matched_vehicle_info = None
                            print(f"[API SYNC] -> Ghi nhận xe ngoài hợp đồng: {plate} (Barie giữ nguyên đóng)")
                else:
                    print(f"[API SYNC CẢNH BÁO] Laravel trả về mã HTTP {resp.status_code}: {resp.text}")
            except Exception as e:
                # Backend chưa bật hoặc offline
                print(f"[API SYNC THẤT BẠI] Backend Laravel offline ({e}) - Sử dụng kết quả đối soát CSDL cục bộ.")

        self.thread_pool.submit(_worker)

    @staticmethod
    def calculate_sharpness(crop: np.ndarray) -> float:
        """Đo lường độ sắc nét của ảnh cắt bằng phương sai toán tử Laplacian (Laplacian Variance)."""
        if crop is None or crop.size == 0:
            return 0.0
        try:
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if len(crop.shape) == 3 else crop
            return float(cv2.Laplacian(gray, cv2.CV_64F).var())
        except Exception:
            return 0.0

    def process_ocr_async(self, crop_image):
        """Đẩy ảnh cắt biển số sang background thread để nhận diện OCR không nghẽn luồng GUI."""
        if crop_image is None or crop_image.size == 0:
            return

        # Bộ lọc Frame nét nhất (Best Frame Filter): Bỏ qua các ảnh quá mờ nhòe do rung lắc / chuyển động
        if crop_image.shape[0] >= 30 and crop_image.shape[1] >= 60:
            sharpness = self.calculate_sharpness(crop_image)
            if sharpness < 25.0:
                return

        now = time.time()
        if self.is_ocr_busy or (now - self.last_ocr_time) < self.ocr_interval:
            return

        self.is_ocr_busy = True

        def _worker():
            try:
                res = self.ocr_engine.recognize(crop_image)
                plate_number = res.get("plate_number", "")
                is_valid = res.get("is_valid", False)
                raw_lines = res.get("raw_lines", [])

                p_code = res.get("province_code", "")
                prov_name = PROVINCE_MAP.get(p_code, "Toan Quoc")

                if raw_lines:
                    conf_pct = res.get("confidence", 0.0) * 100
                    disp = res.get("display_plate", plate_number)
                    print(f"[{time.strftime('%H:%M:%S')}] [OCR NHAN DIEN] Bien so: {disp} ({prov_name}) | Raw: {raw_lines} | Tin cay: {conf_pct:.1f}% | Hop le: {is_valid}")

                t_now = time.time()
                if is_valid and plate_number and plate_number != "UNKNOWN":
                    # Đưa vào hàng đợi bỏ phiếu đa khung hình (Temporal Majority Voting)
                    with self.state_lock:
                        self.plate_vote_history.append((plate_number, t_now, res))
                        valid_votes = [item for item in self.plate_vote_history if (t_now - item[1]) <= 2.0]

                    from collections import Counter
                    counts = Counter(item[0] for item in valid_votes)
                    top_plate, top_count = counts.most_common(1)[0]

                    # Nếu đạt ngưỡng bỏ phiếu (ví dụ: >= 2 khung hình cùng nhận diện chính xác)
                    if top_count >= self.vote_threshold:
                        # Lấy kết quả có độ tin cậy cao nhất trong các khung hình bỏ phiếu
                        best_res = max([item[2] for item in valid_votes if item[0] == top_plate], key=lambda x: x.get("confidence", 0.0))
                        with self.state_lock:
                            self.latest_ocr_result = best_res

                        last_t = self.recent_plate_cache.get(top_plate, 0.0)
                        if (t_now - last_t) >= self.debounce_sec:
                            self.recent_plate_cache[top_plate] = t_now
                            clean_p = top_plate.replace("-", "").replace(".", "").replace(" ", "").upper()

                            # Đối soát tức thì với CSDL danh bạ xe bến
                            local_info = self.approved_vehicles_map.get(clean_p)
                            is_approved = local_info is not None

                            with self.state_lock:
                                self.last_decision_time = t_now
                                self.last_triggered_plate = top_plate
                                if is_approved:
                                    self.last_decision = "approved"
                                    self.last_decision_plate = local_info.get("plate_number", top_plate)
                                    self.last_decision_reason = local_info.get("operator_name", "Xe hợp đồng Bến xe Huế")
                                    self.matched_vehicle_info = local_info
                                    self.last_trigger_time = t_now
                                    print(f"\n[XÁC THỰC CSDL THÀNH CÔNG] >>> XE HỢP ĐỒNG: [{self.last_decision_plate}] - {self.last_decision_reason} <<<")
                                    print(f"[BARRIER TRIGGER] >>> KÍCH MỞ RELAY BARIE (COM13) CHO XE HỢP ĐỒNG! <<<")
                                    self.trigger_relay_async(top_plate)
                                else:
                                    self.last_decision = "rejected"
                                    self.last_decision_plate = top_plate
                                    self.last_decision_reason = "Xe ngoài hợp đồng / Khách vãng lai (CSDL KHÔNG KHỚP)"
                                    self.matched_vehicle_info = None
                                    print(f"\n[TỪ CHỐI MỞ CỔNG - CSDL KHÔNG KHỚP] >>> XE LẠ: [{top_plate}] KHÔNG CÓ TRONG CSDL HỢP ĐỒNG BẾN XE HUẾ! <<<")
                                    print(f"[BARRIER LOCKED] >>> BARIE GIỮ NGUYÊN ĐÓNG (TUYỆT ĐỐI KHÔNG KÍCH RELAY) - Chờ bảo vệ xử lý vé lượt! <<<")

                            self.sync_event_to_laravel_async(top_plate, best_res)
                    else:
                        # Tạm thời hiển thị kết quả đang xác nhận
                        with self.state_lock:
                            self.latest_ocr_result = res
                elif raw_lines:
                    with self.state_lock:
                        self.latest_ocr_result = res
            except Exception as e:
                print(f"[ASYNC OCR ERROR] {e}")
            finally:
                self.is_ocr_busy = False
                self.last_ocr_time = time.time()

        self.thread_pool.submit(_worker)

    def run(self):
        print(f"\n[WEBCAM] Đang kết nối Webcam ID: {self.cam_id} qua Threaded Grabber...")
        cam = ThreadedCamera(src=self.cam_id, width=1280, height=720)
        if not cam.isOpened():
            print(f"[LỖI] Không thể mở Webcam {self.cam_id}. Vui lòng kiểm tra quyền camera hoặc cắm webcam!")
            return

        cam.start()

        print("=" * 65)
        print("  HỆ THỐNG KIỂM SOÁT CỔNG BẾN XE HUẾ - WEBCAM + RELAY TEST (HIGH-FPS)")
        print("=" * 65)
        print("• Tối ưu hóa:")
        print("  - Threaded Camera: Đọc luồng 30 FPS độc lập.")
        print("  - Async OCR Worker: Xử lý EasyOCR ngầm không gây giật lag.")
        print("• Hướng dẫn:")
        print("  - Giơ điện thoại mở ảnh đầu xe hoặc biển số trước webcam (cách 25-40cm).")
        print("  - Phím [q] hoặc [ESC]: Thoát chương trình.")
        print("  - Phím [r]: Kích mở Relay bằng tay (Manual Pulse).")
        print("  - Phím [s]: Lưu ảnh chụp hiện tại vào snapshots/.")
        print("-" * 65)

        fps_timer = time.time()
        fps_count = 0
        current_fps = 0.0

        win_name = "BenXeHue - Smart Gate ALPR Simulator (Smooth 30 FPS)"
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win_name, 1024, 600)
        try:
            cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)
        except Exception:
            pass

        # Cache kết quả detection giữa các khung hình để đạt FPS tối đa
        cached_vehicles = []
        cached_plates = []
        frame_idx = 0
        total_frames_processed = 0
        detect_stride = getattr(self, "detect_stride", 2)  # Mặc định: Chạy YOLO mỗi 2 khung hình để đạt 25-30 FPS

        while True:
            ret, frame = cam.read()
            if not ret or frame is None:
                time.sleep(0.005)
                continue

            total_frames_processed += 1

            frame_idx += 1
            fps_count += 1
            now = time.time()
            if now - fps_timer >= 1.0:
                current_fps = fps_count / (now - fps_timer)
                fps_count = 0
                fps_timer = now

            h, w = frame.shape[:2]
            display_frame = frame.copy()

            # 1. Phát hiện xe và biển số (Chạy YOLO theo chu kỳ detect_stride để tối ưu CPU)
            rw1, rh1 = int(w * 0.30), int(h * 0.20)
            rw2, rh2 = int(w * 0.70), int(h * 0.75)

            if frame_idx % detect_stride == 0:
                # Thu nhỏ nhẹ frame (480x270) cho YOLO chạy cực nhanh trên CPU (~45ms)
                det_frame = cv2.resize(frame, (480, 270)) if (w > 480) else frame
                scale_x = w / float(det_frame.shape[1])
                scale_y = h / float(det_frame.shape[0])

                # Luồng nhận diện xe được đẩy sang background thread độc lập (0 ms chặn luồng GUI)
                self.detect_vehicle_async(det_frame, scale_x, scale_y)

                # Luồng chính CHỈ chạy mô hình biển số siêu nhẹ (~40-45ms) để giữ FPS 25-30 mượt mà
                detection = self.detector.detect(
                    det_frame,
                    conf_threshold=self.conf_thresh,
                    detect_vehicles=False,
                    detect_plates=True
                )
                raw_plates = detection.get("plates", [])

                cached_plates = []
                for p in raw_plates:
                    px1, py1, px2, py2 = p["bbox"]
                    sx1, sy1 = int(px1 * scale_x), int(py1 * scale_y)
                    sx2, sy2 = int(px2 * scale_x), int(py2 * scale_y)
                    # Cắt crop từ frame gốc để giữ độ nét cao nhất cho OCR
                    crop_orig = frame[max(0, sy1):min(h, sy2), max(0, sx1):min(w, sx2)]
                    cached_plates.append({
                        "bbox": [sx1, sy1, sx2, sy2],
                        "confidence": p.get("confidence", 0.0),
                        "crop": crop_orig
                    })

            # Lấy trạng thái nhận diện OCR mới nhất
            with self.state_lock:
                latest_ocr = dict(self.latest_ocr_result)
                vehicles_to_draw = list(self.cached_vehicles)
            is_valid_ocr = latest_ocr.get("is_valid", False)

            # Vẽ Khung ngắm hỗ trợ định vị (Target Box) ở giữa màn hình
            # Đổi màu góc ngắm: Xanh lá nếu đọc thành công, Vàng neon nếu đang quét
            target_color = (0, 255, 0) if is_valid_ocr else (0, 255, 255)
            corner_len = 30
            cv2.line(display_frame, (rw1, rh1), (rw1 + corner_len, rh1), target_color, 3)
            cv2.line(display_frame, (rw1, rh1), (rw1, rh1 + corner_len), target_color, 3)
            cv2.line(display_frame, (rw2, rh1), (rw2 - corner_len, rh1), target_color, 3)
            cv2.line(display_frame, (rw2, rh1), (rw2, rh1 + corner_len), target_color, 3)
            cv2.line(display_frame, (rw1, rh2), (rw1 + corner_len, rh2), target_color, 3)
            cv2.line(display_frame, (rw1, rh2), (rw1, rh2 - corner_len), target_color, 3)
            cv2.line(display_frame, (rw2, rh2), (rw2 - corner_len, rh2), target_color, 3)
            cv2.line(display_frame, (rw2, rh2), (rw2, rh2 - corner_len), target_color, 3)
            if not cached_plates:
                cv2.putText(display_frame, "[ DAT BIEN SO VAO VUNG NAY ]", (rw1 + 20, rh1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.58, target_color, 2)

            # Vẽ bounding box xe (Màu cam) từ background thread (hoặc ước lượng vùng đầu xe bao quanh biển số)
            if not vehicles_to_draw and cached_plates:
                px1, py1, px2, py2 = cached_plates[0]["bbox"]
                pw, ph = px2 - px1, py2 - py1
                vx1 = max(10, int(px1 - pw * 0.7))
                vy1 = max(55, int(py1 - ph * 1.8))
                vx2 = min(w - 10, int(px2 + pw * 0.7))
                vy2 = min(h - 10, int(py2 + ph * 0.8))
                v_type = "BUS_45" if getattr(self, "matched_vehicle_info", None) else "VEHICLE"
                vehicles_to_draw.append({
                    "bbox": [vx1, vy1, vx2, vy2],
                    "class_name": v_type,
                    "confidence": 0.95
                })

            for v in vehicles_to_draw:
                vx1, vy1, vx2, vy2 = v["bbox"]
                v_name = v.get("class_name", "vehicle")
                v_conf = v.get("confidence", 0.0)
                cv2.rectangle(display_frame, (vx1, vy1), (vx2, vy2), (255, 165, 0), 2)
                cv2.putText(
                    display_frame,
                    f"{v_name.upper()} {v_conf:.2f}",
                    (vx1, max(20, vy1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 165, 0),
                    2
                )

            # 2. Xử lý Biển số & Đẩy sang Async OCR Worker
            if cached_plates:
                for p in cached_plates:
                    px1, py1, px2, py2 = p["bbox"]
                    crop = p["crop"]

                    # Gửi crop sang worker thread xử lý ngầm nếu có biển số trong tầm nhìn
                    if crop is not None and crop.size > 0:
                        self.process_ocr_async(crop)

                    # Bounding box biển số (Màu xanh lá nếu đọc được chữ hợp lệ)
                    box_color = (0, 255, 0) if is_valid_ocr else (0, 255, 255)
                    cv2.rectangle(display_frame, (px1, py1), (px2, py2), box_color, 3)

                    disp_str = latest_ocr.get("display_plate", "Quet bien so...")
                    conf_val = latest_ocr.get("confidence", 0.0)
                    status_suffix = f"({conf_val:.2f})" if conf_val > 0 else "[OCR Running...]"
                    label_text = f"{disp_str} {status_suffix}"

                    cv2.rectangle(display_frame, (px1, py1 - 28), (px1 + len(label_text) * 11 + 10, py1), (0, 0, 0), -1)
                    cv2.putText(
                        display_frame,
                        label_text,
                        (px1 + 5, py1 - 8),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        box_color,
                        2
                    )
            else:
                # Tự động gửi ảnh vùng trung tâm Target Box sang Async OCR Worker
                # để EasyOCR quét trực tiếp khi người dùng giơ điện thoại
                center_crop = frame[rh1:rh2, rw1:rw2]
                if center_crop is not None and center_crop.size > 0:
                    self.process_ocr_async(center_crop)

            # 3. BẢNG THÔNG TIN NHẬN DIỆN CHI TIẾT (HUD INFORMATION CARD)
            # Nằm ở góc trên bên trái màn hình, bán trong suốt, hiển thị toàn bộ thông tin nhận diện
            card_x, card_y = 15, 62
            card_w, card_h = 360, 218

            # Tạo lớp nền mờ bán trong suốt (Alpha Blending chỉ trên vùng ROI của thẻ để tối ưu CPU)
            card_roi = display_frame[card_y:card_y + card_h, card_x:card_x + card_w]
            card_bg = np.full_like(card_roi, (16, 18, 22))
            cv2.addWeighted(card_bg, 0.82, card_roi, 0.18, 0, dst=card_roi)

            # Viền bảng đổi màu động theo kết quả nhận diện
            if (now - self.last_trigger_time) < 2.5 or is_valid_ocr:
                card_border_color = (0, 255, 0)      # Xanh lá neon khi nhận diện thành công / mở barie
            elif latest_ocr.get("raw_lines"):
                card_border_color = (0, 215, 255)    # Vàng cam khi đang đọc OCR
            else:
                card_border_color = (90, 95, 105)    # Xám đậm khi đang quét tìm biển số

            cv2.rectangle(display_frame, (card_x, card_y), (card_x + card_w, card_y + card_h), card_border_color, 2)
            cv2.rectangle(display_frame, (card_x, card_y), (card_x + card_w, card_y + 26), (32, 38, 48), -1)
            cv2.putText(display_frame, "THONG TIN NHAN DIEN BIEN SO (ALPR HUD)", (card_x + 12, card_y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 1)

            # Dòng 1: Biển số xe (Font chữ lớn, nổi bật nhất bảng)
            disp_plate = latest_ocr.get("display_plate", "")
            if is_valid_ocr:
                plate_txt = f"BIEN SO:  {disp_plate}"
                plate_color = (0, 255, 0)
            elif latest_ocr.get("raw_lines"):
                plate_txt = f"BIEN SO:  {disp_plate} [DOC...]"
                plate_color = (0, 255, 255)
            else:
                plate_txt = "BIEN SO:  [CHO PHUONG TIEN]"
                plate_color = (160, 160, 160)
            cv2.putText(display_frame, plate_txt, (card_x + 15, card_y + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.72, plate_color, 2)

            # Dòng 2: Tỉnh thành
            prov_code = latest_ocr.get("province_code", "")
            prov_name = PROVINCE_MAP.get(prov_code, "Toan quoc" if is_valid_ocr else "---")
            prov_str = f"TINH THANH: {prov_name} (Ma {prov_code})" if prov_code else f"TINH THANH: {prov_name}"
            cv2.putText(display_frame, prov_str, (card_x + 15, card_y + 90), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (225, 225, 225), 1)

            # Dòng 3: Loại phương tiện / Màu sắc biển số
            p_col = latest_ocr.get("plate_color", "")
            if p_col == "yellow":
                color_desc = "Kinh doanh van tai (Bien vang)"
                badge_col = (0, 220, 255)
            elif p_col == "white":
                color_desc = "Xe ca nhan (Bien trang)"
                badge_col = (240, 240, 240)
            elif p_col == "blue":
                color_desc = "Xe cong vu / Nha nuoc (Bien xanh)"
                badge_col = (255, 140, 0)
            elif p_col == "red":
                color_desc = "Xe quan doi (Bien do)"
                badge_col = (0, 0, 255)
            else:
                color_desc = "---"
                badge_col = (160, 160, 160)
            cv2.putText(display_frame, f"LOAI BIEN:  {color_desc}", (card_x + 15, card_y + 118), cv2.FONT_HERSHEY_SIMPLEX, 0.50, badge_col, 1)

            # Dòng 4: Độ tin cậy OCR kèm thanh đo tiến trình (Progress Bar)
            conf_val = float(latest_ocr.get("confidence", 0.0))
            conf_pct = conf_val * 100.0
            cv2.putText(display_frame, f"DO TIN CAY: {conf_pct:.1f}%", (card_x + 15, card_y + 146), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (225, 225, 225), 1)

            # Thanh đo (Progress Bar)
            bar_x = card_x + 155
            bar_y = card_y + 135
            bar_w = 180
            bar_h = 13
            cv2.rectangle(display_frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (45, 48, 55), -1)
            filled_w = int(bar_w * min(1.0, max(0.0, conf_val)))
            if filled_w > 0:
                bar_fill_color = (0, 255, 0) if conf_val >= 0.75 else ((0, 220, 255) if conf_val >= 0.45 else (0, 0, 255))
                cv2.rectangle(display_frame, (bar_x, bar_y), (bar_x + filled_w, bar_y + bar_h), bar_fill_color, -1)
            cv2.rectangle(display_frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (110, 115, 125), 1)

            # Dòng 5: Ký tự thô đọc được (Raw OCR Tokens)
            raw_tokens = latest_ocr.get("raw_lines", [])
            raw_str = f"KY TU GOC:  {raw_tokens[:3]}" if raw_tokens else "KY TU GOC:  []"
            if len(raw_str) > 42:
                raw_str = raw_str[:39] + "..."
            cv2.putText(display_frame, raw_str, (card_x + 15, card_y + 175), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (180, 215, 245), 1)

            # Dòng 6: Trạng thái Cổng Barie & Relay
            if getattr(self, "last_decision", None) == "approved" and (now - getattr(self, "last_decision_time", 0.0)) < 3.0:
                gate_str = "TRANG THAI: >>> BARIE DANG MO (XE HOP DONG) <<<"
                gate_color = (0, 255, 0)
            elif getattr(self, "last_decision", None) == "rejected" and (now - getattr(self, "last_decision_time", 0.0)) < 3.0:
                gate_str = "TRANG THAI: >>> TU CHOI (XE NGOAI HOP DONG) <<<"
                gate_color = (0, 0, 255)
            elif (now - self.last_trigger_time) < 2.5:
                gate_str = "TRANG THAI: >>> BARIE DANG MO (RELAY 0.5s) <<<"
                gate_color = (0, 255, 0)
            elif is_valid_ocr:
                gate_str = "TRANG THAI: DANG DOI SOAT CSDL BEN XE..."
                gate_color = (0, 215, 255)
            elif cached_plates or latest_ocr.get("raw_lines"):
                gate_str = "TRANG THAI: DANG NHAN DIEN BIEN SO..."
                gate_color = (0, 215, 255)
            else:
                gate_str = f"TRANG THAI: SAN SANG QUET | RELAY: {self.relay_port or 'SIM'}"
                gate_color = (180, 180, 180)
            cv2.putText(display_frame, gate_str, (card_x + 15, card_y + 203), cv2.FONT_HERSHEY_SIMPLEX, 0.48, gate_color, 1)

            # 4. Vẽ Header trên cùng và FPS thời gian thực
            cv2.rectangle(display_frame, (0, 0), (w, 50), (20, 22, 26), -1)
            fps_color = (0, 255, 0) if current_fps >= 20 else ((0, 255, 255) if current_fps >= 10 else (0, 0, 255))
            cv2.putText(display_frame, f"BEN XE HUE - AI ALPR | FPS: {current_fps:.1f}", (15, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.65, fps_color, 2)

            relay_status_str = f"RELAY [{self.relay_port}]: READY" if self.enable_relay else "RELAY: SIMULATED"
            cv2.putText(display_frame, relay_status_str, (w - 280, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)

            # PIP Thumbnail: Nếu đang bắt được biển số, vẽ hình thu nhỏ crop ở góc phải màn hình
            pip_source = None
            if cached_plates and cached_plates[0].get("crop") is not None and cached_plates[0]["crop"].size > 0:
                pip_source = cached_plates[0]["crop"]
            elif is_valid_ocr or latest_ocr.get("raw_lines"):
                # Hiển thị ảnh vùng trung tâm quét được
                rw1, rh1 = int(w * 0.30), int(h * 0.20)
                rw2, rh2 = int(w * 0.70), int(h * 0.75)
                pip_source = frame[rh1:rh2, rw1:rw2]

            if pip_source is not None and pip_source.size > 0:
                try:
                    pip_w, pip_h = 200, 70
                    c_resized = cv2.resize(pip_source, (pip_w, pip_h))
                    y_off, x_off = 60, w - pip_w - 15
                    display_frame[y_off:y_off+pip_h, x_off:x_off+pip_w] = c_resized
                    cv2.rectangle(display_frame, (x_off, y_off), (x_off + pip_w, y_off + pip_h), (0, 255, 0), 2)
                    cv2.putText(display_frame, "AI SCAN CROP", (x_off + 5, y_off - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
                except Exception:
                    pass

            # 5. Hiển thị Banner kết quả xác thực Barie (Giữ hiển thị 3.0 giây sau khi có quyết định)
            decision_elapsed = now - getattr(self, "last_decision_time", 0.0)
            if decision_elapsed < 3.0 and getattr(self, "last_decision", None):
                if self.last_decision == "approved":
                    # BANNER XANH LÁ: XE HỢP ĐỒNG HỢP LỆ - CỔNG MỞ
                    cv2.rectangle(display_frame, (int(w * 0.08), h - 120), (int(w * 0.92), h - 20), (0, 180, 0), -1)
                    cv2.rectangle(display_frame, (int(w * 0.08), h - 120), (int(w * 0.92), h - 20), (255, 255, 255), 3)

                    msg1 = f">>> BARIE DANG MO (RELAY COM13 TRIGGERED) <<<"
                    op = getattr(self, "last_decision_reason", "") or "Xe hop dong Ben xe Hue"
                    if len(op) > 42:
                        op = op[:39] + "..."
                    msg2 = f"XE DUOC DUYET: {getattr(self, 'last_decision_plate', self.last_triggered_plate)} | {op}"
                    cv2.putText(display_frame, msg1, (int(w * 0.14), h - 75), cv2.FONT_HERSHEY_SIMPLEX, 0.78, (255, 255, 255), 2)
                    cv2.putText(display_frame, msg2, (int(w * 0.10), h - 38), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2)
                elif self.last_decision == "rejected":
                    # BANNER ĐỎ: TỪ CHỐI MỞ CỔNG - XE NGOÀI HỢP ĐỒNG / CSDL KHÔNG KHỚP
                    cv2.rectangle(display_frame, (int(w * 0.08), h - 120), (int(w * 0.92), h - 20), (0, 0, 200), -1)
                    cv2.rectangle(display_frame, (int(w * 0.08), h - 120), (int(w * 0.92), h - 20), (255, 255, 255), 3)

                    msg1 = f">>> TU CHOI MO CONG: XE NGOAI HOP DONG <<<"
                    rej_plate = getattr(self, 'last_decision_plate', self.last_triggered_plate)
                    msg2 = f"BIEN SO: {rej_plate} (CSDL KHONG KHOP - BARIE DONG)"
                    cv2.putText(display_frame, msg1, (int(w * 0.13), h - 75), cv2.FONT_HERSHEY_SIMPLEX, 0.78, (255, 255, 255), 2)
                    cv2.putText(display_frame, msg2, (int(w * 0.10), h - 38), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)
            else:
                guide_text = "Dua dien thoai vao | [SPACE] Quet sau | [r] Test Relay | [s] Chup anh | [q] Thoat"
                cv2.putText(display_frame, guide_text, (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (200, 200, 200), 1)

            cv2.imshow(win_name, display_frame)

            if getattr(self, "test_frames_limit", 0) > 0 and total_frames_processed >= self.test_frames_limit:
                os.makedirs("snapshots", exist_ok=True)
                cv2.imwrite("snapshots/hud_card_preview.jpg", display_frame)
                print(f"[TEST MODE] Da luu anh chup HUD Card tai: snapshots/hud_card_preview.jpg")
                print(f"[TEST MODE] Da xu ly thanh cong {total_frames_processed} khung hinh thu nghiem (FPS: {current_fps:.1f}).")
                break

            key = cv2.waitKey(1) & 0xFF
            # Thoát khi bấm 'q', ESC, hoặc bấm nút [X] đóng cửa sổ
            if key == ord('q') or key == 27:
                print("\n[STOP] Nguoi dung da bam thoat chuong trinh.")
                break
            try:
                if cv2.getWindowProperty(win_name, cv2.WND_PROP_VISIBLE) < 1:
                    print("\n[STOP] Cua so da duoc dong.")
                    break
            except Exception:
                pass
            if key == 32:  # Phím SPACE: Quét sâu độ nét cao ngay lập tức
                print("\n[DEEP SCAN] Nguoi dung bam [SPACE]: Dang quet sau do net cao...")
                rw1, rh1 = int(w * 0.25), int(h * 0.15)
                rw2, rh2 = int(w * 0.75), int(h * 0.80)
                deep_crop = frame[rh1:rh2, rw1:rw2]
                self.process_ocr_async(deep_crop)
            elif key == ord('r'):
                print("\n[MANUAL] Nguoi dung bam 'r' de test Relay.")
                self.trigger_relay_async("MANUAL_TEST")
            elif key == ord('s'):
                snap_path = f"snapshots/webcam_snap_{int(time.time())}.jpg"
                os.makedirs("snapshots", exist_ok=True)
                cv2.imwrite(snap_path, frame)
                print(f"[SNAPSHOT] Da luu anh chup tai: {snap_path}")

        cam.release()
        cv2.destroyAllWindows()
        print("[WEBCAM] Da dong camera va giai phong tai nguyen thanh cong.")


def find_best_camera_id():
    """Tự động kiểm tra độ sáng quang học và chọn đúng Camera RGB thật của Laptop (loại trừ cảm biến IR tối đen)."""
    for idx in [0, 1, 2]:
        try:
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(idx)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    brightness = float(np.mean(frame))
                    if brightness > 10.0:  # Camera thật có độ sáng môi trường (80 - 140)
                        return idx
        except Exception:
            pass
    return 0


def main():
    default_cam = find_best_camera_id()
    parser = argparse.ArgumentParser(description="High-FPS Webcam ALPR Gate Simulator Bến xe Huế")
    parser.add_argument("--cam", type=int, default=default_cam, help=f"Webcam ID (mặc định phát hiện camera thật: {default_cam})")
    parser.add_argument("--relay-port", type=str, default=None, help="Cổng COM Relay (mặc định: tự động tìm hoặc COM13)")
    parser.add_argument("--no-relay", action="store_true", help="Không kích mở Relay thật")
    parser.add_argument("--debounce", type=float, default=4.0, help="Thời gian chống dội lặp lại (giây)")
    parser.add_argument("--conf", type=float, default=0.18, help="Ngưỡng tin cậy phát hiện biển số (mặc định: 0.18 cực nhạy cho điện thoại)")
    parser.add_argument("--stride", type=int, default=4, help="Chu kỳ bước nhảy YOLO (mặc định: 4 để đạt 25-30 FPS mượt mà)")
    parser.add_argument("--test-frames", type=int, default=0, help="Số khung hình chạy thử rồi tự thoát (0: chạy vô hạn)")
    parser.add_argument("--vote-thresh", type=int, default=2, help="Số lần nhận diện nhất quán đa khung hình để kích mở barie (mặc định: 2)")

    args = parser.parse_args()

    app = WebcamAlprGate(
        cam_id=args.cam,
        relay_port=args.relay_port,
        enable_relay=not args.no_relay,
        debounce_sec=args.debounce,
        conf_thresh=args.conf
    )
    app.detect_stride = max(1, args.stride)
    app.vote_threshold = max(1, args.vote_thresh)
    if args.test_frames > 0:
        app.test_frames_limit = args.test_frames
    else:
        app.test_frames_limit = 0
    app.run()


if __name__ == "__main__":
    main()
