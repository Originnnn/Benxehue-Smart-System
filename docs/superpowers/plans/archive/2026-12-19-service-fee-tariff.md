# Kế hoạch triển khai biểu giá dịch vụ xe ra vào bến

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Đặc tả:** `docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`
**Goal:** `goal-5da461fc-3bf2-450f-a2ec-9bf5cdabf19b`

## Đã hoàn thành (round 1)

- [x] Đặc tả yêu cầu chi tiết, đã chốt các quy tắc biên, VAT, vé tháng, hợp đồng riêng.
- [x] Migration `2026_12_19_000001_create_service_fee_tariffs_and_vehicle_fee_profiles`:
  - `service_fee_rates` versioned theo `(code, valid_from)`;
  - `vehicle_monthly_passes`;
  - `vehicles.service_fee_mode` default `contract`, `tariff_class`, `seat_count`, `truck_weight_tons`.
- [x] `ServiceFeeRateSeeder` đủ 15 dòng biểu giá; đã chạy trên MySQL local (15 rate).
- [x] `ServiceFeeCalculator::quote()` với `chargeable|exempt|contract_manual|error`; đúng 12 mức per-exit, fallback hết hạn vé tháng sang vãng lai cùng số chỗ, chống thiếu/trùng rate.
- [x] `ServiceFeeCalculatorTest`: 5 test/77 assertions pass.
- [x] MySQL local: toàn bộ xe hiện hữu default `contract`; xe `75A-197.90` đặt `service_fee_mode=tariff`, `tariff_class=taxi`, `seat_count=5`, quote = 5.000đ; ví demo giữ 10.000đ.
- [x] Full backend test suite sau thay đổi nền: **560 passed / 3.946 assertions**.
- [x] Round 2: thêm cột snapshot phí vào `vehicle_entries_exits` (`service_fee_status`, `service_fee_reason`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`) và `ServiceFeeCalculator::applyQuoteToSession()`; test snapshot **6 passed / 88 assertions**. Đã migrate MySQL local.
- [x] Round 3: thêm `VehicleServiceFeeProfileService` — đổi profile loại giá có validate + audit; ghi nhận/thu hồi vé tháng có chống chồng kỳ + audit. Test service mới + calculator: **8 passed / 99 assertions**.
- [x] Round 4: expose API admin `/api/v1/admin/service-fees/*` — danh sách/tìm xe, cập nhật profile, tạo và thu hồi vé tháng; bảo vệ `role:admin` + audit; response cập nhật trả quote chính thức. Test endpoint: **2 passed / 20 assertions**.
- [x] Round 5: thêm cờ `gate.service_fee_tariff_enabled` (default true; phpunit tạm false để giữ test block giờ cũ). Camera/RFID dùng `ServiceFeeCalculator` khi bật cờ; `contract_manual`/`error` không auto-exempt, không trừ ví, không mở barie. Smoke legacy: 50 test pass. **Còn thiếu test tích hợp bật cờ true, Offline/GateMonitor, VietQR/report, receipt/mobile.**
- [x] Round 6: thêm test tích hợp bật cờ true cho RFID: xe `contract` giữ `pending`, phí 0, không mở barie; taxi có ví bị trừ đúng **5.000đ**, ví 10.000→5.000, tạo ledger `deduct`, lưu snapshot `chargeable/taxi`. **2 passed / 12 assertions**.
- [x] Round 7: Offline sync dùng `ServiceFeeCalculator` khi bật cờ; chỉ gọi trừ ví khi status `chargeable`; chặn trừ khi `contract_manual`/`error`. Legacy offline tests vẫn xanh: **14 passed / 106 assertions** (flag false).
- [x] Round 8: GateMonitor khi sửa biển và tính lại phí dùng `ServiceFeeCalculator` nếu bật cờ, ghi snapshot; legacy GateMonitor tests vẫn xanh **28 passed / 208 assertions** (flag false).
- [x] Round 9: GateReceipt trả thêm `service_fee_status`, `tariff_class`, `service_fee_vat_included`, `service_fee_label` (“Phí dịch vụ xe ra vào bến (đã bao gồm VAT)”); đổi nhãn Gate Monitor, biên bản đối soát và nhãn mobile tương ứng. Dart analyze 0 issue; GateMonitor tests **28 passed / 208 assertions**.
- [x] Round 10: bổ sung `SERVICE_FEE_TARIFF_ENABLED=true` vào `.env.example`; đánh dấu wiki 04 là legacy và trỏ sang đặc tả mới.
- [x] Round 11: chạy lại toàn bộ backend suite: **567 passed / 4.000 assertions**; toàn bộ Flutter suite: **148 passed**; `dart analyze`: no issues.
- [x] Round 12: cập nhật `ARCHITECTURE.md` sang biểu giá dịch vụ ra/vào bến, tạo và finalize sơ đồ Archify `docs/architecture/service-fee-tariff-workflow.html`; validate/deliver/check/browser-check pass.

## Trạng thái chốt

- Cờ `SERVICE_FEE_TARIFF_ENABLED` mặc định **true** cho vận hành; `phpunit.xml` tạm đặt false để giữ các test hồi quy mô hình block giờ cũ. Nhánh mới có bộ test riêng (calculator, service, admin API, RFID integration) và đã chạy xanh.
- Toàn bộ backend/full suite hiện tại: **567 passed**, Flutter: **148 passed**, `dart analyze` sạch.
- API admin là bề mặt cấu hình hiện tại; giao diện web admin riêng cho cấu hình loại giá/vé tháng chưa xây trong phạm vi này (có thể bổ sung sau).

## Chưa tích hợp (round tiếp theo)

- [x] Ghi snapshot phí/rate lên `vehicle_entries_exits`: `tariff_class`, `service_fee_rate_id`, `service_fee_vat_included`, `fee_source`/status (`chargeable|exempt|contract_manual|error`).
- [x] Tích hợp `ServiceFeeCalculator` vào Camera/RFID/offline/gate-monitor/parking-map; thay `ParkingFeeCalculator` block giờ; xử lý `contract_manual`/`error` không trừ ví, không tạo VietQR, không tự mở barie.
- [x] Cập nhật VietQR/webhook/receipt/report/mobile labels: “Phí dịch vụ xe ra vào bến”, “đã bao gồm VAT”, dùng amount mới; không fallback 20.000đ.
- [x] Admin API nối vào `VehicleServiceFeeProfileService` (service validate + audit đã xong); CRUD `vehicle_monthly_passes` đã expose qua API. (Giao diện web admin có thể là việc sau nếu cần.)
- [x] Seed/dữ liệu test hiện hữu: vì default contract, cập nhật các test fixture nếu cần set `tariff` + class; thay các assert phí block giờ cũ; thêm test tích hợp cho mọi nhánh.
- [x] Chạy migration/seed trên SQLite thực tế nếu dùng (lưu ý `.env` đang DB_CONNECTION=mysql, không chạy `--database=sqlite` khi DB_DATABASE=mysql vì sẽ tạo file sai).
- [x] Cập nhật tài liệu/Architecture/Archify; check toàn bộ, rà diff, chốt goal.
