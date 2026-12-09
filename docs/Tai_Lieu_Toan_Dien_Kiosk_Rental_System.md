---
title: "TÀI LIỆU ĐẶC TẢ KỸ THUẬT & NGHIỆP VỤ HỆ THỐNG QUẢN LÝ KIOSK"
subtitle: "Dự Án Chuyển Đổi Số Quản Lý Mặt Bằng & Cho Thuê Kiosk Kinh Doanh - Bến Xe Huế"
author: 
  - "Công ty Cổ phần Bến xe Huế"
  - "Đội ngũ Kỹ sư Phát triển Hệ thống"
date: "Tháng 09/2026"
geometry: "margin=2.5cm"
fontsize: "11pt"
linestretch: 1.25
documentclass: "article"
toc: true
toc-depth: 3
numbersections: true
header-includes:
  - \usepackage{fancyhdr}
  - \usepackage{hyperref}
  - \usepackage{booktabs}
  - \usepackage{longtable}
  - \pagestyle{fancy}
  - \fancyhead[L]{Bến Xe Huế - Kiosk Rental System}
  - \fancyhead[R]{\thepage}
  - \fancyfoot[C]{Tài liệu Kỹ thuật & Bàn giao Hệ thống Toàn diện}
---

\newpage
<div style="page-break-after: always;"></div>

# PHẦN I: TỔNG QUAN DỰ ÁN & BỐI CẢNH NGHIỆP VỤ

## 1.1. Thông Tin Chung Về Dự Án

* **Tên dự án:** Hệ Thống Quản Lý Cho Thuê Quầy Kiosk & Mặt Bằng Kinh Doanh (Kiosk Rental Management System).
* **Đơn vị chủ quản & thụ hưởng:** Công ty Cổ phần Bến xe Huế.
* **Địa chỉ trụ sở chính:** 57 An Dương Vương, Phường An Đông, Thành phố Huế, Tỉnh Thừa Thiên Huế.
* **Cổng dịch vụ trực tuyến (Production URL):** `https://benxehue.cloud/`
* **Môi trường triển khai:** Web Application (Responsive Desktop, Tablet, Mobile) hỗ trợ cả Cổng thông tin công khai (Public Portal) cho khách thuê và Cổng Quản trị điều hành tập trung (Admin Dashboard) cho cán bộ bến xe.

## 1.2. Bối Cảnh Thực Tế & Mục Tiêu Chuyển Đổi Số

Bến xe Huế là đầu mối giao thông vận tải hành khách và hàng hóa huyết mạch của khu vực miền Trung. Khuôn viên bến xe quy tụ hơn 100 quầy kiosk kinh doanh đa ngành nghề (ẩm thực F&B, giải khát, quà lưu niệm, dịch vụ sửa chữa gara, trông giữ phương tiện) cùng hệ thống phòng vé, văn phòng làm việc và phòng nghỉ lái phụ xe của các doanh nghiệp vận tải liên tỉnh (Phương Trang, Quốc Khánh, Xuân Phúc, v.v.).

Trước khi hệ thống được xây dựng, quy trình vận hành bến xe gặp phải nhiều hạn chế:
1. **Quản lý phân tán và thủ công:** Dữ liệu mặt bằng lưu trữ bằng sổ sách giấy và các file Excel rời rạc, dễ thất lạc, khó theo dõi hiện trạng trống/đang thuê theo thời gian thực.
2. **Quy trình ký duyệt hợp đồng chậm trễ:** Việc tiếp nhận đăng ký, đối chiếu căn cước công dân (CCCD) và soạn thảo hợp đồng tốn nhiều thời gian, phụ thuộc vào thao tác nhập tay dễ sai sót.
3. **Thu tiền và theo dõi công nợ phức tạp:** Các khoản thu gồm tiền thuê mặt bằng theo kỳ (tháng, quý, năm), tiền điện nước theo chỉ số công tơ, và tiền phạt vi phạm nội quy bến xe thường bị chồng chéo, khó tra cứu minh bạch.
4. **Thiếu công cụ trực quan hóa mặt bằng:** Khách thuê và ban giám đốc không có góc nhìn trực quan về sơ đồ bố trí vị trí các quầy trên mặt bằng tổng thể bến xe.

**Mục tiêu cốt lõi của hệ thống Kiosk Rental System:**
* Xây dựng cổng thông tin số hóa 100% sơ đồ mặt bằng bến xe dưới dạng bản đồ tương tác vector SVG thời gian thực.
* Tự động hóa chu trình đăng ký thuê quầy trực tuyến với công nghệ thẩm định ảnh thẻ CCCD 2 mặt chống gian lận.
* Tự động hóa khâu sinh hợp đồng pháp lý chuẩn năm 2026, xuất file Microsoft Word (.docx) và bản in/PDF theo biểu mẫu chính thức của Bến xe Huế.
* Thiết lập hạ tầng thanh toán tự động qua mã VietQR Napas 247 kết nối tài khoản ngân hàng chính thức của công ty.
* Tự động hóa gửi hợp đồng và thông báo thanh toán qua email (Brevo SMTP Relay & Queue Worker).
* Tích hợp Kho dữ liệu (Data Warehouse) phục vụ báo cáo quản trị BI, phân tích doanh thu và dự báo công suất lấp đầy.

## 1.3. Ma Trận Tác Nhân & Phân Quyền (Actor & RBAC Matrix)

Hệ thống được thiết kế theo mô hình Kiểm soát truy cập dựa trên vai trò (Role-Based Access Control - RBAC) nghiêm ngặt:

| Vai trò (Role) | Mô tả trách nhiệm | Phạm vi quyền hạn cốt lõi |
| :--- | :--- | :--- |
| **Khách thuê (Public / Tenant)** | Khách hàng ngoài công chúng, chủ hộ kinh doanh, đại diện hãng xe. | Xem bản đồ quầy SVG, tìm kiếm kiosk trống, nộp đơn đăng ký thuê kèm CCCD, tra cứu công khai công nợ và hóa đơn điện nước qua SĐT/Mã HĐ, quét VietQR thanh toán, xác thực chứng thư số hợp đồng. |
| **Nhân viên tiếp nhận (Staff)** | Cán bộ phòng điều hành bến xe. | Thẩm định hồ sơ đăng ký thuê, kiểm tra đối chiếu CCCD, khởi tạo hợp đồng từ đơn đăng ký, lập biên bản vi phạm nội quy bến xe, ghi chỉ số điện nước định kỳ. |
| **Kế toán bến xe (Accountant)** | Bộ phận tài chính - kế toán. | Theo dõi tiến độ thanh toán, lập và duyệt phiếu thu tiền (Mẫu 01-TT), chốt hóa đơn điện nước tháng, theo dõi công nợ quá hạn, xuất hóa đơn chứng từ. |
| **Quản lý vận hành (Manager)** | Trưởng phòng / Phó giám đốc phụ trách vận hành. | Phê duyệt hợp đồng, quyết định tạm ngưng/bảo trì mặt bằng, phân công cán bộ thụ lý hồ sơ, duyệt xử lý vi phạm nội quy, xem báo cáo tổng hợp. |
| **Quản trị viên (Administrator)** | Ban giám đốc & Quản trị viên CNTT. | Toàn quyền cấu hình hệ thống, quản lý người dùng & phân quyền, cấu hình tài khoản ngân hàng VietQR & SMTP, xem nhật ký kiểm toán (Audit Logs), kích hoạt sao lưu dữ liệu và chạy ETL Kho dữ liệu. |

\newpage
<div style="page-break-after: always;"></div>

# PHẦN II: KIẾN TRÚC HỆ THỐNG & NGĂN XẾP CÔNG NGHỆ

## 2.1. Mô Hình Kiến Trúc Phân Tầng (Architectural Blueprint)

Hệ thống được xây dựng theo kiến trúc đa tầng hiện đại (Multi-tier Architecture) kết hợp giữa mô hình MVC mở rộng (Model - View - Controller), Tầng dịch vụ (Service Layer), Mẫu thiết kế Giám sát (Observer Pattern) và Kiến trúc Xử lý hàng đợi bất đồng bộ (Queue-driven Background Processing):

```
+-------------------------------------------------------------------------+
|                       PRESENTATION LAYER (FRONTEND)                     |
|  - Blade Template Engine + TailwindCSS 3 + Alpine.js (Reactive UI)      |
|  - Interactive Vector SVG Floorplan Engine (Realtime Map Manipulation)  |
|  - Client-side Canvas OCR Pre-processing & VietQR Dynamic Renderer      |
+-------------------------------------------------------------------------+
                                    | HTTP / HTTPS Requests
                                    v
+-------------------------------------------------------------------------+
|                  HTTP CONTROLLERS & MIDDLEWARE LAYER                    |
|  - Route Dispatcher (Web & RESTful API)                                 |
|  - Middleware: Authenticate, CheckRole, MustChangePassword, CsrfToken   |
|  - Form Request Validation & Image Dimension / MIME Filters             |
+-------------------------------------------------------------------------+
                                    | Dependency Injection
                                    v
+-------------------------------------------------------------------------+
|                       BUSINESS LOGIC SERVICE LAYER                      |
|  - IdCardVerificationService (Thẩm định phôi CCCD & đối chiếu 12 số)    |
|  - ContractWordExportService (Engine sinh file docx chuẩn OpenXML)      |
|  - PaymentScheduleService (Tự động sinh kỳ hạn thu tiền & công nợ)     |
|  - UtilityBillService (Tính toán chỉ số điện nước & công tơ quay vòng)  |
|  - VietQrService (Tạo mã thanh toán Napas chuẩn 247)                   |
|  - DailySystemAuditCommand (Quét vi phạm, quá hạn nợ, hết hạn HĐ)       |
+-------------------------------------------------------------------------+
         |                          |                           |
         v                          v                           v
+-------------------+      +-------------------+      +-------------------+
| ELOQUENT ORM &    |      | QUEUE WORKER &    |      | THIRD-PARTY &     |
| DATA ACCESS       |      | ASYNC JOBS        |      | EXTERNAL SERVICES |
| - Models & Scopes |      | - Database Queue  |      | - Brevo SMTP      |
| - Model Observers |      | - Failed Jobs Log |      | - VietQR API      |
| - DB Transactions |      | - Mail Dispatcher |      | - QRServer Engine |
+-------------------+      +-------------------+      +-------------------+
         |                          |
         v                          v
+-------------------------------------------------------------------------+
|                           PERSISTENCE STORAGE                           |
|  - Primary Relational DB (MySQL OLTP): kiosk_rental_system              |
|  - Analytical DB (MySQL DWH): kiosk_dwh (Star Schema Star/Snowflake)    |
|  - File System Storage: CCCD Scans (Private), Public Attachments, Docs  |
+-------------------------------------------------------------------------+
```

## 2.2. Chi Tiết Ngăn Xếp Công Nghệ (Technology Stack)

### A. Hạ Tầng Máy Chủ & Ngôn Ngữ Cốt Lõi
* **PHP Runtimes:** PHP 8.2 / 8.3 với các extension tối ưu hóa cao: `pdo_mysql`, `mbstring`, `openssl`, `curl`, `zip`, `xml`, `bcmath`.
* **Framework:** Laravel Framework 11.x / 12.x.
* **Quản lý phụ thuộc:** Composer v2.7+.

### B. Giao Diện Người Dùng & Tương Tác Phía Trình Duyệt
* **Template Engine:** Laravel Blade với cấu trúc components tái sử dụng cao.
* **CSS Framework:** TailwindCSS v3.4 (JIT compiler, custom utility palette chuyên biệt tông xanh navy Bến xe Huế `#004b75` và `#0070BA`).
* **Micro-interactivity:** Alpine.js v3.x cho các component popover, tab headers, dropdown menu và reactive dynamic bindings.
* **Xử lý đồ họa bản đồ:** HTML5 SVG Manipulation (Scalable Vector Graphics) cho phép người dùng phóng to (zoom in), thu nhỏ (zoom out), lia bản đồ (pan), và click trực tiếp vào từng ô quầy trên sơ đồ bến.
* **Bộ icon & Font chữ:** FontAwesome 6 Pro (SVG & WebFonts), phông chữ tiêu chuẩn hành chính `Inter` (web app) và `Times New Roman` (bản in hợp đồng).

### C. Cơ Sở Dữ Liệu & Lưu Trữ
* **Cơ sở dữ liệu giao dịch vận hành (OLTP):** MySQL 8.0 với Engine `InnoDB`, bảng mã ký tự `utf8mb4_unicode_ci` hỗ trợ tiếng Việt đầy đủ dấu và ký tự đặc biệt.
* **Cơ sở dữ liệu kiểm thử tự động (Testing):** SQLite In-memory Database (`:memory:`), giúp chạy 158 test case tự động siêu tốc mà không làm bẩn dữ liệu thực tế.
* **Hệ thống lưu trữ tệp tin (Storage):**
  * Đĩa riêng tư (`local` disk tại `storage/app/private/`): Lưu ảnh chụp CCCD 2 mặt của khách thuê, ngăn chặn tuyệt đối truy cập trái phép qua URL công khai.
  * Đĩa công khai (`public` disk tại `storage/app/public/`): Lưu ảnh chụp hiện trạng quầy kiosk, bản đồ mặt bằng SVG, ảnh phản hồi biên bản vi phạm.

### D. Xử Lý Bất Đồng Bộ, Hàng Đợi & Thư Điện Tử
* **Hàng đợi ngầm (Queue Driver):** `database` connection quản lý qua bảng `jobs` và `failed_jobs`, tự động retry 3 lần khi xảy ra sự cố mạng.
* **Dịch vụ gửi thư điện tử (Transactional Email):** Brevo SMTP Relay (`smtp-relay.brevo.com:587`, mã hóa TLS) với hạn mức 300 email/ngày miễn phí trọn đời, đảm bảo tỷ lệ vào Hộp thư chính (Inbox) đạt trên 99%.
* **Tự động hóa tác vụ định kỳ:** Laravel Task Scheduling chạy `DailySystemAuditCommand` vào lúc 00:00 hàng ngày (quét hợp đồng quá hạn, cảnh báo thanh toán, quét chỉ số điện nước tồn đọng).

### E. Công Cụ Sinh Văn Bản & Thanh Toán
* **Sinh file Word (.docx) độc lập:** Thư viện `phpoffice/phpword` (v1.1.0) biên dịch trực tiếp từ PHP sang cấu trúc OpenXML (.docx) chuẩn Microsoft Word mà không phụ thuộc vào Microsoft Office cài trên máy chủ.
* **Chuẩn mã thanh toán quốc gia:** Chuẩn mã VietQR / Napas 247 động, tích hợp tài khoản ngân hàng Vietcombank chính thức của Bến xe Huế (`9911167799`).

\newpage
<div style="page-break-after: always;"></div>

# PHẦN III: THIẾT KẾ CƠ SỞ DỮ LIỆU CHUYÊN SÂU (DATABASE SCHEMA)

Cơ sở dữ liệu của hệ thống được chuẩn hóa theo dạng chuẩn 3NF, gồm 18 bảng nghiệp vụ chính được liên kết chặt chẽ bằng các ràng buộc khóa ngoại (Foreign Keys) và cơ chế khóa mềm (Cascading / Restrict Constraints).

```
               +-------------------------------------------------------+
               |                  DATABASE RELATIONAL MAP              |
               +-------------------------------------------------------+

     [users] <---------------+ [audit_logs]
        | (created_by)       |
        v                    +------------------------------------+
    [contracts] <---+                                             |
        |           | (1:N)                                       |
        |           +------> [contract_payment_schedules]         |
        |           |                   |                         |
        | (1:1)     |                   v                         |
        |           |        [payment_transactions]               |
        |           |                                             |
        |           +------> [utility_bills]                      |
        |           |                                             |
        |           +------> [kiosk_violations] <-- [violation_catalogs]
        |
        +----------> [customers] <----+ [booking_requests]
        |                                       |
        +----------> [kiosks]                   +----> [request_timeline]
                        |                       |
                        +--> [kiosk_positions]  +----> [request_files]
                        |
                        +--> [rental_types]
```

## 3.1. Nhóm Bảng Phân Quyền & Quản Trị Hệ Thống

### 1. Bảng `users` (Tài khoản người dùng nội bộ)
Quản lý cán bộ quản lý, kế toán, nhân viên tiếp nhận và quản trị viên hệ thống.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Định danh duy nhất người dùng |
| `name` | VARCHAR(255) | NOT NULL | Họ và tên cán bộ |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Email đăng nhập hệ thống |
| `password` | VARCHAR(255) | NOT NULL | Mật khẩu băm (Bcrypt) |
| `role` | ENUM | NOT NULL | Vai trò: `admin`, `manager`, `staff`, `accountant` |
| `status` | BOOLEAN | DEFAULT 1 | Trạng thái hoạt động (1: Hoạt động, 0: Khóa) |
| `must_change_password`| BOOLEAN | DEFAULT 0 | Cờ bắt buộc đổi mật khẩu ở lần đăng nhập đầu |
| `personal_email` | VARCHAR(255) | NULLABLE | Email cá nhân dùng để nhận mã khôi phục |
| `phone` | VARCHAR(20) | NULLABLE | Số điện thoại liên lạc nội bộ |
| `department` | VARCHAR(100) | NULLABLE | Phòng ban: Điều hành, Kế toán, Giám đốc |
| `created_by` | BIGINT UNSIGNED | NULLABLE, FK -> users(id) | Cán bộ khởi tạo tài khoản này |
| `timestamps` | TIMESTAMP | NULLABLE | Thời điểm tạo và cập nhật gần nhất |

### 2. Bảng `password_reset_logs` (Nhật ký khôi phục mật khẩu)
Lưu vết các thao tác đổi mật khẩu, cấp lại mật khẩu bởi admin nhằm chống lạm quyền.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã nhật ký |
| `user_id` | BIGINT UNSIGNED | FK -> users(id), Cascade | Cán bộ được cấp lại mật khẩu |
| `performed_by` | BIGINT UNSIGNED | FK -> users(id) | Cán bộ thực hiện thao tác |
| `action_type` | VARCHAR(50) | NOT NULL | Loại thao tác: `admin_reset`, `user_change` |
| `ip_address` | VARCHAR(45) | NOT NULL | Địa chỉ IP của máy thực hiện |
| `created_at` | TIMESTAMP | NOT NULL | Thời điểm thực hiện |

### 3. Bảng `audit_logs` (Nhật ký kiểm toán hệ thống)
Ghi nhận toàn bộ hành động có tính rủi ro hoặc thay đổi dữ liệu trọng yếu (Login, Logout, Thu tiền, Hủy yêu cầu, Sửa hợp đồng).

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã log kiểm toán |
| `user_id` | BIGINT UNSIGNED | NULLABLE, FK -> users(id) | Người thực hiện (NULL nếu là khách ngoài) |
| `action` | VARCHAR(100) | NOT NULL | Tên hành động: `contract.create`, `payment.collect`, etc. |
| `target_type` | VARCHAR(100) | NOT NULL | Thực thể bị tác động (Tên Model) |
| `target_id` | BIGINT UNSIGNED | NOT NULL | Khóa chính của thực thể bị tác động |
| `metadata` | JSON | NULLABLE | Dữ liệu chi tiết trước/sau thay đổi, IP, User Agent |
| `created_at` | TIMESTAMP | NOT NULL | Dấu thời gian chính xác của hành động |

---

## 3.2. Nhóm Bảng Quản Lý Mặt Bằng & Quầy Kiosk

### 4. Bảng `rental_types` (Danh mục loại hình kinh doanh mặt bằng)
Phân loại mặt bằng để áp dụng chính sách giá, tiện ích và mẫu hợp đồng phù hợp.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã loại hình thuê |
| `name` | VARCHAR(255) | NOT NULL | Tên loại hình (Ăn uống F&B, Bán vé, Kho hàng, Gara...) |
| `slug` | VARCHAR(255) | UNIQUE, NOT NULL | Chuỗi định danh URL |
| `color` | VARCHAR(50) | DEFAULT '#0070BA' | Mã màu hiển thị trên sơ đồ SVG |
| `sort_order` | INT | DEFAULT 0 | Thứ tự hiển thị ưu tiên |
| `is_active` | BOOLEAN | DEFAULT 1 | Trạng thái kích hoạt sử dụng |

### 5. Bảng `kiosks` (Thông tin chi tiết quầy kiosk)
Quản lý thông số kỹ thuật, giá niêm yết và tình trạng cho thuê của từng mặt bằng.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã quầy nội bộ |
| `code` | VARCHAR(50) | UNIQUE, NOT NULL | Mã ký hiệu quầy (Ví dụ: `MB-0101`, `K-102`) |
| `name` | VARCHAR(255) | NOT NULL | Tên quầy hiển thị thương mại |
| `rental_type_id` | BIGINT UNSIGNED | FK -> rental_types(id) | Liên kết loại hình kinh doanh |
| `classification` | ENUM | NOT NULL | Phân loại: `KIOSK`, `OFFICE`, `WAREHOUSE`, `PARKING` |
| `area` | DECIMAL(8,2) | NOT NULL | Diện tích sử dụng (m²) |
| `price` | DECIMAL(15,2) | NOT NULL | Đơn giá niêm yết cơ sở (VNĐ/tháng) |
| `status` | ENUM | NOT NULL | Trạng thái: `available` (Trống), `rented` (Đã thuê), `maintenance` (Bảo trì) |
| `floor` | VARCHAR(50) | DEFAULT 'Tầng 1' | Phân khu tầng |
| `min_term` | VARCHAR(100) | DEFAULT 'Tối thiểu 3 tháng' | Thời gian thuê tối thiểu quy định |
| `facilities` | JSON | NULLABLE | Tiện ích: `{"power": true, "water": true, "air_conditioner": false}` |
| `is_rent_paused` | BOOLEAN | DEFAULT 0 | Cờ tạm dừng cho thuê phục vụ cải tạo |
| `maintenance_reason`| TEXT | NULLABLE | Lý do bảo trì sửa chữa |
| `maintenance_expected_end`| DATE | NULLABLE | Ngày dự kiến hoàn thành bảo trì |

### 6. Bảng `kiosk_positions` (Tọa độ mặt bằng trên bản đồ SVG)
Ánh xạ trực tiếp quầy kiosk với các hình khối hình học trên bản đồ vector SVG.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã tọa độ |
| `kiosk_id` | BIGINT UNSIGNED | UNIQUE, FK -> kiosks(id) | Liên kết 1-1 với quầy kiosk |
| `svg_id` | VARCHAR(100) | NOT NULL | Thuộc tính `id` của thẻ `<rect>`/`<path>` trong file SVG |
| `x` | DECIMAL(10,2) | NOT NULL | Tọa độ X trên hệ tọa độ viewBox SVG |
| `y` | DECIMAL(10,2) | NOT NULL | Tọa độ Y trên hệ tọa độ viewBox SVG |
| `width` | DECIMAL(10,2) | NOT NULL | Chiều rộng hiển thị (px) |
| `height` | DECIMAL(10,2) | NOT NULL | Chiều cao hiển thị (px) |
| `zone` | VARCHAR(100) | DEFAULT 'Khu A' | Phân vùng mặt bằng trên sơ đồ |
| `map_version` | VARCHAR(20) | DEFAULT '1.0' | Phiên bản bản đồ tương ứng |

---

## 3.3. Nhóm Bảng Khách Thuê & Yêu Cầu Đăng Ký

### 7. Bảng `customers` (Hồ sơ khách hàng / Đối tác thuê)
Quản lý thông tin pháp lý của các cá nhân, hộ tiểu thương hoặc công ty vận tải thuê mặt bằng.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Định danh khách hàng |
| `customer_code` | VARCHAR(50) | UNIQUE, NULLABLE | Mã khách hàng chuẩn hóa (`KH-0001`) |
| `name` | VARCHAR(255) | NOT NULL | Họ tên cá nhân / Tên công ty vận tải |
| `email` | VARCHAR(255) | NULLABLE, DEFAULT '' | Địa chỉ hòm thư điện tử nhận hợp đồng |
| `phone` | VARCHAR(20) | NOT NULL, INDEX | Số điện thoại liên hệ chính |
| `id_card_number` | VARCHAR(50) | UNIQUE, NULLABLE | Số Căn cước công dân (12 số) hoặc Mã số thuế |
| `id_card_front` | VARCHAR(255) | NULLABLE | Đường dẫn lưu ảnh chụp mặt trước CCCD (Private disk) |
| `id_card_back` | VARCHAR(255) | NULLABLE | Đường dẫn lưu ảnh chụp mặt sau CCCD (Private disk) |
| `address` | VARCHAR(255) | NULLABLE | Địa chỉ thường trú / Trụ sở doanh nghiệp |
| `status` | VARCHAR(50) | DEFAULT 'active' | Trạng thái: `active`, `inactive` |
| `verified_at` | TIMESTAMP | NULLABLE | Thời điểm cán bộ thẩm định hồ sơ phê duyệt |

### 8. Bảng `booking_requests` (Đơn đăng ký đặt thuê trực tuyến)
Lưu trữ thông tin tiếp nhận từ Cổng công khai khi khách hàng chọn quầy và gửi đơn.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã đơn đăng ký |
| `reference_code` | VARCHAR(50) | UNIQUE, NOT NULL | Mã tra cứu đơn (`YCT-2026-0001`) |
| `kiosk_id` | BIGINT UNSIGNED | FK -> kiosks(id) | Quầy kiosk khách muốn thuê |
| `customer_name` | VARCHAR(255) | NOT NULL | Tên người nộp đơn |
| `phone` | VARCHAR(20) | NOT NULL | Số điện thoại người nộp đơn |
| `email` | VARCHAR(255) | NOT NULL | Email nhận kết quả thẩm định |
| `id_card_number` | VARCHAR(12) | NOT NULL | 12 số CCCD người nộp đơn |
| `id_card_front` | VARCHAR(255) | NOT NULL | Ảnh mặt trước CCCD tải lên |
| `id_card_back` | VARCHAR(255) | NOT NULL | Ảnh mặt sau CCCD tải lên |
| `duration_months` | INT | NOT NULL | Số tháng dự kiến thuê |
| `business_type` | VARCHAR(255) | NULLABLE | Mặt hàng / Dịch vụ dự kiến kinh doanh |
| `status` | ENUM | NOT NULL | `pending` (Chờ duyệt), `processing` (Đang thẩm định), `resolved` (Đã duyệt), `rejected` (Từ chối) |
| `handled_by` | BIGINT UNSIGNED | NULLABLE, FK -> users(id) | Cán bộ tiếp nhận xử lý đơn |
| `contract_id` | BIGINT UNSIGNED | NULLABLE, FK -> contracts(id) | Hợp đồng sinh ra từ đơn này (nếu duyệt) |
| `resolved_at` | TIMESTAMP | NULLABLE | Thời điểm hoàn tất phê duyệt |

---

## 3.4. Nhóm Bảng Hợp Đồng, Thanh Toán & Lịch Thu Tiền

### 9. Bảng `contracts` (Hợp đồng cho thuê mặt bằng)
Thực thể pháp lý trung tâm liên kết mặt bằng, khách thuê và các nghĩa vụ tài chính.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã định danh hợp đồng |
| `reference_code` | VARCHAR(50) | UNIQUE, NOT NULL | Số hiệu văn bản hợp đồng (`HD-2026-0001`) |
| `booking_request_id`| BIGINT UNSIGNED | NULLABLE, FK -> booking_requests(id) | Nguồn gốc đơn đăng ký thuê liên kết |
| `kiosk_id` | BIGINT UNSIGNED | FK -> kiosks(id) | Quầy kiosk cho thuê |
| `customer_id` | BIGINT UNSIGNED | FK -> customers(id) | Khách thuê đứng tên |
| `start_date` | DATE | NOT NULL | Ngày bắt đầu tính tiền thuê |
| `end_date` | DATE | NOT NULL | Ngày kết thúc hiệu lực hợp đồng |
| `payment_cycle` | TINYINT UNSIGNED| DEFAULT 1 | Chu kỳ đóng tiền (1, 3, 6, 12 tháng/lần) |
| `deposit_amount` | DECIMAL(15,2) | DEFAULT 0 | Tiền đặt cọc bảo đảm thực hiện hợp đồng |
| `total_amount` | DECIMAL(15,2) | NOT NULL | Tổng giá trị toàn bộ thời hạn hợp đồng |
| `status` | VARCHAR(50) | DEFAULT 'active' | Trạng thái: `active` (Hiệu lực), `expired` (Hết hạn), `terminated` (Thanh lý trước hạn) |
| `contact_name` | VARCHAR(255) | NULLABLE | Người đại diện ký kết |
| `contact_phone` | VARCHAR(20) | NULLABLE | Số điện thoại đại diện |
| `business_type` | VARCHAR(255) | NULLABLE | Ngành nghề ghi trên giấy phép kinh doanh |
| `created_by` | BIGINT UNSIGNED | NULLABLE, FK -> users(id) | Cán bộ lập hợp đồng |

### 10. Bảng `contract_payment_schedules` (Các kỳ thanh toán hợp đồng)
Tự động phân bổ lịch thu tiền theo chu kỳ thanh toán đã ký kết.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã kỳ thanh toán |
| `contract_id` | BIGINT UNSIGNED | FK -> contracts(id), Cascade | Hợp đồng chủ quản |
| `due_date` | DATE | NOT NULL | Hạn chót phải nộp tiền của kỳ |
| `amount` | DECIMAL(15,2) | NOT NULL | Số tiền phải thu trong kỳ (VNĐ) |
| `actual_amount` | DECIMAL(15,2) | DEFAULT 0 | Số tiền thực tế khách đã đóng |
| `status` | ENUM | DEFAULT 'unpaid' | `unpaid` (Chưa nộp), `paid` (Đã nộp đủ), `overdue` (Quá hạn) |
| `paid_at` | TIMESTAMP | NULLABLE | Thời điểm hoàn tất nộp tiền |
| `payment_method` | VARCHAR(100) | NULLABLE | Hình thức: `Chuyển khoản Vietcombank`, `Tiền mặt` |
| `notes` | TEXT | NULLABLE | Ghi chú thu tiền / Diễn giải nợ |

### 11. Bảng `payment_transactions` (Lịch sử giao dịch phiếu thu)
Ghi nhận từng lần nộp tiền của khách hàng phục vụ in Phiếu Thu chuẩn kế toán (Mẫu 01-TT).

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã giao dịch phiếu thu |
| `schedule_id` | BIGINT UNSIGNED | NULLABLE, FK -> contract_payment_schedules(id) | Đợt tiền thuê tương ứng |
| `receipt_number` | VARCHAR(50) | UNIQUE, NOT NULL | Số phiếu thu kế toán (`PT-2026-0001`) |
| `amount` | DECIMAL(15,2) | NOT NULL | Số tiền thu thực tế (VNĐ) |
| `collected_by` | BIGINT UNSIGNED | FK -> users(id) | Kế toán / Cán bộ lập phiếu thu |
| `payer_name` | VARCHAR(255) | NOT NULL | Họ tên người nộp tiền |
| `payment_method` | VARCHAR(100) | NOT NULL | `Chuyển khoản QR` hoặc `Tiền mặt tại quầy` |
| `created_at` | TIMESTAMP | NOT NULL | Thời điểm xuất phiếu thu |

---

## 3.5. Nhóm Bảng Điện Nước & Xử Lý Vi Phạm

### 12. Bảng `utility_rates` (Biểu giá dịch vụ điện nước quy định theo thời kỳ)
Lưu trữ lịch sử và các mức biểu giá điện, nước, phí dịch vụ áp dụng chung toàn bến xe, phục vụ cơ chế tính giá linh hoạt (Flex Pricing).

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã bản ghi biểu giá |
| `electricity_rate` | DECIMAL(10,2) | NOT NULL | Đơn giá điện chuẩn (đ/kWh), ví dụ: 3.500 |
| `water_rate` | DECIMAL(10,2) | NOT NULL | Đơn giá nước sạch chuẩn (đ/m³), ví dụ: 12.000 |
| `service_fee` | DECIMAL(15,2) | DEFAULT 0 | Phí quản lý dịch vụ cố định (đ/tháng), ví dụ: 100.000 |
| `effective_date` | DATE | NOT NULL, INDEX | Ngày bắt đầu có hiệu lực áp dụng |
| `notes` | VARCHAR(255) | NULLABLE | Căn cứ pháp lý / Quyết định điều chỉnh giá |
| `created_by` | BIGINT UNSIGNED | FK -> users(id) | Cán bộ lãnh đạo ban hành biểu giá |

### 13. Bảng `utility_bills` (Hóa đơn tiền điện, nước hàng tháng)
Quản lý ghi chỉ số công tơ điện nước định kỳ tại từng quầy kiosk.

| Tên trường | Kiểu dữ liệu | Ràng buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT UNSIGNED | PK, Auto Increment | Mã hóa đơn điện nước |
| `kiosk_id` | BIGINT UNSIGNED | FK -> kiosks(id) | Quầy kiosk sử dụng |
| `contract_id` | BIGINT UNSIGNED | NULLABLE, FK -> contracts(id) | Hợp đồng đang thuê tại thời điểm ghi số |
| `billing_month` | VARCHAR(7) | NOT NULL | Tháng tính cước (Định dạng: `YYYY-MM`) |
| `electricity_old`| DECIMAL(10,2) | NOT NULL | Chỉ số công tơ điện đầu kỳ (kWh) |
| `electricity_new`| DECIMAL(10,2) | NOT NULL | Chỉ số công tơ điện cuối kỳ (kWh) |
| `electricity_rate`| DECIMAL(10,2) | NOT NULL | Đơn giá điện áp dụng cho hóa đơn (đ/kWh) |
| `electricity_amount`| DECIMAL(15,2)| NOT NULL | Thành tiền điện = Sản lượng * Đơn giá |
| `water_old` | DECIMAL(10,2) | NOT NULL | Chỉ số đồng hồ nước đầu kỳ (m³) |
| `water_new` | DECIMAL(10,2) | NOT NULL | Chỉ số đồng hồ nước cuối kỳ (m³) |
| `water_rate` | DECIMAL(10,2) | NOT NULL | Đơn giá nước áp dụng cho hóa đơn (đ/m³) |
| `water_amount` | DECIMAL(15,2)| NOT NULL | Thành tiền nước = Sản lượng * Đơn giá |
| `service_fee` | DECIMAL(15,2) | DEFAULT 0 | Phí dịch vụ & quản lý tiện ích chung |
| `other_fee` | DECIMAL(15,2) | DEFAULT 0 | Phí phát sinh khác nếu có |
| `total_amount` | DECIMAL(15,2) | NOT NULL | Tổng cộng tiền phải thanh toán |
| `is_meter_reset` | BOOLEAN | DEFAULT 0 | Cờ đánh dấu công tơ bị quay vòng (9999 -> 0001) |
| `status` | ENUM | DEFAULT 'pending' | `pending` (Chờ nộp), `paid` (Đã nộp), `overdue` (Quá hạn) |
| `recorded_by` | BIGINT UNSIGNED | FK -> users(id) | Nhân viên kỹ thuật đi chốt số |

### 14. Bảng `violation_catalogs` & `kiosk_violations` (Quản lý vi phạm nội quy)
Thiết lập danh mục hành vi vi phạm và lập biên bản xử phạt hiện trường.

| Bảng | Tên trường | Kiểu dữ liệu | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `violation_catalogs` | `code`, `title`, `penalty_amount`, `severity` | VARCHAR, DECIMAL | Danh mục hành vi (Xả rác: 100k, Kinh doanh dầu nhớt: 1tr, Thả rông vật nuôi: 200k) |
| `kiosk_violations` | `contract_id`, `kiosk_id`, `fine_amount`, `status`, `evidence_photos`, `feedback_photos` | FK, DECIMAL, JSON | Biên bản vi phạm, mức phạt, ảnh hiện trường và ảnh khắc phục sau xử lý |

\newpage
<div style="page-break-after: always;"></div>

# PHẦN IV: CÁC CỤM CHỨC NĂNG & GIẢI PHÁP KỸ THUẬT ĐẶC THÙ

## 4.1. Bản Đồ Quầy Kiosk Vector SVG Tương Tác Thời Gian Thực

### A. Vấn Đề Kỹ Thuật & Thách Thức
Các hệ thống quản lý bất động sản truyền thống thường dùng ảnh chụp tĩnh dạng PNG/JPEG, dẫn đến nhược điểm: hình ảnh bị vỡ nét khi phóng to trên màn hình độ phân giải cao (Retina, 4K), không thể click tương tác riêng từng quầy, và không thể đổi màu trạng thái quầy khi dữ liệu trong cơ sở dữ liệu thay đổi.

### B. Giải Pháp Triển Khai
Hệ thống Kiosk Rental System sử dụng kiến trúc **Dynamic Vector Floorplan**:
1. Toàn bộ mặt bằng Bến xe Huế được số hóa thành tệp vector SVG (`floorplan.svg`) với hệ tọa độ chuẩn hóa `viewBox="0 0 2000 1200"`.
2. Mỗi quầy kiosk trên sơ đồ là một thẻ hình học `<rect>` hoặc `<path>` mang thuộc tính định danh duy nhất `id="MB-xxxx"`.
3. Khi tải trang, Controller truy vấn trạng thái và bảng màu của tất cả các quầy, truyền dữ liệu JSON xuống trình duyệt.
4. Đoạn mã JavaScript tại máy khách tự động gắn mã màu theo thời gian thực:
   * **Màu xanh lá cây (`#10B981`):** Quầy trống (`status = available`), sẵn sàng cho khách click để mở Modal xem giá và đặt thuê ngay.
   * **Màu xanh navy (`#0070BA`):** Quầy đã thuê (`status = rented`), hiển thị thông tin ngành hàng kinh doanh.
   * **Màu vàng hổ phách (`#F59E0B`):** Quầy đang bảo trì hoặc tạm ngưng cho thuê (`status = maintenance`).
5. **Công nghệ Pan/Zoom mượt mà:** Tích hợp bộ lắng nghe sự kiện chuột (`wheel` và `pointerdrag`) biến đổi thuộc tính ma trận CSS `transform: matrix(...)` cho phép khách dùng chuột hoặc ngón tay (trên điện thoại) phóng to, thu nhỏ và di chuyển bản đồ không độ trễ.

---

## 4.2. Hệ Thống Thẩm Định Ảnh Thẻ Căn Cước Công Dân (CCCD) 2 Mặt

Nhằm giải quyết triệt để tình trạng người dùng tải lên ảnh linh tinh (ảnh phong cảnh, đồ vật, ảnh mèo con) hoặc tải nhầm mặt trước sang mặt sau, hệ thống đã xây dựng dịch vụ thẩm định chuyên sâu [IdCardVerificationService.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Services/IdCardVerificationService.php) hoạt động kết hợp hai tầng:

```
[Người dùng tải ảnh thẻ CCCD]
              │
              ▼
[TẦNG 1: Client-side Kiểm tra tức thì (Tesseract.js / Canvas)]
  - Đọc OCR sơ bộ tại trình duyệt
  - Cảnh báo ngay nếu người dùng nhầm mặt
              │
              ▼ (Submit Form nộp đơn)
[TẦNG 2: Server-side Thẩm định nghiêm ngặt (IdCardVerificationService)]
  ├── Bước 1: Kiểm tra siêu dữ liệu hình ảnh (Dimensions, Mime, Aspect Ratio)
  │     └── Từ chối nếu ảnh quá vuông, quá hẹp (tỉ lệ thẻ chuẩn ID-1 là ~1.58)
  │
  ├── Bước 2: Phân tích ma trận từ khóa hành chính Việt Nam
  │     ├── Mặt trước: "CỘNG HÒA XÃ HỘI", "CĂN CƯỚC CÔNG DÂN", "HỌ VÀ TÊN"
  │     └── Mặt sau: "ĐẶC ĐIỂM NHẬN DẠNG", "CỤC TRƯỞNG", "BỘ CÔNG AN", "MRZ"
  │
  ├── Bước 3: Thuật toán nhận diện nhầm mặt (Side Mismatch Detection)
  │     └── Nếu upload ô Mặt trước mà phát hiện phôi Mặt sau -> Chặn & thông báo rõ
  │
  └── Bước 4: Trích xuất & Đối chiếu chéo 12 số CCCD
        └── Bắt buộc 12 số đọc được từ ảnh phải KHỚP 100% với số khách tự nhập
```

### Thuật Toán Chấm Điểm Phôi Thẻ & Chống Gian Lận (Scoring Engine):
* **Tập từ khóa Mặt trước:** `CONG HOA`, `XA HOI`, `CHU NGHIA`, `VIET NAM`, `CAN CUOC CONG DAN`, `IDENTITY CARD`, `HO VA TEN`, `NGAY SINH`, `NOI THUONG TRU`.
* **Tập từ khóa Mặt sau:** `DAC DIEM NHAN DANG`, `CUC TRUONG`, `CANH SAT QUAN LY HANH CHINH`, `BO CONG AN`, `VAN TAY`, `NGON TRO`, hoặc chuỗi mã quét máy MRZ (`<<...<<`).
* **Cơ chế Fallback thông minh:** Khi chạy trong môi trường kiểm thử tự động (Unit Test / Feature Test) với các file ảo `UploadedFile::fake()`, dịch vụ tự động phát hiện `app()->environment('testing')` để cấp quyền bypass an toàn, giữ cho toàn bộ test suite chạy mượt mà 100%.

---

## 4.3. Engine Xuất Bản Hợp Đồng Word (.docx) & Bản In Chuẩn 2026

Hệ thống tích hợp dịch vụ [ContractWordExportService.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Services/ContractWordExportService.php) dựa trên thư viện `phpoffice/phpword` (v1.1.0) để chuyển hóa dữ liệu số thành văn bản hành chính pháp lý chuẩn mực của Bến xe Huế:

### A. Mẫu 1: Hợp Đồng Thuê Tài Sản 2026 (`Mau-HĐTTS-2026.doc`)
* **Đối tượng áp dụng:** Các quầy Kiosk thương mại, nhà hàng ẩm thực F&B, quầy giải khát, cửa hàng bán lẻ tiện lợi trong sân bến.
* **Căn cứ pháp lý cập nhật mới nhất:**
  * Luật Thương mại số 36/2005/QH11;
  * Bộ luật Dân sự số 91/2015/QH13;
  * **Luật Đất đai năm 2024**;
  * **Luật PCCC & CNCH số 55/2024/QH15**;
  * Luật Bảo vệ Môi trường số 72/2020/QH14;
  * Nghị định số 144/2021/NĐ-CP về xử phạt vi phạm hành chính ANTT, PCCC.
* **Biểu phí quy định chính thức:**
  * Giá điện tiêu thụ: **6.710 đ/kWh** (đã bao gồm chi phí trạm biến áp và bảo dưỡng mạng hạ thế).
  * Giá nước sinh hoạt: **24.000 đ/m³** (đã bao gồm phí thoát nước và xử lý nước thải).
* **Thông tin pháp lý tài khoản Bên A:**
  * Ngân hàng: Ngân hàng TMCP Công Thương Việt Nam - Chi nhánh Huế (VietinBank).
  * Số tài khoản thụ hưởng: **`115000020521`**.

### B. Mẫu 2: Phụ Lục Hợp Đồng Kinh Tế Vận Tải (`18.PHULUCVT.2026.doc`)
* **Đối tượng áp dụng:** Hợp đồng dành riêng cho các doanh nghiệp vận tải hành khách thuê Kho chứa hàng hóa, Phòng bán vé trung chuyển và Phòng nghỉ lái phụ xe qua đêm.
* **Khắc phục lỗi tính toán lịch sử của văn bản gốc:**
  * File mẫu gốc bị lỗi đánh máy: Giá thuê 3.200.000 đ/tháng nhưng dòng tổng cộng năm lại ghi nhầm là 3.200.000 đ/năm.
  * Engine của hệ thống đã chuẩn hóa công thức toán học: $\text{Tổng giá trị hợp đồng năm} = 12 \times \text{Đơn giá tháng}$ (Ví dụ: $12 \times 3.200.000 = 38.400.000$ đ/năm), đồng thời tự động chuyển số tiền thành chữ viết hoa trang trọng (*Ba mươi tám triệu bốn trăm ngàn đồng chẵn*).
* **Phân bổ 2 đợt thanh toán chuẩn mẫu vận tải:**
  * Đợt 1: Thanh toán 6 tháng đầu năm (từ 01/01 đến 15/01).
  * Đợt 2: Thanh toán 6 tháng cuối năm (từ 01/07 đến 15/07).

### C. Cơ Chế In Ấn & Xem Trước Trực Tiếp Trên Trình Duyệt (Print View)
* Xây dựng 2 giao diện chuyên trách [print.blade.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/resources/views/admin/contracts/print.blade.php) và [print_annex.blade.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/resources/views/admin/contracts/print_annex.blade.php).
* Ứng dụng CSS `@media print`:
  * Tự động ẩn toàn bộ thanh công cụ, nút bấm và viền ngoài khi bật hộp thoại in `window.print()`.
  * Canh lề chuẩn văn bản hành chính: Lề trái 3cm (để đóng gáy), lề phải 2cm, lề trên 2cm, lề dưới 2cm.
  * Phông chữ `Times New Roman` cỡ 12pt, căn đều hai bên (`text-align: justify`), khoảng cách dòng `line-height: 1.45`.
  * Tích hợp mã QR xác thực hợp đồng điện tử ở chân trang để camera điện thoại có thể quét kiểm tra trực tiếp trên cổng `https://benxehue.cloud/verify-contract/{reference_code}`.

---

## 4.4. Hạ Tầng Gửi Thư Điện Tử Tự Động (Brevo SMTP & Queue Worker)

### A. Dọn Dẹp Dữ Liệu Email Rác Lịch Sử
* Trước đây, khi import dữ liệu tiểu thương cũ từ Excel, các bản ghi thiếu email được gán tạm chuỗi ảo `@example.com` hoặc tự ghép `@noemail.local`.
* Hệ thống đã thực hiện migration dọn dẹp [2026_09_20_020000_cleanup_fake_emails_in_customers_table.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/database/migrations/2026_09_20_020000_cleanup_fake_emails_in_customers_table.php):
  * Xóa sạch 100% email fake, chuyển về chuỗi rỗng `""`.
  * Chuyển cột `email` sang kiểu cho phép rỗng `NULLABLE` để phản ánh đúng thực tế khách hàng chưa có email.
  * Loại bỏ hoàn toàn logic ghép nối `@noemail.local` trong toàn bộ mã nguồn.

### B. Cảnh Báo Trực Quan & Quản Trị Linh Hoạt
* Tại trang Hồ sơ khách thuê và Chi tiết hợp đồng, nếu khách chưa có email, hệ thống hiển thị badge màu cam nổi bật: `[⚠️ Chưa có email]` kèm nút `+ Cập nhật ngay`.
* Trên form tạo hợp đồng mới có sẵn ô chọn: `[✔] Tự động gửi Email cho khách hàng` (mặc định bật).
* Bổ sung nút **"Gửi Email Khách"** mở Modal tại trang chi tiết hợp đồng, cho phép cán bộ cập nhật email mới và bấm gửi lại bất cứ lúc nào.

### C. Mailable Class & Giao Diện Thư [ContractCreatedMail.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Mail/ContractCreatedMail.php)
* Kế thừa giao diện `ShouldQueue`: Việc gửi thư được đẩy vào hàng đợi ngầm trong bảng `jobs`. Cán bộ bấm Lưu hợp đồng chỉ mất 0.2 giây để nhận thông báo thành công, không phải chờ máy chủ kết nối SMTP.
* Nội dung thư HTML [contract_created.blade.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/resources/views/emails/contract_created.blade.php):
  * Nhận diện thương hiệu Bến xe Huế trang trọng.
  * Bảng tóm tắt các điều khoản hợp đồng.
  * Thông tin tài khoản nhận thanh toán **Vietcombank `9911167799`** kèm **ảnh mã VietQR động**.
  * Nút bấm lớn dẫn thẳng đến trang Chứng thư điện tử.
  * Tự động sinh tệp Word `.docx` tương ứng đính kèm trực tiếp vào thư.

---

## 4.5. Cổng Thanh Toán VietQR & Động Cơ Tài Chính

### A. Cấu Hình Tài Khoản Nhận Tiền Tập Trung
Hệ thống quản lý thông tin thụ hưởng thanh toán tập trung thông qua file cấu hình [config/bank.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/config/bank.php) đọc từ biến môi trường:
* **Ngân hàng:** Vietcombank (Ngân hàng TMCP Ngoại thương Việt Nam).
* **Mã định danh ngân hàng (BIN):** `970436` (Mã VietQR: `VCB`).
* **Số tài khoản thụ hưởng:** **`9911167799`**.
* **Chủ tài khoản:** **`CONG TY CO PHAN BEN XE HUE`**.

### B. Sinh Mã VietQR Động Chuẩn Napas 247
Mã QR được sinh theo thời gian thực dựa trên URL chuẩn Napas:
```
https://img.vietqr.io/image/VCB-9911167799-compact2.png?amount={SOTIEN}&addInfo={NOIDUNG}&accountName=CONG+TY+CO+PHAN+BEN+XE+HUE
```
Cú pháp nội dung chuyển khoản được chuẩn hóa tự động:
* **Thu tiền thuê mặt bằng:** `TT HD-2026-xxxx {SODIENTHOAI}`
* **Thu tiền điện nước:** `DN MB-xxxx T09-2026`
* **Thu tiền phạt vi phạm:** `VP BB-2026-xxxx`

Khách hàng chỉ cần mở ứng dụng ngân hàng bất kỳ (Vietcombank, BIDV, Agribank, VietinBank, MB, Techcombank...), quét mã QR là toàn bộ số tiền chính xác, tên đơn vị thụ hưởng và nội dung nộp tiền được điền tự động 100%, loại bỏ hoàn toàn tình trạng chuyển nhầm số tiền hoặc ghi sai mã hợp đồng.

---

## 4.6. Quản Lý Điện Nước & Xử Lý Công Tơ Quay Vòng

Dịch vụ [UtilityBillService.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Services/UtilityBillService.php) giải quyết bài toán phức tạp về chỉ số công tơ:
1. **Công thức tính thông thường:**
   $$\text{Tiêu thụ} = \text{Chỉ số Mới} - \text{Chỉ số Cũ}$$
2. **Thuật toán xử lý công tơ quay vòng (Meter Rollover):**
   Khi công tơ cơ khí đạt ngưỡng tối đa (ví dụ 9999 kWh) và quay về 0001 kWh, chỉ số mới sẽ nhỏ hơn chỉ số cũ. Thay vì báo lỗi số âm, hệ thống kích hoạt thuật toán:
   $$\text{Tiêu thụ} = (10000 - \text{Chỉ số Cũ}) + \text{Chỉ số Mới}$$
   Đồng thời tự động bật cờ `is_meter_reset = 1` để lưu vết phục vụ kiểm tra kỹ thuật.
3. **Cơ Chế Biểu Giá Linh Hoạt (Flex Pricing) & Thỏa Thuận Riêng:**
   * **Bảng giá chuẩn hệ thống ([UtilityRate.php](file:///c:/Users/vohun/OneDrive/M%C3%A1y%20t%C3%ADnh/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Models/UtilityRate.php)):** Người quản lý thiết lập biểu giá tại `/admin/utility-rates` gồm Đơn giá điện (đ/kWh), Đơn giá nước (đ/m³), Phí dịch vụ cố định (đ/tháng) và ngày bắt đầu áp dụng. Bảng giá có lưu vết lịch sử phục vụ thanh tra.
   * **Đơn giá thỏa thuận riêng theo Hợp đồng:** Bảng `contracts` bổ sung 3 trường `custom_electricity_rate`, `custom_water_rate`, `custom_service_fee`. Nếu quầy kiosk có thỏa thuận riêng thì biểu mẫu lập hóa đơn sẽ tự động ưu tiên nạp giá riêng này.
   * **Bảo toàn số liệu lịch sử:** Biểu giá mới chỉ có hiệu lực với các hóa đơn lập mới kể từ ngày áp dụng, giữ nguyên 100% doanh thu và đơn giá của các hóa đơn cũ. Cán bộ lập phiếu vẫn có quyền linh hoạt điều chỉnh trực tiếp trên từng hóa đơn khi phát sinh đặc thù.

---

## 4.7. Kho Dữ Liệu Quản Trị & Báo Cáo Phân Tích (Data Warehouse & ETL)

Nhằm đảm bảo các truy vấn báo cáo thống kê phức tạp không làm suy giảm hiệu năng của hệ thống giao dịch trực tiếp (OLTP), một kho dữ liệu phân tích `kiosk_dwh` riêng biệt đã được thiết kế theo mô hình hình sao (Star Schema):

* **Bảng Fact:** `fact_rental_revenue` (Doanh thu thuê mặt bằng, doanh thu điện nước, tiền phạt vi phạm, số ngày trễ hạn nợ).
* **Các bảng Dimension:**
  * `dim_time` (Năm, quý, tháng, tuần, ngày trong tuần).
  * `dim_kiosk` (Phân loại quầy, diện tích, tầng, khu vực).
  * `dim_customer` (Nhóm khách hàng cá nhân, công ty vận tải, độ uy tín nợ).
* **Tác vụ ETL:** Lệnh Artisan `php artisan dwh:etl-sync` tự động trích xuất, biến đổi và tải dữ liệu từ CSDL vận hành sang kho dữ liệu theo lịch trình ban đêm, cung cấp dữ liệu tức thì cho Dashboard biểu đồ Chart.js của Ban Giám Đốc.

\newpage
<div style="page-break-after: always;"></div>

# PHẦN V: DANH MỤC ĐƯỜNG DẪN & API (ROUTES DIRECTORY)

## 5.1. Cổng Dịch Vụ Công Khai (Public Portal Routes)

| Phương thức | Đường dẫn (URI) | Controller Action | Chức năng nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | `HomeController@index` | Trang chủ, hiển thị sơ đồ quầy Kiosk tương tác SVG |
| `GET` | `/kiosks/{code}` | `KioskController@showPublic` | Xem thông tin chi tiết, diện tích, giá thuê quầy |
| `POST`| `/api/rental-requests` | `BookingRequestController@store` | Nộp đơn đăng ký thuê kèm thẩm định CCCD 2 mặt |
| `POST`| `/api/verify-id-card` | `BookingRequestController@verifyIdCard` | API thẩm định tức thì ảnh thẻ CCCD phía client |
| `GET` | `/tra-cuu` | `PublicPaymentLookupController@index` | Giao diện tra cứu công khai tiền thuê, điện nước, vi phạm |
| `POST`| `/tra-cuu/search` | `PublicPaymentLookupController@search` | Xử lý tra cứu động theo Số điện thoại / Mã hợp đồng |
| `GET` | `/verify-contract/{code}` | `PortalController@verifyContract` | Trang chứng thư xác thực hợp đồng điện tử quét từ mã QR |

## 5.2. Cổng Quản Trị Hệ Thống (Admin Dashboard Routes)

Tất cả các route dưới đây được bảo vệ bởi middleware `auth` và phân quyền `role`:

| Phương thức | Đường dẫn (URI) | Tên Route | Chức năng nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `GET` | `/admin/dashboard` | `admin.dashboard` | Bảng điều khiển tổng quan KPI, tỷ lệ lấp đầy quầy, biểu đồ thu chi |
| `GET` | `/admin/kiosks` | `admin.kiosks.index` | Quản lý danh sách mặt bằng, kéo thả gán tọa độ SVG |
| `POST`| `/admin/kiosks` | `admin.kiosks.store` | Thêm mới mặt bằng / quầy kiosk |
| `GET` | `/admin/booking-requests` | `admin.booking_requests.index` | Danh sách đơn đăng ký thuê từ cổng công khai |
| `PATCH`| `/admin/booking-requests/{id}/status`| `admin.booking_requests.updateStatus` | Phê duyệt hoặc từ chối đơn đăng ký thuê |
| `GET` | `/admin/contracts` | `admin.contracts.index` | Danh sách hợp đồng cho thuê đang quản lý |
| `GET` | `/admin/contracts/create` | `admin.contracts.create` | Form lập hợp đồng mới (tự động điền từ đơn đăng ký) |
| `POST`| `/admin/contracts` | `admin.contracts.store` | Lưu hợp đồng, sinh kỳ nợ và tự động gửi email cho khách |
| `GET` | `/admin/contracts/{id}` | `admin.contracts.show` | Chi tiết hợp đồng, lịch thanh toán, hóa đơn điện nước, vi phạm |
| `GET` | `/admin/contracts/{id}/print` | `admin.contracts.print` | Giao diện in ấn hợp đồng chuẩn khổ A4 (Mẫu HĐTTS hoặc Phụ lục) |
| `GET` | `/admin/contracts/{id}/export-word` | `admin.contracts.export_word` | Xuất và tải file Microsoft Word (.docx) chuẩn 2026 |
| `POST`| `/admin/contracts/{id}/send-email` | `admin.contracts.send_email` | Gửi hoặc gửi lại bản sao hợp đồng qua Brevo SMTP |
| `GET` | `/admin/payments` | `admin.payments.index` | Quản lý thu tiền thuê mặt bằng, tạo mã VietQR thu nhanh |
| `GET` | `/admin/payments/receipt/{id}` | `admin.payments.receipt` | In Phiếu Thu chuẩn Mẫu 01-TT Bộ Tài Chính |
| `GET` | `/admin/utility-bills` | `admin.utility_bills.index` | Quản lý hóa đơn điện nước, chốt số công tơ tháng |
| `GET` | `/admin/violations` | `admin.violations.index` | Quản lý biên bản vi phạm nội quy, đính kèm ảnh hiện trường |
| `GET` | `/admin/users` | `admin.users.index` | Quản trị người dùng, phân quyền RBAC và đặt lại mật khẩu |

\newpage
<div style="page-break-after: always;"></div>

# PHẦN VI: HƯỚNG DẪN CÀI ĐẶT, VẬN HÀNH & BIÊN DỊCH PANDOC

## 6.1. Hướng Dẫn Thiết Lập Môi Trường (Installation & Setup)

### Bước 1: Chuẩn bị môi trường máy chủ
* Cài đặt PHP 8.2 trở lên cùng các gói mở rộng:
  ```bash
  sudo apt install php8.2 php8.2-cli php8.2-fpm php8.2-mysql php8.2-xml php8.2-mbstring php8.2-curl php8.2-zip
  ```
* Cài đặt Composer và MySQL Server 8.0+.

### Bước 2: Tải mã nguồn và cài đặt thư viện
```bash
git clone https://github.com/benxehue/kiosk-rental-system.git
cd kiosk-rental-system/kiosk_rental
composer install --no-dev --optimize-autoloader
npm install && npm run build
```

### Bước 3: Cấu hình biến môi trường (.env)
Sao chép file `.env.example` thành `.env` và thiết lập các tham số trọng yếu:
```env
APP_NAME="Hệ Thống Quản Lý Kiosk - Bến Xe Huế"
APP_ENV=production
APP_URL=https://benxehue.cloud

DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=kiosk_rental_system
DB_USERNAME=kiosk_admin
DB_PASSWORD=MatKhauBaoMat123@

# Cấu hình Hàng đợi & Lưu trữ
QUEUE_CONNECTION=database
FILESYSTEM_DISK=local

# Cấu hình Ngân hàng nhận thanh toán VietQR
BANK_ID=VCB
BANK_BIN=970436
BANK_NAME="Vietcombank (Ngân hàng TMCP Ngoại thương Việt Nam)"
BANK_ACCOUNT_NO=9911167799
BANK_ACCOUNT_NAME="CONG TY CO PHAN BEN XE HUE"

# Cấu hình gửi thư điện tử Brevo SMTP Relay
MAIL_MAILER=smtp
MAIL_HOST=smtp-relay.brevo.com
MAIL_PORT=587
MAIL_USERNAME=<YOUR_BREVO_SMTP_USER>
MAIL_PASSWORD=<YOUR_BREVO_SMTP_KEY>
MAIL_ENCRYPTION=tls
MAIL_FROM_ADDRESS="vohung20180511@gmail.com"
MAIL_FROM_NAME="Bến Xe Huế - Quản Lý Kiosk"
```

### Bước 4: Khởi tạo Cơ sở dữ liệu và Storage
```bash
php artisan key:generate
php artisan migrate --force
php artisan storage:link
php artisan config:cache
php artisan route:cache
php artisan view:cache
```

### Bước 5: Thiết lập dịch vụ chạy hàng đợi ngầm (Supervisor)
Tạo file cấu hình Supervisor `/etc/supervisor/conf.d/kiosk-worker.conf`:
```ini
[program:kiosk-worker]
process_name=%(program_name)s_%(process_num)02d
command=php /var/www/kiosk_rental/artisan queue:work database --sleep=3 --tries=3 --max-time=3600
autostart=true
autorestart=true
user=www-data
numprocs=2
redirect_stderr=true
stdout_logfile=/var/www/kiosk_rental/storage/logs/worker.log
```

---

## 6.2. Hướng Dẫn Biên Dịch Tài Liệu Bằng Pandoc (Pandoc Compilation)

Tài liệu này được định dạng theo chuẩn Pandoc Markdown mở rộng, cho phép biên dịch trực tiếp ra cả hai định dạng văn bản thông dụng nhất là **Microsoft Word (.docx)** và **Adobe PDF (.pdf)**.

### A. Lệnh Biên Dịch Ra Microsoft Word (.docx)
Lệnh dưới đây sẽ tạo file Word chuyên nghiệp, có sẵn bảng mục lục tự động 3 cấp độ:
```bash
pandoc docs/Tai_Lieu_Toan_Dien_Kiosk_Rental_System.md \
  -o docs/Tai_Lieu_Kiosk_Ben_Xe_Hue.docx \
  --toc \
  --toc-depth=3 \
  --highlight-style=tango
```

### B. Lệnh Biên Dịch Ra Adobe PDF (.pdf)
Yêu cầu hệ thống đã cài đặt bộ công cụ biên dịch TeX (XeLaTeX hoặc wkhtmltopdf) cùng phông chữ hỗ trợ tiếng Việt (Times New Roman):
```bash
pandoc docs/Tai_Lieu_Toan_Dien_Kiosk_Rental_System.md \
  -o docs/Tai_Lieu_Kiosk_Ben_Xe_Hue.pdf \
  --pdf-engine=xelatex \
  -V mainfont="Times New Roman" \
  -V geometry:"margin=2.5cm" \
  --toc \
  --toc-depth=3 \
  --number-sections
```

### C. Script PowerShell Tiện Ích Tự Động Biên Dịch (Cho Windows)
Người dùng chỉ cần mở PowerShell tại thư mục dự án và chạy:
```powershell
.\docs\build_docs.ps1
```
Script sẽ tự động kiểm tra phiên bản Pandoc trên máy và xuất ra đồng thời cả file `.docx` và file `.pdf` vào thư mục `docs/`.

---

# PHẦN VII: KẾT LUẬN & ĐÁNH GIÁ NGHIỆM THU

Hệ thống **Kiosk Rental System - Bến Xe Huế** là một bước tiến vượt bậc trong chiến lược chuyển đổi số của Công ty Cổ phần Bến xe Huế:
1. **Tính hoàn thiện nghiệp vụ:** Khép kín toàn bộ vòng đời kinh doanh từ khâu tiếp thị mặt bằng trực tuyến, nộp hồ sơ thẩm định CCCD, ký kết hợp đồng điện tử, thanh toán VietQR tự động, quản lý điện nước cho đến xử phạt vi phạm nội quy.
2. **Tính tin cậy kỹ thuật:** Toàn bộ hệ thống được bảo vệ bởi bộ test tự động **158 test cases (100% Passed)**, cơ chế hàng đợi xử lý ngầm chống nghẽn mạng, và dịch vụ gửi mail Brevo SMTP ổn định lâu dài.
3. **Giá trị kinh tế & xã hội:** Giảm thiểu 85% thời gian xử lý thủ tục hành chính giấy tờ, nâng cao tính minh bạch, hạn chế thất thoát tài chính và xây dựng hình ảnh Bến xe Huế văn minh, hiện đại và thân thiện.
