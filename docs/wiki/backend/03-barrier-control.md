# Backend 03 — Điều khiển Barie (Barrier Control)

> ⚠️ **Cập nhật 19–22/12/2026:** relay hiện trạng = LCUS-2 **COM13**: CH1 mở làn RA, CH2 đóng làn RA (chỉ làn RA); auto-close mặc định TẮT. Nguồn hiện hành: [ARCHITECTURE.md](../../../ARCHITECTURE.md) §6; bảng đấu dây chuẩn: [docs/WIRING.md](../../WIRING.md).

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Chuyển **quyết định nghiệp vụ** ("xe này được ra") thành **lệnh phần cứng** ("tiếp điểm relay LCUS-2 COM13 — CH1 mở làn RA / CH2 đóng làn RA — đóng 0.5s"). Đồng thời giữ **trạng thái hiển thị** cho Gate Monitor biết barie đang mở do ai (auto hay trực ban).

Thiếu nó: hệ thống tính đúng tiền nhưng barie không nhảy — đúng lỗi `PITFALL-EDGE-03` lỗi 3.

---

## 2. Cơ chế

### 2.1 Ba entry point

`kiosk_rental/app/Services/GateBarrierService.php`:

| Hàm | Dùng khi | Dòng |
| :--- | :--- | :--- |
| `triggerAutoOpen($gateType, $reason, $sessionId)` | Hệ thống tự mở (đã trả tiền / xe hợp lệ) | `:18-52` |
| `openEntryBarrierIfAllowed($vehicle, $session, $plate)` | Cổng VÀO, có guard xe active + khoá 1 lần/phiên | `:55-80` |
| `manualOverride($gateType, $action, $userId, $reason, $ip, $source)` | Trực ban bấm từ Web/Mobile, ghi `AuditLog` | `:82-148` |

### 2.2 `triggerAutoOpen` — luồng

```
$ttl = config('gate.timing.auto_open_seconds', 25)      // :20
$hw  = dispatchHardware($gateType, 'open', $ttl, $reason) // :21
if ($hw['ack']) {
    Cache::put("manual_barrier:{$gateType}", 'open', $ttl)          // :24
    if (getBarrierSource($gateType) !== 'manual')
        Cache::put("barrier_source:{$gateType}", 'auto', $ttl)      // :26-27
} else { Log::error(...) }                                          // :34-41
Cache::put('gate_monitor_last_update', microtime(true), 60)         // :43
```

Điểm quan trọng: **chỉ ghi cache khi `ack === true`** — nếu relay lỗi thì dashboard không hiển thị "đã mở" giả. Có test khoá hành vi này (`GateExitP0bSafetyTest.php:281`).

### 2.3 `openEntryBarrierIfAllowed` — guard 3 lớp

`GateBarrierService.php:55-80`:

1. `$vehicle === null || !$vehicle->is_active` → log warning, **return** (xe vãng lai / xe khoá không tự mở).
2. `Cache::add("barrier_opened:{session_uuid}", true, 60)` — nếu đã có → return (chống bám đuôi / quẹt lặp).
3. Gọi `triggerAutoOpen('in', …)`; nếu `ack` rỗng → `Cache::forget($barrierLockKey)` để lần sau thử lại.

### 2.4 `dispatchHardware` — hai driver

`GateBarrierService.php:150-226`:

| Driver | Hành vi | Dòng |
| :--- | :--- | :--- |
| `cache` (mặc định) | Trả ACK giả `driver: 'cache'`, **không gọi HTTP** | `:154-165` |
| `http_relay` | POST JSON tới `gate.barrier.relay_endpoints.{gate}` | `:167-215` |

Payload gửi đi: `{gate_type, action, hold_seconds, reason, timestamp}` (`:196-202`).
Header: `Authorization: Bearer <relay_token>` nếu token khác rỗng (`:190-193`).
Timeout: `max(0.3, relay_timeout_ms / 1000)` = `1.5s` mặc định (`:186`; `config/gate.php:69`).
ACK lưu `Cache::put("barrier_ack:{gate}", $ack, 300)` ở **mọi nhánh** (`:163,180,211,224`).

### 2.5 Trạng thái hiển thị — tách nguồn

`GateMonitorService::getLaneData()` (`kiosk_rental/app/Services/GateMonitorService.php:227-245`) xếp nhánh **theo thứ tự ưu tiên**:

| Thứ tự | Điều kiện | `barrier_state` |
| :--- | :--- | :--- |
| 1 | `manualOverride === 'close'` | `closed_manual` |
| 2 | `manualOverride === 'open'` **và** `barrierSource === 'manual'` | `open_manual` |
| 3 | `isRecent` **và** `fusionStatus === 'mismatch'` | `alert_mismatch` |
| 4 | `manualOverride === 'open'` | `open_auto` |
| 5 | cổng `in` | `open_auto` nếu `isApproved`, ngược lại `deny_unregistered` |
| 6 | cổng `out` | `open_auto` nếu `paid`/`exempted`, ngược lại `closed` |

`isRecent` = sự kiện mới hơn `gate.timing.recent_event_seconds` = `15s` (`GateMonitorService.php:220`; `config/gate.php:42`).

### 2.6 Nhận / trả

**Nhận:** `gateType` (`in`/`out`), `action` (`open`/`close`/`lock`/`auto`), `ttl`, `reason`.
**Trả:** `{driver, ack, action, ack_at, error}`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Driver `cache` mặc định | Comment: `"cache" (virtual/local dev) or "http_relay" (PLC/Relay)` | `config/gate.php:60` |
| Tách `barrier_source` khỏi `manual_barrier` | Comment trong `openEntryBarrierIfAllowed`: trước đây chỉ làn RA mới gọi `triggerAutoOpen('out')` nên barie vào không bao giờ nhận lệnh thật | `GateBarrierService.php:57-63` |
| `alert_mismatch` thắng `open_auto` | Comment: "Cảnh báo an ninh phải nổi lên trên trạng thái mở tự động, nếu không trực ban sẽ bỏ sót" | `GateMonitorService.php:231-233` |
| Khoá `barrier_opened:{session_uuid}` | Comment: "đảm bảo mỗi phiên chỉ mở tối đa 1 lần (chống bám đuôi / quẹt lặp)" | `GateBarrierService.php:63-64` |
| Timeout 1500ms | `[CẦN XÁC NHẬN]` — không có tài liệu giải thích | `config/gate.php:69` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 3 | `GATE_BARRIER_DRIVER=cache` → ACK giả, barie không bao giờ nhận lệnh. Đổi xong phải `php artisan config:clear` | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-03` lỗi 4 | 13 call-site cũ chỉ truyền `'out'`; barie làn VÀO chưa bao giờ được kích thật | `known-pitfalls.md` (edge); `GateBarrierService.php:55-80` |
| `PITFALL-EDGE-03` lỗi 5 | Gộp khoá cache auto/manual che `open_auto`/`alert_mismatch` | `known-pitfalls.md` (edge) |
| Cấm nhảy cổng làn đối diện | `http_relay_server.py` mặc định `allow_autodetect=False`; cổng relay lỗi trả `503`, **không** fallback cổng khác (hiện chỉ 1 module LCUS-2 COM13: CH1 mở làn RA / CH2 đóng làn RA) | `known-pitfalls.md` (edge); `http_relay_server.py:44-57,150-160` |
| ACK giả khi relay lỗi | Nếu ghi cache trước khi kiểm `ack`, dashboard hiện "đã mở" dù barie đóng — đã có test khoá | `GateExitP0bSafetyTest.php:281` |
| Khoá không được giải phóng | Nếu `ack` rỗng mà không `Cache::forget` thì phiên đó vĩnh viễn không mở lại được | `GateBarrierService.php:76-78`; test `GateExitP0bSafetyTest.php:342` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test ACK không cache khi relay lỗi | `test_gate_barrier_service_does_not_cache_open_state_when_http_relay_fails` | `GateExitP0bSafetyTest.php:281` |
| Test giải phóng khoá | `test_barrier_opened_lock_is_released_when_hardware_ack_fails_and_duplicate_paid_webhook_logs_warning` | `GateExitP0bSafetyTest.php:342` |
| Test phân biệt trạng thái | `GateMonitorTest` — **24** test method | `kiosk_rental/tests/Feature/GateMonitorTest.php` |
| Test RFID mở barie làn VÀO | 4 test RFID + 4 test camera khoá hành vi qua `Http::fake()` | `known-pitfalls.md` (edge) PITFALL-EDGE-03 |
| Cấu hình thời gian | `recent_event=15s`, `auto_open=25s`, `manual_override=30s`, `heartbeat_timeout=120s` | `config/gate.php:41-46` |

---

## 6. Giới hạn

1. **Chưa đấu nối cần barie thật** — `ARCHITECTURE.md:130`.
2. **Chưa kiểm chứng** `hold_seconds` 25s có khớp thời gian mở thực tế của cần barie hay không. `[CẦN XÁC NHẬN]`
3. **Chưa kiểm chứng** hành vi khi relay trả `200` nhưng tiếp điểm không đóng (relay hỏng cơ) — hệ thống tin ACK HTTP.
4. **`action='auto'`** chỉ ACK, không chạm Serial (`http_relay_server.py:78-79`) — chưa rõ nghiệp vụ "về chế độ tự động" thực sự làm gì ở phần cứng. `[CẦN XÁC NHẬN]`
