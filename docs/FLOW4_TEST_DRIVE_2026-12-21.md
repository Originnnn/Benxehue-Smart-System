# FLOW 4 — MERCHANT HUB: BẰNG CHỨNG SEED & TEST-DRIVE (21/12/2026)

- **Tài khoản test:** `merchant01@local.com` — user id 16, role `customer`, `must_change_password=false`.
- **Hồ sơ Customer:** id 3 — `KH-2026-0001`, Nguyễn Văn An, user_id 16.
- **Môi trường:** Laravel local `http://127.0.0.1:8000`, MySQL `kiosk_rental_system`, ngày 21/12/2026 (16:30–16:35, +07).
- **Seeder mới:** `kiosk_rental/database/seeders/MerchantFlow4Seeder.php` (idempotent, chỉ chạy local/testing).
  - Lệnh: `php artisan db:seed --class=MerchantFlow4Seeder --force` — chạy 2 lần liên tiếp, số dòng không đổi.

## Trước seed (baseline)

- `merchant01@local.com` đăng nhập thành công (HTTP 200), `must_change_password=false`.
- `GET /api/v1/merchant/overview` → `active_kiosks_count=0`, `unpaid_bills_count=0`, `unpaid_rent_count=0`, `active_violations_count=0`, `kiosks=[]`.
- `GET /api/v1/merchant/utility-bills` → `data=[]`; `/rent-schedules` → `data=[]`; `/violations` → `data=[]`.
- Toàn DB: contracts 2 (id1 active — customer 9; id2 expired — customer 10), schedules 13, utility_bills 0, kiosk_violations 0; Kiosk 2 `GAR-0002` available.

## Sau seed — 4 nhóm dữ liệu đã tạo

1. **Hợp đồng active:** id 3, `HD-2026-0003`, kiosk id 2 `GAR-0002` (Phúc đạt), customer_id 3, 2026-12-01 → 2027-11-30, `total_amount=60.000.000`, `status=active`, `active_kiosk_id=2`; kiosk 2 chuyển `rented`.
2. **Lịch thuê:** 12 kỳ, mỗi kỳ 5.000.000đ, trạng thái `pending`; schedule id 25 là kỳ 12/12 (`due_date=2027-11-01`). Tổng nợ thuê: 60.000.000đ.
3. **Hóa đơn điện nước:** id 1, `UB-202612-L4-01`, kỳ `2026-12`, recorded 19/12/2026, due 31/12/2026, tiền điện 630.000đ + nước 270.000đ + phí dịch vụ 150.000đ = **1.050.000đ**, `status=unpaid`.
4. **Biên bản vi phạm:** id 1, `VP-L4-202612-01`, catalog VP-LANCHIEM, fine 500.000đ, deadline 04/01/2027, trạng thái đầu `pending`.

## Kết quả test-drive HTTP thực

| Endpoint | HTTP | Kết quả kiểm chứng |
| :--- | ---: | :--- |
| `POST /api/v1/auth/login` | 200 | token hợp lệ, user 16, role customer, `must_change_password=false` |
| `GET /api/v1/merchant/overview` | 200 | active_kiosks=1; unpaid_bills=1 (1.050.000đ); unpaid_rent=12 (60.000.000đ); active_violations=1; kiosk GAR-0002, HĐ HD-2026-0003 |
| `GET /api/v1/merchant/utility-bills` | 200 | 1 hóa đơn `UB-202612-L4-01` |
| `GET /api/v1/merchant/rent-schedules` | 200 | 12 kỳ HD-2026-0003, pending |
| `GET /api/v1/merchant/invoices/utility/1` | 200 | invoice_code `UB-202612-L4-01`, 3 khoản, tổng 1.050.000đ, customer Nguyễn Văn An |
| `GET /api/v1/merchant/invoices/utility/1/pdf` | 200 | `application/pdf`, 880.078 bytes, bắt đầu `%PDF-` → `scratch/flow4_utility_invoice.pdf` |
| `GET /api/v1/merchant/invoices/rent/25` | 200 | invoice_code `HD-2026-0003-K25`, 5.000.000đ |
| `GET /api/v1/merchant/invoices/rent/25/pdf` | 200 | `application/pdf`, 879.779 bytes, bắt đầu `%PDF-` → `scratch/flow4_rent_invoice.pdf` |
| `POST /api/v1/merchant/utility-bills/1/qr` | 200 | VietQR VCB `9911167799`, 1.050.000đ; syntax `BXH DN GAR-0002 UB-202612-L4-01` |
| `POST /api/v1/merchant/rent-schedules/25/qr` | 200 | VietQR VCB `9911167799`, 5.000.000đ; syntax `BXH DN GAR-0002 HD-2026-0003-K25` |
| `GET /api/v1/merchant/violations` | 200 | 1 biên bản VP-L4-202612-01, pending |
| `POST /api/v1/merchant/violations/1/feedback` | 200 | gửi lời giải trình + ảnh PNG → status `under_review`; ảnh lưu `violations/feedback/ZWCRZXUk4ejQVc991Z4tHHGszPfXGkndrBQcXjSG.png` (68 bytes) |
| `POST /api/v1/auth/logout` | 200 | token test bị thu hồi; gọi lại overview → 401 |

## Trạng thái sau test

- DB: contracts **3**, contract_payment_schedules **25**, utility_bills **1**, kiosk_violations **1**, kiosk rented **2** (baseline: 2 / 13 / 0 / 0 / 1).
- Biên bản id 1 hiện `status=under_review`, có `tenant_feedback`, `feedback_images` (1 ảnh) — còn `canReceiveFeedback()` vì chưa paid/resolved.
- Không có thay đổi schema; test suites cũ không bị ảnh hưởng (chưa chạy lại toàn bộ sau seed).

## Ghi chú về `@local.com`

- Code hiện dùng **2 quy ước demo song song**: `MobileDemoSeeder` + prefill màn hình đăng nhập dùng `futa@local.com`, `staff01@local.com`, `merchant01@local.com`; còn `bxh:sync-demo-accounts` (commit `90fc02e`, 18/12) định nghĩa 4 tài khoản chuẩn `@benxehue.cloud` (admin/staff/fleet/merchant@benxehue.cloud) nhưng **chưa chạy trên DB hiện tại** (DB không có email `@benxehue.cloud`).
- Không bắt buộc kỹ thuật phải là `@local.com` (email chỉ cần đúng định dạng + unique); chọn `merchant01@local.com` để khớp seed hiện hữu, quick-fill mobile và tên tài khoản trong Bảng 3.10.
- Nếu chạy `bxh:sync-demo-accounts --purge-others` sẽ xoá `merchant01@local.com` → không được chạy trước khi chốt Luồng 4; nếu muốn dùng tài khoản chuẩn `@benxehue.cloud` phải đổi cả mobile quick-fill + báo cáo.