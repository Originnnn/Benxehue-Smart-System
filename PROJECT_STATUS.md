# PROJECT STATUS — HIỆN TRẠNG THẬT DỰ ÁN `Kiosk_Rental_System`

> **Ngày cập nhật:** 2026-12-09 | **Repo gốc:** `main` @ `ff513e5` | **Submodule `kiosk_rental/`:** `main` @ `65eb62b`  
> **Working tree (chưa commit):** `M README.md`, `?? PROJECT_CHARTER.md`, `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `GLOSSARY.md` *(nguồn: `git status --short`)*.

## 1. Trọng tâm Hiện tại
Xem mục **2. Trọng tâm hiện tại (do chủ dự án viết)** trong [PROJECT_CHARTER.md](./PROJECT_CHARTER.md).

### Tín hiệu từ repo (agent suy ra, chỉ để tham khảo)
1. **Chuẩn hóa Smart Gate & Mobile API:** Submodule `kiosk_rental` vừa có chuỗi 12 commit ngày `2026-12-09` (`2fd96fd..65eb62b`) cho Smart Gate IoT, offline sync, parking slot map, mobile APIs và bỏ `.cpanel.yml`.
2. **Lấp khoảng trống thực địa trước hạn 31/12/2026 với Bến xe Huế (`P0`):** Kiểm thử ban đêm/mưa (`P0.1`), đấu nối Relay CH340 + RFID UHF (`P0.3`), và deploy Nginx + PHP-FPM (`P0.4`) *(nguồn: `docs/TODO_...:23-44`; `known-pitfalls.md:30`)*.
3. **Đo kiểm 200 lượt xe & hoàn thiện số đo luận văn VKU:** Bản VKU đã nộp hạn `20/12/2026`, cần đo thực tế để thay các số giữ chỗ trước ngày bảo vệ *(nguồn: `PLAN_TOAN_DIEN:120-136`)*.

## 2. Kết quả Kiểm thử Thật vừa chạy (`2026-12-09`)

| Service | Lệnh thực thi | Kết quả thật | Thời điểm |
| :--- | :--- | :--- | :--- |
| **Unified Harness** | `powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1` | **PASS** (Backend, `dart analyze`, `flutter test`, AI Service đều `[PASS]`; không chạy Archify khi `-Service All`) | 17:07:34 → 17:10:52 |
| **Backend Tests** | `php artisan test` (trong `kiosk_rental/`) | **PASS** — `353/353 passed`, `1,750 assertions`, `77.46s`, 0 skipped (55 Feature + 3 Unit) | 17:12:19 → 17:13:39 |
| **Backend Style** | `./vendor/bin/pint --test` (trong `kiosk_rental/`) | **FAIL** (exit 1) — `249` file PHP có lỗi format style | 17:08:55 → 17:09:19 |
| **Mobile Static** | `flutter analyze` / `dart analyze` (trong `mobile_app/`) | `flutter analyze` **CRASH** (exit 255: `LspByteStreamServerChannel` `FormatException` do path có dấu `Máy tính`). `dart analyze` **PASS** (0 lỗi) | 17:09:47 / 17:12:34 |
| **Mobile Tests** | `flutter test` (trong `mobile_app/`) | **PASS** — `57/57 passed`, ~12s | 17:13:39 → 17:13:58 |
| **AI Service** | `python -m unittest test_alpr.py` (trong `ai_service/`) | **PASS** — `64/64 OK`, `26.044s` (GPU DirectML; 6 `ResourceWarning` SQLite chưa đóng; 0 skipped) | 17:09:19 → 17:09:47 |

## 3. Bảng Số liệu Nền (Baseline)

| Kịch bản / Tập dữ liệu | Số mẫu / Lượt | Độ chính xác | Độ trễ / FPS | Model / Trọng số | Ngày đo | Nguồn & Kiểm chứng |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Train `best_hue_gate` (v2)** | 216 train / 67 val | `mAP@0.5=0.9602`, `P=0.915`, `R=0.9168` | — (`imgsz=416`) | `best_hue_gate.onnx` | — | **Raw JSON:** `ai_service/weights/hue_gate_training_metrics.json:5-12` |
| **Train `yolov8n` (`best_base`)** | 514 ảnh trên đĩa (`358/103/53`) | `mAP@0.5=0.9943`, `P=0.9863`, `R=0.9969` | `56.44 ms` (CPU) | `yolov8n.pt` (`imgsz=640`) | 2026-10-28 | **Raw JSON:** `ai_service/weights/training_metrics.json:2-13`; `datasets/vietnam_plates/images/` |
| **Đêm clip 1 (`night_gate_highlight`)** | 932 frames | 1 emit (`75H06365`, `conf=0.825`) | `18.57 FPS` (50.19s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_report.json:10-28` |
| **Đêm clip 2 (`night_gate_highlight_v2`)** | 391 frames | 1 emit (`75C06747`, `conf=1.0`), 2 Imou FP | `9.15 FPS` (42.71s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_v2_report.json:54-71` |
| **Đêm hậu kiểm (`night_eval_after`)** | 93 frames | 0 emit, 0 Imou FP | `4.23 FPS` (22.0s) | `best_hue_gate.onnx` | — | **Raw JSON:** `datasets/hue_gate_night_eval/night_eval_after_report.json:2-10` |
| **Video ngày 1, 2, 3 (Imou 3K)** | Video 3: `82/84` | V1: `96.4%`, V2: `86.0%`, V3: `97.6%` | 20 FPS gốc | `best_hue_gate.onnx` | ~03/12/2026 | ⚠️ CHƯA XÁC MINH (chỉ ghi ở `docs/TODO_...:14`, không có raw log) |
| **`CAM_IN_01` & `CAM_OUT_01` highlight** | IN: 3 xe; OUT: 9 xe | IN: 3/3 (`>=0.965`); OUT: `9/9` (`>=0.972`) | — | `best_hue_gate.onnx` | 05/12/2026 | ⚠️ CHƯA XÁC MINH (chỉ ghi ở `docs/TODO_...:78-79`, không có raw log) |
| **Chạy bền Live 3.5h** | 16:57–20:33 | `is_alive=True, reconnect=0` | — | `stream_server` + `alpr` | 03/12/2026 | ⚠️ CHƯA XÁC MINH (`docs/TODO_...:15`; `logs/services/` & `snapshots/live/` rỗng) |
| **Benchmark Ryzen 5 (`PLAN`)** | — | — | PyTorch `65.6ms` (15.2 FPS), ONNX `110.5ms` (9.0 FPS) | `yolov8n` / `best_base` | — | ⚠️ CHƯA XÁC MINH (`PLAN_TOAN_DIEN:47`, không có log chạy) |

## 4. Vấn đề Đang mở

| ID | Mức độ | Mô tả | Triệu chứng / Số liệu | Đã thử | Giả thuyết | Trạng thái |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **ISS-05** | **CAO** | Sai lệch công thức phí & `reference_code` ở Offline Sync | **Ảnh hưởng tiền thu; cùng một xe có thể bị tính phí khác nhau tùy online/offline.** `OfflineGateSyncService.php:243-259` bỏ qua 4 `block_type` (lấy rate đầu + 10k/h) và dùng `SYNC_OUT_{id}_{rand4}` (`:276`) | Đối chiếu code với `CameraEventProcessor:646-663` | Hàm sync viết đơn giản hóa, dựa vào `event_uuid` dedup | Mở |
| **ISS-08** | **CAO** | Thiếu dữ liệu & độ phủ ban đêm/trời mưa (P0.1) | `raw_videos/{night,rain}` rỗng (`0` file); `night_eval_v2` còn 2 Imou FP; `night_eval_after` 0 emit/93 frames | Kiểm tra thư mục & 3 file `night_eval*.json` | Chưa thu thập đủ video thực địa khung 18h–22h & mưa | Mở (Blocker) |
| **ISS-03** | **CAO** | Lệch đường dẫn dọn snapshot & thiếu xoay log (P1.2) | `CleanupSnapshotsCommand.php:20-24` quét `public/uploads/snapshots` & `../ai_service/snapshots`, bỏ sót `kiosk_rental/public/snapshots` nơi `alpr_pipeline.py:50-55` lưu ảnh; thiếu xoay `laravel.log` | Kiểm tra code command & `routes/console.php:22` | Command viết trước khi `alpr_pipeline.py` đổi sang `public/snapshots` | Mở |
| **ISS-04** | **Trung bình** | `plate_crop_path` chưa lên UI (P1.4) | Cột đã lưu DB (`2026_12_07_000001:16`), nhưng `GateMonitorService::getLaneData():271-310` chưa trả ra và `monitor.blade.php` chưa hiển thị | Grep `plate_crop` toàn `views/` (0 kết quả) | Mới xong tầng ingest + DB | Mở |
| **ISS-06** | **Trung bình** | Cấu hình Reverb thừa xung đột kiến trúc SSE | `docker-compose.yml:44`, `nginx/default.conf:10`, `supervisor:21`, `install_edge_services_nssm.ps1:24` gọi `reverb:start`, nhưng `composer.json` không cài `laravel/reverb` | Kiểm tra `composer.json` & `GateMonitorController.php:58-121` | Chuyển sang SSE nhưng chưa dọn config Reverb | Mở |
| **ISS-09** | **Trung bình** | Ca biên biển trắng 1 dòng cũ trầy sơn | Xe `75C-102.89` dễ nhầm 1–2 nét (`75C90289`/`25C10289`) *(nguồn: `TODO:80`)* | Ghi nhận trong `TODO_CAI_THIEN_...:80` | Trầy sơn vật lý + thiếu mẫu biển trắng 1 dòng khi train | Mở |
| **ISS-01** | **Thấp** | Style PHP không đạt Pint | `./vendor/bin/pint --test` FAIL trên **249** file (353/353 PHPUnit vẫn PASS) | Chạy Pint `2026-12-09` | Code phát triển nhanh chưa chạy `./vendor/bin/pint` | Mở |
| **ISS-02** | **Thấp** | `flutter analyze` crash LSP | Thoát code `255` (`FormatException` JSON-RPC) | Đổi sang `dart analyze` → PASS 0 lỗi | Đường dẫn Windows có dấu tiếng Việt (`Máy tính`) | Mở (Workaround) |
| **ISS-07** | **Thấp** | Cảnh báo `sqlite3.Connection` chưa đóng trong AI test | `test_alpr.py` phát 6 `ResourceWarning` (64/64 tests vẫn PASS) | Chạy `unittest` `2026-12-09` | Connection SQLite trong offline queue thiếu `.close()` | Mở |
| **ISS-10** | **Thấp** | Role `manager` thừa trên route Web | `routes/web.php:73` khai báo `role:admin,manager,staff` nhưng `users.role` enum không có `manager` (`2026_11_12_000001:16`) | Đối chiếu `web.php` và migration | Tàn dư từ bộ role cũ trong README | Mở |
| **ISS-11** | **Trung bình** | `GET /api/v1/payment/wallet-status` vẫn trả `balance`, `available_balance`, `used_credit` ở chế độ Public | Đã bỏ `LIKE`, ẩn `operator_name`/`credit_limit`/chi tiết giao dịch, siết khớp chính xác & `throttle:40,1` (`11/12/2026`) | Sửa `PublicPaymentLookupController:479-545` & `api.php:88` | **Rủi ro chấp nhận có điều kiện** để giữ polling QR không đăng nhập (`2.5s` Mobile / `3s` Web); **hướng xử lý tiếp:** chỉ trả trạng thái đủ/không đủ hoặc delta biến động | Chấp nhận có điều kiện |

## 5. Blocker Bên ngoài
* **Thiết bị RFID UHF & Đấu nối cổng thật:** Chưa có đầu đọc RFID UHF lắp tại bốt cổng (`DE_XUAT_RFID_31_12.md:21-25`) và chưa đấu nối Relay CH340 vào cần barie vật lý; 3 sổ tay `known-pitfalls.md:30` (`2026-12-08`) xác nhận chưa có dữ liệu vận hành ngoài thực tế.
* **Video ban đêm & trời mưa tại Cổng 1:** Thư mục `raw_videos/night/` và `raw_videos/rain/` hiện đều trống (`0` file).

## 6. Tiến độ Thật của từng Mục P0 / P1 / P2

| Mục | `TODO` cũ | Hiện trạng thật trong Repo | Bằng chứng (File / Commit) |
| :--- | :---: | :--- | :--- |
| **P0.1** (Đêm, lóa đèn, mưa) | `[ ]` | **Đang làm:** Có `reduce_headlight_glare()` + 2 clip đêm, nhưng `raw_videos/{night,rain}` rỗng | `ocr_engine.py:209`; `datasets/hue_gate_night_eval/` |
| **P0.2** (Polygon ROI & Padding) | `[x]` | **Xong:** `roi_config.json`, `roi_zone.py`, `padded_crop +6%` | `ai_service/roi_config.json`; `detector.py:521-531` |
| **P0.3** (Relay + RFID thật) | `[ ]` | **Xong code — chờ lắp đặt thực địa:** Có server Relay CH340 & Bridge PK-101U | `http_relay_server.py`, `rfid_hardware_bridge.py`, `known-pitfalls.md:30` |
| **P0.4** (Nginx + Auth API) | `[ ]` | **Xong code & config — chờ deploy:** Có `VerifyGateDevice` HMAC, `Dockerfile`, `nginx` | `VerifyGateDevice.php`, `kiosk_rental@6faacc0`, `aeb4932` |
| **P1.1** (Watchdog / NSSM) | `[ ]` | **Xong script — chờ cài máy cổng:** Script cài 9 NSSM services tự restart 5s | `scripts/install_edge_services_nssm.ps1:21-66` |
| **P1.2** (Dọn snapshot & log) | `[ ]` | **Làm một phần:** Có `kiosk:cleanup-snapshots`, nhưng lệch `public/snapshots` & thiếu xoay log | `CleanupSnapshotsCommand.php:20-46`, `console.php:22` |
| **P1.3** (Skip OCR & SQLite) | `[ ]` phần | **Xong code — chờ test thực địa:** Skip OCR sau `emitted_plate` + SQLite `edge_offline_alpr_*.db` | `alpr_pipeline.py:133,512-520,968-1022` |
| **P1.4** (`plate_crop` & trực ban) | `[ ]` | **Làm một phần:** Đã lưu `plate_crop_path` & modal sửa biển, nhưng UI chưa hiển thị ảnh cắt | `2026_12_07_000001:16`; `GateMonitorController.php:134,289` |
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
4. **Đấu nối phần cứng & đo kiểm 200 lượt xe (`P0.3` + P0.4 + P1.1):** Lắp đầu đọc `PK-101U` + Relay `COM13`/`COM14` tại Cổng 1, cài NSSM, deploy Nginx/PHP-FPM, đo 200 lượt xe thực tế.
5. **Thay số giữ chỗ bằng số đo thật:** Sau khi hoàn thành đo kiểm 200 lượt xe thực tế tại cổng, cập nhật toàn bộ bảng số liệu Chương 3 luận văn (xem Mục 8).

## 10. Câu hỏi Cần Chủ Dự án Trả lời (`⚠️ CHƯA XÁC MINH`)
1. **Mốc Go-Live nghiệm thu vận hành 24/7 chính thức tại Bến xe Huế là ngày nào** (trước hay đúng `31/12/2026`)? *(Để sắp xếp thứ tự xử lý `P0` và `P1`.)*
2. **Cấu hình PC Edge chính thức đặt tại bốt cổng số 1 là gì** (Ryzen 5 không GPU rời, hay máy có RTX 3050 như Bảng 3.1)? *(Để chọn provider ONNX DirectML/CUDA/CPU và tối ưu FPS.)*
3. **Sơ đồ IP tĩnh/VLAN tại Bến xe Huế và trạng thái deploy thật của `https://benxehue.cloud` hiện ra sao** (đang chạy commit nào, dùng Nginx/PHP-FPM chưa)? *(Để cấu hình `P0.4` và đồng bộ `.env`/Mobile App.)*
4. **Tiến độ mua sắm và lắp đặt đầu đọc RFID UHF (`PK-101U` hay `ZKTeco UHF1-5E`) + đấu nối Relay CH340 vào cần barie cổng 1 đang ở đâu?** *(Để biết khi nào gỡ blocker `P0.3`.)*
5. **File log/báo cáo gốc của các số liệu baseline ban ngày (`96.4%`, `86.0%`, `97.6%`, `CAM_OUT_01 9/9`, chạy bền 3.5h `03/12/2026`) có còn lưu ngoài repo không?** *(Để đính kèm bằng chứng hoặc chạy đo lại.)*
6. **Lý do kiến trúc phía sau việc chọn `FastPlateOCR` thay `PaddleOCR`/`LPRNet`, dùng `SSE` thay `Laravel Reverb`, và chọn `Riverpod` thay `BLoC` là gì?** *(Để ghi vào ADR chính thức.)*
7. **Nghiệp vụ thực tế tại bến có áp dụng miễn phí <15 phút hay <30 phút khi xe quay đầu không, và tài khoản VietQR chính thức là VietinBank `115000020521` hay Vietcombank `9911167799`** *(thông tin nhạy cảm, cân nhắc khi chia sẻ file)*? *(Để thống nhất code tính phí và `config/bank.php`.)*
8. **Chính sách lưu giữ ảnh snapshot (`--days=45`?) và thời hạn giữ log `laravel.log` tại Bến xe Huế quy định bao nhiêu ngày?** *(Để hoàn thiện `P1.2`.)*
9. **Ngày thi / bảo vệ chính thức trước Hội đồng VKU là ngày nào?** *(Docs chỉ ghi khoảng dự kiến `04/01–10/01/2027` — để chốt hạn cuối cập nhật bản luận văn đã nộp ngày `20/12`.)*
10. **Xác nhận phân loại số giữ chỗ vs số thật trong luận văn ở Mục 8 và 5 dòng trong mục "1. Đã quyết định" ở `PROJECT_CHARTER.md`?** *(Để khóa chuẩn ngữ cảnh cho mọi AI phiên sau.)*
