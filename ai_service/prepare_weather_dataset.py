#!/usr/bin/env python3
"""
Tiện ích chuẩn bị tập dữ liệu huấn luyện ALPR cho điều kiện Ban Đêm & Trời Mưa (P2.3b).
- Tách khung hình từ video thực địa (.mp4) theo bước nhảy frame-stride.
- Tự động loại bỏ khung hình bị mờ nhòe bằng Laplacian variance.
- Chia sẵn thư mục train/val chuẩn YOLOv8 (`data.yaml`).
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import os
import random
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np


def compute_sharpness(frame: np.ndarray) -> float:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def _save_jpeg(path: Path, image: np.ndarray) -> bool:
    """Save JPEG via imencode + tofile so Unicode Windows paths always succeed."""
    ok, buf = cv2.imencode(".jpg", image)
    if not ok:
        return False
    buf.tofile(str(path))
    return path.is_file()


def extract_sharp_frames(
    video_path: str,
    output_dir: str,
    condition_tag: str = "night",
    stride: int = 10,
    min_sharpness: float = 45.0,
    val_ratio: float = 0.2,
    seed: int = 42,
) -> Tuple[int, int]:
    """Tách frame sắc nét từ video vào cấu trúc train/val YOLO."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Không thể mở video: {video_path}")

    out_root = Path(output_dir)
    for split in ("train", "val"):
        (out_root / "images" / split).mkdir(parents=True, exist_ok=True)
        (out_root / "labels" / split).mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    saved_train = 0
    saved_val = 0
    idx = 0
    stem = Path(video_path).stem

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                break
            if idx % max(1, stride) == 0:
                if compute_sharpness(frame) >= min_sharpness:
                    split = "val" if rng.random() < val_ratio else "train"
                    fname = f"{condition_tag}_{stem}_f{idx:06d}.jpg"
                    if _save_jpeg(out_root / "images" / split / fname, frame):
                        if split == "val":
                            saved_val += 1
                        else:
                            saved_train += 1
            idx += 1
    finally:
        cap.release()

    yaml_path = out_root / "data.yaml"
    if not yaml_path.exists():
        yaml_path.write_text(
            "\n".join([
                f"path: {out_root.resolve()}",
                "train: images/train",
                "val: images/val",
                "names:",
                "  0: license_plate",
                "nc: 1",
                "",
            ]),
            encoding="utf-8",
        )

    return saved_train, saved_val


def main():
    parser = argparse.ArgumentParser(description="Chuẩn bị dataset YOLO từ video đêm/mưa")
    parser.add_argument("--video", required=True, help="Đường dẫn video .mp4 quay tại cổng bến")
    parser.add_argument("--output", default="datasets/hue_gate_weather", help="Thư mục output YOLO")
    parser.add_argument("--tag", default="night", choices=["night", "rain", "fog", "day"], help="Nhãn điều kiện thời tiết")
    parser.add_argument("--stride", type=int, default=10, help="Lấy 1 frame mỗi N frame")
    parser.add_argument("--min-sharpness", type=float, default=45.0, help="Ngưỡng độ nét Laplacian")
    args = parser.parse_args()

    train_cnt, val_cnt = extract_sharp_frames(
        video_path=args.video,
        output_dir=args.output,
        condition_tag=args.tag,
        stride=args.stride,
        min_sharpness=args.min_sharpness,
    )
    print(f"[DATASET] Đã tách xong: train={train_cnt} ảnh, val={val_cnt} ảnh -> {args.output}")


if __name__ == "__main__":
    main()
