# KẾ HOẠCH NÂNG CẤP MOBILE APP - GIAI ĐOẠN 6: EDGE AI, QR SCANNER & DIGITAL SIGNATURE
> **Trạng thái**: TẠM HOÃN (BACKLOG / PENDING) — Để dành triển khai sau khi hoàn tất các mốc chính của Đồ án Tốt nghiệp.  
> **Dự án**: Hệ thống Bến xe Thông minh kết hợp RFID, AI Vision & Quản trị Kiosk Thương mại (`Kiosk_Rental_System`)  
> **Phân hệ**: Ứng dụng di động Flutter (`mobile_app/`)  
> **Mục tiêu**: Nâng cấp app từ mức UI/UX nghiệp vụ lên mức Handheld POS/Terminal tương tác thực tế với thế giới vật lý qua Edge AI (On-device OCR) và Camera Scanner.

---

## 📋 HẠNG MỤC CÔNG VIỆC CHI TIẾT (TASK BREAKDOWN)

### 1. Module 1: Camera Quét QR & Mã Vạch Thời Gian Thực (`mobile_scanner`)
- [ ] **Task 6.1.1**: Thêm dependency `mobile_scanner: ^5.2.3` vào `mobile_app/pubspec.yaml` và cấu hình quyền Camera trong `android/app/src/main/AndroidManifest.xml`:
  ```xml
  <uses-permission android:name="android.permission.CAMERA" />
  ```
- [ ] **Task 6.1.2**: Xây dựng Widget dùng chung `QrScannerModalSheet` (`mobile_app/lib/core/widgets/qr_scanner_modal_sheet.dart`):
  - Khung ngắm laser quét động với animation lên/xuống.
  - Nút bật/tắt đèn Flash ngoài trời tối.
  - Nút đổi Camera (Trước/Sau).
  - Tích hợp âm thanh phản hồi "Bíp" và rung Haptic feedback (`HapticFeedback.mediumImpact()`) khi nhận diện mã.
- [ ] **Task 6.1.3**: Tích hợp luồng quét QR vào các điểm chạm (Entrypoints):
  - **Màn hình Tra cứu VETC (`welcome_screen.dart` & `vetc_portal_screen.dart`)**: Bấm icon QR trên thanh tìm kiếm -> Quét mã thẻ VETC / QR tem kính xe -> Nhảy ngay vào màn hình chi tiết xe và nạp VietQR.
  - **Màn hình Giám sát Kiosk (`staff_kiosk_directory_screen.dart`)**: Quét mã QR quầy Kiosk (VD: `FAC-0001`) -> Tự động lọc và mở chi tiết Kiosk tương ứng.

---

### 2. Module 2: Nhận diện Chỉ số Công tơ Điện/Nước On-device AI OCR (`google_mlkit_text_recognition`)
- [ ] **Task 6.2.1**: Thêm dependency `google_mlkit_text_recognition: ^0.13.0` và `image_picker: ^1.1.2` vào `mobile_app/pubspec.yaml`.
- [ ] **Task 6.2.2**: Xây dựng Service xử lý AI OCR On-device (`mobile_app/lib/features/staff_ops/services/meter_ocr_service.dart`):
  - Khởi tạo `TextRecognizer(script: TextRecognitionScript.latin)`.
  - Tiền xử lý ảnh (chuyển đổi grayscale/tăng độ tương phản cơ bản nếu cần).
  - Áp dụng bộ lọc Regex trích xuất chuỗi số công tơ điện (`\b\d{4,7}\b`), lọc bỏ các từ khóa thương hiệu (EMIC, GELEX, Made in Vietnam, 220V, 50Hz, kWh...).
  - Đóng khung Bounding Box quanh con số có độ tin cậy (Confidence) cao nhất.
- [ ] **Task 6.2.3**: Nâng cấp Màn hình Ghi Chỉ số Điện Nước (`utility_recording_screen.dart`):
  - Nút **"Chụp ảnh công tơ AI OCR"** tích hợp trực tiếp cạnh ô nhập chỉ số mới.
  - Xem trước ảnh chụp kèm chỉ số AI gợi ý (người dùng xác nhận 1 chạm hoặc sửa lại nếu góc chụp mờ).
  - Lưu ảnh chụp Base64/File đính kèm biên bản chỉ số để làm bằng chứng đối soát với tiểu thương.

---

### 3. Module 3: Bảng Chữ Ký Điện Tử Cảm Ứng (`signature`)
- [ ] **Task 6.3.1**: Thêm dependency `signature: ^5.5.0` vào `mobile_app/pubspec.yaml`.
- [ ] **Task 6.3.2**: Xây dựng Widget `DigitalSignaturePad` (`mobile_app/lib/features/staff_ops/presentation/widgets/digital_signature_pad.dart`):
  - Vùng vẽ nét mực cảm ứng mượt mà với ngón tay.
  - Nút "Xóa chữ ký vẽ lại" và nút "Xác nhận chữ ký".
  - Xuất ra định dạng PNG ảnh trong suốt (Uint8List / Base64).
- [ ] **Task 6.3.3**: Tích hợp vào Màn hình Lập Biên Bản Vi Phạm Trật Tự (`violation_report_screen.dart`):
  - Hiển thị vùng ký xác nhận của Đại diện Ban Quản lý Bến và Chủ hộ Kiosk vi phạm.
  - Lưu chữ ký điện tử trực tiếp vào trường `signature_data` của CSDL Backend.

---

### 4. Kiểm thử Tự động & Nghiệm thu
- [ ] **Task 6.4.1**: Viết Widget Test cho luồng quét mã và giải mã chuỗi Text OCR.
- [ ] **Task 6.4.2**: Chạy `flutter analyze` đảm bảo 0 issues/warnings.
- [ ] **Task 6.4.3**: Đóng gói Release APK mới và test-drive thực tế trên thiết bị Xiaomi POCO.

---
*Tài liệu này được tạo tự động để lưu trữ nguyên vẹn thiết kế kỹ thuật của Phương án 2. Khi bạn sẵn sàng triển khai, chỉ cần kích hoạt file plan này.*
