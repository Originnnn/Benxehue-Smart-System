# GOAL PROGRESS — Gói A (Queue & Vận hành) + Gói B (Gating & Đánh giá thật)

> Mục tiêu: hàng đợi offline bền vững không mất dữ liệu, fix tồn đọng vận hành + EasyOCR freeze,
> chống kẹt xe dừng chờ barie, tách vai trò bám đuôi, và đánh giá tái lập TRUNG THỰC (không số liệu giả).
>
> Môi trường: Windows 11, PowerShell 5.1, Python 3.14.2, ultralytics 8.4.191, torch 2.14.1+cpu,
> ONNX Runtime DirectML. Repo: `C:/Users/vohun/OneDrive/Máy tính/BenxeHue/Kiosk_Rental_System`.

---

## 0. BASELINE (chụp TRƯỚC khi sửa code trong vòng này)

### 0.1. `git status --short` baseline

```text
 M .agents/README.md
 M .agents/skills/bxh-edge-iot/SKILL.md
 M .agents/skills/bxh-edge-iot/references/codebase-map.md
 M .agents/skills/bxh-edge-iot/references/known-pitfalls.md
 M .agents/skills/bxh-expert-council/SKILL.md
 M .archify/architecture-master-blueprint/candidate.json
 M .gitignore
 M AGENTS.md
 M ARCHITECTURE.md
 M PROJECT_STATUS.md
 M README.md
 M ai_service/AGENTS.md
 M ai_service/alpr_pipeline.py
 M ai_service/benchmark_detector.py
 M ai_service/detector.py
 M ai_service/device_utils.py
 M ai_service/evaluate.py
 M ai_service/export_onnx.py
 M ai_service/extract_frames.py
 M ai_service/generate_demo_snapshots.py
 M ai_service/lprnet.py
 M ai_service/ocr_engine.py
 M ai_service/prepare_weather_dataset.py
 M ai_service/stream_reader.py
 M ai_service/stream_server.py
 M ai_service/test_alpr.py
 M ai_service/train_lprnet.py
 M ai_service/train_yolo.py
 M deploy/nginx/default.conf
 M design-system/kioskrental/MASTER.md
 M docs/DE_XUAT_RFID_THUAT_TOAN_VA_LO_TRINH_31_12.md
 M docs/DE_XUAT_TRIEN_KHAI_CONG_THONG_MINH_BEN_XE_HUE.md
 M docs/KHUNG_SUON_TOAN_DIEN_LUAN_VAN_VKU.md
 M docs/LUAN_VAN_CHUONG_1_CO_SO_LY_THUYET_VA_TONG_QUAN.md
 M docs/LUAN_VAN_CHUONG_3_THUC_NGHIEM_VA_DANH_GIA_KET_QUA.md
 M docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md
 M docs/architecture/master-system-blueprint.html
 m kiosk_rental
 M scripts/benchmark_edge_load.py
 M scripts/crawl_benxehue_vehicles.py
 M scripts/generate_sample_plates.py
 M scripts/harness_check.ps1
 M scripts/http_relay_server.py
 M scripts/install_edge_services_nssm.ps1
 M scripts/rfid_hardware_bridge.py
 M scripts/test_relay.py
 M scripts/test_rfid_driver_transport.py
 M scripts/test_webcam_alpr.py
 M simulators/rfid_simulator.py
 M simulators/rfid_tcp_simulator.py
?? .agents/skills/bxh-architect-domain/
?? .agents/skills/bxh-mobile-flutter/
?? .agents/skills/bxh-qa-auditor/
?? .agents/skills/bxh-ui-ux/
?? .github/
?? .mcp.json
?? .vscode/
?? GLOSSARY.md
?? THIRD_PARTY_NOTICES.md
?? ai_service/console_encoding.py
?? docs/DEPLOYMENT_PLAN.md
?? docs/GOAL_PROGRESS.md
?? docs/reports/
?? docs/wiki/
?? scripts/edge_env.py
?? scripts/edge_preflight_check.py
?? scripts/generate_report.ps1
?? scripts/reset_gate_test_data.php
?? scripts/rfid_acceptance_check.py
?? scripts/test_rfid_acceptance.py
```

### 0.2. Trạng thái test & hàng đợi trước khi sửa

- `ai_service/data/offline_queue/edge_offline_alpr_cam_in_01.db`: **12.288 bytes, 0 dòng** (rác probe vòng trước).
- `kiosk_rental/public/snapshots/`: **0 file `.db*`**.
- `python -m unittest test_alpr.py` (trạng thái đầu vào, test file chưa chỉnh trong vòng này):
  **86/86 PASS** — bằng chứng là lần chạy cuối vòng gia cố trước (`Ran 86 tests ... OK`).
- Submodule `kiosk_rental`: `m` (dirty do 49 file tracked đã sửa từ trước — KHÔNG do vòng này).

---

## 1. GÓI A — HÀNG ĐỢI OFFLINE BỀN VỮNG & VẬN HÀNH

### A1. Chính sách hàng đợi an toàn — `ai_service/alpr_pipeline.py`

- Bảng mới `offline_camera_events_dead_letter` (`payload_json, created_at, http_status,
  error_preview, reason, failed_at`), khởi tạo cùng queue.
- `_connect_offline_db()`: `PRAGMA journal_mode=WAL` + `PRAGMA busy_timeout=5000` cho MỌI kết nối.
- `_init_offline_queue()`: bỏ `except Exception: pass`; lỗi tạo DB => log ERROR + **raise (fail-fast)**.
- `_enqueue_offline_event()`: lỗi ghi => log ERROR rõ ràng (không nuốt im lặng).
- `flush_offline_queue()`:
  - `200 <= status < 300`: DELETE row.
  - `408 / 429 / 5xx` hoặc `RequestException`: **DỪNG batch, giữ nguyên row**.
  - `4xx` còn lại: chuyển dead-letter (`reason="http_4xx"`) + log ERROR kèm `camera_code`;
    **không chặn** row hợp lệ phía sau; row 2xx phía sau vẫn được xử lý.
  - TTL `ALPR_OFFLINE_MAX_EVENT_AGE_SEC` (env/dotenv, mặc định `300`): tính tuổi theo
    `event_time` (fallback `created_at`); quá TTL => dead-letter `reason="expired_ttl"` +
    log WARNING, **tuyệt đối không POST** (chống Laravel mở barie muộn).
  - **Không giữ `self._offline_lock` trong lúc gọi `_http.post()`**: đọc batch dưới lock,
    POST ngoài lock, xóa/dead-letter dưới lock.
- `send_to_laravel()`: 2xx chỉ `self._flush_wake_event.set()` (đánh thức worker nền) —
  **không chạy flush đồng bộ trong luồng frame**; 408/429/5xx/RequestException => buffer queue.
- Worker nền dùng `threading.Event` (`wait(timeout=interval)`) => flush ngay khi có tín hiệu 2xx,
  ngoài ra vẫn theo chu kỳ.

### A2. EasyOCR freeze (F2-BUG-01) & tồn đọng Mục 6

- `ai_service/device_utils.py`: gom helper dùng chung `env_flag()` + `allow_mock_mode()`;
  `detector.py`/`ocr_engine.py` import từ đây (không còn lặp định nghĩa).
- `ai_service/ocr_engine.py`:
  - Cờ `ALPR_ENABLE_EASYOCR_FALLBACK` (mặc định **0**). Khi `1`: preload `_easyocr_fallback`
    NGAY trong `__init__`; `_run_easyocr_on()` chỉ dùng instance đã có,
    **không lazy-load/import EasyOCR trong lúc xử lý frame**.
  - Giữ nguyên tham số `enable_fallback` (Pass 3 vẫn kiểm thử được bằng mock `_run_easyocr_on`).
- `ai_service/alpr_pipeline.py`:
  - `--mock` gọi `enable_mock_mode("CLI --mock")`: đặt detector/OCR mock + log WARNING,
    không chạy model thật trên ảnh giả (trước đây ra 0 event).
  - Mock mode: **không ghi file .jpg** giả vào `snapshots_dir` (vẫn giữ `snapshot_path` trong payload).
  - `_process_frame_impl()` dùng thống nhất `self._is_mock_mode()`.
- Xóa file rác `ai_service/data/offline_queue/edge_offline_alpr_cam_in_01.db` (0 dòng) — đã xóa.
- Ghi chú env `ALPR_ALLOW_MOCK`, `ALPR_OFFLINE_DB_DIR`, `ALPR_OFFLINE_MAX_EVENT_AGE_SEC`,
  `ALPR_ENABLE_EASYOCR_FALLBACK`, `ALPR_STATIONARY_FALLBACK_HITS` vào
  `ai_service/README.md` + `ai_service/AGENTS.md`.

---

## 2. GÓI B — GATING, TAILGATING & ĐÁNH GIÁ THẬT

### B1. Chống kẹt xe dừng chờ barie — `tracker.py`, `alpr_pipeline.py`

- `TrackedVehicle`: thêm `max_anchor_y` (mốc tiến sâu nhất); `is_advancing()` dùng
  `max_anchor_y - first_anchor_y` => xe đã tiến đủ rồi phanh dừng/dao động nhẹ **không** bị coi là stationary.
- `stationary_wait_hits`: đếm số lần xe nằm trong `trigger_zone` + `block_reason == "stationary"`
  + không lùi (`not is_retreating`), **kể cả nhánh Pre-Read/consensus** (trước đây nhánh này không tăng
  `trigger_zone_hits`). Chạm `stationary_fallback_hits` (mặc định `6`, env/CLI) => phát `UNVERIFIED`
  (Laravel hiển thị MANUAL_REVIEW_REQUIRED) để trực ban xử lý.
- Xe ngoài `trigger_zone` hoặc đang lùi: không kích fallback, vẫn bị chặn như cũ.

### B2. Tách vai trò bám đuôi — `tracker.py`, `alpr_pipeline.py`

- `_detect_tailgating()` xác định đúng chiều: y tăng về phía barie => `bbox[3]` lớn hơn = xe TRƯỚC (`lead`).
- Mặc định chỉ `trailing.is_tailgating = True` (`tailgating_target_id = lead.track_id`);
  `lead.is_tailgating = False` để 2 xe xếp hàng bình thường không bị Laravel khóa `HOLD_SECURITY_ALERT`.
- Xe sau **không đọc được biển** (`has_plate=False`) AND dính sát/chồng mép
  (`trailing.bbox[3] >= lead.bbox[1] - 0.15*avg_h` hoặc IoU >= 0.05) => `lead.has_occluded_tailgater = True`,
  `lead.trailing_tailgater_id = trailing.track_id`, và gắn cờ `lead.is_tailgating = True`.
- Overlay Stream Server: label xe gắn thêm `" | BAM DUOI"` khi có cảnh báo bám đuôi.

### B3. Minh bạch hóa đánh giá — `train_yolo.py`, `evaluate.py`

- `train_yolo.py`: xóa hoàn toàn `generate_mock_baseline_metrics()`; thiếu `ultralytics` => `RuntimeError`;
  metric lấy qua `require_metric()` (thiếu key => raise), bỏ các default bịa 0.925/0.898/0.932/0.718/8.5.
- `evaluate.py`:
  - Bỏ fallback `YOLO("yolov8n.pt")`; thiếu file weights => `FileNotFoundError`.
  - Thiếu `ultralytics` => `RuntimeError`; thiếu metric key (`metrics/precision(B)`, `recall(B)`,
    `mAP50(B)`, `mAP50-95(B)`, `speed.inference`) => `RuntimeError`.
  - Thêm `--out-json`: lưu metrics thật + SHA-256 file weights + đường dẫn dataset + split +
    số ảnh/label thực tế + conf/iou + speed + timestamp.
  - Tự sửa `path:` trong `data.yaml` (các file trong repo bị lỗi encoding đường dẫn tuyệt đối) sang
    thư mục dataset thực tế trên đĩa trước khi gọi Ultralytics.
- `alpr_pipeline.py`: thêm `--benchmark-json` cho chế độ `--video`: ghi FPS xử lý thật, số frame,
  số event, danh sách biển số, SHA-256 `best_hue_gate.onnx/.pt`, backend/device.

---

## 3. ĐIỀU CHỈNH TEST CŨ (bắt buộc, có lý do)

1. `test_tailgating_detection` (`TestVehicleTracker`):
   - Test cũ đặt `lead_veh.bbox[3]=380` và `trailing_veh.bbox[3]=720` — **ngược chiều di chuyển**
     camera cổng thật (theo `roi_config.json`, y tăng về phía barie nên xe trước phải có y2 LỚN hơn),
     và assert cả 2 xe `is_tailgating=True`.
   - Sửa tọa độ đúng (lead y2=720, trailing y2=400) và assert đúng quy tắc P0-5:
     `trailing.is_tailgating=True`, `lead.is_tailgating=False`. **Không nới lỏng assertion** —
     đây là thay đổi đúng đặc tả mới.
2. `test_province_80_and_p1_edge_enhancements` (phần tailgating qua `all_vehicles`):
   - Cùng lỗi hệ tọa độ; cập nhật lead y2=680 / trailing y2=380 và assert thêm
     `lead.has_occluded_tailgater`, `lead.trailing_tailgater_id == trailing.track_id`,
     `trailing.is_tailgating` theo quy tắc mới (giữ nguyên phần test parser/queue phía sau).

---

## 4. TEST MỚI (24 test) & KẾT QUẢ

| Nhóm | Test |
| --- | --- |
| A1 queue | 4xx -> dead-letter + không chặn row sau; 408/429/500/503 giữ row; RequestException giữ row; TTL theo event_time và fallback created_at (không POST); send 2xx chỉ wake worker; 500 buffer; WAL + busy_timeout; CLI `--mock --no-api` => 1 event + 0 file .jpg |
| A2 EasyOCR | mặc định TẮT: không import/lazy-load easyocr; bật `=1`: preload đúng 1 lần trong `__init__`, `recognize()` không gọi `_get_easyocr_fallback` |
| B1 stationary | đứng chờ trong trigger_zone quá ngưỡng => UNVERIFIED (không lặp); ngoài trigger_zone => không; đi lùi => không; tiến rồi dừng => vẫn chốt biển thật |
| B2 tailgating | xe sau bị che biển + dính sát => đánh dấu xe trước; đứng cách khoảng bình thường => không khóa oan xe trước; overlay có cảnh báo "BAM DUOI" |
| B3 eval | train_yolo fail-fast thiếu ultralytics (không ghi metrics giả); require_metric thiếu key raise; evaluate fail-fast thiếu weights/ultralytics; resolve dataset root khi path yaml lỗi |

Lệnh & kết quả:

```text
cd ai_service; python -m unittest test_alpr.py
Ran 110 tests in 49.677s   (các lần chạy lặp lại đều OK: 50.844s / 49.677s)
OK          (0 failed, 0 errors; baseline 86 + 24 test mới)
```

```text
powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1 -Service AI
  [PASS] AI Service unit tests passed.
  [RESULT] HARNESS PASSED

powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1 -Service Edge
  [PASS] Edge RFID bridge tests passed.
  [RESULT] HARNESS PASSED
```

---

## 5. SỐ LIỆU ĐO THẬT — `runs/eval_baseline/`

### 5.1. Đánh giá mAP trên dataset ĐÃ CÓ NHÃN (Ultralytics val/test, CPU)

| Weights | Dataset / split | Ảnh / label | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 | JSON |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `best_hue_gate.pt` | `yolo_plate_crop` / val | 38 / 38 | 93.95% | 86.42% | 88.21% | 56.42% | `eval_best_hue_gate_yolo_plate_crop_val.json` |
| `best_hue_gate.pt` | `yolo_plate_crop_night` / val | 29 / 29 | 98.05% | 96.55% | 96.50% | 83.36% | `eval_best_hue_gate_yolo_plate_crop_night_val.json` |
| `best_hue_gate.pt` | `vietnam_plates` / test | 53 / 53 | 49.33% | 3.64% | 2.33% | 0.54% | `eval_best_hue_gate_vietnam_plates_test.json` |
| `best_hue_gate.onnx` | `yolo_plate_crop` / val | 38 / 38 | 86.84% | 83.33% | 81.78% | 55.39% | `eval_best_hue_gate_onnx_yolo_plate_crop_val.json` |

- SHA-256 `best_hue_gate.pt` = `21f6f974b441c4b36b630a660e6ef183f299df88810a1863a5fff2dc2978aa67`.
- SHA-256 `best_hue_gate.onnx` = `7aa853fb05303ae30bc5139a959438f652a178fef1538ca725ec31923731aa2c`.
- **Trung thực**: `vietnam_plates` là test set ngoài miền (2 class, ảnh biển tổng quát) nên model
  1-class chuyên cổng bến xe rớt mạnh — số liệu này được ghi nhận đúng, KHÔNG tô hồng.
  ONNX thấp hơn PT ~6 điểm mAP50 trên cùng tập => cần hiệu chỉnh export/NMS trước khi tuyên bố tương đương.

### 5.2. Chạy pipeline end-to-end trên clip (không gửi API, tắt mock, stride 4)

| Clip | Frame xử lý / tổng | FPS xử lý | Số event | UNVERIFIED | Biển số phát ra | JSON |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `docs/demo_videos/CAM_IN_01_Highlight_98s.mp4` | 490 / 1960 | 10.223 | 3 | 0 | 75A26747, 75A38201, 75C06314 | `benchmark_CAM_IN_01_Highlight_98s.json` |
| `docs/demo_videos/CAM_OUT_01_Highlight_146s.mp4` | 732 / 2930 | 10.761 | 8 | 0 | 43H29790, 51B31685, 51H15268, 75A36245, 75B02051, 75H00832, 75H05510, 75H05705 | `benchmark_CAM_OUT_01_Highlight_146s.json` |
| `datasets/hue_gate_night_eval/night_gate_highlight.mp4` | 46 / 185 | 13.798 | 1 | 0 | **ứng viên 79H06365 (chưa xác nhận, không phải biển thật)** | `benchmark_night_gate_highlight.json` |
| `datasets/hue_gate_night_eval/night_gate_highlight_v2.mp4` | 195 / 782 | 15.324 | 2 | 0 | 75C06747, **ứng viên 79H16365 (chưa xác nhận, không phải biển thật)** | `benchmark_night_gate_highlight_v2.json` |

- Backend đo được: Detector `onnx` / GPU DirectML; OCR `fast_plate_ocr`.
- FPS ở đây là **FPS xử lý pipeline** (decode + YOLO + OCR + tracker), không phải FPS camera thô.

---

## 6. HẬU KIỂM SẠCH SẼ

- `ai_service/data/offline_queue/`: đã xóa 2 DB probe (`cam_in_01`, `cam_out_01`, đều **0 dòng**) —
  thư mục hiện **rỗng**, không còn `.db` rác.
- `kiosk_rental/public/snapshots/`: **0 file `.db*`**.
- Delta `git status --short` so với baseline: phát sinh thêm `M ai_service/README.md`,
  `M ai_service/tracker.py` (đều thuộc danh sách file được phép), cùng `?? docs/GOAL_PROGRESS.md`;
  các file đã nằm trong baseline từ trước không làm thay đổi tập delta. Kết quả `runs/eval_baseline/`
  nằm trong `runs/` (đã gitignore).
- Submodule `kiosk_rental/`: vẫn `m` như baseline, 49 file tracked dirty pre-existing,
  **0 thay đổi do vòng này**, 0 file `.db` trong snapshots.

---

## 7. TỒN ĐỌNG CẦN CON NGƯỜI THỰC ĐỊA (không tự xử lý)

1. **201 ảnh chưa gán nhãn** trong `datasets/hue_gate_weather/` (207 train/48 label, 51 val/9 label;
   danh sách tại `needs_review_manifest.json`) — cần người gán nhãn thật; **không** dùng tập này để
   chấm mAP và **không** tự sinh nhãn giả.
2. **Nghiệm thu 200 lượt xe thật tại bến**: các số liệu trên là đo trên clip/val sẵn có, chưa phải
   nghiệm thu thực địa. Chưa thể tuyên bố đạt ≥98% cho vận hành production.
3. Cần thu thêm dữ liệu đêm/mưa có nhãn và hiệu chỉnh ONNX export để thu hẹp khoảng cách PT ↔ ONNX.
4. Chưa chạy live RTSP + NSSM service thật trong phiên này (chỉ test mô phỏng vòng lặp + clip file).
