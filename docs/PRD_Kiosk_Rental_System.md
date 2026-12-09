# PRD Kiosk Rental Management System

## 1. Metadata
| Field | Value |
|---|---|
| Project name | Kiosk Rental Management System |
| Author | GitHub Copilot |
| Version | 1.0 |
| Date | 2026-07-16 |
| Contact | project-team@local |

## 2. Overview
### 2.1 Mục tiêu
Xây dựng web application quản lý cho thuê kiosk tại bến xe, tập trung vào quy trình từ xem sơ đồ bến, chọn kiosk, gửi yêu cầu thuê, xử lý yêu cầu, tạo hợp đồng, theo dõi thanh toán và báo cáo cho lãnh đạo. Hệ thống không bao gồm quản lý quầy vé.

### 2.2 Phạm vi MVP
Các hạng mục thuộc MVP:
- Public portal xem sơ đồ bến, danh sách kiosk, chi tiết kiosk và gửi yêu cầu thuê.
- Upload tài liệu kèm captcha và email xác nhận.
- Inbox xử lý yêu cầu cho nhân viên, gán người xử lý và theo dõi timeline trao đổi.
- Tạo hợp đồng từ yêu cầu, quản lý lịch thanh toán và ghi nhận thanh toán.
- CRUD kiosk, quản lý vị trí trên sơ đồ và trạng thái trống/đặt/đang thuê.
- CRUD người dùng, gán role, reset mật khẩu, audit logs.
- Dashboard báo cáo cho lãnh đạo, export CSV/PDF.
- RBAC, audit log, API skeleton và tài liệu triển khai.

### 2.3 Kết quả bàn giao
- Source code frontend/backend chạy được.
- API skeleton có cấu trúc rõ ràng cho các luồng chính.
- Database schema và seed data mẫu.
- Tài liệu triển khai, ERD, checklist nghiệm thu, OpenAPI skeleton.
- Bản MVP deploy được trên staging.

## 3. Actors & RBAC
### 3.1 Tác nhân
- Khách hàng: xem thông tin kiosk, gửi yêu cầu thuê, theo dõi trạng thái yêu cầu.
- Nhân viên: tiếp nhận, xử lý yêu cầu, tạo hợp đồng, ghi nhận thanh toán, cập nhật thông tin vận hành.
- Admin: quản lý tài khoản người dùng, phân quyền, reset mật khẩu, xem audit log.
- Lãnh đạo: chỉ xem báo cáo và dashboard tình trạng kiosk, không can thiệp dữ liệu giao dịch.

### 3.2 Bảng mapping quyền
| Chức năng | Khách hàng | Nhân viên | Admin | Lãnh đạo |
|---|---:|---:|---:|---:|
| Xem sitemap | Yes | Yes | Yes | Yes |
| Xem danh sách kiosk | Yes | Yes | Yes | Yes |
| Xem chi tiết kiosk | Yes | Yes | Yes | Yes |
| Tạo yêu cầu thuê | Yes | No | No | No |
| Upload file yêu cầu | Yes | No | No | No |
| Xem danh sách yêu cầu | Own only | Yes | Yes | Read only |
| Cập nhật/gán yêu cầu | No | Yes | Yes | No |
| Tạo hợp đồng | No | Yes | Yes | No |
| Ghi nhận thanh toán | No | Yes | Yes | No |
| CRUD kiosk | No | Yes | Yes | No |
| CRUD user | No | No | Yes | No |
| Xem audit logs | No | No | Yes | No |
| Xem dashboard báo cáo | No | No | No | Yes |
| Export báo cáo | No | No | No | Yes |

### 3.3 Quy tắc bảo mật
- Mọi endpoint nội bộ phải kiểm tra JWT hợp lệ và role tương ứng.
- Public endpoints chỉ mở cho luồng xem và tạo yêu cầu thuê.
- Ghi audit log cho hành động nhạy cảm: tạo/cập nhật/xóa kiosk, user, contract, payment, request assignment, export báo cáo.
- Tách rõ quyền xem và quyền thao tác; lãnh đạo chỉ có read-only.
- File upload phải kiểm tra kích thước, mime type và scan virus.

## 4. Functional Requirements
### 4.1 Public Portal
#### Mô tả
Khách hàng xem sơ đồ bến tương tác, chọn kiosk theo khu vực/trạng thái, xem chi tiết kiosk, gửi yêu cầu thuê kèm file đính kèm và captcha, nhận email xác nhận.

#### User stories
- Là khách hàng, tôi muốn xem sơ đồ bến để biết kiosk nào còn trống.
- Là khách hàng, tôi muốn xem chi tiết kiosk để đánh giá vị trí và giá thuê.
- Là khách hàng, tôi muốn gửi yêu cầu thuê và upload hồ sơ để được phản hồi.
- Là khách hàng, tôi muốn nhận email xác nhận sau khi gửi yêu cầu.

#### Acceptance criteria
- Sitemap hiển thị kiosk đúng vị trí overlay.
- Khi chọn kiosk, trang chi tiết hiển thị giá, ảnh, trạng thái và mô tả.
- Form yêu cầu kiểm tra bắt buộc trường, captcha và file upload.
- Request tạo thành công trả về mã tham chiếu.
- Email xác nhận được gửi trong thời gian quy ước.

### 4.2 Request Management
#### Mô tả
Nhân viên xem danh sách yêu cầu, lọc theo trạng thái/kiosk/khu vực, gán người xử lý, cập nhật trạng thái, trao đổi theo timeline và chuyển yêu cầu sang hợp đồng.

#### User stories
- Là nhân viên, tôi muốn xem danh sách yêu cầu theo trạng thái để ưu tiên xử lý.
- Là nhân viên, tôi muốn gán yêu cầu cho đồng nghiệp để phối hợp.
- Là nhân viên, tôi muốn tạo hợp đồng từ yêu cầu đã duyệt.

#### Acceptance criteria
- Danh sách có filter, sort, pagination.
- Mỗi thay đổi trạng thái đều ghi timeline và audit log.
- Chỉ role được phép mới thao tác gán/cập nhật.

### 4.3 Kiosk Management
#### Mô tả
CRUD kiosk, quản lý ảnh, mô tả, giá, trạng thái trống/đặt/đang thuê và tọa độ trên sơ đồ.

#### User stories
- Là nhân viên/admin, tôi muốn thêm kiosk mới để mở rộng sơ đồ.
- Là nhân viên/admin, tôi muốn cập nhật tọa độ kiosk để phản ánh đúng sơ đồ.

#### Acceptance criteria
- Tạo/sửa/xóa kiosk có validate dữ liệu và audit log.
- Trạng thái kiosk đồng bộ với hợp đồng/yêu cầu.
- Ảnh kiosk được lưu và kiểm tra định dạng/kích thước.

### 4.4 Contract & Payments
#### Mô tả
Tạo hợp đồng từ yêu cầu, quản lý thời hạn, lịch thanh toán, ghi nhận thanh toán và nhắc hạn.

#### User stories
- Là nhân viên, tôi muốn tạo hợp đồng từ yêu cầu đã duyệt.
- Là nhân viên, tôi muốn ghi nhận thanh toán để theo dõi công nợ.
- Là hệ thống, tôi muốn nhắc hạn thanh toán để giảm trễ hạn.

#### Acceptance criteria
- Hợp đồng liên kết request_id, kiosk_id, customer_id.
- Thanh toán cập nhật trạng thái hợp đồng và lịch thanh toán.
- Có tác vụ nhắc hạn theo lịch định kỳ.

### 4.5 User Management
#### Mô tả
Admin quản lý user, gán role, reset password, khóa/mở tài khoản và xem audit log.

#### User stories
- Là admin, tôi muốn tạo user mới và gán role phù hợp.
- Là admin, tôi muốn reset password để hỗ trợ vận hành.
- Là admin, tôi muốn xem audit log để truy vết thay đổi.

#### Acceptance criteria
- CRUD user chỉ cho admin.
- Reset password tạo token/email kích hoạt.
- Audit log có user_id, action, target_type, target_id, timestamp, metadata.

### 4.6 Reports for Leadership
#### Mô tả
Lãnh đạo xem báo cáo doanh thu, occupancy, thời gian xử lý, tỷ lệ chuyển đổi, số yêu cầu mới và export CSV/PDF.

#### User stories
- Là lãnh đạo, tôi muốn xem doanh thu theo tháng để đánh giá hiệu quả.
- Là lãnh đạo, tôi muốn xem occupancy theo khu vực để ra quyết định.
- Là lãnh đạo, tôi muốn export báo cáo để trình bày nội bộ.

#### Acceptance criteria
- Dashboard lọc theo khoảng thời gian.
- Data trên chart khớp DB/seed.
- Export CSV/PDF hoạt động với dữ liệu đang lọc.

## 5. API Contract Skeleton
### 5.1 Nguyên tắc chung
- Trả JSON thống nhất với `success`, `data`, `error`.
- Endpoint nội bộ yêu cầu `Authorization: Bearer <token>`.
- Public portal chỉ mở cho các endpoint xem và tạo yêu cầu.
- Phân trang dùng `page`, `pageSize`; filter theo query string.

### 5.2 Danh sách endpoint chính
| Method | Path | Mục đích | Request/Response tóm tắt |
|---|---|---|---|
| GET | /api/sitemap | Trả về cấu trúc sơ đồ bến | Response: zones, kiosks, positions |
| GET | /api/kiosks | Danh sách kiosk theo filter status/area | Query: status, area, page, pageSize |
| GET | /api/kiosks/{id} | Chi tiết kiosk | Response: kiosk, images, position, status |
| POST | /api/requests | Tạo yêu cầu thuê public | Body: kiosk_id, contact_info, desired dates, files, captcha |
| GET | /api/requests | Danh sách yêu cầu cho nhân viên | Query: status, assigned_to, date range |
| GET | /api/requests/{id} | Chi tiết yêu cầu | Response: request, timeline, files |
| PATCH | /api/requests/{id} | Cập nhật trạng thái / gán nhân viên | Body: status, assigned_to, note |
| POST | /api/contracts | Tạo hợp đồng từ yêu cầu | Body: request_id, terms, dates, pricing |
| GET | /api/contracts/{id} | Chi tiết hợp đồng | Response: contract, payment schedule |
| POST | /api/payments | Ghi nhận thanh toán | Body: contract_id, amount, method, receipt |
| GET | /api/reports/revenue | Báo cáo doanh thu | Query: from, to, zone, export |
| GET | /api/reports/occupancy | Báo cáo tỷ lệ lấp đầy | Query: from, to, zone |
| GET | /api/users | Danh sách user | Admin only |
| POST | /api/users | Tạo user mới | Admin only |
| PUT | /api/users/{id} | Cập nhật user | Admin only |
| DELETE | /api/users/{id} | Xóa/khóa user | Admin only |
| GET | /api/audit-logs | Audit logs | Admin only |

### 5.3 Mã lỗi phổ biến
- 401 Unauthorized: thiếu hoặc sai token.
- 403 Forbidden: không đủ quyền role.
- 404 Not Found: resource không tồn tại.
- 413 Payload Too Large: file upload vượt giới hạn.
- 500 Internal Server Error: lỗi hệ thống.

### 5.4 JSON mẫu ngắn
```json
{
  "success": true,
  "data": {
    "id": 123,
    "status": "pending"
  }
}
```

## 6. Data Model
### 6.1 Bảng chính và trường bắt buộc
| Bảng | Trường bắt buộc |
|---|---|
| Kiosk | id, code, name, description, area, price, status, images[], position{x,y,width,height}, created_at, updated_at |
| YeuCauThue | id, kiosk_id, customer_id, contact_info{name,email,phone}, desired_start, desired_end, files[], status, assigned_to, timeline[], created_at |
| KhachHang | id, name, email, phone, address, verified, created_at |
| HopDong | id, request_id, kiosk_id, customer_id, start_date, end_date, terms, status, created_at |
| ThanhToan | id, contract_id, amount, date, method, receipt_url, created_at |
| NguoiDung | id, name, email, role, status, password_hash, created_at |
| AuditLog | id, user_id, action, target_type, target_id, timestamp, metadata |
| SitemapPositions | kiosk_id, x, y, width, height, zone |

### 6.2 Gợi ý ràng buộc
- Kiosk.code unique.
- Kiosk.status chỉ nhận: available, reserved, rented.
- YeuCauThue.status chỉ nhận: new, in_review, approved, rejected, converted.
- HopDong.status chỉ nhận: draft, active, expired, cancelled.
- ThanhToan.amount > 0.

## 7. Sitemap Format
### 7.1 Định dạng đề xuất
Ưu tiên JSON nhẹ theo cấu trúc `x, y, width, height, zone` cho mỗi kiosk. Nếu cần chuẩn hóa không gian hoặc tái sử dụng bản đồ ngoài, có thể nâng cấp sang GeoJSON, nhưng MVP nên dùng JSON overlay để đơn giản và dễ chỉnh tay.

### 7.2 Ví dụ JSON
```json
{
  "backgroundImage": "/maps/station-floor.png",
  "zones": [
    { "id": "A", "name": "Khu A" }
  ],
  "kiosks": [
    { "kioskId": 1, "x": 120, "y": 80, "width": 140, "height": 90, "zone": "A" }
  ]
}
```

### 7.3 Cách client render overlay
- Client tải background map và JSON positions.
- Render ảnh nền ở tỷ lệ cố định, sau đó vẽ kiosk bằng absolute positioning.
- Tooltip/popover hiển thị trạng thái và giá khi hover/click.
- Admin mode cho phép drag/drop để chỉnh tọa độ và lưu lại.

## 8. Acceptance Criteria & Test Cases
### 8.1 Acceptance criteria
- AC-01: `POST /api/requests` trả `201` và `request_id`; email xác nhận gửi trong 1 phút.
- AC-02: Khách có thể tra cứu trạng thái yêu cầu bằng mã hoặc khi đăng nhập.
- AC-03: Nhân viên gán yêu cầu thành công; trạng thái lưu và timeline cập nhật.
- AC-04: Tạo hợp đồng từ yêu cầu liên kết `request_id` và lưu thành công.
- AC-05: Admin tạo user mới, user nhận email kích hoạt; role áp dụng ngay.
- AC-06: Lãnh đạo lọc báo cáo theo khoảng thời gian; dữ liệu và export CSV khớp DB.

### 8.2 Test cases mẫu
| Test case | Input | Expected result |
|---|---|---|
| TC1 | Upload file vượt giới hạn | API trả 413 Payload Too Large |
| TC2 | Nhân viên gọi DELETE /api/users/{id} | API trả 403 Forbidden |
| TC3 | Lãnh đạo lọc báo cáo tháng 6 | Chart hiển thị doanh thu đúng seed data |
| TC4 | Tạo hợp đồng mới | Audit log lưu user_id, action=create_contract, target_id, timestamp |

## 9. KPI & Dashboard
### 9.1 KPI cần hiển thị
- Doanh thu theo tháng: total, new contracts.
- Tỷ lệ lấp đầy kiosk: occupied / total.
- Thời gian xử lý yêu cầu trung bình.
- Tỷ lệ chuyển đổi yêu cầu -> hợp đồng.
- Số yêu cầu mới theo tuần.

### 9.2 Widget dashboard
- Revenue chart.
- Occupancy gauge.
- Request funnel.
- Top zones by revenue.
- Export CSV/PDF cho báo cáo lọc hiện tại.

## 10. Non-functional Requirements
### 10.1 Bảo mật
- JWT + refresh token.
- HTTPS bắt buộc.
- RBAC kiểm tra trên mọi endpoint.
- Input validation và rate limiting cơ bản.
- File upload giới hạn kích thước, whitelist mime types, virus scan.

### 10.2 Performance
- Cache `GET /api/sitemap`.
- Pagination cho danh sách dài.
- Sitemap tải dưới 2 giây với 200 kiosk.

### 10.3 Vận hành
- Backup DB hằng ngày.
- Có staging environment.
- Audit logging cho hành động nhạy cảm.

## 11. Timeline 9 tuần
| Tuần | Nhiệm vụ | Deliverables |
|---|---|---|
| 1 | Yêu cầu chi tiết, ERD, API spec, xác định MVP | PRD draft, ERD draft, API skeleton |
| 2 | UI/UX sơ đồ bến, skeleton project | Wireframe, base repo structure |
| 3 | Public portal: sitemap, kiosks, form yêu cầu | Sitemap + kiosk detail + request form |
| 4 | Lưu request, upload file, captcha, email xác nhận | Public portal MVP |
| 5 | Inbox nhân viên, gán xử lý, email thông báo | Request management MVP |
| 6 | Hợp đồng, lịch thanh toán, ghi nhận thanh toán | Contract/payment MVP |
| 7 | Dashboard báo cáo, RBAC, audit log | Admin/leadership features |
| 8 | Kiểm thử tích hợp, sửa lỗi, tối ưu UX | QA fixes, hardening |
| 9 | Staging deploy, thử nghiệm nội bộ, hoàn thiện tài liệu | Release candidate, handover package |

## 12. Deliverables khi bàn giao
- Mã nguồn frontend/backend.
- README triển khai.
- Script tạo DB + seed.
- OpenAPI/Swagger skeleton.
- ERD PNG hoặc ASCII/Markdown.
- Demo video ngắn nếu khả thi.
- Báo cáo nghiệm thu theo acceptance criteria.

## 13. Risks & Mitigation
| Rủi ro | Mitigation |
|---|---|
| Bản đồ bến không chính xác | Dùng raster + overlay JSON; admin chỉnh tọa độ thủ công |
| Thiếu dữ liệu test | Seed dữ liệu giả phong phú, bao phủ nhiều trạng thái |
| Tích hợp email/SMS phức tạp | Mock service trong dev; dùng provider phổ biến như SendGrid |
| Phạm vi quá lớn so với 9 tuần | Ưu tiên MVP, chia nhỏ task, chuyển phần mở rộng sang phase 2 |

## 14. Checklist nghiệm thu PRD
- [ ] Có metadata.
- [ ] Có overview và phạm vi MVP.
- [ ] Có actors và RBAC.
- [ ] Có functional requirements chi tiết.
- [ ] Có API list và mã lỗi.
- [ ] Có data model và trường bắt buộc.
- [ ] Có acceptance criteria và test cases.
- [ ] Có KPI/dashboard.
- [ ] Có non-functional requirements.
- [ ] Có timeline 9 tuần.
- [ ] Có deliverables.
- [ ] Có risks & mitigation.

## 15. Appendix
### 15.1 Mẫu request/response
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

### 15.2 Mẫu response tạo yêu cầu
```json
{
  "success": true,
  "data": {
    "id": 9001,
    "status": "new",
    "reference_code": "RQ-20260716-9001"
  }
}
```

### 15.3 OpenAPI placeholder
- Paths: `/api/sitemap`, `/api/kiosks`, `/api/requests`, `/api/contracts`, `/api/payments`, `/api/reports/*`, `/api/users`, `/api/audit-logs`.
- Schemas: Kiosk, YeuCauThue, HopDong, ThanhToan, NguoiDung, AuditLog.

### 15.4 ERD ASCII
erDiagram
    roles ||--o{ users : "has"
    users ||--o{ "audit.logs" : "generates"
    users ||--o{ "rental.requests" : "assigned_to"
    customers ||--o{ "rental.requests" : "submits"
    kiosks ||--o{ "rental.requests" : "receives"
    kiosks ||--o{ "kiosk.images" : "has"
    kiosks ||--|| "kiosk.positions" : "located_at"
    "rental.requests" ||--o{ "request.files" : "contains"
    "rental.requests" ||--o{ "request.timeline" : "tracks"
    "rental.requests" ||--|| contracts : "converts_to"
    contracts ||--o{ "contract.payment.schedules" : "has"
    contracts ||--o{ payments : "receives"

    roles {
        int id PK
        string code
        string name
        string description
        datetime created_at
        datetime updated_at
    }

    users {
        int id PK
        string name
        string email
        string password_hash
        int role_id FK
        string status
        datetime last_login_at
        datetime created_at
        datetime updated_at
    }

    customers {
        int id PK
        string name
        string email
        string phone
        string address
        datetime verified_at
        datetime created_at
        datetime updated_at
    }

    kiosks {
        int id PK
        string code
        string name
        string description
        float area
        float price
        string status
        datetime created_at
        datetime updated_at
    }

    "kiosk.images" {
        int id PK
        int kiosk_id FK
        string file_path
        string alt_text
        int sort_order
        datetime created_at
        datetime updated_at
    }

    "kiosk.positions" {
        int id PK
        int kiosk_id FK
        float x
        float y
        float width
        float height
        string zone
        string map_version
        datetime created_at
        datetime updated_at
    }

    "rental.requests" {
        int id PK
        string reference_code
        int kiosk_id FK
        int customer_id FK
        string contact_name
        string contact_email
        string contact_phone
        date desired_start
        date desired_end
        string status
        int assigned_to FK
        string note
        datetime created_at
        datetime updated_at
    }

    "request.files" {
        int id PK
        int rental_request_id FK
        string file_path
        string file_name
        string mime_type
        float file_size
        datetime created_at
        datetime updated_at
    }

    "request.timeline" {
        int id PK
        int rental_request_id FK
        int actor_id
        string action
        string from_status
        string to_status
        string note
        string metadata
        datetime created_at
        datetime updated_at
    }

    contracts {
        int id PK
        string reference_code
        int rental_request_id FK
        int kiosk_id FK
        int customer_id FK
        date start_date
        date end_date
        string terms
        string status
        float total_amount
        datetime created_at
        datetime updated_at
    }

    "contract.payment.schedules" {
        int id PK
        int contract_id FK
        date due_date
        float amount
        string status
        datetime paid_at
        datetime created_at
        datetime updated_at
    }

    payments {
        int id PK
        int contract_id FK
        float amount
        date payment_date
        string method
        string receipt_url
        string note
        datetime created_at
        datetime updated_at
    }

    "audit.logs" {
        int id PK
        int user_id FK
        string action
        string target_type
        int target_id
        string metadata
        datetime created_at
        datetime updated_at
    }
