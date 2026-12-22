# WIKI TRA HỎI — KIOSK RENTAL SYSTEM (BẾN XE HUẾ)

> **Trạng thái:** nháp (chưa có chủ dự án xác nhận) · **Ngày lập:** 2026-12-11 · **Commit gốc:** `d312bf7` · **Rà soát Phase 6:** 2026-12-22
> **Lưu ý:** nội dung gốc là ảnh chụp 11/12; các banner “Cập nhật 19–22/12” trong từng trang và mục **Cập nhật Phase 6** dưới đây ghi đè chỗ lệch. Số dòng `file:dòng` có thể lệch nếu code tiếp tục sửa.
>
> **Cập nhật Phase 6 (2026-12-22):** (1) Bảng đấu dây duy nhất: [docs/WIRING.md](../WIRING.md) — LCUS-2 `COM13`, CH1 mở làn RA / CH2 đóng làn RA, làn VÀO không nối relay. (2) NSSM: **9 service** (thêm `BXH_Web` — xem [edge/06-nssm-services.md](edge/06-nssm-services.md)). (3) `docs/04_API_Contract.md` đã cập nhật 22/12 (**236 route**) — hợp đồng hiện hành; `docs/01`–`03` đã archive. (4) Số test/LOC hiện hành chỉ lấy từ [docs/reports/PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (máy sinh).

## Wiki này là gì

Wiki tra hỏi: mỗi thành phần chính một trang, trả lời 6 câu cố định — *Tác dụng · Cơ chế · Lý do chọn · Ràng buộc và bẫy · Dẫn chứng · Giới hạn*.

**Quy tắc nguồn (bắt buộc):**

1. Mỗi khẳng định phải kèm `file:dòng` hoặc số đo. Không có nguồn thì ghi `[CẦN XÁC NHẬN]` — **không suy diễn thành lý do**.
2. Mục **Lý do chọn** chỉ điền khi tài liệu hoặc comment trong code nói rõ; còn lại để `[CẦN XÁC NHẬN]`.
3. Nguồn được dùng: code, CodeGraph, `AGENTS.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `codebase-map.md`, `known-pitfalls.md`.
4. **Không** dùng `docs/01`–`docs/03` làm nguồn (đã archive 22/12); `docs/04_API_Contract.md` **đã cập nhật 22/12** (236 route) là hợp đồng hiện hành. Phụ lục dưới chỉ giữ lịch sử chỗ lệch cũ.
5. Số liệu đo lấy từ [docs/reports/PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (máy sinh, không sửa tay).

## Mục lục

### 0. Tổng quan

| Trang | Nội dung |
| :--- | :--- |
| [00 — Luồng xuyên service](00-tong-quan-luong-xuyen-service.md) | Mobile → Laravel → RTSP → AI Service → Relay → Barie (đọc tay) |

### 1. Phân hệ Backend & Fintech (`bxh-backend-fintech`)

| Trang | Thành phần |
| :--- | :--- |
| [01 — Thu nhận sự kiện cổng](backend/01-gate-event-ingest.md) | `VerifyGateDevice`, `CameraGateController`, `RfidGateController`, FormRequest |
| [02 — Dung hợp cảm biến Camera–RFID](backend/02-sensor-fusion.md) | `CameraEventProcessor`, `RfidEventProcessor` (±5s, soft-fuzzy, mismatch, anti-passback) |
| [03 — Điều khiển Barie](backend/03-barrier-control.md) | `GateBarrierService`, `dispatchHardware`, trạng thái barie |
| [04 — Tính phí lưu bến](backend/04-parking-fee.md) | `ParkingFeeCalculator`, `parking_rates`, phí offline |
| [05 — Ví VETC & trừ cước không dừng](backend/05-vetc-wallet.md) | `FleetWallet`, `GateDeductionService` |
| [06 — VietQR & Webhook ngân hàng](backend/06-vietqr-webhook.md) | `VietQrGenerator`, `PaymentWebhookController` |
| [07 — Gate Monitor & SSE](backend/07-gate-monitor-sse.md) | `GateMonitorService`, `GateMonitorController`, `VehicleDetectedEvent` |
| [08 — Đồng bộ ngoại tuyến](backend/08-offline-sync.md) | `OfflineGateSyncService`, whitelist, FIFO |
| [09 — Hợp đồng, kỳ hạn, công nợ](backend/09-contract-billing.md) | `ContractAvailabilityService`, `PaymentScheduleService`, `kiosk:daily-audit` |
| [10 — Auth, RBAC & Sanctum](backend/10-auth-rbac.md) | `AuthController`, `CheckRole`, Policies, capabilities Mobile |

### 2. Phân hệ AI Vision & ALPR (`bxh-alpr-vision`)

| Trang | Thành phần |
| :--- | :--- |
| [01 — Pipeline điều phối](alpr/01-pipeline-orchestrator.md) | `alpr_pipeline.py` (`AlprPipeline`) |
| [02 — Detector YOLO](alpr/02-detector.md) | `detector.py` (`VehicleAndPlateDetector`) |
| [03 — OCR Engine & chống lóa](alpr/03-ocr-engine.md) | `ocr_engine.py` (`PlateOcrEngine`) |
| [04 — Chuẩn hóa biển số VN](alpr/04-plate-parser.md) | `plate_parser.py` (`PlateParser`) |
| [05 — Tracker & bỏ phiếu đa khung](alpr/05-tracker-voting.md) | `tracker.py` (`VehicleTracker`) |
| [06 — ROI hai vùng](alpr/06-roi-two-zone.md) | `roi_zone.py`, `roi_config.json` |
| [07 — Stream Server & đọc RTSP](alpr/07-stream-server.md) | `stream_server.py`, `stream_reader.py` |
| [08 — Chọn thiết bị ONNX](alpr/08-device-provider.md) | `device_utils.py` |

### 3. Phân hệ Edge & IoT (`bxh-edge-iot`)

| Trang | Thành phần |
| :--- | :--- |
| [01 — HTTP Relay Server](edge/01-http-relay-server.md) | `scripts/http_relay_server.py` (CH340 — LCUS-2 `COM13`: CH1 mở làn RA / CH2 đóng làn RA; bảng chuẩn [docs/WIRING.md](../WIRING.md)) |
| [02 — RFID Bridge](edge/02-rfid-bridge.md) | `scripts/rfid_hardware_bridge.py` (S130L TCP/IP) |
| [03 — Giao thức S130L & hồ sơ RF hợp quy](edge/03-rfid-protocol-rf-profile.md) | Khung `0xAA`, CRC-16/BUYPASS, `RfProfile` |
| [04 — Offline Resolver](edge/04-offline-resolver.md) | `scripts/edge_offline_resolver.py` |
| [05 — Nạp .env & Preflight](edge/05-edge-env-preflight.md) | `scripts/edge_env.py`, `scripts/edge_preflight_check.py` |
| [06 — Dịch vụ NSSM 24/7](edge/06-nssm-services.md) | `scripts/install_edge_services_nssm.ps1` |
| [07 — Nghiệm thu đầu đọc](edge/07-acceptance-check.md) | `scripts/rfid_acceptance_check.py` |

### 4. Câu hỏi mở

| Trang | Nội dung |
| :--- | :--- |
| [Câu hỏi cần xác nhận](cau-hoi-can-xac-nhan.md) | **150 câu hỏi** đánh số, nhóm A–E: A luồng xuyên service (3) · B Backend (51) · C ALPR (48) · D Edge (38) · E toàn dự án (10) + phụ lục 9 mâu thuẫn tài liệu |

## Phụ lục: mâu thuẫn với `docs/01`–`docs/04`

Các tài liệu này **không dùng làm nguồn**; bảng dưới chỉ ghi chỗ lệch đã đối chiếu được.

| Chủ đề | `docs/01`–`04` ghi | Code/config thật | Nguồn |
| :--- | :--- | :--- | :--- |
| Phiên bản Laravel | `Laravel 11` | `laravel/framework: ^13.8` (chạy thật `13.20.0`) | `docs/02_Architecture_and_Stack.md:14` vs `kiosk_rental/composer.json:12`; `docs/reports/PROJECT_FACTS.md:112-121` (mục 6) |
| Cơ chế auth | `JWT access + refresh token` | Laravel Sanctum Bearer token | `docs/02_Architecture_and_Stack.md:15,64`; `docs/01_PRD_Kiosk_Rental_System.md:40` vs `kiosk_rental/composer.json:13` |
| Vai trò | `Lãnh đạo` (PRD) | 4 role `admin, staff, customer, fleet` | `docs/01_PRD_Kiosk_Rental_System.md:20` vs `kiosk_rental/database/migrations/2026_11_12_000001:16` |
| Bảng CSDL | `roles`, `rental_requests`, `payments` | Đã xóa/đổi tên; dùng `booking_requests`, `payment_transactions` | `docs/03_Database_Schema.md:8,14,19` vs `kiosk_rental/database/migrations/2026_09_06_100002:14-17` |
| Endpoint | `GET /api/requests/{reference_code}` | Thực tế `GET /api/requests/public/{reference_code}` | `docs/04_API_Contract.md:31` vs `kiosk_rental/routes/api.php:27` |

## Cách dùng wiki

- Tra một hành vi cụ thể → mở trang thành phần tương ứng, đọc mục **Cơ chế** (có `file:dòng`).
- Trước khi sửa code → đọc **Ràng buộc và bẫy** của trang đó (trích `known-pitfalls.md`).
- Muốn biết chỗ nào chưa chắc → mở [cau-hoi-can-xac-nhan.md](cau-hoi-can-xac-nhan.md) (**150 câu hỏi** đánh số, nhóm A–E).

## Kiểm chứng nội bộ wiki (2026-12-11)

Đã tự động kiểm tra lại toàn bộ wiki trước khi bàn giao:

| Kiểm tra | Kết quả |
| :--- | :--- |
| Liên kết nội bộ `](*.md)` | **0 liên kết gãy** |
| Tên tệp được trích trong backtick | **0 tệp không tồn tại** trong repo |
| Số dòng trích `file:dòng` nằm trong phạm vi tệp | **0 vượt quá** độ dài tệp |
| Trang đủ 6 mục theo khuôn | **25/25** trang thành phần (trừ `README.md`, `cau-hoi-can-xac-nhan.md`, và trang `00` có thêm mục sơ đồ/đọc tay) |
| Trang có header trạng thái/ngày/commit | **28/28** |
| Trang được mục lục trỏ tới | **27/27** (trừ chính `README.md`) |

Các số đo dùng trong wiki được **đo lại trực tiếp** (không chép từ tài liệu) ở những chỗ tài liệu lệch code:

| Số đo | Cách đo | Kết quả |
| :--- | :--- | :--- |
| `unresolved_refs` | truy vấn `.codegraph/codegraph.db` | **39,736** (tài liệu ghi 39,631) |
| `VALID_PROVINCE_CODES` | `len(PlateParser.VALID_PROVINCE_CODES)` | **78** (wiki cũ ghi 76) |
| `region_covers_vn_band()` | gọi hàm cho cả 9 mã vùng | **1/9** phủ (mã `3` = FCC), **0** hợp quy VN |
| `max_conducted_power_dbm(9.0)` | gọi hàm | **20 dBm** |
| Số test method các tệp chính | đếm `public function test_` | Camera 20 · RFID 13 · GateMonitor 24 · SSE 4 · Crop 1 · Dedup 5 |
| Số NSSM service | đọc `$Services` trong script | **9** (2026-12-22: thêm `BXH_Web`; xem [edge/06-nssm-services.md](edge/06-nssm-services.md)) |