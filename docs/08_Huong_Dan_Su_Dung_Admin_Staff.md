# 📘 SỔ TAY HƯỚNG DẪN VẬN HÀNH TOÀN DIỆN HỆ THỐNG QUẢN LÝ KIOSK BẾN XE HUẾ
### *(Dành cho Ban Quản trị - Admin & Cán bộ Vận hành Hiện trường - Staff)*
**Phiên bản:** 2.4 (Cập nhật chuẩn hóa toàn bộ quy trình & tính năng chi tiết)

---

## 📑 MỤC LỤC
1. [Giới thiệu & Tổng quan Hệ thống](#1-giới-thiệu--tổng-quan-hệ-thống)
2. [Ma trận Phân định Quyền hạn (Admin vs. Staff)](#2-ma-trận-phân-định-quyền-hạn-admin-vs-staff)
3. [Phần I: Truy cập Hệ thống, Bảo mật Tài khoản & Thông báo](#3-phần-i-truy-cập-hệ-thống-bảo-mật-tài-khoản--thông-báo)
   * 1.1. Đăng nhập & Cơ chế phân luồng tự động
   * 1.2. Quy trình Bắt buộc Đổi Mật khẩu Lần đầu (`ForcePasswordChange`)
   * 1.3. Quản lý Hồ sơ Cá nhân & Tự đổi mật khẩu định kỳ
   * 1.4. Trung tâm Thông báo (Notification Center) & Đánh dấu đã đọc
4. [Phần II: Trung tâm Giám sát & Bảng điều khiển (Dashboard - Admin)](#4-phần-ii-trung-tâm-giám-sát--bảng-điều-khiển-dashboard---admin)
   * 2.1. Thẻ chỉ số KPI dòng tiền & Tỷ lệ lấp đầy mặt bằng
   * 2.2. Biểu đồ Phân tích Doanh thu 12 Tháng & Phân bổ Phân khu (Zones)
   * 2.3. Hàng đợi Xử lý Tức thời & Hợp đồng Cần tái ký
5. [Phần III: Quy trình Tiếp nhận & Xử lý Yêu cầu thuê (Rental Requests)](#5-phần-iii-quy-trình-tiếp-nhận--xử-lý-yêu-cầu-thuê-rental-requests)
   * 3.1. Vòng đời Trạng thái & Cơ chế Phân công (SLA Tracking)
   * 3.2. Bộ lọc 5 Nhóm & Tra cứu Nhanh Hồ sơ Khách
   * 3.3. Thao tác Tiếp nhận Đơn (Claim) & Chống Xung đột Tác nghiệp
   * 3.4. Thao tác Nhả Đơn về Hàng Đợi Chung (Release)
   * 3.5. Chuyển đổi Yêu cầu thành Hợp đồng Mới (Auto-fill Workflow & Contract Sync)
   * 3.6. Quy trình Từ chối đơn & Bắt buộc Lưu vết Lý do (Audit Trail)
6. [Phần IV: Quản trị Quầy/Kiosk & Quản lý Mặt bằng Hiện trường](#6-phần-iv-quản-trị-quầykiosk--quản-lý-mặt-bằng-hiện-trường)
   * 4.1. Chế độ Xem Kép: Bản đồ Sơ đồ Tương tác (SVG Sitemap) vs. Bảng Danh sách (Table View)
   * 4.2. Khung Chi tiết Trượt (Slide-over Detail Drawer)
   * 4.3. Thêm mới Mặt bằng / Kiosk Kinh doanh
   * 4.4. Cập nhật Thông số Kỹ thuật & Quản lý 4 Slot Hình ảnh Mặt bằng
   * 4.5. Đưa Kiosk vào Bảo trì & Chức năng Mở hoạt động lại (Reactivate) 1 Chạm
   * 4.6. Xuất Danh bạ Kiosk ra file Excel CSV (Chuẩn UTF-8 BOM)
7. [Phần V: Quản lý Khách thuê (Customers)](#7-phần-v-quản-lý-khách-thuê-customers)
   * 5.1. Danh bạ Khách thuê & Các chỉ số thống kê
   * 5.2. Thêm mới Khách thuê vào hệ thống
   * 5.3. Xem Hồ sơ Chi tiết 360 Độ & Lịch sử Hợp đồng
   * 5.4. Khóa & Mở khóa Hồ sơ Khách thuê (Toggle Status)
8. [Phần VI: Quản lý Hợp đồng Kinh tế (Contracts)](#8-phần-vi-quản-lý-hợp-đồng-kinh-tế-contracts)
   * 6.1. Quy trình Lập Hợp đồng Mới (SOP Chuẩn 4 Bước)
   * 6.2. Cơ chế Tự động Tách Đợt & Sinh Lịch Thanh toán (Payment Schedules)
   * 6.3. Màn hình Chi tiết Hợp đồng Toàn diện (3 Tabs: Cước thuê - Điện nước - Vi phạm)
   * 6.4. Quản lý File Hồ sơ Đính kèm (Hợp đồng giấy có dấu, Phụ lục)
   * 6.5. In Hợp đồng Khổ A4 & Xác thực Điện tử qua Mã QR Code
9. [Phần VII: Quản lý Điện, Nước & Phí Dịch vụ (Utility Bills)](#9-phần-vii-quản-lý-điện-nước--phí-dịch-vụ-utility-bills)
   * 7.1. Chu kỳ Chốt số & Bộ lọc Kỳ thanh toán
   * 7.2. Hướng dẫn Ghi Chỉ số với Cơ chế Tự động Lấy Số Cũ (Auto-fetch Previous Reading)
   * 7.3. Hạch toán Chi phí Dịch vụ & Phí Phụ trợ Khác
   * 7.4. In Phiếu Báo Tiền Điện Nước Bàn giao Cho Hộ Kinh doanh
   * 7.5. Ghi nhận Thanh toán Tiền Điện Nước
   * 7.6. Quy định Xóa Hóa đơn & Ràng buộc khi Đã Phát sinh Thanh toán (Void/Adjust)
   * 7.7. Xuất Báo cáo Tiêu thụ Điện Nước ra Excel
10. [Phần VIII: Trung tâm Thu phí, Quản lý Công nợ & Lịch thanh toán (Payments)](#10-phần-viii-trung-tâm-thu-phí-quản-lý-công-nợ--lịch-thanh-toán-payments)
   * 8.1. Cấu trúc Quản lý Dòng tiền Tập trung (3 Nguồn thu)
   * 8.2. Hệ thống Nhãn & Trạng thái Công nợ (Pending, Overdue, Partial, Paid)
   * 8.3. Thao tác Thu tiền Cước thuê Mặt bằng & Thanh toán Nhiều đợt (Partial Payment)
   * 8.4. In Phiếu Thu Tiền Chuẩn Mẫu 01-TT Kế toán kèm Mã QR
   * 8.5. Cửa sổ Thu tiền Điện Nước Nhanh & Mở mã VietQR Chuyển khoản
   * 8.6. Cổng Tra cứu Công nợ Trực tuyến Dành cho Khách thuê (`/tra-cuu-thanh-toan`)
11. [Phần IX: Quản lý Vi phạm & Chế tài Hiện trường (Violations)](#11-phần-ix-quản-lý-vi-phạm--chế-tài-hiện-trường-violations)
   * 9.1. Quy trình Tuần tra & Lập Biên bản Vi phạm Trực tiếp Ngoài bến
   * 9.2. Cơ chế Đồng bộ Hai Chiều Thông minh (Kiosk ⮂ Khách thuê)
   * 9.3. Phân loại Mức độ Vi phạm & Tự động Sinh Công nợ Phạt
   * 9.4. Cổng Tiếp nhận Giải trình Vi phạm của Hộ kinh doanh
   * 9.5. Thẩm định, Nghiệm thu Đóng biên bản (Resolve) hoặc Chuyển cấp Xử lý (Escalate)
12. [Phần X: Trung tâm Cảnh báo Rủi ro Vận hành (Alerts)](#12-phần-x-trung-tâm-cảnh-báo-rủi-ro-vận-hành-alerts)
   * 10.1. Cảnh báo Hợp đồng Đáo hạn (Mốc 45 ngày, 30 ngày & Quá hạn)
   * 10.2. Cảnh báo Nợ Quá hạn & Đếm số ngày trễ nợ
   * 10.3. Cảnh báo Vi phạm Tồn đọng & Trễ hạn nộp phạt
13. [Phần XI: Quản trị Người dùng & Phân quyền Hệ thống (Users - Admin)](#13-phần-xi-quản-trị-người-dùng--phân-quyền-hệ-thống-users---admin)
   * 11.1. Thêm mới Cán bộ & Cơ chế Tạo Mật khẩu Ngẫu nhiên An toàn
   * 11.2. Khóa / Mở khóa Tài khoản Nhân sự (Toggle Status)
   * 11.3. Đặt lại Mật khẩu (Reset Password) Một chạm & Lịch sử Cấp phát
   * 11.4. Nguyên tắc Bất biến: Tuyệt đối Cấm Xóa Cứng (No Hard Delete - 403 Forbidden)
14. [Phần XII: Báo cáo Thống kê & Phân tích Doanh thu (Reports)](#14-phần-xii-báo-cáo-thống-kê--phân-tích-doanh-thu-reports)
   * 12.1. Bộ lọc Báo cáo theo Khoảng Thời gian & Phân khu
   * 12.2. Phân tích Hiệu suất Phân khu (Zone Performance)
   * 12.3. Xuất Bản In Báo cáo Doanh thu PDF Khổ A4
15. [Phần XIII: Hướng dẫn Khắc phục Sự cố Hiện trường & Câu hỏi Thường gặp (Troubleshooting)](#15-phần-xiii-hướng-dẫn-khắc-phục-sự-cố-hiện-trường--câu-hỏi-thường-gặp-troubleshooting)
16. [Phần XIV: Chuẩn Hóa Định Danh Người Thao Tác & Dấu Vết Kiểm Toán (Audit Trail System)](#14-phần-xiv-chuẩn-hóa-định-danh-người-thao-tác--dấu-vết-kiểm-toán-audit-trail-system)

---

## 1. Giới thiệu & Tổng quan Hệ thống

**Hệ thống Quản lý Kiosk Bến Xe Huế (Kiosk Rental Management System)** là giải pháp phần mềm hiện đại hóa toàn diện công tác quản trị, khai thác thương mại và kiểm soát mặt bằng kinh doanh tại Bến Xe Huế.

Hệ thống được thiết kế hướng tới 3 mục tiêu cốt lõi:
1. **Minh bạch hóa tài chính:** Tự động hóa toàn bộ việc tính toán tiền thuê, tiền điện, nước, dịch vụ và tiền phạt; hỗ trợ thu tiền mặt, in phiếu thu chuẩn mẫu kế toán và cung cấp mã VietQR nạp tiền chính xác cú pháp.
2. **Số hóa quy trình hiện trường:** Cán bộ kiểm tra sử dụng điện thoại/máy tính bảng để chốt chỉ số điện nước, lập biên bản vi phạm kèm ảnh thực tế, và tra cứu sơ đồ mặt bằng ngay tại vị trí quầy.
3. **Tiện ích tối đa cho Khách thuê:** Hộ kinh doanh có thể chủ động xem mặt bằng trống, gửi đơn đăng ký online, tra cứu lịch nộp tiền qua mã QR không cần cài đặt ứng dụng, và nộp giải trình xử lý vi phạm 24/7.

```mermaid
flowchart TB
    subgraph Public["CỔNG THÔNG TIN KHÁCH HÀNG (PUBLIC PORTAL)"]
        P1["Bản đồ Kiosk Trực quan"] --> P2["Gửi Đăng ký Thuê Kiosk"]
        P3["Tra cứu Thanh toán VietQR"]
        P4["Tra cứu & Giải trình Vi phạm"]
        P5["Xác thực Hợp đồng qua QR Code"]
    end

    subgraph AdminStaff["CỔNG VẬN HÀNH NỘI BỘ (ADMIN & STAFF PORTAL)"]
        A1["Tiếp nhận Yêu cầu & Thẩm định CCCD"] --> A2["Lập Hợp đồng & Sinh Lịch nộp tiền"]
        A3["Chốt Đồng hồ Điện / Nước Định kỳ"] --> A4["Trung tâm Thu phí & In Phiếu thu A4"]
        A5["Tuần tra, Lập Biên bản & Xử lý Vi phạm"]
        A6["Bảng Giám sát KPI & Cảnh báo Nợ xấu (Admin)"]
    end

    P2 -.-> A1
    A2 -.-> P5
    A3 -.-> P3
    A5 -.-> P4
```

---

## 2. Ma trận Phân định Quyền hạn (Admin vs. Staff)

Hệ thống phân cấp quyền nghiêm ngặt theo mô hình **RBAC (Role-Based Access Control)** để đảm bảo an toàn số liệu tài chính:

| STT | Phân hệ nghiệp vụ | Quản trị viên (Admin) | Cán bộ Hiện trường (Staff) | Giải thích & Quy định nghiệp vụ |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Bảng điều khiển (Dashboard)** | ✅ Toàn quyền | ❌ Chặn truy cập | Staff tự động chuyển hướng sang danh sách *Yêu cầu thuê* để tập trung tác nghiệp. |
| **2** | **Quản lý Tài khoản (Users)** | ✅ Toàn quyền | ❌ Chặn truy cập | Chỉ Admin mới có thẩm quyền tạo tài khoản nhân sự, phân vai trò, cấp lại mật khẩu và khóa tài khoản. |
| **3** | **Yêu cầu thuê (Rental Requests)** | ✅ Xem, duyệt, từ chối | ✅ Xem, duyệt, từ chối | Cả hai vai trò đều có quyền xem ảnh CCCD bảo mật, thẩm định và chuyển thành hợp đồng. |
| **4** | **Quản lý Quầy/Kiosk** | ✅ Toàn quyền | ✅ Cập nhật, Bảo trì | Staff được cập nhật thông số, tiện ích, thay đổi 4 ảnh và đưa quầy vào bảo trì / mở lại. |
| **5** | **Khách thuê (Customers)** | ✅ Toàn quyền | ✅ Toàn quyền | Xem hồ sơ, chỉnh sửa thông tin liên lạc, tải ảnh CCCD, khóa/mở khóa hồ sơ khách. |
| **6** | **Hợp đồng (Contracts)** | ✅ Lập, sửa, in, duyệt | ✅ Lập, in, cập nhật | Staff lập hợp đồng mới, in bản in khổ A4 có mã QR, đính kèm file scan hợp đồng giấy. |
| **7** | **Lập Hóa đơn Điện Nước** | ✅ Toàn quyền | ✅ Lập chỉ số, xuất phiếu | Staff trực tiếp đi chốt số đồng hồ, lập hóa đơn, thu tiền và in phiếu báo tiền điện nước. |
| **8** | **Xóa Hóa đơn Điện Nước** | ⚠️ **Chỉ khi chưa thanh toán** | ❌ **Tuyệt đối cấm (403)** | Staff bị cấm xóa. Admin CHỈ được xóa khi hóa đơn chưa thanh toán (`pending`/`unpaid`). Hóa đơn đã thu tiền tuyệt đối cấm xóa cứng (phải lập nghiệp vụ Void/Adjust) để bảo vệ cân đối sổ quỹ. |
| **9** | **Thu tiền & Công nợ (Payments)**| ✅ Thu, in phiếu, gạch nợ | ⚠️ Thu cước/điện nước | Ghi nhận tiền mặt, chuyển khoản, hỗ trợ trả góp nhiều đợt, in Phiếu thu Mẫu 01-TT. Thẩm quyền gạch nợ tiền phạt vi phạm chỉ thuộc về Kế toán/Admin hoặc tự động qua VietQR khi khớp lệnh ngân hàng. |
| **10**| **Biên bản Vi phạm (Violations)**| ✅ Toàn quyền (đóng hồ sơ) | ⚠️ Lập, nghiệm thu hiện trường (`resolved_field`) | Staff tuần tra hiện trường, lập biên bản kèm ảnh, xử lý giải trình và **chỉ được nghiệm thu hiện trường (`resolved_field`)**. Tuyệt đối **CẤM Staff tự động gạch nợ tiền phạt (`paid`)** trên sổ quỹ kế toán để chống tiêu cực, thất thoát thu ngân bến xe. |
| **11**| **Cảnh báo Hệ thống (Alerts)** | ✅ Xem & điều hướng | ✅ Xem & điều hướng | Giám sát nợ cước quá hạn, hợp đồng sắp hết hạn trong 45 ngày và biên bản tồn đọng. |
| **12**| **Báo cáo Thống kê & Xuất PDF** | ✅ Toàn quyền xuất PDF | ⚠️ Chỉ xem số liệu | Admin xuất văn bản báo cáo tài chính chính thức cho Ban Giám Đốc. |

---

## 3. Phần I: Truy cập Hệ thống, Bảo mật Tài khoản & Thông báo

### 1.1. Đăng nhập & Cơ chế phân luồng tự động
* **Đường dẫn truy cập:**
  * Môi trường mạng nội bộ / Tên miền chính thức: `https://benxehue.cloud/admin/login` (hoặc `https://benxehue.cloud/login`)
  * Máy chủ cục bộ tại bến: `http://kiosk.localhost:8000/admin/login`
* **Các phương thức định danh tài khoản được hỗ trợ:**
  1. **Địa chỉ Email công vụ:** Ví dụ `admin@benxehue.vn`, `staff01@benxehue.vn`.
  2. **Số điện thoại cán bộ:** Bắt buộc chuẩn **chính xác 10 chữ số** (bắt đầu bằng `03`, `05`, `07`, `08`, `09`).
  3. **Số Thẻ Căn cước công dân (CCCD):** Bắt buộc chuẩn **chính xác 12 chữ số**.
* **Quy chuẩn kiểm soát độ dài ký tự chặt chẽ (Chống nhập thừa/thiếu số):**
  * Nếu nhập Số điện thoại dưới 10 số (thiếu số) hoặc trên 10 số (thừa số, ví dụ 11 số): Hệ thống lập tức từ chối và báo lỗi rõ ràng số lượng ký tự thừa/thiếu.
  * Nếu nhập Số CCCD khác 12 số (ví dụ 10, 11 số hoặc trên 12 số): Hệ thống lập tức từ chối và yêu cầu nhập đủ 12 chữ số.
* **Các bước thao tác:**
  1. Nhập **Tài khoản đăng nhập** (Email công vụ, SĐT 10 số hoặc CCCD 12 số).
  2. Nhập **Mật khẩu bảo mật**.
  3. Nhấp nút **Đăng nhập vào hệ thống**.
* **Cơ chế điều hướng sau khi đăng nhập thành công:**
  * Nếu tài khoản là **Admin:** Hệ thống lập tức mở màn hình **Bảng điều khiển trung tâm (`/admin/dashboard`)**.
  * Nếu tài khoản là **Staff:** Hệ thống tự động chuyển thẳng đến **Danh sách Yêu cầu thuê (`/admin/rental-requests`)** để giải quyết hồ sơ khách đang chờ.

> [!WARNING]
> **Cơ chế Bảo vệ Chống dò Quét Mật Khẩu (Brute-force Throttle):**
> Hệ thống giới hạn tối đa **15 lần thử đăng nhập sai / phút**. Nếu nhập sai quá ngưỡng này, tài khoản và địa chỉ IP sẽ bị tạm khóa trong **60 giây**. Khi bị khóa, nút đăng nhập sẽ vô hiệu hóa và hiển thị đồng hồ đếm ngược.

---

### 1.2. Quy trình Bắt buộc Đổi Mật khẩu Lần đầu (`ForcePasswordChange`)

Khi tài khoản nhân viên mới được tạo, hoặc vừa được Admin Reset mật khẩu, hệ thống sẽ kích hoạt cờ an toàn `must_change_password = true`.

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Cán bộ Staff
    participant System as Hệ thống Kiosk
    actor Admin as Quản trị viên
    
    Admin->>Staff: Cấp tài khoản & Mật khẩu tạm (12 ký tự)
    Staff->>System: Đăng nhập bằng Mật khẩu tạm
    Note over System: Middleware ForcePasswordChange phát hiện must_change_password = true
    System-->>Staff: Chặn toàn bộ tác vụ & Chuyển hướng sang /password/change
    Staff->>System: Nhập Mật khẩu tạm + Đặt Mật khẩu cá nhân mới (>= 8 ký tự)
    System->>System: Cập nhật Hash mật khẩu mới, Tắt cờ must_change_password
    System-->>Staff: Mở khóa quyền tác nghiệp & Chuyển vào trang làm việc
```

* **Giao diện đổi mật khẩu bắt buộc (`/password/change`):**
  1. **Mật khẩu hiện tại:** Nhập chính xác mật khẩu tạm thời do Admin cấp.
  2. **Mật khẩu mới:** Đặt mật khẩu cá nhân mới:
     * Tối thiểu **8 ký tự**.
     * Bắt buộc phải khác mật khẩu tạm cũ.
     * Khuyến nghị: Chứa chữ hoa, chữ thường, chữ số và ký tự đặc biệt (`!@#$%^&*`).
  3. **Xác nhận mật khẩu mới:** Nhập lại chính xác mật khẩu mới.
  4. Bấm **Lưu và Tiếp tục vào Hệ thống**.
* Sau khi đổi thành công, hệ thống ghi nhận nhật ký bảo mật (`PasswordResetLog` với hành động `self_changed`), giải phóng cờ cưỡng chế và chuyển cán bộ về trang làm việc.

---

### 1.3. Quản lý Hồ sơ Cá nhân & Tự đổi mật khẩu định kỳ
* **Vị trí:** Nhấp vào tên hoặc ảnh đại diện ở góc phải trên cùng thanh Header ➔ Chọn **Hồ sơ cá nhân** (`/admin/profile`).
* **Cập nhật thông tin:**
  * Cán bộ có thể cập nhật Số điện thoại liên lạc cá nhân, Họ tên hiển thị trên biên bản.
  * Địa chỉ Email công vụ chỉ có Admin mới có quyền thay đổi.
* **Đổi mật khẩu chủ động:**
  * Chọn tab **Đổi mật khẩu** (`/admin/profile/password`).
  * Nhập Mật khẩu cũ ➔ Nhập Mật khẩu mới ➔ Xác nhận mật khẩu mới ➔ Bấm **Lưu thay đổi**.

---

### 1.4. Trung tâm Thông báo (Notification Center) & Đánh dấu đã đọc
* Biểu tượng **Chuông thông báo** trên Header liên tục cập nhật số lượng sự kiện mới phát sinh:
  * Khách gửi đơn yêu cầu thuê mặt bằng mới qua website.
  * Cán bộ khác vừa lập biên bản vi phạm mới ngoài bến.
  * Hộ kinh doanh vừa gửi ý kiến giải trình biên bản kèm ảnh bằng chứng.
* **Thao tác:**
  1. Nhấp vào biểu tượng Chuông để mở danh sách thông báo nổi (Dropdown).
  2. Bấm trực tiếp vào từng thông báo: Hệ thống tự động đánh dấu đã đọc thông báo đó và chuyển thẳng bạn đến trang chi tiết của vụ việc.
  3. Nút **Đánh dấu tất cả là đã đọc:** Nhấp nút này để xóa số đếm chưa đọc trên toàn bộ hệ thống một cách nhanh chóng.

---

## 4. Phần II: Trung tâm Giám sát & Bảng điều khiển (Dashboard - Admin)

> Phân hệ này dành riêng cho vai trò **Quản trị viên (Admin)** để theo dõi sức khỏe tài chính và tình hình vận hành của bến xe.

```
+---------------------------------------------------------------------------------------+
|                                TỔNG QUAN VẬN HÀNH BẾN XE                              |
+-------------------+-------------------+-----------------------+-----------------------+
|  Kiosk Đang Thuê  | Doanh Thu Tháng   | Thu Điện Nước / DV    | Cảnh Báo Nợ Quá Hạn   |
|     48 / 60       |  185.500.000 đ    |     34.200.000 đ      |     15.800.000 đ      |
|  Tỷ lệ: 80.0 %    |  ▲ +12% so T.trước|  (Sản lượng tăng 5%)  | (5 khoản quá ngày hẹn)|
+-------------------+-------------------+-----------------------+-----------------------+
```

### 2.1. Thẻ chỉ số KPI cốt lõi
* **Tỷ lệ Lấp đầy (Occupancy Rate):** Hiển thị số Kiosk đang có hợp đồng hoạt động trên tổng số Kiosk hiện có (ví dụ: `48/60 - 80%`). Giúp lãnh đạo nhận biết ngay số lượng mặt bằng đang bị lãng phí.
* **Doanh thu Tiền thuê Tháng hiện tại:** Tổng số tiền mặt bằng thực thu được lũy kế từ ngày 01 đến ngày hiện tại của tháng, so sánh tỷ lệ phần trăm tăng/giảm so với tháng trước.
* **Doanh thu Điện, Nước & Dịch vụ:** Tổng dòng tiền thu được từ việc bán điện nước và các khoản phí dịch vụ thu gom rác, an ninh.
* **Tổng Cảnh báo Nợ Quá Hạn:** Tổng giá trị tiền mặt của các đợt nộp tiền thuê nhà, tiền điện nước và tiền phạt vi phạm đã trễ hạn mà chưa thu hồi được.

### 2.2. Biểu đồ Phân tích Doanh thu 12 Tháng & Phân bổ Phân khu (Zones)
* **Biểu đồ Cột/Đường (12 Tháng):** Theo dõi chu kỳ doanh thu qua từng tháng trong năm để phục vụ dự báo ngân sách các mùa cao điểm vận tải (Tết Nguyên Đán, Nghỉ lễ 30/4 - 1/5, Festival Huế).
* **Phân bổ theo Phân khu (Zone Performance):** Thống kê tỷ lệ lấp đầy giữa Phân khu A (Mặt tiền Quốc lộ/Đường chính), Phân khu B (Khu vực Phòng vé & Sảnh chờ khách), Phân khu C (Bến bãi đỗ xe & đón trả khách) và Tầng 2.

### 2.3. Hàng đợi Xử lý Tức thời & Hợp đồng Cần tái ký
* Danh sách 5 Yêu cầu thuê mới nhất chưa được duyệt.
* Danh sách Hợp đồng sắp hết hạn trong vòng 30 ngày tới kèm thông tin tên chủ quầy và số điện thoại để chỉ đạo cán bộ tiến hành đàm phán tái ký hoặc lên phương án đấu giá lại.

---

## 5. Phần III: Quy trình Tiếp nhận & Xử lý Yêu cầu thuê (Rental Requests)

* **Đường dẫn truy cập:** `Menu Sidebar > Yêu cầu thuê` (`/admin/rental-requests`)
* **Đối tượng thực hiện:** Admin & Staff.

```mermaid
stateDiagram-v2
    [*] --> Pending: Khách nộp đơn online qua Website
    Pending --> Processing: Cán bộ bấm [Tiếp nhận] (Claim)
    Processing --> Pending: Bấm [Nhả đơn] (Release về hàng đợi)
    Processing --> Resolved: Lập Hợp đồng thành công (Sync Contract & Rented)
    Processing --> Rejected: Bấm [Từ chối] (Bắt buộc nhập lý do 10-500 ký tự)
    Pending --> Rejected: Bấm [Từ chối] (Bắt buộc nhập lý do 10-500 ký tự)
    Resolved --> [*]
    Rejected --> [*]
```

### 3.1. Vòng đời Trạng thái & Cơ chế Phân công (SLA Tracking)
* `pending` (**Chờ xử lý** - Huy hiệu vàng): Đơn mới được nộp từ website công khai, đang nằm trong hàng đợi chung, chưa có nhân sự tiếp nhận (`handled_by = null`).
* `processing` (**Đang xử lý** - Huy hiệu xanh dương): Cán bộ ca trực bấm **[Tiếp nhận]**. Hệ thống khóa đơn, lưu vết nhân sự tiếp nhận (`handled_by = auth()->id()`) và mốc thời gian tiếp nhận (`processing_at = now()`).
* `resolved` (**Đã giải quyết** - Huy hiệu xanh lá): Cán bộ đã thẩm định đạt yêu cầu và bấm **[Tạo Hợp đồng]** thành công. Hệ thống tự động liên kết hợp đồng (`contract_id`), ghi nhận thời điểm hoàn tất (`resolved_at = now()`), và chuyển Kiosk tương ứng sang trạng thái `rented`.
* `rejected` (**Từ chối** - Huy hiệu đỏ): Đơn bị từ chối do không đủ điều kiện hoặc khách hủy. Bắt buộc nhập lý do từ chối (10 - 500 ký tự), lưu vết thời điểm từ chối (`rejected_at = now()`) và nhân sự thực hiện (`handled_by = auth()->id()`).

---

### 3.2. Bộ lọc 5 Nhóm & Tra cứu Nhanh Hồ sơ Khách
* **Thanh tìm kiếm (`q`):** Nhập Tên khách hàng, Số điện thoại, Số CCCD hoặc Mã Kiosk (ví dụ: `MB-0101`) rồi nhấn Enter hoặc bấm nút **Lọc**.
* **Hệ thống 5 Tabs bộ lọc kèm số đếm động:**
  1. **Tất cả hồ sơ:** Hiển thị toàn bộ lịch sử đơn phát sinh trên hệ thống.
  2. **Chờ xử lý (`pending`):** Hàng đợi chung cần cán bộ tiếp nhận khẩn trương.
  3. **Đang xử lý (`processing`):** Danh sách các hồ sơ đang được cán bộ thẩm định, trao đổi hoặc hẹn khách xem mặt bằng. Cột trạng thái hiển thị rõ tên và avatar cán bộ phụ trách.
  4. **Đã giải quyết (`resolved`):** Danh sách đơn đã chuyển đổi thành hợp đồng thành công kèm nút bấm chuyển thẳng tới chi tiết Hợp đồng.
  5. **Từ chối (`rejected`):** Danh sách các đơn đã từ chối kèm nút xem chi tiết lý do từ chối.

---

### 3.3. Thao tác Tiếp nhận Đơn (Claim) & Chống Xung đột Tác nghiệp (Race Conditions)
* **Mục đích:** Khi khách hàng gửi đơn thuê Kiosk vị trí đắc địa, nhiều cán bộ Staff cùng ca trực thấy đơn `pending` có thể cùng gọi điện tư vấn, gây phiền hà cho khách hàng và thể hiện sự thiếu chuyên nghiệp.
* **Quy trình thao tác:**
  1. Tại tab *Chờ xử lý* hoặc danh sách chung, nhấp nút **[Tiếp nhận]** tại cột *Thao tác*.
  2. Hệ thống kiểm tra điều kiện:
     * Nếu đơn đang ở trạng thái `pending` và chưa có ai nhận: Chuyển ngay sang `processing`, gán `handled_by` cho tài khoản thao tác và ghi nhận `processing_at`.
     * **Cơ chế chống nhận đè:** Nếu một cán bộ khác vừa bấm tiếp nhận trước đó vài giây, hệ thống lập tức chặn lại, trả về thông báo lỗi cảnh báo: *"Đơn đã được tiếp nhận bởi [Tên cán bộ]"*.
  3. Sau khi tiếp nhận thành công, đơn sẽ được gắn nhãn **Đang xử lý** kèm tên cán bộ để đồng nghiệp khác biết không gọi trùng.

---

### 3.4. Thao tác Nhả Đơn về Hàng Đợi Chung (Release)
* **Mục đích:** Khi cán bộ tiếp nhận đơn nhưng bận đột xuất, hết ca trực hoặc khách hàng yêu cầu chuyển nhân sự hỗ trợ khác, cán bộ có thể trả đơn về hàng đợi chung để đồng nghiệp khác tiếp quản.
* **Quy tắc phân quyền:**
  * **Cán bộ đang phụ trách đơn (`handled_by == auth()->id()`):** Có toàn quyền nhả đơn của mình.
  * **Quản trị viên (Admin):** Có quyền can thiệp nhả bất kỳ đơn nào về hàng đợi để điều phối công việc.
  * **Nhân sự khác:** Bị cấm thao tác trên đơn của đồng nghiệp (403 Forbidden).
* **Quy trình thao tác:**
  1. Tại dòng hồ sơ đang ở trạng thái `processing`, bấm nút **[Nhả]** (Biểu tượng mũi tên xoay ngược).
  2. Hộp thoại xác nhận cảnh báo hiển thị: *"Bạn có chắc chắn muốn nhả đơn này về hàng đợi chung không?"*.
  3. Bấm **Xác nhận**: Đơn quay về trạng thái `pending`, trường `handled_by` và `processing_at` được xóa về `null` để xuất hiện lại trong hàng đợi chung.

---

### 3.5. Chuyển đổi Yêu cầu thành Hợp đồng Mới (Auto-fill Workflow & Contract Sync)
Khi đã thương thảo xong với khách hàng và hoàn tất việc xem mặt bằng thực tế:
1. Tại dòng hồ sơ `processing`, bấm nút nổi bật **[Tạo Hợp đồng]** (Nút màu xanh lá viền sáng).
2. Hệ thống chuyển hướng sang trang **Lập Hợp đồng Mới (`/admin/contracts/create?booking_request_id=...`)**, đồng thời **tự động điền đầy đủ 100%** các thông tin:
   * Họ và tên khách thuê, Số điện thoại, Email.
   * Số CCCD và ảnh CCCD 2 mặt (tự động gắn vào hồ sơ khách hàng mới).
   * Tự động chọn Kiosk mà khách đã chọn trong đơn.
   * Tự động nạp Đơn giá thuê niêm yết của Kiosk đó.
3. Cán bộ chỉ cần điền thêm: Ngày bắt đầu, Ngày kết thúc, Chu kỳ thanh toán và Tiền cọc.
4. Nhấp nút **Lưu Hợp đồng**:
   * Hệ thống thực hiện toàn bộ trong transaction an toàn dữ liệu:
     * Tạo bản ghi Hợp đồng (`contracts`).
     * Cập nhật Kiosk sang `rented`.
     * Cập nhật Yêu cầu thuê tương ứng: `status = 'resolved'`, `contract_id = $contract->id`, `resolved_at = now()`, `handled_by = auth()->id()`.
   * Tại danh sách Yêu cầu thuê, đơn chuyển sang tab **Đã giải quyết** kèm nút bấm **[Xem Hợp đồng]** liên kết trực tiếp tới hợp đồng vừa tạo.

---

### 3.6. Quy trình Từ chối đơn & Bắt buộc Lưu vết Lý do (Audit Trail)
* **Mục đích:** Ngăn chặn việc từ chối đơn tùy tiện, tiêu cực hoặc bỏ sót nhu cầu khách hàng, phục vụ công tác hậu kiểm của Ban Giám Đốc.
* **Quy trình thao tác:**
  1. Tại dòng hồ sơ (trạng thái `pending` hoặc `processing`), bấm nút **[Từ chối]** (Màu đỏ).
  2. **Modal Từ chối Đơn thuê** hiển thị:
     * Cảnh báo kiểm toán: *"Lý do từ chối là trường bắt buộc (10 - 500 ký tự) phục vụ hậu kiểm của Ban Giám Đốc và bảo đảm tính minh bạch"*.
     * Nhập lý do cụ thể vào ô Textarea (Ví dụ: *"Khách hàng đổi ý do chuyển địa điểm kinh doanh; gọi 3 lần không liên lạc được"*).
     * Nút bấm **Xác nhận Từ chối** chỉ mở khóa khi người dùng đã nhập tối thiểu 10 ký tự.
  3. Bấm **Xác nhận Từ chối**:
     * Hệ thống lưu trạng thái `rejected`, `reject_reason`, `rejected_at = now()`, và gắn mã nhân sự thực hiện `handled_by`.
  4. **Tra cứu lý do từ chối:**
     * Bất kỳ lúc nào, cán bộ hoặc Admin vào tab **Từ chối**, bấm nút **[Xem Lý do]** trên dòng hồ sơ để mở Modal xem lại nội dung giải trình lý do, cán bộ đã từ chối và thời điểm thực hiện.

---


## 6. Phần IV: Quản trị Quầy/Kiosk & Quản lý Mặt bằng Hiện trường

* **Đường dẫn truy cập:** `Menu Sidebar > Quầy/Kiosk` (`/admin/kiosks`)
* **Đối tượng thực hiện:** Admin & Staff.

### 4.1. Chế độ Xem Kép: Bản đồ Sơ đồ Tương tác (SVG Sitemap) vs. Bảng Danh sách (Table View)

Tại góc trên bên phải màn hình có thanh gạt chuyển đổi giao diện:

```
[  🗺️ Bản đồ Sơ đồ Mặt bằng  ]   [  📋 Danh sách Chi tiết  ]
```

1. **Chế độ Bản đồ (Map View - SVG):**
   * Hiển thị toàn cảnh mặt bằng bến xe theo tọa độ thực tế từng vị trí quầy.
   * **Mã màu trạng thái quầy trên bản đồ:**
     * 🟢 **Xanh lá (`available`):** Quầy trống, sẵn sàng ký hợp đồng cho thuê ngay.
     * 🔵 **Xanh dương (`rented`):** Quầy đang có hợp đồng hoạt động bình thường.
     * 🟡 **Vàng hổ phách:** Quầy đang thuê nhưng **có nợ cước quá hạn** hoặc **sắp hết hạn hợp đồng trong 30 ngày**.
     * 🔴 **Đỏ:** Quầy đang có **biên bản vi phạm chưa giải quyết** hoặc đã hết hạn hợp đồng.
     * ⚪ **Xám tro (`maintenance`):** Quầy đang bảo trì, sửa chữa kỹ thuật, tạm ngưng khai thác.
   * **Tương tác:** Nhấp chuột vào bất kỳ ô quầy nào trên sơ đồ để kích hoạt khung chi tiết trượt bên phải mà không cần chuyển trang.
2. **Chế độ Danh sách (Table View):**
   * Hiển thị dạng bảng lưới có phân trang (15 quầy/trang) với đầy đủ cột: Mã vị trí, Tên quầy, Phân khu/Tầng, Loại hình, Diện tích, Giá niêm yết, Trạng thái, Thông tin khách đang thuê và Nút thao tác.

---

### 4.2. Khung Chi tiết Trượt (Slide-over Detail Drawer)

Khi nhấp vào một Kiosk (từ Bản đồ hoặc nút Xem trên bảng), một ngăn kéo thông tin trượt ra từ cạnh phải màn hình hiển thị:
* Ảnh đại diện lớn của Kiosk kèm thư viện ảnh nhỏ xem đa góc.
* Thông số kỹ thuật: Diện tích ($m^2$), Giá niêm yết/tháng, Thời hạn thuê tối thiểu, Vị trí tầng/khu.
* Tiện ích hiện có: Nguồn điện, Nguồn nước sinh hoạt, Internet Wifi, Máy lạnh.
* **Thông tin Hợp đồng & Khách thuê hiện tại:**
  * Họ tên chủ quầy, Số điện thoại liên hệ (có nút bấm gọi nhanh).
  * Mã hợp đồng, Ngày bắt đầu - Ngày kết thúc, Số ngày còn lại.
* **Hộp cảnh báo nghiệp vụ thông minh:**
  * Nếu quầy có nợ quá hạn: Báo động đỏ hiển thị tổng số tiền nợ kèm nút bấm chuyển nhanh sang màn hình thu nợ.
  * Nếu quầy có biên bản vi phạm: Báo động tím hiển thị số lượng biên bản kèm nút *Lập biên bản vi phạm nhanh cho quầy này*.
* **Các nút thao tác nhanh tại chân Drawer:**
  * Nút *Chỉnh sửa thông tin Kiosk*.
  * Nút *Chuyển sang bảo trì* / *Mở hoạt động lại (Reactivate)*.

---

### 4.3. Thêm mới Mặt bằng / Kiosk Kinh doanh

> Thao tác này dành cho **Admin** hoặc Staff có quyền tạo mới mặt bằng khi bến xe quy hoạch thêm quầy mới.

1. Bấm nút **+ Thêm vị trí mới** tại thanh công cụ.
2. Điền thông tin vào form:
   * **Mã vị trí (Bắt buộc, Duy nhất):** Đặt theo quy ước chuẩn của bến xe (ví dụ: `K-A01`, `MB-0102`, `GAR-01`, `FNB-05`).
   * **Tên vị trí / Tên quầy:** Ví dụ: *Quầy Giải khát Cửa số 1*, *Ki-ốt Đặc sản Huế Cố đô*.
   * **Phân khu / Tầng:** Chọn Khu A (Mặt tiền), Khu B (Phòng vé), Khu C (Bãi xe) hoặc Tầng 1 / Tầng 2.
   * **Loại hình thuê (`rental_type_id`):** Chọn loại hình phù hợp (Kiosk bán lẻ, Quầy vé xe, Quầy ẩm thực F&B, Kho bãi, Bãi đỗ xe...).
   * **Diện tích ($m^2$):** Nhập diện tích sử dụng thực tế (ví dụ: `15.5`).
   * **Đơn giá thuê (VNĐ/tháng):** Nhập giá niêm yết (ví dụ: `4500000`).
   * **Thời hạn thuê tối thiểu:** Ví dụ: `6 Tháng` hoặc `12 Tháng`.
   * **Hạ tầng & Tiện ích:** Tích chọn các hộp kiểm: Có nguồn điện riêng, Có cấp thoát nước, Có đường truyền internet, Có điều hòa.
   * **Mô tả chi tiết:** Ghi chú về hiện trạng tường, cửa cuốn, hướng tiếp cận.
3. Bấm **Lưu Kiosk Mới**. Hệ thống tự động khởi tạo tọa độ mặc định trên sơ đồ.

---

### 4.4. Cập nhật Thông số Kỹ thuật & Quản lý 4 Slot Hình ảnh Mặt bằng

Hệ thống thiết kế chuẩn hóa **4 Slot hình ảnh chuyên biệt** cho từng Kiosk để đảm bảo hồ sơ mặt bằng chuyên nghiệp:
* **Slot 1 (Mặt tiền):** Ảnh chụp chính diện cửa quầy, thấy rõ biển hiệu và lối đi phía trước.
* **Slot 2 (Góc nghiêng):** Ảnh chụp chéo 45 độ thể hiện chiều sâu mặt bằng.
* **Slot 3 (Cận cảnh):** Ảnh chụp chi tiết hệ thống điện, đồng hồ nước, sàn gạch, cửa cuốn.
* **Slot 4 (Mặt sau / Không gian trong):** Ảnh chụp toàn cảnh bên trong quầy.

**Thao tác cập nhật ảnh:**
1. Mở form Chỉnh sửa Kiosk.
2. Tại khu vực Hình ảnh: Chọn tệp ảnh mới tải lên cho từng slot tương ứng.
3. Định dạng được hỗ trợ: `JPG`, `PNG`, `WEBP` (Dung lượng tối đa 5MB/ảnh).
4. **Xóa ảnh cũ:** Nếu muốn gỡ bỏ ảnh nào, nhấp vào biểu tượng Thùng rác đỏ trên góc ảnh đó, hệ thống sẽ đánh dấu `delete_image_slots` và tự động dọn sạch file rác trên ổ cứng máy chủ khi bấm Lưu.

---

### 4.5. Đưa Kiosk vào Bảo trì & Chức năng Mở hoạt động lại (Reactivate) Khi Đang Có Hợp Đồng

Trong quá trình vận hành, mặt bằng có thể gặp sự cố hạ tầng kỹ thuật (chập điện, vỡ ống nước, dột mái tôn, nâng cấp phòng cháy chữa cháy). Việc chuyển Kiosk sang trạng thái `Bảo trì (maintenance)` được quy chuẩn theo 2 kịch bản nghiệp vụ:

#### 1. Kịch bản A: Quầy đang trống (`available`) đưa vào bảo trì
* Khi quầy chưa có khách thuê: Chọn trạng thái `Bảo trì (maintenance)`.
* Kiosk bảo trì lập tức **tự động ẩn khỏi Cổng thông tin cho thuê trực tuyến** để ngăn khách gửi đơn đăng ký mới.
* Khi sửa xong: Bấm **Mở hoạt động lại (Reactivate)** ➔ Kiosk trở về trạng thái `Sẵn sàng (available)`.

#### 2. Kịch bản B: Quầy đang có Hợp đồng hiệu lực (`rented`) đưa vào bảo trì
Khi Kiosk đang cho thuê phải dừng kinh doanh để bến xe sửa chữa, Ban Quản Lý phải bảo vệ quyền lợi hợp pháp của Khách thuê và phòng ngừa tranh chấp công nợ:
1. **Thao tác trên hệ thống:**
   * Mở form Chỉnh sửa Kiosk ➔ Chọn trạng thái `Bảo trì (maintenance)`.
   * Hệ thống hiển thị cảnh báo nghiệp vụ: *⚠️ Quầy đang có Hợp đồng hiệu lực*.
   * Điền **Lý do bảo trì (`maintenance_reason`)** (ví dụ: *Khắc phục sự cố sập la-phông, ngấm dột mái tôn sau mưa bão*).
   * Điền **Ngày dự kiến hoàn thành (`maintenance_expected_end`)**.
   * **Tùy chọn tài chính: Tích chọn "Tạm ngưng tính tiền thuê" (`is_rent_paused = 1`)**.
2. **Quy định Giải quyết Quyền lợi Tài chính cho Khách thuê (2 Phương án chuẩn):**
   * **Phương án 1 (Khấu trừ / Cấn trừ tiền thuê kỳ kế tiếp - Khuyến nghị):**
     * Ban Quản lý ghi nhận số ngày gián đoạn thực tế: $\text{Số ngày gián đoạn} = \text{Ngày mở lại} - \text{Ngày bắt đầu bảo trì}$.
     * Công thức tính số tiền đền bù giảm trừ:
       $$\text{Số tiền giảm trừ} = \frac{\text{Giá thuê 1 tháng}}{30} \times \text{Số ngày gián đoạn}$$
     * Kế toán cấn trừ khoản tiền này trực tiếp vào kỳ thu cước tiếp theo (`payment_schedule`) của Hợp đồng.
   * **Phương án 2 (Lập Phụ lục Hợp đồng gia hạn thời gian thuê tương ứng):**
     * Áp dụng khi hợp đồng đã thanh toán trọn gói toàn bộ kỳ hạn: Ban Quản lý ký **Phụ lục Hợp đồng (Addendum)** gia hạn thêm ngày kết thúc hợp đồng (`end_date`) đúng bằng số ngày đóng cửa bảo trì mà không thu thêm tiền thuê.
     * Tải bản scan Phụ lục có dấu mộc lên Tab Hồ sơ Hợp đồng (Mục 6.4).
3. **Cơ chế Hoàn trả Trạng thái Thông minh (Reactivate Logic):**
   * Khi công tác sửa chữa hoàn thành, cán bộ bấm nút **Mở hoạt động lại (Reactivate)** màu xanh lá trên Drawer hoặc bảng danh sách.
   * **Hệ thống tự động kiểm tra trạng thái Hợp đồng:**
     * Nếu Kiosk **vẫn còn hợp đồng đang hiệu lực** (`active` và chưa quá hạn `end_date`): Hệ thống tự động khôi phục Kiosk về đúng trạng thái **`Đang thuê (rented)`** và tắt cờ tạm ngưng, đảm bảo không bị chuyển nhầm sang `available` làm lộ mặt bằng trống ra ngoài cổng công khai.
     * Nếu hợp đồng đã thanh lý hoặc hết hạn trong thời gian sửa chữa: Kiosk được đưa về **`Sẵn sàng (available)`**.

---

### 4.6. Xuất Danh bạ Kiosk ra file Excel CSV (Chuẩn UTF-8 BOM)
* Nhấp nút **Xuất Excel** trên thanh công cụ.
* Hệ thống sinh file `danh_sach_kiosk_YYYYMMDD_HHMMSS.csv`.
* Tích hợp sẵn **Mã UTF-8 BOM (`\xEF\xBB\xBF`)**, đảm bảo khi mở file bằng Microsoft Excel trên Windows, toàn bộ tiếng Việt có dấu hiển thị chuẩn xác 100%, không bị lỗi font chữ hình vuông/dấu hỏi chấm.

---

## 7. Phần V: Quản lý Khách thuê (Customers)

* **Đường dẫn truy cập:** `Menu Sidebar > Khách thuê` (`/admin/customers`)

### 5.1. Danh bạ Khách thuê & Các chỉ số thống kê
* Bảng thống kê hiển thị:
  * **Tổng khách hàng:** Toàn bộ hồ sơ cá nhân/doanh nghiệp đã lưu trong hệ thống.
  * **Đang hoạt động:** Khách hàng có hồ sơ hợp lệ.
  * **Đang thuê quầy:** Khách hàng hiện đang đứng tên trên ít nhất một hợp đồng có hiệu lực.
  * **Ngừng hoạt động:** Khách hàng đã chấm dứt toàn bộ hợp đồng hoặc bị khóa tài khoản do vi phạm nghiêm trọng.

### 5.2. Thêm mới Khách thuê vào hệ thống
* Bấm **+ Thêm khách thuê mới**.
* Điền thông tin: Họ và tên, Số điện thoại (bắt buộc, 10 số), Email (nếu có), Số Căn cước công dân (12 số, duy nhất), Địa chỉ thường trú.
* Tải lên tệp ảnh CCCD mặt trước và mặt sau (lưu trữ bảo mật).
* Bấm **Lưu khách thuê**.

### 5.3. Xem Hồ sơ Chi tiết 360 Độ & Lịch sử Hợp đồng
* Nhấp vào Tên khách hàng hoặc nút Xem (`/admin/customers/{id}`):
  * Hiển thị toàn bộ thông tin định danh và ảnh CCCD 2 mặt.
  * **Lịch sử Hợp đồng:** Danh sách toàn bộ các hợp đồng khách đã ký trong quá khứ và hiện tại kèm trạng thái thực hiện, mã hợp đồng và tổng giá trị.

### 5.4. Khóa & Mở khóa Hồ sơ Khách thuê (Toggle Status)
* Đối với khách hàng có hành vi gây rối an ninh trật tự, nợ cước chây ỳ hoặc có kết luận chấm dứt kinh doanh của cơ quan chức năng:
* Cán bộ nhấp nút **Khóa hồ sơ** (chuyển sang `inactive`).
* Khách hàng bị khóa sẽ không được phép ký thêm bất kỳ hợp đồng thuê mới nào trong hệ thống cho đến khi được Admin mở khóa lại.

---

## 8. Phần VI: Quản lý Hợp đồng Kinh tế (Contracts)

* **Đường dẫn truy cập:** `Menu Sidebar > Hợp đồng` (`/admin/contracts`)

### 6.1. Quy trình Lập Hợp đồng Mới (SOP Chuẩn 4 Bước)

```mermaid
flowchart TD
    S1["Bước 1: Bấm Tạo Hợp Đồng Mới"] --> S2["Bước 2: Chọn Khách Thuê & Kiosk Trống"]
    S2 --> S3["Bước 3: Chọn Thời hạn & Chu kỳ Thanh toán"]
    S3 --> S4["Bước 4: Nhập Tiền cọc & Lưu Hợp đồng"]
    S4 --> Post1["Hệ thống đổi Kiosk sang RENTED"]
    S4 --> Post2["Tự động sinh toàn bộ Đợt nộp tiền"]
```

1. **Bước 1: Khởi tạo hợp đồng:**
   * Nhấp nút **+ Tạo hợp đồng mới** (hoặc chuyển tiếp tự động từ Đơn yêu cầu thuê).
2. **Bước 2: Nhập thông tin chủ thể & mặt bằng:**
   * **Khách thuê:** Chọn khách hàng đã có sẵn trong danh bạ gõ tìm kiếm thông minh, HOẶC nhập trực tiếp Tên + SĐT để hệ thống tự động tạo hồ sơ khách hàng mới.
   * **Kiosk:** Chọn từ danh sách Kiosk. Hệ thống chỉ cho phép chọn các Kiosk đang có trạng thái `Còn trống (available)`.
3. **Bước 3: Thiết lập thời hạn & chu kỳ cước:**
   * **Ngày bắt đầu (`start_date`):** Ngày bàn giao mặt bằng bắt đầu tính tiền.
   * **Ngày kết thúc (`end_date`):** Ngày hết hạn hợp đồng (bắt buộc phải sau ngày bắt đầu).
   * **Chu kỳ thanh toán (`payment_cycle`):** Lựa chọn một trong các phương án:
     * `1 Tháng / Lần`: Đóng tiền hàng tháng.
     * `3 Tháng / Lần`: Đóng tiền theo quý.
     * `6 Tháng / Lần`: Đóng tiền 6 tháng/kỳ.
     * `12 Tháng / Lần`: Đóng tiền cả năm.
4. **Bước 4: Thiết lập tài chính & hoàn tất:**
   * **Số tiền cọc (`deposit_amount`):** Nhập số tiền ký quỹ đảm bảo thực hiện hợp đồng (ví dụ: 1-2 tháng tiền nhà).
   * **Tổng giá trị hợp đồng (`total_amount`):** Tổng số tiền thuê trong suốt thời hạn hợp đồng.
   * **Lĩnh vực kinh doanh:** Ví dụ: *Ăn uống giải khát, Bán vé xe, Chuyển phát nhanh bưu kiện*.
   * **Cán bộ quản lý phụ trách (`manager_name`):** Tên cán bộ đại diện bến xe theo dõi hợp đồng này.
   * Bấm **Lưu Hợp đồng**.

---

### 6.2. Cơ chế Tự động Tách Đợt & Sinh Lịch Thanh toán (Payment Schedules)

Ngay khi Hợp đồng được lưu thành công, hệ thống tự động kích hoạt thuật toán phân kỳ tài chính:
* Lấy tổng thời gian từ `start_date` đến `end_date`.
* Cứ mỗi khoảng thời gian tương ứng với `payment_cycle`, hệ thống tự động sinh 01 bản ghi trong phân hệ **Lịch thanh toán (`contract_payment_schedules`)**:
  * `due_date`: Ngày đầu tiên của mỗi kỳ.
  * `amount`: Tính bằng `Đơn giá Kiosk x Số tháng của chu kỳ`.
  * `status`: Khởi tạo mặc định là `unpaid` (Chưa thanh toán).
* Nhờ cơ chế này, kế toán và cán bộ bến xe không bao giờ phải tính toán ngày thu tiền thủ công bằng sổ sách.

---

### 6.3. Màn hình Chi tiết Hợp đồng Toàn diện (3 Tabs: Cước thuê - Điện nước - Vi phạm)

Khi vào xem một hợp đồng (`/admin/contracts/{id}`), màn hình cung cấp cái nhìn 360 độ về mọi nghĩa vụ của Kiosk đó thông qua 3 tab chuyên biệt kèm số lượng việc cần thu:

```
[ 🏢 Cước Thuê Mặt Bằng (2) ]   [ ⚡ Hóa Đơn Điện & Nước (1) ]   [ ⚠️ Biên Bản Vi Phạm (0) ]
```

1. **Tab 1: Cước Thuê Mặt Bằng:**
   * Danh sách toàn bộ các đợt nộp tiền thuê nhà theo chu kỳ hợp đồng từ đầu đến cuối.
   * Thể hiện rõ: Kỳ cước, Ngày hẹn nộp (`due_date`), Số tiền phải nộp, Số tiền thực nộp, Ngày nộp tiền, Trạng thái (Xanh = Đã nộp đủ; Đỏ = Quá hạn; Cam = Nộp một phần).
   * Có nút bấm **Ghi nhận thu tiền** và nút **In Phiếu thu Mẫu 01-TT** ngay tại từng đợt.
2. **Tab 2: Hóa Đơn Điện & Nước:**
   * Liệt kê toàn bộ các hóa đơn tiện ích phát sinh hàng tháng của Kiosk này.
   * Hiển thị: Mã hóa đơn, Kỳ tháng (`YYYY-MM`), Chỉ số điện cũ - mới, Chỉ số nước cũ - mới, Tổng tiền điện nước, Trạng thái thanh toán.
   * Nút **+ Lập hóa đơn mới** cho quầy này (tự động điền trước mã hợp đồng).
3. **Tab 3: Biên Bản Vi phạm:**
   * Theo dõi toàn bộ lịch sử vi phạm quy chế bến xe của hộ kinh doanh này.
   * Xem biên bản xử phạt, mức phạt tiền, tình trạng nộp phạt và trạng thái khắc phục hiện trường.

---

### 6.4. Quản lý File Hồ sơ Đính kèm (Hợp đồng giấy có dấu, Phụ lục)
* Tại trang Hợp đồng, cán bộ có thể tải lên các file scan tài liệu pháp lý:
  * Bản scan Hợp đồng giấy có chữ ký hai bên và đóng dấu đỏ của Giám đốc Bến xe.
  * Phụ lục gia hạn hoặc thay đổi ngành hàng kinh doanh.
  * Bản cam kết PCCC, An toàn vệ sinh thực phẩm.
* Định dạng hỗ trợ: `PDF`, `DOC`, `DOCX`, `JPG`, `PNG` (tối đa 10MB/file).
* Cán bộ có thể nhấp để tải về xem lại hoặc bấm xóa file đính kèm cũ khi có phụ lục mới thay thế.

---

### 6.5. In Hợp đồng Khổ A4 & Xác thực Điện tử qua Mã QR Code

1. Tại danh sách hoặc trang chi tiết hợp đồng, bấm nút **In Hợp đồng** (Icon máy in).
2. Hệ thống sinh bản in văn bản theo mẫu chuẩn mực hợp đồng kinh tế cho thuê mặt bằng:
   * Chứa đầy đủ thông tin pháp nhân Ban Quản Lý Bến Xe Huế và Khách thuê.
   * Các điều khoản về giá thuê, tiền cọc, phương thức thanh toán, trách nhiệm bảo vệ tài sản, PCCC và vệ sinh môi trường.
   * Số tiền được tự động đọc thành chữ tiếng Việt chuẩn xác (ví dụ: *Hai mươi tư triệu đồng chẵn*).
   * **Tích hợp sẵn Mã QR Code điện tử ở góc dưới trang:**
3. **Xác thực điện tử công khai:**
   * Bất kỳ ai (Khách thuê, Cán bộ kiểm tra, Ban Giám Đốc) có thể dùng camera điện thoại quét trực tiếp mã QR trên bản in giấy.
   * Điện thoại sẽ mở trang xác thực chính thức tại địa chỉ `benxehue.cloud/verify-contract/{reference_code}`.
   * Màn hình xác thực chứng thực: Hợp đồng là thật, do Bến Xe Huế phát hành, kèm trạng thái hiệu lực hiện tại, chống hoàn toàn nguy cơ làm giả văn bản giấy tờ.

---

## 9. Phần VII: Quản lý Điện, Nước & Phí Dịch vụ (Utility Bills)

* **Đường dẫn truy cập:** `Menu Sidebar > Điện nước & Dịch vụ` (`/admin/utility-bills`)
* **Thời gian thực hiện khuyến nghị:** Từ ngày **25 đến ngày 28 hàng tháng**.

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Cán bộ Kiểm tra
    participant System as Hệ thống Kiosk
    actor Tenant as Chủ Quầy Kiosk
    
    Staff->>System: Mở Form Lập Hóa Đơn & Chọn Hợp đồng Kiosk
    System->>System: Tự động tải Chỉ số Điện & Nước kỳ trước (Auto-fetch)
    Staff->>System: Nhập Chỉ số Điện mới & Nước mới ghi ngoài bến
    System->>System: Kiểm tra Số mới >= Số cũ & Tính thành tiền tự động
    Staff->>System: Bấm Lưu & Xuất Hóa Đơn (Mã UB-YYYYMM-XXXX)
    Staff->>Tenant: Bàn giao Phiếu báo tiền / Khách quét mã VietQR nạp tiền
    Staff->>System: Bấm Xác nhận Đã Thu Tiền (Tiền mặt / Chuyển khoản)
    System->>System: Đổi trạng thái sang PAID (Ghi nhận doanh thu)
```

### 7.1. Chu kỳ Chốt số & Bộ lọc Kỳ thanh toán
* **Dropdown chọn kỳ thanh toán:** Cho phép chuyển đổi linh hoạt giữa các tháng (ví dụ: `2026-09`, `2026-08`, `Tất cả các kỳ`).
* Nếu tháng hiện tại chưa có hóa đơn, hệ thống thông minh tự động hiển thị kỳ gần nhất có dữ liệu để cán bộ không bị thấy màn hình trắng.
* **Thanh KPI tiêu thụ:** Tổng tiền phát hành, Tổng tiền đã thu, Tiền còn nợ, Tổng sản lượng điện tiêu thụ ($kWh$), Tổng sản lượng nước tiêu thụ ($m^3$).

---

### 7.2. Hướng dẫn Ghi Chỉ số & Xử lý Đồng hồ Quay Vòng (Rollover) / Thay Mới Công Tơ

1. Bấm nút **+ Lập hóa đơn mới** (`/admin/utility-bills/create`).
2. **Chọn Hợp đồng / Kiosk:** Tìm chọn Kiosk cần chốt số trong danh sách quầy đang thuê.
3. **Cơ chế Tự động Nạp Số Cũ (Auto-fetch API):**
   * Ngay khi cán bộ chọn Kiosk, hệ thống gửi yêu cầu ngầm đến API `getLastIndices/{contract_id}`.
   * Tự động điền **Chỉ số điện cũ (`electricity_old_index`)** từ hóa đơn tháng trước.
   * Tự động điền **Chỉ số nước cũ (`water_old_index`)** từ hóa đơn tháng trước.
   * Hiển thị Tên chủ quầy, Số điện thoại và Mã quầy để cán bộ đối chiếu.
4. **Nhập Chỉ số Mới ngoài thực địa (Quy trình chuẩn):**
   * Nhập **Chỉ số điện mới**: Hệ thống mặc định áp dụng ràng buộc `Chỉ số mới >= Chỉ số cũ`.
   * Nhập **Chỉ số nước mới**: Ràng buộc tương tự `Chỉ số mới >= Chỉ số cũ`.
   * **Công thức tiêu chuẩn:**
     * `Sản lượng điện = Chỉ số mới - Chỉ số cũ` ➔ `Tiền điện = Sản lượng x Đơn giá điện`.
     * `Sản lượng nước = Chỉ số mới - Chỉ số cũ` ➔ `Tiền nước = Sản lượng x Đơn giá nước`.

5. **Xử lý Đặc thù: Đồng hồ Quay Vòng (Rollover) hoặc Thay Mới Công Tơ (`is_meter_reset`):**
   * **Bối cảnh phát sinh:**
     * **Quay vòng (Rollover):** Đồng hồ cơ nhảy hết dải đo cực đại (ví dụ công tơ 4 chữ số quay vượt mốc `9999` nhảy về `0001`).
     * **Thay mới công tơ:** Đồng hồ cũ bị hỏng hoặc kiểm định định kỳ được tháo ra thay bằng công tơ mới toanh (chỉ số ban đầu bắt đầu từ `0000`).
   * **Thao tác trên phần mềm:**
     1. Tích chọn ô: **"Đồng hồ thay mới / Quay vòng (Meter Rollover / Reset)"** (`is_meter_reset = 1`).
     2. Hệ thống lập tức **mở khóa** trường Chỉ số mới, cho phép nhập $Số\_mới < Số\_cũ$ mà không bị chặn lỗi.
     3. **Xác nhận Chỉ số cực đại (`max_index`):**
        * Mặc định là `10000` (đối với công tơ cơ 4 chữ số thông dụng tại bến xe).
        * Cán bộ có thể nhấp chọn nhanh `[4 số (10k)]` hoặc `[5 số (100k)]` hoặc nhập chỉ số chốt của công tơ cũ trước thời điểm tháo dỡ thay mới.
     4. **Công thức tính sản lượng tự động:**
        $$\text{Sản lượng} = (\text{Chỉ số cực đại} - \text{Số cũ}) + \text{Số mới}$$
     5. **Ví dụ thực tế:**
        * *Ví dụ 1 (Đồng hồ điện quay vòng 4 số):* Tháng trước chốt `9980`, tháng này chỉ số nhảy về `0015`, ngưỡng cực đại là `10000`.
          $$\text{Sản lượng điện} = (10000 - 9980) + 15 = 20 + 15 = 35\text{ kWh}$$
        * *Ví dụ 2 (Thay mới đồng hồ nước bắt đầu từ 0):* Đồng hồ cũ tháng trước chốt `5400`, tháo dỡ ở mức `5420` (hoặc tháo dỡ ngay đầu kỳ `5400`), đồng hồ mới chốt cuối tháng đọc được `12`.
          $$\text{Sản lượng nước} = (5420 - 5400) + 12 = 20 + 12 = 32\text{ m}^3$$
     6. Trên bản in và màn hình chi tiết phiếu báo (`show`), hệ thống tự động gắn huy hiệu và chú thích minh bạch `(🔄 Quay vòng / Thay mới)` để hộ kinh doanh và kế toán đối soát rõ ràng.

---

### 7.3. Hạch toán Chi phí Dịch vụ & Phí Phụ trợ Khác
* **Phí dịch vụ chung (`service_fee`):** Phí vệ sinh bến bãi, thu gom rác thải, bảo vệ an ninh trật tự và chiếu sáng lối đi công cộng (nhập số tiền cố định theo quy định).
* **Phí khác (`other_fee`):** Phí phát sinh (nếu có) như phí sử dụng ổ cắm tăng cường, phí thuê vị trí đặt cục nóng điều hòa phụ.
* **Mô tả phí khác:** Ghi chú rõ lý do thu khoản phí này.
* **Ngày chốt số (`recorded_date`):** Ngày cán bộ đi ghi chỉ số đồng hồ.
* **Hạn thanh toán (`due_date`):** Hạn chót chủ quầy phải nộp tiền (mặc định sau 5 - 7 ngày kể từ ngày chốt số).
* Bấm nút **Lưu & Xuất Hóa Đơn**. Hóa đơn được cấp mã chuẩn dạng `UB-YYYYMM-XXXX`.

> [!NOTE]
> Hệ thống kích hoạt bộ kiểm tra trùng lặp: Một Hợp đồng trong cùng 1 tháng kỳ cước (`billing_month`) chỉ được phép tạo duy nhất 01 hóa đơn điện nước. Nếu nhân viên vô tình bấm tạo lại, hệ thống sẽ cảnh báo ngăn chặn trùng lặp số tiền.

---

### 7.4. In Phiếu Báo Tiền Điện Nước Bàn giao Cho Hộ Kinh doanh
* Tại chi tiết hóa đơn (`/admin/utility-bills/{id}`), nhấp nút **In Phiếu báo tiền (Print)**.
* Màn hình hiển thị mẫu Phiếu Báo Tiền Điện Nước chuẩn khổ A5/A4:
  * Ghi rõ chỉ số cũ, chỉ số mới, số lượng tiêu thụ và thành tiền chi tiết từng mục.
  * Hướng dẫn phương thức nộp tiền: Nộp tiền mặt tại Phòng Kế toán hoặc chuyển khoản ngân hàng.
  * Cán bộ in và phát trực tiếp cho chủ Kiosk ký nhận chỉ số.

---

### 7.5. Ghi nhận Thanh toán Tiền Điện Nước
* Khi chủ quầy nộp tiền:
  1. Mở chi tiết Hóa đơn ➔ Nhấp nút **Xác nhận thanh toán**.
  2. Chọn Phương thức: `Tiền mặt` hoặc `Chuyển khoản VietQR / Ngân hàng`.
  3. Nếu chuyển khoản: Đính kèm ảnh chụp màn hình biên lai giao dịch thành công.
  4. Nhập ghi chú (nếu có) ➔ Bấm **Xác nhận thanh toán**.
  5. Hóa đơn chuyển trạng thái sang màu xanh `Đã thanh toán (paid)`, ghi nhận thời gian thực thu `paid_at`.

---

### 7.6. Quy định Xóa Hóa đơn & Ràng buộc khi Đã Phát sinh Thanh toán (Void/Adjust)

#### A. Rủi ro Tài chính Kế toán & Lý do Thiết lập Ràng buộc
* **Rủi ro khi xóa cứng (Hard Delete):**
  * Khi hóa đơn điện nước đã phát hành, hộ kinh doanh có thể đã nộp tiền (bằng tiền mặt hoặc chuyển khoản VietQR) và cán bộ kế toán đã ghi nhận thu tiền, xuất biên lai/phiếu thu.
  * Nếu quản trị viên xóa cứng (`DELETE`) hóa đơn này khỏi cơ sở dữ liệu:
    1. **Mất cân đối sổ quỹ kế toán:** Tổng số tiền thực tế đã thu tại quỹ bến xe sẽ bị dôi dư so với tổng doanh thu hiển thị trên hệ thống phần mềm, gây sai lệch báo cáo tài chính.
    2. **Mất dấu vết kiểm toán (Audit Trail):** Lịch sử giao dịch, mã hóa đơn, thời gian nộp tiền và định danh người thu bị xóa bỏ hoàn toàn, không thể giải trình khi cơ quan thanh tra hoặc kiểm toán bến xe yêu cầu đối soát.
    3. **Tranh chấp với khách thuê:** Khách hàng vẫn cầm phiếu báo / biên lai ngân hàng đã trừ tiền, nhưng khi tra cứu trên hệ thống không còn mã hóa đơn tương ứng để đối chiếu.

#### B. Ràng buộc Logic Hệ thống (System-Enforced Rules)
Hệ thống thiết lập cơ chế kiểm soát bảo vệ kép ở cả tầng Giao diện (Blade View), Phân quyền (`UtilityBillPolicy`) và Bộ điều khiển (`UtilityBillController`):

| Trạng thái Hóa đơn | Cán bộ Hiện trường (Staff) | Quản trị viên (Admin) | Cơ chế Xử lý của Hệ thống |
| :--- | :---: | :---: | :--- |
| **Chưa thanh toán (`pending` / `unpaid` & `paid_at = null`)** | ❌ Chặn quyền (403) | ✅ **Được phép Xóa** | Nút xóa (Icon thùng rác) hiển thị. Admin xác nhận để xóa bỏ hoàn toàn hóa đơn lập sai chỉ số và tạo lại hóa đơn mới. |
| **Đã thanh toán (`paid` hoặc có `paid_at`)** | ❌ Chặn quyền (403) | ❌ **CẤM XÓA CỨNG** | Nút xóa **tự động ẩn hoàn toàn khỏi giao diện**. Nếu gửi lệnh xóa qua URL/API, hệ thống lập tức từ chối và báo lỗi: *"Không thể xóa hóa đơn do đã phát sinh thanh toán"*. |

#### C. Quy trình Nghiệp vụ khi Hóa đơn ĐÃ THANH TOÁN Bị Sai Chỉ số ("Hủy & Hoàn tiền / Điều chỉnh kỳ sau" - Void/Adjust)
Trong thực tế vận hành, nếu hóa đơn đã thu tiền của hộ kinh doanh nhưng sau đó phát hiện cán bộ đi chốt nhầm số đồng hồ, cán bộ và kế toán **TUYỆT ĐỐI KHÔNG ĐƯỢC XÓA HÓA ĐƠN ĐÓ**, mà phải thực hiện theo 1 trong 2 phương án chuẩn mực kế toán sau:

* **Phương án 1: Nghiệp vụ Điều chỉnh Bù trừ Kỳ kế tiếp (Credit/Debit Adjustment - Khuyến nghị Ưu tiên):**
  1. **Bước 1:** Giữ nguyên hóa đơn kỳ này và giữ nguyên trạng thái `Đã thanh toán (paid)` để sổ quỹ tháng hiện tại khớp hoàn toàn 100% với số tiền thực thu ngoài bến.
  2. **Bước 2:** Cán bộ kiểm tra lập biên bản thực địa xác định chính xác số điện/nước thực tế và mức tiền chênh lệch (Ví dụ: Tháng 9 thu thừa của khách 150.000 đ).
  3. **Bước 3:** Đến kỳ chốt số tháng kế tiếp (Tháng 10):
     * Cán bộ nhập chỉ số đồng hồ thực tế của tháng 10.
     * Tại ô **Phí khác / Giảm trừ (`other_fee`)**: Nhập số tiền bù trừ chênh lệch (hoặc ghi chú khấu trừ).
     * Tại ô **Mô tả phí khác**: Ghi chú rõ ràng lý do: *"Khấu trừ 150.000 đ tiền điện kỳ T09/2026 do ghi nhầm chỉ số đồng hồ theo Biên bản kiểm tra số..."*.
     * Tổng số tiền khách phải nộp tháng 10 sẽ tự động giảm đi đúng 150.000 đ. Khách thuê hài lòng và kế toán có đầy đủ chứng từ đối soát minh bạch.

* **Phương án 2: Nghiệp vụ Hoàn tiền Trực tiếp (Void & Refund):**
  1. **Bước 1:** Giữ nguyên hóa đơn trên hệ thống, vào chi tiết hóa đơn bổ sung vào ô Ghi chú: *"Hóa đơn tính thừa 150.000 đ, đã hoàn tiền mặt cho khách theo Phiếu chi số... ngày..."*.
  2. **Bước 2:** Bộ phận Kế toán lập **Phiếu chi tiền mặt** (hoặc lệnh chuyển khoản hoàn tiền) từ quỹ bến xe trả lại cho hộ kinh doanh, có chữ ký xác nhận của chủ quầy.
  3. Cả phiếu thu ban đầu và phiếu chi hoàn tiền được kẹp chung vào tập chứng từ kế toán tháng để đảm bảo nguyên tắc bút toán đối ứng.

---

### 7.7. Xuất Báo cáo Tiêu thụ Điện Nước ra Excel
* Nhấp nút **Xuất CSV** tại góc phải màn hình danh sách điện nước.
* File tải về thể hiện đầy đủ toàn bộ cột dữ liệu: Mã hóa đơn, Mã hợp đồng, Mã quầy, Tên khách, Số điện cũ/mới, Tiêu thụ kWh, Tiền điện, Số nước cũ/mới, Tiêu thụ m³, Tiền nước, Phí dịch vụ, Tổng tiền, Trạng thái và Ngày giờ nộp tiền.

---

## 10. Phần VIII: Trung tâm Thu phí, Quản lý Công nợ & Lịch thanh toán (Payments)

* **Đường dẫn truy cập:** `Menu Sidebar > Thanh toán` (`/admin/payments`)

### 8.1. Cấu trúc Quản lý Dòng tiền Tập trung (3 Nguồn thu)

Phân hệ Thanh toán hợp nhất toàn bộ các khoản phải thu của Bến Xe Huế vào một màn hình duy nhất thông qua **4 Tab điều hướng**:

```
[  📁 Tất cả khoản thu (All)  ]   [  🏢 Tiền thuê HĐ (Rent)  ]   [  ⚡ Điện Nước & DV (Utility)  ]   [  ⚠️ Tiền phạt VP (Violation)  ]
```

1. **Tab Tiền thuê HĐ (`rent`):** Quản lý các kỳ nộp tiền nhà định kỳ theo chu kỳ của Hợp đồng.
2. **Tab Điện Nước & DV (`utility`):** Theo dõi các hóa đơn tiền điện, tiền nước và phí dịch vụ phát sinh hàng tháng theo từng Kiosk (`UB-...`).
3. **Tab Tiền phạt Vi phạm (`violation`):** Theo dõi các khoản tiền phạt từ biên bản kiểm tra hiện trường (`BB-...`). Phân hệ áp dụng cơ chế **2 trạng thái độc lập** để ngăn ngừa thất thoát tài chính:
   * **Trạng thái Hiện trường (`resolved_field`):** Cán bộ Staff xác nhận hộ kinh doanh đã khắc phục sai phạm ngoài bến (đã dọn rác, tháo dỡ lấn chiếm...). Thao tác này **TUYỆT ĐỐI KHÔNG gạch nợ tiền phạt**.
   * **Trạng thái Thu tiền (`paid`):** Chỉ tự động chuyển khi Kế toán ghi nhận thu tiền mặt tại quỹ (có phiếu thu) hoặc Khách chuyển khoản VietQR khớp lệnh ngân hàng thành công.
   * Khoản phạt chỉ được coi là tất toán toàn diện (`resolved`) khi **thỏa mãn đồng thời cả 2 điều kiện** trên.
4. **Tab Tất cả (`all`):** Liệt kê toàn bộ các khoản thu, tự động sắp xếp ưu tiên: **Các khoản nợ quá hạn và chờ thu đưa lên đầu bảng**, các khoản đã hoàn tất đưa xuống dưới.

---

### 8.2. Hệ thống Nhãn & Trạng thái Công nợ
* `unpaid / pending` (Nhãn vàng): Khoản thu chưa đến hạn hoặc đang trong hạn hẹn nộp.
* `overdue` (Nhãn đỏ báo động): Đã quá ngày hẹn thanh toán (`due_date`) mà hộ kinh doanh chưa nộp đủ tiền.
* `partial` (Nhãn cam): Khách hàng đã trả một phần, vẫn còn nợ lại một khoản tiền (áp dụng cho tiền thuê nhà).
* `resolved_field` (Nhãn xanh da trời): **Đã nghiệm thu hiện trường** (Staff xác nhận quầy đã sửa sai, nhưng tiền phạt vẫn đang treo nợ trên sổ quỹ chờ Kế toán thu).
* `paid` (Nhãn xanh lá): **Đã nộp đủ tiền phạt / cước phí 100%** vào tài khoản hoặc quỹ bến xe.
* `resolved` (Nhãn xanh lục đậm): **Đã hoàn tất toàn diện biên bản** (Vừa hoàn thành nghiệm thu hiện trường, vừa hoàn thành nghĩa vụ nộp phạt).

---

### 8.3. Thao tác Thu tiền Cước thuê Mặt bằng & Thanh toán Nhiều đợt (Partial Payment)

1. Tại dòng đợt thanh toán cần thu, nhấp vào nút **Ghi nhận thanh toán (Icon dấu tích xanh)**.
2. Màn hình xử lý thanh toán (`/admin/payments/{id}/pay`) hiển thị:
   * Số tiền gốc của đợt này.
   * Lịch sử các lần nộp trước đó của đợt này (nếu đã nộp một phần).
3. **Nhập thông tin giao dịch:**
   * **Ngày thu:** Mặc định ngày hôm nay (có thể chọn ngày trên chứng từ chuyển khoản).
   * **Số tiền thực thu (`actual_amount`):**
     * *Nếu khách nộp đủ:* Nhập đủ 100% số tiền. Hệ thống chuyển trạng thái sang `paid`.
     * *Nếu khách xin nộp trước một phần (Trả góp):* Nhập số tiền thực nộp (ví dụ: Đợt thu 10 triệu, khách nộp trước 4 triệu).
   * **Phương thức thanh toán:** Tiền mặt, Chuyển khoản VietQR, Ví điện tử.
   * **Đính kèm chứng từ:** Tải file ảnh chụp UNC ngân hàng hoặc biên lai chuyển tiền.
   * **Ghi chú:** Ví dụ: *Khách xin nộp trước 4.000.000 đ, hẹn ngày 15 nộp nốt 6.000.000 đ*.
4. Bấm **Xác nhận Thanh toán**:
   * Hệ thống tự động tính nợ còn lại: `remaining_debt = amount - totalPaid`.
   * Trạng thái tự động đổi thành `partial` (Đã nộp một phần).
   * Khi khách nộp tiếp lần 2, thực hiện lại thao tác trên cho đến khi nợ còn lại = 0 thì tự động thành `paid`.

---

### 8.4. In Phiếu Thu Tiền Chuẩn Mẫu 01-TT Kế toán kèm Mã QR
1. Tại dòng đợt thanh toán đã thu, nhấp nút **In Phiếu thu (Icon máy in)**.
2. Màn hình mở bản in **Phiếu Thu Tiền Chuẩn Khổ A4 (Mẫu số 01-TT theo Thông tư Bộ Tài chính)**:
   * Đơn vị thu: Ban Quản Lý Bến Xe Huế.
   * Họ tên người nộp tiền, Địa chỉ, Số Kiosk kinh doanh.
   * Lý do thu: Nộp tiền thuê Kiosk kỳ... theo Hợp đồng số...
   * Số tiền bằng số và số tiền viết bằng chữ tiếng Việt.
   * **Mã QR Tra cứu Công nợ:** Tích hợp sẵn ở góc phiếu thu để khách có thể quét kiểm tra lại toàn bộ lịch sử nộp tiền trên hệ thống.
3. Cán bộ bấm In ra 2 liên: 01 liên lưu cuống sổ kế toán, 01 liên bàn giao cho khách hàng.

---

### 8.5. Cửa sổ Thu tiền Điện Nước Nhanh & Mở mã VietQR Chuyển khoản
Đối với các dòng thuộc loại **Điện nước & Dịch vụ (`UB-...`)** trên bảng Thanh toán:
* **Nút Mở mã VietQR (Icon QR Code):**
  * Nhấp vào để mở ngay mã VietQR chuẩn ngân hàng trên màn hình máy tính/điện thoại.
  * Tự động sinh số tiền chính xác từng đồng và nội dung chuyển khoản chuẩn: `TT DIEN NUOC UB-YYYYMM-XXXX {Ma_Kiosk}`.
  * Khách chỉ cần mở App ngân hàng quét mã và bấm chuyển tiền ngay trước mặt nhân viên.
* **Nút Xác nhận Thu tiền Nhanh (Icon dấu tích xanh):**
  * Mở cửa sổ Pop-up nổi ngay trên trang: Chọn phương thức ➔ Đính kèm ảnh ➔ Bấm Xác nhận. Không cần phải chuyển sang trang khác, giúp thao tác thu tiền hàng loạt diễn ra nhanh gấp 3 lần.

---

### 8.6. Cổng Tra cứu Công nợ Trực tuyến Dành cho Khách thuê (`/tra-cuu-thanh-toan`)

Nhân viên có thể hướng dẫn khách hàng tự tra cứu trên điện thoại cá nhân mà không cần đăng nhập:
* **Địa chỉ truy cập:** `https://benxehue.cloud/tra-cuu-thanh-toan`
* **Từ khóa tìm kiếm:** Khách có thể nhập: Số điện thoại, Số CCCD, Mã Kiosk (`K-A01`), Mã hợp đồng (`HD-2026-001`) hoặc Mã hóa đơn điện nước (`UB-202609-001`).
* **Kết quả tra cứu:** Phân chia thành 3 mục rõ ràng:
  1. *Cước Mặt bằng:* Xem số tiền từng kỳ, trạng thái và mã VietQR thanh toán tiền thuê.
  2. *Điện Nước & Dịch vụ:* Xem chi tiết số điện, số nước tiêu thụ và mã VietQR thanh toán điện nước.
  3. *Tiền phạt Vi phạm:* Xem biên bản vi phạm và mã VietQR nộp phạt.

---

## 11. Phần IX: Quản lý Vi phạm & Chế tài Hiện trường (Violations)

* **Đường dẫn truy cập:** `Menu Sidebar > Vi phạm & Xử phạt` (`/admin/violations`)
* **Thiết bị khuyến nghị:** Điện thoại thông minh (Smartphone) hoặc Máy tính bảng có kết nối 4G/Wifi khi đi tuần tra hiện trường bến xe.

```mermaid
flowchart TD
    Patrol["Cán bộ đi tuần tra phát hiện vi phạm"] --> OpenForm["Mở Form Lập Biên Bản trên ĐTDĐ"]
    OpenForm --> SmartSync["Chọn Kiosk (Hệ thống tự điền Chủ quầy & HĐ)"]
    SmartSync --> TakePic["Chụp từ 1 - 5 ảnh bằng chứng tại chỗ"]
    TakePic --> Fine{"Có phạt tiền không?"}
    Fine -- Có phạt tiền --> Debt["Hệ thống sinh công nợ phạt (pending)"]
    Fine -- Không phạt --> Warn["Nhắc nhở / Yêu cầu khắc phục"]
    Debt --> Portal["Khách quét mã xem ảnh & Gửi giải trình"]
    Warn --> Portal
    Portal --> Review["Staff kiểm tra hiện trường khắc phục"]
    Review -- "Đã dọn dẹp sạch sẽ" --> FieldOK["Staff bấm: Nghiệm thu hiện trường (resolved_field)"]
    Review -- "Cố tình chây ỳ" --> Escalate["Chuyển cấp Xử lý Nghiêm khắc (escalated)"]
    FieldOK --> CheckFine{"Có tiền phạt chưa nộp?"}
    CheckFine -- "Còn tiền phạt" --> WaitPay["Treo nợ Kế toán / VietQR nộp phạt"]
    WaitPay --> PayAction["Kế toán bấm Thu tiền / VietQR khớp lệnh (paid)"]
    PayAction --> FullClose["Biên bản đóng hoàn tất toàn diện (resolved)"]
    CheckFine -- "Không có phạt (0đ) hoặc Đã nộp" --> FullClose
```

### 9.1. Quy trình Tuần tra & Lập Biên bản Vi phạm Trực tiếp Ngoài bến
1. Bấm **+ Lập biên bản mới** (`/admin/violations/create`).
2. Nhập tiêu đề sự việc: Ví dụ: *Lấn chiếm lòng đường đón trả khách*, *Tự ý câu móc nguồn điện ngoài thiết kế*, *Xả rác thải dầu mỡ ra rãnh thoát nước*.
3. Ghi mô tả chi tiết: Nêu rõ vị trí, thời điểm phát hiện, hành vi cụ thể và tang vật vi phạm.

---

### 9.2. Cơ chế Đồng bộ Hai Chiều Thông minh (Kiosk ⮂ Khách thuê)

Hệ thống tích hợp thuật toán đồng bộ hai chiều giúp cán bộ không bị chọn sai người:
* **Cách 1: Chọn Kiosk trước (Khuyên dùng ngoài hiện trường):**
  * Cán bộ nhìn thấy biển số Kiosk ngoài bến (ví dụ `K-A02`) ➔ Nhấp chọn `K-A02`.
  * Hệ thống tức thì nhận diện và **tự động điền đúng tên Chủ quầy**, Số điện thoại liên hệ và **Mã Hợp đồng đang hiệu lực** kèm nhãn xanh *Đang hiệu lực*.
* **Cách 2: Chọn Khách thuê trước:**
  * Nếu cán bộ làm việc trực tiếp với chủ hộ: Chọn tên khách hàng.
  * Nếu khách chỉ thuê 1 quầy: Hệ thống tự chọn luôn quầy đó.
  * Nếu khách thuê nhiều quầy: Hệ thống chủ động **lọc danh sách quầy chỉ còn các quầy do khách này thuê** để cán bộ chọn đúng quầy vi phạm.
  * Nút `[Hiện tất cả quầy]`: Cho phép mở lại toàn bộ danh sách Kiosk bất kỳ lúc nào nếu muốn đổi vị trí.

---

### 9.3. Phân loại Mức độ Vi phạm & Tự động Sinh Công nợ Phạt
* **Chọn Danh mục vi phạm (`violation_catalog_id`):**
  * *Mức độ Nhẹ (Low):* Treo biển quảng cáo sai quy định, để hàng hóa tràn ra ngoài vạch kẻ ranh giới quầy (< 0.5m). Gợi ý mức phạt: Nhắc nhở hoặc phạt 200.000 đ - 500.000 đ.
  * *Mức độ Trung bình (Medium):* Xả rác bừa bãi, không niêm yết giá bán, câu móc thiết bị điện công suất lớn gây sụt áp. Khung phạt: 1.000.000 đ - 2.000.000 đ.
  * *Mức độ Nghiêm trọng (High):* Kinh doanh hàng lậu, chất dễ cháy nổ, cờ bạc, đánh nhau gây mất trật tự bến xe, vi phạm an toàn PCCC. Khung phạt: 3.000.000 đ - 5.000.000 đ hoặc đình chỉ kinh doanh.
* **Tải ảnh bằng chứng hiện trường:**
  * Dùng điện thoại chụp trực tiếp từ 1 đến 5 tấm ảnh rõ nét hành vi vi phạm.
* **Hạn chót khắc phục (`deadline_date`):** Chọn hạn chót yêu cầu chủ quầy phải thu dọn, trả lại hiện trạng ban đầu (ví dụ: trong vòng 24h hoặc 3 ngày).
* **Tự động hóa tài chính:**
  * Nếu cán bộ áp dụng mức phạt tiền > 0, hệ thống **tự động sinh một khoản công nợ phạt trong phân hệ Thanh toán của Hợp đồng đó**, ghi chú rõ: `Tiền phạt biên bản #BB-YYYYMM-XXXX`.
  * Đồng thời gửi thông báo tự động đến tài khoản khách hàng và điện thoại cán bộ phụ trách.

---

### 9.4. Cổng Tiếp nhận Giải trình Vi phạm của Hộ kinh doanh
* Chủ Kiosk có thể truy cập Cổng công khai tại `https://benxehue.cloud/portal/my-violations`.
* Nhập Mã biên bản (ví dụ: `BB-202609-0012`) và Số điện thoại chính chủ để xác thực danh tính.
* Xem toàn bộ hình ảnh cán bộ đã chụp hiện trường.
* Nhập nội dung giải trình sửa sai và tải lên ảnh chụp mặt bằng sau khi đã dọn dẹp khắc phục.

---

### 9.5. Thẩm định Hiện trường, Nghiệm thu (`resolved_field`) vs. Gạch nợ Tiền phạt (`paid`)

#### A. Rủi ro Thất thoát Tài chính & Nguyên tắc Tách biệt Thẩm quyền (Segregation of Duties)
* **Thực trạng rủi ro trước đây:** Cán bộ Staff sau khi kiểm tra hiện trường bấm *Nghiệm thu & Đóng biên bản*, hệ thống tự động gạch nợ tiền phạt sang `paid`. Tuy nhiên, Cán bộ Staff ngoài hiện trường không giữ vai trò thủ quỹ/kế toán. Nếu Staff thông đồng hoặc nghiệm thu khống khi khách chưa thực nộp tiền phạt vào tài khoản/quỹ, hệ thống vẫn tự động gạch nợ, dẫn tới **thất thoát doanh thu bến xe và sai lệch sổ quỹ kế toán**.
* **Giải pháp chuẩn hóa:** Hệ thống tách biệt hoàn toàn thành **2 trạng thái độc lập**:
  1. `resolved_field`: **Đã nghiệm thu hiện trường** (Cán bộ Staff xác nhận mặt bằng đã dọn dẹp, tháo dỡ hoàn trả hiện trạng).
  2. `paid`: **Đã nộp tiền phạt** (Chỉ ghi nhận khi Kế toán thu tiền mặt xuất phiếu thu hoặc Khách quét mã VietQR khớp lệnh ngân hàng thành công).
  * Biên bản chỉ được đóng hoàn tất toàn diện (`resolved`) khi **ĐỒNG THỜI ĐẠT CẢ 2 ĐIỀU KIỆN** (hoặc vi phạm không áp dụng phạt tiền `fine_amount = 0`).

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Cán bộ Staff Hiện trường
    participant System as Hệ thống Kiosk
    actor Tenant as Chủ Quầy Kiosk
    actor Accountant as Kế toán Quỹ Bến xe

    Tenant->>Tenant: Thu dọn mặt bằng & nộp giải trình online
    Staff->>Staff: Đến quầy kiểm tra thực tế
    Staff->>System: Bấm "Nghiệm thu hiện trường" (resolved_field)
    Note over System: Hệ thống lưu vết hiện trường OK, TUYỆT ĐỐI KHÔNG gạch nợ tiền phạt!
    System-->>Tenant: Thông báo: Hiện trường đạt yêu cầu, còn nợ tiền phạt
    Tenant->>Accountant: Nộp tiền mặt / Quét mã VietQR ngân hàng
    Accountant->>System: Ghi nhận thanh toán / VietQR khớp lệnh (paid)
    Note over System: Đủ 2 điều kiện: Hiện trường OK + Tiền đã vào quỹ
    System->>System: Tự động đổi trạng thái sang RESOLVED (Đóng hoàn tất hồ sơ)
```

#### B. Quy trình Thao tác Thực tế cho Cán bộ Staff & Kế toán

Cán bộ mở chi tiết biên bản trên hệ thống (`/admin/violations/{id}`):

* **Bước 1: Cán bộ Staff Nghiệm thu Hiện trường (`resolved_field`):**
  * Cán bộ kiểm tra thực tế thấy hộ kinh doanh đã dọn dẹp sạch sẽ, tháo dỡ biển hiệu lấn chiếm hoặc bổ sung thiết bị PCCC theo yêu cầu.
  * Nhập nhận xét vào ô *Nội dung kết luận nghiệm thu* (ví dụ: *"Đã kiểm tra thực địa lúc 14:00, quầy đã dọn sạch rác thải và dời tủ vào vạch kẻ quy định, xác nhận hiện trường đạt yêu cầu"*).
  * Bấm nút **Xác nhận Nghiệm thu Hiện trường (resolved_field)**:
    - Trạng thái biên bản chuyển sang nhãn xanh da trời `resolved_field`.
    - Ghi nhận cán bộ nghiệm thu (`resolved_by`) và thời điểm (`resolved_at`).
    - **Cơ chế bảo vệ quỹ:** Bản ghi công nợ phạt trong phần Lịch thanh toán (`contract_payment_schedules`) **VẪN GIỮ NGUYÊN trạng thái chờ nộp (`pending`/`overdue`)**, số tiền nợ không đổi. Staff tuyệt đối không có quyền gạch nợ này.
    - *Trường hợp đặc biệt:* Nếu vi phạm không phạt tiền (`fine_amount = 0`), biên bản sẽ tự động chuyển thẳng sang `resolved` (Đóng hoàn tất) vì không có nghĩa vụ tài chính cần thu.

* **Bước 2: Bộ phận Kế toán Thu tiền & Tất toán Biên bản (`paid` ➔ `resolved`):**
  * Hộ kinh doanh mang tiền mặt đến nộp tại Phòng Kế toán hoặc quét mã VietQR trên Cổng tra cứu:
    - *Nộp qua VietQR:* Ngân hàng gửi webhook báo khớp lệnh ➔ Hệ thống tự động gạch nợ `paid`.
    - *Nộp tiền mặt tại bến:* Kế toán vào menu `Thanh toán` > Tab `Tiền phạt VP`, nhấp **Ghi nhận thanh toán**, chọn loại `Tiền mặt`, đính kèm phiếu và bấm xác nhận ➔ Khoản phạt chuyển sang `paid`.
  * **Cơ chế tự động đóng hồ sơ:** Khi khoản phạt được chuyển sang `paid`, hệ thống kiểm tra: Nếu biên bản này **đã được Staff nghiệm thu hiện trường (`resolved_field`)**, hệ thống sẽ tự động nâng trạng thái biên bản lên **Đã hoàn tất toàn diện (`resolved`)**.

* **Trường hợp Chuyển cấp Xử lý Nghiêm khắc (Escalate):**
  * Hộ kinh doanh có thái độ chống đối, cố tình không dọn dẹp hoặc quá hạn nộp phạt.
  * Cán bộ nhấp nút **Chuyển cấp xử lý nghiêm khắc (Escalate)**.
  * Vụ việc chuyển sang trạng thái báo động đỏ `escalated` để trình Ban Giám Đốc áp dụng biện pháp chế tài: Tạm đình chỉ quầy, ngưng cấp điện nước hoặc đơn phương chấm dứt hợp đồng.

---

## 12. Phần X: Trung tâm Cảnh báo Rủi ro Vận hành (Alerts)

* **Đường dẫn truy cập:** `Menu Sidebar > Cảnh báo hệ thống` (`/admin/alerts`)

Hệ thống hoạt động như một rada tự động quét dữ liệu mỗi ngày và phân loại 3 nguy cơ rủi ro cao:

```
+-----------------------------------------------------------------------------------------+
|                               RADAR CẢNH BÁO RỦI RO VẬN HÀNH                            |
+--------------------------------+----------------------------+---------------------------+
| ⏳ HỢP ĐỒNG SẮP HẾT HẠN (4)    | 💰 NỢ CƯỚC QUÁ HẠN (5)     | ⚠️ VI PHẠM TỒN ĐỌNG (2)   |
| • 2 HĐ còn dưới 30 ngày        | • Tổng nợ: 18.500.000 đ    | • 1 biên bản quá hạn nộp  |
| • 2 HĐ đã quá hạn chưa thanh lý| • Quá hạn từ 3 - 25 ngày   | • 1 biên bản đang leo thang|
+--------------------------------+----------------------------+---------------------------+
```

### 10.1. Cảnh báo Hợp đồng Đáo hạn (Mốc 45 ngày, 30 ngày & Quá hạn)
* Tự động lọc các hợp đồng có `end_date` còn dưới 45 ngày hoặc đã quá ngày kết thúc mà chưa thanh lý.
* Hiển thị số ngày còn lại (hoặc số ngày đã quá hạn với nhãn đỏ đậm).
* Có nút bấm gọi nhanh cho khách và nút chuyển sang màn hình Hợp đồng để làm thủ tục tái ký hoặc thanh lý trả cọc.

### 10.2. Cảnh báo Nợ Quá hạn & Đếm số ngày trễ nợ
* Liệt kê chi tiết toàn bộ các kỳ tiền nhà, hóa đơn điện nước đã quá ngày `due_date` mà chưa nộp.
* Tự động tính toán số ngày trễ hạn (*Days overdue*).
* Cung cấp số tiền nợ cụ thể và nút *Thu nợ ngay* để nhân viên hiện trường tiến hành đôn đốc thu hồi vốn.

### 10.3. Cảnh báo Vi phạm Tồn đọng & Trễ hạn nộp phạt
* Cảnh báo các biên bản vi phạm đã quá hạn chót khắc phục (`deadline_date`) mà chủ quầy chưa gửi giải trình hoặc chưa hoàn thành nộp phạt.

---

## 13. Phần XI: Quản trị Người dùng & Phân quyền Hệ thống (Users - Admin)

> Phân hệ này dành riêng cho **Quản trị viên Cấp cao (Admin)**.

* **Đường dẫn truy cập:** `Menu Sidebar > Người dùng` (`/admin/users`)

### 11.1. Thêm mới Cán bộ & Cơ chế Tạo Mật khẩu Ngẫu nhiên An toàn
1. Bấm nút **+ Thêm người dùng**.
2. Nhập Họ và tên, Địa chỉ Email công vụ, Số điện thoại (10 chữ số) và Phân quyền (`Admin` hoặc `Staff`).
3. **Cơ chế Sinh Mật khẩu Tự động:**
   * Thay vì để quản trị viên đặt mật khẩu yếu, hệ thống tự động sinh một chuỗi mật khẩu ngẫu nhiên **12 ký tự cực kỳ an toàn** (`PasswordHelper::generate(12)`), bao gồm đủ chữ hoa, chữ thường, số và ký tự đặc biệt.
   * Đồng thời bật cờ bắt buộc đổi mật khẩu lần đầu: `must_change_password = true`.
4. **Cửa sổ Thông tin Cấp phát (Credential Modal):**
   * Sau khi lưu, màn hình hiện bảng thông tin cấp phát chứa: Tên cán bộ, Email, Mật khẩu khởi tạo và nút **Sao chép thông tin (Copy)**.
   * Admin bấm copy và gửi tin nhắn bảo mật cho cán bộ đó để đăng nhập lần đầu.

---

### 11.2. Khóa / Mở khóa Tài khoản Nhân sự (Toggle Status)
* Khi cán bộ nghỉ việc, luân chuyển công tác hoặc tạm nghỉ chế độ:
* Admin chỉ cần nhấp vào nút **Chuyển đổi trạng thái (Toggle Status)** tại dòng cán bộ đó.
* Tài khoản chuyển sang trạng thái `Khóa (Inactive)`. Ngay tại thời điểm đó, nếu cán bộ đang đăng nhập, phiên làm việc sẽ bị vô hiệu hóa tức thì, ngăn chặn hoàn toàn truy cập dữ liệu nội bộ.
* Hệ thống có cơ chế bảo vệ: **Admin tuyệt đối không thể tự khóa tài khoản của chính mình**.

---

### 11.3. Đặt lại Mật khẩu (Reset Password) Một chạm & Lịch sử Cấp phát
* Khi cán bộ quên mật khẩu:
  1. Admin tìm tài khoản của cán bộ đó ➔ Nhấp nút **Đặt lại mật khẩu (Reset Password)**.
  2. Hệ thống gọi AJAX tức thì sinh ra một mật khẩu ngẫu nhiên mới 12 ký tự.
  3. Kích hoạt lại cờ `must_change_password = true`.
  4. Mở cửa sổ hiển thị mật khẩu mới để Admin sao chép gửi cho cán bộ.
* **Xem lịch sử cấp phát (`resetHistory`):**
  * Nhấp vào biểu tượng Lịch sử: Hệ thống hiển thị bảng lưu vết 50 lần thay đổi mật khẩu gần nhất (Ai là người reset, Địa chỉ IP thực hiện, Thời gian chính xác đến từng giây).

---

### 11.4. Nguyên tắc Bất biến: Tuyệt đối Cấm Xóa Cứng (No Hard Delete - 403 Forbidden)

Nhằm đảm bảo an toàn thông tin pháp lý và tính toàn vẹn của dữ liệu kiểm toán (Audit Trail):
* Hệ thống **KHÔNG CÓ TÍNH NĂNG XÓA TÀI KHOẢN NGƯỜI DÙNG**.
* Toàn bộ thao tác gửi yêu cầu HTTP `DELETE /admin/users/{id}` đều bị chặn đứng ở tầng Controller với thông báo: **403 Forbidden - Thao tác bị cấm: Hệ thống tuyệt đối không xóa cứng người dùng**.
* Tất cả tài khoản nhân sự nghỉ việc đều được quản lý bằng cơ chế chuyển trạng thái `Khóa (Inactive)` để giữ nguyên vẹn lịch sử các biên bản vi phạm, hóa đơn và hợp đồng do cán bộ đó từng tạo ra trong quá khứ.

---

## 14. Phần XII: Báo cáo Thống kê & Phân tích Doanh thu (Reports)

* **Đường dẫn truy cập:** `Menu Sidebar > Báo cáo & Thống kê` (`/admin/reports`)
* **Đối tượng:** Admin (Toàn quyền xuất PDF), Staff (Xem dữ liệu).

### 12.1. Bộ lọc Báo cáo theo Khoảng Thời gian & Phân khu
* **Khoảng thời gian:** Chọn *Từ ngày ... Đến ngày ...* (mặc định hiển thị từ đầu năm đến cuối năm hiện tại).
* **Bộ lọc Phân khu:** Lọc riêng từng phân khu: Khu A (Mặt tiền), Khu B (Phòng vé), Khu C (Bến bãi) hoặc Tất cả các phân khu.

### 12.2. Phân tích Hiệu suất Phân khu (Zone Performance)
Bảng tổng hợp phân tích trực quan:
* Tên phân khu.
* Tổng số mặt bằng được quy hoạch.
* Số lượng quầy đang cho thuê thực tế.
* Số lượng quầy còn trống chưa khai thác.
* Tổng doanh thu tiền thuê đóng góp của từng khu vực.
* Giúp lãnh đạo nhận định rõ khu vực nào kinh doanh hiệu quả, khu vực nào kén khách để điều chỉnh biểu giá thuê hợp lý.

### 12.3. Xuất Bản In Báo cáo Doanh thu PDF Khổ A4
* Nhấp nút **Xuất Báo Cáo PDF**.
* Hệ thống kết xuất tài liệu PDF chuẩn in ấn:
  * Quốc hiệu, Tiêu ngữ, Tên đơn vị Ban Quản Lý Bến Xe Huế.
  * Bảng biểu tổng hợp số liệu diện tích, tỷ lệ lấp đầy, doanh thu phân bổ.
  * Phần chữ ký xác nhận của Người lập biểu, Kế toán trưởng và Giám đốc Bến xe phục vụ các cuộc họp giao ban định kỳ.

---

## 15. Phần XIII: Hướng dẫn Khắc phục Sự cố Hiện trường & Câu hỏi Thường gặp (Troubleshooting)

### 13.1. Bảng Xử lý Sự cố Nghiệp vụ Thường gặp

| Tình huống sự cố | Nguyên nhân kỹ thuật | Hướng dẫn xử lý dứt điểm cho Cán bộ |
| :--- | :--- | :--- |
| **Không tìm thấy Kiosk khi tạo Hợp đồng mới** | Kiosk đang ở trạng thái `Đang thuê (rented)` hoặc `Bảo trì (maintenance)`. | Vào menu *Quầy/Kiosk*, kiểm tra trạng thái quầy. Chỉ Kiosk có trạng thái `Còn trống (available)` mới xuất hiện trong danh sách tạo hợp đồng. Nếu quầy vừa hết hạn hợp đồng cũ, cần vào thanh lý hợp đồng cũ trước. |
| **Báo lỗi khi ghi chỉ số điện nước:** *"Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ"* | 1. Cán bộ nhập nhầm chữ số hàng đơn vị hoặc hàng chục.<br>2. Đồng hồ cơ quay hết vòng (vượt mốc 9999 về 0001) hoặc công tơ hỏng được thay mới (về 0000). | 1. Nếu do gõ nhầm: Kiểm tra lại ảnh chụp chỉ số thực tế ngoài bến và nhập lại.<br>2. Nếu do quay vòng hoặc thay mới: **Tích chọn ô "Đồng hồ thay mới / Quay vòng (Meter Rollover / Reset)"** trên form. Hệ thống mở khóa cho phép $Số\_mới < Số\_cũ$ và tự động áp dụng công thức: $\text{Sản lượng} = (\text{Chỉ số cực đại} - \text{Số cũ}) + \text{Số mới}$. Tuyệt đối không cần phải xóa hóa đơn hay tính nhẩm ngoài sổ sách! |
| **Hệ thống báo lỗi khi tạo Hóa đơn:** *"Hợp đồng đã được lập hóa đơn cho kỳ này"* | Kiosk này đã có người lập hóa đơn cho tháng đó rồi (`billing_month` bị trùng). | Vào menu *Điện nước & Dịch vụ*, lọc theo tháng đó và gõ mã Kiosk để kiểm tra hóa đơn đã tạo. Không lập trùng lặp. |
| **Cán bộ Staff hoặc Admin không thấy nút Xóa hóa đơn điện nước** | 1. Cán bộ đăng nhập có vai trò là `Staff` (hệ thống chặn quyền xóa).<br>2. Hóa đơn đã ở trạng thái `Đã thanh toán (paid)` hoặc đã có `paid_at` (hệ thống tự động ẩn nút xóa để bảo vệ sổ quỹ). | 1. Nếu tài khoản là `Staff`: Liên hệ Admin nếu hóa đơn chưa thu tiền cần xóa lập lại.<br>2. Nếu hóa đơn **đã phát sinh thanh toán**: Hệ thống nghiêm cấm xóa cứng (kể cả Admin). Áp dụng quy trình *Điều chỉnh bù trừ kỳ kế tiếp (Credit Adjustment)* hoặc *Lập phiếu chi hoàn tiền (Void & Refund)* theo hướng dẫn chi tiết tại Mục 7.6. |
| **Staff đã bấm Nghiệm thu hiện trường nhưng trên Bảng thanh toán và Cổng tra cứu vẫn báo vi phạm còn nợ tiền phạt?** | Hệ thống áp dụng cơ chế tách biệt 2 trạng thái độc lập (`resolved_field` và `paid`) để bảo vệ nguồn thu bến xe. Staff chỉ xác nhận hiện trường đã dọn dẹp, không giữ vai trò kế toán nên tuyệt đối không được quyền gạch nợ trên sổ quỹ. | Khoản nợ phạt chỉ được gạch nợ khi Khách mang tiền mặt đến nộp tại Phòng Kế toán (Kế toán bấm *Ghi nhận thanh toán*) hoặc Khách quét mã VietQR chuyển khoản ngân hàng khớp lệnh thành công. Sau khi nộp phạt xong, biên bản sẽ tự động chuyển sang trạng thái đóng hoàn tất toàn diện (`resolved`). |
| **Khách hàng báo không tra cứu được biên bản giải trình** | Khách nhập sai Số điện thoại hoặc Mã biên bản. | Cán bộ kiểm tra trên hệ thống mã biên bản chuẩn (dạng `BB-YYYYMM-XXXX`) và số điện thoại đã lưu trên biên bản để đọc lại cho khách nhập đúng. |
| **Bản in Hợp đồng / Phiếu thu bị lệch mép giấy hoặc nhảy trang** | Cài đặt khổ giấy in trong trình duyệt web chưa đúng chuẩn. | Khi hộp thoại In của máy tính mở ra: <br>• Mục **Khổ giấy (Paper size):** Chọn `A4`.<br>• Mục **Tỷ lệ (Scale):** Chọn `Mặc định` hoặc `Vừa với trang (Fit to printable area)`.<br>• Bỏ tích chọn ô *Tiêu đề và chân trang (Headers and footers)* để bản in sạch đẹp. |
| **Tài khoản bị thông báo khóa 60 giây khi đăng nhập** | Đăng nhập sai mật khẩu quá 15 lần trong 1 phút. | Chờ hết 60 giây để hệ thống tự động mở khóa. Kiểm tra lại xem phím `Caps Lock` có đang bật không trước khi nhập lại mật khẩu. |
| **Kiosk đang cho thuê bị sự cố kỹ thuật hạ tầng (dột nước, hỏng điện) phải tạm dừng kinh doanh** | Sự cố bất khả kháng xuất phát từ cơ sở vật chất của bến xe trong lúc hợp đồng còn hiệu lực. | 1. Mở form Kiosk, chuyển trạng thái sang `Bảo trì (maintenance)`.<br>2. Nhập lý do, ngày dự kiến hoàn thành và **tích chọn "Tạm ngưng tính tiền thuê (is_rent_paused)"**.<br>3. Áp dụng 1 trong 2 phương án tài chính: (a) Cấn trừ tiền thuê kỳ kế tiếp theo công thức: $\text{Giảm trừ} = (\text{Giá thuê}/30) \times \text{Số ngày gián đoạn}$; hoặc (b) Lập Phụ lục Hợp đồng gia hạn thêm số ngày thuê tương ứng (Mục 4.5). Khi sửa xong bấm *Reactivate*, hệ thống sẽ tự động khôi phục về trạng thái `Đang thuê (rented)`. |
| **Báo lỗi khi gửi đơn thuê hoặc đăng nhập:** *"Số điện thoại phải gồm đúng 10 chữ số..."* hoặc *"Số CCCD phải gồm chính xác 12 chữ số..."* | Người dùng điền thừa hoặc thiếu chữ số (ví dụ SĐT 9 số hoặc 11 số; CCCD 10, 11 hoặc 13 số), hoặc SĐT không đúng đầu số di động Việt Nam. | Hệ thống thiết lập bộ lọc định danh nghiêm ngặt chuẩn quốc gia để chống dữ liệu rác và bảo vệ sổ hộ kinh doanh:<br>• **Số điện thoại:** Bắt buộc **chính xác 10 chữ số**, bắt đầu bằng `03`, `05`, `07`, `08`, `09`. Không được thêm mã vùng quốc tế `+84` hay dấu gạch nối.<br>• **Số CCCD:** Bắt buộc **chính xác 12 chữ số** (theo mẫu Căn cước công dân gắn chip của Bộ Công An). Kiểm tra lại dãy 12 số trên mặt trước thẻ và nhập lại đúng. |

---

### 13.2. Quy chuẩn Kỹ thuật về Tệp Tải lên Hệ thống

* **Ảnh chụp Căn cước công dân (CCCD 2 mặt):**
  * Định dạng: `JPG`, `JPEG`, `PNG`.
  * Dung lượng tối đa: **5MB / ảnh**.
  * Yêu cầu: Đủ ánh sáng, không lóa đèn flash vào số CCCD, không bị che khuất góc thẻ.
* **Ảnh chụp Kiosk (4 Slot Mặt bằng):**
  * Định dạng: `JPG`, `PNG`, `WEBP`.
  * Dung lượng tối đa: **5MB / ảnh**.
  * Khuyến nghị: Chụp ngang tỉ lệ 4:3 hoặc 16:9 để hiển thị đẹp nhất trên sơ đồ và cổng thông tin.
* **Ảnh bằng chứng Vi phạm hiện trường:**
  * Định dạng: `JPG`, `JPEG`, `PNG`, `WEBP` hoặc video ngắn `MP4`, `MOV`.
  * Dung lượng tối đa: **10MB / file**.
* **Chứng từ thanh toán / Biên lai ngân hàng / Scan hợp đồng:**
  * Định dạng: `PDF`, `JPG`, `PNG`.
  * Dung lượng tối đa: **5MB - 10MB**.

---

---

## 14. Phần XIV: Chuẩn Hóa Định Danh Người Thao Tác & Dấu Vết Kiểm Toán (Audit Trail System)

### 14.1. Mục tiêu & Nguyên tắc Bảo mật Chống Giả Mạo (Anti-Tampering & Audit Integrity)
Để khắc phục tình trạng thiếu hụt dữ liệu người thao tác, mất dấu vết kiểm toán khi có tranh chấp, và phục vụ công tác đánh giá KPI năng suất làm việc của cán bộ bến xe, hệ thống áp dụng cơ chế tự động hóa kiểm toán toàn diện:
1. **Tự động nhận diện từ Phiên đăng nhập bảo mật:** Khi cán bộ thao tác lập hợp đồng, chốt chỉ số điện nước, thu nạp tiền quỹ hoặc lập biên bản vi phạm, hệ thống tự động trích xuất `auth()->id()` của tài khoản đang đăng nhập thông qua Trait `App\Traits\TracksUserActions` và Model Events.
2. **Tuyệt đối chống chèn đè từ Client (Anti-Tampering):** Hệ thống chặn đứng mọi hành vi gửi kèm các trường `created_by`, `updated_by`, `handled_by`, `received_by` từ Form / API phía người dùng. Giá trị luôn được thiết lập trực tiếp từ Backend để bảo đảm tính khách quan tuyệt đối.
3. **Bảo toàn dữ liệu lịch sử khi nhân sự thay đổi (`ON DELETE SET NULL`):** Toàn bộ các khóa ngoại định danh cán bộ đều liên kết với bảng `users(id)` với ràng buộc `ON DELETE SET NULL`. Khi một cán bộ nghỉ việc hoặc bị chuyển sang trạng thái `Khóa (inactive)`, toàn bộ hợp đồng, hóa đơn, phiếu thu và biên bản vi phạm cũ do cán bộ đó thụ lý vẫn bảo lưu đầy đủ lịch sử, không gây lỗi hệ thống hay làm mất cân đối sổ sách.

### 14.2. Danh mục Bảng Nghiệp vụ & Trường Định Danh Kiểm Toán Chuẩn Hóa

| Tên Bảng Nghiệp vụ | Model Eloquent | Trường Định Danh Kiểm Toán | Quan hệ Eloquent Model | Diễn giải & Thời điểm Ghi nhận |
| :--- | :--- | :--- | :--- | :--- |
| `booking_requests` | `BookingRequest` | `handled_by` | `handledBy()` / `handler()` | Cán bộ tiếp nhận và xử lý đơn thuê Kiosk từ khách hàng. |
| `contracts` | `Contract` | `created_by`<br>`updated_by` | `creator()`<br>`updater()` | • `created_by`: Cán bộ/Admin khởi tạo hợp đồng thuê mặt bằng.<br>• `updated_by`: Cán bộ/Admin cập nhật nội dung, phụ lục hợp đồng gần nhất. |
| `utility_bills` | `UtilityBill` | `recorded_by`<br>`paid_by_staff_id` | `recorder()`<br>`paidByStaff()` | • `recorded_by`: Cán bộ tuần tra đi chốt chỉ số đồng hồ điện/nước thực tế ngoài bến.<br>• `paid_by_staff_id`: Cán bộ thu ngân / Kế toán xác nhận đã thu tiền kỳ hóa đơn. |
| `contract_payment_schedules` | `ContractPaymentSchedule` | `received_by` | `receiver()` | Cán bộ / Thủ quỹ tiếp nhận tiền mặt hoặc xác nhận thanh toán kỳ cước. |
| `payment_transactions` | `PaymentTransaction` | `received_by` | `receiver()` | Cán bộ thu ngân thực hiện giao dịch thu tiền mặt/chuyển khoản cụ thể. |
| `kiosk_violations` | `KioskViolation` | `created_by`<br>`resolved_by` | `creator()`<br>`resolver()` | • `created_by`: Cán bộ tuần tra phát hiện hành vi vi phạm và lập biên bản.<br>• `resolved_by`: Cán bộ xác nhận nghiệm thu hiện trường sau khi chủ quầy khắc phục. |
| `users` | `User` | `created_by` | `creator()` | Quản trị viên (Admin) khởi tạo tài khoản nhân sự này trong hệ thống. |

### 14.3. Ứng Dụng Hiển Thị Trên Giao Diện & Mẫu In Hành Chính

#### A. Bảng Danh Sách Quản Lý (Index Views)
* **Danh sách Hợp đồng:** Cột mã hợp đồng bổ sung nhãn thông tin người tạo: `[Biểu tượng User] Tên cán bộ lập hợp đồng`.
* **Danh sách Điện Nước:** Cột mã hóa đơn hiển thị tên cán bộ chốt chỉ số (`recorder`); Cột trạng thái đã thanh toán hiển thị tên cán bộ đã thu tiền (`paidByStaff`).
* **Trung tâm Thu phí (Payments):** Cột trạng thái hiển thị tên cán bộ thu tiền / người nghiệm thu đối với từng khoản cước, tiền điện nước hoặc tiền phạt.
* **Cửa sổ Xem Nhanh Giao Dịch (Detail Modal):** Bổ sung dòng thông tin `Cán bộ thu / xử lý` để Admin và Kế toán đối chiếu tức thì mà không cần mở trang chi tiết.

#### B. Khung Thông Tin Vết Kiểm Toán (Audit Meta Box) Trên Trang Chi Tiết (Show Views)
* **Hồ sơ Hợp đồng (`contracts.show`):** Bổ sung Card *"Vết Kiểm Toán & Tác Nghiệp"* hiển thị:
  * Cán bộ lập hợp đồng & Thời điểm tạo.
  * Cán bộ cập nhật gần nhất & Thời điểm chỉnh sửa.
  * Nếu tạo từ Đơn thuê (`booking_requests`): Hiển thị mã đơn liên kết và Cán bộ thụ lý ban đầu.
* **Phiếu Báo Điện Nước (`utility_bills.show`):** Bổ sung Meta Box 3 cột chuẩn hóa:
  * Cán bộ chốt chỉ số & Ngày chốt.
  * Cán bộ lập hóa đơn & Thời điểm khởi tạo.
  * Cán bộ thu tiền / Kế toán xác nhận & Thời điểm thu nạp quỹ.
* **Biên Bản Vi Phạm (`violations.show`):** Bổ sung phân định rõ ràng giữa *Cán bộ phát hiện & Lập biên bản* với *Cán bộ xác nhận nghiệm thu hiện trường*.

#### C. Bản In Văn Bản Chuẩn Hóa Kế Toán & Pháp Lý (Print Templates)
* **Hợp đồng Thuê Mặt bằng (Khổ A4):** Chân trang tự động điền họ tên cán bộ thụ lý / lập hợp đồng và thời điểm lập biểu chính thức.
* **Phiếu Thu Tiền Chuẩn Mẫu 01-TT:** Mục *"Người lập phiếu"* và *"Thủ quỹ"* tự động điền chính xác họ tên của cán bộ / kế toán đã thực hiện thao tác thu tiền trên hệ thống (thay vì in tên tài khoản đang xem máy in).
* **Phiếu Báo Tiền Điện Nước:** Mục *"Người lập biểu"* in đúng họ tên cán bộ đã ghi nhận chỉ số công tơ.
* **Biên Bản Vi Phạm Quy Chế (Khổ A4):**
  * Mục *"Người lập biên bản"*: Tự động in họ tên cán bộ tuần tra hiện trường.
  * Mục *"Đại diện Ban Quản Lý Bến Xe"*: Tự động in họ tên cán bộ đã nghiệm thu và phê duyệt biên bản.

---

### 14.4. Ứng Dụng Trong Đánh Giá Năng Suất Lao Động & Ca Trực (Staff KPIs)
Cơ sở dữ liệu định danh chuẩn hóa cho phép Ban Quản Lý:
1. **Truy cứu trách nhiệm nhanh:** Khi phát sinh khiếu nại về chỉ số điện nước sai lệch hoặc hợp đồng thiếu phụ lục, BQL xác định được ngay cán bộ phụ trách khâu đó để đối chất và xử lý.
2. **Thống kê năng suất ca trực:** Tổng hợp chính xác số lượng biên bản vi phạm mỗi nhân viên lập trong tháng, số lượng hồ sơ đơn thuê đã tiếp nhận, và tổng số tiền mặt từng nhân sự đã thu nạp về tài khoản quỹ bến xe.

---

### 13.3. Kênh Hỗ trợ Kỹ thuật & Báo cáo Sự cố Máy chủ

Khi phát sinh sự cố nghẽn mạng, lỗi hệ thống máy chủ (Mã lỗi 500) hoặc cần hỗ trợ cấp quyền khẩn cấp:
* **Bộ phận Quản trị Kỹ thuật Hệ thống Thông tin Bến Xe Huế**
* **Email công vụ:** `admin@benxehue.vn` / `hotro@benxehue.vn`
* **Cổng quản trị trực tiếp:** `https://benxehue.cloud/admin`
* **Đường dây nóng kỹ thuật:** 0234.382.xxxx *(Nhánh 102 - Phòng Điều hành Kỹ thuật)*

---
*Tài liệu này được lưu hành nội bộ phục vụ công tác tập huấn, bàn giao công việc và chuẩn hóa quy trình nghiệp vụ tại Bến Xe Huế.*

