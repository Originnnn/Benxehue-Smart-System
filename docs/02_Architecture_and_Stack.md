# Architecture and Stack

## 1. Mục tiêu kiến trúc
Thiết kế hệ thống theo hướng dễ triển khai, dễ bảo trì, tách rõ public portal và khu vực nội bộ, đồng thời phù hợp với MVP trong 9 tuần.

## 2. Stack đề xuất
### Frontend
- Laravel Blade cho các màn hình quản trị và public portal cơ bản.
- Chart.js cho dashboard biểu đồ.
- Alpine.js hoặc JavaScript thuần cho tương tác nhẹ như filter, modal, drag/drop tọa độ.

### Backend
- PHP 8.x.
- Laravel 11.
- Laravel Sanctum hoặc JWT package phù hợp cho access + refresh token theo yêu cầu bảo mật.
- Queue/Job của Laravel cho email, nhắc hạn thanh toán, xử lý nền.

### Database
- MySQL 8.
- Migration và seeding chuẩn Laravel.

### Storage and Integrations
- Local storage trong dev, S3-compatible storage cho file upload ở staging/production.
- Email provider như SMTP/SendGrid/Mailgun tùy môi trường.
- Export CSV/PDF bằng package Laravel phù hợp.

## 3. Kiến trúc tổng thể
```mermaid
flowchart LR
  U[Public User] --> FE[Laravel UI]
  S[Staff/Admin/Lead] --> FE
  FE --> API[Laravel Application Layer]
  API --> DB[(MySQL)]
  API --> FS[(File Storage)]
  API --> Q[Queue/Jobs]
  Q --> MAIL[Email Service]
  API --> REP[Reports & Export]
```

## 4. Phân lớp ứng dụng
- Presentation layer: controller, form request, view, view model.
- Application layer: service xử lý request, contract, payment, report.
- Domain/data layer: model, repository/query scope, policy, event.
- Infrastructure layer: storage, mail, queue, export, audit logging.

## 5. Nguyên tắc kiến trúc
- Public portal chỉ mở các màn hình xem và tạo yêu cầu.
- Nội bộ bắt buộc đăng nhập và kiểm tra role.
- Các hành động nhạy cảm phải ghi audit log.
- Luồng dài như email xác nhận, nhắc hạn thanh toán, export báo cáo nên chạy queue.
- Sitemap và danh sách kiosk cần cache để bảo đảm tốc độ.

## 6. Tổ chức module
- Public: sitemap, kiosk listing, kiosk detail, request form.
- Requests: inbox, assignment, timeline, status flow.
- Kiosks: CRUD kiosk, position, images, status.
- Contracts: create, detail, payment schedule.
- Payments: record, receipt, reminders.
- Users and RBAC: user CRUD, roles, permissions, reset password.
- Reports: revenue, occupancy, funnel, export.
- Audit: event log, filter, detail view.

## 7. Cơ chế bảo mật
- JWT access token và refresh token.
- Middleware kiểm tra role theo route.
- Rate limiting cho public endpoints và upload.
- Validation đầu vào ở request layer.
- Scan file upload và giới hạn kích thước.

## 8. Triển khai
- Dev: Docker Compose hoặc môi trường local PHP/MySQL.
- Staging: môi trường kiểm thử với dữ liệu seed.
- Production: tách app, DB, storage, mail service.
