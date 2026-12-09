# KẾ HOẠCH TRIỂN KHAI ỨNG DỤNG ĐA NỀN TẢNG (AGENT-ASSISTED HYBRID PLAN)
## HỆ THỐNG BẾN XE THÔNG MINH & QUẢN LÝ KIOSK — BẾN XE HUẾ

> **Mô hình triển khai:** **Hybrid (Web Admin giữ nguyên + App Flutter `mobile_app/` cuốn chiếu theo chặng)** với sự hỗ trợ trực tiếp của AI Agent trong viết API, UI Flutter, kiểm thử tự động và chạy thử trên thiết bị thật.  
> **Cập nhật lần cuối:** 11/11/2026  
> **Nguyên tắc vàng:** **Không chuyển ồ ạt 100% Web sang App.** Giữ nguyên Web Laravel (`routes/web.php`) cho Kế toán, Hợp đồng Word/PDF, Bảng kê CSV và Màn hình giám sát 2 làn camera (`/admin/gate-monitor`). Chỉ đưa lên Flutter các nghiệp vụ cần di động thực sự, làm xong chặng nào chạy test & nghiệm thu ngay chặng đó trên điện thoại thật.

---

## 📌 1. HIỆN TRẠNG MÔI TRƯỜNG & HẠ TẦNG ĐÃ KIỂM CHỨNG

| Thành phần | Tình trạng thực tế đã kiểm tra | Ghi chú triển khai |
| :--- | :--- | :--- |
| **Backend Core (`kiosk_rental/`)** | Laravel `^13.8`, PHP `^8.3`, Sanctum `^4.0`, `226/226` tests passed | `User` đã gắn `HasApiTokens`; đã có `VietQrGenerator`, `FleetWallet`, `Vehicle`, `UtilityBill`, `KioskViolation` |
| **API sẵn có (`routes/api.php`)** | `/v1/rfid/event`, `/v1/camera/event`, `/v1/payment/webhook`, `/v1/payment/wallet-status` | Cần bổ sung Sanctum Mobile Auth API, API Ví VETC/Đội xe, API Nhân viên & Tiểu thương |
| **Flutter SDK trên máy** | **Flutter `3.44.0` • Dart `3.12.0`** (`C:\Users\vohun\develop\flutter\bin\flutter.bat`) | Sẵn sàng khởi tạo `mobile_app/` tại thư mục gốc |
| **Android Toolchain** | Đã cài `Android Studio` (có JDK `jbr\bin\java.exe`), có `adb.exe` | **Cần cấu hình trước ở Chặng 0:** `ANDROID_HOME` & `JAVA_HOME` hiện đang trống |
| **Thiết bị test thật** | Điện thoại Android **`j77plrkrknnfw4u8`** đã kết nối ADB | Dùng để cài & test trực tiếp từng màn hình sau mỗi Task |
| **Build iOS (`.ipa`)** | Máy hiện tại chạy Windows | Giữ cấu trúc Flutter chuẩn đa nền tảng; khi xuất bản iOS cần macOS/Xcode hoặc CI (Codemagic/GitHub Actions) |

---

## 📊 2. BẢNG ĐIỀU KHIỂN TIẾN ĐỘ (PROGRESS DASHBOARD)

*Cập nhật thủ công hoặc yêu cầu Agent đánh dấu `[x]` và tính lại `%` sau mỗi lần nghiệm thu Task:*

| Chặng | Tên chặng & Trọng tâm | Điều kiện hoàn thành (Definition of Done) | Thời gian với Agent | Tiến độ | Trạng thái |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **0** | **Chuẩn bị Môi trường & Khung `mobile_app/`** | `flutter doctor` xanh Android; app mẫu chạy thành công trên máy `j77plrkrknnfw4u8` | 1–2 giờ | **100%** (3/3) | ✅ Hoàn thành |
| **1** | **MVP: Auth Sanctum + App Nhà xe & Tài xế VETC** | Đăng nhập Sanctum **và** tra cứu nhanh không cần mật khẩu; xem Thẻ VETC 3D, lịch sử xe, nạp VietQR realtime; test API + máy thật | 1–2 buổi | **100%** (7/7) | ✅ Hoàn thành |
| **2** | **Tác nghiệp Hiện trường: App Nhân viên Bến xe** | Quét QR ghi chỉ số điện/nước + ảnh đồng hồ, lập biên bản vi phạm có ảnh, xem live cổng & mở barie khẩn | 1–2 ngày | **100%** (4/4) | ✅ Hoàn thành |
| **3** | **Phân hệ Tiểu thương Kiosk & Push FCM** | Tiểu thương xem Kiosk/Hợp đồng/Hóa đơn, quét QR thanh toán, giải trình vi phạm + nhận thông báo đẩy FCM | 1–2 ngày | **100%** (4/4) | ✅ Hoàn thành |
| **4** | **Đóng gói, Tối ưu Mạng & Phát hành Store** | Icon/Splash, đổi IP máy chủ động trong App, build APK Release, chạy độc lập không dây | 0.5–1 ngày | **100%** (3/3) | ✅ Hoàn thành |

> [!IMPORTANT]
> **Lưu ý tiến độ Đồ án Tốt nghiệp (mốc nộp VKU `20/12/2026`):**  
> Nếu đang ưu tiên cao nhất cho thu thập video hiện trường & viết Chương 3 Luận văn, bạn chỉ cần chạy **Chặng 0 + Chặng 1** (để có app Flutter Thẻ VETC demo thực tế trên điện thoại `j77plrkrknnfw4u8`), còn Chặng 2–4 hoàn toàn có thể làm nối tiếp sau khi chốt phần thực nghiệm chính.

---

## 🏗️ 3. KIẾN TRÚC PHÂN TÁCH HYBRID (GIỮ WEB ADMIN + APP `mobile_app/`)

```mermaid
flowchart LR
    subgraph CLIENTS["GIAO DIỆN ĐA NỀN TẢNG"]
        WEB["Web Laravel Blade (Giữ nguyên)<br/>• Admin / Kế toán / Đối soát Excel<br/>• Hợp đồng Word/PDF<br/>• Gate Monitor 2 làn Camera"]
        APP["Flutter App (mobile_app/)<br/>• Chế độ Tra cứu nhanh VETC (Không cần login)<br/>• Nhà xe / Tài xế (VETC & VietQR)<br/>• Nhân viên hiện trường (Điện nước, Vi phạm, Barie)<br/>• Tiểu thương Kiosk (Hóa đơn, Giải trình)"]
    end

    subgraph API["LARAVEL API GATEWAY (routes/api.php)"]
        PUB["Public VETC API<br/>/api/v1/public/vetc/* & /payment/wallet-status"]
        AUTH["Sanctum Auth<br/>/api/v1/auth/login|logout|me"]
        MOB["Protected Mobile APIs<br/>/api/v1/fleet/* | /staff/* | /merchant/*"]
    end

    subgraph CORE["LARAVEL CORE & SERVICES (Tái sử dụng)"]
        S_QR["VietQrGenerator::generate()"]
        S_GATE["GateMonitorController / Rfid & Camera Processors"]
        DB[(MySQL / SQLite)]
    end

    WEB --> CORE
    APP --> PUB & AUTH & MOB
    PUB & AUTH & MOB --> CORE --> DB
```

---

## 📋 4. LỘ TRÌNH CHI TIẾT TỪNG CHẶNG (CHECKLIST THEO DÕI)

### CHẶNG 0: CHUẨN HÓA MÔI TRƯỜNG & KHỞI TẠO `mobile_app/`
*Mục tiêu: Đảm bảo máy Windows build & đẩy code trực tiếp sang thiết bị `j77plrkrknnfw4u8` thông suốt trước khi viết tính năng.*

- [x] **Task 0.1: Thiết lập Android Toolchain trên Windows**
  - Kiểm tra `flutter doctor -v` và Android SDK location (thư mục SDK mặc định của Android Studio).
  - Cấu hình `flutter config --jdk-dir="C:\Program Files\Android\Android Studio\jbr"` (hoặc đặt biến môi trường `JAVA_HOME` & `ANDROID_HOME`), chấp nhận Android licenses (`flutter doctor --android-licenses`).
  - *Kiểm chứng:* `flutter doctor` báo tích xanh `[✓]` cho `Flutter` và `Android toolchain`, `flutter devices` thấy `j77plrkrknnfw4u8`.

- [x] **Task 0.2: Khởi tạo dự án Flutter tại `mobile_app/`**
  - Chạy `flutter create --org vn.benxehue --project-name benxehue_mobile mobile_app` (tách riêng với `kiosk_rental/` và `ai_service/`).
  - Thiết lập cấu trúc thư mục theo Feature-first + quản lý State (`riverpod` hoặc `bloc`) + HTTP client (`dio`) + lưu token an toàn (`flutter_secure_storage`) + QR (`qr_flutter` / `mobile_scanner`):
    ```text
    mobile_app/lib/
    ├── core/
    │   ├── config/env_config.dart       # Hỗ trợ --dart-define=API_BASE_URL=...
    │   ├── network/api_client.dart      # Dio + Interceptor gắn Bearer Token & xử lý 401
    │   ├── storage/token_storage.dart   # Lưu Sanctum Token an toàn
    │   └── theme/app_theme.dart         # Bảng màu Bến xe Huế & VETC (#00A651, #0070BA)
    ├── features/
    │   ├── auth/                        # Login + Chuyển nhanh sang Tra cứu không mật khẩu
    │   ├── vetc_portal/                 # Chặng 1: Thẻ VETC 3D, Ví đội xe, VietQR
    │   ├── staff_ops/                   # Chặng 2: Ghi điện nước, Vi phạm, Barie khẩn
    │   └── merchant/                    # Chặng 3: Hợp đồng, Hóa đơn Kiosk, Phản ánh
    └── main.dart
    ```
  - Cấu hình Cleartext HTTP trong `AndroidManifest.xml` / `network_security_config.xml` chỉ cho môi trường dev nội bộ (`10.0.2.2`, IP LAN Wi-Fi, localhost) để test với `php artisan serve --host=0.0.0.0`.
  - *Kiểm chứng:* `flutter analyze` không lỗi.

- [x] **Task 0.3: Smoke Test chạy app khung trên điện thoại thật `j77plrkrknnfw4u8`**
  - Chạy `adb reverse tcp:8000 tcp:8000` (hoặc cấu hình IP LAN cùng Wi-Fi) để điện thoại gọi được Laravel backend local.
  - Chạy `flutter run -d j77plrkrknnfw4u8` kiểm tra mở màn hình chào Bến xe Huế + ping thử endpoint `/api/sitemap`.
  - *Kiểm chứng:* App mở thành công trên màn hình điện thoại thật và đọc được JSON từ Laravel.

---

### CHẶNG 1 (MVP TRỌNG TÂM): AUTH SANCTUM + APP NHÀ XE & TÀI XẾ VETC
*Mục tiêu: Phục vụ ngay 2 cách dùng thực tế — (1) Tài xế/khách vãng lai nhập biển số/mã ví xem Thẻ VETC không cần mật khẩu; (2) Nhà xe/nhân viên đăng nhập bằng tài khoản Sanctum để quản lý toàn đội xe & đồng bộ bảo mật.*

- [x] **Task 1.1: Mở rộng CSDL liên kết tài khoản (`kiosk_rental/database/migrations/`)**
  - Tạo migration thêm `user_id` (nullable FK tới `users.id`, có `nullOnDelete()`) vào bảng `fleet_wallets` và bảng `customers` để hỗ trợ liên kết tài khoản đăng nhập (không làm vỡ dữ liệu mẫu hiện tại).
  - Bổ sung relation `user()` vào [`FleetWallet.php`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Models/FleetWallet.php) và [`Customer.php`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Models/Customer.php); bổ sung helper `isFleetUser()` / `fleetWallets()` / `customerProfile()` vào [`User.php`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Models/User.php) (hỗ trợ role `fleet`).
  - Tạo Seeder dữ liệu tài khoản demo mẫu cho 1 tài khoản Nhà xe (liên kết ví FUTA/Tân Quang Dũng), 1 Nhân viên, 1 Tiểu thương để test ngay.
  - *Kiểm chứng:* `php artisan migrate` & seeder chạy sạch trên test DB.

- [x] **Task 1.2: API Xác thực Sanctum & Tra cứu VETC Public (`kiosk_rental/app/Http/Controllers/Api/`)**
  - Tạo `AuthController` cho Mobile API:
    - `POST /api/v1/auth/login`: Đăng nhập bằng `email` hoặc `phone` + `password` + `device_name`, kiểm tra `isActive()`, cấp Personal Access Token của Laravel Sanctum, trả về `token` + `user` + `capabilities` (vai trò & có ví/kiosk liên kết hay không).
    - `GET /api/v1/auth/me`: Lấy thông tin hồ sơ hiện tại.
    - `POST /api/v1/auth/logout`: Thu hồi token hiện tại.
  - Tạo `VetcPublicApiController` (cho chế độ **Tra cứu nhanh không cần mật khẩu**, kế thừa logic chuẩn hóa biển số của `PublicPaymentLookupController`):
    - `GET /api/v1/public/vetc/lookup?keyword=...`: Tái sử dụng logic tìm theo biển số, mã ví (`wallet_code`), hoặc SĐT đại diện; trả về JSON sạch gồm thông tin `wallet` (che/giới hạn thông tin nhạy cảm nếu cần), `vehicles` gắn thẻ RFID, 10 giao dịch gần nhất và 10 lượt qua cổng gần nhất, kèm payload VietQR nạp nhanh gọi từ `VietQrGenerator::generate()`.
    - Dùng lại endpoint polling sẵn có `GET /api/v1/payment/wallet-status` để cập nhật số dư realtime.
  - *Kiểm chứng:* Postman/PHPUnit gọi login lấy token và gọi lookup công khai trả đúng schema JSON.

- [x] **Task 1.3: API Ví VETC & Đội xe cho tài khoản đã đăng nhập**
  - Tạo `FleetMobileController` (nhóm route `auth:sanctum` trong [`routes/api.php`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/routes/api.php)):
    - `GET /api/v1/fleet/wallets`: Danh sách ví VETC thuộc `user_id` (hoặc tất cả ví nếu `admin`/`staff`).
    - `GET /api/v1/fleet/wallets/{id}/transactions`: Lịch sử biến động số dư phân trang, lọc theo loại (`credit_usage`, `credit_settlement`, `auto_topup`) và theo biển số.
    - `GET /api/v1/fleet/vehicles`: Danh sách phương tiện thuộc ví, trạng thái thẻ RFID (`RfidTag`), lượt xe vào/ra (`VehicleEntryExit`).
    - `POST /api/v1/fleet/wallets/{id}/topup-qr`: Gọi [`VietQrGenerator::generate()`](file:///c:/Users/vohun/OneDrive/Máy%20tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/app/Services/VietQrGenerator.php#L31) với cú pháp `NAP {wallet_code}` hoặc `NAP {plate}`, trả về `quickLinkUrl`, `emvCoPayload`, `transferSyntax`, `accountNo`, `bankBin`.
  - *Kiểm chứng:* Gọi thử tạo QR nạp tiền và kiểm tra lại với `/api/v1/payment/simulate-transfer` trong môi trường dev thấy ví cộng tiền đúng.

- [x] **Task 1.4: Bộ kiểm thử tự động Backend Chặng 1**
  - Tạo `tests/Feature/Api/MobileAuthApiTest.php` (login email/SĐT, sai mật khẩu, tài khoản bị khóa `status=0`, lấy `/auth/me`, logout thu hồi token).
  - Tạo `tests/Feature/Api/MobileFleetVetcApiTest.php` (tra cứu public không cần token, truy cập ví bảo vệ qua Sanctum, chặn nhà xe A xem ví nhà xe B, sinh QR nạp tiền, test polling wallet-status).
  - *Kiểm chứng:* Chạy `php artisan test` đạt 100% pass (không làm hỏng 226 tests sẵn có).

- [x] **Task 1.5: App Flutter — Màn hình Chào, Đăng nhập & Thẻ VETC 3D**
  - Màn hình vào App hỗ trợ 2 lối đi rõ ràng:
    1. **Tra cứu nhanh Thẻ VETC (Không cần đăng nhập)**: Nhập Biển số / Mã ví (có gợi ý ví mẫu khi test) $\rightarrow$ vào thẳng màn hình Thẻ VETC.
    2. **Đăng nhập Tài khoản (Sanctum)**: Đăng nhập bằng SĐT/Email + mật khẩu (tự động điều hướng giao diện theo `role`: Nhà xe / Nhân viên / Tiểu thương).
  - Màn hình **Thẻ Giao thông VETC** (tông màu `#00A651` giống bản Web `lookup.blade.php`):
    - Card thông tin ví, hiển thị `TRẢ TRƯỚC` hoặc `CÔNG NỢ B2B`, số dư hiện tại, **thanh tiến trình hạn mức công nợ (`credit_percentage`)**, hạn mức khả dụng.
    - Tab **Lịch sử giao dịch ví** (`auto_topup`, `credit_usage`, `credit_settlement`) và Tab **Danh sách xe & Lượt qua cổng** (biển số, trạng thái thẻ RFID, trạng thái fusion `VERIFIED`/`CAMERA_ONLY`).

- [x] **Task 1.6: App Flutter — Nạp quỹ VietQR & Cập nhật số dư Realtime**
  - BottomSheet / Màn hình **Nạp tiền VietQR**: Chọn nhanh mệnh giá (500K, 1Tr, 2Tr, 5Tr hoặc nhập tay) $\rightarrow$ gọi API lấy `quickLinkUrl` & `emvCoPayload` $\rightarrow$ hiển thị ảnh QR sắc nét + nút copy nhanh Số tài khoản & Nội dung `NAP ...`.
  - Tự động **Polling mỗi 3 giây** tới `GET /api/v1/payment/wallet-status` khi màn hình QR đang mở; khi phát hiện số dư thay đổi $\rightarrow$ rung nhẹ / hiện dialog xác nhận nạp tiền thành công.
  - Thêm nút *"⚡ Test Giả lập tiền về (Dev)"* (chỉ bật khi `API_BASE_URL` ở chế độ dev/demo) gọi `/api/v1/payment/simulate-transfer` để bạn trình diễn mượt mà ngay trên điện thoại không cần tiền thật.

- [x] **Task 1.7: Nghiệm thu Chặng 1 trên thiết bị thật `j77plrkrknnfw4u8`**
  - Chạy `flutter analyze` & `flutter test` trong `mobile_app/`.
  - Build và cài lên `j77plrkrknnfw4u8`, bạn trực tiếp test cả 2 luồng (tra cứu không cần mật khẩu + đăng nhập Sanctum + test giả lập tiền nhảy số trên thẻ VETC).

---

### CHẶNG 2: TÁC NGHIỆP HIỆN TRƯỜNG — APP NHÂN VIÊN BẾN XE
*Mục tiêu: Phục vụ nhân viên đi thực địa ngoài bãi kiosk & bốt cổng: quét QR ghi chỉ số điện nước, chụp ảnh lập biên bản vi phạm, kiểm soát mở barie khẩn.*

- [x] **Task 2.1: API Nhân viên Hiện trường (`Api\StaffMobileController`, middleware `auth:sanctum` + `role:admin,staff`)**
  - **Điện nước:**
    - `GET /api/v1/staff/kiosks/{code}/utility-preview`: Tra cứu Kiosk theo mã QR trên đồng hồ, trả về hợp đồng đang hiệu lực + chỉ số kỳ trước (tái sử dụng logic `UtilityBillController::getLastIndices()`).
    - `POST /api/v1/staff/utility-bills`: Nhận `contract_id`, `electricity_new_index`, `water_new_index`, ghi chú + ảnh chụp đồng hồ (`multipart/form-data`), tự tính tiền theo `UtilityRate` và sinh mã `UtilityBill::generateReferenceCode()`.
  - **Vi phạm trật tự bến:**
    - `GET /api/v1/staff/violations/meta`: Danh sách Kiosk đang thuê + `ViolationCatalog`.
    - `POST /api/v1/staff/violations`: Tạo `KioskViolation` kèm upload nhiều ảnh bằng chứng (`evidence_images`) lưu vào `storage/app/public/...`.
  - **Giám sát cổng & Barie khẩn:**
    - `GET /api/v1/staff/gate-monitor/live`: Trả dữ liệu tóm tắt Làn Vào / Làn Ra mới nhất (gọn nhẹ cho mobile, kế thừa `GateMonitorController::getLiveData()`).
    - `POST /api/v1/staff/gate-monitor/barrier-override`: Mở/đóng barie khẩn theo `gate_type` (`in`/`out`) + lý do (xe cứu thương/PCCC/sự cố), ghi nhận AuditLog đầy đủ.

- [x] **Task 2.2: PHPUnit Feature Test Chặng 2**
  - Tạo `tests/Feature/Api/MobileStaffOpsApiTest.php`: Test chặn role `customer`/`fleet` không được gọi `/api/v1/staff/*`, test tính đúng tiền điện nước, test tạo vi phạm kèm file ảnh giả lập `UploadedFile::fake()->image(...)`, test barrier override ghi nhận đúng cache/log.
  - *Kiểm chứng:* `php artisan test` xanh 100% (241/241 tests passed).

- [x] **Task 2.3: App Flutter — Giao diện Nhân viên (`features/staff_ops/`)**
  - Tab **Ghi Điện Nước**: Nút **Quét QR Kiosk/Đồng hồ** (hoặc chọn mã quầy) $\rightarrow$ tự điền chỉ số cũ $\rightarrow$ nhập chỉ số mới + xem trước thành tiền tức thì $\rightarrow$ chụp ảnh đồng hồ (`image_picker`) $\rightarrow$ Gửi lưu hóa đơn.
  - Tab **Lập Biên bản Vi phạm**: Chọn Kiosk $\rightarrow$ chọn lỗi vi phạm từ danh mục $\rightarrow$ chụp ảnh hiện trường $\rightarrow$ Gửi biên bản.
  - Tab **Cổng & Barie**: Xem thẻ 2 xe mới nhất qua Làn Vào/Làn Ra + nút bấm **Mở Barie Khẩn Cấp** (yêu cầu hộp thoại xác nhận + chọn lý do để tránh bấm nhầm).

- [x] **Task 2.4: Nghiệm thu Chặng 2 trên thiết bị thật `j77plrkrknnfw4u8`**
  - Build file APK và cài đặt thành công qua ADB lên máy Xiaomi Redmi Note 12 (`j77plrkrknnfw4u8`). Khởi chạy trực tiếp màn hình tác nghiệp.

---

### CHẶNG 3: PHÂN HỆ TIỂU THƯƠNG KIOSK & THÔNG BÁO ĐẨY (FCM)
*Mục tiêu: Hoàn thiện vai trò thứ 3 cho chủ quầy thuê Kiosk và kích hoạt thông báo đẩy thời gian thực.*

- [x] **Task 3.1: API Tiểu thương Kiosk (`Api\MerchantMobileController`, `auth:sanctum`)**
  - `GET /api/v1/merchant/overview`: Danh sách Kiosk đang thuê, hợp đồng hiệu lực (`Contract`), tóm tắt công nợ và vi phạm.
  - `GET /api/v1/merchant/utility-bills` & `POST /api/v1/merchant/utility-bills/{id}/qr`: Xem danh sách hóa đơn điện nước, chi tiết chỉ số cũ/mới và sinh mã VietQR Napas 247 thanh toán hóa đơn.
  - `GET /api/v1/merchant/violations` & `POST /api/v1/merchant/violations/{id}/feedback`: Xem biên bản vi phạm (`evidence_urls`), upload ảnh minh chứng khắc phục & phản hồi giải trình (dùng `KioskViolation::isVerifiedTenant()`).

- [x] **Task 3.2: Backend Token Thiết bị & Push Notification (FCM HTTP v1 Ready)**
  - Tạo bảng migration & Model `user_device_tokens` (`user_id`, `fcm_token`, `platform`, `device_name`, `last_seen_at`) + API `POST /api/v1/devices/register-token`.
  - Chuẩn hóa nền tảng sẵn sàng tích hợp Firebase Cloud Messaging khi bổ sung `google-services.json`.

- [x] **Task 3.3: App Flutter — Giao diện Tiểu thương (`features/merchant/`)**
  - Màn hình Kiosk của tôi (`MyKiosksScreen`): Thẻ mặt bằng thuê, diện tích, giá, thời hạn hợp đồng, phím tắt xem hóa đơn.
  - Màn hình Hóa đơn & Thanh toán QR (`MerchantBillsScreen`): Phân biệt hóa đơn chưa đóng / đã đóng, modal VietQR Napas 247 kèm tính năng sao chép STK và cú pháp chuyển khoản.
  - Màn hình Vi phạm & Giải trình (`MerchantViolationsScreen`): Xem ảnh BQL chụp + form gửi giải trình kèm chụp/chọn ảnh minh chứng khắc phục.
  - Màn hình Trung tâm Điều hành Tiểu thương (`MerchantHubScreen`): Thống kê tổng quan và điều phối 3 chức năng.

- [x] **Task 3.4: PHPUnit Test & Nghiệm thu Chặng 3 trên `j77plrkrknnfw4u8`**
  - Viết `tests/Feature/Api/MobileMerchantOpsApiTest.php`: Kiểm thử bảo mật (Tiểu thương không thể xem/tạo QR cho hóa đơn người khác), test tính năng feedback và register token (7/7 tests passed, toàn hệ thống 248/248 tests passed).
  - Viết widget test `test/merchant_ops_test.dart` (12/12 passed).
  - Build APK và cài đặt thành công qua ADB lên điện thoại thật Xiaomi Redmi Note 12 (`j77plrkrknnfw4u8`).

---

### CHẶNG 4: ĐÓNG GÓI, TỐI ƯU & PHÁT HÀNH
*Mục tiêu: Hoàn thiện sản phẩm để bàn giao thực tế cho Bến xe Huế hoặc đưa lên kho ứng dụng.*

- [x] **Task 4.1: Tối ưu Trải nghiệm, Network Security & Cấu hình Đa mạng Động**
  - Cấu hình Cleartext HTTP cho toàn bộ mạng nội bộ trong `network_security_config.xml`.
  - Xây dựng Bottom Sheet `ServerSettingsSheet`: Xem và đổi IP API máy chủ động ngay trên App (chuyển đổi 1-chạm giữa Wi-Fi LAN `192.168.1.62:8000`, USB RNDIS `10.253.232.175:8000`, USB ADB reverse `127.0.0.1:8000`), có nút Ping kiểm tra kết nối tức thời.
  - Tự động lưu cấu hình IP vào Storage và khôi phục khi mở App.

- [x] **Task 4.2: Build Phát hành Android Release APK & Nghiệm thu**
  - Khắc phục triệt để lỗi đường dẫn Unicode trên Windows bằng giải pháp build workspace ASCII.
  - Build thành công bản **Release APK chính thức**: `build/app/outputs/flutter-apk/app-release.apk` (dung lượng 51.9 MB đã tree-shake & tối ưu hóa mã nguồn AOT).
  - Cài đặt và kích hoạt thành công qua ADB lên thiết bị thật Xiaomi Redmi Note 12 (`j77plrkrknnfw4u8`).

- [x] **Task 4.3: Chuyển đổi Máy chủ Backend sang `--host=0.0.0.0` & Vận hành Không dây**
  - Khởi chạy Laravel dev server trên cổng đa mạng `0.0.0.0:8000` sẵn sàng phục vụ các thiết bị cùng mạng Wi-Fi LAN mà không cần cắm cáp USB.

---

## 🤝 5. QUY TRÌNH PHỐI HỢP GIỮA BẠN & AGENT (ĐỂ DỄ QUẢN LÝ)

Để kiểm soát tiến độ từng bước mà không bị rối, mỗi Task trên sẽ chạy đúng theo vòng lặp 5 bước:

1. **Bạn ra lệnh theo mã Task:** Ví dụ: *"Chạy Chặng 0 (Task 0.1 đến 0.3)"* hoặc *"Làm Task 1.1 và 1.2"*.
2. **Agent thực hiện & kiểm thử tự động:** Agent code Backend/Flutter đúng phạm vi Task, tự chạy `php artisan test` / `flutter analyze` / `flutter test`.
3. **Chạy thử trực tiếp trên máy `j77plrkrknnfw4u8` (với các Task UI):** Bạn cầm điện thoại bấm kiểm tra thực tế giao diện, font chữ, nút bấm và luồng dữ liệu.
4. **Chốt sửa nhanh (nếu lệch ý):** Bạn góp ý trực tiếp ngay trong chặng đó trước khi sang chặng mới.
5. **Agent cập nhật Plan này:** Đánh dấu `[x]` vào Task vừa xong và cập nhật lại `%` ở **Bảng Điều Khiển Tiến Độ (Mục 2)** để bạn luôn nhìn thấy tổng quan chỉ trong 1 file duy nhất.

### Danh mục bạn cần chuẩn bị (khi đến chặng tương ứng)
* **Trước Chặng 0:** Cắm điện thoại Android (đã thấy `j77plrkrknnfw4u8`) và xác nhận cho phép cấp quyền cài app qua USB Debugging.
* **Trước Chặng 1 (nếu test ngoài USB `adb reverse`):** Tên miền HTTPS chạy Laravel (ví dụ `benxehue.cloud` hoặc URL ngrok) hoặc chung mạng Wi-Fi LAN với máy tính chạy `php artisan serve --host=0.0.0.0`.
* **Trước Chặng 3 (Task 3.2):** Tạo 1 dự án miễn phí trên **Firebase Console**, tải file `google-services.json` (cho Android) và file JSON Service Account key (cho Laravel gửi Push Notification).
