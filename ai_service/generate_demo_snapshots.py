"""
Tự động tạo bộ ảnh chụp Camera giám sát AI (CCTV Security Snapshots)
dành cho giao diện Giám sát Cổng Real-time tại Bến xe Huế
Phục vụ chạy Demo mô phỏng khi chưa lắp camera vật lý
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import os
from PIL import Image, ImageDraw, ImageFont

def create_cctv_frame(
    width=1280,
    height=720,
    gate_name="CAM_IN_01 (2K 4.0MP)",
    lane_title="CỔNG VÀO - LÀN 01",
    scenario="idle", # idle, futa_verified, mismatch_alert, guest_camera_only, bus_exit
    plate_text="CHỜ XE...",
    plate_color="yellow", # yellow, white
    operator_text="",
    confidence_text="96%",
    status_label="VERIFIED",
    status_color=(16, 185, 129), # RGB
    fee_text="",
):
    # 1. Tạo ảnh nền camera an ninh (Asphalt road + Gate perspective)
    img = Image.new("RGB", (width, height), (22, 27, 34))
    draw = ImageDraw.Draw(img)

    # Gradient nền trời và nhà ga bến xe phía xa
    for y in range(int(height * 0.45)):
        ratio = y / (height * 0.45)
        r = int(15 + ratio * 20)
        g = int(23 + ratio * 25)
        b = int(42 + ratio * 30)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Mái che bến xe phía xa (Canopy)
    canopy_top = int(height * 0.22)
    canopy_bot = int(height * 0.45)
    draw.polygon([
        (0, canopy_top), (width, canopy_top - 20),
        (width, canopy_bot), (0, canopy_bot)
    ], fill=(30, 41, 59))
    draw.line([(0, canopy_bot), (width, canopy_bot), (width, canopy_bot - 4), (0, canopy_bot - 4)], fill=(15, 23, 42))

    # Mặt đường nhựa bốt gác (Road perspective)
    road_top = int(height * 0.45)
    draw.polygon([
        (int(width * 0.15), road_top), (int(width * 0.85), road_top),
        (width + 50, height), (-50, height)
    ], fill=(40, 48, 60))

    # Vạch sơn kẻ làn đường vàng/trắng (Lane markings)
    draw.polygon([
        (int(width * 0.48), road_top), (int(width * 0.52), road_top),
        (int(width * 0.54), height), (int(width * 0.46), height)
    ], fill=(234, 179, 8, 180)) # Vạch vàng giữa làn

    # Vạch giới hạn dừng xe (Stop line)
    stop_y = int(height * 0.78)
    draw.rectangle([
        int(width * 0.12), stop_y,
        int(width * 0.88), stop_y + 12
    ], fill=(241, 245, 249))

    # Vỉa hè & bốt gác bảo vệ bên trái
    draw.polygon([
        (-20, road_top + 40), (int(width * 0.18), road_top + 40),
        (int(width * 0.25), height), (-20, height)
    ], fill=(51, 65, 85))

    # Bốt gác bảo vệ (Security Booth)
    booth_x1, booth_y1 = int(width * 0.02), int(height * 0.35)
    booth_x2, booth_y2 = int(width * 0.16), int(height * 0.75)
    draw.rectangle([booth_x1, booth_y1, booth_x2, booth_y2], fill=(71, 85, 105), outline=(100, 116, 139), width=2)
    # Cửa kính bốt gác
    draw.rectangle([booth_x1 + 10, booth_y1 + 15, booth_x2 - 10, booth_y1 + 75], fill=(148, 163, 184), outline=(30, 41, 59), width=2)

    # Trụ Barie tự động (Barrier Cabinet bên phải)
    pillar_x1 = int(width * 0.82)
    pillar_y1 = int(height * 0.52)
    pillar_x2 = int(width * 0.87)
    pillar_y2 = int(height * 0.80)
    draw.rectangle([pillar_x1, pillar_y1, pillar_x2, pillar_y2], fill=(245, 158, 11), outline=(217, 119, 6), width=2)
    # Đèn tín hiệu trên đỉnh trụ barie
    light_color = (34, 197, 94) if scenario in ['futa_verified', 'guest_camera_only'] or (scenario == 'bus_exit' and fee_text == 'PAID') else (239, 68, 68)
    draw.ellipse([pillar_x1 + 10, pillar_y1 + 10, pillar_x2 - 10, pillar_y1 + 32], fill=light_color)

    # Cần barie chắn ngang (nếu đóng) hoặc nâng góc 85 độ (nếu mở)
    is_open = (scenario in ['futa_verified', 'guest_camera_only'])
    if not is_open:
        # Cần chắn ngang (CLOSED)
        arm_y = pillar_y1 + 25
        for i in range(pillar_x1 - 10, int(width * 0.35), -24):
            draw.rectangle([i - 12, arm_y - 6, i, arm_y + 6], fill=(239, 68, 68))
            draw.rectangle([i - 24, arm_y - 6, i - 12, arm_y + 6], fill=(255, 255, 255))
    else:
        # Cần dựng đứng (OPEN 90 DEG)
        for i in range(pillar_y1 + 20, pillar_y1 - 180, -24):
            draw.rectangle([pillar_x1 - 4, i - 12, pillar_x1 + 8, i], fill=(239, 68, 68))
            draw.rectangle([pillar_x1 - 4, i - 24, pillar_x1 + 8, i - 12], fill=(255, 255, 255))

    # Font chữ
    font_large = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
    font_med = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
    font_mono = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
    font_sm = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
    font_plate = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)

    # 2. VẼ PHƯƠNG TIỆN THEO KỊCH BẢN (VEHICLE RENDERING)
    if scenario in ['futa_verified', 'bus_exit']:
        # XE KHÁCH 45 CHỖ PHƯƠNG TRANG (FUTA BUS - ĐỎ TRẮNG)
        bx1, by1 = int(width * 0.30), int(height * 0.32)
        bx2, by2 = int(width * 0.72), int(height * 0.82)
        
        # Thân xe đỏ đặc trưng FUTA
        draw.rounded_rectangle([bx1, by1, bx2, by2], radius=18, fill=(220, 38, 38), outline=(153, 27, 27), width=3)
        # Nóc xe trắng
        draw.rounded_rectangle([bx1, by1, bx2, by1 + 45], radius=10, fill=(248, 250, 252))
        # Kính lái chắn gió lớn
        draw.rounded_rectangle([bx1 + 18, by1 + 55, bx2 - 18, by1 + 175], radius=12, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
        # Banner Phương Trang trên kính
        draw.rectangle([bx1 + 50, by1 + 65, bx2 - 50, by1 + 105], fill=(234, 88, 12))
        draw.text((bx1 + 90, by1 + 72), "PHƯƠNG TRANG - FUTA BUS LINES", font=font_med, fill=(255, 255, 255))

        # Cụm gương chiếu hậu 2 bên
        draw.rectangle([bx1 - 25, by1 + 70, bx1 - 5, by1 + 150], fill=(220, 38, 38))
        draw.rectangle([bx2 + 5, by1 + 70, bx2 + 25, by1 + 150], fill=(220, 38, 38))

        # Lưới tản nhiệt mạ chrome & Logo FUTA
        draw.rounded_rectangle([bx1 + 80, by2 - 120, bx2 - 80, by2 - 60], radius=8, fill=(30, 41, 59))
        draw.ellipse([bx1 + int((bx2 - bx1)/2) - 22, by2 - 105, bx1 + int((bx2 - bx1)/2) + 22, by2 - 75], fill=(245, 158, 11))
        
        # Đèn pha LED 2 bên
        draw.rounded_rectangle([bx1 + 25, by2 - 110, bx1 + 75, by2 - 70], radius=6, fill=(254, 240, 138), outline=(202, 138, 4), width=2)
        draw.rounded_rectangle([bx2 - 75, by2 - 110, bx2 - 25, by2 - 70], radius=6, fill=(254, 240, 138), outline=(202, 138, 4), width=2)

        # Cản trước & Vị trí gắn biển số
        draw.rectangle([bx1 + 20, by2 - 55, bx2 - 20, by2], fill=(15, 23, 42))
        
        # Tọa độ Biển số xe
        px1, py1 = int(bx1 + (bx2 - bx1)/2 - 110), by2 - 50
        px2, py2 = int(bx1 + (bx2 - bx1)/2 + 110), by2 - 10

    elif scenario == 'mismatch_alert':
        # XE Ô TÔ CON MÀU ĐEN (SEDAN BLACK)
        bx1, by1 = int(width * 0.34), int(height * 0.44)
        bx2, by2 = int(width * 0.68), int(height * 0.82)
        
        draw.rounded_rectangle([bx1, by1, bx2, by2], radius=15, fill=(17, 24, 39), outline=(55, 65, 81), width=3)
        draw.rounded_rectangle([bx1 + 30, by1 + 20, bx2 - 30, by1 + 110], radius=10, fill=(31, 41, 55)) # Kính lái
        draw.rounded_rectangle([bx1 + 60, by2 - 90, bx2 - 60, by2 - 45], radius=6, fill=(31, 41, 55)) # Ca lăng
        draw.rounded_rectangle([bx1 + 20, by2 - 80, bx1 + 55, by2 - 50], radius=4, fill=(254, 240, 138)) # Đèn pha
        draw.rounded_rectangle([bx2 - 55, by2 - 80, bx2 - 20, by2 - 50], radius=4, fill=(254, 240, 138))

        px1, py1 = int(bx1 + (bx2 - bx1)/2 - 95), by2 - 45
        px2, py2 = int(bx1 + (bx2 - bx1)/2 + 95), by2 - 12

    elif scenario == 'guest_camera_only':
        # XE KHÁCH 16 CHỖ HOẶC XE CON MÀU TRẮNG BẠC
        bx1, by1 = int(width * 0.32), int(height * 0.38)
        bx2, by2 = int(width * 0.70), int(height * 0.82)
        
        draw.rounded_rectangle([bx1, by1, bx2, by2], radius=16, fill=(226, 232, 240), outline=(148, 163, 184), width=3)
        draw.rounded_rectangle([bx1 + 25, by1 + 40, bx2 - 25, by1 + 140], radius=10, fill=(30, 41, 59)) # Kính
        draw.rounded_rectangle([bx1 + 70, by2 - 100, bx2 - 70, by2 - 50], radius=6, fill=(71, 85, 105)) # Grille
        draw.rounded_rectangle([bx1 + 20, by2 - 90, bx1 + 60, by2 - 55], radius=4, fill=(254, 240, 138))
        draw.rounded_rectangle([bx2 - 60, by2 - 90, bx2 - 20, by2 - 55], radius=4, fill=(254, 240, 138))

        px1, py1 = int(bx1 + (bx2 - bx1)/2 - 95), by2 - 48
        px2, py2 = int(bx1 + (bx2 - bx1)/2 + 95), by2 - 15

    # 3. VẼ BIỂN SỐ VÀ BOUNDING BOX YOLOV8 (KHI CÓ XE)
    if scenario != 'idle':
        # Biển số nền vàng chữ đen hoặc nền trắng chữ đen chuẩn BCA
        bg_plate = (250, 204, 21) if plate_color == 'yellow' else (255, 255, 255)
        fg_plate = (15, 23, 42)
        draw.rounded_rectangle([px1, py1, px2, py2], radius=4, fill=bg_plate, outline=(100, 116, 139), width=2)
        
        # Quốc huy chìm nhỏ giữa biển số
        draw.ellipse([px1 + int((px2 - px1)/2) - 4, py1 + 8, px1 + int((px2 - px1)/2) + 4, py1 + 16], fill=(220, 38, 38))
        # Chuỗi số biển số xe
        draw.text((px1 + 14, py1 + 2), plate_text, font=font_med, fill=fg_plate)

        # KHUNG NHẬN DIỆN THỊ GIÁC MÁY TÍNH YOLOV8 (BOUNDING BOX)
        bbox_color = status_color
        # 4 Góc viền vuông (Corner brackets)
        corner_len = 25
        # Top-left
        draw.line([(px1 - 10, py1 - 10), (px1 - 10 + corner_len, py1 - 10)], fill=bbox_color, width=4)
        draw.line([(px1 - 10, py1 - 10), (px1 - 10, py1 - 10 + corner_len)], fill=bbox_color, width=4)
        # Top-right
        draw.line([(px2 + 10, py1 - 10), (px2 + 10 - corner_len, py1 - 10)], fill=bbox_color, width=4)
        draw.line([(px2 + 10, py1 - 10), (px2 + 10, py1 - 10 + corner_len)], fill=bbox_color, width=4)
        # Bot-left
        draw.line([(px1 - 10, py2 + 10), (px1 - 10 + corner_len, py2 + 10)], fill=bbox_color, width=4)
        draw.line([(px1 - 10, py2 + 10), (px1 - 10, py2 + 10 - corner_len)], fill=bbox_color, width=4)
        # Bot-right
        draw.line([(px2 + 10, py2 + 10), (px2 + 10 - corner_len, py2 + 10)], fill=bbox_color, width=4)
        draw.line([(px2 + 10, py2 + 10), (px2 + 10, py2 + 10 - corner_len)], fill=bbox_color, width=4)

        # Tag nhãn AI YOLOv8 trên Bounding Box
        label_text = f"ALPR: {plate_text} [{confidence_text}] | {status_label}"
        draw.rectangle([px1 - 10, py1 - 38, px1 - 10 + len(label_text)*11 + 20, py1 - 10], fill=bbox_color)
        draw.text((px1 - 4, py1 - 34), label_text, font=font_sm, fill=(255, 255, 255))

        # Khung hình Crop phóng to biển số góc phải bên dưới (In-set Plate Crop)
        crop_w, crop_h = 280, 110
        crop_x = width - crop_w - 20
        crop_y = height - crop_h - 20
        draw.rounded_rectangle([crop_x, crop_y, crop_x + crop_w, crop_y + crop_h], radius=10, fill=(15, 23, 42, 230), outline=bbox_color, width=2)
        draw.text((crop_x + 12, crop_y + 8), "CHI TIẾT BIỂN SỐ (ALPR CROP)", font=font_sm, fill=(148, 163, 184))
        
        # Biển số phóng to nét căng
        draw.rounded_rectangle([crop_x + 12, crop_y + 35, crop_x + crop_w - 12, crop_y + crop_h - 12], radius=6, fill=bg_plate, outline=(15, 23, 42), width=2)
        draw.text((crop_x + 35, crop_y + 40), plate_text, font=font_plate, fill=fg_plate)

    # 4. LỚP PHỦ GIAO DIỆN CAMERA AN NINH CHUẨN QUỐC TẾ (OSD CCTV OVERLAY)
    # Header OSD góc trái trên
    draw.rectangle([0, 0, width, 45], fill=(15, 23, 42, 220))
    # Chấm đỏ REC nhấp nháy
    draw.ellipse([20, 16, 32, 28], fill=(239, 68, 68))
    draw.text((40, 12), "LIVE", font=font_med, fill=(239, 68, 68))
    draw.text((105, 12), f"{gate_name} | {lane_title}", font=font_large, fill=(241, 245, 249))

    # Header OSD góc phải trên (Thông số kỹ thuật luồng RTSP)
    osd_tech = "2026-10-28 15:56:00 | 25.0 FPS | 4096 Kbps | H.265 QHD"
    draw.text((width - 550, 14), osd_tech, font=font_mono, fill=(148, 163, 184))

    # Grid tâm ngắm chữ thập ALPR (Target Reticle)
    cx, cy = int(width / 2), int(height * 0.62)
    reticle_color = (16, 185, 129, 120) if scenario != 'idle' else (148, 163, 184, 80)
    draw.line([(cx - 30, cy), (cx + 30, cy)], fill=reticle_color, width=1)
    draw.line([(cx, cy - 30), (cx, cy + 30)], fill=reticle_color, width=1)
    draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], outline=reticle_color, width=1)

    # Thanh trạng thái dưới đáy
    draw.rectangle([0, height - 32, width, height], fill=(15, 23, 42, 220))
    footer_text = f"BẾN XE PHÍA NAM - HUẾ | AI YOLOv8 ENGINE | TÍN HIỆU: HOÀN HẢO" if scenario != 'idle' else "BẾN XE PHÍA NAM - HUẾ | CHỜ XE TIẾP CẬN CỔNG..."
    draw.text((25, height - 26), footer_text, font=font_sm, fill=(203, 213, 225))

    return img


def main():
    out_dir = "c:/Users/vohun/OneDrive/Máy tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/public/snapshots"
    os.makedirs(out_dir, exist_ok=True)
    print(f"Creating snapshots in {out_dir}...")

    # 1. Ảnh chờ Làn 01 (Cổng Vào)
    img_idle_in = create_cctv_frame(
        gate_name="CAM_IN_01 (2K 4.0MP)",
        lane_title="CỔNG VÀO - LÀN 01",
        scenario="idle"
    )
    img_idle_in.save(os.path.join(out_dir, "cctv_lane_in_idle.jpg"), quality=92)
    print("[OK] Created cctv_lane_in_idle.jpg")

    # 2. Ảnh chờ Làn 02 (Cổng Ra)
    img_idle_out = create_cctv_frame(
        gate_name="CAM_OUT_01 (2K 4.0MP)",
        lane_title="CỔNG RA - LÀN 02",
        scenario="idle"
    )
    img_idle_out.save(os.path.join(out_dir, "cctv_lane_out_idle.jpg"), quality=92)
    print("[OK] Created cctv_lane_out_idle.jpg")

    # 3. Kịch bản 1: Xe FUTA 75B01234 Vào Bến (VERIFIED)
    img_futa = create_cctv_frame(
        gate_name="CAM_IN_01 (2K 4.0MP)",
        lane_title="CỔNG VÀO - LÀN 01",
        scenario="futa_verified",
        plate_text="75B-012.34",
        plate_color="yellow",
        operator_text="Phương Trang (FUTA)",
        confidence_text="96.4%",
        status_label="VERIFIED (KHỚP RFID)",
        status_color=(16, 185, 129), # Green
    )
    img_futa.save(os.path.join(out_dir, "demo_futa_75B01234.jpg"), quality=92)
    print("[OK] Created demo_futa_75B01234.jpg")

    # 4. Kịch bản 2: Cảnh báo tráo thẻ Mismatch (MISMATCH ALERT)
    img_mismatch = create_cctv_frame(
        gate_name="CAM_IN_01 (2K 4.0MP)",
        lane_title="CỔNG VÀO - LÀN 01",
        scenario="mismatch_alert",
        plate_text="43A-567.89",
        plate_color="white",
        confidence_text="94.2%",
        status_label="MISMATCH (LỆCH THẺ RFID!)",
        status_color=(239, 68, 68), # Red
    )
    img_mismatch.save(os.path.join(out_dir, "demo_mismatch_43A56789.jpg"), quality=92)
    print("[OK] Created demo_mismatch_43A56789.jpg")

    # 5. Kịch bản 3: Xe khách vãng lai (CAMERA ONLY)
    img_guest = create_cctv_frame(
        gate_name="CAM_IN_01 (2K 4.0MP)",
        lane_title="CỔNG VÀO - LÀN 01",
        scenario="guest_camera_only",
        plate_text="75A-123.45",
        plate_color="white",
        confidence_text="92.8%",
        status_label="CAMERA ONLY (VÉ LƯỢT)",
        status_color=(245, 158, 11), # Amber
    )
    img_guest.save(os.path.join(out_dir, "demo_guest_75A12345.jpg"), quality=92)
    print("[OK] Created demo_guest_75A12345.jpg")

    # 6. Kịch bản 4: Xe FUTA Ra Bến tính cước (BUS EXIT BILLING)
    img_exit = create_cctv_frame(
        gate_name="CAM_OUT_01 (2K 4.0MP)",
        lane_title="CỔNG RA - LÀN 02",
        scenario="bus_exit",
        plate_text="75B-012.34",
        plate_color="yellow",
        operator_text="Phương Trang (FUTA)",
        confidence_text="97.1%",
        status_label="CHECKOUT (ĐỖ 150m - 70.000đ)",
        status_color=(59, 130, 246), # Blue
        fee_text="70000"
    )
    img_exit.save(os.path.join(out_dir, "demo_exit_75B01234.jpg"), quality=92)
    print("[OK] Created demo_exit_75B01234.jpg")

    print("\n[SUCCESS] Toàn bộ 6 ảnh chụp Camera an ninh AI đã được khởi tạo thành công 100%!")

if __name__ == "__main__":
    main()
