# QUY CHUẨN CỤC BỘ — MOBILE APP (`mobile_app/`)

> Kế thừa toàn bộ quy chuẩn từ [AGENTS.md](../AGENTS.md) ở thư mục gốc.

## Chuyên gia Bắt buộc
- Trước khi thiết kế, review hoặc sửa code Flutter/Riverpod, điều hướng RBAC, token Sanctum, VietQR/VETC, offline drafts, FCM/deep link, QR scanner trong `mobile_app/`, **BẮT BUỘC kích hoạt skill `bxh-mobile-flutter`** (tại `../.agents/skills/bxh-mobile-flutter/SKILL.md`). Thay đổi UI/theme dùng thêm `bxh-ui-ux`.

## 6 Quy tắc Bất biến tại `mobile_app/`
1. **RBAC động**: Tab bám `AuthCapabilities` (`canAccessVetcFleet`, `canAccessStaffOps`, `canAccessMerchant`), không hard-code theo role string.
2. **Token & phiên**: `TokenStore` dùng `flutter_secure_storage`; 401 phải `clearToken()` + gọi `onUnauthorized`; không log token, không đưa token vào query string.
3. **API contract**: response đi qua `ApiClient.unwrapDataMap/unwrapDataList` (yêu cầu `success == true`), trừ watchout top-level đã biết; lỗi qua `ApiClient.parseError` thành thông điệp tiếng Việt. Không tự bịa field — đối chiếu controller Laravel.
4. **VietQR/VETC**: tạo `topup-qr` → poll `GET /v1/fleet/topup-orders/{topupCode}` (2,5 giây/lần; dừng khi `paid`/`expired`/`review`; chỉ `order.status == paid` mới báo thành công — trạng thái do server quyết định); **không** dùng `payment/wallet-status` cho vòng poll nạp tiền (endpoint đó là lookup top-level, throttle 40 req/phút); tuyệt đối không gọi `simulate-transfer` trong luồng production (nút giả lập chỉ render khi `EnvConfig.showDevTools`, release luôn tắt).
5. **Offline (chỉ `staff_ops`)**: `OfflineAutoSyncService` chống tái nhập bằng `_isSyncing`; bản nháp lỗi phải giữ `errorMessage` và không bị xoá khỏi hàng đợi; không tự bật đồng bộ cho `merchant`/`vetc_portal`.
6. **Cấu hình máy chủ**: `EnvConfig.requireHttps` = `!kDebugMode` (release/profile bắt buộc HTTPS; debug có thể dùng HTTP LAN qua `API_BASE_URL`/`API_ALLOWED_HOSTS` lúc build); `serverPresets`/`visibleServerPresets` sinh từ `API_BASE_URL` + `API_ALLOWED_HOSTS` (allowlist build-time, không hard-code IP LAN); `showDevTools` = `!kReleaseMode && ENABLE_DEV_TOOLS`; `ApiClient.isAllowedBaseUrl` chỉ nhận host trong allowlist.

## Lệnh kiểm chứng nhanh (chạy trong `mobile_app/`)
- `dart analyze` — yêu cầu **0 issue**
- `flutter test`
- `flutter build apk --debug`
- `powershell ../scripts/harness_check.ps1 -Service Mobile`

## Số liệu đo & bản đồ test
- Số liệu đo hiện hành (số test, LOC, …): đọc [docs/reports/PROJECT_FACTS.md](../docs/reports/PROJECT_FACTS.md) — máy sinh, không chép số cứng vào quy định.
- Bản đồ test chi tiết: **24 tệp · 151 test** tại 2026-12-22 (theo `PROJECT_FACTS.md` + `flutter test`) — xem [bxh-mobile-flutter codebase-map](../.agents/skills/bxh-mobile-flutter/references/codebase-map.md); luôn đối chiếu facts trước khi trích vì số có thể tăng.
