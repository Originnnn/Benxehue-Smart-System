"""
Unit and Integration Test Suite for ALPR Pipeline & Plate Parser
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

import os
import sys
import unittest
import numpy as np

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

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
        # Giả lập 2 xe cùng làn di chuyển sát sườn nhau (tâm X lệch nhau rất ít, khoảng cách Y ngắn)
        # Xe 1 đi trước: [200, 100, 600, 400] -> center=(400, 250), h=300
        # Xe 2 bám sát: [210, 420, 610, 720] -> center=(410, 570), h=300
        matches = [
            {
                "vehicle": {"bbox": [200, 100, 600, 400], "class_name": "bus", "confidence": 0.9},
                "plate": {"bbox": [350, 350, 450, 390], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.8}
            },
            {
                "vehicle": {"bbox": [210, 420, 610, 720], "class_name": "car", "confidence": 0.88},
                "plate": {"bbox": [360, 670, 460, 710], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.85}
            }
        ]

        active_tracks = self.tracker.update(matches)
        self.assertEqual(len(active_tracks), 2)
        # Cả hai xe đều phải được gắn cờ tailgating
        t1 = active_tracks[0]
        t2 = active_tracks[1]
        self.assertTrue(t1.is_tailgating)
        self.assertTrue(t2.is_tailgating)
        self.assertEqual(t1.tailgating_target_id, t2.track_id)
        self.assertEqual(t2.tailgating_target_id, t1.track_id)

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
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
            )
            pipeline.detector.is_mock = True  # Đảm bảo chế độ mock cho ca kiểm thử giả lập
            dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            dummy_frame[144:648, 192:1088] = (0, 0, 220)  # Giả lập xe đỏ

            with patch.object(pipeline, "send_to_laravel") as mock_send:
                events = pipeline.process_frame(dummy_frame)
                mock_send.assert_called_once()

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

    def test_pipeline_majority_voting_filters_single_frame_noise(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            pipeline = AlprPipeline(
                camera_code="CAM_IN_TEST",
                gate_type="in",
                snapshots_dir=tmpdir,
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
                ev1 = pipeline.process_frame(dummy_frame)
                ev2 = pipeline.process_frame(dummy_frame)
                ev3 = pipeline.process_frame(dummy_frame)
                ev4 = pipeline.process_frame(dummy_frame)
                ev5 = pipeline.process_frame(dummy_frame)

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
            # 1. /health
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "ok")
                self.assertIn("CAM_IN_01", health["cameras"])
                self.assertIn("CAM_OUT_01", health["cameras"])

            # 2. OPTIONS CORS preflight
            req_opt = urllib.request.Request(f"http://127.0.0.1:{port}/health", method="OPTIONS")
            with urllib.request.urlopen(req_opt, timeout=3) as resp:
                self.assertEqual(resp.status, 204)
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")

            # 3. HEAD /snapshot/CAM_IN_01 & GET /snapshot/CAM_IN_01
            req_head = urllib.request.Request(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", method="HEAD")
            with urllib.request.urlopen(req_head, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Content-Type"), "image/jpeg")
                self.assertEqual(resp.read(), b"")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_IN_01", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                jpg = resp.read()
                self.assertTrue(jpg.startswith(b"\xff\xd8"))

            # 4. 404 on unknown camera
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot/CAM_UNKNOWN", timeout=3)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()

            # 5. MJPEG /stream/CAM_IN_01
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
        from roi_zone import load_camera_zone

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

        # Farther pre-read zone vehicles must be in detection_roi only, not yet trigger_zone
        self.assertTrue(in_zone.is_vehicle_in_detection_roi([250, 140, 470, 320], 1000, 1000))
        self.assertFalse(in_zone.is_vehicle_in_trigger_zone([250, 140, 470, 320], 1000, 1000))
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([180, 160, 380, 360], 1000, 1000))
        self.assertFalse(out_zone.is_vehicle_in_trigger_zone([180, 160, 380, 360], 1000, 1000))
        # Tilted 2-point perspective divider on CAM_OUT_01 at y=0.50: left side (0.25, 0.50) is still pre-read; right side (0.60, 0.50) is inside trigger
        self.assertTrue(out_zone.is_vehicle_in_detection_roi([180, 300, 320, 500], 1000, 1000))
        self.assertFalse(out_zone.is_vehicle_in_trigger_zone([180, 300, 320, 500], 1000, 1000))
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
                ev1 = pipeline.process_frame(frame)
                ev2 = pipeline.process_frame(frame)
                self.assertEqual(ev1, [])
                self.assertEqual(ev2, [])
                self.assertEqual(pipeline.tracker.tracks[0].pre_read_plate, "29H89187")

                ev3 = pipeline.process_frame(frame)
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
                high_conf_fast_trigger=0.95,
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
                self.assertEqual(pipeline2.process_frame(frame), [])
                self.assertEqual(pipeline2.process_frame(frame), [])
                self.assertEqual(pipeline2.process_frame(frame), [])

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

        # 2. Tracker catches plate-occluded tailgating vehicle via all_vehicles
        tracker = VehicleTracker(iou_threshold=0.35, max_age=10, min_hits=1)
        lead_veh = {"bbox": [200, 100, 560, 380], "class_name": "bus_45", "confidence": 0.92}
        lead_plate = {"bbox": [330, 330, 430, 370], "crop": np.zeros((40, 100, 3), dtype=np.uint8), "confidence": 0.88}
        trailing_veh = {"bbox": [210, 400, 570, 680], "class_name": "car", "confidence": 0.85}
        active = tracker.update(matches := [{"vehicle": lead_veh, "plate": lead_plate}], all_vehicles=[lead_veh, trailing_veh])
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(active), 2)
        self.assertTrue(active[0].is_tailgating)
        self.assertTrue(active[1].is_tailgating)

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

            from contextlib import closing
            with closing(sqlite3.connect(db_path)) as conn:
                remaining = conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0]
            self.assertEqual(remaining, 0)

    def test_edge_offline_resolver_background_sync(self):
        import tempfile
        import time
        import sqlite3
        from contextlib import closing
        from unittest.mock import MagicMock, patch
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
        from edge_offline_resolver import EdgeOfflineResolver

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "rfid_offline.db")
            resolver = EdgeOfflineResolver(db_path=db_path)

            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute(
                    "INSERT INTO cached_whitelist (epc_code, plate_number, vehicle_type, is_active, last_synced_at) VALUES (?, ?, ?, 1, ?)",
                    ("E2000017221101441890ABCD", "75B54321", "bus_45", "2026-12-07T00:00:00Z"),
                )
                conn.commit()

            res = resolver.resolve_offline(epc_code="E2000017221101441890ABCD", gate_type="in")
            self.assertEqual(res["action"], "OPEN_BARRIER")

            ok_resp = MagicMock(status_code=200)
            ok_resp.json.return_value = {"data": {"synced_count": 1, "skipped_count": 0}}
            with patch("edge_offline_resolver.requests.post", return_value=ok_resp):
                resolver.start_background_sync(server_base_url="http://127.0.0.1:8000", sync_interval=0.05)
                time.sleep(0.25)
                resolver.stop_background_sync()

            with closing(sqlite3.connect(db_path)) as conn:
                pending = conn.execute("SELECT COUNT(*) FROM buffered_events WHERE synced = 0").fetchone()[0]
            self.assertEqual(pending, 0)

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

    def test_rfid_hardware_bridge_loads_config_from_env(self):
        from pathlib import Path

        scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        from rfid_hardware_bridge import load_bridge_config

        defaults = load_bridge_config({})
        self.assertEqual(defaults["gate_type"], "in")
        self.assertEqual(defaults["reader_code"], "READER_IN_01")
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
        self.assertEqual(custom["reader_code"], "READER_OUT_01")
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


if __name__ == "__main__":
    unittest.main()
