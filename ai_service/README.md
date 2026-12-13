# Module Thu nhận Video & Xử lý Hình ảnh Cổng Bến xe (AI Service)

Thư mục này chứa các module Python phục vụ thu nhận luồng video RTSP trực tiếp từ camera Imou Bullet 2E tại bốt bảo vệ cổng Vào/Ra Bến xe Huế và bộ công cụ trích xuất dữ liệu hình ảnh.

---

## 1. Cài đặt Môi trường
Cài đặt các gói thư viện cần thiết:
```bash
pip install -r requirements.txt
```

---

## 2. Hướng dẫn Sử dụng

### A. Đọc luồng RTSP thời gian thực (`stream_reader.py`)
Module này chạy đa luồng (Threaded Frame Grabber) giúp loại bỏ hoàn toàn độ trễ tích lũy trong bộ đệm video của OpenCV, tự động kết nối lại khi mạng LAN bến xe chập chờn.

* **Cú pháp kiểm tra luồng RTSP:**
```bash
python stream_reader.py --url "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --name "CAM_IN_01"
```

* **Hiển thị giao diện xem thử trực tiếp (GUI):**
```bash
python stream_reader.py --url "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --name "CAM_IN_01" --display
```

---

### B. Trích xuất khung hình tự động tạo Dataset (`extract_frames.py`)
Công cụ trích xuất ảnh từ file video hoặc luồng RTSP, tích hợp bộ lọc độ mờ (Laplacian Variance) để tự động loại bỏ các khung hình bị rung nhòe khi xe di chuyển nhanh.

* **Trích xuất từ file video đã quay tại bến (Ban ngày):**
```bash
python extract_frames.py --source "path/to/video_ban_ngay.mp4" --condition day --output dataset/raw --max 150
```

* **Trích xuất từ file video ban đêm (có đèn Spotlight):**
```bash
python extract_frames.py --source "path/to/video_ban_dem.mp4" --condition night --output dataset/raw --max 100
```

* **Trích xuất từ luồng RTSP trực tiếp:**
```bash
python extract_frames.py --source "rtsp://admin:BXHue@2026@192.168.1.101:554/cam/realmonitor?channel=1&subtype=0" --condition rain --output dataset/raw
```

* **Cấu trúc dữ liệu đầu ra:**
```
dataset/raw/
├── day/
│   ├── day_20261028_091520_0001.jpg
│   ├── day_20261028_091522_0002.jpg
│   └── metadata.json
├── night/
└── rain/
```

---

## 3. Biến môi trường VẬN HÀNH QUAN TRỌNG (ALPR Edge)

| Biến môi trường | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `ALPR_ALLOW_MOCK` | `0` | Chỉ `1` mới cho phép Detector/OCR rơi về mock heuristic khi thiếu weights/lỗi nạp (kèm log WARNING). Ở production **phải để trống/0** — sai cấu hình phải fail-fast, không chạy giả. |
| `ALPR_OFFLINE_DB_DIR` | `ai_service/data/offline_queue` | Thư mục hàng đợi SQLite offline (`edge_offline_alpr_<camera>.db`), tách hoàn toàn khỏi web root `kiosk_rental/public/snapshots/`. |
| `ALPR_OFFLINE_MAX_EVENT_AGE_SEC` | `300` | TTL tối đa của event trong hàng đợi. Event cũ hơn TTL **không được POST lại** (tránh mở barie muộn) mà chuyển sang bảng `offline_camera_events_dead_letter` với `reason="expired_ttl"`. |
| `ALPR_ENABLE_EASYOCR_FALLBACK` | `0` | Mặc định TẮT để tránh F2-BUG-01 (EasyOCR freeze 11–14s giữa ca trực). Chỉ `1` mới preload EasyOCR **trong `__init__`**; không bao giờ lazy-load tại frame. |
| `ALPR_STATIONARY_FALLBACK_HITS` | `6` | Số lần xe đứng chờ trong `trigger_zone` (không lùi) trước khi phát sự kiện `UNVERIFIED` cho trực ban xử lý thay vì kẹt im lặng. |
| `ALPR_DEVICE` | `auto` | `auto`/`gpu`/`cpu` — chọn thiết bị suy luận, vẫn giữ fallback GPU→CPU trong `device_utils.py`. |

### Chính sách hàng đợi Offline (P0-2)

```text
HTTP 2xx                  -> xóa row khỏi offline_camera_events (đã gửi thành công)
HTTP 408 / 429 / 5xx      -> DỪNG batch, giữ nguyên row để thử lại sau
HTTP 4xx khác (400/401/403/422)
                          -> chuyển sang offline_camera_events_dead_letter
                             (payload_json, created_at, http_status, error_preview, reason, failed_at)
                             + log ERROR kèm camera_code; KHÔNG chặn row hợp lệ phía sau
Event quá TTL             -> dead-letter reason="expired_ttl", KHÔNG POST (chống mở barie muộn)
```

SQLite dùng `PRAGMA journal_mode=WAL` + `PRAGMA busy_timeout=5000`; `send_to_laravel()` nhận 2xx chỉ
đánh thức worker nền (`threading.Event`), **không** flush đồng bộ trong luồng frame.

### Lệnh đo đạc / đánh giá trung thực

```bash
# Đánh giá mAP trên dataset ĐÃ CÓ NHÃN (fail-fast nếu thiếu weights/ultralytics/metric key)
python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.pt --data datasets/hue_bus_station_field/yolo_plate_crop/data.yaml --split val --out-json runs/eval_baseline/eval_best_hue_gate_yolo_plate_crop_val.json

# Chạy end-to-end trên clip (không gửi API) + ghi FPS/số event/biển số/SHA-256 weights
python ai_service/alpr_pipeline.py --video "docs/demo_videos/CAM_IN_01_Highlight_98s.mp4" --camera CAM_IN_01 --gate in --no-api --no-overlay --benchmark-json runs/eval_baseline/benchmark_CAM_IN_01_Highlight_98s.json
```

> **Lưu ý trung thực số liệu**: chỉ báo cáo các tập ĐÃ CÓ NHÃN. Tập
> `datasets/hue_gate_weather/` còn 201 ảnh chưa gán nhãn (`needs_review_manifest.json`) —
> tuyệt đối không dùng để chấm mAP hay tự gán nhãn.


---

## 4. Weights & xác minh SHA-256 (không commit file nhị phân)

- File `.pt/.onnx` **không commit vào git** (xem `.gitignore`). Nguồn phân phối: release artifact/archive nội bộ; copy vào `ai_service/weights/` đúng cấu trúc.
- Sổ đăng ký weights: `ai_service/weights/MANIFEST.json` (filename, SHA-256, bytes, source, ngày, role).
  Production hiện tại: **v3_nightboost/seed_42** — `best_hue_gate.onnx` (`9a0b63db…`), `best_hue_gate.pt` (`ae2a7dfb…`).
- Xác minh thủ công:
  ```powershell
  python scripts/verify_weights.py                 # exit 0 = khớp; exit 2 = lệch/thiếu
  python scripts/verify_weights.py --allow-mismatch  # dev: chỉ cảnh báo
  ```
- Pipeline tự xác minh khi khởi động (`main()`), **dừng với exit 3** nếu SHA lệch/thiếu manifest:
  - `--no-verify-weights` : bỏ kiểm tra (chỉ dev).
  - `--allow-weights-mismatch` : chỉ cảnh báo, không dừng (chỉ dev).
  - Env tương ứng: `ALPR_SKIP_WEIGHT_VERIFY=1`, `ALPR_WEIGHTS_ALLOW_MISMATCH=1`.
- Khi cập nhật weights mới: cập nhật `MANIFEST.json` + `weights/backup/CHECKSUMS.txt`, chạy lại verifier, rồi mới promote.

---

## 5. Cờ sharp-filter & tái lập holdout/multiseed

- `--sharp-filter` : bật lọc frame nhòe theo Laplacian variance trước khi bỏ phiếu (mặc định TẮT).
- `--sharp-filter-ratio 0.55` : ngưỡng Laplacian tối thiểu so với frame nét nhất trong track.
- `--sharp-filter-min-frames 3` : số frame nét tối thiểu để kích hoạt lọc.
- `--plate-model <path>` : đổi weights detector biển (A/B test), mặc định production v3 seed_42.
- `--no-verify-weights` / `--allow-weights-mismatch` : bỏ qua kiểm SHA khi dev (xem mục 4).

Tái lập đánh giá (cần dữ liệu ngoài repo + `requirements-train.txt`):

~~~powershell
$env:AI_EXPERIMENTS_CLEAN_DIR = 'D:/datasets/anh-xe-benxehue-clean'
$env:AI_EXPERIMENTS_VIDEO_DIR  = 'D:/videos/cong_dem'
python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.onnx --data datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/data.yaml --split val --out-json runs/eval_audit/holdout.json
python scripts/ai_experiments/run_multiseed_and_holdout_eval.py   # train 3 seed + ONNX + eval đủ bộ
python scripts/ai_experiments/verify_leakage_and_regroup.py       # kiểm rò rỉ biển giữa split
~~~

Số liệu thật & giới hạn: `docs/AI_SERVICE_EVAL.md`. Manifest dữ liệu: `dataset_manifest.json`.
Holdout `yolo_plate_crop_night_holdout` được đánh dấu **EVAL ONLY** và `train: __EVAL_ONLY_NO_TRAIN__/images`
để `train_yolo.py` fail-fast nếu ai đó cố train trên holdout.
