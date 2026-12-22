# Bản đồ Kỹ thuật `mobile_app/` (`bxh-mobile-flutter`)

Stack: **Flutter 3.44.0**, **Dart ^3.12.0**, **flutter_riverpod ^3.5.0**, **dio ^5.11.1**, **flutter_secure_storage ^11.2.0**, **firebase_core ^5.2.0** / **firebase_messaging ^17.1.0** / **flutter_local_notifications 19.5.0**, **connectivity_plus ^7.3.1**, **mobile_scanner ^7.5.0**, **qr_flutter ^4.1.0**, **image_picker ^1.2.4**, **shared_preferences ^2.5.6**, **path_provider ^2.1.6**, **share_plus ^13.3.1**, **url_launcher ^6.3.3**, **intl ^0.20.2**, **crypto ^3.0.8**, **encrypt ^5.0.3**, **cupertino_icons ^1.0.8**, **flutter_lints ^6.0.0**. Package `benxehue_mobile`, version `1.1.0+2`.

---

## 1. Bản đồ Tệp & Mô-đun Chính

### `lib/core/` (hạ tầng dùng chung)
- `config/env_config.dart`: `API_BASE_URL` (mặc định `https://benxehue.cloud/api`), `ENABLE_DEV_TOOLS`, `TLS_CERT_PIN_SHA256`, `API_ALLOWED_HOSTS`; `requireHttps = !kDebugMode`; `showDevTools = !kReleaseMode && ENABLE_DEV_TOOLS`. `serverPresets`/`visibleServerPresets` sinh từ `API_BASE_URL` + `API_ALLOWED_HOSTS` (allowlist build-time, không hard-code IP LAN/ADB; `visibleServerPresets` chỉ là alias tương thích).
- `network/api_client.dart`: Dio (`connect 8s`, `receive 12s`), gắn `Authorization: Bearer` từ `TokenStore`, `401 → clearToken() + onUnauthorized` (trừ `/auth/login`), TLS certificate pinning (`matchesSha256Pin` — khi `TLS_CERT_PIN_SHA256` được cấu hình thì áp cho **mọi host**, không miễn localhost), `isAllowedBaseUrl` (allowlist + HTTPS theo `requireHttps`), `updateBaseUrl` tự thêm hậu tố `/api` + xoá token khi đổi host, `unwrapDataMap` / `unwrapDataList` (đòi `success == true`), `parseError` → thông điệp tiếng Việt, `pingSitemap()`.
- `network/api_providers.dart`: provider `apiClientProvider` và các provider hạ tầng.
- `network/server_settings_sheet.dart`: sheet đổi URL máy chủ (dùng `visibleServerPresets`; `validateServerUrl` chặn host ngoài allowlist + HTTPS khi `requireHttps`).
- `storage/token_storage.dart`: lưu/đọc/xoá token + server URL trên `flutter_secure_storage`.
- `notifications/fcm_bootstrap.dart`, `push_notification_client.dart`, `notification_deep_link_router.dart`: FCM + local notification, `NotificationDeepLinkGate`/`isPayloadAllowed` theo capability, điều hướng theo `type` trong payload.
- `scanner/qr_scanner_screen.dart`: quét QR, `parseKioskCode`, `parseVehicleOrTicket`.
- `navigation/navigation_badge_provider.dart`: badge số lượng chưa đọc trên tab.
- `security/offline_draft_cipher.dart`: mã hoá AES-GCM 256-bit cho nháp/ảnh offline, khoá lưu trong `flutter_secure_storage`.
- `theme/app_theme.dart`, `utils/currency_formatter.dart`, `utils/enum_labels.dart`, `utils/idempotency_key.dart`, `utils/shimmer_loading.dart`.

### `lib/features/auth/`
- `domain/auth_models.dart`: `AuthUser` (id, name, email, role, phone, employee_code, department, avatar_url), `AuthCapabilities`, `AuthSession`.
- `data/auth_repository.dart`: login / me / logout / change-password.
- `application/auth_controller.dart`: state phiên đăng nhập.
- `presentation/welcome_screen.dart`, `presentation/authenticated_home_screen.dart` (BottomNavigationBar dựng tab động theo capabilities), `force_password_change_screen.dart`, `authenticated_home_fleet_sections.dart`, `authenticated_home_profile_sections.dart`.

### `lib/features/merchant/` (vai trò `customer`)
- `presentation/`: `merchant_hub_screen`, `my_kiosks_screen`, `merchant_bills_screen`, `merchant_violations_screen`, `invoice_vat_detail_screen`, `widgets/viet_qr_payment_sheet.dart`.
- `data/merchant_repository.dart`, `domain/merchant_models.dart`.

### `lib/features/staff_ops/` (vai trò `staff`)
- `presentation/`: `staff_ops_hub_screen`, `staff_kiosk_directory_screen`, `utility_recording_screen` (+ `utility_recording_build_sections.dart`, `utility_recording_offline_entry_section.dart`), `violation_report_screen` (+ `violation_report_build_sections.dart`), `gate_emergency_screen`, `widgets/digital_signature_pad.dart`, `widgets/offline_drafts_sheet.dart`.
- `data/`: `staff_repository.dart`, `offline_utility_storage.dart`, `offline_violation_storage.dart`, `offline_file_helper.dart`, `offline_auto_sync_service.dart`.
- `domain/`: `staff_models.dart`, `offline_utility_draft.dart`, `offline_violation_draft.dart`, `utility_meter_math.dart`.

### `lib/features/vetc_portal/` (vai trò `fleet` + tra cứu công khai)
- `presentation/`: `vetc_card_screen`, `parking_session_detail_screen`, `notifications_center_screen`, `vietqr_topup_sheet`, `admin_fleet_wallets_screen`, `widgets/vetc_card_widget.dart`.
- `data/vetc_repository.dart`, `domain/vetc_models.dart` (`VetcWallet`, `VetcWalletStatus`, `VetcTopupOrder`, `VietQrPayload`, session).

### `lib/main.dart`
Khởi tạo `ProviderScope`, `OfflineDraftCipher.ensureInitialized()`, FCM bootstrap và app root; `OfflineAutoSyncService(container).start()`.

---

## 2. Bản đồ Endpoint (`/v1/*`: 41 đường dẫn + `/sitemap` = 42; đếm từ literal trong `mobile_app/lib`, 2026-12-22)

| Nhóm | Endpoint | File |
| :--- | :--- | :--- |
| Auth | `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`, `POST /auth/change-password` | `features/auth/data/auth_repository.dart` |
| Thiết bị / Push | `POST /devices/register-token`, `POST /devices/detach-token` | `core/notifications/push_notification_client.dart` |
| Thông báo | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` | `core/notifications/push_notification_client.dart` |
| Merchant | `GET /merchant/overview`, `GET /merchant/rent-schedules`, `POST /merchant/rent-schedules/{id}/qr`, `GET /merchant/utility-bills`, `POST /merchant/utility-bills/{id}/qr`, `GET /merchant/violations`, `POST /merchant/violations/{id}/feedback`, `GET /merchant/invoices/{type}/{id}`, `GET /merchant/invoices/{type}/{id}/pdf`, `POST /merchant/contracts/{id}/renewal-request` | `features/merchant/data/merchant_repository.dart` |
| Staff | `GET /staff/kiosks`, `GET /staff/kiosks/{code}/utility-preview`, `POST /staff/utility-bills` (multipart, kèm `meter_photo`), `POST /staff/violations`, `GET /staff/violations/meta`, `GET /staff/recent-records`, `GET /staff/gate-monitor/live`, `POST /staff/gate-monitor/barrier-override` | `features/staff_ops/data/staff_repository.dart` |
| Fleet VETC | `GET /fleet/wallets`, `GET /fleet/wallets/{id}`, `GET /fleet/wallets/{id}/transactions`, `POST /fleet/wallets/{id}/topup-qr`, `GET /fleet/topup-orders/{topupCode}` (**poll trạng thái đơn nạp — nguồn duy nhất cho vòng nạp**), `GET /fleet/vehicles`, `GET /fleet/sessions`, `GET /fleet/sessions/{id}`, `POST /fleet/sessions/{id}/issue` | `features/vetc_portal/data/vetc_repository.dart` |
| Public VETC | `GET /public/vetc/presets`, `GET /public/vetc/lookup`, `POST /public/vetc/topup-qr` | `features/vetc_portal/data/vetc_repository.dart` |
| Thanh toán | `GET /payment/wallet-status` (top-level, `throttle:40,1`, lookup ví — **không** dùng cho vòng nạp), `POST /payment/simulate-transfer` (admin-only, `throttle:20,1`; UI chỉ bật khi `showDevTools`) | `features/vetc_portal/data/vetc_repository.dart` |
| Khác | `GET /sitemap` | `core/network/api_client.dart` (`pingSitemap`) |

---

## 3. Vai trò, Capabilities & Điều hướng Động

| Role | Nhãn hiển thị | Tab hiển thị |
| :--- | :--- | :--- |
| `customer` | Tiểu thương Kiosk | Trang chủ · Kiosk · Lịch sử · Cá nhân (**4**, không có "Vận hành") |
| `staff` | Nhân viên Bến xe | có "Vận hành", **không** có "Kiosk" |
| `fleet` | Nhà xe VETC | **ẩn cả** Kiosk và Staff Ops; có thẻ Parking |
| `admin` | Quản trị viên | **đủ 5 tab** |

`AuthCapabilities` (từ `GET /auth/me`) là nguồn quyết định quyền, **không** dùng `role` string trực tiếp: `can_access_vetc_fleet`, `can_access_staff_ops`, `can_access_merchant`, `can_manage_fleet_wallets`, `linked_wallet_count`, `has_customer_profile`.

Bất biến này đã bị khoá bằng `test/dynamic_navigation_rbac_test.dart` (4 test) và `test/phase3_role_dashboard_and_utility_test.dart` (4 test về Home Dashboard ưu tiên đúng card theo vai trò).

---

## 4. Quy tắc Bất biến (Invariants)

### Auth & Bảo mật
- Token luôn đọc/ghi qua `TokenStore` (`flutter_secure_storage`), không cache trong biến toàn cục hay `SharedPreferences`.
- Gặp `401` (trừ `/auth/login`): xoá token + gọi `onUnauthorized` + detach FCM token; không thử lại bằng token cũ. Lỗi 5xx/mất mạng giữ token.
- `TLS_CERT_PIN_SHA256` chỉ bật khi cấu hình; khi bật thì `validateCertificate` áp **mọi host** (không miễn `localhost`/`127.0.0.1`/`10.0.2.2`).
- `requireHttps = !kDebugMode`: release/profile bắt buộc HTTPS; debug có thể HTTP LAN qua `API_BASE_URL`/`API_ALLOWED_HOSTS` lúc build.
- `updateBaseUrl` chỉ nhận host trong allowlist (`ApiClient.isAllowedBaseUrl`), chuẩn hoá + **tự thêm `/api`**, lưu storage; đổi host thì xoá token cũ và gọi `onUnauthorized`.

### Mạng & Contract
- Mọi response chuẩn đi qua `unwrapDataMap`/`unwrapDataList`; body không phải JSON hoặc `success != true` phải ném `ApiException` có thông điệp tiếng Việt. Ngoại lệ top-level đã biết: `GET /payment/wallet-status` (xem Watchouts).
- Timeout cố định 8s/12s — không nới rộng để che giấu lỗi mạng.

### VietQR/VETC (top-up order)
- `topup-qr` tạo đơn nạp (`topup_code`, `expires_at`); vòng poll gọi `GET /fleet/topup-orders/{topupCode}` cách 2,5 giây/lần (`VetcRepository.pollTopupOrder`, `VetcTopupOrder.fromJson` đọc `order` + `wallet`); dừng khi `paid`/`expired`/`review`.
- Chỉ `order.status == paid` mới báo thành công; `expired`/`cancelled` dừng poll + ẩn QR; `review` báo cần đối soát, không báo thành công. `expireIfNeeded` phía server quyết định hết hạn.
- Không dùng `payment/wallet-status` cho vòng nạp (`pollWalletStatus` còn trong repository nhưng UI không gọi).
- `simulate-transfer` chỉ admin, `throttle:20,1`; nút test chỉ render khi `EnvConfig.showDevTools` (release luôn false) — không gọi trong production.

### Cấu hình máy chủ
- `serverPresets`/`visibleServerPresets` = preset từ `API_BASE_URL` + `API_ALLOWED_HOSTS` build-time; không hard-code preset LAN/ADB/RNDIS/Emulator.
- `ServerSettingsSheet.validateServerUrl` chặn URL ngoài allowlist và HTTPS khi `requireHttps`.

### Offline (chỉ `staff_ops`)
- Ba loại nháp: hóa đơn điện nước, biên bản vi phạm, và tệp đính kèm (`offline_file_helper`).
- Nháp + ảnh được mã hoá AES-GCM 256-bit at-rest (`OfflineDraftCipher`, khoá trong `flutter_secure_storage`), scope theo user; không lưu plaintext.
- `OfflineAutoSyncService` nghe `Connectivity().onConnectivityChanged`, sync khi có `AuthSession` staff (kể cả lúc start); có cờ `_isSyncing` chống tái nhập; chỉ đồng bộ khi `pendingCount > 0`.
- Nháp lỗi phải được giữ lại với `errorMessage`, không bị xoá khỏi hàng đợi; mỗi nháp có `idempotency_key` ổn định khi sync lại.

### Thông báo & Deep link
- Payload FCM được `NotificationDeepLinkRouter` ánh xạ sang màn hình đích theo `type`; mở từ FCM đi qua `NotificationDeepLinkGate` (kiểm `isPayloadAllowed` theo capability); type lạ phải bị bỏ qua an toàn, không crash.

---

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)

1. **Vòng nạp dùng top-up order, không phải `wallet-status`** — `topup-qr` trả `topup_code`; `VietQrTopupSheet` poll `GET /api/v1/fleet/topup-orders/{topupCode}` mỗi 2,5s (`VetcRepository.pollTopupOrder`), model `VetcTopupOrder.fromJson` đọc `order` + `wallet`. Trạng thái `pending|paid|expired|review|cancelled` do server quyết định (`WalletTopupService::expireIfNeeded`); chỉ `order.status == paid` mới báo thành công. `payment/wallet-status` là lookup ví khác — không dùng cho vòng nạp (xem rule 4 `mobile_app/AGENTS.md`).
2. **`GET /api/v1/payment/wallet-status` trả top-level** — `{ success, wallet{...}, latest_transaction{...} }`, **không** có wrapper `data`. Backend đã trả đủ `operator_name`, `credit_limit`, `transaction_code`, `amount`; `VetcWalletStatus.fromJson` đọc khớp các trường này. `pollWalletStatus` parse thẳng `response.data` (không `unwrapDataMap`), hiện không được UI gọi; nếu backend thêm wrapper `data` hoặc đổi field, phải sửa cả hai phía.
3. **`/payment/wallet-status` bị `throttle:40,1`** — chỉ liên quan nếu gọi `pollWalletStatus` (lookup); không dùng endpoint này để poll nạp. Vòng poll nạp hiện là `topup-orders`, nhịp 2,5s/lần.
4. **`POST /api/v1/payment/simulate-transfer`** — endpoint giả lập chuyển khoản, `role:admin` + `throttle:20,1`; nút test trong `VietQrTopupSheet` chỉ render khi `EnvConfig.showDevTools = !kReleaseMode && ENABLE_DEV_TOOLS` (release luôn tắt). Luồng production tuyệt đối không được gọi.
5. **TLS pin áp mọi host** — khi cấu hình `TLS_CERT_PIN_SHA256`, `IOHttpClientAdapter.validateCertificate` gọi `matchesSha256Pin(cert.der, ...)` cho tất cả host (không có ngoại lệ localhost/emulator). Bản cũ miễn pin localhost là sai; đừng khôi phục ngoại lệ đó.

---

## 5. Bản đồ Kiểm thử (`test/`, 24 tệp · 151 test)

| Tệp | Số test | Nội dung khoá |
| :--- | ---: | :--- |
| `dynamic_navigation_rbac_test.dart` | 4 | Tab theo 4 vai trò (customer/staff/fleet/admin) |
| `phase3_role_dashboard_and_utility_test.dart` | 4 | Home Dashboard ưu tiên card đúng vai trò; công tắc rollover công tơ |
| `navigation_badge_test.dart` | 5 | Badge chưa đọc, cập nhật reactive, reset/read-all |
| `offline_utility_test.dart` | 7 | Serialize/copyWith/save/delete nháp; `syncAllPending` thành công & thất bại; UI banner offline |
| `mobile_hardening_test.dart` | 3 | Lưu/đọc/xoá nháp vi phạm; deep link theo payload; `matchesSha256Pin` (hex/base64/dự phòng/từ chối) |
| `push_notification_test.dart` | 5 | Token thiết bị, state thông báo, mark read/read-all, render tab |
| `qr_scanner_test.dart` | 5 | `parseKioskCode`, `parseVehicleOrTicket`, UI scanner |
| `digital_signature_test.dart` | 7 | Controller nét vẽ, xuất PNG hợp lệ, bottom sheet & trạng thái đã ký |
| `merchant_ops_test.dart` | 5 | Parse overview/utility bill/violation; tab All-Unpaid-Paid; hub tiles |
| `staff_ops_test.dart` | 2 | 3 action card của Staff Ops Hub; ô tìm kiếm |
| `staff_ops_dynamic_data_test.dart` | 2 | Dữ liệu động: tên, mã nhân viên, số liệu cổng |
| `staff_kiosk_directory_screen_test.dart` | 1 | Summary stats + danh sách kiosk |
| `new_screens_test.dart` | 6 | Chuyển tab Profile/History; VAT detail; Notifications Center; Parking session (kể cả slot) |
| `widget_test.dart` | 5 | EnvConfig/CurrencyFormatter; parse ví postpaid; E2E public VETC → thẻ 3D → VietQR → topup giả lập; login Sanctum → Home → thẻ Fleet → logout |
| `p0_auth_hardening_test.dart` | 20 | Allowlist host/HTTPS; token 401/5xx; `must_change_password`; capability guard deep link; detach FCM khi logout/401 |
| `p0_critical_fixes_test.dart` | 20 | 401 login vs non-login; lazy server URL; role-gated lookup; badge decrement; deep-link types; sync chỉ cho staff; offline fallback/evidence |
| `p0_offline_draft_security_test.dart` | 4 | AES-GCM at-rest không lộ plaintext; scope theo user; ẩn nháp sau logout; evidence bytes mã hoá |
| `p0_offline_sync_hardening_test.dart` | 5 | Idempotency key/in-flight share; legacy key ổn định; phân loại lỗi offline-safe; sync khi có session staff |
| `p0_release_connectivity_test.dart` | 2 | Allowlist/preset chỉ từ build-time; HTTPS khi `requireHttps` |
| `p1_admin_wallet_context_test.dart` | 3 | Admin view-all vs fleet ownership; parse wallet scope; admin chọn ví tường minh |
| `p1_contract_and_ux_test.dart` | 12 | `billing_period`/`created_at`; tổng công nợ + badge; 2 làn thật + override; VietQR hóa đơn; lỗi; tầng/landscape; field optional |
| `p1_hardening_test.dart` | 8 | Meter rollover; preview max; session snapshot/slot; `canManageFleetWallets`; topup order status; gate monitor stale |
| `p2_ui_ux_and_a11y_test.dart` | 13 | BeVietnamPro; nhãn enum; 48dp/không overflow; validate HTTPS; lỗi validation |
| `vetc_topup_order_sheet_test.dart` | 3 | Chỉ `paid` từ server mới báo thành công; `expired` ẩn QR; `review` không báo paid |
| **Tổng** | **151** | **24 tệp** |

Số đo 2026-12-22: **24 tệp · 151 test** (nguồn máy sinh: [PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md) mục "Kết quả kiểm thử"; đối chiếu `flutter test` trước khi trích — số có thể tăng).

---

## 6. Lệnh Kiểm chứng

- Harness: `powershell ./scripts/harness_check.ps1 -Service Mobile`
- Phân tích tĩnh: `dart analyze` (yêu cầu 0 issue)
- Toàn bộ test: `flutter test`
- Một tệp: `flutter test test/offline_utility_test.dart`
- Build: `flutter build apk --debug`
- Chạy với backend LAN: `flutter run --dart-define=API_BASE_URL=http://192.168.1.62:8000/api`
