"""
End-to-End ALPR Pipeline for Smart Bus Station Gate
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

import argparse
import base64
from contextlib import closing
from datetime import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import threading
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse
import numpy as np
import requests

# Đảm bảo import được module từ thư mục gốc dự án
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from ai_service.detector import VehicleAndPlateDetector
    from ai_service.ocr_engine import PlateOcrEngine
    from ai_service.color_classifier import VehicleColorClassifier
    from ai_service.plate_parser import PlateParser
    from ai_service.tracker import TrackedVehicle, VehicleTracker
    from ai_service.roi_zone import GateZoneConfig, load_camera_zone
except ImportError:
    from detector import VehicleAndPlateDetector
    from ocr_engine import PlateOcrEngine
    from color_classifier import VehicleColorClassifier
    from plate_parser import PlateParser
    from tracker import TrackedVehicle, VehicleTracker
    from roi_zone import GateZoneConfig, load_camera_zone


def default_snapshots_dir() -> str:
    """Ưu tiên kiosk_rental/public/snapshots để Laravel Gate Monitor hiển thị ảnh trực tiếp."""
    public_dir = Path(__file__).resolve().parent.parent / "kiosk_rental" / "public"
    if public_dir.is_dir():
        return str(public_dir / "snapshots")
    return "snapshots"


def load_dotenv_value(key: str, env_path: Optional[Path] = None) -> str:
    """Đọc fallback biến cấu hình từ kiosk_rental/.env khi OS env chưa truyền."""
    target = env_path or (Path(__file__).resolve().parent.parent / "kiosk_rental" / ".env")
    if not target.is_file():
        return ""
    try:
        for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() != key:
                continue
            val = v.strip()
            if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
                val = val[1:-1]
            return val.strip()
    except OSError:
        return ""
    return ""


class AlprPipeline:
    """
    Pipeline ALPR hoàn chỉnh 3 tầng kết hợp nhận diện phương tiện và trích xuất dữ liệu:
    Tầng 1: Phát hiện xe và biển số (YOLOv8)
    Tầng 2: Nắn thẳng phối cảnh + Tăng tương phản CLAHE + Nhận diện OCR
    Tầng 3: Sửa lỗi quang học (Optical Correction) + Nhận diện màu sơn xe + Gửi API về Laravel
    """

    def __init__(
        self,
        camera_code: str = "CAM_IN_01",
        gate_type: str = "in",
        api_url: str = "http://127.0.0.1:8000/api/v1/camera/event",
        snapshots_dir: Optional[str] = None,
        dedup_seconds: float = 20.0,
        min_votes: int = 2,
        min_ocr_conf: float = 0.40,
        send_api: bool = True,
        overlay_url: Optional[str] = None,
        roi_config_path: Optional[str] = None,
        enable_roi: bool = True,
        zone_config: Optional[GateZoneConfig] = None,
        api_key: Optional[str] = None,
        device: str = "auto",
        offline_queue_db: Optional[str] = None,
        unverified_trigger_hits: int = 6,
    ):
        self.camera_code = camera_code
        self.gate_type = gate_type
        self.api_url = api_url
        self.snapshots_dir = snapshots_dir or default_snapshots_dir()
        self.dedup_seconds = dedup_seconds
        self.min_votes = min_votes
        self.min_ocr_conf = min_ocr_conf
        self.unverified_trigger_hits = max(0, int(unverified_trigger_hits))
        self.send_api = send_api
        self.overlay_url = overlay_url
        if api_key is not None:
            self.api_key = api_key.strip()
        else:
            self.api_key = (os.getenv("GATE_DEVICE_API_KEY", "").strip() or load_dotenv_value("GATE_DEVICE_API_KEY"))
        self.device = device
        self._had_last_overlay = False
        self._http = requests.Session()
        if zone_config is not None:
            self.zone_config = zone_config
        elif enable_roi:
            self.zone_config = load_camera_zone(camera_code, roi_config_path)
        else:
            self.zone_config = None

        os.makedirs(self.snapshots_dir, exist_ok=True)
        safe_cam = re.sub(r"[^A-Za-z0-9_-]+", "_", (camera_code or "cam").strip().lower()) or "cam"
        self.offline_queue_db = offline_queue_db or os.path.join(self.snapshots_dir, f"edge_offline_alpr_{safe_cam}.db")
        self._offline_lock = threading.Lock()
        self._flush_stop_event = None
        self._flush_thread = None
        self._init_offline_queue()

        print("[ALPR] Khoi tao Detector...")
        self.detector = VehicleAndPlateDetector(device=self.device)
        print(
            f"[ALPR] Detector san sang (Backend={self.detector.backend}, "
            f"Device={self.detector.device_label} [{self.detector.execution_provider}], Mock={self.detector.is_mock})"
        )

        print("[ALPR] Khoi tao OCR Engine...")
        self.ocr_engine = PlateOcrEngine(device=self.device)
        print(
            f"[ALPR] OCR Engine san sang (Backend={self.ocr_engine.backend_name}, "
            f"Device={self.ocr_engine.device_label} [{self.ocr_engine.active_provider}])"
        )

        print("[ALPR] Khoi tao Vehicle Color Classifier...")
        self.color_classifier = VehicleColorClassifier()

        print("[ALPR] Khoi tao Vehicle Multi-Object Tracker & Tailgating Engine...")
        self.tracker = VehicleTracker(iou_threshold=0.35, max_age=15, min_hits=1)

        # Cache chống gửi trùng sự kiện gần nhau (plate -> last_sent_time, track_id -> last_sent_time)
        self.recent_events = {}
        self.recent_track_ids = {}

    @staticmethod
    def _is_local_url(url: Optional[str]) -> bool:
        if not url:
            return False
        host = (urlparse(url).hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1")

    def _request_proxies(self, url: Optional[str]) -> Optional[Dict[str, Optional[str]]]:
        return {"http": None, "https": None} if self._is_local_url(url) else None

    @staticmethod
    def _format_display_plate(norm_plate: str) -> str:
        if len(norm_plate) >= 8:
            return f"{norm_plate[:-5]}-{norm_plate[-5:-2]}.{norm_plate[-2:]}"
        if len(norm_plate) == 7:
            return f"{norm_plate[:-4]}-{norm_plate[-4:]}"
        return norm_plate

    def _gate_block_reason(self, track, in_trigger: bool, frame_h: int) -> Optional[str]:
        """Xác định lý do chưa cho phép mở barie: 'retreating', 'pre_read', 'stationary' hoặc None nếu đạt chuẩn."""
        if self.zone_config is None or not self.zone_config.enabled:
            return None
        if (
            self.zone_config.reject_retreating
            and track is not None
            and track.is_retreating(frame_h, self.zone_config.retreat_margin_ratio)
        ):
            return "retreating"
        if not in_trigger:
            return "pre_read"
        if (
            self.zone_config.require_forward_motion
            and track is not None
            and not track.is_advancing(frame_h, self.zone_config.min_forward_ratio)
        ):
            return "stationary"
        return None

    @staticmethod
    def _format_block_overlay(reason: str, disp: str) -> Tuple[str, str, int, str]:
        """Trả về (stage, plate_label, banner_priority, banner_text) tương ứng trạng thái chờ barie."""
        if reason == "retreating":
            return ("retreating", f"{disp} | DANG LUI / KHONG MO", 2, f"CANH BAO: {disp} DANG LUI / KHONG MO")
        if reason == "pre_read":
            return ("pre_read", f"{disp} | DOC SOM - SAN SANG MO", 3, f"PRE-READ SOM: {disp} -> CHO VAO VUNG MO")
        return ("voting", f"{disp} | CHO TIEN TOI BARIE", 2, f"CHO XE TIEN VAO LAN: {disp}")

    def push_live_overlay(
        self,
        frame_shape: tuple,
        detection: Dict,
        plate_overlay_map: Dict,
        extra_plates: Optional[List[Dict]] = None,
        status_banner: Optional[str] = None,
        status_stage: str = "voting",
    ) -> None:
        """Đẩy tọa độ detect AI thật của frame hiện tại lên Stream Server để vẽ live lên Web."""
        if not self.overlay_url:
            return
        vehicles_raw = detection.get("vehicles", [])
        plates_raw = detection.get("plates", [])
        has_zones = bool(self.zone_config and self.zone_config.enabled)
        if not vehicles_raw and not plates_raw and not extra_plates and not status_banner and not self._had_last_overlay and not has_zones:
            return

        ov_vehicles = []
        for v in vehicles_raw:
            matched_t = None
            for t in self.tracker.tracks:
                if t.time_since_update == 0 and self.tracker.compute_iou(t.bbox, v["bbox"]) >= 0.25:
                    matched_t = t
                    break
            lbl = f"{v['class_name']} ({float(v['confidence']):.2f})"
            if matched_t is not None:
                lbl = f"Track #{matched_t.track_id} | {lbl}"
            ov_vehicles.append({"bbox": [int(x) for x in v["bbox"]], "label": lbl})

        ov_plates = []
        for p in plates_raw:
            meta = plate_overlay_map.get(
                id(p),
                {"label": f"DANG QUET ({float(p['confidence']):.2f})", "locked": False, "stage": "voting"},
            )
            ov_plates.append({
                "bbox": [int(x) for x in p["bbox"]],
                "label": meta["label"],
                "locked": bool(meta["locked"]),
                "stage": meta.get("stage", "locked" if meta["locked"] else "voting"),
            })
        if extra_plates:
            ov_plates.extend(extra_plates)

        self._had_last_overlay = bool(ov_vehicles or ov_plates or has_zones)
        payload = {
            "src_h": int(frame_shape[0]),
            "src_w": int(frame_shape[1]),
            "ttl": 0.9,
            "vehicles": ov_vehicles,
            "plates": ov_plates,
        }
        if status_banner:
            payload["status_banner"] = status_banner
            payload["status_stage"] = status_stage
        if has_zones and self.zone_config is not None:
            payload["zones"] = self.zone_config.to_overlay_dict()
        try:
            self._http.post(
                self.overlay_url,
                json=payload,
                timeout=0.35,
                proxies=self._request_proxies(self.overlay_url),
            )
        except requests.exceptions.RequestException:
            pass

    @staticmethod
    def normalize_snapshot_path(raw_path: str) -> str:
        """Chuẩn hóa đường dẫn snapshot tương thích Laravel public_path() nếu lưu trong public/."""
        norm = str(raw_path).replace("\\", "/")
        if "/public/" in norm:
            return norm.split("/public/", 1)[1].lstrip("/")
        if norm.startswith("public/"):
            return norm.split("public/", 1)[1].lstrip("/")
        return norm

    OPTICAL_CONFUSION_GROUPS = (
        frozenset("0ODQCU"),
        frozenset("1ILJ"),
        frozenset("2Z"),
        frozenset("3E"),
        frozenset("4A"),
        frozenset("5SF"),
        frozenset("6G"),
        frozenset("7TY"),
        frozenset("8B"),
        frozenset("9P"),
    )

    @classmethod
    def _is_optical_confusion_match(cls, a: str, b: str) -> bool:
        """Kiểm tra 2 biển số cùng độ dài chỉ khác nhau tối đa 1 ký tự thuộc cặp nhầm lẫn quang học OCR."""
        if a == b:
            return True
        if not a or not b or len(a) != len(b):
            return False
        diffs = [(ca, cb) for ca, cb in zip(a, b) if ca != cb]
        if len(diffs) != 1:
            return False
        ca, cb = diffs[0]
        # Cấm khớp mềm chữ<->chữ (tránh 75C-12345 khớp nhầm 75D-12345 ở vị trí sê-ri)
        if ca.isalpha() and cb.isalpha():
            return False
        return any(ca in grp and cb in grp for grp in cls.OPTICAL_CONFUSION_GROUPS)

    def is_recently_sent(
        self,
        plate: str,
        now_ts: Optional[float] = None,
        track_id: Optional[int] = None,
    ) -> bool:
        """Kiểm tra trùng lặp kép theo track_id (cho phép nâng cấp UNVERIFIED -> biển thật) và ma trận nhầm lẫn OCR."""
        now = float(now_ts) if now_ts is not None else time.time()
        expired_plates = [k for k, ts in self.recent_events.items() if (now - ts) >= self.dedup_seconds]
        for k in expired_plates:
            del self.recent_events[k]
        expired_tracks = [
            tid for tid, entry in self.recent_track_ids.items()
            if (now - entry[0]) >= self.dedup_seconds
        ]
        for tid in expired_tracks:
            del self.recent_track_ids[tid]

        is_named_plate = bool(plate and plate not in ("UNKNOWN", "UNVERIFIED"))

        if track_id is not None and track_id in self.recent_track_ids:
            _prev_ts, prev_track_plate = self.recent_track_ids[track_id]
            # Cho phép nâng cấp nếu trước đó track mới chỉ phát fallback UNVERIFIED
            if not (prev_track_plate == "UNVERIFIED" and is_named_plate):
                return True

        if is_named_plate:
            if plate in self.recent_events:
                return True
            if len(plate) >= 7:
                for prev_plate in self.recent_events:
                    if (
                        prev_plate not in ("UNKNOWN", "UNVERIFIED")
                        and len(prev_plate) >= 7
                        and self._is_optical_confusion_match(prev_plate, plate)
                    ):
                        return True
            self.recent_events[plate] = now

        if track_id is not None:
            self.recent_track_ids[track_id] = (now, plate)
        return False

    def _emit_unverified_if_stuck(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: List[int],
        track,
        frame_ts: Optional[float],
        plate_overlay_map: Optional[Dict[int, Dict]] = None,
        plate_obj_id: Optional[int] = None,
        consider_banner=None,
    ) -> Optional[Dict]:
        """Fallback: Gửi sự kiện UNVERIFIED kèm ảnh cắt khi xe nằm đủ lâu trong Trigger Zone mà không parse được biển chuẩn."""
        if (
            self.unverified_trigger_hits <= 0
            or track is None
            or track.emitted_plate is not None
            or track.trigger_zone_hits < self.unverified_trigger_hits
        ):
            return None
        if self.is_recently_sent("UNVERIFIED", now_ts=frame_ts, track_id=track.track_id):
            return None

        track.emitted_plate = "UNVERIFIED"
        if plate_overlay_map is not None and plate_obj_id is not None:
            plate_overlay_map[plate_obj_id] = {
                "label": "BIEN MO / CHUA CHUAN | CAN XEM XET",
                "locked": True,
                "stage": "warning",
            }
        if consider_banner is not None:
            consider_banner(3, "warning", "CAN XEM XET THU CONG (BIEN MO / KHONG CHUAN)")

        return self._emit_vehicle_event(
            frame,
            vehicle,
            plate_bbox,
            "UNVERIFIED",
            "yellow",
            0.0,
            len(track.plate_votes),
            track,
        )

    def _emit_vehicle_event(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: List[int],
        plate_number: str,
        plate_color: str,
        confidence: float,
        vote_count: int,
        matching_track,
    ) -> Dict:
        """Lưu snapshot, đóng gói JSON sự kiện và đẩy sang Laravel API."""
        vehicle_crop = vehicle["crop"]
        color_res = self.color_classifier.classify(vehicle_crop)
        vehicle_color = color_res["dominant_color"]
        vehicle_type = vehicle["class_name"]

        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
        snapshot_filename = f"{timestamp_str}_{plate_number}.jpg"
        snapshot_path = os.path.join(self.snapshots_dir, snapshot_filename)
        plate_crop_filename = f"{timestamp_str}_{plate_number}_crop.jpg"
        plate_crop_path = os.path.join(self.snapshots_dir, plate_crop_filename)
        saved_plate_crop: Optional[str] = None

        try:
            import cv2
            ok_enc, buf = cv2.imencode(".jpg", frame)
            if ok_enc:
                buf.tofile(snapshot_path)
            crop_img = getattr(matching_track, "best_plate_crop", None) if matching_track is not None else None
            if (crop_img is None or getattr(crop_img, "size", 0) == 0) and len(plate_bbox) == 4:
                fh, fw = frame.shape[:2]
                px1, py1, px2, py2 = [int(c) for c in plate_bbox]
                px1, py1 = max(0, px1), max(0, py1)
                px2, py2 = min(fw, px2), min(fh, py2)
                if px2 > px1 and py2 > py1:
                    crop_img = frame[py1:py2, px1:px2]
            if crop_img is not None and getattr(crop_img, "size", 0) > 0:
                ok_crop, crop_buf = cv2.imencode(".jpg", crop_img)
                if ok_crop:
                    crop_buf.tofile(plate_crop_path)
                    saved_plate_crop = self.normalize_snapshot_path(plate_crop_path)
        except Exception:
            pass

        payload = {
            "camera_code": self.camera_code,
            "gate_type": self.gate_type,
            "detected_plate": plate_number,
            "plate_color": plate_color,
            "vehicle_type": vehicle_type,
            "detected_color": vehicle_color,
            "confidence": round(float(confidence), 3),
            "votes": int(vote_count),
            "snapshot_path": self.normalize_snapshot_path(snapshot_path),
            "plate_crop_path": saved_plate_crop,
            "event_time": datetime.now().isoformat(),
            "raw_bbox": [int(x) for x in plate_bbox],
            "track_id": int(matching_track.track_id) if matching_track else None,
            "tailgating": bool(matching_track.is_tailgating) if matching_track else False,
            "tailgating_target_id": int(matching_track.tailgating_target_id) if (matching_track and matching_track.tailgating_target_id is not None) else None,
        }

        if self.send_api:
            self.send_to_laravel(payload)
        return payload

    def process_frame(self, frame: np.ndarray, frame_ts: Optional[float] = None) -> List[Dict]:
        """
        Xử lý 1 khung hình camera:
        1. Phát hiện xe & biển số
        2. Nhận diện ký tự OCR & Sửa lỗi (hoặc lấy kết quả Pre-Read đã chốt sớm)
        3. Phân loại màu sắc xe
        4. Gửi kết quả về Laravel khi xe vào Trigger Zone
        """
        if frame is None or frame.size == 0:
            return []

        frame_h, frame_w = frame.shape[:2]
        roi_poly = self.zone_config.detection_roi if (self.zone_config and self.zone_config.enabled) else None
        det_conf = 0.35 if roi_poly else 0.45
        detection = self.detector.detect(frame, conf_threshold=det_conf, roi_polygon=roi_poly)
        matches = detection.get("matches", [])
        events = []

        # Tích hợp Tracker: Cập nhật cả xe có biển và xe bị che biển để chống bám đuôi
        self.tracker.update(matches, all_vehicles=detection.get("vehicles", []))

        is_mock = bool(getattr(self.detector, "is_mock", False))
        plate_overlay_map: Dict[int, Dict] = {}
        extra_overlay_plates: List[Dict] = []
        banner_candidate: Optional[tuple] = None  # (priority, stage, text)

        def _consider_banner(priority: int, stage: str, text: str) -> None:
            nonlocal banner_candidate
            if banner_candidate is None or priority > banner_candidate[0]:
                banner_candidate = (priority, stage, text)

        for match in matches:
            vehicle = match["vehicle"]
            plate = match["plate"]

            # Tìm track tương ứng trong tracker
            matching_track = None
            for t in self.tracker.tracks:
                if t.time_since_update == 0 and self.tracker.compute_iou(t.bbox, vehicle["bbox"]) >= 0.25:
                    matching_track = t
                    break

            if not is_mock and matching_track is not None and matching_track.emitted_plate not in (None, "UNVERIFIED"):
                disp = self._format_display_plate(matching_track.emitted_plate)
                plate_overlay_map[id(plate)] = {
                    "label": f"{disp} | CHOT BIEN",
                    "locked": True,
                    "stage": "locked",
                }
                _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                continue

            cur_plate_area = float(
                max(0, plate["bbox"][2] - plate["bbox"][0]) * max(0, plate["bbox"][3] - plate["bbox"][1])
            )

            # Nếu track đã hoàn thành Pre-Read từ xa, chỉ dùng ngay khi vào Trigger Zone (hoặc biển chưa lớn thêm & conf >= 0.96)
            if (
                not is_mock
                and matching_track is not None
                and matching_track.pre_read_plate is not None
            ):
                in_trigger_pre = (
                    self.zone_config is None
                    or not self.zone_config.enabled
                    or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
                )
                cached = matching_track.get_consensus_plate(
                    min_votes=self.min_votes,
                    allow_char_consensus=in_trigger_pre,
                )
                if cached is not None:
                    plate_number = cached["plate_number"]
                    plate_color = cached["plate_color"]
                    confidence = float(cached["confidence"])
                    vote_count = int(cached["votes"])
                    disp = self._format_display_plate(plate_number)

                    block_reason = self._gate_block_reason(matching_track, in_trigger_pre, frame_h)
                    if block_reason is not None:
                        should_refine_closer = (
                            block_reason == "pre_read"
                            and (
                                (
                                    matching_track.pre_read_plate_area > 0
                                    and cur_plate_area >= (matching_track.pre_read_plate_area * 1.35)
                                )
                                or confidence < 0.96
                            )
                        )
                        if not should_refine_closer:
                            stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp)
                            plate_overlay_map[id(plate)] = {"label": lbl, "locked": False, "stage": stage}
                            _consider_banner(b_prio, stage, b_text)
                            continue
                    else:
                        if self.is_recently_sent(
                            plate_number,
                            now_ts=frame_ts,
                            track_id=matching_track.track_id,
                        ):
                            continue
                        matching_track.emitted_plate = plate_number
                        plate_overlay_map[id(plate)] = {
                            "label": f"{disp} | MO BARIE (PRE-READ)",
                            "locked": True,
                            "stage": "locked",
                        }
                        _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                        events.append(
                            self._emit_vehicle_event(
                                frame, vehicle, plate["bbox"], plate_number, plate_color, confidence, vote_count, matching_track
                            )
                        )
                        continue

            if (
                not is_mock
                and self.zone_config is not None
                and self.zone_config.enabled
                and not self.zone_config.is_plate_large_enough(plate["bbox"], frame_w, frame_h)
            ):
                plate_overlay_map[id(plate)] = {
                    "label": "XE TU XA (CHO LAI GAN)",
                    "locked": False,
                    "stage": "voting",
                }
                continue

            # Dùng crop của frame hiện tại để OCR độc lập cho Temporal Majority Voting
            plate_crop = plate.get("crop")
            if (plate_crop is None or plate_crop.size == 0) and matching_track is not None:
                plate_crop = matching_track.best_plate_crop

            in_trigger_now = (
                self.zone_config is None
                or not self.zone_config.enabled
                or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
            )
            if not is_mock and matching_track is not None and matching_track.emitted_plate is None and in_trigger_now:
                matching_track.trigger_zone_hits += 1
            crop_sharpness = 0.0
            skip_live_ocr = False
            if not is_mock and plate_crop is not None and plate_crop.size > 0:
                crop_h, crop_w = plate_crop.shape[:2]
                if crop_w < 42 or crop_h < 14:
                    plate_overlay_map[id(plate)] = {
                        "label": "BIEN NHO (CHO LAI GAN)",
                        "locked": False,
                        "stage": "voting",
                    }
                    skip_live_ocr = True
                else:
                    crop_sharpness = TrackedVehicle.calculate_sharpness(plate_crop)
                    if (
                        0.0 < crop_sharpness < 18.0
                        and matching_track is not None
                        and len(matching_track.plate_votes) >= 1
                    ):
                        plate_overlay_map[id(plate)] = {
                            "label": "ANH MO (BO QUA OCR)",
                            "locked": False,
                            "stage": "voting",
                        }
                        skip_live_ocr = True

            if skip_live_ocr:
                ocr_result = {
                    "plate_number": "UNKNOWN",
                    "plate_color": "white",
                    "is_valid": False,
                    "confidence": 0.0,
                }
            else:
                # Tầng 2: OCR trên ảnh crop biển số (khử lóa đèn pha & tăng tương phản CLAHE tự động)
                if is_mock:
                    self.ocr_engine.is_mock = True
                ocr_result = self.ocr_engine.recognize(plate_crop)

                orig_conf = float(ocr_result.get("confidence", 0.0))
                orig_valid = bool(
                    ocr_result.get("is_valid", False) and ocr_result.get("plate_number") != "UNKNOWN"
                )
                if not is_mock and (not orig_valid or orig_conf < 0.85):
                    padded_crop = plate.get("padded_crop")
                    if (
                        padded_crop is not None
                        and padded_crop.size > 0
                        and plate_crop is not None
                        and padded_crop.shape != plate_crop.shape
                    ):
                        padded_res = self.ocr_engine.recognize(padded_crop)
                        pad_conf = float(padded_res.get("confidence", 0.0))
                        pad_valid = bool(
                            padded_res.get("is_valid", False) and padded_res.get("plate_number") != "UNKNOWN"
                        )
                        if pad_valid and pad_conf >= self.min_ocr_conf and (not orig_valid or pad_conf > orig_conf):
                            ocr_result = padded_res

            plate_number = ocr_result["plate_number"]
            plate_color = ocr_result["plate_color"]
            is_valid = ocr_result["is_valid"]
            confidence = float(ocr_result["confidence"])

            vote_count = 1
            if is_mock:
                if not is_valid or plate_number == "UNKNOWN":
                    continue
                if self.is_recently_sent(plate_number, now_ts=frame_ts):
                    continue
            else:
                has_valid_live_read = is_valid and plate_number != "UNKNOWN" and confidence >= self.min_ocr_conf
                if has_valid_live_read:
                    disp_vote = self._format_display_plate(plate_number)
                    plate_overlay_map[id(plate)] = {
                        "label": f"{disp_vote} {confidence:.2f} (DANG VOTE)",
                        "locked": False,
                        "stage": "voting",
                    }
                    _consider_banner(1, "voting", f"DANG QUET BIEN SO: {disp_vote}")
                    if matching_track is not None:
                        matching_track.record_plate_vote(
                            plate_number,
                            confidence,
                            plate_color,
                            sharpness=crop_sharpness,
                        )
                elif not (in_trigger_now and matching_track is not None and len(matching_track.plate_votes) >= self.min_votes):
                    if in_trigger_now and matching_track is not None:
                        unv_ev = self._emit_unverified_if_stuck(
                            frame,
                            vehicle,
                            plate["bbox"],
                            matching_track,
                            frame_ts,
                            plate_overlay_map=plate_overlay_map,
                            plate_obj_id=id(plate),
                            consider_banner=_consider_banner,
                        )
                        if unv_ev is not None:
                            events.append(unv_ev)
                    continue

                if matching_track is not None:
                    consensus = matching_track.get_consensus_plate(
                        min_votes=self.min_votes,
                        allow_char_consensus=in_trigger_now,
                    )
                    if consensus is None:
                        if in_trigger_now:
                            unv_ev = self._emit_unverified_if_stuck(
                                frame,
                                vehicle,
                                plate["bbox"],
                                matching_track,
                                frame_ts,
                                plate_overlay_map=plate_overlay_map,
                                plate_obj_id=id(plate),
                                consider_banner=_consider_banner,
                            )
                            if unv_ev is not None:
                                events.append(unv_ev)
                        continue
                    plate_number = consensus["plate_number"]
                    plate_color = consensus["plate_color"]
                    confidence = float(consensus["confidence"])
                    vote_count = int(consensus["votes"])
                    matching_track.pre_read_plate = plate_number
                    matching_track.pre_read_plate_area = max(matching_track.pre_read_plate_area, cur_plate_area)
                    if matching_track.emitted_plate not in (None, "UNVERIFIED"):
                        continue

                in_trigger = (
                    self.zone_config is None
                    or not self.zone_config.enabled
                    or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
                )
                block_reason = self._gate_block_reason(matching_track, in_trigger, frame_h)
                if block_reason is not None:
                    disp_pre = self._format_display_plate(plate_number)
                    stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp_pre)
                    plate_overlay_map[id(plate)] = {"label": lbl, "locked": False, "stage": stage}
                    _consider_banner(b_prio, stage, b_text)
                    continue

                if self.is_recently_sent(
                    plate_number,
                    now_ts=frame_ts,
                    track_id=matching_track.track_id if matching_track is not None else None,
                ):
                    continue
                if matching_track is not None:
                    matching_track.emitted_plate = plate_number
                    disp_lock = self._format_display_plate(plate_number)
                    plate_overlay_map[id(plate)] = {
                        "label": f"{disp_lock} | CHOT BIEN",
                        "locked": True,
                        "stage": "locked",
                    }
                    _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp_lock}")

            events.append(
                self._emit_vehicle_event(
                    frame, vehicle, plate["bbox"], plate_number, plate_color, confidence, vote_count, matching_track
                )
            )

        # Giữ sống track đã chốt biển & kích hoạt cho xe Pre-Read vào Trigger Zone dù tạm rớt detect biển
        if not is_mock:
            zone_enabled = bool(self.zone_config is not None and self.zone_config.enabled)
            matched_vehicle_bboxes = [m["vehicle"]["bbox"] for m in matches if "vehicle" in m]
            for v in detection.get("vehicles", []):
                already_matched = any(
                    self.tracker.compute_iou(mb, v["bbox"]) >= 0.90
                    for mb in matched_vehicle_bboxes
                )
                if already_matched:
                    continue

                emitted_t = None
                emitted_iou = 0.0
                for t in self.tracker.tracks:
                    if t.time_since_update <= 10 and t.emitted_plate is not None:
                        iou = self.tracker.compute_iou(t.bbox, v["bbox"])
                        if iou >= 0.25 and iou > emitted_iou:
                            emitted_iou = iou
                            emitted_t = t

                if emitted_t is not None:
                    if emitted_t.time_since_update > 0:
                        emitted_t.update(v["bbox"], v["class_name"], float(v["confidence"]))
                    disp = self._format_display_plate(emitted_t.emitted_plate)
                    plate_bbox = emitted_t.best_plate_bbox or v["bbox"]
                    extra_overlay_plates.append({
                        "bbox": [int(x) for x in plate_bbox],
                        "label": f"{disp} | CHOT BIEN",
                        "locked": True,
                        "stage": "locked",
                    })
                    _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                    continue

                if not zone_enabled:
                    continue

                in_trigger_v = self.zone_config.is_vehicle_in_trigger_zone(v["bbox"], frame_w, frame_h)
                best_t = None
                best_iou = 0.0
                for t in self.tracker.tracks:
                    has_votes_for_trigger = in_trigger_v and len(t.plate_votes) >= self.min_votes
                    if (
                        t.time_since_update <= 6
                        and t.emitted_plate is None
                        and (t.pre_read_plate is not None or has_votes_for_trigger)
                    ):
                        iou = self.tracker.compute_iou(t.bbox, v["bbox"])
                        if iou >= 0.25 and iou > best_iou:
                            best_iou = iou
                            best_t = t

                if best_t is None:
                    continue

                if best_t.time_since_update > 0:
                    best_t.update(v["bbox"], v["class_name"], float(v["confidence"]))
                consensus = best_t.get_consensus_plate(
                    min_votes=self.min_votes,
                    allow_char_consensus=in_trigger_v,
                )
                if consensus is None:
                    continue

                plate_number = consensus["plate_number"]
                plate_color = consensus["plate_color"]
                confidence = float(consensus["confidence"])
                vote_count = int(consensus["votes"])
                disp = self._format_display_plate(plate_number)
                plate_bbox = best_t.best_plate_bbox or v["bbox"]

                in_trigger = self.zone_config.is_vehicle_in_trigger_zone(v["bbox"], frame_w, frame_h)
                block_reason = self._gate_block_reason(best_t, in_trigger, frame_h)
                if block_reason is not None:
                    stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp)
                    extra_overlay_plates.append({
                        "bbox": [int(x) for x in plate_bbox],
                        "label": lbl,
                        "locked": False,
                        "stage": stage,
                    })
                    _consider_banner(b_prio, stage, b_text)
                    continue

                if self.is_recently_sent(plate_number, now_ts=frame_ts, track_id=best_t.track_id):
                    continue
                best_t.emitted_plate = plate_number
                extra_overlay_plates.append({
                    "bbox": [int(x) for x in plate_bbox],
                    "label": f"{disp} | MO BARIE (PRE-READ)",
                    "locked": True,
                    "stage": "locked",
                })
                _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                events.append(
                    self._emit_vehicle_event(
                        frame, v, plate_bbox, plate_number, plate_color, confidence, vote_count, best_t
                    )
                )

        if self.overlay_url and not is_mock:
            banner_text = banner_candidate[2] if banner_candidate else None
            banner_stage = banner_candidate[1] if banner_candidate else "voting"
            self.push_live_overlay(
                frame.shape[:2],
                detection,
                plate_overlay_map,
                extra_plates=extra_overlay_plates,
                status_banner=banner_text,
                status_stage=banner_stage,
            )

        return events

    def _init_offline_queue(self):
        """Khởi tạo SQLite queue cục bộ cho sự kiện ALPR khi mất kết nối server."""
        try:
            with closing(sqlite3.connect(self.offline_queue_db)) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS offline_camera_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        payload_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
        except Exception:
            pass

    def _build_auth_headers(self, raw_body: str = "") -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Gate-Device-Code": self.camera_code,
        }
        if self.api_key:
            ts = str(int(time.time()))
            sig = hmac.new(
                self.api_key.encode("utf-8"),
                f"{ts}.{raw_body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            headers["X-Gate-Timestamp"] = ts
            headers["X-Gate-Signature"] = f"sha256={sig}"
            headers["X-Gate-Api-Key"] = self.api_key
        return headers

    def _enqueue_offline_event(self, payload: Dict):
        try:
            with self._offline_lock:
                with closing(sqlite3.connect(self.offline_queue_db)) as conn:
                    conn.execute(
                        "INSERT INTO offline_camera_events (payload_json, created_at) VALUES (?, ?)",
                        (json.dumps(payload), datetime.now().isoformat()),
                    )
                    conn.commit()
        except Exception:
            pass

    def flush_offline_queue(self, limit: int = 10) -> int:
        """Đồng bộ lại các sự kiện ALPR đã lưu đệm SQLite khi kết nối API phục hồi."""
        flushed = 0
        try:
            with self._offline_lock:
                with closing(sqlite3.connect(self.offline_queue_db)) as conn:
                    rows = conn.execute(
                        "SELECT id, payload_json FROM offline_camera_events ORDER BY id ASC LIMIT ?",
                        (limit,),
                    ).fetchall()
                    for row_id, raw_json in rows:
                        headers = self._build_auth_headers(raw_json)
                        resp = self._http.post(
                            self.api_url,
                            data=raw_json,
                            headers=headers,
                            timeout=2.0,
                            proxies=self._request_proxies(self.api_url),
                        )
                        if resp.status_code < 500:
                            conn.execute("DELETE FROM offline_camera_events WHERE id = ?", (row_id,))
                            flushed += 1
                        else:
                            break
                    conn.commit()
        except Exception:
            pass
        return flushed

    def start_offline_flush_worker(self, interval: float = 15.0, batch_limit: int = 10):
        """Khởi chạy luồng nền tự động flush hàng đợi ALPR khi API phục hồi (không đợi xe sau)."""
        if self._flush_thread and self._flush_thread.is_alive():
            return self._flush_thread

        stop_event = threading.Event()
        self._flush_stop_event = stop_event

        def _worker():
            while not stop_event.wait(interval):
                if not self.send_api:
                    continue
                flushed = self.flush_offline_queue(limit=batch_limit)
                if flushed > 0:
                    print(f"[ALPR OFFLINE FLUSH] Da dong bo {flushed} su kien tu hang doi SQLite.", flush=True)

        self._flush_thread = threading.Thread(
            target=_worker,
            name=f"alpr-offline-flush-{self.camera_code}",
            daemon=True,
        )
        self._flush_thread.start()
        return self._flush_thread

    def stop_offline_flush_worker(self):
        if self._flush_stop_event:
            self._flush_stop_event.set()
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=2.0)

    def send_to_laravel(self, payload: Dict):
        """Gửi dữ liệu nhận diện sang API Laravel (tự động buffer SQLite nếu rớt mạng)."""
        raw_body = json.dumps(payload)
        headers = self._build_auth_headers(raw_body)

        try:
            resp = self._http.post(
                self.api_url,
                data=raw_body,
                headers=headers,
                timeout=2.0,
                proxies=self._request_proxies(self.api_url),
            )
            status_code = resp.status_code
            print(f"[ALPR -> API] Plate: {payload['detected_plate']} | Code: {status_code} | Gate: {payload['gate_type']}")
            if status_code >= 500:
                self._enqueue_offline_event(payload)
            elif 400 <= status_code < 500:
                err_preview = (getattr(resp, "text", "") or "")[:200]
                print(f"[ALPR -> API ERROR HTTP {status_code}] {err_preview}")
            elif status_code in (200, 201):
                self.flush_offline_queue(limit=10)
        except requests.exceptions.RequestException as e:
            self._enqueue_offline_event(payload)
            print(f"[ALPR -> API] Mat ket noi API ({self.api_url}), da luu dem SQLite offline: {e}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chay ALPR Pipeline nhan dien xe tai cong Ben xe Hue")
    parser.add_argument("--camera", default="CAM_IN_01", help="Ma camera (CAM_IN_01 / CAM_OUT_01)")
    parser.add_argument("--gate", default="in", choices=["in", "out"], help="Loai cong (in / out)")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/camera/event", help="URL API Laravel")
    parser.add_argument("--snapshots-dir", default=default_snapshots_dir(), help="Thu muc luu anh chup su kien (mac dinh kiosk_rental/public/snapshots)")
    parser.add_argument("--mock", action="store_true", help="Chay thu nghiem 1 frame gia lap")
    parser.add_argument("--video", default=None, help="Duong dan file video .mp4 de chay thu nghiem offline")
    parser.add_argument("--stream-url", default=None, help="URL snapshot HTTP (VD http://127.0.0.1:8554/snapshot/CAM_IN_01) hoac RTSP")
    parser.add_argument("--overlay-url", default=None, help="URL POST JSON overlay ve Stream Server")
    parser.add_argument("--no-overlay", action="store_true", help="Tat gui khung AI overlay ve Stream Server")
    parser.add_argument("--interval", type=float, default=0.10, help="Chu ky doc frame (giay) cho --stream-url")
    parser.add_argument("--stride", type=int, default=4, help="Doc moi N frame khi xu ly --video")
    parser.add_argument("--no-api", action="store_true", help="Khong gui HTTP request ve Laravel API")
    parser.add_argument("--roi-config", default=None, help="Duong dan file roi_config.json tuy chinh")
    parser.add_argument("--no-roi", action="store_true", help="Tat loc Polygon ROI & Trigger Zone")
    parser.add_argument("--api-key", default=None, help="API Key xac thuc thiet bi cong (mac dinh doc tu GATE_DEVICE_API_KEY)")
    parser.add_argument("--device", default="auto", choices=["auto", "gpu", "cpu"], help="Chon thiet bi suy luan (mac dinh: auto - uu tien GPU)")
    return parser


def main():
    args = build_arg_parser().parse_args()

    resolved_overlay_url = None
    if not args.no_overlay:
        if args.overlay_url:
            resolved_overlay_url = args.overlay_url
        elif args.stream_url and "/snapshot/" in args.stream_url:
            resolved_overlay_url = args.stream_url.replace("/snapshot/", "/overlay/")

    pipeline = AlprPipeline(
        camera_code=args.camera,
        gate_type=args.gate,
        api_url=args.url,
        snapshots_dir=args.snapshots_dir,
        send_api=not args.no_api,
        overlay_url=resolved_overlay_url,
        roi_config_path=args.roi_config,
        enable_roi=not args.no_roi,
        api_key=args.api_key,
        device=args.device,
    )

    if args.mock:
        print("[ALPR] Bat dau chay thu nghiem khung hinh mo phong...")
        dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        # Giả lập màu xe khách đỏ
        dummy_frame[144:648, 192:1088] = (0, 0, 220)
        events = pipeline.process_frame(dummy_frame)
        print(f"[ALPR] Hoan thanh thu nghiem. So su kien sinh ra: {len(events)}")
        if events:
            print(json.dumps(events[0], indent=2))
    elif args.stream_url:
        import cv2
        interval = max(0.05, float(args.interval))
        print(f"[ALPR] Bat dau doc luong live ({args.camera}/{args.gate}): {args.stream_url} (interval={interval}s, send_api={pipeline.send_api})", flush=True)
        if pipeline.send_api:
            pipeline.start_offline_flush_worker(interval=15.0)
        if args.stream_url.startswith(("http://", "https://")):
            try:
                while True:
                    t0 = time.perf_counter()
                    try:
                        resp = pipeline._http.get(
                            args.stream_url,
                            timeout=2.0,
                            proxies=pipeline._request_proxies(args.stream_url),
                        )
                        if resp.status_code == 200 and resp.content:
                            arr = np.frombuffer(resp.content, dtype=np.uint8)
                            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                            if frame is not None and frame.size > 0:
                                evs = pipeline.process_frame(frame)
                                for ev in evs:
                                    print(
                                        f"[ALPR LIVE] {args.camera} | {ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) "
                                        f"conf={ev['confidence']} votes={ev['votes']}",
                                        flush=True,
                                    )
                    except requests.exceptions.RequestException as e:
                        print(f"[ALPR LIVE] Tam gian doan ket noi stream ({args.stream_url}): {e}", flush=True)
                    sleep_time = max(0.02, interval - (time.perf_counter() - t0))
                    time.sleep(sleep_time)
            except KeyboardInterrupt:
                print("\n[ALPR] Dung theo yeu cau nguoi dung.")
            finally:
                pipeline.stop_offline_flush_worker()
        else:
            from stream_reader import RTSPStreamReader
            reader = RTSPStreamReader(rtsp_url=args.stream_url, camera_name=args.camera)
            reader.start(async_connect=True)
            last_ts = 0.0
            try:
                while True:
                    t0 = time.perf_counter()
                    ret, frame, f_ts = reader.read()
                    if ret and frame is not None and f_ts != last_ts:
                        last_ts = f_ts
                        evs = pipeline.process_frame(frame)
                        for ev in evs:
                            print(
                                f"[ALPR LIVE] {args.camera} | {ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) "
                                f"conf={ev['confidence']} votes={ev['votes']}",
                                flush=True,
                            )
                    sleep_time = max(0.02, interval - (time.perf_counter() - t0))
                    time.sleep(sleep_time)
            except KeyboardInterrupt:
                print("\n[ALPR] Dung theo yeu cau nguoi dung.")
            finally:
                pipeline.stop_offline_flush_worker()
                reader.stop()
    elif args.video:
        import cv2
        cap = cv2.VideoCapture(args.video)
        if not cap.isOpened():
            print(f"[ALPR] Khong the mo video: {args.video}")
            sys.exit(1)

        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        frame_idx = 0
        all_events = []
        stride = max(1, args.stride)
        print(f"[ALPR] Bat dau xu ly video: {args.video} (stride={stride}, send_api={pipeline.send_api})")
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if frame_idx % stride != 0:
                continue
            evs = pipeline.process_frame(frame, frame_ts=frame_idx / fps)
            for ev in evs:
                ev["video_ts_sec"] = round(frame_idx / fps, 1)
                all_events.append(ev)
        cap.release()
        print(f"\n[ALPR] Hoan thanh video. Tong so su kien dong thuan: {len(all_events)}")
        for ev in all_events:
            print(
                f"  - [{ev['video_ts_sec']:6.1f}s] Track #{ev['track_id']} | "
                f"{ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) | "
                f"conf={ev['confidence']} | votes={ev['votes']}"
            )


if __name__ == "__main__":
    main()
