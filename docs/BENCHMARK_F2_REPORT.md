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

## 3. Kết quả 3 lượt 10 phút (`gpu`, `igpu`, `cpu`) với nguồn 20 FPS & `cpu_temp_c` thực tế

- **Cảm biến nhiệt độ CPU (`http://127.0.0.1:8085/data.json`):** Đã bật LibreHardwareMonitor, đọc `Core (Tctl/Tdie)` (`status=ok` trên cả 3 lượt).
- **Kiểm tra trình duyệt trước mỗi lượt:** PDH GPU Engine xác nhận `brave.exe` / trình duyệt = `0.0%` GPU trước cả 3 lượt.
- **Tốc độ nguồn thực (`stream_wrapper`):** Cả `CAM_IN_01` và `CAM_OUT_01` đạt **`20.00 FPS`** (`drift = -0.03s .. -0.07s` trên `>600s`) ở cả 3 chế độ, đi hết **Vòng 1 + nửa đầu Vòng 2** (`CAM_IN_01` đến `~frame 2394–2438/9712`; `CAM_OUT_01` đến `~frame 4368–4412/7736`).

| Chỉ số (Post-warmup 9 phút) | `gpu` (RTX 3050 DML) | `igpu` (AMD Radeon DML) | `cpu` (`CPUExecutionProvider`) |
| :--- | :---: | :---: | :---: |
| **Worker sống (`IN` / `OUT`)** | `108/108` / `108/108` | `108/108` / `108/108` | `108/108` / `108/108` |
| **CPU tổng (Avg / Peak)** | `54.54%` / `85.20%` | `60.60%` / `86.10%` | `96.22%` / `99.60%` |
| **CPU Temp Peak (`LHM`)** | `102.8 °C` *(baseline `85.3 °C`)* | `102.9 °C` *(baseline `91.1 °C`)* | `102.0 °C` *(baseline `92.3 °C`)* |
| **GPU Temp Peak (`nvidia-smi`)** | `53.0 °C` | `49.0 °C` | `47.0 °C` |
| **RAM Peak / Stack RSS Peak** | `13829.12` / `2524.78 MB` | `13062.26` / `2460.31 MB` | `12811.87` / `2218.03 MB` |
| **PDH GPU Engine (`IN` / `OUT`)** | RTX `11.86%` / `11.25%` | Radeon `25.85%` / `25.12%` | `0.0%` / `0.0%` |
| **FPS IN (`p5 / p50 / p95`)** | `8.46 / 9.85 / 10.03` | `6.07 / 9.40 / 9.89` | `2.97 / 4.75 / 5.90` |
| **FPS OUT (`p5 / p50 / p95`)** | `8.10 / 9.86 / 10.04` | `7.47 / 9.46 / 9.84` | `3.25 / 4.80 / 5.82` |
| **Độ trễ khung IN (`p50 / p95`)** | `41.35 / 67.86 ms` | `58.71 / 100.83 ms` | `155.65 / 266.85 ms` |
| **Độ trễ khung OUT (`p50 / p95`)** | `39.22 / 64.21 ms` | `57.04 / 90.71 ms` | `153.83 / 240.99 ms` |
| **Độ trễ quyết định (`p50 / p95`)** | `392.43 / 472.06 ms` | `429.31 / 635.21 ms` | `626.22 / 768.94 ms` |
| **Sự kiện (`IN` / `OUT`, 100% 201)** | `13` / `11` | `14` / `11` *(1 event warmup `http_status=""`)* | `13` / `10` |

### Đối chiếu xe theo vị trí frame thật (`video_loop` & `frame_pos`)
- **Ground truth trong cửa sổ `600s` @ `20 FPS`:**
  - `CAM_IN_01`: **14 xe** (`12` xe Vòng 1 + `2` xe đầu Vòng 2: `75C06314@~145`, `75A26747@~1200`).
  - `CAM_OUT_01`: **12 xe rõ biển** (`8` xe Vòng 1 + `4` xe Vòng 2: `43H29790@~1060`, `51H15268@~1880`, `75H05705@~2830`, `75H00832@~3830`; không tính 2 ca biên sát mép ở đầu clip `29E56471` & `173.4s`).

| Chế độ | `CAM_IN_01` (so với 14 xe) | `CAM_OUT_01` (so với 12 xe rõ biển) | Ghi chú sót / nhầm / EasyOCR |
| :--- | :---: | :---: | :--- |
| **`gpu`** | **`13 / 14`** (0 lặp) | **`11 / 12`** (0 lặp) | - **`51H15268` (Vòng 1, `84.6–96.5s`):** **`[SÓT DO NẠP EASYOCR — F2-BUG-01]`** (`t=90s`, `out_pos=L1@97.2s`, `fps_out=0.0`, RAM `405→850 MB`). Sang Vòng 2 bắt chuẩn tại `frame 1876`.<br>- `CAM_IN_01`: sót `75H06644` (`L1@235.4–239.9s`).<br>- `CAM_OUT_01` Vòng 2: `75H05705` đọc nhầm 1 ký tự thành `15H05705` (`frame 2828`). |
| **`igpu`** | **`14 / 14`** (0 lặp) | **`11 / 12`** (0 lặp) | - **`51H15268` (Vòng 1, `84.6–96.5s`):** **`[SÓT DO NẠP EASYOCR — F2-BUG-01]`** (`t=90s`, `out_pos=L1@96.15s`, `fps_out=0.0`, RAM `225→1033 MB`). Sang Vòng 2 bắt chuẩn tại `frame 1878`. |
| **`cpu`** | **`13 / 14`** (0 lặp) | **`10 / 12`** (0 lặp) | - **`51H15268` (Vòng 1, `84.6–96.5s`):** **`[SÓT DO NẠP EASYOCR — F2-BUG-01]`** (`t=95s`, `out_pos=L1@100.3s`, `fps_out=0.0`, RAM `232→661 MB`). Sang Vòng 2 bắt chuẩn tại `frame 1888`.<br>- `CAM_IN_01`: sót `75H06644` (`L1@235.4–239.9s`).<br>- `CAM_OUT_01` Vòng 2: sót `75H05705` (`L2@133.7–143.3s`) do FPS CPU thấp (`~4.8 FPS`). |

- **Đường dẫn dữ liệu 10 phút @ 20 FPS:**
  - `gpu`: `runs/benchmark_edge_load_f2_10m_20fps/benchmark_gpu_20261211_090449.csv` | `_events.csv` | `.summary.json`
  - `igpu`: `runs/benchmark_edge_load_f2_10m_20fps/benchmark_igpu_20261211_091647.csv` | `_events.csv` | `.summary.json`
  - `cpu`: `runs/benchmark_edge_load_f2_10m_20fps/benchmark_cpu_20261211_092735.csv` | `_events.csv` | `.summary.json`

---

## 4. Kết luận & Trạng thái Nghiệm thu F2 (Dừng Ma trận dài)

- **Mục 6 (Ma trận tải dài 7 giờ — `2×30m` mỗi chế độ + `4h` liên tục):** **CHƯA ĐẠT / DỪNG** do quá nhiệt phần cứng trên laptop đo:
  - Nhiệt độ CPU lúc rảnh (`Core (Tctl/Tdie)` qua LHM): **`84.9 – 95.5 °C`**.
  - Nhiệt độ CPU khi vào tải ở cả 3 chế độ (`gpu`, `igpu`, `cpu`): **`101.1 – 102.9 °C`** (`100%` thời gian `> 95 °C` và `>= 100 °C`).
  - Lượt chạy thử `igpu` 30 phút có bảo vệ nhiệt (`--max-cpu-temp 100 --max-cpu-temp-sec 120`, `runs/benchmark_edge_load_f2_igpu_30m/benchmark_igpu_20261211_095241.csv`) đã **tự ngắt an toàn ở `elapsed = 130.0s`** sau **`125.0s`** liên tục `>= 100.0 °C` (đỉnh `102.5 °C`, xung thực tế LHM vẫn giữ boost `3456 – 3984 MHz`, TB `3673.8 MHz`).
- **Tính chất dữ liệu 10 phút ở Mục 3:** Các số liệu `gpu`, `igpu`, `cpu` 10 phút là **kết quả tạm thời**, được đo trên laptop đang ở trạng thái quá nhiệt; chỉ dùng để tham chiếu tương đối và cần đo lại Mục 6 trên máy PC bốt / phần cứng tản nhiệt đạt chuẩn.
- **Giới hạn `FPS p50 ~10 FPS` khi nguồn `20 FPS`:** Do giới hạn chủ đích từ cấu hình chu kỳ đọc (`--interval 0.10` trong `ai_service/alpr_pipeline.py:1036` và `--alpr-interval 0.10` trong `scripts/benchmark_edge_load.py:262`), không phải nghẽn phần cứng ở `gpu`/`igpu`.
- **`F2-BUG-01` (EasyOCR lazy-load):** Vẫn giữ trạng thái **OPEN — Chưa sửa**.
