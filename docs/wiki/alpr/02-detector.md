# ALPR 02 — Phát hiện xe & biển số (Detector)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr) + `PROJECT_FACTS.md`

---

## 1. Tác dụng

Tầng 1 của pipeline: từ một frame BGR, trả về **danh sách xe** (bbox + crop + class) và **danh sách biển số** (bbox + crop), đã ghép cặp biển↔xe.

Thiếu nó: không có vùng ảnh nào để OCR.

---

## 2. Cơ chế

### 2.1 Nạp model — 2 model, 2 backend

`ai_service/detector.py:308-341`:

| Model | `imgsz` | Ghi chú | Dòng |
| :--- | :--- | :--- | :--- |
| `vehicle_model` | `640` | YOLOv8n detect xe | `:315` |
| `plate_model` | `416` nếu tên chứa `best_hue_gate`, ngược lại `640` | YOLOv8 detect biển | `:327` |

**Ưu tiên ONNX** (`:271-274`): nếu `prefer_onnx` và có file `.onnx` cùng tên → dùng ONNX Runtime.
**Fallback** (`:300-306`): Ultralytics `YOLO`.
**Fallback cuối** (`:332-341`): `is_mock = True`, `backend = 'heuristic_mock'`.

### 2.2 `detect()` — tham số

`detector.py:343-356`: `conf_threshold = 0.45` (mặc định), `detect_vehicles`, `detect_plates`, `roi_polygon`, `plate_pad_ratio`.

### 2.3 Lọc biển số — 7 điều kiện

`detector.py:468-512`, mỗi box biển phải qua **tất cả**:

| # | Điều kiện | Dòng |
| :--- | :--- | :--- |
| 1 | `bw >= 24` và `bh >= 12` | `:480-481` |
| 2 | `0.95 <= bw/bh <= 6.0` | `:482-484` |
| 3 | `bw <= vw * 0.75` và `bh <= vh * 0.65` | `:485-486` |
| 4 | `bw <= w * 0.18` và `bh <= h * 0.115` | `:487-488` |
| 5 | `plate_cy_rel >= 0.30` (biển không được ở 30% trên của xe) | `:489-491` |
| 6 | Tâm biển nằm trong `roi_polygon` (nếu có) | `:492-501` |
| 7 | Điểm `score = conf + (0.08 nếu plate_cy_rel >= 0.42)` cao nhất | `:503-512` |

`plate_conf_thresh = min(conf_threshold, 0.25)` (`:444`) — hạ ngưỡng cho model biển vì biển nhỏ.

### 2.4 Lọc xe trùng lặp — `_suppress_overlapping_vehicles()`

`detector.py:595-648`:

- Sắp xếp theo `confidence` giảm dần (`:605`).
- Với mỗi cặp: tính `iou` và `containment = inter / min(area_i, area_j)` (`:633-634`).
- Nếu `iou >= 0.55` **hoặc** `containment >= 0.82` → loại một box (`:635`).
- Ưu tiên box **lớn hơn** nếu `conf` không thua quá `0.12` (`:636-646`) — để giữ trọn đầu xe thay vì chỉ thân.

### 2.5 Ghép biển ↔ xe — `associate_plate_to_vehicle()`

`detector.py:650-…`: tâm biển phải nằm trong bbox xe.

### 2.6 Lọc xe theo ROI

`detector.py:431-440`: dùng `GateZoneConfig.vehicle_ground_anchor(bbox)` (điểm giữa cạnh dưới) thay vì tâm — để xe ở xa vẫn được tính nếu bánh xe trong ROI.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Ưu tiên ONNX Runtime | Comment: "Ưu tiên ONNX Runtime GPU-first với file .onnx, fallback Ultralytics YOLO" | `detector.py:292` |
| `plate_imgsz = 416` cho `best_hue_gate` | `[CẦN XÁC NHẬN]` — không có comment; `PROJECT_FACTS.md:66-101` (mục 4) ghi model này train ở `imgsz 416` | `detector.py:327`; `PROJECT_FACTS.md:66-101` (mục 4) |
| Hạ `plate_conf_thresh` xuống 0.25 | `[CẦN XÁC NHẬN]` — không có comment | `detector.py:444` |
| 7 điều kiện lọc biển | `[CẦN XÁC NHẬN]` — không có comment cho từng ngưỡng | `detector.py:480-501` |
| Bonus `0.08` khi `plate_cy_rel >= 0.42` | `[CẦN XÁC NHẬN]` — không có comment | `detector.py:503` |
| `containment >= 0.82` | Comment: "Ưu tiên giữ box lớn hơn nếu confidence không thua kém quá 0.12 (trọn vẹn đầu xe)" | `detector.py:636` |
| Dùng `vehicle_ground_anchor` cho ROI | `[CẦN XÁC NHẬN]` — không có comment | `detector.py:431-440` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Mock fallback im lặng | Thiếu file weights → `is_mock = True` **không** ném lỗi, chỉ in log. Pipeline sẽ chạy nhưng không nhận diện thật | `detector.py:332-341` |
| `is_mock` bỏ qua mọi guard | Pipeline bỏ qua toàn bộ nhánh `not is_mock` → test trên máy dev không kiểm chứng được logic thật | `alpr_pipeline.py:499` |
| Biển trắng 1 dòng cũ | `ISS-09`: biển cũ trầy sơn dễ nhầm 1–2 nét | `PROJECT_STATUS.md:52` |
| Điều kiện 4 (`bw <= w*0.18`) | Xe tải lớn chạy gần có thể có biển rộng > 18% khung → bị loại oan | `detector.py:487` |
| Điều kiện 5 (`cy_rel >= 0.30`) | Xe bus cao, biển đặt cao → có thể bị loại | `detector.py:489-491` |
| `prefer_onnx` mặc định `True` | Tham số `__init__` có `prefer_onnx: bool = True` (`detector.py:230`), gán `self.prefer_onnx = prefer_onnx` (`:244`). Nghĩa là **luôn** ưu tiên ONNX nếu có file `.onnx` | `detector.py:230,244,271` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test detector | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Model xe | `yolov8n` base: P=0.9863, R=0.9969, mAP50=0.9943, mAP50-95=0.6543, 56.44ms | `PROJECT_FACTS.md:66-101` (mục 4) |
| Model biển | `best_hue_gate`: P=0.915, R=0.9168, mAP50=0.9602, mAP50-95=0.7439, `imgsz 416`, 216 train / 67 val, 437.5s | `PROJECT_FACTS.md:66-101` (mục 4) |
| Số điều kiện lọc biển | 7 | `detector.py:480-501` |
| `iou_thresh` xe | 0.55 | `detector.py:598` |
| `contain_thresh` xe | 0.82 | `detector.py:599` |
| `conf_threshold` mặc định | 0.45 | `detector.py:346` |

---

## 6. Giới hạn

1. **Chưa đo** precision/recall trên dữ liệu thực địa ban đêm / mưa. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** 7 ngưỡng lọc biển có hiệu chỉnh cho xe buýt cao hay không. `[CẦN XÁC NHẬN]`
3. **Đã xác nhận** `prefer_onnx` mặc định `True` (`detector.py:230`) — luôn ưu tiên ONNX khi có file `.onnx`.
4. **Chưa có test** khoá hành vi `_suppress_overlapping_vehicles` với box lồng nhau. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** dataset 216 train / 67 val có đủ đại diện cho 5 loại xe tại bến. `[CẦN XÁC NHẬN]`
