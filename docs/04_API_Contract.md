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
- GET /api/audit-logs lọc theo user, action, target_type, date range.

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
