# BÁO CÁO ĐỐI CHIẾU LẠI — 2026-12-21 00:45

## 0. Phạm vi và mốc kiểm chứng

- **Google Doc:** `1zFlWF2ES-TgYbcH2M4KrPLu_ugz-eSoLt8Jvg4fhT5g` — xuất lại lúc 00:34, 00:41; SHA-256 `2FCAEEF2E6225813…` **trùng hoàn toàn** bản xuất 20/12 23:00. Nội dung Google Doc **chưa được cập nhật**.
- **Bản local mới:** `docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md` — cập nhật lúc **00:25 ngày 21/12**, 1.748 dòng / 255.007 bytes (bản trước 191.775 bytes). Đây là bản đã sửa rất nhiều so với Google Doc.
- **Máy sinh mới:** `docs/reports/PROJECT_FACTS.md` — **00:10:55 ngày 21/12**, HEAD `5d5fda9`, working tree dirty: 119.692 LOC; 668 Backend / 5.239 assertions; 148 Mobile; 150 AI; 69 Edge; 97 migrations; 91 test file backend; 38 Models; 34 Services.
- **Tôi chạy lại độc lập:** Backend **668 passed / 5.241 assertions** (79,97s; 00:38:13–00:39:38); Flutter **148/148 passed** (00:39:44–00:40:20); `dart analyze` → **No issues found**. DB: **44 bảng** nếu tính bảng `migrations` (43 bảng nếu không tính), 97 migrations; **235 route**, **64 route `/api/v1`**, **71 route `auth:sanctum`**.
- **Lưu ý nhỏ về assertions:** cùng code, ba lần chạy ghi 5.239 (facts 00:10), 5.241 (tôi 00:38), 5.247 (tôi 23:04). Số test 668 ổn định; riêng số assertion dao động — nên chốt theo `PROJECT_FACTS` và ghi rõ thời điểm, không coi là hằng số tuyệt đối.

## 1. Kết luận

1. **Nếu “báo cáo” là Google Doc:** nó vẫn là bản tháng 11/2026. Toàn bộ các nhóm lỗi Critical đã nêu chiều 20/12 **vẫn còn nguyên** (xem mục 2 và file `docs/BAO_CAO_DOI_CHIEU_GOOGLE_DOC_2026-12-20.md`). Không nên nộp bản Google Doc hiện tại.
2. **Nếu “báo cáo” là bản local 00:25 ngày 21/12:** đã sửa gần hết các lỗi Critical. Bản mới phản ánh đúng: FastPlateOCR/LPRNet, 358/103/53, holdout đêm 93,50%, 15 nhóm phí gồm VAT, RBAC 4 vai trò, 235 route/Phụ lục A thật, SSE, HTTP relay LCUS-2, camera 3K, 20 dBm, P1/P2/P3, Phương án A, 1.035 test. Còn lại **1 nhóm cần xử lý ngay (bằng chứng Merchant test-drive) và 7–8 điểm Important + một số Minor** dưới đây.
3. **Ưu tiên:** sửa các điểm mục 4 trên bản local; sau đó mới đồng bộ lên Google Doc. Không chép bản local 19/12 cũ hay bản Google Doc 20/12 vào nhau.

## 2. Google Doc vẫn là bản cũ — tóm tắt các lỗi Critical còn nguyên

| Nhóm | Google Doc đang ghi | Hiện trạng 21/12 |
| :--- | :--- | :--- |
| Test/evidence | 248 test / 1.224 assertions; 16 Flutter; 11 AI; 100% pass; §2.10 ghi 204 ca | **668 / 5.239 (facts 00:10); 148 Flutter; 150 AI; 69 Edge; 1.035/1.035** |
| AI/OCR | PaddleOCR DBNet+CRNN; mAP@0.5 99,4%; “98,5% đo thực địa”; “100% tráo thẻ”; split 360/77/77 | **FastPlateOCR CCT-S v2 + LPRNet fallback**; production `best_hue_gate.onnx` holdout **93,50% mAP / 93,62% R** (47 ảnh/17 xe); **358/103/53**; 99,4% chỉ là val mô hình nền; 98,5%/100% không có log |
| CSDL/API/RBAC | “7 bảng”; `gate_passages`; `idx_plate_search`; “29 endpoint”; role `merchant` | **44 bảng** (43 không kể `migrations`); 97 migrations; **235 route**, 64 `/api/v1`; Phụ lục A chỉ 4/29 khớp path+method cũ; RBAC `admin/staff/customer/fleet` |
| Giá | Miễn phí 15 phút; block giờ; qua 24:00 mới overnight; ví dụ 70.000đ; `TariffBillingService` | `ServiceFeeCalculator`: **15 nhóm/lượt, đã gồm VAT**, bật mặc định; không có grace 15 phút; legacy `ParkingFeeCalculator` không grace, overnight **>720 phút** |
| Kiến trúc/hardware | Modbus/TCP; WebSockets; camera 2K; 2 đầu đọc UHF 4-port; 2 USB relay; 920–925 MHz/30 dBm | HTTP relay `:8787` → **USB CH340 LCUS-2 (COM13)**; **SSE** + fallback polling; 2× Imou **3K 2880×1620@20fps**; **1 Hopeland S130L** 1 cổng; 1 LCUS-2; 918,4–923 MHz/**20 dBm** |
| Triển khai/lộ trình | “đang lắp đặt camera”; “chuyển phase 2 chỉ cần thêm bản ghi”; 2 bộ ngày mâu thuẫn | Nguyên mẫu nghiên cứu; **chưa lắp đặt cố định 24/7, chưa nghiệm thu**; P3 **TARGET ONLY / NO-GO**; `site_id` chưa có, `vehicle_type` không có `motorbike`; Phương án A 1 cặp làn Cổng 1 |
| Mobile/demo | 26 kiosk, MB-0017, FNB-0019, VETC_FUTA_01 50 triệu, 4 nút demo, lookup không mật khẩu, Note 12 Snapdragon 685, APK 51,9MB | DB: 164 kiosks; các mã trên = 0; 2 ví, credit_limit 0; không nút Demo Admin; lookup cần đăng nhập; ADB = **Redmi Note 12 Pro 5G**; APK 51,9MB là bản 1.0.0 cũ |

Chi tiết + đường dẫn file:line của các lỗi Google Doc: `docs/BAO_CAO_DOI_CHIEU_GOOGLE_DOC_2026-12-20.md` (báo cáo 20/12).

## 3. Bản local 21/12 — những điểm đã sửa đúng (đã xác minh lại)

- OCR: FastPlateOCR `cct-s-v2-global-model` + LPRNet fallback; PaddleOCR chỉ còn 1 đoạn so sánh lý thuyết; dataset **358/103/53**; mAP 99,4% được ghi rõ là val mô hình nền; production 93,50% trên holdout đêm; bỏ 98,5%/100%/≤200ms.
- Bảng 2.6/2.7/Phụ lục B đã sửa theo `plate_parser.py`: bỏ Otsu/40-60, regex thật, 2 vòng ROI, tracker 15 phiếu, `UNVERIFIED` 6 hit, dedup 20s.
- Giá: `ServiceFeeCalculator` 15 nhóm đã gồm VAT; `service_fee_mode=contract` fail-closed; P2 4 bảng; bỏ grace 15 phút; ghi chú legacy `ParkingFeeCalculator` đúng.
- RBAC 4 vai trò; 235 route; Phụ lục A 44 dòng; 71/71 route Sanctum có `check.status` + `check.password`; 8 NSSM services; 16 CHECK; 3K/20 dBm/SSE/HTTP relay/LCUS-2; Phương án A; P3 TARGET ONLY.
- 1.035/1.035 test PASS = 668 + 148 + 150 + 69; `dart analyze` 0 issue. Các tuyên bố về 4 role/tab, AES-256-GCM, TLS pinning, FCM, `TOPUP_<ULID>`, offline whitelist 24h/dead-letter 300s đều có code.

## 4. Còn lại trên bản local 21/12 — cần sửa trước khi chốt

| # | Mức | Vấn đề | Bằng chứng / cách sửa |
| :--- | :--- | :--- | :--- |
| R1 | **Critical/Important** | **Luồng 4 — Merchant test-drive không tái hiện được.** Bảng 3.10 nói `merchant01@local.com` xem hợp đồng Kiosk, hóa đơn VAT PDF và giải trình vi phạm (dòng 1456). | DB 00:46: `merchant01@local.com` = user 16 → `Customer` id 3 “Nguyễn Văn An”, nhưng **0 hợp đồng, 0 utility_bills, 0 kiosk_violations**; `kiosks` = 164. Đăng nhập sẽ thấy empty state. Cần seed lại dữ liệu gắn đúng tài khoản (hợp đồng, ít nhất 1 hóa đơn, 1 vi phạm) rồi test-drive; hoặc hạ luồng 4 xuống “kịch bản kiểm thử trên UI mô phỏng”. |
| R2 | **Important** | **Số F2 mất provenance.** Dòng 1371–1388, 1398, 1582, 1596 dùng 392–635ms, 25/26, 9,85/9,40/4,80 FPS; dòng 1381 ghi “Đã tắt mặc định EasyOCR fallback để triệt lỗi treo F2-BUG-01”. | Các số đo **11/12** (`benchmark_*_20261211_0904…/091647/092735.summary.json`), trên **mô hình v2 và khi EasyOCR vẫn lazy-load**, trước production **v3 13/12**. `docs/BENCHMARK_F2_REPORT.md:10,16-19,67-69,86` vẫn ghi F2-BUG-01 **OPEN** và các ca sót `51H15268` do EasyOCR. Phải ghi rõ “đo trên bản v2/trước khi tắt EasyOCR; chưa đo lại v3” hoặc chạy lại F2 với code hiện tại. Không ghép 25/26 ngay cạnh kết quả v3 mà không nói khác thời điểm. |
| R3 | **Important** | **Sai số liệu `PlateParser`:** “65 mã tỉnh”, “21 chữ cái hợp lệ”, “cấm 5 chữ I,O,Q,J,W” (dòng 1106–1107, 1249, 1596, 1730–1731). | Code `ai_service/plate_parser.py:22-34`: **78 mã tỉnh**; `VALID_SERIES_LETTERS = set("ABCDEFGHKLMNPSTUVXYZ")` = **20 chữ** (thiếu I,J,O,Q,R,W; R chỉ xuất hiện trong cặp đặc biệt `RM`). Sửa 65→78, 21→20, “5 chữ cấm”→“6 chữ không có trong bộ đơn”, ghi rõ 12 cặp đặc biệt. |
| R4 | **Important** | **Nói quá phạm vi webhook** (dòng 725, lặp ý 833): “lưu bản tin vào `bank_ipn_events` trước khi cộng tiền/gạch nợ; **mọi ca** chuyển thừa/thu trùng ghi vào `gate_payment_exceptions`”. | `BankIpnEvent` chỉ tạo trong nhánh **nạp ví VETC** (`WalletTopupService.php:167-190`), không phải trong `PaymentWebhookController`. `gate_payment_exceptions` chỉ dùng cho **lượt xe ra cổng** (`PaymentWebhookController.php:877-983,1007-1093`); merchant overpayment chỉ ghi `AuditLog` (`webhook_overpayment_alert`) và chống trùng `[TXN:id]` trong notes. Sửa thành “đối với luồng lượt xe ra cổng” / “luồng nạp ví ghi `bank_ipn_events`”. |
| R5 | **Important** | **“zero-leakage” tuyệt đối** (dòng 1298, 1356). | `docs/AI_SERVICE_EVAL.md:100-104`: chỉ **5/17 nhóm** có biển đọc được mới đối chiếu được trùng biển; 12 nhóm còn lại chỉ loại trừ theo khoảng frame/thời gian. Sửa: “đã tách theo xe; kiểm tra trùng biển xác nhận được trên 5/17 nhóm; 12 nhóm còn lại loại trừ bằng thời gian”; giữ nguyên 0 FP nhưng nêu n nhỏ. |
| R6 | **Important** | **“~2,0–2,5 s toàn trình tới lúc barie mở xong”** (dòng 1387, 1398) không có nguồn. | F2 chỉ đo `process_frame()` 392–635ms (chưa gồm capture/HTTP/API/relay/barrier); không có log `total_ms`/end-to-end trong repo. Ghi “ước tính (chưa đo)” hoặc bỏ; không đặt cạnh số đo như kết quả. |
| R7 | **Important** | **“Hiển thị thẻ VETC 3D, che mờ SĐT đại diện”** sau khi fleet đăng nhập (dòng 1453; ý tương tự 731). | `FleetMobileController.php:43,80,121` gọi `formatWalletSummary($wallet, viewer: $user)` **không truyền `maskContact`** nên `contact_phone` trả đầy đủ; mobile không render `contactPhone`; banner “đã ẩn SĐT” chỉ ở nhánh chưa đăng nhập (`vetc_card_screen.dart:314`); chỉ `/public/vetc/lookup` mới mask. Sửa thành “không hiển thị SĐT” hoặc bỏ chi tiết “che mờ”. |
| R8 | **Important** | **Bảng 3.9 chia nhóm test sai:** “Core & điều hướng 4 vai trò” 37, “Hardening P0/P1/P2” 111 (dòng 1435–1436). | Đếm lại từ 24 file: nhóm 1 = **33** (hoặc 32 nếu không gồm `staff_kiosk_directory_screen_test`); nhóm 2 = **115** (hoặc 116) — tổng 148. File `staff_kiosk_directory_screen_test` đang bị liệt kê ở cả `staff_ops*` nhóm 1 và nhóm 2; test 2 bước barie nằm ở `p1_contract_and_ux_test`, không phải `staff_ops_test`. Sửa số + chú thích nhóm. |
| R9 | **Important** | **Thiết bị ghi “Xiaomi Redmi Note 12 / Note 12 Pro 5G”** ở nhiều nơi (dòng 163, 182, 1278, 1446–1460). | ADB lúc 00:45 chỉ có **Redmi Note 12 Pro 5G** (`model 22101316G`, Dimensity 1080, Android 14, HyperOS). Không có log máy Note 12 Snapdragon 685. Chỉ ghi **Redmi Note 12 Pro 5G** hoặc bổ sung log riêng cho máy thứ hai. |
| R10 | **Minor** | **43 bảng vs 44 bảng.** Bản local lặp “43 bảng chuẩn hóa 3NF” 13 lần. | `SHOW TABLES` = **44** gồm `migrations`; 44 = 37 bảng nghiệp vụ + 7 bảng hạ tầng Laravel (`migrations, jobs, failed_jobs, sessions, notifications, password_reset_tokens, personal_access_tokens`). Ghi rõ “43 bảng (không kể migrations)” hoặc “44 bảng gồm 37 nghiệp vụ + 7 hạ tầng”; không nên gọi toàn bộ 43 là “chuẩn hóa 3NF”. |
| R11 | **Minor** | Một số chi tiết lạc hậu nhỏ. | `idx_vehicles_plate_normalized` đã bị xoá 20/12 (`2026_12_20_000005_drop_redundant_indexes.php:19`), chỉ còn `vehicles_plate_normalized_unique`; `service_fee_rate_id` là cột nhưng **không phải FK**; dòng 962 còn “khung hình 2K” (phải 3K); tên `VehicleController`, `RfidTagController`, `FleetWalletController` (839–842) không tồn tại — dùng mô tả chức năng/tên controller thật; câu “đã hoàn thiện cầu nối … đấu vào remote” (1471) dễ hiểu là đã đấu dây, dưới lại ghi “còn chờ hàn/đấu cố định” (1474) — thêm chữ “phần mềm”; “Redis 7 / Cache” (951,1277) chỉ có trong Docker path, `.env` local dùng `CACHE_STORE=file`; “15 khung hình” nên ghi “tối đa 15 phiếu”. |
| R12 | **Lưu ý QA** | **100% PASS dễ vỡ nếu chạy song song.** | `p0_auth_hardening_test.dart:666-669` vẫn chờ cố định `Future.delayed(20ms)` sau `handleUnauthorized()`; lần chạy 23:05 (song song AI test) báo 147/148, chạy riêng 20/20 và các lần sau 148/148 pass. Nên thay bằng poll/`pumpUntil`; nếu giữ câu “100%” thì thêm ghi chú test này từng flaky dưới tải. |

## 5. Những chỗ cần chủ dự án chốt (chưa thể xác minh bằng repo)

- **Thiết bị test-drive:** có thật sự dùng thêm máy Redmi Note 12 thường không? Hiện ADB chỉ chứng minh Pro 5G.
- **Merchant test-drive:** cần quyết định seed lại dữ liệu cho `merchant01@local.com` hay hạ cấp thành kịch bản UI; đây là điểm dễ bị hỏi nhất vì tài khoản đang trống dữ liệu.
- **F2 sau khi sửa EasyOCR:** có chạy lại benchmark với production v3 không? Nếu không, ghi rõ số là “mốc 11/12, v2, trước khi tắt EasyOCR”.
- **Toàn trình 2,0–2,5s:** nếu có log riêng ngoài repo, đính kèm; nếu không, ghi ước tính.
- **Các hình vẽ mới:** `fig_3_6_deployment_roadmap.png`, `fig_2_7_database_erd.png`… chưa xem nội dung ảnh trong lần audit này; cần kiểm tra nhãn/hình có khớp số mới (3K, 20 dBm, 44 bảng, Phương án A).
- **43 bảng / 3NF:** chưa audit phụ thuộc hàm toàn bộ; nên tránh khẳng định “43 bảng chuẩn hóa 3NF” nếu chưa có phân tích chuẩn hóa.

## 6. Hành động đề xuất (theo thứ tự)

1. **Sửa R1 (Merchant) trước** — seed hợp đồng/hóa đơn/vi phạm cho `merchant01@local.com` hoặc sửa lời kể test-drive; chụp lại màn hình/log sau khi sửa.
2. **Sửa R2–R9** trong bản local: provenance F2, số `PlateParser`, phạm vi webhook, zero-leakage, latency toàn trình, SĐT, số test nhóm, tên thiết bị.
3. **Sửa R10–R12** (chú thích bảng, index/2K/tên controller, ghi chú flaky) — rẻ nhưng tránh bị bắt lỗi vặt.
4. **Đồng bộ bản local 21/12 lên Google Doc** sau khi sửa; xoá/ bỏ bản cũ trong Google Doc (hiện SHA vẫn là bản 20/12).
5. **Chốt baseline lần cuối:** commit hoặc ghi rõ working tree dirty; chạy lại `harness_check.ps1` + `generate_report.ps1 -RunTests`; trích đúng một bộ số.

## 7. Đối chiếu nhanh Google Doc ↔ bản local ↔ repo

| Hạng mục | Google Doc (20/12, không đổi) | Bản local 21/12 00:25 | Repo 21/12 00:40 |
| :--- | :--- | :--- | :--- |
| Backend test | 248 / 1.224 (và 204 ở §2.10) | 668 / 5.239 | 668 / 5.241 (tôi chạy lại) |
| Mobile / AI / Edge | 16 / 11 / không có | 148 / 150 / 69 | 148 pass; dart analyze sạch |
| OCR / model | PaddleOCR, 99,4%, split 360-77-77 | FastPlateOCR + LPRNet, 93,50% holdout, 358/103/53 | đúng code |
| Bảng / route | 7 bảng, 29 endpoint | 43 bảng (không kể migrations) / 44 dòng Phụ lục A | 44 bảng (kể migrations), 235 route (64 `/api/v1`) |
| Phí | 15 phút free, block giờ, 70k | ServiceFeeCalculator 15 nhóm VAT | `service_fee_tariff_enabled=true`, 15 rates |
| Triển khai | “đang lắp đặt”, phase 2 chỉ thêm bản ghi | Nguyên mẫu, Phương án A, P3 TARGET ONLY | đúng tài liệu 19–21/12 |

---

*File này được lập lúc 00:45 ngày 21/12/2026 từ đối chiếu đọc-only; không sửa code/tài liệu hiện hữu. Đã chạy lại backend, Flutter, dart analyze; AI/Edge lấy theo PROJECT_FACTS 00:10:55 (đã có log trong repo).*