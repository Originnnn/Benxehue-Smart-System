# Edge 02 — RFID Hardware Bridge (cầu nối đầu đọc UHF → Laravel)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `codebase-map.md` (edge) + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Đọc EPC từ đầu đọc RFID UHF (S130L) qua TCP hoặc Serial, đóng gói thành sự kiện, gửi về Laravel. Khi mất mạng, tự quyết định mở barie theo whitelist cache (fail-safe).

Thiếu nó: thẻ RFID không bao giờ đến được hệ thống; offline không có ai quyết định.

---

## 2. Cơ chế

### 2.1 Cấu hình — 30+ biến env

`scripts/rfid_hardware_bridge.py:573-618`:

| Nhóm | Biến | Mặc định | Dòng |
| :--- | :--- | :--- | :--- |
| API | `LARAVEL_RFID_API_URL` | `http://127.0.0.1:8000/api/v1/rfid/event` | `:582` |
| Cổng | `RFID_GATE_TYPE` | `in` | `:576-577` |
| Reader | `RFID_READER_CODE` | `RFID_IN_01` / `RFID_OUT_01` theo gate | `:578,584` |
| Auth | `GATE_DEVICE_API_KEY` | `""` | `:585` |
| Driver | `RFID_DRIVER` | `s130l` | `:586` |
| Transport | `RFID_TRANSPORT` | `tcp` | `:589` |
| Serial | `RFID_COM_PORT` / `RFID_BAUDRATE` | `COM3` / `57600` | `:590-591` |
| TCP | `RFID_TCP_HOST` / `RFID_TCP_PORT` | `127.0.0.1` / `9090` | `:592-593` |
| Timeout | `RFID_CONNECT_TIMEOUT` / `RFID_READ_TIMEOUT` | `3.0` / `0.2` | `:594-595` |
| Heartbeat | `RFID_HEARTBEAT_INTERVAL` | `15.0` | `:596` |
| Backoff | `RFID_BACKOFF_INITIAL` / `RFID_BACKOFF_MAX` | `0.5` / `15.0` | `:597-598` |
| RF config | `RFID_S130L_CONFIGURE_RF` | `0` (TẮT) | `:601` |
| RF region | `RFID_S130L_RF_REGION` | `0` | `:602` |
| Power | `RFID_S130L_POWER_DBM` | `20` | `:603` |
| Antenna gain | `RFID_S130L_ANTENNA_GAIN_DBI` | `9.0` | `:604-606` |
| Antennas | `RFID_S130L_ANTENNAS` | `1` | `:607` |
| Relay | `RELAY_COM_PORT` / `RELAY_BAUDRATE` | `COM13` (LCUS-2: CH1 mở làn RA / CH2 đóng làn RA) / `9600` | `:608-609` |
| Relay HTTP | `RFID_RELAY_HTTP_URL` | `http://127.0.0.1:8787/barrier` | `:610-614` |
| Relay token | `GATE_BARRIER_RELAY_TOKEN` | `""` | `:615` |
| Offline | `RFID_OFFLINE_ALLOW_EXIT` | `0` | `:616` |
| Fallback | `RFID_DIRECT_RELAY_FALLBACK` | `0` | `:617` |

### 2.2 `create_transport()` — 2 loại

`rfid_hardware_bridge.py:621-643`:

| Mode | Class | Tham số |
| :--- | :--- | :--- |
| `tcp` (mặc định) | `TcpTransport` | host, port, connect_timeout, read_timeout, heartbeat, backoff |
| `serial` | `SerialTransport` | port, baudrate, read_timeout, backoff |

Mode khác → `ValueError` (`:643`).

### 2.3 `handle_rfid_scan()` — 3 nhánh

`rfid_hardware_bridge.py:725-839`:

**Chuẩn bị** (`:736-758`):
- Payload 6 trường: `reader_code`, `gate_type`, `epc_code`, `antenna_id=1`, `rssi`, `timestamp` (`:745-752`).
- Header HMAC qua `offline_resolver._auth_headers()` nếu có resolver (`:754-758`).

**Nhánh 1 — Online** (`:760-797`):
- `POST` timeout `2.0s` (`:761-766`).
- `>= 500` → ném `HTTPError` để rơi vào nhánh offline (`:767-768`).
- `200/201` → trả `{mode: 'online', plate_number, barrier_triggered_locally: False}` (`:792-797`).
- **Quan trọng:** bridge **không** tự mở barie khi online — để Laravel quyết định (`:788`).

**Nhánh 2 — Offline cổng RA** (`:800-805`):
- Nếu `gate_type == 'out'` **và** `offline_allow_exit == False` → **giữ barie**, trả `offline_exit_hold`.
- Đây là fail-safe: mất mạng thì không cho xe ra miễn phí.

**Nhánh 3 — Offline cổng VÀO** (`:807-839`):
- `offline_resolver is None` → `offline_deny` (`:807-808`).
- `resolve_offline()` → nếu `OPEN_BARRIER` → gọi relay (`:810-826`).
- Nếu relay HTTP lỗi **và** `direct_relay_fallback` → gọi trực tiếp Serial (`:827-829`).

### 2.4 Relay — 2 đường

| Đường | Hàm | Khi nào |
| :--- | :--- | :--- |
| HTTP | `trigger_via_http_relay()` | Mặc định |
| Serial trực tiếp | `trigger_barrier_relay()` | Chỉ khi `RFID_DIRECT_RELAY_FALLBACK=1` và HTTP lỗi |

### 2.5 Lệnh relay

`rfid_hardware_bridge.py:658-660`: `RELAY_CMD_ON = A0 01 01 A2`, `RELAY_CMD_OFF = A0 01 00 A1` — giống `http_relay_server.py`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| TCP mặc định cho S130L | Comment: "S130L bản đang dùng là biến thể TCP/IP (RJ45) -> mặc định tcp. Đặt RFID_TRANSPORT=serial nếu chuyển sang bản RS232/RS485" | `rfid_hardware_bridge.py:587-589` |
| `RFID_S130L_CONFIGURE_RF` mặc định TẮT | Comment: "Cấu hình vùng tần số/công suất hợp quy VN (mặc định TẮT — bật sau khi đã xác nhận mã vùng thực tế của máy với nhà cung cấp)" | `rfid_hardware_bridge.py:599-601` |
| Online không tự mở barie | Comment: "quyền mở barie do Laravel GateBarrierService quyết định" | `rfid_hardware_bridge.py:788` |
| Offline cổng RA giữ barie | Comment: "Không tự mở làn RA khi mất mạng — chờ trực ban xử lý thủ công" | `rfid_hardware_bridge.py:801` |
| `direct_relay_fallback` mặc định TẮT | `[CẦN XÁC NHẬN]` — không có comment; có vẻ để tránh 2 đường điều khiển tranh nhau | `rfid_hardware_bridge.py:617` |
| Timeout API 2.0s | `[CẦN XÁC NHẬN]` — không có comment | `rfid_hardware_bridge.py:765` |
| `antenna_id = 1` cứng | `[CẦN XÁC NHẬN]` — không có comment; S130L có thể có nhiều anten | `rfid_hardware_bridge.py:749` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-01` UnicodeEncodeError | Console Windows cp1252/cp437 không in được tiếng Việt → crash. Đã có `_configure_console_encoding()` (`:40`) | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-02` S130L không có tài liệu | Vendor không cung cấp protocol docs, không nhận trả hàng → mọi lệnh cấu hình RF là **suy đoán** | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-03` lỗi 1 | `READER_IN_01`/`READER_OUT_01` (bridge) vs `RFID_IN_01`/`RFID_OUT_01` (seeder) → reader "ma" | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-03` lỗi 2 | Chạy tay không nạp `.env` → `GATE_DEVICE_API_KEY` rỗng → `401` | `known-pitfalls.md` (edge) |
| `4xx` không đệm | Bridge trả `online_error` khi `4xx`, **không** đệm sự kiện → mất dữ liệu | `rfid_hardware_bridge.py:775-782` |
| `antenna_id` cứng = 1 | Nếu S130L dùng anten 2, sự kiện ghi sai anten | `rfid_hardware_bridge.py:749` |
| `rssi = None` | Nếu đầu đọc không trả RSSI, payload có `rssi: null` → Laravel không lọc được cross-read | `rfid_hardware_bridge.py:741-743,750` |
| `RFID_S130L_CONFIGURE_RF=0` | Công suất/vùng tần chưa cấu hình → có thể vi phạm quy định tần số VN | `rfid_hardware_bridge.py:601`; `known-pitfalls.md` (edge) |
| `direct_relay_fallback` | Nếu bật, 2 đường (HTTP + Serial) có thể cùng mở barie → xung đột | `rfid_hardware_bridge.py:827-829` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test bridge | `test_rfid_bridge_characterization.py`, `test_rfid_driver_transport.py` | `scripts/test_rfid_bridge_characterization.py`, `scripts/test_rfid_driver_transport.py` |
| Tổng test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |
| Số dòng file | 1,015 | `rfid_hardware_bridge.py` |
| Số biến env | 30+ | `rfid_hardware_bridge.py:573-618` |
| Timeout API | 2.0s | `rfid_hardware_bridge.py:765` |
| Số nhánh xử lý | 3 (online / offline-out / offline-in) | `rfid_hardware_bridge.py:760,800,807` |
| Baudrate RFID | 57600 | `rfid_hardware_bridge.py:591` |
| TCP port mặc định | 9090 | `rfid_hardware_bridge.py:593` |

---

## 6. Giới hạn

1. **Chưa đấu nối S130L thật** — `PITFALL-EDGE-02` ghi rõ vendor không cung cấp tài liệu.
2. **Chưa xác nhận** `RFID_S130L_RF_REGION` đúng mã vùng Việt Nam. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** `RFID_S130L_POWER_DBM = 20` có hợp quy công suất VN (500 mW ERP). `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** `antenna_id = 1` cứng có đúng với lắp đặt thực tế. `[CẦN XÁC NHẬN]`
5. **Chưa có test** cho nhánh `direct_relay_fallback`. `[CẦN XÁC NHẬN]`
6. **Chưa xác nhận** `4xx` không đệm có phải chủ ý. `[CẦN XÁC NHẬN]`
