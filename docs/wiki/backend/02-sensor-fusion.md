# Backend 02 — Dung hợp cảm biến Camera–RFID (Sensor Fusion)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` + `known-pitfalls.md`

---

## 1. Tác dụng

Hai cảm biến độc lập cùng nhìn một lượt xe: camera đọc biển, RFID đọc thẻ. Dung hợp trả lời 3 câu:

1. Hai nguồn có nói về **cùng một xe** không? (`verified` / `mismatch`)
2. Nếu chỉ có một nguồn thì xử lý sao? (`camera_only` / `rfid_only`)
3. Có dấu hiệu **tráo thẻ** hoặc **bám đuôi** không? (`HOLD_SECURITY_ALERT`)

Thiếu tầng này thì hệ thống chỉ là "đọc biển rồi mở cổng" — không phát hiện tráo thẻ, không chống bám đuôi, không trừ ví an toàn.

---

## 2. Cơ chế

### 2.1 Hằng số quyết định

`kiosk_rental/app/Services/CameraEventProcessor.php`:

| Hằng | Giá trị | Ý nghĩa | Dòng |
| :--- | :--- | :--- | :--- |
| `SLIDING_WINDOW_SECONDS` | `8` | Cửa sổ khử trùng lặp camera | `:20` |
| `FUSION_WINDOW_SECONDS` | `5` | Cửa sổ dung hợp RFID ±5s | `:25` |
| `SOFT_FUZZY_MAX_OCR_CONF` | `0.85` | Dưới ngưỡng này mới cho khớp mềm | `:30` |
| `OPTICAL_CONFUSION_GROUPS` | 10 nhóm | `0ODQCU`, `1ILJ`, `2Z`, `3E`, `4A`, `5SF`, `6G`, `7TY`, `8B`, `9P` | `:35-46` |

`kiosk_rental/app/Services/RfidEventProcessor.php`:

| Hằng | Giá trị | Ý nghĩa | Dòng |
| :--- | :--- | :--- | :--- |
| `SLIDING_WINDOW_SECONDS` | `10` | Idle timeout khử đọc trùng | `:21` |
| `RSSI_MIN_DBM` | `-80.0` | Lọc cross-read làn bên cạnh | `:26` |
| `READER_PING_THROTTLE_SECONDS` | `5` | Giới hạn ghi heartbeat đầu đọc | `:31` |

### 2.2 Khử trùng lặp (dedup) — hai tầng

**Camera** (`CameraEventProcessor.php:116-137`): `Cache::add("cam_dedup:{gate}:{cam}:{plate}", [...], 8)`. Nếu không acquire được → trả `ignored_duplicate` kèm `event_uuid` cũ. Có `owner_token` (UUID) để chỉ xoá cache khi đúng chủ sở hữu (`:296-303`).

**RFID** (`RfidEventProcessor.php:62-115`): `Cache::add("rfid_dedup:{gate}:{reader}:{epc}", [...], 10)`. Khi trùng, vào `Cache::lock("lock:{key}", 2)->block(2, …)` để tăng `read_count` và cập nhật `rssi` nếu mạnh hơn (`:74-93`). Nếu key đã hết hạn giữa chừng → trả `ignored_transient_retry` thay vì "hồi sinh zombie key" (`:76-103`).

### 2.3 Dung hợp — `evaluateSensorFusion()`

`CameraEventProcessor.php:330-419`:

1. **Truy vấn ứng viên** (`:344-357`): `VehicleEvent` có `source_type='rfid'`, cùng `gate_type`, `detected_plate` không null/rỗng/`UNKNOWN`, `event_time` trong `[t-5s, t+5s]`.
2. **Xếp hạng** (`:359-372`): gần `eventTime` nhất trước, sau đó `rssi_value` cao nhất (mặc định `-120` nếu null).
3. **Khớp tuyệt đối** (`:374-385`): `Vehicle::normalizePlate(rfidPlate) === detectedPlate` → `verified` / `exact`.
4. **Khớp mềm** (`:387-406`): chỉ khi `ocrConfidence < 0.85`; dùng `isOpticalConfusionMatch()`; **yêu cầu đúng 1 ứng viên** (`count($softMatches) === 1`) → `verified` / `soft_fuzzy`, và **dùng biển từ RFID** làm `effectivePlate` (`:196-198`).
5. **Không khớp** (`:408-418`): lấy ứng viên gần nhất → `mismatch`.

`isOpticalConfusionMatch()` (`:51-87`): cùng độ dài, `len >= 6`, khác **đúng 1** ký tự, và **cấm chữ↔chữ** (`:77-79`) để tránh `75C` khớp nhầm `75D`.

### 2.4 Quyết định cuối

`CameraEventProcessor.php:250-280`:

| Điều kiện | `decision` | `allow_gate_open` |
| :--- | :--- | :--- |
| `mismatch` hoặc `tailgating` hoặc `antiPassback` | `HOLD_SECURITY_ALERT` | `false` |
| Xe đã đăng ký nhưng `is_active=false` | `REJECT_INACTIVE` | `false` |
| Cổng `out` + `payment_status='paid'` | `APPROVE_EXIT` | `true` |
| Cổng `out` + chưa trả | `PENDING_PAYMENT` | `false` |
| Cổng `in` + xe active | `APPROVE_ENTER` | `true` |
| Còn lại | `GUEST_ENTRY_PENDING_APPROVAL` | `false` |
| Biển `UNVERIFIED` | `MANUAL_REVIEW_REQUIRED` | `false` |

### 2.5 Đối soát hai chiều (RFID đến sau Camera)

`RfidEventProcessor.php:255-282`: nếu có phiên `camera_only` chưa đóng, khác biển, trong `±5s` → nâng thành `mismatch`, ghi `mismatch_reason`, bắn `notifyRfidMismatch()`.

### 2.6 Anti-passback

`RfidEventProcessor.php:284-296`: nếu xe đã có phiên mở (`exit_time IS NULL`) → `antiPassback = true`, trả phiên cũ, không tạo phiên trùng.

### 2.7 Hợp nhất cảm biến tại cổng VÀO

Cả hai processor đều tìm phiên VÀO tạo trong **10 giây** gần nhất (`CameraEventProcessor.php:441-447`; `RfidEventProcessor.php:230-236`), cập nhật `fusion_status` và gọi `openEntryBarrierIfAllowed()`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Cửa sổ ±5s | `[CẦN XÁC NHẬN]` — không có tài liệu giải thích con số 5s | `CameraEventProcessor.php:25` |
| Khớp mềm chỉ khi OCR `< 0.85` | Comment: "tránh khớp nhầm xe liền số như ...45 vs ...46" | `CameraEventProcessor.php:28-34` |
| Cấm khớp mềm chữ↔chữ | Comment: "tránh 75C-12345 khớp nhầm 75D-12345 ở vị trí sê-ri" | `CameraEventProcessor.php:76-79` |
| Yêu cầu đúng 1 ứng viên khi khớp mềm | `[CẦN XÁC NHẬN]` — code có guard nhưng không có comment giải thích | `CameraEventProcessor.php:397-406` |
| `RSSI_MIN_DBM = -80` | Comment: "loại nhiễu đọc nhầm làn bên cạnh (cross-read)" | `RfidEventProcessor.php:23-26` |
| Idle timeout 10s cho RFID | Comment: "chỉ gia hạn TTL khi key còn tồn tại hợp lệ" | `RfidEventProcessor.php:90-91` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 5 | Gộp khoá cache auto/manual khiến `alert_mismatch` bị che thành `open_manual` | `known-pitfalls.md` (edge) |
| `ISS-09` | Biển trắng 1 dòng cũ trầy sơn (`75C-102.89`) dễ nhầm 1–2 nét | `PROJECT_STATUS.md:52` |
| RSSI null | Lọc `rssi < -80` **chỉ áp dụng khi `rssi !== null`** — đầu đọc không trả RSSI thì không lọc được | `RfidEventProcessor.php:51`; `ARCHITECTURE.md:131` |
| `mismatch` vẫn tạo phiên | Tại cổng VÀO, `mismatch` **có** tạo `VehicleEntryExit` để kiểm toán nhưng không gán slot, không mở barie | `CameraEventProcessor.php:452-467` |
| Phí mismatch | Xe ra không có phiên vào → thu `15.000đ` (`mismatch_parking_fee`) | `config/gate.php:54`; `ARCHITECTURE.md:137-146` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test dung hợp | `GateExitP0bSafetyTest::test_camera_before_rfid_exit_race_upgrades_camera_only_to_verified_deducts_vetc_and_opens_barrier` | `kiosk_rental/tests/Feature/GateExitP0bSafetyTest.php:180` |
| Test dedup | `SlidingWindowDeduplicationTest` — 5 test (first scan, duplicate, RSSI stronger, khác gate, khác reader) | `kiosk_rental/tests/Unit/SlidingWindowDeduplicationTest.php:26,46,68,92,115` |
| Test anti-passback / phantom session | `test_camera_exit_waiting_over_10s_reuses_pending_session_instead_of_spawning_phantom_2h_session` | `GateExitP0bSafetyTest.php:144` |
| Test clock skew | `test_camera_exit_negative_clock_skew_clamps_duration_instead_of_throwing_500` | `GateExitP0bSafetyTest.php:248` |
| Test RFID API | `RfidEventApiTest` — **13** test method | `kiosk_rental/tests/Feature/RfidEventApiTest.php` |
| Test Camera API | `CameraEventApiTest` — **20** test method | `kiosk_rental/tests/Feature/CameraEventApiTest.php` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng thực địa:** `known-pitfalls.md` (alpr) ghi "Chưa test ngoài thực tế tại cổng bến".
2. **Chưa có số đo** tỷ lệ `mismatch` thật / tỷ lệ khớp mềm thật. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** ngưỡng `-80 dBm` có đúng với S130L thật — `PITFALL-EDGE-02` yêu cầu đo thẻ ở 1 m / 3 m / 6 m trước khi tin giá trị RSSI.
4. **Chưa xác nhận** cửa sổ 10s hợp nhất tại cổng VÀO có đủ cho xe buýt dừng lâu hay không. `[CẦN XÁC NHẬN]`
