# KẾ HOẠCH NÂNG CẤP TOÀN DIỆN MOBILE APP & PHÂN QUYỀN (RBAC & UX HARDENING)

> **Dự án**: Hệ thống Bến xe Thông minh kết hợp RFID, AI Vision & Quản trị Kiosk Thương mại (`Kiosk_Rental_System`)  
> **Phân hệ**: Ứng dụng di động Flutter (`mobile_app/`) & RESTful API Sanctum (`kiosk_rental/`)  
> **Mục tiêu**: Xử lý triệt để 100% các lỗ hổng phân quyền (RBAC), xóa bỏ dữ liệu tĩnh hard-coded, hoàn thiện vòng lặp thanh toán VietQR và cá nhân hóa trải nghiệm người dùng theo 3 vai trò (Fleet, Staff Ops, Merchant Hub).  
> **Nguyên tắc**: Sửa tận gốc (Root-Cause First), Không chắp vá (Zero Band-Aid), Bằng chứng trước khi nghiệm thu (Evidence-Before-Assertion).

---

## 🧭 MA TRẬN PHÂN CHIA NHIỆM VỤ & THEO DÕI TIẾN ĐỘ

```
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 1: TÁI CẤU TRÚC PHÂN QUYỀN ĐỘNG & BẢO MẬT API (P0)          │
│ • Dynamic BottomNavigationBar • Middleware role • Test RBAC           │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 2: TRIỆT TIÊU DỮ LIỆU TĨNH & KẾT NỐI REALTIME STATS (P1)     │
│ • Gắn tên cán bộ động • Kết nối live stats xe bến & barie • Test Data  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 3: TỐI ƯU HÓA TRẢI NGHIỆM GIAO DIỆN & VÒNG LẶP VIETQR (P2)  │
│ • Home Dashboard theo Role • Auto-close VietQR • Validate điện nước    │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 4: TEST-DRIVE TOÀN DIỆN & CẬP NHẬT LÊN THIẾT BỊ THẬT        │
│ • Harness Check • Build Release APK • Cài đặt ADB thoại • Nghiệm thu   │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│ GIAI ĐOẠN 5: PHÂN HỆ GIÁM SÁT MẶT BẰNG KIOSK CHO CÁN BỘ VẬN HÀNH (P0)  │
│ • API GET staff/kiosks • StaffKioskDirectoryScreen • 1-click Tác nghiệp │
└────────────────────────────────────────────────────────────────────────┘
```

---

### GIAI ĐOẠN 1: TÁI CẤU TRÚC PHÂN QUYỀN ĐỘNG & BẢO MẬT (DYNAMIC RBAC & SECURITY)

- [x] **Task 1.1**: Tái cấu trúc thanh điều hướng `AuthenticatedHomeScreen` thành **Dynamic BottomNavigationBar**:
  - [x] **Task 1.1.1**: Xây dựng hàm `_buildRoleSpecificTabs(AuthCapabilities caps)` lọc danh sách `NavigationItem` và `Widget` theo quyền thực tế:
    - **Vai trò Cán bộ (`role: staff`)**: Chỉ hiển thị `[Trang chủ Cán bộ, Tác nghiệp Hiện trường, Lịch sử / Thông báo, Cá nhân]`. Ẩn hoàn toàn Tab Kiosk.
    - **Vai trò Tiểu thương (`role: customer`)**: Chỉ hiển thị `[Trang chủ Kiosk, Kiosk của tôi, Hóa đơn / Thanh toán, Thông báo, Cá nhân]`. Ẩn hoàn toàn Tab Vận hành.
    - **Vai trò Doanh nghiệp Vận tải (`role: fleet`)**: Chỉ hiển thị `[Trang chủ Ví VETC, Đội xe & Thẻ RFID, Lịch sử Vào/Ra, Thông báo, Cá nhân]`. Ẩn cả Tab Kiosk và Tab Vận hành.
    - **Vai trò Quản trị viên (`role: admin`)**: Hiển thị đầy đủ tất cả các tab chức năng.
  - [x] **Task 1.1.2**: Xử lý an toàn chỉ mục `_currentBottomTab` và `IndexedStack` qua `_navigateToTab(label)` tránh lỗi văng app `IndexOutOfRangeException`.
- [x] **Task 1.2**: Siết chặt Middleware Phân quyền trên Backend API (`kiosk_rental/routes/api.php`):
  - [x] **Task 1.2.1**: Bổ sung `middleware('role:customer,admin')` cho nhóm endpoint `/v1/merchant/...`.
  - [x] **Task 1.2.2**: Bổ sung `middleware('role:admin,staff,fleet')` cho nhóm endpoint `/v1/fleet/...`.
- [x] **Task 1.3**: Viết bài kiểm thử tự động hóa xác thực phân quyền:
  - [x] **Task 1.3.1**: Tạo Feature Test Backend `tests/Feature/MobileRbacSecurityTest.php` kiểm tra chặn 403 khi tài khoản khác quyền gọi chéo endpoint (5/5 tests PASS).
  - [x] **Task 1.3.2**: Tạo Widget Test Mobile `test/dynamic_navigation_rbac_test.dart` kiểm tra đúng số lượng và nội dung tab hiển thị tương ứng với từng role (4/4 tests PASS).

---

### GIAI ĐOẠN 2: TRIỆT TIÊU DỮ LIỆU TĨNH & KẾT NỐI REALTIME STATS (DYNAMIC DATA BINDING)

- [x] **Task 2.1**: Xóa bỏ dữ liệu tĩnh hard-coded tại `StaffOpsHubScreen`:
  - [x] **Task 2.1.1**: Thay thế tên tĩnh `"Trần Văn Hùng (NV-8821)"` và avatar bằng `user.name`, `user.employeeCode` và `user.department` từ phiên đăng nhập thực tế (`AuthSession`).
  - [x] **Task 2.1.2**: Hiển thị ca trực linh hoạt dựa trên giờ hệ thống (Sáng: 06:00 - 14:00; Chiều: 14:00 - 22:00; Đêm: 22:00 - 06:00).
- [x] **Task 2.2**: Kết nối số liệu thời gian thực "Xe trong bến" và "Trạng thái Barie" từ API:
  - [x] **Task 2.2.1**: Bind card "XE TRONG BẾN" với dữ liệu động từ `staffRepositoryProvider.fetchGateMonitorLive()` (`vehicles_in_yard`, `today_exits`, `occupancy_pct`) thay cho số "142/200" cố định.
  - [x] **Task 2.2.2**: Cập nhật trạng thái 4 cổng Barie (Vào 1, Vào 2, Ra A, Ra B) theo dữ liệu thực từ phần cứng IoT.
- [x] **Task 2.3**: Viết bài kiểm thử xác nhận `StaffOpsHubScreen` hiển thị dữ liệu động chính xác (`test/staff_ops_dynamic_data_test.dart` PASS 100%).

---

### GIAI ĐOẠN 3: TỐI ƯU HÓA TRẢI NGHIỆM GIAO DIỆN & VÒNG LẶP THANH TOÁN (UI/UX & PAYMENT LOOP)

- [x] **Task 3.1**: Cá nhân hóa Dashboard Màn hình Trang chủ theo Vai trò (Role-Tailored Home Dashboard):
  - [x] **Task 3.1.1**: Với Tiểu thương: Ẩn card đỗ xe và thẻ VETC; đưa lên đầu tóm tắt công nợ mặt bằng, hóa đơn VAT và nút truy cập nhanh Kiosk.
  - [x] **Task 3.1.2**: Với Nhà xe: Đưa lên đầu Thẻ VETC 3D, số dư khả dụng, hạn mức trả sau và trạng thái xe đang đỗ trong bến.
  - [x] **Task 3.1.3**: Với Cán bộ bến xe: Đưa lên đầu Bảng tác nghiệp hiện trường, phím tắt ghi điện nước OCR và quản lý Barie khẩn cấp.
- [x] **Task 3.2**: Tối ưu khâu "Đóng vòng lặp" thanh toán VietQR:
  - [x] **Task 3.2.1**: Tăng tốc độ auto-poll trạng thái giao dịch ngân hàng (mỗi 2.5s) khi người dùng đang mở sheet VietQR (`vietqr_topup_sheet.dart`).
  - [x] **Task 3.2.2**: Khi phát hiện tiền đã vào tài khoản: Tự động chuyển giao diện sang trạng thái **"Thanh toán thành công"** kèm tích xanh, rung phản hồi xúc giác (Haptic Feedback) và tự động đóng sheet sau 1.8s.
- [x] **Task 3.3**: Bổ sung kiểm soát sai số tại hiện trường khi ghi điện nước (`utility_recording_screen.dart`):
  - [x] **Task 3.3.1**: Tự động phát hiện và hiển thị hộp thoại cảnh báo khi số mới nhỏ hơn số cũ (nghi ngờ đồng hồ quay vòng hoặc ghi nhầm số, hỗ trợ bật cờ quay vòng trực tiếp).
  - [x] **Task 3.3.2**: Cảnh báo khi mức tiêu thụ tăng vọt bất thường ($> 500\text{ kWh}$ điện hoặc $> 50\text{ m}^3$ nước).
- [x] **Task 3.4**: Tinh chỉnh Ergonomics: Tăng kích thước vùng chạm (Touch Target) của các nút chức năng trên AppBar và Action Cards đạt chuẩn $\ge 48\times 48\text{ dp}$ phục vụ thao tác ngoài trời.
- [x] **Task 3.5**: Viết bài kiểm thử tự động hóa xác thực giao diện và kiểm soát sai số (`test/phase3_role_dashboard_and_utility_test.dart` và toàn bộ suite 53/53 tests PASS 100%).

---

### GIAI ĐOẠN 4: TEST-DRIVE TOÀN DIỆN, BUILD LẠI APK & BÀN GIAO THIẾT BỊ

- [x] **Task 4.1**: Chạy kiểm thử hồi quy Backend (`php artisan test`) 5/5 tests PASS và Mobile (`flutter test`) 53/53 tests PASS 100%.
- [x] **Task 4.2**: Kiểm tra toàn diện chất lượng mã nguồn: `dart analyze` đạt 0 issues, 0 warnings.
- [x] **Task 4.3**: Đóng gói bản Release APK mới nhất (`flutter build apk --release` - 69.7MB) và cài đặt trực tiếp lên điện thoại Xiaomi POCO `j77plrkrknnfw4u8` (`adb install -r`).
- [x] **Task 4.4**: Khởi chạy ứng dụng thành công trên foreground (`vn.benxehue.benxehue_mobile/.MainActivity`), trích xuất ảnh chụp thực tế tại `docs/screen_pocophone.png` và lập Báo cáo Nghiệm thu chi tiết.

---

### GIAI ĐOẠN 5: PHÁT TRIỂN PHÂN HỆ GIÁM SÁT MẶT BẰNG KIOSK CHO CÁN BỘ VẬN HÀNH (STAFF KIOSK DIRECTORY)

- [x] **Task 5.1**: Xây dựng Backend API `GET /api/v1/staff/kiosks` tại `kiosk_rental/app/Http/Controllers/Api/StaffMobileController.php`:
  - [x] **Task 5.1.1**: Tích hợp thống kê summary: `total_kiosks`, `occupied_kiosks`, `available_kiosks`, `maintenance_kiosks`, `available_floors`.
  - [x] **Task 5.1.2**: Hỗ trợ bộ lọc đa chiều theo Tầng (`floor`), Trạng thái (`status`: `occupied`, `available`, `maintenance`), tìm kiếm (`search` theo mã kiosk, tên quầy, tên chủ hộ, SĐT).
  - [x] **Task 5.1.3**: Bổ sung cờ trạng thái điện nước tháng này `is_billed_this_month`, số tiền hóa đơn và số biên bản vi phạm tồn đọng `pending_violations_count`.
- [x] **Task 5.2**: Viết bộ kiểm thử Backend Feature Test `tests/Feature/StaffKioskDirectoryTest.php` (**4/4 tests PASS 100%**).
- [x] **Task 5.3**: Xây dựng tầng Data & Domain Models phía Mobile (`mobile_app/lib/features/staff_ops/`):
  - [x] **Task 5.3.1**: Định nghĩa các models `StaffKioskItem`, `StaffKioskDirectorySummary`, `StaffKioskDirectoryBundle` trong `domain/staff_models.dart`.
  - [x] **Task 5.3.2**: Thêm phương thức `fetchKiosksDirectory({String? floor, String? status, String? search})` trong `data/staff_repository.dart`.
- [x] **Task 5.4**: Phát triển Màn hình Giám sát Mặt bằng Kiosk (`StaffKioskDirectoryScreen`):
  - [x] **Task 5.4.1**: Card Thống kê Hiện trạng Mặt bằng (Đang thuê, Còn trống, Bảo trì / Sửa).
  - [x] **Task 5.4.2**: Thanh tìm kiếm tức thời + Bộ lọc Filter Chips 2 tầng (Tầng & Trạng thái).
  - [x] **Task 5.4.3**: Thẻ Kiosk chi tiết: Mã quầy, diện tích, tầng, tên quầy, tên chủ hộ, nút sao chép SĐT kèm rung Haptic & Toast, cảnh báo "Chưa chốt số T11".
  - [x] **Task 5.4.4**: Phím tắt tác nghiệp 1-click: `Ghi Điện Nước` (tự fill `initialKioskCode`), `Lập Biên Bản` (tự chọn Kiosk trong `ViolationReportScreen`).
- [x] **Task 5.5**: Tích hợp lối tắt vào Entrypoints:
  - [x] **Task 5.5.1**: Tích hợp Action Card hàng đầu tại Hub Vận hành (`StaffOpsHubScreen`).
  - [x] **Task 5.5.2**: Tích hợp phím tắt nhanh `[Mặt Bằng]` tại Home Dashboard của Cán bộ (`AuthenticatedHomeScreen`).
- [x] **Task 5.6**: Viết bài kiểm thử Widget Test `test/staff_kiosk_directory_screen_test.dart` và xác nhận toàn bộ Mobile Suite (**54/54 tests PASS 100%**).
- [x] **Task 5.7**: Khắc phục lỗi tận gốc (Root-cause fix) logic lọc trạng thái Kiosk trên Backend để đồng bộ chính xác giữa trạng thái CSDL (`rented`/`available`) và hợp đồng hiệu lực (`activeContract`).
- [x] **Task 5.8**: Đóng gói Release APK mới (69.8MB), nạp lên thiết bị Xiaomi POCO `j77plrkrknnfw4u8`, test-drive thực tế từ xa:
  - [x] Đăng nhập Sanctum vai trò Cán bộ vận hành (`staff01@local.com`).
  - [x] Truy cập Màn hình Giám sát Mặt bằng Kiosk qua nút `[Mặt Bằng]`.
  - [x] Lọc Kiosk "Đang thuê" hiển thị chính xác 4 Kiosk kèm chủ hộ, SĐT và cảnh báo chưa chốt số.
  - [x] Bấm 1-click `Ghi Điện Nước` chuyển tiếp trơn tru sang form chốt chỉ số với mã `FNB-0019`.
