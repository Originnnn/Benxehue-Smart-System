# PROJECT STATUS — HIỆN TRẠNG THẬT DỰ ÁN `Kiosk_Rental_System`

> ⚠️ **LƯU TRỮ LỊCH SỬ — SUPERSEDED (2026-12-22).** Đây là ảnh chụp `PROJECT_STATUS.md` trước Phase 1/2/3 (mục số liệu 609/4.581/148 là số cũ, **không dùng làm số hiện hành**). Bản hiện hành: [PROJECT_STATUS.md](../../PROJECT_STATUS.md); số đo máy sinh: [PROJECT_FACTS.md](../reports/PROJECT_FACTS.md).


> **Cập nhật gần nhất: 2026-12-19 — chương trình gia cố P0–P3 (+ remediation independent review).** Baseline máy sinh: `docs/reports/PROJECT_FACTS.md` lúc **2026-12-19 18:03:27**, repo gốc `main` @ `5d5fda9` (working tree còn nhiều thay đổi chưa commit), submodule `kiosk_rental@90fc02e`. Kết quả đo cuối: **Backend 609 passed / 4581 assertions; Mobile 148 tests passed; AI 150 tests OK**; P2 **22 test / 335 assertions**. Unified harness + Archify **PASS** (`logs/final/harness-all-final.log`, `harness-archify-final.log`). **P0** (chốt phí/trạng thái cổng), **P1** (offline whitelist TTL + dead-letter CLI + payment exceptions), **P2** (hợp đồng vận tải định kỳ, API-only) đã triển khai + test; **P3** chỉ là thiết kế (TARGET ONLY – NOT IMPLEMENTED, hiện trạng NO-GO an toàn thực địa). Chi tiết/bằng chứng: [báo cáo hardening](../superpowers/reports/2026-12-19-hardening-delivery.md), [remediation review](../../logs/final/review-remediation.md), [spec P2](../superpowers/specs/2026-12-19-p2-transport-contract-billing-design.md), [ADR P3](../ADR/ADR-2026-12-19-multisite-safety.md). Các mục số liệu 14/12 bên dưới là **ảnh chụp lịch sử**, không dùng làm số hiện hành. **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra); chưa cần hỗ trợ bến khác/đa bến trong đợt này — P3 chỉ là thiết kế tương lai, không sửa code/schema.
>
> **Ảnh chụp lịch sử 2026-12-14:** Repo gốc `main` @ tag `dev-checkpoint-2026-12-14` | Submodule `kiosk_rental/`: `9466965`. Working tree khi đó còn thay đổi UI/views & seeder demo chưa commit. AI Service khi đó 134/134 unittest PASS, weights production **v3_nightboost/seed_42**; số liệu & giới hạn: [docs/AI_SERVICE_EVAL.md](../AI_SERVICE_EVAL.md).
>
> **Cập nhật 2026-12-20 — DB remediation:** đã backup/restore thử, chạy 3 migration Pending và thêm 5 migration hardening (**95 migration / 43 bảng / 16 CHECK**); backfill 29 bút toán thanh toán, 120 giao dịch ví (112 opening balance + adjustment) để cân sổ cái 112 ví; khôi phục 9 slot zombie, 8 duration thiếu, hết hạn 2 topup order. Backend test **654 passed / 5.091 assertions**; SQLite fallback tắt mặc định. Sau đó `CleanDemoSeeder` đã làm sạch seed: giữ 2 hợp đồng demo (dùng khách DEMO riêng) / 2 ví / 2 xe / 1 phiên VETC sạch; reconcile **critical=0, warnings=0**. Đã khôi phục **6 khách thuê thật** và **51 ảnh kiosk thật** (49 kiosk) từ file/backup; seeder không xoá khách thật hay ảnh thật. Test **656 passed / 5.130 assertions**. Chi tiết: [DB_REMEDIATION_2026-12-20.md](../DB_REMEDIATION_2026-12-20.md), [CLEAN_DEMO_DATA_2026-12-20.md](../CLEAN_DEMO_DATA_2026-12-20.md).
>
> **Cập nhật 2026-12-20 — sửa màu sitemap theo bản đồ cũ:** đối chiếu `benxehue.vn/so-do-ben-xe`, áp palette cũ (Kho `#93268F`, Gara `#2D3192`, Bán Vé `#3FA9F5`, Đỗ xe `#F7921E`, Ăn uống `#8DC73F`, Dịch vụ khác `#FF7BAD`), bỏ tô đỏ `available`, nền cam + 41 chấm màu cho 4 nhóm chờ/đứng tài xe, đưa màu loại hình về một nguồn `rental_types.color`. Migration mới sửa 10 kiosk gán sai nhóm; rebuild CSS `app-DNkOyk-A.css`; đã có test sitemap palette. **659 passed / 5.146 assertions** (máy sinh 13:19:50); 96 migrations. Chi tiết: [SITEMAP_COLOR_FIX_2026-12-20.md](../SITEMAP_COLOR_FIX_2026-12-20.md).

## 1. Trọng tâm Hiện tại
Xem mục **2. Trọng tâm hiện tại (do chủ dự án viết)** trong [PROJECT_CHARTER.md](../../PROJECT_CHARTER.md).

### Tín hiệu từ repo (agent suy ra, chỉ để tham khảo)
1. **Chuẩn hóa Smart Gate & Mobile API:** Submodule `kiosk_rental` vừa có chuỗi 12 commit ngày `2026-12-09` (`2fd96fd..65eb62b`) cho Smart Gate IoT, offline sync, parking slot map, mobile APIs và bỏ `.cpanel.yml`.
2. **Lấp khoảng trống thực địa trước hạn 31/12/2026 với Bến xe Huế (`P0`):** Kiểm thử ban đêm/mưa (`P0.1`), đấu nối Relay CH340 + RFID UHF (`P0.3`), và deploy Nginx + PHP-FPM (`P0.4`) *(nguồn: `docs/TODO_...:23-44`; `known-pitfalls.md:30`)*.
3. **Đo kiểm 200 lượt xe & hoàn thiện số đo luận văn VKU:** Bản VKU đã nộp hạn `20/12/2026`, cần đo thực tế để thay các số giữ chỗ trước ngày bảo vệ *(nguồn: `PLAN_TOAN_DIEN:120-136`)*.

## 2. Kết quả Kiểm thử Thật vừa chạy (đo lại `2026-12-14`; dòng cũ giữ nguyên thời điểm gốc)

| Service | Lệnh thực thi | Kết quả thật | Thời điểm |
| :--- | :--- | :--- | :--- |
| **Unified Harness** | `powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1` | **PASS** — 5/5 service `[PASS]` (Backend, `dart analyze`, `flutter test`, AI Service, **Edge RFID**); `-Service Archify` cũng `[PASS]` | 12:41 → 12:46 |
| **Backend Tests** | `php artisan test` (trong `kiosk_rental/`) | **PASS** — `391/391 passed`, `2,042 assertions`, `33.5s`, 0 skipped | 2026-12-14 10:30 |
| **Backend Style** | `./vendor/bin/pint --test` (trong `kiosk_rental/`) | **FAIL** (exit 1) — `249` file PHP có lỗi format style | 12:52 |
| **Mobile Static** | `flutter analyze` / `dart analyze` (trong `mobile_app/`) | `flutter analyze` **CRASH** (exit 255: `LspByteStreamServerChannel` `FormatException` do path có dấu `Máy tính`). `dart analyze` **PASS** (0 lỗi) | 12:41 |
| **Mobile Tests** | `flutter test` (trong `mobile_app/`) | **PASS** — `57/57 passed`, ~12s | 12:41 |
| **AI Service** | `python -m unittest test_alpr` (trong `ai_service/`) | **PASS** — `134/134 OK`, `62.1s` (GPU DirectML; 0 failed/errors) | 2026-12-14 10:29 |
| **Edge RFID & Relay** | `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server` | **PASS** — `47/47 OK` (43 RFID + 4 LCUS-2); nghiệm thu máy thật `192.168.1.116:9090` **6/6 ĐẠT** (`docs/nghiem_thu_rfid/s130l.md`) | 2026-12-14 20:42 |
| **Full chain dev (ALPR → API → DB → Gate Monitor → relay)** | `php artisan serve` :8000 + `RELAY_DRY_RUN=1 http_relay_server.py` :8787 + `stream_server.py` :8554 + pipeline `CAM_IN_01` gửi API (1590 frame) | **PASS** — 4 event POST đều `HTTP 201`; event `75A38201` ghi DB (`vehicle_events` id 808), tạo phiên VÀO id 298; Gate Monitor `plate_status=verified`, `detected_plate=75A38201`, `barrier_ack={driver:http_relay, ack:true}`; relay log `POST /barrier 200` | 2026-12-14 10:33 |

## 3. Bảng Số liệu Nền (Baseline)

| Kịch bản / Tập dữ liệu | Số mẫu / Lượt | Độ chính xác | Độ trễ / FPS | Model / Trọng số | Ngày đo | Nguồn & Kiểm chứng |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Production v3 `best_hue_gate` (seed_42, 2026-12-13)** | 47 ảnh holdout đêm độc lập (17 xe) | `mAP@0.5=0.9350`, `P=1.000`, `R=0.9362` (ONNX) | 22.7 ms/ảnh (DirectML) | `best_hue_gate.onnx` | 2026-12-13 | **Raw JSON:** `runs/eval_multiseed/seed42_onnx_night_holdout.json`; protocol/giới hạn: `docs/AI_SERVICE_EVAL.md` |
| **Val trong train-run v3 seed_42 (tham khảo, không phải generalization)** | 12 epochs, imgsz=416 | `mAP@0.5=0.9920`, `P=0.9703`, `R=0.9773` | 23.7 ms/ảnh (CPU) | `best_hue_gate.onnx` | 2026-12-13 | **Raw JSON:** `ai_service/weights/hue_gate_training_metrics.json` |
| **Train `best_hue_gate` (v2 backup)** | 216 train / 67 val | `mAP@0.5=0.9602`, `P=0.915`, `R=0.9168` | — (`imgsz=416`) | `best_hue_gate_v2_backup.onnx` | 2026-12-08 | **Raw JSON:** `ai_service/weights/backup/hue_gate_training_metrics_v2_backup.json` |
| **Train `yolov8n` (`best_base`)** | 514 ảnh trên đĩa (`358/103/53`) | `mAP@0.5=0.9943`, `P=0.9863`, `R=0.9969` | `56.44 ms` (CPU) | `yolov8n.pt` (`imgsz=640`) | 2026-10-28 | **Raw JSON:** `ai_service/weights/training_metrics.json:2-13`; `datasets/vietnam_plates/images/` |
| **Đêm clip 1 (`night_gate_highlight`)** | 932 frames | 1 emit (`75H06365`, `conf=0.825`) | `18.57 FPS` (50.19s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_report.json:10-28` |
| **Đêm clip 2 (`night_gate_highlight_v2`)** | 391 frames | 1 emit (`75C06747`, `conf=1.0`), 2 Imou FP | `9.15 FPS` (42.71s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_v2_report.json:54-71` |
| **Đêm hậu kiểm (`night_eval_after`)** | 93 frames | 0 emit, 0 Imou FP | `4.23 FPS` (22.0s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_after_report.json:2-10` |
| **Video ngày 1, 2, 3 (Imou 3K)** | Video 3: `82/84` | V1: `96.4%`, V2: `86.0%`, V3: `97.6%` | 20 FPS gốc | `best_hue_gate.onnx` | ~03/12/2026 | ⚠️ CHƯA XÁC MINH (chỉ ghi ở `docs/TODO_...:14`, không có raw log) |
| **`CAM_IN_01` & `CAM_OUT_01` highlight** | IN: 3 xe; OUT: 9 xe | IN: 3/3 (`>=0.965`); OUT: `9/9` (`>=0.972`) | — | `best_hue_gate.onnx` | 05/12/2026 | ⚠️ CHƯA XÁC MINH (chỉ ghi ở `docs/TODO_...:78-79`, không có raw log) |
| **E2E `CAM_IN_01` 98s (đo lại sau fix guard UNVERIFIED)** | 490 frame (stride 4) | 3 biển chốt + 2 UNVERIFIED (đều xe thật; 1 candidate `75C10289`) | `13.13 FPS` | `best_hue_gate.onnx` | 2026-12-14 | **Raw JSON:** `runs/review_check/benchmark_CAM_IN_01_98s_fixed.json`; so sánh HEAD `head_CAM_IN_01_98s.json` |
| **Chạy bền Live 3.5h** | 16:57–20:33 | `is_alive=True, reconnect=0` | — | `stream_server` + `alpr` | 03/12/2026 | ⚠️ CHƯA XÁC MINH (`docs/TODO_...:15`; `logs/services/` & `snapshots/live/` rỗng) |
| **Benchmark Ryzen 5 (`PLAN`)** | — | — | PyTorch `65.6ms` (15.2 FPS), ONNX `110.5ms` (9.0 FPS) | `yolov8n` / `best_base` | — | ⚠️ CHƯA XÁC MINH (`PLAN_TOAN_DIEN:47`, không có log chạy) |

## 4. Vấn đề Đang mở

| ID | Mức độ | Mô tả | Triệu chứng / Số liệu | Đã thử | Giả thuyết | Trạng thái |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **ISS-05** | **CAO** | Sai lệch công thức phí & `reference_code` ở Offline Sync | **Ảnh hưởng tiền thu; cùng một xe có thể bị tính phí khác nhau tùy online/offline.** `OfflineGateSyncService.php:243-259` bỏ qua 4 `block_type` (lấy rate đầu + 10k/h) và dùng `SYNC_OUT_{id}_{rand4}` (`:276`) | Đối chiếu code với `CameraEventProcessor:646-663` | Hàm sync viết đơn giản hóa, dựa vào `event_uuid` dedup | **ĐÃ SỬA** (`2026-12-11`): `OfflineGateSyncService:258-262` delegate sang `ParkingFeeCalculator::calculate()` (đủ 4 `block_type`) |
| **ISS-08** | **CAO** | Thiếu dữ liệu & độ phủ ban đêm (`P0.1`) | Chủ dự án xác nhận **thực nghiệm trời mưa hoạt động ổn** (2026-12-14), nhưng **trời tối còn khó**; `raw_videos/{night,rain}` trong repo vẫn trống (`0` file); `night_eval_v2` còn 2 Imou FP | Đã có `reduce_headlight_glare()` + v3_nightboost | Cháy sáng IR/đèn pha & thiếu clip đêm thật để tinh chỉnh | Mở (Blocker ban đêm) |
| **ISS-03** | **CAO** | Lệch đường dẫn dọn snapshot & thiếu xoay log (P1.2) | `CleanupSnapshotsCommand.php:20-24` quét `public/uploads/snapshots` & `../ai_service/snapshots`, bỏ sót `kiosk_rental/public/snapshots` nơi `alpr_pipeline.py:50-55` lưu ảnh; thiếu xoay `laravel.log` | Kiểm tra code command & `routes/console.php:22` | Command viết trước khi `alpr_pipeline.py` đổi sang `public/snapshots` | **ĐÃ SỬA** (`2026-12-11`): `CleanupSnapshotsCommand:20-25` quét đủ 4 thư mục gồm `public_path('snapshots')` |
| **ISS-04** | **Trung bình** | `plate_crop_path` chưa lên UI (P1.4) | Cột đã lưu DB (`2026_12_07_000001:16`), nhưng `GateMonitorService::getLaneData():271-310` chưa trả ra và `monitor.blade.php` chưa hiển thị | Grep `plate_crop` toàn `views/` (0 kết quả) | Mới xong tầng ingest + DB | **ĐÃ SỬA** (`2026-12-11`): `GateMonitorService:271,294` trả `plate_crop_path`; `monitor.blade.php:213-215,390-392` render kèm `x-on:error` fallback |
| **ISS-06** | **Trung bình** | Cấu hình Reverb thừa xung đột kiến trúc SSE | `docker-compose.yml:44`, `nginx/default.conf:10`, `supervisor:21`, `install_edge_services_nssm.ps1:24` gọi `reverb:start`, nhưng `composer.json` không cài `laravel/reverb` | Kiểm tra `composer.json` & `GateMonitorController.php:58-121` | Chuyển sang SSE nhưng chưa dọn config Reverb | **ĐÃ SỬA** (`2026-12-11`): không còn `reverb` trong `docker-compose.yml`/`nginx`/`supervisor`; `install_edge_services_nssm.ps1:74` chỉ giữ tên legacy để **gỡ** service cũ |
| **ISS-09** | **Trung bình** | Ca biên biển trắng 1 dòng cũ trầy sơn | Xe `75C-102.89` dễ nhầm 1–2 nét (`75C90289`/`25C10289`) *(nguồn: `TODO:80`)* | Ghi nhận trong `TODO_CAI_THIEN_...:80` | Trầy sơn vật lý + thiếu mẫu biển trắng 1 dòng khi train | Mở |
| **ISS-01** | **Thấp** | Style PHP không đạt Pint | `./vendor/bin/pint --test` FAIL trên **249** file (353/353 PHPUnit vẫn PASS) | Chạy Pint `2026-12-09` | Code phát triển nhanh chưa chạy `./vendor/bin/pint` | Mở (chưa xử lý — sửa sẽ tạo diff 249 file, cần commit riêng) |
| **ISS-02** | **Thấp** | `flutter analyze` crash LSP | Thoát code `255` (`FormatException` JSON-RPC) | Đổi sang `dart analyze` → PASS 0 lỗi | Đường dẫn Windows có dấu tiếng Việt (`Máy tính`) | Mở (Workaround) |
| **ISS-07** | **Thấp** | Cảnh báo `sqlite3.Connection` chưa đóng trong AI test | `test_alpr.py` phát 12 `ResourceWarning` (65/65 tests vẫn PASS) | Chạy `unittest -W always::ResourceWarning` `2026-12-11` | Connection SQLite trong offline queue thiếu `.close()` | Mở |
| **ISS-10** | **Thấp** | Role `manager` thừa trên route Web | `routes/web.php:73` khai báo `role:admin,manager,staff` nhưng `users.role` enum không có `manager` (`2026_11_12_000001:16`) | Đối chiếu `web.php` và migration | Tàn dư từ bộ role cũ trong README | Mở — **đã xác minh CSDL thật**: `users.role` = `enum('admin','staff','customer','fleet')`, **không có** `manager` ⇒ 3 route `role:admin,manager,staff` (`web.php:70,116,246`) sẽ chặn nhầm nếu cấp role `manager` |
| **ISS-11** | **Trung bình** | `GET /api/v1/payment/wallet-status` vẫn trả `balance`, `available_balance`, `used_credit` ở chế độ Public | Đã bỏ `LIKE`, ẩn `operator_name`/`credit_limit`/chi tiết giao dịch, siết khớp chính xác & `throttle:40,1` (`11/12/2026`) | Sửa `PublicPaymentLookupController:479-545` & `api.php:88` | **Rủi ro chấp nhận có điều kiện** để giữ polling QR không đăng nhập (`2.5s` Mobile / `3s` Web); **hướng xử lý tiếp:** chỉ trả trạng thái đủ/không đủ hoặc delta biến động | Chấp nhận có điều kiện |
| **ISS-12** | **Cao** | Gate Monitor phân loại sai `plate_status`: event không có `raw_payload['detected_plate']` (RFID, event tạo trực tiếp, dữ liệu cũ) bị xếp `unverified` dù cột `detected_plate` có biển hợp lệ → hiển thị "BIỂN MỜ / CHƯA ĐỌC", ẩn `plate_crop_path`, mất payload VietQR | `php artisan test` 384 pass / **2 fail** (`GateMonitorPlateCropTest`, `VietQrPaymentTest`) | Đọc code `GateMonitorService::getLaneData():211-214` | Chỉ đọc `raw_payload`, không fallback cột; `?? ''` không xử lý key rỗng | **ĐÃ SỬA (2026-12-14)**: fallback `(($rawPayload['detected_plate'] ?? null) ?: ($plate ?? ''))` + `display_plate` fallback; thêm `GateMonitorPlateStatusTest` (3 ca). Backend **391/391 PASS** |
| **ISS-13** | **Cao** | Guard chặn `UNVERIFIED` từ tàn dư xe thoát mép chặn oan xe thật khác class → mất 1 sự kiện trên `CAM_IN_01` 98s (5 → 4 event) | `dev_track_debug.py` + so sánh HEAD: track 6 (xe tải/bus, mép phải) bị `_is_departing_exit_remnant` trả `True` chỉ vì trong 8s sau khi `75A38201` chốt biển | Đo HEAD=5 event, working tree=4; xem `runs/review_check/track6_debug.log` | Guard chỉ dựa thời gian + chạm mép, không kiểm tra class/chồng lấn | **ĐÃ SỬA (2026-12-14)**: yêu cầu cùng `class_name` với lần chốt biển gần nhất; 5 event trở lại, 13.13 FPS. Đồng thời log `WARNING` "Xe đứng chờ barie" chỉ ghi 1 lần/sự kiện (trước: mỗi frame) |

## 5. Blocker Bên ngoài
* **Đấu nối phần cứng tại cổng thật & ban đêm:** Đầu đọc RFID làn VÀO (`192.168.1.116:9090`) đã nghiệm thu **6/6 ĐẠT** trên bàn, mạch barie chốt là **LCUS-2 (2 relay 5V USB Type-C)** đấu vào remote không dây 2 cổng (chờ hàn & lắp lên trụ). Chủ dự án xác nhận **thực nghiệm trời mưa hoạt động ổn**, còn **trời tối hơi khó** (`raw_videos/{night,rain}` trong repo hiện chưa chép file). `https://benxehue.cloud` / Cloudflare Tunnel / Nginx+PHP-FPM hiện chỉ mới chạy trên local với CSDL **MySQL `kiosk_rental_system`**.

## 6. Tiến độ Thật của từng Mục P0 / P1 / P2

| Mục | `TODO` cũ | Hiện trạng thật trong Repo | Bằng chứng (File / Commit) |
| :--- | :---: | :--- | :--- |
| **P0.1** (Đêm, lóa đèn, mưa) | `[ ]` | **Đang làm:** Có `reduce_headlight_glare()` + 2 clip đêm, nhưng `raw_videos/{night,rain}` rỗng | `ocr_engine.py:209`; `datasets/hue_gate_night_eval/` |
| **P0.2** (Polygon ROI & Padding) | `[x]` | **Xong:** `roi_config.json`, `roi_zone.py`, `padded_crop +6%` | `ai_service/roi_config.json`; `detector.py:521-531` |
| **P0.3** (Relay + RFID thật) | `[ ]` | **Đã nghiệm thu RFID thật 6/6 ĐẠT (`192.168.1.116:9090`) & nâng cấp LCUS-2 — chờ lắp thực địa:** Hopeland S130L đã đối chiếu chính thức từ SDK `RFIDReaderAPI.dll` v4.50, khoá tần số hợp quy VN (`region=3`, kênh `36 = 920.75 MHz`, `20 dBm`, `ACTIVE_MODE=0`), đọc thẻ thật `E2801190A50300630EE489E7` (`75A-197.90`) chạy thông E2E + heartbeat 30s (`POST /api/v1/rfid/heartbeat`). Mạch barie đã chốt là **LCUS-2 (2 relay 5V USB Type-C)** đấu vào **remote không dây của bến xe** (chung 1 cổng COM: `CH1 = Mở làn VÀO`, `CH2 = Mở làn RA`) | `http_relay_server.py`, `test_http_relay_server.py`, `rfid_hardware_bridge.py`, `docs/nghiem_thu_rfid/s130l.md`, `RfidGateController.php` |
| **P0.4** (Nginx + Auth API) | `[ ]` | **Xong code & config — chờ deploy:** Có `VerifyGateDevice` HMAC, `Dockerfile`, `nginx` | `VerifyGateDevice.php`, `kiosk_rental@6faacc0`, `aeb4932` |
| **P1.1** (Watchdog / NSSM) | `[ ]` | **Xong script — chờ cài máy cổng:** Script cài 9 NSSM services tự restart 5s | `scripts/install_edge_services_nssm.ps1:21-66` |
| **P1.2** (Dọn snapshot & log) | `[ ]` | **Xong code:** `kiosk:cleanup-snapshots` quét đủ 4 thư mục (gồm `public/snapshots`), có `--dry-run` & chống symlink | `CleanupSnapshotsCommand.php:20-46`, `console.php:22` |
| **P1.3** (Skip OCR & SQLite) | `[ ]` phần | **Xong code — chờ test thực địa:** Skip OCR sau `emitted_plate` + SQLite `edge_offline_alpr_*.db` | `alpr_pipeline.py:133,512-520,968-1022` |
| **P1.4** (`plate_crop` & trực ban) | `[ ]` | **Xong code:** `plate_crop_path` đã lưu DB, trả qua `GateMonitorService` và render ở `monitor.blade.php` (kèm fallback `x-on:error`) | `2026_12_07_000001:16`; `GateMonitorService.php:271,294`; `monitor.blade.php:213-215,390-392` |
| **P2.1** (`CAM_IN_01`/`CAM_OUT_01`) | `[x]` | **Xong cấu hình ROI/tracker:** Đã cấu hình 2 đa giác 7 đỉnh riêng cho 2 camera | `ai_service/roi_config.json:2-57` |

## 7. Mâu thuẫn Kỹ thuật giữa Tài liệu và Thực tế

| Chủ đề | Tài liệu ghi | Thực tế Code / Config | Nguồn |
| :--- | :--- | :--- | :--- |
| **Auth API** | PRD/Arch ghi `JWT access + refresh token` | Dùng `Laravel Sanctum` Bearer token | `01_PRD:40`, `PRD:60` vs `composer.json:13`, `api.php:39` |
| **Roles hệ thống** | PRD có `Lãnh đạo`; README có `Manager` | Code chỉ có 4 role: `admin, staff, customer, fleet` | `PRD:36-39`, `README:43` vs `2026_11_12_000001:16` |
| **Laravel version** | `02_Architecture`, `06_Conventions`, `harness_check.ps1` ghi Laravel 11 | Đang chạy **Laravel 13.20.0** (`^13.8`) | `harness_check.ps1:39` vs `composer.json:12` |
| **Reverb vs SSE** | `docker-compose`, `nginx`, `supervisor`, `NSSM`, `PLAN` ghi `Reverb :8080` | `composer.json` không có `reverb`; Gate Monitor dùng **SSE** | `docker-compose.yml:44` vs `GateMonitorController.php:58` |
| **Glare & `best_hue_gate v1`** | `PLAN_TOAN_DIEN:55` ghi `γ=0.45`; `TODO:12` ghi `best_hue_gate mAP=0.9301` | Code dùng `gamma=1.4/1.8` (`inv_gamma=0.71/0.56`); JSON v2 là `mAP50=0.9602` | `PLAN_TOAN_DIEN:55`, `TODO:12` vs `ocr_engine.py:215`, `hue_gate_training_metrics.json:11` |
| **Mobile Phase 6** | `PLAN_MOBILE_APP_PHASE_6_EDGE_AI_OCR.md:2,12` ghi `TẠM HOÃN [ ]` | `PLAN_TOAN_DIEN:90-108` & `PLAN_MOBILE_APP_MASTER_PLAN:31-33` đánh dấu xong | Hai file PLAN mâu thuẫn nhau |
| **TODO cũ vs Code mới** | `TODO` để `[ ]` cho `P0.3, P0.4, P1.1, P1.3` | Phần code/script đã implement xong, chỉ thiếu lắp đặt thực địa | `TODO:35-61` vs `scripts/`, `alpr_pipeline.py`, `VerifyGateDevice.php` |

## 8. Số liệu Giữ chỗ trong Luận văn — Cần Thay bằng Số đo Thật
> **Phân biệt số thật đã có trong luận văn (KHÔNG phải giữ chỗ):** `yolov8n` (`best_base`) đạt `mAP@0.5=99.43%`, `Recall=99.69%`, `Precision=98.61%` (JSON `98.63%`, `mAP50-95=65.43%`, `56.44ms`) khớp `ai_service/weights/training_metrics.json:8-12`; tổng `514 ảnh` dataset khớp `datasets/vietnam_plates/images/`.

| Nội dung giữ chỗ trong luận văn | Số thật hiện tại trong repo | Nguồn |
| :--- | :--- | :--- |
| **OCR Engine:** PaddleOCR | `FastPlateOCR` (`cct-s-v2-global-model`) | `LUAN_VAN_CHUONG_1:202, CH3:119` vs `ocr_engine.py:41,66` |
| **Test YOLO:** `P=100%, R=98.2%, mAP@0.5=98.5%` | Không có raw log; model cổng thật `best_hue_gate.onnx` v2: `mAP@0.5=0.9602, P=0.915, R=0.9168` | `KE_HOACH_...BEN_XE_HUE:48-50` vs `hue_gate_training_metrics.json:9-11` |
| **Chia dataset 514 ảnh:** `360 / 77 / 77` | Đĩa thật: `358 train / 103 val / 53 test` | `LUAN_VAN_CHUONG_3:35-38` vs `datasets/vietnam_plates/images/` |
| **Camera & PC Bảng 3.1:** F22FP 2MP / IPC-F42FP 4MP; i7-12700H / 16GB / RTX 3050 | Video cổng thật: 2× Imou 3K (`2880×1620`, 20 FPS); máy dev Ryzen 5 + DirectML (PC cổng ⚠️ CHƯA XÁC MINH) | `LUAN_VAN_CHUONG_3:18,21`, `DE_XUAT_RFID_31_12:369` vs `TODO:14,71` |
| **Số lượng Test:** `207/226/287/341` BE; `16/54` Mobile; `17/58` AI | Chạy thật `2026-12-09`: `353` BE, `57` Mobile, `64` AI | `LUAN_VAN_CHUONG_3:168,186` vs Mục 2 |
| **Độ trễ / FPS:** `~70ms` (14–15 FPS) hoặc `120.4ms` CPU / `<65ms` RTX 3050 | Raw JSON: `56.44ms` CPU (`yolov8n.pt`); clip đêm `9.15–18.57 FPS` | `LUAN_VAN_CHUONG_3:140,143` vs `training_metrics.json:12`, `night_eval*.json` |

## 9. Việc Tiếp theo Đề xuất
> *Thứ tự do agent đề xuất, chủ dự án quyết định thứ tự thật trong `PROJECT_CHARTER.md`.*
1. **Vá 3 lỗi code ảnh hưởng vận hành/tiền thu:** Đồng bộ công thức phí `OfflineGateSyncService` theo `block_type` như `CameraEventProcessor` (`ISS-05`), sửa `CleanupSnapshotsCommand` quét thêm `kiosk_rental/public/snapshots` (`ISS-03`), trả `plate_crop_path` lên UI Gate Monitor (`ISS-04`).
2. **Đo lại benchmark có lưu raw log & thu video đêm/mưa (`P0.1`):** Chạy benchmark 3 video ngày + highlight `CAM_IN_01`/`CAM_OUT_01` xuất JSON vào `runs/` hoặc `logs/`; thu video `18h–22h` và trời mưa vào `raw_videos/{night,rain}/`.
3. **Dọn cấu hình Reverb thừa & chuẩn hóa Pint:** Xóa/tắt `reverb` khỏi `docker-compose.yml`, `nginx`, `supervisor`, `install_edge_services_nssm.ps1`, và chạy `./vendor/bin/pint` nếu bật CI style.
4. **Đấu nối phần cứng & đo kiểm 200 lượt xe (`P0.3` + P0.4 + P1.1):** Lắp đầu đọc `S130L` + Relay `COM13`/`COM14` tại Cổng 1, cài NSSM, deploy Nginx/PHP-FPM, đo 200 lượt xe thực tế.
5. **Thay số giữ chỗ bằng số đo thật:** Sau khi hoàn thành đo kiểm 200 lượt xe thực tế tại cổng, cập nhật toàn bộ bảng số liệu Chương 3 luận văn (xem Mục 8).

## 10. Câu hỏi Cần Chủ Dự án Trả lời (`⚠️ CHƯA XÁC MINH`)
1. **Mốc Go-Live nghiệm thu vận hành 24/7 chính thức tại Bến xe Huế là ngày nào** (trước hay đúng `31/12/2026`)? *(Để sắp xếp thứ tự xử lý `P0` và `P1`.)*
2. **Cấu hình PC Edge chính thức đặt tại bốt cổng số 1 là gì** (Ryzen 5 không GPU rời, hay máy có RTX 3050 như Bảng 3.1)? *(Để chọn provider ONNX DirectML/CUDA/CPU và tối ưu FPS.)*
3. **Sơ đồ IP/mạng cổng & trạng thái deploy `https://benxehue.cloud`:** ✅ **Đã xác nhận (2026-12-14):** Mạng LAN cổng dùng đúng cấu hình `kiosk_rental/.env` (`192.168.1.x`, `CAM_IN_01=192.168.1.12:554` mức **5MP / 3K `2880×1620`**, `RFID_IN_01=192.168.1.116:9090`), CSDL chính thức là **MySQL `kiosk_rental_system`**, và `https://benxehue.cloud` / Cloudflare Tunnel / Nginx+PHP-FPM **hiện chỉ mới chạy trên local**.
4. **Đầu đọc RFID UHF & Mạch Relay barie (`P0.3`):** ✅ **Đã xác nhận & kiểm chứng máy thật (2026-12-14):** Đầu đọc làn VÀO `RFID_IN_01` (`Hopeland S130L`, TCP/IP `192.168.1.116:9090`, MAC `04-EE-E8-1E-4E-BC`, firmware `2.7.0.1`) đã đối chiếu SDK chính hãng `RFIDReaderAPI.dll` v4.50, khoá kênh `36 = 920.75 MHz` @ `20 dBm`, `ACTIVE_MODE=0`, nghiệm thu **6/6 ĐẠT** (`docs/nghiem_thu_rfid/s130l.md`), đã thêm heartbeat 30s (`POST /api/v1/rfid/heartbeat`). Mạch Relay là **LCUS-2 (2 relay 5V USB Type-C)** đấu vào **remote không dây của bến xe** (chung 1 cổng COM: `CH1 = Mở làn VÀO`, `CH2 = Mở làn RA`, xung `0.5s`) — đã nâng cấp `http_relay_server.py` + `4/4` unit test PASS. Còn chờ: lắp thực địa ngoài cổng & xác nhận đầu đọc làn RA (`RFID_OUT_01`).
5. **File log/báo cáo gốc của các số liệu baseline ban ngày (`96.4%`, `86.0%`, `97.6%`, `CAM_OUT_01 9/9`, chạy bền 3.5h `03/12/2026`) có còn lưu ngoài repo không?** *(Để đính kèm bằng chứng hoặc chạy đo lại.)*
6. **Lý do kiến trúc phía sau việc chọn `FastPlateOCR` thay `PaddleOCR`/`LPRNet`, dùng `SSE` thay `Laravel Reverb`, và chọn `Riverpod` thay `BLoC` là gì?** *(Để ghi vào ADR chính thức.)*
7. **Nghiệp vụ thực tế tại bến có áp dụng miễn phí <15 phút hay <30 phút khi xe quay đầu không, và tài khoản VietQR chính thức là VietinBank `115000020521` hay Vietcombank `9911167799`** *(thông tin nhạy cảm, cân nhắc khi chia sẻ file)*? *(Để thống nhất code tính phí và `config/bank.php`.)*
8. **Chính sách lưu giữ ảnh snapshot (`--days=45`?) và thời hạn giữ log `laravel.log` tại Bến xe Huế quy định bao nhiêu ngày?** *(Để hoàn thiện `P1.2`.)*
9. **Ngày thi / bảo vệ chính thức trước Hội đồng VKU là ngày nào?** *(Docs chỉ ghi khoảng dự kiến `04/01–10/01/2027` — để chốt hạn cuối cập nhật bản luận văn đã nộp ngày `20/12`.)*
10. **Xác nhận phân loại số giữ chỗ vs số thật trong luận văn ở Mục 8 và 5 dòng trong mục "1. Đã quyết định" ở `PROJECT_CHARTER.md`?** *(Để khóa chuẩn ngữ cảnh cho mọi AI phiên sau.)*
