# Backend 07 — Giám sát cổng thời gian thực (Gate Monitor & SSE)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Màn hình cho trực ban bốt barie thấy **ngay** trạng thái 2 làn: biển vừa đọc, ảnh chụp, ảnh crop biển, trạng thái barie, số dư ví, mã VietQR, cảnh báo mismatch. Không có nó, trực ban phải mở CSDL hoặc đoán.

Cơ chế truyền: **SSE (Server-Sent Events)** — một chiều server→browser, không cần WebSocket.

---

## 2. Cơ chế

### 2.1 Dữ liệu — `GateMonitorService`

`kiosk_rental/app/Services/GateMonitorService.php`:

| Hàm | Vai trò | Dòng |
| :--- | :--- | :--- |
| `getDashboardInitialData()` | Render Blade lần đầu: `stats`, `readers`, `cameras`, `hardware`, `recentEvents`, `fleetWallets` | `:30-58` |
| `extractMonitorPayload()` | Payload JSON đầy đủ cho SSE/polling | `:63-105` |
| `getLaneData($gateType)` | Chi tiết 1 làn | `:192-324` |
| `buildHardwareSnapshot()` | Trạng thái 4 thiết bị | `:329-351` |
| `computeTodayStats()` | 4 số liệu ngày | `:369-390` |
| `correctSessionPlate()` | Sửa biển + tính lại phí | `:110-…` |

**Payload** (`:94-104`): `status`, `server_time`, `server_iso`, `lane_in`, `lane_out`, `recent_history` (8 dòng), `fleet_wallets`, `hardware`, `stats`.

**`getLaneData` trả 40 trường** (`:283-323`) gồm: `barrier_state`, `barrier_ack`, `fusion_status`, `detected_plate`, `plate_color`, `vehicle_type`, `confidence`, `snapshot_path`, `plate_crop_path`, `fee`, `payment_status`, `wallet_*`, `vietqr`.

### 2.2 Ưu tiên trạng thái barie

`GateMonitorService.php:226-246` — 6 nhánh, thứ tự quan trọng (xem [Backend 03](03-barrier-control.md) mục 2.5).

### 2.3 Ảnh — kiểm tra tồn tại

`GateMonitorService.php:269-281`: nếu `snapshot_path` / `plate_crop_path` là đường dẫn tương đối và file **không tồn tại** → trả `null` thay vì URL gãy. Đây là guard chống ảnh 404 trên dashboard.

### 2.4 VietQR trên làn RA

`GateMonitorService.php:258-261`: chỉ sinh khi `gateType === 'out'` **và** có `session` **và** `parking_fee > 0` **và** `payment_status !== 'paid'`.

### 2.5 SSE — `GateMonitorController::streamLiveData()`

`kiosk_rental/app/Http/Controllers/Admin/GateMonitorController.php:58-121`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Đóng session | `session_write_close()` để không chặn request khác | `:60-62` |
| `set_time_limit(60)` | Tránh PHP timeout | `:65` |
| Gửi `retry: 1000` | Browser tự reconnect sau 1s | `:68` |
| Gửi `event: initial` | Payload đầy đủ ngay lập tức | `:69-70` |
| Thoát sớm trên `cli-server` | `php artisan serve` không hỗ trợ stream dài | `:76-78` |
| Vòng lặp 50s | `while (time() - $startTime < 50)` | `:84` |
| Kiểm `connection_aborted()` | Thoát khi client đóng | `:85-87` |
| So `gate_monitor_last_update` | Chỉ gửi `event: update` khi có thay đổi | `:89-100` |
| Heartbeat 5s | `event: heartbeat` | `:102-110` |
| Sleep | `1000000µs` nếu cache driver = `database`, ngược lại `150000µs` | `:112-113` |
| Header | `text/event-stream`, `X-Accel-Buffering: no` | `:115-120` |

### 2.6 Kích hoạt cập nhật — `VehicleDetectedEvent`

`kiosk_rental/app/Events/VehicleDetectedEvent.php:34-35`: `Cache::put('gate_monitor_last_update', microtime(true), 60)`. Đây là **tín hiệu duy nhất** để SSE biết có dữ liệu mới — không có message queue.

### 2.7 Fallback polling

`GateMonitorController::getLiveData()` (`:126-129`) trả cùng payload qua JSON. Mobile dùng endpoint này (`StaffMobileController::gateMonitorLive()` tại `:525-529`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| SSE thay vì WebSocket/Reverb | Comment: "Truyền thông dữ liệu thời gian thực độ trễ < 100ms" — nhưng **không** giải thích vì sao chọn SSE thay vì Reverb | `GateMonitorController.php:56` |
| `composer.json` không có `laravel/reverb` | Xác nhận không dùng WebSocket server riêng | `kiosk_rental/composer.json` |
| Sleep 1s khi cache = `database` | `[CẦN XÁC NHẬN]` — có vẻ để giảm tải DB, không có comment | `GateMonitorController.php:112` |
| `X-Accel-Buffering: no` | `[CẦN XÁC NHẬN]` — chuẩn để tắt buffer của Nginx, không có comment | `GateMonitorController.php:119` |
| Thoát sớm trên `cli-server` | `[CẦN XÁC NHẬN]` — không có comment | `GateMonitorController.php:76-78` |
| Fail-closed cho `isDeviceOnline` | Comment: "Đọc trạng thái phần cứng theo nguyên tắc Fail-Closed (mất kết nối / quá heartbeat => false)" | `GateMonitorService.php:326-328` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| SSE chết sau 50s | Vòng lặp tự thoát; browser reconnect nhờ `retry: 1000` nhưng có **khoảng trống** giữa 2 kết nối | `GateMonitorController.php:84` |
| `php artisan serve` không stream | `cli-server` thoát ngay sau `initial` → dev chỉ thấy dữ liệu 1 lần | `GateMonitorController.php:76-78` |
| Phụ thuộc `Cache` | Nếu cache driver = `array` (test) thì `gate_monitor_last_update` không chia sẻ giữa process → SSE không bao giờ thấy update | `VehicleDetectedEvent.php:34` |
| N+1 query | `extractMonitorPayload()` gọi `getLaneData()` 2 lần + `computeTodayStats()` + `buildHardwareSnapshot()` mỗi lần có update. Với 20 FPS camera → áp lực DB lớn | `GateMonitorService.php:63-105` |
| `plate_crop_path` null | Nếu AI Service chưa ghi file crop, dashboard không có ảnh phóng to | `GateMonitorService.php:276-281` |
| `ISS-10` role `manager` | `routes/web.php:70` dùng `role:admin,manager,staff` nhưng enum `users.role` không có `manager` | `PROJECT_STATUS.md:53` |
| Hai hàm tính phí | `correctSessionPlate()` gọi `calculateParkingFee()` nội bộ với fallback `50.000` (xem [Backend 04](04-parking-fee.md)) | `GateMonitorService.php:152,410-427` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test SSE | `GateRealtimeSseTest` | `kiosk_rental/tests/Feature/GateRealtimeSseTest.php` |
| Test crop ảnh | `GateMonitorPlateCropTest` | `kiosk_rental/tests/Feature/GateMonitorPlateCropTest.php` |
| Test dashboard | `GateMonitorTest` — **24** test method | `kiosk_rental/tests/Feature/GateMonitorTest.php` |
| Chu kỳ SSE | 50s vòng lặp, heartbeat 5s, retry 1s | `GateMonitorController.php:68,84,102` |
| Sleep | 150ms (cache ≠ database) / 1000ms (cache = database) | `GateMonitorController.php:112` |
| Số trường mỗi làn | 40 | `GateMonitorService.php:283-323` |
| Lịch sử gần | 8 dòng | `GateMonitorService.php:70` |
| Timeout thiết bị | 120s | `config/gate.php:45` |

---

## 6. Giới hạn

1. **Chưa đo độ trễ thực tế** — comment ghi "< 100ms" nhưng không có số đo. `[CẦN XÁC NHẬN]`
2. **Chưa kiểm chứng** SSE qua Nginx/Apache production (buffer, proxy timeout). `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** số client đồng thời tối đa — mỗi client giữ 1 PHP worker suốt 50s. `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** lý do chọn SSE thay vì Reverb/WebSocket — `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở về ADR này.
