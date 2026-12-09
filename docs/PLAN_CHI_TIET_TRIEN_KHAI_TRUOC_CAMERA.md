# KẾ HOẠCH CHI TIẾT: CÁC PHÂN HỆ TRIỂN KHAI TRƯỚC KHI LẮP ĐẶT CAMERA
## DỰ ÁN: HỆ THỐNG BẾN XE THÔNG MINH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG (VKU & BẾN XE HUẾ)
*(Giai đoạn chuẩn bị Đợt 4 & Đợt 5 — Thực hiện từ 29/10/2026 đến 15/11/2026)*

---

- **Bối cảnh thực hiện**: Trong thời gian chờ phối hợp với nhân viên kỹ thuật Bến xe Huế thi công kéo cáp mạng LAN ngoài trời và cố định 02 camera Imou Bullet 2E tại bốt bảo vệ cổng Vào/Ra, nhóm nghiên cứu chủ động hoàn thiện toàn bộ các phân hệ phần mềm, giao diện điều hành cổng và công cụ dữ liệu.
- **Mục tiêu chiến lược**: Đảm bảo toàn bộ hệ thống phần mềm, giao diện web bốt bảo vệ, cổng thanh toán VietQR động và mô hình AI đã sẵn sàng 100%, có thể vận hành trơn tru ngay khi thiết bị camera vật lý được kết nối vào mạng.

---

## 📌 BẢNG ĐIỀU KHIỂN TIẾN ĐỘ CÔNG VIỆC (CHECKLIST PROGRESS)

| STT | Phân hệ công việc | Mục tiêu cốt lõi | Số đầu việc | Trạng thái |
| :---: | :--- | :--- | :---: | :---: |
| **I** | **Dashboard Giám sát Cổng Real-time** | Màn hình trực quan tại bốt bảo vệ, mô phỏng 2 làn Vào/Ra & Barie | 6 tasks | **Hoàn thành 6/6 (100%)** ✅ |
| **II**| **Cổng Thanh toán VietQR Động Napas 247** | Tự động sinh mã VietQR theo thời gian đỗ khi xe ra bến | 5 tasks | **Hoàn thành 5/5 (100%)** ✅ |
| **III**| **Quản trị, Báo cáo & Cấp phát Thẻ RFID** | Thống kê doanh thu, phân tích lưu lượng cao điểm & quản lý nhà xe | 5 tasks | **Hoàn thành 5/5 (100%)** ✅ |
| **IV** | **Bộ Dữ liệu Biển số Xe Thực tế & Fine-tune AI** | Tập dữ liệu ảnh chụp xe ngoài đời thực tại Huế & VN để huấn luyện YOLOv8 | 4 tasks | **Hoàn thành 4/4 (100%)** ✅ |
| **TỔNG**| **TOÀN BỘ KẾ HOẠCH** | **Hoàn thiện 100% phần mềm & AI trước khi có camera thật** | **20 tasks** | **ĐẠT 20/20 TASKS (100%)** 🏆 |

---

## 1. CHI TIẾT TỪNG PHÂN HỆ & CHECKBOX THEO DÕI

---

### PHÂN HỆ I: DASHBOARD GIÁM SÁT CỔNG REAL-TIME & ĐIỀU KHIỂN BARIE (MÀN HÌNH BỐT BẢO VỆ)
*Mục tiêu: Xây dựng màn hình điều hành trực quan hiển thị tức thời thông tin xe và quyết định mở barie cho nhân viên bốt bảo vệ.*

- [x] **Task 1.1: Thiết kế Giao diện Giám sát 2 Làn (Làn Vào - In Gate & Làn Ra - Out Gate)**
  - Xây dựng giao diện Responsive chuẩn Dark/Light mode tối ưu cho màn hình cảm ứng tại bốt bảo vệ.
  - Phân chia bố cục 2 cột song song đại diện cho Cổng Vào (Lane 01) và Cổng Ra (Lane 02).
- [x] **Task 1.2: Thiết kế Thẻ xe Thời gian thực (Live Vehicle Card)**
  - Hiển thị trực quan: Biển số xe dập nổi, Loại xe (`bus_45`, `coach_29`...), Màu sơn, Hãng xe/Nhà xe liên kết (FUTA, Tân Quang Dũng...).
  - Hiển thị ảnh chụp snapshot phương tiện và thời điểm xe tới cổng (giờ : phút : giây).
- [x] **Task 1.3: Cài đặt Hệ thống Huy hiệu Trạng thái Dung hợp Cảm biến (Fusion Badges)**
  - 🟢 **Huy hiệu VERIFIED (Hợp lệ)**: Cả RFID và Biển số Camera trùng khớp $\rightarrow$ Kích hoạt hiệu ứng mô phỏng **Cần Barie tự động nâng lên góc 90° màu xanh lá**.
  - 🔴 **Huy hiệu MISMATCH (Cảnh báo bất thường)**: Biển số camera khác thông tin gắn trên chip RFID $\rightarrow$ Viền thẻ nhấp nháy đỏ, kích hoạt chuông cảnh báo "Nghi vấn tráo đổi thẻ hoặc dập biển số giả", **Barie giữ trạng thái đóng**.
  - 🟡 **Huy hiệu CAMERA ONLY (Xe vé lượt)**: Xe vãng lai chưa có thẻ RFID $\rightarrow$ Hiển thị nút thao tác nhanh "Mở barie thủ công" và "Ghi nhận vé lượt".
- [x] **Task 1.4: Hiển thị Đồng hồ Đếm thời gian Đỗ & Phí lưu bến Tự động**
  - Tại Làn Ra: Tự động hiển thị thời gian đã lưu bến (ví dụ: *02 giờ 45 phút*) và số tiền cước theo bảng giá `parking_rates`.
- [x] **Task 1.5: Cơ chế Cập nhật Dữ liệu Tức thời (Real-time Livewire / Polling / SSE)**
  - Tích hợp Polling chu kỳ 1.5 giây để màn hình tự động nhảy xe mới ngay khi API nhận diện kích hoạt mà không cần F5 trình duyệt.
- [x] **Task 1.6: Bộ Điều khiển Giả lập Nút bấm Barie (Manual Barrier Override) & Bộ Kiểm thử Tự động**
  - Trang bị nút "Mở khẩn cấp" và "Đóng khẩn cấp" có ghi nhật ký nhân viên bảo vệ thao tác phục vụ kiểm toán an toàn.
  - Xây dựng bảng điều khiển giả lập 4 kịch bản thực tế (FUTA hợp lệ, Mismatch cảnh báo tráo thẻ, Xe vãng lai không thẻ, Xe ra bến tính cước) và bộ kiểm thử tự động 8 ca kiểm thử PHPUnit Feature Tests đạt 100% tỷ lệ thành công.

---

### PHÂN HỆ II: TỰ ĐỘNG HÓA THANH TOÁN VIETQR ĐỘNG CHUẨN NAPAS 247 KHI XE RA CỔNG
*Mục tiêu: Cho phép tài xế quét mã QR thanh toán không dừng trong 3–5 giây khi xe chuẩn bị rời bến.*

- [x] **Task 2.1: Xây dựng Service Sinh Chuỗi Mã VietQR Động (`VietQrGenerator.php`)**
  - Cài đặt thuật toán sinh mã QR chuẩn EMVCo và Napas 247 kết hợp giải thuật kiểm tra mã lỗi CRC-16/CCITT-FALSE.
  - Nhúng mã BIN Vietcombank (970436), số tài khoản Bến xe Huế, số tiền cước chính xác và cú pháp chuyển khoản chuẩn hóa `BXH {BIEN_SO} S{SESSION_ID}`.
- [x] **Task 2.2: Modal / Màn hình Phụ Hiển thị Mã QR Đón Tài Xế**
  - Khi xe ra đến cổng: Màn hình phụ tự động hiển thị mã VietQR động kèm số tiền, đồng hồ đếm ngược và trạng thái lắng nghe biến động số dư.
  - Tích hợp nút hỗ trợ "Thu tiền mặt" và "Test Quét QR" để hỗ trợ tài xế không dùng banking hoặc phục vụ demo đồ án.
- [x] **Task 2.3: Xây dựng Endpoint Tiếp nhận Webhook Biến động Số dư (Instant Payment Notification - IPN)**
  - Tiếp nhận callback từ ngân hàng / cổng thanh toán (chuẩn SePay, Casso, PayOS, Napas 247) tại `/api/v1/payment/webhook`.
  - Xác thực Secret token / Chữ ký số đảm bảo an toàn giao dịch; trích xuất chính xác biển số và phiên lưu bến.
- [x] **Task 2.4: Logic Tự động Đóng Phiên & Kích hoạt Mở Barie**
  - Khi nhận thông báo thanh toán thành công: Tự động chuyển `payment_status = paid`, lưu `payment_method`, `transaction_ref` và `paid_at = now()`.
  - Tự động kích hoạt tín hiệu nâng barie Cổng Ra (Lane 02) trong 25 giây cho xe rời bến an toàn.
- [x] **Task 2.5: Viết Kiểm thử Tự động cho Luồng Thanh toán VietQR**
  - Viết bộ kiểm thử tự động `VietQrPaymentTest.php` gồm 7 ca kiểm thử (EMVCo CRC-16, từ chối không có token, đối soát đóng phiên thành công, từ chối nộp thiếu tiền, đối soát theo biển số, xác nhận tiền mặt, nhúng VietQR vào Live Data). Đạt 100% tỷ lệ thành công.

---

### PHÂN HỆ III: QUẢN TRỊ, PHÂN TÍCH DOANH THU & CẤP PHÁT THẺ RFID NHÀ XE
*Mục tiêu: Xây dựng bộ công cụ quản lý toàn diện phục vụ Ban Giám đốc Công ty Cổ phần Bến xe Huế.*

- [x] **Task 3.1: Giao diện Quản lý Đội xe & Cấp phát Thẻ RFID**
  - Xây dựng Trung tâm Quản trị Đội xe `/admin/fleet` tích hợp bảng quản lý, tìm kiếm đa tiêu chí, phân loại xe và trạng thái thẻ RFID.
  - Thiết lập cơ chế kiểm soát mã chip EPC Gen2: Tự động phát hiện trùng lặp thẻ và cảnh báo chuyển đổi thẻ giữa các xe có xác nhận an toàn.
- [x] **Task 3.2: Biểu đồ Phân tích Lưu lượng Xe Theo Khung Giờ (Traffic Heatmap)**
  - Tích hợp biểu đồ Chart.js phân tích 24 khung giờ xe ra vào trong ngày, tự động phát hiện 2 khung giờ cao điểm sáng (06:00 – 08:30) và chiều (16:30 – 19:00).
  - Trực quan hóa cơ cấu phân bổ chủng loại xe (45 chỗ, giường nằm, 29 chỗ, 16 chỗ, xe con).
- [x] **Task 3.3: Báo cáo Thống kê Doanh thu Phí Lưu bến**
  - Báo cáo số liệu doanh thu hôm nay, tuần này, tháng này; phân loại chi tiết nguồn thu theo hình thức thanh toán VietQR Napas 247 vs Tiền mặt.
- [x] **Task 3.4: Báo cáo Tỷ lệ Đối soát Cảm biến (Sensor Accuracy & Fraud Audit)**
  - Thống kê tỷ lệ nhận diện cảm biến (Verified, Camera Only, RFID Only, Mismatch) và bảng nhật ký chi tiết các sự kiện nghi vấn tráo thẻ / biển giả phục vụ thanh tra bến.
- [x] **Task 3.5: Xuất Báo cáo Dữ liệu Excel / CSV**
  - Xây dựng endpoint xuất bảng kê lượt xe và doanh thu định dạng CSV chuẩn UTF-8 BOM, tương thích hiển thị tiếng Việt hoàn hảo trên Microsoft Excel.
  - Viết bộ kiểm thử tự động `FleetManagementTest.php` gồm 8 ca kiểm thử đạt tỷ lệ thành công 100%.

---

### PHÂN HỆ IV: XÂY DỰNG TẬP DỮ LIỆU ẢNH BIỂN SỐ XE THỰC TẾ (REAL-WORLD DATASET) & FINE-TUNE AI
*Mục tiêu: Xây dựng tập dữ liệu ảnh chụp thực tế xe khách/ô tô tại Bến xe Huế và Việt Nam, tự động trích xuất khung hình chất lượng cao và tinh chỉnh mô hình YOLOv8 đạt độ chính xác tối ưu.*
*(Kế hoạch thực thi chi tiết 2 giai đoạn Domain Adaptation được quản lý độc lập tại file: [`docs/PLAN_PHAN_HE_IV_DATASET_AND_AI_FINETUNE.md`](PLAN_PHAN_HE_IV_DATASET_AND_AI_FINETUNE.md))*

- [x] **Task 4.1: Thu thập & Tổ chức Tập Dữ liệu Ảnh Biển số Ô tô Việt Nam Thực tế**
  - Tích hợp tập dữ liệu benchmark ảnh chụp thực địa phương tiện lưu thông tại Việt Nam (biển 75 Huế, 43 Đà Nẵng, 29 Hà Nội, 51 TP.HCM...) bao gồm đầy đủ biển vàng xe khách và biển trắng xe cá nhân.
- [x] **Task 4.2: Trích xuất Khung hình Tự động từ Video Hiện trường Bến xe Huế (`extract_frames.py`)**
  - Sử dụng module đo độ sắc nét (Laplacian Variance) lọc tự động các khung hình xe khách (FUTA, Tân Quang Dũng...) rõ nét từ video quay thực tế tại bến qua 3 điều kiện: ban ngày, chập tối và trời mưa.
- [x] **Task 4.3: Chuẩn hóa Nhãn & Phân chia Dataset Chuẩn YOLO**
  - Đồng bộ format nhãn tọa độ bounding box chuẩn YOLOv8 (`classes.txt`, `images/`, `labels/`).
  - Phân chia: $70\%$ Train, $15\%$ Validation, $15\%$ Test.
- [x] **Task 4.4: Huấn luyện Thử nghiệm & Đánh giá Mô hình YOLOv8**
  - Huấn luyện trên mô hình `yolov8n.pt`, đo đạc các chỉ số $mAP@0.5$, $Precision$, $Recall$ và thời gian inference (ms) để đưa số liệu vào Chương 3 của Luận văn. Checkpoint lưu tại `ai_service/weights/best_base.pt`.
