# P2 — Hợp đồng vận tải định kỳ & công nợ (design-first implementation plan)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Trạng thái:** ĐÃ TRIỂN KHAI (2026-12-19) — discovery/thiết kế chốt tại `docs/superpowers/specs/2026-12-19-p2-transport-contract-billing-design.md`; code + test + API-only + Archify hoàn tất; dữ liệu mẫu mô phỏng, chưa thực địa.
**Goal:** Hiện thực hoá hướng doanh nghiệp “xe tuyến cố định thu theo năm/tháng/chuyến theo hợp đồng; hệ thống liên thông dữ liệu hợp đồng, kỳ thanh toán và công nợ; ghi nhận mỗi lượt xe để đối chiếu; không tự phát sinh khoản thu mới khi đã thanh toán/định kỳ hợp lệ” — thay vì `service_fee_mode=contract` chỉ trả `contract_manual`.

**Architecture:** Thêm miền `TransportContract` (hợp đồng, xe thuộc hợp đồng, kỳ thanh toán, thanh toán kỳ) bên cạnh miền fee hiện có. `ServiceFeeCalculator` tra coverage của hợp đồng còn hiệu lực; nếu kỳ đã thanh toán → trả status `contract_covered` (không thu theo lượt), ghi snapshot hợp đồng/kỳ lên `vehicle_entries_exits`, không tạo VietQR/không trừ ví. Nếu chưa thanh toán/không có hợp đồng → `contract_manual` (chờ trực ban), không fallback thu theo lượt.

**Tech Stack:** Laravel 13.20, MySQL/SQLite, PHPUnit; Blade admin hiện có; không đụng phần cứng.
**Spec:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md` (D7) — cần tạo spec riêng sau discovery.
**Phụ thuộc:** P0, P1 hoàn thành; chủ dự án cung cấp mẫu dữ liệu hợp đồng vận tải.

## 1. Discovery & quyết định còn mở (làm trước, không code)

- [x] **D2.1 — Mẫu dữ liệu:** ít nhất 1–2 hợp đồng mẫu: mã hợp đồng, đơn vị vận tải, loại thu (năm/tháng/chuyến), thời hạn, số tiền/ky, ngày đến hạn, xe thuộc hợp đồng, quy tắc tính kỳ.
- [x] **D2.2 — Căn cứ miễn theo kỳ:** chốt “coverage hợp lệ” = kỳ có `status=paid` và ngày ra nằm trong `period_start..period_end`; `partial`/`overdue`/không có kỳ → chờ trực ban (không tự mở, không tự thu lượt). Ghi rõ ngoại lệ nếu chủ dự án muốn khác.
- [x] **D2.3 — Trạng thái sau khi đi qua:** đề xuất `payment_status='exempted'`, `payment_method='contract'`, `parking_fee=0`, `service_fee_status='contract_covered'`; snapshot thêm `transport_contract_id`, `transport_contract_period_id`. Chủ dự án xác nhận có muốn thêm enum/field không.
- [x] **D2.4 — Quyền:** ai tạo/sửa hợp đồng, ai ghi nhận thanh toán kỳ, ai được xem công nợ (đề xuất admin tạo/sửa; admin+staff xem; kế toán đối soát). Ghi vào spec.
- [x] **D2.5 — Chốt phạm vi:** P2 chỉ làm hợp đồng vận tải định kỳ; không gồm hóa đơn điện tử/thuế, không gồm POS, không đồng bộ cơ quan thuế.

## 2. Thiết kế dữ liệu đề xuất (chờ duyệt)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `transport_contracts` | `contract_code` UQ, `operator_name`, `start_date`, `end_date`, `billing_cycle` (`monthly|yearly|per_trip`), `status` (`draft|active|expired|terminated`), `note`, `created_by`, timestamps | Hợp đồng vận tải, khác hoàn toàn `contracts` (hợp đồng thuê kiosk) |
| `transport_contract_vehicles` | `transport_contract_id`, `vehicle_id`, `valid_from`, `valid_to` nullable | UQ hợp lý `(transport_contract_id, vehicle_id, valid_from)`; kiểm tra chồng lấn khi thêm |
| `transport_contract_periods` | `transport_contract_id`, `period_start`, `period_end`, `amount`, `due_date`, `paid_amount`, `status` (`pending|partial|paid|overdue|waived`), `paid_at`, `note` | UQ `(transport_contract_id, period_start)`; sinh kỳ theo cycle |
| `transport_contract_payments` | `period_id`, `amount`, `method` (`cash|vietqr|other`), `reference` UQ, `paid_at`, `recorded_by`, `note` | Có thể gộp vào bảng periods ở đợt đầu; audit tối thiểu |
| `vehicle_entries_exits` (alter) | thêm `transport_contract_id` nullable FK, `transport_contract_period_id` nullable FK | snapshot liên kết lượt; không xoá dữ liệu khi hợp đồng kết thúc |

## 3. Task triển khai (sau discovery, dùng TDD)

### Task P2-A — Schema + model + factory + test migration
- [x] Tạo 4 migration + model (`TransportContract`, `TransportContractVehicle`, `TransportContractPeriod`, `TransportContractPayment`); casts date; constants; relationships.
- [x] Test SQLite/MySQL: migrate/rollback được; unique/FK; `Vehicle::transportContracts()`; test chồng lấn hợp đồng active cho cùng xe.
- [x] Chạy `php artisan test --filter=TransportContractSchemaTest`.

### Task P2-B — `TransportContractService` (nghiệp vụ)
- [x] `createContract(array $data, User $actor): TransportContract` (mã duy nhất, audit).
- [x] `activate(...)`, `terminate(...)`; `attachVehicle`/`detachVehicle` có kiểm tra chồng lấn.
- [x] `generatePeriods(TransportContract $c): int` theo cycle; `recordPeriodPayment($periodId, amount, ...)`: transaction + lockForUpdate + idempotent theo reference; cập nhật partial/paid.
- [x] `resolveCoverage(Vehicle $vehicle, CarbonInterface $at): array` → `['status'=>'covered'|'not_covered'|'no_contract', 'contract'?, 'period'?, 'reason']`.
- [x] Test: boundary giờ `23:59:59`/`00:00:00`; kỳ paid; paid thiếu; hết hạn; nhiều hợp đồng; xe không thuộc hợp đồng.

### Task P2-C — Tích hợp ServiceFeeCalculator + processors
- [x] Trong `ServiceFeeCalculator::quote()`: khi `service_fee_mode=contract`, gọi coverage. Covered → `contract_covered` (amount 0, payment_method `contract`); không có/không paid → `contract_manual` với reason cụ thể.
- [x] `CameraEventProcessor`, `RfidEventProcessor`, `OfflineGateSyncService`: không xử lý `contract_covered` như `exempt` mặc định; ghi `payment_status='exempted'`, `payment_method='contract'`, snapshot contract/period; auto-open theo điều kiện hiện có; không tạo VietQR, không trừ ví.
- [x] `GateMonitorService::getLaneData()`: không tạo QR cho `contract_manual`/`contract_covered`; hiển thị trạng thái “hợp đồng còn hạn”. `GateReceiptService` hiển thị căn cứ hợp đồng.
- [x] Test end-to-end (RFID + Camera) cho xe hợp đồng: kỳ paid → ra cổng tự mở, không tạo QR, không trừ ví; kỳ unpaid → pending, không mở; snapshot đúng.

### Task P2-D — Admin API/UI tối thiểu
- [x] Route admin CRUD hợp đồng; thêm/xoá xe; list kỳ; ghi nhận thanh toán kỳ; xem số lượt qua cổng theo hợp đồng/kỳ.
- [x] Kiểm tra quyền, validation, audit. UI Blade hiện có; nếu không kịp UI, làm JSON/API và ghi rõ giới hạn. **Đã làm API-only (11 route `/api/v1/admin/transport-contracts*`); chưa có màn hình Blade quản trị — giới hạn được ghi rõ trong báo cáo P2 và `ARCHITECTURE.md`.**

### Task P2-E — Báo cáo & tổng kiểm chứng
- [x] Báo cáo đối chiếu: số lượt ghi nhận theo hợp đồng/kỳ; số tiền đã ghi nhận; công nợ còn lại.
- [x] Test toàn bộ backend; cập nhật `ARCHITECTURE.md`, ERD/Archify nếu schema thay đổi; chạy lại harness. **Kết quả cuối sau remediation review: full backend 609 passed/4581 assertions; P2 22 test/335 assertions; Archify ERD + workflow P2 PASS 4 gate (task-8); unified harness + Archify PASS (19/12, log `logs/final/harness-*-final.log`).**

## 4. Ngoài phạm vi P2

- Không tự động thu tiền qua ngân hàng cho hợp đồng định kỳ (chỉ ghi nhận thanh toán thủ công có chứng từ).
- Không thay đổi hợp đồng thuê kiosk hiện có (`contracts`).
- Không xử lý ‘chuyến vận tải’ (trip) nếu chưa có dữ liệu từ bộ phận điều hành; lượt cổng tách khỏi chuyến theo thuyết minh.
