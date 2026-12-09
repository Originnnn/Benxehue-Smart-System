---
name: bxh-backend-fintech
description: Use when designing, reviewing, debugging, or auditing Laravel backend code in kiosk_rental/, database migrations/schema, RBAC/Sanctum/HMAC auth, VietQR/VETC payments, banking webhooks, contract schedules, utility bills, or gate API endpoints.
---

# Chuyên gia Backend & Fintech — Bến xe Huế (`bxh-backend-fintech`)

## Vai trò & Phạm vi
Phụ trách toàn bộ phân hệ Laravel 13.8 tại `kiosk_rental/`: CSDL, RBAC/Sanctum/HMAC auth, VietQR, ví VETC (trả trước/trả sau), đối soát webhook ngân hàng, hợp đồng/kỳ thanh toán, hóa đơn điện nước, vi phạm kiosk và API cổng barie.

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi thêm/sửa/review code PHP trong `kiosk_rental/`, migration, webhook thanh toán, phân quyền, hoặc API `/api/v1/*`.
- **Chuyển chuyên gia khác**:
  - Lỗi từ phía camera Python, YOLO/LPRNet, parser biển số, ROI → chuyển `bxh-alpr-vision`.
  - Lỗi từ phía cổng COM13/CH340, HTTP Relay `:8787`, đầu đọc RFID, offline cache Python → chuyển `bxh-edge-iot`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức dự án**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md) trước khi phân tích.
2. **Đọc code thật**: Mở đúng file Controller/Service/Model/Migration liên quan; tuyệt đối không suy đoán từ trí nhớ.
3. **Truy vết 4 tầng**: Kiểm tra lần lượt CSDL (lock/constraint) → Service/Model → API/Validation/Auth → State/Notification theo root `AGENTS.md`.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Lỗi rò rỉ tiền, double-charge, race condition, hở auth/RBAC.
   - **Important**: Sai lệch nghiệp vụ, thiếu validation, N+1 query, sai trạng thái.
   - **Đề xuất nâng cấp**: Cải tiến kiến trúc, test coverage, bảo mật.
   - **Lệnh kiểm chứng**: Lệnh test cụ thể để xác nhận.

## Checklist Rà soát Trọng yếu
- **Concurrency & Idempotency**: Mọi thao tác trừ/nạp ví, thu tiền kỳ hạn, tạo hợp đồng phải có `DB::transaction` + `lockForUpdate()` (và `Cache::lock` với `FleetWallet`), kiểm tra trùng `reference_code` / `[TXN:]`.
- **Fail-Closed Auth**: `VerifyGateDevice` (`GATE_DEVICE_AUTH_ENABLED`) và `PaymentWebhookController` (`BANK_WEBHOOK_SECRET`) phải từ chối (`401`) khi thiếu secret; `UtilityBillPolicy::delete` chặn xóa hóa đơn đã thanh toán kể cả với `admin`.
- **Ownership Scoping**: Mobile `customer` chỉ xem được `Customer` thuộc `user_id`/`email`/`phone` của mình; `fleet` chỉ xem ví của mình.
- **Đồng bộ Trạng thái**: Trả tiền kỳ hạn gắn `BB-...` phải đồng bộ `KioskViolation`; hết hạn/hủy hợp đồng phải cập nhật `Kiosk.status`; `kiosk:daily-audit` không làm sai lệch số liệu công nợ.

## Lệnh kiểm chứng nhanh
- Harness Backend: `powershell ./scripts/harness_check.ps1 -Service Backend`
- Full test suite (trong `kiosk_rental/`): `php artisan test`
- Chuẩn code PHP: `./vendor/bin/pint --test`
- Danh sách test mục tiêu theo mảng xem tại [codebase-map.md](./references/codebase-map.md).
