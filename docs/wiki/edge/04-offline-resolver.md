# Edge 04 — Bộ giải quyết ngoại tuyến tại trạm (Edge Offline Resolver)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `codebase-map.md` (edge)

---

## 1. Tác dụng

Khi mất mạng, trạm phải tự quyết định mở/không mở barie **mà không cần Laravel**. Module này giữ:

1. **Whitelist cache** — danh mục xe/thẻ hợp lệ tải định kỳ.
2. **Hàng đợi sự kiện** — ghi lại mọi quyết định offline để đồng bộ sau.

Thiếu nó: mất mạng = barie đóng cứng, xe ùn ứ; hoặc tệ hơn — mở tự do không kiểm soát.

---

## 2. Cơ chế

### 2.1 SQLite — 2 bảng

`scripts/edge_offline_resolver.py:31-59`:

**`cached_whitelist`** (`:35-43`):

| Cột | Kiểu | Ghi chú |
| :--- | :--- | :--- |
| `epc_code` | TEXT **PRIMARY KEY** | Khoá chính |
| `plate_number` | TEXT | |
| `vehicle_type` | TEXT | |
| `is_active` | INTEGER default 1 | |
| `last_synced_at` | TEXT | |

**`buffered_events`** (`:45-58`):

| Cột | Kiểu | Ghi chú |
| :--- | :--- | :--- |
| `id` | INTEGER PK AUTOINCREMENT | |
| `event_uuid` | TEXT **UNIQUE** | Chống trùng |
| `gate_type` | TEXT | |
| `detected_plate` | TEXT | |
| `epc_code` | TEXT | |
| `device_code` | TEXT | |
| `event_time` | TEXT | |
| `offline_decision` | TEXT | |
| `synced` | INTEGER default 0 | |
| `created_at` | TEXT | |

Đường dẫn DB: `scripts/gate_offline_cache.db` (`:21`).

### 2.2 `_auth_headers()` — HMAC

`edge_offline_resolver.py:61-78`:

- Header cơ bản: `Accept`, `Content-Type`, `X-Gate-Device-Code` (`:62-66`).
- Nếu có `GATE_DEVICE_API_KEY`: tính `HMAC-SHA256(key, "{ts}.{raw_body}")`, gửi `X-Gate-Timestamp`, `X-Gate-Signature: sha256=...`, `X-Gate-Api-Key` (`:67-77`).

Khớp với `VerifyGateDevice.php:42-55`.

### 2.3 `update_whitelist_from_server()`

`edge_offline_resolver.py:80-109`:

- `GET /api/v1/gate/offline-whitelist`, timeout `4.0s` (`:82-84`).
- Đọc `rfid_tags` và map `vehicles` theo `plate_number` (`:87-88`).
- `INSERT OR REPLACE` từng thẻ (`:100-104`).
- Trả `(True, "Cập nhật thành công N thẻ")` (`:106`).

### 2.4 `resolve_offline()` — quyết định

`edge_offline_resolver.py:111-163`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Tìm theo EPC | `SELECT ... WHERE epc_code = ?` | `:124-126` |
| Fallback theo biển | `SELECT ... WHERE plate_number = ?` | `:128-130` |
| Xe active | `is_active == 1` → `ALLOW_ENTRY` (in) / `ALLOW_EXIT` (out) | `:132-135` |
| Ghi hàng đợi | `INSERT INTO buffered_events` | `:138-143` |
| Trả về | `{action: 'OPEN_BARRIER', decision, plate_number, event_uuid, is_offline: true}` | `:145-152` |
| Không tìm thấy / inactive | `{action: 'DENY', decision: 'DENY_UNKNOWN'}` — **không** ghi hàng đợi | `:153-163` |

### 2.5 `sync_pending_events()`

`edge_offline_resolver.py:165-215`:

- `SELECT ... WHERE synced = 0 ORDER BY id ASC LIMIT 50` (`:169-172`).
- `POST /api/v1/gate/sync-offline-events`, timeout `5.0s` (`:193-201`).
- `200` → `UPDATE buffered_events SET synced = 1 WHERE id IN (...)` (`:208-209`).
- Trả `(synced_count, message)` hoặc `(-1, error)` (`:211-215`).

### 2.6 `start_background_sync()` — 2 chu kỳ

`edge_offline_resolver.py:222-251`:

| Việc | Chu kỳ | Dòng |
| :--- | :--- | :--- |
| Đồng bộ sự kiện | `30.0s` | `:225,237-240` |
| Làm mới whitelist | `900.0s` (15 phút) | `:226,242-247` |

Thread `daemon=True`, tên `edge-offline-sync` (`:249`).

### 2.7 `sync_pending_events_safe()`

`edge_offline_resolver.py:217-220`: bọc `_sync_lock` để tránh 2 luồng đồng bộ cùng lúc.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| SQLite thay vì file JSON | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì cần UNIQUE constraint và transaction | `edge_offline_resolver.py:31-59` |
| `event_uuid` UNIQUE | Comment: "Bảng hàng đợi sự kiện lưu đệm khi mất mạng (Buffer Queue)" — UNIQUE để chống trùng | `edge_offline_resolver.py:44-48` |
| `LIMIT 50` | `[CẦN XÁC NHẬN]` — không có comment | `edge_offline_resolver.py:171` |
| 30s / 900s | `[CẦN XÁC NHẬN]` — không có comment | `edge_offline_resolver.py:225-226` |
| Không ghi hàng đợi khi DENY | `[CẦN XÁC NHẬN]` — không có comment; có thể là thiếu sót (mất dấu vết từ chối) | `edge_offline_resolver.py:153-163` |
| `INSERT OR REPLACE` | `[CẦN XÁC NHẬN]` — không có comment | `edge_offline_resolver.py:101` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| **DENY không được ghi lại** | Khi từ chối xe, **không** có bản ghi trong `buffered_events` → mất dấu vết kiểm toán offline | `edge_offline_resolver.py:153-163` |
| Whitelist lỗi thời | Nếu mất mạng > 15 phút, xe mới thêm chưa có trong cache → `DENY_UNKNOWN` sai | `edge_offline_resolver.py:226` |
| `is_active` mặc định 1 | Nếu server không trả `is_active`, `v_info.get("is_active", True)` → coi là active | `edge_offline_resolver.py:98` |
| `vehicle_type` mặc định `coach_29` | Nếu thiếu, gán `coach_29` → có thể tính phí sai | `edge_offline_resolver.py:97` |
| `INSERT OR REPLACE` xoá cột | Nếu schema thêm cột mới, `REPLACE` sẽ reset về default | `edge_offline_resolver.py:101-104` |
| Không xoá sự kiện đã sync | `synced = 1` nhưng bản ghi vẫn còn → DB phình vô hạn | `edge_offline_resolver.py:208` |
| `_auth_headers` không có key | Nếu `GATE_DEVICE_API_KEY` rỗng, chỉ gửi `X-Gate-Device-Code` → `401` nếu server bật auth | `edge_offline_resolver.py:67-68` |
| `sync_pending_events` không retry | Nếu `POST` lỗi giữa chừng, sự kiện vẫn `synced = 0` nhưng không có backoff | `edge_offline_resolver.py:212-213` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test resolver | **không có** test riêng cho `edge_offline_resolver.py` (grep 2026-12-11) | `[CẦN XÁC NHẬN]` |
| Tổng test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |
| Số bảng SQLite | 2 | `edge_offline_resolver.py:35,45` |
| Batch size | 50 | `edge_offline_resolver.py:171` |
| Chu kỳ sync | 30s | `edge_offline_resolver.py:225` |
| Chu kỳ whitelist | 900s | `edge_offline_resolver.py:226` |
| Timeout GET whitelist | 4.0s | `edge_offline_resolver.py:84` |
| Timeout POST sync | 5.0s | `edge_offline_resolver.py:200` |
| Đường dẫn DB | `scripts/gate_offline_cache.db` | `edge_offline_resolver.py:21` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** với mất mạng thật tại bến. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** việc không ghi DENY là chủ ý hay thiếu sót. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** chính sách dọn `buffered_events` đã sync. `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** 15 phút refresh whitelist có đủ nhanh khi có xe mới đăng ký. `[CẦN XÁC NHẬN]`
5. **Chưa có test** cho trường hợp `INSERT OR REPLACE` khi schema thay đổi. `[CẦN XÁC NHẬN]`
