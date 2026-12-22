# QUY CHUẨN CỤC BỘ — MOBILE APP (`mobile_app/`)

> Kế thừa toàn bộ quy chuẩn từ [AGENTS.md](../AGENTS.md) ở thư mục gốc.

## Chuyên gia Bắt buộc
- Trước khi thiết kế, review hoặc sửa code Flutter/Riverpod, điều hướng RBAC, token Sanctum, VietQR/VETC, offline drafts, FCM/deep link, QR scanner trong `mobile_app/`, **BẮT BUỘC kích hoạt skill `bxh-mobile-flutter`** (tại `../.agents/skills/bxh-mobile-flutter/SKILL.md`). Thay đổi UI/theme dùng thêm `bxh-ui-ux`.

## 6 Quy tắc Bất biến tại `mobile_app/`
1. **RBAC động**: Tab bám `AuthCapabilities` (`canAccessVetcFleet`, `canAccessStaffOps`, `canAccessMerchant`), không hard-code theo role string.
2. **Token & phiên**: `TokenStore` dùng `flutter_secure_storage`; 401 phải `clearToken()` + gọi `onUnauthorized`; không log token, không đưa token vào query string.
3. **API contract**: response đi qua `ApiClient.unwrapDataMap/unwrapDataList` (yêu cầu `success == true`), trừ watchout top-level đã biết; lỗi qua `ApiClient.parseError` thành thông điệp tiếng Việt. Không tự bịa field — đối chiếu controller Laravel.
4. **VietQR/VETC**: tạo `topup-qr` → poll `wallet-status` (throttle 40 req/phút); tuyệt đối không gọi `simulate-transfer` trong luồng production.
5. **Offline (chỉ `staff_ops`)**: `OfflineAutoSyncService` chống tái nhập bằng `_isSyncing`; bản nháp lỗi phải giữ `errorMessage` và không bị xoá khỏi hàng đợi; không tự bật đồng bộ cho `merchant`/`vetc_portal`.
6. **Cấu hình máy chủ**: `EnvConfig.visibleServerPresets` chỉ giữ preset `https://` khi không bật `ENABLE_DEV_TOOLS`/debug.

## Lệnh kiểm chứng nhanh (chạy trong `mobile_app/`)
- `dart analyze` — yêu cầu **0 issue**
- `flutter test`
- `flutter build apk --debug`
- `powershell ../scripts/harness_check.ps1 -Service Mobile`
