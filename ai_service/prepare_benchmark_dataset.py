#!/usr/bin/env python3
"""
Vietnam License Plate & Vehicle Dataset Organizer
=================================================
Thiết lập cấu trúc thư mục, chuẩn hóa dữ liệu ảnh thực tế xe ô tô tại Việt Nam
và phân chia tỷ lệ 70% Train, 15% Val, 15% Test chuẩn định dạng Ultralytics YOLOv8.
"""

import json
import logging
import os
import shutil
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("DatasetOrganizer")

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "datasets" / "vietnam_plates"
FIELD_DIR = BASE_DIR / "datasets" / "hue_bus_station_field"

SUBDIRS = [
    DATASET_DIR / "images" / "train",
    DATASET_DIR / "images" / "val",
    DATASET_DIR / "images" / "test",
    DATASET_DIR / "labels" / "train",
    DATASET_DIR / "labels" / "val",
    DATASET_DIR / "labels" / "test",
    FIELD_DIR / "raw_videos" / "day",
    FIELD_DIR / "raw_videos" / "night",
    FIELD_DIR / "raw_videos" / "rain",
    FIELD_DIR / "extracted_frames",
    FIELD_DIR / "labels",
    BASE_DIR / "ai_service" / "weights",
]

def init_directories():
    for d in SUBDIRS:
        d.mkdir(parents=True, exist_ok=True)
        logger.info(f"Đã tạo thư mục: {d.relative_to(BASE_DIR)}")

if __name__ == "__main__":
    init_directories()
    logger.info("Hoàn tất khởi tạo toàn bộ cấu trúc thư mục cho Phân hệ IV!")
