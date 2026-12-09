# Task Breakdown

## 1. Mục tiêu kế hoạch
Chia work thành 9 tuần theo PRD để có thể triển khai MVP có kiểm soát, theo đúng thứ tự ưu tiên: nền tảng, public portal, request flow, contract/payment, admin/reporting, hardening và bàn giao.

## 2. Nguyên tắc chia việc
- Mỗi tuần phải có deliverable rõ ràng.
- Không kéo các việc phụ làm chậm luồng nghiệp vụ chính.
- Ưu tiên hoàn tất skeleton và data model trước khi đi sâu UI.
- Mọi chức năng nhạy cảm phải có audit log và quyền truy cập ngay từ đầu.

## 3. Kế hoạch theo tuần
### Tuần 1: Phân tích và nền tảng
- Chốt scope MVP.
- Hoàn thiện PRD, ERD, API skeleton.
- Dựng repo, cấu trúc Laravel, môi trường MySQL.
- Thiết lập auth, role, migration cơ bản.

### Tuần 2: Kiến trúc UI và skeleton ứng dụng
- Dựng layout public và internal.
- Tạo sitemap page, kiosk list page, kiosk detail page wireframe.
- Dựng dashboard layout và navigation.
- Chuẩn hóa coding convention và component cơ bản.

### Tuần 3: Public portal
- Xây màn hình sitemap với overlay vị trí kiosk.
- Xây danh sách kiosk theo filter.
- Xây chi tiết kiosk.
- Xây form gửi yêu cầu thuê.

### Tuần 4: Request intake
- Upload file đính kèm.
- Captcha và validate dữ liệu.
- Tạo request, sinh mã tham chiếu.
- Gửi email xác nhận cho khách.

### Tuần 5: Request management
- Inbox danh sách yêu cầu cho nhân viên.
- Filter, sort, pagination.
- Gán người xử lý.
- Timeline trạng thái và ghi audit log.

### Tuần 6: Contract and payment
- Tạo hợp đồng từ request.
- Quản lý lịch thanh toán.
- Ghi nhận thanh toán.
- Đồng bộ trạng thái kiosk và hợp đồng.

### Tuần 7: User management and reports
- CRUD user.
- Gán role và reset mật khẩu.
- Xây dashboard báo cáo doanh thu, occupancy, funnel.
- Export CSV/PDF.

### Tuần 8: Hardening and QA
- Kiểm thử tích hợp.
- Sửa lỗi nghiệp vụ và UX.
- Tối ưu performance sitemap và danh sách dài.
- Rà soát security và audit log.

### Tuần 9: Staging and handover
- Deploy staging.
- Kiểm tra dữ liệu seed.
- Hoàn thiện README, tài liệu triển khai và checklist nghiệm thu.
- Chốt bản release candidate.

## 4. Deliverables theo nhóm
- Product docs: PRD, architecture, database, API, UI, coding convention, task breakdown.
- Application: frontend, backend, auth, RBAC, audit log.
- Data: migrations, seeders, schema docs.
- Reports: dashboard, export, KPI.
- Handover: README, deploy guide, checklist nghiệm thu.

## 5. Rủi ro tiến độ
- Nếu phần sitemap hoặc upload phức tạp hơn dự kiến, ưu tiên hoàn thành luồng request trước.
- Nếu report dashboard phát sinh nhiều yêu cầu, giữ ở mức KPI cốt lõi trong MVP.
- Nếu email provider chưa sẵn sàng, dùng mock service trong dev và staging.
