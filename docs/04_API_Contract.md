# API Contract — Kiosk Rental System & Smart Gate

> **Cập nhật:** 2026-12-22 — đối chiếu `php artisan route:list --json` (**236 route**) và `kiosk_rental/routes/api.php` + `kiosk_rental/routes/web.php`. Khi tài liệu lệch, **routes + controller là nguồn sự thật**; đây là đặc tả hợp đồng hiện hành, không còn là bản nháp MVP 2026-07.
> **Liên quan:** [ARCHITECTURE.md](../ARCHITECTURE.md) · [PROJECT_STATUS.md](../PROJECT_STATUS.md) · [PROJECT_FACTS.md](reports/PROJECT_FACTS.md) · [WIRING.md](WIRING.md) · [wiki](wiki/README.md) · sơ đồ: [docs/architecture/](architecture/).
> **Phase 6 (2026-12-22):** không thêm/đổi route nào (vẫn **236 route**); contract test `kiosk_rental/tests/Feature/Contract/MobileApiContractTest.php` khoá route+method+auth và payload của 4 endpoint mobile chính (`auth/me`, `notifications`, `fleet/topup-orders/{topupCode}`, `fleet/sessions/{id}`) với model Dart.

## 1. Nguyên tắc chung
- REST API trả JSON thống nhất với `success`, `data`, `error` (một số controller chỉ trả `success` + `data`; lỗi validate mặc định Laravel 422 `{message, errors}`).
- **Auth nội bộ / Mobile:** `Authorization: Bearer <token>` — **Laravel Sanctum** (không phải JWT). Các nhóm `auth:sanctum` đi kèm `check.status` + `check.password`; token bị thu hồi khi logout/đổi mật khẩu.
- **Vai trò (4):** `admin`, `staff`, `customer` (merchant), `fleet` — không còn `manager`/`Lãnh đạo`.
- **Public:** chỉ xem sitemap/kiosk/tình trạng chỗ đỗ, gửi yêu cầu thuê, tra cứu tiến độ hồ sơ, chat, đăng nhập.
- Pagination dùng `page` và `pageSize`; filter qua query string; throttle tính theo phút (ví dụ `throttle:60,1`).
- **Gate device:** HMAC-SHA256 — `X-Gate-Timestamp` (unix giây) + `X-Gate-Nonce` (32 hex, dùng một lần) + `X-Gate-Signature: sha256=HMAC(key, "{ts}.{nonce}.{raw_body}")` + `X-Gate-Device-Code`; key theo `GATE_DEVICE_KEYS_JSON[device_code]`, fallback khoá chung; tolerance ≤ 30 giây; nonce replay bị 401 (`Cache::add`). Có bất kỳ header HMAC nào mà sai → **401, không fallback static**. API key tĩnh (`X-Gate-Api-Key`) chỉ còn khi `GATE_DEVICE_ALLOW_STATIC_KEY` bật (mặc định tắt ở production).
- **Ngân hàng:** `BANK_WEBHOOK_AUTH_MODE` = `hmac|secret|either` (mặc định `either`); fail-closed khi thiếu `BANK_WEBHOOK_SECRET`; secret chỉ nhận qua header, không nhận query/body; thiếu `transaction_id` → 422.

## 2. Response format
```json
{
  "success": true,
  "data": {},
  "error": null
}
```
Lỗi nghiệp vụ: `{"success": false, "data": null, "error": {"message": "...", "details": ...}}` hoặc `{"success": false, "message": "..."}` tuỳ controller.

## 3. Public endpoints (không cần đăng nhập)
| Method | Path | Throttle | Mục đích |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/sitemap` | 60/phút | Sơ đồ kiosk, zone, vị trí, trạng thái |
| `GET` | `/api/kiosks`, `/api/kiosks/{id}` | 60/phút | Danh mục / chi tiết kiosk |
| `GET` | `/api/parking-availability` | 60/phút | **Mới (22/12):** thống kê chỗ đỗ theo khu cho sitemap (chỉ tổng hợp, không PII) |
| `POST` | `/api/requests` | 10/phút | Gửi yêu cầu thuê kiosk |
| `GET` | `/api/requests/public/{reference_code}` | 15/phút | Tra cứu công khai tiến độ hồ sơ thuê |
| `POST` | `/api/rental-requests` | 10/phút | Gửi yêu cầu thuê (luồng booking request) |
| `POST` | `/api/rental-requests/verify-card-preview` | 30/phút | Kiểm tra trước ảnh CCCD khi đăng ký thuê |
| `POST` | `/api/portal/chat` | 20/phút | Chatbot hỗ trợ khách hàng trên cổng công khai |
| `POST` | `/api/v1/auth/login` | 20/phút | Đăng nhập Mobile — `email` **hoặc** `phone` + `password` + `device_name?` |
| `POST` | `/api/v1/devices/detach-token` | 30/phút | Gỡ FCM token khi logout/401 (cần đúng token; idempotent, không tiết lộ token có tồn tại hay không) |

### 3.1 `GET /api/parking-availability` (mới 22/12)
Chỉ trả dữ liệu tổng hợp theo khu (whitelist) — **không** biển số, tài xế, ảnh, lịch; cache 60 giây (`ParkingSlotService::getPublicAvailability()`).
```json
{
  "updated_at": "2026-12-22T10:00:00+07:00",
  "updated_at_label": "10:00 22/12/2026",
  "source": "Cổng Camera AI & RFID UHF",
  "note": "Theo ghi nhận cổng vào/ra, không phải cảm biến tại ô.",
  "summary": {"total": 99, "available": 0, "occupied": 0, "maintenance": 0},
  "zones": [{"zone_code": "ZONE_A", "zone_name": "Khu A - Xe khách 45 chỗ & Giường nằm", "total": 18, "available": 0, "occupied": 0, "maintenance": 0}]
}
```
Riêng tư: endpoint công khai, không trả PII; số liệu là ghi nhận từ cổng vào/ra (không phải cảm biến tại từng ô).

## 4. Internal API `/api` (kiosk, hợp đồng, thanh toán, báo cáo, user)
Yêu cầu `auth:sanctum` + `check.status` + `check.password`.

### 4.1 `role:admin,staff`
- `GET /api/requests`, `GET /api/requests/{id}`, `PATCH /api/requests/{id}` — inbox & cập nhật yêu cầu thuê.
- `GET /api/contracts`, `POST /api/contracts`, `GET /api/contracts/{id}` — hợp đồng kiosk và lịch thanh toán.
- `GET /api/payments`, `GET /api/payments/{id}`, `POST /api/payments` — ghi nhận thanh toán (body: `contract_id`, `amount`, `payment_date`, `method`, `receipt_url`).

### 4.2 `role:admin`
- `GET /api/reports/revenue` (from, to, zone, export), `GET /api/reports/occupancy` (from, to, zone).
- `apiResource /api/users` (GET/POST/GET/{user}/PUT/DELETE) — tạo user sinh mật khẩu tạm trong `data.temp_password`, `must_change_password=true`; `DELETE` chỉ khoá mềm (`status=0`); `users.email` và `users.phone` đều unique.
- `GET /api/audit-logs` — lọc theo user, action, target_type, date range.

## 5. Smart Gate IoT (`/api/v1`, `gate.device` HMAC + `throttle:180,1`)
| Method | Path | Mục đích |
| :--- | :--- | :--- |
| `POST` | `/api/v1/camera/event` | Sự kiện ALPR (biển, confidence, ảnh, `event_id`/`event_uuid`, camera_code, gate_type) — dedupe + stale guard |
| `POST` | `/api/v1/camera/lane-state` | Trạng thái làn RA cho auto-close (tắt mặc định): body `camera_code`, `gate_type=out`, `state=occupied\|clear_confirmed`, `observed_at` (numeric) |
| `POST` | `/api/v1/rfid/event` | Sự kiện đọc thẻ RFID (`epc_code`, RSSI, reader_code, gate_type) |
| `POST` | `/api/v1/rfid/heartbeat` | Heartbeat đầu đọc (30 giây) |
| `GET` | `/api/v1/gate/offline-whitelist` | Whitelist cho offline resolver (kèm `data.readers` cho preflight) |
| `POST` | `/api/v1/gate/sync-offline-events` | Đồng bộ FIFO sự kiện offline — trả 200/207/500 theo kết quả từng event; chỉ mark synced cho `data.synced ∪ data.skipped` |

**Hành vi quan trọng (Phase 2):** event cũ hơn `gate.timing.auto_open_max_event_age_seconds` (mặc định 30s) → 409 `rejected_stale`, không auto-open; `event_id` retry → 200 `ignored_duplicate`, không mở barie lần 2; dedupe AI 20s / Camera API 8s / RFID API 10s; fusion ±5s; `mismatch` → HOLD (không cấp lệnh mở); `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` chặn `close`/`lock`.

## 6. Payment webhook & tra cứu thanh toán
- `POST /api/v1/payment/webhook`, `POST /api/v1/webhook/banking-ipn` — cùng handler `PaymentWebhookController@handle`; auth fail-closed như mục 1; throttle 120/phút. Ghi `bank_ipn_events` trước khi phân nhánh; idempotent theo `external_transaction_id`; trả 409 `idempotency_conflict` nếu cùng mã khác nội dung/số tiền.
- `POST /api/v1/payment/simulate-transfer` — `auth:sanctum` + `role:admin` + throttle 20/phút; giả lập webhook phục vụ kiểm thử.
- `GET /api/v1/payment/wallet-status` — `auth:sanctum` + `role:admin,staff,fleet` + throttle 40/phút; poll số dư ví kiểu cũ/đối soát. **Mobile nạp QR 18/12 KHÔNG dùng endpoint này** để xác nhận; dùng `GET /api/v1/fleet/topup-orders/{topupCode}`.

## 7. VETC top-up orders & IPN (18/12)
Tất cả endpoint dưới đây yêu cầu `auth:sanctum` + `check.status` + `check.password` (nhóm URL `/public/vetc/*` chỉ giữ tên legacy, không phải truy cập ẩn danh).

- `GET /api/v1/public/vetc/presets`, `GET /api/v1/public/vetc/lookup?keyword=...` — chỉ đọc, **không trả QR** (`data.topup_qr = null`). Fleet chỉ thấy ví của mình; admin/staff tra cứu theo quyền hiện có.
- `GET /api/v1/fleet/wallets`, `GET /api/v1/fleet/wallets/{id}`, `GET /api/v1/fleet/wallets/{id}/transactions` — ví VETC, chi tiết & lịch sử giao dịch; staff chỉ tra cứu, admin/fleet quản lý (`can_manage_fleet_wallets`), chỉ fleet chủ ví được nạp (`can_topup_fleet_wallets`).
- `POST /api/v1/fleet/wallets/{id}/topup-qr` — body `{ "amount": 100000..100000000 }`. Chỉ fleet sở hữu ví được gọi. Tạo một `wallet_topup_orders` trạng thái `pending`, trả `data` gồm `topup_code`, `status`, `expires_at`, `expires_in_seconds`, `transfer_syntax = "NAP TOPUP_<ULID>"`, `emvco_payload`, `wallet_code`, `operator_name`. Không nhận `plate_number`.
- `POST /api/v1/public/vetc/topup-qr` — body `{ "wallet_code" | "keyword", "amount" }`; chỉ khớp **chính xác** mã ví hoặc biển số đã chuẩn hóa; không nhận `plate_number`; cùng điều kiện chủ ví như trên; admin/staff trả 403.
- `GET /api/v1/fleet/topup-orders/{topupCode}` — chủ ví hoặc admin được xem; fleet khác/staff trả 403. `data.order.status` ∈ `pending|paid|expired|review|cancelled`; `data.order` có `topup_code`, `amount`, `expires_at`, `paid_at`, `wallet_code`; `data.wallet` là tóm tắt ví hiện tại. Server tự chuyển `pending → expired` khi quá `expires_at`.
- Nhánh nạp ví thành công (`order` đúng tiền, còn hạn, ví active) trả `200 action=wallet_topup` kèm `data.topup_code`. Trường hợp không thể tự cộng tiền luôn được nối vào event `review`: `amount_mismatch` / `order_expired` / `wallet_inactive` trả 422; `order_already_paid` (phát sinh giao dịch mới cho đơn đã trả) trả 200 kèm `review_required=true`; mã không tồn tại trả 404 `wallet_not_found`. Các phản hồi đều có `review_required=true` khi cần đối soát.
- Đường tương thích cũ vẫn nhận nội dung `NAP <wallet_code>` hoặc `NAP <biển số chuẩn hóa>` (ví dụ `NAP 75B-012.34`) nhưng phân giải **chính xác**, không dùng `operator_name LIKE`; webhook vẫn ghi inbox và cộng đúng một lần.
- **Duyệt ngoại lệ nạp ví (P1-0.3):** CLI admin `php artisan kiosk:wallet-topup-review --list [--json]`; `--credit=<order id|topup_code|event:<id>|transaction_id> --actor=<email|id admin> [--note=]` ghi có bù một lần + audit; `--reject=<...> --reason=<bắt buộc> --actor=<...>` từ chối & hoàn. Không tự động cộng tiền ngoài đơn/IPN đủ điều kiện.

## 8. Mobile App APIs (`/api/v1`)
### 8.1 Auth & thông báo
- `POST /api/v1/auth/login` (public) → token Sanctum + user + capabilities; `GET /api/v1/auth/me`; `POST /api/v1/auth/logout`; `POST /api/v1/auth/change-password`.
- `GET /api/v1/notifications`, `POST /api/v1/notifications/read-all`, `POST /api/v1/notifications/{id}/read`.
- `POST /api/v1/devices/register-token`.

### 8.2 Fleet (`role:admin,staff,fleet`)
- `GET /api/v1/fleet/wallets`, `GET /api/v1/fleet/wallets/{id}`, `GET /api/v1/fleet/wallets/{id}/transactions`, `POST /api/v1/fleet/wallets/{id}/topup-qr`.
- `GET /api/v1/fleet/topup-orders/{topupCode}` — mobile poll trạng thái đơn nạp (không poll `wallet-status`).
- `GET /api/v1/fleet/vehicles`, `GET /api/v1/fleet/sessions`, `GET /api/v1/fleet/sessions/{id}`, `POST /api/v1/fleet/sessions/{id}/issue` — báo sự cố phiên đỗ.

### 8.3 Staff (`role:admin,staff`)
- `GET /api/v1/staff/kiosks`, `GET /api/v1/staff/recent-records`.
- `GET /api/v1/staff/kiosks/{code}/utility-preview`, `POST /api/v1/staff/utility-bills` (idempotent theo `idempotency_key`, server tính lại chỉ số/tiền, không nhận `fine_amount` tuỳ ý).
- `GET /api/v1/staff/violations/meta`, `POST /api/v1/staff/violations` (staff luôn dùng `catalog.base_fine`; chỉ admin override).
- `GET /api/v1/staff/gate-monitor/live`, `POST /api/v1/staff/gate-monitor/barrier-override` — giám sát & mở barie khẩn (audit).

### 8.4 Merchant (`role:customer,admin`)
- `GET /api/v1/merchant/overview`, `GET /api/v1/merchant/utility-bills`, `POST /api/v1/merchant/utility-bills/{id}/qr`.
- `GET /api/v1/merchant/rent-schedules`, `POST /api/v1/merchant/rent-schedules/{id}/qr`.
- `POST /api/v1/merchant/contracts/{id}/renewal-request`.
- `GET /api/v1/merchant/invoices/{type}/{id}` và `/pdf` (`type` ∈ `utility|rent`).
- `GET /api/v1/merchant/violations`, `POST /api/v1/merchant/violations/{id}/feedback`.

## 9. Admin APIs mới (`/api/v1/admin/*`, Sanctum `role:admin`)
### 9.1 Service fees — `/api/v1/admin/service-fees/*` (19/12, mới bổ sung)
Quản lý hồ sơ biểu giá dịch vụ xe ra vào bến. Tất cả yêu cầu `auth:sanctum` + `check.status` + `check.password` + `role:admin`.
| Method | Path | Body / query | Kết quả |
| :--- | :--- | :--- | :--- |
| `GET` | `/vehicles` | `?q=` (biển số / operator) — tối đa 100 | `data.vehicles[]`: id, plate_number, operator_name, vehicle_type, service_fee_mode, tariff_class, seat_count, truck_weight_tons |
| `PUT` | `/vehicles/{vehicle}` | `service_fee_mode` ∈ `contract\|tariff\|exempt` (bắt buộc); `tariff_class?`; `seat_count?` (1..200); `truck_weight_tons?` (0..100) | `data.vehicle`, `data.quote` (kết quả `ServiceFeeCalculator::quote`); lỗi nghiệp vụ → 422 |
| `POST` | `/vehicles/{vehicle}/monthly-passes` | `valid_from`, `valid_to` (≥ valid_from), `note?` | 201 `data.pass` — ghi nhận xe trung chuyển thu tháng ngoài hệ thống |
| `POST` | `/monthly-passes/{monthlyPass}/revoke` | — | `data.pass` đã thu hồi (`revoked_at`, audit) |

### 9.2 Transport contracts — `/api/v1/admin/transport-contracts/*` (P2, mới bổ sung)
Hợp đồng vận tải định kỳ **tách khỏi** `contracts` kiosk; API-only (chưa có màn hình Blade). `role:admin,staff` được đọc (`GET`), `role:admin` được ghi.

`status` ∈ `draft|active|expired|terminated`; `billing_cycle` ∈ `monthly|yearly|per_trip` (`per_trip` không tự sinh kỳ/không coverage → `contract_manual`). Chỉ `draft` mới activate/đổi kỳ; `terminate` cho `draft|active`; tách xe khỏi hợp đồng chỉ khi `draft`.
| Method | Path | Body / query |
| :--- | :--- | :--- |
| `GET` | `/` | `?status=`, `?billing_cycle=`, `?q=`; kèm `vehicles_count`, `periods_count`, tổng billed/paid |
| `GET` | `/{contract}` | chi tiết hợp đồng, xe, kỳ, thanh toán, coverage từng xe |
| `GET` | `/{contract}/report` | báo cáo kỳ: total billed/paid, periods[] |
| `POST` | `/` | `contract_code` (≤60), `operator_name`, `start_date`, `end_date` (≥ start), `billing_cycle`, `period_amount` (≥0), `note?` |
| `PUT` | `/{contract}` | cập nhật `operator_name`, `start_date`, `end_date`, `billing_cycle`, `period_amount?`, `note?` |
| `POST` | `/{contract}/activate` | kích hoạt (chỉ `draft`); sinh kỳ nếu chưa có |
| `POST` | `/{contract}/terminate` | `reason?` (≤500) |
| `POST` | `/{contract}/vehicles` | `vehicle_id` (bắt buộc), `valid_from?`, `valid_to?` — gắn xe theo khoảng hiệu lực |
| `DELETE` | `/{contract}/vehicles/{link}` | tách xe khỏi hợp đồng |
| `POST` | `/{contract}/periods/generate` | sinh kỳ từ `start_date`/`end_date`/`billing_cycle` |
| `POST` | `/periods/{period}/payments` | `amount` (≥0.01), `method`, `reference` (≤100, unique/idempotent), `note?` |

**Bất biến coverage (fail-closed):** chỉ `contract_covered` khi hợp đồng `active` + xe thuộc `valid_from..valid_to` + ngày dương lịch của giờ xe ra thực tế nằm trong kỳ `paid` + `paid_amount >= amount - 0.009`; nhiều hợp đồng active chồng lấn → `contract_ambiguous`; `per_trip`/thiếu kỳ/pending/partial/overdue/waived → `contract_manual` (chờ trực ban, không fallback thu lượt). Khi `covered`: `parking_fee=0`, `service_fee_status=contract_covered`, `payment_status=exempted`, `payment_method=contract`, snapshot `transport_contract_id`/`transport_contract_period_id`; không tạo QR/không trừ ví.

### 9.3 Nghiệp vụ liên quan (admin web/CLI)
- Admin web `POST /admin/gate-monitor/payment-exceptions/{exception}/resolve`: `decision` ∈ `resolved|dismissed`, `resolution_note` (5..1000 ký tự). Đã xử lý → 409. Chỉ đóng hồ sơ + audit `gate_payment_exception_resolved`; **không** tự hoàn tiền/không mở barie.
- CLI `kiosk:wallet-topup-review` (mục 7).
- Lịch (`routes/console.php`): `dwh:etl-sync` 00:00; `kiosk:backup-db --keep-days=14` 02:00; `kiosk:cleanup-snapshots --days=45` 03:00; `kiosk:daily-audit` 06:00; `kiosk:reconcile-data` 06:10; `parking:reconcile-slots` và `kiosk:expire-topup-orders` mỗi 5 phút (đều `withoutOverlapping`).

## 10. Admin Web routes (Session, không phải JSON API — ghi để đối chiếu hợp đồng UI)
### 10.1 Gate Monitor (`/admin/gate-monitor/*`, `role:admin,staff` trừ khi ghi khác)
| Method | Path | Mục đích |
| :--- | :--- | :--- |
| `GET` | `/`, `/live-data`, `/stream` | Gate Monitor, polling, SSE (`EventSource`) |
| `POST` | `/barrier-override`, `/auto-close`, `/payment/confirm` | Mở barie khẩn (audit), bật/tắt auto-close (mặc định TẮT), xác nhận thu tiền |
| `GET` | `/receipt/{sessionId}`, `POST` | Biên lai |
| `POST` | `/sessions/{sessionId}/correct-plate` | Sửa biển (giữ snapshot) |
| `GET` | `/payment-exceptions?status=open\|resolved\|dismissed` | **Chỉ admin** — danh sách ngoại lệ trả thừa/thu trùng |
| `POST` | `/payment-exceptions/{exception}/resolve` | **Chỉ admin** — `decision` + `resolution_note`, 409 nếu đã xử lý |
| `POST` | `/simulate-event`, `/simulate-transfer`, `/gate-monitor/wallet/topup`, `/wallet/refund` | **Chỉ admin** — công cụ mô phỏng/điều chỉnh ví |

### 10.2 Parking Map (`/admin/parking-map/*`, `role:admin,staff`)
`GET /`, `GET /live-data`, `GET /stream` (SSE), `POST /slots/{slot}/assign`, `POST /slots/{slot}/release`, `PUT /slots/{slot}`.
**Số ô đỗ thực tế: 99** (`ParkingSlotSeeder`: 01–52 `PARK-*`; 53–69 `DRIVER-*` đứng tài; 70–93 `WAIT-*` chờ tài; 94–99 bổ sung theo lịch Excel, chưa có hình học trên sitemap). Không còn là “52 ô”.

## 11. Mã lỗi
- `200/201` thành công; `207` offline sync partial (còn event lỗi); `409` xung đột trạng thái (đã xử lý, stale event, mismatch cần trực ban, idempotency conflict);
- `401` thiếu/sai token, sai HMAC, nonce replay, timestamp lệch >30s; `403` không đủ quyền; `404` không tìm thấy; `413` upload quá lớn; `422` validate/nghiệp vụ; `429` throttle; `500` lỗi hệ thống (offline sync all-failed).

## 12. Ví dụ request tạo yêu cầu
```json
{
  "kiosk_id": 101,
  "contact_info": {"name": "Nguyen Van A", "email": "a@example.com", "phone": "0900000000"},
  "desired_start": "2026-08-01",
  "desired_end": "2027-07-31"
}
```
```json
{"success": true, "data": {"id": 9001, "status": "new", "reference_code": "RQ-20260716-9001"}, "error": null}
```

## 13. Ghi chú OpenAPI
- OpenAPI 3.0; tách schema Kiosk, RentalRequest, Contract, PaymentTransaction, User, AuditLog, ParkingAvailability, ServiceFeeQuote, TransportContract, GatePaymentException.
- Tag riêng cho `public`, `internal`, `gate-device`, `mobile`, `admin-service-fees`, `admin-transport-contracts`; auth scheme `sanctumBearer` + `gateHmac`.
- Trích nguồn route: `logs/checkpoint/p3/ops_api_routes.txt` (sinh từ `php artisan route:list --json`, 2026-12-22).
