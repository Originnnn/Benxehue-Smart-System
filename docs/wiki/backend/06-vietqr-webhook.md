# Backend 06 — VietQR & Webhook ngân hàng (VietQR & Bank Webhook)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Hai chiều của cùng một cơ chế thanh toán:

- **Chiều ra:** sinh mã QR động (ảnh + payload EMVCo) để tài xế quét trả cước.
- **Chiều vào:** nhận IPN/webhook từ ngân hàng, đối chiếu nội dung chuyển khoản, gạch nợ và mở barie.

Thiếu chiều ra: không có cách thu tiền. Thiếu chiều vào: thu tiền nhưng hệ thống không biết → barie không mở.

---

## 2. Cơ chế

### 2.1 Sinh QR — `VietQrGenerator`

`kiosk_rental/app/Services/VietQrGenerator.php`:

**Cấu hình tài khoản** (`:13-20`, đọc từ `kiosk_rental/config/bank.php:13-20`):

| Tham số | Giá trị mặc định |
| :--- | :--- |
| `bank.id` | `VCB` |
| `bank.bin` | `970436` |
| `bank.account_no` | `9911167799` |
| `bank.account_name` | `CONG TY CO PHAN BEN XE HUE` |

**Cú pháp chuyển khoản** — 2 loại:

| Hàm | Cú pháp | Dòng |
| :--- | :--- | :--- |
| `generate()` (cước lượt xe) | `BXH {PLATE} S{sessionId}` | `:34` |
| `generateForBill()` (hóa đơn kiosk) | `BXH DN [{kioskCode} ]{referenceCode}` | `:74` |

**Đầu ra** (`:52-65`): `bank_id`, `bank_bin`, `bank_name`, `account_no`, `account_name`, `amount`, `amount_formatted`, `transfer_syntax`, `qr_image_url`, `emvco_payload`, `plate_number`, `session_id`.

**Ảnh QR** (`:41`): `https://img.vietqr.io/image/{bankId}-{accountNo}-compact2.png?amount=…&addInfo=…&accountName=…` — phụ thuộc dịch vụ ngoài `img.vietqr.io`.

**Payload EMVCo** (`:108-149`): TLV với Tag 38 (Napas 247: GUID `A000000727`, beneficiary BIN+account, service `QRIBFTTA`), Tag 53 = `704` (VND), Tag 58 = `VN`, Tag 59 = merchant name (≤25 ký tự), Tag 60 = `HUE`, Tag 62 = nội dung. CRC-16/CCITT-FALSE poly `0x1021`, init `0xFFFF` (`:163-180`).

### 2.2 Nhận webhook — `PaymentWebhookController::handle()`

`kiosk_rental/app/Http/Controllers/Api/PaymentWebhookController.php:29-137`:

**Xác thực** (`:32-84`):

| Bước | Hành vi | Dòng |
| :--- | :--- | :--- |
| Secret rỗng | `401` fail-closed | `:33-39` |
| HMAC | `hash_hmac('sha256', rawBody, secret)`, so `hash_equals` | `:46-54` |
| Secret tĩnh | Header `X-Webhook-Secret` / `X-API-KEY` / `Authorization` (bỏ `Bearer `) | `:57-64` |
| Chế độ | `bank.webhook_auth_mode` ∈ `hmac` / `secret` / `either` | `:66-72` |
| Mode lạ | Log error + fail-closed | `:74-76` |

**Trích xuất** (`:87-93`): đọc theo danh sách field ưu tiên trong `config/bank.php:31-35` — `content`, `amount`, `transaction_id`.

**Validate** (`:95-122`): thiếu `transaction_id` → `422`; `content` rỗng → `422`; `amount <= 0` → `422`.

**Ba luồng nghiệp vụ** (`:124-136`):

| Luồng | Nhận diện | Handler | Dòng |
| :--- | :--- | :--- | :--- |
| A — Nạp ví VETC | `NAP <plate>` hoặc `NAP <wallet_code>` | `handleWalletTopup()` | `:126-128` |
| B — Hóa đơn/tiền thuê | `BXH DN [kiosk] <ref>` | `handleMerchantBillOrRentPayment()` | `:131-133` |
| C — Cước lượt xe | `BXH <plate> S<id>` | `handlePassagePayment()` | `:136` |

### 2.3 Luồng A — nạp ví

`handleWalletTopup()` (`:354-420`):

1. Idempotency: `WalletTransaction::where('reference_code', $transactionId)->first()` → trả `idempotent_duplicate` (`:357-371`).
2. `resolveWallet($targetToken)` — 3 tầng: `wallet_code` → `plate_normalized` → `operator_name LIKE` (`:458`).
3. Ví không active → `422` (`:386-391`).
4. Phân loại: `isPostpaid() && balance < 0` → `credit_settlement`, ngược lại `auto_topup` (`:394-396`).
5. `$wallet->topup($amount, $desc, $transactionId, $txnType)` (`:403`).

### 2.4 Luồng B — hóa đơn / tiền thuê

`handleMerchantBillOrRentPayment()` (`:158-…`):

- Idempotency: `Cache::has("vietqr_ipn_dn:{$transactionId}")` (`:160-167`).
- Nhánh kỳ tiền thuê: regex `^(.+)-K(\d+)$` → `ContractPaymentSchedule::lockForUpdate()` (`:170-174`).
- Nhánh hóa đơn điện nước: `UtilityBill` (theo `codebase-map.md` backend).

### 2.5 Luồng C — cước lượt xe

`handlePassagePayment()` (`:464-…`):

- Regex 1: `/(?:BXH|TT|PAY|GATE)\s+([A-Z0-9\-.]+)\s+S([0-9]+)/i` → có `sessionId` (`:469-471`).
- Regex 2: `/(?:BXH|TT|PAY|GATE)\s+([A-Z0-9\-.]+)/i` → chỉ có biển (`:472-474`).
- `parking_fee <= 0` → `409` (`:556-568`).
- `amount < expectedFee` → `400` (`:570-581`).
- Thành công: cập nhật `payment_status='paid'`, `payment_method='vietqr'` (`:584-589`), rồi `Cache::add("barrier_opened:{uuid}")` + `DB::afterCommit(triggerAutoOpen('out'))` (`:591-603`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Dùng `img.vietqr.io` thay vì tự render QR | `[CẦN XÁC NHẬN]` — không có comment/ADR | `VietQrGenerator.php:41` |
| Sinh cả ảnh URL **và** payload EMVCo | Comment: "Chuỗi Payload chuẩn EMVCo QRCode Quốc tế" — để dùng offline/không phụ thuộc mạng | `VietQrGenerator.php:43` |
| 3 chế độ auth webhook | Comment: "Không viết cứng trong Controller để dễ khớp cấu trúc từng ngân hàng/cổng IPN" | `config/bank.php:27-29` |
| Fail-closed khi secret rỗng | Comment: "Rejected: BANK_WEBHOOK_SECRET is not configured" | `PaymentWebhookController.php:33-39` |
| `DB::afterCommit` cho barie | `[CẦN XÁC NHẬN]` — không có comment, nhưng tránh mở barie khi transaction rollback | `PaymentWebhookController.php:593` |
| Idempotency bằng `Cache` ở luồng B nhưng bằng DB ở luồng A | `[CẦN XÁC NHẬN]` — không nhất quán, không có tài liệu | `:160` vs `:357` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Phụ thuộc dịch vụ ngoài | `img.vietqr.io` chết → QR không hiển thị. Payload EMVCo vẫn dùng được nhưng UI hiện tại dùng `qr_image_url` | `VietQrGenerator.php:41` |
| Idempotency luồng B dùng `Cache` | Nếu cache bị flush (deploy, `cache:clear`) → webhook replay gạch nợ 2 lần. Luồng A dùng DB nên an toàn hơn | `PaymentWebhookController.php:160-167` |
| `resolveWallet` LIKE cuối | `operator_name LIKE "%token%"` có thể khớp nhầm nhà xe khác nếu token ngắn | `PaymentWebhookController.php:458` |
| Nội dung chuyển khoản bị ngân hàng cắt | Ngân hàng giới hạn ~100 ký tự; cú pháp `BXH {PLATE} S{id}` an toàn nhưng nếu thêm tiền tố có thể vượt | `[CẦN XÁC NHẬN]` |
| `amount < expectedFee` chặn cứng | Chuyển thiếu 1 đồng → `400`, không ghi nhận công nợ một phần | `PaymentWebhookController.php:570-581` |
| Chuyển thừa không xử lý | `amount > expectedFee` được chấp nhận nhưng **không** hoàn/không ghi credit thừa | `[CẦN XÁC NHẬN]` |
| Hai tài khoản ngân hàng khác nhau trong tài liệu | `config/bank.php:17` = `9911167799` (Vietcombank); `PROJECT_STATUS.md:106-116` (mục 10) hỏi "which bank account" — có dấu hiệu tài liệu khác ghi VietinBank `115000020521` | `config/bank.php:17`; `PROJECT_STATUS.md:106-116` (mục 10) |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test webhook | `BankingWebhookTest` | `kiosk_rental/tests/Feature/BankingWebhookTest.php` |
| Test bảo mật webhook | `TransactionSecurityAndHmacTest` | `kiosk_rental/tests/Feature/Security/TransactionSecurityAndHmacTest.php` |
| Test VietQR | `VietQrPaymentTest` | `kiosk_rental/tests/Feature/VietQrPaymentTest.php` |
| Rate limit webhook | `throttle:120,1` | `routes/api.php:84-85` |
| Số luồng nghiệp vụ | 3 (A/B/C) | `PaymentWebhookController.php:124-136` |
| Số chế độ auth | 3 (`hmac`/`secret`/`either`) | `config/bank.php:20` |
| CRC | CRC-16/CCITT-FALSE, poly `0x1021`, init `0xFFFF` | `VietQrGenerator.php:163-180` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** với ngân hàng thật — toàn bộ test dùng payload giả lập. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** tài khoản nhận tiền chính thức: `9911167799` (VCB) hay `115000020521` (VietinBank). `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** ngân hàng nào sẽ gửi IPN và cấu trúc JSON thực tế ra sao. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho trường hợp chuyển thừa tiền. `[CẦN XÁC NHẬN]` chính sách xử lý.
5. **Chưa xác nhận** `img.vietqr.io` có SLA cam kết hay không. `[CẦN XÁC NHẬN]`
