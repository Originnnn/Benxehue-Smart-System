# Bản đồ Kỹ thuật `mobile_app/` (`bxh-mobile-flutter`)

Stack: **Flutter 3.44.0**, **Dart ^3.12.0**, **flutter_riverpod ^3.5.0**, **dio ^5.11.1**, **flutter_secure_storage ^11.2.0**, **firebase_core ^5.2.0** / **firebase_messaging ^17.1.0** / **flutter_local_notifications 19.5.0**, **connectivity_plus ^7.3.1**, **mobile_scanner ^7.5.0**, **qr_flutter ^4.1.0**, **image_picker ^1.2.4**, **shared_preferences ^2.5.6**, **path_provider ^2.1.6**, **share_plus ^13.3.1**, **url_launcher ^6.3.3**, **google_fonts ^8.2.1**, **intl ^0.20.2**, **crypto ^3.0.8**, **flutter_lints ^6.0.0**. Package `benxehue_mobile`, version `1.1.0+2`.

---

## 1. Bản đồ Tệp & Mô-đun Chính

### `lib/core/` (hạ tầng dùng chung)
- `config/env_config.dart`: `API_BASE_URL` (mặc định `https://benxehue.cloud/api`), `ENABLE_DEV_TOOLS`, `TLS_CERT_PIN_SHA256`; 5 preset máy chủ (Cloud/LAN/ADB reverse/RNDIS/Emulator). `visibleServerPresets` **chỉ giữ `https://`** khi không debug và không bật dev tools.
- `network/api_client.dart`: Dio (`connect 8s`, `receive 12s`), gắn `Authorization: Bearer` từ `TokenStore`, `401 → clearToken() + onUnauthorized`, TLS certificate pinning (`matchesSha256Pin`, nhiều pin dự phòng, bỏ qua pin cho `localhost`/`127.0.0.1`/`10.0.2.2`), `updateBaseUrl` tự thêm hậu tố `/api`, `unwrapDataMap` / `unwrapDataList` (đòi `success == true`), `parseError` → thông điệp tiếng Việt, `pingSitemap()`.
- `network/api_providers.dart`: provider `apiClientProvider` và các provider hạ tầng.
- `network/server_settings_sheet.dart`: sheet đổi URL máy chủ (dùng `visibleServerPresets`).
- `storage/token_storage.dart`: lưu/đọc/xoá token + server URL trên `flutter_secure_storage`.
- `notifications/fcm_bootstrap.dart`, `push_notification_client.dart`, `notification_deep_link_router.dart`: FCM + local notification, điều hướng theo `type` trong payload.
- `scanner/qr_scanner_screen.dart`: quét QR, `parseKioskCode`, `parseVehicleOrTicket`.
- `navigation/navigation_badge_provider.dart`: badge số lượng chưa đọc trên tab.
- `theme/app_theme.dart`, `utils/currency_formatter.dart`, `utils/shimmer_loading.dart`.

### `lib/features/auth/`
- `domain/auth_models.dart`: `AuthUser` (id, name, email, role, phone, employee_code, department, avatar_url), `AuthCapabilities`, `AuthSession`.
- `data/auth_repository.dart`: login / me / logout / change-password.
- `application/auth_controller.dart`: state phiên đăng nhập.
- `presentation/welcome_screen.dart`, `presentation/authenticated_home_screen.dart` (BottomNavigationBar dựng tab động theo capabilities).

### `lib/features/merchant/` (vai trò `customer`)
- `presentation/`: `merchant_hub_screen`, `my_kiosks_screen`, `merchant_bills_screen`, `merchant_violations_screen`, `invoice_vat_detail_screen`.
- `data/merchant_repository.dart`, `domain/merchant_models.dart`.

### `lib/features/staff_ops/` (vai trò `staff`)
- `presentation/`: `staff_ops_hub_screen`, `staff_kiosk_directory_screen`, `utility_recording_screen`, `violation_report_screen`, `gate_emergency_screen`, `widgets/digital_signature_pad.dart`, `widgets/offline_drafts_sheet.dart`.
- `data/`: `staff_repository.dart`, `offline_utility_storage.dart`, `offline_violation_storage.dart`, `offline_file_helper.dart`, `offline_auto_sync_service.dart`.
- `domain/`: `staff_models.dart`, `offline_utility_draft.dart`, `offline_violation_draft.dart`.

### `lib/features/vetc_portal/` (vai trò `fleet` + tra cứu công khai)
- `presentation/`: `vetc_card_screen`, `parking_session_detail_screen`, `notifications_center_screen`, `vietqr_topup_sheet`, `widgets/vetc_card_widget.dart`.
- `data/vetc_repository.dart`, `domain/vetc_models.dart` (`VetcWallet`, `VetcWalletStatus`, `VietQrPayload`, session).

### `lib/main.dart`
Khởi tạo `ProviderScope`, FCM bootstrap và app root.

---

## 2. Bản đồ Endpoint `/v1/*` (39 endpoint)

| Nhóm | Endpoint | File |
| :--- | :--- | :--- |
| Auth | `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`, `POST /auth/change-password` | `features/auth/data/auth_repository.dart` |
| Thiết bị / Push | `POST /devices/register-token` | `core/notifications/push_notification_client.dart`, `merchant_repository.dart` |
| Thông báo | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` | `core/notifications/push_notification_client.dart` |
| Merchant | `GET /merchant/overview`, `GET /merchant/rent-schedules`, `POST /merchant/rent-schedules/{id}/qr`, `GET /merchant/utility-bills`, `POST /merchant/utility-bills/{id}/qr`, `GET /merchant/violations`, `POST /merchant/violations/{id}/feedback`, `GET /merchant/invoices/{type}/{id}`, `GET /merchant/invoices/{type}/{id}/pdf`, `POST /merchant/contracts/{id}/renewal-request` | `features/merchant/data/merchant_repository.dart` |
| Staff | `GET /staff/kiosks`, `GET /staff/kiosks/{code}/utility-preview`, `POST /staff/utility-bills` (multipart, kèm `meter_photo`), `POST /staff/violations`, `GET /staff/violations/meta`, `GET /staff/recent-records`, `GET /staff/gate-monitor/live`, `POST /staff/gate-monitor/barrier-override` | `features/staff_ops/data/staff_repository.dart` |
| Fleet VETC | `GET /fleet/wallets`, `GET /fleet/wallets/{id}`, `GET /fleet/wallets/{id}/transactions`, `POST /fleet/wallets/{id}/topup-qr`, `GET /fleet/vehicles`, `GET /fleet/sessions`, `GET /fleet/sessions/{id}`, `POST /fleet/sessions/{id}/issue` | `features/vetc_portal/data/vetc_repository.dart` |
| Public VETC | `GET /public/vetc/presets`, `GET /public/vetc/lookup`, `POST /public/vetc/topup-qr` | `features/vetc_portal/data/vetc_repository.dart` |
| Thanh toán | `GET /payment/wallet-status` (throttle 40/phút), `POST /payment/simulate-transfer` | `features/vetc_portal/data/vetc_repository.dart` |

---

## 3. Vai trò, Capabilities & Điều hướng Động

| Role | Nhãn hiển thị | Tab hiển thị |
| :--- | :--- | :--- |
| `customer` | Tiểu thương Kiosk | Trang chủ · Kiosk · Lịch sử · Cá nhân (**4**, không có "Vận hành") |
| `staff` | Nhân viên Bến xe | có "Vận hành", **không** có "Kiosk" |
| `fleet` | Nhà xe VETC | **ẩn cả** Kiosk và Staff Ops; có thẻ Parking |
| `admin` | Quản trị viên | **đủ 5 tab** |

`AuthCapabilities` (từ `GET /auth/me`) là nguồn quyết định quyền, **không** dùng `role` string trực tiếp: `can_access_vetc_fleet`, `can_access_staff_ops`, `can_access_merchant`, `linked_wallet_count`, `has_customer_profile`.

Bất biến này đã bị khoá bằng `test/dynamic_navigation_rbac_test.dart` (4 test) và `test/phase3_role_dashboard_and_utility_test.dart` (4 test về Home Dashboard ưu tiên đúng card theo vai trò).

---

## 4. Quy tắc Bất biến (Invariants)

### Auth & Bảo mật
- Token luôn đọc/ghi qua `TokenStore` (`flutter_secure_storage`), không cache trong biến toàn cục hay `SharedPreferences`.
- Gặp `401`: xoá token + điều hướng về đăng nhập; không thử lại bằng token cũ.
- `TLS_CERT_PIN_SHA256` chỉ bật khi có cấu hình; nhánh `localhost`/`127.0.0.1`/`10.0.2.2` được miễn pin (phục vụ dev qua `adb reverse`).

### Mạng & Contract
- Mọi response chuẩn đi qua `unwrapDataMap`/`unwrapDataList`; body không phải JSON hoặc `success != true` phải ném `ApiException` có thông điệp tiếng Việt.
- `updateBaseUrl` chuẩn hoá URL và **tự thêm `/api`**, sau đó ghi vào storage để lần sau khôi phục.
- Timeout cố định 8s/12s — không nới rộng để che giấu lỗi mạng.

### Offline (chỉ `staff_ops`)
- Ba loại nháp: hóa đơn điện nước, biên bản vi phạm, và tệp đính kèm (`offline_file_helper`).
- `OfflineAutoSyncService` nghe `Connectivity().onConnectivityChanged`; có cờ `_isSyncing` chống tái nhập; chỉ đồng bộ khi `pendingCount > 0`.
- Nháp lỗi phải được giữ lại với `errorMessage`, không bị xoá khỏi hàng đợi.

### Thông báo & Deep link
- Payload FCM được `NotificationDeepLinkRouter` ánh xạ sang màn hình đích theo `type`; type lạ phải bị bỏ qua an toàn, không crash.

---

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)

1. **Lệch hợp đồng `GET /api/v1/payment/wallet-status`** — backend (`PublicPaymentLookupController::walletStatus`, dòng 525–544) trả **top-level** `{ success, wallet{...}, latest_transaction{...} }`, **không** có wrapper `data`. Trong `wallet`, backend **không** trả `operator_name` và `credit_limit`; `latest_transaction` **chỉ** có `id` (thiếu `transaction_code`, `amount`). Model Flutter `VetcWalletStatus.fromJson` lại đọc `operator_name`, `credit_limit`, `latest_transaction.transaction_code`, `latest_transaction.amount` → các trường này **rỗng/0** trên UI (không crash, do `_asDouble`/`toString()` có fallback). Đây là lệch contract thật giữa hai phía, cần chốt bên nào sửa trước khi đụng vào màn ví.
2. **`pollWalletStatus` parse top-level, không `unwrapDataMap`** — đúng với shape hiện tại của endpoint, nhưng nếu backend thêm wrapper `data` (theo chuẩn các endpoint khác) thì hàm này sẽ trả về ví rỗng **im lặng**. Mọi thay đổi shape phải sửa cả hai phía.
3. **`/payment/wallet-status` bị `throttle:40,1`** — vòng poll VietQR không được dày hơn 40 request/phút, nếu không sẽ bị 429 và UI treo ở trạng thái "đang chờ".
4. **`POST /api/v1/payment/simulate-transfer` tồn tại trong `routes/api.php`** — đây là endpoint giả lập chuyển khoản cho dev/test. Luồng production tuyệt đối không được gọi; khi rà soát bản phát hành phải xác nhận endpoint này đã bị tắt/chặn ở backend.

---

## 5. Bản đồ Kiểm thử (`test/`, 14 tệp · 57 test)

| Tệp | Số test | Nội dung khoá |
| :--- | :--- | :--- |
| `dynamic_navigation_rbac_test.dart` | 4 | Tab theo 4 vai trò (customer/staff/fleet/admin) |
| `phase3_role_dashboard_and_utility_test.dart` | 4 | Home Dashboard ưu tiên card đúng vai trò; công tắc rollover công tơ |
| `navigation_badge_test.dart` | 4 | Badge chưa đọc, cập nhật reactive, read-all |
| `offline_utility_test.dart` | 7 | Serialize/copyWith/save/delete nháp; `syncAllPending` thành công & thất bại; UI banner offline |
| `mobile_hardening_test.dart` | 3 | Lưu/đọc/xoá nháp vi phạm; deep link theo payload; `matchesSha256Pin` (hex/base64/dự phòng/từ chối) |
| `push_notification_test.dart` | 5 | Token thiết bị, state thông báo, mark read/read-all, render tab |
| `qr_scanner_test.dart` | 5 | `parseKioskCode`, `parseVehicleOrTicket`, UI scanner |
| `digital_signature_test.dart` | 7 | Controller nét vẽ, xuất PNG hợp lệ, bottom sheet & trạng thái đã ký |
| `merchant_ops_test.dart` | 5 | Parse overview/utility bill/violation; tab All-Unpaid-Paid; hub tiles |
| `staff_ops_test.dart` | 2 | 3 action card của Staff Ops Hub; ô tìm kiếm |
| `staff_ops_dynamic_data_test.dart` | 1 | Dữ liệu động: tên, mã nhân viên, số liệu cổng |
| `staff_kiosk_directory_screen_test.dart` | 1 | Summary stats + danh sách kiosk |
| `new_screens_test.dart` | 4 | Chuyển tab Profile/History; VAT detail; Notifications Center; Parking session |
| `widget_test.dart` | 5 | EnvConfig/CurrencyFormatter; parse ví postpaid; E2E public VETC → thẻ 3D → VietQR → topup giả lập; login Sanctum → Home → thẻ Fleet → logout |

---

## 6. Lệnh Kiểm chứng

- Harness: `powershell ./scripts/harness_check.ps1 -Service Mobile`
- Phân tích tĩnh: `dart analyze` (yêu cầu 0 issue)
- Toàn bộ test: `flutter test`
- Một tệp: `flutter test test/offline_utility_test.dart`
- Build: `flutter build apk --debug`
- Chạy với backend LAN: `flutter run --dart-define=API_BASE_URL=http://192.168.1.62:8000/api`
