# ALPR 07 — Cầu nối RTSP → MJPEG (Stream Server)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Hai việc:

1. **Đọc RTSP** từ camera IP (Imou) và giữ frame mới nhất trong bộ nhớ.
2. **Phục vụ HTTP** 3 endpoint: `/health`, `/snapshot/{cam}`, `/stream/{cam}` (MJPEG) — để trình duyệt xem được camera mà không cần plugin RTSP.

Thiếu nó: Gate Monitor không hiển thị được hình camera; AI Service không có frame để xử lý.

---

## 2. Cơ chế

### 2.1 Camera mặc định

`ai_service/stream_server.py:47-58`:

| Camera | `gate_type` | `ip_address` |
| :--- | :--- | :--- |
| `CAM_IN_01` | `in` | `192.168.1.12` |
| `CAM_OUT_01` | `out` | `192.168.1.13` |

### 2.2 Thứ tự ưu tiên cấu hình — 5 tầng

`stream_server.py:85-135`:

| Ưu tiên | Nguồn | Dòng |
| :--- | :--- | :--- |
| 1 (cao nhất) | CLI `--in-url` / `--out-url` | `:124-127` |
| 2 | OS env `CAM_IN_01_RTSP` / `CAM_OUT_01_RTSP` | `:117-122` |
| 3 | `kiosk_rental/.env` | `:111-115` |
| 4 | SQLite `gate_cameras` | `:94-109` |
| 5 (thấp nhất) | `DEFAULT_CAMERAS` | `:92` |

Sau khi chọn, `normalize_rtsp_url()` encode `@` trong mật khẩu thành `%40` (`:130`), và `ip_address` được suy lại từ hostname của URL (`:131-133`).

### 2.3 `RTSPStreamReader` — tham số

`ai_service/stream_reader.py:50-65`:

| Tham số | Mặc định | Dòng |
| :--- | :--- | :--- |
| `reconnect_delay` | `3.0s` | `:50` |
| `max_reconnect_attempts` | `10` | `:51` |
| `buffer_size` | `1` | `:52` |
| `connect_timeout_sec` | `5.0s` | `:53` |
| `loop_file` | `True` | `:54` |
| `max_consecutive_drops` | `5` | `:55` |

### 2.4 Kết nối RTSP — ép TCP

`stream_reader.py:122-175`:

- `OPENCV_FFMPEG_CAPTURE_OPTIONS = "rtsp_transport;tcp|timeout;{timeout_us}"` (`:135`) — comment: "Ép FFmpeg dùng RTSP qua TCP (tránh vỡ hình Imou) và timeout 5s không treo thread".
- `CAP_PROP_OPEN_TIMEOUT_MSEC` / `CAP_PROP_READ_TIMEOUT_MSEC` = `5000` (`:139-143`).
- `CAP_PROP_BUFFERSIZE = 1` (`:159`) — comment: "Ép kích thước buffer = 1 để loại bỏ đệm cũ".

### 2.5 `normalize_rtsp_url()`

`stream_reader.py:107-120`: nếu URL có `> 1` dấu `@` → tách phần auth, thay `@` trong password bằng `%40`. Xử lý trường hợp mật khẩu camera chứa `@`.

### 2.6 HTTP handler — 3 endpoint

`stream_server.py:525-611`:

| Path | Hành vi | Dòng |
| :--- | :--- | :--- |
| `/health` hoặc `/` | JSON health payload, **không cần auth** | `:532-543` |
| `/snapshot/{cam}` | 1 frame JPEG | `:545-560` |
| `/stream/{cam}` | `multipart/x-mixed-replace; boundary=frame` | `:562-…` |

Mọi path khác `/health` đều phải qua `_is_authorized()` (`:527-530`).

### 2.7 Xác thực stream

`stream_server.py:448,453-460`: token lấy từ `STREAM_SERVER_TOKEN` env hoặc tham số; header chấp nhận `X-Stream-Token` hoặc `X-Gate-Api-Key`. Token rỗng → cho qua tất cả (`:454-455`).

### 2.8 Overlay

`MAX_OVERLAY_BODY_BYTES = 65536` (`:60`) — giới hạn body POST overlay 64 KB.

### 2.9 Khởi động

`stream_server.py:619-639`: `--host 127.0.0.1`, `--port 8554`, `--fps 20.0`. `ReusableThreadingHTTPServer` với `allow_reuse_address = True`, `daemon_threads = True` (`:614-616`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Ép RTSP qua TCP | Comment: "tránh vỡ hình Imou" | `stream_reader.py:132` |
| `BUFFERSIZE = 1` | Comment: "loại bỏ đệm cũ" | `stream_reader.py:158` |
| 5 tầng ưu tiên cấu hình | Comment: "theo thứ tự ưu tiên: CLI > OS ENV > .env > SQLite > Mặc định" | `stream_server.py:91` |
| MJPEG thay vì WebRTC/HLS | `[CẦN XÁC NHẬN]` — không có ADR; `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở | `stream_server.py:562-611` |
| Port `8554` | `[CẦN XÁC NHẬN]` — trùng port RTSP chuẩn nhưng đây là HTTP | `stream_server.py:622` |
| `/health` không cần auth | `[CẦN XÁC NHẬN]` — không có comment | `stream_server.py:527` |
| `MAX_OVERLAY_BODY_BYTES = 65536` | `[CẦN XÁC NHẬN]` — không có comment | `stream_server.py:60` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Token rỗng = mở toàn bộ | Nếu `STREAM_SERVER_TOKEN` không set, ai cũng xem được camera bến xe | `stream_server.py:454-455` |
| `/health` lộ thông tin | Trả health payload không cần auth — có thể lộ IP camera | `stream_server.py:532-543` |
| MJPEG tốn băng thông | Mỗi client giữ 1 kết nối liên tục; 5 client × 20 FPS × 960×540 là rất nặng | `stream_server.py:562-611`; `[CẦN XÁC NHẬN]` |
| `max_reconnect_attempts = 10` | Sau 10 lần thất bại, reader dừng — không tự phục hồi cho đến khi restart service | `stream_reader.py:51` |
| `normalize_rtsp_url` chỉ xử lý `@` | Không encode các ký tự đặc biệt khác (`#`, `?`, `/`) trong mật khẩu | `stream_reader.py:107-120` |
| SQLite path cứng | `kiosk_rental/database/database.sqlite` — nếu production dùng MySQL thì tầng 4 vô hiệu | `stream_server.py:94` |
| `--fps 20.0` | Nếu camera chỉ 15 FPS, server vẫn cố đẩy 20 → lặp frame | `stream_server.py:623` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test stream | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Số endpoint | 3 | `stream_server.py:532,545,562` |
| Port mặc định | 8554 | `stream_server.py:622` |
| FPS mặc định | 20.0 | `stream_server.py:623` |
| Timeout kết nối | 5.0s | `stream_reader.py:53` |
| Số lần reconnect | 10 | `stream_reader.py:51` |
| Giới hạn overlay body | 65,536 bytes | `stream_server.py:60` |
| Số tầng cấu hình | 5 | `stream_server.py:85-135` |

---

## 6. Giới hạn

1. **Chưa đo** băng thông MJPEG thực tế với 2 camera. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** `STREAM_SERVER_TOKEN` có được set trong production. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** lý do chọn MJPEG thay vì WebRTC/HLS. `[CẦN XÁC NHẬN]`
4. **Chưa kiểm chứng** với camera Imou thật — toàn bộ test dùng file video. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** hành vi sau 10 lần reconnect thất bại — có tự khởi động lại không. `[CẦN XÁC NHẬN]`
