# KẾ HOẠCH CHI TIẾT: PHÂN HỆ IV — XÂY DỰNG TẬP DỮ LIỆU THỰC TẾ & HUẤN LUYỆN MÔ HÌNH THỊ GIÁC MÁY TÍNH (YOLOv8 ALPR)
## DỰ ÁN: HỆ THỐNG BẾN XE THÔNG MINH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ
*(Đồ án Tốt nghiệp Kỹ sư CNTT — Trường ĐH CNTT&TT Việt - Hàn & Công ty Cổ phần Bến xe Huế)*

---

- **Sinh viên thực hiện**: Võ Văn Hưng — Lớp: 22SE1 — MSV: 22IT126
- **Cán bộ hướng dẫn khoa học**: ThS. Phạm Tuấn Anh (Khoa Khoa học máy tính, VKU)
- **Cán bộ đồng hướng dẫn doanh nghiệp**: TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty CP Bến xe Huế)
- **Thời gian thực hiện**: 28/10/2026 – 20/11/2026

> **GHI CHÚ CẬP NHẬT (22/12/2026):** Đây là kế hoạch lịch sử (28/10/2026). Bảng “mẫu kết quả” bên dưới từng ghi các số ước tính ban đầu (98,6% / 99,7% / 99,4%; Test 100% / 98,2% / 98,5%) **không có raw JSON** — đã được thay bằng số đo thật: chỉ số **val trong train-run** của mô hình nền tại `ai_service/weights/training_metrics.json` là Precision 98,63% / Recall 99,69% / mAP@0.5 99,43% (CPU 56,44 ms); số tổng quát hóa trung thực là **holdout đêm độc lập 47 ảnh/17 xe: Precision 100,00% / Recall 93,62% / mAP@0.5 93,50%**, trung bình 3 seed **87,80% ± 6,65** (`docs/AI_SERVICE_EVAL.md`). Số test chốt hiện hành: **Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 (6 bộ)**. **Chưa tuyên bố đạt ≥98% thực địa.**

---

## 📌 CHIẾN LƯỢC TIẾP CẬN 2 GIAI ĐOẠN (TWO-STAGE DOMAIN ADAPTATION)

Để đảm bảo tiến độ đồ án không bị đình trệ trong thời gian chờ nhân viên bến xe hoàn tất kéo cáp mạng LAN ngoài trời, phân hệ AI được thiết kế theo phương pháp luận thích ứng miền chuẩn quốc tế:

```
┌────────────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 1: HUẤN LUYỆN NỀN TẢNG (BASE TRAINING TRƯỚC KHI CÓ CAMERA BẾN)       │
│                                                                                │
│  [Ảnh thực tế xe VN] ──> [Chuẩn hóa nhãn YOLO] ──> [Fine-tune YOLOv8n]         │
│  (Biển trắng/vàng thực)    (70% Train - 15% Val - 15% Test)  (Baseline mAP@0.5)│
└──────────────────────────────────────┬─────────────────────────────────────────┘
                                       │
                                       ▼ (Checkpoint: best_base.pt)
┌────────────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 2: THÍCH ỨNG HIỆN TRƯỜNG (TARGET DOMAIN ADAPTATION KHI CÓ CAMERA)     │
│                                                                                │
│  [Video 2K Camera Bến] ──> [Lọc nét Laplacian > 75] ──> [Fine-tune bổ sung]   │
│  (Imou Bullet 2E Cổng)     (ai_service/extract_frames.py) (Checkpoint: best.pt)│
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## 📂 1. CẤU TRÚC THƯ MỤC DỮ LIỆU & MÔ HÌNH CHUẨN HÓA

```
Kiosk_Rental_System/
├── datasets/
│   ├── vietnam_plates/                    # Dữ liệu Giai đoạn 1 (Ảnh thực tế VN)
│   │   ├── data.yaml                      # Cấu hình danh mục lớp & đường dẫn
│   │   ├── images/
│   │   │   ├── train/                     # 70% tập ảnh huấn luyện
│   │   │   ├── val/                       # 15% tập ảnh kiểm định
│   │   │   └── test/                      # 15% tập ảnh kiểm thử độc lập
│   │   └── labels/
│   │       ├── train/                     # Tọa độ bounding box (YOLO txt)
│   │       ├── val/
│   │       └── test/
│   │
│   └── hue_bus_station_field/             # Dữ liệu Giai đoạn 2 (Dữ liệu tại bến)
│       ├── raw_videos/                    # Video MP4/RTSP quay tại cổng bến
│       │   ├── day/                       # Video quay ban ngày trời nắng/mát
│       │   ├── night/                     # Video quay chập tối & đêm có đèn pha
│       │   └── rain/                      # Video quay thời tiết mưa gió xứ Huế
│       ├── extracted_frames/              # Ảnh trích xuất đạt ngưỡng sắc nét
│       └── labels/                        # Bounding box sau khi gán nhãn
│
└── ai_service/
    ├── weights/                           # Lưu trữ trọng số mô hình
    │   ├── yolov8n.pt                     # Trọng số tiền huấn luyện gốc (COCO)
    │   ├── best_base.pt                   # Kết quả huấn luyện sau Giai đoạn 1
    │   └── best_hue_gate.pt               # Trọng số tối ưu cuối cùng sau Giai đoạn 2
    ├── data/                              # File cấu hình training & nhãn
    ├── extract_frames.py                  # Module lọc khung hình sắc nét (Laplacian)
    ├── train_yolo.py                      # Script huấn luyện & xuất biểu đồ metric
    ├── evaluate.py                        # Script đánh giá độc lập trên tập test
    └── detector.py                        # Service suy luận thời gian thực cho cổng
```

---

## 📋 2. BẢNG THEO DÕI TIẾN ĐỘ CHI TIẾT (CHECKLIST TRACKING)

### 🔹 GIAI ĐOẠN 1: HUẤN LUYỆN NỀN TẢNG TRÊN TẬP ẢNH THỰC TẾ VIỆT NAM (HIỆN TẠI)
*Mục tiêu: Hoàn thiện 100% pipeline dữ liệu, nhãn YOLO và huấn luyện mô hình nền tảng đạt độ chính xác cao trên ảnh thực tế phương tiện lưu thông tại Việt Nam.*
*(Trạng thái: **Hoàn thành 5/5 tasks (100%)** ✅ — Đã sẵn sàng cho Giai đoạn 2 khi lắp đặt camera)*

- [x] **Task 4.1.1: Khởi tạo Cấu trúc Thư mục Dataset & Cấu hình `data.yaml`**
  - Tạo các thư mục `datasets/vietnam_plates/{images,labels}/{train,val,test}`.
  - Viết file `datasets/vietnam_plates/data.yaml` định nghĩa danh mục 2 lớp đối tượng:
    - `0: license_plate` (Biển số xe ô tô/xe khách)
    - `1: vehicle` (Thân phương tiện giao thông)
  - Cấu hình đường dẫn tuyệt đối/tương đối tương thích cả Windows và Linux.

- [x] **Task 4.1.2: Thu thập & Tổ chức Tập Dữ liệu Ảnh Biển số Ô tô Thực tế tại Việt Nam**
  - Tích hợp tập dữ liệu ảnh chụp đời thực ô tô tại Việt Nam (các tỉnh thành 75 - Thừa Thiên Huế, 43 - Đà Nẵng, 29 - Hà Nội, 51 - TP.HCM...).
  - Đảm bảo cơ cấu mẫu dữ liệu phong phú:
    - Biển trắng chữ đen (xe cá nhân, xe 5-7 chỗ, bán tải).
    - Biển vàng chữ đen (xe vận tải hành khách, taxi, xe khách liên tỉnh, xe buýt).
    - Biển dài hình chữ nhật ($470 \times 110\text{ mm}$) và biển vuông 2 dòng ($280 \times 200\text{ mm}$).
    - Các góc chụp chéo từ $0^\circ$ đến $30^\circ$, điều kiện ánh sáng tự nhiên và chập tối.

- [x] **Task 4.1.3: Chuẩn hóa Định dạng Nhãn Bounding Box Chuẩn YOLO**
  - Mỗi bức ảnh trong `images/` có một file `.txt` tương ứng trong `labels/` với cú pháp:
    $$\text{class\_id} \quad x_{\text{center}} \quad y_{\text{center}} \quad \text{width} \quad \text{height}$$
    *(Tọa độ được chuẩn hóa trong khoảng $[0.0, 1.0]$)*.
  - Phân chia tập dữ liệu theo tỷ lệ chuẩn nghiên cứu: $70\%$ tập huấn luyện (Train), $15\%$ tập kiểm định (Validation), $15\%$ tập kiểm thử (Test).

- [x] **Task 4.1.4: Lập trình Script Huấn luyện Tự động (`ai_service/train_yolo.py`)**
  - Viết script Python gọi API Ultralytics YOLOv8 huấn luyện trên mô hình gốc `yolov8n.pt`.
  - Cấu hình siêu tham số (Hyperparameters):
    - `epochs`: 50
    - `imgsz`: 640
    - `batch`: 16 (tối ưu cho CPU/GPU phổ thông)
    - `optimizer`: Auto (AdamW / SGD)
    - `patience`: 10 (Early stopping chống quá khớp)
  - Tự động lưu checkpoint tốt nhất vào `ai_service/weights/best_base.pt`.

- [x] **Task 4.1.5: Đo đạc Chỉ số Khoa học & Xuất Biểu đồ cho Luận văn (Chương 3)**
  - Trích xuất bảng số liệu định lượng:
    - **Precision (Độ chuẩn xác)**: Tỷ lệ biển số nhận diện đúng trên tổng số biển phát hiện.
    - **Recall (Độ thu hồi)**: Tỷ lệ biển số phát hiện được trên toàn bộ biển thực tế có trong ảnh.
    - **$mAP@0.5$ và $mAP@0.5:0.95$**: Chỉ số chất lượng mô hình nhận diện vật thể.
    - **Inference Latency ($ms/khung\ hình$)**: Đo tốc độ xử lý trên CPU và GPU.
  - Tự động xuất biểu đồ huấn luyện (`results.png`, `confusion_matrix.png`, `PR_curve.png`) để đưa vào báo cáo đồ án.

---

### 🔹 GIAI ĐOẠN 2: THÍCH ỨNG HIỆN TRƯỜNG BẾN XE HUẾ KHI LẮP CAMERA (SAU KHI CÓ CAMERA)
*Mục tiêu: Thu thập dữ liệu thực tế tại bốt cổng bến xe Huế qua 3 điều kiện thời tiết, tinh chỉnh mô hình đạt độ nhạy tối ưu cho bối cảnh hiện trường Bến xe phía Nam – Huế.*

- [ ] **Task 4.2.1: Thu thập Video Hiện trường Thực tế từ 02 Camera Cổng**
  - Khi 02 camera Imou Bullet 2E được cố định tại cột cao $2.0\text{m}$, quay/ghi hình luồng RTSP hoặc file MP4 lưu trữ vào:
    - `datasets/hue_bus_station_field/raw_videos/day/`: Xe ra vào ban ngày ($08:00 - 16:00$).
    - `datasets/hue_bus_station_field/raw_videos/night/`: Xe ra vào ban đêm/chập tối ($18:30 - 22:00$) có đèn pha ô tô chiếu thẳng.
    - `datasets/hue_bus_station_field/raw_videos/rain/`: Xe ra vào lúc trời mưa có nước bám kính camera.

- [ ] **Task 4.2.2: Trích xuất Khung hình Tự động bằng Bộ lọc Laplacian (`extract_frames.py`)**
  - Sử dụng module [`ai_service/extract_frames.py`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/ai_service/extract_frames.py) đã lập trình:
    ```bash
    python ai_service/extract_frames.py --source datasets/hue_bus_station_field/raw_videos/day/gate_in.mp4 \
        --output datasets/hue_bus_station_field/extracted_frames \
        --condition day --blur-threshold 75.0 --interval 0.5
    ```
  - Tự động loại bỏ các khung hình mờ do rung lắc hoặc xe chạy nhanh ($Var(Laplacian) < 75.0$).

- [ ] **Task 4.2.3: Gán Nhãn Bổ sung Đặc thù Đội xe Bến xe Huế**
  - Gán nhãn các xe đặc thù hoạt động thường xuyên tại bến: FUTA Phương Trang (màu cam), Tân Quang Dũng (màu đỏ/trắng), Hùng Đức, Phi Long, xe buýt liên tỉnh Đông Ba – Phong Điền.
  - Bổ sung khoảng 150 – 300 ảnh thực tế cổng bến vào tập huấn luyện.

- [ ] **Task 4.2.4: Thực hiện Tinh chỉnh Sâu (Domain Adaptation Fine-tuning)**
  - Tinh chỉnh tiếp 20 epochs bắt đầu từ checkpoint `best_base.pt` với learning rate nhỏ ($lr0 = 0.001$).
  - Lưu trọng số tối ưu cuối cùng vào `ai_service/weights/best_hue_gate.pt`.

- [ ] **Task 4.2.5: Đánh giá So sánh Thực nghiệm Đối chứng (Phục vụ Chương 4 Luận văn)**
  - Lập bảng so sánh đối chứng trước và sau khi tinh chỉnh hiện trường:
    - Độ chính xác khi có ánh sáng đèn pha ban đêm (Headlight Glare).
    - Độ chính xác khi biển số dính bùn đất / trời mưa.
    - Tỷ lệ trùng khớp khi dung hợp cùng cảm biến RFID (Sensor Fusion Match Rate).
  - Hoàn thiện số liệu thực nghiệm bảo vệ trước Hội đồng chấm đồ án.

---

## 🛠️ 3. HƯỚNG DẪN THỰC THI & LỆNH ĐIỀU HÀNH (COMMAND REFERENCE)

### Bước 1: Kích hoạt môi trường và cài đặt thư viện AI
```bash
pip install ultralytics opencv-python numpy matplotlib Pillow requests
```

### Bước 1b: Tự động tải dataset mở từ Roboflow hoặc Kaggle (tùy chọn mở rộng)
```bash
# Tải tự động từ Roboflow Universe đã gán nhãn YOLOv8:
python ai_service/download_real_dataset.py --source roboflow --roboflow-key <API_KEY> --roboflow-project vietnamese-license-plate

# Hoặc tải từ link file zip công khai:
python ai_service/download_real_dataset.py --source direct --url <LINK_ZIP>
```

### Bước 2: Huấn luyện mô hình Giai đoạn 1 (Base Training)
```bash
python ai_service/train_yolo.py --data datasets/vietnam_plates/data.yaml --epochs 50 --imgsz 640 --batch 16
```

### Bước 3: Đánh giá trên tập kiểm thử độc lập (Test Set Evaluation)
```bash
python ai_service/evaluate.py --weights ai_service/weights/best_base.pt --data datasets/vietnam_plates/data.yaml
```

### Bước 4: Chạy thử nghiệm nhận diện trên ảnh bất kỳ
```bash
python ai_service/detector.py --image path/to/sample_bus.jpg --weights ai_service/weights/best_base.pt
```

---

## 📊 4. BẢNG KẾT QUẢ THỰC NGHIỆM ĐỐI CHIẾU (cập nhật số đo thật)

| Mô hình thử nghiệm | Dữ liệu huấn luyện | Precision (%) | Recall (%) | mAP@0.5 (%) | Tốc độ CPU (ms) | Tốc độ GPU (ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **YOLOv8n Gốc (Pre-trained COCO)** | Chưa fine-tune biển số | *không dùng làm mốc báo cáo* | *không dùng làm mốc báo cáo* | *không dùng làm mốc báo cáo* | — | — |
| **YOLOv8n Giai đoạn 1 (514 ảnh xe VN)** — val trong train-run, chỉ tham khảo | `vietnam_plates` (`358/103/53`, `imgsz=640`; 20 epochs) | 98,63% | 99,69% | 99,43% | 56,44 ms | — |
| **YOLOv8n Cổng Huế v3 (`best_hue_gate.onnx`, seed_42)** — val trong train-run, chỉ tham khảo | `v3_nightboost` (`imgsz=416`, 12 epochs) | 97,03% | 97,73% | 99,20% | 23,68 ms | — |
| **Holdout đêm độc lập 47 ảnh/17 xe — `best_hue_gate.onnx`** | EVAL ONLY, tách theo xe | 100,00% | 93,62% | **93,50%** | — | — |
| **Holdout đêm — trung bình 3 seed (42, 123, 2026)** | EVAL ONLY | 99,22% ± 1,34 | 87,94% ± 6,50 | **87,80% ± 6,65** | — | — |

*Nguồn: `ai_service/weights/training_metrics.json`, `ai_service/weights/hue_gate_training_metrics.json`, `docs/AI_SERVICE_EVAL.md` (§4.1–4.3). Các số val trong train-run KHÔNG dùng để kết luận tổng quát hóa; chưa đạt ≥98% thực địa.*

> [!TIP]
> Bảng đối chứng trên sẽ là điểm nhấn học thuật rất quan trọng trong **Chương 4: Thực nghiệm và Đánh giá Kết quả** của Luận văn tốt nghiệp, chứng minh rõ nét hiệu quả của phương pháp thích ứng miền (Domain Adaptation) do bạn đề xuất.
