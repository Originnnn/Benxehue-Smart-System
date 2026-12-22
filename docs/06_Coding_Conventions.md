# Coding Conventions

## 1. Mục tiêu
Thống nhất cách đặt tên, tổ chức mã và cách xử lý nghiệp vụ để dự án Laravel dễ đọc, dễ mở rộng và dễ bàn giao.

## 2. Ngôn ngữ và framework
- PHP 8.3+ (ràng buộc `composer.json`; bản đo hiện tại ở `docs/reports/PROJECT_FACTS.md` mục 6).
- Laravel 13.x (`laravel/framework` `^13.8`).
- MySQL 8.
- Blade, Alpine.js hoặc JavaScript thuần cho UI tương tác nhẹ.
- Chart.js cho dashboard.

## 3. Quy ước đặt tên
- Class: PascalCase.
- Method, variable: camelCase.
- Database table: snake.case số nhiều.
- Database column: snake_case.
- Enum/code value: lowercase, dùng dấu gạch dưới nếu cần.
- Route name: dot notation, ví dụ requests.index.

## 4. Tổ chức code
- Controller chỉ xử lý request/response.
- Business logic đặt trong service class.
- Validation dùng Form Request.
- Query phức tạp gom vào query scope hoặc repository.
- Reusable component tách thành partial hoặc component class.

## 5. Xử lý validation
- Validate ở tầng request.
- Trả thông báo lỗi rõ ràng, không chung chung.
- File upload phải kiểm tra size, mime type, số lượng file.
- Các field bắt buộc trong PRD phải có rule tương ứng.

## 6. Error handling
- API trả cấu trúc thống nhất.
- Không lộ stack trace ra client.
- Log lỗi hệ thống đầy đủ để debug.
- Dùng HTTP status code đúng ngữ nghĩa.

## 7. Audit and logging
- Ghi audit log cho tạo, sửa, xóa kiosk, user, contract, payment, request assignment và export báo cáo.
- Log cần chứa user, action, target_type, target_id, metadata, timestamp.

## 8. Security
- Áp dụng authorization theo role và permission.
- Không hardcode secret trong source code.
- Dùng env cho DB, mail, storage, queue.
- Rate limit cho endpoint public và upload.

## 9. Database conventions
- Tên khóa ngoại dùng {table}_id.
- Timestamp chuẩn created_at, updated_at.
- Soft delete chỉ dùng khi thật sự cần truy vết.
- Index cho các cột lọc nhiều như status, assigned_to, zone, created_at.

## 10. Git and review
- Mỗi pull request nên tập trung một nhóm thay đổi liên quan.
- Không gộp refactor lớn với feature chính nếu tránh được.
- Commit message mô tả rõ hành động và phạm vi.
