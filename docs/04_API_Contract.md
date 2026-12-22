# API Contract

## 1. Nguyên tắc chung
- REST API trả JSON thống nhất với `success`, `data`, `error`.
- Nội bộ yêu cầu `Authorization: Bearer <token>`.
- Public endpoints chỉ mở cho xem và tạo yêu cầu thuê.
- Pagination dùng `page` và `pageSize`.
- Filter truyền qua query string.

## 2. Response format
```json
{
  "success": true,
  "data": {},
  "error": null
}
```

## 3. Endpoint chính
### Public
- GET /api/sitemap
- GET /api/kiosks
- GET /api/kiosks/{id}
- POST /api/requests
- GET /api/requests/{reference_code}

### Internal
- GET /api/requests
- GET /api/requests/{id}
- PATCH /api/requests/{id}
- POST /api/contracts
- GET /api/contracts/{id}
- POST /api/payments
- GET /api/reports/revenue
- GET /api/reports/occupancy
- GET /api/users
- POST /api/users
- PUT /api/users/{id}
- DELETE /api/users/{id}
- GET /api/audit-logs

## 4. Đặc tả ngắn từng nhóm
### 4.1 Sitemap
- GET /api/sitemap
- Response gồm background image, zones, kiosk positions, trạng thái kiosk.

### 4.2 Kiosks
- GET /api/kiosks hỗ trợ status, area, keyword, page, pageSize.
- GET /api/kiosks/{id} trả kiosk, images, position, status.

### 4.3 Requests
- POST /api/requests tạo yêu cầu thuê public.
- Body gồm kiosk_id, contact_info, desired_start, desired_end, captcha, files.
- GET /api/requests dùng cho nội bộ với filter status, assigned_to, date range.
- PATCH /api/requests/{id} cập nhật status, assigned_to, note.

### 4.4 Contracts
- POST /api/contracts tạo hợp đồng từ request đã duyệt.
- GET /api/contracts/{id} trả contract và payment schedule.

### 4.5 Payments
- POST /api/payments ghi nhận thanh toán.
- Body gồm contract_id, amount, payment_date, method, receipt_url.

### 4.6 Reports
- GET /api/reports/revenue hỗ trợ from, to, zone, export.
- GET /api/reports/occupancy hỗ trợ from, to, zone.

### 4.7 Users and Audit
- CRUD user chỉ cho admin.
- `POST /api/users` (và form `POST /admin/users`) sinh mật khẩu tạm, trả `data.temp_password`; user có `must_change_password=true` và bắt buộc đổi mật khẩu trước khi dùng nghiệp vụ. Client không tự đặt mật khẩu khi tạo.
- `users.email` và `users.phone` là duy nhất; mobile đăng nhập được bằng email hoặc số điện thoại.
- `DELETE /api/users/{id}` chỉ khóa mềm tài khoản (`status=0`), không xóa cứng; áp dụng bảo vệ tự khóa/admin cuối như `/admin/users`.
- GET /api/audit-logs lọc theo user, action, target_type, date range.

### 4.8 VETC top-up orders & IPN (18/12)

Tất cả endpoint dưới đây yêu cầu `auth:sanctum` + `check.status` + `check.password` (nhóm URL `/public/vetc/*` chỉ giữ tên legacy, không phải truy cập ẩn danh).

- `GET /api/v1/public/vetc/lookup?keyword=...` — chỉ đọc, **không trả QR** (`data.topup_qr = null`). Fleet chỉ thấy ví của mình; admin/staff tra cứu theo quyền hiện có.
- `POST /api/v1/fleet/wallets/{id}/topup-qr` — body `{ "amount": 100000..100000000 }`. Chỉ fleet sở hữu ví được gọi. Tạo một `wallet_topup_orders` trạng thái `pending`, trả `data` gồm `topup_code`, `status`, `expires_at`, `expires_in_seconds`, `transfer_syntax = "NAP TOPUP_<ULID>"`, `emvco_payload`, `wallet_code`, `operator_name`. Không nhận `plate_number`.
- `POST /api/v1/public/vetc/topup-qr` — body `{ "wallet_code" | "keyword", "amount" }`; chỉ khớp **chính xác** mã ví hoặc biển số đã chuẩn hóa; không nhận `plate_number`; cùng điều kiện chủ ví như trên.
- `GET /api/v1/fleet/topup-orders/{topupCode}` — chủ ví hoặc admin được xem; fleet khác/staff trả 403. `data.order.status` ∈ `pending|paid|expired|review|cancelled`; `data.order` có `topup_code`, `amount`, `expires_at`, `paid_at`, `wallet_code`; `data.wallet` là tóm tắt ví hiện tại. Server tự chuyển `pending → expired` khi quá `expires_at`.
- `POST /api/v1/payment/webhook` / `POST /api/v1/webhook/banking-ipn` — không đổi auth fail-closed. Nhánh nạp ví ghi `bank_ipn_events` trước; `external_transaction_id` là unique toàn cục. Cùng mã + cùng nội dung/số tiền trả lại response cũ (thành công → `action=idempotent_duplicate`, không cộng lại). Cùng mã + khác nội dung/số tiền → `409 action=idempotency_conflict`.
- Nhánh nạp ví thành công (`order` đúng tiền, còn hạn, ví active) trả `200 action=wallet_topup` kèm `data.topup_code`. Trường hợp không thể tự cộng tiền luôn được nối vào event `review`: `amount_mismatch` / `order_expired` / `wallet_inactive` trả 422; `order_already_paid` (phát sinh giao dịch mới cho đơn đã trả) trả 200 kèm `review_required=true`; mã không tồn tại trả 404 `wallet_not_found`. Các phản hồi đều có `review_required=true` khi cần đối soát.
- Đường tương thích cũ vẫn nhận nội dung `NAP <wallet_code>` hoặc `NAP <biển số chuẩn hóa>` (ví dụ `NAP 75B-012.34`) nhưng phân giải **chính xác**, không dùng `operator_name LIKE`; webhook vẫn ghi inbox và cộng đúng một lần.

## 5. Mã lỗi
- 401 Unauthorized: thiếu hoặc sai token.
- 403 Forbidden: không đủ quyền.
- 404 Not Found: không tìm thấy resource.
- 413 Payload Too Large: file upload vượt giới hạn.
- 422 Unprocessable Entity: validate thất bại.
- 500 Internal Server Error: lỗi hệ thống.

## 6. Ví dụ request tạo yêu cầu
```json
{
  "kiosk_id": 101,
  "contact_info": {
    "name": "Nguyen Van A",
    "email": "a@example.com",
    "phone": "0900000000"
  },
  "desired_start": "2026-08-01",
  "desired_end": "2027-07-31"
}
```

## 7. Ví dụ response
```json
{
  "success": true,
  "data": {
    "id": 9001,
    "status": "new",
    "reference_code": "RQ-20260716-9001"
  },
  "error": null
}
```

## 8. Ghi chú OpenAPI
- Dùng OpenAPI 3.0.
- Tách schema cho Kiosk, RentalRequest, Contract, Payment, User, AuditLog.
- Public và internal nên được mô tả bằng tag riêng.
