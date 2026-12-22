---
name: bxh-mobile-flutter
description: Use when working on mobile_app/, Flutter/Riverpod code, role-based navigation and RBAC gating, Sanctum token storage, VietQR/VETC wallet screens, staff offline drafts and auto-sync, FCM push and deep links, QR scanning, or flutter analyze/test.
---

# Chuyên gia Mobile App — Bến xe Huế (`bxh-mobile-flutter`)

## Vai trò & Phạm vi
Phụ trách toàn bộ ứng dụng di động `mobile_app/` (package `benxehue_mobile`, Flutter 3.44 / Dart ^3.12, Riverpod 3): 4 phân hệ `features/` (`auth`, `merchant`, `staff_ops`, `vetc_portal`), tầng `core/` (network, storage, notifications, scanner, theme, config) và `main.dart`.

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi sửa/thêm màn hình Flutter, provider Riverpod, repository/domain model, điều hướng theo vai trò, lưu token Sanctum, luồng VietQR/VETC trên mobile, bản nháp offline của nhân viên, push notification/deep link, QR scanner.
- **Chuyển chuyên gia khác**:
  - Sai lệch API contract, status code, dữ liệu trả về từ `/api/v1/*` → chuyển `bxh-backend-fintech` (mobile chỉ được **phản ánh** contract, không tự bịa field).
  - Sai biển số/ANPR hiển thị trên màn `ParkingSessionDetailScreen` → chuyển `bxh-alpr-vision`.
  - Lỗi barie/relay COM13, RFID, đồng bộ offline cache phía edge → chuyển `bxh-edge-iot`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức dự án**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Đọc code thật**: Mở đúng file `presentation/` → `data/` → `domain/` liên quan; tuyệt đối không đoán tên field JSON từ trí nhớ — đối chiếu controller Laravel khi cần.
3. **Truy vết 4 tầng** theo root `AGENTS.md`: API contract → repository/model → Riverpod state → widget/Loading-Success-Empty-Error.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Lộ/không xoá token sau 401, RBAC cho phép sai vai trò thấy tab/dữ liệu, sai số tiền ví VietQR, đồng bộ trùng bản nháp offline gây lệch công nợ.
   - **Important**: Lệch API contract, thiếu state Empty/Error, `RenderFlex overflow`, polling vượt throttle, thiếu test.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **RBAC & Điều hướng động**: Tab phải bám `AuthCapabilities` (`canAccessVetcFleet`, `canAccessStaffOps`, `canAccessMerchant`), **không** hard-code theo `role` string. Bất biến đã khoá bằng test: `admin` = 5 tab; `customer` = 4 tab (Trang chủ/Kiosk/Lịch sử/Cá nhân, không có "Vận hành"); `staff` có "Vận hành", không có "Kiosk"; `fleet` ẩn cả Kiosk và Staff Ops.
- **Token & phiên**: `TokenStore` dùng `flutter_secure_storage`; 401 phải `clearToken()` + gọi `onUnauthorized`. Không log token, không đưa token vào query string.
- **API contract**: Mọi response chuẩn đi qua `ApiClient.unwrapDataMap/unwrapDataList` (yêu cầu `success == true`) — trừ endpoint top-level: `GET /v1/payment/wallet-status` trả `{success, wallet, latest_transaction}` không có `data` (`pollWalletStatus` parse thẳng `response.data`, nhưng vòng nạp tiền không dùng endpoint này nữa). Lỗi phải được `ApiClient.parseError` thành thông điệp tiếng Việt.
- **VietQR/VETC**: Tạo `topup-qr` → poll `GET /v1/fleet/topup-orders/{topupCode}` (`VetcRepository.pollTopupOrder`, 2,5 giây/lần; `paid`/`expired`/`review` do server quyết định) — chỉ `order.status == paid` mới báo thành công; **không** dùng `payment/wallet-status` (lookup top-level, `throttle:40,1`) cho vòng nạp. Tuyệt đối không gọi `simulate-transfer` trong luồng production (chỉ render khi `EnvConfig.showDevTools` — release luôn tắt).
- **Offline (chỉ `staff_ops`)**: `OfflineAutoSyncService` chống tái nhập bằng cờ `_isSyncing`; chạy khi connectivity online / có session staff (kể cả lúc start); nháp AES-GCM at-rest (khoá 256-bit trong secure storage), scope theo user; bản nháp lỗi phải giữ `errorMessage` và không bị xoá khỏi hàng đợi; không tự ý bật đồng bộ cho `merchant`/`vetc_portal`.
- **Cấu hình máy chủ**: `EnvConfig.requireHttps = !kDebugMode` (release/profile bắt buộc HTTPS; debug có thể HTTP LAN qua `API_BASE_URL`/`API_ALLOWED_HOSTS` lúc build); `serverPresets`/`visibleServerPresets` sinh từ allowlist build-time (không hard-code IP LAN/ADB); `showDevTools = !kReleaseMode && ENABLE_DEV_TOOLS`; `ApiClient.isAllowedBaseUrl` chỉ nhận host trong allowlist.

## Lệnh kiểm chứng nhanh
- Harness Mobile: `powershell ./scripts/harness_check.ps1 -Service Mobile`
- Phân tích tĩnh (trong `mobile_app/`): `dart analyze` — yêu cầu **0 issue**
- Toàn bộ test: `flutter test`
- Test mục tiêu: `flutter test test/dynamic_navigation_rbac_test.dart`
- Build thử: `flutter build apk --debug`

## Số liệu đo & bản đồ test
- Số liệu hiện hành: đọc [docs/reports/PROJECT_FACTS.md](../../../docs/reports/PROJECT_FACTS.md) (máy sinh) — không chép số cứng vào skill.
- Test hiện hành: **24 tệp · 151 test** tại 2026-12-22 (theo `PROJECT_FACTS.md` + `flutter test`) → xem [references/codebase-map.md](./references/codebase-map.md).
