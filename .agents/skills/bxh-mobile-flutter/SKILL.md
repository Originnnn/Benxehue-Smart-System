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
- **API contract**: Mọi response đi qua `ApiClient.unwrapDataMap/unwrapDataList` (yêu cầu `success == true`) — trừ endpoint trả top-level (xem watchout `wallet-status`). Lỗi phải được `ApiClient.parseError` thành thông điệp tiếng Việt.
- **VietQR/VETC**: Tạo `topup-qr` → poll `wallet-status` (endpoint bị `throttle:40,1`, không poll dày hơn 40 req/phút); tuyệt đối không gọi `simulate-transfer` trong luồng production.
- **Offline (chỉ `staff_ops`)**: `OfflineAutoSyncService` chống tái nhập bằng cờ `_isSyncing`; bản nháp lỗi phải giữ `errorMessage` và không bị xoá khỏi hàng đợi; không tự ý bật đồng bộ cho `merchant`/`vetc_portal`.
- **Cấu hình máy chủ**: `EnvConfig.visibleServerPresets` chỉ giữ preset `https://` khi không bật `ENABLE_DEV_TOOLS`/debug — không nới lỏng để lộ preset LAN/ADB ra bản phát hành.

## Lệnh kiểm chứng nhanh
- Harness Mobile: `powershell ./scripts/harness_check.ps1 -Service Mobile`
- Phân tích tĩnh (trong `mobile_app/`): `dart analyze` — yêu cầu **0 issue**
- Toàn bộ test: `flutter test`
- Test mục tiêu: `flutter test test/dynamic_navigation_rbac_test.dart`
- Build thử: `flutter build apk --debug`
