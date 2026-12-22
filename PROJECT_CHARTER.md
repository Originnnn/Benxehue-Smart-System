# PROJECT CHARTER — HỆ THỐNG BẾN XE THÔNG MINH & QUẢN TRỊ KIOSK THƯƠNG MẠI (BẾN XE HUẾ)

> **Tài liệu nguồn chân lý duy nhất (Single Source of Truth)** tổng hợp tầm nhìn, mục tiêu, tiêu chuẩn hoàn thành (Definition of Done) và các hạng mục còn lại của toàn bộ hệ sinh thái `Kiosk_Rental_System`.  
> **Cập nhật:** 2026-12-09 (đồng bộ số liệu 22/12/2026) | **Đơn vị ứng dụng thực tế:** Công ty Cổ phần Bến xe Huế (Cổng số 1 – Đường An Dương Vương) & Đồ án Tốt nghiệp VKU.
>
> **Ghi chú số liệu (22/12/2026):** Số test/LOC/trạng thái hiện hành lấy từ `docs/reports/PROJECT_FACTS.md` (máy sinh); số AI lấy từ `docs/AI_SERVICE_EVAL.md`. Số chốt hiện hành: **Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 (6 bộ)**. AI: holdout đêm 47 ảnh/17 xe — **mAP@0.5 93,50% / recall 93,62% / precision 100%**, 3 seed **87,80% ± 6,65**; val train-run 99,4% chỉ tham khảo. **Chưa tuyên bố đạt ≥98% thực địa.**

## 0. Hướng dẫn cho AI (đọc trước)
- Trả lời tiếng Việt, ngắn, đi thẳng vào việc; không nhắc lại nội dung đã có trong file.
- Mỗi lượt tối đa 1 câu hỏi làm rõ; nếu có thể thì làm theo giả định hợp lý rồi nêu giả định.
- Chỉ bàn việc nằm trong "Trọng tâm hiện tại". Ý tưởng ngoài phạm vi: ghi 1 dòng, không triển khai.
- Không đề xuất lại các hướng ở mục "Đã quyết định".
- Số liệu không có nguồn trong file: nói "chưa có", không đoán.
- Ưu tiên giải pháp nhỏ nhất đạt tiêu chuẩn; không đề xuất viết lại hệ thống.

## 1. Đã quyết định, không bàn lại
- Gate Monitor dùng SSE, không dùng Reverb (config Reverb còn sót là việc dọn dẹp, tham chiếu ISS-06).
- Xác thực API dùng Laravel Sanctum, không JWT.
- OCR chính là FastPlateOCR, không PaddleOCR.
- Hệ thống có 4 role: `admin`, `staff`, `customer`, `fleet`.
- Số liệu luận văn lấy từ số đo thật (`docs/reports/PROJECT_FACTS.md`, `docs/AI_SERVICE_EVAL.md`), không dùng số giữ chỗ; các mục thực địa chưa đo được ghi rõ là chưa có.

## 2. Trọng tâm hiện tại (do chủ dự án viết)
- **Mục tiêu tuần này (09/12–15/12):** (1) Vá 3 lỗi vận hành/tiền thu trước khi cắm cổng: đồng bộ công thức phí `OfflineGateSyncService` (`ISS-05`), sửa đường dẫn dọn snapshot + xoay log (`ISS-03`), hiển thị `plate_crop_path` lên UI Gate Monitor (`ISS-04`); (2) Lấy video ban đêm (18h–22h) & trời mưa từ 2 camera Imou đã có (`P0.1`/`ISS-08`), benchmark xuất log JSON gốc; (3) Chuẩn bị hạ tầng "cắm là chạy": dọn config `Reverb` thừa (`ISS-06`), chốt Nginx + PHP-FPM + HMAC (`P0.4`), kiểm thử sẵn `http_relay_server.py`, `rfid_hardware_bridge.py` (giả lập/offline) và `install_edge_services_nssm.ps1` (`P1.1`).
- **Việc KHÔNG làm lúc này:** Không viết lại `ai_service/` (như sang Rust) hay đổi các quyết định lõi ở Mục 1; không thêm tính năng mới cho Mobile App (đã xong 5/5 chặng) hay Kiosk Portal ngoài việc phục vụ cổng; không dọn 249 file Pint (`ISS-01`) hay xử lý crash `flutter analyze` (`ISS-02`, dùng `dart analyze`); chưa chốt bảng số liệu Chương 3 Luận văn khi chưa đo thực địa.
- **Bắt buộc xong trước 31/12:** Đấu nối hoàn chỉnh 2 làn Cổng số 1 (Camera + Relay CH340 + RFID UHF) chạy end-to-end (ALPR–RFID → VETC/VietQR → mở barie < 1.5s); đạt điều kiện chạy 24/7 (test đêm/mưa, Nginx/PHP-FPM + HMAC, NSSM tự khởi chạy, dọn snapshot/log, test ngắt mạng vào mở/ra khóa); đo kiểm ≥ **200 lượt xe thực tế** (mục tiêu ≥ 98%, lưu log gốc) để bàn giao Bến xe Huế và thay số giữ chỗ trong Luận văn VKU.

## 3. Tôn chỉ, Quy tắc Cốt lõi & Mục tiêu
* **Mục tiêu tối thượng (Enterprise-Grade Mission):** Đưa hệ thống vào **ứng dụng và vận hành thực tế 24/7 tại doanh nghiệp Bến xe Huế**, đồng thời hoàn thành xuất sắc Đồ án Tốt nghiệp VKU *(nguồn: `AGENTS.md:9-15`)*.
* **Tóm tắt 8 quy tắc bắt buộc từ [AGENTS.md](./AGENTS.md):**
  1. **Production-Grade:** Cấm giải pháp chắp vá, mô hình toy (EasyOCR tiếng Anh tổng quát) hay mock fallback qua mặt test *(AGENTS.md:11)*.
  2. **Chuẩn AI ALPR:** Hướng tới độ chính xác `≥ 98%–99.5%` (chỉ tiêu thiết kế; số đo hiện có: holdout đêm mAP@0.5 93,50% — chưa đạt), chọn frame nét nhất, Temporal Majority Voting và chống bám đuôi *(AGENTS.md:12)*.
  3. **Fail-Safe đa tầng:** Dự phòng ngoại tuyến + đối soát chéo RFID + giao diện trực ban can thiệp 1 chạm *(AGENTS.md:13)*.
  4. **Sửa tận gốc 4 tầng:** Truy vết `CSDL → Service → API → UI`, cấm vá ngọn hoặc nuốt exception *(AGENTS.md:45-51)*.
  5. **Loại bỏ quy trình cũ:** Không dùng WinSCP/cPanel/`deploy.php`/Laragon sync; dùng Laravel + Docker/Nginx/NSSM hiện đại *(AGENTS.md:34-39)*.
  6. **Tự Test-Drive:** Lập ma trận Happy Path + Edge Cases và tự chạy test Web/Mobile/AI trước khi bàn giao *(AGENTS.md:53-68)*.
  7. **Bằng chứng trước nghiệm thu:** Mọi khẳng định hoàn thành bắt buộc kèm log/output test thật *(AGENTS.md:70-76)*.
  8. **Archify & Xác nhận:** Cập nhật sơ đồ Archify khi đổi schema/API/luồng; hỏi rõ & gợi ý Model/Effort trước khi sửa code *(AGENTS.md:78-100)*.

## 4. Tổng quan 3 Phân hệ Hệ thống

| Phân hệ | Thư mục chính | Công nghệ cốt lõi | Vai trò & Nghiệp vụ chính |
| :--- | :--- | :--- | :--- |
| **1. Web Portal & Backend Core** | `kiosk_rental/` | Laravel 13.8, PHP 8.3+, Tailwind CSS 4, Alpine.js, Panzoom.js, Sanctum, MySQL/SQLite | - Public Portal: Sơ đồ Kiosk tương tác, đăng ký thuê, tra cứu công nợ VietQR, giải trình vi phạm.<br>- Admin Dashboard: Quản lý Kiosk, Hợp đồng điện tử, Công nợ, Watermark CCCD, Gate Monitor Realtime (SSE), Ví Đội xe (VETC / `FleetWallet`), REST API cho Mobile & Edge. |
| **2. Smart Gate AI & Edge IoT** | `ai_service/`, `scripts/`, `simulators/` | YOLOv8n (`best_hue_gate.onnx`), FastPlateOCR, `PlateParser` (TT 24/2023/TT-BCA), `VehicleTracker`, SQLite Offline Queue | - Nhận diện biển số 2 làn (`CAM_IN_01`, `CAM_OUT_01`) qua RTSP, lọc Polygon ROI 2 vùng (`detection_roi` & `trigger_zone`).<br>- Đối soát RFID UHF, tự động trừ ví VETC (mở barie < 1.5s) hoặc sinh VietQR động.<br>- Điều khiển Relay barie và đồng bộ sự kiện khi mất mạng. |
| **3. Mobile App Đa vai trò** | `mobile_app/` | Flutter 3.44+, Dart 3.12+, Riverpod, `mobile_scanner`, FCM | - **Fleet (Nhà xe):** Thẻ VETC, lịch sử ra vào bến, nạp VietQR, tra cứu nhanh.<br>- **Staff Ops (Nhân viên):** Quét QR ghi điện/nước (hỗ trợ lưu nháp offline), lập biên bản vi phạm (chữ ký cảm ứng), giám sát & mở barie khẩn.<br>- **Merchant (Chủ kiosk):** Xem hợp đồng, hóa đơn, thanh toán QR, giải trình vi phạm, nhận Push FCM. |

## 5. Tiêu chuẩn Hoàn thành (Definition of Done)

### 5.1. Phân hệ Web & Backend (`kiosk_rental/`)
* **Nghiệp vụ Kiosk MVP** (theo [PRD_Kiosk_Rental_System.md](./docs/PRD_Kiosk_Rental_System.md)): Khách hàng xem sơ đồ tương tác, gửi yêu cầu thuê kèm upload + xác nhận; Nhân viên xử lý yêu cầu, tạo hợp đồng, lịch thanh toán, vi phạm; Admin quản lý user, RBAC 4 vai trò thực tế (`admin`, `staff`, `customer`, `fleet` — `2026_11_12_000001:16`), audit log, dashboard KPI & export CSV/PDF.
* **Nghiệp vụ Smart Gate & Tài chính:** Trừ ví `FleetWallet` dùng `lockForUpdate()` + Atomic Lock + idempotency (`reference_code`); Webhook VietQR xác thực HMAC-SHA256; Gate Monitor (`/admin/gate-monitor`) cập nhật SSE `< 100ms` + fallback polling; đồng bộ offline events (`POST /api/v1/gate/sync-offline-events`).
* **Kiểm thử:** `php artisan test` **801 passed / 6.980 assertions** (PASS; facts 17:37:01). `./vendor/bin/pint --test` toàn repo vẫn còn nợ định dạng (chạy 22/12: exit 1) — không phải gate hiện tại; các file đã sửa ở Phase 1/2 đạt Pint 14/14.

### 5.2. Phân hệ Smart Gate AI & Edge (`ai_service/`, `scripts/`)
* **Độ chính xác & Hiệu năng (chỉ tiêu thiết kế/DoD — chưa nghiệm thu thực địa):** Nhận diện biển số đúng **≥ 98.0%** thực địa; thời gian từ nhận diện đến mở barie **< 1.5 giây**; phân biệt biển vàng/trắng chuẩn TT 24/2023/TT-BCA; chống lặp (Sliding Window), chống đi lùi (`is_retreating`), chống bám đuôi (`tailgating`). Số đo hiện có: holdout đêm 47 ảnh/17 xe **mAP@0.5 93,50% / recall 93,62%**, 3 seed **87,80% ± 6,65** (`docs/AI_SERVICE_EVAL.md`) — **chưa đạt ≥98% thực địa**.
* **Độ bền 24/7 & Kiểm thử:** `stream_server.py` + `alpr_pipeline.py` chạy ổn định, auto-reconnect RTSP, hàng đợi SQLite ngoại tuyến; `python -m unittest test_alpr.py` **178 tests OK**; Edge IoT **148 tests OK (6 bộ)** (số chốt `docs/reports/PROJECT_FACTS.md`).

### 5.3. Phân hệ Mobile App (`mobile_app/`)
* Hoàn thành 5 chặng (`PLAN_MOBILE_APP_MASTER_PLAN.md`) trên Android thật (`adb`) cho 3 vai trò + tra cứu nhanh VETC; hỗ trợ QR (`mobile_scanner`), FCM, nháp offline, chữ ký số, đổi IP động.
* **Kiểm thử:** `dart analyze` (hoặc `flutter analyze` trên đường dẫn không dấu) đạt **0 errors, 0 warnings** và `flutter test` **151 tests passed** (số chốt `docs/reports/PROJECT_FACTS.md`).

### 5.4. Kiểm chứng Toàn hệ thống (Unified Harness)
* Chạy `powershell ./scripts/harness_check.ps1` ở thư mục gốc đạt trạng thái xanh cho các service (`Backend`, `Mobile`, `AI`, `Edge`, `Archify`).

## 6. Hiện trạng & Checklist Còn lại Để Vận hành Thực tế 24/7
Dựa trên [TODO_CAI_THIEN_VAN_HANH_THUC_TE.md](./docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md) và [PLAN_TOAN_DIEN_TOI_UU_VA_NANG_CAP_HE_THONG.md](./docs/PLAN_TOAN_DIEN_TOI_UU_VA_NANG_CAP_HE_THONG.md):
* **Đã hoàn thành nền tảng cốt lõi:** Backend Kiosk + VETC + SSE + Offline Sync + HMAC Webhook + Watermark CCCD; Mobile App 5/5 chặng (100%); AI Detector (`best_hue_gate.onnx`) + Polygon ROI 2 vùng (`CAM_IN_01`, `CAM_OUT_01`).
* **Hạng mục P0 — Bắt buộc trước khi nghiệm thu vận hành 24/7** *(nguồn: `docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md:21-44`)*:
  * [ ] **P0.1:** Thu thập video thực tế **ban đêm (18h–22h), đèn pha chói & trời mưa**; benchmark và tinh chỉnh `reduce_headlight_glare()` / fine-tune mẫu đêm & biển trắng 1 dòng cũ.
  * [x] **P0.2:** Lọc vùng quét theo làn cổng (Polygon ROI 2 vùng `detection_roi` & `trigger_zone`) và `padded_crop` +6% viền biển số (`04/12/2026`, `ai_service/roi_config.json`, `roi_zone.py`).
  * [ ] **P0.3:** Đấu nối phần cứng thật tại bốt cổng (**Barie Relay CH340 + Đầu đọc RFID UHF**), đo thực tế độ trễ mở cần & bám đuôi *(đã có `http_relay_server.py`, `rfid_hardware_bridge.py`, chờ lắp đặt thực địa)*.
  * [ ] **P0.4:** Triển khai Web Server Production (**Nginx + PHP-FPM**, `npm run build`) và khóa xác thực API cổng *(middleware `gate.device` đã có, chờ deploy production)*.
* **Hạng mục P1 — Vận hành dài ngày không cần IT trực** *(chi tiết tại `PROJECT_STATUS.md`)*:
  * [ ] **P1.1:** Tự khởi chạy & phục hồi bằng Windows Service NSSM *(đã có `install_edge_services_nssm.ps1`, chờ cài máy cổng)*.
  * [ ] **P1.2:** Dọn ảnh snapshot & xoay vòng log *(đã có `kiosk:cleanup-snapshots`, nhưng chưa quét `public/snapshots` và chưa xoay `laravel.log`)*.
  * [ ] **P1.3:** Skip OCR sau khi chốt biển (`[x]`) & SQLite offline queue (`alpr_pipeline.py` đã có `edge_offline_alpr_*.db`, chờ test thực địa).
  * [ ] **P1.4:** Lưu `plate_crop` & trực ban 1 chạm có `audit_log` *(đã lưu DB & modal sửa biển, nhưng Gate Monitor chưa hiển thị `plate_crop`)*.
* **Hạng mục P2 — Mở rộng & Chuẩn hóa Đa Camera** *(nguồn: `docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md:69-80`)*:
  * [x] **P2.1:** Kiểm chứng & hiệu chỉnh riêng cho `CAM_IN_01` (`A2D1FCEPFB20999`) & `CAM_OUT_01` (`A2D1FCEPFB072C1`) (`05/12/2026`; không có P2.2+).
* **Nghiệm thu Thực địa & Luận văn VKU (Giai đoạn 4):**
  * [ ] Đo kiểm thực địa tối thiểu **200 lượt xe thực tế** tại Cổng số 1 (≥ 98% chính xác, < 1.5s, biển vàng/trắng, lọc trùng RFID); thay số giữ chỗ bằng số đo thật trong Luận văn & Slide bảo vệ.

## 7. Mốc Thời gian (Timeline & Deadlines)

| Mốc / Khoảng thời gian | Nội dung | Nguồn / Trạng thái |
| :--- | :--- | :--- |
| `06/12 – 15/12/2026` | Xin xác nhận và đánh giá nghiệm thu từ Công ty CP Bến xe Huế | `docs/KE_HOACH_CHI_TIET_TRIEN_KHAI_BEN_XE_HUE.md:143` |
| `20/12/2026` | Hạn nộp luận văn trên hệ thống VKU | **ĐÃ NỘP** — vẫn chỉnh sửa được đến trước ngày thi *(xác nhận chủ dự án 2026-12-09; `PLAN_MOBILE_APP_MASTER_PLAN.md:36`)* |
| `31/12/2026` | Hạn hoàn thành dự án đã thống nhất với đại diện doanh nghiệp (Bến xe Huế) | Đang thực hiện *(xác nhận chủ dự án 2026-12-09; `DE_XUAT_RFID_31_12.md:9,384`)* |
| `04/01 – 10/01/2027` | Bảo vệ chính thức trước Hội đồng VKU & nộp lưu chiểu | Khoảng dự kiến theo docs (`KE_HOACH_...DATN.md:28,74`), ⚠️ CHƯA XÁC MINH ngày thi chính thức |
| **Go-Live 24/7 tại Bến xe Huế** | Ngày nghiệm thu vận hành thương mại chính thức 24/7 | ⚠️ CHƯA XÁC MINH |

## 8. Bản đồ Tài liệu Tham chiếu
**Bộ tài liệu đi kèm cần nạp cùng:** `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `GLOSSARY.md`

| Tài liệu | Mục đích |
| :--- | :--- |
| [AGENTS.md](./AGENTS.md) | Quy chuẩn làm việc, nguyên tắc sửa tận gốc, test-drive & bằng chứng nghiệm thu |
| [README.md](./README.md) | Hướng dẫn cài đặt, chạy dev và tổng quan phân hệ Web Kiosk |
| [docs/PRD_Kiosk_Rental_System.md](./docs/PRD_Kiosk_Rental_System.md) | Đặc tả yêu cầu sản phẩm (PRD), RBAC và tiêu chí nghiệm thu Kiosk |
| [docs/PLAN_TOAN_DIEN_TOI_UU_VA_NANG_CAP_HE_THONG.md](./docs/PLAN_TOAN_DIEN_TOI_UU_VA_NANG_CAP_HE_THONG.md) | Kế hoạch 4 giai đoạn nâng cấp toàn diện lên 100% |
| [docs/PLAN_MOBILE_APP_MASTER_PLAN.md](./docs/PLAN_MOBILE_APP_MASTER_PLAN.md) | Kế hoạch & tiến độ 5 chặng cho Flutter Mobile App |
| [docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md](./docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md) | Chi tiết các hạng mục P0/P1/P2 để chạy thực tế 24/7 |
| [docs/DEPLOYMENT_PLAN.md](./docs/DEPLOYMENT_PLAN.md) | Kế hoạch triển khai Production Cổng số 1 (Phương án A All-in-One + Cloudflare Tunnel, bản 3.4) |
