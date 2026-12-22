# Báo cáo hoàn thành Phase 1 — Phân quyền & đường tiền (G1)

**Ngày:** 2026-12-22 · **Người thực hiện:** root agent (Tech Lead) + 5 teammate chuyên trách + 1 reviewer độc lập.
**Yêu cầu:** [2026-12-22-phase1-rbac-money-path-requirements.md](../specs/2026-12-22-phase1-rbac-money-path-requirements.md) · [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 1.
**Baseline vào phase:** root `371b750` (code `87ebe7d`), submodule `kiosk_rental@8cb07c1`.
**Kết luận Gate G1:** **ĐẠT** — không còn bypass đường tiền đã biết; full backend **764 passed / 6795 assertions**, exit 0, không skip mới; Pint 52/52 file PASS; independent review findings đã xử lý.

---

## 1. Tóm tắt điều hành

| Hạng mục | Kết quả |
|---|---|
| P1-0.1 (C-01) UtilityBillingService + chặn staff meter reset | **XONG** — service dùng chung web/mobile; reset/max admin-only; validate max/lý do/contract active/month; lock+transaction; audit; initial old_index admin-only |
| P1-0.2 (C-02) Chặn staff collectFine & sửa fine_amount | **XONG** — Policy+route admin-only; mobile luôn catalog; web staff override 403; chặn payment kỳ phạt web+API; sửa test khoá sai |
| P1-0.3 (C-03) Workflow topup `review` | **XONG** — lệnh admin `kiosk:wallet-topup-review` list/credit/reject idempotent + audit (bắt buộc --actor); grace window IPN muộn |
| P1-0.4 (C-04) `kiosk:daily-audit` race | **XONG** — transaction+lock từng dòng, conditional update, không đè paid/cancelled, KioskStatusService |
| P1-0.5 Ownership Customer thống nhất | **XONG** — unique user_id + backfill; bỏ fallback email/phone (Merchant/CheckAccountStatus/Portal); link khi admin tạo user; feedback ownership |
| P1-0.6 IPN inbox & sổ phụ | **XONG** — inbox `payment_ipn_events` trước phân nhánh; parser UB/HD/BB; IPN 2 violation → ledger+exception+audit; doanh thu không trùng + tách overpayment |
| P1-0.7 Offline exempt + storeUtilityBill race | **XONG** — STATUS_EXEMPT → exempted, không trừ ví; contract_covered đủ exit fields; storeUtilityBill dùng service chung |
| P1-0.8 RBAC capability & site | **XONG** — capability khớp middleware; admin no-profile 404; ContractPolicy/KioskPolicy update + create admin-only; single-site guard |
| P1-0.9 Ma trận quyền × endpoint | **XONG** — 89 test mới; `logs/checkpoint/p1/rbac_matrix.txt` |

**Số liệu:** 53 file submodule thay đổi (37 modified + 16 new), tracked +2.471/−1.388 dòng; **+89 test** (675 → **764 passed**, 5.934 → **6.795 assertions**); thời gian chạy 57,54s.

---

## 2. Kết quả chi tiết

### P1-0.1 + P1-0.7 — UtilityBillingService dùng chung (C-01)

- **Mới** `app/Services/UtilityBillingService.php` — đường ghi hóa đơn điện nước duy nhất cho Web `Admin\UtilityBillController::store` và Mobile `Api\StaffMobileController::storeUtilityBill`.
- `is_meter_reset=true` chỉ admin (non-admin → **403**); non-admin gửi `electricity_max_index`/`water_max_index` (kể cả khi reset=false) → **403** (raw request ở controller + guard trong service; admin max khi reset=false bị bỏ qua). Blade `create.blade.php` disable 2 input max khi chưa tích reset.
- Reset: lý do `notes` ≥ 5 ký tự; `max_index` > old và ≤ 999.999 cho cả điện & nước; usage `(max − old) + new`; audit `utility_meter_reset` đầy đủ user/bill/contract/month/reason/old/new/max.
- **Kỳ đầu tiên (review M2):** chưa có lastBill — staff gửi old_index > 0 → **403**; admin được khai báo chỉ số cũ ban đầu + audit `utility_initial_index_set`. Validate old_index ≤ 999.999. Mobile nhận rule old_index để service kiểm (client cũ không gửi field này).
- Contract active được đọc lại + `lockForUpdate`; `billing_month` **required** `Y-m`; unique `(contract_id,billing_month)`; old index lấy từ last bill (bỏ cancelled) không tin client; rate theo `recorded_date` + custom rate; `UB-...` sinh trong lock + retry 5 lần; idempotency replay 200.
- Test: `UtilityBillingServiceTest` **11**, `StaffMobileUtilityBillingHardeningTest` **14** (+1 test M2 mỗi file).

### P1-0.2 — Chặn staff collectFine & fine_amount (C-02)

- `app/Policies/KioskViolationPolicy.php` (mới): `collectFine()` chỉ `role==='admin'`; controller `authorize('collect-fine', $violation)` (defense-in-depth) + route `admin.violations.collect_fine` chuyển sang group `role:admin`.
- `KioskViolationController::store`: staff gửi fine khác `catalog.base_fine` → **403** trước upload/DB; admin override giữ nguyên + audit `violation_fine_override`.
- `StaffMobileController::storeViolation`: luôn `catalog.base_fine`, bỏ qua `fine_amount` client.
- `PaymentController` (web: showPaymentForm + processPayment) và `Api\PaymentController::store`: non-admin với kỳ phạt (`kiosk_violation_id` hoặc notes `BB-`/`BBVP-`) → **403** (kiểm trước + sau lockForUpdate); admin vẫn được phép; staff vẫn thanh toán kỳ thuê thường.
- UI: ẩn form collect-fine với staff trong `admin/violations/show.blade.php`.
- Test: `FineCollectionRbacTest` **9**; sửa `PackageAPaymentCoreTest` (staff collectFine/override → 403; admin flows giữ nguyên) — 17 passed.

### P1-0.3 — Workflow xử lý topup `review` (C-03)

- Lệnh admin `php artisan kiosk:wallet-topup-review --list [--json]`; `--credit=<order id|topup_code|event:<id>|transaction_id> [--actor=email-admin] [--note=...]`; `--reject=<...> --reason=... --actor=...`. Hỗ trợ order `review/expired` và `bank_ipn_events` `review` (kể cả order đã paid + IPN lần 2). **Bắt buộc `--actor`** cho credit/reject (audit truy được admin cụ thể).
- `creditReview()`: cộng đúng amount đã xác thực, một lần (idempotent theo order/event; wallet transaction reference duy nhất), audit. `rejectReview()`: đánh dấu order/event `rejected`, audit, không cộng ví; idempotent.
- Grace window: `config('bank.wallet_topup_grace_seconds')` (env `WALLET_TOPUP_GRACE_SECONDS`, mặc định 300); IPN sau `expires_at` nhưng trong grace được settle; ngoài grace → review. Đã bổ sung 2 biến mẫu vào `.env.example`.
- Test: `TopupReviewWorkflowTest` **9**; cập nhật `VetcWalletTopupFlowTest` (expiry test dùng thời điểm ngoài grace).

### P1-0.4 — `kiosk:daily-audit` chịu race (C-04)

- Bỏ 1 transaction toàn lô → từng bản ghi `DB::transaction` + `lockForUpdate()` + đọc lại trạng thái; conditional update chỉ từ tập trạng thái nguồn hợp lệ → không đè `paid`/`cancelled`.
- Hợp đồng hết hạn: cập nhật `expired`, kiosk về `available` qua `KioskStatusService::transitionStatus` (actor admin/system) khi không còn hợp đồng active khác; notification chỉ khi transition; dry-run không mutate; lỗi 1 dòng rollback riêng dòng đó, tiếp tục các dòng khác; stats đếm đúng.
- Test: `DailyAuditRaceTest` **10** (paid race, cancelled race, partial, duplicate notification, error isolation, dry-run…); `DailySystemAuditTest` 3/3 PASS.
- Ghi chú: schedule `partial` vẫn giữ `partial` + vẫn phát cảnh báo overdue — hành vi cũ được test hiện hữu khoá. Notification 'upcoming' lặp mỗi lần chạy 7 ngày: pre-existing, ghi residual.

### P1-0.5 — Ownership Customer thống nhất

- Migration `2026_12_22_000020_add_unique_user_id_to_customers_table.php`: unique nullable `customers.user_id`; backfill user role=customer ↔ customer chưa link theo email/phone chuẩn hoá, chỉ khi 1-1 duy nhất; không ghi đè link; guard fail-closed nếu trùng; `down()` drop index.
- `MerchantMobileController::resolveCustomer` chỉ dùng `$user->customerProfile` (bỏ email/phone + admin→customer đầu tiên); toàn bộ `/merchant/*` trả 404 nếu chưa có hồ sơ; ownership luôn enforce (kể cả admin có profile).
- `CheckAccountStatus` và `PortalController::myViolations` bỏ fallback email/phone; feedback ownership dùng customer liên kết user_id.
- Admin tạo user role `customer` (`UserController::store`): link Customer khớp duy nhất; audit `customer_profile_linked` / `customer_profile_link_skipped`.
- Test: `CustomerOwnershipHardeningTest` **13** (backfill, unique, trùng email/phone, admin-created feedback, ...).

### P1-0.6 — IPN inbox & sổ phụ

- Bảng mới `payment_ipn_events` (+ model `PaymentIpnEvent`): lưu mọi IPN đã xác thực **trước** khi phân nhánh (`transaction_id` unique, content, amount, kind, status, response, raw, duplicate_hits…); replay cùng transaction_id không tạo trùng.
- Parser merchant chặt: chỉ nhận `UB-YYYYMM-NNN`, `HD-...-K<n>`, `BB-…`/`BBVP-…`; content `BXH DN` không khớp → inbox `unmatched` + 422 (không lấy token cuối kiểu `TIEN`).
- IPN thứ 2 cho violation đã `paid`: tạo `PaymentTransaction` (marker `[DUPLICATE_PAYMENT]`, không cộng doanh thu) + `GatePaymentException` `duplicate_payment` + audit `violation_duplicate_payment`; giữ HTTP 200 + `action=idempotent_duplicate` + `duplicate=true` để tương thích.
- `RevenueReportingService::violationCollectionRows` chuyển sang ledger thực (PaymentTransaction); bỏ đếm trùng theo `resolved_at` OR `updated_at`; thêm `violation_overpayment` / `overpayment_total` tách khỏi doanh thu.
- Test: `IpnInboxAndRevenueTest` **8**; cập nhật `P2FinancialAndMobileApiTest` (ref `UB-202612-001`), `DatabaseQueryHardeningTest` (kỳ vọng doanh thu theo ledger).

### P1-0.7 — Offline exempt

- `OfflineGateSyncService`: thêm nhánh `ServiceFeeCalculator::STATUS_EXEMPT` → `payment_status='exempted'`, `payment_method='exempt'`, `paid_at`, exit_time/exit_event_id/duration_minutes, `parking_fee=0`, không trừ ví; `STATUS_CONTRACT_COVERED` giữ `payment_method='contract'`, đủ exit fields; chargeable/contract_manual giữ nguyên.
- Test: `OfflineExemptSyncTest` **5** (mode exempt, monthly pass, contract_covered, chargeable, contract_manual).

### P1-0.8 — RBAC capability & site

- `AuthController::buildCapabilities`: `can_access_merchant` = `in_array(role, ['customer','admin'])` — khớp middleware `role:customer,admin` (bỏ `|| hasCustomerProfile`).
- `ContractPolicy::update` + `KioskPolicy::update` chỉ admin (staff 403 với update/terminate/cancel/renew/deposit & sửa giá kiosk); `Admin\UtilityRateController::store` vốn đã inline 403; GET view giá vẫn cho staff.
- **Review M1:** `ContractPolicy::create` + `KioskPolicy::create` chỉ admin; `Api\ContractController::store` gọi authorize — staff không còn tạo được contract/kiosk với giá tuỳ ý (web + API 403); admin vẫn tạo được.
- Single-site guard: `EnsureSingleSite` (alias `single.site`, global) — `X-Site-Code`/`site_code` khác `gate.default_site_code` (config mới trong `config/gate.php`, default `BXH-HUE-01`, env `GATE_DEFAULT_SITE_CODE`) → **403 SITE_SCOPE_UNSUPPORTED**; không khai báo giữ nguyên. **Không hỗ trợ đa bến** — xem [p1-single-site-limitation.md](../../architecture/p1-single-site-limitation.md).
- Test: `RbacCapabilitySiteTest` **10**; sửa `UserActionTrackingTest` (staff update contract nay 403 → admin2; staff tạo contract → 403), `P2FinancialAndMobileApiTest` (ownership), `RoleAccessControlTest` (staff không tạo kiosk).

### P1-0.9 — Ma trận quyền × endpoint

- **89 test mới** trải 9 file: `UtilityBillingServiceTest` (11), `StaffMobileUtilityBillingHardeningTest` (14), `FineCollectionRbacTest` (9), `TopupReviewWorkflowTest` (9), `IpnInboxAndRevenueTest` (8), `DailyAuditRaceTest` (10), `OfflineExemptSyncTest` (5), `CustomerOwnershipHardeningTest` (13), `RbacCapabilitySiteTest` (10) — chi tiết trong `logs/checkpoint/p1/rbac_matrix.txt`.
- Phủ: staff 403 (collectFine, meter reset, max_index/fine override, payment kỳ phạt, tạo/sửa contract, tạo/sửa giá kiosk, utility rate); admin được phép; customer ownership; cross-site 403; capability.

---

## 2b. Independent review (p1-reviewer) — 3 Major + 3 Minor

| ID | Phát hiện | Xử lý |
|---|---|---|
| M1 | staff tạo contract/kiosk với giá tuỳ ý (`create` mở; API store thiếu authorize) | Policy create admin-only + API authorize; test cũ chuyển admin; thêm 2 test ở `RbacCapabilitySiteTest` |
| M2 | hóa đơn đầu tiên: staff tự đặt `old_index` → zero usage | staff old_index>0 khi chưa có lastBill → 403; admin allowed + audit `utility_initial_index_set`; validate ≤999999; mobile nhận rule old_index; 2 test mới |
| M3 | staff gửi `max_index` khi reset=false bị bỏ qua (201) thay vì 403 | controller web+mobile kiểm raw request → 403; service defense-in-depth; 2 test `...is_ignored...` đổi thành `...is_forbidden...` |
| m1 | review command không bắt buộc `--actor` | credit/reject thiếu --actor → FAILURE; test no-op credit bổ sung --actor |
| m2 | `config('gate.default_site_code')` chưa tồn tại | thêm key vào `config/gate.php` + `.env.example` |
| m3 | notification 'upcoming' lặp mỗi lần chạy trong 7 ngày | ghi nhận residual (pre-existing) |

Chi tiết: `logs/checkpoint/p1/review_report.md`. Sau khi sửa: full suite **764 passed** (6795 assertions), Pint PASS, `git diff --check` exit 0.

---

## 3. Bằng chứng kiểm thử (đỏ → xanh)

| Nhóm | RED (trước) | GREEN (sau) | Log |
|---|---|---|---|
| Utility/mobile | 18 failed / 5 passed (59 assertions) | 23 passed (163 assertions) → sau review-fix 25 test | `utility_red.log` → `utility_green.log` |
| Fines | FineCollectionRbac 7 failed/2 passed; PackageAPaymentCore 2 failed/15 passed | 9 passed (112); 17 passed (259) | `fines_red.log` → `fines_green.log` |
| Topup | 8 failed / 1 passed | 9 passed (117) | `topup_red.log` → `topup_green.log` |
| IPN/revenue | 8 failed | 8 passed (149) | `ipn_red.log` → `ipn_green.log` |
| Audit race | 7 failed / 3 passed (46) | 10 passed (59) | `audit_red.log` → `audit_green.log` |
| Offline exempt | 2 failed / 3 passed (38) | 5 passed (60) | `offline_red.log` → `offline_green.log` |
| Ownership | 12 failed (25) | 13 passed (104) | `ownership_red.log` → `ownership_green.log` |
| RBAC/site | 7 failed / 1 passed (22) | 8 passed (56) → sau review-fix 10 test | `rbac_red.log` → `rbac_green.log` |

**Full integration:** `cd kiosk_rental; php artisan test` → **764 passed / 6.795 assertions, 57,54s, exit 0** (`logs/checkpoint/p1/full_backend_final.log`); assertion count dao động nhẹ 6795–6803 giữa các lần chạy do test động, case count 764 ổn định.
**Filter G1:** `--filter=UtilityBillTest` → 11 passed/31 assertions; `--filter=PackageAPaymentCoreTest` → 17 passed/259 assertions.
**Pint:** `./vendor/bin/pint --test` 52 file đã đổi → PASS 52/52. **`git diff --check`** → exit 0.
**Ownership grep:** 0 match `where('email')` / `where('phone')` trong `MerchantMobileController`, `CheckAccountStatus`, `PortalController` (các match còn lại chỉ là filter tìm kiếm UI, không phải ownership).

---

## 4. Quyết định & thay đổi hành vi có chủ đích

1. Non-admin gửi `is_meter_reset=true` HOẶC `max_index` (kể cả reset=false) → **403**; admin max khi reset=false bị bỏ qua. Blade disable input max khi chưa tích reset.
2. Kỳ hóa đơn **đầu tiên**: staff không được gửi old_index > 0 (→403); admin được + audit `utility_initial_index_set`. Sau kỳ đầu, old_index luôn lấy từ lastBill (bỏ cancelled).
3. Staff gửi `fine_amount` khác catalog ở web → **403** (trước đây âm thầm dùng catalog — đã sửa test cũ); admin override vẫn được + audit.
4. Non-admin thanh toán kỳ phạt qua PaymentController web/API → **403** (trước đây staff được); `showPaymentForm` cũng chặn.
5. Staff không còn tạo/ sửa contract hay tạo kiosk (web + API 403) — giá/điều khoản do admin quyết; staff vẫn xem & xử lý rental request/booking.
6. Grace window IPN muộn mặc định 300s → test expiry cũ phải đặt ngoài grace.
7. Parser merchant chặt: `DN-...` legacy fixture chuyển sang `UB-...`; content `BXH DN` không khớp prefix → 422 `unmatched` + inbox.
8. Doanh thu phạt theo ledger giao dịch; bỏ đếm theo `updated_at` → cập nhật `DatabaseQueryHardeningTest` (Dec 750.000 → 620.000; Nov 130.000).
9. Ownership: bỏ fallback email/phone; admin không có customerProfile → **404** ở `/merchant/*`; admin có profile bị scope theo hồ sơ mình.
10. `kiosk:wallet-topup-review` credit/reject bắt buộc `--actor`; `GATE_DEFAULT_SITE_CODE` cấu hình được.
11. Pint auto-fix reflow vài file cũ (style noise) — không đổi logic.

---

## 5. Hạn chế & rủi ro tồn dư

- **Single-site only** — chưa hỗ trợ đa bến; guard chỉ từ chối khai báo site lạ (403), không cô lập dữ liệu theo site. Thiết kế ở Phase 3.
- **Partial schedule** vẫn giữ `partial` + vẫn cảnh báo overdue (hợp đồng cũ, test hiện hữu khoá).
- Notification 'upcoming' (7 ngày) vẫn phát lặp mỗi lần chạy — pre-existing, ngoài transition.
- Migration `2026_12_22_000020` fail-closed nếu DB production còn `customers.user_id` trùng (không tự unlink). Dữ liệu local: 6 customers, 1 linked, 0 trùng.
- IPN 2 violation giữ HTTP 200 + `action=idempotent_duplicate` (tương thích cũ) + `duplicate=true` + PaymentTransaction/GatePaymentException/audit mới.
- Chưa chạy lại `generate_report.ps1 -RunTests` để chốt facts mới (Phase 3/QA); `PROJECT_FACTS.md` vẫn là số baseline 12-22 (675/5930). Số đo Phase 1 ghi trong báo cáo này.
- Archify/API contract/docs đồng bộ sâu cho thay đổi Phase 1: chưa tạo sơ đồ mới (chỉ có `p1-single-site-limitation.md`); cần cập nhật ở Phase 3/6 nếu muốn tài liệu kiến trúc khớp.
- Staff vẫn tạo được `booking_request` / rental request (đơn thuê) — bình thường; contract chỉ admin chốt.

---

## 6. Đối chiếu Gate G1

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Không còn bypass đường tiền | PASS | test hồi quy đỏ→xanh C-01→C-04 + review fixes (M1/M2/M3) |
| Full backend xanh | PASS | 764 passed / 6795 assertions, exit 0, không skip mới (`full_backend_final.log`) |
| Không phá web | PASS | UtilityBillTest 11 passed; PackageAPaymentCoreTest 17 passed; pint 52/52 PASS |
| Không còn fallback ownership | PASS | grep 0 match ownership; CustomerOwnershipHardeningTest 13 passed |
| Sổ tiền khớp | PASS | topup review credit once; daily audit race; revenue không trùng; overpayment tách |
| RBAC & site | PASS | RbacCapabilitySiteTest 10, rbac_matrix.txt |
| Sổ evidence | PASS | logs/checkpoint/p1/ + plan updated + báo cáo này |

## 7. Bước tiếp theo

- G1 đạt → được phép sang **Phase 2 (An toàn cổng, offline & AI, C-05→C-14)**.
- Ghi nhận residual: single-site, partial warning, upcoming notification repeat, facts chưa regenerate, archify/doc sync.
