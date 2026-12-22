# BÁO CÁO TIẾN ĐỘ THỰC HIỆN ĐỒ ÁN TỐT NGHIỆP
## (GIAI ĐOẠN TUẦN 5, 6, 7 & 8 — CẬP NHẬT NGÀY 26/11/2026)

* **Họ và tên sinh viên**: Võ Văn Hưng  
* **Mã sinh viên**: 22IT126 — **Lớp**: 22SE1 — **Ngành**: Công nghệ Thông tin (Chuyên ngành: Kỹ thuật Phần mềm)  
* **Đơn vị đào tạo**: Khoa Khoa học máy tính, Trường ĐH CNTT&TT Việt - Hàn (VKU - Đại học Đà Nẵng)  
* **Đơn vị đồng hành & Ứng dụng**: Công ty Cổ phần Bến xe Huế  
* **Người hướng dẫn khoa học**: ThS. Phạm Tuấn Anh (Khoa Khoa học máy tính, VKU)  
* **Đồng hướng dẫn doanh nghiệp**: TS. Phạm Trung Đức (Phó TGĐ Công ty Cổ phần Bến xe Huế)  
* **Tên đề tài**: **THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ**  
* **Thời gian báo cáo**: Ngày 26 tháng 11 năm 2026  

> **GHI CHÚ SỐ LIỆU (cập nhật 22/12/2026):** Báo cáo tuần 5–8 là tài liệu lịch sử (26/11/2026); số liệu dưới đây đã được cập nhật theo số chốt hiện hành từ `docs/reports/PROJECT_FACTS.md` (**Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 — 6 bộ**) và `docs/AI_SERVICE_EVAL.md` (**holdout đêm 47 ảnh/17 xe: mAP@0.5 93,50%, recall 93,62%, precision 100%; 3 seed 87,80% ± 6,65**). Chỉ số 99,4% (P 98,6%, R 99,7%) là **val trong train-run** của mô hình nền, không phải bằng chứng tổng quát hóa. **Chưa tuyên bố đạt ≥98% thực địa.**

---

## 📌 TỔNG HỢP TIẾN ĐỘ CÁC TUẦN GẦN NHẤT

### Tuần 5 (Từ 29/10/2026 đến 04/11/2026)
* **Nội dung công việc thực hiện**:
  1. Huấn luyện mô hình phát hiện biển số YOLOv8n (20 epochs) trên tập dữ liệu ảnh xe cơ giới Việt Nam (514 ảnh, gồm biển trắng và biển vàng).
  2. Xây dựng pipeline tiền xử lý cân bằng sáng thích nghi CLAHE và nhận dạng ký tự quang học OCR (PaddleOCR) kết hợp chuẩn hóa Regex theo Thông tư 24/2023/TT-BCA.
  3. Xây dựng ví điện tử đội xe (Fleet Wallet), cổng tra cứu thanh toán công khai (`/tra-cuu-thanh-toan`) và biên bản đối soát cước bến bãi (`/admin/fleet/reconciliation`).
* **Kết quả đạt được**:
  - Mô hình nền YOLOv8n huấn luyện offline qua 20 epochs đạt `Precision = 98,6%`, `Recall = 99,7%`, `mAP@0.5 = 99,4%` trên **tập validation trong train-run** (`ai_service/weights/training_metrics.json` — chỉ số val, không phải test độc lập, không dùng để kết luận tổng quát hóa). Số đo holdout độc lập hiện hành: **mAP@0.5 93,50% / recall 93,62% / precision 100,00%** trên 47 ảnh/17 xe; 3 seed **87,80% ± 6,65** (`docs/AI_SERVICE_EVAL.md`).
  - Tự động sinh mã VietQR Napas 247 động liên kết tài khoản Vietcombank của Bến xe Huế (`9911167799`).

---

### Tuần 6 (Từ 05/11/2026 đến 11/11/2026)
* **Nội dung công việc thực hiện**:
  1. Nâng cấp hệ thống thu phí theo mô hình VETC (phân tách ví cá nhân trả trước và ví doanh nghiệp hạn mức công nợ trả sau), tự động hóa nạp tiền qua Webhook IPN và nâng cấp giao diện thẻ VETC.
  2. Khởi tạo và thiết kế kiến trúc ứng dụng di động **Flutter 3.44 (Dart 3.12)** theo mô hình Riverpod và Material 3.

---

### Tuần 7 (Từ 12/11/2026 đến 18/11/2026)
* **Nội dung công việc thực hiện**:
  1. Hoàn thiện 3 phân hệ Mobile App Flutter (Nhà xe VETC, Nhân viên điều hành cổng & ghi điện nước, Tiểu thương Kiosk), tích hợp 29 API Sanctum và nâng cấp giao diện Material 3 / Stitch (ngày 16/11).
  2. Biên dịch thành công bản **Release APK** (`51.9 MB`), cài đặt chạy thử trực tiếp trên điện thoại Xiaomi Redmi Note 12 (Android 14) và khắc phục lỗi SQL mapping trong `StaffMobileController.php`.
  3. Làm việc cùng TS. Phạm Trung Đức, thống nhất lộ trình triển khai 2 giai đoạn và xây dựng khung Chương 3 Luận văn (số liệu thực địa sẽ bổ sung sau khi lắp đặt thiết bị tại bến).

---

### Tuần 8 (Từ 19/11/2026 đến 26/11/2026)
* **Nội dung công việc thực hiện**:
  1. **Triển khai máy chủ đám mây & Đồng bộ dữ liệu bến bãi:** Triển khai toàn bộ hệ thống lên máy chủ đám mây (`benxehue.cloud`), thiết lập làm cổng kết nối mặc định cho ứng dụng di động và hệ thống quản trị Web; khởi tạo bộ dữ liệu mẫu quy mô thực tế bến xe (135 hợp đồng Kiosk thương mại, danh mục phương tiện và phân quyền tài khoản đa vai trò) để thử nghiệm tính đồng bộ dữ liệu.
  2. **Hoàn thiện giao diện Web Portal, Ứng dụng di động & Kiểm thử phần mềm:** Nâng cấp trải nghiệm ứng dụng di động: hoàn thiện giao diện thẻ thanh toán, các màn hình tác nghiệp hiện trường của nhân viên bến xe và tiểu thương Kiosk; hoàn thiện bản đồ mặt bằng bến xe, cổng tra cứu thanh toán trực tuyến và báo cáo đối soát công nợ đội xe; mở rộng và thực thi toàn diện bộ kiểm thử tự động cho toàn bộ hệ thống ở cả máy chủ backend và ứng dụng di động.
  3. **Khảo sát hiện trường & Bắt đầu lắp đặt thiết bị tại bến xe:** Bắt đầu triển khai lắp đặt **02 camera Imou tại làn ra vào Cổng chính Bến xe Huế** (hiện đang thi công phần cứng, chưa đấu nối luồng hình ảnh vào hệ thống); xây dựng sẵn phần mềm kết nối phần cứng trung gian để sẵn sàng tiếp nhận tín hiệu từ đầu đọc RFID và kích hoạt mở cần barie tự động khi có thiết bị thật; hoàn thiện hồ sơ giải pháp kỹ thuật và phương án nâng cấp tự động hóa Cổng chính gửi Ban Lãnh đạo Công ty Cổ phần Bến xe Huế xem xét phê duyệt.
  4. **Soạn thảo và hoàn thiện Luận văn tốt nghiệp VKU:** Hoàn thành bản thảo toàn văn Chương 1 (Cơ sở lý thuyết) và Chương 2 (Phân tích, thiết kế hệ thống) kèm hệ thống 28 sơ đồ, biểu đồ kỹ thuật chuẩn hóa theo quy định của VKU; rà soát Chương 3 và lược bỏ các số liệu giả định để chờ cập nhật bằng dữ liệu đo đạc thực tế sau khi đấu nối camera cổng; chuẩn hóa toàn bộ văn bản luận văn về font chữ Times New Roman, màu chữ, bố cục bảng biểu và hình ảnh đồng bộ trên Google Docs.

* **Kết quả đạt được**:
  - **Hệ thống phần mềm kết nối đồng bộ:** Ứng dụng di động và Web Portal vận hành thông suốt trên máy chủ đám mây với dữ liệu mẫu bến bãi.
  - **Kiểm thử tự động đạt yêu cầu:** 100% các ca kiểm thử tự động của hệ thống đều vượt qua (ở cả Backend Laravel và Mobile App Flutter); phần mềm sẵn sàng kết nối thiết bị.
  - **Bắt đầu triển khai hiện trường:** Đang lắp đặt 02 camera Imou tại làn ra vào Cổng chính Bến xe Huế; hoàn thành hồ sơ phương án trình Lãnh đạo bến xe.
  - **Tiến độ Luận văn bám sát thực tế:** Hoàn thành bản thảo Chương 1, Chương 2 và bộ 28 biểu đồ kỹ thuật; Chương 3 đã được tinh chỉnh sẵn sàng tiếp nhận dữ liệu đo đạc thực địa.

---

## 📊 BẢNG TỔNG HỢP KẾT QUẢ KIỂM THỬ ĐÃ XÁC THỰC (PHẦN MỀM & OFFLINE)

| Hạng mục kiểm thử | Công cụ / Môi trường | Số lượng ca test / Mẫu | Kết quả xác thực | Ghi chú |
| :--- | :--- | :---: | :---: | :--- |
| **Backend Feature Tests** | PHPUnit (`php artisan test`) | 801 tests / 6.980 assertions (số chốt hiện hành) | **100% Passed** | Kiểm thử phần mềm API, ví VETC, Kiosk và thanh toán VietQR |
| **Mobile Widget & Unit Tests** | Flutter Test (`flutter test`) | 151 tests (số chốt hiện hành) | **100% Passed** | Kiểm thử Riverpod, parse JSON và UI các màn hình chính |
| **AI Service – Edge IoT tests** | `python -m unittest` | AI 178 · Edge 148 (6 bộ) | **PASS** | Số chốt hiện hành theo `docs/reports/PROJECT_FACTS.md` |
| **Đánh giá mô hình AI (holdout độc lập)** | YOLOv8n production `best_hue_gate.onnx` (seed_42) | 47 ảnh / 17 xe | **mAP@0.5: 93,50% (P: 100%, R: 93,62%); 3-seed 87,80% ± 6,65** | Holdout đêm tách theo xe; val train-run (99,4%) chỉ tham khảo, không phải bằng chứng tổng quát hóa |
| **Chạy thử Mobile App** | Xiaomi Redmi Note 12 (Android 14) | 4 luồng nghiệp vụ chính | **Chạy thử ổn định** | Bản Release APK `51.9 MB`, kết nối máy chủ `benxehue.cloud` / LAN |
| **Thực nghiệm hiện trường tại cổng** | 02 Camera Imou (làn ra vào cổng chính) | Đang lắp đặt | **Chưa đo kiểm** | Sẽ bổ sung sau khi đấu nối RTSP và lắp đặt RFID/Relay |

---

## 🎯 KẾ HOẠCH CÔNG VIỆC TIẾP THEO (TỪ 27/11/2026)

1. Hoàn tất lắp đặt **02 camera Imou tại làn ra vào cổng chính**, đấu nối luồng RTSP vào dịch vụ AI và kiểm tra nhận diện biển số trên hình ảnh thực tế tại bến.
2. Thu thập dữ liệu thực địa (ảnh/video phương tiện ra vào, thời gian xử lý, tỷ lệ nhận diện đúng) để đánh giá mô hình và làm số liệu chính thức cho Chương 3.
3. Phối hợp Công ty Cổ phần Bến xe Huế mua sắm, lắp đặt đầu đọc RFID UHF + USB Relay khi phương án được duyệt và chạy thử `scripts/rfid_hardware_bridge.py` với phần cứng thật; sau đó hoàn thiện Chương 3 và chuẩn bị slide bảo vệ.

---

**Xác nhận của Sinh viên thực hiện**  
**Võ Văn Hưng**
