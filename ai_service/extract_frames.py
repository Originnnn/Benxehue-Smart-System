#!/usr/bin/env python3
"""
Automated Frame Extractor for Vehicle Dataset Creation
======================================================
Công cụ tự động trích xuất khung hình từ luồng RTSP hoặc file video đã ghi hình tại cổng bến:
- Bộ lọc chất lượng ảnh: Tự động loại bỏ ảnh mờ nhòe bằng thuật toán đo phương sai Laplacian (Blur Detection).
- Phát hiện chuyển động: Chỉ trích xuất ảnh khi có phương tiện di chuyển vào vùng đón trước barie.
- Tổ chức thư mục chuẩn hóa theo điều kiện ánh sáng (ngày, đêm, mưa) phục vụ gán nhãn YOLO & OCR.
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import cv2
    import numpy as np
except ImportError:
    print("[WARNING] Thư viện opencv-python chưa được cài đặt. Chạy: pip install opencv-python")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("ExtractFrames")


def calculate_blur_score(image: np.ndarray) -> float:
    """
    Tính điểm sắc nét của khung hình bằng phương sai toán tử Laplacian (Laplacian Variance).
    Điểm càng cao ảnh càng nét; điểm < ngưỡng (thường là 80) là ảnh bị mờ/rung nhòe chuyển động.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


class VideoFrameExtractor:
    def __init__(
        self,
        source: str,
        output_dir: str = "dataset/raw",
        condition: str = "day",
        blur_threshold: float = 75.0,
        sample_interval: float = 0.5,
        min_motion_area: int = 5000,
    ):
        """
        Args:
            source: Đường dẫn file video (MP4/AVI) hoặc URL luồng RTSP
            output_dir: Thư mục gốc lưu trữ dữ liệu trích xuất
            condition: Điều kiện môi trường ('day', 'night', 'rain')
            blur_threshold: Ngưỡng loại bỏ ảnh mờ (Laplacian variance)
            sample_interval: Khoảng thời gian tối thiểu giữa 2 lần chụp cùng 1 xe (giây)
            min_motion_area: Diện tích chuyển động tối thiểu (pixel) để kích hoạt chụp
        """
        self.source = source
        self.output_dir = Path(output_dir) / condition
        self.condition = condition
        self.blur_threshold = blur_threshold
        self.sample_interval = sample_interval
        self.min_motion_area = min_motion_area

        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=25, detectShadows=False)

    def run(self, max_frames: Optional[int] = None) -> dict:
        logger.info(f"Khởi động trích xuất từ nguồn: {self.source}")
        logger.info(f"Thư mục lưu kết quả: {self.output_dir} | Điều kiện: [{self.condition.upper()}]")

        # Mở luồng video hoặc file
        is_live = "rtsp://" in self.source.lower() or "http://" in self.source.lower()
        cap = cv2.VideoCapture(self.source)

        if not cap.isOpened():
            logger.error(f"Không thể mở nguồn video: {self.source}")
            return {"status": "error", "message": "Failed to open video source"}

        total_source_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if not is_live else -1
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"Thông số video: {width}x{height} @ {fps:.1f} FPS | Tổng số frames: {total_source_frames}")

        saved_count = 0
        skipped_blur = 0
        processed_frames = 0
        last_capture_time = 0.0
        extracted_metadata = []

        start_time = time.time()

        try:
            while True:
                ret, frame = cap.read()
                if not ret or frame is None:
                    break

                processed_frames += 1
                current_time = time.time()

                # Vùng ROI quan sát cổng (mặc định lấy 70% phần dưới khung hình nơi xe tiến vào)
                roi_top = int(height * 0.25)
                roi_bottom = int(height * 0.95)
                roi = frame[roi_top:roi_bottom, :]

                # Phát hiện chuyển động bằng trừ nền
                fgmask = self.fgbg.apply(roi)
                # Lọc nhiễu mặt nạ chuyển động
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
                fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
                motion_pixels = cv2.countNonZero(fgmask)

                has_motion = motion_pixels >= self.min_motion_area

                # Nếu có chuyển động và đã qua khoảng thời gian giãn cách sample_interval
                if has_motion and (current_time - last_capture_time >= self.sample_interval):
                    blur_score = calculate_blur_score(roi)

                    if blur_score < self.blur_threshold:
                        skipped_blur += 1
                        # logger.debug(f"Frame {processed_frames}: Bị mờ nhòe (score: {blur_score:.1f} < {self.blur_threshold}) -> Bỏ qua")
                        continue

                    # Ảnh đạt chuẩn sắc nét -> Lưu vào dataset
                    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
                    filename = f"{self.condition}_{timestamp_str}_{saved_count+1:04d}.jpg"
                    file_path = self.output_dir / filename

                    cv2.imwrite(str(file_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    saved_count += 1
                    last_capture_time = current_time

                    meta = {
                        "filename": filename,
                        "condition": self.condition,
                        "blur_score": round(blur_score, 1),
                        "resolution": f"{width}x{height}",
                        "timestamp": datetime.now().isoformat(),
                    }
                    extracted_metadata.append(meta)

                    if saved_count % 10 == 0:
                        logger.info(f"Đã lưu {saved_count} ảnh đạt chuẩn (Bỏ qua {skipped_blur} ảnh mờ)...")

                    if max_frames and saved_count >= max_frames:
                        logger.info(f"Đạt giới hạn số lượng ảnh yêu cầu ({max_frames}). Dừng trích xuất.")
                        break

                # Tiến độ xử lý file video offline
                if not is_live and processed_frames % 100 == 0 and total_source_frames > 0:
                    progress = (processed_frames / total_source_frames) * 100
                    print(f"\rTiến độ quét video: {progress:.1f}% ({processed_frames}/{total_source_frames})", end="")

        except KeyboardInterrupt:
            logger.info("\nNgười dùng chủ động dừng tiến trình.")
        finally:
            cap.release()

        # Lưu file tổng hợp metadata
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, "w", encoding="utf-8") as f:
            json.dump(extracted_metadata, f, indent=2, ensure_ascii=False)

        total_time = time.time() - start_time
        summary = {
            "status": "success",
            "condition": self.condition,
            "output_directory": str(self.output_dir),
            "total_frames_processed": processed_frames,
            "saved_frames": saved_count,
            "discarded_blurry_frames": skipped_blur,
            "elapsed_seconds": round(total_time, 2),
            "metadata_path": str(metadata_file),
        }

        logger.info(f"\n===== KẾT QUẢ TRÍCH XUẤT [{self.condition.upper()}] =====")
        logger.info(f"Số ảnh lưu trữ thành công: {saved_count}")
        logger.info(f"Số ảnh bị loại do mờ nhòe: {skipped_blur}")
        logger.info(f"Thời gian thực hiện: {total_time:.1f}s")
        return summary


def main():
    parser = argparse.ArgumentParser(description="Trích xuất khung hình tự động từ Video/RTSP tại cổng bến xe")
    parser.add_argument("--source", required=True, help="Đường dẫn file video (.mp4/.avi) hoặc URL luồng RTSP")
    parser.add_argument("--output", default="dataset/raw", help="Thư mục gốc lưu trữ dữ liệu")
    parser.add_argument(
        "--condition",
        choices=["day", "night", "rain"],
        default="day",
        help="Điều kiện ánh sáng/thời tiết của video"
    )
    parser.add_argument("--blur-thresh", type=float, default=70.0, help="Ngưỡng lọc ảnh mờ (Laplacian variance)")
    parser.add_argument("--interval", type=float, default=0.4, help="Khoảng cách tối thiểu giữa 2 ảnh (giây)")
    parser.add_argument("--max", type=int, default=None, help="Số ảnh tối đa cần trích xuất")
    args = parser.parse_args()

    extractor = VideoFrameExtractor(
        source=args.source,
        output_dir=args.output,
        condition=args.condition,
        blur_threshold=args.blur_thresh,
        sample_interval=args.interval,
    )
    result = extractor.run(max_frames=args.max)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
