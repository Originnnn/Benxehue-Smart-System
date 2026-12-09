# KẾ HOẠCH TỔNG THỂ & CHI TIẾT THỰC HIỆN ĐỒ ÁN TỐT NGHIỆP
## ĐỀ TÀI: THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ
*(English: Design and Implementation of a Smart Bus Station System Combining RFID and Computer Vision for Non-Stop Vehicle Identification at Hue Bus Station)*

---

- **Sinh viên thực hiện**: Võ Văn Hưng – MSV: 22IT126 – Lớp: 22SE1 – Ngành: Khoa học máy tính
- **Đơn vị đào tạo**: Khoa Khoa học máy tính, Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn (VKU), Đại học Đà Nẵng
- **Người hướng dẫn khoa học**: ThS. Phạm Tuấn Anh – Khoa KHMT, Trường ĐH CNTT&TT Việt - Hàn
- **Đồng hướng dẫn doanh nghiệp**: TS. Phạm Trung Đức – Phó Tổng Giám đốc Công ty Cổ phần Bến xe Huế
- **Thời gian thực hiện**: 14/09/2026 – 10/01/2027
- **Hệ thống nền tảng kế thừa**: Hệ thống quản lý `benxehue.cloud` (Laravel)

---

## 📌 BẢNG ĐIỀU KHIỂN TIẾN ĐỘ NHANH (CHECKLIST DASHBOARD)

| Giai đoạn / Đợt | Khung thời gian | Trọng tâm công việc | Trạng thái | Tiến độ |
| :--- | :---: | :--- | :---: | :---: |
| **Đợt 1** | 14/09 – 11/10/2026 | Khảo sát hiện trạng, chốt phạm vi, baseline `benxehue.cloud`, dựng Staging | Hoàn thành | 100% |
| **Đợt 2** | 12/10 – 25/10/2026 | Bổ sung kênh Camera AI, Đề xuất thiết bị Imou Bullet 2E, Thiết kế CSDL | Hoàn thành | 100% |
| **Đợt 3** | 26/10 – 08/11/2026 | **Lõi RFID Backend, Simulator, RTSP Camera, Pipeline ALPR** | **ĐANG CHẠY** | **15%** |
| **Đợt 4** | 09/11 – 22/11/2026 | Hoàn thiện AI thị giác, Tính phí VietQR, Mốc chốt Pilot RFID (22/11) | Chờ thực hiện | 0% |
| **Đợt 5** | 23/11 – 06/12/2026 | Lớp hợp nhất (Fusion Layer), Dashboard Real-time, Thực nghiệm 3 cấu hình | Chờ thực hiện | 0% |
| **Đợt 6** | 07/12 – 16/12/2026 | Nghiệm thu doanh nghiệp, Viết luận văn tiếng Anh (40–80 trang), Đóng gói | Chờ thực hiện | 0% |
| **Đợt 7** | 17/12 – 20/12/2026 | Rà soát cùng GVHD, Kiểm tra Turnitin, Nộp cổng đào tạo VKU | Chờ thực hiện | 0% |
| **Đợt 8** | 21/12/26 – 03/01/27 | Slide tiếng Anh, In ấn luận văn, Chuẩn bị video demo, Mock Defense | Chờ thực hiện | 0% |
| **Đợt 9** | 04/01 – 10/01/2027 | BẢO VỆ CHÍNH THỨC TRƯỚC HỘI ĐỒNG VKU & Nộp lưu chiểu | Chờ thực hiện | 0% |

---

## 1. TỔNG QUAN CHIẾN LƯỢC & NGUYÊN TẮC CỐT LÕI

### 1.1. Mục tiêu kép
1. **Giá trị ứng dụng thực tiễn**: Giải quyết triệt để bài toán ùn tắc và thất thoát thu phí tại cổng Bến xe phía Nam – Huế bằng nhận diện phương tiện không dừng, phục vụ kế hoạch hiện đại hóa hạ tầng bến xe cuối năm 2026.
2. **Giá trị học thuật & Đồ án tốt nghiệp**: 
   - Đạt điểm xuất sắc (A/A+) trong buổi bảo vệ trước Hội đồng Khoa học máy tính VKU.
   - Luận văn chuẩn tiếng Anh (40–80 trang), báo cáo và slide thuyết trình 100% tiếng Anh.
   - Số liệu thực nghiệm khách quan, khoa học, so sánh định lượng 3 cấu hình (*Only RFID*, *Only Camera*, *Fusion*).

### 1.2. Chiến lược Dual-Track Fallback (Bảo vệ tiến độ 100%)
* **Vấn đề**: Tiến độ mua sắm, lắp đặt thiết bị RFID UHF tại hiện trường phụ thuộc vào kế hoạch tài chính và thi công của doanh nghiệp.
* **Giải pháp**: Thiết kế hệ thống theo mô hình **Đa nguồn lỏng lẻo (Loosely-coupled Multi-source)**. Kênh Camera thị giác máy tính và kênh RFID độc lập ở tầng thu nhận.
* **Mốc sinh tử (22/11/2026)**:
  - **Nhánh A (Có phần cứng RFID tại bến)**: Tiến hành đo đạc thực địa song song cả 2 kênh tại cổng.
  - **Nhánh B (Phần cứng RFID trễ)**: Kích hoạt ngay **Bộ mô phỏng RFID (Hardware Simulator)** sinh luồng dữ liệu giả lập có nhiễu; kênh Camera và phần mềm quản trị Laravel vẫn chạy 100% trên dữ liệu video/ảnh thật tại bến. Toàn bộ đồ án vẫn đầy đủ dữ liệu thực nghiệm thật, không bị gián đoạn hay phụ thuộc rủi ro bên ngoài.

---

## 2. BẢN ĐỒ TIẾN ĐỘ TỔNG THỂ (GANTT & MILESTONES)

```mermaid
gantt
    title TIẾN ĐỘ THỰC HIỆN ĐỒ ÁN TỐT NGHIỆP (14/09/2026 - 10/01/2027)
    dateFormat  YYYY-MM-DD
    section Giai đoạn 1 & 2
    Khảo sát hiện trạng & Chốt đề cương :done, p1, 2026-09-14, 2026-10-11
    Đổi Đề cương, Đề xuất Cam & CSDL   :done, p2, 2026-10-12, 2026-10-25
    section Giai đoạn 3 (HIỆN TẠI)
    Lõi RFID Backend & Simulator       :active, p3a, 2026-10-26, 2026-11-08
    Lắp Cam RTSP, Dataset & ALPR Pilot :active, p3b, 2026-10-26, 2026-11-08
    section Giai đoạn 4
    Hoàn thiện AI Thị giác             :p4a, 2026-11-09, 2026-11-22
    Tính phí tự động & VietQR          :p4b, 2026-11-09, 2026-11-22
    MỐC CHỐT PILOT RFID (22/11)        :crit, milestone, 2026-11-22, 0d
    section Giai đoạn 5
    Fusion Layer & Dashboard Realtime  :p5a, 2026-11-23, 2026-12-06
    Đo đạc thực nghiệm 3 cấu hình      :p5b, 2026-11-23, 2026-12-06
    section Giai đoạn 6 & 7
    Nghiệm thu DN & Viết Luận văn Anh  :p6, 2026-12-07, 2026-12-16
    Rà soát GVHD & Nộp Cổng trường     :crit, p7, 2026-12-17, 2026-12-20
    section Giai đoạn 8 & 9
    Slide tiếng Anh, In ấn, Mock Defense :p8, 2026-12-21, 2027-01-03
    BẢO VỆ CHÍNH THỨC HỘI ĐỒNG VKU     :crit, p9, 2027-01-04, 2027-01-10
```

---

## 3. CHECKLIST CHI TIẾT TỪNG GIAI ĐOẠN

---

### ĐỢT 1: KHẢO SÁT, XÁC LẬP BASELINE & ĐỀ CƯƠNG (14/09 – 11/10/2026)
> **Trạng thái**: [x] Đã hoàn thành (100%)

- [x] **Task 1.1: Khảo sát hiện trường Bến xe phía Nam (Huế)**
  - [x] Khảo sát lưu lượng xe trung bình ngày, đo thời gian soát vé thủ công tại cổng (35–50s/xe).
  - [x] Xác định các vị trí điểm nghẽn, rủi ro thất thoát phí lưu bến qua đêm.
- [x] **Task 1.2: Pháp lý & Thỏa thuận hợp tác với Doanh nghiệp**
  - [x] Xin văn bản hợp tác với Công ty CP Bến xe Huế, có TS. Phạm Trung Đức đồng hướng dẫn.
  - [x] Phân định ranh giới hệ thống: Hệ thống `benxehue.cloud` gắn nhãn baseline v1.0 là nền tảng có trước.
- [x] **Task 1.3: Dựng môi trường phát triển & Staging**
  - [x] Cấu hình môi trường Staging độc lập với hệ thống Production đang vận hành của công ty.
- [x] **Task 1.4: Soạn thảo Báo cáo đợt 1**
  - [x] Viết bản nháp Chương 1 (mục 1.1: Bối cảnh, Động lực, Mục tiêu).
  - [x] Viết bản nháp Chương 2 (mục 2.1, 2.2: Hiện trạng, Sơ đồ bến, Yêu cầu nghiệp vụ).

---

### ĐỢT 2: TÁI CẤU TRÚC ĐỀ CƯƠNG, ĐỀ XUẤT CAMERA & THIẾT KẾ CSDL (12/10 – 25/10/2026)
> **Trạng thái**: [x] Đã hoàn thành (100%)

- [x] **Task 2.1: Điều chỉnh Đề cương theo phản biện của GVHD**
  - [x] Nhận diện rủi ro tiến độ mua sắm RFID của bến xe và các tình huống gian lận tráo thẻ.
  - [x] Bổ sung chính thức kênh nhận diện thứ hai: Thị giác máy tính (ALPR + Loại xe + Màu sắc).
- [x] **Task 2.2: Xây dựng Bản đề xuất thiết bị Camera tại cổng bến**
  - [x] Lựa chọn model: Imou Bullet 2E (IPC-F42FP 4.0 MP 2K QHD).
  - [x] Xác lập tiêu cự bắt buộc 3.6mm (góc nhìn ~89°), loại trừ bản 2.8mm.
  - [x] Yêu cầu chuẩn IP67, Full Color có đèn Spotlight, kết nối cáp LAN RJ45, chuẩn mở RTSP/ONVIF.
  - [x] Hướng dẫn lắp đặt: Độ cao 1.8 – 2.2m, góc nghiêng 15° – 20° đón đầu xe tránh lóa đèn pha.
- [x] **Task 2.3: Thiết kế Kiến trúc Hệ thống Đa nguồn & Cơ sở dữ liệu**
  - [x] Thiết kế mô hình ERD: `vehicles`, `rfid_tags`, `gate_readers`, `gate_cameras`, `vehicle_events`, `vehicle_entries_exits`.
  - [x] Thiết kế API Contract giữa các module thiết bị và máy chủ trung tâm.
- [x] **Task 2.4: Soạn thảo Báo cáo đợt 2**
  - [x] Viết Chương 1 (mục 1.2 – 1.6: Cơ sở lý thuyết RFID UHF, Thị giác máy tính, Giao thức IoT).
  - [x] Viết bản nháp Chương 2 (mục 2.3 – 2.8: Kiến trúc tổng thể và điểm tích hợp).

---

### ĐỢT 3: XÂY DỰNG LÕI RFID, CAMERA STREAM & PIPELINE ALPR (26/10 – 08/11/2026)
> **Trạng thái**: [ ] Đang thực hiện (Tuần 1: 26/10 – 01/11/2026)

#### Tuần 1: Lõi RFID & Setup Camera (26/10 – 01/11/2026)
- [x] **Task 3.1: Hoàn thiện Database Migration & Model Eloquent trên Laravel** *(Hoàn thành 28/10)*
  - [x] Tạo migration bảng `vehicles` (biển số chuẩn hóa, loại xe, màu sơn đăng ký, nhà xe).
  - [x] Tạo migration bảng `rfid_tags` (mã EPC, mã TID, trạng thái kích hoạt, xe liên kết).
  - [x] Tạo migration bảng `gate_readers` & `gate_cameras` (thông tin thiết bị tại làn Vào/Ra).
  - [x] Tạo migration bảng `vehicle_events` (sự kiện nhận diện thô, độ tin cậy, snapshot).
  - [x] Tạo migration bảng `vehicle_entries_exits` (phiên vào/ra hoàn chỉnh, tổng phút đỗ, tiền phí).
  - [x] Tạo migration bảng `parking_rates` (biểu phí lưu bến Bến xe Huế).
  - [x] Tạo Model Eloquent và thiết lập quan hệ (`Vehicle hasMany RfidTag`, `Vehicle hasMany EntryExit`).
  - [x] Tạo Seeder dữ liệu mẫu 50 xe khách thuộc các nhà xe tại bến.
- [x] **Task 3.2: Xây dựng API tiếp nhận sự kiện RFID & Logic xử lý nền** *(Hoàn thành 28/10)*
  - [x] Xây dựng Endpoint: `POST /api/v1/rfid/event`.
  - [x] Thuật toán khử đọc trùng (Sliding Window de-duplication 10s): Gom chùm đọc thành 1 sự kiện.
  - [x] Thuật toán xác định hướng xe (Direction Detection: Cổng Vào / Cổng Ra).
  - [x] Xử lý sự kiện và tự động tính toán phí lưu bến.
- [x] **Task 3.3: Xây dựng Bộ mô phỏng đầu đọc RFID (Hardware Simulator)** *(Hoàn thành 28/10)*
  - [x] Viết script Python `simulators/rfid_simulator.py`.
  - [x] Hỗ trợ các kịch bản: Đọc bình thường (single), đoàn xe nối đuôi (platoon), đọc sót do thời tiết (noisy).
- [ ] **Task 3.4: Lắp đặt Camera & Kéo mạng LAN tại cổng bến (Thực địa)**
  - [ ] Phối hợp lắp đặt 02 camera Imou Bullet 2E tại bốt bảo vệ cổng Vào và Ra.
  - [ ] Kéo dây mạng LAN RJ45, cấu hình IP tĩnh và mở cổng luồng RTSP (port 554).
  - [ ] Kiểm tra hiển thị hình ảnh luồng trực tiếp Main Stream (2K) và Sub Stream (720p).

#### Tuần 2: Thu thập Dataset & Pipeline ALPR thử nghiệm (02/11 – 08/11/2026)
- [ ] **Task 3.5: Thu thập dữ liệu video thực tế tại bến**
  - [ ] Trích xuất video từ camera bốt bảo vệ: 100–150 xe ban ngày.
  - [ ] Trích xuất video ban đêm có đèn spotlight: 80–100 xe.
  - [ ] Trích xuất video điều kiện trời mưa tại Huế.
  - [ ] Phân loại thư mục: `/data/raw/day`, `/data/raw/night`, `/data/raw/rain`.
- [ ] **Task 3.6: Gán nhãn dữ liệu (Data Labeling & Preprocessing)**
  - [ ] Gán nhãn bounding box xe (`bus`, `coach`, `minibus`, `car`) và biển số (`license_plate`).
  - [ ] Phân loại biển số 1 dòng và biển số 2 dòng; biển vàng kinh doanh và biển trắng.
- [x] **Task 3.7: Xây dựng Pipeline ALPR thử nghiệm (Python Service & Laravel Endpoint)** *(Hoàn thành 28/10)*
  - [x] Tầng 1: Sử dụng YOLOv8 phát hiện phương tiện và vị trí biển số (`detector.py`).
  - [x] Tầng 2: Cắt vùng biển, căn chỉnh góc (Perspective Transform), cân bằng sáng thích ứng (CLAHE) và nhận dạng ký tự bằng OCR (`ocr_engine.py`).
  - [x] Tầng 3: Hậu xử lý Regex chuẩn hóa định dạng biển số Việt Nam, ma trận sửa lỗi quang học (loại bỏ nhầm lẫn O-0, B-8, Z-2) (`plate_parser.py`) và phân loại màu sơn (`color_classifier.py`).
  - [x] API Camera trên Laravel (`CameraGateController.php`, `CameraEventProcessor.php`) hỗ trợ cơ chế dung hợp cảm biến đối soát chéo RFID vs Camera.
- [x] **Task 3.8: Viết tài liệu học thuật & Kiểm thử tự động** *(Hoàn thành 28/10)*
  - [x] Viết bộ kiểm thử tự động PHPUnit (17 tests) cho cả 2 API RFID & Camera và Unit test lọc trùng `SlidingWindowDeduplicationTest.php` (Đạt tỷ lệ Passed 100%).
  - [x] Xây dựng script kiểm thử tải đa luồng `simulators/load_test_gate_api.py` đo độ trễ và thông lượng xử lý.
  - [x] Soạn thảo hoàn thiện bản nháp Chương 2 của Luận văn tốt nghiệp theo chuẩn học thuật tiếng Anh: Kiến trúc hệ thống, CSDL 7 bảng, Thuật toán lọc trùng RFID, Pipeline ALPR 3 tầng và Dung hợp cảm biến đa nguồn.

---

### ĐỢT 4: HOÀN THIỆN THỊ GIÁC, TÍNH PHÍ TỰ ĐỘNG & MỐC CHỐT PILOT (09/11 – 22/11/2026)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 4.1: Nâng cấp AI Thị giác (Phân loại xe & Màu sắc)**
  - [ ] Trích xuất màu xe từ không gian màu HSV/Lab (loại trừ màu đen bánh xe và kính lái).
  - [ ] Phân loại nhóm xe theo biểu phí: Xe < 16 chỗ, Xe 16–29 chỗ, Xe $\ge 30$ chỗ / giường nằm.
- [ ] **Task 4.2: Tích hợp Service Thị giác với Laravel Backend qua REST API**
  - [ ] Xây dựng Endpoint: `POST /api/v1/camera/event` nhận dữ liệu nhận diện và snapshot từ camera.
- [ ] **Task 4.3: Xây dựng Module Tính phí lưu bến & Ghi nhận vi phạm**
  - [ ] Cài đặt biểu phí bến xe Huế (theo loại xe và các block giờ 1h, 1–4h, 4–12h, lưu đêm).
  - [ ] Tự động tính tiền khi xe RA và sinh mã thanh toán VietQR động.
  - [ ] Tự động ghi nhận vi phạm: Xe không có lệnh xuất bến, đỗ sai vị trí, nợ phí.
- [ ] **Task 4.4: MỐC QUYẾT ĐỊNH QUAN TRỌNG (MILESTONE - 22/11/2026)**
  - [ ] Làm việc với TS. Phạm Trung Đức kiểm tra tiến độ mua sắm/lắp đặt phần cứng RFID.
  - [ ] **Nếu có phần cứng**: Chốt lịch lắp đặt đầu đọc thử nghiệm tại làn để đo thực tế.
  - [ ] **Nếu chưa kịp phần cứng**: Kích hoạt chính thức phương án dự phòng Simulator cho phần RFID; toàn bộ đồ án vẫn giữ vững tiến độ với kênh Camera thật.
- [ ] **Task 4.5: Hoàn thiện dự thảo Chương 2 của Luận văn**
  - [ ] Soạn thảo đầy đủ Chương 2 (System Analysis, Design and Implementation) kèm sơ đồ kỹ thuật.

---

### ĐỢT 5: XÂY DỰNG LỚP HỢP NHẤT (FUSION LAYER), DASHBOARD & THỰC NGHIỆM (23/11 – 06/12/2026)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 5.1: Xây dựng Thuật toán Hợp nhất Sensor Fusion**
  - [ ] Cài đặt thuật toán Time-Window Association ($\Delta t = \pm 3$ giây).
  - [ ] Đối chiếu biển số thẻ RFID và Camera bằng khoảng cách Levenshtein:
    - [ ] Khớp hoàn toàn $\rightarrow$ Độ tin cậy Cao $\rightarrow$ Tự động mở barie.
    - [ ] Sai 1 ký tự $\rightarrow$ Đối chiếu màu xe/loại xe $\rightarrow$ Tự động sửa lỗi OCR.
    - [ ] Lệch hoàn toàn $\rightarrow$ Cảnh báo gian lận tráo thẻ (Mismatch Alert).
    - [ ] Có camera không có RFID $\rightarrow$ Ghi nhận xe vãng lai.
    - [ ] Có RFID camera không đọc được biển $\rightarrow$ Chế độ dự phòng Fallback.
- [ ] **Task 5.2: Xây dựng Dashboard Giám sát Thời gian thực**
  - [ ] Màn hình điều hành 2 làn: Video trực tiếp, thẻ thông tin xe vừa qua, màu sắc trạng thái.
  - [ ] Đẩy dữ liệu thời gian thực không tải lại trang qua WebSocket / SSE.
  - [ ] Biểu đồ lưu lượng xe theo giờ, công suất bãi đỗ và doanh thu tức thời.
- [ ] **Task 5.3: Đo đạc thực nghiệm theo ma trận 3 cấu hình**
  - [ ] Đo đạc so sánh: (1) Chỉ RFID, (2) Chỉ Camera, (3) Hợp nhất.
  - [ ] Đo các chỉ số: Tỷ lệ nhận diện đúng (Accuracy), Tỷ lệ bỏ sót (Miss Rate), Tỷ lệ cảnh báo sai (False Alarm Rate), Độ trễ toàn trình (Latency).
  - [ ] Đánh giá theo tốc độ xe ($5, 10, 20\text{ km/h}$) và điều kiện thời tiết (ngày, đêm, mưa).
- [ ] **Task 5.4: Soạn thảo bản nháp Chương 3 (mục 3.1 – 3.3)**

---

### ĐỢT 6: ĐÓNG GÓI THỰC NGHIỆM, XÁC NHẬN DOANH NGHIỆP & VIẾT LUẬN VĂN (07/12 – 16/12/2026)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 6.1: Thực nghiệm bổ sung & Phân tích Đe dọa đến tính hợp lệ**
  - [ ] Viết mục 3.4: So sánh với quy trình soát vé thủ công cũ (thời gian, nhân công, thất thoát).
  - [ ] Viết mục 3.5: Hạn chế và Threats to Validity (mô phỏng vs hiện trường, thời tiết cực đoan).
  - [ ] Viết mục 3.6: Kết luận và Hướng phát triển (nhận diện tài xế, dự báo lưu lượng).
- [ ] **Task 6.2: Thu thập Đánh giá và Xác nhận của Doanh nghiệp**
  - [ ] Demo hệ thống thực tế cho Ban Giám đốc Công ty Cổ phần Bến xe Huế.
  - [ ] Xin chữ ký và dấu mộc xác nhận hiệu quả sử dụng sản phẩm từ TS. Phạm Trung Đức.
- [ ] **Task 6.3: Rà soát & Hoàn thiện Luận văn Tiếng Anh (40 – 80 trang)**
  - [ ] Hợp nhất Chương 1, 2, 3, Abstract, Danh mục từ viết tắt, Tài liệu tham khảo chuẩn IEEE.
  - [ ] Kiểm tra ngữ pháp học thuật tiếng Anh chuyên sâu.
- [ ] **Task 6.4: Đóng gói Mã nguồn & Ẩn danh dữ liệu**
  - [ ] Gắn tag Git `release-v1.0-graduation`, viết hướng dẫn `README.md`.
  - [ ] Làm mờ biển số và ẩn danh thông tin cá nhân trên toàn bộ hình ảnh trong báo cáo.

---

### ĐỢT 7: RÀ SOÁT, HOÀN THIỆN & NỘP BÁO CÁO (17/12 – 20/12/2026)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 7.1: Gửi bản hoàn chỉnh cho ThS. Phạm Tuấn Anh duyệt**
  - [ ] Chỉnh sửa các lỗi nhỏ theo góp ý của Giảng viên hướng dẫn trong vòng 48h.
- [ ] **Task 7.2: Kiểm tra Đạo văn trên Cổng Turnitin / DoIT**
  - [ ] Đảm bảo chỉ số tương đồng $< 20\%$ theo quy định của VKU.
- [ ] **Task 7.3: Nộp Báo cáo chính thức lên Cổng Đào tạo VKU (Trước 20/12/2026)**
  - [ ] Nộp file PDF toàn văn Luận văn, đường dẫn mã nguồn và phiếu đánh giá doanh nghiệp.

---

### ĐỢT 8: CHUẨN BỊ SLIDE TIẾNG ANH & LUYỆN TẬP PHẢN BIỆN (21/12/2026 – 03/01/2027)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 8.1: Thiết kế Slide Thuyết trình Tiếng Anh (18 – 25 slides)**
  - [ ] Thiết kế slide hiện đại: Motivation, Architecture, ALPR Pipeline, Fusion, Results, Impact.
- [ ] **Task 8.2: In ấn & Đóng bìa Luận văn**
  - [ ] In ấn các cuốn báo cáo theo quy chuẩn của Khoa KHMT gửi các thầy cô trong Hội đồng.
- [ ] **Task 8.3: Quay Video Demo hoạt động thực tế dự phòng**
  - [ ] Chuẩn bị video chất lượng cao quay lại quy trình xe vào/ra, OCR, VietQR để phòng ngừa rủi ro mạng.
- [ ] **Task 8.4: Luyện tập Thuyết trình & Phản biện thử (Mock Defense)**
  - [ ] Canh đúng 15 phút nói tiếng Anh trôi chảy.
  - [ ] Luyện tập trả lời các câu hỏi phản biện hóc búa từ Hội đồng (xem Mục 4).

---

### ĐỢT 9: BẢO VỆ CHÍNH THỨC & NỘP LƯU CHIỂU (04/01 – 10/01/2027)
> **Trạng thái**: [ ] Chờ thực hiện

- [ ] **Task 9.1: Buổi Bảo vệ Đồ án trước Hội đồng VKU**
  - [ ] Thuyết trình tự tin 15 phút, trả lời lưu loát các câu hỏi của Hội đồng.
- [ ] **Task 9.2: Chỉnh sửa Hậu bảo vệ & Nộp lưu chiểu**
  - [ ] Hoàn thiện các điểm chỉnh sửa nhỏ (nếu có) theo biên bản và nộp lưu chiểu thư viện VKU.

---

## 4. SỔ TAY PHẢN BIỆN & KIẾN THỨC CỐT LÕI TRƯỚC HỘI ĐỒNG (THE DEFENSE BIBLE)

Dưới đây là tập hợp các câu hỏi chất vấn kinh điển từ các chuyên gia Hội đồng KHMT và cách trả lời khoa học:

### Nhóm câu hỏi 1: Về Thị giác máy tính & Xử lý ảnh
* **Hội đồng hỏi**: *"Tại sao em không dùng một mô hình Deep Learning End-to-End từ ảnh chụp cổng bến ra thẳng chuỗi ký tự biển số mà lại chia thành Pipeline 2 tầng (Detect xe/biển rồi mới OCR)?"*
  - **Trả lời**: *"Thưa Hội đồng, ảnh chụp từ camera cổng có độ phân giải Full HD (1920x1080) hoặc 2K, trong khi vùng biển số chỉ chiếm khoảng 2% đến 5% diện tích khung hình. Nếu đưa toàn bộ bức ảnh lớn vào một mạng End-to-End để đọc chữ, mô hình sẽ tốn chi phí tính toán cực kỳ lớn, làm tăng độ trễ (latency vượt quá 3 giây) và rất dễ nhận diện nhầm các biển quảng cáo, chữ viết trên thân xe khách. Việc tách thành 2 tầng giúp tầng 1 (YOLO) lọc bỏ 95% vùng ảnh thừa, chỉ giữ lại ROI chứa biển số; sau đó tầng 2 (OCR) chỉ xử lý bức ảnh nhỏ vài chục pixel, giúp tốc độ tăng gấp 5 lần và độ chính xác đạt trên 92%."*

* **Hội đồng hỏi**: *"Điều kiện mưa gió và ban đêm tại Huế ảnh hưởng rất lớn đến camera. Hệ thống của em giải quyết vấn đề này như thế nào?"*
  - **Trả lời**: *"Thưa Hội đồng, em đã giải quyết ở cả tầng phần cứng và thuật toán: (1) Phần cứng: Chọn camera ngoài trời IP67 có 2 đèn Spotlight Full Color trợ sáng ban đêm; (2) Góc lắp đặt: Đặt camera nghiêng 15°–20° ở độ cao 2m tránh đèn pha rọi trực diện gây chói lóa; (3) Thuật toán: Tiền xử lý có bước cân bằng độ sáng (CLAHE) và căn chỉnh hình học trước khi đưa vào OCR; (4) Quan trọng nhất: Đây chính là lý do đề tài kết hợp với RFID — trong điều kiện bão lớn camera bị mờ, hệ thống vẫn duy trì nhận diện xe thông qua sóng vô tuyến UHF của RFID."*

### Nhóm câu hỏi 2: Về RFID & Phần cứng IoT
* **Hội đồng hỏi**: *"Tại sao thẻ RFID UHF dán trên xe lại có thể bị đọc sai hoặc đọc sót khi xe chạy qua cổng?"*
  - **Trả lời**: *"Thưa Hội đồng, sóng điện từ băng tần UHF (860–960 MHz) rất nhạy cảm với kim loại và chất lỏng (nước mưa). Thân xe khách đa số là vỏ kim loại, nếu dán thẻ trực tiếp lên bề mặt kim loại sẽ gây phản xạ sóng làm triệt tiêu tín hiệu. Do đó, thẻ UHF cho ô tô bắt buộc phải dán trên kính chắn gió (vùng không chứa phim cách nhiệt kim loại) hoặc dùng thẻ chuyên dụng Anti-metal gắn trên biển số. Ngoài ra, khi xe chạy với tốc độ cao hoặc xe nối đuôi quá sát, hiện tượng va chạm sóng (collision) giữa các thẻ có thể làm sót thẻ, điều này được em khắc phục bằng thuật toán chống va chạm Q-algorithm của chuẩn EPC Gen2 và bổ sung kênh camera bù đắp."*

* **Hội đồng hỏi**: *"Nếu bến xe chưa kịp mua đầu đọc RFID, làm sao chứng minh được tính đúng đắn của phần nghiên cứu RFID trong đồ án?"*
  - **Trả lời**: *"Thưa Hội đồng, đề tài đã thiết kế sẵn kiến trúc dự phòng Dual-track ngay từ đề cương. Em đã xây dựng một bộ Hardware Simulator mô phỏng chính xác giao thức truyền thông của đầu đọc UHF công nghiệp, có mô phỏng nhiễu sóng, độ suy hao RSSI theo khoảng cách, tỷ lệ trễ mạng và tỷ lệ sót thẻ ngẫu nhiên dựa trên các công bố khoa học về UHF. Nhờ vậy, toàn bộ logic lọc trùng, xác định hướng và thuật toán hợp nhất trên máy chủ đều được kiểm thử và đo đạc tải một cách chặt chẽ, hoàn toàn độc lập với tiến độ mua sắm phần cứng của doanh nghiệp."*

### Nhóm câu hỏi 3: Về Thuật toán Hợp nhất (Sensor Fusion) & Nghiệp vụ
* **Hội đồng hỏi**: *"Nếu Camera đọc ra một biển số, nhưng RFID lại đọc ra một mã xe khác thì hệ thống quyết định mở barie hay đóng?"*
  - **Trả lời**: *"Thưa Hội đồng, đây là kịch bản Mismatch (Cảnh báo gian lận hoặc đổi thẻ). Hệ thống sẽ KHÔNG tự động mở barie. Sự kiện sẽ ngay lập tức được hiển thị trên Dashboard của nhân viên bảo vệ với màu đỏ cảnh báo, hiển thị đồng thời ảnh chụp thực tế và thông tin đăng ký của thẻ RFID để nhân viên kiểm tra trực tiếp. Điều này giúp ngăn chặn tình trạng một xe trả phí thấp lấy thẻ của mình gắn sang cho xe khách lớn nhằm trốn phí lưu bến."*

* **Hội đồng hỏi**: *"Đóng góp mới của em so với hệ thống ETC (VETC/ePass) trên cao tốc là gì?"*
  - **Trả lời**: *"Thưa Hội đồng, hệ thống ETC cao tốc được thiết kế cho xe chạy một chiều liên tục trên làn chuyên dụng với chi phí đầu tư hàng tỷ đồng cho mỗi trạm (cảm biến laser, camera chuyên dụng đắt tiền). Trong khi đó, bài toán Bến xe Huế là bài toán bến bãi đô thị: Mặt bằng chật hẹp, xe ra vào hỗn hợp, có xe vãng lai, có tính phí lũy tiến theo thời gian lưu bến và quản lý vi phạm bến bãi. Đề tài của em đề xuất giải pháp giá thành thấp (Low-cost Smart Station) sử dụng camera IP thương mại kết hợp RFID và thuật toán hợp nhất trên nền tảng web mã nguồn mở, phù hợp với năng lực tài chính và quy trình vận hành của các doanh nghiệp bến xe địa phương."*

---

## 5. QUY CHUẨN CÔNG NGHỆ, MÃ NGUỒN VÀ DỮ LIỆU

### 5.1. Ngăn xếp Công nghệ (Technology Stack)
- **Web Backend & Business Logic**: PHP 8.2+, Laravel 10/11, MySQL 8.0, Redis (Queue & Caching).
- **Computer Vision Service**: Python 3.10+, OpenCV, YOLOv8 (Ultralytics), PaddleOCR / EasyOCR, PyTorch.
- **Video Streaming Ingestion**: RTSP over TCP, FFmpeg / GStreamer wrapper.
- **Frontend Admin & Dashboard**: Blade Templates, Tailwind CSS, Alpine.js / Vue.js, Chart.js.
- **Hardware Protocol**: HTTP RESTful Webhook / MQTT (Mosquitto Broker) cho RFID Reader.
- **DevOps & Testing**: Git, Docker / Docker-Compose, PHPUnit, Postman/Newman.

### 5.2. Cấu trúc Thư mục Dự án Chuẩn hóa
```
Kiosk_Rental_System/
├── app/                        # Mã nguồn Laravel Backend
│   ├── Http/Controllers/Api/  # API Controllers (RfidController, CameraController)
│   ├── Services/               # Nghiệp vụ: SensorFusionService, ParkingFeeService
│   └── Models/                 # Eloquent Models: Vehicle, RfidTag, GateEvent
├── database/migrations/        # CSDL thiết kế chuẩn
├── docs/                       # Toàn bộ tài liệu, kế hoạch, PRD
│   ├── KE_HOACH_CHI_TIET_DO_AN_TOT_NGHIEP.md  <-- File kế hoạch này
│   └── architecture/           # Sơ đồ kiến trúc, sequence diagram
├── ai_service/                 # Service Thị giác máy tính (Python)
│   ├── stream_reader.py        # Đọc luồng RTSP từ Camera Imou
│   ├── detector.py             # YOLO Vehicle & Plate Detection
│   ├── ocr_engine.py           # Nhận dạng ký tự biển số
│   ├── color_classifier.py     # Phân loại màu sơn xe
│   └── app.py                  # FastAPI/Flask giao tiếp với Laravel
├── simulators/                 # Bộ công cụ giả lập kiểm thử
│   ├── rfid_simulator.py       # Giả lập đầu đọc RFID UHF
│   └── video_replay.py         # Phát lại video test vào luồng ảo
└── tests/                      # Kiểm thử tự động (Unit & Feature Test)
```
