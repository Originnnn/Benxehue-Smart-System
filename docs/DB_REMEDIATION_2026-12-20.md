# BÁO CÁO KHẮC PHỤC CSDL — 2026-12-20

> **Phạm vi:** môi trường local; MySQL 8.0.46 `kiosk_rental_system` @ `127.0.0.1:3306`; backend `kiosk_rental/`.
> **Trạng thái:** đã hoàn tất đợt remediation theo audit 20/12. Backup trước thay đổi: `kiosk_rental/storage/app/backups/kiosk_mysql_20261220_112542.sql` (1.605.141 byte, SHA-256 `2E3ACAF1D7029D7B0E944D5C3D7C6B42E2D3C81BF5F9B6570551E0662D8FA7E5`).
>
> **Cập nhật 12:12:** sau báo cáo này, dữ liệu seed lịch sử đã được làm sạch bằng `CleanDemoSeeder` (backup trước cleanup `kiosk_mysql_20261220_121004.sql`). `kiosk:reconcile-data` hiện **ok=true, critical=0, warnings=0**; xem [CLEAN_DEMO_DATA_2026-12-20.md](CLEAN_DEMO_DATA_2026-12-20.md). Mục 4 dưới đây là ảnh chụp cảnh báo **trước** cleanup.
>
> **Cập nhật 12:38 — khôi phục dữ liệu thật:** đã nối lại **51 ảnh thật** vào `kiosk_images` (49 kiosk) và khôi phục **6 khách thuê thật** từ backup; seeder sửa để không xoá khách thật/ảnh thật. Reconcile vẫn 0/0; chi tiết ở [CLEAN_DEMO_DATA_2026-12-20.md](CLEAN_DEMO_DATA_2026-12-20.md).

## 1. Kết quả tổng quát

| Chỉ tiêu | Trước | Sau |
| :--- | ---: | ---: |
| Migration đã chạy | 87 | **95** |
| Bảng CSDL | 38 | **43** |
| CHECK constraint | 0 | **16** |
| Bảng `payment_transactions` | 0 | **29** (backfill) |
| Bảng `wallet_transactions` | 2 | **120** (4 deduct + 112 opening + 2 adjustment) |
| Ví lệch sổ cái | 112/112 | **0/112** |
| Phiên `vetc_wallet` paid thiếu ledger | 4 | **0** |
| Slot occupied trỏ phiên đã đóng | 9 | **0** |
| Phiên đóng thiếu `duration_minutes` | 8 | **0** |
| Topup pending quá hạn | 2 | **0** |
| Test backend | 609 pass / 4.581 assertions (19/12) | **656 pass / 5.125 assertions** (sau cleanup, PROJECT_FACTS 12:15) |
| Fallback SQLite | bật mặc định | **tắt mặc định (opt-in)** |

Kết quả `php artisan kiosk:reconcile-data --json` **sau cleanup**: `ok=true`, **critical=0, warnings=0**. Trước cleanup là `critical=0, warnings=131` (toàn bộ là cảnh báo nghiệp vụ/dữ liệu demo — xem mục 4).

## 2. Các thay đổi đã thực hiện

### 2.1 An toàn dữ liệu & migration
- Tạo backup mới trước khi thay đổi (xem đầu báo cáo). Đã **restore thử** vào database nháp `kiosk_restore_check_20261220`: 38 bảng, 87 migration, 0 bảng P2/P1 — khớp trạng thái trước remediation; DB nháp đã xoá sau kiểm tra.
- Chạy 3 migration Pending: `2026_12_20_000001..000003` → 90 migration, 43 bảng. Smoke test `ServiceFeeCalculator::quote()` không còn QueryException; xe contract chưa gắn hợp đồng trả `contract_manual` (đúng fail-safe).
- Thêm 5 migration hardening:
  - `2026_12_20_000004_add_query_hardening_indexes` — 13 index cho báo cáo/lookup.
  - `2026_12_20_000005_drop_redundant_indexes` — bỏ 10 index trùng/prefix dư.
  - `2026_12_20_000006_harden_data_integrity_constraints` — 16 CHECK, 1 FK, 3 unique guard.
  - `2026_12_20_000007_backfill_legacy_duration_minutes` — backfill 8 phiên thiếu duration (max(1, phút)).
  - `2026_12_20_000008_align_vehicle_entries_check_with_clock_skew_handling` — nới CHECK thời gian để giữ hành vi chống lệch đồng hồ (clamp duration=1, log warning) đã được test bảo vệ.

### 2.2 Ràng buộc & chỉ mục ở tầng CSDL
- **Unique guard:** 1 hợp đồng `active`/kiosk (`contracts.active_kiosk_id` generated stored); 1 phiên mở/biển (`vehicle_entries_exits.open_plate_normalized` generated stored); 1 slot/phiên (`parking_slots.current_session_unique`).
- **FK + index:** `wallet_transactions.passage_id` → `vehicle_entries_exits.id` (`nullOnDelete`), kèm index `wallet_transactions_passage_id_index`.
- **CHECK** cho: thứ tự ngày hợp đồng, số tiền schedule ≥ 0 và `actual_amount <= amount + 0.01`, giao dịch thanh toán > 0, credit_limit/min_threshold ≥ 0, phí bãi/dịch vụ ≥ 0, hiệu lực rate, `parking_fee ≥ 0`, `duration_minutes ≥ 0`, ví/đơn nạp, cổng payment exception, hợp đồng vận tải...
- **Index mới:** `payment_transactions.paid_at`; `utility_bills(status,paid_at)`, `(status,due_date)`; `vehicle_entries_exits(payment_status,paid_at)`; `contract_payment_schedules(status,paid_at)`; `kiosk_violations(status,created_at)`; `audit_logs(created_at)`, `(user_id,created_at)`; `contracts(created_at)`, `(status,end_date)`; `booking_requests(status,created_at)`; `wallet_transactions(passage_id)`, `(created_at)`.
- Đã kiểm chứng constraint thực tế trên MySQL (rollback sau probe): chặn hợp đồng active trùng kiosk, chặn phiên mở trùng biển, chặn payment âm, chặn schedule âm, chặn `passage_id` mồ côi.

### 2.3 Backfill sổ cái & dữ liệu
- `kiosk:backfill-legacy-ledger`: tạo 29 `PaymentTransaction` từ 29 kỳ `paid` (189.500.000đ), 4 `WalletTransaction` deduct cho phiên `vetc_wallet` (40.000đ), 112 bút toán `opening_balance`, 2 bút toán `adjustment`; idempotent (chạy lại = 0 dòng). Sau backfill: 112/112 ví khớp tổng signed ledger; 0 phiên vetc_wallet thiếu ledger; 0 payment schedule lệch ledger.
- `kiosk:expire-topup-orders`: 2 đơn nạp pending quá hạn → `expired`; lần 2 = 0 đơn.
- `parking:reconcile-slots`: giải phóng 9 slot zombie; còn 43 slot occupied / 43 gán phiên mở; 0 stale.
- Sửa `DemoDataSeeder`: vòng lịch dùng `start <= date < end` (không sinh kỳ vượt hạn), tạo kèm `PaymentTransaction` cho các kỳ paid, truncate ledger cũ trước khi seed lại. Áp dụng cho lần seed kế tiếp; dữ liệu hiện hữu đã được backfill riêng.
- Các nhãn loại giao dịch ví mới (`opening_balance`, `adjustment`) đã thêm vào CSV xuất ledger; `VetcWalletService::formatTransaction()['is_credit']` xử lý dấu cho hai loại này.

### 2.4 Sửa lỗi ghi dữ liệu & API
- `Api\PaymentController@store` (mirror luồng web): lockForUpdate, idempotency body/header (auto UUID nếu thiếu), trả 200 khi replay; chặn vượt dư nợ 422; hỗ trợ trả một phần; tạo `PaymentTransaction` có `receipt_code` + `idempotency_key`; đồng bộ vi phạm cho cả `kiosk_violation_id` và mã `BB-/BBVP-`; chặn hợp đồng cancelled/expired. Thêm 18 test.
- `DemoDataSeeder` không còn ghi trực tiếp trạng thái paid mà không có ledger.
- Query hardening: bỏ N+1 `zoneBreakdown`; lọc thời gian vi phạm trong SQL; thay `whereDate()` gây mất index; sửa boundary hôm nay của cửa sổ hợp đồng; lookup plate/wallet/code bằng cột đã chuẩn hoá (bỏ `UPPER/LOWER/REPLACE/TRIM`); AuditLog dùng range ngày. Thêm 9 test.
- Fallback: mặc định `DB_AUTO_FALLBACK_SQLITE=false`, `.env` + `.env.example` ghi rõ; `DatabaseFallbackService` chỉ fallback khi opt-in tường minh + non-production + file SQLite `quick_check ok`, đủ bảng lõi, **đúng tập migration hiện tại**; không tự tạo file rỗng; log `[DB_FALLBACK_REFUSED]` khi từ chối. 16 test.

### 2.5 Lịch chạy nền
- `parking:reconcile-slots` mỗi 5 phút; `kiosk:expire-topup-orders` mỗi 5 phút; `kiosk:reconcile-data` hằng ngày 06:10 (sau daily-audit).
- `kiosk:reconcile-data` chỉ đọc DB, trả exit 1 khi critical > 0; `--strict` để fail cả warning; `--json` cho automation.

## 3. Bằng chứng kiểm chứng

- `php artisan test --no-ansi`: **656 passed (5.125 assertions)** sau cleanup — đã thêm 2 test cho `CleanDemoSeeder`; `PROJECT_FACTS.md` được sinh lại lúc 12:15:16. (Lần chạy trực tiếp ngay trước đó ghi 5.129 assertions; vài assertion phụ thuộc dữ liệu random của test cũ, số test cố định 656.)
- Bộ test mới: `DataIntegrityCommandsTest` 7 pass; `PaymentApiHardeningTest` 18 pass; `DatabaseFallbackTest` 16 pass; `DatabaseQueryHardeningTest` 9 pass; `CleanDemoSeederTest` 2 pass (cộng 47 test so với baseline 609).
- `php artisan kiosk:reconcile-data --json` sau cleanup: `ok=true`, critical=0, warnings=0 (trước cleanup: 131 warnings).
- Probe constraint: 5/5 kiểu ghi sai bị MySQL từ chối (duplicate active contract, duplicate open plate, payment âm, schedule âm, passage_id mồ côi).
- Backup restore test: DB nháp 38 bảng / 87 migration / 0 bảng mới — PASS.
- `php artisan schedule:list`: có 6 lịch (gồm 3 lịch mới); `config('database.auto_fallback_sqlite')` = false.
- Sơ đồ Archify ERD cập nhật: `docs/architecture/data-integrity-hardening-erd.html` (validate pass, browser-check pass; candidate `.archify/data-integrity-hardening-20261220/candidate.json`).

## 4. Cảnh báo trước cleanup — đã xử lý bằng làm sạch seed

Các mục dưới đây là ảnh chụp **trước** cleanup ngày 20/12. Chủ dự án đã xác nhận toàn bộ là dữ liệu seed và yêu cầu làm sạch; chúng đã được thay bằng 2 bộ demo sạch trong [CLEAN_DEMO_DATA_2026-12-20.md](CLEAN_DEMO_DATA_2026-12-20.md). `kiosk:reconcile-data` hiện báo **0 warning**:

| Mã | SL | Ý nghĩa / bước xử lý đề xuất |
| :--- | ---: | :--- |
| `contract_schedule_total_mismatch` | 2 | HD-2026-0005/0006 tổng lịch vượt `total_amount` lần lượt 6.5M/6.4M (seeder cũ sinh 7 kỳ cho hợp đồng 6 tháng). Cần chốt credit note/refund hoặc giữ nguyên; seeder đã sửa cho lần sau. |
| `schedule_due_outside_contract` | 9 | HD-2026-0001 expired 20/11 nhưng còn 9 kỳ mở đến 2027-08-01 (39.2M). Cần chốt chính sách công nợ sau hạn. |
| `paid_schedule_missing_evidence` | 29 | Kỳ paid lịch sử thiếu `received_by` / `receipt_file` (chứng từ gốc đã không còn trong dữ liệu demo). Ledger đã backfill, nhưng không thể bịa người thu/chứng từ. |
| `open_sessions_older_than_24h` | 66 | Phiên mở quá 24h từ dữ liệu demo 10–18/12. Cần chốt auto-close hay đối soát thủ công trước khi dùng vận hành. |
| `open_sessions_without_slot` | 23 | Hết ô tương thích hoặc chưa gán; cần cơ chế auto-assign hoặc xác nhận nghiệp vụ. |
| `negative_prepaid_wallet` | 1 | Ví `VETC_TQD_02` −150.000đ do `DemoWalletScenarioSeeder` cố ý tạo; không được coi là số dư thật. |
| `overdue_pending_violations` | 1 | Vi phạm quá hạn còn pending; chạy `kiosk:daily-audit` sau khi xác nhận scheduler/trạng thái. |

### Rủi ro ngoài phạm vi đợt này
- Chưa đổi user DB khỏi `root`/`user01@%`; chưa mã hoá PII CCCD; chưa rebuild/retire DWH legacy; chưa cài scheduler service chạy thường trú nếu host chưa có.
- Một số truy vấn `whereDate`/`LOWER` còn lại ở file ngoài scope (ContractController, PaymentController, PortalController, FleetManagementController, PaymentWebhookController) — đã ghi nhận, không sửa trong đợt này để tránh regression.
- `DatabaseFallbackService` chặn fallback bằng danh sách migration/khối bảng lõi; không phải tamper-evidence. SQLite cũ vẫn còn trên đĩa (không xoá) nhưng bị từ chối nếu bật lại.
- Chưa bổ sung CI MySQL runner tự động; đợt này xác minh bằng migration rehearsal + probe constraint MySQL thủ công (5/5 reject đúng), còn test suite tự động vẫn chạy SQLite.
- Các thay đổi chưa được commit (working tree vốn đã có nhiều WIP); không tự ý commit để tránh trộn thay đổi ngoài phạm vi.

## 5. Việc cần làm khi triển khai
1. Backup production tươi; diễn tập `php artisan migrate --force` trên bản sao; chạy migrate; xác nhận 95 migration / 43 bảng / 16 CHECK.
2. Chạy `kiosk:reconcile-data --json`; kỳ vọng critical=0, đọc warnings; không chạy `--strict` khi chưa chốt các mục ở mục 4.
3. Cấu hình hợp đồng vận tải cho 391 xe `contract` nếu muốn luồng phí mới tự động `contract_covered`; nếu chưa cấu hình, hệ thống giữ `contract_manual` (fail-safe).
4. Kiểm tra scheduler đang chạy (`php artisan schedule:work` hoặc service tương ứng).
5. Tắt `DB_AUTO_FALLBACK_SQLITE` và không dùng dữ liệu demo để báo cáo tài chính.
