# Backend 05 — Ví VETC & Trừ cước không dừng (VETC Wallet)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Cho xe của nhà xe ký gửi đi qua cổng **không cần dừng trả tiền**: hệ thống tự khấu trừ vào ví điện tử của đội xe. Hỗ trợ 2 mô hình:

- **Prepaid** — ví trả trước, số dư phải `>=` cước.
- **Postpaid** — hạn mức công nợ B2B, được phép âm tới `-credit_limit`.

Thiếu nó: mọi lượt xe phải dừng quét VietQR → ùn tắc giờ cao điểm, mất lợi thế "ETC không dừng".

---

## 2. Cơ chế

### 2.1 Số dư — 3 accessor

`kiosk_rental/app/Models/FleetWallet.php`:

| Accessor | Công thức | Dòng |
| :--- | :--- | :--- |
| `available_balance` | Postpaid: `balance + credit_limit`; Prepaid: `max(0, balance)` | `:105-112` |
| `used_credit` | `balance < 0 ? abs(balance) : 0` | `:118-122` |
| `canAfford($amount)` | `status === 'active'` **và** Postpaid: `balance - amount >= -credit_limit`; Prepaid: `balance >= amount` | `:127-140` |

### 2.2 `deduct()` — 4 lớp chống race condition

`FleetWallet.php:147-233`:

| Lớp | Cơ chế | Dòng |
| :--- | :--- | :--- |
| 1. Idempotency ngoài lock | `WalletTransaction::where(reference_code)->first()` → trả giao dịch cũ | `:150-157` |
| 2. Distributed lock | `Cache::lock("wallet_deduct_{id}", 5)->block(3, …)` | `:160-163` |
| 3. Idempotency trong transaction | Kiểm lại `reference_code` sau khi vào `DB::transaction` | `:166-173` |
| 4. Pessimistic lock | `self::where('id')->lockForUpdate()->firstOrFail()` | `:176` |

Sau khi khoá: kiểm `status === 'active'` (`:178-180`), kiểm `canAfford` (`:182-190`), tính `before/after` (`:192-196`), tạo `WalletTransaction` với `transaction_code = 'VETC_BXH_' . date('Ymd') . '_' . random(6)` (`:198-214`), bắn FCM (`:217-228`).

**Phân loại giao dịch** (`:199`): `credit_usage` nếu Postpaid **và** `after < 0`, ngược lại `deduct`.

### 2.3 `GateDeductionService::processExitDeduction()` — 5 nhánh

`kiosk_rental/app/Services/GateDeductionService.php:21-117`:

| Nhánh | Điều kiện | `code` | Mở barie? | Dòng |
| :--- | :--- | :--- | :--- | :--- |
| Miễn phí | `parking_fee <= 0` | `FREE_PASS` | ✅ | `:34-51` |
| Không có ví | `resolveEffectiveWallet()` trả null | `NO_WALLET` | ❌ | `:53-59` |
| Vượt hạn mức | Postpaid + `!canAfford` | `OVER_CREDIT_LIMIT` | ❌ | `:62-70` |
| Thiếu tiền | Prepaid + `!canAfford` | `INSUFFICIENT_FUNDS` | ❌ | `:72-79` |
| Thành công | còn lại | `SUCCESS` | ✅ | `:81-116` |

`refCode` = `'GATE_OUT_' . $session->id . '_' . Str::upper(Str::random(6))` (`:81`) — **random 6 ký tự** nên **không idempotent** giữa 2 lần gọi cùng phiên. `[CẦN XÁC NHẬN]` đây có phải chủ ý không.

### 2.4 `resolveEffectiveWallet()` — 2 tầng

`GateDeductionService.php:122-134`:

1. `$vehicle->getEffectiveWallet()` — quan hệ trực tiếp (fleet wallet hoặc operator wallet).
2. Fallback: `FleetWallet::where('operator_name', $vehicle->operator_name)->first()`.

### 2.5 Nhận / trả

**Nhận:** `VehicleEntryExit $session`, `?Vehicle $vehicle`.
**Trả:** `{success, code, message, transaction?, wallet?}`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Hai mô hình Prepaid + Postpaid | Comment: "Hỗ trợ 2 mô hình: Trả trước (Prepaid) và Công nợ Doanh nghiệp (Postpaid B2B Credit Line)" | `GateDeductionService.php:18-19`; `FleetWallet.php:143-145` |
| 4 lớp chống race | Comment: "Áp dụng Khóa phân tán (Atomic Lock) & Khóa bi quan (Pessimistic Lock) chống Race Condition" | `FleetWallet.php:145` |
| Idempotency 2 lần (ngoài + trong lock) | Comment: "Kiểm tra Idempotency nhanh ngoài lock" / "Kiểm tra lại Idempotency bên trong Transaction" | `FleetWallet.php:149,165` |
| `credit_usage` vs `deduct` | `[CẦN XÁC NHẬN]` — không có comment giải thích tiêu chí `after < 0` | `FleetWallet.php:199` |
| Fallback theo `operator_name` | `[CẦN XÁC NHẬN]` — không có comment | `GateDeductionService.php:129-131` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `refCode` không idempotent | `GATE_OUT_{id}_{random6}` — gọi 2 lần cùng phiên tạo 2 giao dịch trừ tiền. Khác với `OfflineGateSyncService` dùng `GATE_OUT_SESSION_{session_uuid}` (idempotent) | `GateDeductionService.php:81` vs `OfflineGateSyncService.php:286` |
| `Cache::lock` cần driver hỗ trợ | Nếu `CACHE_STORE=file` hoặc `array`, `Cache::lock` không hoạt động đúng → mất lớp 2 | `FleetWallet.php:161`; `[CẦN XÁC NHẬN]` driver production |
| FCM lỗi không rollback | `try/catch` nuốt lỗi push (`:225-227`) — giao dịch vẫn commit, chỉ mất thông báo. Đây là chủ ý (thông báo không phải nghiệp vụ) | `FleetWallet.php:217-228` |
| `status !== 'active'` ném exception | `deduct()` ném `RuntimeException` (`:179`) nhưng `processExitDeduction` đã kiểm `canAfford` (trả `false` khi status khác `active`) nên nhánh này chỉ chạm khi có race | `FleetWallet.php:178-180`; `:129-131` |
| `used_credit` chỉ đọc từ `balance` | Không có cột `used_credit` riêng — nếu ai đó `UPDATE balance` trực tiếp, `used_credit` sai ngay | `FleetWallet.php:118-122` |
| `ISS-11` rò rỉ số dư | `GET /api/v1/public/vetc/wallet-status` trả `balance`, `used_credit`, `available_balance` cho **bất kỳ ai** biết biển số | `PROJECT_STATUS.md:54`; `PublicPaymentLookupController.php:531-536` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test trừ ví | `MobileFleetVetcApiTest`, `VetcPublicPortalTest` | `kiosk_rental/tests/Feature/Api/MobileFleetVetcApiTest.php`, `kiosk_rental/tests/Feature/Portal/VetcPublicPortalTest.php` |
| Test khoá/đồng thời | `TransactionSecurityAndHmacTest` (khoá ví) | `kiosk_rental/tests/Feature/Security/TransactionSecurityAndHmacTest.php` |
| Test luồng ra P0b | `GateExitP0bSafetyTest::test_camera_before_rfid_exit_race_upgrades_camera_only_to_verified_deducts_vetc_and_opens_barrier` | `GateExitP0bSafetyTest.php:180` |
| Test webhook nạp ví | `BankingWebhookTest` | `kiosk_rental/tests/Feature/BankingWebhookTest.php` |
| Số lớp khoá | 4 | `FleetWallet.php:150,161,166,176` |
| Timeout lock | `5s` giữ, `3s` chờ | `FleetWallet.php:161,163` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** `Cache::lock` hoạt động đúng trên driver production (`database`/`redis`). `[CẦN XÁC NHẬN]`
2. **Chưa có test** khoá hành vi `refCode` random gây trừ 2 lần. `[CẦN XÁC NHẬN]` đây là bug hay chủ ý.
3. **Chưa xác nhận** nghiệp vụ khi `Postpaid` vượt hạn mức: hiện **chặn cứng** (`OVER_CREDIT_LIMIT`), nhưng thực tế bến xe có thể cho phép âm tạm thời. `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** `operator_name` là khoá nghiệp vụ ổn định — nếu đổi tên nhà xe, fallback ví gãy. `[CẦN XÁC NHẬN]`
