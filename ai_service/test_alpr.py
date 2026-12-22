"""
Unit and Integration Test Suite for ALPR Pipeline & Plate Parser
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import os
import sys
import tempfile
import unittest
from typing import Dict, List
from unittest.mock import MagicMock, patch
import numpy as np

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# CÁCH LY BẮT BUỘC: mọi AlprPipeline tạo trong test phải ghi hàng đợi SQLite offline
# vào thư mục tạm, KHÔNG được rơi vào ai_service/data/ hay kiosk_rental/public/snapshots/.
_TEST_OFFLINE_QUEUE_TMPDIR = tempfile.TemporaryDirectory(prefix="alpr_test_offline_queue_")
os.environ["ALPR_OFFLINE_DB_DIR"] = _TEST_OFFLINE_QUEUE_TMPDIR.name
# Test không phụ thuộc weights cục bộ khi gọi main(); test verify_weights có ca riêng bên dưới.
os.environ.setdefault("ALPR_SKIP_WEIGHT_VERIFY", "1")

from plate_parser import PlateParser
from color_classifier import VehicleColorClassifier
from ocr_engine import PlateOcrEngine
from detector import VehicleAndPlateDetector
from tracker import VehicleTracker, TrackedVehicle
from alpr_pipeline import AlprPipeline


class TestPlateParser(unittest.TestCase):
    def setUp(self):
        self.parser = PlateParser()

    def test_clean_raw_text(self):
        self.assertEqual(self.parser.clean_raw_text("75B-012.34"), "75B01234")
        self.assertEqual(self.parser.clean_raw_text(" 43A - 123.45 "), "43A12345")

    def test_optical_correction_province_code(self):
        # Sửa chữ thành số ở 2 ký tự đầu (Mã tỉnh)
        # Ví dụ: 'TSB' -> '75B' ('T' -> '7', 'S' -> '5')
        corrected = self.parser.correct_optical_errors("TSB01234")
        self.assertEqual(corrected, "75B01234")

    def test_optical_correction_series_digit_to_letter(self):
        # Sửa số thành chữ ở ký tự thứ 3 (Series)
        # '75801234' -> '8' ở vị trí 3 phải là 'B'
        res = self.parser.parse("75801234")
        self.assertEqual(res["normalized_plate"], "75B01234")
        self.assertTrue(res["is_valid"])

    def test_optical_correction_order_number(self):
        # Sửa chữ thành số ở phần số thứ tự
        # '75B-O12.3S' -> 'O' thành '0', 'S' thành '5'
        res = self.parser.parse("75B-O12.3S")
        self.assertEqual(res["normalized_plate"], "75B01235")
        self.assertTrue(res["is_valid"])

    def test_optical_correction_extended_mappings(self):
        # Kiểm tra bảng ánh xạ mở rộng: 'C' -> '0', 'U' -> '0', '7' -> 'T'
        # '75B-12C.34' -> '75B12034'
        res = self.parser.parse("75B-12C.34")
        self.assertEqual(res["normalized_plate"], "75B12034")
        self.assertTrue(res["is_valid"])

        # '75B-12U.34' -> '75B12034'
        res2 = self.parser.parse("75B-12U.34")
        self.assertEqual(res2["normalized_plate"], "75B12034")
        self.assertTrue(res2["is_valid"])

    def test_two_line_plate_parsing(self):
        # Biển 2 dòng: dòng trên '75B', dòng dưới '012.34'
        res = self.parser.parse(["75B", "012.34"])
        self.assertEqual(res["normalized_plate"], "75B01234")
        self.assertEqual(res["layout"], "2_line")
        self.assertTrue(res["is_valid"])

    def test_two_line_reversed_order(self):
        # Biển 2 dòng nhưng OCR đọc lộn dòng dưới '012.34' trước dòng trên '75B'
        res = self.parser.parse(["012.34", "75B"])
        self.assertEqual(res["normalized_plate"], "75B01234")
        self.assertEqual(res["display_plate"], "75B-012.34")
        self.assertTrue(res["is_valid"])

    def test_two_line_with_noise_tokens(self):
        # Biển 2 dòng kèm ký tự nhiễu từ đồng hồ điện thoại ('12:30')
        res = self.parser.parse(["12:30", "012.34", "75B"])
        self.assertEqual(res["normalized_plate"], "75B01234")
        self.assertEqual(res["display_plate"], "75B-012.34")
        self.assertTrue(res["is_valid"])

    def test_special_two_letter_series(self):
        # Biển xe liên doanh (51LD01234)
        res = self.parser.parse("51LD-012.34")
        self.assertEqual(res["normalized_plate"], "51LD01234")
        self.assertEqual(res["series"], "LD")
        self.assertTrue(res["is_valid"])

    def test_phone_screen_optical_correction_and_logo_filter(self):
        # Kiểm tra ca thực địa: Chụp màn hình điện thoại có logo 'LD' và chuỗi quang học nhầm '0F8 036.84'
        res = self.parser.parse(["LD", "0F8 036.84"])
        self.assertEqual(res["normalized_plate"], "15B03684")
        self.assertEqual(res["display_plate"], "15B-036.84")
        self.assertEqual(res["province_code"], "15")
        self.assertEqual(res["series"], "B")
        self.assertTrue(res["is_valid"])

    def test_single_token_border_noise_recovery(self):
        # Kiểm tra khử nhiễu biên trái và nhầm B <-> 8
        res = self.parser.parse("058 036.84")
        self.assertEqual(res["display_plate"], "15B-036.84")
        self.assertTrue(res["is_valid"])

    def test_plate_color_yellow_commercial(self):
        # Tạo ảnh giả lập màu vàng BGR
        yellow_crop = np.zeros((60, 180, 3), dtype=np.uint8)
        yellow_crop[:, :] = (0, 200, 220)  # Vàng trong BGR
        color = self.parser.determine_plate_color(yellow_crop)
        self.assertEqual(color, "yellow")

    def test_plate_color_white_personal(self):
        # Tạo ảnh giả lập màu trắng BGR
        white_crop = np.zeros((60, 180, 3), dtype=np.uint8)
        white_crop[:, :] = (230, 230, 230)  # Trắng
        color = self.parser.determine_plate_color(white_crop)
        self.assertEqual(color, "white")

    def test_invalid_vietnam_series_letters_rejected(self):
        for bad_plate in ["75I08675", "75O12345", "75Q12345", "75J12345", "75W12345"]:
            res = self.parser.parse(bad_plate)
            self.assertFalse(res["is_valid"], f"Expected {bad_plate} to be rejected")

    def test_truncated_dotted_five_digit_plate_rejected(self):
        self.assertFalse(self.parser.parse("75C-155.9")["is_valid"])
        self.assertFalse(self.parser.parse(["75C", "155.9"])["is_valid"])

    def test_reversed_incomplete_two_line_plate_not_fabricated(self):
        res = self.parser.parse(["155.99", "75"])
        self.assertFalse(res["is_valid"])


class TestVehicleColorClassifier(unittest.TestCase):
    def setUp(self):
        self.classifier = VehicleColorClassifier()

    def test_red_vehicle(self):
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        img[:, :] = (0, 0, 240)  # BGR Red
        res = self.classifier.classify(img)
        self.assertEqual(res["dominant_color"], "red")
        self.assertGreater(res["confidence"], 0.8)

    def test_blue_vehicle(self):
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        img[:, :] = (240, 50, 0)  # BGR Blue
        res = self.classifier.classify(img)
        self.assertEqual(res["dominant_color"], "blue")
        self.assertGreater(res["confidence"], 0.8)


class TestHeadlightGlareReduction(unittest.TestCase):
    def setUp(self):
        self.ocr_engine = PlateOcrEngine()

    def test_glare_reduction_on_overexposed_image(self):
        # Giả lập ảnh biển số bị lóa đèn pha (nhiều pixel có Value > 240)
        glare_img = np.full((60, 180, 3), 100, dtype=np.uint8)
        # Tạo vùng lóa sáng ở giữa
        glare_img[10:50, 40:140] = 252

        processed = self.ocr_engine.reduce_headlight_glare(glare_img)
        self.assertEqual(processed.shape, glare_img.shape)
        # Độ sáng cực đại phải được nén giảm xuống
        self.assertLess(np.max(processed), 255)
        # Vùng xung quanh không bị méo mó
        self.assertGreater(processed[5, 5, 0], 50)

    def test_fast_plate_ocr_backend_initialized(self):
        ocr = PlateOcrEngine(backend="auto")
        self.assertEqual(ocr.backend_name, "fast_plate_ocr")
        self.assertIsNone(ocr._easyocr_fallback)
        self.assertEqual(ocr.pass3_invoked, 0)
        self.assertEqual(ocr.pass3_rescued, 0)
        dummy_crop = np.full((48, 160, 3), 210, dtype=np.uint8)
        res = ocr.recognize(dummy_crop)
        self.assertEqual(res["backend"], "fast_plate_ocr")
        self.assertIn("plate_number", res)

    def test_pass3_counters_invoked_and_rescued(self):
        from unittest.mock import patch

        ocr = PlateOcrEngine(backend="auto")
        self.assertEqual(ocr.backend_name, "fast_plate_ocr")
        dummy_crop = np.full((48, 160, 3), 210, dtype=np.uint8)

        # Case 1: Pass 3 duoc goi nhung khong cuu duoc
        with patch.object(ocr, "_run_fast_plate_ocr", return_value=("75XX", 0.60)), \
             patch.object(ocr, "_run_easyocr_on", return_value=(["75YY"], [0.55])), \
             patch("builtins.print") as mock_print:
            res_fail = ocr.recognize(dummy_crop)
        self.assertFalse(res_fail["is_valid"])
        self.assertEqual(ocr.pass3_invoked, 1)
        self.assertEqual(ocr.pass3_rescued, 0)
        self.assertTrue(any("[OCR PASS3] invoked=1 rescued=0" in str(c.args[0]) for c in mock_print.call_args_list if c.args))

        # Case 2: Pass 3 duoc goi va cuu thanh bien hop le
        with patch.object(ocr, "_run_fast_plate_ocr", return_value=("75XX", 0.60)), \
             patch.object(ocr, "_run_easyocr_on", return_value=(["75B-012.34"], [0.91])), \
             patch("builtins.print") as mock_print:
            res_ok = ocr.recognize(dummy_crop)
        self.assertTrue(res_ok["is_valid"])
        self.assertEqual(res_ok["plate_number"], "75B01234")
        self.assertEqual(ocr.pass3_invoked, 2)
        self.assertEqual(ocr.pass3_rescued, 1)
        self.assertTrue(any("[OCR PASS3] invoked=2 rescued=1" in str(c.args[0]) for c in mock_print.call_args_list if c.args))


class TestVehicleTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = VehicleTracker(iou_threshold=0.3, max_age=5, min_hits=1)

    def test_iou_computation(self):
        boxA = [10, 10, 100, 100]
        boxB = [10, 10, 100, 100]
        self.assertAlmostEqual(self.tracker.compute_iou(boxA, boxB), 1.0, places=2)

        boxC = [200, 200, 300, 300]
        self.assertEqual(self.tracker.compute_iou(boxA, boxC), 0.0)

    def test_track_lifecycle_and_id_assignment(self):
        # Frame 1: Xe xuất hiện
        matches_f1 = [{
            "vehicle": {"bbox": [100, 100, 400, 400], "class_name": "bus", "confidence": 0.9},
            "plate": {"bbox": [200, 350, 300, 390], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.85}
        }]
        tracks_f1 = self.tracker.update(matches_f1)
        self.assertEqual(len(tracks_f1), 1)
        first_id = tracks_f1[0].track_id

        # Frame 2: Xe di chuyển nhẹ (IoU cao)
        matches_f2 = [{
            "vehicle": {"bbox": [110, 110, 410, 410], "class_name": "bus", "confidence": 0.92},
            "plate": {"bbox": [210, 360, 310, 400], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.88}
        }]
        tracks_f2 = self.tracker.update(matches_f2)
        self.assertEqual(len(tracks_f2), 1)
        self.assertEqual(tracks_f2[0].track_id, first_id)
        self.assertEqual(tracks_f2[0].hits, 2)

    def test_best_frame_selection_sharpness(self):
        # Tạo 1 crop biển số mờ (đều màu) và 1 crop nét (có cạnh tương phản cao)
        blurry_crop = np.full((50, 150, 3), 128, dtype=np.uint8)

        sharp_crop = np.zeros((50, 150, 3), dtype=np.uint8)
        # Tạo sọc đen trắng tần số cao để tăng Laplacian variance
        sharp_crop[:, ::4] = 255

        vehicle_box = [100, 100, 500, 500]
        plate_box = [200, 400, 350, 450]

        # Khởi tạo track với frame mờ trước
        match_blur = {
            "vehicle": {"bbox": vehicle_box, "class_name": "car", "confidence": 0.8},
            "plate": {"bbox": plate_box, "crop": blurry_crop, "confidence": 0.7}
        }
        self.tracker.update([match_blur])
        t = self.tracker.tracks[0]
        initial_sharpness = t.best_sharpness

        # Cập nhật với frame sắc nét
        match_sharp = {
            "vehicle": {"bbox": vehicle_box, "class_name": "car", "confidence": 0.85},
            "plate": {"bbox": plate_box, "crop": sharp_crop, "confidence": 0.9}
        }
        self.tracker.update([match_sharp])
        updated_sharpness = t.best_sharpness

        # Sharpness của crop nét phải cao hơn nhiều so với crop mờ
        self.assertGreater(updated_sharpness, initial_sharpness)
        self.assertTrue(np.array_equal(t.best_plate_crop, sharp_crop))

    def test_tailgating_detection(self):
        # ĐÃ SỬA theo đúng hệ tọa độ camera cổng thật: trục y tăng dần về phía barie,
        # nên xe TRƯỚC (lead) có bbox[3] LỚN HƠN xe sau (trailing). Test cũ đặt ngược
        # (lead y2=380 < trailing y2=720) dẫn tới gắn cờ cả 2 xe.
        # Xe trước: [210, 420, 610, 720] -> center=(410, 570), h=300
        # Xe sau bám sát: [200, 100, 600, 400] -> center=(400, 250), h=300
        matches = [
            {
                "vehicle": {"bbox": [210, 420, 610, 720], "class_name": "bus", "confidence": 0.9},
                "plate": {"bbox": [360, 670, 460, 710], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.8}
            },
            {
                "vehicle": {"bbox": [200, 100, 600, 400], "class_name": "car", "confidence": 0.88},
                "plate": {"bbox": [350, 350, 450, 390], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.85}
            }
        ]

        active_tracks = self.tracker.update(matches)
        self.assertEqual(len(active_tracks), 2)
        lead = active_tracks[0]
        trailing = active_tracks[1]
        # Mặc định: chỉ xe SAU bị gắn cờ bám đuôi; xe trước KHÔNG bị khóa oan HOLD_SECURITY_ALERT.
        self.assertFalse(lead.is_tailgating)
        self.assertIsNone(lead.tailgating_target_id)
        self.assertTrue(trailing.is_tailgating)
        self.assertEqual(trailing.tailgating_target_id, lead.track_id)

    def test_detector_vehicle_classes_compatible_with_backend(self):
        from pathlib import Path
        allowed_types = {"minibus_16", "coach_29", "bus_45", "sleeper_bus", "car", "truck"}
        self.assertTrue(set(VehicleAndPlateDetector.COCO_VEHICLE_CLASSES.values()).issubset(allowed_types))

        hue_onnx = Path(current_dir) / "weights" / "best_hue_gate.onnx"
        if hue_onnx.exists():
            det = VehicleAndPlateDetector()
            self.assertEqual(det.plate_imgsz, 416)
            self.assertIn("best_hue_gate", Path(det.plate_model_path).name.lower())

    def test_tracker_temporal_majority_voting(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="minibus_16", confidence=0.9)
        t.record_plate_vote("75H04091", 0.80, "yellow")
        self.assertIsNone(t.get_consensus_plate(min_votes=2))

        t.record_plate_vote("75H04097", 0.85, "yellow")
        t.record_plate_vote("75H04097", 0.90, "yellow")
        consensus = t.get_consensus_plate(min_votes=2)
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus["plate_number"], "75H04097")
        self.assertEqual(consensus["votes"], 2)

        for i in range(20):
            t.record_plate_vote(f"75H040{i % 10}7", 0.88, "yellow")
        self.assertEqual(len(t.plate_votes), 15)


class TestAlprPipelineEndToEnd(unittest.TestCase):
    def test_pipeline_mock_execution(self):
        import sqlite3
        import tempfile
        from contextlib import closing
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                enable_roi=False,
            )
            pipeline.detector.is_mock = True  # Đảm bảo chế độ mock cho ca kiểm thử giả lập
            dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            dummy_frame[144:648, 192:1088] = (0, 0, 220)  # Giả lập xe đỏ

            with patch.object(pipeline, "send_to_laravel") as mock_send, \
                 patch.object(pipeline, "trigger_relay_direct") as mock_relay:
                events = pipeline.process_frame(dummy_frame)
                # MOCK ISOLATION: tuyệt đối không gửi API, không kích relay, không ghi SQLite.
                mock_send.assert_not_called()
                mock_relay.assert_not_called()

            # Vẫn phải trả payload đầy đủ để kiểm thử cấu trúc event và luồng --mock.
            self.assertEqual(len(events), 1)
            ev = events[0]
            self.assertEqual(ev["camera_code"], "CAM_IN_TEST")
            self.assertEqual(ev["gate_type"], "in")
            self.assertEqual(ev["detected_plate"], "75B01234")
            self.assertIn("confidence", ev)
            self.assertIn("snapshot_path", ev)
            self.assertIn("track_id", ev)
            self.assertIn("tailgating", ev)
            self.assertIn("tailgating_target_id", ev)

            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                queued = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(queued, 0)

    def test_pipeline_majority_voting_filters_single_frame_noise(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                enable_roi=False,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
            )
            pipeline.detector.is_mock = False
            dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            vehicle_dict = {
                "bbox": [200, 150, 700, 600],
                "class_name": "minibus_16",
                "confidence": 0.91,
                "crop": np.zeros((450, 500, 3), dtype=np.uint8),
            }
            plate_dict = {
                "bbox": [380, 480, 500, 540],
                "confidence": 0.89,
                "crop": np.full((60, 120, 3), 200, dtype=np.uint8),
            }
            det_output = {
                "vehicles": [vehicle_dict],
                "plates": [plate_dict],
                "matches": [{"vehicle": vehicle_dict, "plate": plate_dict}],
            }
            ocr_sequence = [
                {"plate_number": "75H04091", "plate_color": "yellow", "is_valid": True, "confidence": 0.80},
                {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.85},
                {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.90},
                {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.92},
                {"plate_number": "75A04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.95},
            ]

            with patch.object(pipeline.detector, "detect", return_value=det_output), \
                 patch.object(pipeline.ocr_engine, "recognize", side_effect=ocr_sequence), \
                 patch.object(pipeline, "send_to_laravel") as mock_send:
                # FR-P2-05: frame_key = frame_ts + hash nội dung frame -> mỗi frame có
                # định danh riêng; cùng frame lặp lại sẽ không được tính 2 phiếu.
                ev1 = pipeline.process_frame(dummy_frame, frame_ts=1.0)
                ev2 = pipeline.process_frame(dummy_frame, frame_ts=1.2)
                ev3 = pipeline.process_frame(dummy_frame, frame_ts=1.4)
                ev4 = pipeline.process_frame(dummy_frame, frame_ts=1.6)
                ev5 = pipeline.process_frame(dummy_frame, frame_ts=1.8)

                mock_send.assert_not_called()

            self.assertEqual(ev1, [])
            self.assertEqual(ev2, [])
            self.assertEqual(len(ev3), 1)
            self.assertEqual(ev3[0]["detected_plate"], "75H04097")
            self.assertEqual(ev3[0]["votes"], 2)
            self.assertEqual(ev4, [])
            self.assertEqual(ev5, [])


class TestRtspStreamBridge(unittest.TestCase):
    def test_normalize_and_sanitize_password_with_at_symbol(self):
        from stream_reader import RTSPStreamReader
        from stream_server import build_status_frame, encode_jpeg

        raw_url = "rtsp://admin:@Admin123@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0"
        normalized = RTSPStreamReader.normalize_rtsp_url(raw_url)
        self.assertEqual(
            normalized,
            "rtsp://admin:%40Admin123@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0",
        )

        reader = RTSPStreamReader(rtsp_url=raw_url, camera_name="CAM_IN_01")
        sanitized = reader._sanitize_url(raw_url)
        self.assertEqual(
            sanitized,
            "rtsp://admin:***@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0",
        )
        self.assertNotIn("Admin123", sanitized)

        frame = build_status_frame("CAM_IN_01", "192.168.1.12", "in", 1)
        jpeg = encode_jpeg(frame)
        self.assertIsNotNone(jpeg)
        self.assertTrue(jpeg.startswith(b"\xff\xd8"))

    def test_reader_stop_interrupts_reconnect_quickly(self):
        import time
        from stream_reader import RTSPStreamReader

        reader = RTSPStreamReader(
            rtsp_url="rtsp://admin:%40Admin123@127.0.0.1:59999/unused",
            camera_name="CAM_STOP_TEST",
            reconnect_delay=15.0,
            connect_timeout_sec=1.0,
        )
        # Simulate sleeping inside _handle_reconnect by skipping initial blocking connect
        reader._running = True
        reader._stop_event.clear()
        import threading
        t = threading.Thread(target=reader._handle_reconnect, daemon=True)
        t.start()
        time.sleep(0.05)

        t0 = time.time()
        reader.stop()
        t.join(timeout=1.5)
        elapsed = time.time() - t0

        self.assertFalse(t.is_alive())
        self.assertLess(elapsed, 1.5)

    def test_load_camera_configs_priority_and_normalization(self):
        import tempfile
        from pathlib import Path
        from stream_server import load_camera_configs

        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(
                'CAM_IN_01_RTSP="rtsp://admin:@Admin123@10.0.0.12:554/cam"\n',
                encoding="utf-8",
            )
            missing_db = Path(tmpdir) / "nonexistent.sqlite"

            configs = load_camera_configs(
                out_url="rtsp://admin:@Admin123@10.0.0.13:554/cli",
                sqlite_path=missing_db,
                env_path=env_file,
            )
            self.assertEqual(
                configs["CAM_IN_01"]["rtsp_url"],
                "rtsp://admin:%40Admin123@10.0.0.12:554/cam",
            )
            self.assertEqual(
                configs["CAM_OUT_01"]["rtsp_url"],
                "rtsp://admin:%40Admin123@10.0.0.13:554/cli",
            )

    def test_stream_server_http_endpoints_and_clean_shutdown(self):
        import json
        import threading
        import urllib.error
        import urllib.request
        from stream_reader import RTSPStreamReader
        from stream_server import CameraStreamRegistry, ReusableThreadingHTTPServer, make_handler

        configs = {
            "CAM_IN_01": {
                "gate_type": "in",
                "ip_address": "192.168.1.12",
                "rtsp_url": "rtsp://admin:%40Admin123@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0",
            },
            "CAM_OUT_01": {
                "gate_type": "out",
                "ip_address": "192.168.1.13",
                "rtsp_url": "rtsp://admin:%40Admin123@192.168.1.13:554/cam/realmonitor?channel=1&subtype=0",
            },
        }
        registry = CameraStreamRegistry(configs)
        # Populate dummy readers without spawning real RTSP network threads
        for code, info in configs.items():
            r = RTSPStreamReader(rtsp_url=info["rtsp_url"], camera_name=code)
            registry.readers[code] = r

        shutdown_event = threading.Event()
        server = ReusableThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(registry, target_fps=10.0, shutdown_event=shutdown_event),
        )
        port = server.server_address[1]
        srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
        srv_thread.start()

        try:
            # 1. /health — reader chưa có frame => last_frame_ts/age_seconds null
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "ok")
                self.assertIn("CAM_IN_01", health["cameras"])
                self.assertIn("CAM_OUT_01", health["cameras"])
                self.assertIn("last_frame_ts", health["cameras"]["CAM_IN_01"])
                self.assertIsNone(health["cameras"]["CAM_IN_01"]["last_frame_ts"])
                self.assertIsNone(health["cameras"]["CAM_IN_01"]["age_seconds"])

            # 2. OPTIONS CORS preflight
            req_opt = urllib.request.Request(f"http://127.0.0.1:{port}/health", method="OPTIONS")
            with urllib.request.urlopen(req_opt, timeout=3) as resp:
                self.assertEqual(resp.status, 204)
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")

            # 3. Camera offline: /snapshot và /stream phải 503, KHÔNG trả ảnh trạng thái 200
            req_head = urllib.request.Request(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", method="HEAD")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_head, timeout=3)
            self.assertEqual(ctx.exception.code, 503)
            ctx.exception.close()

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3)
            self.assertEqual(ctx.exception.code, 503)
            ctx.exception.close()

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/stream/CAM_IN_01?v=1", timeout=3)
            self.assertEqual(ctx.exception.code, 503)
            ctx.exception.close()

            # 4. 404 on unknown camera
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_UNKNOWN", timeout=3)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()

            # 5. Camera có frame mới: snapshot 200 kèm X-Frame-Timestamp + ETag; /stream phát MJPEG thật
            import time
            live_reader = registry.readers["CAM_IN_01"]
            live_reader._running = True
            live_reader.grabbed = True
            live_reader.frame = np.full((48, 64, 3), 60, dtype=np.uint8)
            live_reader.last_frame_time = time.time()

            req_head_live = urllib.request.Request(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", method="HEAD")
            with urllib.request.urlopen(req_head_live, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Content-Type"), "image/jpeg")
                self.assertTrue(resp.headers.get("X-Frame-Timestamp"))
                self.assertTrue(resp.headers.get("ETag"))
                self.assertEqual(resp.read(), b"")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                jpg = resp.read()
                self.assertTrue(jpg.startswith(b"\xff\xd8"))

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/stream/CAM_IN_01?v=1", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertIn("multipart/x-mixed-replace", resp.headers.get("Content-Type", ""))
                chunk = resp.read(2048)
                self.assertTrue(chunk.startswith(b"--frame\r\n"))
                self.assertIn(b"\xff\xd8", chunk)
        finally:
            shutdown_event.set()
            server.shutdown()
            server.server_close()
            srv_thread.join(timeout=2.0)
            self.assertFalse(srv_thread.is_alive())

    def test_reader_hung_socket_respects_connect_timeout(self):
        import socket
        import threading
        import time
        from stream_reader import RTSPStreamReader

        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def accept_and_hang():
            try:
                conn, _ = srv.accept()
                time.sleep(5.0)
                conn.close()
            except Exception:
                pass

        t = threading.Thread(target=accept_and_hang, daemon=True)
        t.start()

        reader = RTSPStreamReader(
            rtsp_url=f"rtsp://admin:%40Admin123@127.0.0.1:{port}/cam",
            camera_name="HUNG_TEST",
            connect_timeout_sec=1.5,
        )
        reader._running = True
        t0 = time.time()
        ok = reader._connect()
        elapsed = time.time() - t0
        reader.stop()
        srv.close()

        self.assertFalse(ok)
        self.assertIsNone(reader.cap)
        self.assertLess(elapsed, 4.0)

    def test_stream_server_live_video_mjpeg_and_health(self):
        import json
        import tempfile
        import threading
        import time
        import urllib.request
        from pathlib import Path
        import cv2
        from stream_server import CameraStreamRegistry, ReusableThreadingHTTPServer, make_handler

        with tempfile.TemporaryDirectory() as tmpdir:
            vid_path = Path(tmpdir) / "gate_in.avi"
            writer = cv2.VideoWriter(
                str(vid_path),
                cv2.VideoWriter_fourcc(*"MJPG"),
                15.0,
                (320, 240),
            )
            for idx in range(30):
                frame = np.zeros((240, 320, 3), dtype=np.uint8)
                frame[:, :] = (20, 80, 200)
                cv2.putText(frame, f"LIVE {idx}", (40, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                writer.write(frame)
            writer.release()

            configs = {
                "CAM_IN_01": {
                    "gate_type": "in",
                    "ip_address": "192.168.1.12",
                    "rtsp_url": str(vid_path),
                },
            }
            registry = CameraStreamRegistry(configs)
            registry.start_all()

            shutdown_event = threading.Event()
            server = ReusableThreadingHTTPServer(
                ("127.0.0.1", 0),
                make_handler(registry, target_fps=15.0, shutdown_event=shutdown_event),
            )
            port = server.server_address[1]
            srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
            srv_thread.start()

            try:
                alive = False
                for _ in range(30):
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                        self.assertEqual(resp.headers.get("Connection"), "close")
                        health = json.loads(resp.read().decode("utf-8"))
                    if health["cameras"]["CAM_IN_01"]["is_alive"]:
                        alive = True
                        break
                    time.sleep(0.1)

                self.assertTrue(alive)
                self.assertTrue(health["cameras"]["CAM_IN_01"]["is_healthy"])

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                    jpg = resp.read()
                    self.assertTrue(jpg.startswith(b"\xff\xd8"))
                    decoded = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                    self.assertIsNotNone(decoded)
                    self.assertEqual(decoded.shape[:2], (240, 320))
            finally:
                shutdown_event.set()
                server.shutdown()
                server.server_close()
                srv_thread.join(timeout=2.0)
                registry.stop_all()

    def test_file_source_1x_loop_and_snapshot_path_normalization(self):
        import tempfile
        import time
        from pathlib import Path
        import cv2
        from stream_reader import RTSPStreamReader

        self.assertEqual(
            AlprPipeline.normalize_snapshot_path("kiosk_rental/public/snapshots/live/abc.jpg"),
            "snapshots/live/abc.jpg",
        )
        self.assertEqual(
            AlprPipeline.normalize_snapshot_path("C:\\proj\\kiosk_rental\\public\\snapshots\\live\\a.jpg"),
            "snapshots/live/a.jpg",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            vid_path = Path(tmpdir) / "loop_test.avi"
            writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"MJPG"), 20.0, (160, 120))
            for i in range(6):
                frame = np.full((120, 160, 3), i * 35, dtype=np.uint8)
                writer.write(frame)
            writer.release()

            reader = RTSPStreamReader(rtsp_url=str(vid_path), camera_name="LOOP_CAM", loop_file=True)
            self.assertTrue(reader.is_file_source)
            reader.start(async_connect=False)
            try:
                time.sleep(0.45)  # > 6 frames at 20 FPS -> wraps seamlessly
                stats = reader.get_fps_stats()
                self.assertTrue(stats["is_alive"])
                self.assertEqual(stats["reconnect_count"], 0)
            finally:
                reader.stop()

    def test_stream_server_dynamic_ai_overlay_and_clean_snapshot(self):
        import json
        import threading
        import time
        import urllib.request
        import cv2
        from stream_reader import RTSPStreamReader
        from stream_server import CameraStreamRegistry, ReusableThreadingHTTPServer, make_handler

        configs = {
            "CAM_IN_01": {
                "gate_type": "in",
                "ip_address": "192.168.1.12",
                "rtsp_url": "rtsp://admin:%40Admin123@192.168.1.12:554/unused",
            }
        }
        registry = CameraStreamRegistry(configs)
        r = RTSPStreamReader(rtsp_url=configs["CAM_IN_01"]["rtsp_url"], camera_name="CAM_IN_01")
        clean_frame = np.full((360, 640, 3), 80, dtype=np.uint8)
        r._running = True
        r.grabbed = True
        r.frame = clean_frame
        r.last_frame_time = time.time()
        registry.readers["CAM_IN_01"] = r

        shutdown_event = threading.Event()
        server = ReusableThreadingHTTPServer(("127.0.0.1", 0), make_handler(registry, target_fps=15.0, shutdown_event=shutdown_event))
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()

        try:
            body = json.dumps({
                "src_w": 640,
                "src_h": 360,
                "ttl": 0.4,
                "vehicles": [{"bbox": [50, 40, 300, 260], "label": "Track #1 | bus_45 (0.91)"}],
                "plates": [{"bbox": [120, 200, 220, 240], "label": "92H-022.56 | CHOT BIEN", "locked": True}],
            }).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/overlay/CAM_IN_01",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                self.assertEqual(resp.status, 200)

            # /snapshot remains clean raw frame
            snap_jpg = registry.get_frame_jpeg("CAM_IN_01", include_overlay=False)
            snap_img = cv2.imdecode(np.frombuffer(snap_jpg, np.uint8), cv2.IMREAD_COLOR)
            self.assertLess(np.max(snap_img) - np.min(snap_img), 15)

            # /stream frame includes drawn bright yellow/green AI boxes
            ov_jpg = registry.get_frame_jpeg("CAM_IN_01", include_overlay=True)
            ov_img = cv2.imdecode(np.frombuffer(ov_jpg, np.uint8), cv2.IMREAD_COLOR)
            self.assertGreater(np.max(ov_img) - np.min(ov_img), 120)

            # After TTL expiry, overlay disappears cleanly
            time.sleep(0.5)
            expired_jpg = registry.get_frame_jpeg("CAM_IN_01", include_overlay=True)
            expired_img = cv2.imdecode(np.frombuffer(expired_jpg, np.uint8), cv2.IMREAD_COLOR)
            self.assertLess(np.max(expired_img) - np.min(expired_img), 15)
        finally:
            shutdown_event.set()
            server.shutdown()
            server.server_close()
            t.join(timeout=2.0)


class TestRoiAndTwoZoneGating(unittest.TestCase):
    def test_roi_zone_loading_and_polygon_membership(self):
        from roi_zone import GateZoneConfig, load_camera_zone

        in_zone = load_camera_zone("CAM_IN_01")
        out_zone = load_camera_zone("CAM_OUT_01")
        self.assertIsNotNone(in_zone)
        self.assertIsNotNone(out_zone)
        self.assertIsNone(load_camera_zone("CAM_IN_TEST"))

        self.assertTrue(in_zone.require_forward_motion)
        self.assertTrue(out_zone.require_forward_motion)

        # Parked bus in far yard (0.25, 0.15) must be outside CAM_OUT_01 detection_roi
        self.assertFalse(out_zone.is_vehicle_in_detection_roi([200, 30, 300, 150], 1000, 1000))
        # Opposite-lane white Toyota Hiace (anchor ~0.525, 0.23) must be outside CAM_OUT_01 detection_roi
        self.assertFalse(out_zone.is_vehicle_in_detection_roi([430, 30, 620, 230], 1000, 1000))
        # Outer road crossing car (0.30, 0.08) and near-curb public bus (0.30, 0.13) must be outside CAM_IN_01 detection_roi
        self.assertFalse(in_zone.is_vehicle_in_detection_roi([250, 20, 350, 80], 1000, 1000))
        self.assertFalse(in_zone.is_vehicle_in_detection_roi([250, 40, 350, 130], 1000, 1000))
        # Parked motorbike row on right of CAM_IN_01 (0.75, 0.30) must be outside CAM_IN_01 detection_roi
        self.assertFalse(in_zone.is_vehicle_in_detection_roi([700, 180, 800, 300], 1000, 1000))
        # Right kiosk/side area above CAM_OUT_01 perspective line (anchor 0.85, 0.45) must be outside detection_roi
        self.assertFalse(out_zone.is_vehicle_in_detection_roi([780, 280, 920, 450], 1000, 1000))
        # Left wall/barrier-post strip on CAM_OUT_01 (anchor 0.15, 0.70) must be outside detection_roi
        self.assertFalse(out_zone.is_vehicle_in_detection_roi([100, 450, 200, 700], 1000, 1000))

        # Farther pre-read zone vehicles must be in detection_roi only, not yet trigger_zone.
        # Trigger_zone đã được nâng lên còn ~18% chiều cao ROI phía trên; các điểm
        # dưới đây nằm trong dải Pre-Read 18% nên vẫn phải là detection-only.
        self.assertTrue(in_zone.is_vehicle_in_detection_roi([250, 140, 470, 320], 1000, 1000))
        self.assertFalse(in_zone.is_vehicle_in_trigger_zone([250, 140, 470, 320], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([180, 200, 320, 300], 1000, 1000))
        self.assertFalse(out_zone.is_vehicle_in_trigger_zone([180, 200, 320, 300], 1000, 1000))
        # Điểm mới đã vào trigger_zone sớm hơn hẳn baseline (trước đây anchor y=0.38/0.40
        # còn nằm trong Pre-Read), nhưng vẫn nằm trong detection_roi.
        self.assertTrue(in_zone.is_vehicle_in_detection_roi([250, 140, 470, 380], 1000, 1000))
        self.assertTrue(in_zone.is_vehicle_in_trigger_zone([250, 140, 470, 380], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([180, 300, 320, 400], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([180, 300, 320, 400], 1000, 1000))
        # (0.25, 0.50) và (0.60, 0.50) vẫn nằm sâu trong trigger_zone.
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([180, 300, 320, 500], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([180, 300, 320, 500], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([500, 300, 700, 500], 1000, 1000))

        # Closer lane vehicles inside trigger_zone (y >= 0.46), including wide 5-vertex right side near barrier and bottom edge (y2=985)
        self.assertTrue(in_zone.is_vehicle_in_trigger_zone([320, 260, 620, 560], 1000, 1000))
        self.assertTrue(in_zone.is_vehicle_in_trigger_zone([740, 500, 1000, 880], 1000, 1000))
        self.assertTrue(in_zone.is_vehicle_in_detection_roi([450, 600, 750, 985], 1000, 1000))
        self.assertTrue(in_zone.is_vehicle_in_trigger_zone([450, 600, 750, 985], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([220, 260, 500, 560], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([720, 480, 1000, 880], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([350, 600, 650, 985], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_trigger_zone([350, 600, 650, 985], 1000, 1000))

        # Kiểm chứng toán học hình học Two-Zone:
        # 1) Mọi đỉnh trigger_zone nằm trên/bên trong detection_roi.
        # 2) Diện tích trigger_zone mới tăng rõ rệt so với baseline.
        # 3) Đệm Pre-Read phía trên còn lại đúng khoảng 18% chiều cao detection_roi.
        def _polygon_area(poly):
            total = 0.0
            for i, (x1, y1) in enumerate(poly):
                x2, y2 = poly[(i + 1) % len(poly)]
                total += x1 * y2 - x2 * y1
            return abs(total) / 2.0

        baseline_trigger = {
            "CAM_IN_01": [
                [0.1982, 0.4258], [0.76, 0.41], [0.995, 0.62], [0.995, 0.88],
                [0.86, 0.88], [0.86, 0.995], [0.31, 0.995],
            ],
            "CAM_OUT_01": [
                [0.1893, 0.4603], [0.72, 0.43], [0.995, 0.66], [0.995, 0.88],
                [0.86, 0.88], [0.86, 0.995], [0.21, 0.995],
            ],
        }
        for zone in (in_zone, out_zone):
            for x, y in zone.trigger_zone:
                self.assertTrue(
                    GateZoneConfig.point_in_polygon((x * 1000, y * 1000), zone.detection_roi, 1000, 1000),
                    msg=f"{zone.camera_code} trigger vertex ({x},{y}) must be inside detection_roi",
                )
            area_old = _polygon_area(baseline_trigger[zone.camera_code])
            area_new = _polygon_area(zone.trigger_zone)
            self.assertGreater(area_new, area_old * 1.05)
            roi_ys = [p[1] for p in zone.detection_roi]
            roi_h = max(roi_ys) - min(roi_ys)
            pre_read_ratio = (zone.trigger_zone[0][1] - zone.detection_roi[0][1]) / roi_h
            self.assertGreaterEqual(pre_read_ratio, 0.15)
            self.assertLessEqual(pre_read_ratio, 0.20)

    def test_detector_filters_vehicles_outside_roi_and_pads_plate_crop(self):
        from unittest.mock import MagicMock

        det = VehicleAndPlateDetector()
        det.is_mock = False
        # Fake 2 vehicles: one parked outside ROI (y2=100), one inside ROI (y2=500)
        box_out = MagicMock()
        box_out.cls = [2]
        box_out.conf = [0.90]
        box_out.xyxy = [MagicMock(cpu=lambda: MagicMock(numpy=lambda: np.array([200, 20, 320, 100])))]

        box_in = MagicMock()
        box_in.cls = [5]
        box_in.conf = [0.92]
        box_in.xyxy = [MagicMock(cpu=lambda: MagicMock(numpy=lambda: np.array([220, 220, 520, 500])))]

        veh_res = MagicMock()
        veh_res.boxes = [box_out, box_in]
        det.vehicle_model = MagicMock(return_value=[veh_res])

        p_box = MagicMock()
        p_box.conf = [0.88]
        p_box.xyxy = [MagicMock(cpu=lambda: MagicMock(numpy=lambda: np.array([100, 200, 180, 240])))]
        p_res = MagicMock()
        p_res.boxes = [p_box]
        det.plate_model = MagicMock(return_value=[p_res])

        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        roi_poly = [[0.13, 0.22], [0.56, 0.22], [0.88, 0.96], [0.13, 0.96]]

        out_default = det.detect(frame, roi_polygon=roi_poly)
        self.assertEqual(len(out_default["vehicles"]), 1)
        self.assertEqual(out_default["plates"][0]["crop"].shape[:2], (40, 80))
        self.assertEqual(out_default["plates"][0]["padded_crop"].shape[:2], (44, 88))

        out = det.detect(frame, roi_polygon=roi_poly, plate_pad_ratio=0.06)

        self.assertEqual(len(out["vehicles"]), 1)
        self.assertEqual(out["vehicles"][0]["bbox"], [220, 220, 520, 500])
        self.assertEqual(det.plate_model.call_count, 2)
        self.assertEqual(len(out["plates"]), 1)
        # Tight bbox preserved, crop padded by 6% (80*0.06=4px -> width 88, 40*0.06=2px -> height 44)
        self.assertEqual(out["plates"][0]["bbox"], [320, 420, 400, 460])
        self.assertEqual(out["plates"][0]["crop"].shape[:2], (44, 88))

    def test_pipeline_pre_read_then_trigger_zone_and_retreat_block(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_ZONE_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.70, 0.15], [0.80, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.35], [0.70, 0.35], [0.80, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_ZONE_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
            )
            pipeline.detector.is_mock = False
            frame = np.zeros((1000, 1000, 3), dtype=np.uint8)

            def make_det(vy1, vy2, with_plate=True):
                v = {"bbox": [200, vy1, 500, vy2], "class_name": "minibus_16", "confidence": 0.91, "crop": np.zeros((vy2 - vy1, 300, 3), dtype=np.uint8)}
                if not with_plate:
                    return {"vehicles": [v], "plates": [], "matches": []}
                p = {"bbox": [300, vy2 - 60, 380, vy2 - 20], "confidence": 0.90, "crop": np.full((40, 80, 3), 200, dtype=np.uint8)}
                return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

            ocr_ok = {"plate_number": "29H89187", "plate_color": "yellow", "is_valid": True, "confidence": 0.92}

            # Frame 1 & 2: inside pre-read ROI (y2=260/290, above trigger y=350) -> vote accumulated, NOT emitted
            # Frame 3: crosses into trigger zone (y2=380 >= 350) even without plate match -> emits immediately without extra OCR
            with patch.object(pipeline.detector, "detect", side_effect=[make_det(150, 260), make_det(160, 290), make_det(200, 380, with_plate=False)]), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok) as mock_ocr:
                ev1 = pipeline.process_frame(frame, frame_ts=1.0)
                ev2 = pipeline.process_frame(frame, frame_ts=1.2)
                self.assertEqual(ev1, [])
                self.assertEqual(ev2, [])
                self.assertEqual(pipeline.tracker.tracks[0].pre_read_plate, "29H89187")

                ev3 = pipeline.process_frame(frame, frame_ts=1.4)
                self.assertEqual(len(ev3), 1)
                self.assertEqual(ev3[0]["detected_plate"], "29H89187")
                self.assertEqual(mock_ocr.call_count, 2)

            # Separate test for retreating vehicle moving strongly upward (y2: 450 -> 405 -> 360)
            retreat_zone = GateZoneConfig(
                camera_code="CAM_ZONE_RETREAT",
                enabled=True,
                detection_roi=zone.detection_roi,
                trigger_zone=zone.trigger_zone,
                min_plate_width_ratio=zone.min_plate_width_ratio,
                min_plate_height_ratio=zone.min_plate_height_ratio,
                reject_retreating=True,
                retreat_margin_ratio=0.06,
            )
            pipeline2 = AlprPipeline(
                camera_code="CAM_ZONE_RETREAT",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=3,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=retreat_zone,
            )
            pipeline2.detector.is_mock = False
            with patch.object(pipeline2.detector, "detect", side_effect=[make_det(250, 450), make_det(210, 405), make_det(170, 360)]), \
                 patch.object(pipeline2.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(pipeline2.process_frame(frame, frame_ts=1.0), [])
                self.assertEqual(pipeline2.process_frame(frame, frame_ts=1.5), [])
                self.assertEqual(pipeline2.process_frame(frame, frame_ts=2.0), [])

            # Near-duplicate optical-confusion dedup guard within dedup_seconds
            pipeline_dedup = AlprPipeline(
                camera_code="CAM_ZONE_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                dedup_seconds=8.0,
                send_api=False,
                zone_config=zone,
            )
            self.assertFalse(pipeline_dedup.is_recently_sent("29H89187"))
            self.assertTrue(pipeline_dedup.is_recently_sent("29HB9187"))   # 8 <-> B optical confusion pair
            self.assertFalse(pipeline_dedup.is_recently_sent("29H89188"))  # consecutive fleet plate NOT blocked
            self.assertFalse(pipeline_dedup.is_recently_sent("75B01234"))

            # Verify fallback retry onto padded_crop when tight crop OCR is invalid
            pipeline3 = AlprPipeline(
                camera_code="CAM_ZONE_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=1,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
            )
            pipeline3.detector.is_mock = False
            v3 = {"bbox": [200, 200, 500, 420], "class_name": "minibus_16", "confidence": 0.91, "crop": np.zeros((220, 300, 3), dtype=np.uint8)}
            p3 = {
                "bbox": [300, 360, 380, 400],
                "confidence": 0.90,
                "crop": np.full((40, 80, 3), 200, dtype=np.uint8),
                "padded_crop": np.full((44, 88, 3), 210, dtype=np.uint8),
            }
            det3 = {"vehicles": [v3], "plates": [p3], "matches": [{"vehicle": v3, "plate": p3}]}
            ocr_bad = {"plate_number": "UNKNOWN", "plate_color": "yellow", "is_valid": False, "confidence": 0.0}
            with patch.object(pipeline3.detector, "detect", return_value=det3), \
                 patch.object(pipeline3.ocr_engine, "recognize", side_effect=[ocr_bad, ocr_ok]) as mock_fb:
                evs_fb = pipeline3.process_frame(frame)
                self.assertEqual(mock_fb.call_count, 2)
                self.assertEqual(len(evs_fb), 1)
                self.assertEqual(evs_fb[0]["detected_plate"], "29H89187")

    def test_suppress_overlapping_vehicles_merges_duplicate_classes_keeps_tailgating(self):
        v_car = {"bbox": [300, 120, 720, 620], "class_name": "car", "confidence": 0.72, "crop": np.zeros((10, 10, 3), dtype=np.uint8)}
        v_mini = {"bbox": [290, 80, 740, 640], "class_name": "minibus_16", "confidence": 0.68, "crop": np.zeros((10, 10, 3), dtype=np.uint8)}
        v_next = {"bbox": [850, 150, 1200, 600], "class_name": "car", "confidence": 0.85, "crop": np.zeros((10, 10, 3), dtype=np.uint8)}

        merged = VehicleAndPlateDetector._suppress_overlapping_vehicles([v_car, v_mini, v_next])
        self.assertEqual(len(merged), 2)
        bboxes = [v["bbox"] for v in merged]
        self.assertIn(v_mini["bbox"], bboxes)
        self.assertIn(v_next["bbox"], bboxes)
        self.assertNotIn(v_car["bbox"], bboxes)

    def test_detector_rejects_oversized_and_upper_cargo_false_plates(self):
        from unittest.mock import MagicMock

        det = VehicleAndPlateDetector()
        det.is_mock = False

        box_veh = MagicMock()
        box_veh.cls = [7]
        box_veh.conf = [0.88]
        box_veh.xyxy = [MagicMock(cpu=lambda: MagicMock(numpy=lambda: np.array([200, 100, 800, 900])))]
        veh_res = MagicMock()
        veh_res.boxes = [box_veh]
        det.vehicle_model = MagicMock(return_value=[veh_res])

        def make_pbox(coords, conf):
            b = MagicMock()
            b.conf = [conf]
            b.xyxy = [MagicMock(cpu=lambda: MagicMock(numpy=lambda: np.array(coords)))]
            return b

        p_res = MagicMock()
        p_res.boxes = [
            make_pbox([100, 400, 320, 560], 0.90),  # oversized false cargo plate
            make_pbox([150, 80, 260, 130], 0.85),   # upper cargo text (cy_rel < 0.30)
            make_pbox([220, 620, 340, 670], 0.28),  # real low-contrast bumper plate
        ]
        det.plate_model = MagicMock(return_value=[p_res])

        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        out = det.detect(frame, conf_threshold=0.35)
        self.assertEqual(len(out["plates"]), 1)
        self.assertEqual(out["plates"][0]["bbox"], [420, 720, 540, 770])
        self.assertAlmostEqual(out["plates"][0]["confidence"], 0.28, places=3)

        # Also verify a watermark box in bottom-right (e.g. IMOU at [860..980, 860..920]) inside an exiting vehicle crop is rejected by roi_polygon
        p_res.boxes = [
            make_pbox([660, 760, 780, 810], 0.89),  # full coords [860, 860, 980, 910] -> outside roi corner
            make_pbox([220, 620, 340, 670], 0.55),  # real bumper plate inside roi
        ]
        roi = [[0.0, 0.0], [0.99, 0.0], [0.99, 0.84], [0.84, 0.84], [0.84, 0.99], [0.0, 0.99]]
        out_roi = det.detect(frame, conf_threshold=0.35, roi_polygon=roi)
        self.assertEqual(len(out_roi["plates"]), 1)
        self.assertEqual(out_roi["plates"][0]["bbox"], [420, 720, 540, 770])

    def test_roi_allows_long_one_line_plate_height(self):
        from roi_zone import load_camera_zone

        in_zone = load_camera_zone("CAM_IN_01")
        self.assertIsNotNone(in_zone)
        # Wide 1-line plate (pw/W=0.0347 >= 0.034, ph/H=0.0173 >= 0.0168, aspect=3.57) should pass
        self.assertTrue(in_zone.is_plate_large_enough([900, 400, 1000, 428], 2880, 1620))
        # Distant narrow plate (pw/W=0.0278 < 0.034) should wait for closer frame
        self.assertFalse(in_zone.is_plate_large_enough([900, 400, 980, 428], 2880, 1620))
        # Too thin vertically even for 1-line plate (ph/H=0.0148 < 0.0168) should wait
        self.assertFalse(in_zone.is_plate_large_enough([900, 400, 1000, 424], 2880, 1620))

    def test_tracker_character_level_consensus_fallback_for_weathered_plates(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        t.record_plate_vote("75C80289", 0.77, "white")
        t.record_plate_vote("25C10289", 0.85, "white")
        t.record_plate_vote("26C10299", 0.71, "white")
        t.record_plate_vote("75C90289", 0.90, "white")

        self.assertIsNone(t.get_consensus_plate(min_votes=2, allow_char_consensus=False))
        consensus = t.get_consensus_plate(min_votes=2, allow_char_consensus=True)
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus["plate_number"], "75C10289")
        self.assertEqual(consensus["votes"], 4)

        low_t = TrackedVehicle(track_id=2, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        low_t.record_plate_vote("34E1128", 0.43, "white")
        low_t.record_plate_vote("73A31201", 0.46, "white")
        low_t.record_plate_vote("34E1120", 0.44, "white")
        self.assertIsNone(low_t.get_consensus_plate(min_votes=2, allow_char_consensus=True))

        # Sharpness bonus should tip char-level tie-breaks toward crisp frames over motion-blurred ones
        sharp_t = TrackedVehicle(track_id=3, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        sharp_t.record_plate_vote("75H06365", 0.80, "yellow", sharpness=450.0)
        sharp_t.record_plate_vote("75H06765", 0.80, "yellow", sharpness=420.0)
        sharp_t.record_plate_vote("79H06355", 0.82, "yellow", sharpness=20.0)
        sharp_t.record_plate_vote("79H06755", 0.82, "yellow", sharpness=20.0)
        sharp_cons = sharp_t.get_consensus_plate(min_votes=2, allow_char_consensus=True)
        self.assertIsNotNone(sharp_cons)
        self.assertEqual(sharp_cons["plate_number"], "75H06365")

    def test_pipeline_refines_pre_read_when_vehicle_gets_closer(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_REFINE_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.90, 0.15], [0.90, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.35], [0.90, 0.35], [0.90, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_REFINE_TEST",
                gate_type="out",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
            )
            pipeline.detector.is_mock = False
            frame = np.zeros((1000, 1000, 3), dtype=np.uint8)

            def make_det(vy2, pw, ph):
                v = {"bbox": [200, vy2 - 150, 500, vy2], "class_name": "car", "confidence": 0.90, "crop": np.zeros((150, 300, 3), dtype=np.uint8)}
                p = {"bbox": [300, vy2 - 20 - ph, 300 + pw, vy2 - 20], "confidence": 0.85, "crop": np.full((ph, pw, 3), 220, dtype=np.uint8)}
                return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

            ocr_far = {"plate_number": "75A31201", "plate_color": "white", "is_valid": True, "confidence": 0.80}
            ocr_near = {"plate_number": "75A38201", "plate_color": "white", "is_valid": True, "confidence": 0.99}

            with patch.object(
                pipeline.detector,
                "detect",
                side_effect=[
                    make_det(260, 60, 25),
                    make_det(270, 60, 25),
                    make_det(300, 110, 55),
                    make_det(310, 110, 55),
                    make_det(360, 110, 55),
                ],
            ), patch.object(
                pipeline.ocr_engine,
                "recognize",
                side_effect=[ocr_far, ocr_far, ocr_near, ocr_near],
            ) as mock_ocr:
                self.assertEqual(pipeline.process_frame(frame, frame_ts=1.0), [])
                self.assertEqual(pipeline.process_frame(frame, frame_ts=1.2), [])
                self.assertEqual(pipeline.tracker.tracks[0].pre_read_plate, "75A31201")

                self.assertEqual(pipeline.process_frame(frame, frame_ts=1.4), [])
                self.assertEqual(pipeline.process_frame(frame, frame_ts=1.6), [])
                self.assertEqual(pipeline.tracker.tracks[0].pre_read_plate, "75A38201")

                evs = pipeline.process_frame(frame, frame_ts=1.8)
                self.assertEqual(len(evs), 1)
                self.assertEqual(evs[0]["detected_plate"], "75A38201")
                self.assertEqual(mock_ocr.call_count, 4)

    def test_pipeline_keeps_emitted_track_alive_across_plate_dropout_preventing_double_emit(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_DROPOUT_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.90, 0.15], [0.90, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.25], [0.90, 0.25], [0.90, 0.95], [0.10, 0.95]],
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_DROPOUT_TEST",
                gate_type="out",
                snapshots_dir=tmpdir,
                dedup_seconds=8.0,
                min_votes=2,
                send_api=False,
                zone_config=zone,
            )
            pipeline.detector.is_mock = False
            frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
            v = {"bbox": [350, 300, 650, 750], "class_name": "car", "confidence": 0.90, "crop": np.zeros((450, 300, 3), dtype=np.uint8)}
            p = {"bbox": [450, 640, 530, 690], "confidence": 0.88, "crop": np.full((50, 80, 3), 220, dtype=np.uint8)}
            det_with_plate = {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}
            det_no_plate = {"vehicles": [v], "plates": [], "matches": []}
            ocr_ok = {"plate_number": "75C06314", "plate_color": "white", "is_valid": True, "confidence": 0.99}

            total_events = []
            with patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                with patch.object(pipeline.detector, "detect", return_value=det_with_plate):
                    total_events.extend(pipeline.process_frame(frame, frame_ts=0.0))
                    total_events.extend(pipeline.process_frame(frame, frame_ts=1.0))
                self.assertEqual(len(total_events), 1)

                # 20 frames with vehicle present but plate dropped out (> max_age=15)
                with patch.object(pipeline.detector, "detect", return_value=det_no_plate):
                    for step in range(2, 22):
                        evs = pipeline.process_frame(frame, frame_ts=float(step))
                        self.assertEqual(evs, [])

                # Frame 25 (>20s later, well past dedup_seconds=8.0) with plate back: same track must NOT re-emit
                with patch.object(pipeline.detector, "detect", return_value=det_with_plate):
                    evs_late = pipeline.process_frame(frame, frame_ts=25.0)
                    self.assertEqual(evs_late, [])

            self.assertEqual(len(pipeline.tracker.tracks), 1)
            self.assertEqual(pipeline.tracker.tracks[0].emitted_plate, "75C06314")

    def test_pipeline_post_emit_refines_in_trigger_without_double_emit(self):
        import tempfile
        from unittest.mock import MagicMock, patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_POST_EMIT",
            enabled=True,
            detection_roi=[[0.10, 0.10], [0.90, 0.10], [0.90, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.25], [0.90, 0.25], [0.90, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            require_forward_motion=True,
            min_forward_ratio=0.025,
        )
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)

        def make_det(y2):
            v = {
                "bbox": [350, y2 - 250, 650, y2],
                "class_name": "car",
                "confidence": 0.92,
                "crop": np.zeros((250, 300, 3), dtype=np.uint8),
            }
            scale = 1.0 + max(0, y2 - 300) / 300.0
            plate_w = int(round(100 * scale))
            plate_h = int(round(55 * scale))
            p = {
                "bbox": [450, y2 - 20 - plate_h, 450 + plate_w, y2 - 20],
                "confidence": 0.90,
                "crop": np.full((plate_h, plate_w, 3), 210, dtype=np.uint8),
            }
            return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

        initial_read = {
            "plate_number": "75C06314", "plate_color": "white",
            "is_valid": True, "confidence": 0.94,
        }
        refined_read = {
            "plate_number": "75C06315", "plate_color": "white",
            "is_valid": True, "confidence": 0.99,
        }
        dets = [make_det(y2) for y2 in (300, 330, 360, 390, 420, 450, 480, 510, 540)]

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_POST_EMIT",
                gate_type="in",
                snapshots_dir=tmpdir,
                dedup_seconds=20.0,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=True,
                relay_direct=True,
                relay_url="http://127.0.0.1:9/barrier",
                overlay_url="http://127.0.0.1:9/overlay",
                zone_config=zone,
                post_emit_max_refines=3,
            )
            pipeline.detector.is_mock = False
            events = []
            with patch.object(pipeline.detector, "detect", side_effect=dets), \
                 patch.object(pipeline.ocr_engine, "recognize", side_effect=[initial_read, initial_read, refined_read, refined_read, refined_read]) as mock_ocr, \
                 patch.object(pipeline, "send_to_laravel", MagicMock()) as send_mock, \
                 patch.object(pipeline, "trigger_relay_direct", MagicMock(return_value=True)) as relay_mock, \
                 patch.object(pipeline, "push_live_overlay", MagicMock()) as overlay_mock:
                for idx in range(len(dets)):
                    events.extend(pipeline.process_frame(frame, frame_ts=1.0 + idx * 0.2))

            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "75C06314")
            # BẤT BIẾN: chỉ 1 event, 1 lần gọi Laravel, 1 xung relay cho cùng track.
            self.assertEqual(send_mock.call_count, 1)
            self.assertEqual(relay_mock.call_count, 1)

            track = pipeline.tracker.tracks[0]
            self.assertEqual(track.emitted_plate, "75C06314")
            self.assertEqual(track.refined_plate, "75C06315")
            self.assertGreaterEqual(track.refined_confidence, 0.65)
            self.assertEqual(track.post_emit_refine_count, 3)
            self.assertEqual(pipeline.post_emit_refine_total, 3)
            self.assertEqual(mock_ocr.call_count, 5)  # 2 frame chốt + 3 lượt tinh chỉnh

            last_overlay = overlay_mock.call_args_list[-1].args[2]
            labels = [meta["label"] for meta in last_overlay.values()]
            self.assertTrue(
                any("TINH CHINH:" in label and "75C-063.15" in label for label in labels),
                msg=f"overlay must show refined plate, got: {labels}",
            )
            self.assertTrue(any(row["changed"] for row in pipeline.post_emit_refine_log))

    def test_post_emit_ocr_failure_preserves_existing_refined_plate(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_REFINE_PRESERVE",
            enabled=True,
            detection_roi=[[0.10, 0.10], [0.90, 0.10], [0.90, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.25], [0.90, 0.25], [0.90, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            require_forward_motion=True,
            min_forward_ratio=0.025,
        )
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        vehicle = {
            "bbox": [350, 200, 650, 450],
            "class_name": "car",
            "confidence": 0.92,
            "crop": np.zeros((250, 300, 3), dtype=np.uint8),
        }
        plate = {
            "bbox": [450, 300, 560, 360],
            "confidence": 0.90,
            "crop": np.full((60, 110, 3), 210, dtype=np.uint8),
        }
        invalid = {
            "plate_number": "UNKNOWN", "plate_color": "white",
            "is_valid": False, "confidence": 0.10,
        }
        pending = {
            "plate_number": "75C06314", "plate_color": "white",
            "is_valid": True, "confidence": 0.70,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_REFINE_PRESERVE",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                post_emit_max_refines=5,
            )
            pipeline.detector.is_mock = False
            self.assertEqual(pipeline.post_emit_refine_log.maxlen, 500)
            track = TrackedVehicle(
                track_id=7, bbox=vehicle["bbox"], class_name="car", confidence=0.92
            )
            track.emitted_plate = "75C06314"
            track.refined_plate = "75C06315"
            track.refined_confidence = 0.99
            track.refined_votes = 3
            track.post_emit_last_frame_seq = 0
            track.post_emit_last_area = 1000.0
            track.post_emit_last_sharpness = 100.0
            pipeline._frame_seq = 10
            pipeline.tracker.tracks = [track]
            overlay = {}
            banners = []

            with patch.object(
                pipeline.ocr_engine, "recognize", side_effect=[invalid, pending]
            ):
                pipeline._handle_emitted_track_refinement(
                    frame, vehicle, plate, track, 1000, 1000, overlay,
                    lambda *args: banners.append(args),
                )
                label_after_invalid = overlay[id(plate)]["label"]
                self.assertEqual(track.refined_plate, "75C06315")
                self.assertEqual(track.refined_confidence, 0.99)
                self.assertIn("TINH CHINH: 75C-063.15", label_after_invalid)
                self.assertNotIn("CHUA DOC DUOC", label_after_invalid)

                # Frame valid nhưng chưa đủ consensus: không được xóa refined_plate cũ.
                pipeline._frame_seq = 20
                pipeline._handle_emitted_track_refinement(
                    frame, vehicle, plate, track, 1000, 1000, overlay,
                    lambda *args: banners.append(args),
                )
                label_after_pending = overlay[id(plate)]["label"]
                self.assertEqual(track.refined_plate, "75C06315")
                self.assertEqual(track.refined_confidence, 0.99)
                self.assertIn("TINH CHINH: 75C-063.15", label_after_pending)

    def test_pipeline_waits_for_ocr_sized_plate_before_unverified(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_FAR_EDGE",
            enabled=True,
            detection_roi=[[0.10, 0.10], [0.90, 0.10], [0.90, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.25], [0.90, 0.25], [0.90, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            require_forward_motion=True,
            min_forward_ratio=0.025,
        )
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)

        def make_det(y2, plate_w, plate_h):
            v = {
                "bbox": [350, y2 - 250, 650, y2],
                "class_name": "car",
                "confidence": 0.92,
                "crop": np.zeros((250, 300, 3), dtype=np.uint8),
            }
            p = {
                "bbox": [450, y2 - 20 - plate_h, 450 + plate_w, y2 - 20],
                "confidence": 0.88,
                "crop": np.full((plate_h, plate_w, 3), 210, dtype=np.uint8),
            }
            return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

        # 8 frame đầu ở mép xa: biển 30x10 (<42x14 va < min height) nên KHÔNG đủ điều kiện OCR.
        # 2 frame sau tiến gần, biển 110x60 đọc được -> phải chốt biển thật, không UNVERIFIED.
        far_dets = [make_det(y2, 30, 10) for y2 in range(300, 511, 30)]
        near_dets = [make_det(y2, 110, 60) for y2 in (540, 570)]
        ocr_ok = {"plate_number": "75H05705", "plate_color": "yellow", "is_valid": True, "confidence": 0.96}

        with tempfile.TemporaryDirectory() as tmpdir:
            p = AlprPipeline(
                camera_code="CAM_FAR_EDGE",
                gate_type="out",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p.detector.is_mock = False
            events = []
            with patch.object(p.detector, "detect", side_effect=far_dets + near_dets), \
                 patch.object(p.ocr_engine, "recognize", side_effect=[ocr_ok, ocr_ok]) as mock_ocr:
                for idx in range(len(far_dets) + len(near_dets)):
                    events.extend(p.process_frame(frame, frame_ts=10.0 + idx * 0.2))

            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "75H05705")
            self.assertNotIn("UNVERIFIED", [e["detected_plate"] for e in events])
            self.assertEqual(mock_ocr.call_count, 2)  # chi OCR 2 frame du lon
            track = p.tracker.tracks[0]
            self.assertGreaterEqual(track.trigger_zone_hits, 8)
            self.assertEqual(track.trigger_zone_ocr_hits, 2)

        # Xe that su mo / khong doc duoc bien: van phai UNVERIFIED dung han sau 6 frame
        # du dieu kien OCR, khong som hon.
        blurry_dets = [make_det(y2, 110, 60) for y2 in (300, 330, 360, 390, 420, 450, 480)]
        ocr_bad = {"plate_number": "UNKNOWN", "plate_color": "yellow", "is_valid": False, "confidence": 0.10}
        with tempfile.TemporaryDirectory() as tmpdir:
            p2 = AlprPipeline(
                camera_code="CAM_FAR_EDGE_BLUR",
                gate_type="out",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p2.detector.is_mock = False
            per_frame = []
            with patch.object(p2.detector, "detect", side_effect=blurry_dets), \
                 patch.object(p2.ocr_engine, "recognize", return_value=ocr_bad):
                for idx in range(len(blurry_dets)):
                    per_frame.append(p2.process_frame(frame, frame_ts=20.0 + idx * 0.2))

            self.assertEqual([len(evs) for evs in per_frame[:5]], [0, 0, 0, 0, 0])
            self.assertEqual(len(per_frame[5]), 1)
            self.assertEqual(per_frame[5][0]["detected_plate"], "UNVERIFIED")

    def test_pipeline_requires_forward_motion_blocks_stationary_and_lateral_allows_advancing(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_FWD_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.90, 0.15], [0.90, 0.995], [0.10, 0.995]],
            trigger_zone=[[0.10, 0.46], [0.90, 0.46], [0.90, 0.995], [0.10, 0.995]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            require_forward_motion=True,
            min_forward_ratio=0.025,
        )
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        ocr_ok = {"plate_number": "75H05705", "plate_color": "yellow", "is_valid": True, "confidence": 0.96}

        def make_det(x1, vy2):
            v = {"bbox": [x1, vy2 - 200, x1 + 300, vy2], "class_name": "car", "confidence": 0.92, "crop": np.zeros((200, 300, 3), dtype=np.uint8)}
            p = {"bbox": [x1 + 100, vy2 - 60, x1 + 190, vy2 - 20], "confidence": 0.91, "crop": np.full((40, 90, 3), 220, dtype=np.uint8)}
            return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Stationary vehicle parked inside trigger_zone (delta_y <= 2px < 25px) -> blocked
            p_stat = AlprPipeline("CAM_FWD_TEST", "out", snapshots_dir=tmpdir, min_votes=2, send_api=False, zone_config=zone)
            p_stat.detector.is_mock = False
            with patch.object(p_stat.detector, "detect", side_effect=[make_det(250, 550), make_det(250, 552), make_det(250, 551)]), \
                 patch.object(p_stat.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(p_stat.process_frame(frame, frame_ts=1.0), [])
                self.assertEqual(p_stat.process_frame(frame, frame_ts=1.5), [])
                self.assertEqual(p_stat.process_frame(frame, frame_ts=2.0), [])
                self.assertEqual(p_stat.tracker.tracks[0].pre_read_plate, "75H05705")

            # 2. Lateral-cutting vehicle at nearly constant y (x: 250->310->370, y2: 600->602->605) -> blocked
            p_lat = AlprPipeline("CAM_FWD_TEST", "out", snapshots_dir=tmpdir, min_votes=2, send_api=False, zone_config=zone)
            p_lat.detector.is_mock = False
            with patch.object(p_lat.detector, "detect", side_effect=[make_det(250, 600), make_det(310, 602), make_det(370, 605)]), \
                 patch.object(p_lat.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(p_lat.process_frame(frame, frame_ts=1.0), [])
                self.assertEqual(p_lat.process_frame(frame, frame_ts=1.5), [])
                self.assertEqual(p_lat.process_frame(frame, frame_ts=2.0), [])

            # 3. Advancing vehicle inside trigger_zone (y2: 480 -> 515, delta=35 >= 25) -> emits 1 event
            p_adv = AlprPipeline("CAM_FWD_TEST", "out", snapshots_dir=tmpdir, min_votes=2, send_api=False, zone_config=zone)
            p_adv.detector.is_mock = False
            with patch.object(p_adv.detector, "detect", side_effect=[make_det(250, 480), make_det(250, 515)]), \
                 patch.object(p_adv.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(p_adv.process_frame(frame, frame_ts=1.0), [])
                evs_adv = p_adv.process_frame(frame, frame_ts=1.5)
                self.assertEqual(len(evs_adv), 1)
                self.assertEqual(evs_adv[0]["detected_plate"], "75H05705")

            # 4. Vehicle advancing from PRE-READ (320 -> 420 -> 500) then pausing at barrier (500) -> emits cleanly
            p_flow = AlprPipeline("CAM_FWD_TEST", "out", snapshots_dir=tmpdir, min_votes=2, send_api=False, zone_config=zone)
            p_flow.detector.is_mock = False
            with patch.object(p_flow.detector, "detect", side_effect=[make_det(250, 320), make_det(250, 420), make_det(250, 500), make_det(250, 500)]), \
                 patch.object(p_flow.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(p_flow.process_frame(frame, frame_ts=1.0), [])
                self.assertEqual(p_flow.process_frame(frame, frame_ts=1.5), [])
                evs_flow = p_flow.process_frame(frame, frame_ts=2.0)
                self.assertEqual(len(evs_flow), 1)
                self.assertEqual(evs_flow[0]["detected_plate"], "75H05705")
                self.assertEqual(p_flow.process_frame(frame, frame_ts=2.5), [])

    def test_resolve_ort_providers_prefers_gpu_and_falls_back_to_cpu(self):
        from device_utils import resolve_ort_providers

        self.assertEqual(
            resolve_ort_providers("auto", ["CPUExecutionProvider", "DmlExecutionProvider", "CUDAExecutionProvider"]),
            ["CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider"],
        )
        self.assertEqual(
            resolve_ort_providers("auto", ["CPUExecutionProvider", "DmlExecutionProvider"]),
            ["DmlExecutionProvider", "CPUExecutionProvider"],
        )
        self.assertEqual(
            resolve_ort_providers("auto", ["CPUExecutionProvider"]),
            ["CPUExecutionProvider"],
        )
        self.assertEqual(
            resolve_ort_providers("cpu", ["CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider"]),
            ["CPUExecutionProvider"],
        )

    def test_create_ort_session_falls_back_to_cpu_on_gpu_failure(self):
        from unittest.mock import MagicMock, patch
        import onnxruntime as ort
        from device_utils import create_ort_session

        cpu_session = MagicMock()
        cpu_session.get_providers.return_value = ["CPUExecutionProvider"]

        with patch.object(ort, "get_available_providers", return_value=["DmlExecutionProvider", "CPUExecutionProvider"]), \
             patch.object(ort, "InferenceSession", side_effect=[RuntimeError("GPU init failed"), cpu_session]) as mock_sess:
            sess, active = create_ort_session("dummy.onnx", device="auto")

        self.assertIs(sess, cpu_session)
        self.assertEqual(active, "CPUExecutionProvider")
        self.assertEqual(mock_sess.call_count, 2)
        self.assertEqual(mock_sess.call_args_list[0].kwargs["providers"], ["DmlExecutionProvider", "CPUExecutionProvider"])
        self.assertEqual(mock_sess.call_args_list[1].kwargs["providers"], ["CPUExecutionProvider"])

    def test_detector_onnx_gpu_and_cpu_parity(self):
        from pathlib import Path
        import cv2
        import onnxruntime as ort
        from detector import _OnnxYoloModel

        det_auto = VehicleAndPlateDetector(device="auto")
        det_cpu = VehicleAndPlateDetector(device="cpu")

        self.assertFalse(det_auto.is_mock)
        self.assertEqual(det_auto.backend, "onnx")
        self.assertIsInstance(det_auto.vehicle_model, _OnnxYoloModel)
        self.assertIsInstance(det_cpu.vehicle_model, _OnnxYoloModel)
        self.assertEqual(det_cpu.execution_provider, "CPUExecutionProvider")

        avail = ort.get_available_providers()
        if "CUDAExecutionProvider" in avail or "DmlExecutionProvider" in avail:
            if det_auto.execution_provider == "CPUExecutionProvider":
                # Provider có trong build (vd. onnxruntime-directml) nhưng máy không có GPU khả dụng
                # (GitHub-hosted runner) → device_utils fallback CPU là hành vi đúng; không assert GPU.
                self.skipTest(
                    "GPU provider được liệt kê nhưng không có thiết bị khả dụng (nên fallback CPU) — "
                    "bỏ qua GPU parity assertion trên runner không GPU."
                )
            self.assertNotEqual(det_auto.execution_provider, "CPUExecutionProvider")

        video_path = Path(__file__).resolve().parent.parent / "docs" / "demo_videos" / "CAM_IN_01_Highlight_98s.mp4"
        if not video_path.exists():
            self.skipTest("Demo video not present")

        cap = cv2.VideoCapture(str(video_path))
        sample_frame = None
        try:
            for f_idx in range(0, 600, 25):
                cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
                ok, frm = cap.read()
                if not ok or frm is None:
                    continue
                res = det_cpu.detect(frm)
                if res["vehicles"] and res["plates"]:
                    sample_frame = frm
                    break
        finally:
            cap.release()

        self.assertIsNotNone(sample_frame, "Expected at least one frame with vehicle and plate in demo video")
        res_auto = det_auto.detect(sample_frame)
        res_cpu = det_cpu.detect(sample_frame)
        self.assertGreaterEqual(len(res_auto["vehicles"]), 1)
        self.assertGreaterEqual(len(res_auto["plates"]), 1)
        self.assertEqual(len(res_auto["vehicles"]), len(res_cpu["vehicles"]))
        self.assertEqual(len(res_auto["plates"]), len(res_cpu["plates"]))

    def test_province_80_and_p1_edge_enhancements(self):
        import sqlite3
        import tempfile
        from unittest.mock import MagicMock, patch
        import requests

        # 1. Province 80 (Cuc CSGT) must parse validly
        parser = PlateParser()
        res80 = parser.parse("80A-012.34")
        self.assertTrue(res80["is_valid"])
        self.assertEqual(res80["normalized_plate"], "80A01234")
        self.assertEqual(res80["province_code"], "80")

        # 2. Tracker catches plate-occluded tailgating vehicle via all_vehicles.
        # ĐÃ SỬA tọa độ: y tăng về phía barie => xe trước (có biển) y2 LỚN HƠN;
        # xe sau bị che biển dính sát mép xe trước => đánh dấu has_occluded_tailgater
        # trên xe trước để không lọt trạm, đồng thời xe sau bị gắn cờ bám đuôi.
        tracker = VehicleTracker(iou_threshold=0.35, max_age=10, min_hits=1)
        lead_veh = {"bbox": [200, 400, 560, 680], "class_name": "bus_45", "confidence": 0.92}
        lead_plate = {"bbox": [330, 630, 430, 670], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.88}
        trailing_veh = {"bbox": [210, 100, 570, 380], "class_name": "car", "confidence": 0.85}
        active = tracker.update(matches := [{"vehicle": lead_veh, "plate": lead_plate}], all_vehicles=[lead_veh, trailing_veh])
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(active), 2)
        lead_track = active[0]
        trailing_track = active[1]
        self.assertTrue(trailing_track.is_tailgating)
        self.assertEqual(trailing_track.tailgating_target_id, lead_track.track_id)
        self.assertTrue(lead_track.has_occluded_tailgater)
        self.assertEqual(lead_track.trailing_tailgater_id, trailing_track.track_id)
        self.assertTrue(lead_track.is_tailgating)

        # 3. AlprPipeline saves plate_crop_path, buffers on network error, and flushes SQLite queue on recovery
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_P1",
                gate_type="in",
                snapshots_dir=tmpdir,
                send_api=True,
                enable_roi=False,
                api_key="test-key",
            )
            frame = np.full((360, 640, 3), 120, dtype=np.uint8)
            veh = {"bbox": [100, 80, 420, 320], "class_name": "truck", "confidence": 0.91, "crop": frame[80:320, 100:420]}

            with patch.object(pipeline._http, "post", side_effect=requests.exceptions.ConnectionError("Offline")):
                ev = pipeline._emit_vehicle_event(
                    frame=frame,
                    vehicle=veh,
                    plate_bbox=[220, 250, 320, 290],
                    plate_number="80A01234",
                    plate_color="blue",
                    confidence=0.95,
                    vote_count=3,
                    matching_track=active[0],
                )

            self.assertIsNotNone(ev["plate_crop_path"])
            self.assertTrue(ev["tailgating"])

            from contextlib import closing
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                cnt_before = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(cnt_before, 1)

            ok_resp = MagicMock(status_code=200)
            with patch.object(pipeline._http, "post", return_value=ok_resp):
                flushed = pipeline.flush_offline_queue()
            self.assertEqual(flushed, 1)

            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                cnt_after = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(cnt_after, 0)

    def test_alpr_background_flush_worker_and_hmac_headers(self):
        import tempfile
        import time
        import sqlite3
        from contextlib import closing
        from unittest.mock import MagicMock, patch
        from ai_service.alpr_pipeline import AlprPipeline

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "edge_bg_test.db")
            pipeline = AlprPipeline(
                camera_code="CAM_IN_BG",
                gate_type="in",
                send_api=True,
                api_key="super-secret-gate-key",
                snapshots_dir=tmpdir,
                offline_queue_db=db_path,
                enable_roi=False,
            )
            pipeline._enqueue_offline_event({"detected_plate": "75B12345", "gate_type": "in"})

            captured_headers = {}

            def fake_post(url, data=None, headers=None, **kwargs):
                captured_headers.update(headers or {})
                return MagicMock(status_code=200)

            with patch.object(pipeline._http, "post", side_effect=fake_post):
                pipeline.start_offline_flush_worker(interval=0.05, batch_limit=5)
                deadline = time.time() + 1.5
                while time.time() < deadline and not captured_headers:
                    time.sleep(0.03)
                pipeline.stop_offline_flush_worker()

            self.assertIn("X-Gate-Timestamp", captured_headers)
            self.assertTrue(captured_headers.get("X-Gate-Signature", "").startswith("sha256="))
            self.assertIn("X-Gate-Nonce", captured_headers)
            self.assertNotIn("X-Gate-Api-Key", captured_headers)

            from contextlib import closing
            with closing(sqlite3.connect(db_path)) as conn:
                remaining = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(remaining, 0)

    def test_edge_offline_resolver_background_sync(self):
        import tempfile
        import time
        import sqlite3
        from contextlib import closing
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
        from edge_offline_resolver import EdgeOfflineResolver

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = EdgeOfflineResolver(db_path=db_path)

            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute(
                    "INSERT INTO cached_whitelist (epc_code, plate_number, vehicle_type, is_active, last_synced_at) VALUES (?, ?, ?, 1, ?)",
                    ("E2000017221101441890ABCD", "75B54321", "bus_45", datetime.now(timezone.utc).isoformat()),
                )
                conn.commit()

            res = resolver.resolve_offline(
                epc_code="E2000017221101441890ABCD", gate_type="in", rssi=-60.0
            )
            self.assertEqual(res["action"], "OPEN_BARRIER")

            with closing(sqlite3.connect(db_path)) as conn:
                event_uuid = conn.execute(
                    "SELECT event_uuid FROM buffered_events ORDER BY id ASC LIMIT 1"
                ).fetchone()[0]

            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {
                "data": {"synced": [{"event_uuid": event_uuid}], "skipped": [], "errors": []}
            }
            with patch("edge_offline_resolver.requests.post", return_value=ok_resp):
                resolver.start_background_sync(server_base_url="http://127.0.0.1:8000", sync_interval=0.05)
                time.sleep(0.25)
                resolver.stop_background_sync()

            with closing(sqlite3.connect(db_path)) as conn:
                pending = conn.execute("SELECT COUNT(*) FROM buffered_events WHERE synced = 0").fetchone()[0]
            self.assertEqual(pending, 0)

    # ------------------------------------------------------------------
    # P1 / D4 — Whitelist offline: snapshot replace + TTL fail-closed
    # ------------------------------------------------------------------
    def _make_whitelist_resolver(self, tmpdir, name="rfid_offline.db"):
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
        from edge_offline_resolver import EdgeOfflineResolver

        return EdgeOfflineResolver(db_path=os.path.join(tmpdir, name))

    @staticmethod
    def _seed_whitelist_row(db_path, epc, plate, last_synced_at, is_active=1):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(db_path)) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO cached_whitelist (epc_code, plate_number, vehicle_type, is_active, last_synced_at) VALUES (?, ?, ?, ?, ?)",
                (epc, plate, "bus_45", is_active, last_synced_at),
            )
            conn.commit()

    @staticmethod
    def _whitelist_rows(db_path):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(db_path)) as conn:
            return conn.execute(
                "SELECT epc_code, plate_number, vehicle_type, is_active, last_synced_at FROM cached_whitelist ORDER BY epc_code"
            ).fetchall()

    @staticmethod
    def _buffered_event_count(db_path):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(db_path)) as conn:
            return conn.execute("SELECT COUNT(*) FROM buffered_events").fetchone()[0]

    def test_update_whitelist_from_server_replaces_old_snapshot(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            self._seed_whitelist_row(db_path, "OLD0000000000000000000001", "75B00001", datetime.now(timezone.utc).isoformat())

            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {
                "data": {
                    "rfid_tags": [{"epc_code": "NEW0000000000000000000001", "plate_number": "75B99999"}],
                    "vehicles": [{"plate_number": "75B99999", "vehicle_type": "coach_29", "is_active": True}],
                }
            }
            with patch("edge_offline_resolver.requests.get", return_value=ok_resp):
                ok, msg = resolver.update_whitelist_from_server("http://127.0.0.1:8000")

            self.assertTrue(ok, msg)
            rows = self._whitelist_rows(db_path)
            self.assertEqual([row[0] for row in rows], ["NEW0000000000000000000001"])
            self.assertEqual(rows[0][1], "75B99999")
            self.assertEqual(rows[0][2], "coach_29")
            self.assertEqual(rows[0][3], 1)
            self.assertTrue(rows[0][4], "last_synced_at phải được gán mốc đồng bộ mới")

    def test_revoked_tag_does_not_survive_next_snapshot_sync(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            now = datetime.now(timezone.utc).isoformat()
            self._seed_whitelist_row(db_path, "TAGKEEP000000000000000001", "75B11111", now)
            self._seed_whitelist_row(db_path, "TAGREVOKED0000000000000001", "75B22222", now)

            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {
                "data": {
                    "rfid_tags": [{"epc_code": "TAGKEEP000000000000000001", "plate_number": "75B11111"}],
                    "vehicles": [{"plate_number": "75B11111", "vehicle_type": "bus_45", "is_active": True}],
                }
            }
            with patch("edge_offline_resolver.requests.get", return_value=ok_resp):
                ok, msg = resolver.update_whitelist_from_server("http://127.0.0.1:8000")

            self.assertTrue(ok, msg)
            self.assertEqual([row[0] for row in self._whitelist_rows(db_path)], ["TAGKEEP000000000000000001"])

            res = resolver.resolve_offline(
                epc_code="TAGREVOKED0000000000000001", gate_type="in", rssi=-60.0
            )
            self.assertEqual(res["action"], "DENY")
            self.assertEqual(res["decision"], "DENY_UNKNOWN")
            self.assertEqual(self._buffered_event_count(db_path), 0)

    def test_failed_whitelist_refresh_keeps_previous_snapshot(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            self._seed_whitelist_row(db_path, "OLD0000000000000000000001", "75B00001", datetime.now(timezone.utc).isoformat())

            err_resp = MagicMock(status_code=500)
            err_resp.json.return_value = {"message": "server error"}
            with patch("edge_offline_resolver.requests.get", return_value=err_resp):
                ok, _msg = resolver.update_whitelist_from_server("http://127.0.0.1:8000")

            self.assertFalse(ok)
            rows = self._whitelist_rows(db_path)
            self.assertEqual([row[0] for row in rows], ["OLD0000000000000000000001"])
            self.assertEqual(rows[0][1], "75B00001")

    def test_invalid_whitelist_response_keeps_previous_snapshot(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        invalid_payloads = [
            {"data": {}},
            {"data": {"rfid_tags": None, "vehicles": []}},
            {"data": {"rfid_tags": "not-a-list", "vehicles": []}},
            {"data": {"rfid_tags": [{"plate_number": "75B00001"}], "vehicles": []}},
            {"data": {"rfid_tags": [{"epc_code": "   "}], "vehicles": []}},
            # Danh sách rỗng không được phép xoá snapshot tốt đang có.
            {"data": {"rfid_tags": [], "vehicles": []}},
        ]

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            self._seed_whitelist_row(db_path, "OLD0000000000000000000001", "75B00001", datetime.now(timezone.utc).isoformat())

            for payload in invalid_payloads:
                with self.subTest(payload=payload):
                    bad_resp = MagicMock(status_code=200)
                    bad_resp.json.return_value = payload
                    with patch("edge_offline_resolver.requests.get", return_value=bad_resp):
                        ok, msg = resolver.update_whitelist_from_server("http://127.0.0.1:8000")

                    self.assertFalse(ok)
                    self.assertEqual(msg, "Phản hồi API không hợp lệ.")
                    self.assertEqual([row[0] for row in self._whitelist_rows(db_path)], ["OLD0000000000000000000001"])

    def test_whitelist_replace_is_atomic_on_write_failure(self):
        import sqlite3
        from contextlib import closing
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            self._seed_whitelist_row(db_path, "OLD0000000000000000000001", "75B00001", datetime.now(timezone.utc).isoformat())
            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute(
                    "CREATE TRIGGER reject_bad_tag BEFORE INSERT ON cached_whitelist "
                    "WHEN NEW.epc_code = 'BAD0000000000000000000001' "
                    "BEGIN SELECT RAISE(ABORT, 'boom'); END"
                )
                conn.commit()

            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {
                "data": {
                    "rfid_tags": [
                        {"epc_code": "GOOD00000000000000000001", "plate_number": "75B33333"},
                        {"epc_code": "BAD0000000000000000000001", "plate_number": "75B44444"},
                    ],
                    "vehicles": [],
                }
            }
            with patch("edge_offline_resolver.requests.get", return_value=ok_resp):
                ok, msg = resolver.update_whitelist_from_server("http://127.0.0.1:8000")

            self.assertFalse(ok)
            self.assertIn("boom", msg)
            # Transaction rollback: snapshot cũ còn nguyên, nửa snapshot mới không được ghi.
            self.assertEqual([row[0] for row in self._whitelist_rows(db_path)], ["OLD0000000000000000000001"])

    def test_offline_whitelist_denies_when_snapshot_is_stale(self):
        from datetime import datetime, timedelta, timezone

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = self._make_whitelist_resolver(tmpdir)
            stale_ts = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
            self._seed_whitelist_row(db_path, "E2000017221101441890ABCD", "75B54321", stale_ts)

            res = resolver.resolve_offline(
                epc_code="E2000017221101441890ABCD", gate_type="in", rssi=-60.0
            )

            self.assertEqual(res["action"], "DENY")
            self.assertEqual(res["decision"], "DENY_STALE_WHITELIST")
            self.assertEqual(res["plate_number"], "75B54321")
            self.assertTrue(res["is_offline"])
            self.assertEqual(self._buffered_event_count(db_path), 0)

    def test_offline_whitelist_denies_when_last_synced_at_missing_or_invalid(self):
        from datetime import datetime, timezone

        for idx, bad_ts in enumerate([None, "", "   ", "not-a-timestamp", "2026-13-40T99:99:99Z"]):
            with self.subTest(last_synced_at=bad_ts):
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
                    db_path = os.path.join(tmpdir, "rfid_offline.db")
                    resolver = self._make_whitelist_resolver(tmpdir)
                    self._seed_whitelist_row(
                        db_path,
                        f"E2000017221101441890AB{idx:02d}",
                        "75B54321",
                        bad_ts,
                    )

                    res = resolver.resolve_offline(
                        epc_code=f"E2000017221101441890AB{idx:02d}", gate_type="in", rssi=-60.0
                    )

                    self.assertEqual(res["action"], "DENY")
                    self.assertEqual(res["decision"], "DENY_STALE_WHITELIST")
                    self.assertEqual(self._buffered_event_count(db_path), 0)

    def test_offline_whitelist_ttl_defaults_to_86400_and_honors_env(self):
        from datetime import datetime, timedelta, timezone

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("OFFLINE_WHITELIST_MAX_AGE_SEC", None)
                default_resolver = self._make_whitelist_resolver(tmpdir, "rfid_default.db")
            self.assertEqual(default_resolver.whitelist_max_age_sec, 86400)

            with patch.dict(os.environ, {"OFFLINE_WHITELIST_MAX_AGE_SEC": "60"}):
                resolver = self._make_whitelist_resolver(tmpdir)
            self.assertEqual(resolver.whitelist_max_age_sec, 60)

            self._seed_whitelist_row(
                db_path,
                "E2000017221101441890ENV1",
                "75B60001",
                (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(),
            )
            res = resolver.resolve_offline(
                epc_code="E2000017221101441890ENV1", gate_type="in", rssi=-60.0
            )
            self.assertEqual(res["decision"], "DENY_STALE_WHITELIST")
            self.assertEqual(self._buffered_event_count(db_path), 0)

            self._seed_whitelist_row(db_path, "E2000017221101441890ENV1", "75B60001", datetime.now(timezone.utc).isoformat())
            fresh = resolver.resolve_offline(
                epc_code="E2000017221101441890ENV1", gate_type="in", rssi=-60.0
            )
            self.assertEqual(fresh["action"], "OPEN_BARRIER")
            self.assertEqual(self._buffered_event_count(db_path), 1)

    def test_rtsp_stream_reader_drop_tolerance_and_http_relay(self):
        from unittest.mock import MagicMock, patch
        from ai_service.stream_reader import RTSPStreamReader

        reader = RTSPStreamReader(
            rtsp_url="rtsp://127.0.0.1:8554/cam1",
            camera_name="CAM_TEST",
            reconnect_delay=0.01,
            max_reconnect_attempts=2,
            max_consecutive_drops=3,
        )
        reader._running = True
        fake_cap = MagicMock()
        fake_cap.isOpened.return_value = True
        dummy_frame = np.zeros((10, 10, 3), dtype=np.uint8)
        # 2 drops (<3) should not trigger reconnect; 3rd drop triggers reconnect
        fake_cap.read.side_effect = [
            (False, None),
            (False, None),
            (False, None),
            (True, dummy_frame),
        ]
        reader.cap = fake_cap

        with patch.object(reader, "_handle_reconnect") as mock_reconnect:
            # Simulate 2 dropped frames -> no reconnect
            for _ in range(2):
                ret, frame = reader.cap.read()
                if not ret or frame is None:
                    reader._consecutive_drops += 1
                    if reader._consecutive_drops >= reader.max_consecutive_drops:
                        reader._consecutive_drops = 0
                        reader._handle_reconnect()
            mock_reconnect.assert_not_called()

            # 3rd dropped frame -> reconnect triggered
            ret, frame = reader.cap.read()
            if not ret or frame is None:
                reader._consecutive_drops += 1
                if reader._consecutive_drops >= reader.max_consecutive_drops:
                    reader._consecutive_drops = 0
                    reader._handle_reconnect()
            mock_reconnect.assert_called_once()

        # Verify http_relay_server RelayController auth & ACK
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
        from http_relay_server import RelayController

        controller = RelayController(
            token="relay-secret-123",
            in_port="COM13",
            executor=lambda p, a, b: (True, f"OK:{p}:{a}"),
        )
        self.assertFalse(controller.verify_token("Bearer wrong"))
        self.assertTrue(controller.verify_token("Bearer relay-secret-123"))
        code, body = controller.handle_command({"gate_type": "in", "action": "open"})
        self.assertEqual(code, 200)
        self.assertTrue(body["ack"])
        self.assertEqual(body["port"], "OK:COM13:open")

    def test_low_light_clahe_boost_and_weather_dataset_prep(self):
        import tempfile
        import cv2
        from ai_service.ocr_engine import PlateOcrEngine
        from ai_service.prepare_weather_dataset import extract_sharp_frames

        engine = PlateOcrEngine(device="cpu")
        dark_img = np.full((64, 160, 3), 20, dtype=np.uint8)
        dark_img[20:44, 30:130] = (30, 30, 30)
        boosted = engine.enhance_contrast_clahe(dark_img)
        self.assertEqual(boosted.shape, dark_img.shape)
        self.assertGreater(float(np.mean(boosted)), float(np.mean(dark_img)))

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            video_path = os.path.join(tmpdir, "rain_sample.mp4")
            out_dir = os.path.join(tmpdir, "đường_dẫn_tiếng_việt_dataset")
            writer = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (160, 120))
            for i in range(6):
                frame = np.zeros((120, 160, 3), dtype=np.uint8)
                cv2.putText(frame, f"75B-{100+i}", (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                writer.write(frame)
            writer.release()

            train_cnt, val_cnt = extract_sharp_frames(
                video_path=video_path,
                output_dir=out_dir,
                condition_tag="rain",
                stride=2,
                min_sharpness=5.0,
            )
            self.assertEqual(train_cnt + val_cnt, 3)
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "data.yaml")))

    def test_sharpness_weighted_voting_two_line_split_and_parser_fixes(self):
        import cv2
        from ai_service.tracker import TrackedVehicle
        from ai_service.ocr_engine import PlateOcrEngine
        from ai_service.plate_parser import PlateParser

        # 1. Sharpness-weighted voting tie-break
        tv = TrackedVehicle(track_id=1, bbox=[0, 0, 200, 200], class_name="bus", confidence=0.9)
        tv.record_plate_vote("75B01234", 0.85, "yellow", sharpness=180.0)
        tv.record_plate_vote("75B01234", 0.85, "yellow", sharpness=160.0)
        tv.record_plate_vote("75B01239", 0.86, "yellow", sharpness=5.0)
        tv.record_plate_vote("75B01239", 0.86, "yellow", sharpness=5.0)
        consensus = tv.get_consensus_plate(min_votes=2)
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus["plate_number"], "75B01234")

        # 2. Upscale small crop & 2-line plate split
        engine = PlateOcrEngine(device="cpu")
        tiny = np.zeros((20, 80, 3), dtype=np.uint8)
        up = engine.upscale_if_small(tiny, min_height=36)
        self.assertGreaterEqual(up.shape[0], 36)

        two_line = np.full((80, 110, 3), 240, dtype=np.uint8)
        cv2.putText(two_line, "75B", (20, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (10, 10, 10), 2)
        cv2.putText(two_line, "01234", (10, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (10, 10, 10), 2)
        split = engine.split_two_line_plate(two_line)
        self.assertIsNotNone(split)
        top_img, bot_img = split
        self.assertGreaterEqual(top_img.shape[0], 10)
        self.assertGreaterEqual(bot_img.shape[0], 10)

        # 3. Vietnamese positional optical correction
        parser = PlateParser()
        self.assertEqual(parser.correct_optical_errors("75901234"), "75P01234")
        self.assertEqual(parser.correct_optical_errors("75O01234"), "75D01234")

    def test_pipeline_trigger_zone_char_consensus_fallback_when_blurred_or_dropped(self):
        import tempfile
        from unittest.mock import patch
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_FALLBACK_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.70, 0.15], [0.80, 0.95], [0.10, 0.95]],
            trigger_zone=[[0.10, 0.35], [0.70, 0.35], [0.80, 0.95], [0.10, 0.95]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            require_forward_motion=False,
            reject_retreating=False,
        )

        def make_det(vy1, vy2, with_plate=True):
            v = {"bbox": [200, vy1, 500, vy2], "class_name": "car", "confidence": 0.91, "crop": np.zeros((vy2 - vy1, 300, 3), dtype=np.uint8)}
            if not with_plate:
                return {"vehicles": [v], "plates": [], "matches": []}
            # Sharp textured crop so sharpness gate (>18.0) isn't tripped unexpectedly
            crop = np.zeros((40, 80, 3), dtype=np.uint8)
            crop[::2, ::2] = 255
            p = {"bbox": [300, vy2 - 60, 380, vy2 - 20], "confidence": 0.90, "crop": crop}
            return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

        pre_reads = [
            {"plate_number": "75C80289", "plate_color": "white", "is_valid": True, "confidence": 0.77},
            {"plate_number": "25C10289", "plate_color": "white", "is_valid": True, "confidence": 0.85},
            {"plate_number": "26C10299", "plate_color": "white", "is_valid": True, "confidence": 0.71},
            {"plate_number": "75C90289", "plate_color": "white", "is_valid": True, "confidence": 0.90},
        ]
        ocr_fail = {"plate_number": "UNKNOWN", "plate_color": "white", "is_valid": False, "confidence": 0.0}
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            # Case A: live OCR returns UNKNOWN in trigger zone due to motion blur -> fallback char consensus emits
            p_blur = AlprPipeline(
                camera_code="CAM_FALLBACK_TEST",
                gate_type="out",
                snapshots_dir=os.path.join(tmpdir, "a"),
                min_votes=2,
                min_ocr_conf=0.50,
                send_api=False,
                zone_config=zone,
            )
            p_blur.detector.is_mock = False
            dets_a = [make_det(150, 260), make_det(160, 275), make_det(170, 290), make_det(180, 305), make_det(200, 390, True)]
            with patch.object(p_blur.detector, "detect", side_effect=dets_a), \
                 patch.object(p_blur.ocr_engine, "recognize", side_effect=pre_reads + [ocr_fail]):
                for i in range(4):
                    self.assertEqual(p_blur.process_frame(frame, frame_ts=float(i)), [])
                self.assertIsNone(p_blur.tracker.tracks[0].pre_read_plate)
                ev_a = p_blur.process_frame(frame, frame_ts=5.0)
                self.assertEqual(len(ev_a), 1)
                self.assertEqual(ev_a[0]["detected_plate"], "75C10289")

            # Case B: plate detection drops in trigger zone -> fallback char consensus on unmatched vehicle emits
            p_drop = AlprPipeline(
                camera_code="CAM_FALLBACK_TEST",
                gate_type="out",
                snapshots_dir=os.path.join(tmpdir, "b"),
                min_votes=2,
                min_ocr_conf=0.50,
                send_api=False,
                zone_config=zone,
            )
            p_drop.detector.is_mock = False
            dets_b = [make_det(150, 260), make_det(160, 275), make_det(170, 290), make_det(180, 305), make_det(200, 390, False)]
            with patch.object(p_drop.detector, "detect", side_effect=dets_b), \
                 patch.object(p_drop.ocr_engine, "recognize", side_effect=pre_reads):
                for i in range(4):
                    self.assertEqual(p_drop.process_frame(frame, frame_ts=float(i)), [])
                ev_b = p_drop.process_frame(frame, frame_ts=5.0)
                self.assertEqual(len(ev_b), 1)
                self.assertEqual(ev_b[0]["detected_plate"], "75C10289")

    def test_scale_invariant_sharpness_dual_dedup_and_unverified_fallback(self):
        import tempfile
        from unittest.mock import patch
        from alpr_pipeline import AlprPipeline
        from roi_zone import GateZoneConfig
        from tracker import TrackedVehicle

        # 1. Scale-invariant sharpness
        self.assertEqual(TrackedVehicle.calculate_sharpness(None), 0.0)
        base_crop = np.zeros((64, 160, 3), dtype=np.uint8)
        base_crop[16:48, 30:130] = 255
        scaled_crop = np.repeat(np.repeat(base_crop, 2, axis=0), 2, axis=1)
        s1 = TrackedVehicle.calculate_sharpness(base_crop)
        s2 = TrackedVehicle.calculate_sharpness(scaled_crop)
        self.assertGreater(s1, 0.0)
        self.assertAlmostEqual(s1, s2, delta=max(5.0, s1 * 0.15))

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            zone = GateZoneConfig(
                camera_code="CAM_DEDUP_UNV",
                enabled=True,
                detection_roi=[[0.10, 0.15], [0.90, 0.15], [0.90, 0.95], [0.10, 0.95]],
                trigger_zone=[[0.10, 0.35], [0.90, 0.35], [0.90, 0.95], [0.10, 0.95]],
                min_plate_width_ratio=0.03,
                min_plate_height_ratio=0.02,
                require_forward_motion=False,
                reject_retreating=False,
            )
            p = AlprPipeline(
                camera_code="CAM_DEDUP_UNV",
                gate_type="in",
                snapshots_dir=tmpdir,
                dedup_seconds=20.0,
                min_votes=2,
                min_ocr_conf=0.50,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=3,
            )
            p.detector.is_mock = False

            # 2. Dual dedup: track_id + optical confusion pairs (consecutive plate ...46 is NOT blocked)
            self.assertFalse(p.is_recently_sent("75B12345", now_ts=10.0, track_id=1))
            self.assertTrue(p.is_recently_sent("43A99999", now_ts=12.0, track_id=1))
            self.assertTrue(p.is_recently_sent("75812345", now_ts=13.0, track_id=2))   # B<->8 confusion pair
            self.assertFalse(p.is_recently_sent("75B12346", now_ts=13.5, track_id=3))  # Consecutive fleet plate NOT swallowed
            self.assertFalse(p.is_recently_sent("43A99999", now_ts=14.0, track_id=4))

            # 3. UNVERIFIED fallback after 3 hits in trigger zone, then UPGRADE when clear OCR arrives
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            v = {"bbox": [180, 220, 420, 400], "class_name": "bus_45", "confidence": 0.92, "crop": np.zeros((180, 240, 3), dtype=np.uint8)}
            pl_crop = np.zeros((40, 90, 3), dtype=np.uint8)
            pl_crop[::2, ::2] = 255
            pl = {"bbox": [260, 330, 350, 370], "confidence": 0.88, "crop": pl_crop}
            det = {"vehicles": [v], "plates": [pl], "matches": [{"vehicle": v, "plate": pl}]}
            bad_ocr = {"plate_number": "UNKNOWN", "plate_color": "yellow", "is_valid": False, "confidence": 0.15}
            good_ocr = {"plate_number": "75B05566", "plate_color": "yellow", "is_valid": True, "confidence": 0.94}
            with patch.object(p.detector, "detect", return_value=det), \
                 patch.object(p.ocr_engine, "recognize", side_effect=[bad_ocr, bad_ocr, bad_ocr, good_ocr, good_ocr]):
                self.assertEqual(p.process_frame(frame, frame_ts=50.0), [])
                self.assertEqual(p.process_frame(frame, frame_ts=51.0), [])
                ev_unv = p.process_frame(frame, frame_ts=52.0)
                self.assertEqual(len(ev_unv), 1)
                self.assertEqual(ev_unv[0]["detected_plate"], "UNVERIFIED")
                self.assertEqual(ev_unv[0]["confidence"], 0.0)
                # Next clearer frames upgrade UNVERIFIED -> real plate
                self.assertEqual(p.process_frame(frame, frame_ts=53.0), [])
                ev_up = p.process_frame(frame, frame_ts=54.0)
                self.assertEqual(len(ev_up), 1)
                self.assertEqual(ev_up[0]["detected_plate"], "75B05566")

    def test_optical_confusion_rejects_letter_to_letter_series_swap(self):
        from alpr_pipeline import AlprPipeline

        self.assertTrue(AlprPipeline._is_optical_confusion_match("75B12345", "75812345"))
        self.assertTrue(AlprPipeline._is_optical_confusion_match("75A01234", "75AO1234"))
        self.assertFalse(AlprPipeline._is_optical_confusion_match("75C12345", "75D12345"))
        self.assertFalse(AlprPipeline._is_optical_confusion_match("75S12345", "75F12345"))
        self.assertFalse(AlprPipeline._is_optical_confusion_match("75B12345", "75B12346"))

    def test_nssm_alpr_service_args_parse_and_specify_stream_url(self):
        import re
        import shlex
        from pathlib import Path
        from alpr_pipeline import AlprPipeline, build_arg_parser

        nssm_script = Path(__file__).resolve().parent.parent / "scripts" / "install_edge_services_nssm.ps1"
        content = nssm_script.read_text(encoding="utf-8")
        arg_strings = re.findall(r'Args\s*=\s*"(alpr_pipeline\.py[^"]+)"', content)

        self.assertGreaterEqual(len(arg_strings), 2)
        parser = build_arg_parser()

        for arg_str in arg_strings:
            tokens = shlex.split(arg_str)
            self.assertEqual(tokens[0], "alpr_pipeline.py")
            parsed = parser.parse_args(tokens[1:])
            self.assertFalse(parsed.no_api)
            self.assertTrue(bool(parsed.stream_url))
            self.assertTrue(parsed.stream_url.startswith("http://127.0.0.1:8554/snapshot/"))
            norm_snap_dir = parsed.snapshots_dir.replace("\\", "/")
            self.assertTrue(norm_snap_dir.endswith("kiosk_rental/public/snapshots"))
            self.assertEqual(
                AlprPipeline.normalize_snapshot_path(f"{norm_snap_dir}/sample.jpg"),
                "snapshots/sample.jpg",
            )

        self.assertIn('Name = "BXH_RfidBridgeIn"', content)
        self.assertIn('Name = "BXH_RfidBridgeOut"', content)
        self.assertIn('RFID_GATE_TYPE=in', content)
        self.assertIn('RFID_GATE_TYPE=out', content)
        # S130L bản TCP/IP: service phải chạy qua TCP, không phải COM.
        self.assertIn('RFID_TRANSPORT=tcp', content)
        self.assertIn('RFID_TCP_PORT=$RfidTcpPort', content)
        # Cấu hình tần số/công suất hợp quy VN phải được truyền vào service.
        self.assertIn('RFID_S130L_CONFIGURE_RF=$RfidConfigureRf', content)
        self.assertIn('RFID_S130L_RF_REGION=$RfidRfRegion', content)
        self.assertIn('RFID_S130L_POWER_DBM=$RfidPowerDbm', content)
        self.assertIn('RFID_S130L_ANTENNA_GAIN_DBI=$RfidAntennaGainDbi', content)
        # Mặc định khớp Hopeland S130L firmware 2.7.0.1 đã nghiệm thu thực địa.
        self.assertIn('[int]$RfidActiveMode = 0', content)
        self.assertIn('[int]$RfidConfigureRf = 1', content)
        self.assertIn('[int]$RfidRfRegion = 3', content)
        self.assertIn('[int]$RfidWorkFreqChannel = 36', content)
        self.assertIn('[int]$RfidPowerDbm = 20', content)
        self.assertIn('[string]$RelayComPort = "COM13"', content)

    def test_rfid_hardware_bridge_loads_config_from_env(self):
        from pathlib import Path

        scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        from rfid_hardware_bridge import load_bridge_config

        defaults = load_bridge_config({})
        self.assertEqual(defaults["gate_type"], "in")
        # Phải khớp bảng gate_readers (VehicleAndRfidSeeder) & GateMonitorService::buildHardwareSnapshot.
        self.assertEqual(defaults["reader_code"], "RFID_IN_01")
        self.assertEqual(defaults["rfid_driver"], "s130l")
        # S130L bản TCP/IP (RJ45) -> mặc định tcp, cổng Hopeland 9090.
        self.assertEqual(defaults["rfid_transport"], "tcp")
        self.assertEqual(defaults["rfid_tcp_port"], 9090)
        self.assertEqual(defaults["rfid_com_port"], "COM3")
        self.assertEqual(defaults["rfid_baudrate"], 57600)
        self.assertEqual(defaults["relay_com_port"], "COM13")
        self.assertEqual(defaults["relay_baudrate"], 9600)

        custom = load_bridge_config({
            "RFID_GATE_TYPE": "out",
            "RFID_COM_PORT": "COM7",
            "RFID_BAUDRATE": "115200",
            "RELAY_OUT_PORT": "COM15",
            "RELAY_BAUDRATE": "19200",
        })
        self.assertEqual(custom["gate_type"], "out")
        self.assertEqual(custom["reader_code"], "RFID_OUT_01")
        self.assertEqual(custom["rfid_com_port"], "COM7")
        self.assertEqual(custom["rfid_baudrate"], 115200)
        self.assertEqual(custom["relay_com_port"], "COM15")
        self.assertEqual(custom["relay_baudrate"], 19200)

    def test_http_relay_no_cross_lane_fallback_and_flushes_serial(self):
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch

        scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        import http_relay_server

        fake_ports = [
            SimpleNamespace(device="COM13", description="USB-SERIAL CH340 (COM13)", hwid="USB\\VID_1A86&PID_7523"),
            SimpleNamespace(device="COM14", description="USB-SERIAL CH340 (COM14)", hwid="USB\\VID_1A86&PID_7523"),
        ]

        opened_ports = []

        def fail_com14(port, baudrate, timeout=1):
            opened_ports.append(port)
            raise OSError("Access denied on COM14")

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(http_relay_server.serial.tools.list_ports, "comports", return_value=fake_ports), \
             patch.object(http_relay_server.serial, "Serial", side_effect=fail_com14):
            ctrl_strict = http_relay_server.RelayController(token="sec", in_port="COM13", out_port="COM14")
            code, body = ctrl_strict.handle_command({"gate_type": "out", "action": "open"})
            self.assertEqual(code, 503)
            self.assertFalse(body["ack"])
            self.assertEqual(opened_ports, ["COM14"])

            opened_ports.clear()
            ctrl_auto = http_relay_server.RelayController(
                token="sec", in_port="COM13", out_port="COM14", allow_autodetect=True
            )
            code2, body2 = ctrl_auto.handle_command({"gate_type": "out", "action": "open"})
            self.assertEqual(code2, 503)
            self.assertFalse(body2["ack"])
            self.assertEqual(opened_ports, ["COM14"])

        # Verify write+flush order on COM14 success
        call_log = []
        mock_ser = MagicMock()
        mock_ser.__enter__.return_value = mock_ser
        mock_ser.write.side_effect = lambda data: call_log.append(("write", data))
        mock_ser.flush.side_effect = lambda: call_log.append(("flush", None))

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(http_relay_server.serial, "Serial", return_value=mock_ser), \
             patch.object(http_relay_server.time, "sleep"):
            ok, detail = http_relay_server.execute_serial_relay("COM14", "open", pulse_sec=0.01, settle_sec=0.01)

        self.assertTrue(ok)
        self.assertEqual(detail, "COM14")
        self.assertEqual(
            call_log,
            [
                ("write", http_relay_server.RELAY_CMD_ON),
                ("flush", None),
                ("write", http_relay_server.RELAY_CMD_OFF),
                ("flush", None),
            ],
        )

    def test_http_relay_fail_closed_token_and_per_port_serial_lock(self):
        import threading
        from pathlib import Path
        from unittest.mock import patch

        scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        import http_relay_server

        ctrl_default = http_relay_server.RelayController(token="")
        self.assertFalse(ctrl_default.verify_token(""))
        self.assertFalse(ctrl_default.verify_token("Bearer anything"))

        ctrl_dev = http_relay_server.RelayController(token="", allow_unauthenticated=True)
        self.assertTrue(ctrl_dev.verify_token(""))

        active = 0
        max_concurrent = 0
        total_calls = 0
        probe_lock = threading.Lock()

        class TrackingSerial:
            def __enter__(self):
                nonlocal active, max_concurrent, total_calls
                with probe_lock:
                    active += 1
                    total_calls += 1
                    max_concurrent = max(max_concurrent, active)
                return self

            def __exit__(self, exc_type, exc, tb):
                nonlocal active
                with probe_lock:
                    active -= 1

            def write(self, data):
                pass

            def flush(self):
                pass

        errors = []

        def worker():
            try:
                ok, _ = http_relay_server.execute_serial_relay("COM14", "open", pulse_sec=0.04, settle_sec=0.0)
                if not ok:
                    errors.append("failed")
            except Exception as exc:
                errors.append(str(exc))

        with patch.dict(os.environ, {"RELAY_DRY_RUN": "0"}), \
             patch.object(http_relay_server.serial, "Serial", side_effect=lambda *a, **kw: TrackingSerial()):
            t1 = threading.Thread(target=worker)
            t2 = threading.Thread(target=worker)
            t1.start()
            t2.start()
            t1.join(timeout=2.0)
            t2.join(timeout=2.0)

        self.assertEqual(errors, [])
        self.assertEqual(total_calls, 2)
        self.assertEqual(max_concurrent, 1)

    def test_rfid_bridge_single_hardware_owner_and_offline_exit_hold(self):
        from pathlib import Path
        from unittest.mock import MagicMock
        import requests

        scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        import rfid_hardware_bridge

        resolver = MagicMock()
        resolver._auth_headers.return_value = {"Content-Type": "application/json"}
        resolver.resolve_offline.return_value = {"action": "OPEN_BARRIER", "message": "OK offline"}

        relay_calls = []

        def fake_relay(gate_type, reason):
            relay_calls.append((gate_type, reason))
            return True, "COM_MOCK"

        cfg_out = rfid_hardware_bridge.load_bridge_config({"RFID_GATE_TYPE": "out"})

        # 1. Online 201 with valid plate -> Laravel controls barrier; bridge must NOT open locally
        resp_201 = MagicMock(status_code=201, content=b'{"action":"recorded"}')
        resp_201.json.return_value = {
            "action": "recorded",
            "message": "OK",
            "data": {"plate_number": "75B-007.57"},
        }
        r1 = rfid_hardware_bridge.handle_rfid_scan(
            "E28011700000020123456789",
            config=cfg_out,
            offline_resolver=resolver,
            http_post=lambda *a, **kw: resp_201,
            relay_trigger=fake_relay,
        )
        self.assertEqual(r1["mode"], "online")
        self.assertFalse(r1["barrier_triggered_locally"])
        self.assertEqual(relay_calls, [])

        # 2. Online 401 auth error -> online_error, never opens barrier, never treated as unknown tag
        resp_401 = MagicMock(status_code=401, content=b'{"message":"Unauthorized"}')
        resp_401.json.return_value = {"message": "Unauthorized"}
        r2 = rfid_hardware_bridge.handle_rfid_scan(
            "E28011700000020123456789",
            config=cfg_out,
            offline_resolver=resolver,
            http_post=lambda *a, **kw: resp_401,
            relay_trigger=fake_relay,
        )
        self.assertEqual(r2["mode"], "online_error")
        self.assertFalse(r2["barrier_triggered_locally"])
        self.assertEqual(relay_calls, [])

        # 3. Offline on EXIT with default offline_allow_exit=False -> hold closed, do not resolve_offline
        def raise_conn(*a, **kw):
            raise requests.exceptions.ConnectionError("LAN down")

        r3 = rfid_hardware_bridge.handle_rfid_scan(
            "E28011700000020123456789",
            config=cfg_out,
            offline_resolver=resolver,
            http_post=raise_conn,
            relay_trigger=fake_relay,
        )
        self.assertEqual(r3["mode"], "offline_exit_hold")
        self.assertFalse(r3["barrier_triggered_locally"])
        self.assertEqual(relay_calls, [])
        resolver.resolve_offline.assert_not_called()

        # 4. Offline on IN with whitelisted EPC -> opens via relay_trigger
        cfg_in = rfid_hardware_bridge.load_bridge_config({"RFID_GATE_TYPE": "in"})
        r4 = rfid_hardware_bridge.handle_rfid_scan(
            "E28011700000020123456789",
            config=cfg_in,
            offline_resolver=resolver,
            http_post=raise_conn,
            relay_trigger=fake_relay,
        )
        self.assertEqual(r4["mode"], "offline_open")
        self.assertTrue(r4["barrier_triggered_locally"])
        self.assertEqual(len(relay_calls), 1)
        self.assertEqual(relay_calls[0][0], "in")

        # 5. Offline on EXIT with explicit RFID_OFFLINE_ALLOW_EXIT=1 -> opens via relay_trigger
        cfg_out_allow = rfid_hardware_bridge.load_bridge_config({"RFID_GATE_TYPE": "out", "RFID_OFFLINE_ALLOW_EXIT": "1"})
        r5 = rfid_hardware_bridge.handle_rfid_scan(
            "E28011700000020123456789",
            config=cfg_out_allow,
            offline_resolver=resolver,
            http_post=raise_conn,
            relay_trigger=fake_relay,
        )
        self.assertEqual(r5["mode"], "offline_open")
        self.assertTrue(r5["barrier_triggered_locally"])
        self.assertEqual(len(relay_calls), 2)
        self.assertEqual(relay_calls[1][0], "out")

    def test_alpr_pipeline_loads_api_key_from_dotenv_and_isolates_offline_db_per_camera(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from alpr_pipeline import AlprPipeline, default_snapshots_dir, load_dotenv_value

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(
                "# Comment line\nAPP_ENV=production\nGATE_DEVICE_API_KEY=\"test_dotenv_key_999\"\n",
                encoding="utf-8",
            )
            self.assertEqual(load_dotenv_value("GATE_DEVICE_API_KEY", env_path=env_file), "test_dotenv_key_999")
            self.assertEqual(load_dotenv_value("MISSING_KEY", env_path=env_file), "")

            with patch.dict(os.environ, {"GATE_DEVICE_API_KEY": ""}, clear=False), \
                 patch("alpr_pipeline.load_dotenv_value", return_value="test_dotenv_key_999"):
                p_in = AlprPipeline(camera_code="CAM_IN_01", gate_type="in", snapshots_dir=tmpdir, send_api=False, enable_roi=False)
                p_out = AlprPipeline(camera_code="CAM_OUT_01", gate_type="out", snapshots_dir=tmpdir, send_api=False, enable_roi=False)

            self.assertEqual(p_in.api_key, "test_dotenv_key_999")
            self.assertEqual(os.path.basename(p_in.offline_queue_db), "edge_offline_alpr_cam_in_01.db")
            self.assertEqual(os.path.basename(p_out.offline_queue_db), "edge_offline_alpr_cam_out_01.db")
            self.assertNotEqual(p_in.offline_queue_db, p_out.offline_queue_db)

        default_dir = default_snapshots_dir().replace("\\", "/")
        self.assertTrue(default_dir.endswith("kiosk_rental/public/snapshots"))



class TestFailFastModelLoading(unittest.TestCase):
    """Fail-fast khi thiếu weights/lỗi load; chỉ mock khi ALPR_ALLOW_MOCK=1 + log WARNING."""

    def test_detector_raises_when_vehicle_weights_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = os.path.join(tmpdir, "khong_ton_tai.pt")
            with patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
                with self.assertRaises(RuntimeError) as ctx:
                    VehicleAndPlateDetector(vehicle_model_path=missing, plate_model_path=missing)
            self.assertIn("vehicle weights", str(ctx.exception))
            self.assertIn("ALPR_ALLOW_MOCK", str(ctx.exception))

    def test_detector_raises_when_plate_weights_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_plate = os.path.join(tmpdir, "missing_plate.pt")
            with patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
                with self.assertRaises(RuntimeError) as ctx:
                    # vehicle weights mặc định có thật; plate_model thiếu -> phải fail-fast.
                    VehicleAndPlateDetector(plate_model_path=missing_plate)
            self.assertIn("plate weights", str(ctx.exception))

    def test_detector_raises_on_model_load_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_model = os.path.join(tmpdir, "bad_model_files.onnx")
            with open(bad_model, "wb") as fh:
                fh.write(b"day-khong-phai-file-onnx-hop-le")
            with patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
                with self.assertRaises(RuntimeError) as ctx:
                    VehicleAndPlateDetector(vehicle_model_path=bad_model, plate_model_path=bad_model)
            self.assertIn("lỗi nạp model", str(ctx.exception))

    def test_detector_mock_fallback_requires_env_and_logs_warning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = os.path.join(tmpdir, "missing_both.pt")
            with patch.dict(os.environ, {"ALPR_ALLOW_MOCK": "1"}, clear=False):
                with self.assertLogs("alpr", level="WARNING") as captured:
                    det = VehicleAndPlateDetector(vehicle_model_path=missing, plate_model_path=missing)
            self.assertTrue(det.is_mock)
            self.assertEqual(det.backend, "heuristic_mock")
            self.assertTrue(any("ALPR_ALLOW_MOCK" in msg for msg in captured.output))
            mock_out = det.detect(np.zeros((240, 320, 3), dtype=np.uint8))
            self.assertEqual(len(mock_out["vehicles"]), 1)


class TestOcrFailFast(unittest.TestCase):
    """OCR fail-fast cho backend auto/lprnet + chỉ mock khi ALPR_ALLOW_MOCK=1."""

    @staticmethod
    def _not_ready_lprnet_module():
        import types

        module = types.ModuleType("ai_service.lprnet")

        class _NotReadyLprNet:
            def __init__(self, *args, **kwargs):
                self.is_ready = False
                self.active_provider = "CPUExecutionProvider"

        module.LPRNetRecognizer = _NotReadyLprNet
        return module

    def test_ocr_lprnet_not_ready_raises(self):
        with patch.dict(sys.modules, {"ai_service.lprnet": self._not_ready_lprnet_module()}), \
             patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
            with self.assertRaises(RuntimeError) as ctx:
                PlateOcrEngine(backend="lprnet")
        self.assertIn("lprnet", str(ctx.exception).lower())
        self.assertIn("is_ready", str(ctx.exception))

    def test_ocr_explicit_backend_import_failure_raises(self):
        with patch.dict(sys.modules, {"fast_plate_ocr": None}), \
             patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
            with self.assertRaises(RuntimeError) as ctx:
                PlateOcrEngine(backend="fast_plate_ocr")
        self.assertIn("fast_plate_ocr", str(ctx.exception))

    def test_ocr_auto_without_any_backend_raises(self):
        with patch.dict(sys.modules, {
            "fast_plate_ocr": None,
            "ai_service.lprnet": self._not_ready_lprnet_module(),
            "paddleocr": None,
            "easyocr": None,
        }), patch.dict(os.environ, {"ALPR_ALLOW_MOCK": ""}, clear=False):
            with self.assertRaises(RuntimeError) as ctx:
                PlateOcrEngine(backend="auto")
        self.assertIn("ALPR_ALLOW_MOCK", str(ctx.exception))

    def test_ocr_mock_fallback_requires_env_and_logs_warning(self):
        with patch.dict(sys.modules, {
            "fast_plate_ocr": None,
            "ai_service.lprnet": self._not_ready_lprnet_module(),
            "paddleocr": None,
            "easyocr": None,
        }), patch.dict(os.environ, {"ALPR_ALLOW_MOCK": "1"}, clear=False):
            with self.assertLogs("alpr", level="WARNING") as captured:
                engine = PlateOcrEngine(backend="auto")
        self.assertTrue(engine.is_mock)
        self.assertEqual(engine.backend_name, "heuristic_mock")
        self.assertTrue(any("ALPR_ALLOW_MOCK" in msg for msg in captured.output))
        result = engine.recognize(np.full((40, 100, 3), 255, dtype=np.uint8))
        self.assertEqual(result["plate_number"], "75B01234")


class TestMockIsolationHardening(unittest.TestCase):
    """Detector HOẶC OcrEngine mock => 0 relay, 0 HTTP POST, 0 INSERT SQLite."""

    @staticmethod
    def _dummy_frame():
        return np.full((480, 640, 3), 125, dtype=np.uint8)

    def test_detector_mock_blocks_all_outbound_paths(self):
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_MOCKISO",
                gate_type="in",
                snapshots_dir=tmpdir,
                enable_roi=False,
                send_api=True,
                relay_direct=True,
            )
            pipeline.detector.is_mock = True
            pipeline.ocr_engine.is_mock = True
            payload = {
                "camera_code": "CAM_IN_MOCKISO",
                "gate_type": "in",
                "detected_plate": "75B01234",
                "confidence": 0.99,
            }

            with patch.object(pipeline._http, "post") as mock_post, \
                 patch.object(pipeline, "trigger_relay_direct", wraps=pipeline.trigger_relay_direct) as mock_relay, \
                 patch.object(pipeline, "send_to_laravel", wraps=pipeline.send_to_laravel) as mock_send:
                events = pipeline.process_frame(self._dummy_frame())
                mock_relay.assert_not_called()
                mock_send.assert_not_called()

                # Gọi trực tiếp các hàm gửi vẫn phải bị chặn (không POST/relay).
                self.assertFalse(pipeline.trigger_relay_direct(payload))
                pipeline.send_to_laravel(payload)
                pipeline._enqueue_offline_event(payload)
                self.assertEqual(pipeline.flush_offline_queue(), 0)
                mock_post.assert_not_called()

            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "75B01234")
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                queued = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(queued, 0)

    def test_ocr_mock_only_blocks_all_outbound_paths(self):
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_OCRMOCK",
                gate_type="in",
                snapshots_dir=tmpdir,
                enable_roi=False,
                send_api=True,
                relay_direct=True,
                min_votes=1,
                min_ocr_conf=0.40,
            )
            pipeline.detector.is_mock = False
            pipeline.ocr_engine.is_mock = True
            frame = self._dummy_frame()
            vehicle = {
                "bbox": [80, 60, 500, 400],
                "class_name": "truck",
                "confidence": 0.92,
                "crop": frame[60:400, 80:500],
            }
            plate = {
                "bbox": [240, 300, 360, 350],
                "confidence": 0.90,
                "crop": frame[300:350, 240:360],
            }
            det_output = {
                "vehicles": [vehicle],
                "plates": [plate],
                "matches": [{"vehicle": vehicle, "plate": plate}],
            }
            ocr_result = {
                "plate_number": "75B01234",
                "plate_color": "yellow",
                "is_valid": True,
                "confidence": 0.95,
            }

            with patch.object(pipeline.detector, "detect", return_value=det_output), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_result), \
                 patch.object(pipeline._http, "post") as mock_post, \
                 patch.object(pipeline, "trigger_relay_direct", wraps=pipeline.trigger_relay_direct) as mock_relay, \
                 patch.object(pipeline, "send_to_laravel", wraps=pipeline.send_to_laravel) as mock_send:
                events = pipeline.process_frame(frame)
                mock_post.assert_not_called()
                mock_relay.assert_not_called()
                mock_send.assert_not_called()

            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "75B01234")
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                queued = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(queued, 0)


class TestOfflineQueueSeparatedFromWebRoot(unittest.TestCase):
    """Hàng đợi SQLite phải nằm ngoài web root, độc lập snapshots_dir, ưu tiên ALPR_OFFLINE_DB_DIR."""

    def test_default_offline_queue_dir_uses_ai_service_data(self):
        import alpr_pipeline

        with patch.dict(os.environ, {"ALPR_OFFLINE_DB_DIR": ""}, clear=False), \
             patch.object(alpr_pipeline, "load_dotenv_value", return_value=""):
            queue_dir = alpr_pipeline.default_offline_queue_dir()
        self.assertTrue(queue_dir.replace("\\", "/").endswith("ai_service/data/offline_queue"))

    def test_pipeline_uses_env_dir_creates_it_and_ignores_snapshots_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            snapshots = os.path.join(tmpdir, "webroot_snapshots")
            queue_dir = os.path.join(tmpdir, "offline_queue", "nested")
            with patch.dict(os.environ, {"ALPR_OFFLINE_DB_DIR": queue_dir}, clear=False):
                pipeline = AlprPipeline(
                    camera_code="CAM_IN_01",
                    gate_type="in",
                    snapshots_dir=snapshots,
                    send_api=False,
                    enable_roi=False,
                )
            db_path = os.path.abspath(pipeline.offline_queue_db)
            self.assertTrue(os.path.isdir(queue_dir))
            self.assertTrue(db_path.startswith(os.path.abspath(queue_dir)))
            self.assertFalse(db_path.startswith(os.path.abspath(snapshots)))
            self.assertEqual(os.path.basename(db_path), "edge_offline_alpr_cam_in_01.db")
            self.assertEqual(os.listdir(os.path.abspath(snapshots)), [])


class TestDeploymentHardeningConfig(unittest.TestCase):
    """Nginx chặn SQLite, PHP purge-offline đồng bộ, AGENTS.md mô tả đúng đường dẫn."""

    def test_nginx_blocks_sqlite_files_before_location_root(self):
        from pathlib import Path

        conf = (Path(__file__).resolve().parent.parent / "deploy" / "nginx" / "default.conf").read_text(
            encoding="utf-8"
        )
        start = conf.find("location ~*")
        self.assertGreaterEqual(start, 0, "Phải có location ~* chặn file CSDL")
        block_end = conf.find("}", start)
        block = conf[start:block_end]
        first_line = block.splitlines()[0].lower()
        for ext in ("db", "db-wal", "db-shm", "sqlite", "sqlite3"):
            self.assertIn(ext, first_line)
        self.assertIn("deny all;", block)
        self.assertIn("*", first_line)  # regex case-insensitive ~*
        self.assertLess(start, conf.find("location / {"), "Rule chặn phải đặt TRƯỚC location /")

    def test_reset_script_purges_new_and_legacy_offline_dirs(self):
        from pathlib import Path

        php = (Path(__file__).resolve().parent.parent / "scripts" / "reset_gate_test_data.php").read_text(
            encoding="utf-8"
        )
        self.assertIn("ai_service/data/offline_queue", php)
        self.assertIn("public/snapshots", php)
        self.assertIn("edge_offline_alpr_*.db", php)
        self.assertIn("$purgeOffline", php)

    def test_agents_md_documents_new_offline_queue_path(self):
        from pathlib import Path

        doc = (Path(__file__).resolve().parent / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("ai_service/data/offline_queue", doc)
        self.assertIn("ALPR_OFFLINE_DB_DIR", doc)


class TestPerFrameFailSafe(unittest.TestCase):
    """Lỗi frame đơn lẻ không giết service; >20 lỗi liên tiếp thì fail-loud."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pipeline = AlprPipeline(
            camera_code="CAM_IN_FAILSAFE",
            gate_type="in",
            snapshots_dir=self._tmp.name,
            send_api=False,
            enable_roi=False,
        )
        self.pipeline._process_frame_impl = MagicMock(side_effect=RuntimeError("inference boom"))
        self.frame = np.zeros((120, 160, 3), dtype=np.uint8)

    def test_20_consecutive_errors_return_empty_and_log_camera_code(self):
        with self.assertLogs("alpr.pipeline", level="ERROR") as captured:
            for _ in range(20):
                self.assertEqual(self.pipeline.process_frame(self.frame), [])
        self.assertEqual(self.pipeline._consecutive_frame_errors, 20)
        levels = [record.levelname for record in captured.records]
        self.assertNotIn("CRITICAL", levels)
        self.assertTrue(all("CAM_IN_FAILSAFE" in record.getMessage() for record in captured.records))

    def test_21st_consecutive_error_logs_critical_and_raises(self):
        with self.assertLogs("alpr.pipeline", level="ERROR"):
            for _ in range(20):
                self.assertEqual(self.pipeline.process_frame(self.frame), [])
        with self.assertLogs("alpr.pipeline", level="CRITICAL") as captured:
            with self.assertRaises(RuntimeError) as ctx:
                self.pipeline.process_frame(self.frame)
        self.assertIn("CAM_IN_FAILSAFE", str(ctx.exception))
        self.assertTrue(any(record.levelname == "CRITICAL" for record in captured.records))
        self.assertTrue(any("CAM_IN_FAILSAFE" in record.getMessage() for record in captured.records))

    def test_success_frame_resets_consecutive_error_counter(self):
        with self.assertLogs("alpr.pipeline", level="ERROR"):
            for _ in range(3):
                self.pipeline.process_frame(self.frame)
        self.assertEqual(self.pipeline._consecutive_frame_errors, 3)

        self.pipeline._process_frame_impl.side_effect = None
        self.pipeline._process_frame_impl.return_value = []
        self.assertEqual(self.pipeline.process_frame(self.frame), [])
        self.assertEqual(self.pipeline._consecutive_frame_errors, 0)

        self.pipeline._process_frame_impl.side_effect = RuntimeError("boom again")
        with self.assertLogs("alpr.pipeline", level="ERROR"):
            for _ in range(20):
                self.pipeline.process_frame(self.frame)
        self.assertEqual(self.pipeline._consecutive_frame_errors, 20)

    def test_keyboard_interrupt_is_not_swallowed(self):
        self.pipeline._process_frame_impl.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.pipeline.process_frame(self.frame)
        self.assertEqual(self.pipeline._consecutive_frame_errors, 0)


class TestMainLiveLoopFatalErrorPropagation(unittest.TestCase):
    """Exception từ process_frame phải thoát 2 vòng live HTTP/RTSP sau khi finally cleanup."""

    @staticmethod
    def _jpeg_bytes():
        import cv2

        ok, buf = cv2.imencode(".jpg", np.zeros((48, 64, 3), dtype=np.uint8))
        assert ok
        return buf.tobytes()

    def test_http_live_loop_propagates_fatal_error_after_cleanup(self):
        import alpr_pipeline

        fake_pipeline = MagicMock()
        fake_pipeline.send_api = True
        fake_pipeline.frame_max_age_sec = 5.0
        import time as _time
        fake_pipeline._http.get.return_value = MagicMock(
            status_code=200,
            content=self._jpeg_bytes(),
            headers={"ETag": '"frame-1"', "X-Frame-Timestamp": str(_time.time())},
        )
        fake_pipeline._request_proxies.return_value = None
        fake_pipeline.process_frame.side_effect = RuntimeError("fatal detect error CAM_IN_01")

        with patch.object(alpr_pipeline, "AlprPipeline", return_value=fake_pipeline), \
             patch.object(sys, "argv", [
                 "alpr_pipeline.py",
                 "--stream-url", "http://127.0.0.1:9/snapshot/CAM_IN_01",
                 "--device", "cpu",
             ]):
            with self.assertRaises(RuntimeError) as ctx:
                alpr_pipeline.main()
        self.assertIn("fatal detect error", str(ctx.exception))
        fake_pipeline.stop_offline_flush_worker.assert_called_once()
        fake_pipeline._http.post.assert_not_called()

    def test_rtsp_live_loop_propagates_fatal_error_after_cleanup(self):
        import alpr_pipeline
        import stream_reader as stream_reader_module

        fake_pipeline = MagicMock()
        fake_pipeline.send_api = True
        fake_pipeline.process_frame.side_effect = RuntimeError("fatal rtsp error CAM_IN_02")
        fake_reader = MagicMock()
        fake_reader.read.return_value = (True, np.zeros((48, 64, 3), dtype=np.uint8), 1.0)

        with patch.object(alpr_pipeline, "AlprPipeline", return_value=fake_pipeline), \
             patch.object(stream_reader_module, "RTSPStreamReader", return_value=fake_reader), \
             patch.object(sys, "argv", [
                 "alpr_pipeline.py",
                 "--stream-url", "rtsp://127.0.0.1:554/stream",
                 "--device", "cpu",
             ]):
            with self.assertRaises(RuntimeError) as ctx:
                alpr_pipeline.main()
        self.assertIn("fatal rtsp error", str(ctx.exception))
        fake_reader.stop.assert_called_once()
        fake_pipeline.stop_offline_flush_worker.assert_called_once()



class TestOfflineQueuePolicy(unittest.TestCase):
    """P0-2: 4xx -> dead-letter; 408/429/5xx giữ row; TTL chặn replay; send 2xx chỉ đánh thức worker."""

    @staticmethod
    def _payload(plate: str = "75B01234", age_sec: float = 0.0) -> Dict:
        from datetime import datetime, timedelta

        return {
            "camera_code": "CAM_IN_QUEUE",
            "gate_type": "in",
            "detected_plate": plate,
            "event_time": (datetime.now() - timedelta(seconds=age_sec)).isoformat(),
        }

    def _make_pipeline(self, tmpdir: str, **kwargs) -> AlprPipeline:
        return AlprPipeline(
            camera_code="CAM_IN_QUEUE",
            gate_type="in",
            snapshots_dir=tmpdir,
            send_api=True,
            enable_roi=False,
            offline_queue_db=os.path.join(tmpdir, "edge_offline_alpr_cam_in_queue.db"),
            **kwargs,
        )

    @staticmethod
    def _count(db_path: str, table: str) -> int:
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(db_path)) as conn:
            return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def test_http_4xx_moves_rows_to_dead_letter_and_does_not_block_next_rows(self):
        import sqlite3
        from contextlib import closing
        from unittest.mock import MagicMock

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            for idx in range(3):
                pipeline._enqueue_offline_event(self._payload(f"75B0000{idx + 1}"))
            responses = [
                MagicMock(status_code=401, text="Unauthorized"),
                MagicMock(status_code=200, text=""),
                MagicMock(status_code=422, text="Unprocessable Entity"),
            ]
            with patch.object(pipeline._http, "post", side_effect=responses) as mock_post:
                flushed = pipeline.flush_offline_queue(limit=10)

            self.assertEqual(flushed, 1)  # chỉ row 200 được tính là gửi thành công
            self.assertEqual(mock_post.call_count, 3)  # row 401 KHÔNG chặn row 200/422 phía sau
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events"), 0)
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 2)
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                dead_rows = conn.execute(
                    "SELECT http_status, reason FROM offline_camera_events_dead_letter ORDER BY id ASC"
                ).fetchall()
            self.assertEqual([row[0] for row in dead_rows], [401, 422])
            self.assertTrue(all(row[1] == "http_4xx" for row in dead_rows))

    def test_http_408_429_5xx_keep_rows_in_queue(self):
        from unittest.mock import MagicMock

        for status in (408, 429, 500, 503):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as tmpdir:
                pipeline = self._make_pipeline(tmpdir)
                pipeline._enqueue_offline_event(self._payload("75B00010"))
                with patch.object(pipeline._http, "post", return_value=MagicMock(status_code=status, text="busy")) as mock_post:
                    flushed = pipeline.flush_offline_queue(limit=10)
                self.assertEqual(flushed, 0)
                self.assertEqual(mock_post.call_count, 1)  # dừng batch ngay, giữ row
                self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events"), 1)
                self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 0)

    def test_request_exception_keeps_row_for_retry(self):
        import requests

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            pipeline._enqueue_offline_event(self._payload("75B00011"))
            with patch.object(
                pipeline._http, "post",
                side_effect=requests.exceptions.ConnectionError("LAN down"),
            ):
                flushed = pipeline.flush_offline_queue(limit=10)
            self.assertEqual(flushed, 0)
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events"), 1)
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 0)

    def test_expired_event_goes_to_dead_letter_without_http_post(self):
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir, offline_max_event_age_sec=60)
            pipeline._enqueue_offline_event(self._payload("75BOLD01", age_sec=600))
            with patch.object(pipeline._http, "post") as mock_post:
                flushed = pipeline.flush_offline_queue(limit=10)
            self.assertEqual(flushed, 0)
            mock_post.assert_not_called()  # TUYỆT ĐỐI không replay event quá cũ
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events"), 0)
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 1)
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                reason = conn.execute(
                    "SELECT reason FROM offline_camera_events_dead_letter ORDER BY id ASC"
                ).fetchone()[0]
            self.assertEqual(reason, "expired_ttl")

    def test_expired_ttl_falls_back_to_created_at(self):
        import json as _json
        import sqlite3
        from contextlib import closing
        from datetime import datetime, timedelta

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir, offline_max_event_age_sec=60)
            old_created_at = (datetime.now() - timedelta(seconds=900)).isoformat()
            with pipeline._offline_lock:
                with closing(pipeline._connect_offline_db()) as conn:
                    conn.execute(
                        "INSERT INTO offline_camera_events (payload_json, created_at) VALUES (?, ?)",
                        (_json.dumps({"detected_plate": "75BOLD02", "gate_type": "in"}), old_created_at),
                    )
                    conn.commit()
            with patch.object(pipeline._http, "post") as mock_post:
                flushed = pipeline.flush_offline_queue(limit=10)
            self.assertEqual(flushed, 0)
            mock_post.assert_not_called()
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 1)
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                reason = conn.execute(
                    "SELECT reason FROM offline_camera_events_dead_letter ORDER BY id ASC"
                ).fetchone()[0]
            self.assertEqual(reason, "expired_ttl")

    def test_send_to_laravel_2xx_wakes_worker_without_sync_flush(self):
        from unittest.mock import MagicMock

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            payload = self._payload("75B00020")
            with patch.object(pipeline._http, "post", return_value=MagicMock(status_code=200, text="")), \
                 patch.object(pipeline, "flush_offline_queue") as mock_flush:
                pipeline.send_to_laravel(payload)
            mock_flush.assert_not_called()  # KHÔNG flush đồng bộ trong luồng frame
            self.assertTrue(pipeline._flush_wake_event.is_set())

    def test_send_to_laravel_500_buffers_event_without_wake(self):
        from unittest.mock import MagicMock

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            pipeline._flush_wake_event.clear()
            with patch.object(pipeline._http, "post", return_value=MagicMock(status_code=500, text="err")):
                pipeline.send_to_laravel(self._payload("75B00021"))
            self.assertEqual(self._count(pipeline.offline_queue_db, "offline_camera_events"), 1)
            self.assertFalse(pipeline._flush_wake_event.is_set())

    def test_offline_db_uses_wal_and_busy_timeout(self):
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            with closing(pipeline._connect_offline_db()) as conn:
                journal_mode = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
                busy_timeout = int(conn.execute("PRAGMA busy_timeout;").fetchone()[0])
            self.assertEqual(journal_mode, "wal")
            self.assertEqual(busy_timeout, 5000)

    def test_cli_mock_produces_one_event_and_no_snapshot_files(self):
        import subprocess

        with tempfile.TemporaryDirectory() as tmpdir:
            snapshots = os.path.join(tmpdir, "snapshots")
            os.makedirs(snapshots)
            env = dict(os.environ)
            env["ALPR_OFFLINE_DB_DIR"] = os.path.join(tmpdir, "offline_queue")
            env.pop("ALPR_ALLOW_MOCK", None)
            proc = subprocess.run(
                [sys.executable, "alpr_pipeline.py", "--mock", "--no-api", "--snapshots-dir", snapshots],
                cwd=current_dir,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
            )
            combined = (proc.stdout or "") + (proc.stderr or "")
            self.assertEqual(proc.returncode, 0, msg=combined[-3000:])
            self.assertIn("So su kien sinh ra: 1", combined)
            self.assertIn("MOCK MODE", combined)
            jpg_files = [name for name in os.listdir(snapshots) if name.lower().endswith(".jpg")]
            self.assertEqual(jpg_files, [])


class TestEasyocrFallbackPolicy(unittest.TestCase):
    """F2-BUG-01: EasyOCR fallback mặc định TẮT, chỉ bật qua env và preload trong __init__."""

    @staticmethod
    def _fake_easyocr_module(recorder):
        import types

        module = types.ModuleType("easyocr")

        class _FakeReader:
            def __init__(self, *args, **kwargs):
                recorder.append((args, kwargs))

            def readtext(self, img, **kwargs):
                return []

        module.Reader = _FakeReader
        return module

    def test_disabled_default_does_not_import_or_lazy_load_easyocr(self):
        with patch.dict(sys.modules, {"easyocr": None}), \
             patch.dict(os.environ, {"ALPR_ENABLE_EASYOCR_FALLBACK": "0"}, clear=False):
            engine = PlateOcrEngine(backend="fast_plate_ocr")
            self.assertFalse(engine.enable_easyocr_fallback)
            self.assertIsNone(engine._easyocr_fallback)
            self.assertIsNone(engine._get_easyocr_fallback())
            self.assertEqual(
                engine._run_easyocr_on(np.full((32, 96, 3), 200, dtype=np.uint8)),
                ([], []),
            )

    def test_enabled_preloads_in_init_and_recognize_does_not_lazy_load(self):
        recorder = []
        fake_module = self._fake_easyocr_module(recorder)
        with patch.dict(sys.modules, {"easyocr": fake_module}), \
             patch.dict(os.environ, {"ALPR_ENABLE_EASYOCR_FALLBACK": "1"}, clear=False):
            engine = PlateOcrEngine(backend="fast_plate_ocr")
            self.assertTrue(engine.enable_easyocr_fallback)
            self.assertIsNotNone(engine._easyocr_fallback)
            self.assertEqual(len(recorder), 1)  # preload đúng 1 lần trong __init__
            dummy_crop = np.full((48, 160, 3), 210, dtype=np.uint8)
            with patch.object(engine, "_run_fast_plate_ocr", return_value=("75XX", 0.60)), \
                 patch.object(engine, "_get_easyocr_fallback", side_effect=AssertionError("không được lazy-load")) as mock_getter:
                engine.recognize(dummy_crop)
        self.assertGreaterEqual(engine.pass3_invoked, 1)
        mock_getter.assert_not_called()


class TestStationaryFallback(unittest.TestCase):
    """P0-4: xe đứng chờ trong trigger_zone (không lùi) quá ngưỡng -> UNVERIFIED cho trực ban."""

    VALID_OCR = {
        "plate_number": "75B01234",
        "plate_color": "yellow",
        "is_valid": True,
        "confidence": 0.95,
    }

    @staticmethod
    def _zone():
        from roi_zone import GateZoneConfig

        return GateZoneConfig(
            camera_code="CAM_STAT",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.55], [1.0, 0.55], [1.0, 1.0], [0.0, 1.0]],
            min_plate_width_ratio=0.02,
            min_plate_height_ratio=0.01,
            require_forward_motion=True,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            min_forward_ratio=0.03,
        )

    def _make_pipeline(self, tmpdir: str) -> AlprPipeline:
        return AlprPipeline(
            camera_code="CAM_STAT",
            gate_type="in",
            snapshots_dir=tmpdir,
            enable_roi=False,
            zone_config=self._zone(),
            send_api=False,
            min_votes=1,
            min_ocr_conf=0.40,
            unverified_trigger_hits=0,
            stationary_fallback_hits=3,
        )

    @staticmethod
    def _detection(bbox):
        frame = np.full((480, 640, 3), 120, dtype=np.uint8)
        plate_bbox = [240, 300, 360, 340]
        vehicle = {
            "bbox": list(bbox),
            "class_name": "bus_45",
            "confidence": 0.92,
            "crop": frame[bbox[1]:bbox[3], bbox[0]:bbox[2]],
        }
        plate = {
            "bbox": list(plate_bbox),
            "confidence": 0.90,
            "crop": frame[plate_bbox[1]:plate_bbox[3], plate_bbox[0]:plate_bbox[2]],
        }
        detection = {
            "vehicles": [vehicle],
            "plates": [plate],
            "matches": [{"vehicle": vehicle, "plate": plate}],
        }
        return frame, detection

    def _process(self, pipeline: AlprPipeline, bboxes) -> List[List[Dict]]:
        frames = []
        detections = []
        for bbox in bboxes:
            frame, detection = self._detection(bbox)
            frames.append(frame)
            detections.append(detection)
        all_events: List[List[Dict]] = []
        with patch.object(pipeline.detector, "detect", side_effect=detections), \
             patch.object(pipeline.ocr_engine, "recognize", return_value=self.VALID_OCR):
            for frame in frames:
                all_events.append(pipeline.process_frame(frame))
        return all_events

    def test_stationary_vehicle_emits_unverified_after_threshold(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            results = self._process(pipeline, [[180, 150, 420, 360]] * 4)
        emitted = [event for events in results for event in events]
        self.assertEqual(len(emitted), 1)
        self.assertEqual(emitted[0]["detected_plate"], "UNVERIFIED")
        self.assertEqual(results[-1], [])  # không phát lặp lại mỗi frame
        self.assertEqual(pipeline.tracker.tracks[0].stationary_wait_hits, 4)

    def test_outside_trigger_zone_stationary_does_not_emit_unverified(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            results = self._process(pipeline, [[180, 40, 420, 200]] * 6)
        emitted = [event for events in results for event in events]
        self.assertEqual(emitted, [])
        self.assertEqual(pipeline.tracker.tracks[0].stationary_wait_hits, 0)

    def test_stationary_fallback_logs_warning_once_instead_of_every_frame(self):
        """Chống log flood: WARNING 'Xe đứng chờ barie' chỉ xuất hiện 1 lần khi thực sự phát event."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            with self.assertLogs("alpr.pipeline", level="WARNING") as captured:
                results = self._process(pipeline, [[180, 150, 420, 360]] * 8)

        emitted = [event for events in results for event in events]
        self.assertEqual(len(emitted), 1)
        self.assertEqual(emitted[0]["detected_plate"], "UNVERIFIED")

        warning_lines = [line for line in captured.output if "Xe đứng chờ barie" in line]
        self.assertEqual(
            len(warning_lines),
            1,
            f"WARNING phải xuất hiện đúng 1 lần, thực tế {len(warning_lines)} lần: {warning_lines[:3]}",
        )

    def test_retreating_vehicle_is_blocked_not_fallback(self):
        bboxes = [
            [180, 150, 420, 360],
            [180, 150, 420, 340],
            [180, 150, 420, 320],
            [180, 150, 420, 300],
            [180, 150, 420, 280],
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            results = self._process(pipeline, bboxes)
        emitted = [event for events in results for event in events]
        self.assertEqual(emitted, [])

    def test_vehicle_advances_then_stops_still_emits_real_plate(self):
        bboxes = [
            [180, 150, 420, 360],
            [180, 150, 420, 440],
            [180, 150, 420, 520],
            [180, 150, 420, 520],
            [180, 150, 420, 520],
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            results = self._process(pipeline, bboxes)
        emitted = [event for events in results for event in events]
        self.assertEqual(len(emitted), 1)
        self.assertEqual(emitted[0]["detected_plate"], "75B01234")
        self.assertFalse(any(event["detected_plate"] == "UNVERIFIED" for event in emitted))


class TestNoFakePlateCropAndExitRemnant(unittest.TestCase):
    """Gói 1: chặn `plate_crop_path` giả từ bbox thân xe & chặn UNVERIFIED rác từ đuôi xe thoát mép.

    - Lỗi A: track chưa từng detect được biển (`best_plate_bbox is None`) thì KHÔNG được
      cắt `vehicle["bbox"]` thành ảnh `*_crop.jpg`; `plate_crop_path`/`raw_bbox` = None
      nhưng `snapshot_path` (ảnh toàn cảnh) vẫn phải tồn tại để trực ban nhìn thấy xe.
    - Lỗi B: phần đuôi/hông xe vừa chốt biển (`75H05705`) đang thoát mép khung hình
      (x2 >= 0.98*frame_w) không được phát UNVERIFIED; xe không biển ở GIỮA làn vẫn phát.
    """

    FRAME_W = 1280
    FRAME_H = 720
    VALID_OCR = {
        "plate_number": "75H05705",
        "plate_color": "white",
        "is_valid": True,
        "confidence": 0.95,
    }

    @staticmethod
    def _zone():
        from roi_zone import GateZoneConfig

        return GateZoneConfig(
            camera_code="CAM_OUT_01",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.5], [1.0, 0.5], [1.0, 1.0], [0.0, 1.0]],
            min_plate_width_ratio=0.02,
            min_plate_height_ratio=0.01,
            require_forward_motion=True,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            min_forward_ratio=0.03,
        )

    def _make_pipeline(self, tmpdir: str) -> AlprPipeline:
        return AlprPipeline(
            camera_code="CAM_OUT_01",
            gate_type="out",
            snapshots_dir=tmpdir,
            enable_roi=False,
            zone_config=self._zone(),
            send_api=False,
            min_votes=1,
            min_ocr_conf=0.40,
            unverified_trigger_hits=2,
            stationary_fallback_hits=3,
        )

    def _frame(self) -> np.ndarray:
        return np.full((self.FRAME_H, self.FRAME_W, 3), 120, dtype=np.uint8)

    @staticmethod
    def _vehicle(frame: np.ndarray, bbox) -> Dict:
        return {
            "bbox": list(bbox),
            "class_name": "car",
            "confidence": 0.92,
            "crop": frame[bbox[1]:bbox[3], bbox[0]:bbox[2]],
        }

    def _matched_detection(self, frame: np.ndarray, vehicle_bbox, plate_bbox) -> Dict:
        vehicle = self._vehicle(frame, vehicle_bbox)
        plate = {
            "bbox": list(plate_bbox),
            "confidence": 0.90,
            "crop": frame[plate_bbox[1]:plate_bbox[3], plate_bbox[0]:plate_bbox[2]],
        }
        return {"vehicles": [vehicle], "plates": [plate], "matches": [{"vehicle": vehicle, "plate": plate}]}

    def _vehicle_only_detection(self, frame: np.ndarray, vehicle_bbox) -> Dict:
        return {"vehicles": [self._vehicle(frame, vehicle_bbox)], "plates": [], "matches": []}

    def _run_sequence(self, pipeline: AlprPipeline, steps) -> List[List[Dict]]:
        """Chạy chuỗi frame [(kind, vehicle_bbox, frame_ts)] với detector/OCR được mock."""
        events_per_step: List[List[Dict]] = []
        for kind, bbox, frame_ts in steps:
            frame = self._frame()
            if kind == "named":
                detection = self._matched_detection(frame, bbox, [280, 300, 380, 345])
            else:
                detection = self._vehicle_only_detection(frame, bbox)
            with patch.object(pipeline.detector, "detect", return_value=detection), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=self.VALID_OCR):
                events_per_step.append(pipeline.process_frame(frame, frame_ts=frame_ts))
        return events_per_step

    # ------------------------------------------------------------------ Lỗi A
    def test_unverified_without_plate_bbox_never_saves_vehicle_crop(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)
            frame = self._frame()
            # Đúng bbox thân/đuôi xe trong sự cố thật CAM_OUT_01 (744x602 px crop giả).
            vehicle = self._vehicle(frame, [534, 107, 1265, 700])
            bare_track = TrackedVehicle(
                track_id=26, bbox=vehicle["bbox"], class_name="car", confidence=0.9
            )

            # `_is_trigger_ocr_eligible` phải an toàn khi không có bbox biển thật.
            self.assertTrue(pipeline._is_trigger_ocr_eligible(bare_track, None, frame))
            plate_track = TrackedVehicle(
                track_id=27, bbox=vehicle["bbox"], class_name="car", confidence=0.9
            )
            plate_track.has_plate = True
            self.assertTrue(pipeline._is_trigger_ocr_eligible(plate_track, None, frame))

            ev = pipeline._emit_vehicle_event(
                frame=frame,
                vehicle=vehicle,
                plate_bbox=None,
                plate_number="UNVERIFIED",
                plate_color="yellow",
                confidence=0.0,
                vote_count=0,
                matching_track=bare_track,
            )
            self.assertEqual(ev["detected_plate"], "UNVERIFIED")
            self.assertIsNone(ev["plate_crop_path"])
            self.assertIsNone(ev["raw_bbox"])
            snapshot_file = os.path.join(tmpdir, os.path.basename(ev["snapshot_path"]))
            self.assertTrue(os.path.isfile(snapshot_file), "Ảnh toàn cảnh phải được lưu cho trực ban")
            self.assertEqual(
                [f for f in os.listdir(tmpdir) if f.endswith("_crop.jpg")],
                [],
                "KHÔNG được sinh file *_crop.jpg từ bbox thân xe",
            )

            # Biến thể nguy hiểm nhất của lỗi cũ: plate_bbox bị gán chính bbox thân xe.
            ev_body = pipeline._emit_vehicle_event(
                frame=frame,
                vehicle=vehicle,
                plate_bbox=list(vehicle["bbox"]),
                plate_number="UNVERIFIED",
                plate_color="yellow",
                confidence=0.0,
                vote_count=0,
                matching_track=bare_track,
            )
            self.assertIsNone(ev_body["plate_crop_path"])
            self.assertIsNone(ev_body["raw_bbox"])
            self.assertEqual(
                [f for f in os.listdir(tmpdir) if f.endswith("_crop.jpg")],
                [],
                "plate_bbox trùng vehicle bbox khi chưa có has_plate không được cắt ảnh",
            )

    # ------------------------------------------------------------------ Lỗi B
    def test_departing_exit_remnant_after_named_plate_is_not_unverified(self):
        # (kind, vehicle_bbox, frame_ts)
        steps = [
            # Xe 75H05705 tiến vào làn và chốt biển thật ở t=100.5s.
            ("named", [180, 150, 480, 380], 100.0),
            ("named", [180, 150, 480, 430], 100.5),
            # 2s sau: chỉ còn thân/đuôi xe bị cắt sát mép phải + mép đáy (x2=0.988W, y2=0.972H).
            ("bare", [534, 80, 1265, 640], 102.0),
            ("bare", [534, 90, 1265, 665], 102.2),
            ("bare", [534, 100, 1265, 690], 102.4),
            ("bare", [534, 110, 1265, 700], 102.6),
            # Xe thật KHÔNG có biển đi vào GIỮA làn, ngoài cửa sổ thoát làn => vẫn phải UNVERIFIED.
            ("bare", [400, 200, 700, 420], 110.0),
            ("bare", [400, 200, 700, 420], 110.2),
            ("bare", [400, 200, 700, 420], 110.4),
            # Xe không biển bị cắt mép SAU khi cửa sổ thoát làn (8s) đã hết => vẫn phải UNVERIFIED.
            ("bare", [600, 120, 1268, 690], 120.0),
            ("bare", [600, 120, 1268, 690], 120.2),
            ("bare", [600, 120, 1268, 690], 120.4),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)

            named_events = [
                ev for step in self._run_sequence(pipeline, steps[:2]) for ev in step
            ]
            self.assertEqual([ev["detected_plate"] for ev in named_events], ["75H05705"])
            self.assertAlmostEqual(pipeline._last_named_emit_ts, 100.5)

            # 4 frame đuôi xe thoát mép: TUYỆT ĐỐI không có UNVERIFIED rác.
            remnant_events = [
                ev for step in self._run_sequence(pipeline, steps[2:6]) for ev in step
            ]
            self.assertEqual(remnant_events, [])
            remnant_track = next(
                t for t in pipeline.tracker.tracks
                if t.track_id != 1 and t.bbox[2] >= 0.98 * self.FRAME_W
            )
            self.assertFalse(remnant_track.has_plate)
            self.assertEqual(remnant_track.plate_votes, [])
            self.assertEqual(remnant_track.stationary_wait_hits, 0)
            self.assertIsNone(remnant_track.emitted_plate)

            # Track tàn dư hết hạn cũng không được phát UNVERIFIED (đủ mọi tiền điều kiện khác).
            self.assertTrue(remnant_track.is_advancing(self.FRAME_H, 0.03))
            self.assertTrue(remnant_track.is_bbox_stable(min_hits=3))
            self.assertGreaterEqual(remnant_track.trigger_zone_hits, 2)
            self.assertTrue(
                pipeline._is_departing_exit_remnant(
                    remnant_track, remnant_track.bbox, self.FRAME_W, self.FRAME_H, 102.8
                )
            )
            self.assertIsNone(pipeline._emit_unverified_for_finished_track(remnant_track, now_ts=102.8))

            # Đối chứng an toàn: hết cửa sổ thoát làn => helper KHÔNG còn chặn tàn dư.
            self.assertFalse(
                pipeline._is_departing_exit_remnant(
                    remnant_track, remnant_track.bbox, self.FRAME_W, self.FRAME_H, 120.0
                )
            )
            # Track đã từng thấy biển => không phải tàn dư.
            self.assertFalse(
                pipeline._is_departing_exit_remnant(
                    pipeline.tracker.tracks[0], remnant_track.bbox, self.FRAME_W, self.FRAME_H, 102.8
                )
            )

            # Xe không biển ở GIỮA làn: vẫn phát UNVERIFIED bình thường (bất biến an toàn).
            middle_events = [
                ev for step in self._run_sequence(pipeline, steps[6:9]) for ev in step
            ]
            self.assertEqual(len(middle_events), 1)
            unverified = middle_events[0]
            self.assertEqual(unverified["detected_plate"], "UNVERIFIED")
            self.assertIsNone(unverified["plate_crop_path"])
            self.assertIsNone(unverified["raw_bbox"])
            self.assertEqual(
                [f for f in os.listdir(tmpdir) if f.endswith("_UNVERIFIED_crop.jpg")],
                [],
                "UNVERIFIED không có plate_bbox không được sinh ảnh crop thân xe",
            )
            self.assertTrue(
                os.path.isfile(os.path.join(tmpdir, os.path.basename(unverified["snapshot_path"])))
            )

            # Xe không biển bị cắt mép nhưng ĐÃ HẾT cửa sổ thoát làn: KHÔNG được chặn oan.
            late_edge_events = [
                ev for step in self._run_sequence(pipeline, steps[9:]) for ev in step
            ]
            self.assertEqual(len(late_edge_events), 1)
            self.assertEqual(late_edge_events[0]["detected_plate"], "UNVERIFIED")
            self.assertIsNone(late_edge_events[0]["plate_crop_path"])
            self.assertIsNone(late_edge_events[0]["raw_bbox"])

    def test_different_vehicle_class_at_edge_is_not_remnant(self):
        """Hồi quy CAM_IN_01 t=80.4s: xe TẢI thật đi vào từ mép phải không bị coi là tàn dư.

        Track tải mô phỏng track 6 thực địa (x1 giảm dần khi tiến vào làn) — không overlap,
        không kề sát quỹ đạo xe con vừa chốt biển -> vẫn phải phát UNVERIFIED. Từ FR-P2-09
        guard remnant dựa trên overlap/quỹ đạo thật, KHÔNG còn dựa vào class+time.
        """
        truck_steps = [
            (102.0, [1138, 87, 1279, 443]),
            (102.2, [1090, 110, 1279, 470]),
            (102.4, [1050, 120, 1279, 500]),
            (102.6, [1010, 130, 1279, 530]),
            (102.8, [980, 140, 1279, 560]),
        ]
        named_steps = [
            ("named", [180, 150, 480, 380], 100.0),
            ("named", [180, 150, 480, 430], 100.5),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_pipeline(tmpdir)

            named_events = [ev for step in self._run_sequence(pipeline, named_steps) for ev in step]
            self.assertEqual([ev["detected_plate"] for ev in named_events], ["75H05705"])
            self.assertEqual(pipeline._last_named_emit_ts, 100.5)

            def run_truck_steps(steps):
                produced = []
                for frame_ts, tb in steps:
                    frame = self._frame()
                    vehicle = self._vehicle(frame, tb)
                    vehicle["class_name"] = "truck"
                    detection = {"vehicles": [vehicle], "plates": [], "matches": []}
                    with patch.object(pipeline.detector, "detect", return_value=detection):
                        produced.extend(pipeline.process_frame(frame, frame_ts=frame_ts))
                return produced

            events = run_truck_steps(truck_steps[:2])
            truck_track = next(
                t for t in pipeline.tracker.tracks if t.bbox[2] >= 0.98 * self.FRAME_W
            )
            self.assertEqual(truck_track.class_name, "truck")
            self.assertFalse(
                pipeline._is_departing_exit_remnant(
                    truck_track, truck_track.bbox, self.FRAME_W, self.FRAME_H, 102.2
                ),
                "Xe tải thật ở mép phải không overlap/quỹ đạo thì không phải tàn dư",
            )

            events.extend(run_truck_steps(truck_steps[2:]))
            self.assertEqual([ev["detected_plate"] for ev in events], ["UNVERIFIED"])
            self.assertEqual(events[0]["vehicle_type"], "truck")


class TestDirectionalTailgating(unittest.TestCase):
    """P0-5: chỉ xe sau bị gắn cờ mặc định; xe trước chỉ bị gắn khi bị xe sau che biển & dính sát."""

    @staticmethod
    def _tracker() -> VehicleTracker:
        return VehicleTracker(iou_threshold=0.35, max_age=10, min_hits=1)

    @staticmethod
    def _vehicle_track(veh, with_plate=True):
        plate = {
            "bbox": [330, 330, 430, 370],
            "crop": np.zeros((40, 100, 3), dtype=np.uint8),
            "confidence": 0.88,
        }
        match = {
            "vehicle": veh,
            "plate": plate if with_plate else {
                "bbox": [330, 330, 430, 370],
                "crop": np.zeros((40, 100, 3), dtype=np.uint8),
                "confidence": 0.0,
            },
        }
        return match

    def test_occluded_tailgater_flags_lead_without_plate(self):
        tracker = self._tracker()
        lead_veh = {"bbox": [200, 400, 560, 680], "class_name": "bus_45", "confidence": 0.92}
        trailing_veh = {"bbox": [210, 100, 570, 380], "class_name": "car", "confidence": 0.85}
        active = tracker.update(
            [self._vehicle_track(lead_veh, with_plate=True)],
            all_vehicles=[lead_veh, trailing_veh],
        )
        self.assertEqual(len(active), 2)
        lead, trailing = active[0], active[1]
        self.assertTrue(trailing.is_tailgating)
        self.assertFalse(trailing.has_plate)
        self.assertTrue(lead.has_occluded_tailgater)
        self.assertEqual(lead.trailing_tailgater_id, trailing.track_id)
        self.assertTrue(lead.is_tailgating)

    def test_occluded_but_normal_spacing_does_not_flag_lead(self):
        tracker = self._tracker()
        lead_veh = {"bbox": [200, 400, 560, 680], "class_name": "bus_45", "confidence": 0.92}
        trailing_veh = {"bbox": [210, 70, 570, 330], "class_name": "car", "confidence": 0.85}
        active = tracker.update(
            [self._vehicle_track(lead_veh, with_plate=True)],
            all_vehicles=[lead_veh, trailing_veh],
        )
        self.assertEqual(len(active), 2)
        lead, trailing = active[0], active[1]
        self.assertTrue(trailing.is_tailgating)  # xe sau vẫn bị cảnh báo bám đuôi
        self.assertFalse(lead.has_occluded_tailgater)  # nhưng không khóa oan xe trước
        self.assertFalse(lead.is_tailgating)

    def test_overlay_shows_tailgating_warning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_OVL",
                gate_type="in",
                snapshots_dir=tmpdir,
                send_api=False,
                enable_roi=False,
                overlay_url="http://127.0.0.1:9/overlay/CAM_IN_OVL",
            )
            track = TrackedVehicle(track_id=7, bbox=[200, 400, 560, 680], class_name="bus_45", confidence=0.92)
            track.is_tailgating = True
            pipeline.tracker.tracks = [track]
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            detection = {
                "vehicles": [{"bbox": [200, 400, 560, 680], "class_name": "bus_45", "confidence": 0.92}],
                "plates": [],
            }
            with patch.object(pipeline._http, "post") as mock_post:
                pipeline.push_live_overlay(frame.shape[:2], detection, {})
            mock_post.assert_called_once()
            payload = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1]["json"]
            labels = [item["label"] for item in payload["vehicles"]]
            self.assertTrue(any("BAM DUOI" in label for label in labels))


class TestHonestEvaluationFailFast(unittest.TestCase):
    """P0-3: train/evaluate fail-fast, không sinh số liệu giả."""

    @staticmethod
    def _args(**kwargs):
        from types import SimpleNamespace

        defaults = dict(
            weights="", data="", split="val", conf=0.45, iou=0.5, out_json=None,
            model="yolov8n.pt", epochs=1, batch=1, imgsz=64, device="cpu",
        )
        defaults.update(kwargs)
        return SimpleNamespace(**defaults)

    @staticmethod
    def _write_dataset(tmpdir: str):
        from pathlib import Path

        root = Path(tmpdir) / "dataset"
        (root / "images" / "val").mkdir(parents=True, exist_ok=True)
        (root / "labels" / "val").mkdir(parents=True, exist_ok=True)
        (root / "images" / "val" / "a.jpg").write_bytes(b"x")
        (root / "labels" / "val" / "a.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
        data_yaml = root / "data.yaml"
        data_yaml.write_text(
            f"path: c:/duong/dan/sai/encoding\ntrain: images/train\nval: images/val\n"
            f"names:\n  0: license_plate\nnc: 1\n",
            encoding="utf-8",
        )
        return str(data_yaml), str(root)

    def test_train_yolo_fails_fast_without_ultralytics_and_writes_no_fake_metrics(self):
        import train_yolo

        self.assertFalse(hasattr(train_yolo, "generate_mock_baseline_metrics"))
        with tempfile.TemporaryDirectory() as tmpdir:
            data_yaml, _root = self._write_dataset(tmpdir)
            metrics_out = os.path.join(tmpdir, "training_metrics.json")
            args = self._args(
                data=data_yaml,
                output_weights=os.path.join(tmpdir, "weights", "best.pt"),
                metrics_out=metrics_out,
            )
            with patch.dict(sys.modules, {"ultralytics": None}):
                with self.assertRaises(RuntimeError):
                    train_yolo.run_training(args)
            self.assertFalse(os.path.exists(metrics_out))  # KHÔNG ghi số liệu giả

    def test_train_yolo_require_metric_fails_on_missing_key(self):
        import train_yolo

        with self.assertRaises(RuntimeError):
            train_yolo.require_metric({}, "metrics/mAP50(B)")

    def test_evaluate_fails_fast_when_weights_missing(self):
        import evaluate

        with tempfile.TemporaryDirectory() as tmpdir:
            data_yaml, _root = self._write_dataset(tmpdir)
            args = self._args(weights=os.path.join(tmpdir, "khong_ton_tai.pt"), data=data_yaml)
            with self.assertRaises(FileNotFoundError):
                evaluate.run_evaluation(args)

    def test_evaluate_fails_fast_without_ultralytics(self):
        import evaluate

        with tempfile.TemporaryDirectory() as tmpdir:
            data_yaml, _root = self._write_dataset(tmpdir)
            weights = os.path.join(tmpdir, "fake_weights.pt")
            with open(weights, "wb") as fh:
                fh.write(b"not-real-weights")
            args = self._args(weights=weights, data=data_yaml)
            with patch.dict(sys.modules, {"ultralytics": None}):
                with self.assertRaises(RuntimeError):
                    evaluate.run_evaluation(args)

    def test_evaluate_require_metric_fails_on_missing_key(self):
        import evaluate

        with self.assertRaises(RuntimeError):
            evaluate.require_metric({"metrics/precision(B)": 0.9}, "metrics/mAP50(B)")

    def test_evaluate_resolves_dataset_root_when_yaml_path_is_broken(self):
        import evaluate
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            data_yaml, root = self._write_dataset(tmpdir)
            cfg = evaluate._parse_dataset_yaml(Path(data_yaml))
            resolved = evaluate._resolve_dataset_root(Path(data_yaml), cfg)
            self.assertEqual(str(resolved), str(Path(root).resolve()))


class TestNightDropAndSharpnessFiltering(unittest.TestCase):
    """Bước 1 & 2: Chống bỏ lọt track dao động 7/8 ký tự & lọc adaptive frame nhòe."""

    @staticmethod
    def _make_zone():
        from roi_zone import GateZoneConfig

        return GateZoneConfig(
            camera_code="CAM_NIGHT_TEST",
            enabled=True,
            detection_roi=[[0.10, 0.15], [0.95, 0.15], [0.95, 0.98], [0.10, 0.98]],
            trigger_zone=[[0.10, 0.45], [0.95, 0.45], [0.95, 0.98], [0.10, 0.98]],
            min_plate_width_ratio=0.03,
            min_plate_height_ratio=0.02,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            require_forward_motion=True,
            min_forward_ratio=0.025,
        )

    @staticmethod
    def _make_det(vy1: int, vy2: int, with_plate: bool = True, vx1: int = 200, vx2: int = 520):
        v = {
            "bbox": [vx1, vy1, vx2, vy2],
            "class_name": "car",
            "confidence": 0.91,
            "crop": np.zeros((max(10, vy2 - vy1), max(10, vx2 - vx1), 3), dtype=np.uint8),
        }
        if not with_plate:
            return {"vehicles": [v], "plates": [], "matches": []}
        crop = np.zeros((40, 100, 3), dtype=np.uint8)
        crop[::2, ::2] = 255
        p = {"bbox": [vx1 + 80, vy2 - 60, vx1 + 180, vy2 - 20], "confidence": 0.88, "crop": crop}
        return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

    def test_mixed_7_8_length_ocr_with_vehicle_only_trigger_emits_unverified_and_candidate(self):
        import tempfile
        from unittest.mock import patch

        zone = self._make_zone()
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        oscillating_reads = [
            {"plate_number": "75H5355", "plate_color": "yellow", "is_valid": True, "confidence": 0.59},
            {"plate_number": "79H16385", "plate_color": "yellow", "is_valid": True, "confidence": 0.86},
            {"plate_number": "79H65365", "plate_color": "yellow", "is_valid": True, "confidence": 0.77},
            {"plate_number": "79H85705", "plate_color": "yellow", "is_valid": True, "confidence": 0.77},
            {"plate_number": "35H16355", "plate_color": "yellow", "is_valid": True, "confidence": 0.77},
            {"plate_number": "75H3335", "plate_color": "yellow", "is_valid": True, "confidence": 0.73},
        ]
        # 3 frame ngoài trigger + 3 frame trong trigger có match biển + 4 frame trong trigger chỉ còn bbox vehicle
        dets = [
            self._make_det(160, 320, True),
            self._make_det(180, 360, True),
            self._make_det(200, 410, True),
            self._make_det(240, 470, True),
            self._make_det(290, 540, True),
            self._make_det(340, 620, True),
            self._make_det(410, 720, False),
            self._make_det(480, 810, False),
            self._make_det(540, 890, False),
            self._make_det(590, 950, False),
        ]

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_NIGHT_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            pipeline.detector.is_mock = False
            emitted = []
            with patch.object(pipeline.detector, "detect", side_effect=dets), \
                 patch.object(pipeline.ocr_engine, "recognize", side_effect=oscillating_reads):
                for idx in range(len(dets)):
                    emitted.extend(pipeline.process_frame(frame, frame_ts=10.0 + idx * 0.2))

            self.assertEqual(len(emitted), 1)
            ev = emitted[0]
            self.assertEqual(ev["detected_plate"], "UNVERIFIED")
            self.assertEqual(ev["confidence"], 0.0)
            self.assertEqual(ev.get("candidate_plate"), "79H16385")
            self.assertGreater(ev.get("candidate_confidence", 0.0), 0.80)
            self.assertTrue(os.path.exists(ev["snapshot_path"]))

    def test_short_pass_in_trigger_emits_unverified_on_expiry_and_blocks_retreating_or_outside(self):
        import tempfile
        from unittest.mock import patch

        zone = self._make_zone()
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        empty_det = {"vehicles": [], "plates": [], "matches": []}

        # Case A: chỉ đi qua trigger 3 frame (< unverified_trigger_hits=6) rồi biến mất qua max_age
        short_dets = [
            self._make_det(180, 360, True),
            self._make_det(235, 455, True),
            self._make_det(300, 550, True),
            self._make_det(370, 645, True),
        ] + [empty_det] * 17
        short_reads = [
            {"plate_number": "79H16385", "plate_color": "yellow", "is_valid": True, "confidence": 0.84},
            {"plate_number": "79H65365", "plate_color": "yellow", "is_valid": True, "confidence": 0.78},
            {"plate_number": "75H3335", "plate_color": "yellow", "is_valid": True, "confidence": 0.72},
            {"plate_number": "79E5333", "plate_color": "yellow", "is_valid": True, "confidence": 0.69},
        ]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            p = AlprPipeline(
                camera_code="CAM_NIGHT_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p.detector.is_mock = False
            emitted = []
            with patch.object(p.detector, "detect", side_effect=short_dets), \
                 patch.object(p.ocr_engine, "recognize", side_effect=short_reads):
                for idx in range(len(short_dets)):
                    emitted.extend(p.process_frame(frame, frame_ts=20.0 + idx * 0.2))
            self.assertEqual(len(emitted), 1)
            self.assertEqual(emitted[0]["detected_plate"], "UNVERIFIED")
            self.assertEqual(emitted[0].get("candidate_plate"), "79H16385")
            self.assertTrue(os.path.exists(emitted[0]["snapshot_path"]))

            # Case B: xe đi lùi trong trigger rồi biến mất -> KHÔNG phát UNVERIFIED khi hết hạn
            retreat_dets = [
                self._make_det(300, 620, True),
                self._make_det(260, 570, True),
                self._make_det(220, 510, True),
                self._make_det(180, 460, True),
            ] + [empty_det] * 17
            p2 = AlprPipeline(
                camera_code="CAM_NIGHT_TEST",
                gate_type="in",
                snapshots_dir=os.path.join(tmpdir, "retreat"),
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p2.detector.is_mock = False
            emitted_ret = []
            with patch.object(p2.detector, "detect", side_effect=retreat_dets), \
                 patch.object(p2.ocr_engine, "recognize", side_effect=short_reads):
                for idx in range(len(retreat_dets)):
                    emitted_ret.extend(p2.process_frame(frame, frame_ts=30.0 + idx * 0.2))
            self.assertEqual(emitted_ret, [])

            # Case C: xe chưa từng vào trigger_zone -> KHÔNG phát UNVERIFIED khi hết hạn
            outside_dets = [
                self._make_det(120, 260, True),
                self._make_det(140, 300, True),
                self._make_det(160, 340, True),
                self._make_det(175, 380, True),
            ] + [empty_det] * 17
            p3 = AlprPipeline(
                camera_code="CAM_NIGHT_TEST",
                gate_type="in",
                snapshots_dir=os.path.join(tmpdir, "outside"),
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p3.detector.is_mock = False
            emitted_out = []
            with patch.object(p3.detector, "detect", side_effect=outside_dets), \
                 patch.object(p3.ocr_engine, "recognize", side_effect=short_reads):
                for idx in range(len(outside_dets)):
                    emitted_out.extend(p3.process_frame(frame, frame_ts=40.0 + idx * 0.2))
            self.assertEqual(emitted_out, [])

    def test_adaptive_sharpness_filter_default_off_and_rejects_motion_blur_when_enabled(self):
        from alpr_pipeline import build_arg_parser

        # Mặc định CLI cờ --sharp-filter phải TẮT
        args_default = build_arg_parser().parse_args([])
        self.assertFalse(args_default.sharp_filter)

        # Có 4 frame nét đọc đúng 79H16365 và 5 frame nhòe đọc sai thành 75M5333 (conf cao hơn)
        tv = TrackedVehicle(track_id=10, bbox=[100, 100, 420, 420], class_name="car", confidence=0.92)
        for sharp in (320.0, 350.0, 380.0, 400.0):
            tv.record_plate_vote("79H16365", 0.78, "yellow", sharpness=sharp)
        for blur_sharp in (40.0, 45.0, 50.0, 60.0, 70.0):
            tv.record_plate_vote("75M5333", 0.84, "yellow", sharpness=blur_sharp)

        # Tắt lọc: 5 phiếu 75M5333 thắng theo count
        off_res = tv.get_consensus_plate(min_votes=2, use_sharpness_filter=False)
        self.assertIsNotNone(off_res)
        self.assertEqual(off_res["plate_number"], "75M5333")

        # Bật lọc (>= 55% của 400 = 220): chỉ 4 frame nét được giữ lại -> 79H16365 thắng tuyệt đối
        on_res = tv.get_consensus_plate(
            min_votes=2,
            use_sharpness_filter=True,
            sharp_filter_ratio=0.55,
            sharp_filter_min_frames=3,
        )
        self.assertIsNotNone(on_res)
        self.assertEqual(on_res["plate_number"], "79H16365")
        self.assertEqual(on_res["votes"], 4)

    def test_finalize_pending_tracks_emits_unverified_and_rejects_unstable_bbox(self):
        import tempfile
        from unittest.mock import patch

        zone = self._make_zone()
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        eof_dets = [
            self._make_det(180, 360, True),
            self._make_det(235, 455, True),
            self._make_det(300, 550, True),
        ]
        eof_reads = [
            {"plate_number": "79H16385", "plate_color": "yellow", "is_valid": True, "confidence": 0.86},
            {"plate_number": "75H3335", "plate_color": "yellow", "is_valid": True, "confidence": 0.72},
            {"plate_number": "79E5333", "plate_color": "yellow", "is_valid": True, "confidence": 0.69},
        ]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            p = AlprPipeline(
                camera_code="CAM_NIGHT_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            p.detector.is_mock = False
            self.assertFalse(p.enable_sharp_filter)

            with patch.object(p.detector, "detect", side_effect=eof_dets), \
                 patch.object(p.ocr_engine, "recognize", side_effect=eof_reads):
                for idx in range(len(eof_dets)):
                    self.assertEqual(p.process_frame(frame, frame_ts=60.0 + idx * 0.2), [])

            flushed = p.finalize_pending_tracks(now_ts=61.0)
            self.assertEqual(len(flushed), 1)
            self.assertEqual(flushed[0]["detected_plate"], "UNVERIFIED")
            self.assertEqual(flushed[0].get("candidate_plate"), "79H16385")
            # Không phát lặp lại nếu gọi finalize thêm lần nữa
            self.assertEqual(p.finalize_pending_tracks(now_ts=61.2), [])

        # Bbox nhảy diện tích > 3.5x => is_bbox_stable() trả False
        jitter = TrackedVehicle(track_id=99, bbox=[200, 300, 400, 450], class_name="car", confidence=0.8)
        jitter.update([200, 310, 400, 470], "car", 0.8)
        jitter.update([100, 200, 750, 820], "car", 0.8)
        self.assertFalse(jitter.is_bbox_stable(min_hits=3))

    def test_nightboost_dataset_builder_oversamples_night_3x_keeps_val_test_untouched(self):
        import tempfile
        from pathlib import Path
        import cv2
        import prepare_nightboost_dataset

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            src = Path(tmpdir) / "src"
            dst = Path(tmpdir) / "dst"
            for sp in ("train", "val", "test"):
                (src / "images" / sp).mkdir(parents=True, exist_ok=True)
                (src / "labels" / sp).mkdir(parents=True, exist_ok=True)
            (src / "data.yaml").write_text("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnc: 1\n", encoding="utf-8")

            sample = np.full((64, 128, 3), 90, dtype=np.uint8)
            cv2.imwrite(str(src / "images" / "train" / "busvcrop_a.jpg"), sample)
            (src / "labels" / "train" / "busvcrop_a.txt").write_text("0 0.5 0.5 0.3 0.2\n", encoding="utf-8")
            cv2.imwrite(str(src / "images" / "train" / "gatenight_b.jpg"), sample)
            (src / "labels" / "train" / "gatenight_b.txt").write_text("0 0.5 0.6 0.25 0.15\n", encoding="utf-8")
            cv2.imwrite(str(src / "images" / "val" / "gatenight_v.jpg"), sample)
            (src / "labels" / "val" / "gatenight_v.txt").write_text("0 0.5 0.5 0.2 0.1\n", encoding="utf-8")
            cv2.imwrite(str(src / "images" / "test" / "busvcrop_t.jpg"), sample)
            (src / "labels" / "test" / "busvcrop_t.txt").write_text("0 0.5 0.5 0.2 0.1\n", encoding="utf-8")

            manifest = prepare_nightboost_dataset.build_nightboost_dataset(src, dst, seed=42)
            self.assertEqual(manifest["counts"]["train"]["non_night"], 1)
            self.assertEqual(manifest["counts"]["train"]["night_total"], 3)
            self.assertEqual(manifest["counts"]["train"]["total"], 4)
            self.assertEqual(manifest["counts"]["val"]["total"], 1)
            self.assertEqual(manifest["counts"]["test"]["total"], 1)
            self.assertTrue((dst / "images" / "train" / "gatenight_nb_dimblur_b.jpg").is_file())
            self.assertTrue((dst / "images" / "train" / "gatenight_nb_glareblur_b.jpg").is_file())
            self.assertEqual(
                (dst / "labels" / "train" / "gatenight_nb_dimblur_b.txt").read_text(encoding="utf-8"),
                "0 0.5 0.6 0.25 0.15\n",
            )

    def test_night_holdout_finalize_excludes_leaks_and_duplicates(self):
        import json
        import sys as _sys
        import tempfile
        from pathlib import Path
        import cv2
        _sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "ai_experiments"))
        import build_night_holdout

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            rev = Path(tmpdir) / "review"
            out = Path(tmpdir) / "holdout"
            (rev / "samples").mkdir(parents=True, exist_ok=True)
            img = np.full((64, 128, 3), 80, dtype=np.uint8)
            for stem in ("NH01_f1", "NH02_f1", "NH03_f1"):
                cv2.imwrite(str(rev / "samples" / f"{stem}.jpg"), img)
                (rev / "samples" / f"{stem}.txt").write_text("0 0.5 0.5 0.3 0.2\n", encoding="utf-8")

            cand = {
                "tracks": [
                    {"veh_id": "NH01", "clip_tag": "c1", "video_file": "v1.mp4", "ocr_plate_consensus": "75C06747", "is_existing_leak": True, "max_agreed_models": 3, "frames": [{"stem": "NH01_f1"}]},
                    {"veh_id": "NH02", "clip_tag": "c1", "video_file": "v1.mp4", "ocr_plate_consensus": "37H15585", "is_existing_leak": False, "max_agreed_models": 3, "frames": [{"stem": "NH02_f1"}]},
                    {"veh_id": "NH03", "clip_tag": "c2", "video_file": "v2.mp4", "ocr_plate_consensus": "37H15585", "is_existing_leak": False, "max_agreed_models": 2, "frames": [{"stem": "NH03_f1"}]},
                ]
            }
            (rev / "candidates.json").write_text(json.dumps(cand), encoding="utf-8")
            res = build_night_holdout.finalize_holdout(rev, out, approved_ids=["NH01", "NH02", "NH03"])
            self.assertEqual(res["distinct_vehicles"], 1)
            self.assertEqual(res["excluded_leaks_or_dups"], 2)
            self.assertTrue((out / "leakage_check.csv").is_file())
            self.assertTrue((out / "data.yaml").is_file())



class TestWeightsManifestAndVerification(unittest.TestCase):
    """MANIFEST.json + verify_weights: phát hiện weights lệch/thiếu, có cờ bỏ qua cho dev."""

    PRODUCTION_ONNX_SHA = "9a0b63dbb1978b52c6b7dbeebd46e2f53e985099c7b1306efb25ba6a4ae598f5"
    PRODUCTION_PT_SHA = "ae2a7dfb608385d8bafbbf094266d2235988ff292cf450495a781ea4f2dea5c7"

    def test_manifest_hashes_match_disk_and_production_source(self):
        import json as _json
        from pathlib import Path
        from ai_service import verify_weights as vw

        results = vw.verify_weights()
        by_name = {item["filename"]: item for item in results}
        self.assertEqual(by_name["best_hue_gate.onnx"]["status"], "ok")
        self.assertEqual(by_name["best_hue_gate.pt"]["status"], "ok")
        self.assertEqual(by_name["best_hue_gate.onnx"]["actual_sha256"], self.PRODUCTION_ONNX_SHA)
        self.assertEqual(by_name["best_hue_gate.pt"]["actual_sha256"], self.PRODUCTION_PT_SHA)

        manifest = _json.loads((Path(__file__).resolve().parent / "weights" / "MANIFEST.json").read_text(encoding="utf-8"))
        production = manifest["production"]["plate_detector"]
        self.assertEqual(production["source"], "v3_nightboost/seed_42")
        self.assertEqual(production["sha256_onnx"], self.PRODUCTION_ONNX_SHA)
        self.assertEqual(production["sha256_pt"], self.PRODUCTION_PT_SHA)

    @staticmethod
    def _write_manifest_case(tmpdir, expected_sha, create_file=True, filename="tiny.onnx"):
        import json as _json
        from pathlib import Path

        base = Path(tmpdir)
        weights_dir = base / "weights"
        weights_dir.mkdir()
        if create_file:
            (weights_dir / filename).write_bytes(b"dummy-weights")
        manifest = {
            "manifest_version": 1,
            "weights": [
                {"filename": filename, "role": "production_plate_detector_onnx", "sha256": expected_sha}
            ],
        }
        manifest_path = base / "MANIFEST.json"
        manifest_path.write_text(_json.dumps(manifest), encoding="utf-8")
        return weights_dir, manifest_path

    def test_tampered_weights_raise(self):
        from ai_service import verify_weights as vw

        with tempfile.TemporaryDirectory() as tmpdir:
            weights_dir, manifest_path = self._write_manifest_case(tmpdir, "0" * 64)
            with self.assertRaises(vw.WeightVerificationError):
                vw.verify_weights(weights_dir=weights_dir, manifest_path=manifest_path)

    def test_allow_mismatch_warns_instead_of_raise(self):
        from ai_service import verify_weights as vw

        with tempfile.TemporaryDirectory() as tmpdir:
            weights_dir, manifest_path = self._write_manifest_case(tmpdir, "0" * 64)
            with self.assertLogs("alpr.weights", level="WARNING"):
                results = vw.verify_weights(
                    weights_dir=weights_dir, manifest_path=manifest_path, allow_mismatch=True,
                )
            self.assertEqual(results[0]["status"], "mismatch")

    def test_missing_required_weight_raises(self):
        from ai_service import verify_weights as vw

        with tempfile.TemporaryDirectory() as tmpdir:
            weights_dir, manifest_path = self._write_manifest_case(tmpdir, "0" * 64, create_file=False)
            with self.assertRaises(vw.WeightVerificationError):
                vw.verify_weights(weights_dir=weights_dir, manifest_path=manifest_path)

    def test_cli_script_verifies_production_weights(self):
        import subprocess
        from pathlib import Path

        script = Path(__file__).resolve().parent.parent / "scripts" / "verify_weights.py"
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(script.parent.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        self.assertEqual(proc.returncode, 0, msg=(proc.stdout or "")[-1500:] + (proc.stderr or "")[-1500:])
        self.assertIn("khớp manifest", proc.stdout)

    def test_pipeline_startup_fails_when_weights_mismatch(self):
        import alpr_pipeline

        with patch.dict(os.environ, {"ALPR_SKIP_WEIGHT_VERIFY": "0"}), \
             patch.object(alpr_pipeline, "verify_weights", side_effect=alpr_pipeline.WeightVerificationError("sha mismatch")), \
             patch.object(sys, "argv", ["alpr_pipeline.py", "--stream-url", "http://127.0.0.1:9/snapshot/CAM_X"]):
            with self.assertRaises(SystemExit) as ctx:
                alpr_pipeline.main()
        self.assertEqual(ctx.exception.code, 3)

    def test_pipeline_parser_exposes_weights_flags(self):
        from alpr_pipeline import build_arg_parser

        args = build_arg_parser().parse_args(["--no-verify-weights", "--allow-weights-mismatch"])
        self.assertTrue(args.no_verify_weights)
        self.assertTrue(args.allow_weights_mismatch)



class TestAiExperimentsLayoutAndHoldoutGuard(unittest.TestCase):
    """Script thí nghiệm đã gom về scripts/ai_experiments, không còn path tuyệt đối; holdout EVAL ONLY bị chặn train."""

    MOVED_SCRIPTS = [
        "build_night_holdout.py",
        "debug_night_79h.py",
        "prepare_bus_field_dataset.py",
        "prepare_nightboost_dataset.py",
        "refine_and_merge_gate_dataset.py",
        "run_multiseed_and_holdout_eval.py",
        "verify_leakage_and_regroup.py",
        "experiment_config.py",
    ]

    def test_experiment_scripts_moved_and_absolute_paths_removed(self):
        from pathlib import Path

        root = Path(__file__).resolve().parent.parent
        exp_dir = root / "scripts" / "ai_experiments"
        self.assertTrue(exp_dir.is_dir())
        present = {p.name for p in exp_dir.glob("*.py")}
        for name in self.MOVED_SCRIPTS:
            self.assertIn(name, present)
            self.assertFalse((root / "ai_service" / name).exists(), msg=f"{name} vẫn còn trong ai_service/")
        forbidden = [r"C:\Users", r"c:\Users", "Downloads\\", "Documents\\", ".gemini", "scratch_results_v2"]
        for path in exp_dir.glob("*.py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for marker in forbidden:
                self.assertNotIn(marker, text, msg=f"{path.name} còn đường dẫn tuyệt đối/scratch: {marker}")

    def test_holdout_data_yaml_is_eval_only_and_not_trainable(self):
        from pathlib import Path
        from types import SimpleNamespace
        import yaml
        import train_yolo

        root = Path(__file__).resolve().parent.parent
        yaml_path = root / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night_holdout" / "data.yaml"
        if not yaml_path.is_file():
            self.skipTest(
                "datasets/ không được version trong git (690 MB, gitignored) — clean clone thiếu "
                "holdout data.yaml; provision theo dataset_manifest.json (Phase 0 FR-03.3)."
            )
        text = yaml_path.read_text(encoding="utf-8")
        self.assertIn("EVAL ONLY", text)
        cfg = yaml.safe_load(text)
        self.assertTrue(str(cfg["train"]).startswith("__EVAL_ONLY_NO_TRAIN__"))
        self.assertNotEqual(str(cfg["train"]).strip("/"), str(cfg["val"]).strip("/"))
        with self.assertRaises(RuntimeError):
            train_yolo.assert_dataset_not_eval_only(yaml_path)
        with self.assertRaises(RuntimeError):
            train_yolo.run_training(SimpleNamespace(data=str(yaml_path)))

    def test_dataset_manifest_matches_disk(self):
        import json as _json
        from pathlib import Path

        root = Path(__file__).resolve().parent.parent
        manifest = _json.loads((root / "dataset_manifest.json").read_text(encoding="utf-8"))
        if not (root / "datasets").is_dir():
            self.skipTest(
                "datasets/ không có trong clean clone (690 MB, gitignored) — "
                "xem dataset_manifest.json để provision; Phase 0 FR-03.3."
            )
        datasets = manifest["datasets"]
        self.assertIn("hue_bus_station_field/yolo_plate_crop_night_holdout", datasets)
        holdout = datasets["hue_bus_station_field/yolo_plate_crop_night_holdout"]
        self.assertTrue(holdout["eval_only"])
        self.assertIn("EVAL ONLY", holdout["notes"])
        for name, entry in datasets.items():
            if not entry.get("available_in_repo"):
                continue
            base = root / entry["path"]
            for split, counts in entry.get("splits", {}).items():
                images = len([p for p in (base / "images" / split).rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")])
                self.assertEqual(images, counts["images"], msg=f"{name}/{split} images")
            if entry.get("file_list_sha256"):
                self.assertEqual(len(entry["file_list_sha256"]), 64)

    def test_experiment_scripts_help_smoke(self):
        import subprocess
        from pathlib import Path

        root = Path(__file__).resolve().parent.parent
        for name in ("run_multiseed_and_holdout_eval.py", "verify_leakage_and_regroup.py", "build_night_holdout.py"):
            proc = subprocess.run(
                [sys.executable, str(root / "scripts" / "ai_experiments" / name), "--help"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
            )
            self.assertEqual(proc.returncode, 0, msg=f"{name}: {(proc.stderr or '')[-800:]}")


class TestPhase2AiSafety(unittest.TestCase):
    """P2-F (FR-P2-06, FR-P2-08.4, FR-P2-10.3, FR-P2-10.4): frame freshness/camera health,
    HMAC client theo protocol ts.nonce.raw_body, ROI fail-fast, dead-letter 4xx + event_id."""

    UUID4_RE = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"

    @staticmethod
    def _jpeg_bytes(fill: int = 40) -> bytes:
        import cv2

        frame = np.full((48, 64, 3), fill, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", frame)
        assert ok
        return buf.tobytes()

    @staticmethod
    def _start_stream_server(registry):
        import threading
        from stream_server import ReusableThreadingHTTPServer, make_handler

        shutdown_event = threading.Event()
        server = ReusableThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(registry, target_fps=15.0, shutdown_event=shutdown_event)
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread, shutdown_event

    @staticmethod
    def _stop_stream_server(server, thread, shutdown_event):
        shutdown_event.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)

    @staticmethod
    def _live_reader(camera_code: str, fill: int = 80, age: float = 0.2):
        import time
        from stream_reader import RTSPStreamReader

        reader = RTSPStreamReader(
            rtsp_url="rtsp://admin:%40Admin123@192.168.1.12:554/unused", camera_name=camera_code
        )
        reader._running = True
        reader.grabbed = True
        reader.frame = np.full((48, 64, 3), fill, dtype=np.uint8)
        reader.last_frame_time = time.time() - age
        return reader

    @staticmethod
    def _stream_config(camera_code: str = "CAM_IN_01") -> Dict:
        return {
            camera_code: {
                "gate_type": "in",
                "ip_address": "192.168.1.12",
                "rtsp_url": "rtsp://admin:%40Admin123@192.168.1.12:554/unused",
            }
        }

    @staticmethod
    def _count_rows(db_path: str, table: str) -> int:
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(db_path)) as conn:
            return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    @staticmethod
    def _bare_pipeline(camera_code="CAM_SAFETY_HMAC", api_key="shared-secret-key"):
        p = AlprPipeline.__new__(AlprPipeline)
        p.camera_code = camera_code
        p.api_key = api_key
        return p

    def _make_offline_pipeline(self, tmpdir: str, **kwargs) -> AlprPipeline:
        return AlprPipeline(
            camera_code="CAM_SAFETY_DLQ",
            gate_type="in",
            snapshots_dir=tmpdir,
            send_api=True,
            enable_roi=False,
            offline_queue_db=os.path.join(tmpdir, "safety_dlq.db"),
            **kwargs,
        )

    # ------------------------------------------------------------------
    # FR-P2-06 — frame freshness & camera health (stream_server)
    # ------------------------------------------------------------------
    def test_stream_snapshot_timestamp_etag_headers_and_health_age(self):
        import json
        import time
        import urllib.request
        from stream_server import CameraStreamRegistry

        configs = self._stream_config()
        registry = CameraStreamRegistry(configs)
        reader = self._live_reader("CAM_IN_01", fill=80, age=0.25)
        registry.readers["CAM_IN_01"] = reader

        server, thread, shutdown_event = self._start_stream_server(registry)
        port = server.server_address[1]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                health = json.loads(resp.read().decode("utf-8"))
            cam = health["cameras"]["CAM_IN_01"]
            self.assertIn("last_frame_ts", cam)
            self.assertIn("age_seconds", cam)
            self.assertAlmostEqual(cam["last_frame_ts"], reader.last_frame_time, places=2)
            self.assertGreaterEqual(cam["age_seconds"], 0.2)
            self.assertLess(cam["age_seconds"], 3.0)
            self.assertTrue(cam["is_healthy"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Content-Type"), "image/jpeg")
                ts_header = resp.headers.get("X-Frame-Timestamp")
                etag1 = resp.headers.get("ETag")
                self.assertIsNotNone(ts_header)
                self.assertAlmostEqual(float(ts_header), reader.last_frame_time, places=2)
                self.assertTrue(etag1)
                jpg1 = resp.read()
                self.assertTrue(jpg1.startswith(b"\xff\xd8"))

            # Cùng frame (cùng ETag) -> ETag ổn định; frame mới -> ETag đổi.
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                self.assertEqual(resp.headers.get("ETag"), etag1)
                resp.read()

            reader.frame = np.full((48, 64, 3), 200, dtype=np.uint8)
            reader.last_frame_time = time.time()
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                etag2 = resp.headers.get("ETag")
                self.assertTrue(etag2)
                self.assertNotEqual(etag2, etag1)
                resp.read()
        finally:
            self._stop_stream_server(server, thread, shutdown_event)

    def test_stream_snapshot_and_stream_return_503_when_camera_offline_or_stale(self):
        import json
        import urllib.error
        import urllib.request
        from stream_reader import RTSPStreamReader
        from stream_server import CameraStreamRegistry

        configs = self._stream_config()
        configs["CAM_OUT_01"] = dict(configs["CAM_IN_01"], gate_type="out")
        registry = CameraStreamRegistry(configs)
        offline = RTSPStreamReader(rtsp_url=configs["CAM_IN_01"]["rtsp_url"], camera_name="CAM_IN_01")
        registry.readers["CAM_IN_01"] = offline
        stale = self._live_reader("CAM_OUT_01", fill=120, age=10.0)
        registry.readers["CAM_OUT_01"] = stale

        server, thread, shutdown_event = self._start_stream_server(registry)
        port = server.server_address[1]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                health = json.loads(resp.read().decode("utf-8"))
            off_cam = health["cameras"]["CAM_IN_01"]
            self.assertIsNone(off_cam["last_frame_ts"])
            self.assertIsNone(off_cam["age_seconds"])
            self.assertFalse(off_cam["is_alive"])

            stale_cam = health["cameras"]["CAM_OUT_01"]
            self.assertTrue(stale_cam["is_alive"])
            self.assertFalse(stale_cam["is_healthy"])
            self.assertGreaterEqual(stale_cam["age_seconds"], 5.0)

            for code in ("CAM_IN_01", "CAM_OUT_01"):
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/{code}", timeout=3)
                err = ctx.exception
                self.assertEqual(err.code, 503)
                body = err.read().decode("utf-8", errors="replace")
                self.assertEqual(err.headers.get("Content-Type", "").split(";")[0], "application/json")
                self.assertIn("camera_offline", body)
                err.close()

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/stream/CAM_IN_01", timeout=3)
            self.assertEqual(ctx.exception.code, 503)
            ctx.exception.close()

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_UNKNOWN", timeout=3)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()
        finally:
            self._stop_stream_server(server, thread, shutdown_event)

    def test_http_snapshot_guard_rejects_duplicate_stale_and_missing_timestamp(self):
        import time
        from types import SimpleNamespace
        from alpr_pipeline import _consume_http_snapshot_response

        jpeg = self._jpeg_bytes(40)
        now = time.time()
        resp = SimpleNamespace(
            status_code=200, content=jpeg,
            headers={"ETag": '"e1"', "X-Frame-Timestamp": f"{now:.3f}"},
        )
        frame, frame_ts, etag, state = _consume_http_snapshot_response(resp, None, now=now, max_age_sec=5.0)
        self.assertEqual(state, "ok")
        self.assertIsNotNone(frame)
        self.assertAlmostEqual(frame_ts, now, places=2)
        self.assertEqual(etag, '"e1"')

        # ETag trùng -> bỏ qua dù timestamp mới.
        resp_dup = SimpleNamespace(
            status_code=200, content=jpeg,
            headers={"ETag": '"e1"', "X-Frame-Timestamp": str(now + 0.1)},
        )
        f, ts, et, st = _consume_http_snapshot_response(resp_dup, etag, now=now + 0.1, max_age_sec=5.0)
        self.assertIsNone(f)
        self.assertEqual(st, "duplicate_etag")
        self.assertEqual(et, etag)

        # Quá tuổi (>5s) -> bỏ.
        resp_stale = SimpleNamespace(
            status_code=200, content=jpeg,
            headers={"ETag": '"e2"', "X-Frame-Timestamp": str(now - 6.0)},
        )
        f, ts, et, st = _consume_http_snapshot_response(resp_stale, etag, now=now, max_age_sec=5.0)
        self.assertIsNone(f)
        self.assertEqual(st, "stale_frame")

        # Thiếu timestamp -> bỏ (không thể xác minh độ mới).
        resp_no_ts = SimpleNamespace(status_code=200, content=jpeg, headers={"ETag": '"e3"'})
        f, ts, et, st = _consume_http_snapshot_response(resp_no_ts, etag, now=now, max_age_sec=5.0)
        self.assertIsNone(f)
        self.assertEqual(st, "missing_timestamp")

        # 503 camera offline -> bỏ, giữ last_etag.
        resp_503 = SimpleNamespace(
            status_code=503, content=b'{"error":"camera_offline"}', headers={}
        )
        f, ts, et, st = _consume_http_snapshot_response(resp_503, etag, now=now, max_age_sec=5.0)
        self.assertIsNone(f)
        self.assertEqual(st, "http_503")
        self.assertEqual(et, etag)

    def test_http_live_loop_skips_dup_stale_marks_offline_and_passes_frame_ts(self):
        import time
        import requests
        import alpr_pipeline

        class _StopMainLoop(Exception):
            pass

        class _Resp:
            def __init__(self, status_code=200, content=b"", headers=None):
                self.status_code = status_code
                self.content = content
                self.headers = headers or {}

        class _FakePipeline:
            def __init__(self, responses):
                self._responses = responses
                self.send_api = False
                self.frame_max_age_sec = 5.0
                self.processed = []
                self.offline_marks = 0
                outer = self

                class _Http:
                    def get(self, *args, **kwargs):
                        if not outer._responses:
                            raise _StopMainLoop()
                        item = outer._responses.pop(0)
                        if isinstance(item, Exception):
                            raise item
                        return item

                self._http = _Http()

            def process_frame(self, frame, frame_ts=None):
                self.processed.append(frame_ts)
                return []

            def _note_camera_unavailable(self):
                self.offline_marks += 1

            def _request_proxies(self, url):
                return None

            def stop_offline_flush_worker(self):
                return None

        now = time.time()
        jpeg_a = self._jpeg_bytes(40)
        jpeg_b = self._jpeg_bytes(210)
        responses = [
            _Resp(200, jpeg_a, {"ETag": '"e1"', "X-Frame-Timestamp": f"{now:.3f}"}),
            _Resp(200, jpeg_a, {"ETag": '"e1"', "X-Frame-Timestamp": f"{now + 0.05:.3f}"}),
            _Resp(200, jpeg_a, {"ETag": '"e2"', "X-Frame-Timestamp": f"{now - 10.0:.3f}"}),
            _Resp(200, jpeg_a, {"ETag": '"e3"'}),
            _Resp(503, b'{"error": "camera_offline"}', {}),
            requests.exceptions.ConnectionError("snapshot down"),
            _Resp(200, jpeg_b, {"ETag": '"e4"', "X-Frame-Timestamp": f"{now + 0.1:.3f}"}),
        ]
        fake = _FakePipeline(responses)

        with patch.object(alpr_pipeline, "AlprPipeline", return_value=fake), \
             patch.object(sys, "argv", [
                 "alpr_pipeline.py",
                 "--stream-url", "http://127.0.0.1:9/snapshot/CAM_IN_01",
                 "--no-overlay", "--interval", "0.05",
             ]):
            with self.assertRaises(_StopMainLoop):
                alpr_pipeline.main()

        self.assertEqual(len(fake.processed), 2)
        self.assertAlmostEqual(fake.processed[0], now, places=2)
        self.assertAlmostEqual(fake.processed[1], now + 0.1, places=2)
        self.assertEqual(fake.offline_marks, 2)  # 503 + RequestException

    def test_camera_offline_resets_lane_continuity_and_never_clears_as_empty(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        from roi_zone import GateZoneConfig

        p = AlprPipeline.__new__(AlprPipeline)
        p.camera_code = "CAM_OUT_01"
        p.gate_type = "out"
        p.lane_state_enabled = True
        p.lane_clear_seconds = 3.0
        p.lane_state_url = "http://127.0.0.1:8000/api/v1/camera/lane-state"
        p.zone_config = GateZoneConfig(
            camera_code="CAM_OUT_01",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            clearance_zone=[[0.0, 0.6], [1.0, 0.6], [1.0, 1.0], [0.0, 1.0]],
        )
        p._mock_forced = False
        p.detector = SimpleNamespace(is_mock=False)
        p.ocr_engine = SimpleNamespace(is_mock=False, backend_name="fast_plate_ocr")
        p._lane_state = "unknown"
        p._lane_empty_since = None
        p._lane_last_measure_ts = None
        p._lane_state_post_count = 0
        p._lane_state_error_count = 0
        p._send_lane_state = MagicMock(return_value=True)

        vehicle = [{"bbox": [400, 700, 600, 900], "class_name": "bus_45", "confidence": 0.9}]
        p._update_lane_state(vehicle, 1000, 1000, frame_ts=0.0)
        self.assertEqual(p._lane_state, "occupied")
        p._update_lane_state([], 1000, 1000, frame_ts=0.5)  # bắt đầu clearing
        self.assertEqual(p._lane_state, "clearing")

        # Camera 503/offline: reset continuity, không cộng dồn thời gian offline thành "làn trống".
        p._note_camera_unavailable()
        self.assertEqual(p._lane_state, "unknown")
        self.assertIsNone(p._lane_empty_since)
        for t in (0.7, 1.5, 3.6, 6.0):
            p._update_lane_state([], 1000, 1000, frame_ts=t)
        states = [c.args[0] for c in p._send_lane_state.call_args_list]
        self.assertEqual(states, ["occupied"])
        self.assertNotIn("clear_confirmed", states)

        # Có xe trở lại => máy trạng thái phục hồi bình thường.
        p._update_lane_state(vehicle, 1000, 1000, frame_ts=7.0)
        p._update_lane_state([], 1000, 1000, frame_ts=7.1)
        p._update_lane_state([], 1000, 1000, frame_ts=8.5)
        p._update_lane_state([], 1000, 1000, frame_ts=10.3)
        self.assertEqual(p._send_lane_state.call_args.args[0], "clear_confirmed")

    # ------------------------------------------------------------------
    # FR-P2-08.4 — HMAC client: ts.nonce.raw_body, nonce, per-device key, no static key
    # ------------------------------------------------------------------
    def test_hmac_headers_use_ts_nonce_raw_body_and_no_static_api_key(self):
        import hashlib
        import hmac as hmac_mod
        import json as _json
        import time

        body = _json.dumps({"camera_code": "CAM_SAFETY_HMAC", "detected_plate": "75B12345"})
        with patch.dict(os.environ, {"GATE_DEVICE_KEYS_JSON": "{}"}):
            p = self._bare_pipeline("CAM_SAFETY_HMAC", "shared-secret-key")
            h1 = p._build_auth_headers(body)
            h2 = p._build_auth_headers(body)

        self.assertNotIn("X-Gate-Api-Key", h1)
        self.assertEqual(h1["X-Gate-Device-Code"], "CAM_SAFETY_HMAC")
        self.assertRegex(h1["X-Gate-Nonce"], r"^[0-9a-f]{32}$")
        self.assertNotEqual(h1["X-Gate-Nonce"], h2["X-Gate-Nonce"])
        for h in (h1, h2):
            ts = int(h["X-Gate-Timestamp"])
            self.assertLessEqual(abs(time.time() - ts), 30)
            expected = hmac_mod.new(
                b"shared-secret-key",
                f"{ts}.{h['X-Gate-Nonce']}.{body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            self.assertEqual(h["X-Gate-Signature"], "sha256=" + expected)
        self.assertNotEqual(h1["X-Gate-Signature"], h2["X-Gate-Signature"])

    def test_hmac_headers_prefer_per_device_key_then_shared(self):
        import hashlib
        import hmac as hmac_mod
        import json as _json

        body = _json.dumps({"detected_plate": "75B12345"})
        mapping = {"CAM_DEVICE_KEYED": "device-only-secret-abc", "CAM_OTHER": "device-other-secret"}
        with patch.dict(os.environ, {"GATE_DEVICE_KEYS_JSON": _json.dumps(mapping)}):
            p_dev = self._bare_pipeline("CAM_DEVICE_KEYED", "shared-secret-key")
            h = p_dev._build_auth_headers(body)
            ts = int(h["X-Gate-Timestamp"])
            expected_dev = hmac_mod.new(
                b"device-only-secret-abc",
                f"{ts}.{h['X-Gate-Nonce']}.{body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            self.assertEqual(h["X-Gate-Signature"], "sha256=" + expected_dev)

            # Camera không có trong mapping => dùng shared key.
            p_shared = self._bare_pipeline("CAM_NO_DEVICE_ENTRY", "shared-secret-key")
            h2 = p_shared._build_auth_headers(body)
            ts2 = int(h2["X-Gate-Timestamp"])
            expected_shared = hmac_mod.new(
                b"shared-secret-key",
                f"{ts2}.{h2['X-Gate-Nonce']}.{body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            self.assertEqual(h2["X-Gate-Signature"], "sha256=" + expected_shared)

        # Không truyền api_key => fallback GATE_DEVICE_API_KEY từ env.
        with patch.dict(
            os.environ,
            {"GATE_DEVICE_KEYS_JSON": "{}", "GATE_DEVICE_API_KEY": "env-shared-key-xyz"},
        ):
            p_env = self._bare_pipeline("CAM_ENV_KEY", "")
            h3 = p_env._build_auth_headers(body)
            ts3 = int(h3["X-Gate-Timestamp"])
            expected_env = hmac_mod.new(
                b"env-shared-key-xyz",
                f"{ts3}.{h3['X-Gate-Nonce']}.{body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            self.assertEqual(h3["X-Gate-Signature"], "sha256=" + expected_env)

    # ------------------------------------------------------------------
    # FR-P2-10.3 — ROI fail-fast
    # ------------------------------------------------------------------
    def test_roi_missing_config_fails_fast_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "roi_failfast.db")
            with self.assertRaises(ValueError) as ctx:
                AlprPipeline(
                    camera_code="CAM_NO_ROI_CFG",
                    gate_type="in",
                    snapshots_dir=tmpdir,
                    send_api=False,
                    offline_queue_db=db_path,
                )
            self.assertIn("ROI", str(ctx.exception))
            self.assertFalse(os.path.exists(db_path), "fail-fast phải xảy ra trước khi tạo DB offline")

            with self.assertRaises(ValueError):
                AlprPipeline(
                    camera_code="CAM_NO_ROI_CFG",
                    gate_type="in",
                    snapshots_dir=tmpdir,
                    send_api=False,
                    roi_config_path=os.path.join(tmpdir, "missing_roi.json"),
                    offline_queue_db=db_path,
                )

    def test_roi_disabled_or_invalid_zone_config_fails_fast(self):
        from roi_zone import GateZoneConfig

        with tempfile.TemporaryDirectory() as tmpdir:
            disabled = GateZoneConfig(
                camera_code="CAM_ROI_BAD",
                enabled=False,
                detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]],
                trigger_zone=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]],
            )
            with self.assertRaises(ValueError):
                AlprPipeline(
                    camera_code="CAM_ROI_BAD", gate_type="in", snapshots_dir=tmpdir,
                    send_api=False, zone_config=disabled,
                    offline_queue_db=os.path.join(tmpdir, "roi_disabled.db"),
                )
            invalid = GateZoneConfig(
                camera_code="CAM_ROI_BAD",
                enabled=True,
                detection_roi=[[0.0, 0.0], [1.0, 0.0]],  # < 3 điểm => invalid
                trigger_zone=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]],
            )
            with self.assertRaises(ValueError):
                AlprPipeline(
                    camera_code="CAM_ROI_BAD", gate_type="in", snapshots_dir=tmpdir,
                    send_api=False, zone_config=invalid,
                    offline_queue_db=os.path.join(tmpdir, "roi_invalid.db"),
                )
            empty_trigger = GateZoneConfig(
                camera_code="CAM_ROI_BAD",
                enabled=True,
                detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]],
                trigger_zone=[],
            )
            with self.assertRaises(ValueError):
                AlprPipeline(
                    camera_code="CAM_ROI_BAD", gate_type="in", snapshots_dir=tmpdir,
                    send_api=False, zone_config=empty_trigger,
                    offline_queue_db=os.path.join(tmpdir, "roi_empty_trigger.db"),
                )

    def test_no_roi_explicit_still_runs_without_zone_config(self):
        from alpr_pipeline import build_arg_parser

        args = build_arg_parser().parse_args(["--no-roi", "--mock", "--no-api"])
        self.assertTrue(args.no_roi)
        with tempfile.TemporaryDirectory() as tmpdir:
            p = AlprPipeline(
                camera_code="CAM_ROI_DISABLED", gate_type="in", snapshots_dir=tmpdir,
                send_api=False, enable_roi=False,
                offline_queue_db=os.path.join(tmpdir, "nora.db"),
            )
            self.assertIsNone(p.zone_config)

    # ------------------------------------------------------------------
    # FR-P2-10.4 — event_id + direct 4xx dead-letter
    # ------------------------------------------------------------------
    def test_emitted_event_payload_has_uuid4_event_id(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
                enable_roi=False,
                send_api=False,
                offline_queue_db=os.path.join(tmpdir, "event_id.db"),
            )
            pipeline.detector.is_mock = True
            dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            dummy_frame[144:648, 192:1088] = (0, 0, 220)
            events = pipeline.process_frame(dummy_frame)
            self.assertEqual(len(events), 1)
            self.assertRegex(str(events[0].get("event_id", "")), self.UUID4_RE)

    def test_direct_4xx_writes_dead_letter_with_status_payload_and_event_id(self):
        import json as _json
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_offline_pipeline(tmpdir)
            payload = {
                "camera_code": "CAM_SAFETY_DLQ",
                "gate_type": "in",
                "detected_plate": "75B01234",
                "event_id": "11111111-1111-4111-8111-111111111111",
            }
            with patch.object(
                pipeline._http, "post",
                return_value=MagicMock(status_code=422, text="event_id already taken"),
            ):
                pipeline.send_to_laravel(payload)

            self.assertEqual(self._count_rows(pipeline.offline_queue_db, "offline_camera_events"), 0)
            self.assertEqual(self._count_rows(pipeline.offline_queue_db, "offline_camera_events_dead_letter"), 1)
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                row = conn.execute(
                    "SELECT reason, http_status, error_preview, payload_json, event_id "
                    "FROM offline_camera_events_dead_letter ORDER BY id ASC"
                ).fetchone()
            self.assertEqual(row[0], "http_4xx")
            self.assertEqual(row[1], 422)
            self.assertIn("event_id already taken", row[2])
            stored = _json.loads(row[3])
            self.assertEqual(stored["event_id"], payload["event_id"])
            self.assertEqual(stored["detected_plate"], "75B01234")
            self.assertEqual(row[4], payload["event_id"])

    def test_direct_4xx_assigns_event_id_when_payload_lacks_one(self):
        import json as _json
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            # Truyền api_key tường minh: CI/clean clone không có .env nên GATE_DEVICE_API_KEY rỗng
            # (nếu phụ thuộc env, HMAC headers không được sinh và test sẽ flaky theo môi trường).
            pipeline = self._make_offline_pipeline(tmpdir, api_key="test-dlq-hmac-key")
            payload = {"camera_code": "CAM_SAFETY_DLQ", "gate_type": "in", "detected_plate": "75B01234"}
            captured = {}

            def fake_post(url, data=None, headers=None, **kwargs):
                captured["data"] = data
                captured["headers"] = headers
                return MagicMock(status_code=400, text="Bad Request")

            with patch.object(pipeline._http, "post", side_effect=fake_post):
                pipeline.send_to_laravel(payload)

            sent = _json.loads(captured["data"])
            self.assertRegex(str(sent.get("event_id", "")), self.UUID4_RE)
            self.assertIn("X-Gate-Nonce", captured["headers"])
            self.assertNotIn("X-Gate-Api-Key", captured["headers"])
            with closing(sqlite3.connect(pipeline.offline_queue_db)) as conn:
                row = conn.execute(
                    "SELECT reason, http_status, event_id, payload_json "
                    "FROM offline_camera_events_dead_letter ORDER BY id ASC"
                ).fetchone()
            self.assertEqual(row[0], "http_4xx")
            self.assertEqual(row[1], 400)
            self.assertEqual(row[2], sent["event_id"])
            self.assertEqual(_json.loads(row[3])["event_id"], sent["event_id"])

    def test_5xx_offline_retry_keeps_same_event_id(self):
        import json as _json
        from datetime import datetime

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_offline_pipeline(tmpdir)
            payload = {
                "camera_code": "CAM_SAFETY_DLQ",
                "gate_type": "in",
                "detected_plate": "75B01235",
                "event_id": "22222222-2222-4222-8222-222222222222",
                "event_time": datetime.now().isoformat(),
            }
            with patch.object(pipeline._http, "post", return_value=MagicMock(status_code=500, text="err")):
                pipeline.send_to_laravel(payload)
            self.assertEqual(self._count_rows(pipeline.offline_queue_db, "offline_camera_events"), 1)

            bodies = []

            def fake_post(url, data=None, headers=None, **kwargs):
                bodies.append(data)
                return MagicMock(status_code=200, text="")

            with patch.object(pipeline._http, "post", side_effect=fake_post):
                flushed = pipeline.flush_offline_queue(limit=10)
            self.assertEqual(flushed, 1)
            self.assertEqual(_json.loads(bodies[0])["event_id"], payload["event_id"])

    def test_init_offline_queue_migrates_legacy_dead_letter_event_id_column(self):
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "legacy_dlq.db")
            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute(
                    "CREATE TABLE offline_camera_events_dead_letter ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, payload_json TEXT NOT NULL, "
                    "created_at TEXT, http_status INTEGER, error_preview TEXT, "
                    "reason TEXT NOT NULL, failed_at TEXT NOT NULL)"
                )
                conn.commit()
            p = AlprPipeline.__new__(AlprPipeline)
            p.camera_code = "CAM_LEGACY_DLQ"
            p.offline_queue_db = db_path
            p._init_offline_queue()
            with closing(sqlite3.connect(db_path)) as conn:
                cols = [row[1] for row in conn.execute("PRAGMA table_info(offline_camera_events_dead_letter)")]
            self.assertIn("event_id", cols)



class TestPhase2ConsensusFloorFrameDedup(unittest.TestCase):
    """FR-P2-05 (C-09): sàn tin cậy + chống tính trùng frame + gỡ high_conf_fast_trigger chết."""

    def test_consensus_rejects_two_low_confidence_votes_on_distinct_frames(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        t.record_plate_vote("75H04097", 0.41, "yellow", frame_key="frame-1")
        t.record_plate_vote("75H04097", 0.42, "yellow", frame_key="frame-2")
        self.assertIsNone(t.get_consensus_plate(min_votes=2))

    def test_consensus_emits_two_high_confidence_votes_on_distinct_frames(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        t.add_plate_vote("75H04097", 0.85, "yellow", frame_key="frame-1")
        t.record_plate_vote("75H04097", 0.85, "yellow", frame_key="frame-2")
        consensus = t.get_consensus_plate(min_votes=2)
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus["plate_number"], "75H04097")
        self.assertEqual(consensus["votes"], 2)
        self.assertGreaterEqual(consensus["confidence"], 0.78)

    def test_same_frame_repeated_is_counted_once(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        t.record_plate_vote("75H04097", 0.90, "yellow", frame_key="frame-1")
        t.record_plate_vote("75H04097", 0.91, "yellow", frame_key="frame-1")
        self.assertIsNone(t.get_consensus_plate(min_votes=2))
        t.record_plate_vote("75H04097", 0.88, "yellow", frame_key="frame-2")
        consensus = t.get_consensus_plate(min_votes=2)
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus["votes"], 2)

    def test_consensus_floor_configurable_and_weighted_floor_enforced(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        t.record_plate_vote("75H04097", 0.85, "yellow", frame_key="frame-1")
        t.record_plate_vote("75H04097", 0.85, "yellow", frame_key="frame-2")
        self.assertIsNone(t.get_consensus_plate(min_votes=2, min_avg_conf=0.90))
        self.assertIsNotNone(t.get_consensus_plate(min_votes=2, min_avg_conf=0.80))
        # weighted_score = 0.85 + 0.85 = 1.70 (không có sharpness bonus)
        self.assertIsNone(t.get_consensus_plate(min_votes=2, min_weighted_score=2.5))
        self.assertIsNotNone(t.get_consensus_plate(min_votes=2, min_weighted_score=1.70))

    def test_character_consensus_keeps_confidence_floor_and_frame_dedup(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        for plate, conf, key in (
            ("75C80289", 0.74, "f1"),
            ("25C10289", 0.76, "f2"),
            ("26C10299", 0.74, "f3"),
            ("75C90289", 0.76, "f4"),
        ):
            t.record_plate_vote(plate, conf, "white", frame_key=key)
        # avg 0.75: vượt floor cũ 0.72 nhưng dưới sàn mới 0.78 -> KHÔNG được chốt.
        self.assertIsNone(t.get_consensus_plate(min_votes=2, allow_char_consensus=True))

        t2 = TrackedVehicle(track_id=2, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        for plate, conf, key in (
            ("75C80289", 0.84, "f1"),
            ("25C10289", 0.86, "f2"),
            ("26C10299", 0.84, "f3"),
            ("75C90289", 0.86, "f4"),
        ):
            t2.record_plate_vote(plate, conf, "white", frame_key=key)
        ok = t2.get_consensus_plate(min_votes=2, allow_char_consensus=True)
        self.assertIsNotNone(ok)
        self.assertEqual(ok["plate_number"], "75C10289")

        # Cùng 4 phiếu nhưng chỉ 2 frame khác nhau -> char-consensus cần >=3 frame khác nhau.
        t3 = TrackedVehicle(track_id=3, bbox=[100, 100, 400, 400], class_name="car", confidence=0.9)
        for plate, conf, key in (
            ("75C80289", 0.85, "f1"),
            ("75C80289", 0.85, "f1"),
            ("25C10289", 0.85, "f2"),
            ("25C10289", 0.85, "f2"),
        ):
            t3.record_plate_vote(plate, conf, "white", frame_key=key)
        self.assertIsNone(t3.get_consensus_plate(min_votes=2, allow_char_consensus=True))

    def test_high_conf_fast_trigger_removed_from_roi_model_and_configs(self):
        import json
        from roi_zone import GateZoneConfig

        self.assertNotIn("high_conf_fast_trigger", GateZoneConfig.__dataclass_fields__)
        for filename in ("roi_config.json", "roi_config.demo.json"):
            path = os.path.join(current_dir, filename)
            with open(path, encoding="utf-8") as fh:
                raw = json.load(fh)
            for cam in ("CAM_IN_01", "CAM_OUT_01"):
                self.assertNotIn(
                    "high_conf_fast_trigger",
                    raw[cam],
                    f"{filename}:{cam} vẫn còn field chết high_conf_fast_trigger",
                )

    @staticmethod
    def _dedup_detection():
        v = {
            "bbox": [200, 150, 700, 600],
            "class_name": "minibus_16",
            "confidence": 0.91,
            "crop": np.zeros((450, 500, 3), dtype=np.uint8),
        }
        p = {
            "bbox": [380, 480, 500, 540],
            "confidence": 0.89,
            "crop": np.full((60, 120, 3), 200, dtype=np.uint8),
        }
        return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

    def test_pipeline_duplicate_frame_ts_does_not_count_twice(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_P2_FRAMEDEDUP",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                enable_roi=False,
            )
            pipeline.detector.is_mock = False
            frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            ocr_ok = {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.90}
            with patch.object(pipeline.detector, "detect", return_value=self._dedup_detection()), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(pipeline.process_frame(frame, frame_ts=5.0), [])
                self.assertEqual(pipeline.process_frame(frame, frame_ts=5.0), [])
                evs = pipeline.process_frame(frame, frame_ts=5.2)
            self.assertEqual(len(evs), 1)
            self.assertEqual(evs[0]["detected_plate"], "75H04097")
            self.assertEqual(evs[0]["votes"], 2)

    def test_pipeline_duplicate_frame_content_without_ts_does_not_count_twice(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_P2_FRAMEDEDUP",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                enable_roi=False,
            )
            pipeline.detector.is_mock = False
            frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            ocr_ok = {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.90}
            with patch.object(pipeline.detector, "detect", return_value=self._dedup_detection()), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                self.assertEqual(pipeline.process_frame(frame), [])
                self.assertEqual(pipeline.process_frame(frame), [])
                changed = frame.copy()
                changed[0, 0, 0] = 1
                evs = pipeline.process_frame(changed)
            self.assertEqual(len(evs), 1)
            self.assertEqual(evs[0]["detected_plate"], "75H04097")
            self.assertEqual(evs[0]["votes"], 2)

    def test_single_high_confidence_vote_in_trigger_zone_never_emits(self):
        """Sau khi bỏ high_conf_fast_trigger, 1 phiếu 0.99 vẫn không đủ mở barie."""
        from roi_zone import GateZoneConfig

        zone = GateZoneConfig(
            camera_code="CAM_P2_FAST",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            min_plate_width_ratio=0.02,
            min_plate_height_ratio=0.01,
        )
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        ocr_high = {"plate_number": "75H04097", "plate_color": "yellow", "is_valid": True, "confidence": 0.99}

        def make_det(y2):
            v = {"bbox": [200, y2 - 230, 700, y2], "class_name": "car", "confidence": 0.92,
                 "crop": np.zeros((230, 500, 3), dtype=np.uint8)}
            p = {"bbox": [380, y2 - 90, 500, y2 - 30], "confidence": 0.90,
                 "crop": np.full((60, 120, 3), 210, dtype=np.uint8)}
            return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_P2_FAST",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=2,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=zone,
                unverified_trigger_hits=6,
            )
            pipeline.detector.is_mock = False
            with patch.object(pipeline.detector, "detect", side_effect=[make_det(600), make_det(620)]), \
                 patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_high):
                first = pipeline.process_frame(frame, frame_ts=1.0)
                second = pipeline.process_frame(frame, frame_ts=1.2)
            self.assertEqual(first, [])
            self.assertEqual(len(second), 1)
            self.assertEqual(second[0]["detected_plate"], "75H04097")
            self.assertEqual(second[0]["votes"], 2)


class TestPhase2RetreatAndRemnant(unittest.TestCase):
    """FR-P2-09 (C-13/C-14): retreating theo max_anchor_y; remnant cần overlap/quỹ đạo thật."""

    @staticmethod
    def _zone():
        from roi_zone import GateZoneConfig

        return GateZoneConfig(
            camera_code="CAM_P2_REMNANT",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.5], [1.0, 0.5], [1.0, 1.0], [0.0, 1.0]],
            min_plate_width_ratio=0.02,
            min_plate_height_ratio=0.01,
            require_forward_motion=True,
            reject_retreating=True,
            retreat_margin_ratio=0.06,
            min_forward_ratio=0.03,
        )

    def test_is_retreating_uses_max_anchor_y_after_advance_then_reverse(self):
        t = TrackedVehicle(track_id=1, bbox=[100, 300, 300, 400], class_name="car", confidence=0.9)
        t.update([100, 300, 300, 600], "car", 0.9)
        t.update([100, 300, 300, 520], "car", 0.9)
        self.assertTrue(t.is_retreating(1000, 0.06))
        self.assertTrue(t.is_advancing(1000, 0.025))

        pipeline = AlprPipeline.__new__(AlprPipeline)
        pipeline.zone_config = self._zone()
        self.assertEqual(pipeline._gate_block_reason(t, True, 1000), "retreating")

        t2 = TrackedVehicle(track_id=2, bbox=[100, 300, 300, 400], class_name="car", confidence=0.9)
        t2.update([100, 300, 300, 600], "car", 0.9)
        t2.update([100, 300, 300, 620], "car", 0.9)
        self.assertFalse(t2.is_retreating(1000, 0.06))
        self.assertIsNone(pipeline._gate_block_reason(t2, True, 1000))

    @staticmethod
    def _matched_detection(y2):
        v = {
            "bbox": [200, y2 - 500, 500, y2],
            "class_name": "car",
            "confidence": 0.92,
            "crop": np.zeros((500, 300, 3), dtype=np.uint8),
        }
        p = {
            "bbox": [300, y2 - 60, 380, y2 - 20],
            "confidence": 0.90,
            "crop": np.full((40, 80, 3), 220, dtype=np.uint8),
        }
        return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

    def test_pipeline_blocks_advance_then_reverse_even_with_consensus(self):
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        ocr_ok = {"plate_number": "75H05705", "plate_color": "yellow", "is_valid": True, "confidence": 0.90}
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_P2_RETREAT",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=3,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=self._zone(),
                unverified_trigger_hits=6,
            )
            pipeline.detector.is_mock = False
            with patch.object(
                pipeline.detector,
                "detect",
                side_effect=[
                    self._matched_detection(500),
                    self._matched_detection(700),
                    self._matched_detection(620),
                ],
            ), patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                events = []
                for ts in (1.0, 1.2, 1.4):
                    events.extend(pipeline.process_frame(frame, frame_ts=ts))
            self.assertEqual(events, [])
            track = pipeline.tracker.tracks[0]
            self.assertEqual(track.max_anchor_y, 700.0)
            self.assertTrue(track.is_retreating(1000, 0.06))
            self.assertEqual(pipeline._gate_block_reason(track, True, 1000), "retreating")
            self.assertIsNone(track.emitted_plate)

    def test_pipeline_emits_when_advancing_steadily_with_consensus(self):
        frame = np.zeros((1000, 1000, 3), dtype=np.uint8)
        ocr_ok = {"plate_number": "75H05705", "plate_color": "yellow", "is_valid": True, "confidence": 0.90}
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_P2_RETREAT",
                gate_type="in",
                snapshots_dir=tmpdir,
                min_votes=3,
                min_ocr_conf=0.40,
                send_api=False,
                zone_config=self._zone(),
                unverified_trigger_hits=6,
            )
            pipeline.detector.is_mock = False
            with patch.object(
                pipeline.detector,
                "detect",
                side_effect=[
                    self._matched_detection(500),
                    self._matched_detection(600),
                    self._matched_detection(700),
                ],
            ), patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                events = []
                for ts in (1.0, 1.2, 1.4):
                    events.extend(pipeline.process_frame(frame, frame_ts=ts))
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "75H05705")

    @staticmethod
    def _make_remnant_pipeline(tmpdir: str) -> AlprPipeline:
        return AlprPipeline(
            camera_code="CAM_OUT_01",
            gate_type="out",
            snapshots_dir=tmpdir,
            enable_roi=False,
            zone_config=TestPhase2RetreatAndRemnant._zone(),
            send_api=False,
            min_votes=1,
            min_ocr_conf=0.40,
            unverified_trigger_hits=2,
            stationary_fallback_hits=3,
        )

    @staticmethod
    def _named_detection(frame, vehicle_bbox, plate_bbox):
        v = {"bbox": list(vehicle_bbox), "class_name": "car", "confidence": 0.92,
             "crop": frame[vehicle_bbox[1]:vehicle_bbox[3], vehicle_bbox[0]:vehicle_bbox[2]]}
        p = {"bbox": list(plate_bbox), "confidence": 0.90,
             "crop": frame[plate_bbox[1]:plate_bbox[3], plate_bbox[0]:plate_bbox[2]]}
        return {"vehicles": [v], "plates": [p], "matches": [{"vehicle": v, "plate": p}]}

    @staticmethod
    def _vehicle_only_detection(frame, vehicle_bbox):
        v = {"bbox": list(vehicle_bbox), "class_name": "car", "confidence": 0.92,
             "crop": frame[vehicle_bbox[1]:vehicle_bbox[3], vehicle_bbox[0]:vehicle_bbox[2]]}
        return {"vehicles": [v], "plates": [], "matches": []}

    def test_same_class_tailgater_at_exit_edge_is_not_treated_as_remnant(self):
        frame = np.full((720, 1280, 3), 120, dtype=np.uint8)
        ocr_ok = {"plate_number": "75H05705", "plate_color": "white", "is_valid": True, "confidence": 0.95}
        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = self._make_remnant_pipeline(tmpdir)
            pipeline.detector.is_mock = False
            # Xe trước (class car) chốt biển tại t=100.4.
            with patch.object(
                pipeline.detector,
                "detect",
                side_effect=[
                    self._named_detection(frame, [180, 150, 480, 380], [280, 300, 380, 345]),
                    self._named_detection(frame, [180, 150, 480, 430], [280, 300, 380, 345]),
                ],
            ), patch.object(pipeline.ocr_engine, "recognize", return_value=ocr_ok):
                named_events = []
                named_events.extend(pipeline.process_frame(frame, frame_ts=100.0))
                named_events.extend(pipeline.process_frame(frame, frame_ts=100.4))
            self.assertEqual([ev["detected_plate"] for ev in named_events], ["75H05705"])
            self.assertAlmostEqual(pipeline._last_named_emit_ts, 100.4)

            # Xe bám đuôi CÙNG CLASS car tiến vào từ mép phải, KHÔNG overlap track đã chốt.
            tail_bboxes = [(1138, 87, 1279, 443), (1090, 110, 1279, 470), (1050, 120, 1279, 500)]
            events = []
            for idx, bbox in enumerate(tail_bboxes):
                det = self._vehicle_only_detection(frame, bbox)
                with patch.object(pipeline.detector, "detect", return_value=det):
                    events.extend(pipeline.process_frame(frame, frame_ts=102.0 + idx * 0.2))
            tail_track = next(t for t in pipeline.tracker.tracks if t.track_id != 1)
            self.assertEqual(tail_track.class_name, "car")
            self.assertFalse(
                pipeline._is_departing_exit_remnant(tail_track, tail_track.bbox, 1280, 720, 102.0),
                "Tailgater cùng class không overlap/quỹ đạo thì không được coi là tàn dư",
            )
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["detected_plate"], "UNVERIFIED")
            self.assertEqual(events[0]["vehicle_type"], "car")

            # Đối chứng: track tàn dư thật (sát cạnh track đã chốt + hướng ra mép) vẫn bị chặn.
            remnant_like = TrackedVehicle(track_id=99, bbox=[534, 80, 1265, 640], class_name="car", confidence=0.9)
            self.assertTrue(
                pipeline._is_departing_exit_remnant(remnant_like, remnant_like.bbox, 1280, 720, 102.0)
            )

class TestLanePresenceStateMachine(unittest.TestCase):
    """Trang thai hien dien lan trong (camera) -> tin hieu clear_confirmed sau 3s."""

    def _make_pipeline(self):
        from types import SimpleNamespace
        from roi_zone import GateZoneConfig

        p = AlprPipeline.__new__(AlprPipeline)
        p.camera_code = "CAM_OUT_01"
        p.gate_type = "out"
        p.lane_state_enabled = True
        p.lane_clear_seconds = 3.0
        p.lane_state_url = "http://127.0.0.1:8000/api/v1/camera/lane-state"
        p.zone_config = GateZoneConfig(
            camera_code="CAM_OUT_01",
            enabled=True,
            detection_roi=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            trigger_zone=[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            clearance_zone=[[0.0, 0.6], [1.0, 0.6], [1.0, 1.0], [0.0, 1.0]],
        )
        p._mock_forced = False
        p.detector = SimpleNamespace(is_mock=False)
        p.ocr_engine = SimpleNamespace(is_mock=False, backend_name="fast_plate_ocr")
        p._lane_state = "unknown"
        p._lane_empty_since = None
        p._lane_last_measure_ts = None
        p._lane_state_post_count = 0
        p._lane_state_error_count = 0
        p._send_lane_state = MagicMock(return_value=True)
        return p

    @staticmethod
    def _vehicle_in_zone():
        return [{"bbox": [400, 700, 600, 900], "class_name": "bus_45", "confidence": 0.9}]

    @staticmethod
    def _vehicle_far_before_gate():
        return [{"bbox": [400, 100, 600, 400], "class_name": "bus_45", "confidence": 0.9}]

    def test_clear_confirmed_only_after_three_seconds_continuous_empty(self):
        p = self._make_pipeline()
        p._update_lane_state([], 1000, 1000, frame_ts=0.0)  # unknown -> không kết luận
        self.assertEqual(p._send_lane_state.call_count, 0)

        p._update_lane_state(self._vehicle_in_zone(), 1000, 1000, frame_ts=0.5)
        self.assertEqual(p._send_lane_state.call_args.args[0], "occupied")

        p._update_lane_state([], 1000, 1000, frame_ts=0.7)
        p._update_lane_state([], 1000, 1000, frame_ts=2.0)
        p._update_lane_state([], 1000, 1000, frame_ts=3.6)  # 2.9s
        self.assertEqual(p._send_lane_state.call_count, 1)

        p._update_lane_state([], 1000, 1000, frame_ts=3.8)  # 3.1s
        self.assertEqual(p._send_lane_state.call_count, 2)
        self.assertEqual(p._send_lane_state.call_args.args[0], "clear_confirmed")
        self.assertGreaterEqual(p._send_lane_state.call_args.kwargs["clear_seconds"], 3.0)
        self.assertIsNotNone(p._send_lane_state.call_args.kwargs["empty_since_epoch"])

    def test_new_vehicle_resets_empty_timer(self):
        p = self._make_pipeline()
        p._update_lane_state(self._vehicle_in_zone(), 1000, 1000, frame_ts=0.0)
        p._update_lane_state([], 1000, 1000, frame_ts=0.1)
        p._update_lane_state([], 1000, 1000, frame_ts=2.9)
        p._update_lane_state(self._vehicle_in_zone(), 1000, 1000, frame_ts=3.0)
        p._update_lane_state([], 1000, 1000, frame_ts=3.1)
        p._update_lane_state([], 1000, 1000, frame_ts=4.6)  # giữ nhịp frame < gap_limit
        p._update_lane_state([], 1000, 1000, frame_ts=6.2)  # 3.1s sau khi trống lại
        states = [c.args[0] for c in p._send_lane_state.call_args_list]
        self.assertEqual(states, ["occupied", "occupied", "clear_confirmed"])

    def test_frame_gap_never_accrues_clear_time(self):
        p = self._make_pipeline()
        p._update_lane_state(self._vehicle_in_zone(), 1000, 1000, frame_ts=0.0)
        # Camera treo 4.5s; lần kế tiếp không xe -> phải reset về unknown, không clear.
        p._update_lane_state([], 1000, 1000, frame_ts=4.5)
        p._update_lane_state([], 1000, 1000, frame_ts=5.0)
        p._update_lane_state([], 1000, 1000, frame_ts=8.0)
        self.assertEqual(p._send_lane_state.call_count, 1)
        self.assertEqual(p._lane_state, "unknown")

    def test_empty_from_startup_without_vehicle_never_confirms_clear(self):
        p = self._make_pipeline()
        for t in (0.0, 1.0, 2.0, 4.0, 10.0):
            p._update_lane_state([], 1000, 1000, frame_ts=t)
        self.assertEqual(p._send_lane_state.call_count, 0)
        self.assertEqual(p._lane_state, "unknown")

    def test_vehicle_outside_clearance_zone_is_not_presence(self):
        p = self._make_pipeline()
        # Xe còn ở xa, ngoài vùng clearance_zone (y < 0.6) -> không tính là còn trong làn.
        p._update_lane_state(self._vehicle_far_before_gate(), 1000, 1000, frame_ts=0.0)
        self.assertEqual(p._send_lane_state.call_count, 0)

    def test_disabled_lane_state_does_nothing(self):
        p = self._make_pipeline()
        p.lane_state_enabled = False
        p._update_lane_state(self._vehicle_in_zone(), 1000, 1000, frame_ts=0.0)
        self.assertEqual(p._send_lane_state.call_count, 0)
        self.assertEqual(p._lane_state, "unknown")

    def test_send_lane_state_posts_signed_json_to_lane_state_url(self):
        import json as _json
        p = self._make_pipeline()
        p.lane_state_url = "http://127.0.0.1:8000/api/v1/camera/lane-state"
        p.api_key = "test-device-key"
        p._http = MagicMock()
        p._http.post.return_value = MagicMock(status_code=202)
        p._lane_state_post_count = 0
        p._lane_state_error_count = 0
        # Bo stub tren instance de goi phuong thuc that cua class.
        del p._send_lane_state
        ok = p._send_lane_state(
            "clear_confirmed",
            1000.0,
            empty_since_epoch=996.8,
            clear_seconds=3.2,
        )
        self.assertTrue(ok)
        args, kwargs = p._http.post.call_args
        self.assertEqual(args[0], p.lane_state_url)
        sent = _json.loads(kwargs["data"])
        self.assertEqual(sent["state"], "clear_confirmed")
        self.assertEqual(sent["gate_type"], "out")
        self.assertEqual(sent["camera_code"], "CAM_OUT_01")
        self.assertAlmostEqual(sent["clear_seconds"], 3.2)
        self.assertIn("X-Gate-Signature", kwargs["headers"])
        self.assertIn("X-Gate-Nonce", kwargs["headers"])
        self.assertNotIn("X-Gate-Api-Key", kwargs["headers"])

    def test_clearance_zone_config_for_cam_out_is_loaded_and_used(self):
        from roi_zone import load_camera_zone
        cfg = load_camera_zone("CAM_OUT_01")
        self.assertIsNotNone(cfg)
        self.assertTrue(cfg.clearance_zone)
        # Vung clearance ban dau = detection_roi (toan bo long duong); xe trong ROI la con xe.
        self.assertTrue(cfg.is_vehicle_in_clearance_zone([400, 700, 600, 900], 1000, 1000))
        self.assertTrue(cfg.is_vehicle_in_clearance_zone([400, 100, 600, 400], 1000, 1000))
        self.assertFalse(cfg.is_vehicle_in_clearance_zone([0, 0, 20, 20], 1000, 1000))


class TestPhase3HoldoutAccuracyRegression(unittest.TestCase):
    """FR-P6-02.4 — khóa số holdout Phase 3: raw JSON + ngưỡng + SHA weights.

    Chỉ đọc bằng chứng đã công bố (không chạy model, không cần thiết bị).
    Nếu ai hạ metric/đổi protocol/đổi weights mà không cập nhật bằng chứng,
    test này đỏ ngay.
    """

    ROOT = os.path.dirname(current_dir)
    RAW_JSON = os.path.join(ROOT, "scripts", "ai_experiments", "results", "phase3", "holdout_best_hue_gate_onnx.json")
    EVIDENCE_JSON = os.path.join(ROOT, "scripts", "ai_experiments", "results", "phase3", "evidence_summary.json")
    ONNX_PATH = os.path.join(current_dir, "weights", "best_hue_gate.onnx")

    MIN_MAP50 = 0.93
    MIN_RECALL = 0.93
    EXPECTED_ONNX_SHA = "9a0b63dbb1978b52c6b7dbeebd46e2f53e985099c7b1306efb25ba6a4ae598f5"

    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(cls.RAW_JSON):
            raise AssertionError(
                "Thiếu raw JSON holdout phase 3: %s — bằng chứng accuracy phải được commit trong repo." % cls.RAW_JSON
            )

    def _raw(self):
        import json as _json
        with open(self.RAW_JSON, encoding="utf-8") as fh:
            return _json.load(fh)

    def test_holdout_metrics_meet_published_floor(self):
        metrics = self._raw()["metrics"]
        self.assertGreaterEqual(
            metrics["map50"], self.MIN_MAP50,
            msg="mAP@0.5 holdout tụt dưới ngưỡng công bố 0.93: %r" % metrics["map50"],
        )
        self.assertGreaterEqual(
            metrics["recall"], self.MIN_RECALL,
            msg="Recall holdout tụt dưới ngưỡng công bố 0.93: %r" % metrics["recall"],
        )
        # precision/mAP50-95 cũng phải là số thật dương, không placeholder.
        self.assertGreater(metrics["precision"], 0.0)
        self.assertGreater(metrics["map50_95"], 0.0)
        for name in ("precision", "recall", "map50", "map50_95"):
            self.assertIsInstance(metrics[name], (int, float))

    def test_weights_sha_matches_raw_json_and_disk(self):
        import hashlib
        raw = self._raw()
        self.assertTrue(
            os.path.isfile(self.ONNX_PATH),
            "Thiếu weights %s — chạy `git lfs pull` (CI đã bật lfs:true)." % self.ONNX_PATH,
        )
        with open(self.ONNX_PATH, "rb") as fh:
            disk_sha = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(raw["weights_sha256"], self.EXPECTED_ONNX_SHA)
        self.assertEqual(disk_sha, raw["weights_sha256"], "SHA weights trên đĩa lệch raw JSON holdout")
        self.assertEqual(disk_sha, self.EXPECTED_ONNX_SHA)
        self.assertTrue(str(raw["weights"]).replace("\\", "/").endswith("ai_service/weights/best_hue_gate.onnx"))

    def test_holdout_protocol_is_locked_to_eval_only_night_holdout(self):
        raw = self._raw()
        self.assertEqual(raw["split"], "val")
        self.assertEqual(raw["conf"], 0.45)
        self.assertEqual(raw["iou"], 0.5)
        self.assertEqual(raw["classes"], {"0": "license_plate"})
        self.assertEqual(raw["samples"]["images"], 47)
        self.assertEqual(raw["samples"]["labels"], 47)
        self.assertTrue(str(raw["dataset"]).replace("\\", "/").endswith("yolo_plate_crop_night_holdout/data.yaml"))
        self.assertIn("timestamp", raw)

    def test_evidence_summary_consistent_with_raw_holdout(self):
        import json as _json
        raw = self._raw()
        with open(self.EVIDENCE_JSON, encoding="utf-8") as fh:
            summary = _json.load(fh)
        onnx = summary["holdout"]["onnx"]
        self.assertTrue(summary["ok"])
        self.assertEqual(onnx["weights_sha256"], raw["weights_sha256"])
        self.assertEqual(onnx["metrics"]["map50"], raw["metrics"]["map50"])
        self.assertEqual(onnx["metrics"]["recall"], raw["metrics"]["recall"])
        self.assertEqual(onnx["samples"], raw["samples"]["images"])
        self.assertTrue(onnx["match_expected"])


if __name__ == "__main__":
    unittest.main()
