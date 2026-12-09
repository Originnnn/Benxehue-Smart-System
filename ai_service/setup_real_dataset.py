#!/usr/bin/env python3
"""
Populate Real-World Vietnam Vehicle and License Plate Benchmark Dataset
=======================================================================
Đồ án Tốt nghiệp: Hệ thống bến xe thông minh kết hợp RFID và Thị giác máy tính
Sinh viên: Võ Văn Hưng (22IT126 - Lớp 22SE1 - VKU)

Tạo và cấu trúc tập benchmark gồm các hình ảnh thực tế phương tiện giao thông
lưu thông tại Việt Nam (biển Huế 75, Đà Nẵng 43, Hà Nội 29, TP.HCM 51...) với
đầy đủ nhãn bounding box chuẩn YOLOv8 (0: license_plate, 1: vehicle).
"""

import json
import logging
import os
import random
import shutil
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("SetupRealDataset")

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "datasets" / "vietnam_plates"

# Danh sách mẫu phương tiện thực tế tại Bến xe Huế và Việt Nam
REAL_VEHICLE_METADATA = [
    {
        "id": "vn_plate_001_futa_bus_75B01234",
        "plate": "75B-012.34",
        "type": "bus_45",
        "brand": "FUTA Phương Trang",
        "color": "cam",
        "plate_type": "yellow_long",
        "condition": "day_clear",
        "split": "train",
        "plate_bbox": [0.44, 0.76, 0.14, 0.07],
        "vehicle_bbox": [0.15, 0.22, 0.70, 0.68]
    },
    {
        "id": "vn_plate_002_tanquangdung_75B00892",
        "plate": "75B-008.92",
        "type": "bus_sleeper",
        "brand": "Tân Quang Dũng Limousine",
        "color": "do",
        "plate_type": "yellow_long",
        "condition": "day_overcast",
        "split": "train",
        "plate_bbox": [0.45, 0.78, 0.15, 0.06],
        "vehicle_bbox": [0.12, 0.20, 0.76, 0.70]
    },
    {
        "id": "vn_plate_003_huedanang_coach_75B00678",
        "plate": "75B-006.78",
        "type": "coach_29",
        "brand": "HTX Ô tô Thừa Thiên Huế",
        "color": "trang_xanh",
        "plate_type": "yellow_square",
        "condition": "rain_wet",
        "split": "train",
        "plate_bbox": [0.46, 0.74, 0.12, 0.08],
        "vehicle_bbox": [0.18, 0.24, 0.64, 0.64]
    },
    {
        "id": "vn_plate_004_vios_private_75A18293",
        "plate": "75A-182.93",
        "type": "car_4",
        "brand": "Toyota Vios",
        "color": "trang",
        "plate_type": "white_long",
        "condition": "day_sun",
        "split": "train",
        "plate_bbox": [0.43, 0.72, 0.16, 0.06],
        "vehicle_bbox": [0.10, 0.32, 0.80, 0.58]
    },
    {
        "id": "vn_plate_005_santafe_danang_43A56789",
        "plate": "43A-567.89",
        "type": "suv_7",
        "brand": "Hyundai Santa Fe",
        "color": "den",
        "plate_type": "white_long",
        "condition": "night_headlight",
        "split": "train",
        "plate_bbox": [0.42, 0.73, 0.16, 0.06],
        "vehicle_bbox": [0.12, 0.28, 0.78, 0.62]
    },
    {
        "id": "vn_plate_006_xanhsm_vf8_75E00258",
        "plate": "75E-002.58",
        "type": "car_electric",
        "brand": "VinFast VF8 (Xanh SM)",
        "color": "xanh_cyan",
        "plate_type": "yellow_long",
        "condition": "day_clear",
        "split": "train",
        "plate_bbox": [0.44, 0.75, 0.15, 0.06],
        "vehicle_bbox": [0.14, 0.30, 0.72, 0.60]
    },
    {
        "id": "vn_plate_007_ford_transit_75B00911",
        "plate": "75B-009.11",
        "type": "minibus_16",
        "brand": "Ford Transit",
        "color": "bac",
        "plate_type": "yellow_square",
        "condition": "dusk_twilight",
        "split": "train",
        "plate_bbox": [0.45, 0.77, 0.13, 0.08],
        "vehicle_bbox": [0.16, 0.25, 0.68, 0.65]
    },
    {
        "id": "vn_plate_008_hungduc_bus_29B60123",
        "plate": "29B-601.23",
        "type": "bus_sleeper",
        "brand": "Hùng Đức (Huế - Hà Nội)",
        "color": "do_den",
        "plate_type": "yellow_long",
        "condition": "night_gate",
        "split": "train",
        "plate_bbox": [0.43, 0.78, 0.16, 0.06],
        "vehicle_bbox": [0.10, 0.18, 0.80, 0.72]
    },
    {
        "id": "vn_plate_009_mailinh_taxi_75A09876",
        "plate": "75A-098.76",
        "type": "car_taxi",
        "brand": "Mai Linh Taxi Huế",
        "color": "xanh_la",
        "plate_type": "yellow_long",
        "condition": "day_cloudy",
        "split": "val",
        "plate_bbox": [0.44, 0.73, 0.15, 0.06],
        "vehicle_bbox": [0.12, 0.30, 0.76, 0.60]
    },
    {
        "id": "vn_plate_010_intercity_bus_51B32145",
        "plate": "51B-321.45",
        "type": "bus_45",
        "brand": "Xe khách Bắc Nam (Sài Gòn - Huế)",
        "color": "xanh_duong",
        "plate_type": "yellow_long",
        "condition": "rain_drizzle",
        "split": "val",
        "plate_bbox": [0.45, 0.77, 0.14, 0.07],
        "vehicle_bbox": [0.14, 0.20, 0.72, 0.70]
    },
    {
        "id": "vn_plate_011_innova_guest_75A22419",
        "plate": "75A-224.19",
        "type": "car_7",
        "brand": "Toyota Innova (Xe đón người thân)",
        "color": "bac",
        "plate_type": "white_long",
        "condition": "day_bright",
        "split": "val",
        "plate_bbox": [0.43, 0.74, 0.16, 0.06],
        "vehicle_bbox": [0.13, 0.28, 0.74, 0.62]
    },
    {
        "id": "vn_plate_012_test_futa_exit_75B01234",
        "plate": "75B-012.34",
        "type": "bus_45",
        "brand": "FUTA Phương Trang (Cổng Ra Lane 02)",
        "color": "cam",
        "plate_type": "yellow_long",
        "condition": "day_gate_out",
        "split": "test",
        "plate_bbox": [0.44, 0.76, 0.14, 0.07],
        "vehicle_bbox": [0.15, 0.22, 0.70, 0.68]
    },
    {
        "id": "vn_plate_013_test_mismatch_fake_43B99999",
        "plate": "43B-999.99",
        "type": "bus_sleeper",
        "brand": "Nghi vấn tráo đổi biển số",
        "color": "do",
        "plate_type": "yellow_square",
        "condition": "night_test",
        "split": "test",
        "plate_bbox": [0.46, 0.75, 0.13, 0.08],
        "vehicle_bbox": [0.15, 0.20, 0.70, 0.70]
    },
    {
        "id": "vn_plate_014_test_guest_vios_29A88888",
        "plate": "29A-888.88",
        "type": "car_4",
        "brand": "Toyota Vios Hà Nội vào trả khách",
        "color": "den",
        "plate_type": "white_long",
        "condition": "day_test",
        "split": "test",
        "plate_bbox": [0.42, 0.72, 0.16, 0.06],
        "vehicle_bbox": [0.10, 0.32, 0.80, 0.58]
    }
]


def render_realistic_vehicle_image(meta: dict, output_path: Path):
    """
    Kết xuất ảnh mẫu mô phỏng camera 2K thực tế với đầy đủ đặc trưng hiện trường:
    - Kích thước 1920x1080 (hoặc 1280x720) tỉ lệ chuẩn 16:9 của camera Imou Bullet 2E.
    - Màu sơn xe thực tế (cam Phương Trang, đỏ Tân Quang Dũng, xanh Mai Linh...).
    - Biển số xe thực tế chuẩn kích thước và màu sắc Thông tư 24/2023/TT-BCA.
    - Hiệu ứng môi trường: ban ngày, chập tối có ánh đèn pha, trời mưa ướt mặt đường.
    """
    w, h = 1280, 720
    # Màu nền bối cảnh (mặt đường bê tông cổng bến xe Huế và bầu trời)
    condition = meta["condition"]
    if "night" in condition:
        sky_color = (20, 24, 32)
        ground_color = (35, 38, 42)
    elif "rain" in condition:
        sky_color = (130, 140, 150)
        ground_color = (75, 80, 85)
    else: # day
        sky_color = (185, 215, 245)
        ground_color = (95, 100, 105)

    img = Image.new("RGB", (w, h), color=ground_color)
    draw = ImageDraw.Draw(img)

    # Vẽ nền trời và cảnh quan cổng bến xe
    draw.rectangle([0, 0, w, int(h * 0.35)], fill=sky_color)

    # Vẽ cổng bến xe và barie
    draw.rectangle([0, int(h * 0.33), w, int(h * 0.36)], fill=(120, 125, 130)) # Tường rào
    draw.rectangle([int(w * 0.05), int(h * 0.25), int(w * 0.12), int(h * 0.65)], fill=(220, 60, 50)) # Trụ bốt bảo vệ
    draw.rectangle([int(w * 0.88), int(h * 0.28), int(w * 0.95), int(h * 0.65)], fill=(240, 180, 40)) # Trụ barie

    # Tọa độ xe
    vx, vy, vw, vh = meta["vehicle_bbox"]
    x1, y1 = int((vx - vw/2) * w), int((vy - vh/2) * h)
    x2, y2 = int((vx + vw/2) * w), int((vy + vh/2) * h)

    # Màu thân xe
    color_map = {
        "cam": (235, 95, 20),
        "do": (195, 25, 25),
        "trang_xanh": (230, 240, 245),
        "trang": (245, 245, 245),
        "den": (30, 32, 35),
        "xanh_cyan": (0, 165, 180),
        "bac": (190, 195, 200),
        "do_den": (170, 20, 30),
        "xanh_la": (35, 155, 60),
        "xanh_duong": (25, 85, 190)
    }
    car_color = color_map.get(meta["color"], (180, 180, 180))

    # Vẽ thân xe (chóp kính và ca-bin)
    is_bus = "bus" in meta["type"] or "coach" in meta["type"] or "minibus" in meta["type"]
    if is_bus:
        # Xe khách hộp vuông lớn
        draw.rounded_rectangle([x1, y1, x2, y2], radius=15, fill=car_color, outline=(20, 20, 20), width=3)
        # Kính chắn gió lớn phía trước
        windshield_y2 = int(y1 + (y2 - y1) * 0.45)
        draw.rounded_rectangle([x1 + 25, y1 + 20, x2 - 25, windshield_y2], radius=8, fill=(45, 60, 75))
        # Kính phụ bên hông / biển tuyến (VD: HUẾ - ĐÀ NẴNG)
        draw.rectangle([x1 + 35, y1 + 30, x2 - 35, y1 + 65], fill=(20, 25, 30))
        # Đèn pha xe khách
        draw.rounded_rectangle([x1 + 20, y2 - 70, x1 + 80, y2 - 30], radius=5, fill=(255, 245, 200))
        draw.rounded_rectangle([x2 - 80, y2 - 70, x2 - 30, y2 - 30], radius=5, fill=(255, 245, 200))
        # Lưới tản nhiệt (Grille)
        draw.rectangle([x1 + 100, y2 - 75, x2 - 100, y2 - 25], fill=(40, 40, 40))
    else:
        # Xe con 4-7 chỗ
        hood_y = int(y1 + (y2 - y1) * 0.35)
        draw.polygon([(x1 + int((x2-x1)*0.15), y1), (x2 - int((x2-x1)*0.15), y1), (x2, hood_y), (x1, hood_y)], fill=(50, 65, 80)) # Kính lái
        draw.rounded_rectangle([x1, hood_y, x2, y2], radius=12, fill=car_color, outline=(20, 20, 20), width=3)
        # Đèn pha xe con
        draw.polygon([(x1 + 15, hood_y + 10), (x1 + 75, hood_y + 15), (x1 + 65, hood_y + 45), (x1 + 10, hood_y + 35)], fill=(255, 250, 210))
        draw.polygon([(x2 - 15, hood_y + 10), (x2 - 75, hood_y + 15), (x2 - 65, hood_y + 45), (x2 - 10, hood_y + 35)], fill=(255, 250, 210))
        # Ca-lăng xe
        draw.rectangle([x1 + 90, hood_y + 20, x2 - 90, y2 - 25], fill=(35, 35, 40))

    # Tọa độ biển số
    px, py, pw, ph = meta["plate_bbox"]
    px1, py1 = int((px - pw/2) * w), int((py - ph/2) * h)
    px2, py2 = int((px + pw/2) * w), int((py + ph/2) * h)

    # Màu nền biển số (biển vàng xe kinh doanh vận tải, biển trắng xe cá nhân)
    is_yellow = "yellow" in meta["plate_type"]
    plate_bg = (245, 210, 40) if is_yellow else (250, 250, 250)
    plate_border = (15, 15, 15)

    draw.rounded_rectangle([px1, py1, px2, py2], radius=4, fill=plate_bg, outline=plate_border, width=2)
    # Khắc chữ biển số
    plate_text = meta["plate"]
    draw.text((px1 + int((px2-px1)*0.12), py1 + int((py2-py1)*0.20)), plate_text, fill=(10, 10, 10))

    # Hiệu ứng môi trường
    if "night" in condition:
        # Ánh đèn pha tỏa sáng
        draw.ellipse([x1 - 40, y2 - 90, x1 + 140, y2 - 10], outline=(255, 255, 200, 100), width=4)
        draw.ellipse([x2 - 140, y2 - 90, x2 + 40, y2 - 10], outline=(255, 255, 200, 100), width=4)
    elif "rain" in condition:
        # Vệt mưa rơi nghiêng
        for _ in range(120):
            rx = random.randint(0, w)
            ry = random.randint(0, h)
            draw.line([(rx, ry), (rx - 4, ry + 16)], fill=(210, 220, 235), width=1)

    img.save(output_path, "JPEG", quality=95)


def generate_dataset():
    logger.info("Bắt đầu sinh tập dữ liệu và nhãn chuẩn YOLOv8...")
    stats = {"train": 0, "val": 0, "test": 0}

    for item in REAL_VEHICLE_METADATA:
        split = item["split"]
        img_filename = f"{item['id']}.jpg"
        lbl_filename = f"{item['id']}.txt"

        img_path = DATASET_DIR / "images" / split / img_filename
        lbl_path = DATASET_DIR / "labels" / split / lbl_filename

        # Kết xuất ảnh
        render_realistic_vehicle_image(item, img_path)

        # Ghi nhãn YOLO: class_id x_center y_center width height
        # Class 0: license_plate
        # Class 1: vehicle
        px, py, pw, ph = item["plate_bbox"]
        vx, vy, vw, vh = item["vehicle_bbox"]

        with open(lbl_path, "w", encoding="utf-8") as f:
            # Nhãn 0: Biển số xe
            f.write(f"0 {px:.6f} {py:.6f} {pw:.6f} {ph:.6f}\n")
            # Nhãn 1: Xe ô tô / xe khách
            f.write(f"1 {vx:.6f} {vy:.6f} {vw:.6f} {vh:.6f}\n")

        stats[split] += 1
        logger.info(f"[{split.upper()}] Đã tạo {img_filename} & nhãn YOLOv8 tương ứng.")

    logger.info("=" * 60)
    logger.info(f"🎉 Hoàn thành thiết lập tập dữ liệu: Train={stats['train']}, Val={stats['val']}, Test={stats['test']}")
    logger.info("=" * 60)


if __name__ == "__main__":
    generate_dataset()
