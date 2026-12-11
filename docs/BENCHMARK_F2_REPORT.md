# Báo cáo Kiểm thử Tải Edge ALPR — Giai đoạn F2 (Pre-Matrix)

> **Trạng thái:** Đang kiểm chuẩn công cụ đo trước khi chạy 3×10 phút (`gpu`, `igpu`, `cpu`) và ma trận dài 7 giờ.  
> **Ràng buộc tuân thủ:** Không sửa code nghiệp vụ (`ai_service/`, `kiosk_rental/`, `mobile_app/`).

---

## 1. Lỗi mở cần theo dõi (OPEN Bugs)

### `F2-BUG-01` — Đóng băng pipeline 11–14s khi lazy-load `EasyOCR` + `PyTorch` lần đầu `[OPEN — Chưa sửa]`
- **Vị trí:** `ai_service/ocr_engine.py:145–157` (`_get_easyocr_fallback`), kích hoạt tại `537–545` (Pass 3 fallback).
- **Mô tả lỗi:**
  - Khi `FastPlateOCR` trả về ít hơn ngưỡng tin cậy / sai format ở một khung hình biên, `PlateOcrEngine` gọi `_get_easyocr_fallback()` để `import easyocr` và khởi tạo `easyocr.Reader(['en'], gpu=False)` đồng bộ ngay trong luồng `process_frame()`.
  - Tác vụ nạp PyTorch + CRAFT/CRNN CPU này làm worker **đóng băng 11–14 giây**, RSS tăng vọt `+440–600 MB`, FPS rơi về `0.0` (telemetry stale > 10s), và **bỏ lọt hoàn toàn xe đang đi qua barie** trong cửa sổ đó.
- **Bằng chứng thực nghiệm:**
  - Lượt `gpu` 10m (`runs/benchmark_edge_load_f2_10m/benchmark_gpu_20261211_080810.csv`): tại `elapsed = 100–110s`, `ram_alpr_out_mb` tăng `403.0 → 931.36 MB`, `fps_out = 0.0` → **sót `51H15268` vòng 1** (`CAM_OUT_01`, mốc `84.6–96.5s`). Sang vòng 2 (khi EasyOCR đã nằm sẵn trong RAM) thì bắt chuẩn `51H15268` (`conf=0.993`, `HTTP 201`).
  - Lượt `cpu` 10m (`runs/benchmark_edge_load_f2_10m/benchmark_cpu_20261211_075725.csv`): tại `elapsed = 115–125s`, `ram_alpr_out_mb` tăng `244.7 → 1047.45 MB`, `fps_out = 0.0` → **sót `51H15268` vòng 1**.
  - Kiểm tra DB (`vehicle_events`, `vehicle_entries_exits`) & `laravel.log` xác nhận không có request nào gửi lên trong cửa sổ đó; dữ liệu DB cũ hoàn toàn không gây ảnh hưởng.
- **Quyết định hiện tại:** Giữ nguyên **OPEN (Chưa sửa)** để đo trung thực hành vi hiện tại của code nghiệp vụ; khi đối chiếu kết quả các lượt đo F2 sẽ **đánh dấu riêng** các xe bị sót trùng cửa sổ nạp EasyOCR.

---

## 2. Kết quả Probe 60s Điều tiết 20 FPS bằng Wrapper (`scripts/benchmark_edge_load.py`)

- **Cơ chế:** Không sửa `ai_service/stream_reader.py`; wrapper `--stream-wrapper` bật `timeBeginPeriod(1)` trên Windows và điều tiết `_stop_event.wait()` theo deadline tuyệt đối `t0 + frame_idx / 20.0` (chỉ áp dụng khi chạy qua công cụ đo).
- **Mục tiêu đạt:** `source_fps_real_cum` trong khoảng **`19.8 – 20.2 FPS`**.

| Chế độ (`60s`) | Camera | FPS nguồn thực (`cum` / `win`) | Frame cuối | Video thật vs Đồng hồ (`drift`) | `decode_p50` / `decode_p95` | `inter_frame_p50` | Đạt `19.8–20.2` | File CSV |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Không tải (`stream_probe`)** | `CAM_IN_01` | **`20.01`** / `19.87` | `1261 / 9712` | `63.05s` vs `62.98s` (`-0.07s`) | `11.51` / `15.39 ms` | `50.07 ms` | **ĐẠT** | `runs/benchmark_edge_load_f2_stream_probe_20fps/benchmark_stream_probe_20261211_084626.csv` |
| **Không tải (`stream_probe`)** | `CAM_OUT_01` | **`20.00`** / `19.76` | `1259 / 7736` | `62.95s` vs `62.90s` (`-0.05s`) | `11.67` / `15.42 ms` | `49.99 ms` | **ĐẠT** | *(nt)* |
| **GPU (`gpu`)** | `CAM_IN_01` | **`20.00`** / `19.91` | `1405 / 9712` | `70.25s` vs `70.19s` (`-0.06s`) | `17.22` / `27.51 ms` | `49.73 ms` | **ĐẠT** | `runs/benchmark_edge_load_f2_stream_probe_20fps/benchmark_gpu_20261211_084809.csv` |
| **GPU (`gpu`)** | `CAM_OUT_01` | **`20.01`** / `19.95` | `1403 / 7736` | `70.15s` vs `70.08s` (`-0.07s`) | `15.81` / `25.54 ms` | `50.04 ms` | **ĐẠT** | *(nt)* |
| **CPU-only (`cpu`)** | `CAM_IN_01` | **`20.00`** / `19.93` | `1355 / 9712` | `67.75s` vs `67.69s` (`-0.06s`) | `18.50` / `35.44 ms` | `50.79 ms` | **ĐẠT** | `runs/benchmark_edge_load_f2_stream_probe_20fps/benchmark_cpu_20261211_084951.csv` |
| **CPU-only (`cpu`)** | `CAM_OUT_01` | **`20.00`** / `19.96` | `1353 / 7736` | `67.65s` vs `67.59s` (`-0.06s`) | `17.86` / `39.87 ms` | `48.88 ms` | **ĐẠT** | *(nt)* |

---

## 3. Trạng thái `cpu_temp_c` & Lượt đo 10 phút (`gpu`, `igpu`, `cpu` @ 20 FPS)
- **Kiểm tra cảm biến nhiệt độ CPU lúc `08:51` (`11/12/2026`):**
  - `http://127.0.0.1:8085/data.json` → `unreachable: ConnectTimeout` (không có tiến trình hay cổng `8085` đang mở).
  - `winget list` cho `LibreHardwareMonitor` / `HWiNFO` → chưa cài đặt trên máy; WMI `root\LibreHardwareMonitor`, `root\OpenHardwareMonitor`, `MSAcpi_ThermalZoneTemperature` và `\Thermal Zone Information(*)\Temperature` đều trống.
- **Lượt 10 phút (`gpu`, `igpu`, `cpu` @ 20 FPS):** **Đang tạm dừng chờ xác nhận `cpu_temp_c` có số** (sau khi bạn cài/bật LibreHardwareMonitor Remote Web Server cổng `8085`, hoặc xác nhận cho chạy 3×10 phút không cần `cpu_temp_c`).
