# HƯỚNG DẪN TRIỂN KHAI & BÀN GIAO HỆ THỐNG MOBILE APP BẾN XE HUẾ

> **Dự án**: Hệ thống Bến xe Thông minh kết hợp RFID, AI Vision & Quản trị Kiosk Thương mại (`Kiosk_Rental_System`)  
> **Phiên bản phát hành chính thức**: `v1.1.0 (Build 2)`  
> **Ngày ban hành**: 28/11/2026  
> **Môi trường mục tiêu**: Android 8.0+ (Tối ưu hóa phần cứng trên Xiaomi, Samsung, Oppo, Realme, Google Pixel...)

---

## 1. THÔNG TIN GÓI PHÁT HÀNH CHÍNH THỨC (RELEASE PACKAGE)

| Thuộc tính | Chi tiết kỹ thuật |
| :--- | :--- |
| **Tên ứng dụng** | **Bến xe Huế** (`benxehue_mobile`) |
| **Package ID** | `vn.benxehue.benxehue_mobile` |
| **Tệp cài đặt APK** | [`docs/releases/benxehue_mobile_v1.1.0_release.apk`](file:///c:/Users/vohun/OneDrive/Máy tính/BenxeHue/Kiosk_Rental_System/docs/releases/benxehue_mobile_v1.1.0_release.apk) |
| **Dung lượng tệp** | **73,144,679 bytes (~69.75 MB)** |
| **Mã kiểm tra toàn vẹn (SHA-256)** | `046D23165CE5ACE6F4AEFAEEA32039CAEBA031943ED2B68B60D97BF5ED6DA1C7` |
| **Máy chủ Cloud mặc định** | `https://benxehue.cloud/api` (Đám mây 24/7 - Hoạt động độc lập qua 4G/5G/Wi-Fi) |
| **Kiến trúc Flutter** | Flutter 3.44+, Dart 3.12, Riverpod 3.5, Dio Network Client, Vulkan Impeller Rendering |

---

## 2. HƯỚNG DẪN CÀI ĐẶT TRÊN THIẾT BỊ DI ĐỘNG

### Cách 1: Nạp trực tiếp qua cổng USB / ADB (Dành cho Cán bộ Kỹ thuật)
Kết nối điện thoại với máy tính qua cáp USB, bật chế độ **Gỡ lỗi USB (USB Debugging)** và chạy lệnh:
```powershell
adb install -r docs/releases/benxehue_mobile_v1.1.0_release.apk
```
Khởi chạy ứng dụng:
```powershell
adb shell monkey -p vn.benxehue.benxehue_mobile -c android.intent.category.LAUNCHER 1
```

### Cách 2: Cài đặt trực tiếp trên điện thoại (Sideloading - Dành cho Người dùng cuối)
1. Sao chép tệp `benxehue_mobile_v1.1.0_release.apk` vào bộ nhớ máy (qua thẻ nhớ, Zalo, Telegram hoặc tải từ máy chủ nội bộ).
2. Mở ứng dụng **Quản lý Tệp (File Manager)** trên điện thoại, tìm và nhấn vào tệp APK.
3. Nếu hệ điều hành Android đưa ra cảnh báo bảo mật:
   - Chọn **Cài đặt (Settings)** -> Bật tùy chọn **Cho phép từ nguồn này (Allow from this source)**.
   - Nhấn **Cài đặt (Install)** và chờ 5-10 giây để hoàn tất.
4. Mở ứng dụng **Bến xe Huế** từ màn hình chính. Khi ứng dụng yêu cầu quyền:
   - **Quyền Máy ảnh (Camera)**: Chọn *"Trong khi dùng ứng dụng"* (phục vụ quét mã QR thẻ xe, QR thanh toán và chụp ảnh công tơ điện nước).
   - **Quyền Thông báo (Notifications)**: Chọn *"Cho phép"* (để nhận thông báo đẩy khi có xe vào/ra bến hoặc hóa đơn mặt bằng mới phát hành).

---

## 3. CẤU HÌNH KẾT NỐI MÁY CHỦ (BUILD-TIME / HTTPS)

Từ bản hardening 17/12, allowlist host và preset của màn hình cấu hình máy chủ được sinh từ cấu hình build; không còn IP LAN hard-code hay phụ thuộc `ENABLE_DEV_TOOLS` để kết nối:

- `API_BASE_URL` — endpoint API; mặc định `https://benxehue.cloud/api`.
- `API_ALLOWED_HOSTS` — host bổ sung (phân tách dấu phẩy) cho phép đổi máy chủ; host của `API_BASE_URL` luôn được thêm.
- `TLS_CERT_PIN_SHA256` — (tùy chọn) SHA-256 DER của leaf certificate, nhập hex/base64, nhiều pin cách nhau dấu phẩy.

```powershell
# Debug/LAN: cần build với endpoint tương ứng; HTTP chỉ được phép ở bản debug
flutter run --dart-define=API_BASE_URL=http://<IP-LAN>:8000/api

# Release/Staging: bắt buộc HTTPS
flutter build apk --release --dart-define=API_BASE_URL=https://api.<domain>/api --dart-define=API_ALLOWED_HOSTS=api.<domain>
```

- Bản release: `network_security_config` chặn cleartext, chỉ tin system CA; bản debug có overlay riêng cho HTTP LAN.
- Đổi máy chủ thành công sẽ xoá token cũ và buộc đăng nhập lại; nút **Kiểm tra** chỉ ping thử và không tự lưu URL hay gửi token.
- Màn hình cấu hình chỉ hiển thị các preset được cấu hình theo build (không còn các địa chỉ IP LAN cố định).

---

## 4. MA TRẬN TÀI KHOẢN & PHÂN QUYỀN 3 VAI TRÒ THỰC ĐỊA

Ứng dụng áp dụng cơ chế **Dynamic RBAC** - tự động ẩn/hiện các tab chức năng theo vai trò sau khi đăng nhập thành công qua Sanctum Token:

| Vai trò người dùng | Tài khoản Demo | Mật khẩu | Các phân hệ được cấp quyền trên Mobile |
| :--- | :--- | :--- | :--- |
| **Cán bộ Vận hành**<br>*(Staff Operations)* | `staff01@local.com`<br>*(hoặc staff@huebus.com)* | `password123`<br>*(hoặc password)* | • **Trang chủ Cán bộ**: Thống kê ca trực, xe trong bến thời gian thực.<br>• **Giám sát Mặt bằng Kiosk**: Danh bạ 124 quầy, cảnh báo chưa chốt số T11.<br>• **Chốt điện nước OCR**: Nhập chỉ số, chụp ảnh công tơ, kiểm soát sai số.<br>• **Điều khiển Barie Khẩn cấp**: Mở/Đóng cưỡng bức cổng Vào/Ra.<br>• **Lập biên bản vi phạm**: Đính kèm ảnh hiện trường, chọn mức phạt. |
| **Đại diện Nhà xe**<br>*(Fleet Management)* | `futa@local.com` | `password123` | • **Ví VETC 3D**: Xem số dư khả dụng, hạn mức công nợ B2B trả sau.<br>• **Nạp tiền VietQR động**: Tạo đơn nạp riêng cho từng QR, theo dõi trạng thái đơn do server quyết định.<br>• **Quản lý Đội xe**: Danh sách phương tiện đăng ký, trạng thái thẻ RFID UHF.<br>• **Lịch sử xe Vào/Ra**: Giờ vào, giờ ra, phí lưu bến, hình ảnh đối chiếu AI. |
| **Tiểu thương Kiosk**<br>*(Merchant Hub)* | `merchant01@local.com`<br>*(hoặc merchant@huebus.com)* | `password123`<br>*(hoặc password)* | • **Trang chủ Tiểu thương**: Tóm tắt công nợ mặt bằng, thông báo nhắc hạn.<br>• **Hợp đồng Thuê**: Chi tiết mặt bằng, diện tích, giá thuê, thời hạn hợp đồng.<br>• **Hóa đơn & Tiền điện nước**: Tra cứu chỉ số tiêu thụ, hình ảnh công tơ.<br>• **Thanh toán VietQR**: Quét mã thanh toán tiền thuê và điện nước 1 chạm. |
| **Tra cứu VETC (đã đăng nhập)** | `admin` / `staff` / `fleet` | Theo tài khoản | • Nhóm `/public/vetc/*` chỉ còn là tên legacy: **bắt buộc Sanctum**.<br>• `fleet` chỉ thấy ví của mình; `staff`/`admin` tra cứu chỉ đọc, **không** được tạo QR nạp thay nhà xe. Không còn chế độ tra cứu VETC công khai khi chưa đăng nhập. |

---

## 5. SỔ TAY QUY TRÌNH TÁC NGHIỆP HIỆN TRƯỜNG CHUẨN

### ① Quy trình Giám sát Mặt bằng & Ghi Chỉ số Điện nước (Cán bộ Bến)
```
[Home Dashboard] ──> Bấm phím tắt [Mặt Bằng] 
  ──> Xem thống kê: 124 Kiosk (4 Đang thuê, 59 Còn trống, 0 Bảo trì)
  ──> Lọc chip [Đang thuê] ──> Hiển thị danh sách các quầy có hợp đồng:
      • Quầy FNB-0019 (Lê Hoàng Cường - 0979112233) ⚠️ Chưa chốt số T11
      • Quầy MB-0016 (Nguyễn Văn An - 0935123456) ⚠️ Chưa chốt số T11
  ──> Bấm 1-click [⚡ Ghi Điện Nước] tại quầy tương ứng
  ──> Hệ thống tự động mở form, điền mã Kiosk, tải chỉ số cũ và biểu giá
  ──> Nhập chỉ số mới (hoặc bấm AI OCR Camera chụp đồng hồ)
  ──> Nếu số mới < số cũ: Hệ thống hiển thị hộp thoại cảnh báo quay vòng
  ──> Bấm [LƯU VÀ PHÁT HÀNH HÓA ĐƠN] ──> Tự động bắn Push Notification tới Tiểu thương
```

### ② Quy trình Tra cứu & Nạp tiền Thẻ VETC Xe khách (tài khoản Nhà xe đã đăng nhập)
```
[Trang chủ sau đăng nhập] ──> Nhập biển số (VD: 75B-018.52 của HTX Ô tô Huế)
  ──> Hệ thống mở Thẻ VETC 3D (Mã ví: VETC_OTOHUE7N_21)
  ──> Hiển thị Số dư: 2.500.000 VNĐ | Hạn mức công nợ: 20.000.000 VNĐ
  ──> Xem tab [Đội xe (20)]: Danh sách 20 xe thực tế kèm mã thẻ RFID Active
  ──> Bấm [Nạp VietQR] ──> Chọn số tiền (100k, 200k, 500k, 1Tr...)
  ──> Server tạo top-up order riêng; QR chuẩn Napas 247 có cú pháp "NAP TOPUP_<ULID>"
  ──> Tài xế mở app Ngân hàng quét mã chuyển khoản
  ──> Webhook ghi IPN vào inbox, khóa đơn và cộng ví đúng một lần
  ──> Mobile poll trạng thái đơn ──> Chỉ khi đơn "paid" mới báo thành công
  ──> "expired" ẩn QR cũ; "review" hiện yêu cầu liên hệ trực ban, không báo thành công giả
```

### ③ Quy trình Can thiệp Cổng Barie Khẩn cấp (Cán bộ Trực cổng)
```
[Staff Ops Hub] ──> Chọn [Quản lý Cổng Barie]
  ──> Xem trạng thái 4 cổng: Cổng Vào 1, Cổng Vào 2, Cổng Ra A, Cổng Ra B
  ──> Khi phát sinh ùn tắc hoặc sự cố mất điện:
      • Bấm [MỞ BARIE KHẨN CẤP] ──> Chọn Cổng cần mở ──> Nhập lý do can thiệp
      • Hệ thống ghi nhận lệnh cưỡng bức mở trong 30 giây, barie tự động nâng lên
      • Toàn bộ nhật ký can thiệp được ghi log kiểm toán bảo mật trên máy chủ
```

---

## 6. HỖ TRỢ KỸ THUẬT & ĐỐI SOÁT DỮ LIỆU

- **Đơn vị phát triển**: Ban Đề tài Hệ sinh thái Bến xe Thông minh VKU & Bến xe Huế.
- **Tài liệu Kế hoạch & Ma trận Tiến độ**: [`docs/PLAN_TOI_UU_MOBILE_APP_VA_PHAN_QUYEN.md`](file:///c:/Users/vohun/OneDrive/Máy tính/BenxeHue/Kiosk_Rental_System/docs/PLAN_TOI_UU_MOBILE_APP_VA_PHAN_QUYEN.md).
- **Cơ sở dữ liệu xe thực tế**: 340 phương tiện, 80 tuyến xe, 113 nhà xe tại [`kiosk_rental/database/data/benxehue_real_vehicles.json`](file:///c:/Users/vohun/OneDrive/Máy tính/BenxeHue/Kiosk_Rental_System/kiosk_rental/database/data/benxehue_real_vehicles.json).
- **Hỗ trợ kỹ thuật 24/7**: Tổng đài Bến xe Huế 1900 8686 hoặc liên hệ Cán bộ Kỹ thuật hệ thống.
