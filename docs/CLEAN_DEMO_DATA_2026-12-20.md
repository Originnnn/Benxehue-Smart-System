# LÀM SẠCH SEED & KHÔI PHỤC DỮ LIỆU THẬT — 2026-12-20

> **Bối cảnh:** sau khi dọn seed, phát hiện ảnh quán và một số khách thuê bị mất. Đã khôi phục lại toàn bộ ảnh thật và 6 khách thuê thật; dữ liệu demo được tách riêng để không trộn với khách thật.

## 1. Backup & an toàn

- Backup trước cleanup (còn đủ 6 HĐ cũ, 6 khách thật, 394 phiên…): `kiosk_rental/storage/app/backups/kiosk_mysql_20261220_121004.sql` — 1.660.412 byte, SHA-256 `0CF4767BC6B13B8DED440B04920C9B51C287D1BDA2862646EFC24D1B6284F99C`.
- Backup ngay trước khi khôi phục ảnh/khách: `kiosk_rental/storage/app/backups/kiosk_mysql_20261220_123424.sql` — 195.521 byte, SHA-256 `DFD91D945B7244E9F175FB40B7C0EC7164E0361E2FAA29667067A921619AF7B6`.
- File ảnh thật **chưa từng bị xoá**: 51 ảnh vẫn nằm đủ trong `kiosk_rental/public/uploads/kiosks/` (51 file). Nguyên nhân hiển thị mất là bảng `kiosk_images` không có dòng liên kết nào (cả backup trước cleanup cũng vậy). Đã sync lại DB từ file thật.

## 2. Dữ liệu thật đã khôi phục

### 2.1 Ảnh thật của quán
- Đã tạo lại **51 dòng `kiosk_images`** cho **49 kiosk**, khớp **51/51 file** trên đĩa (không thiếu file, không dòng mồ côi).
- Mapping theo folder/code hiện tại + đối chiếu snapshot nguồn `database/data/benxehue_cloud_kiosks_full.json` cho 2 folder legacy:
  - `fnb-0010` → kiosk id 10 (`FNB-0001`, Quầy DV ăn uống Hòa Gái).
  - `ve-0084` → kiosk id 84 (`VE-0002`, Phòng vé Minh Đức).
  - `mb-0104` → kiosk id 93 (`GAR-0093`, Gara Nhỏ/Gara Lành) — đối chiếu vị trí cũ (kiosk id 104 trong SQLite cũ: x=1635,y=411,w=126,h=94) trùng khớp vị trí hiện tại của kiosk 93; gắn thành ảnh lưu trữ sort_order=2.
- Command `app:sync-kiosk-images` đã bổ sung fallback đối chiếu snapshot cho folder mã cũ; chạy lại: `php artisan app:sync-kiosk-images`.
- Kiểm tra thực tế: `/kiosks/10` và `/kiosks/93` chứa ảnh thật; `GET /uploads/kiosks/fnb-0010/fnb0010_01_mattien.jpg` trả HTTP 200 `image/jpeg`.

### 2.2 Khách thuê thật (không gắn hợp đồng)
- Khôi phục đủ **6 khách thuê thật** từ backup `20261220_121004`, giữ nguyên `customer_code`, tên, SĐT, email, CCCD, địa chỉ, `user_id` và mốc thời gian:

| Mã KH | Tên | Điện thoại | Ghi chú |
| :--- | :--- | :--- | :--- |
| KH-2026-0001 | Nguyễn Văn An | 0935123456 | user_id=16 (merchant demo) |
| KH-2026-0002 | Trần Thị Bình | 0905987654 | |
| KH-2026-0003 | Lê Hoàng Cường | 0979112233 | |
| KH-2026-0004 | Phạm Thu Dung | 0944556677 | |
| KH-2026-0005 | Hoàng Minh Tuấn | 0988776655 | |
| KH-2026-0006 | Công ty TNHH MTV Thành Đạt | 02343811222 | |

- **Chưa gắn hợp đồng** cho 6 khách thật (đúng như anh/chị nói chưa có hợp đồng để cập nhật đúng). Hai hợp đồng mẫu sạch giờ gắn với 2 khách DEMO riêng (`KH-DEMO-0001`, `KH-DEMO-0002`), không mượn tên khách thật.
- Trạng thái kiosk của khách thật không tự đặt `rented` vì chưa có mapping kiosk–khách. Nếu cần hiển thị “đang có người thuê” mà không tạo hợp đồng, chỉ cần gửi danh sách kiosk–khách hoặc xác nhận dùng lại mapping cũ.

## 3. Dữ liệu demo sạch còn lại

| Nhóm | Giá trị |
| :--- | :--- |
| Hợp đồng | **2** — `HD-2026-0001` active (kiosk `DVK-0001`, 60.000.000đ, 12 kỳ; kỳ 1 paid 5.000.000đ); `HD-2026-0002` expired (kiosk `GAR-0002`, 5.000.000đ, 1 kỳ paid) |
| Khách demo | **2** — `Khách DEMO Hợp đồng 01` (KH-DEMO-0001), `Khách DEMO Hợp đồng 02` (KH-DEMO-0002) |
| Kỳ thanh toán / sổ cái | **13** kỳ / **2** `PaymentTransaction` / **2 phiếu thu PDF** (updates demo) |
| Ví VETC | **2** — `VETC_DEMO_75A19790` 280.000đ; `VETC_DEMO_ENTERPRISE` 1.000.000đ; **3** giao dịch đã cân sổ cái |
| Xe / RFID | **2 xe** (`75A-197.90`, `75A38201`), **2 thẻ active** |
| Phiên cổng | **1 phiên** 35 phút, 20.000đ đã trả bằng ví, **2 event camera** in/out |
| Lịch sử khác | `booking_requests`=0, `kiosk_violations`=0, `utility_bills`=0, `wallet_topup_orders`=0, `audit_logs`=0 |
| Master data | 164 kiosks (1 rented, 163 available), 52 slot available, 10 rental types, bảng giá, 4 camera, 2 reader, 9 users |

## 4. CleanDemoSeeder sau sửa

- `CleanDemoSeeder` **không còn truncate `customers`**: chỉ xoá khách demo có mã `KH-DEMO-%`; giữ toàn bộ khách thật (mã KH-YYYY-NNNN).
- `CleanDemoSeeder` **không xoá `kiosk_images`**; ảnh thật còn nguyên sau khi chạy lại seeder.
- Đã chạy lại seeder sau khi khôi phục để chứng minh: 6 khách thật còn đủ, 51 ảnh còn đủ, 2 hợp đồng demo vẫn dùng khách DEMO — và `kiosk:reconcile-data`: **ok=true, critical=0, warnings=0**.
- Test cập nhật: `CleanDemoSeederTest` (2 pass / 37 assertions) kiểm tra khách thật + ảnh thật sống sót, khách demo & dữ liệu giao dịch được làm sạch.

## 5. Kiểm chứng cuối

- `php artisan kiosk:reconcile-data --json`: **ok=true, critical=0, warnings=0**.
- `php artisan test`: **656 passed (5.130 assertions)** theo `PROJECT_FACTS` sinh lúc 12:39:26.
- 51/51 file ảnh có dòng DB tương ứng; 51 dòng `kiosk_images` không có file thiếu; 49 kiosk có ảnh.
- 8 customers = 6 khách thật + 2 khách demo; 2 contracts chỉ trỏ khách demo.
- Backup trước cleanup vẫn giữ nguyên để hoàn tác nếu cần.
