# Edge 01 — HTTP Relay Server (điều khiển barie qua USB Relay CH340)

> ⚠️ **Cập nhật 19–22/12/2026:** hiện trạng relay = LCUS-2 chung **COM13**: **CH1 = mở barie làn RA**, **CH2 = đóng barie làn RA** (chỉ làn RA; làn VÀO không nối relay). Trang này viết theo code 11/12 nên còn nêu cấu hình 2 cổng COM; chi tiết hiện hành xem [ARCHITECTURE.md](../../../ARCHITECTURE.md) §6, [docs/WIRING.md](../../WIRING.md) (bảng đấu dây duy nhất) và [AUTO_CLOSE_LAN_RA_NOTES.md](../../AUTO_CLOSE_LAN_RA_NOTES.md).

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `codebase-map.md` (edge) + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Cầu nối **HTTP → Serial**: Laravel gọi `POST http://127.0.0.1:8787/relay` với `{gate_type, action}`, server này đóng tiếp điểm relay USB (CH340) trên đúng cổng COM của làn đó, khiến barie nhảy.

Thiếu nó: Laravel quyết định đúng nhưng không có gì chạm vào phần cứng.

---

## 2. Cơ chế

### 2.1 Lệnh Serial

`scripts/http_relay_server.py:26-27`:

| Hằng | Bytes | Ý nghĩa |
| :--- | :--- | :--- |
| `RELAY_CMD_ON` | `A0 01 01 A2` | Đóng tiếp điểm |
| `RELAY_CMD_OFF` | `A0 01 00 A1` | Nhả tiếp điểm |

`MAX_REQUEST_BODY_BYTES = 16384` (`:28`).

### 2.2 `execute_serial_relay()` — 5 nhánh

`http_relay_server.py:59-109`:

| Nhánh | Điều kiện | Hành vi | Dòng |
| :--- | :--- | :--- | :--- |
| DRY_RUN | `RELAY_DRY_RUN=1` | Trả `True, "DRY_RUN:{port}:{action}"` | `:70-71` |
| Thiếu pyserial | `serial is None` | Trả `False` | `:73-74` |
| `auto` | `action == 'auto'` | Trả `True, "AUTO_MODE:{port}"` — **không chạm Serial** | `:76-77` |
| Action lạ | không thuộc `open/close/lock` | Trả `False` | `:79-80` |
| Bình thường | — | Mở cổng, ghi lệnh, flush, sleep, settle | `:90-105` |

**Chuỗi `open`** (`:94-99`): ghi `ON` → flush → `sleep(pulse_sec=0.5)` → ghi `OFF` → flush.
**Chuỗi `close`/`lock`** (`:100-102`): chỉ ghi `OFF` → flush.
**Settle** (`:103-104`): `sleep(0.05)` trước khi đóng cổng.

### 2.3 Khoá theo cổng

`http_relay_server.py:30-41`: `_PORT_LOCKS` dict + `_PORT_LOCKS_GUARD` — mỗi cổng COM có 1 `threading.Lock`, tránh 2 request đồng thời mở cùng cổng.

### 2.4 `detect_ch340_port()` — nhận diện

`http_relay_server.py:44-56`: quét `serial.tools.list_ports.comports()`, khớp `CH340` / `USB-SERIAL` / `USB SERIAL` trong `description` hoặc `hwid`, bỏ qua `exclude_ports`.

### 2.5 `RelayController` — xác thực & định tuyến

`http_relay_server.py:112-177`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Token | `hmac.compare_digest(token, incoming)` sau khi bỏ `Bearer ` | `:132-138` |
| Token rỗng | Cho qua **chỉ khi** `allow_unauthenticated = True` | `:133-134` |
| Validate `gate_type` | `in` / `out`, ngược lại `422` | `:143-144` |
| Validate `action` | `open` / `close` / `lock` / `auto`, ngược lại `422` | `:145-146` |
| Chọn cổng | `in_port` nếu `in`, `out_port` nếu `out` | `:148` |
| **Chống nhảy cổng chéo** | `exclude_ports = {cổng còn lại}` | `:152` |
| Thành công | `200` + `{ack: true, port, ack_at}` | `:161-169` |
| Thất bại | `503` + `{ack: false, error}` | `:170-177` |

### 2.6 Cấu hình từ env

`http_relay_server.py:242-253`:

| Env | Mặc định |
| :--- | :--- |
| `RELAY_HTTP_HOST` | `127.0.0.1` |
| `RELAY_HTTP_PORT` | `8787` |
| `GATE_BARRIER_RELAY_TOKEN` | `""` |
| `RELAY_IN_PORT` | `COM13` (legacy — làn VÀO không còn dùng relay) |
| `RELAY_OUT_PORT` | mặc định = `RELAY_IN_PORT` (COM13) |
| `RELAY_BAUDRATE` | `9600` |
| `RELAY_ALLOW_UNAUTHENTICATED` | `0` |
| `RELAY_ALLOW_AUTODETECT` | `0` |
| `RELAY_OUT_CHANNEL` | `1` (mở làn RA) |
| `RELAY_OUT_CLOSE_CHANNEL` | `2` (đóng làn RA) |
| `RELAY_ALLOWED_GATE_TYPES` | `out` |
| `RELAY_AUTO_CLOSE_ENABLED` | `0` (mặc định TẮT) |

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| `allow_autodetect = False` mặc định | `known-pitfalls.md` (edge) PITFALL-EDGE-03: "Cấm nhảy cổng làn đối diện" | `known-pitfalls.md` (edge); `http_relay_server.py:252` |
| `exclude_ports` | Cùng lý do — chặn fallback sang cổng làn kia | `http_relay_server.py:152` |
| `503` thay vì `200` khi lỗi | Để Laravel biết ACK thất bại và không cache trạng thái "đã mở" | `http_relay_server.py:170-177`; `GateBarrierService.php:198-208` |
| `hmac.compare_digest` | Chống timing attack | `http_relay_server.py:138` |
| `pulse_sec = 0.5` | `[CẦN XÁC NHẬN]` — không có comment; có thể là thời gian cần để barie nhận tín hiệu | `http_relay_server.py:63` |
| `settle_sec = 0.05` | `[CẦN XÁC NHẬN]` — không có comment | `http_relay_server.py:67` |
| `action='auto'` không chạm Serial | `[CẦN XÁC NHẬN]` — không rõ nghiệp vụ "về chế độ tự động" thực sự làm gì ở phần cứng | `http_relay_server.py:76-77` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 3 | `GATE_BARRIER_DRIVER=cache` ở Laravel → relay không bao giờ được gọi | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-03` lỗi 5 | Gộp khoá cache auto/manual che `alert_mismatch` | `known-pitfalls.md` (edge) |
| `RELAY_ALLOW_UNAUTHENTICATED=1` | Nếu bật, ai gọi được `127.0.0.1:8787` cũng mở được barie | `http_relay_server.py:133-134,251` |
| `RELAY_ALLOW_AUTODETECT=1` | Bật → có thể nhảy cổng làn đối diện nếu COM của làn mình lỗi | `http_relay_server.py:84-87,252` |
| `action='auto'` trả ACK giả | Laravel nhận `ack: true` nhưng không có gì xảy ra ở phần cứng | `http_relay_server.py:76-77` |
| Không có retry | Nếu cổng COM bị chiếm, trả `503` ngay, không thử lại | `http_relay_server.py:106-109` |
| `pulse_sec` cố định 0.5s | Barie cần thời gian khác nhau (một số cần 1s) → có thể không nhảy | `http_relay_server.py:63`; `[CẦN XÁC NHẬN]` |
| Không kiểm tra trạng thái barie | Server không biết barie đang mở/đóng — chỉ gửi xung | `http_relay_server.py:94-102` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test relay | `test_relay.py` | `scripts/test_relay.py` |
| Tổng test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |
| Port mặc định | 8787 | `http_relay_server.py:245` |
| Cổng COM mặc định | `COM13` (LCUS-2: CH1 mở làn RA / CH2 đóng làn RA; `RELAY_OUT_PORT` mặc định = `RELAY_IN_PORT`) | `http_relay_server.py:792-799` |
| Baudrate | 9600 | `http_relay_server.py:250` |
| Lệnh ON | `A0 01 01 A2` | `http_relay_server.py:26` |
| Lệnh OFF | `A0 01 00 A1` | `http_relay_server.py:27` |
| `pulse_sec` | 0.5s | `http_relay_server.py:63` |
| `settle_sec` | 0.05s | `http_relay_server.py:67` |
| Giới hạn body | 16,384 bytes | `http_relay_server.py:28` |

---

## 6. Giới hạn

1. **Chưa đấu nối relay thật** — `ARCHITECTURE.md:130` ghi phần cứng chưa lắp.
2. **Chưa xác nhận** `pulse_sec = 0.5s` đủ để barie thật nhận tín hiệu. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** nghiệp vụ `action='auto'` — hiện chỉ trả ACK, không làm gì. `[CẦN XÁC NHẬN]`
4. **Chưa kiểm chứng** `detect_ch340_port` nhận đúng cả 2 module CH340 khi cắm cùng lúc. `[CẦN XÁC NHẬN]`
5. **Chưa có test** cho nhánh `exclude_ports` chống nhảy cổng chéo. `[CẦN XÁC NHẬN]`
