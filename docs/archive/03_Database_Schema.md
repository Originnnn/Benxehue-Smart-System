# Database Schema

> ⚠️ **LƯU TRỮ LỊCH SỬ — SUPERSEDED (2026-12-22).** Bản gốc `docs/03_Database_Schema.md` (2026-07-17) là thiết kế ban đầu, **không còn là nguồn sự thật**; giữ lại để đối chiếu lịch sử. 
> Nguồn hiện hành: [ARCHITECTURE.md](../../ARCHITECTURE.md) · [PROJECT_STATUS.md](../../PROJECT_STATUS.md) · [docs/wiki/README.md](../wiki/README.md) (bám code) · [PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (số đo máy sinh) · [docs/04_API_Contract.md](../04_API_Contract.md).


## 1. Mục tiêu
Thiết kế MySQL schema phục vụ đầy đủ các luồng public portal, request management, contract/payment, user management, audit log và reporting.

## 2. Thực thể chính
- users: tài khoản nội bộ.
- roles: vai trò hệ thống.
- permissions: quyền chi tiết nếu cần mở rộng.
- customers: khách hàng gửi yêu cầu thuê.
- kiosks: thông tin kiosk.
- kiosk_images: ảnh kiosk.
- kiosk_positions: tọa độ hiển thị trên sitemap.
- rental_requests: yêu cầu thuê.
- request_files: file đính kèm yêu cầu.
- request_timeline: lịch sử trạng thái/trao đổi.
- contracts: hợp đồng.
- contract_payment_schedules: lịch thanh toán.
- payments: ghi nhận thanh toán.
- audit_logs: nhật ký thao tác.
- notifications: lịch sử gửi email/thông báo nếu cần.

## 3. Bảng và trường chính
### users
- id, name, email, password_hash, role_id, status, last_login_at, created_at, updated_at

### roles
- id, code, name, description, created_at, updated_at

### customers
- id, name, email, phone, address, verified_at, created_at, updated_at

### kiosks
- id, code, name, description, area, price, status, created_at, updated_at

### kiosk_images
- id, kiosk_id, file_path, alt_text, sort_order, created_at, updated_at

### kiosk_positions
- id, kiosk_id, x, y, width, height, zone, map_version, created_at, updated_at

### rental_requests
- id, reference_code, kiosk_id, customer_id, contact_name, contact_email, contact_phone, desired_start, desired_end, status, assigned_to, note, created_at, updated_at

### request_files
- id, rental_request_id, file_path, file_name, mime_type, file_size, created_at, updated_at

### request_timeline
- id, rental_request_id, actor_id, action, from_status, to_status, note, metadata, created_at, updated_at

### contracts
- id, reference_code, rental_request_id, kiosk_id, customer_id, start_date, end_date, terms, status, total_amount, created_at, updated_at

### contract_payment_schedules
- id, contract_id, due_date, amount, status, paid_at, created_at, updated_at

### payments
- id, contract_id, amount, payment_date, method, receipt_url, note, created_at, updated_at

### audit_logs
- id, user_id, action, target_type, target_id, metadata, created_at, updated_at

## 4. Quan hệ
- role 1-n users.
- customer 1-n rental_requests.
- kiosk 1-n rental_requests.
- kiosk 1-n kiosk_images.
- kiosk 1-1 kiosk_positions.
- rental_request 1-n request_files.
- rental_request 1-n request_timeline.
- rental_request 1-1 contracts trong luồng chuyển đổi MVP.
- contract 1-n contract_payment_schedules.
- contract 1-n payments.
- user 1-n audit_logs.

## 5. Ràng buộc và chỉ mục
- kiosks.code unique.
- rental_requests.reference_code unique.
- contracts.reference_code unique.
- users.email unique.
- payments.amount > 0.
- status fields dùng enum hoặc lookup table tùy implementation.
- Index cho kiosk_id, status, assigned_to, created_at, due_date, zone.

## 6. Quy ước trạng thái
- kiosk.status: available, reserved, rented.
- rental_requests.status: new, in_review, approved, rejected, converted.
- contracts.status: draft, active, expired, cancelled.
- payment_schedule.status: pending, paid, overdue.

## 7. Seed data đề xuất
- 10 đến 20 kiosk mẫu nhiều khu vực.
- 20 đến 50 request ở nhiều trạng thái.
- 5 đến 10 user nội bộ với vai trò khác nhau.
- 1 đến 3 bộ dữ liệu hợp đồng và thanh toán để test dashboard.
