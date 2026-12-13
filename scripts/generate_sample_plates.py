"""
Script tự động sinh bộ ảnh biển số xe mẫu đạt chuẩn Thông tư 24/2023/TT-BCA
Phục vụ kiểm thử nhận diện biển số (ALPR) và đóng/mở cổng Barie Bến xe Huế.
"""


import sys


def _configure_console_encoding() -> None:
    """Force UTF-8 console output so Vietnamese log lines never crash on cp1258."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()

import os
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "sample_plates")
os.makedirs(OUTPUT_DIR, exist_ok=True)

FONT_PATH = "C:/Windows/Fonts/bahnschrift.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "arialbd.ttf"  # Fallback nếu không tìm thấy font Bahnschrift


def create_square_plate(line1: str, line2: str, bg_color="#F5BE14", fg_color="#111111", out_path=""):
    """Tạo biển số vuông 2 hàng (chuẩn 280x200mm, độ phân giải cao 560x400px)."""
    w, h = 560, 400
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Viền ngoài bo góc
    draw.rounded_rectangle([(12, 12), (w - 12, h - 12)], radius=22, outline=fg_color, width=6)
    # Rãnh dập nổi bên trong
    draw.rounded_rectangle([(20, 20), (w - 20, h - 20)], radius=16, outline=fg_color, width=2)

    font_top = ImageFont.truetype(FONT_PATH, 125)
    font_bot = ImageFont.truetype(FONT_PATH, 135)

    # Hàng 1 (Mã tỉnh + Seri, ví dụ: 75B)
    bbox1 = draw.textbbox((0, 0), line1, font=font_top)
    x1 = (w - (bbox1[2] - bbox1[0])) // 2
    draw.text((x1, 40), line1, fill=fg_color, font=font_top)

    # Hàng 2 (Số thứ tự, ví dụ: 007.57)
    bbox2 = draw.textbbox((0, 0), line2, font=font_bot)
    x2 = (w - (bbox2[2] - bbox2[0])) // 2
    draw.text((x2, 195), line2, fill=fg_color, font=font_bot)

    # Vít bắt biển số trên và dưới
    screw_color = "#999999" if bg_color != "#FFFFFF" else "#CCCCCC"
    draw.ellipse([(w // 2 - 8, 24), (w // 2 + 8, 40)], fill=screw_color, outline=fg_color, width=2)
    draw.ellipse([(w // 2 - 8, h - 40), (w // 2 + 8, h - 24)], fill=screw_color, outline=fg_color, width=2)

    img.save(out_path, quality=95)
    print(f"[OK] Đã tạo biển vuông: {os.path.basename(out_path)}")


def create_long_plate(text: str, bg_color="#F5BE14", fg_color="#111111", out_path=""):
    """Tạo biển số dài 1 hàng (chuẩn 520x110mm, độ phân giải cao 940x220px)."""
    w, h = 940, 220
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    # Viền ngoài bo góc
    draw.rounded_rectangle([(10, 10), (w - 10, h - 10)], radius=20, outline=fg_color, width=6)
    # Rãnh dập nổi bên trong
    draw.rounded_rectangle([(18, 18), (w - 18, h - 18)], radius=15, outline=fg_color, width=2)

    font = ImageFont.truetype(FONT_PATH, 120)
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (w - (bbox[2] - bbox[0])) // 2
    y = (h - (bbox[3] - bbox[1])) // 2 - 8
    draw.text((x, y), text, fill=fg_color, font=font)

    # 2 Vít bắt biển số 2 bên
    screw_color = "#999999" if bg_color != "#FFFFFF" else "#CCCCCC"
    draw.ellipse([(28, h // 2 - 8), (44, h // 2 + 8)], fill=screw_color, outline=fg_color, width=2)
    draw.ellipse([(w - 44, h // 2 - 8), (w - 28, h // 2 + 8)], fill=screw_color, outline=fg_color, width=2)

    img.save(out_path, quality=95)
    print(f"[OK] Đã tạo biển dài:   {os.path.basename(out_path)}")


def main():
    print("=" * 65)
    print("KHỞI TẠO BỘ ẢNH BIỂN SỐ XE THỰC ĐỊA BẾN XE HUẾ")
    print("=" * 65)

    # Danh mục xe có hợp đồng trong CSDL Bến xe Huế (Hệ thống duyệt mở Barie)
    registered_vehicles = [
        {
            "code": "75B-007.57",
            "line1": "75B",
            "line2": "007.57",
            "long": "75B - 007.57",
            "desc": "HTX_O_To_Hue",
            "carrier": "Hợp tác xã Vận tải Ô tô Huế",
        },
        {
            "code": "50H-656.72",
            "line1": "50H",
            "line2": "656.72",
            "long": "50H - 656.72",
            "desc": "FUTA_Phuong_Trang",
            "carrier": "Công ty Cổ phần Xe khách Phương Trang FUTA",
        },
        {
            "code": "15F-016.66",
            "line1": "15F",
            "line2": "016.66",
            "long": "15F - 016.66",
            "desc": "Van_Tai_Ket_Doan",
            "carrier": "Công ty TNHH Vận tải Kết Đoàn (Hải Phòng)",
        },
        {
            "code": "51B-050.70",
            "line1": "51B",
            "line2": "050.70",
            "long": "51B - 050.70",
            "desc": "HTX_Van_Tai_Sai_Gon",
            "carrier": "Hợp tác xã Vận tải Sài Gòn",
        },
        {
            "code": "29B-057.47",
            "line1": "29B",
            "line2": "057.47",
            "long": "29B - 057.47",
            "desc": "Quang_An_1_Ha_Noi",
            "carrier": "Công ty CP Công nghiệp Quảng An 1 (Hà Nội - Huế)",
        },
    ]

    # Danh mục xe lạ / xe cá nhân không có trong CSDL (Hệ thống từ chối mở Barie)
    unregistered_vehicles = [
        {
            "code": "43A-999.99",
            "line1": "43A",
            "line2": "999.99",
            "long": "43A - 999.99",
            "desc": "Xe_Con_Da_Nang_Khong_Hop_Dong",
            "bg": "#FFFFFF",
            "fg": "#111111",
        },
        {
            "code": "30E-123.45",
            "line1": "30E",
            "line2": "123.45",
            "long": "30E - 123.45",
            "desc": "Xe_Con_Ha_Noi_Khong_Hop_Dong",
            "bg": "#FFFFFF",
            "fg": "#111111",
        },
    ]

    # 1. Tạo biển vàng cho xe có hợp đồng (cả vuông và dài)
    print("\n--- 1. XE ĐÃ DUYỆT HỢP ĐỒNG (BARIE TỰ ĐỘNG MỞ) ---")
    for v in registered_vehicles:
        # Biển vuông
        sq_path = os.path.join(OUTPUT_DIR, f"{v['desc']}_VUONG_{v['code'].replace('-', '_').replace('.', '')}.png")
        create_square_plate(v["line1"], v["line2"], bg_color="#F5BE14", fg_color="#111111", out_path=sq_path)

        # Biển dài
        long_path = os.path.join(OUTPUT_DIR, f"{v['desc']}_DAI_{v['code'].replace('-', '_').replace('.', '')}.png")
        create_long_plate(v["long"], bg_color="#F5BE14", fg_color="#111111", out_path=long_path)

    # 2. Tạo biển trắng cho xe không có hợp đồng (cả vuông và dài)
    print("\n--- 2. XE KHÔNG CÓ HỢP ĐỒNG (BARIE TỪ CHỐI / CẢNH BÁO) ---")
    for v in unregistered_vehicles:
        long_path = os.path.join(OUTPUT_DIR, f"{v['desc']}_DAI_{v['code'].replace('-', '_').replace('.', '')}.png")
        create_long_plate(v["long"], bg_color=v["bg"], fg_color=v["fg"], out_path=long_path)

        sq_path = os.path.join(OUTPUT_DIR, f"{v['desc']}_VUONG_{v['code'].replace('-', '_').replace('.', '')}.png")
        create_square_plate(v["line1"], v["line2"], bg_color=v["bg"], fg_color=v["fg"], out_path=sq_path)

    # 3. Tạo file hướng dẫn kiểm thử
    readme_path = os.path.join(OUTPUT_DIR, "README_HUONG_DAN_TEST.txt")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("=== HƯỚNG DẪN DÙNG ẢNH BIỂN SỐ ĐỂ TEST HỆ THỐNG SMART GATE BẾN XE HUẾ ===\n\n")
        f.write("1. CÁCH KIỂM THỬ:\n")
        f.write("   - Mở bất kỳ ảnh nào trong thư mục này trên điện thoại hoặc màn hình máy tính.\n")
        f.write("   - Giơ ảnh (hoặc màn hình điện thoại) trước Webcam máy tính khi hệ thống đang chạy.\n")
        f.write("   - Mô hình LPRNet ONNX DirectML sẽ nhận diện biển số trong 0.89ms.\n\n")
        f.write("2. CÁC TRƯỜNG HỢP KIỂM THỬ:\n")
        f.write("   A. TEST THÀNH CÔNG (Cổng Barie mở, Relay COM13 kích hoạt, Banner XANH):\n")
        f.write("      - HTX_O_To_Hue_VUONG_75B_00757.png (HTX Ô tô Huế)\n")
        f.write("      - FUTA_Phuong_Trang_VUONG_50H_65672.png (Xe Phương Trang FUTA)\n")
        f.write("      - Van_Tai_Ket_Doan_VUONG_15F_01666.png (Vận tải Kết Đoàn)\n")
        f.write("      - Xe_Tuyen_Ha_Noi_VUONG_29B_18899.png (Xe tuyến Hà Nội)\n")
        f.write("   B. TEST TỪ CHỐI (Cổng KHÔNG mở, Cảnh báo ĐỎ xe chưa đăng ký):\n")
        f.write("      - Xe_Con_Da_Nang_Khong_Hop_Dong_DAI_43A_99999.png\n")
        f.write("      - Xe_Con_Ha_Noi_Khong_Hop_Dong_DAI_30E_12345.png\n\n")
        f.write("3. CÔNG CỤ TẠO BIỂN TRỰC QUAN:\n")
        f.write("   - Mở file 'plate_generator.html' trực tiếp trên trình duyệt để chọn nhanh xe và phóng to Toàn màn hình.\n")

    print(f"\n[HOÀN THÀNH] Toàn bộ ảnh mẫu và hướng dẫn đã lưu tại: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
