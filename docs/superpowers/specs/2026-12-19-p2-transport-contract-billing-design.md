# P2 — Đặc tả thiết kế: Hợp đồng vận tải định kỳ, kỳ thanh toán & công nợ

**Ngày:** 2026-12-19  
**Trạng thái:** ĐÃ CHỐT CHO TRIỂN KHAI TRONG CHƯƠNG TRÌNH GIA CỐ (ruling của chương trình; không phải hợp đồng thật)  
**Plan gốc:** `docs/superpowers/plans/archive/2026-12-19-p2-transport-contract-billing.md`  
**Spec chương trình:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md` (D7)

> Mọi dữ liệu hợp đồng trong tài liệu này là **dữ liệu mẫu mô phỏng** để thiết kế/kiểm thử. Chưa có dữ liệu hợp đồng thật của Bến xe Huế. P2 không thay thế `contracts` (hợp đồng thuê kiosk) và không đồng bộ cơ quan thuế/POS/hóa đơn điện tử.

> **Phạm vi địa điểm:** triển khai hiện tại chỉ tại **Bến xe phía Nam – Bến xe Huế** (một bến, một cặp làn); P2 không thêm `site_id`/đa bến.

## 1. Mục tiêu & phạm vi

P2 thay thế trạng thái `service_fee_mode=contract` luôn trả `contract_manual` bằng miền `TransportContract` gồm hợp đồng, xe thuộc hợp đồng, kỳ thanh toán và thanh toán kỳ. Khi xe ra cổng:

- Có hợp đồng `active`, xe thuộc hợp đồng tại thời điểm ra, có kỳ bao phủ ngày ra và kỳ **đã thanh toán đủ** → `service_fee_status=contract_covered`, không thu theo lượt, không tạo VietQR/không trừ ví, ghi snapshot hợp đồng/kỳ, cho phép tự mở barie RA theo điều kiện hiện có.
- Có hợp đồng nhưng kỳ `pending/partial/overdue/waived`, thiếu kỳ, hợp đồng `per_trip`, hoặc nhiều hợp đồng active chồng lấn → `contract_manual`: chờ trực ban, **không fallback thu theo lượt**, không tạo VietQR, không tự mở, không tạo khoản thu mới.
- Không có hợp đồng active → `contract_manual` (reason giữ tương thích `service_fee_mode_contract`) — **không fallback thu theo lượt**.
- Hợp đồng `draft/expired/terminated` không tạo coverage; `terminate` có hiệu lực ngay tại thời điểm ghi nhận.
- `per_trip` (thu theo chuyến): P2 chấp nhận lưu hợp đồng/giá trị kỳ nhưng **không tự sinh kỳ và không tự coverage**; luôn `contract_manual` với reason riêng. Việc ghi nhận chuyến/đối soát theo chuyến nằm ngoài P2 (chưa có dữ liệu điều hành).

**Ngoài phạm vi:** ngân hàng tự thu định kỳ, hóa đơn điện tử/thuế, POS, đồng bộ cơ quan thuế, thay đổi `contracts`/kỳ thuê kiosk, xử lý chuyến vận tải, hoàn tiền tự động, ghi nhận thực địa.

## 2. Quyết định discovery D2.1–D2.5

| ID | Quyết định (ruling) | Lý do / hệ quả nếu sai |
|---|---|---|
| **D2.1** | Dữ liệu mẫu **mô phỏng**: (1) `HDVT-DEMO-2027-01` — “Nhà xe Mẫu Tháng”, `monthly`, 01/01–30/06/2027, 3.000.000 đ/tháng, 2 xe `75B-90001`, `75B-90002`; kỳ 01–06/2027, kỳ 01 `paid` 3.000.000, kỳ 02 `partial` 1.500.000, kỳ 03 `pending`, kỳ 06 `overdue`; (2) `HDVT-DEMO-2027-02` — “Nhà xe Mẫu Năm”, `yearly`, 01/01–31/12/2027, 24.000.000 đ/năm, 1 xe `75B-90003`, kỳ năm `paid`; (3) `HDVT-DEMO-2027-03` — `per_trip`, 1 xe `75B-90004`, để kiểm tra luôn `contract_manual`. Đây là fixture test/tài liệu, không phải hợp đồng thật; không tự seed vào dữ liệu vận hành. | Có dữ liệu kiểm thử biên mà không bịa hợp đồng doanh nghiệp. Nếu chủ dự án cung cấp mẫu thật, thay fixture, không đổi schema. |
| **D2.2** | Coverage hợp lệ = hợp đồng `active`, khoảng ngày hợp đồng và `valid_from..valid_to` của xe bao phủ **ngày dương lịch** của thời điểm ra (`period_start <= date(exit_time) <= period_end`), kỳ có `status='paid'` **và** `paid_amount >= amount - 0.009`. `partial`, `pending`, `overdue`, `waived`, thiếu kỳ, nhiều hợp đồng active cùng bao phủ → không covered → `contract_manual`. Không fallback thu lượt. | Chặt, fail-closed; tránh thu tiền hai lần. Nếu chủ dự án muốn `waived` được đi hoặc cho phép ân hạn, đó là thay đổi chính sách cần ruling mới. |
| **D2.3** | Khi covered: `parking_fee=0`, `service_fee_status=contract_covered`, `payment_status=exempted`, `payment_method=contract`, `paid_at=now()`, ghi snapshot `transport_contract_id`, `transport_contract_period_id` trên phiên. Không tạo QR/không trừ ví/không tạo payment cho kỳ. | Phản ánh đúng “đã trả theo kỳ”, tách khỏi miễn phí `exempt` và khỏi thu theo lượt; hóa đơn hiển thị căn cứ hợp đồng. |
| **D2.4** | Phân quyền: `admin` tạo/sửa/activate/terminate/gắn–tách xe/sinh kỳ/ghi nhận thanh toán; `admin` + `staff` xem danh sách, chi tiết, kỳ, công nợ, báo cáo lượt; `customer`/`fleet` không truy cập API quản trị hợp đồng vận tải. | Tách nhiệm vụ thu tiền kỳ (admin) khỏi theo dõi công nợ (staff). Ghi audit mọi thao tác ghi. |
| **D2.5** | P2 chỉ gồm hợp đồng vận tải định kỳ + ghi nhận thanh toán thủ công có reference + báo cáo công nợ/số lượt. Không ngân hàng tự động, không hóa đơn điện tử/thuế, không POS, không đồng bộ cơ quan thuế, không thay đổi hợp đồng kiosk. | Giữ phạm vi bảo vệ; các phần trên là hướng phát triển. |

## 3. Mô hình dữ liệu

### 3.1. `transport_contracts`

| Cột | Kiểu | Ràng buộc / ghi chú |
|---|---|---|
| `id` | bigint PK | |
| `contract_code` | string(60) | unique; chuẩn hóa trim/uppercase; mã nghiệp vụ do admin nhập |
| `operator_name` | string(255) | bắt buộc |
| `start_date`, `end_date` | date | `end_date >= start_date` |
| `billing_cycle` | string(20) | `monthly|yearly|per_trip` |
| `period_amount` | decimal(15,2) | bắt buộc >= 0; số tiền mỗi kỳ (tháng/năm) hoặc đơn giá tham chiếu cho per_trip |
| `status` | string(20) | default `draft`; `draft|active|expired|terminated` |
| `note` | text nullable | |
| `created_by`, `updated_by` | FK users nullable nullOnDelete | audit người tạo/cập nhật |
| timestamps | | index `(status, start_date, end_date)`; index `operator_name` |

### 3.2. `transport_contract_vehicles`

`id`, `transport_contract_id` FK cascade, `vehicle_id` FK cascade, `valid_from` date, `valid_to` date nullable, timestamps.  
Unique `(transport_contract_id, vehicle_id, valid_from)`. Index `(vehicle_id, valid_from, valid_to)`. `valid_to=null` hiểu là đến hết hợp đồng/không giới hạn; P2 luôn ghi tường minh `valid_to` (mặc định = `end_date`) để kiểm tra chồng lấn đơn giản. Khi gắn xe: `start_date <= valid_from <= valid_to <= end_date`.

### 3.3. `transport_contract_periods`

`id`, `transport_contract_id` FK cascade, `period_start` date, `period_end` date, `amount` decimal(15,2), `due_date` date, `paid_amount` decimal(15,2) default 0, `status` string(20) default `pending` (`pending|partial|paid|overdue|waived`), `paid_at` timestamp nullable, `note` text nullable, timestamps.  
Unique `(transport_contract_id, period_start)`; index `(transport_contract_id, status, period_start)`; check `period_end >= period_start`.

### 3.4. `transport_contract_payments`

`id`, `transport_contract_period_id` FK cascade, `amount` decimal(15,2), `method` string(20) (`cash|vietqr|other`), `reference` string(100) unique, `paid_at` timestamp, `recorded_by` FK users nullable nullOnDelete, `note` text nullable, timestamps. `reference` là khóa idempotent; cùng reference trả bản ghi cũ, không cộng tiền lần hai; reference thuộc kỳ khác → conflict.

### 3.5. Snapshot trên `vehicle_entries_exits`

Thêm `transport_contract_id` nullable FK `transport_contracts` nullOnDelete + `transport_contract_period_id` nullable FK `transport_contract_periods` nullOnDelete; index từng cột. Không xóa snapshot khi hợp đồng kết thúc (nullOnDelete chỉ khi xóa cứng bản ghi gốc, ngoài luồng thông thường). Migration rollback: drop FK/index/cột, rồi drop 4 bảng theo thứ tự con→cha.

## 4. Thuật toán & dịch vụ

### 4.1. `TransportContractService` (App\Services)

- `createContract(array $data, ?User $actor=null): TransportContract` — validate; transaction; chuẩn hóa mã; audit `transport_contract_created`; status `draft`.
- `updateContract(TransportContract $contract, array $data, ?User $actor=null): TransportContract` — chỉ cho sửa khi chưa có kỳ/thanh toán nếu đổi `start_date/end_date/billing_cycle/period_amount`; đổi `operator_name/note` được phép; audit `transport_contract_updated`.
- `activate(TransportContract $contract, ?User $actor=null): TransportContract` — lock; chỉ từ `draft`; phải có >=1 xe; kiểm tra chồng lấn với hợp đồng `active` khác; nếu chưa có kỳ thì `generatePeriods` trong cùng transaction; chuyển `active`; audit `transport_contract_activated`.
- `terminate(TransportContract $contract, ?string $reason=null, ?User $actor=null): TransportContract` — lock; `active|draft` → `terminated`; audit `transport_contract_terminated`.
- `attachVehicle(TransportContract $contract, int|Vehicle $vehicle, ?string $validFrom=null, ?string $validTo=null, ?User $actor=null): TransportContractVehicle` — lock; kiểm tra ngày trong hợp đồng; chặn chồng lấn với liên kết của hợp đồng `draft|active` khác (và cùng hợp đồng); audit `transport_contract_vehicle_attached`.
- `detachVehicle(TransportContract $contract, int $linkId, ?User $actor=null): void` — lock; chỉ khi hợp đồng `draft`; audit `transport_contract_vehicle_detached`. Hợp đồng đang active không cho tách để tránh đổi coverage giữa kỳ.
- `generatePeriods(TransportContract $contract): int` — transaction + lock; `per_trip` trả 0 (không tự sinh); `monthly`/`yearly` sinh các kỳ nối tiếp không chồng lấn từ `start_date` đến `end_date`; kỳ cuối cắt tại `end_date`; `period_start` kỳ sau = `period_end` kỳ trước + 1 ngày; `due_date = period_start`; `amount = period_amount` (không prorate trong P2); bỏ qua kỳ đã tồn tại; trả số kỳ tạo mới; audit nếu >0.
- `recordPeriodPayment(int $periodId, float $amount, string $method='cash', string $reference, ?User $actor=null, ?string $note=null): TransportContractPayment` — validate amount>0, method hợp lệ, reference khác rỗng; transaction + `lockForUpdate` kỳ; nếu reference đã tồn tại cùng kỳ → trả bản ghi cũ (idempotent); khác kỳ → `DomainException`; kỳ `waived` hoặc đã trả đủ → `DomainException`; `applied = min(amount, outstanding)`; `paid_amount += applied`; `status = applied >= outstanding ? paid : partial`; set `paid_at` khi paid; lưu payment với `amount` nhận thực tế, phần vượt ghi vào note (không tự hoàn); audit `transport_contract_payment_recorded` (contract_id, period_id, amount, applied, excess, method, reference, note, actor).
- `resolveCoverage(Vehicle $vehicle, CarbonInterface $at): array` — trả `{status: covered|not_covered|no_contract, contract?: ?TransportContract, period?: ?TransportContractPeriod, reason: string}`.
  - Tìm liên kết xe còn hiệu lực tại ngày `$at->toDateString()`, thuộc hợp đồng `active` và ngày hợp đồng bao phủ.
  - Không có → `no_contract` / `service_fee_mode_contract` (giữ tương thích test cũ).
  - >1 hợp đồng active bao phủ → fail-closed `not_covered` / `contract_ambiguous`.
  - Một hợp đồng: `per_trip` → `not_covered` / `contract_per_trip_manual`; không có kỳ → `not_covered` / `contract_no_period`; kỳ không `paid` hoặc `paid_amount` thiếu → `not_covered` / `contract_period_{status}` hoặc `contract_period_insufficient`; đủ → `covered` / `paid_period`.

### 4.2. Tích hợp `ServiceFeeCalculator`

- `quote()` nhánh `MODE_CONTRACT`: gọi `resolveCoverage($vehicle, $at ?? now())`.
  - `covered` → `status=contract_covered`, `amount=0.0`, `payment_method='contract'`, `reason='paid_period'`, snapshot kèm `transport_contract_id`, `transport_contract_period_id`.
  - còn lại → `status=contract_manual`, `amount=0.0`, `payment_method=null`, `reason=<reason>` (<=60 ký tự), kèm contract/period nếu xác định được.
- `quote()` trả thêm key `transport_contract_id`, `transport_contract_period_id` (null cho tariff/exempt/error); giữ nguyên các key cũ.
- `applyQuoteToSession()` ghi thêm 2 cột snapshot; với status khác contract thì ghi null.
- Thêm constants `STATUS_*` trong `ServiceFeeCalculator`; giữ string cũ để tương thích.

### 4.3. Xử lý tại luồng cổng

- `CameraEventProcessor`, `RfidEventProcessor`: sau khi `applyQuoteToSession`, trong transaction khóa phiên:
  - `contract_covered` + không mismatch → cập nhật `payment_status=exempted`, `payment_method=contract`, `paid_at=now()`, `shouldOpenBarrier=true`; **không** đi nhánh `exempt`/trừ ví; release slot + barrier idempotent như hiện có.
  - `contract_manual`/`error` → giữ pending, không mở, không trừ ví (đã có guard P0); không tạo VietQR (fee=0).
- `OfflineGateSyncService`: `contract_covered` → ghi `payment_status=exempted`, `payment_method=contract`, `paid_at=now()`, không trừ ví/không tạo QR; `contract_manual` giữ pending.
- `GateDeductionService::processExitDeduction`: `contract_covered` → đánh dấu exempted/contract + release + mở barie theo idempotency hiện có, trả `success=true, code=CONTRACT_COVERED`; không rơi vào free-pass `exempt`; `contract_manual`/`error` vẫn `SERVICE_FEE_MANUAL_REVIEW` (P0). Cờ tắt giữ legacy.
- `GateMonitorService::getLaneData`: không tạo VietQR cho `contract_manual`/`contract_covered` (fee=0 đã đủ; thêm điều kiện phòng thủ theo status); thêm field `service_fee_status`, `transport_contract_id`, `transport_contract_code`, `transport_contract_period_id`, `contract_label` (ví dụ “Hợp đồng còn hạn – đã thanh toán kỳ”, “Hợp đồng – kỳ chưa thanh toán”, null). Không đổi key cũ.
- `GateReceiptService`: `payment_method=contract` → nhãn “Hợp đồng vận tải định kỳ (đã thanh toán kỳ)”; trả `transport_contract_code`, `transport_contract_period_id`, `transport_contract_id`; eager load `transportContract`.
- `GateMonitorController::confirmPayment`: P0 đã chặn `contract_manual/error` (422) và `contract_covered` sẽ có `payment_status=exempted` nên không đi nhánh confirm mới; không thay đổi thêm.

## 5. API quản trị tối thiểu (JSON, Sanctum)

Prefix `/api/v1/admin/transport-contracts`, trong nhóm `auth:sanctum, check.status, check.password`:

| Method + path | Role | Chức năng |
|---|---|---|
| `GET /` | admin,staff | Danh sách hợp đồng (filter `status`, `q`, `billing_cycle`), kèm số xe/kỳ/công nợ |
| `GET /{contract}` | admin,staff | Chi tiết + xe + kỳ + thanh toán + coverage hiện tại của từng xe (read-only) |
| `GET /{contract}/report` | admin,staff | Báo cáo: tổng phải thu, đã thu, công nợ, số lượt qua cổng theo kỳ/hợp đồng, trạng thái kỳ |
| `POST /` | admin | Tạo hợp đồng (`draft`) |
| `PUT /{contract}` | admin | Sửa thông tin cho phép |
| `POST /{contract}/activate` | admin | Kích hoạt + sinh kỳ nếu chưa có |
| `POST /{contract}/terminate` | admin | Kết thúc hợp đồng (`reason`) |
| `POST /{contract}/vehicles` | admin | Gắn xe (`vehicle_id`, `valid_from?`, `valid_to?`) |
| `DELETE /{contract}/vehicles/{link}` | admin | Tách xe khi còn `draft` |
| `POST /{contract}/periods/generate` | admin | Sinh kỳ (idempotent) |
| `POST /periods/{period}/payments` | admin | Ghi nhận thanh toán (`amount`, `method`, `reference`, `note?`) |

Response dùng `{success:true,data:...}`; lỗi nghiệp vụ `DomainException` → 422 `{success:false,message}`; validation → 422; thiếu quyền → 403. Không làm UI Blade trong P2 nếu thời gian không cho phép; ghi rõ giới hạn “API-only, chưa có màn hình quản trị” trong báo cáo/ARCHITECTURE. (Ưu tiên hoàn tất API + test + tích hợp cổng trước.)

## 6. Ma trận kiểm thử bắt buộc

1. **Schema/model:** bảng/cột/index/unique/FK; casts; quan hệ `Vehicle::transportContracts()`, `TransportContract::vehicles()/periods()`, period `outstandingAmount()`; migration rollback chạy được.
2. **Service:** tạo/validate mã trùng; sửa; activate cần xe; attach/detach; overlap cùng/khác hợp đồng; generate monthly/yearly không trùng kỳ, kỳ cuối cắt đúng end_date, per_trip trả 0; coverage boundary `period_start 00:00:00`, `period_end 23:59:59`, trước/sau 1 giây; paid/partial/overdue/waived/no period/no active/terminated/expired; nhiều hợp đồng (active chồng lấn → fail-closed; active + expired → chọn active); record payment partial→paid, idempotent reference, reference khác kỳ, trả thừa, kỳ đã đủ; audit.
3. **Integration:** camera exit + RFID exit với kỳ paid → tự mở barie, `payment_status=exempted`, `payment_method=contract`, `parking_fee=0`, `service_fee_status=contract_covered`, snapshot contract/period đúng, không trừ ví, không tạo VietQR; kỳ chưa trả/không có kỳ → pending, không mở; legacy khi cờ tắt giữ nguyên; GateMonitor payload/receipt hiển thị căn cứ; offline sync.
4. **Admin API/RBAC:** admin CRUD/lifecycle/payment/report; staff xem được, ghi 403; customer/fleet 403; validation 422; audit.
5. **Regression:** toàn bộ backend cũ, đặc biệt `ServiceFeeCalculatorTest`, `ServiceFeeStateConsistencyTest`, `GatePaymentExceptionTest`, `CameraEventApiTest`, `RfidEventApiTest`, `OfflineGateResilienceTest`, `GateMonitorTest`, `PackageEGateSafetyTest`. Cờ tắt legacy phải xanh; default contract mode không active vẫn `contract_manual` reason cũ.

## 7. Rủi ro & giới hạn

- Coverage theo **ngày dương lịch** (không theo giờ): hết ngày `period_end` vẫn covered tới 23:59:59; sang ngày kế tiếp cần kỳ mới. Chủ dự án cần xác nhận nếu muốn cắt theo giờ.
- `per_trip` luôn chờ trực ban; không tự thu theo chuyến.
- Không prorate kỳ lẻ; khuyến nghị hợp đồng bắt đầu/kết thúc đúng biên kỳ. Nếu dữ liệu thật lệch biên, admin điều chỉnh amount kỳ thủ công hoặc bổ sung spec proration sau.
- Không có UI quản trị (nếu API-only) — người vận hành cần công cụ HTTP/Postman hoặc bổ sung UI ở đợt sau.
- Chưa có dữ liệu hợp đồng thật; mọi số tiền/kỳ chỉ là mô phỏng; chưa thực địa.
- Hợp đồng trùng lặp được chặn ở tầng service + index; DB không có exclusion constraint (MySQL/SQLite) — cần transaction lock; nếu bypass service có thể sinh chồng lấn.
- P0: `confirmPayment` chặn mọi `contract_manual/error`; với `contract_covered`, phiên đã `exempted` nên không cần confirm tay. Nếu trực ban cần mở khẩn cấp, dùng `barrier-override` có audit.
