# Backend 08 — Đồng bộ sự kiện ngoại tuyến (Offline Sync)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend) + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Khi mất mạng tại bốt barie, sự kiện vẫn được đệm ở máy trạm (SQLite) và đẩy lên khi có mạng. Backend phải:

1. Cung cấp **whitelist snapshot** để trạm quyết định offline.
2. Nhận **batch sự kiện** và ghi vào CSDL **không trùng, không trừ tiền 2 lần**.

Thiếu nó: mất mạng = mất doanh thu và mất dấu vết kiểm toán.

---

## 2. Cơ chế

### 2.1 Endpoint

`kiosk_rental/routes/api.php:80-81` (trong nhóm `gate.device` + `throttle:180,1`):

| Method | Path | Handler |
| :--- | :--- | :--- |
| `GET` | `/api/v1/gate/offline-whitelist` | `GateOfflineSyncController::getWhitelist()` |
| `POST` | `/api/v1/gate/sync-offline-events` | `GateOfflineSyncController::syncEvents()` |

### 2.2 Whitelist snapshot

`OfflineGateSyncService::getOfflineWhitelistSnapshot()` (`kiosk_rental/app/Services/OfflineGateSyncService.php:21-63`):

| Thành phần | Lọc | Dòng |
| :--- | :--- | :--- |
| `vehicles` | `is_active = true`, chọn 6 cột | `:23-26` |
| `rfid_tags` | `tag_status = 'active'`, kèm `plate_number` | `:28-38` |
| `parking_rates` | `is_active = true` | `:40-42` |
| `wallets` | `status = 'active'`, chọn 7 cột | `:44-47` |

Trả kèm `generated_at`, `version = '1.0'`, `summary` (4 số đếm) (`:49-62`).

### 2.3 Validate batch

`GateOfflineSyncController::syncEvents()` (`kiosk_rental/app/Http/Controllers/Api/GateOfflineSyncController.php:38-59`):

`events` phải là array `min:1`; mỗi phần tử bắt buộc `event_uuid`, `gate_type` ∈ `in,out`, `detected_plate`, `event_time`; tuỳ chọn `epc_code`, `device_code`, `source_type`, `offline_decision` (`:40-50`).

### 2.4 Xử lý từng sự kiện

`OfflineGateSyncService::syncOfflineBatch()` (`:72-163`):

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Chuẩn hoá | `detected_plate` bỏ ký tự đặc biệt + upper; `gate_type` lower; `device_code` mặc định `EDGE_IPC_01` | `:80-82` |
| Suy `source_type` | Nếu không hợp lệ: có `epc_code` → `rfid`, ngược lại `camera` | `:84-86` |
| **Idempotency** | `VehicleEvent::where('event_uuid')->first()` → skip | `:91-99` |
| Tạo `VehicleEvent` | Ghi sự kiện gốc | `:100-…` |
| Resolve phiên | `resolveSessionForOfflineEvent()` | `:168-…` |

### 2.5 `resolveSessionForOfflineEvent()` — 3 nhánh

`OfflineGateSyncService.php:168-255`:

**Cổng VÀO** (`:175-196`): tìm phiên chưa đóng trong `±5 phút`; có → dùng lại; không → tạo mới với `fusion_status = 'verified'`.

**Cổng RA** (`:198-250`):

1. Tìm phiên chưa đóng có `entry_time <= event_time`, mới nhất (`:200-204`).
2. Không có → tìm phiên bất kỳ chưa đóng; nếu `event_time < entry_time` → **clock skew**, log warning, dùng phiên đó (`:206-221`).
3. Vẫn không có → tạo phiên **tổng hợp** với `entry_time = event_time - 30 phút` (`:223-235`).
4. `durationMinutes = max(1, diffInMinutes)` (`:237`).
5. Tính phí qua `ParkingFeeCalculator` (`:239,260-263`).
6. Cập nhật `exit_time`, `duration_minutes`, `parking_fee` (`:241-246`).
7. `attemptVetcDeduction()` (`:249`).

### 2.6 Trừ ví offline — idempotent

`OfflineGateSyncService::attemptVetcDeduction()` (`:268-…`): `refCode = 'GATE_OUT_SESSION_' . $session->session_uuid` (`:286`) — **ổn định theo phiên**, khác `GateDeductionService` dùng random.

### 2.7 Phía trạm (edge)

`scripts/edge_offline_resolver.py`:

| Hàm | Vai trò | Dòng |
| :--- | :--- | :--- |
| `_init_db()` | Tạo `cached_whitelist` (PK `epc_code`) + `buffered_events` (UNIQUE `event_uuid`) | `:31-59` |
| `update_whitelist_from_server()` | Gọi `GET /gate/offline-whitelist` | `:80-109` |
| `resolve_offline()` | `is_active` → `OPEN_BARRIER`, ngược lại `DENY_UNKNOWN` | `:111-163` |
| `sync_pending_events()` | `LIMIT 50` mỗi lần | `:165-215` |
| `start_background_sync()` | 30s sync sự kiện, 900s refresh whitelist | `:222-251` |

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Idempotency bằng `event_uuid` | Comment: "Đảm bảo tính lũy thừa (Idempotent - không ghi trùng, không trừ tiền 2 lần)" | `OfflineGateSyncService.php:66-67` |
| Phiên tổng hợp 30 phút | Comment: "Trường hợp cá biệt: Xe vào cổng trước khi đồng bộ hoặc xe vào cổng phụ. Tạo phiên đỗ ước lượng 30 phút trước đó để kế toán không thất thoát số liệu" | `OfflineGateSyncService.php:224-226` |
| Clock skew clamp | Comment: "clock skew detected (event_time < entry_time); clamping duration to 1 minute" | `OfflineGateSyncService.php:213` |
| `refCode` theo `session_uuid` | `[CẦN XÁC NHẬN]` — không có comment, nhưng khác biệt với `GateDeductionService` cho thấy đây là chủ ý idempotent | `OfflineGateSyncService.php:286` |
| `LIMIT 50` mỗi batch | `[CẦN XÁC NHẬN]` — không có comment | `edge_offline_resolver.py:165-215` |
| Chu kỳ 30s / 900s | `[CẦN XÁC NHẬN]` — không có comment | `edge_offline_resolver.py:222-251` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 2 | Bridge chạy tay không nạp `.env` → `401` → sự kiện **mất** (AI Service chỉ đệm khi `>=500`) | `known-pitfalls.md` (edge); `alpr_pipeline.py:1013-1021` |
| `4xx` không đệm | `send_to_laravel()` chỉ enqueue khi `>=500` hoặc `RequestException`; `4xx` chỉ log → mất sự kiện vĩnh viễn | `alpr_pipeline.py:1006-1031` |
| Whitelist cũ | Nếu trạm mất mạng > 900s, whitelist có thể lỗi thời (xe mới thêm chưa có) → `DENY_UNKNOWN` sai | `edge_offline_resolver.py:222-251` |
| Phiên tổng hợp 30 phút | Xe vào cổng phụ rồi ra cổng chính sẽ bị tính 30 phút dù thực tế ít hơn → **thu thừa** | `OfflineGateSyncService.php:226` |
| `fusion_status = 'verified'` cho offline | Sự kiện offline được gán `verified` dù **không có** đối soát RFID thật → mất khả năng phân biệt | `OfflineGateSyncService.php:194,233` |
| `device_code` mặc định | `EDGE_IPC_01` nếu thiếu — nhiều trạm có thể ghi cùng một mã | `OfflineGateSyncService.php:82` |
| `Cache::lock` khi trừ ví | Nếu cache driver không hỗ trợ lock, đồng bộ song song có thể trừ 2 lần (idempotency `refCode` cứu được) | `FleetWallet.php:161` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test offline sync | `OfflineGateResilienceTest` | `kiosk_rental/tests/Feature/OfflineGateResilienceTest.php` |
| Test clock skew | `GateExitP0bSafetyTest::test_camera_exit_negative_clock_skew_clamps_duration_instead_of_throwing_500` | `GateExitP0bSafetyTest.php:248` |
| Test edge resolver | **không có** test riêng cho `edge_offline_resolver.py` (grep 2026-12-11) | `[CẦN XÁC NHẬN]` |
| Số bảng SQLite trạm | 2 (`cached_whitelist`, `buffered_events`) | `edge_offline_resolver.py:31-59` |
| Batch size | 50 | `edge_offline_resolver.py:165-215` |
| Chu kỳ sync | 30s sự kiện / 900s whitelist | `edge_offline_resolver.py:222-251` |
| Test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** với mất mạng thật tại bến — toàn bộ test dùng mock.
2. **Chưa xác nhận** chính sách khi phiên tổng hợp 30 phút thu thừa — có hoàn tiền không? `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** `fusion_status='verified'` cho offline có phải chủ ý (để không chặn barie) hay là thiếu sót. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho trường hợp whitelist lỗi thời. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** giới hạn kích thước batch thực tế — `LIMIT 50` nhưng không rõ payload tối đa. `[CẦN XÁC NHẬN]`
