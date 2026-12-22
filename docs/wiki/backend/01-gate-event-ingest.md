# Backend 01 — Thu nhận sự kiện cổng (Gate Event Ingest)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Hai endpoint duy nhất để thiết bị ngoài (AI Service, RFID bridge) đẩy sự kiện vào hệ thống:

- `POST /api/v1/camera/event` — biển số do ALPR đọc.
- `POST /api/v1/rfid/event` — EPC do đầu đọc UHF đọc.

Thiếu tầng này thì mọi thứ phía sau (dung hợp, tính phí, mở barie, VietQR) không có dữ liệu vào. Đây là **biên tin cậy duy nhất** giữa phần cứng và CSDL nghiệp vụ.

---

## 2. Cơ chế

### 2.1 Định tuyến

`kiosk_rental/routes/api.php:77-82`:

```php
Route::prefix('v1')->group(function () {
    Route::middleware(['gate.device', 'throttle:180,1'])->group(function () {
        Route::post('/rfid/event', [RfidGateController::class, 'handleEvent']);
        Route::post('/camera/event', [CameraGateController::class, 'handleEvent']);
        Route::get('/gate/offline-whitelist', [GateOfflineSyncController::class, 'getWhitelist']);
        Route::post('/gate/sync-offline-events', [GateOfflineSyncController::class, 'syncEvents']);
    });
});
```

Giới hạn `180 request/phút` cho mỗi nhóm (`api.php:78`).

### 2.2 Xác thực thiết bị — `VerifyGateDevice`

Alias `gate.device` khai trong `bootstrap/app.php` (theo `codebase-map.md` backend mục 1). Logic tại `kiosk_rental/app/Http/Middleware/VerifyGateDevice.php`:

| Bước | Hành vi | Dòng |
| :--- | :--- | :--- |
| Tắt auth | `gate.device_auth.enabled=false` → cho qua ngay | `:17-19` |
| Lấy `device_code` | `camera_code` → `reader_code` → header `X-Gate-Device-Code` | `:21-26` |
| Chọn secret | `GATE_DEVICE_KEYS_JSON[device_code]` trước, fallback `GATE_DEVICE_API_KEY` | `:28-31` |
| Fail-closed | Secret rỗng → log error + `401` | `:33-36` |
| HMAC | `X-Gate-Signature` + `X-Gate-Timestamp`, cửa sổ `±300s`, ký `"{ts}.{rawBody}"` | `:39-55` |
| API key tĩnh | `X-Gate-Api-Key` hoặc `Authorization: Bearer` | `:57-65` |
| Từ chối | Log warning + `401` JSON | `:67-83` |

Cấu hình: `kiosk_rental/config/gate.php:29-34` (`enabled` mặc định `true`, `timestamp_tolerance_seconds` mặc định `300`).

### 2.3 Validate payload

`CameraEventRequest` (`kiosk_rental/app/Http/Requests/CameraEventRequest.php:20-38`):

| Trường | Rule |
| :--- | :--- |
| `camera_code` | `required, string, max:50` |
| `gate_type` | `required, in:in,out` |
| `detected_plate` | `required, string, max:20` |
| `plate_color` | `nullable, in:yellow,white,blue,red` |
| `vehicle_type` | `nullable, in:minibus_16,coach_29,bus_45,sleeper_bus,car,truck` |
| `confidence` | `nullable, numeric, between:0,1` |
| `snapshot_path`, `plate_crop_path` | `nullable, string, max:255` |
| `tailgating`, `tailgating_target_id` | `nullable, boolean` / `integer, min:0` |

`RfidEventRequest` (`kiosk_rental/app/Http/Requests/RfidEventRequest.php:20-30`):

| Trường | Rule |
| :--- | :--- |
| `reader_code` | `required, string, max:50` |
| `gate_type` | `required, in:in,out` |
| `epc_code` | `required, string, max:64, regex:/^[0-9A-Fa-f]{4,64}$/` |
| `antenna_id` | `nullable, integer` |
| `rssi` | `nullable, numeric, between:-120,0` |
| `timestamp` | `nullable, date` |

### 2.4 Controller → Processor

`CameraGateController::handleEvent()` (`kiosk_rental/app/Http/Controllers/Api/CameraGateController.php:26-52`):

- Gọi `$this->processor->process($request->validated())` (`:29`).
- `is_duplicate` → `200` với `action: ignored_duplicate` (`:31-38`).
- Bình thường → `201` với `action: recorded` (`:40-45`).
- `Throwable` → `500` kèm message (`:46-51`).

`RfidGateController::handleEvent()` (`kiosk_rental/app/Http/Controllers/Api/RfidGateController.php:26-52`) có thêm nhánh `ignored_weak_signal` (`:31-36`).

### 2.5 Nhận / trả

**Nhận:** JSON body (xem 2.3) + header xác thực.
**Trả:** `{status, action, message, data}` — `data` là kết quả `process()` gồm `event_uuid`, `session_uuid`, `fusion_status`, `decision`, `allow_gate_open`, `vehicle` (rút gọn).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| HMAC-SHA256 + timestamp thay vì chỉ API key | Chống replay attack trong cửa sổ 300s | `VerifyGateDevice.php:38-55` (comment "chống Replay Attack") |
| Fail-closed khi thiếu secret | Tránh cấu hình sai biến thành "mở toang" | `VerifyGateDevice.php:33-36`; `codebase-map.md` backend mục 3 |
| `throttle:180,1` | `[CẦN XÁC NHẬN]` — không có tài liệu giải thích con số 180 | `api.php:78` |
| Tách `CameraEventRequest` / `RfidEventRequest` | `[CẦN XÁC NHẬN]` — `codebase-map.md` chỉ ghi nhận "các controller khác validate inline", không nêu lý do | `codebase-map.md` backend mục 1 |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 2 | Bridge chạy tay không nạp `.env` → `GATE_DEVICE_API_KEY` rỗng → `VerifyGateDevice` trả `401` cho mọi sự kiện | `known-pitfalls.md` (edge) |
| Simulator thiếu HMAC | `simulators/rfid_simulator.py`, `load_test_gate_api.py`, `scripts/test_webcam_alpr.py` **không** gửi header xác thực → phải tắt `GATE_DEVICE_AUTH_ENABLED=false` khi test local | `codebase-map.md` (edge) mục "Code-Verified Watchouts" |
| `reader_code` lệch seeder | Bridge mặc định `READER_IN_01`/`READER_OUT_01` nhưng seeder dùng `RFID_IN_01`/`RFID_OUT_01` → tạo reader "ma" | `known-pitfalls.md` (edge) PITFALL-EDGE-03 lỗi 1 |
| `4xx` không được đệm offline | AI Service chỉ đệm khi `>=500` hoặc mất kết nối; `4xx` (vd `401`) bị **mất sự kiện** | `alpr_pipeline.py:1013-1021` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test Camera API | `CameraEventApiTest` — **20** test method (đếm `public function test_`) | `kiosk_rental/tests/Feature/CameraEventApiTest.php` |
| Test RFID API | `RfidEventApiTest` — **13** test method | `kiosk_rental/tests/Feature/RfidEventApiTest.php` |
| Test bảo mật HMAC | `TransactionSecurityAndHmacTest`, `P0HardeningRegressionTest` | `kiosk_rental/tests/Feature/Security/TransactionSecurityAndHmacTest.php`, `kiosk_rental/tests/Feature/Security/P0HardeningRegressionTest.php` |
| Tổng backend | `382/382 passed`, `1,960 assertions` | `PROJECT_STATUS.md:19` |

---

## 6. Giới hạn

1. **Chưa có test thực địa** với thiết bị thật gửi HMAC — toàn bộ test dùng `Http::fake()` hoặc request giả lập.
2. **Chưa xác nhận** `throttle:180,1` có đủ cho 2 camera 20 FPS + 2 đầu đọc hay không. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** `VerifyGateDevice` có được bật (`GATE_DEVICE_AUTH_ENABLED=true`) trên máy chủ thật hay chưa. `[CẦN XÁC NHẬN]`
