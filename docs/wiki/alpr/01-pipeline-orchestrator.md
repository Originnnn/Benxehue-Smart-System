# ALPR 01 — Bộ điều phối Pipeline (Pipeline Orchestrator)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

`AlprPipeline` là **nhạc trưởng** của toàn bộ AI Service: nhận frame từ RTSP, gọi detector → tracker → OCR → parser → classifier, quyết định **khi nào** được phép gửi sự kiện về Laravel, và đệm sự kiện khi mất mạng.

Thiếu nó: mỗi module rời rạc, không ai quyết định "frame này đã đủ tin cậy để mở barie chưa".

---

## 2. Cơ chế

### 2.1 Ba tầng theo docstring

`ai_service/alpr_pipeline.py:89-94`:

| Tầng | Nội dung |
| :--- | :--- |
| 1 | Phát hiện xe & biển số (YOLOv8) |
| 2 | Nắn thẳng phối cảnh + CLAHE + OCR |
| 3 | Sửa lỗi quang học + nhận diện màu sơn + gửi API Laravel |

### 2.2 Tham số khởi tạo

`alpr_pipeline.py:96-169`:

| Tham số | Mặc định | Dòng |
| :--- | :--- | :--- |
| `camera_code` | `CAM_IN_01` | `:98` |
| `gate_type` | `in` | `:99` |
| `api_url` | `http://127.0.0.1:8000/api/v1/camera/event` | `:100` |
| `dedup_seconds` | `20.0` | `:102` |
| `min_votes` | `2` | `:103` |
| `min_ocr_conf` | `0.40` | `:104` |
| `unverified_trigger_hits` | `6` | `:113` |
| `enable_roi` | `True` | `:108` |
| `device` | `auto` | `:111` |

Tracker: `VehicleTracker(iou_threshold=0.35, max_age=15, min_hits=1)` (`:165`).

Offline queue DB: `edge_offline_alpr_{cam}.db` trong `snapshots_dir` (`:141`).

### 2.3 `process_frame()` — luồng chính

`alpr_pipeline.py:478-…`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Detect | `conf_threshold = 0.35` nếu có ROI polygon, ngược lại `0.45` | `:491-492` |
| Tracker update | Truyền cả `matches` (xe có biển) và `vehicles` (mọi xe) để chống bám đuôi | `:497` |
| Track đã chốt | Nếu `emitted_plate` khác null/`UNVERIFIED` → overlay "CHOT BIEN", bỏ qua | `:520-528` |
| Pre-read | Nếu track có `pre_read_plate` → dùng consensus, kiểm `_gate_block_reason()` | `:535-592` |
| Biển quá nhỏ | `is_plate_large_enough()` false → overlay "XE TU XA" | `:594-605` |
| Crop quá nhỏ | `crop_w < 42` hoặc `crop_h < 14` → bỏ OCR | `:621-629` |
| Ảnh mờ | `0 < sharpness < 18.0` và đã có ≥1 vote → bỏ OCR | `:632-642` |
| OCR | `ocr_engine.recognize(plate_crop)` | `:655` |
| OCR kém | Nếu `!valid` hoặc `conf < 0.85` → thử `padded_crop` | `:661-675` |
| Vote | `record_plate_vote(plate, conf, color, sharpness)` | `:699-704` |
| Consensus | `get_consensus_plate(min_votes, allow_char_consensus=in_trigger_now)` | `:722-725` |
| Chưa đủ vote | `_emit_unverified_if_stuck()` nếu đã chạm trigger zone ≥ 6 lần | `:705-719` |
| Gate block | `_gate_block_reason()` → `retreating` / `pre_read` / `stationary` | `:755-761` |
| Dedup | `is_recently_sent(plate, track_id)` | `:763-768` |
| Gửi | `_emit_vehicle_event()` | `:779-…` |

### 2.4 `_gate_block_reason()` — 3 lý do chặn

`alpr_pipeline.py:189-207`:

| Lý do | Điều kiện | Dòng |
| :--- | :--- | :--- |
| `retreating` | `reject_retreating` **và** `track.is_retreating(frame_h, retreat_margin_ratio)` | `:193-198` |
| `pre_read` | `!in_trigger` | `:199-200` |
| `stationary` | `require_forward_motion` **và** `!track.is_advancing(frame_h, min_forward_ratio)` | `:201-206` |

### 2.5 `_emit_vehicle_event()` — payload gửi Laravel

`alpr_pipeline.py:411-476`:

- Lưu snapshot `{timestamp}_{plate}.jpg` và crop `{timestamp}_{plate}_crop.jpg` (`:428-452`).
- Payload 14 trường (`:456-472`): `camera_code`, `gate_type`, `detected_plate`, `plate_color`, `vehicle_type`, `detected_color`, `confidence`, `votes`, `snapshot_path`, `plate_crop_path`, `event_time`, `raw_bbox`, `track_id`, `tailgating`, `tailgating_target_id`.
- `send_to_laravel(payload)` nếu `send_api` (`:474-475`).

### 2.6 Gửi API & đệm offline

`alpr_pipeline.py:1006-1031`:

- `timeout = 2.0`.
- `>= 500` hoặc `RequestException` → `_enqueue_offline_event()`.
- `4xx` → **chỉ log**, không đệm.

`flush_offline_queue()` (`:947-974`): xoá bản ghi nếu response `status < 500`.
`start_offline_flush_worker()` (`:976-1004`): chu kỳ **15s**, batch **10**.

### 2.7 Overlay realtime

`push_live_overlay()` (`:218-285`): TTL `0.9s`, timeout `0.35s`. URL overlay suy ra từ `--stream-url` bằng cách thay `/snapshot/` → `/overlay/` (`:1057-1070`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| 3 tầng tách biệt | Docstring: "Pipeline ALPR hoàn chỉnh 3 tầng kết hợp nhận diện phương tiện và trích xuất dữ liệu" | `alpr_pipeline.py:89-94` |
| `conf_threshold` hạ xuống 0.35 khi có ROI | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:491` |
| `min_votes = 2` | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:103` |
| `dedup_seconds = 20.0` | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:102` |
| Chỉ đệm khi `>= 500` | `[CẦN XÁC NHẬN]` — không có comment; hệ quả là `401` mất sự kiện | `alpr_pipeline.py:1013-1021` |
| Chu kỳ flush 15s / batch 10 | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:976-1004` |
| `unverified_trigger_hits = 6` | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:113` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `4xx` mất sự kiện | `401` do thiếu `GATE_DEVICE_API_KEY` → sự kiện **không** được đệm, mất vĩnh viễn | `alpr_pipeline.py:1013-1021`; `known-pitfalls.md` (edge) PITFALL-EDGE-03 |
| `is_mock` bỏ qua toàn bộ guard | Khi detector mock, mọi nhánh `not is_mock` bị bỏ → không test được logic thật | `alpr_pipeline.py:499,520,535,594,617,621,661,683` |
| `emitted_plate` chốt vĩnh viễn | Một khi track đã `emitted_plate`, không bao giờ đọc lại — nếu đọc sai lần đầu thì sai luôn | `alpr_pipeline.py:520-528,747-748` |
| `snapshots_dir` mặc định | `default_snapshots_dir()` ưu tiên `kiosk_rental/public/snapshots` (`:58-63`) — nếu chạy AI Service ở máy khác, ảnh ghi sai chỗ | `alpr_pipeline.py:58-63` |
| Overlay timeout 0.35s | Nếu stream server chậm, overlay bị bỏ nhưng sự kiện vẫn gửi — dashboard có thể không thấy ảnh | `alpr_pipeline.py:218-285` |
| `--interval 0.10` | Mặc định 10 FPS (`:1033-1051`) — có thể không đủ cho xe chạy nhanh | `alpr_pipeline.py:1033-1051` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test pipeline | `test_alpr.py` | `ai_service/test_alpr.py` |
| Tổng test AI | `65/65 passed`, `25.9s`, 12 `ResourceWarning` | `PROJECT_STATUS.md:23` |
| Số dòng file | 1,180 | `alpr_pipeline.py` |
| Số tham số khởi tạo | 14 | `alpr_pipeline.py:96-114` |
| Số trường payload | 15 | `alpr_pipeline.py:456-472` |
| Timeout gửi API | 2.0s | `alpr_pipeline.py:1006-1031` |
| Chu kỳ flush | 15s / batch 10 | `alpr_pipeline.py:976-1004` |

---

## 6. Giới hạn

1. **Chưa đo FPS thực tế** trên phần cứng bến xe. `[CẦN XÁC NHẬN]`
2. **Chưa kiểm chứng** `min_votes=2` đủ chống đọc sai trong điều kiện thực địa. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** vì sao `4xx` không được đệm — có thể là chủ ý (lỗi cấu hình thì retry vô nghĩa) hoặc thiếu sót. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho nhánh `_emit_unverified_if_stuck()`. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** `--interval 0.10` có phù hợp với tốc độ xe vào bến thực tế. `[CẦN XÁC NHẬN]`
