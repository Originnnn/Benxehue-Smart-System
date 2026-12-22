# WIRING — Bảng đấu dây duy nhất (Single Source of Truth)

> **Cập nhật:** 2026-12-22 (Phase 6, P6-0.5) · **Phạm vi:** Cổng chính số 01 — Bến xe phía Nam, Bến xe Huế (01 cặp làn VÀO/RA) · **Trạng thái:** hiện trạng phần mềm/cấu hình; **chưa lắp thực địa**.
> **Quy tắc:** Đây là **bảng đấu dây duy nhất** cho relay barie. Mọi tài liệu khác chỉ được link về đây, không chép lại bảng theo cách khác. Nếu gặp tài liệu nói khác (ví dụ “CH1 = làn VÀO”, “cổng COM thứ hai”, “LCUS-1 2 cổng”) → đó là **lịch sử/superseded**, không dùng để đấu dây; báo để sửa.
> **Nguồn đối chiếu:** `kiosk_rental/.env.example` (khối `RELAY_*`, `GATE_BARRIER_*`), `kiosk_rental/config/gate.php`, `scripts/http_relay_server.py` (`build_lcus_command`, default), `scripts/install_edge_services_nssm.ps1` (`$RelayEnv`), `docs/HUONG_DAN_DAU_NOI_RELAY_REMOTE.md` (thao tác chi tiết), `docs/AUTO_CLOSE_LAN_RA_NOTES.md` (thiết kế auto-close).

## 1. Bảng đấu dây hiện hành — LCUS-2 + remote làn RA

**Module:** USB Relay CH340 **LCUS-2** (2 relay 5V USB Type-C, tiếp điểm khô NO) · **Cổng:** `COM13` · **Serial:** 9600 bps 8N1 · **Xung:** 0.5 s · **Chỉ làn RA.**

| Kênh relay | Vít tiếp điểm | Nối với | Chức năng | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| **CH1** | `COM1` + `NO1` | 2 chân nút **MỞ (OPEN)** trên remote **làn RA** | Mở barie làn RA | Song song nút gốc; **không** cắt/tháo nút gốc |
| **CH2** | `COM2` + `NO2` | 2 chân nút **ĐÓNG (CLOSE / 关)** trên **cùng remote làn RA** | Đóng barie làn RA | **Chỉ dùng cho auto-close**, mặc định **TẮT**; bật có giám sát sau khi đủ điều kiện an toàn |
| — | `NC1`, `NC2` | **Để trống** | — | Không dùng |
| — | — | **Làn VÀO** | **KHÔNG nối relay** | Làn VÀO vẫn xử lý nghiệp vụ nhưng không tới relay (`RELAY_ALLOWED_GATE_TYPES=out`) |

**Bất biến đấu dây:**
- Hai dây COM/NO **không phân cực**; relay chỉ đóng tiếp điểm khô — **không cấp thêm điện áp** vào mạch nút remote.
- **Không** đấu CH1 vào nút ĐÓNG/STOP; **không** đấu relay cho làn VÀO; **không** đấu nút STOP khi chưa có thiết kế an toàn.
- Thao tác chi tiết (xác định remote/nút, đo thông mạch, kiểm tra trước khi cấp điện): [HUONG_DAN_DAU_NOI_RELAY_REMOTE.md](HUONG_DAN_DAU_NOI_RELAY_REMOTE.md).

## 2. Cấu hình phần mềm khớp bảng đấu dây

| Biến môi trường | Giá trị hiện hành | Ý nghĩa |
| :--- | :--- | :--- |
| `RELAY_IN_PORT`, `RELAY_OUT_PORT` | `COM13` | Cùng một cổng COM duy nhất (LCUS-2) |
| `RELAY_IN_CHANNEL` | `1` | Legacy — làn VÀO bị chặn bởi `RELAY_ALLOWED_GATE_TYPES=out` |
| `RELAY_OUT_CHANNEL` | `1` | CH1 = **mở** làn RA |
| `RELAY_OUT_CLOSE_CHANNEL` | `2` | CH2 = **đóng** làn RA (chỉ auto-close) |
| `RELAY_ALLOWED_GATE_TYPES` | `out` | Relay từ chối `gate_type=in` |
| `GATE_BARRIER_HARDWARE_GATE_TYPES` | `out` | Backend chỉ gửi lệnh phần cứng cho làn RA |
| `RELAY_PULSE_SEC` | `0.5` | Độ dài xung mở/đóng |
| `RELAY_ALLOW_CLOSE_ACTIONS` | `0` | Chặn cứng `close`/`lock` ở relay |
| `GATE_BARRIER_ALLOW_CLOSE_ACTIONS` | `false` | Chặn cứng `close`/`lock` ở backend |
| `GATE_AUTO_CLOSE_ENABLED` | `false` | Auto-close **mặc định TẮT** |
| `RELAY_AUTO_CLOSE_ENABLED` | `0` | Auto-close **mặc định TẮT** ở relay |
| `RELAY_AUTO_CLOSE_CLEAR_SEC` | `3.0` | Camera phải xác nhận làn trống liên tục 3 s |
| `RELAY_ALLOW_AUTODETECT` | `0` | Không tự dò cổng COM khác |
| `RELAY_ALLOW_UNAUTHENTICATED` | `0` | Relay từ chối request thiếu token |
| `GATE_BARRIER_OUT_URL` | `http://127.0.0.1:8787/barrier` (host); Docker dev: `http://host.docker.internal:8787/barrier` | Backend → relay (Bearer `GATE_BARRIER_RELAY_TOKEN`) |
| `RELAY_HTTP_PORT` | `8787` | HTTP relay server lắng nghe localhost |

> **Không ghi secret trong tài liệu.** `GATE_BARRIER_RELAY_TOKEN` và `GATE_DEVICE_*` lấy từ `.env` của máy chạy (không commit).

## 3. Xung LCUS — hex đối chiếu

| Kênh | ON (đóng tiếp điểm) | OFF (nhả) | Kiểm tra checksum |
| :--- | :--- | :--- | :--- |
| CH1 (mở RA) | `A0 01 01 A2` | `A0 01 00 A1` | `0xA0 + ch + state` |
| CH2 (đóng RA) | `A0 02 01 A3` | `A0 02 00 A2` | `0xA0 + ch + state` |

Sinh bởi `build_lcus_command(channel, state)` trong `scripts/http_relay_server.py`: `[0xA0, ch, st, (0xA0 + ch + st) & 0xFF]`; ON luôn có OFF bảo đảm (`try/finally`, retry OFF, cờ `energized`, `/health`).

## 4. Luồng lệnh (kiểm chứng chéo)

| Bước | Thành phần | Ghi chú |
| :--- | :--- | :--- |
| 1 | AI `CAM_OUT_01` / backend `GateBarrierService` | Quyết định nghiệp vụ (chỉ làn RA) |
| 2 | `POST http://127.0.0.1:8787/barrier` (Bearer token) | `GATE_BARRIER_RELAY_TOKEN` |
| 3 | `http_relay_server.py` → `COM13` CH1 | Xung 0.5 s: ON → OFF bảo đảm |
| 4 | Auto-close (mặc định TẮT) | AI `lane-state` → Laravel `GateAutoCloseService` → `POST /lane-state` → relay chỉ đóng **CH2** khi clear sau `armed_at` + 3 s trống liên tục |
| 5 | Heartbeat/health | `GET http://127.0.0.1:8787/health` |

## 5. Kết nối khác (tham chiếu nhanh — không phải bảng đấu dây relay)

| Hạng mục | Giá trị hiện hành | Ghi chú |
| :--- | :--- | :--- |
| Camera làn VÀO | `CAM_IN_01` Imou 3K — RTSP `:554` (LAN `192.168.1.x`, `.12`) | Stream `:8554`; xem [ARCHITECTURE.md](../ARCHITECTURE.md) §6 |
| Camera làn RA | `CAM_OUT_01` Imou 3K — RTSP `:554` (`.13`) | Stream `:8554` |
| RFID làn VÀO | Hopeland S130L TCP/IP `192.168.1.116:9090` | Đã nghiệm thu trên bàn 6/6; **chưa lắp thực địa** |
| RFID làn RA | `RFID_OUT_01` — mặc định script NSSM `192.168.1.191:9090` | **Chưa xác nhận / chưa lắp** |
| HTTP relay | `127.0.0.1:8787` | Chỉ localhost |
| Backend dev (host) | `127.0.0.1:8000` (`php artisan serve`) | Xem [DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md) §9 |
| Docker dev (**DEV-ONLY**) | host `127.0.0.1:8000` → nginx `:80` → php-fpm `:9000`; relay `http://host.docker.internal:8787/barrier` | Compose dev tham chiếu, không production; chưa smoke Docker (không có Docker CLI) |
| MySQL | Host: `127.0.0.1:3306`, DB `kiosk_rental_system`; Docker dev: service `mysql` nội bộ (không publish port) | Redis nội bộ Docker |

## 6. Tài liệu lịch sử / superseded (không dùng để đấu dây)

| Tài liệu | Trạng thái | Lý do |
| :--- | :--- | :--- |
| [HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO.md](archive/HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO_2026-12-19.md) | **ARCHIVED** | Kịch bản cũ cho làn VÀO (trước 19/12), chưa từng triển khai; giữ lịch sử + banner |
| [PROJECT_STATUS bản 2026-12-19](archive/PROJECT_STATUS_2026-12-19.md) | **ARCHIVED** | Ảnh chụp lịch sử; còn nhắc COM13/COM14 thời kỳ cũ |
| [AUTO_CLOSE_LAN_RA_NOTES.md](AUTO_CLOSE_LAN_RA_NOTES.md) | Lịch sử thiết kế | Mapping hiện hành đúng; chỉ là ghi chú dev 19/12, auto-close mặc định TẮT |
| [HUONG_DAN_DAU_NOI_RELAY_REMOTE.md](HUONG_DAN_DAU_NOI_RELAY_REMOTE.md) | Chi tiết thao tác (còn đoạn cũ có banner) | Phần đầu đã cập nhật 19/12; các đoạn “phương án cũ trước 19/12” đã bị banner vô hiệu hoá — **bảng đấu dây chuẩn là file này** |

## 7. Kiểm chứng & cập nhật

- Grep mâu thuẫn (chỉ được phép còn trong câu lịch sử có banner/archive):
  - `CH1` + “làn VÀO”, `CH1` + “đóng/close”, `CH2` + “mở/open”, hoặc cổng serial khác `COM13` trong tài liệu hiện hành.
  - Bằng chứng Phase 6: `logs/checkpoint/p6/p6-e_wiring_audit.txt`.
- Khi đổi cấu hình relay/COM/kênh: sửa **file này trước**, rồi `.env.example`, `scripts/install_edge_services_nssm.ps1`, `docs/DEPLOYMENT_PLAN.md`, wiki; chạy `powershell ./scripts/verify_governance.ps1` và `git diff --check`.
- Tuyệt đối không kích xung khi chưa xác nhận dây: dry-run `RELAY_DRY_RUN=1`, sau đó mới thử từng kênh theo [HUONG_DAN_DAU_NOI_RELAY_REMOTE.md](HUONG_DAN_DAU_NOI_RELAY_REMOTE.md).
