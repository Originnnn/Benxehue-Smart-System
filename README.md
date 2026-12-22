# 🏢 Kiosk Rental System

> 📌 **Tài liệu tổng quan toàn hệ sinh thái (Kiosk + Smart Gate ALPR/RFID + Mobile App), mục tiêu & tiêu chuẩn hoàn thành:** xem [PROJECT_CHARTER.md](./PROJECT_CHARTER.md).  
> ⚙️ **Quy chuẩn làm việc cho AI Agent & kiểm thử:** xem [AGENTS.md](./AGENTS.md).  
> 🔎 **Wiki tra hỏi theo từng thành phần (Backend · ALPR · Edge · luồng xuyên service):** xem [docs/wiki/README.md](./docs/wiki/README.md).
> 📊 **Số đo hiện hành (máy sinh):** [docs/reports/PROJECT_FACTS.md](./docs/reports/PROJECT_FACTS.md) · **Trạng thái & gate:** [PROJECT_STATUS.md](./PROJECT_STATUS.md) · **Kiến trúc:** [ARCHITECTURE.md](./ARCHITECTURE.md).

[![Laravel](https://img.shields.io/badge/Laravel-13.8-FF2D20?style=flat-square&logo=laravel)](https://laravel.com)
[![PHP](https://img.shields.io/badge/PHP-8.3+-777BB4?style=flat-square&logo=php)](https://www.php.net)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4.0-38B2AC?style=flat-square&logo=tailwind-css)](https://tailwindcss.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](https://github.com/Originnnn/Kiosk_Rental_System)

---

## 📖 1. About Section

**Kiosk Rental System** là giải pháp nền tảng web hiện đại và toàn diện phục vụ công tác số hóa, quản trị và cho thuê mặt bằng/kiosk thương mại tại các bến xe, trung tâm thương mại, khu dịch vụ công cộng và chợ đầu mối. Hệ thống kết nối liền mạch giữa khách thuê (Public Portal) và ban quản lý vận hành (Admin Dashboard).

Hệ thống giải quyết triệt để các bài toán thực tế: trực quan hóa vị trí mặt bằng trên bản đồ tương tác, tự động hóa quy trình tiếp nhận yêu cầu thuê, ký hợp đồng điện tử, theo dõi lịch thanh toán - công nợ theo thời gian thực và quản lý xử lý vi phạm quy chế kinh doanh.

Hệ sinh thái hiện tại gồm **4 phân hệ**: Backend & Web Portal (Laravel 13), **Smart Gate AI Vision** (ALPR YOLOv8n + FastPlateOCR), **Edge IoT** (RFID UHF S130L, relay LCUS-2, offline queue) và **Mobile App** (Flutter/Riverpod cho Admin · Staff · Fleet · Merchant).

### Use Cases
* **Trung tâm thương mại & Bến xe:** Quản lý hàng trăm vị trí kiosk phân bổ theo Zone/Tầng, kiểm soát tỷ lệ lấp đầy (Occupancy Rate).
* **Khách thuê / Hộ kinh doanh:** Dễ dàng tìm kiếm mặt bằng phù hợp, xem hình ảnh 360/nhiều góc chụp, tra cứu công nợ qua mã QR và gửi giải trình vi phạm trực tuyến.
* **Đội ngũ Vận hành & Kế toán:** Quản lý hợp đồng, tự động quét nợ quá hạn gửi cảnh báo, theo dõi dòng tiền và xuất báo cáo doanh thu tức thì.

---

## 🌟 2. Features

### 🛍️ Public Portal (Cổng Khách Hàng)
* **Sơ đồ Kiosk tương tác (Interactive Sitemap):** Bản đồ số hóa hỗ trợ cử chỉ Pan/Zoom mượt mà (Panzoom.js + Alpine.js), định vị trực quan kiosk theo từng khu vực (Zone A, Zone B, v.v.).
* **Danh mục & Bộ lọc thông minh:** Tìm kiếm theo từ khóa, lọc theo trạng thái (*Còn trống, Đang thuê, Bảo trì*), diện tích và tầm giá.
* **Chi tiết Kiosk & Thư viện ảnh:** Trải nghiệm xem ảnh đa góc chụp với thanh trượt kéo/vuốt (Drag-to-Scroll Slider), thông số kỹ thuật và tiện ích đi kèm (điện, nước, internet).
* **Đăng ký thuê trực tuyến (Online Booking Request):** Form gửi nhu cầu thuê mặt bằng nhanh chóng, tự động chuyển về hàng đợi xử lý của nhân viên.
* **Tra cứu & Thanh toán Công nợ (VietQR):** Tra cứu lịch thanh toán theo mã hợp đồng/SĐT, hỗ trợ tạo mã VietQR tự động để thanh toán nhanh.
* **Tra cứu Vi phạm & Gửi giải trình:** Xem biên bản vi phạm quy chế kinh doanh và phản hồi/khiếu nại trực tiếp.

### 🛡️ Admin Dashboard (Cổng Quản Trị & Vận Hành)
* **Dashboard Tổng quan:** Trực quan hóa KPI vận hành, doanh thu theo tháng, tỷ lệ lấp đầy mặt bằng và cảnh báo cần xử lý khẩn.
* **Quản lý Kiosk (CRUD & Assets):** Quản lý thông tin kiosk, thư viện ảnh vật lý, thao tác nhanh chuyển trạng thái (*Bảo trì / Mở hoạt động lại*), xuất dữ liệu danh sách kiosk ra PDF (DomPDF).
* **Quản lý Yêu cầu thuê & Hợp đồng (Contracts):** Quy trình khép kín từ tiếp nhận `RentalRequest` ➔ Phê duyệt ➔ Tạo Hợp đồng ➔ Sinh lịch trình thanh toán (`ContractPaymentSchedule`).
* **Quản lý Tài chính & Công nợ:** Kiểm soát các kỳ thu phí, hóa đơn, lịch sử giao dịch và trạng thái quá hạn.
* **Quản lý Vi phạm & Chế tài (Violations):** Lập biên bản vi phạm, tính mức phạt, tiếp nhận phản hồi từ khách thuê và xử lý escalation.
* **Hệ thống Cảnh báo tự động (Automated Alerts & Cron):** Command chạy ngầm tự động quét và gửi thông báo khi có khoản thanh toán đến hạn / quá hạn, hỗ trợ click điều hướng trực tiếp vào hợp đồng.
* **Phân quyền người dùng (RBAC):** Quản lý tài khoản với **4 vai trò** độc lập: `Admin`, `Staff`, `Customer` (tiểu thương kiosk), `Fleet` (nhà xe) — không còn `Manager`/`Lãnh đạo`.

### 🚗 Smart Gate & AI Vision (Cổng thông minh)
* **ALPR không dừng:** YOLOv8n ONNX + FastPlateOCR trên RTSP camera Imou 3K; ROI 2 vùng, tracker, bỏ phiếu đa khung hình, chống bám đuôi/đi lùi.
* **Đối soát RFID–Camera ±5s:** fusion `verified` / `camera_only` / `mismatch`; `mismatch` → HOLD (không cấp lệnh mở), cảnh báo FCM.
* **Barie an toàn:** Relay LCUS-2 CH1 = mở làn RA / CH2 = đóng làn RA (COM13); ON luôn có OFF bảo đảm; mặc định chặn `close`/`lock`; auto-close mặc định TẮT.
* **Offline fail-safe:** hàng đợi SQLite (AI TTL 300s → dead-letter; RFID one-shot + RSSI), whitelist snapshot TTL 24h fail-closed; offline chỉ mở làn VÀO.
* **Đánh giá trung thực:** holdout 47 ảnh/17 xe — mAP@0.5 **93.50%**, recall **93.62%**, precision 100%; 3-seed 87.80% ± 6.65 — xem [AI_SERVICE_EVAL.md](./docs/AI_SERVICE_EVAL.md).

### 📱 Mobile App (Flutter)
* **4 vai trò:** Admin, Staff (hiện trường), Fleet (nhà xe/VETC), Merchant (tiểu thương kiosk).
* **Nghiệp vụ:** ví VETC + nạp QR theo đơn (`topup-orders`), điện nước, vi phạm, giám sát cổng/mở barie khẩn, hóa đơn, phản hồi vi phạm; offline draft mã hoá AES-GCM + tự đồng bộ.

---

## 💻 3. Tech Stack

* **Backend:** [Laravel 13.8](https://laravel.com), [PHP 8.3+](https://www.php.net)
* **Frontend:** [Tailwind CSS 4.0](https://tailwindcss.com), [Blade Templates](https://laravel.com/docs/blade), [Alpine.js](https://alpinejs.dev), [Panzoom.js](https://github.com/timmywil/panzoom)
* **Build Tool:** [Vite 7.x](https://vitejs.dev)
* **Database:** MySQL 8.0+ / SQLite 3 (Development)
* **Authentication:** Laravel Session & Laravel Sanctum
* **Document & PDF Export:** [Barryvdh Laravel-DomPDF](https://github.com/barryvdh/laravel-dompdf)
* **CLI & Dev Tooling:** Laravel Pail, Laravel Pint, Concurrently
* **Testing:** [PHPUnit 12.x](https://phpunit.de), [Mockery](https://github.com/mockery/mockery)
* **AI Vision (`ai_service/`):** Python 3.14, OpenCV, ONNX Runtime (DirectML/CPU), YOLOv8n + FastPlateOCR, `stream_server` :8554
* **Edge IoT (`scripts/`):** Python + pyserial + SQLite; RFID Hopeland S130L TCP/IP :9090; HTTP relay :8787; NSSM services
* **Mobile (`mobile_app/`):** Flutter 3.44 / Dart 3.12, Riverpod, Dio, mobile_scanner, Firebase Messaging

---

## 📋 4. Requirements

### Yêu cầu Hệ thống
* **PHP:** >= 8.3 (yêu cầu extensions: `pdo`, `mbstring`, `openssl`, `tokenizer`, `xml`, `ctype`, `json`, `bcmath`, `fileinfo`)
* **Composer:** 2.x
* **Node.js:** >= 18.x
* **npm:** >= 9.x
* **Database:** MySQL >= 8.0 hoặc SQLite 3

---

## 🚀 5. Installation Guide

### Bước 1: Clone mã nguồn
```bash
git clone https://github.com/Originnnn/Kiosk_Rental_System.git
cd Kiosk_Rental_System/kiosk_rental
```

### Bước 2: Cài đặt và Khởi tạo môi trường tự động
Dự án đã cấu hình sẵn Composer Setup Script tự động thực hiện cài đặt dependencies, copy `.env`, tạo application key, chạy migrations và build assets:

```bash
composer run setup
```

*(Hoặc thực hiện thủ công nếu muốn tùy biến)*:
```bash
composer install
cp .env.example .env
php artisan key:generate
npm install
npm run build
```

### Bước 3: Cấu hình Tên miền Subdomain
Hệ thống sử dụng kiến trúc phân tách tên miền (Subdomain Routing):
* **Public Portal (Khách hàng):** `http://kiosk.localhost:8000` (hoặc `http://localhost:8000`)
* **Admin Dashboard (Quản trị):** `http://admin.kiosk.localhost:8000` (hoặc `http://admin.localhost:8000`)

Đảm bảo cấu hình biến trong `.env`:
```env
APP_URL=http://localhost:8000
APP_URL_BASE=kiosk.localhost
```

*(Ghi chú: Nếu chạy qua Ngrok, hệ thống tự động nhận diện domain động và hỗ trợ truy cập Admin qua route `/admin`)*.

---

## 🛠 6. Development

Chạy tất cả các tiến trình phát triển song song với 1 câu lệnh duy nhất:

```bash
composer run dev
```

Lệnh trên sử dụng `concurrently` để chạy đồng thời:
1. **PHP Development Server:** `http://localhost:8000`
2. **Laravel Queue Listener:** Xử lý background jobs
3. **Laravel Pail:** Stream log thời gian thực trên terminal
4. **Vite Dev Server:** Hot Module Replacement (HMR) cho CSS/JS

---

## 🗄 7. Database Setup & Custom Commands

### Khởi tạo Cơ sở dữ liệu & Dữ liệu mẫu (Seeders)
```bash
# Khởi tạo bảng và nạp dữ liệu mẫu phát triển
php artisan migrate:fresh --seed
```

### Các Artisan Commands chuyên biệt
```bash
# 1. Đồng bộ và chuẩn hóa kho hình ảnh Kiosk
php artisan app:sync-kiosk-images

# 2. Quét công nợ và tự động gửi thông báo thanh toán quá hạn
php artisan app:check-overdue-payments
```

---

## 🧪 8. Testing

Chạy toàn bộ bộ kiểm thử tự động (Unit & Feature Tests):

```bash
# Chạy toàn bộ test suite
composer run test

# Hoặc chạy kiểm thử với PHPUnit / Artisan test
php artisan test

# Chạy riêng lẻ một test file
php artisan test tests/Feature/KioskTest.php
```

**Unified harness (khuyến nghị — chạy đủ Backend, Mobile, AI, Edge, Archify):**
```powershell
powershell ./scripts/harness_check.ps1              # toàn bộ (5/5 PASS)
powershell ./scripts/harness_check.ps1 -Service Backend
powershell ./scripts/harness_check.ps1 -Service Archify
powershell ./scripts/generate_report.ps1 -RunTests # sinh lại PROJECT_FACTS.md
```
Số test/LOC hiện hành: **luôn lấy từ [docs/reports/PROJECT_FACTS.md](./docs/reports/PROJECT_FACTS.md)** (máy sinh, có thời điểm + HEAD + working tree) — không chép số cứng vào tài liệu quy định. Tại lần đo 2026-12-22 sau Phase 2: Backend **801 passed / 6980 assertions**, Mobile **151**, AI **178**, Edge **148** (6 suite) — trích từ facts, xem [PROJECT_STATUS.md](./PROJECT_STATUS.md).

---

## 📁 9. Project Structure

```
Kiosk_Rental_System/
├── kiosk_rental/                     # Ứng dụng chính Laravel
│   ├── app/
│   │   ├── Console/Commands/         # Custom Artisan commands (Sync Images, Overdue Alerts)
│   │   ├── Http/
│   │   │   ├── Controllers/          # PortalController, Admin Controllers (Kiosk, Contract, Violation...)
│   │   │   └── Middleware/           # Role verification, Subdomain handlers
│   │   └── Models/                   # Eloquent Models (Kiosk, Contract, PaymentSchedule, Violation...)
│   ├── config/                       # Toàn bộ cấu hình hệ thống
│   ├── database/
│   │   ├── factories/                # Model Factories cho testing
│   │   ├── migrations/               # Database Schema Migrations
│   │   └── seeders/                  # Dữ liệu mẫu khởi tạo (Users, Kiosks, Contracts...)
│   ├── public/                       # Web root & compiled assets
│   ├── resources/
│   │   ├── css/ & js/                # Tailwind CSS 4.0 và JavaScript modules
│   │   └── views/
│   │       ├── admin/                # Giao diện Quản trị viên
│   │       ├── auth/                 # Giao diện Đăng nhập / Xác thực
│   │       ├── layouts/              # Master layouts
│   │       └── public/               # Giao diện Cổng khách hàng (Sitemap, Tra cứu, Đăng ký)
│   ├── routes/
│   │   ├── web.php                   # Định nghĩa Route Portal & Subdomain Admin
│   │   └── console.php               # Console schedule & commands
│   ├── scripts/                      # Maintenance & utility scripts
│   │   ├── maintenance/              # Script bảo trì DWH/DB
│   │   └── README.md                 # Hướng dẫn sử dụng scripts
│   ├── storage/                      # Storage logs, cache, framework files
│   └── tests/
│       ├── Feature/                  # Feature & Integration tests
│       ├── Unit/                     # Unit tests
│       └── Manual/                   # Kịch bản kiểm thử thủ công
├── docs/                             # Tài liệu kỹ thuật chi tiết
│   ├── 01_PRD_Kiosk_Rental_System.md # (stub) → docs/archive/ — SUPERSEDED
│   ├── 02_Architecture_and_Stack.md  # (stub) → docs/archive/ — SUPERSEDED
│   ├── 03_Database_Schema.md         # (stub) → docs/archive/ — SUPERSEDED
│   ├── 04_API_Contract.md            # Đặc tả API Contracts (cập nhật 2026-12-22)
│   ├── 05_UI_Design_Guidelines.md    # Hướng dẫn thiết kế giao diện
│   ├── archive/                      # Tài liệu lịch sử (01–03, PROJECT_STATUS 19/12)
│   └── architecture/                 # Sơ đồ Archify HTML + receipt (15 sơ đồ)
└── design-system/                    # Design System & Token UI/UX
```

---

## 📚 10. API & Architecture Documentation

Chi tiết đặc tả kỹ thuật và kiến trúc có thể tham khảo trực tiếp tại:
* 🔎 **[Wiki tra hỏi theo thành phần](docs/wiki/README.md)** — nguồn **được ưu tiên** vì bám code hiện tại (`file:dòng`), có mục *Ràng buộc và bẫy* + danh sách [câu hỏi cần xác nhận](docs/wiki/cau-hoi-can-xac-nhan.md)
* [ARCHITECTURE.md](ARCHITECTURE.md) — kiến trúc hiện hành (nguồn chính)
* [PROJECT_STATUS.md](PROJECT_STATUS.md) — trạng thái & số đo hiện hành
* [Đặc tả API Endpoints & Contracts](docs/04_API_Contract.md) — cập nhật 2026-12-22 (Smart Gate, Mobile, service-fees, transport-contracts, payment-exceptions, parking-availability)
* [Tài liệu lịch sử đã archive](docs/archive/README.md) — `01_PRD_*`, `02_Architecture_*`, `03_Database_*` (SUPERSEDED; stub tại đường dẫn cũ)
* [Quy chuẩn Thiết kế Giao diện (UI Guidelines)](docs/05_UI_Design_Guidelines.md)
* [Hướng dẫn Sử dụng dành cho Admin & Staff (SOP Vận hành)](docs/08_Huong_Dan_Su_Dung_Admin_Staff.md)

> ⚠️ `docs/01`–`docs/03` đã **archive** ngày 2026-12-22 (chỉ còn stub chuyển hướng) — xem [docs/archive/README.md](docs/archive/README.md). `docs/04_API_Contract.md` đã cập nhật theo routes thực tế. Số liệu & độ tươi tài liệu: mục 8 của [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) (máy sinh).

### Xác thực API
Tất cả các yêu cầu API bảo mật sử dụng `Bearer Token` được cấp phát qua **Laravel Sanctum**.

---

## ⚙️ 11. Configuration

Các biến môi trường chính cần lưu ý trong file `.env`:

| Biến môi trường | Giá trị mẫu / Mô tả |
| :--- | :--- |
| `APP_NAME` | `Kiosk Rental System` |
| `APP_ENV` | `local` / `production` |
| `APP_KEY` | Được sinh tự động bởi `php artisan key:generate` |
| `APP_URL` | `http://localhost:8000` |
| `APP_URL_BASE` | `kiosk.localhost` (Dùng để định tuyến Subdomain) |
| `DB_CONNECTION` | `mysql` (hoặc `sqlite`) |
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `3306` |
| `DB_DATABASE` | `kiosk_rental` |
| `DB_USERNAME` | `root` |
| `DB_PASSWORD` | Mật khẩu database |

---

## 🚢 12. Production Deployment

Tham khảo hướng dẫn triển khai chi tiết:
1. Đảm bảo cấu hình môi trường sản xuất:
   ```bash
   APP_ENV=production
   APP_DEBUG=false
   ```
2. Tối ưu hóa cấu hình và định tuyến:
   ```bash
   composer install --no-dev --optimize-autoloader
   php artisan config:cache
   php artisan route:cache
   php artisan view:cache
   php artisan event:cache
   npm ci
   npm run build
   ```
3. Thiết lập Cron Job cho Laravel Scheduler:
   ```bash
   * * * * * cd /path-to-project/kiosk_rental && php artisan schedule:run >> /dev/null 2>&1
   ```

---

## 🤝 13. Contributing

Chúng tôi luôn hoan nghênh sự đóng góp để phát triển dự án!

1. Fork repository trên GitHub.
2. Tạo nhánh tính năng mới:
   ```bash
   git checkout -b feature/amazing-feature
   ```
3. Commit các thay đổi với thông điệp rõ ràng:
   ```bash
   git commit -m "feat: add interactive sitemap floor selector"
   ```
4. Đảm bảo code tuân thủ tiêu chuẩn PSR-12 và vượt qua bộ test:
   ```bash
   ./vendor/bin/pint
   composer run test
   ```
5. Đẩy nhánh lên remote và mở Pull Request:
   ```bash
   git push origin feature/amazing-feature
   ```

---

## 🔧 14. Troubleshooting

### 1. Lỗi khi truy cập Admin qua Subdomain (`admin.localhost`)
* **Nguyên nhân:** Trình duyệt hoặc hệ điều hành chưa phân giải được domain `*.localhost`.
* **Khắc phục:** Thêm vào file `hosts` (Windows: `C:\Windows\System32\drivers\etc\hosts`):
  ```
  127.0.0.1 kiosk.localhost admin.kiosk.localhost admin.localhost
  ```

### 2. Lỗi `npm install` hoặc xung đột dependencies
* **Khắc phục:** Thử cài đặt với cờ legacy peer deps:
  ```bash
  npm install --legacy-peer-deps
  ```

### 3. Lỗi Database migration
* **Khắc phục:** Kiểm tra kết nối database trong file `.env`, đảm bảo database service (MySQL) đang hoạt động và tên database đã được tạo trước.

---

## 📞 15. Support & Contact

Nếu gặp bất kỳ vấn đề nào trong quá trình cài đặt và trải nghiệm:
* Tạo Issue tại [GitHub Issues](https://github.com/Originnnn/Kiosk_Rental_System/issues).
* Cung cấp đầy đủ thông tin môi trường, log từ `storage/logs/laravel.log` và ảnh chụp lỗi nếu có.

---

## 📄 16. License

Dự án **Kiosk Rental System** được phát triển dưới dạng phần mềm mã nguồn mở theo giấy phép [MIT License](https://github.com/Originnnn/Kiosk_Rental_System).
