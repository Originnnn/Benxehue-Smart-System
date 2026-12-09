"""
Vehicle Body Color Classifier using HSV Color Space Histogram
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

from typing import Dict, List, Tuple
import numpy as np


class VehicleColorClassifier:
    """
    Phân loại màu sơn phương tiện (ô tô, xe khách, xe buýt) phục vụ đối soát chéo với thẻ RFID.
    Loại trừ vùng kính chắn gió (phía trên) và gầm xe/bánh xe (phía dưới) để đạt độ chính xác cao.
    Hỗ trợ xử lý qua OpenCV hoặc Pure NumPy khi chưa có cv2.
    """

    COLOR_RANGES = {
        'white': [
            {'h_min': 0, 'h_max': 180, 's_min': 0, 's_max': 40, 'v_min': 170, 'v_max': 255}
        ],
        'black': [
            {'h_min': 0, 'h_max': 180, 's_min': 0, 's_max': 255, 'v_min': 0, 'v_max': 50}
        ],
        'silver_gray': [
            {'h_min': 0, 'h_max': 180, 's_min': 0, 's_max': 40, 'v_min': 51, 'v_max': 169}
        ],
        'red': [
            {'h_min': 0, 'h_max': 10, 's_min': 50, 's_max': 255, 'v_min': 50, 'v_max': 255},
            {'h_min': 170, 'h_max': 180, 's_min': 50, 's_max': 255, 'v_min': 50, 'v_max': 255}
        ],
        'orange': [
            {'h_min': 11, 'h_max': 25, 's_min': 60, 's_max': 255, 'v_min': 70, 'v_max': 255}
        ],
        'yellow': [
            {'h_min': 26, 'h_max': 38, 's_min': 50, 's_max': 255, 'v_min': 70, 'v_max': 255}
        ],
        'green': [
            {'h_min': 39, 'h_max': 85, 's_min': 40, 's_max': 255, 'v_min': 50, 'v_max': 255}
        ],
        'blue': [
            {'h_min': 86, 'h_max': 130, 's_min': 40, 's_max': 255, 'v_min': 50, 'v_max': 255}
        ],
        'purple': [
            {'h_min': 131, 'h_max': 169, 's_min': 40, 's_max': 255, 'v_min': 50, 'v_max': 255}
        ]
    }

    COLOR_VIETNAMESE_NAMES = {
        'white': 'Trang',
        'black': 'Den',
        'silver_gray': 'Bac / Xam',
        'red': 'Do',
        'orange': 'Cam',
        'yellow': 'Vang',
        'green': 'Xanh la',
        'blue': 'Xanh duong',
        'purple': 'Tim',
        'unknown': 'Khong xac dinh'
    }

    @staticmethod
    def bgr_to_hsv_numpy(bgr: np.ndarray) -> np.ndarray:
        """Chuyển đổi BGR sang HSV (OpenCV scale: H 0-180, S 0-255, V 0-255) thuần bằng NumPy"""
        b = bgr[:, :, 0].astype(np.float32) / 255.0
        g = bgr[:, :, 1].astype(np.float32) / 255.0
        r = bgr[:, :, 2].astype(np.float32) / 255.0

        v = np.maximum(np.maximum(r, g), b)
        m = np.minimum(np.minimum(r, g), b)
        c = v - m

        s = np.zeros_like(v)
        mask_v = v > 0
        s[mask_v] = (c[mask_v] / v[mask_v]) * 255.0

        h = np.zeros_like(v)
        mask_c = c > 0

        # R is max
        mask_r = mask_c & (v == r)
        h[mask_r] = (60.0 * (((g[mask_r] - b[mask_r]) / c[mask_r]) % 6))

        # G is max
        mask_g = mask_c & (v == g)
        h[mask_g] = (60.0 * (((b[mask_g] - r[mask_g]) / c[mask_g]) + 2))

        # B is max
        mask_b = mask_c & (v == b)
        h[mask_b] = (60.0 * (((r[mask_b] - g[mask_b]) / c[mask_b]) + 4))

        # Scale H to 0-180 (chuẩn OpenCV)
        h = (h / 2.0) % 180

        hsv = np.stack([h.astype(np.uint8), s.astype(np.uint8), (v * 255.0).astype(np.uint8)], axis=-1)
        return hsv

    def extract_body_roi(self, vehicle_crop: np.ndarray) -> np.ndarray:
        """
        Cắt trích xuất vùng thân vỏ trọng tâm (ROI):
        - Bỏ 30% trên cùng (kính chắn gió, nóc xe).
        - Bỏ 20% dưới cùng (bánh xe, lốp, mặt đường nhựa).
        - Lấy 70% vùng giữa theo chiều ngang.
        """
        h, w = vehicle_crop.shape[:2]
        if h < 20 or w < 20:
            return vehicle_crop

        y_start = int(h * 0.30)
        y_end = int(h * 0.80)
        x_start = int(w * 0.15)
        x_end = int(w * 0.85)

        roi = vehicle_crop[y_start:y_end, x_start:x_end]
        return roi if roi.size > 0 else vehicle_crop

    def classify(self, vehicle_crop: np.ndarray) -> Dict:
        """Phân loại màu sơn xe từ ảnh crop"""
        if vehicle_crop is None or vehicle_crop.size == 0:
            return {
                'dominant_color': 'unknown',
                'display_name': 'Khong xac dinh',
                'confidence': 0.0,
                'distribution': {}
            }

        try:
            roi = self.extract_body_roi(vehicle_crop)

            # Chuyển đổi không gian màu HSV
            try:
                import cv2
                hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            except ImportError:
                hsv = self.bgr_to_hsv_numpy(roi)

            total_pixels = roi.shape[0] * roi.shape[1]
            h = hsv[:, :, 0]
            s = hsv[:, :, 1]
            v = hsv[:, :, 2]

            color_scores = {}

            for color_name, ranges in self.COLOR_RANGES.items():
                total_match = np.zeros(h.shape, dtype=bool)
                for r in ranges:
                    match = (
                        (h >= r['h_min']) & (h <= r['h_max']) &
                        (s >= r['s_min']) & (s <= r['s_max']) &
                        (v >= r['v_min']) & (v <= r['v_max'])
                    )
                    total_match = total_match | match

                color_scores[color_name] = np.sum(total_match) / total_pixels

            # Sắp xếp theo tỷ lệ điểm ảnh giảm dần
            sorted_colors = sorted(color_scores.items(), key=lambda x: x[1], reverse=True)
            top_color, top_ratio = sorted_colors[0]

            # Kiểm tra phối 2 màu
            dominant = top_color
            if len(sorted_colors) > 1 and sorted_colors[1][1] > 0.22:
                second_color, second_ratio = sorted_colors[1]
                dominant = f"{top_color}_{second_color}"

            return {
                'dominant_color': dominant,
                'display_name': self.COLOR_VIETNAMESE_NAMES.get(top_color, top_color),
                'confidence': round(float(top_ratio), 3),
                'distribution': {k: round(float(v), 3) for k, v in sorted_colors[:3]}
            }

        except Exception as e:
            return {
                'dominant_color': 'unknown',
                'display_name': 'Khong xac dinh',
                'confidence': 0.0,
                'error': str(e),
                'distribution': {}
            }
