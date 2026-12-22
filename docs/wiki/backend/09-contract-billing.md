# Backend 09 — Hợp đồng, kỳ thanh toán & tác vụ định kỳ (Contract & Billing)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Mảng **kinh doanh mặt bằng** (khác mảng cổng bãi): cho thuê kiosk, sinh kỳ thu tiền trả trước, quét nợ quá hạn, dọn ảnh cũ, sao lưu CSDL.

Thiếu nó: không có hợp đồng điện tử, không có dòng tiền định kỳ, không có kiểm toán tự động.

---

## 2. Cơ chế

### 2.1 Khoá kiosk khi tạo hợp đồng — `ContractAvailabilityService`

`kiosk_rental/app/Services/ContractAvailabilityService.php:16-29`:

1. `Kiosk::where('id')->lockForUpdate()->firstOrFail()` (`:18`).
2. `Contract::where('kiosk_id')->where('status','active')->exists()` (`:20-22`).
3. Nếu `kiosk->status !== 'available'` **hoặc** đã có hợp đồng active → ném `KioskUnavailableException` (`:24-26`).

Đây là **double-check dưới khoá dòng** — chống 2 nhân viên tạo hợp đồng cùng kiosk cùng lúc.

### 2.2 Sinh kỳ thanh toán — `PaymentScheduleService`

`kiosk_rental/app/Services/PaymentScheduleService.php:11-47`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Chu kỳ | `'3'/'Hàng quý'/'quý'` → 3; `'6'/'6 tháng'` → 6; `'12'/'Hàng năm'/'năm'` → 12; còn lại → 1 | `:17-22` |
| Tổng tháng | `max(1, startDate->diffInMonths(endDate))` | `:25` |
| Đơn giá tháng | `total_amount / totalMonths` | `:26` |
| Hạn thanh toán | Kỳ 1 = `start_date`; các kỳ sau = `periodStart - 5 ngày` | `:30-32` |
| Số tiền kỳ | `monthlyRate * stepMonths` | `:34` |
| Ghi bản ghi | `ContractPaymentSchedule` với `remaining_debt = amount`, `status = 'pending'` | `:36-43` |
| Tiến kỳ | `addMonths(stepMonths)` | `:45` |

### 2.3 Tác vụ định kỳ — `routes/console.php`

`kiosk_rental/routes/console.php:13-22`:

| Giờ | Lệnh | Ghi chú |
| :--- | :--- | :--- |
| `00:00` | `dwh:etl-sync` | ETL vào kho dữ liệu |
| `02:00` | `kiosk:backup-db --keep-days=14` | `withoutOverlapping()` |
| `03:00` | `kiosk:cleanup-snapshots --days=45` | `withoutOverlapping()` |
| `06:00` | `kiosk:daily-audit` | `withoutOverlapping()` |

### 2.4 `kiosk:daily-audit`

`kiosk_rental/app/Console/Commands/DailySystemAuditCommand.php`:

- Signature có `--dry-run` (`:22`).
- Người nhận: `User::whereIn('role', ['admin','staff'])->where('status', true)` (`:43-45`).
- 6 bộ đếm: `overdue_payments_updated`, `upcoming_payments_warned`, `contracts_expired_updated`, `contracts_expiring_warned`, `violations_escalated`, `notifications_dispatched` (`:47-54`).
- Toàn bộ trong `DB::beginTransaction()` (`:56`).

### 2.5 `kiosk:cleanup-snapshots`

`kiosk_rental/app/Console/Commands/CleanupSnapshotsCommand.php`:

- Signature `--days=45 --dry-run` (`:10`).
- Quét **4 thư mục** (`:20-25`): `storage/app/public/snapshots`, `public/uploads/snapshots`, `public/snapshots`, `../ai_service/snapshots`.
- Chỉ xoá `jpg/jpeg/png/webp` (`:27`).
- **Bảo vệ** (`:42-54`): bỏ qua symlink, bỏ qua file ngoài `realpath` của thư mục, bỏ qua `cctv_lane_in_idle.jpg`, `cctv_lane_out_idle.jpg`, và mọi file bắt đầu bằng `demo_`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| `lockForUpdate` khi tạo hợp đồng | `[CẦN XÁC NHẬN]` — không có comment, nhưng tên hàm `lockAndEnsureAvailable` tự giải thích | `ContractAvailabilityService.php:16-18` |
| Kỳ 1 đóng ngay, kỳ sau trước 5 ngày | Comment: "Hạn thanh toán trước ngày bắt đầu kỳ 5 ngày (kỳ 1 đóng ngay lúc ký)" | `PaymentScheduleService.php:29` |
| `withoutOverlapping()` cho 3 lệnh | `[CẦN XÁC NHẬN]` — không có comment | `routes/console.php:16,19,22` |
| Bảo vệ file `demo_` và `cctv_lane_*_idle.jpg` | `[CẦN XÁC NHẬN]` — không có comment, nhưng rõ ràng để không xoá ảnh placeholder của UI | `CleanupSnapshotsCommand.php:52` |
| Quét cả `../ai_service/snapshots` | `[CẦN XÁC NHẬN]` — cho thấy AI Service và Laravel có thể ở 2 thư mục khác nhau | `CleanupSnapshotsCommand.php:24` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `diffInMonths` làm tròn | `startDate->diffInMonths(endDate)` trả số nguyên; hợp đồng 13 tháng → `totalMonths = 13`, nhưng hợp đồng 12 tháng 20 ngày → `12` → đơn giá tháng cao hơn thực tế | `PaymentScheduleService.php:25` |
| Kỳ cuối vượt `end_date` | `while ($currentPeriodStart->lt($endDate))` không cắt kỳ cuối theo `end_date` → kỳ cuối có thể tính đủ `stepMonths` dù hợp đồng kết thúc giữa kỳ | `PaymentScheduleService.php:28,34` |
| Không có unique constraint | Không thấy guard chống gọi `generateAdvanceSchedules()` 2 lần cho cùng hợp đồng → sinh kỳ trùng | `PaymentScheduleService.php:36-43` |
| `kiosk:daily-audit` không idempotent | Nếu chạy 2 lần/ngày, `notifications_dispatched` có thể bắn trùng | `[CẦN XÁC NHẬN]` |
| `cleanup-snapshots` xoá ảnh đang dùng | Nếu một phiên chưa đóng có ảnh cũ hơn 45 ngày, ảnh bị xoá → dashboard mất ảnh | `CleanupSnapshotsCommand.php:60` |
| `backup-db --keep-days=14` | Chỉ giữ 14 ngày — nếu phát hiện sự cố sau 2 tuần thì không còn bản sao | `routes/console.php:19` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test hợp đồng | `ContractAvailabilityGuardTest`, `ContractMultiTabPaymentTest` | `kiosk_rental/tests/Feature/Api/ContractAvailabilityGuardTest.php`, `kiosk_rental/tests/Feature/Admin/ContractMultiTabPaymentTest.php` |
| Test kỳ thanh toán | `PaymentScheduleAndTransactionTest` | `kiosk_rental/tests/Feature/Finance/PaymentScheduleAndTransactionTest.php` |
| Test audit | `DailySystemAuditTest` | `kiosk_rental/tests/Feature/Console/DailySystemAuditTest.php` |
| Số tác vụ định kỳ | 4 | `routes/console.php:13-22` |
| Số thư mục snapshot | 4 | `CleanupSnapshotsCommand.php:20-25` |
| Số bộ đếm audit | 6 | `DailySystemAuditCommand.php:47-54` |
| Chu kỳ hỗ trợ | 4 (1/3/6/12 tháng) | `PaymentScheduleService.php:17-22` |

---

## 6. Giới hạn

1. **Chưa xác nhận** quy tắc làm tròn `diffInMonths` có đúng nghiệp vụ. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** chính sách kỳ cuối khi hợp đồng kết thúc giữa kỳ. `[CẦN XÁC NHẬN]`
3. **Chưa có test** khoá hành vi gọi `generateAdvanceSchedules()` 2 lần. `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** `kiosk:daily-audit` có chống bắn trùng thông báo hay không. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** 45 ngày lưu ảnh có đủ cho yêu cầu tra cứu/kiểm toán của bến xe. `[CẦN XÁC NHẬN]`
