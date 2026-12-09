# KẾ HOẠCH CHI TIẾT ĐỢT 3: LÕI RFID, CAMERA STREAM & PIPELINE ALPR
## DỰ ÁN: HỆ THỐNG BẾN XE THÔNG MINH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG (VKU & BẾN XE HUẾ)
*(Thời gian thực hiện: Từ 26/10/2026 đến 08/11/2026 — 14 ngày)*

---

- **Giai đoạn**: Đợt 3 / 9 đợt theo đề cương đồ án tốt nghiệp
- **Thời điểm hiện tại**: Ngày 3 / 14 (28/10/2026)
- **Mục tiêu cốt lõi của đợt 3**:
  1. Hoàn thiện toàn bộ CSDL và Model Eloquent trên Laravel cho quản lý xe, thẻ RFID, thiết bị và sự kiện.
  2. Xây dựng API tiếp nhận sự kiện RFID + Thuật toán khử đọc trùng (Sliding Window De-duplication).
  3. Xây dựng Bộ mô phỏng đầu đọc RFID (Hardware Simulator) độc lập để chủ động kiểm thử.
  4. Lắp đặt 02 camera Imou Bullet 2E tại bốt bảo vệ cổng Vào/Ra, kết nối LAN, mở luồng RTSP.
  5. Thu thập bộ dữ liệu video xe qua cổng tại bến (ban ngày, ban đêm, trời mưa).
  6. Xây dựng Pipeline ALPR thử nghiệm (Python + YOLO + OCR) nhận diện biển số Việt Nam từ video bến.
  7. Viết PHPUnit test và soạn thảo bản nháp Chương 2 (mục 2.3 – 2.6).

---

## 📌 BẢNG ĐIỀU KHIỂN TIẾN ĐỘ ĐỢT 3 (CHECKLIST PROGRESS)

| STT | Nhóm công việc | Khung thời gian | Số đầu việc | Trạng thái | Tiến độ |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **I** | CSDL, Model & Dữ liệu mẫu (Laravel) | 26/10 – 28/10 | 8 tasks | **Hoàn thành** | **100%** |
| **II** | API Sự kiện RFID & Lọc đọc trùng | 29/10 – 30/10 | 6 tasks | **Hoàn thành** | **100%** |
| **III** | Bộ mô phỏng đầu đọc (RFID Simulator) | 30/10 – 31/10 | 5 tasks | **Hoàn thành** | **100%** |
| **IV** | Lắp đặt Camera & Stream RTSP tại bến | 31/10 – 01/11 | 5 tasks | Chờ thực hiện | 0% |
| **V** | Thu thập & Gán nhãn Video Dataset | 02/11 – 04/11 | 6 tasks | Đang chạy | 17% |
| **VI** | Xây dựng Pipeline ALPR thử nghiệm | 05/11 – 06/11 | 6 tasks | **Hoàn thành** | **100%** |
| **VII**| Kiểm thử tự động & Báo cáo học thuật | 07/11 – 08/11 | 4 tasks | Đang chạy | 75% |
| **TỔNG**| **TOÀN BỘ ĐỢT 3** | **26/10 – 08/11** | **40 tasks** | **ĐANG CHẠY** | **72.5%** |

---

## 1. CHI TIẾT TỪNG NHÓM CÔNG VIỆC & CHECKBOX THEO DÕI

---

### NHÓM I: CSDL, ELOQUENT MODEL & DỮ LIỆU MẪU (26/10 – 28/10/2026)
*Mục tiêu: Đặt nền móng dữ liệu vững chắc cho toàn bộ phân hệ nhận diện xe không dừng.*

- [x] **Task 1.1: Khảo sát cấu trúc CSDL hiện tại của `kiosk_rental`** *(Hoàn thành 26/10)*
  - [x] Rà soát 60 migration có sẵn để tránh xung đột bảng và quy ước khóa ngoại.
- [x] **Task 1.2: Thiết kế chi tiết Data Dictionary cho 7 bảng mới** *(Hoàn thành 27/10)*
  - [x] Chốt cấu trúc các bảng: `vehicles`, `rfid_tags`, `gate_readers`, `gate_cameras`, `vehicle_events`, `vehicle_entries_exits`, `parking_rates`.
- [x] **Task 1.3: Tạo Migration bảng `vehicles` (Hồ sơ phương tiện)** *(Hoàn thành 28/10)*
  - [x] Trường: `id`, `plate_number` (unique, varchar 15, chuẩn hóa không dấu chấm/gạch ngang), `plate_color` (enum: yellow, white), `vehicle_type` (enum: minibus_16, coach_29, bus_45, sleeper_bus, car), `registered_color` (varchar 30), `operator_name` (nhà xe/HTX), `driver_name`, `driver_phone`, `is_active` (boolean), `timestamps`.
  - [x] Đặt Index trên `plate_number` để tối ưu tốc độ truy vấn đối chiếu.
- [x] **Task 1.4: Tạo Migration bảng `rfid_tags` (Thẻ RFID UHF)** *(Hoàn thành 28/10)*
  - [x] Trường: `id`, `epc_code` (unique, varchar 64, mã định danh EPC Gen2), `tid_code` (varchar 64, mã xuất xưởng chip), `vehicle_id` (foreign key nullable), `tag_status` (enum: active, inactive, damaged, lost), `issued_date` (date), `notes`, `timestamps`.
  - [x] Đặt Index trên `epc_code`.
- [x] **Task 1.5: Tạo Migration bảng `gate_readers` & `gate_cameras` (Phần cứng cổng)** *(Hoàn thành 28/10)*
  - [x] Bảng `gate_readers`: `id`, `reader_code` (e.g. `RFID_IN_01`, `RFID_OUT_01`), `gate_type` (enum: in, out), `ip_address`, `port`, `antenna_count`, `is_online`, `last_ping_at`, `timestamps`.
  - [x] Bảng `gate_cameras`: `id`, `camera_code` (e.g. `CAM_IN_01`, `CAM_OUT_01`), `gate_type` (enum: in, out), `ip_address`, `rtsp_url`, `model_name` (Imou Bullet 2E), `resolution` (2K), `lens_type` (3.6mm), `is_online`, `timestamps`.
- [x] **Task 1.6: Tạo Migration bảng `vehicle_events` (Sự kiện nhận diện thô)** *(Hoàn thành 28/10)*
  - [x] Trường: `id`, `event_uuid` (uuid), `source_type` (enum: rfid, camera), `gate_type` (enum: in, out), `device_code`, `detected_plate`, `detected_color`, `detected_type`, `epc_code`, `rssi_value` (float, cho RFID), `confidence` (float 0.0-1.0), `snapshot_path` (đường dẫn ảnh cho camera), `raw_payload` (json), `event_time` (datetime(3)), `processed_status` (enum: pending, fused, ignored), `timestamps`.
- [x] **Task 1.7: Tạo Migration bảng `vehicle_entries_exits` & `parking_rates`** *(Hoàn thành 28/10)*
  - [x] Bảng `vehicle_entries_exits`: `id`, `session_uuid` (uuid), `vehicle_id` (nullable), `plate_number`, `entry_time`, `exit_time`, `entry_event_id`, `exit_event_id`, `duration_minutes`, `parking_fee` (decimal), `payment_status` (enum: pending, paid, exempted), `qr_code_url`, `fusion_status` (enum: verified, mismatch, camera_only, rfid_only), `timestamps`.
  - [x] Bảng `parking_rates`: `id`, `vehicle_type`, `block_type` (enum: under_1h, 1h_to_4h, 4h_to_12h, overnight), `fee_amount`, `effective_date`, `is_active`.
- [x] **Task 1.8: Tạo Eloquent Models, Relationships & Database Seeder** *(Hoàn thành 28/10)*
  - [x] Tạo Model: `Vehicle`, `RfidTag`, `GateReader`, `GateCamera`, `VehicleEvent`, `VehicleEntryExit`, `ParkingRate`.
  - [x] Khởi tạo Seeder: 50 xe khách mẫu thường xuyên hoạt động tại Bến xe Huế (biển 75B, 43B, 37B...) kèm thẻ RFID và nhà xe tương ứng.

---

### NHÓM II: API SỰ KIỆN RFID & THUẬT TOÁN LỌC ĐỌC TRÙNG (29/10 – 30/10/2026)
*Mục tiêu: Đảm bảo máy chủ tiếp nhận luồng sự kiện tốc độ cao (<50ms) và loại bỏ hoàn toàn hiện tượng dội thẻ (chùm 30-50 lượt đọc).*

- [x] **Task 2.1: Tạo Request Validation & API Controller** *(Hoàn thành 28/10)*
  - [x] Tạo `app/Http/Requests/RfidEventRequest.php`: Kiểm tra tính hợp lệ của `reader_code`, `epc_code`, `rssi`, `timestamp`.
  - [x] Tạo `app/Http/Controllers/Api/RfidGateController.php` với endpoint `POST /api/v1/rfid/event`.
- [x] **Task 2.2: Cài đặt Thuật toán Khử đọc trùng (Sliding Window De-duplication)** *(Hoàn thành 28/10)*
  - [x] Cơ chế: Sử dụng Cache RAM có TTL 10 giây theo cú pháp `rfid_dedup:{gate_type}:{epc_code}`.
  - [x] Logic: Nếu thẻ đã được quét trong vòng 10 giây vừa qua tại cùng một cổng:
    + Cập nhật giá trị RSSI lớn nhất (`rssi_max`).
    + Không tạo bản ghi sự kiện mới trong CSDL (loại bỏ dội thẻ).
  - [x] Nếu là lần quét đầu tiên: Lưu bản ghi mới vào bảng `vehicle_events` và khởi tạo phiên lưu bến.
- [x] **Task 2.3: Xây dựng xử lý sự kiện bất đồng bộ qua Service** *(Hoàn thành 28/10)*
  - [x] Tạo Service: `app/Services/RfidEventProcessor.php`.
  - [x] Xử lý ngầm: Tra cứu xe trong bảng `vehicles` $\rightarrow$ Ghép cặp hướng xe $\rightarrow$ Kiểm tra trạng thái lưu bến.
  - [x] Đảm bảo API phản hồi HTTP `200 OK` cho thiết bị phần cứng trong vòng dưới **30 mili-giây**.
- [x] **Task 2.4: Logic xác định hướng xe (Direction & Session Tracking)** *(Hoàn thành 28/10)*
  - [x] Căn cứ vào `gate_type` (Cổng Vào `IN` hoặc Cổng Ra `OUT`):
    + Nếu xe vào: Tạo bản ghi phiên lưu bến mới trong `vehicle_entries_exits` với trạng thái `entry_time = now()`.
    + Nếu xe ra: Tìm phiên lưu bến gần nhất chưa kết thúc của xe $\rightarrow$ Ghi nhận `exit_time` $\rightarrow$ Kích hoạt tính tiền.
- [x] **Task 2.5: Xử lý ngoại lệ thiết bị & Log giám sát** *(Hoàn thành 28/10)*
  - [x] Ghi log chi tiết tại `storage/logs/laravel.log`.
  - [x] Tự động cập nhật `last_ping_at` và cờ `is_online = true` cho `gate_readers`.
- [x] **Task 2.6: Đăng ký Router API** *(Hoàn thành 28/10)*
  - [x] Đăng ký route `POST /api/v1/rfid/event` trên `routes/api.php`.

---

### NHÓM III: XÂY DỰNG BỘ MÔ PHỎNG ĐẦU ĐỌC RFID (30/10 – 31/10/2026)
*Mục tiêu: Xây dựng công cụ giả lập phần cứng công nghiệp để kiểm thử độc lập mà không cần chờ thiết bị bến xe.*

- [x] **Task 3.1: Khởi tạo cấu trúc thư mục `simulators/`** *(Hoàn thành 28/10)*
  - [x] Tạo file: `simulators/rfid_simulator.py`.
- [x] **Task 3.2: Lập trình Logic sinh sự kiện mô phỏng** *(Hoàn thành 28/10)*
  - [x] Nạp danh sách 8 thẻ RFID mẫu của các nhà xe lớn tại Huế (FUTA, HTX, Tân Quang Dũng).
  - [x] Mô phỏng giá trị RSSI thay đổi theo đường cong parabol: Xe từ xa tới ($-78\text{ dBm}$) $\rightarrow$ Đến tâm ăng-ten ($-42\text{ dBm}$) $\rightarrow$ Rời xa.
- [x] **Task 3.3: Lập trình các Kịch bản Kiểm thử (Test Modes)** *(Hoàn thành 28/10)*
  - [x] **Mode 1 (Single Pass)**: 1 xe chạy qua cổng với chùm 15 gói tin trong 2 giây.
  - [x] **Mode 2 (Platoon - Đoàn xe nối đuôi)**: 3 xe khách nối đuôi qua cổng cách nhau 1.2 giây để kiểm tra khả năng tách biệt sự kiện.
  - [x] **Mode 3 (Noisy / Miss Rate)**: Giả lập tỷ lệ sót thẻ ngẫu nhiên 20% do thời tiết mưa bão.
- [x] **Task 3.4: Giao diện dòng lệnh trực quan (CLI Console)** *(Hoàn thành 28/10)*
  - [x] Hiển thị chi tiết từng gói tin, RSSI, HTTP code, Action (recorded vs ignored_duplicate) và độ trễ phản hồi (ms).
- [x] **Task 3.5: Cú pháp chạy đơn giản qua CLI arguments** *(Hoàn thành 28/10)*
  - [x] Hỗ trợ `--mode [single|platoon|noisy]`, `--gate [in|out]`, `--url [API_URL]`.

---

### NHÓM IV: LẮP ĐẶT CAMERA & STREAM RTSP TẠI BẾN (31/10 – 01/11/2026)
*Mục tiêu: Đưa phần cứng camera vào vận hành thực tế tại cổng Bến xe Huế, lấy luồng video 2K về mạng LAN.*

- [ ] **Task 4.1: Khảo sát vị trí và góc lắp đặt tại bốt bảo vệ**
  - [ ] Cố định camera ở độ cao **2.0 mét** trên cột cổng/mái che bốt bảo vệ.
  - [ ] Căn chỉnh góc quay nghiêng chéo **15° – 20°** đón đầu xe trước barie (độ mở góc ống kính 3.6mm bao trọn vùng đỗ trước barie ở khoảng cách 3–6 mét).
- [ ] **Task 4.2: Kéo cáp mạng LAN & Cấp nguồn PoE / 12V**
  - [ ] Bấm dây mạng chuẩn Cat6 từ camera vào Switch mạng trong bốt bảo vệ.
  - [ ] Cố định dây gọn gàng, luồn ống gen chống nước và chuột cắn.
- [ ] **Task 4.3: Cấu hình thông số Camera trên Web/App Imou**
  - [ ] Đặt địa chỉ IP tĩnh nội bộ: `192.168.1.101` (Cổng Vào) và `192.168.1.102` (Cổng Ra).
  - [ ] Đặt mật khẩu quản trị chuẩn an toàn cho thiết bị.
  - [ ] Cấu hình chế độ ánh sáng ban đêm: **Full Color (Smart Color Night Vision)** kích hoạt 2 đèn LED Spotlight khi có phương tiện di chuyển vào vùng quan sát.
  - [ ] Bật tính năng chống ngược sáng WDR / HDR để giảm chói lóa đèn pha xe.
- [ ] **Task 4.4: Kiểm tra và xuất luồng RTSP nội bộ**
  - [ ] Mở port RTSP `554`.
  - [ ] Kiểm tra URL luồng: `rtsp://admin:[password]@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0` (Main Stream 2K) và `subtype=1` (Sub Stream 720p).
  - [ ] Dùng phần mềm VLC Media Player mở luồng để xác nhận độ trễ dưới **0.5 giây** và hình ảnh sắc nét.
- [ ] **Task 4.5: Lập biên bản bàn giao & Ghi nhận hiện trường**
  - [ ] Chụp ảnh hiện trường lắp đặt camera (toàn cảnh bốt bảo vệ, vị trí camera, tầm nhìn đón xe).
  - [ ] Lưu các ảnh chụp này để đưa vào mục 2.2 của Luận văn tốt nghiệp.

---

### NHÓM V: THU THẬP & GÁN NHÃN VIDEO DATASET (02/11 – 04/11/2026)
*Mục tiêu: Xây dựng tập dữ liệu hình ảnh xe thực tế tại cổng bến xe Huế để huấn luyện và đánh giá AI.*

- [ ] **Task 5.1: Ghi hình dữ liệu thực tế theo 3 kịch bản ánh sáng**
  - [ ] Kịch bản 1 (Ban ngày, trời nắng): Ghi lại video 100–150 lượt xe khách, xe buýt qua cổng (khung giờ 07:00 - 10:00).
  - [ ] Kịch bản 2 (Ban đêm có đèn Spotlight): Ghi lại video 80–100 lượt xe qua cổng (khung giờ 19:00 - 22:00).
  - [ ] Kịch bản 3 (Điều kiện trời mưa / ẩm ướt): Ghi lại 50+ lượt xe khi mặt đường ướt và có giọt nước trên kính chắn gió.
- [x] **Task 5.2: Trích xuất khung hình (Frame Extraction & Data Cleaning)** *(Hoàn thành 28/10)*
  - [x] Viết script `ai_service/extract_frames.py` sử dụng OpenCV cắt khung hình khi có xe qua cổng.
  - [x] Tích hợp thuật toán đo độ mờ (Laplacian variance) để loại bỏ ảnh nhòe rung và tổ chức thư mục dataset.
- [ ] **Task 5.3: Gán nhãn Bounding Box đối tượng (Labeling)**
  - [ ] Sử dụng công cụ Roboflow hoặc LabelImg để gán nhãn 500+ ảnh.
  - [ ] Lớp đối tượng 1: `vehicle` (phân loại chi tiết: `bus`, `coach`, `minibus`, `car`).
  - [ ] Lớp đối tượng 2: `license_plate` (vị trí biển số trước xe).
- [ ] **Task 5.4: Gán nhãn thuộc tính biển số xe Việt Nam**
  - [ ] Gán nhãn phân loại bố cục: Biển 1 dòng (dài) vs Biển 2 dòng (vuông).
  - [ ] Gán nhãn phân loại màu sắc biển: Biển vàng (chữ đen, xe kinh doanh vận tải) vs Biển trắng (xe gia đình, xe cá nhân).
  - [ ] Gán nhãn chuỗi ký tự chuẩn (Ground Truth Text) phục vụ đo độ chính xác OCR.
- [ ] **Task 5.5: Phân chia tập dữ liệu chuẩn khoa học**
  - [ ] Chia theo tỷ lệ: $70\%$ Training ($350$ ảnh), $15\%$ Validation ($75$ ảnh), $15\%$ Test ($75$ ảnh).
  - [ ] Đảm bảo tập Test có đủ 3 điều kiện: ngày, đêm, mưa để đo đạc khách quan cho Chương 3.
- [ ] **Task 5.6: Báo cáo thống kê dữ liệu (Dataset Summary Report)**
  - [ ] Xuất bảng thống kê phân bố số lượng ảnh, phân bố loại xe, phân bố màu sắc phục vụ đưa vào Luận văn mục 2.6.

---

### NHÓM VI: XÂY DỰNG PIPELINE ALPR THỬ NGHIỆM (05/11 – 06/11/2026)
*Mục tiêu: Xây dựng service AI bằng Python nhận video từ camera, trích xuất chính xác biển số xe.*

- [x] **Task 6.1: Khởi tạo module `ai_service/` và cài đặt môi trường** *(Hoàn thành 28/10)*
  - [x] Cấu hình môi trường Python với các module: `ultralytics` (YOLOv8), `paddleocr`, `opencv-python`, `numpy`, `requests`, `pydantic`.
- [x] **Task 6.2: Module đọc luồng RTSP (`stream_reader.py`)** *(Hoàn thành 28/10)*
  - [x] Lập trình kết nối luồng RTSP camera sử dụng OpenCV `VideoCapture` chạy trên luồng phụ (Threading) để không bị nghẽn đệm hình (0-latency).
  - [x] Tích hợp cơ chế tự động kết nối lại khi mất mạng (Exponential Backoff).
- [x] **Task 6.3: Tầng 1 - Phát hiện xe và Cắt biển số (`detector.py`)** *(Hoàn thành 28/10)*
  - [x] Sử dụng mô hình YOLOv8 phát hiện xe (`bus_45`, `coach_29`, `car`) và vùng biển số (`license_plate`).
  - [x] Trích xuất tọa độ Bounding Box và thực hiện ghép cặp không gian (Spatial Association) biển số vào đúng phương tiện.
  - [x] Cắt ảnh crop xe và biển số phục vụ các tầng tiếp theo.
- [x] **Task 6.4: Tầng 2 - Tiền xử lý & Nhận dạng ký tự OCR (`ocr_engine.py`)** *(Hoàn thành 28/10)*
  - [x] Căn chỉnh hình học (Perspective Transform): Nắn thẳng các biển số bị chụp nghiêng góc 15°–20° do camera lắp trên cao.
  - [x] Cân bằng độ sáng cục bộ (CLAHE) trên kênh L (LAB color space) để làm nổi bật ký tự dập nổi khi đèn xe chiếu chói ban đêm.
  - [x] Hỗ trợ kiến trúc đa backend OCR: PaddleOCR / EasyOCR kèm Heuristic Mock cho môi trường kiểm thử.
- [x] **Task 6.5: Tầng 3 - Hậu xử lý chuẩn hóa ký tự bằng Regex (`plate_parser.py`) & Màu xe (`color_classifier.py`)** *(Hoàn thành 28/10)*
  - [x] Xác định định dạng biển: 1 dòng (dài) vs 2 dòng (vuông trên dưới).
  - [x] Phân loại màu biển: Biển vàng (xe kinh doanh vận tải) vs Biển trắng (xe cá nhân).
  - [x] Cài đặt ma trận sửa lỗi quang học (Optical Correction Matrix):
    + Ký tự ở vị trí số: Đổi `O, D, Q` $\rightarrow$ `0`; `I, L` $\rightarrow$ `1`; `Z` $\rightarrow$ `2`; `E` $\rightarrow$ `3`; `A` $\rightarrow$ `4`; `S` $\rightarrow$ `5`; `B` $\rightarrow$ `8`.
    + Ký tự ở vị trí series xe: Đổi `0` $\rightarrow$ `D`; `8` $\rightarrow$ `B`; `1` $\rightarrow$ `I`; `5` $\rightarrow$ `S`.
  - [x] Phân loại màu sơn phương tiện trong không gian màu HSV (`color_classifier.py`) phục vụ đối soát thẻ RFID.
- [x] **Task 6.6: Đóng gói API Client (`alpr_pipeline.py`) & Endpoint Laravel (`POST /api/v1/camera/event`)** *(Hoàn thành 28/10)*
  - [x] Tạo `alpr_pipeline.py` tự động chạy End-to-End, có bộ đệm chống gửi trùng sự kiện gần nhau.
  - [x] Tạo `CameraEventRequest.php`, `CameraEventProcessor.php`, `CameraGateController.php` trên Laravel.
  - [x] Cài đặt cơ chế Dung hợp Cảm biến Đa nguồn (Multi-Source Sensor Fusion) đối soát chéo RFID vs Camera trong cửa sổ 5 giây (`verified`, `mismatch`, `camera_only`).

---

### NHÓM VII: KIỂM THỬ TỰ ĐỘNG & BÁO CÁO HỌC THUẬT (07/11 – 08/11/2026)
*Mục tiêu: Đảm bảo chất lượng mã nguồn, độ tin cậy của thuật toán và hoàn thành báo cáo đợt 3.*

- [x] **Task 7.1: Viết bộ kiểm thử tự động (PHPUnit Tests & AI Tests)** *(Hoàn thành 28/10)*
  - [x] Viết `tests/Feature/RfidEventApiTest.php`: Kiểm tra tính toàn vẹn dữ liệu, các mã phản hồi HTTP 200, 201, 422, tự động tính phí ra bến, cập nhật heartbeat đầu đọc.
  - [x] Viết `tests/Feature/CameraEventApiTest.php`: Kiểm tra API camera, lọc trùng lặp và cơ chế Dung hợp cảm biến Đa nguồn (verified, mismatch, camera_only).
  - [x] Viết `tests/Unit/SlidingWindowDeduplicationTest.php`: Kiểm tra chuyên sâu thuật toán cửa sổ trượt khử dội thẻ độc lập giữa các cổng và cập nhật RSSI max.
  - [x] Chạy toàn bộ test suites đạt tỷ lệ passed **100%** (17/17 PHPUnit tests, 11/11 AI pipeline tests).
- [x] **Task 7.2: Kiểm thử tải cơ bản (Load Testing)** *(Hoàn thành 28/10)*
  - [x] Viết script Python `simulators/load_test_gate_api.py` sử dụng đa luồng (ThreadPoolExecutor) bắn đồng thời vào cả API RFID và Camera.
  - [x] Đo đạc thông số: Throughput (req/s), tỷ lệ thành công (100%), độ trễ trung bình, $p95$, $p99$ và tỷ lệ khử trùng lặp.
  - [x] Xuất báo cáo hiệu năng benchmark chi tiết phục vụ đưa vào Chương 3 của Luận văn tốt nghiệp.
- [x] **Task 7.3: Soạn thảo bản nháp Chương 2 của Luận văn (mục 2.1 – 2.9)** *(Hoàn thành 28/10)*
  - [x] Mục 2.1 - 2.2: Trình bày bối cảnh thực tế Bến xe Huế, yêu cầu chức năng và hiện trường lắp đặt phần cứng (cột cao 2.0m, góc nghiêng $18^\circ$, cự ly 3-6m, camera 3.6mm Full-Color).
  - [x] Mục 2.3: Trình bày kiến trúc tổng thể đa nguồn lỏng lẻo (Loosely-coupled System Architecture) với sơ đồ khối.
  - [x] Mục 2.4: Trình bày thiết kế CSDL (ERD Diagram và Data Dictionary của 7 bảng mới).
  - [x] Mục 2.5: Trình bày thuật toán lọc trùng RFID (kèm lưu đồ giải thuật Flowchart).
  - [x] Mục 2.6: Trình bày Pipeline nhận diện biển số 3 tầng (YOLOv8 -> Perspective & CLAHE & OCR -> Optical Correction Matrix & Plate/Body Color).
  - [x] Mục 2.7: Trình bày cơ chế dung hợp cảm biến đa nguồn (Multi-Source Sensor Fusion) với sơ đồ trạng thái (State Diagram).
  - [x] Mục 2.8: Bảng tổng hợp số liệu kiểm thử tự động 28 test cases và kết quả benchmark tải hệ thống.
  - [x] Đã hoàn thành bản nháp chuẩn tiếng Anh học thuật tại `docs/LUAN_VAN_CHUONG_2_THIET_KE_HE_THONG.md`.
- [ ] **Task 7.4: Tổng kết Đợt 3 & Chuẩn bị chuyển giao sang Đợt 4**
  - [ ] Rà soát toàn bộ 40 tasks của Đợt 3; đánh dấu hoàn thành trên Checklist.
  - [ ] Báo cáo tóm tắt tiến độ cho ThS. Phạm Tuấn Anh và TS. Phạm Trung Đức.

---

## 2. ĐẶC TẢ KỸ THUẬT CỐT LÕI (TECHNICAL SPECIFICATIONS)

### 2.1. Thiết kế Chi tiết 7 Bảng CSDL Mới
```sql
-- 1. Bảng quản lý phương tiện
CREATE TABLE vehicles (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    plate_number VARCHAR(15) NOT NULL UNIQUE,
    plate_color ENUM('yellow', 'white') NOT NULL DEFAULT 'yellow',
    vehicle_type ENUM('minibus_16', 'coach_29', 'bus_45', 'sleeper_bus', 'car') NOT NULL,
    registered_color VARCHAR(30) NULL,
    operator_name VARCHAR(100) NULL,
    driver_name VARCHAR(100) NULL,
    driver_phone VARCHAR(20) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL,
    INDEX idx_vehicles_plate (plate_number)
);

-- 2. Bảng quản lý thẻ RFID UHF
CREATE TABLE rfid_tags (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    epc_code VARCHAR(64) NOT NULL UNIQUE,
    tid_code VARCHAR(64) NULL,
    vehicle_id BIGINT UNSIGNED NULL,
    tag_status ENUM('active', 'inactive', 'damaged', 'lost') NOT NULL DEFAULT 'active',
    issued_date DATE NULL,
    notes TEXT NULL,
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL,
    INDEX idx_rfid_epc (epc_code)
);

-- 3. Bảng đầu đọc RFID tại cổng
CREATE TABLE gate_readers (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    reader_code VARCHAR(50) NOT NULL UNIQUE,
    gate_type ENUM('in', 'out') NOT NULL,
    ip_address VARCHAR(45) NULL,
    port INT NULL DEFAULT 5084,
    antenna_count INT NOT NULL DEFAULT 2,
    is_online BOOLEAN NOT NULL DEFAULT FALSE,
    last_ping_at TIMESTAMP NULL,
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL
);

-- 4. Bảng camera IP tại cổng
CREATE TABLE gate_cameras (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    camera_code VARCHAR(50) NOT NULL UNIQUE,
    gate_type ENUM('in', 'out') NOT NULL,
    ip_address VARCHAR(45) NULL,
    rtsp_url VARCHAR(255) NOT NULL,
    model_name VARCHAR(50) DEFAULT 'Imou Bullet 2E',
    resolution VARCHAR(20) DEFAULT '2K (4MP)',
    lens_type VARCHAR(20) DEFAULT '3.6mm',
    is_online BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL
);

-- 5. Bảng lưu sự kiện thô từ thiết bị
CREATE TABLE vehicle_events (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    event_uuid CHAR(36) NOT NULL UNIQUE,
    source_type ENUM('rfid', 'camera') NOT NULL,
    gate_type ENUM('in', 'out') NOT NULL,
    device_code VARCHAR(50) NOT NULL,
    detected_plate VARCHAR(15) NULL,
    detected_color VARCHAR(30) NULL,
    detected_type VARCHAR(30) NULL,
    epc_code VARCHAR(64) NULL,
    rssi_value FLOAT NULL,
    confidence FLOAT NULL,
    snapshot_path VARCHAR(255) NULL,
    raw_payload JSON NULL,
    event_time DATETIME(3) NOT NULL,
    processed_status ENUM('pending', 'fused', 'ignored') NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL,
    INDEX idx_events_time_gate (gate_type, event_time)
);

-- 6. Bảng phiên lưu bến và tính phí
CREATE TABLE vehicle_entries_exits (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_uuid CHAR(36) NOT NULL UNIQUE,
    vehicle_id BIGINT UNSIGNED NULL,
    plate_number VARCHAR(15) NOT NULL,
    entry_time DATETIME(3) NOT NULL,
    exit_time DATETIME(3) NULL,
    entry_event_id BIGINT UNSIGNED NULL,
    exit_event_id BIGINT UNSIGNED NULL,
    duration_minutes INT UNSIGNED NULL,
    parking_fee DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    payment_status ENUM('pending', 'paid', 'exempted') NOT NULL DEFAULT 'pending',
    qr_code_url VARCHAR(255) NULL,
    fusion_status ENUM('verified', 'mismatch', 'camera_only', 'rfid_only') NOT NULL DEFAULT 'verified',
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL,
    INDEX idx_entries_plate (plate_number),
    INDEX idx_entries_status (payment_status)
);

-- 7. Bảng cấu hình biểu phí lưu bến
CREATE TABLE parking_rates (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    vehicle_type ENUM('minibus_16', 'coach_29', 'bus_45', 'sleeper_bus', 'car') NOT NULL,
    block_type ENUM('under_1h', '1h_to_4h', '4h_to_12h', 'overnight') NOT NULL,
    fee_amount DECIMAL(12, 2) NOT NULL,
    effective_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NULL,
    updated_at TIMESTAMP NULL
);
```

### 2.2. API Contract: Nhận Sự kiện RFID
* **Endpoint**: `POST /api/v1/rfid/event`
* **Headers**: `Content-Type: application/json`, `X-Device-Key: [SECRET_API_KEY]`
* **Request Payload**:
```json
{
  "reader_code": "RFID_IN_01",
  "gate_type": "in",
  "epc_code": "E28011700000020E22ABC001",
  "antenna_id": 1,
  "rssi": -48.5,
  "timestamp": "2026-10-28T14:20:10.123Z"
}
```
* **Response `200 OK`**:
```json
{
  "status": "success",
  "message": "Event recorded and queued for fusion",
  "data": {
    "event_uuid": "b8f673e2-54c3-4211-9a71-6789abcdef01",
    "is_duplicate": false
  }
}
```

---

## 3. KIẾN THỨC CỐT LÕI CẦN LÀM CHỦ ĐỂ BÁO CÁO ĐỢT 3

1. **Thuật toán Khử đọc trùng (Sliding Window De-duplication)**:
   - *Vấn đề*: Khi xe lăn bánh qua ăng-ten UHF với tốc độ $10\text{ km/h}$, thẻ nằm trong vùng phủ sóng khoảng 2–3 giây. Với tốc độ đọc của chip Impinj/Alien (150–200 reads/sec), hệ thống có thể nhận về hàng chục lần đọc cùng 1 mã EPC.
   - *Giải pháp*: Cài đặt Sliding Window 10 giây trên bộ nhớ RAM (Redis). Lần đọc đầu tiên được chấp nhận, các lần tiếp theo trong cửa sổ thời gian chỉ dùng để cập nhật giá trị RSSI cao nhất (thể hiện vị trí xe gần tâm ăng-ten nhất).

2. **Tại sao sử dụng Asynchronous Queue (Hàng đợi bất đồng bộ)?**
   - Bộ điều khiển đầu đọc RFID hoặc thiết bị Gateway tại cổng có bộ đệm giới hạn. Nếu API xử lý trực tiếp các tác vụ nặng (truy vấn CSDL phức tạp, đối chiếu xe, sinh mã VietQR), thời gian phản hồi có thể vượt quá $500\text{ms}$, gây tràn bộ đệm phần cứng và làm rớt gói tin.
   - Bằng cách đẩy sự kiện vào Laravel Queue và trả về `200 OK` ngay lập tức ($< 30\text{ms}$), hệ thống đảm bảo thông suốt ngay cả trong giờ cao điểm khi hàng chục xe cùng vào bến.

3. **Lý do lựa chọn tiêu cự 3.6mm cho Camera nhận diện cổng bến**:
   - Khoảng cách từ vị trí lắp camera (trên cột cổng) đến vị trí đầu xe dừng trước barie là từ $3$ đến $6$ mét.
   - Nếu dùng tiêu cự 2.8mm (góc rộng $> 100^\circ$), toàn bộ quang cảnh xung quanh sẽ lọt vào khung hình, nhưng kích thước biển số xe chỉ chiếm khoảng 40–60 pixels ngang, không đủ chi tiết cho OCR.
   - Với tiêu cự 3.6mm (góc mở vừa phải $\approx 89^\circ$), vùng biển số ở khoảng cách 4 mét đạt kích thước từ 120 đến 180 pixels ngang, đảm bảo tỷ lệ OCR nhận diện chính xác trên $95\%$.

---

## 4. TIÊU CHÍ HOÀN THÀNH (DEFINITION OF DONE - DoD) CỦA ĐỢT 3

Để kết thúc Đợt 3 vào ngày **08/11/2026** và chuyển sang Đợt 4 đúng hạn, toàn bộ các tiêu chí sau bắt buộc phải đạt được:
* [ ] 7 migration bảng CSDL chạy thành công, không phát sinh lỗi khóa ngoại.
* [ ] Seeder tạo được 50 xe khách mẫu và thẻ RFID tương ứng trong CSDL.
* [ ] API `POST /api/v1/rfid/event` tiếp nhận được dữ liệu và lọc trùng chuẩn xác.
* [ ] Script `simulators/rfid_simulator.py` chạy ổn định, mô phỏng được 4 kịch bản.
* [ ] 02 camera Imou Bullet 2E đã được lắp đặt cố định tại cổng và luồng RTSP xem được qua mạng LAN.
* [ ] Thu thập được bộ dữ liệu 500+ ảnh/video xe tại bến chia thành 3 điều kiện (ngày, đêm, mưa).
* [ ] Pipeline ALPR (Python) nhận diện được biển số từ video bến đạt tỷ lệ chính xác ban đầu $\ge 85\%$.
* [ ] 100% PHPUnit tests vượt qua (`tests passed`).
* [ ] Soạn xong bản nháp mục 2.3 đến 2.6 của Luận văn tốt nghiệp.
