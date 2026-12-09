# Module Thu nhận Video & Xử lý Hình ảnh Cổng Bến xe (AI Service)

Thư mục này chứa các module Python phục vụ thu nhận luồng video RTSP trực tiếp từ camera Imou Bullet 2E tại bốt bảo vệ cổng Vào/Ra Bến xe Huế và bộ công cụ trích xuất dữ liệu hình ảnh.

---

## 1. Cài đặt Môi trường
Cài đặt các gói thư viện cần thiết:
```bash
pip install -r requirements.txt
```

---

## 2. Hướng dẫn Sử dụng

### A. Đọc luồng RTSP thời gian thực (`stream_reader.py`)
Module này chạy đa luồng (Threaded Frame Grabber) giúp loại bỏ hoàn toàn độ trễ tích lũy trong bộ đệm video của OpenCV, tự động kết nối lại khi mạng LAN bến xe chập chờn.

* **Cú pháp kiểm tra luồng RTSP:**
```bash
python stream_reader.py --url "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --name "CAM_IN_01"
```

* **Hiển thị giao diện xem thử trực tiếp (GUI):**
```bash
python stream_reader.py --url "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --name "CAM_IN_01" --display
```

---

### B. Trích xuất khung hình tự động tạo Dataset (`extract_frames.py`)
Công cụ trích xuất ảnh từ file video hoặc luồng RTSP, tích hợp bộ lọc độ mờ (Laplacian Variance) để tự động loại bỏ các khung hình bị rung nhòe khi xe di chuyển nhanh.

* **Trích xuất từ file video đã quay tại bến (Ban ngày):**
```bash
python extract_frames.py --source "path/to/video_ban_ngay.mp4" --condition day --output dataset/raw --max 150
```

* **Trích xuất từ file video ban đêm (có đèn Spotlight):**
```bash
python extract_frames.py --source "path/to/video_ban_dem.mp4" --condition night --output dataset/raw --max 100
```

* **Trích xuất từ luồng RTSP trực tiếp:**
```bash
python extract_frames.py --source "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --condition rain --output dataset/raw
```

* **Cấu trúc dữ liệu đầu ra:**
```
dataset/raw/
├── day/
│   ├── day_20261028_091520_0001.jpg
│   ├── day_20261028_091522_0002.jpg
│   └── metadata.json
├── night/
└── rain/
```
