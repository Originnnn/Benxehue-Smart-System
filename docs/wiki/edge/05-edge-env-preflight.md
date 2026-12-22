# Edge 05 — Nạp `.env` & kiểm tra tiền vận hành (Edge Env & Preflight)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Hai module giải quyết **cùng một lỗi vận hành** (`PITFALL-EDGE-03` lỗi 2):

1. `edge_env.py` — nạp `.env` vào `os.environ` cho các script edge chạy độc lập.
2. `edge_preflight_check.py` — 11–12 mắt xích kiểm tra trước khi bấm nút vận hành thật.

Thiếu chúng: script chạy tay không có `GATE_DEVICE_API_KEY` → `401`; hoặc cắm điện xong tưởng chạy được nhưng barie không nhảy.

---

## 2. Cơ chế

### 2.1 `edge_env.py` — nạp không ghi đè

`scripts/edge_env.py`:

| Hàm | Vai trò | Dòng |
| :--- | :--- | :--- |
| `parse_env_file()` | Đọc `KEY=VALUE`, bỏ comment, bỏ `export `, bỏ nháy bao ngoài | `:21-42` |
| `candidate_env_paths()` | 3 đường dẫn theo thứ tự ưu tiên | `:45-51` |
| `load_dotenv(override=False)` | Nạp file **đầu tiên** tìm thấy | `:54-68` |

**Thứ tự ưu tiên** (`:47-51`):

1. `kiosk_rental/.env`
2. `.env` (gốc repo)
3. `scripts/.env`

**Nguyên tắc không ghi đè** (`:64-66`): `if override or key not in os.environ` — biến do NSSM (`AppEnvironmentExtra`) hoặc shell gán có quyền ưu tiên cao nhất.

Docstring (`:9-11`): "bơm vào `os.environ` theo nguyên tắc **không ghi đè** biến đã tồn tại — nhờ vậy biến do NSSM (`AppEnvironmentExtra`) hoặc shell gán vẫn có quyền ưu tiên cao nhất."

### 2.2 `edge_preflight_check.py` — 11 mắt xích + 1 tuỳ chọn

`scripts/edge_preflight_check.py:326-348`:

| # | Check | Kiểm gì |
| :--- | :--- | :--- |
| 1 | `Nạp cấu hình .env` | `load_dotenv()` có trả về nguồn không |
| 2 | `check_gate_api_key` | `GATE_DEVICE_API_KEY` có set |
| 3 | `check_backend_reachable` | Laravel API có phản hồi |
| 4 | `check_backend_auth` | HMAC có được chấp nhận |
| 5 | `check_barrier_driver` | `GATE_BARRIER_DRIVER` có phải `http_relay` |
| 6 | `check_barrier_endpoints` | URL relay của làn có cấu hình |
| 7 | `check_relay_server` | `http_relay_server` có sống |
| 8 | `check_relay_token` | `GATE_BARRIER_RELAY_TOKEN` khớp |
| 9 | `check_reader_code` | `RFID_READER_CODE` khớp seeder |
| 10 | `check_rf_profile` | Vùng tần/công suất hợp quy |
| 11 | `check_tags` | Có tem RFID active trong whitelist |
| 12 (tuỳ chọn) | `check_reader` | Kết nối được đầu đọc thật (bỏ qua bằng `--skip-reader`) |

### 2.3 Đầu ra

`edge_preflight_check.py:350-375`:

- In header 78 ký tự với làn, mã đầu đọc, backend API, transport (`:350-357`).
- Mỗi check in `[ĐẠT]` hoặc `[KHÔNG ĐẠT]` + gợi ý khắc phục (`:359-363`).
- Không có check fail → `KẾT LUẬN: ĐẠT`, exit `0` (`:367-369`).
- Có fail → liệt kê từng mắt xích, exit `1` (`:371-375`).

### 2.4 CLI

`edge_preflight_check.py:378-385`: `--gate {in,out}` (mặc định `in`), `--skip-reader`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Không ghi đè env | Docstring: "biến do NSSM (AppEnvironmentExtra) hoặc shell gán vẫn có quyền ưu tiên cao nhất" | `edge_env.py:9-11` |
| 3 đường dẫn `.env` | `[CẦN XÁC NHẬN]` — không có comment giải thích thứ tự | `edge_env.py:45-51` |
| Chỉ nạp file đầu tiên | `[CẦN XÁC NHẬN]` — không có comment; nghĩa là nếu `kiosk_rental/.env` tồn tại thì `scripts/.env` bị bỏ qua hoàn toàn | `edge_env.py:59-67` |
| 11 mắt xích | `[CẦN XÁC NHẬN]` — không có tài liệu liệt kê lý do từng mắt xích | `edge_preflight_check.py:329-346` |
| `--skip-reader` | `[CẦN XÁC NHẬN]` — không có comment; có vẻ để chạy preflight khi chưa cắm đầu đọc | `edge_preflight_check.py:347-348` |
| Exit code 0/1 | `[CẦN XÁC NHẬN]` — chuẩn CI, không có comment | `edge_preflight_check.py:369,375` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 2 | Chạy tay không nạp `.env` → `GATE_DEVICE_API_KEY` rỗng → `401`. `edge_env.py` sinh ra để chặn lỗi này | `known-pitfalls.md` (edge); `edge_env.py:5-7` |
| Chỉ nạp 1 file | Nếu `kiosk_rental/.env` tồn tại nhưng thiếu biến edge, `scripts/.env` **không** được đọc | `edge_env.py:59-67` |
| `parse_env_file` không xử lý multiline | Giá trị có `\n` (vd private key) sẽ bị cắt | `edge_env.py:26-39` |
| `parse_env_file` không expand `${VAR}` | Không hỗ trợ tham chiếu biến trong `.env` | `edge_env.py:21-42` |
| Preflight không kiểm DB | Không kiểm `gate_cameras` / `gate_readers` có đúng `camera_code`/`reader_code` | `edge_preflight_check.py:329-346` |
| Preflight không kiểm NSSM | Không kiểm 9 service NSSM có `RUNNING` | `edge_preflight_check.py:329-346` |
| `check_tags` chỉ đếm | Nếu whitelist rỗng, chỉ cảnh báo chứ không chặn (`:320-323`) | `edge_preflight_check.py:320-323` |
| Không kiểm camera | Không có check RTSP camera sống | `edge_preflight_check.py:329-346` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test preflight | **không có** test riêng cho `edge_preflight_check.py` (grep 2026-12-11) | `[CẦN XÁC NHẬN]` |
| Test edge_env | **không có** test riêng cho `edge_env.py` (grep 2026-12-11) | `[CẦN XÁC NHẬN]` |
| Tổng test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |
| Số mắt xích bắt buộc | 11 | `edge_preflight_check.py:329-346` |
| Số mắt xích tuỳ chọn | 1 | `edge_preflight_check.py:347-348` |
| Số đường dẫn `.env` | 3 | `edge_env.py:47-51` |
| Exit code đạt | 0 | `edge_preflight_check.py:369` |
| Exit code không đạt | 1 | `edge_preflight_check.py:375` |

---

## 6. Giới hạn

1. **Chưa chạy preflight trên phần cứng thật** — `known-pitfalls.md` (edge) ghi "chưa có dữ liệu thực địa".
2. **Chưa xác nhận** 11 mắt xích có đủ cho go-live. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** vì sao chỉ nạp 1 file `.env`. `[CẦN XÁC NHẬN]`
4. **Chưa có check** cho NSSM service state và camera RTSP. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** `parse_env_file` xử lý đúng mọi `.env` thực tế của dự án. `[CẦN XÁC NHẬN]`
