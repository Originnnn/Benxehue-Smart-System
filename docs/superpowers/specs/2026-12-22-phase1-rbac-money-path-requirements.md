# Yêu cầu Phase 1 — Phân quyền & đường tiền (G1)

> **Nguồn:** [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 1 (P1-0.1 → P1-0.9) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) C-01→C-04 + Important 3.1 · [Phase 0 delivery](2026-12-22-phase0-delivery.md).
> **Baseline:** root `371b750` (code `87ebe7d`), submodule `kiosk_rental@8cb07c1` — working tree sạch.
> **Vai trò:** Tech Lead + góc nhìn Security/RBAC + Fintech/Accounting + QA (expert review).
> **Trạng thái:** APPROVED để thực thi Phase 1 (yêu cầu trực tiếp của chủ dự án: hoàn thành Phase 1).
> **Kết quả 2026-12-22:** **G1 ĐẠT** — 764 passed / 6795 assertions; Pint 52/52; review độc lập 3 Major đã xử lý. Xem [báo cáo delivery](../reports/2026-12-22-phase1-delivery.md).

## 0. Vì sao Phase 1 là blocker go-live

Audit 12-22 kết luận **GO-LIVE ĐỎ** vì còn đường cho staff/customer tự quyết số tiền: staff mobile bật
quay vòng công tơ và tiêm `max_index`; staff thu tiền phạt / sửa `fine_amount`; tiền nạp ví rơi vào
`review` không có lối xử lý; `kiosk:daily-audit` đọc-rồi-ghi đè giao dịch vừa thu. G0 đã đạt (baseline
tái lập, CI xanh) nên đây là phase P0 kế tiếp: **không còn bypass đường tiền trước khi sửa tiếp**.

Mục tiêu phát biểu được: *với bất kỳ endpoint nào, số tiền/trạng thái tài chính chỉ được quyết định bởi
nguồn sự thật phía server (bảng giá, catalog, kỳ hạn, ledger) và bởi đúng vai trò được phép; mọi ngoại lệ
đều có dấu vết audit; mọi thao tác tiền đều idempotent và chịu được race.*

## 1. Phạm vi

**Trong phạm vi:** toàn bộ Phase 1 — P1-0.1 → P1-0.9 và Gate G1. Chỉ sửa `kiosk_rental/` (code + migration + test)
và tài liệu/evidence. Không đổi API contract không tương thích; không thêm tính năng ngoài luồng sửa lỗi.
**Ngoài phạm vi:** Phase 2–7 (gate/HMAC/AI/mobile/UI/CI nâng cao/deploy).

## 2. Phân tích lỗ hổng hiện trạng (đã xác minh từ code)

| ID | Lỗ hổng (baseline) | Nguyên nhân gốc | Hướng sửa |
|---|---|---|---|
| C-01 | `Api\StaffMobileController::storeUtilityBill` nhận `is_meter_reset` + `electricity_max_index`/`water_max_index` từ client, không validate max, không check role, không check `contract->status`, không transaction/lock; `billing_month` nullable. Web `Admin\UtilityBillController::store` làm lại logic riêng. | Hai bản logic song song; mobile bản cũ thiếu toàn bộ guard. | Một `UtilityBillingService` dùng chung; reset/override admin-only; validate max ∈ (old, 999999]; lý do bắt buộc; audit `utility_meter_reset`; lock + transaction. |
| C-02 | `KioskViolationController::collectFine` nằm trong nhóm `role:admin,staff`; `PaymentController` (web + API) cho staff ghi nhận thanh toán kỳ phạt; `StaffMobileController::storeViolation` lấy `fine_amount` client gửi. | Thiếu Gate/Policy admin-only; thiếu chặn kỳ phạt ở đường payment; mobile không bắt buộc catalog. | Gate/Policy `collect-fine`; route admin-only; chặn staff ở PaymentController + Api\PaymentController nếu kỳ là phạt; mobile luôn `catalog.base_fine`; audit override; sửa test khoá hành vi sai. |
| C-03 | `WalletTopupService` đưa order/IPN vào `review` (expired, mismatch, IPN lần 2) nhưng không có màn/lệnh/admin action nào xử lý; không có grace window cho IPN muộn. | Thiếu workflow vận hành sau khi thêm topup order. | Lệnh admin liệt kê review (order + bank_ipn), action `ghi có bù` / `từ chối & hoàn`, audit + idempotent; grace window cấu hình; test. |
| C-04 | `DailySystemAuditCommand` `get()` rồi `update()` không lock/không điều kiện; có thể ghi đè `paid`/`cancelled`; kiosk cập nhật trực tiếp thay vì `KioskStatusService`. | Thiếu transaction/lock từng dòng và guard trạng thái nguồn. | Xử lý từng dòng trong transaction + lockForUpdate, conditional update chỉ từ trạng thái hợp lệ; dùng KioskStatusService; test race. |
| I-own | `MerchantMobileController::resolveCustomer` fallback `where('email')->first()` / `where('phone')->first()`; `CheckAccountStatus` lặp lại fallback; admin không có customerProfile bị fallback lấy customer đầu tiên; `customers.user_id` không unique; admin tạo user không link Customer. | Ownership dựa trên dữ liệu có thể trùng; user↔customer không ràng buộc. | `customers.user_id` unique + backfill/link; bỏ toàn bộ fallback; admin tạo user customer thì link; test trùng email/phone + feedback. |
| I-ipn | Webhook chỉ log các nhánh unmatched/underpaid/mismatch/duplicate; parser lấy token cuối có thể nhận `TIEN`; IPN lần 2 cho violation đã `paid` bị nuốt (không PaymentTransaction/GatePaymentException); báo cáo doanh thu phạt có thể đếm 2 kỳ qua `resolved_at`/`updated_at`; overpayment chưa tách. | Thiếu inbox chung + parser quá rộng; báo cáo đếm theo mốc thời gian không duy nhất. | Inbox IPN trước phân nhánh; parser theo prefix chuẩn; IPN 2 → PaymentTransaction + GatePaymentException + audit; doanh thu theo ledger, tách overpayment. |
| I-off | `OfflineGateSyncService` chỉ xử lý `contract_covered`, bỏ `STATUS_EXEMPT` (miễn phí/monthly pass) → phiên không đóng `exempted`; `storeUtilityBill` race (trong C-01). | Nhánh status mới của ServiceFeeCalculator chưa được offline sync phủ. | Thêm nhánh `STATUS_EXEMPT` → `payment_status='exempted'`, không trừ ví; `storeUtilityBill` vào service chung; test. |
| I-rbac | `can_access_merchant` = role customer/admin **hoặc** có customerProfile (lệch middleware role:customer,admin); staff sửa giá/điều khoản/terminate (ContractPolicy `update`, KioskPolicy `update`, utility rate) ; chưa có site boundary. | Capability khai báo sai; policy mở cho staff; chưa có khái niệm site. | Capability = điều kiện middleware; bỏ fallback admin; siết ContractPolicy/KioskPolicy/UtilityRate; guard single-site (từ chối site_code lạ 403) + ghi rõ không hỗ trợ đa bến; test cross-site 403. |
| QA | Chưa có ma trận quyền × endpoint; test `PackageAPaymentCoreTest:684-716` đang khoá hành vi staff collectFine thành công. | Thiếu test hồi quy theo vai trò. | Bộ test ma trận + sửa test sai; test names + evidence. |

## 3. Yêu cầu chức năng (FR)

### FR-P1-01 — UtilityBillingService dùng chung (C-01, P1-0.1 + P1-0.7)
- **FR-01.1:** Tạo `App\Services\UtilityBillingService` là **nơi duy nhất** tính & tạo hóa đơn điện nước cho cả Web (`Admin\UtilityBillController::store`) và Mobile (`Api\StaffMobileController::storeUtilityBill`).
- **FR-01.2:** `is_meter_reset` / `electricity_max_index` / `water_max_index` chỉ admin được dùng. Staff gửi `is_meter_reset=true` hoặc max_index (override) → **403** (mobile JSON; web abort 403), không được âm thầm bỏ qua.
- **FR-01.3:** Khi `is_meter_reset=true`: bắt buộc lý do (`notes` ≥ 5 ký tự) cho cả hai đầu; `max_index` > chỉ số cũ và ≤ 999.999 (cả điện, nước); công thức usage `(max − old) + new`; ghi audit `utility_meter_reset` (user, bill, contract, month, old/new/max, reason).
- **FR-01.4:** Mọi đường tạo bill: contract phải `active` (đọc lại trong transaction + `lockForUpdate`); `billing_month` **required** `date_format:Y-m`; unique `(contract_id, billing_month)`; last bill lấy theo `billing_month/id` dưới lock, bỏ `cancelled`; không tin `electricity_old_index` client khi đã có last bill.
- **FR-01.5:** Sinh `UB-...` an toàn trong lock (không đụng số đã cấp), giữ `other_fee`, custom rate, real rate theo ngày ghi; giữ nguyên hành vi redirect/validation của web.
- **FR-01.6:** Mobile vẫn trả JSON 201/200 (idempotency replay), 422 lỗi validation; không lộ exception thô.

### FR-P1-02 — Chặn staff thu phạt & sửa `fine_amount` (C-02, P1-0.2)
- **FR-02.1:** `collectFine` là **admin-only**: route chuyển vào nhóm `role:admin`; Gate/Policy `collect-fine` kiểm role admin tại controller (phòng route bị đổi); staff (web/JSON) → 403.
- **FR-02.2:** `Api\StaffMobileController::storeViolation` **bỏ qua `fine_amount` client**; luôn dùng `violation_catalogs.base_fine`; schedule tiền phạt tạo theo catalog. Không chấp nhận override từ mobile.
- **FR-02.3:** Web `KioskViolationController::store`: admin override vẫn được phép + audit `violation_fine_override`; staff gửi fine khác catalog → 403 (hoặc ép catalog + ghi nhận; ưu tiên 403 rõ ràng).
- **FR-02.4:** `PaymentController::processPayment` (web) và `Api\PaymentController::store` chặn **non-admin** nếu `ContractPaymentSchedule` là kỳ phạt (`kiosk_violation_id` != null hoặc notes có `BB-`/`BBVP-`) → 403; admin vẫn được phép. `showPaymentForm` cũng không mở cho staff với kỳ phạt.
- **FR-02.5:** Sửa test `PackageAPaymentCoreTest` (nhánh staff collectFine) thành kỳ vọng 403; thêm test admin thu phạt thành công + idempotent; test staff bị 403 ở cả 3 đường (collectFine, web payment, api payment).

### FR-P1-03 — Workflow xử lý topup `review` (C-03, P1-0.3)
- **FR-03.1:** Có lệnh admin xem danh sách `wallet_topup_orders`/`bank_ipn_events` trạng thái `review` kèm lý do (expired, amount mismatch, IPN lần 2, order không tồn tại...). Tối thiểu Artisan command `kiosk:wallet-topup-review --list` (hoặc route admin tương đương) + JSON/text output.
- **FR-03.2:** Hành động admin: **ghi có bù** (credit đúng amount đã xác thực, một lần; tạo WalletTransaction + cập nhật order `paid`/event `processed`/audit) và **từ chối & hoàn** (đánh dấu order/event rejected + audit `wallet_topup_review_rejected`; không cộng ví). Cả hai idempotent (chạy lại không cộng hai lần) và có audit.
- **FR-03.3:** Grace window IPN muộn: config `bank.wallet_topup_grace_seconds` (mặc định 300); IPN đến sau `expires_at` nhưng trong grace (order chưa bị settle) → được settle bình thường thay vì review; ngoài grace vẫn review.
- **FR-03.4:** Test: list review; credit bù đúng 1 lần; reject; replay idempotent; grace window.

### FR-P1-04 — `kiosk:daily-audit` chịu race (C-04, P1-0.4)
- **FR-04.1:** Mỗi bản ghi (payment schedule / contract / violation / utility bill) được xử lý trong transaction riêng + `lockForUpdate()`, **đọc lại trạng thái** và chỉ update khi trạng thái còn thuộc tập nguồn hợp lệ (conditional update). Tuyệt đối không ghi đè `paid`/`cancelled` (và không đổi trạng thái khác ngoài dự kiến).
- **FR-04.2:** Hợp đồng hết hạn: khoá contract, kiểm `active`; cập nhật `expired`; kiosk về `available` qua `KioskStatusService::transitionStatus` (actor hệ thống), chỉ khi không còn hợp đồng active khác; `paid`/`cancelled` không bị đụng.
- **FR-04.3:** Notification chỉ gửi khi transition thực sự xảy ra; `--dry-run` vẫn không mutate; stats đếm đúng; lỗi 1 dòng không rollback cả lô (hoặc ghi log + tiếp tục).
- **FR-04.4:** Test: đặt schedule `paid` ngay trước bước update (mô phỏng race bằng hook/DB) → không bị đổi thành `overdue`; không có duplicate notification; existing DailySystemAuditTest vẫn xanh.

### FR-P1-05 — Ownership Customer thống nhất (P1-0.5)
- **FR-05.1:** Migration mới: unique index `customers.user_id` (nullable unique) + backfill liên kết `users.role=customer` ↔ `customers` còn `user_id NULL` theo email/phone chuẩn hoá (không ghi đè link đã có; xử lý trùng bằng cách chỉ link khi xác định duy nhất). Migration chạy được trên SQLite (test) và MySQL.
- **FR-05.2:** Khi admin tạo user role `customer` (web `UserController::store`; API nếu có), tìm Customer chưa link khớp email hoặc phone chuẩn hoá → set `user_id`; nếu không có → không tự tạo bừa (ghi audit).
- **FR-05.3:** `MerchantMobileController::resolveCustomer` chỉ dùng `user->customerProfile` (user_id), **bỏ** fallback email/phone và **bỏ** fallback admin→customer đầu tiên.
- **FR-05.4:** `CheckAccountStatus` chỉ dùng `user->customerProfile`; feedback ownership (Merchant + Admin KioskViolationController) dùng customer đã link qua user_id.
- **FR-05.5:** Test: user/customer trùng email/phone không lộ dữ liệu; admin tạo user customer → link đúng; feedback của user đó thành công; user khác 403.

### FR-P1-06 — IPN inbox & sổ phụ (P1-0.6)
- **FR-06.1:** Bảng inbox IPN mới (`payment_ipn_events`): lưu **mọi IPN đã xác thực** trước khi phân nhánh, với `transaction_id` unique, `content`, `amount`, `kind/detected_type`, `status` (received/matched/unmatched/review/duplicate...), `response_status`, `response_payload`, `raw_payload`, timestamps. Replay cùng transaction_id không tạo trùng.
- **FR-06.2:** Parser merchant chỉ nhận ref hợp lệ: `UB-YYYYMM-NNN`, `HD-YYYY-NNNN-K<n>`, `BB-...`/`BBVP-...`; **không** lấy token cuối chung chung (ví dụ `TIEN`). Content có `BXH DN` nhưng không khớp → ghi inbox `unmatched`, 422.
- **FR-06.3:** IPN thứ 2 (transaction_id mới) cho violation đã `paid`: tạo `PaymentTransaction` (ghi rõ duplicate/overpayment, gắn `kiosk_violation_id`), tạo `GatePaymentException` type `duplicate_payment` (transaction_id, received/expected), AuditLog; idempotent theo transaction_id; phản hồi rõ ràng (success/duplicate flag). Không cộng doanh thu lần 2.
- **FR-06.4:** Doanh thu phạt không đếm hai kỳ: mỗi biên bản chỉ ghi nhận theo giao dịch thực (`PaymentTransaction`) và/hoặc `paid_at` duy nhất; bỏ logic OR `resolved_at`/`updated_at` gây trùng; overpayment được tách riêng (không cộng vào doanh thu). Test: cùng 1 biên bản paid trong kỳ trước, bị cập nhật/updated_at kỳ sau → kỳ sau không đếm lại; overpayment không đếm.

### FR-P1-07 — Offline exempt + storeUtilityBill race (P1-0.7)
- **FR-07.1:** `OfflineGateSyncService` khi `ServiceFeeCalculator::STATUS_EXEMPT` (miễn phí / monthly pass) → đóng phiên với `payment_status='exempted'`, `payment_method='exempt'`, `paid_at`, exit_time/exit_event/duration, không trừ ví, không tạo khoản thu.
- **FR-07.2:** `STATUS_CONTRACT_COVERED` giữ hành vi hiện tại; cả hai nhánh phải set đầy đủ exit fields (exit_time, exit_event_id, duration_minutes, fee 0) ở trạng thái cuối.
- **FR-07.3:** Các yêu cầu transaction/lock/contract active/sinh UB an toàn/billing_month required của `storeUtilityBill` được phủ bởi FR-P1-01 (service dùng chung).
- **FR-07.4:** Test hồi quy offline exempt (status exempt → exempted, không trừ ví) + storeUtilityBill race (hoặc conditional guard tương đương).

### FR-P1-08 — RBAC capability & site (P1-0.8)
- **FR-08.1:** `can_access_merchant` chỉ true khi `in_array(role, ['customer','admin'])` — đúng bằng middleware `role:customer,admin`; bỏ điều kiện `|| hasCustomerProfile`.
- **FR-08.2:** Không còn fallback admin lấy customer đầu tiên; admin không có customerProfile gọi `/merchant/*` nhận 404 (không trả dữ liệu người khác).
- **FR-08.3:** Siết quyền staff: `ContractPolicy::update` chỉ admin (staff không sửa giá/điều khoản/terminate/cancel/renew/deposit); `KioskPolicy::update` chỉ admin (giá kiosk); route/action `utility-rates` chỉ admin. Giữ quyền xem của staff; test 403 cho staff.
- **FR-08.4:** Single-site guard: hiện trạng **không hỗ trợ đa bến** (không có schema sites/site_id). Thêm middleware `single.site` (hoặc tương đương) từ chối request có `X-Site-Code`/`site_code` khác `config('gate.default_site_code', 'BXH-HUE-01')` → 403 JSON (`SITE_SCOPE_UNSUPPORTED`); mọi request không khai báo site giữ nguyên. Ghi rõ limitation vào tài liệu + test cross-site 403.

### FR-P1-09 — Bộ test ma trận quyền × endpoint (P1-0.9)
Phải có test (tên rõ ràng, PASS) tối thiểu:
- staff 403: `collectFine` (web), meter reset (mobile), max_index override, fine_amount override, payment kỳ phạt (web+API), sửa contract (update/terminate), sửa kiosk price, tạo utility rate.
- admin được phép: collectFine, meter reset hợp lệ, payment kỳ phạt, sửa contract/kiosk/rate.
- customer/merchant ownership: customer A không xem/feedback violation của customer B; admin-created linked user xem đúng dữ liệu; admin không có profile không bị lộ customer đầu tiên.
- cross-site 403; `can_access_merchant` khớp middleware.
- Ghi danh sách tên test vào evidence `logs/checkpoint/p1/rbac_matrix.txt`.

## 4. Ràng buộc kỹ thuật & chất lượng

- Tuân thủ 4 tầng: CSDL (unique/lock) → Service → API/Validation → State; không vá ngọn, không nuốt exception.
- Mọi mutation tiền: `DB::transaction` + `lockForUpdate()` / idempotency key; audit qua `AuditLog` (có user, target, metadata).
- Không tạo skip mới; full backend `php artisan test` 100% PASS; `./vendor/bin/pint --test` cho file đã sửa; existing tests liên quan (`UtilityBillTest`, `PackageAPaymentCoreTest`, `DailySystemAuditTest`, `BankingWebhookTest`, `VetcWalletTopupFlowTest`, `MobileRbacSecurityTest`, ...) PASS.
- Migration phải chạy được trên SQLite `RefreshDatabase`; tương thích MySQL 8 (không dùng cú pháp riêng SQLite); có `down()`.
- Không phá API contract hiện có trừ chỗ siết quyền có chủ đích (403 thay vì 200). Không print secret/PII trong log.
- Evidence: mỗi hạng mục có log/test đỏ→xanh (chạy test trước khi sửa để xác nhận đỏ, ghi lại tên test), log `logs/checkpoint/p1/`. Cập nhật checkbox Phase 1 + Nhật ký tiến độ trong master plan; thêm báo cáo delivery.
- Không `git commit`/`push` cho tới khi Lead review diff + full suite; không rewrite history; không force push.

## 5. Tiêu chí nghiệm thu Gate G1

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Không còn bypass đường tiền | Test hồi quy mới (đỏ trước, xanh sau) cho C-01→C-04; tên test + PASS |
| Full backend xanh | `cd kiosk_rental && php artisan test` → 100% PASS, không skip mới; log + assertions |
| Không phá web | `php artisan test --filter=UtilityBillTest` + `--filter=PackageAPaymentCoreTest` PASS; `pint --test` file sửa PASS |
| Không còn fallback ownership | grep không còn `where('email')->first()` / `where('phone')->first()` trong ownership; test trùng dữ liệu |
| Sổ tiền khớp | test topup review ghi có đúng 1 lần; test audit race; test doanh thu không đếm trùng |
| RBAC & site | test ma trận quyền × endpoint PASS; cross-site 403; `can_access_merchant` khớp middleware |
| Sổ evidence | `logs/checkpoint/p1/` + plan checked + delivery report + Nhật ký tiến độ |

**G1 ĐẠT** khi mọi tiêu chí trên có bằng chứng. Nếu trượt: ghi `BLOCKER G1-...`, không sang Phase 2.

## 6. Ma trận truy vết

| Plan item | FR | AC/G1 |
|---|---|---|
| P1-0.1 (C-01) | FR-P1-01 | Không còn bypass đường tiền; full backend |
| P1-0.2 (C-02) | FR-P1-02 | Không còn bypass đường tiền; không phá web |
| P1-0.3 (C-03) | FR-P1-03 | Sổ tiền khớp |
| P1-0.4 (C-04) | FR-P1-04 | Sổ tiền khớp (audit race) |
| P1-0.5 | FR-P1-05 | Không còn fallback ownership |
| P1-0.6 | FR-P1-06 | Sổ tiền khớp (doanh thu không trùng) |
| P1-0.7 | FR-P1-07 | test hồi quy; full backend |
| P1-0.8 | FR-P1-08 | RBAC & site |
| P1-0.9 | FR-P1-09 | test ma trận quyền × endpoint |

## 7. Quyết định thiết kế dự kiến (ghi khi thi hành)

- D1: `UtilityBillingService::createBill(Contract $contract, array $payload, User $actor): UtilityBill` là single write path; controller chỉ map HTTP ↔ lỗi.
- D2: Gate `collect-fine` + route admin-only; kiểm tra defense-in-depth tại controller.
- D3: Lệnh admin `kiosk:wallet-topup-review --list|--credit=<order>|--reject=<order> --reason=...`; credit dùng lại `FleetWallet::topup` với reference code duy nhất (idempotent), audit rõ.
- D4: IPN inbox bảng mới `payment_ipn_events`; ghi trước khi phân nhánh; cập nhật trạng thái sau khi xử lý.
- D5: Single-site guard chỉ từ chối khai báo site lạ; không thêm schema đa bến (P3 design-only).
