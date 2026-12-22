# BÁO CÁO ĐỐI CHIẾU ĐỘC LẬP — GOOGLE DOC LUẬN VĂN vs DỰ ÁN HIỆN TẠI

> **Cập nhật 21/12/2026 00:45:** Google Doc vẫn chưa đổi (SHA trùng bản 20/12); bản local 00:25 đã được cập nhật nhiều. Xem kết quả đối chiếu lại tại `docs/BAO_CAO_DOI_CHIEU_LAI_2026-12-21.md`.

- **Thời điểm lập:** 2026-12-20, 23:20 (Asia/Saigon).
- **Báo cáo được đối chiếu:** [Google Doc](https://docs.google.com/document/d/1zFlWF2ES-TgYbcH2M4KrPLu_ugz-eSoLt8Jvg4fhT5g/edit) — bản xuất text lúc 23:00 ngày 20/12/2026 (122.746 ký tự; bìa 15/11/2026; hiện trạng triển khai 26/11/2026).
- **Repo:** `Kiosk_Rental_System` — `main` @ `5d5fda9`, working tree còn thay đổi chưa commit; submodule `kiosk_rental` @ `90fc02e` + nhiều thay đổi chưa commit; MySQL 8.0.46, schema `kiosk_rental_system`.
- **Phạm vi:** audit chỉ đọc, không sửa mã nguồn/tài liệu hiện hữu; báo cáo này là tệp mới duy nhất được tạo. Có chạy lại 3 bộ kiểm thử và một số truy vấn read-only để lấy số đo hiện tại.
- **Lưu ý về cách đọc:** các số dòng trong tệp xuất text (`scratch/google_doc_current.txt`) chỉ để tra cứu nội bộ; vị trí tương ứng trong Google Doc là tên mục/bảng được nêu kèm.

## 0. Tóm tắt điều hành

Báo cáo có bố cục tốt, câu chuyện nghiệp vụ rõ và nhiều thiết kế đúng hướng. **Nhưng nội dung là ảnh chụp trước đợt gia cố P0–P3 (tháng 11/2026), không còn khớp với dự án ngày 20/12/2026.** Nếu bảo vệ nguyên văn, các điểm sau đây có rủi ro bị Hội đồng chất vấn nặng:

1. **Số kiểm thử, số bằng chứng và mức độ hoàn thiện** đã lỗi thời: báo cáo ghi 248 PHPUnit / 1.224 assertions / 16 Flutter / 11 AI; hiện tại là **668 passed / 5.247 assertions / 148 Flutter / 150 AI** (số đo lại 20/12).
2. **Sai động cơ OCR và sai số AI chính:** báo cáo dùng PaddleOCR và mAP@0.5 99,4%; hiện tại OCR chính là **FastPlateOCR (CCT-S v2)**, mô hình production là `best_hue_gate.onnx` (`v3_nightboost/seed_42`) với **mAP@0.5 93,50% trên holdout đêm độc lập 47 ảnh/17 xe**; 99,4% chỉ là val trong train-run của mô hình nền.
3. **Sai quy mô CSDL/API:** báo cáo ghi “7 bảng”, “29 endpoint”; hiện tại là **44 bảng / 97 migrations**, **64 route `/api/v1`**; chỉ **4/29 endpoint trong Phụ lục A** còn khớp chính xác method + path.
4. **Sai quy tắc tính phí đang chạy:** báo cáo mô tả miễn phí 15 phút, block 1h/4h/12h, qua 24:00 mới tính overnight, ví dụ 70.000đ; code hiện tại không có grace 15 phút, overnight là >720 phút và mặc định đang bật **biểu giá dịch vụ cố định/lượt** (`service_fee_tariff_enabled = true`).
5. **Sai kiến trúc hiện thực:** “Modbus/TCP”, “WebSockets”, “camera 2K”, “2 đầu đọc UHF 4-port”, “2 USB relay” không đúng với hiện trạng (HTTP relay LCUS-2 qua CH340; Gate Monitor dùng SSE; camera 3K 2880×1620; 1 đầu đọc S130L; 1 mạch LCUS-2).
6. **Sai trạng thái triển khai/lộ trình:** báo cáo vẫn dùng mốc 26/11 “đang lắp đặt camera, chưa đấu nối RTSP”, trong khi tài liệu chốt 19/12 xác nhận **nguyên mẫu nghiên cứu, chưa lắp đặt thực địa/chưa nghiệm thu vận hành**; tuyên bố “sẵn sàng đấu nối vận hành thực tế” và “chuyển phase 2 không cần sửa code” là quá mức.
7. **Nhiều bằng chứng hiện trường/test-drive không còn tái hiện được** với dữ liệu hiện tại (26 kiosk, MB-0017, FNB-0019, VETC_FUTA_01, hạn mức 50 triệu; nút Demo Admin; tra cứu VETC không mật khẩu).

Điểm quan trọng: bản luận văn local cập nhật 19/12 (`docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md`) **đã sửa được một phần** (FastPlateOCR, 93,5% holdout, 609/148/150, phạm vi nguyên mẫu), nhưng vẫn còn các lỗi 360/77/77, “7 bảng”, “29 endpoint”, quy tắc phí cũ. Không nên chép nguyên bản local sang Google Doc mà phải rà lại theo bảng dưới đây.

### 0.1. Snapshot đo lại ngày 20/12/2026

| Hạng mục | Kết quả đo hiện tại | Cách đo / lưu ý |
| :--- | :--- | :--- |
| Backend PHPUnit | **668 passed / 5.247 assertions**, 66,89s, 91 test file | `php artisan test`, chạy 23:03:58–23:05:07; exit 0 |
| Mobile Flutter | **148 tests / 24 file**; chạy sạch 148/148 | `flutter test`, chạy lại 23:10:08–23:10:52; lần chạy đầu khi có tải song song: 147/148 do test 401 phụ thuộc `Future.delayed(20ms)` (chi tiết mục C1) |
| AI Service | **150 tests — OK**, 66,49s | `python -m unittest test_alpr` (chạy lại 23:08–23:09); lần chạy có tải song song cũng OK 150 tests/106,94s |
| CSDL | **44 bảng** trong schema chính; **97 migration** | `php artisan db:show --json`; `Get-ChildItem database/migrations`; 7 bảng framework (migrations, jobs, failed_jobs, sessions, notifications, password_reset_tokens, personal_access_tokens) |
| Route | 235 route tổng; **64 route `/api/v1`** | `php artisan route:list --json`; có 89 route API nếu tính cả ngoài `/api/v1` |
| Mốc máy sinh gần nhất | `PROJECT_FACTS.md`: 659/5.146/148/150 lúc 13:19:50, HEAD `5d5fda9` | **Đã cũ**: sau 13:19 code còn đổi (thêm migration 20:13, test, sitemap/parking). Không dùng 659 như số hiện hành nếu không ghi rõ mốc |

> **Khuyến nghị bắt buộc:** chốt một baseline duy nhất (commit HEAD hoặc ghi rõ working tree dirty), chạy lại `generate_report.ps1 -RunTests`, rồi mới trích số vào luận văn. Không trộn 248/1.224 (báo cáo cũ), 609/4.581 (local 19/12), 659/5.146 (facts 13:19) và 668/5.247 (đo lại 23:05) trong cùng một tài liệu.

## 1. FINDING CRITICAL — cần sửa trước khi nộp/bảo vệ

### C1. Số kiểm thử lỗi thời và tuyên bố “100% pass” không còn đáng tin cậy
- **Báo cáo:** Tóm tắt; §2.9.2; Bảng 3.4; §3.3.1–3.3.2; §3.6; Kết luận: *248 PHPUnit tests / 1.224 assertions; 16 Flutter tests; AI 11 tests / 18 assertions; 100% PASSED*. §2.10 lại ghi **204 ca** (mâu thuẫn nội bộ).
- **Hiện trạng:** Backend **668 passed / 5.247 assertions** (91 file); Flutter **148 tests** (24 file); AI **150 tests OK**. Ba file test Flutter nêu trong báo cáo vẫn đúng số cũ (widget 5, staff_ops 2, merchant_ops 5) nhưng `new_screens_test.dart` đã là 5; nhiều file mới (p0/p1/p2, push, offline, QR…) ra đời sau bản báo cáo.
- **Bằng chứng:** `docs/reports/PROJECT_FACTS.md:125-127` (659/5.146/148/150, 13:19); kết quả chạy lại của tôi ghi trong bảng 0.1; `mobile_app/test/p0_auth_hardening_test.dart:642-675`; `mobile_app/lib/features/auth/application/auth_controller.dart:142-150`.
- **Vấn đề chất lượng cần nói đúng:** lần chạy Flutter đầu tiên khi chạy song song với AI tests báo **147 passed / 1 failed** ở test “401 handler also detaches the device FCM token”: sau `handleUnauthorized()` test chỉ chờ `Future.delayed(20ms)` (dòng 666–669). Chạy riêng file: **20/20 pass**; chạy lại toàn bộ khi máy rảnh: **148/148 pass**. Đây là **test flaky do chờ thời gian cố định**, không phải lỗi nghiệp vụ, nhưng đủ để không được tuyên bố “100% ổn định” nếu chưa sửa (nên dùng `pumpUntil`/poll thay vì 20ms).
- **Sửa:** cập nhật toàn bộ con số theo baseline mới; nêu rõ thời điểm + lệnh; sửa 204→thống nhất; thêm AI 150; thêm ghi chú flaky hoặc sửa test trước khi công bố 100%.

### C2. Sai động cơ OCR và sai ngữ cảnh số liệu AI
- **Báo cáo:** Tóm tắt; §2.6; §3.2.1; Kết luận: OCR = **PaddleOCR (DBNet + CRNN)**, `PaddleOCR v2.7`; mAP@0.5 **99,4%** / P 98,6% / R 99,7%; “Accuracy 98,5% (đo thực địa sau đấu nối camera)”; mục tiêu “phát hiện 100% tráo thẻ”.
- **Hiện trạng:** OCR chính là **FastPlateOCR CCT-S v2 (ONNX)**; chuỗi ưu tiên `FastPlateOCR → LPRNet → PaddleOCR → EasyOCR`; PaddleOCR chỉ là backend dự phòng và không có trong `requirements.txt`. Mô hình production là `best_hue_gate.onnx` (`v3_nightboost/seed_42`, 12 epoch/416), không phải `yolov8n.pt` 20 epoch/640. Con số 99,43% mAP@0.5 trong `training_metrics.json` (28/10/2026) là **val trong train-run của mô hình nền**; holdout đêm độc lập 47 ảnh/17 xe của production: **mAP@0.5 93,50% / recall 93,62%**; trung bình 3 seed 87,80% ± 6,65; chỉ 5/17 nhóm biển đọc được, chưa có tập mưa.
- **Bằng chứng:** `ai_service/ocr_engine.py:62,130-159`; `ai_service/weights/training_metrics.json`; `ai_service/weights/hue_gate_training_metrics.json`; `docs/AI_SERVICE_EVAL.md:35-56,75-81,100-110`; `docs/reports/PROJECT_FACTS.md:68-99`.
- **Về 98,5% / 100% / độ trễ:** không tìm thấy raw log cho 98,5% end-to-end, 100% chống tráo thẻ hay 21,5 + 4,8 + 41,9ms; chính báo cáo ghi “sẽ bổ sung sau khi đấu nối” (dòng 1578, 1749, 1764, 1767). Benchmark hiện có: khoảng 90ms/frame process (detector ≈67–69ms + OCR ≈20–23ms, chưa gồm capture/HTTP/API/relay); video 13,1 / 10,7 / 17,6 FPS; benchmark tải 10 phút (bản v2, GPU) p95 ≈643ms/process_frame. OCR-only 98,71% exact-match trên 855 crop nhưng 592/855 là ảnh train, không phải test độc lập. Có nhánh `soft_fuzzy` (OCR conf <0,85, lệch 1 ký tự) vẫn `verified` — nên “100% tráo thẻ” càng phải bỏ.
- **Sửa:** thay PaddleOCR→FastPlateOCR (có thể giữ một đoạn lý thuyết PaddleOCR ngắn, ghi rõ là backend dự phòng); đưa 99,4% về “mốc tham chiếu val mô hình nền, 28/10/2026”; thêm bảng holdout 93,5% + giới hạn; bỏ 98,5%/100%/≤200ms hoặc ghi rõ “mục tiêu/giả định, chưa đo”; bổ sung FPS/độ trễ đo được kèm nguồn.

### C3. “CSDL 7 bảng” và chỉ mục không còn đúng
- **Báo cáo:** Mở đầu; §2.4; §2.10: **7 bảng chuẩn hóa 3NF**. Bảng 2.6 liệt kê 11 bảng (users, fleet_wallets, vehicles, rfid_tags, vehicle_events, vehicle_entries_exits, wallet_transactions, kiosks, contracts, utility_bills, kiosk_violations). §2.4.2 nhắc `idx_plate_search`, `idx_open_passage` và bảng **`gate_passages`**.
- **Hiện trạng:** schema chính có **44 bảng**, **97 migrations**; bảng đúng là `vehicle_entries_exits` (không có `gate_passages`). `idx_events_gate_time(gate_type,event_time)` và index `processed_status` có thật; không có `idx_plate_search`, `idx_open_passage`; hiện có `vehicle_entries_open_plate_unique(open_plate_normalized)` và `idx_entries_exit_time`. “7 bảng” chỉ có thể đúng nếu nói *7 bảng Smart Gate mới* (vehicles, rfid_tags, gate_readers, gate_cameras, vehicle_events, vehicle_entries_exits, parking_rates), không phải toàn bộ CSDL.
- **Bằng chứng:** kết quả `db:show`; migration `2026_12_20_000006_harden_data_integrity_constraints.php:28-33`; `2026_10_28_000004_create_vehicle_events_table.php:32`; `PROJECT_STATUS.md:7,9`; danh sách 44 bảng đo trực tiếp.
- **Sửa:** viết lại §2.4/§2.10 theo ERD hiện tại (44 bảng), nêu rõ phạm vi nếu chỉ muốn nói 7 bảng Smart Gate; sửa tên bảng/index cho khớp migration. Nếu không có thời gian vẽ lại ERD 44 bảng, ít nhất phải sửa câu và chỉ mục.

### C4. Phụ lục A (29 endpoint) và ma trận RBAC đã lỗi thời
- **Báo cáo:** “29 endpoint API chuẩn RESTful Sanctum” (Kết luận, Phụ lục A). Vai trò: admin, staff, fleet, **merchant**; nhiều endpoint Public không mật khẩu; `auth/profile`, `fleet/cards/virtual-card`, `staff/gate/status`, `gate/events/rfid-scan`, `gate/events/alpr-scan`, `gate/events/fuse`, `webhooks/bank/vietcombank`, `reports/reconciliation/*`, `public/lookup`, `system/health`…
- **Hiện trạng:** có **64 route `/api/v1`** (89 route API nếu tính ngoài `/api/v1`). So khớp đúng method+path với Phụ lục A: **chỉ 4/29** (`POST auth/login`, `POST auth/logout`, `GET fleet/vehicles`, `GET merchant/violations`); 19/29 có chức năng tương đương nhưng khác path/method; 6/29 không còn. Ví dụ: `auth/profile`→`auth/me`; `staff/gate/status`→`staff/gate-monitor/live`; `.../barrier/override`→`.../gate-monitor/barrier-override`; `gate/events/rfid-scan`→`/api/v1/rfid/event`; `alpr-scan`→`/api/v1/camera/event`; `public/lookup` nay là `/api/v1/public/vetc/lookup` và **yêu cầu `auth:sanctum` + role admin/staff/fleet**, không public. Phụ lục A bỏ sót 60/64 route v1 hiện có (trong đó có P1/P2: offline whitelist, transport contracts, wallet topup orders, FCM device tokens, notifications, change-password…).
- **RBAC:** DB thật `users.role = ENUM('admin','staff','customer','fleet')` — **không có role `merchant`**. Tài khoản `merchant01@local.com` có role **customer**; route merchant dùng `role:customer,admin` (`routes/api.php:198`); “Merchant” chỉ là persona UI. “Admin” cũng có màn hình mobile (4 vai trò, không phải 3).
- **Bằng chứng:** đối chiếu `php artisan route:list --json` với 29 dòng Phụ lục A; `kiosk_rental/routes/api.php:114-118,198`; migration `2026_11_12_000001_add_user_id_to_fleet_wallets_and_customers.php:16`; `MobileDemoSeeder.php:60-70`.
- **Sửa:** tạo lại Phụ lục A từ `route:list` (hoặc thu gọn còn đúng các route mobile đang dùng); sửa RBAC thành 4 role admin/staff/fleet/customer + ghi chú persona Merchant; bỏ các endpoint Public không còn tồn tại.

### C5. Quy tắc tính phí trong báo cáo trái với code đang chạy
- **Báo cáo:** §2.1.3/§2.8.2: miễn phí ≤15 phút; 15–60 phút block cơ bản; >60 phút lũy tiến; “qua mốc 24:00 mới tự động áp cước lưu đêm”; ví dụ 75B-012.34 ra cổng = 70.000đ; lớp `TariffBillingService.php`.
- **Hiện trạng:** `ParkingFeeCalculator::resolveBlockType()` xếp **≤60 phút vào `under_1h`** (không có grace 15 phút); `overnight` là **>720 phút (12 giờ)**, không phải qua mốc 24:00; >1.440 phút mới cộng ngày + phần dư. Quan trọng hơn, `service_fee_tariff_enabled` mặc định **true** (`config/gate.php:58`), nên luồng cổng hiện gọi `ServiceFeeCalculator` — biểu giá **cố định/lượt** theo loại xe (bus_over_30 = 20.000đ, visitor_le_29 = 20.000đ, …), không phải block theo giờ. DB hiện có 2 xe, cả hai `service_fee_mode=tariff`; không có xe 75B-012.34; `TariffBillingService` không tồn tại trong repo. `parking_rates` (block rate) vẫn còn nhưng không phải luồng đang chạy mặc định.
- **Bằng chứng:** `kiosk_rental/app/Services/ParkingFeeCalculator.php:19-34,87-115`; `config/gate.php:58`; `app/Services/CameraEventProcessor.php:588-598`; `ServiceFeeCalculator.php:64-149`; DB `service_fee_rates`/`vehicles`; tinker `config('gate.service_fee_tariff_enabled')` → true.
- **Sửa:** viết lại §2.1.3 + §2.8.2 theo biểu giá đang vận hành; phân biệt rõ `parking_rates` (kế thừa) và `service_fee_rates` (đang bật); nêu rõ nếu bật/tắt bằng cấu hình; xóa ví dụ 70.000đ nếu không tái lập được. Đây là lỗi ảnh hưởng trực tiếp học thuật vì đó là “động cơ tính phí” cốt lõi.

### C6. Kiến trúc hiện thực và thông số phần cứng bị mô tả sai
- **Báo cáo:** điều khiển barie bằng **Modbus/TCP**; Gate Monitor dùng **WebSockets**; camera **2K**; **02 đầu đọc UHF 4-port**; **02 USB Relay**; tần số 920–925 MHz, **công suất phát 30 dBm**; beamwidth 65°×65° (có chỗ 70°×70°).
- **Hiện trạng:** (a) barie qua **HTTP relay**: Laravel `GATE_BARRIER_DRIVER=http_relay` POST tới `http_relay_server.py` (127.0.0.1:8787), server phát khung LCUS qua USB CH340/COM13 (9600bps) tới **1 mạch LCUS-2** đấu tiếp điểm khô song song remote không dây; **không có chữ Modbus nào trong app/scripts/simulators**. Từ 19/12 chỉ làn RA nối relay; auto-close mặc định tắt; không có cảm biến an toàn (radar/loop/nút khẩn). (b) Gate Monitor dùng **SSE** (`text/event-stream`), client `EventSource`, fallback polling **1000ms** (dev 1500ms); không có Reverb/WebSocket trong `composer.json`; live view dùng MJPEG/snapshot stream server cổng 8554. (c) Video thực tế **2880×1620, 20fps (3K)**, không phải 2K. (d) Chỉ xác nhận **01 Hopeland S130L TCP/IP 192.168.1.116:9090**, anten 9dBi 1 cổng; chưa có đầu đọc làn RA/4-port. (e) Tần số thực tế 918,4–923 MHz, kênh 36 = 920,75MHz, **20 dBm**; 30 dBm vượt mức ERP 500mW nếu dùng anten 9dBi — cần rà lại quy chuẩn trước khi in. 2 camera Imou, 2 barie vật lý, 2 làn in/out là đúng.
- **Bằng chứng:** `scripts/http_relay_server.py:28-38,507-535`; `kiosk_rental/app/Services/GateBarrierService.php:156-178`; `Admin/GateMonitorController.php:66-131`; `resources/views/admin/gate/monitor.blade.php:1993,2037-2046`; `docs/nghiem_thu_rfid/s130l.md:15-23`; `docs/ADR/ADR-2026-12-19-multisite-safety.md:205`; `docs/AI_SERVICE_EVAL.md` và video `datasets/hue_bus_station_field/raw_videos/day/...` (probe 2880×1620@20fps).
- **Sửa:** §2.3.1/2.5/2.8.1/3.4: thay Modbus→HTTP relay/LCUS-2/CH340; WebSockets→SSE; 2K→3K 2880×1620@20fps; 2 reader 4-port→1 S130L 1 cổng (ghi rõ đầu đọc làn RA chưa xác nhận); 2 USB relay→1 LCUS-2; sửa công suất 20 dBm / 918,4–923 MHz (hoặc ghi rõ nếu đây là thiết kế chưa triển khai thì phải có nguồn quy chuẩn); thống nhất beamwidth 65° hoặc 70°.

### C7. Trạng thái triển khai và lộ trình đang mâu thuẫn, “chuyển phase không cần sửa code” là sai
- **Báo cáo:** hiện trạng 26/11: “đang bắt đầu lắp đặt 02 camera Imou… chưa đấu nối RTSP; đầu đọc RFID/Relay chưa lắp”; 2 phase: Phase 1 **12/2026–01/2027** (xe máy CBCNV), Phase 2 **02/2027 trở đi**; Phụ lục C: Phase 1 **10–12/2026**, Phase 2 **Quý 1/2027**. §3.4.4: chuyển phase “không cần tái cấu trúc/sửa code cốt lõi, chỉ cấu hình thêm bản ghi”, `vehicles.vehicle_type` hỗ trợ motorbike/car/coach_29/bus_45; `gate_cameras/gate_readers` quản lý thiết bị theo mã cổng. Tóm tắt/Kết luận: “sẵn sàng đấu nối vận hành thực tế”.
- **Hiện trạng:** tài liệu chốt 19/12 (`TOAN_VAN...md:86`, `QA_HOI_DONG...md:5,16`, ADR): **nguyên mẫu nghiên cứu, chưa lắp đặt thực địa, chưa nghiệm thu vận hành**; chỉ 1 bến/1 cặp làn; chưa có cảm biến an toàn; **NO-GO** cho vận hành thực địa. Camera đã có video thực địa để benchmark nên câu “chưa đấu nối RTSP” cũng cần diễn đạt lại thành “chưa nghiệm thu thực địa”. P3 đa bến/4 làn + an toàn là **design-only – TARGET ONLY, NOT IMPLEMENTED**. Schema hiện tại: 0 cột `site_id`, `gate_type` enum in/out, `vehicles.vehicle_type` không có `motorbike`; stream server cố định `CAM_IN_01`/`CAM_OUT_01`; ROI config cố định 2 camera. Do đó phase 2 không thể chỉ “thêm bản ghi”. Lộ trình hiện hành P3 bắt đầu pilot 1 cặp làn Cổng 1, không phải lối xe máy.
- **Bằng chứng:** `docs/ADR/ADR-2026-12-19-multisite-safety.md:14,35-36,205,310`; `docs/architecture/p3-hardcoded-single-site-inventory.md:8,22-35`; `ai_service/stream_server.py:47-58,98-101`; `kiosk_rental/app/Http/Controllers/Admin/GateMonitorController.php:147`; `scripts/install_edge_services_nssm.ps1:21-23,74`; `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md:5,16`.
- **Sửa:** thống nhất một mốc trạng thái duy nhất (đề nghị: “nguyên mẫu nghiên cứu; chưa lắp đặt thực địa/chưa nghiệm thu”; nếu camera thực tế đã lắp, nêu rõ “đã có camera tại cổng nhưng chưa nghiệm thu hệ thống”); xóa “sẵn sàng vận hành thực tế”, “chỉ cần cấu hình thêm bản ghi”; chọn một bộ ngày cho 2 phase (hoặc bỏ ngày cứng, nêu theo Quý) và cập nhật theo quyết định P3 mới; bổ sung điều kiện NO-GO/an toàn.

### C8. Bằng chứng test-drive/di động không còn tái hiện được
- **Báo cáo:** §3.3.3 + Bảng 3.5 + Hình 3.5: 4 luồng thực tế trên Xiaomi Redmi Note 12 (Snapdragon 685); 26 kiosk; MB-0017 + Nguyễn Văn An + HD-2026-0001; FNB-0019 (19,8m², 5,4tr/tháng, cọc 10,8tr); VETC_FUTA_01 hạn mức 50tr; Welcome có 4 nút demo (gồm Admin); tra cứu VETC không mật khẩu; APK 51,9MB.
- **Hiện trạng:** ADB hiện tại: thiết bị **Redmi Note 12 Pro 5G (Dimensity 1080)**, không phải Note 12 Snapdragon 685. DB sau clean seed 20/12: `kiosks` = **164**; `MB-0017`, `FNB-0019`, `VETC_FUTA_01` = 0; `fleet_wallets` = 2 (`VETC_DEMO_75A19790`, `VETC_DEMO_ENTERPRISE`), credit_limit = 0; `merchant01@local.com` (role customer) không còn hợp đồng/hóa đơn/vi phạm; HD-2026-0001 gắn kiosk id 1 `DVK-0001`, khách DEMO. Welcome chỉ còn **3 nút demo** (FUTA, Nhân viên, Tiểu thương), không có Admin; cả cụm nằm trong `if (EnvConfig.showDevTools)` → bản release không có nút demo. `/api/v1/public/vetc/*` yêu cầu đăng nhập (auth + role admin/staff/fleet), không còn “tra cứu không mật khẩu”. APK 51,9MB duy nhất tìm thấy là bản **v1.0.0+1 (15/11/2026)**; app đang cài là **v1.1.0+2 (19/12)**; không có APK 1.1.0 trong repo/docs/releases để đo. Nút đăng nhập demo ở bản release cũng không còn.
- **Bằng chứng:** `mobile_app/lib/features/auth/presentation/welcome_screen.dart:537-599`; `mobile_app/lib/core/config/env_config.dart:16-23`; `kiosk_rental/routes/api.php:114-118`; DB (tinker/query); `staff_ops_hub_screen.dart:707-789`; `dynamic_navigation_rbac_test.dart:10,54,98,142`; `docs/HUONG_DAN_TRIEN_KHAI_MOBILE_APP.md:16`.
- **Sửa:** nếu muốn giữ 4 luồng, phải tạo lại dữ liệu demo và ghi rõ đây là *test-drive thủ công trong môi trường demo*, không phải thực địa; cập nhật tên thiết bị/chipset; ghi rõ APK version (1.0.0 cũ hay 1.1.0 hiện hành) hoặc build lại và đo; bỏ mô tả nút demo/public lookup không còn đúng, hoặc ghi nhận là đã thay đổi.

## 2. FINDING IMPORTANT — nên sửa để báo cáo nhất quán và đủ tầm

### I1. Toolchain và phiên bản trong báo cáo không khớp môi trường đo
- **Báo cáo:** PHP 8.5.0; Laravel 13.8/13.8.3; Python 3.11; PyTorch 2.2; PaddleOCR v2.7; MySQL 8.4.3 Enterprise; Flutter 3.44.0/Dart 3.12.0; tài liệu còn ghi Laravel 11/12.
- **Hiện trạng:** PHP **8.5.8**, Laravel **13.20.0** (`composer.lock`), Python **3.14.2**, MySQL **8.0.46**, Dart 3.12.0/Flutter 3.44.0; AI runtime thực tế dùng onnxruntime + fast-plate-ocr. Không có MySQL 8.4.3 Enterprise.
- **Bằng chứng:** `docs/reports/PROJECT_FACTS.md:110-119`; `composer.lock` (laravel/framework v13.20.0); `php artisan db:show`; `ai_service/requirements.txt`.
- **Sửa:** cập nhật Bảng 3.1 và các câu liên quan; ghi môi trường đo tách khỏi môi trường phát triển nếu khác. Nếu muốn nêu thiết kế “Laravel 11/12” thì bỏ; dùng đúng phiên bản đang chạy.

### I2. Mô tả pipeline 3 tầng thiếu nhiều thành phần đang chạy; regex/ma trận OCR không khớp code
- **Báo cáo:** YOLOv8n → CLAHE + Otsu → OCR; regex `^(1[1-9]|[2-9][0-9])[A-Z]([0-9]{4,5}|-[0-9]{3}\.[0-9]{2})$`; “100% chuỗi chuẩn hóa”; Phụ lục B ghi 1→I, biển vàng cho phép ký tự thứ 4 là chữ, tách 2 dòng theo 40/60.
- **Hiện trạng:** code có 2 detector (YOLO COCO xe + best_hue_gate), ROI polygon 2 vùng (`detection_roi`, `trigger_zone`), tracker + voting ≥2 frame + trọng số sharpness, chống tailgating/anti-passback, glare reduction, CLAHE, warp, upscale/tách 2 dòng bằng Sobel động, `PlateParser` cấm I/O/Q/J/W, whitelist tỉnh + series đặc biệt; không có Otsu trong `ai_service`; regex thật `^([1-9][0-9])([A-Z])([0-9]{4,5})$` + biến thể 2 chữ cái, không khớp regex báo cáo.
- **Bằng chứng:** `ai_service/ocr_engine.py:292-414,482-510,614-631`; `ai_service/plate_parser.py:33-78,166,221-224`; `ai_service/detector.py:429-575`; `ai_service/tracker.py:203-312,413-600`; `docs/P0_UNVERIFIED_AUDIT.md`.
- **Sửa:** mô tả đúng pipeline (3 tầng logic vẫn giữ được, nhưng nói rõ tầng 0 tiền xử lý/ROI/tracking nếu có); cập nhật regex và bảng Phụ lục B theo `plate_parser.py`; bỏ tuyên bố “100%”.

### I3. Báo cáo bỏ sót các năng lực/sửa đổi lớn P0–P3 đã có trong repo
- **Hiện trạng:** P1 offline whitelist + TTL 86400s + fail-closed `DENY_STALE_WHITELIST`, dead-letter ALPR TTL 300s, bảng `gate_payment_exceptions`/overpayment; P2 hợp đồng vận tải định kỳ (4–5 bảng `transport_contract*`, 11 route API, API-only); biểu giá dịch vụ/lượt + vé tháng + hồ sơ theo loại xe (`service_fee_rates`, `vehicle_monthly_passes`, 4 route admin); wallet topup orders/bank IPN; notifications + device tokens + change-password; parking slots/schedules; admin wallet read-only; offline draft mã hóa; QR scanner; 4 role.
- **Báo cáo:** chỉ miêu tả P0/phase 2 kiểu cũ, gần như không nhắc các năng lực trên; §3.5 vẫn đề xuất “phân loại loại xe/màu sơn” trong khi code đã có `color_classifier.py` và các trường màu/loại xe.
- **Bằng chứng:** `routes/api.php:166-191`; migration 2026_12_18/20; `PROJECT_STATUS.md:3,7-9`; `docs/superpowers/reports/2026-12-19-hardening-delivery.md`; `ai_service/color_classifier.py`; `mobile_app/lib/core/security/offline_draft_cipher.dart`.
- **Sửa:** thêm một mục “Các hạng mục đã triển khai sau bản thảo 11/2026” (ngắn gọn) hoặc cập nhật §2.9/§3.3; nêu rõ cái nào đã kiểm thử phần mềm, cái nào API-only, cái nào mới là thiết kế (P3).

### I4. Một số tuyên bố kỹ thuật khác quá chặt so với code
- `mismatch` → “khóa cần barie/khóa barie” (dòng 904, 1293–1294): từ 16/12 `allow_close_actions=false`, close/lock bị chặn; hệ thống chỉ **không cấp lệnh mở**, auto-close mặc định tắt; chưa có cảm biến an toàn. Cần sửa câu thành “giữ lệnh mở/không cấp lệnh mở + cảnh báo”. (`config/gate.php:80-101`; `GateBarrierService.php:180-198`).
- “Redis EXISTS” (dòng 1150): runtime dùng Laravel Cache store **file** (`CACHE_STORE=file`), khóa dedup hiện `rfid_dedup:{gate}:{reader}:{epc}`, `Cache::add` atomic + lock, TTL 10s, có `read_count`, idle-timeout gia hạn; không phải Redis. Nên nói “Laravel Cache (hiện file), atomic add; kiến trúc có thể thay Redis” nếu muốn.
- “Đồng hồ mili-giây + drift compensation” (dòng 1313): client `setInterval` 1s, resync khi lệch >2000ms — không phải ms precision. “Server-Sent Events/polling 2000ms” cũng cần cập nhật thành SSE + fallback 1000/1500ms.
- “WebSocket (RFC 6455)” bảng so sánh lý thuyết có thể giữ, nhưng phải nói rõ hệ thống chọn SSE.
- “2 dòng 40/60” — code dùng Sobel động; “Otsu” không có (đã nêu ở I2).

### I5. Bảng 3.3/3.4 và các bảng số liệu khác cần kiểm lại nguồn
- Bảng 3.3 (epoch 1–20) không còn `results.csv`/`args.yaml` của run 20 epoch; chỉ còn JSON tổng hợp. Nếu không có log gốc, bỏ bảng hội tụ hoặc ghi rõ nguồn/không tái lập được. Tương tự 21,5/4,8/41,9ms không có raw log.
- Bảng 3.4: số test từng file đã thay đổi: MobileAuthApiTest 4→6, MobileFleetVetcApiTest 4→5, MobileStaffOpsApiTest 7→9; MobileMerchantOps 7, VietQrPayment 7. Các “30 ca cho phân hệ cổng” cũng cần đếm lại theo code.
- Bảng 3.5: 4 luồng test-drive không có log/screenshot/metadata; dữ liệu demo đã bị clean. Nếu không tái lập được, chuyển thành “kịch bản mô phỏng” thay vì “kết quả test-drive thực tế”.
- Ngoài ra, test `p0_auth_hardening_test.dart` phụ thuộc `Future.delayed(20ms)` (xem C1) — nên sửa vì đây là flaky test.

## 3. MÂU THUẪN NỘI BỘ TRONG CHÍNH BÁO CÁO (phải sửa dù không cần mở repo)

| Mâu thuẫn | Vị trí |
| :--- | :--- |
| 248 test / 1.224 assertions vs **204 ca** | Tóm tắt, §2.9.2, Bảng 3.4, §3.6, Kết luận vs §2.10 |
| “CSDL 7 bảng” vs Bảng 2.6 liệt kê 11 bảng; nhắc thêm `gate_passages`, `gate_cameras`, `gate_readers` | §2.4, §2.10 vs Bảng 2.6, §2.4.2, dòng 1735 |
| Phase 1 12/2026–01/2027, Phase 2 02/2027 vs Phụ lục C 10–12/2026, Quý 1/2027 | §3.4.1 vs Phụ lục C |
| “WebSockets & Giao diện Staff Gate” vs “polling 2000ms” (và SSE ở đoạn lý thuyết) | Bảng 2.3 vs §2.8.1, §1.4 |
| Laravel 13.8 vs tài liệu tham khảo “Laravel 11.x / 12.x”; MySQL 8.0 vs MySQL 8.4.3 Enterprise | §2.3.1, §3.1.1 vs [16] |
| Beamwidth 65°×65° vs 70°×70°; 30 dBm vs “EIRP 2W/33 dBm” | §1.2 vs §2.3.3 |
| “Accuracy 98,5% (đo thực địa)” / “phát hiện 100% tráo thẻ” vs ghi chú “sẽ bổ sung sau khi đấu nối” | Bảng 2.8, NFR-02 vs dòng 1578, 1749, 1764, 1767 |
| Tuyên bố “100% pass” vs thực tế hiện tại có test Flutter phụ thuộc thời gian (flaky khi tải) | §3.3 vs lần chạy 23:05 (xem C1) |

## 4. ĐIỂM BÁO CÁO ĐÚNG — NÊN GIỮ

- **Bài toán, mục tiêu, bối cảnh nghiệp vụ:** mô tả luồng cổng, hai nhóm phương tiện (fleet/guest), nhu cầu kiểm soát doanh thu và trải nghiệm người dùng rõ ràng; giữ nguyên khung lập luận.
- **Kiến trúc 4 tầng logic** (Presentation → Laravel/DB → Edge AI/IoT → thiết bị) vẫn đúng sau khi sửa công nghệ tầng/stack.
- **Dung hợp đa cảm biến ±5s, 3 trạng thái `verified/mismatch/camera_only`**, chống tráo thẻ, dedup RFID 10s, chống tailgating/anti-passback, offline buffering: có thật trong code và test.
- **Sanctum Bearer cho mobile; HMAC/device key cho thiết bị cổng; ví prepaid/postpaid + khóa bi quan/lockForUpdate + idempotency; VietQR EMVCo + webhook fail-closed:** đúng hướng, có code/test. Nên giữ và chỉ chỉnh câu chữ cho chính xác.
- **Bảng 2.6 (các bảng cốt lõi)** tồn tại; 7 bảng Smart Gate mới đều có thật (chỉ không phải toàn bộ CSDL). `idx_events_gate_time`, `processed_status` đúng.
- **Tổng 514 ảnh** đúng; **Bảng 3.3 Epoch 20** khớp `training_metrics.json:8-12` (P 98,63%; R 99,69%; mAP50 99,43%; mAP50-95 65,43%) — giữ nếu ghi rõ “val trong train-run mô hình nền, tham khảo; không phải generalization”.
- **Hạ tầng phần cứng cơ bản:** 2 camera Imou IP RTSP, 2 barie vật lý, 2 làn in/out, 9dBi UHF, USB relay CH340 — đúng; chỉ sửa thông số/resolution/số lượng cụ thể (C6).
- **Phần lớn danh mục Use Case/vai trò/nghiệp vụ** (trừ merchant role) phản ánh đúng hệ thống; nên giữ cấu trúc chương 2 và tận dụng lại các sơ đồ sau khi cập nhật chú thích.
- **Các disclaimer cuối chương 3/kết luận** “chưa có dữ liệu thực địa, sẽ bổ sung sau khi đấu nối” là đúng tinh thần — hãy đưa lên đầu chương 3/tóm tắt dưới dạng “phạm vi bằng chứng” và bỏ các con số đo thực địa giả định.

## 5. CHECKLIST SỬA BÁO CÁO (theo thứ tự ưu tiên)

1. **Tóm tắt + Abstract + Keywords (VN/EN):** PaddleOCR→FastPlateOCR; 99,4%→nêu rõ val nền hoặc 93,5% holdout; 248/16/11→số mới; bỏ “100%/ổn định”; thêm câu “nguyên mẫu nghiên cứu, chưa nghiệm thu thực địa”; sửa tên thiết bị; bỏ public lookup không mật khẩu.
2. **§2.4 + Hình 2.9/2.10:** 44 bảng/97 migrations; sửa index, `gate_passages`; nếu không vẽ lại ERD toàn bộ, ghi rõ ERD chỉ minh họa nhóm Smart Gate 7 bảng và dẫn ERD/Archify hiện hành.
3. **§2.6 + Phụ lục B:** thay OCR và pipeline; regex thật; bỏ Otsu/40-60; ghi rõ các module ROI/tracker/voting/dead-letter; bỏ 98,5%/100%; bổ sung holdout + giới hạn.
4. **§2.1.3 + §2.8.2:** viết lại quy tắc phí theo `ServiceFeeCalculator` (đang bật) và `ParkingFeeCalculator`; nêu rõ grace/overnight thực tế; bỏ ví dụ 70k nếu không tái lập.
5. **§2.8.1 + §2.3 + §3.1.1:** WebSockets→SSE; Modbus→HTTP relay/LCUS-2; camera 3K; 1 S130L; 1 LCUS-2; tần số/công suất; toolchain versions; bỏ “milisecond clock/drift” nếu không có code.
6. **§2.9.2 + §3.3 + Bảng 3.4 + §2.10:** cập nhật baseline 668/5.247/148/150; sửa 204; bổ sung 24 file Flutter; ghi chú test flaky/đã sửa; nêu rõ thời điểm + lệnh.
7. **§3.3.3 + Bảng 3.5 + Hình 3.5:** chốt lại dữ liệu demo còn hay không; nếu không, chuyển thành kịch bản mô phỏng; sửa thiết bị/APK; bỏ nút Demo Admin/public lookup nếu không còn.
8. **§3.4 + Phụ lục C + Kết luận:** thống nhất 2 phase (bỏ/đổi ngày); nêu rõ P3 target-only và phase 1 “1 cặp làn Cổng 1” nếu theo quyết định 19/12; bỏ “chỉ cần thêm bản ghi”; thêm NO-GO/an toàn; bỏ “sẵn sàng vận hành”.
9. **Phụ lục A + RBAC:** tạo lại route list; 4 role + persona Merchant; bỏ endpoint/Public không còn.
10. **Đồng bộ bản local 19/12:** sửa nốt 360/77/77, “7 bảng”, “29 endpoint”, mục 3.4 cũ; sau đó mới dùng làm nguồn để cập nhật Google Doc.
11. **Trước khi nộp:** commit toàn bộ thay đổi hoặc ghi rõ working tree dirty; chạy lại `scripts/harness_check.ps1`, `generate_report.ps1 -RunTests`; chốt bảng “Claim → Evidence → Timestamp”.

## 6. ĐIỂM CHƯA THỂ XÁC MINH / CẦN CHỦ DỰ ÁN CHỐT

- **Trạng thái lắp đặt thực tế cuối cùng:** tài liệu 19/12 nói chưa lắp đặt thực địa, nhưng có video camera thực địa và dòng “đang lắp đặt” trong bản local — cần câu chữ chính xác đến đâu (đã có camera vật lý? đã đấu RTSP? đã nghiệm thu?); không nên tự suy đoán.
- **Mốc lộ trình có hiệu lực:** 12/2026–01/2027 + 02/2027 hay 10–12/2026 + Q1/2027; phase 1 còn là xe máy hay chuyển sang 1 cặp làn Cổng 1 theo P3.
- **Cấu hình PC/Edge tại bốt:** i7-12700H/RTX 3050 trong báo cáo chưa được xác nhận; số đo hiện có là Ryzen/DirectML. Cần đối chiếu máy thật nếu in Bảng 3.1.
- **Số liệu đo gốc tháng 11:** 21,5/4,8/41,9ms, bảng epoch 1–20, 98,5%, 100%, 16 test cũ: không có git/log trước 09/12 để chứng minh; nên ghi “lỗi thời so với hiện tại” thay vì khẳng định bịa.
- **3NF của 44 bảng:** chưa audit đầy đủ khóa/phụ thuộc hàm; chỉ xác nhận số bảng/index. Nếu báo cáo vẫn nói “3NF”, nên kèm phạm vi hoặc bỏ nhận định tuyệt đối.
- **APK 1.1.0 hiện hành:** không có file trong repo để đo dung lượng; chỉ có bản 1.0.0 cũ ở `C:\benxehue_app`. Cần build/đính kèm hoặc sửa câu “51,9MB hiện hành”.
- **FCM thực địa, Nghị định 13/DPIA:** mới có code/test ẩn SĐT; chưa có tài liệu đánh giá tác động pháp lý hay kiểm chứng push thực tế. Nên nói “đã hiện thực biện pháp che dữ liệu”, không nói “tuân thủ đầy đủ Nghị định 13”.
- **Các hình vẽ:** bản text không chứa hình; cần soát riêng Hình 2.7, 2.9, 3.1, 3.2, 3.4, 3.5 xem có vẽ theo kiến trúc cũ (PaddleOCR/7 bảng/2K/Modbus/16 test) không — rất có thể cần vẽ lại.

## 7. LỆNH/NGUỒN ĐỐI CHIẾU CHÍNH

- `docs/reports/PROJECT_FACTS.md` (mốc 13:19:50) — số liệu máy sinh gần nhất trước khi code đổi; dùng làm mốc lịch sử, không phải số hiện hành.
- `docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md` (19/12) — bản cập nhật một phần; vẫn cần sửa các mục 360/77/77, 7 bảng, 29 endpoint.
- `docs/AI_SERVICE_EVAL.md`; `ai_service/weights/training_metrics.json`; `hue_gate_training_metrics.json`; `ai_service/ocr_engine.py`; `ai_service/plate_parser.py`.
- `kiosk_rental/app/Services/ParkingFeeCalculator.php`; `ServiceFeeCalculator.php`; `Admin/GateMonitorController.php`; `Services/RfidEventProcessor.php`; `routes/api.php`; `config/gate.php`.
- `docs/ADR/ADR-2026-12-19-multisite-safety.md`; `docs/architecture/p3-hardcoded-single-site-inventory.md`; `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`.
- Lệnh đã chạy: `php artisan test` (kiosk_rental, 23:04), `flutter test` (mobile_app, 23:05 và 23:10), `python -m unittest test_alpr` (ai_service, 23:05 và 23:08), `php artisan route:list --json`, `php artisan db:show --json`, query `users.role` + `service_fee_rates`/`vehicles` bằng tinker; đối chiếu 29 endpoint Phụ lục A với `route:list`.
