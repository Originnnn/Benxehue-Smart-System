# Backend 10 — Xác thực, phân quyền & năng lực người dùng (Auth & RBAC)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Ba tầng danh tính khác nhau phục vụ ba loại client:

| Client | Cơ chế | Middleware |
| :--- | :--- | :--- |
| Web Portal (Blade) | Session cookie | `auth`, `role:*`, `CheckAccountStatus` |
| Mobile App (Flutter) | Sanctum Personal Access Token | `auth:sanctum` |
| Thiết bị cổng (AI/RFID) | HMAC-SHA256 hoặc API key | `gate.device` |

Thiếu nó: không phân biệt được trực ban với chủ kiosk, không chặn được thiết bị giả.

---

## 2. Cơ chế

### 2.1 Đăng nhập Mobile — `AuthController::login()`

`kiosk_rental/app/Http/Controllers/Api/AuthController.php`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Validate | `identifier` / `email` / `phone` (nullable), `password` required, `device_name` nullable max 100 | `:25-32` |
| Chọn identifier | `identifier ?? email ?? phone` | `:34-39` |
| Tìm user | `findUserByIdentifier()` | `:45` |
| Sai mật khẩu | `401` | `:46-48` |
| Tài khoản khoá | `403` | `:50-52` |
| Tên thiết bị | Mặc định `benxehue_mobile` | `:54-57` |
| Cập nhật `last_login_at` | `forceFill()->save()` | `:59` |
| Tạo token | `createToken($deviceName)->plainTextToken` | `:60` |
| Trả về | `token`, `token_type`, `user`, `capabilities` | `:62-67` |

### 2.2 `findUserByIdentifier()` — 4 biến thể số điện thoại

`AuthController.php:108-128`:

- Có `@` → tìm theo `LOWER(email)` (`:110-112`).
- Ngược lại: chuẩn hoá số → thử 4 dạng: `identifier` gốc, `digits`, `0xxxxxxxxx`, `+84xxxxxxxxx` (`:114-123`).
- `whereIn('phone', $candidates)->orWhereRaw('LOWER(email) = ?')` (`:125-127`).

### 2.3 `buildCapabilities()` — 3 cờ năng lực

`AuthController.php:153-172` (cập nhật 18/12/2026):

| Cờ | Điều kiện | Dòng |
| :--- | :--- | :--- |
| `can_access_vetc_fleet` | `role ∈ {admin, staff, fleet}` | `:160` |
| `can_access_staff_ops` | `role ∈ {admin, staff}` | `:163` |
| `can_access_merchant` | `role ∈ {customer, admin}` **hoặc** có `customerProfile` | `:166` |

Trả kèm `linked_wallet_count`, `has_customer_profile` (`:167-168`).

### 2.3b Cấp tài khoản & đăng nhập Mobile (cập nhật 18/12/2026)

- `POST /admin/users` (và `POST /api/users` — delegate cùng luồng) sinh mật khẩu tạm 12 ký tự, trả `data.temp_password`, đặt `must_change_password=true`; user phải đổi mật khẩu trước khi gọi nghiệp vụ.
- `users.phone` có unique index `users_phone_unique` (migration `2026_12_18_000001`), vì mobile đăng nhập bằng phone. Phone local hợp lệ: 10 số `0[35789]xxxxxxxx`.
- Tạo user ghi audit `user_created` (không dùng `user_role_changed`), trong cùng `DB::transaction` với `PasswordResetLog`.
- `DELETE /api/users/{id}` là khóa mềm (`status=0`) qua `toggleStatus`, không xóa cứng; bảo vệ tự khóa và admin cuối như web.
- Modal tạo user có đủ 4 role: admin/staff/fleet/customer.

### 2.4 `me()` và `logout()`

- `me()` (`:73-89`): trả `user`, `capabilities`, `linked_wallets` (qua `VetcWalletService::formatWalletSummary`).
- `logout()` (`:94-106`): `currentAccessToken()->delete()` — thu hồi **chỉ token hiện tại**, không phải tất cả.

### 2.5 Middleware `CheckRole`

`kiosk_rental/app/Http/Middleware/CheckRole.php:16-33`:

- Không có user **hoặc** role không nằm trong danh sách → `403`.
- Nếu request là JSON hoặc `api/*` → JSON `403` (`:19-24`).
- Nếu user là `customer` → redirect `portal.index` (`:26-28`).
- Còn lại → `abort(403)` (`:29`).

### 2.6 Middleware `CheckAccountStatus`

`kiosk_rental/app/Http/Middleware/CheckAccountStatus.php:15-27`: nếu `Auth::check()` và `status !== 1` → `logout()`, `invalidate()`, `regenerateToken()`, redirect `login` với lỗi.

### 2.7 Enum `role` — 4 giá trị

`kiosk_rental/database/migrations/2026_11_12_000001_add_user_id_to_fleet_wallets_and_customers.php:16`:

```sql
ALTER TABLE users MODIFY COLUMN role ENUM('admin', 'staff', 'customer', 'fleet') NOT NULL DEFAULT 'customer'
```

Lịch sử thay đổi enum (3 migration):
- `2026_07_19_103917:23` — `('admin','staff','customer')`
- `2026_08_18_020102:25,37` — đổi sang `('admin','manager','employee')` rồi quay lại
- `2026_11_12_000001:16` — thêm `fleet`

### 2.8 Rate limit

`kiosk_rental/routes/api.php`:

| Nhóm | Giới hạn | Dòng |
| :--- | :--- | :--- |
| `auth/login` | `20/phút` | `:95` |
| `public/vetc` | `60/phút` | `:97-101` |
| `wallet-status` | `40/phút` | `:88` |
| `gate.device` | `180/phút` | `:78` |
| `payment webhooks` | `120/phút` | `:84-85` |

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Sanctum thay vì JWT | `[CẦN XÁC NHẬN]` — `docs/02` ghi JWT nhưng `composer.json:13` chỉ có Sanctum; không có ADR giải thích | `composer.json:13` |
| 4 role thay vì 3 | `[CẦN XÁC NHẬN]` — migration thêm `fleet` nhưng không có comment lý do | `2026_11_12_000001:16` |
| `capabilities` thay vì trả role thô | `[CẦN XÁC NHẬN]` — không có comment; có vẻ để Mobile không phải hard-code logic phân quyền | `AuthController.php:146-159` |
| Chuẩn hoá 4 dạng số điện thoại | `[CẦN XÁC NHẬN]` — không có comment | `AuthController.php:114-123` |
| `logout()` chỉ xoá token hiện tại | `[CẦN XÁC NHẬN]` — không có comment | `AuthController.php:94-106` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `ISS-10` role `manager` không tồn tại | `routes/web.php:70` dùng `role:admin,manager,staff` nhưng enum chỉ có `admin/staff/customer/fleet` → route **không thể** truy cập bởi bất kỳ ai có role `manager` (vì không ai có), nhưng cũng cho thấy cấu hình sai | `PROJECT_STATUS.md:53`; `2026_11_12_000001:16` |
| `README.md:43` liệt kê `Manager` | Tài liệu gốc ghi 4 role gồm `Manager` — sai với enum | `README.md:43`; `PROJECT_STATUS.md:53` |
| `docs/01_PRD_Kiosk_Rental_System.md:20` ghi "Lãnh đạo" | Vai trò không tồn tại trong enum | `docs/01_PRD_Kiosk_Rental_System.md:20` |
| `logout()` không thu hồi mọi token | Đăng xuất trên 1 máy không đăng xuất các máy khác — có thể là chủ ý hoặc thiếu sót | `AuthController.php:94-106` |
| `CheckRole` không kiểm `status` | Middleware `CheckRole` chỉ kiểm role; `CheckAccountStatus` kiểm status nhưng **chỉ áp cho web session** — grep `routes/api.php` ngày 2026-12-11 không thấy `check.status` ở bất kỳ nhóm nào | `CheckRole.php:16-33`; `CheckAccountStatus.php:15-27`; `routes/api.php:39,87,103` |
| `findUserByIdentifier` có thể khớp nhầm | `orWhereRaw('LOWER(email) = ?')` chạy **sau** `whereIn('phone')` nhưng không giới hạn — nếu identifier là chuỗi vừa giống phone vừa giống email, thứ tự ưu tiên không rõ | `AuthController.php:125-127` |
| `ISS-11` rò rỉ số dư | `GET /api/v1/public/vetc/wallet-status` không cần auth, trả `balance`/`used_credit`/`available_balance` | `PROJECT_STATUS.md:54`; `PublicPaymentLookupController.php:531-536` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test auth | `AuthenticationTest`, `MobileAuthApiTest` | `kiosk_rental/tests/Feature/Auth/AuthenticationTest.php`, `kiosk_rental/tests/Feature/Api/MobileAuthApiTest.php` |
| Test RBAC | `RoleAccessControlTest`, `MobileRbacSecurityTest` | `kiosk_rental/tests/Feature/Authorization/RoleAccessControlTest.php`, `kiosk_rental/tests/Feature/MobileRbacSecurityTest.php` |
| Test HMAC | `TransactionSecurityAndHmacTest` | `kiosk_rental/tests/Feature/Security/` |
| Số role | 4 | `2026_11_12_000001:16` |
| Số cờ capabilities | 3 | `AuthController.php:153-155` |
| Số middleware tuỳ biến | 5 (`CheckAccountStatus`, `CheckMustChangePassword`, `CheckRole`, `ForcePasswordChange`, `VerifyGateDevice`) | `kiosk_rental/app/Http/Middleware/` |
| Rate limit login | 20/phút | `routes/api.php:95` |

---

## 6. Giới hạn

1. **Chưa xác nhận** lý do chọn Sanctum thay vì JWT — `docs/02` vẫn ghi JWT (mâu thuẫn đã ghi trong [README wiki](../README.md) phụ lục).
2. **Chưa xác nhận** role `manager` có phải là role đang được lên kế hoạch thêm hay chỉ là lỗi cấu hình. `[CẦN XÁC NHẬN]`
3. **Chưa có test** khoá hành vi `logout()` chỉ xoá 1 token. `[CẦN XÁC NHẬN]`
4. **Đã xác nhận** `CheckAccountStatus` **không** áp cho API route (grep `routes/api.php` 2026-12-11: chỉ có `auth:sanctum`, không có `check.status`) → user bị khoá vẫn dùng token cũ được. `[CẦN XÁC NHẬN]` đây có phải lỗ hổng cần vá.
5. **Chưa xác nhận** chính sách hết hạn token Sanctum. `[CẦN XÁC NHẬN]`
