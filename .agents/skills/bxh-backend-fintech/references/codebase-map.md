# Bản đồ Kỹ thuật `kiosk_rental/` (`bxh-backend-fintech`)

Stack: **Laravel 13.8** (`^13.8`), **PHP ^8.3**, **Sanctum ^4.0**, **Reverb ^1.14**, **DomPDF ^3.1**, **PHPWord**, **chillerlan/php-qrcode ^6.0**, **PHPUnit ^12.5**, **Pint ^1.27**.

---

## 1. Bản đồ Thư mục & Tệp trọng yếu

- **Bootstrap & Providers**:
  - `bootstrap/app.php`: Khai báo `routes/{web,api,console}.php`, `/up`, `trustProxies('*')`, alias middleware (`role`, `force_password_change`, `check.status`, `check.password`, `gate.device`), ép JSON cho lỗi `api/*`.
  - `app/Providers/AppServiceProvider.php`: `DatabaseFallbackService::ensureConnection()`, đăng ký `CustomerObserver`, `ContractObserver`, `BookingRequestPolicy`, listener `Login` → `AuditLog`.
- **Routes**:
  - `routes/web.php`: Public Portal (`/`, `/kiosks/{id}`, `/request`, `/tra-cuu-thanh-toan`, `/portal/my-violations`, `/verify-contract/{reference_code}`, `/verify-receipt/{sessionUuid}`, `POST /api/portal/chat`) + `/admin/*` (`auth`, `check.status`, `check.password`, `role:*`).
  - `routes/api.php`:
    - Public: `/api/sitemap`, `/api/kiosks*`, `/api/requests*`, `/api/rental-requests*`, `/api/portal/chat`, `/api/parking-availability` (guest, throttle:60,1 — `PublicParkingAvailabilityController@index` → `ParkingSlotService::getPublicAvailability()`, chỉ aggregate theo khu, cache 60s, không PII).
    - Nội bộ (`auth:sanctum`): `role:admin,staff` (`/api/requests*`, `/api/contracts*`, `/api/payments*`); `role:admin` (`/api/reports/*`, `/api/users*`, `/api/audit-logs`).
    - `/api/v1/*`: Gate IoT (`gate.device`, `throttle:180,1`: `/rfid/event`, `/camera/event`, `/gate/offline-whitelist`, `/gate/sync-offline-events`); Payment IPN (`POST /payment/webhook`, `POST /webhook/banking-ipn`, `throttle:120,1`); Public VETC (`throttle:60,1`: `/public/vetc/{presets,lookup,topup-qr}`); Mobile (`auth:sanctum`: `/auth/*`, `/notifications/*`, `/devices/register-token`, `/fleet/*`, `/staff/*`, `/merchant/*`).
  - `routes/console.php`: `dwh:etl-sync` (00:00), `kiosk:backup-db --keep-days=14` (02:00), `kiosk:cleanup-snapshots --days=45` (03:00), `kiosk:daily-audit` (06:00).
- **Controllers (`app/Http/Controllers/`)**:
  - Web Root: `AuthController`, `DashboardController`, `KioskController`, `CustomerController`, `ContractController`, `PaymentController`, `AdminRentalRequestController`, `BookingRequestController`, `PublicPaymentLookupController`, `PortalController`, `ReportController`, `AlertController`, `NotificationController`, `ProfileController`, `UserController`, `FirstTimePasswordController`.
  - `Admin/`: `GateMonitorController`, `FleetManagementController`, `ParkingMapController`, `UtilityBillController`, `UtilityRateController`, `KioskViolationController`, `UserController`.
  - `Api/`: `AuthController`, `PaymentWebhookController`, `PaymentController`, `ContractController`, `KioskController`, `RequestController`, `ReportController`, `UserController`, `AuditLogController`, `SitemapController`, `RfidGateController`, `CameraGateController`, `GateOfflineSyncController`, `VetcPublicApiController`, `FleetMobileController`, `StaffMobileController`, `MerchantMobileController`, `MobileNotificationController`, `DeviceTokenController`.
  - `Auth/ChangePasswordController`, `Portal/ChatbotController`.
- **Services (`app/Services/`)**:
  - Fintech/Billing: `VietQrGenerator`, `VetcWalletService`, `GateDeductionService`, `PaymentScheduleService`, `ContractAvailabilityService`, `GateReceiptService`, `CodeGeneratorService`, `ContractWordExportService`.
  - Gate/Parking/IoT: `CameraEventProcessor`, `RfidEventProcessor`, `GateMonitorService`, `GateBarrierService`, `GateSimulationService`, `OfflineGateSyncService`, `ParkingSlotService`.
  - Platform/AI: `DatabaseFallbackService`, `PushNotificationService`, `IdCardVerificationService`, `GeminiChatService`.
- **Models (`app/Models/`, 28 models)**:
  - Kiosk/Billing: `User`, `Customer`, `Kiosk`, `KioskImage`, `KioskPosition`, `RentalType`, `BookingRequest`, `RentalRequest` (kế thừa `BookingRequest` trên bảng `booking_requests`), `Contract`, `ContractPaymentSchedule`, `PaymentTransaction`, `UtilityBill`, `UtilityRate`, `KioskViolation`, `ViolationCatalog`.
  - Gate/Fleet/VETC: `Vehicle`, `RfidTag`, `GateReader`, `GateCamera`, `VehicleEvent`, `VehicleEntryExit`, `ParkingRate`, `ParkingSlot`, `FleetWallet`, `WalletTransaction`.
  - Audit/Push: `AuditLog`, `PasswordResetLog`, `UserDeviceToken`.
- **Middleware / Requests / Policies / Events / Observers**:
  - Middleware (`app/Http/Middleware/`): `CheckRole`, `CheckAccountStatus`, `CheckMustChangePassword`, `ForcePasswordChange`, `VerifyGateDevice`.
  - FormRequests: `CameraEventRequest`, `RfidEventRequest` *(các controller khác validate inline)*.
  - Policies (`app/Policies/`): `BookingRequestPolicy`, `ContractPolicy`, `ContractPaymentSchedulePolicy`, `CustomerPolicy`, `KioskPolicy`, `UserPolicy`, `UtilityBillPolicy`.
  - Events/Observers: `VehicleDetectedEvent` (cập nhật `Cache::put('gate_monitor_last_update', ...)` cho SSE <50ms), `ContractObserver` (`HD-YYYY-NNNN`), `CustomerObserver` (`KH-YYYY-NNNN`).
  - Configs (`config/`): `bank.php`, `gate.php`, `sanctum.php`, `auth.php`, `company.php`, `database.php`, `services.php`.

---

## 2. Schema Cơ sở dữ liệu Chính (`database/migrations/`)

*(Các bảng cũ `roles`, `payments`, `rental_requests`, `request_files`, `request_timeline` đã bị xóa ở migration `2026_09_06_*`; `kiosk_categories` đổi thành `rental_types`.)*

| Bảng | Cột / Enum / Trạng thái chính | Unique | Khóa ngoại (FK) chính |
| :--- | :--- | :--- | :--- |
| `users` | `role` (MySQL enum `'admin','staff','customer'`; app/SQLite có `'fleet'`), `status` (`1`=active), `must_change_password` | `email` | `created_by -> users` |
| `customers` | `customer_code` (`KH-YYYY-NNNN`), `id_card_number`, `phone`, `verified_at` | `customer_code`, `id_card_number` | `user_id -> users` |
| `kiosks` | `code` (`PREFIX-NNNN` khi `classification='KIOSK'`), `status` (`available`,`rented`,`maintenance`), `is_rent_paused` | `code` | `rental_type_id -> rental_types` |
| `booking_requests` | `status` (`pending`,`processing`,`resolved`,`rejected`), `id_card_verification_status` (`verified`,`warning`,`unverified`) | — | `kiosk_id`, `handled_by -> users`, `contract_id` |
| `contracts` | `reference_code` (`HD-YYYY-NNNN`), `status` (`active`,`signed`,`expired`,`cancelled`), `payment_cycle` (`1,3,6,12`), `custom_{electricity,water}_rate`, `custom_service_fee` | `reference_code` | `booking_request_id` (nullOnDelete), `kiosk_id`, `customer_id`, `created_by`, `updated_by` |
| `contract_payment_schedules` | `due_date`, `amount`, `actual_amount`, `remaining_debt`, `status` (`pending`,`unpaid`,`partial`,`paid`,`overdue`), `payment_method`, `paid_at` | — | `contract_id -> contracts`, `received_by -> users` |
| `payment_transactions` | `amount`, `payment_method`, `paid_at`, `notes` (chứa `[TXN:<id>]` nếu IPN) | — | `contract_payment_schedule_id`, `received_by -> users` |
| `utility_bills` | `reference_code` (`UB-YYYYMM-NNN`), `billing_month` (`YYYY-MM`), `status` (`pending`,`paid`,`overdue`,`cancelled`), `is_meter_reset`, `total_amount` | `reference_code` | `contract_id`, `kiosk_id`, `customer_id` (cascade), `created_by`, `recorded_by`, `paid_by_staff_id` |
| `utility_rates` | `effective_date`, `electricity_rate`, `water_rate`, `service_fee` | — | `created_by -> users` |
| `kiosk_violations` | `reference_code` (`BB-...`), `status` (`pending`,`under_review`,`resolved_field`,`paid`,`resolved`,`escalated`), `fine_amount`, `deadline_date` | `reference_code` | `kiosk_id`, `customer_id`, `contract_id`, `violation_catalog_id`, `reported_by`, `created_by`, `resolved_by` |
| `fleet_wallets` | `wallet_type` (`enterprise`,`personal`), `billing_type` (`prepaid`,`postpaid`), `billing_cycle` (`daily`,`weekly`,`monthly`), `status` (`active`,`suspended`,`locked`), `balance`, `credit_limit` | `operator_name`, `wallet_code` | `user_id -> users` |
| `wallet_transactions` | `type` (`deduct`,`topup`,`refund`,`credit_usage`,`credit_settlement`,`auto_topup`), `amount`, `balance_before`, `balance_after`, `reference_code` | `transaction_code` | `fleet_wallet_id`, `passage_id -> vehicle_entries_exits` |
| `vehicles` | `plate_number`, `plate_normalized` (auto on `saving`), `plate_color` (`yellow`,`white`), `vehicle_type` (`minibus_16`,`coach_29`,`bus_45`,`sleeper_bus`,`car`) | `plate_number` | `fleet_wallet_id` (nullOnDelete) |
| `rfid_tags` | `tag_status` (`active`,`inactive`,`damaged`,`lost`) | `epc_code` | `vehicle_id -> vehicles` |
| `vehicle_events` | `source_type` (`rfid`,`camera`), `gate_type` (`in`,`out`), `processed_status` (`pending`,`fused`,`ignored`), `plate_normalized` | `event_uuid` | — |
| `vehicle_entries_exits` | `payment_status` (`pending`,`paid`,`exempted`), `fusion_status` (`verified`,`mismatch`,`camera_only`,`rfid_only`), `parking_fee`, `payment_method`, `transaction_ref` | `session_uuid`, `transaction_ref` | `vehicle_id`, `entry_event_id`, `exit_event_id`, `parking_slot_id` |
| `parking_slots` / `parking_rates` | 52 vị trí (`available`,`occupied`,`maintenance`) / Bảng giá theo `vehicle_type` & `block_type` | `slot_code`, `svg_id` | `current_session_id -> vehicle_entries_exits` |
| `audit_logs` / `user_device_tokens` | Nhật ký thao tác / FCM tokens | `fcm_token` | `user_id -> users` |

---

## 3. Quy tắc Bất biến: Auth, RBAC & Bảo mật

- **Web & Sanctum**:
  - Admin Web bắt buộc qua `auth` → `check.status` (`status === 1`) → `check.password` (khóa khi `must_change_password === true`).
  - Mobile API dùng `auth:sanctum` (mặc định hết hạn `1440` phút), đăng nhập bằng email hoặc SĐT VN chuẩn hóa (`0`/`84`/`+84`). Không dùng custom abilities; phân quyền theo `role` + ownership + Policy.
- **Policies & Ownership**:
  - `admin` bypass `before()` ở các Policy trừ **`UtilityBillPolicy`**: `delete` bắt buộc `role === 'admin' && status !== 'paid' && is_null(paid_at)` (bất biến kế toán).
  - `MerchantMobileController` (`customer,admin`): scope `Customer` theo `user_id` → `email` → `phone`, trả `403` nếu truy cập hóa đơn/hợp đồng/vi phạm của người khác.
  - `FleetMobileController` (`admin,staff,fleet`): `fleet` chỉ thấy `FleetWallet` thuộc `user_id` mình.
- **Gate IoT Auth (`VerifyGateDevice` / `gate.device`)**:
  - Fail-closed `401` khi `gate.device_auth.enabled=true` mà thiếu secret. Secret lấy theo `GATE_DEVICE_KEYS_JSON[device_code]` trước, fallback `GATE_DEVICE_API_KEY`.
  - Hỗ trợ HMAC-SHA256 `X-Gate-Signature` + `X-Gate-Timestamp` (`±300s` replay window, chuỗi ký `"{ts}.{rawBody}"`) hoặc static header `X-Gate-Api-Key` / `Bearer`.
- **Banking Webhook (`Api\PaymentWebhookController::handle`)**:
  - Fail-closed `401` nếu `BANK_WEBHOOK_SECRET` rỗng. Chấp nhận HMAC-SHA256 raw body (`X-Signature` / `X-Hub-Signature-256` / `X-Signature-SHA256`) hoặc header secret (`X-Webhook-Secret` / `X-API-KEY` / `Bearer`). Từ chối secret truyền qua query/body.
- **Tra cứu Công khai & Mô phỏng**:
  - `PublicPaymentLookupController`: `mb_strlen >= 3`, khớp chính xác (không wildcard `%`), `throttle:15,1`, che giấu thông tin (`masked_phone`, `masked_id_card`); xác thực CCCD vi phạm yêu cầu tối thiểu 9 chữ số.
  - Endpoint mô phỏng (`simulate-event`, `simulate-transfer`) khóa bởi `role:admin` + `config('gate.simulation_enabled')` (mặc định `false` ở production).

---

## 4. Quy tắc Bất biến: Thanh toán, VietQR, VETC & Hợp đồng

- **Cú pháp VietQR chuẩn (`VietQrGenerator` — Napas 247 CRC-16/CCITT-FALSE)**:
  - Vé lượt qua cổng: `BXH <CLEAN_PLATE> S<SESSION_ID>`
  - Nạp ví VETC: `NAP <CLEAN_PLATE>` hoặc `NAP <WALLET_CODE>`
  - Hóa đơn điện nước: `BXH DN [<KIOSK_CODE> ]<BILL_REF>`
  - Kỳ thanh toán thuê: `BXH DN [<KIOSK_CODE> ]<CONTRACT_REF>-K<SCHEDULE_ID>`
- **3 Nhánh Webhook Ngân hàng (`/api/v1/payment/webhook` & `/api/v1/webhook/banking-ipn`)**:
  1. **Nạp ví VETC** (`NAP|VETC|TOPUP|...`): Idempotent theo `WalletTransaction.reference_code` (trước và trong lock); ví phải `active`; ví trả sau đang âm (`balance < 0`) ghi `type='credit_settlement'`, ngược lại `'auto_topup'`.
  2. **Hóa đơn / Kỳ thuê** (`BXH DN ...`): Cache lock nhanh `vietqr_ipn_dn:{txnId}` (7 ngày) + `DB::transaction` + `lockForUpdate()`. Kỳ thuê kiểm tra `[TXN:{txnId}]` trong `notes` → chèn `PaymentTransaction`, cộng dồn `actual_amount`, chuyển `partial` hoặc `paid` (`remaining_debt <= 0.01`). Hóa đơn điện nước từ chối thiếu tiền (`amount + 1.0 < total_amount` → `422`).
  3. **Thu phí lượt cổng** (`BXH|TT|PAY|GATE <PLATE> [S<ID>]`): Hỗ trợ biển có hoặc không có dấu `-`/`.` qua `plate_normalized`, chạy trong `DB::transaction` + `lockForUpdate()`, idempotent theo `transaction_ref`, từ chối sai `S<ID>` (`404`), chặn phiên chưa chốt cước (`parking_fee <= 0` → `409`), từ chối thiếu tiền (`400`), cập nhật `paid` và gọi `GateBarrierService::triggerAutoOpen('out', ...)` sau commit (chỉ ghi cache `manual_barrier` khi `hardware_ack === true`).
- **Quy tắc Làn RA (`CameraEventProcessor` & `RfidEventProcessor`)**: Tái sử dụng phiên `pending` đang chờ thanh toán trong cửa sổ 300s (không đẻ phiên ma 2 giờ khi dừng chờ quét QR); nếu Camera bắt trước (`camera_only`) và RFID đọc sau sẽ nâng cấp `verified`, trừ VETC nguyên tử trong `DB::transaction` + `lockForUpdate()` và mở barie OUT; `diffInMinutes(..., false)` được clamp `>= 1` chống lệch đồng hồ NTP.
- **Ví VETC & Trừ tiền Tự động (`FleetWallet` & `GateDeductionService`)**:
  - `prepaid`: khả dụng `max(0, balance)`. `postpaid`: khả dụng `balance + credit_limit`, hợp lệ khi `(balance - amt) >= -credit_limit`.
  - `Vehicle::getEffectiveWallet()` ưu tiên `fleet_wallet_id` trực tiếp rồi đến `operatorWallet` theo `operator_name`.
  - `FleetWallet::deduct()` / `topup()`: khóa 2 lớp (`Cache::lock("wallet_{deduct|topup}_{$id}", 5)` + `DB::transaction` + `lockForUpdate()`), kiểm tra idempotency `(fleet_wallet_id, reference_code)` ở cả ngoài và trong transaction.
  - `GateDeductionService::processExitDeduction`: `fee <= 0` → `exempt` + mở barie; không có ví → `NO_WALLET` (chờ VietQR); thiếu tiền/vượt hạn mức → giữ barie đóng; thành công → trừ ví (`GATE_OUT_{id}_{rand6}`), mở barie OUT, gửi FCM.
- **Vòng đời Hợp đồng, Kỳ hạn, Điện nước & Audit 06:00**:
  - Cả Web `ContractController::store` và API `Api\ContractController::store` dùng chung `ContractAvailabilityService::lockAndEnsureAvailable()` (`Kiosk::lockForUpdate()`, kiểm tra `kiosk.status === 'available'` và chưa có hợp đồng `active` khác; Web trả flash error, API trả `409 Conflict`). Sinh `HD-YYYY-NNNN` thống nhất qua `ContractObserver`, chuyển kiosk sang `rented`, sinh kỳ hạn qua `PaymentScheduleService` (kỳ 1 đến hạn đúng `start_date`, các kỳ sau trước 5 ngày).
  - Thanh toán kỳ hạn (`PaymentController::processPayment`, `Api\PaymentController::store`): nếu `notes` có `/BB-[A-Za-z0-9\-]+/` và kỳ đã `paid` thì tự động chuyển `KioskViolation` sang `resolved` (nếu đang `resolved_field`) hoặc `paid`.
  - Hóa đơn điện nước: duy nhất 1 hóa đơn / `(contract_id, billing_month)`; hỗ trợ quay vòng công tơ (`is_meter_reset`: `(max - old) + new`).
  - `php artisan kiosk:daily-audit` (06:00): chạy trong 1 `DB::transaction` — chuyển kỳ hạn/hóa đơn quá hạn sang `overdue`, hợp đồng quá hạn sang `expired` (trả kiosk về `available` nếu hết hợp đồng active), vi phạm quá hạn phạt sang `escalated`.

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)
1. **Enum `users.role` trên MySQL vs App**: Migration gốc định nghĩa MySQL enum `'admin','staff','customer'`, trong khi logic ứng dụng & SQLite test sử dụng thêm role `'fleet'` — cần chú ý khi chạy migration/seed trên MySQL production.

---

## 5. Lệnh kiểm chứng Mục tiêu

| Phạm vi kiểm tra | Lệnh thực thi (`kiosk_rental/` hoặc root) |
| :--- | :--- |
| **Unified Harness (Backend)** | `powershell ./scripts/harness_check.ps1 -Service Backend` |
| **Toàn bộ Test & Style** | `php artisan test` / `./vendor/bin/pint --test` / `php artisan migrate:status` |
| **Fintech, VietQR, VETC, Billing** | `php artisan test tests/Feature/BankingWebhookTest.php tests/Feature/VietQrPaymentTest.php tests/Feature/Finance/PaymentScheduleAndTransactionTest.php tests/Feature/Finance/UnifiedPaymentUtilityTest.php tests/Feature/P2FinancialAndMobileApiTest.php tests/Feature/Admin/UtilityBillTest.php` |
| **Bảo mật, Auth, RBAC, HMAC** | `php artisan test tests/Feature/Security/TransactionSecurityAndHmacTest.php tests/Feature/Security/P0HardeningRegressionTest.php tests/Feature/Auth/SecurityAuditTest.php tests/Feature/Authorization/RoleAccessControlTest.php tests/Feature/MobileRbacSecurityTest.php` |
| **Gate, Offline Sync & Audit** | `php artisan test tests/Feature/GateExitP0bSafetyTest.php tests/Feature/OfflineGateResilienceTest.php tests/Feature/GateMonitorTest.php tests/Feature/RfidEventApiTest.php tests/Feature/CameraEventApiTest.php tests/Feature/Console/DailySystemAuditTest.php` |
| **Mobile Role APIs** | `php artisan test tests/Feature/Api/MobileAuthApiTest.php tests/Feature/Api/MobileFleetVetcApiTest.php tests/Feature/Api/MobileMerchantOpsApiTest.php tests/Feature/Api/MobileStaffOpsApiTest.php` |
| **Contract Availability Lock (Web & API)** | `php artisan test tests/Feature/Api/ContractAvailabilityGuardTest.php tests/Feature/Api/ApiEndpointsTest.php` |
