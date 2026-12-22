# Bến xe Huế — Mobile App (Flutter)

Ứng dụng di động đa vai trò cho Bến xe Huế: Cán bộ vận hành, Nhà xe, Tiểu thương và Tra cứu công khai.

## Yêu cầu

- Flutter 3.44+/Dart 3.12+ (theo `pubspec.yaml`).
- Android 8.0+; cấu hình FCM cần `android/app/google-services.json` khi build.
- Build release cần cấu hình ký APK (`android/key.properties`, không commit).

## Cấu hình API (build-time, không hard-code IP)

Các define của `EnvConfig`:

| Define | Ý nghĩa |
| :--- | :--- |
| `API_BASE_URL` | Endpoint API; mặc định `https://benxehue.cloud/api`. Có thể override khi build. |
| `API_ALLOWED_HOSTS` | Host bổ sung được phép đổi máy chủ, phân tách bằng dấu phẩy. Host của `API_BASE_URL` luôn được thêm. |
| `TLS_CERT_PIN_SHA256` | (Tùy chọn) SHA-256 DER của leaf certificate, hex hoặc base64; có thể truyền nhiều pin cách nhau dấu phẩy. |
| `ENABLE_DEV_TOOLS` | Chỉ bật công cụ giả lập dev ở debug/profile. `EnvConfig.showDevTools` luôn false ở release (kể cả khi define=true) nên nhánh demo/simulate bị loại khỏi bản phát hành. Không mở allowlist/không hạ HTTPS. |

### Developer (HTTP LAN được phép)

```powershell
flutter run --dart-define=API_BASE_URL=http://<IP-LAN>:8000/api
```

- Bản debug dùng network security config riêng (`android/app/src/debug/res/xml/network_security_config.xml`) cho phép cleartext để phát triển LAN/ADB/emulator.
- Bản release **chỉ HTTPS**. Không dùng IP hard-code trong allowlist hay preset; danh sách preset sinh từ `API_BASE_URL` + `API_ALLOWED_HOSTS`.

### Release / staging (HTTPS)

```powershell
flutter build apk --release ^
  --dart-define=API_BASE_URL=https://api.<domain>/api ^
  --dart-define=API_ALLOWED_HOSTS=api.<domain> ^
  --dart-define=TLS_CERT_PIN_SHA256=<optional-sha256-pin>
```

- `ServerSettingsSheet.requiresHttps` bật theo chế độ build (`!kDebugMode`), không phụ thuộc `ENABLE_DEV_TOOLS`.
- Cấu hình chính `android/app/src/main/res/xml/network_security_config.xml` cấm cleartext và chỉ tin system CA. Nếu dùng HTTPS nội bộ có chứng chỉ riêng, hãy dùng pin hoặc cấu hình CA cho bản nội bộ.
- Đổi server sẽ xoá token, đăng nhập lại và chỉ nhận host trong allowlist.

## Phân quyền ví VETC

- `can_manage_fleet_wallets`: admin/fleet được xem danh sách ví; admin không tự lấy ví đầu tiên làm ví cá nhân.
- `can_topup_fleet_wallets`: chỉ tài khoản fleet sở hữu ví được tạo QR nạp tiền; admin/staff là chế độ chỉ xem.
- API ví trả `owner_name`, `access_scope` (`own`/`managed`), `is_owned_by_current_user`, `can_topup`.
- Admin vào Home → **Quản trị Ví VETC theo nhà xe** → chọn nhà xe/ví; màn chi tiết hiện banner “Đang quản trị ví của … • Chỉ xem” và ẩn nút Nạp VietQR. Backend trả 403 nếu admin/staff gọi endpoint tạo QR nạp tiền.
- Luồng nạp VietQR (18/12): mở sheet mới gọi `POST /v1/fleet/wallets/{id}/topup-qr` để tạo **top-up order** riêng; QR dùng nội dung `NAP TOPUP_<ULID>`. Mobile poll `GET /v1/fleet/topup-orders/{topupCode}`; chỉ `status=paid` mới báo thành công, `expired|cancelled` ẩn QR, `review` yêu cầu đối soát. Không còn suy đoán từ chênh lệch số dư hay giao dịch mới nhất.
- Tra cứu VETC chỉ khả dụng sau đăng nhập (`admin/staff/fleet`); nhóm URL `/public/vetc/*` là tên legacy, không phải truy cập ẩn danh. Ứng dụng không gửi `plate_number` khi tạo QR nạp.

## Ngoại tuyến & dữ liệu nháp

- Nháp điện nước/vi phạm được scope theo user: key `benxehue_offline_*_drafts_u<user_id>`.
- JSON mã hoá AES-GCM (`encrypt`), khoá 256-bit trong `flutter_secure_storage`; ảnh/chữ ký lưu file mã hoá và chỉ giải mã trong RAM khi xem/gửi.
- Auto-sync có idempotency key + single-flight; chỉ lưu offline với lỗi mạng/5xx. Sau logout, notifier đổi theo session và không hiển thị nháp của user cũ.
- Android: `allowBackup=false`, `fullBackupContent` + `dataExtractionRules` loại toàn bộ app data khỏi cloud/D2D backup.

## Kiểm thử

```powershell
dart analyze
flutter test
```

Kiến trúc chi tiết: [`../ARCHITECTURE.md`](../ARCHITECTURE.md).
