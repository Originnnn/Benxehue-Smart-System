"""
Normalized Polygon ROI, Pre-Read Zone, and Gate Trigger Zone Helpers
===================================================================
Ho tro loc vung lan cong chuan hoa [0..1] cho CAM_IN_01 va CAM_OUT_01,
tach biet Vung Doc Som (detection_roi) va Vung Kich Mo Barie (trigger_zone).
"""

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np


@dataclass
class GateZoneConfig:
    """Cau hinh vung quet va vung kich hoat cho mot camera cong."""

    camera_code: str
    enabled: bool
    detection_roi: List[List[float]]
    trigger_zone: List[List[float]]
    min_plate_width_ratio: float = 0.028
    min_plate_height_ratio: float = 0.025
    high_conf_fast_trigger: float = 0.90
    reject_retreating: bool = True
    retreat_margin_ratio: float = 0.06
    require_forward_motion: bool = False
    min_forward_ratio: float = 0.025
    # Vung xac nhan "lan trong" (sau khi xe di qua cong). Neu khong khai bao
    # thi dung detection_roi hien huu - khong bao gio coi la trong ngoai vung nay.
    clearance_zone: Optional[List[List[float]]] = None

    @staticmethod
    def to_pixel_polygon(norm_poly: Sequence[Sequence[float]], frame_w: int, frame_h: int) -> np.ndarray:
        """Chuyen polygon toa do chuan hoa [0..1] sang mang pixel int32 shape (N, 1, 2)."""
        if not norm_poly or frame_w <= 0 or frame_h <= 0:
            return np.zeros((0, 1, 2), dtype=np.int32)
        pts = [
            [int(round(float(x) * frame_w)), int(round(float(y) * frame_h))]
            for x, y in norm_poly
        ]
        return np.array(pts, dtype=np.int32).reshape((-1, 1, 2))

    @classmethod
    def point_in_polygon(
        cls,
        point_xy: Tuple[float, float],
        norm_poly: Sequence[Sequence[float]],
        frame_w: int,
        frame_h: int,
    ) -> bool:
        """Kiem tra diem pixel (x, y) co nam trong hoac tren canh polygon hay khong."""
        if not norm_poly or len(norm_poly) < 3:
            return True
        if frame_w <= 0 or frame_h <= 0:
            return False

        px, py = float(point_xy[0]), float(point_xy[1])
        try:
            import cv2

            poly = cls.to_pixel_polygon(norm_poly, frame_w, frame_h)
            if poly.shape[0] < 3:
                return True
            return cv2.pointPolygonTest(poly, (px, py), False) >= 0
        except Exception:
            # Pure-Python ray-casting fallback khi moi truong khong co OpenCV
            pts = [(float(x) * frame_w, float(y) * frame_h) for x, y in norm_poly]
            inside = False
            n = len(pts)
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py) != (yj > py):
                    x_intersect = (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi
                    if px <= x_intersect:
                        inside = not inside
                j = i
            return inside

    @staticmethod
    def vehicle_ground_anchor(bbox: Sequence[float]) -> Tuple[float, float]:
        """Lay diem neo mat dat phia duoi xe ((x1 + x2)/2, y2)."""
        x1, _y1, x2, y2 = bbox[0], bbox[1], bbox[2], bbox[3]
        return ((float(x1) + float(x2)) / 2.0, float(y2))

    def is_vehicle_in_detection_roi(self, vehicle_bbox: Sequence[float], frame_w: int, frame_h: int) -> bool:
        """Kiem tra xe co nam trong vung doc som (detection_roi) hay khong."""
        if not self.enabled or not self.detection_roi:
            return True
        anchor = self.vehicle_ground_anchor(vehicle_bbox)
        return self.point_in_polygon(anchor, self.detection_roi, frame_w, frame_h)

    def is_vehicle_in_trigger_zone(self, vehicle_bbox: Sequence[float], frame_w: int, frame_h: int) -> bool:
        """Kiem tra xe da cham vao vung kich hoat mo barie (trigger_zone) hay chua."""
        if not self.enabled or not self.trigger_zone:
            return True
        anchor = self.vehicle_ground_anchor(vehicle_bbox)
        return self.point_in_polygon(anchor, self.trigger_zone, frame_w, frame_h)

    def is_vehicle_in_clearance_zone(self, vehicle_bbox: Sequence[float], frame_w: int, frame_h: int) -> bool:
        """Kiem tra xe con nam trong vung xac nhan lan trong hay khong."""
        if not self.enabled:
            return True
        polygon = self.clearance_zone or self.detection_roi
        if not polygon:
            return True
        anchor = self.vehicle_ground_anchor(vehicle_bbox)
        return self.point_in_polygon(anchor, polygon, frame_w, frame_h)

    def is_plate_large_enough(self, plate_bbox: Sequence[float], frame_w: int, frame_h: int) -> bool:
        """Kiem tra bien so du lon de bo phieu OCR tin cay (ho tro bien 1 dong det ngang)."""
        if not self.enabled or frame_w <= 0 or frame_h <= 0:
            return True
        pw = float(plate_bbox[2]) - float(plate_bbox[0])
        ph = float(plate_bbox[3]) - float(plate_bbox[1])
        if pw < (frame_w * self.min_plate_width_ratio):
            return False
        aspect = pw / max(1.0, ph)
        min_h_ratio = self.min_plate_height_ratio * 0.70 if aspect >= 2.2 else self.min_plate_height_ratio
        return ph >= (frame_h * min_h_ratio)

    def to_overlay_dict(self) -> Dict:
        """Tra ve du lieu polygon de gui sang stream_server ve live overlay."""
        return {
            "detection_roi": self.detection_roi,
            "trigger_zone": self.trigger_zone,
            "clearance_zone": self.clearance_zone or [],
        }


def load_camera_zone(camera_code: str, config_path: Optional[str] = None) -> Optional[GateZoneConfig]:
    """
    Tai cau hinh ROI/Trigger cho camera_code tu roi_config.json.
    Tra ve None neu file khong ton tai, camera khong co trong file, hoac enabled=False.
    """
    target = Path(config_path) if config_path else (Path(__file__).parent / "roi_config.json")
    if not target.is_file():
        return None

    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return None

    entry = raw.get(camera_code)
    if not isinstance(entry, dict) or not bool(entry.get("enabled", False)):
        return None

    return GateZoneConfig(
        camera_code=camera_code,
        enabled=True,
        detection_roi=[list(map(float, p)) for p in entry.get("detection_roi", [])],
        trigger_zone=[list(map(float, p)) for p in entry.get("trigger_zone", [])],
        min_plate_width_ratio=float(entry.get("min_plate_width_ratio", 0.028)),
        min_plate_height_ratio=float(entry.get("min_plate_height_ratio", 0.025)),
        high_conf_fast_trigger=float(entry.get("high_conf_fast_trigger", 0.90)),
        reject_retreating=bool(entry.get("reject_retreating", True)),
        retreat_margin_ratio=float(entry.get("retreat_margin_ratio", 0.06)),
        require_forward_motion=bool(entry.get("require_forward_motion", False)),
        min_forward_ratio=float(entry.get("min_forward_ratio", 0.025)),
        clearance_zone=[list(map(float, p)) for p in entry.get("clearance_zone", [])] or None,
    )
