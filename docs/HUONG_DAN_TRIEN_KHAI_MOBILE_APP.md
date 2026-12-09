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

## 3. CẤU HÌNH KẾT NỐI MÁY CHỦ (MULTI-ENVIRONMENT NETWORK)

Ứng dụng được tích hợp sẵn bộ chuyển đổi môi trường kết nối linh hoạt ngay tại màn hình đăng nhập (biểu tượng bánh răng ⚙️ ở góc trên bên phải):

```
┌────────────────────────────────────────────────────────────────────────┐
│ 1. Cloud Server Bến xe Huế (Mặc định)                                  │
│    URL: https://benxehue.cloud/api                                     │
│    Phạm vi: Cán bộ ra ngoài hiện trường, tài xế lái xe đường dài 4G/5G │
├────────────────────────────────────────────────────────────────────────┤
│ 2. Wi-Fi LAN (Phòng Điều hành / Lab Bến xe)                            │
│    URL: http://192.168.1.62:8000/api                                   │
│    Phạm vi: Trạm giám sát nội bộ bến xe khi cúp mạng Internet ngoài    │
├────────────────────────────────────────────────────────────────────────┤
│ 3. USB Cáp ADB Reverse (Trạm gác cổng Cố định)                         │
│    URL: http://127.0.0.1:8000/api                                      │
│    Phạm vi: Tablet / Máy POS cố định tại quầy barie cắm cáp USB vào PC │
└────────────────────────────────────────────────────────────────────────┘
```

> **Thao tác nhanh**: Nhấn biểu tượng ⚙️ trên thanh tiêu đề -> Nhấn vào chip mẫu địa chỉ mong muốn -> Nhấn **LƯU VÀ ÁP DỤNG**. Ứng dụng sẽ tự động kiểm tra ping sitemap và cập nhật ngay lập tức mà không cần khởi động lại.

---

## 4. MA TRẬN TÀI KHOẢN & PHÂN QUYỀN 3 VAI TRÒ THỰC ĐỊA

Ứng dụng áp dụng cơ chế **Dynamic RBAC** - tự động ẩn/hiện các tab chức năng theo vai trò sau khi đăng nhập thành công qua Sanctum Token:

| Vai trò người dùng | Tài khoản Demo | Mật khẩu | Các phân hệ được cấp quyền trên Mobile |
| :--- | :--- | :--- | :--- |
| **Cán bộ Vận hành**<br>*(Staff Operations)* | `staff01@local.com`<br>*(hoặc staff@huebus.com)* | `password123`<br>*(hoặc password)* | • **Trang chủ Cán bộ**: Thống kê ca trực, xe trong bến thời gian thực.<br>• **Giám sát Mặt bằng Kiosk**: Danh bạ 124 quầy, cảnh báo chưa chốt số T11.<br>• **Chốt điện nước OCR**: Nhập chỉ số, chụp ảnh công tơ, kiểm soát sai số.<br>• **Điều khiển Barie Khẩn cấp**: Mở/Đóng cưỡng bức cổng Vào/Ra.<br>• **Lập biên bản vi phạm**: Đính kèm ảnh hiện trường, chọn mức phạt. |
| **Đại diện Nhà xe**<br>*(Fleet Management)* | `futa@local.com` | `password123` | • **Ví VETC 3D**: Xem số dư khả dụng, hạn mức công nợ B2B trả sau.<br>• **Nạp tiền VietQR động**: Tự động sinh mã VietQR theo cú pháp VETC.<br>• **Quản lý Đội xe**: Danh sách phương tiện đăng ký, trạng thái thẻ RFID UHF.<br>• **Lịch sử xe Vào/Ra**: Giờ vào, giờ ra, phí lưu bến, hình ảnh đối chiếu AI. |
| **Tiểu thương Kiosk**<br>*(Merchant Hub)* | `merchant01@local.com`<br>*(hoặc merchant@huebus.com)* | `password123`<br>*(hoặc password)* | • **Trang chủ Tiểu thương**: Tóm tắt công nợ mặt bằng, thông báo nhắc hạn.<br>• **Hợp đồng Thuê**: Chi tiết mặt bằng, diện tích, giá thuê, thời hạn hợp đồng.<br>• **Hóa đơn & Tiền điện nước**: Tra cứu chỉ số tiêu thụ, hình ảnh công tơ.<br>• **Thanh toán VietQR**: Quét mã thanh toán tiền thuê và điện nước 1 chạm. |
| **Tài xế / Khách vãng lai**<br>*(Public Mode)* | *Không cần đăng nhập* | *Không cần* | • **Tra cứu nhanh Biển số**: Nhập biển số bất kỳ trong 340 xe thực tế của bến xe để xem trạng thái thẻ VETC, phí gửi xe và nạp tiền nhanh. |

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

### ② Quy trình Tra cứu & Nạp tiền Thẻ VETC Xe khách (Nhà xe / Tài xế)
```
[Màn hình Tra cứu] ──> Nhập biển số (VD: 75B-018.52 của HTX Ô tô Huế)
  ──> Hệ thống mở Thẻ VETC 3D (Mã ví: VETC_OTOHUE7N_21)
  ──> Hiển thị Số dư: 2.500.000 VNĐ | Hạn mức công nợ: 20.000.000 VNĐ
  ──> Xem tab [Đội xe (20)]: Danh sách 20 xe thực tế kèm mã thẻ RFID Active
  ──> Bấm [Nạp VietQR] ──> Chọn số tiền (100k, 200k, 500k, 1Tr...)
  ──> Xuất hiện mã VietQR chuẩn Napas 247 kèm cú pháp "NAP 75B01852"
  ──> Tài xế mở app Ngân hàng quét mã chuyển khoản
  ──> Vòng lặp Webhook nhận tiền thành công ──> Rung Haptic & Auto-close sheet sau 1.8s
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
