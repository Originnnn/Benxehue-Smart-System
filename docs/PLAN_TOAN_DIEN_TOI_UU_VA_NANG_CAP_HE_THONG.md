# KẾ HOẠCH HÀNH ĐỘNG: GIẢI QUYẾT ĐIỂM NGHẼN & NÂNG CẤP TOÀN DIỆN HỆ THỐNG
## (MASTER IMPROVEMENT & ROADMAP ACTION PLAN)
> **Dự án**: Hệ thống Bến xe Thông minh kết hợp RFID & Thị giác máy tính nhận diện phương tiện không dừng & Quản trị Kiosk Thương mại (`Kiosk_Rental_System`)  
> **Đơn vị ứng dụng**: Công ty Cổ phần Bến xe Huế (Cổng số 1 - Đường An Dương Vương)  
> **Cập nhật ngày**: 27/11/2026  
> **Mục tiêu**: Nâng mức độ hoàn thiện từ **85% lên 100%**, đưa hệ thống vận hành thực địa ổn định và phục vụ bảo vệ xuất sắc Đồ án tốt nghiệp VKU.

---

## 🧭 TỔNG QUAN CÁC GIAI ĐOẠN THỰC THI (PHASE BREAKDOWN)

```
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 1: TỐI ƯU HÓA AI BIÊN & THỊ GIÁC MÁY TÍNH (EDGE AI)          │
│ • Chuyển đổi ONNX/TensorRT • Thêm ByteTrack • Xử lý lóa đèn & mưa bão │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 2: NÂNG CẤP KIẾN TRÚC SẴN SÀNG CAO & REALTIME (BACKEND CORE) │
│ • Hàng đợi ngoại tuyến SQLite tại trạm • WebSockets Reverb • Idempotency│
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 3: HOÀN THIỆN TRẢI NGHIỆM TÁC NGHIỆP DI ĐỘNG (MOBILE APP)   │
│ • Quét mã QR Camera • Push Notification FCM • Lưu nháp offline điện nước│
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 4: ĐẤU NỐI THỰC ĐỊA, ĐO KIỂM & BẢO VỆ LUẬN VĂN (FIELD DEPLOY)│
│ • Đấu nối Camera Cổng 1 • Đo 200 lượt xe • Chốt Chương 3 • Kịch bản Demo│
└────────────────────────────────────────────────────────────────────────┘
```

---

## GIAI ĐOẠN 1: TỐI ƯU HÓA AI BIÊN & THỊ GIÁC MÁY TÍNH (EDGE AI & COMPUTER VISION)
> **Mục tiêu**: Giảm độ trễ suy luận AI xuống $< 20\text{ ms/frame}$ (trên Edge NPU/GPU), nâng độ chính xác nhận dạng biển số trong điều kiện thời tiết phức tạp và triệt tiêu đọc sót khi xe bám đuôi.
> **Trạng thái**: ✅ **ĐÃ HOÀN THÀNH TOÀN DIỆN (17/17 Unit & Integration Tests PASS)**.

### 1.1. Chuyển đổi mô hình sang ONNX Runtime / TensorRT INT8
- [x] **Task 1.1.1**: Viết script export mô hình `ai_service/weights/best_base.pt` và `yolov8n.pt` sang định dạng `ONNX` (`best_base.onnx`, `yolov8n.onnx`) với dynamic batching trong `ai_service/export_onnx.py`.
- [x] **Task 1.1.2**: Tối ưu hóa mô hình với onnxslim và hỗ trợ Execution Providers (CPU, DirectML, CUDA, OpenVINO) trên thiết bị biên.
- [x] **Task 1.1.3**: Cập nhật class `VehicleAndPlateDetector` trong `ai_service/detector.py` hỗ trợ switch tự động giữa `PyTorch` và `ONNX Runtime` (`prefer_onnx=True`).
- [x] **Task 1.1.4**: Benchmark đối chiếu tốc độ FPS và độ trễ (Latency) thực tế qua `ai_service/benchmark_detector.py` (PyTorch: 65.6ms / 15.2 FPS; ONNX Runtime CPU: 110.5ms / 9.0 FPS trên CPU Ryzen 5).

### 1.2. Tích hợp giải thuật Object Tracking chống đọc sót xe bám đuôi (Tailgating)
- [x] **Task 1.2.1**: Xây dựng module `VehicleTracker` trong `ai_service/tracker.py` để cấp phát `track_id` duy nhất và liên tục cho từng phương tiện qua cổng bằng Ma trận IoU.
- [x] **Task 1.2.2**: Thiết lập cơ chế Best-Frame Selection trong `TrackedVehicle`: Đo độ nét quang học tự động qua phương sai toán tử vi phân Laplace (Laplacian Variance) kết hợp điểm tự tin YOLO, lưu trữ ảnh biển số nét nhất trong chuỗi frames.
- [x] **Task 1.2.3**: Xử lý logic xe bám đuôi sát nhau (Tailgating): Tự động phát hiện 2 xe cùng làn có độ lệch tâm $X < 40\%$ bề rộng và khoảng cách dọc $Y < 1.35\times$ chiều cao, gắn cờ `tailgating: True` và liên kết `tailgating_target_id`.

### 1.3. Nâng cấp bộ tiền xử lý hình ảnh cho ban đêm & thời tiết mưa gió
- [x] **Task 1.3.1**: Bổ sung thuật toán giảm chói đèn pha xe `reduce_headlight_glare()` (phát hiện vùng cháy sáng cục bộ qua kênh Value HSV, nén phi tuyến Gamma Correction $\gamma=0.45$ và phép toán hình thái học Top-hat/Black-hat) kết hợp CLAHE trong `ai_service/ocr_engine.py`.
- [x] **Task 1.3.2**: Bổ sung test cases giả lập lóa đèn pha và frame nhiễu vào `ai_service/test_alpr.py` (`TestHeadlightGlareReduction`), xác thực nén sáng thành công.
- [x] **Task 1.3.3**: Tinh chỉnh bảng quy tắc sửa lỗi quang học trong `ai_service/plate_parser.py`: Mở rộng `LETTER_TO_DIGIT_MAP` ('C', 'U' $\rightarrow$ '0') và `DIGIT_TO_LETTER_MAP` ('7' $\rightarrow$ 'T', '3' $\rightarrow$ 'E'), bổ sung unit test `test_optical_correction_extended_mappings`.

---

## GIAI ĐOẠN 2: NÂNG CẤP KIẾN TRÚC SẴN SÀNG CAO & REALTIME (BACKEND CORE & HA)
> **Mục tiêu**: Đảm bảo cổng bến xe vận hành liên tục 100% không dừng ngay cả khi đứt mạng Internet, và truyền phát sự kiện thời gian thực độ trễ thấp lên màn hình điều hành.

### 2.1. Xây dựng cơ chế Hàng đợi Ngoại tuyến (Offline Resilient Edge Queue) tại Trạm
- [x] **Task 2.1.1**: Thiết kế CSDL SQLite cục bộ hoặc Redis AOF tại máy tính trạm IPC để lưu đệm dữ liệu: danh mục thẻ RFID nội bộ, vé tháng, số dư ví VETC và cấu hình cước (module `scripts/edge_offline_resolver.py`).
- [x] **Task 2.1.2**: Xây dựng module `OfflineGateResolver`: Khi mất kết nối tới `benxehue.cloud`, trạm tự động tra cứu cục bộ để cấp quyền mở barie cho xe hợp lệ và lưu hàng đợi FIFO (`buffered_events`).
- [x] **Task 2.1.3**: Xây dựng tiến trình `EventSyncDaemon` & API trung tâm `POST /api/v1/gate/sync-offline-events`: Khi Internet phục hồi, tự động đồng bộ hóa các sự kiện xe vào/ra đã lưu đệm lên máy chủ trung tâm theo thứ tự thời gian mà không gây xung đột khóa ngoại hay ghi trùng lặp.
- [x] **Task 2.1.4**: Viết kịch bản kiểm thử giả lập ngắt mạng (Network Partition Test) trong `tests/Feature/OfflineGateResilienceTest.php` (5/5 tests PASS).

### 2.2. Nâng cấp Truyền thông Thời gian thực qua Server-Sent Events (SSE Realtime Stream)
- [x] **Task 2.2.1**: Thiết lập route và controller `GET /admin/gate-monitor/stream` trên backend `kiosk_rental/` phát luồng dữ liệu `text/event-stream` tức thì khi có biến động cổng (`GateMonitorController::streamLiveData`).
- [x] **Task 2.2.2**: Phát sự kiện `VehicleDetectedEvent` ngay khi `CameraEventProcessor` hoặc `RfidEventProcessor` ghi nhận phương tiện, cập nhật timestamp cache tức thì để kích hoạt stream đẩy dữ liệu ngay trong $< 100\text{ ms}$.
- [x] **Task 2.2.3**: Nâng cấp giao diện điều hành Blade `Gate Monitor` (`resources/views/admin/gate/monitor.blade.php`) sang `EventSource`, nhận các event `initial`, `update`, `heartbeat`, hiển thị Badge Realtime SSE độ trễ thấp kèm cơ chế tự động reconnect và fallback polling an toàn (`GateRealtimeSseTest.php` 4/4 tests PASS).

### 2.3. Tăng cường An toàn Giao dịch & Cơ chế Khóa kép (Idempotency & Concurrency)
- [x] **Task 2.3.1**: Bổ sung khóa phân tán Atomic Lock `Cache::lock("wallet_deduct_{$this->id}", 5)` và kiểm tra tính lũy thừa `reference_code` trong `FleetWallet.php` triệt tiêu nguy cơ trừ tiền/nạp tiền 2 lần khi quét RFID liên tiếp hoặc mạng retry (`TransactionSecurityAndHmacTest.php` PASS).
- [x] **Task 2.3.2**: Thêm mã xác thực chữ ký số HMAC-SHA256 (`hash_hmac('sha256', $rawBody, $secret)`) cho Webhook IPN ngân hàng VietQR qua header `X-Signature` / `X-Hub-Signature-256` trong `PaymentWebhookController.php` để ngăn chặn tấn công giả mạo gói tin thanh toán (5/5 tests PASS).

### 2.4. Tối ưu Nghiệp vụ Quản trị Kiosk & Tuân thủ Pháp lý (Kiosk Legal & Management Ops)
- [x] **Task 2.4.1**: Đóng dấu bản quyền tự động (Watermark) với dòng chữ *"Chỉ dùng cho Hợp đồng Bến xe Huế"* trên ảnh CCCD khách thuê trước khi lưu trữ hoặc xuất xem trên admin, tuân thủ Nghị định 13/2023/NĐ-CP về Bảo vệ dữ liệu cá nhân (`IdCardWatermarkTest.php` 3/3 PASS).
- [x] **Task 2.4.2**: Bổ sung cơ chế "Nhắc gia hạn Hợp đồng 1-Click" trên Dashboard: Tự động lọc các Hợp đồng sắp hết hạn trong 30 ngày, tích hợp nút gửi nhắc nhở riêng lẻ và nút gửi hàng loạt (`sendAllRenewalReminders`) kèm email thương hiệu Bến xe Huế (`ContractRenewalReminderTest.php` 3/3 PASS).
- [x] **Task 2.4.3**: Thiết lập chế độ cấu hình CSDL linh hoạt (Auto-fallback SQLite nội bộ khi máy trạm không bật dịch vụ MySQL), đảm bảo môi trường demo và phát triển trơn tru 100% (`DatabaseFallbackService.php`, `DatabaseFallbackTest.php` 5/5 PASS, tự động fallback trong $< 5\text{ ms}$ khi cổng 3306 offline mà không làm gián đoạn ứng dụng).

---

## GIAI ĐOẠN 3: HOÀN THIỆN TRẢI NGHIỆM TÁC NGHIỆP DI ĐỘNG (FLUTTER MOBILE APP)
> **Mục tiêu**: Số hóa 100% nghiệp vụ hiện trường của nhân viên bến xe và tối ưu trải nghiệm thanh toán một chạm cho tiểu thương Kiosk và nhà xe.

### 3.1. Tích hợp Quét mã QR bằng Camera máy ảnh (Camera QR Scanner)
- [x] **Task 3.1.1**: Thêm package `mobile_scanner` vào `mobile_app/pubspec.yaml`, cấu hình quyền truy cập Camera trên Android (`AndroidManifest.xml`) và iOS (`Info.plist`).
- [x] **Task 3.1.2**: Tích hợp nút quét QR trên màn hình Staff Ops: Quét mã QR dán trên công tơ điện/nước để tự động mở form nhập chỉ số của đúng Kiosk tương ứng (`utility_recording_screen.dart`).
- [x] **Task 3.1.3**: Tích hợp quét mã QR thẻ RFID / Xe khách để tra cứu nhanh thông tin phiên đỗ và lịch sử ra vào bến (`authenticated_home_screen.dart`).

### 3.2. Kích hoạt Thông báo Đẩy Thời gian thực (Firebase Cloud Messaging - FCM)
- [x] **Task 3.2.1**: Xây dựng module `PushNotificationClient` (`push_notification_client.dart`) trên Mobile App, tự động sinh và quản lý FCM device token, tích hợp cơ chế In-App Notification Center và cập nhật huy hiệu Navigation Badges (`push_notification_test.dart` 5/5 tests PASS).
- [x] **Task 3.2.2**: Cập nhật `DeviceTokenController.php` và quan hệ `deviceTokens` trên Laravel Backend, xây dựng `PushNotificationService.php` điều phối gửi thông báo đa kênh (FCM HTTP v1 API & In-App persistent notifications, `PushNotificationTest.php` 5/5 tests PASS).
- [x] **Task 3.2.3**: Bắn push notification tự động trong 3 trường hợp:
  - *Fleet*: Khi xe vừa xuất bến và ví VETC bị trừ tiền cước (`VetcWalletService` & `FleetWallet::deduct`).
  - *Merchant*: Khi có thông báo hóa đơn tiền điện/nước/mặt bằng tháng mới hoặc xác nhận đã thanh toán thành công (`StaffMobileController::storeUtilityBill`).
  - *Staff Ops*: Khi hệ thống phát hiện cảnh báo tráo thẻ RFID (Mismatch Warning trong `RfidEventProcessor`).

### 3.3. Hỗ trợ Lưu nháp Ngoại tuyến cho Nhân viên Hiện trường (Offline Meter Logging)
- [x] **Task 3.3.1**: Cài đặt `shared_preferences: ^2.5.6` và xây dựng module `OfflineUtilityStorage` kèm domain model `OfflineUtilityDraft` để lưu trữ danh mục Kiosk và hàng đợi chỉ số điện nước offline tại Bến xe Huế (`offline_utility_storage.dart`).
- [x] **Task 3.3.2**: Cho phép nhân viên bấm "LƯU BẢN NHÁP NGOẠI TUYẾN" hoặc tự động gợi ý lưu nháp khi mất sóng Wi-Fi/4G; tích hợp `OfflineDraftsSheet` và tự động gửi lên server khi có mạng trở lại (`utility_recording_screen.dart`, `offline_utility_test.dart` 7/7 tests PASS).

### 3.4. Nâng cấp Pháp lý Hiện trường & Trải nghiệm Tác nghiệp Tiểu thương
- [x] **Task 3.4.1**: Bổ sung Chữ ký Điện tử Cảm ứng (Digital Signature Pad) trên Mobile App khi lập biên bản vi phạm Kiosk (`violation_report_screen.dart`), cho phép tiểu thương ký nhận hiện trường số hóa trực tiếp trên màn hình.
- [x] **Task 3.4.2**: Tích hợp Badge thông báo số lượng công nợ / vi phạm chưa xử lý trên thanh điều hướng Bottom Navigation Bar để người dùng không bỏ sót thông tin.

---

## GIAI ĐOẠN 4: ĐẤU NỐI HIỆN TRƯỜNG, ĐO KIỂM & BẢO VỆ LUẬN VĂN (FIELD DEPLOYMENT & DEFENSE)
> **Mục tiêu**: Thu thập số liệu đo đạc thực tế từ camera cổng Bến xe Huế, cập nhật số liệu chính thức vào Luận văn và chuẩn bị kịch bản bảo vệ xuất sắc.

### 4.1. Đấu nối kỹ thuật Camera Cổng số 1 (Đường An Dương Vương)
- [ ] **Task 4.1.1**: Cấp nguồn và kết nối cáp mạng LAN cho 02 Camera Imou tại Cổng vào và Cổng ra.
- [ ] **Task 4.1.2**: Cấu hình địa chỉ IP tĩnh và tài khoản RTSP Stream trên đầu ghi/camera (`rtsp://admin:password@192.168.1.x:554/live`).
- [ ] **Task 4.1.3**: Chạy script `ai_service/stream_reader.py` thu nhận luồng hình ảnh trực tiếp từ cổng và tinh chỉnh vùng ROI (Region of Interest) cho tấm biển số.

### 4.2. Thu thập Dữ liệu Đo kiểm Thực địa & Đánh giá Độ tin cậy
- [ ] **Task 4.2.1**: Ghi nhận và phân tích tối thiểu **200 lượt xe thực tế** lưu thông qua cổng (bao gồm xe khách giường nằm Phương Trang/Camel, xe 16 chỗ và xe máy).
- [ ] **Task 4.2.2**: Lập bảng thống kê 4 chỉ số đo lường thực địa:
  1. Tỷ lệ nhận diện biển số đúng tổng thể (Target: $\ge 98.0\%$).
  2. Thời gian trung bình từ lúc nhận diện đến khi barie mở (Target: $< 1.5\text{ s}$).
  3. Tỷ lệ phát hiện biển số vàng (kinh doanh vận tải) so với biển trắng.
  4. Hiệu quả thuật toán khử đọc trùng RFID và số lần lọc lặp thừa trung bình mỗi lượt xe.

### 4.3. Cập nhật Số liệu Thực nghiệm vào Luận văn tốt nghiệp VKU
- [ ] **Task 4.3.1**: Thay thế các bảng số liệu giả định trong Chương 3 bằng dữ liệu đo đạc thực tế từ Mục 4.2.
- [ ] **Task 4.3.2**: Bổ sung hình ảnh hiện trường thực tế lắp đặt tại Bến xe Huế (Hình ảnh Cổng số 1, ảnh camera chụp thực tế, ảnh nhân viên thao tác app) vào Chương 3 và Phụ lục Luận văn.
- [ ] **Task 4.3.3**: Hoàn thiện Chương 4 (Kết luận & Hướng phát triển) và tổng duyệt toàn văn theo quy chuẩn trình bày luận văn của Trường Đại học Công nghệ Thông tin & Truyền thông Việt - Hàn (VKU).

### 4.4. Xây dựng Kịch bản Trình diễn & Slide Bảo vệ (Live Defense Demo Kit)
- [ ] **Task 4.4.1**: Chuẩn bị Slide thuyết trình (PowerPoint/Canva) gồm 25–30 slides cô đọng: Nêu bật tính cấp thiết, kiến trúc 4 tầng, thuật toán dung hợp cảm biến và hiệu quả ứng dụng thực tế tại Bến xe Huế.
- [ ] **Task 4.4.2**: Chuẩn bị video clip demo độ dài 3–5 phút ghi hình toàn bộ quy trình: Xe vào cổng $\rightarrow$ Nhận diện ALPR $\rightarrow$ Mở barie $\rightarrow$ Quét mã VietQR thanh toán $\rightarrow$ Đối soát tự động.
- [ ] **Task 4.4.3**: Thiết lập bộ công cụ chạy Live Demo phòng thủ: Chạy song song `rfid_simulator.py` và máy chủ `benxehue.cloud` kết nối trực tiếp với điện thoại Android để trình chiếu trước Hội đồng.

---

## 📅 MA TRẬN TIẾN ĐỘ THỰC HIỆN THEO TUẦN (TIMELINE MATRIX)

| Tuần làm việc | Phạm vi công việc trọng tâm | Đầu ra kiểm chứng bắt buộc | Tình trạng |
| :--- | :--- | :--- | :---: |
| **Tuần này (27/11 - 03/12)** | Giai đoạn 1 (Tối ưu AI ONNX, ByteTrack) & Giai đoạn 4.1 (Đấu nối Camera Cổng 1) | Xuất file `yolov8n.onnx`, chạy tracking thử nghiệm trên video cổng | `[x] Đã hoàn thành (17/17 tests)` |
| **Tuần tiếp theo (04/12 - 10/12)** | Giai đoạn 2 (Offline Queue, WebSocket Reverb, Watermark CCCD & Nhắc hạn HĐ) & Giai đoạn 4.2 (Đo kiểm 200 lượt xe) | Bảng dữ liệu thực nghiệm 200 xe, log sync offline SQLite | `[ ] Chờ kích hoạt` |
| **Tuần kế tiếp (11/12 - 17/12)** | Giai đoạn 3 (Mobile QR Scanner, FCM, Chữ ký số hóa vi phạm) & Giai đoạn 4.3 (Cập nhật Luận văn Chương 3) | Bản in toàn văn Luận văn hoàn chỉnh số liệu thực nghiệm | `[ ] Chờ kích hoạt` |
| **Tuần về đích (18/12 - 24/12)** | Giai đoạn 4.4 (Luyện tập kịch bản demo, hoàn thiện Slide & Tổng duyệt bảo vệ) | Video clip demo 4K, Slide bảo vệ VKU, chạy thử kịch bản live demo | `[ ] Chờ kích hoạt` |
