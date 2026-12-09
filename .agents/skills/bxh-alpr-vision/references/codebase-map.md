# Bản đồ Kỹ thuật `ai_service/` & `datasets/` (`bxh-alpr-vision`)

---

## 1. Bản đồ Tệp & Mô-đun Chính

### Runtime & Vision (`ai_service/`)
| Tệp | Symbol chính | Vai trò & Kết nối I/O |
| :--- | :--- | :--- |
| `alpr_pipeline.py` | `AlprPipeline`, `main()` | Điều phối E2E: đọc frame (`--stream-url` HTTP/RTSP, `--video`, `--mock`), chạy Detect → ROI/Track → OCR → Color, đẩy event HMAC tới `POST /api/v1/camera/event` (có SQLite `snapshots/edge_offline_alpr.db` + luồng flush 15s), lưu snapshot full/crop, gửi overlay JSON tới `stream_server.py`. |
| `detector.py` | `_OnnxYoloModel`, `VehicleAndPlateDetector` | Tầng 1: YOLOv8 xe (`yolov8n`) + YOLOv8 biển số (`best_hue_gate` `@416` ưu tiên, hoặc `best_base` `@640`) qua ONNX Runtime / Ultralytics fallback. Map COCO `{2: car, 5: bus_45 (tỉ lệ>1.1 -> coach_29), 7: truck}`. Trả `{"vehicles","plates","matches"}` kèm `crop` & `padded_crop` (lề 6%). |
| `ocr_engine.py` | `PlateOcrEngine` | Tầng 2: Thứ tự ưu tiên `fast_plate_ocr` (`cct-s-v2-global-model` ONNX) → `lprnet` → `paddle` → `easyocr` → `heuristic_mock`. Tiền xử lý: `reduce_headlight_glare()`, `enhance_contrast_clahe()`, `rectify_perspective()`, `super_resolve_and_sharpen()`, `split_two_line_plate()`. Gọi `PlateParser.parse()`. |
| `lprnet.py` | `SmallBasicBlock`, `LPRNet`, `LPRNetRecognizer`, `CHARS` | CNN + CTC greedy decoder riêng cho biển số VN (`[N,3,32,128]` → `[W=62,N,32]`, 31 ký tự + blank). Nạp `lprnet_vn.onnx` hoặc `.pth`; tự tách biển vuông 2 dòng (`aspect < 1.95`). |
| `plate_parser.py` | `PlateParser` | Chuẩn Thông tư 24/2023/TT-BCA: kiểm tra `VALID_PROVINCE_CODES`, loại chữ cấm `I,O,Q,J,W`, hỗ trợ `SPECIAL_TWO_LETTER_SERIES` (`LD,DA,MK,NG,QT,NN,CV,CD,MD,KT,HC,RM`), sửa lỗi quang học theo vị trí, `determine_plate_color()` HSV (`yellow/blue/red/white`), lọc logo (`THACO`, `mobihome`). |
| `color_classifier.py` | `VehicleColorClassifier` | Phân loại màu thân xe qua HSV vùng trung tâm (`y: 30%–80%, x: 15%–85%`), hỗ trợ 2 tông màu (`>22%`) để đối soát RFID. |
| `tracker.py` | `TrackedVehicle`, `VehicleTracker` | Tracker IoU (`0.35`, `max_age=15`) theo dõi cả xe có biển và xe bị che biển (`all_vehicles`, IoU `0.25`). Tính độ nét bất biến kích thước (`160x64` Laplacian), bỏ phiếu theo độ nét, hướng di chuyển (`is_retreating`/`is_advancing`), bắt bám đuôi (`_detect_tailgating`). |
| `roi_zone.py` | `GateZoneConfig`, `load_camera_zone()` | Nạp polygon chuẩn hóa `[0..1]` (`detection_roi`, `trigger_zone`) từ `roi_config.json`. Điểm neo đáy `((x1+x2)/2, y2)`, kiểm tra kích thước tối thiểu `is_plate_large_enough()`. |
| `device_utils.py` | `resolve_ort_providers()`, `create_ort_session()`, `resolve_torch_device()` | Chọn thiết bị `--device` / `ALPR_DEVICE` (`auto/gpu/cuda/dml/cpu`). Ưu tiên `CUDA` → `Dml` (`enable_mem_pattern=False`, `ORT_SEQUENTIAL`) → `CPU` fallback tự động khi lỗi. |
| `stream_reader.py` | `RTSPStreamReader` | Luồng đọc RTSP zero-latency (`buffersize=1`, TCP, thoát `%40` trong mật khẩu), chịu tối đa `max_consecutive_drops=5` trước khi reconnect exponential-backoff. |
| `stream_server.py` | `CameraStreamRegistry`, `draw_live_ai_overlay()`, `load_camera_configs()` | Server HTTP MJPEG (`127.0.0.1:8554`): `GET /health`, `/snapshot/<code>` (ảnh sạch), `/stream/<code>` (có overlay), `POST /overlay/<code>` (TTL 0.2–5s, max 64KB), bảo vệ tùy chọn qua `STREAM_SERVER_TOKEN`. |

### Cấu hình, Huấn luyện, Dữ liệu & Kiểm thử
| Tệp | Vai trò |
| :--- | :--- |
| `roi_config.json` | Polygon & ngưỡng từng camera (`CAM_IN_01`, `CAM_OUT_01`): `high_conf_fast_trigger=0.90`, `reject_retreating=true`, `retreat_margin_ratio=0.06`, `require_forward_motion=true`, `min_forward_ratio=0.025`. |
| `test_alpr.py` | Bộ unittest **58 tests** / 7 lớp (`TestPlateParser`, `TestVehicleColorClassifier`, `TestHeadlightGlareReduction`, `TestVehicleTracker`, `TestAlprPipelineEndToEnd`, `TestRtspStreamBridge`, `TestRoiAndTwoZoneGating`). |
| `benchmark_detector.py` / `evaluate.py` | Benchmark độ trễ `.pt` vs `.onnx` (1920x1080) / Đánh giá Precision, Recall, mAP50 qua `model.val()`. |
| `train_yolo.py` / `export_onnx.py` / `train_lprnet.py` | Fine-tune YOLOv8, xuất ONNX (`simplify=True`), huấn luyện LPRNet CTC + xuất `lprnet_vn.onnx`. |
| `extract_frames.py` / `prepare_weather_dataset.py` | Trích frame rõ nét (MOG2 + Laplacian) phân loại `day/night/rain/fog` phục vụ gán nhãn. |
| `prepare_benchmark_dataset.py` / `download_real_dataset.py` / `setup_real_dataset.py` / `generate_demo_snapshots.py` | Khởi tạo/tải dataset `vietnam_plates`, sinh mẫu & ảnh demo khi camera offline. |

### Luồng Kết nối Tổng quan
```
[Imou RTSP / MP4] ─► RTSPStreamReader ─► stream_server.py (:8554)
                                           ▲  │ GET /snapshot/<code> (ảnh sạch)
                    POST /overlay/<code>   │  ▼
                                     AlprPipeline (YOLO + Tracker + OCR + ROI + Color)
                                           │ POST /api/v1/camera/event (HMAC + SQLite offline)
                                           ▼
                                   [Laravel Backend :8000] ─► http_relay_server (:8787) ─► CH340 (COM13/14)
```

---

## 2. Luồng Xử lý & Các Quy tắc Bất biến (Invariants)

1. **Tầng 1 — ROI & Lọc Hình học Biển số (`detector.py`)**:
   - Cross-class NMS (`iou >= 0.55` hoặc `containment >= 0.82`) ngăn nhận diện trùng 1 xe thành cả `car` lẫn `bus`.
   - Lọc xe theo điểm neo đáy nằm trong `detection_roi`.
   - Detect biển số **trên từng crop xe** (`plate_conf = min(conf, 0.25)`), loại dương tính giả bằng ràng buộc: `bw>=24`, `bh>=12`, aspect `0.95..6.0`, `bw<=0.75*vw`, `bh<=0.65*vh`, `bw<=0.18*frame_w`, `bh<=0.115*frame_h`, tâm dọc `plate_cy_rel >= 0.30` (loại chữ kính lái/nóc xe/logo Imou).
2. **Tầng Tracking & Chống Bám đuôi (`tracker.py`)**:
   - Xe bám đuôi không thấy biển vẫn được theo dõi trong `all_vehicles`; 2 track cùng làn có `|cx1-cx2| < 0.40*avg_w` và `|cy1-cy2| < 1.35*avg_h` bị gắn cờ `is_tailgating=True`.
   - Điểm chọn best-frame = `0.7 * sharpness(160x64) + 0.3 * (plate_conf * 100)`.
3. **Cổng Lọc Kích thước/Độ nét & OCR Đa lượt (`alpr_pipeline.py`, `ocr_engine.py`)**:
   - Bỏ qua OCR nếu biển không đạt `is_plate_large_enough()`, `crop_w < 42` hoặc `crop_h < 14`, hoặc mờ (`0 < sharpness < 18.0` khi đã có `>=1` phiếu).
   - Chiến lược OCR: Pass 1 ảnh gốc → Pass 2 (nếu lỗi/`conf < 0.75`) nắn phối cảnh + CLAHE + `reduce_headlight_glare()` (khi tỷ lệ pixel `V>=235` > `0.30`) → Pass 2b (`conf < 0.78`) upscale + tách 2 dòng Sobel → Pass 3 EasyOCR dự phòng. Nếu `conf < 0.85`, pipeline thử lại với `padded_crop` (6%).
4. **Chuẩn hóa Biển số VN (`plate_parser.py`)**:
   - Từ chối chuỗi 5 số bị cắt dấu chấm (vd `75C-155.9`) và chữ cấm `I,O,Q,J,W`; tách logo hãng trước khi ghép 2 dòng; khớp regex `^([1-9][0-9])([A-Z]{1,2})([0-9]{4,5})$` và `VALID_PROVINCE_CODES`.
5. **Bỏ phiếu Đa khung hình & Cổng Hai vùng (`tracker.py`, `alpr_pipeline.py`)**:
   - Trọng số phiếu = `conf * (1 + min(sharpness, 500)/500)` (cửa sổ 15 phiếu, `min_ocr_conf=0.40`).
   - Exact consensus cần `>= min_votes` (`2`); fallback từng ký tự chỉ chạy trong `trigger_zone` với `>= max(3, min_votes+1)` phiếu (`conf >= 0.65`, `avg_conf >= 0.72`).
   - `_gate_block_reason()`: chặn `'retreating'` (xe lùi vượt `retreat_margin_ratio`), chặn `'pre_read'` (ngoài `trigger_zone`, giữ cache để tinh chỉnh khi tiến gần), chặn `'stationary'` (chưa tiến đủ `min_forward_ratio`).
   - Sau `unverified_trigger_hits` (`6`) frame trong `trigger_zone` mà chưa đạt consensus → phát `UNVERIFIED` để trực ban xử lý; cho phép nâng cấp thành biển thật trên cùng `track_id`.
   - Chống gửi lặp `dedup_seconds=20.0` theo cả `track_id` và chuỗi biển số (sai khác tối đa 1 ký tự trong nhóm nhầm quang học, **cấm tráo chữ cái↔chữ cái**).
6. **Gửi Sự kiện & Hàng đợi Offline**:
   - Ký HMAC-SHA256 `X-Gate-Timestamp` + `X-Gate-Signature` + `X-Gate-Api-Key` (`GATE_DEVICE_API_KEY`, fallback đọc `kiosk_rental/.env`); mặc định lưu ảnh tại `kiosk_rental/public/snapshots` và tách SQLite theo camera `edge_offline_alpr_<cam>.db` (luồng nền flush mỗi `15s`).

---

## 3. Trọng số (Weights) & Tập Dữ liệu (`datasets/`)

- **`ai_service/weights/`**:
  - `yolov8n.onnx` / `.pt`: Detect phương tiện COCO (`imgsz=640`).
  - `best_hue_gate.onnx` / `.pt`: **Model biển số mặc định** (`imgsz=416`, metrics: `P=0.915`, `R=0.9168`, `mAP50=0.9602`, `mAP50-95=0.7439`).
  - `best_base.onnx` / `.pt`: Model dự phòng (`imgsz=640`, `P=0.9863`, `R=0.9969`, `mAP50=0.9943`).
  - `lprnet_vn.onnx` / `.pth`: LPRNet OCR biển VN (`128x32`, 32 lớp CTC).
  - `cct-s-v2-global-model`: Model mặc định của `fast_plate_ocr` (tải/cache tự động).
- **`datasets/`**:
  - `vietnam_plates/` (`train: 358`, `val: 103`, `test: 53`, 2 lớp `license_plate`/`vehicle`).
  - `hue_gate_weather/` (`train: 207`, `val: 51`, đêm/mưa/sương mù + `needs_review_manifest.json`).
  - `hue_bus_station_field/` (`yolo_plate_crop`: `116/38`; `yolo_plate_crop_night`: `100/29`).
  - `hue_gate_night_eval/` (video & báo cáo hồi quy ban đêm, vd `night_eval_v2_report.json`).

---

## 4. Lệnh Kiểm chứng, Chạy & Đánh giá

| Mục tiêu | Lệnh thực thi |
| :--- | :--- |
| **Unified Harness (AI)** | `powershell ./scripts/harness_check.ps1 -Service AI` |
| **Unittest (trong `ai_service/`)** | `python -m unittest test_alpr.py` (hoặc `python -m unittest test_alpr.TestRoiAndTwoZoneGating`) |
| **Chạy Stream Server (:8554)** | `python ai_service/stream_server.py --host 127.0.0.1 --port 8554` |
| **Chạy Pipeline Live / Video / Mock** | `python ai_service/alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01` (hoặc `--video <mp4> --stride 4 --no-api`, `--mock --no-api`) |
| **Benchmark ONNX vs PyTorch** | `python ai_service/benchmark_detector.py` |
| **Đánh giá mAP / Export ONNX** | `python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.pt --data datasets/hue_bus_station_field/yolo_plate_crop/data.yaml` / `python ai_service/export_onnx.py --weights <pt> --imgsz 416` |
| **Train YOLO / LPRNet** | `python ai_service/train_yolo.py ...` / `python ai_service/train_lprnet.py` |
