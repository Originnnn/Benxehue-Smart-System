# P0 — Chốt luồng phí & trạng thái cổng (implementation plan)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


> **For agentic workers:** thực hiện tuần tự từng task, theo TDD: viết test đỏ → xác nhận FAIL đúng lý do → code tối thiểu → test xanh → chạy test liên quan. Dùng checkbox để theo dõi.

**Goal:** Loại bỏ 3 lệch nghiệp vụ tiền/trạng thái khi bật biểu giá 19/12: admin override còn dùng bảng giá cũ; `GateDeductionService` coi phí 0 là miễn phí cho phiên `contract_manual`/`error`; phiên mismatch (không có lượt vào) vẫn sinh VietQR và được webhook cho mở cổng. Không đổi schema.

**Architecture:** Tập trung tại `GateMonitorController::confirmPayment()`, `GateDeductionService::processExitDeduction()`, `GateMonitorService::getLaneData()`, `PaymentWebhookController::handlePassagePayment()`. Các nhánh legacy (cờ biểu giá tắt) giữ nguyên để không làm vỡ test cũ.

**Tech Stack:** Laravel 13.20, PHP 8.5, PHPUnit 12.5, SQLite in-memory tests, `RefreshDatabase`, `Cache::flush`, Http fake khi cần.

**Spec:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md` (D1–D3) + `docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`

## Global Constraints

- `phpunit.xml` đang đặt `SERVICE_FEE_TARIFF_ENABLED=false`; mỗi test mới phải tự `config(['gate.service_fee_tariff_enabled' => true])` và seed `ServiceFeeRateSeeder`; không sửa `phpunit.xml`.
- Không đổi schema, migration, route hay response field hiện có (chỉ thêm field mới nếu thật cần).
- Giữ `gate.barrier.enabled_gate_types=['out']`, `allow_close_actions=false`, `auto_close.enabled=false`; không bật auto-close.
- Khi cờ biểu giá tắt: giữ nguyên hành vi cũ, không sửa kỳ vọng các test legacy (`PackageEGateSafetyTest` vẫn kỳ vọng 50.000đ block giờ).
- Không tự ý commit toàn bộ working tree đang dở; chỉ stage các file thuộc P0 sau khi review diff.
- Mọi kết luận phải kèm output thật của test; không viết số liệu bịa vào báo cáo.

## Review Focus

- Admin override khi `exit_time=null` trên xe `service_fee_mode=tariff` (taxi 5.000đ — không phải giá block giờ 4 khung).
- Admin override xe `contract`/`error`: phải trả 422, giữ `pending`, không tạo payment, không mở barie (không được biến thành free pass).
- Phiên no-entry/mismatch: getLaneData không trả QR; webhook trả 409; trực ban `confirmPayment` vẫn xử lý được (đối chiếu tay) và có audit.
- Cờ tắt: các test cũ phải xanh nguyên vẹn (gồm `PackageEGateSafetyTest` mức 50.000đ).
- Double request / replay: webhook mismatch bị từ chối nhiều lần vẫn không đổi trạng thái; confirm tay chỉ mở một lần.

---

## Task 1 — Regression tests cho admin override (RED)

**Files:**
- Create: `kiosk_rental/tests/Feature/ServiceFeeStateConsistencyTest.php`

**Interfaces:** dùng helper pattern hiện có (`RefreshDatabase`, `Cache::flush()`, `actingAs()`, `postJson('/admin/gate-monitor/payment/confirm', ...)`; seed `ServiceFeeRateSeeder`; tạo xe `service_fee_mode=tariff`, `tariff_class=taxi`, `seat_count=5`; tạo `VehicleEntryExit` `exit_time=null`, `payment_status='pending'`, `fusion_status='verified'`). Có thể copy helper admin/vehicle/session từ `PackageEGateSafetyTest` / `ServiceFeeGateIntegrationTest`.

- [x] **Step 1.1:** Tạo class `ServiceFeeStateConsistencyTest extends TestCase`, `use RefreshDatabase`; `setUp()`: `Cache::flush()`, `config(['gate.service_fee_tariff_enabled' => true])`, `$this->seed(ServiceFeeRateSeeder::class)`; tạo 1 `ParkingRate` cho `car`/`under_1h` với `fee_amount=99999` để phân biệt đường legacy.
- [x] **Step 1.2:** Viết test `test_admin_override_tariff_vehicle_quotes_new_service_fee()`:
  - Gửi POST với admin tới `/admin/gate-monitor/payment/confirm`: `session_id`, `payment_method='cash'`, `admin_override_open_session=true`, `override_reason='Camera không ghi nhận giờ ra'`.
  - Assert 200; DB: `parking_fee=5000`, `service_fee_status='chargeable'`, `tariff_class='taxi'`, `payment_status='paid'`, `transaction_ref` bắt đầu `CASH_`.
  - Assert KHÔNG phải 99999/50000 (nếu dùng đường legacy).
- [x] **Step 1.3:** Viết test `test_admin_override_contract_mode_stays_pending_and_does_not_open()`:
  - Vehicle `service_fee_mode=contract`, session no entry/exit như trên; POST admin override cash.
  - Assert 422; `parking_fee=0`, `service_fee_status='contract_manual'`, `payment_status='pending'`, `paid_at=null`, `Cache::get('manual_barrier:out') === null`.
- [x] **Step 1.4:** Viết test `test_admin_override_missing_rate_returns_422_not_legacy_price()`: xe `tariff`/`taxi` nhưng xoá `service_fee_rates` code `taxi` sau seed; POST → 422; assert `service_fee_status='error'`, chưa paid, không mở barie.
- [x] **Step 1.5:** Chạy `cd kiosk_rental && php artisan test --filter=ServiceFeeStateConsistencyTest` → xác nhận các test admin override FAIL đúng lý do (hiện dùng `ParkingFeeCalculator`/không chặn contract).

## Task 2 — Sửa admin override dùng ServiceFeeCalculator (GREEN)

**Files:**
- Modify: `kiosk_rental/app/Http/Controllers/Admin/GateMonitorController.php` (nhánh `admin_override_open_session` trong `confirmPayment`, khoảng dòng 310–360).

**Interfaces:** khi `admin_override_open_session` và `exit_time===null`: tính `$exitTime=now()`, `$durationMinutes`; nếu `config('gate.service_fee_tariff_enabled', true)` → gọi `app(ServiceFeeCalculator::class)->quote($locked->vehicle, $exitTime)` để kiểm tra trước khi ghi gì.

- [x] **Step 2.1:** Nếu quote trả `contract_manual` hoặc `error` → trả mảng lỗi 422 (`error_status`), message rõ “xe thuộc hợp đồng riêng/cần trực ban xử lý” hoặc “thiếu cấu hình giá”; return trước khi ghi `exit_time`, trước khi tạo audit payment và trước khi gọi trigger barrier.
- [x] **Step 2.2:** Nếu `quote['status']==='exempt'` và `payment_method !== 'exempt'` → 422 “xe thuộc diện miễn, dùng payment_method=exempt”; nếu đủ điều kiện, cho đi tiếp luồng hiện có.
- [x] **Step 2.3:** Gọi `ServiceFeeCalculator::applyQuoteToSession($locked, $locked->vehicle, $exitTime)` (sau khi set `exit_time`, `duration_minutes`) để ghi snapshot `service_fee_status`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`; đặt `$fee` = quote amount khi `chargeable`, ngược lại 0.
- [x] **Step 2.4:** Giữ nhánh `else` cũ (dùng `ParkingFeeCalculator`) khi cờ tắt; không xoá import cũ nếu còn dùng.
- [x] **Step 2.5:** Chạy `php artisan test --filter=ServiceFeeStateConsistencyTest` → 3 test admin override PASS. Sau đó chạy `php artisan test tests/Feature/PackageEGateSafetyTest.php tests/Feature/GateMonitorTest.php` → toàn bộ PASS (cờ tắt legacy).

## Task 3 — GateDeductionService không được biến contract/error thành free pass

**Files:**
- Modify: `kiosk_rental/app/Services/GateDeductionService.php` (`processExitDeduction`, khoảng dòng 21–54).
- Test: thêm vào `ServiceFeeStateConsistencyTest`.

- [x] **Step 3.1:** Viết test `test_gate_deduction_service_refuses_contract_manual_session()`: session `parking_fee=0`, `service_fee_status='contract_manual'`, `payment_status='pending'`, exit_time có; gọi `app(GateDeductionService::class)->processExitDeduction($session, $vehicle)`.
  - Assert `success === false`, `code === 'SERVICE_FEE_MANUAL_REVIEW'`, `payment_status` vẫn pending, `paid_at` null, `Cache::get('manual_barrier:out') === null`.
- [x] **Step 3.2:** Viết test `test_gate_deduction_service_still_treats_exempt_status_as_free()`: session `service_fee_status='exempt'`, `parking_fee=0`, `payment_status='pending'` → vẫn free pass + mở (hành vi cũ hợp lệ).
- [x] **Step 3.3:** Chạy test → thấy RED (hiện code set paid/exempt + triggerAutoOpen cho fee<=0).
- [x] **Step 3.4:** Thêm guard ngay sau `$fee = (float) ($session->parking_fee ?? 0);` (trước nhánh `if ($fee <= 0)`): nếu `config('gate.service_fee_tariff_enabled', true)` và `in_array($session->service_fee_status, ['contract_manual','error'], true)` → return `['success'=>false,'code'=>'SERVICE_FEE_MANUAL_REVIEW','message'=>'Phiên cần trực ban xử lý theo hợp đồng/ cấu hình giá; không tự mở cổng.']`.
- [x] **Step 3.5:** Chạy lại filter → xanh; chạy `php artisan test tests/Feature/GateMonitorTest.php` để chắc không hồi quy.

## Task 4 — Phiên mismatch (không có lượt vào) phải chờ trực ban

**Files:**
- Modify: `kiosk_rental/app/Services/GateMonitorService.php` (khối tạo VietQR trong `getLaneData`, khoảng dòng 388–391; return payload).
- Modify: `kiosk_rental/app/Http/Controllers/Api/PaymentWebhookController.php` (`handlePassagePayment`, sau khi tìm thấy session & check paid, khoảng dòng 918–968).
- Test: thêm vào `ServiceFeeStateConsistencyTest`.

**Hành vi phải đạt:**
- Session có `mismatch_reason` khác rỗng ⇒ `getLaneData('out')['vietqr'] === null`; `requires_manual_review === true`; không tự động mở.
- Webhook POST `BXH <plate> S<session_id>` (đã ký hợp lệ theo pattern `GateExitP0bSafetyTest`) → HTTP 409, `success=false`; session vẫn `pending`; `manual_barrier:out` null; không đổi `paid_at`.
- Nhân viên/admin gọi `POST /admin/gate-monitor/payment/confirm` với method `cash` sau khi đối chiếu → 200, `payment_status='paid'`, `manual_barrier:out==='open'` (driver cache trong test), AuditLog `payment_confirm` được ghi.

- [x] **Step 4.1:** Viết 3 test trên (`test_no_entry_mismatch_session_hides_vietqr_until_manual_review`, `test_vietqr_webhook_rejects_mismatch_session_and_does_not_open_out_barrier`, `test_staff_confirm_payment_resolves_mismatch_session_after_review`). Setup session: `plate_number`, `plate_normalized`, `exit_time=now()`, `parking_fee=15000`, `payment_status='pending'`, `fusion_status='camera_only'`, `mismatch_reason='Không tìm thấy sự kiện VÀO tương ứng'`; tạo `VehicleEvent` mới nhất gate_type `out` để `getLaneData` tìm thấy; dùng webhook header `X-Webhook-Secret` theo pattern hiện có.
- [x] **Step 4.2:** Chạy 3 test → RED: hiện `getLaneData` vẫn sinh VietQR và webhook vẫn cho paid + mở barie.
- [x] **Step 4.3:** Sửa điều kiện tạo QR: thêm `&& blank($session->mismatch_reason)`; thêm field `'requires_manual_review' => $session ? filled($session->mismatch_reason) : false` vào payload; thêm message cảnh báo nếu cần (không đổi key cũ).
- [x] **Step 4.4:** Trong `handlePassagePayment`, sau bước check `payment_status === 'paid'` và trước `expectedFee`/cập nhật `paid`: nếu `filled($session->mismatch_reason)` → Log::warning + `response()->json(['success'=>false,'message'=>'Phiên có cảnh báo mismatch/không có lượt vào — cần trực ban đối chiếu trước khi thanh toán.','data'=>['session_id'=>$session->id,'reason'=>'mismatch_requires_manual_review']],409)`. Không ghi `paid_at`, không gọi barrier.
- [x] **Step 4.5:** Chạy filter → xanh. Chạy lại `php artisan test tests/Feature/GateExitP0bSafetyTest.php tests/Feature/BankingWebhookTest.php tests/Feature/GateMonitorTest.php` → toàn bộ xanh.

## Task 5 — Đối chiếu tài liệu & tổng kiểm chứng

**Files:**
- Modify: `ARCHITECTURE.md` (mục 7 Quy tắc Nghiệp vụ Cốt lõi): thêm 3 gạch đầu dòng khớp mã P0 (admin override dùng ServiceFeeCalculator; GateDeductionService guard; mismatch manual-review không QR/webhook).
- Modify: đánh dấu checkbox trong plan này; không sửa `docs/reports/PROJECT_FACTS.md` bằng tay.

- [x] **Step 5.1:** Chạy `cd kiosk_rental && php artisan test tests/Feature/ServiceFeeStateConsistencyTest.php tests/Feature/ServiceFeeGateIntegrationTest.php tests/Feature/ServiceFeeCalculatorTest.php tests/Feature/PackageEGateSafetyTest.php tests/Feature/GateMonitorTest.php tests/Feature/GateExitP0bSafetyTest.php tests/Feature/OfflineGateResilienceTest.php tests/Feature/CameraEventApiTest.php tests/Feature/RfidEventApiTest.php` → tất cả PASS; ghi log kết quả vào báo cáo cuối đợt.
- [x] **Step 5.2:** Chạy `cd kiosk_rental && ./vendor/bin/pint --test` (hoặc tối thiểu các file vừa sửa) → PASS (nếu lỗi format do file cũ, ghi nhận riêng, không sửa toàn repo).
- [x] **Step 5.3:** Chạy `php artisan test` toàn bộ backend → PASS; nếu có test cũ fail do thay đổi hành vi, xuất evidence và dừng lại báo cáo chủ dự án thay vì sửa test mù quáng.
- [x] **Step 5.4:** Rà `git diff --stat` và `git diff` cho các file P0; xác nhận không stage các thay đổi ngoài phạm vi.
- [x] **Step 5.5:** Ghi báo cáo kết quả P0 (file, test, kết quả, rủi ro còn lại) rồi mới chuyển P1.

## Ngoài phạm vi P0

- Không sửa whitelist offline, dead-letter, overpayment/refund (đó là P1).
- Không sửa schema/API contract; không thêm route mới.
- Không sửa tài liệu luận văn (việc báo cáo làm sau cùng).

