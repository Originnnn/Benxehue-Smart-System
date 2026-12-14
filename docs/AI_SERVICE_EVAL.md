# AI SERVICE EVALUATION — số liệu thật và giới hạn (2026-12-13)

> Tài liệu này phân biệt rõ **val trong train-run** (có thể lạc quan) với **holdout độc lập**
> (nguồn đo trung thực để báo cáo). Không tuyên bố đạt ≥98% ngoài thực địa.

## 1. Model production

- Weights: **v3_nightboost/seed_42** — `best_hue_gate.onnx` SHA-256 `9a0b63db…e598f5`,
  `best_hue_gate.pt` `ae2a7dfb…dea5c7` (xem `ai_service/weights/MANIFEST.json` + `weights/backup/CHECKSUMS.txt`).
- Train: 12 epochs, imgsz=416, batch=16, warm-start từ v2 backup, trên `yolo_merged_gate_grouped_nightboost`
  (nightboost 3x cho ảnh đêm, giữ nguyên val/test).
- Rollback v2: `ai_service/weights/backup/ROLLBACK.md`.

## 2. Phân biệt hai loại số liệu

| Loại | Nguồn | Ý nghĩa |
| --- | --- | --- |
| **Val trong train-run** | `ai_service/weights/hue_gate_training_metrics.json` | Tập val cùng phân phối dữ liệu train (đã dùng để chọn model/epoch) → **KHÔNG dùng để kết luận tổng quát hóa**. |
| **Holdout độc lập** | `datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/` | Clip đêm 12/12/2026 + phần chưa dùng của 07/12; tách theo xe, zero-leakage; **EVAL ONLY**. |

## 3. Protocol đo (tái lập được)

1. **Grouped split chống rò rỉ theo biển/xe**: script `scripts/ai_experiments/verify_leakage_and_regroup.py`.
   Bản split cũ phát hiện 1 biển xuất hiện ở cả train+test (`75B01828`, `runs/eval_exp/leakage_check.csv`)
   → tạo `yolo_merged_gate_grouped`/`yolo_vcrop_grouped` chia theo nhóm biển.
2. **Night holdout tách theo xe**: `scripts/ai_experiments/build_night_holdout.py` (3 detector đề xuất bbox,
   loại frame đã dùng, đối chiếu biển; người duyệt trước khi finalize).
3. **3 seed** (42, 123, 2026): `scripts/ai_experiments/run_multiseed_and_holdout_eval.py`
   (train 12 epochs + export ONNX + eval trên night val/day val/vcrop grouped test/night holdout).
4. **Subset đồng thuận**: chỉ tính trên các xe mà ≥2/3 model cho cùng biển (`holdout_agree2_summary.json`).
5. **End-to-end video**: `alpr_pipeline.py --video ... --no-api --no-overlay --benchmark-json ...`.

## 4. Kết quả thật

### 4.1. Val trong train-run (seed_42) — tham khảo, không phải generalization

| Precision | Recall | mAP@0.5 | mAP@0.5:0.95 | Epochs |
| ---: | ---: | ---: | ---: | ---: |
| 97.03% | 97.73% | **99.20%** | 80.09% | 12 |

### 4.2. Holdout đêm độc lập (47 ảnh / 17 xe)

| Model | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
| --- | ---: | ---: | ---: | ---: |
| seed_42 ONNX (production) | 100.00% | 93.62% | **93.50%** | 76.46% |
| seed_42 PT | 100.00% | 89.36% | 89.50% | 71.38% |
| baseline v2 ONNX (cũ) | 100.00% | 69.85% | 70.50% | 59.83% |
| v3 grouped ONNX | 100.00% | 80.85% | 80.50% | 59.93% |

### 4.3. Mean ± std 3 seed trên holdout (ONNX)

| Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
| ---: | ---: | ---: | ---: |
| 99.22% ± 1.34 | 87.94% ± 6.50 | **87.80% ± 6.65** | 70.22% ± 7.32 |

(PT: mAP50 86.50% ± 5.20; recall 86.52% ± 4.91.)

### 4.4. Các tập khác (ONNX, mean 3 seed)

| Tập | mAP@0.5 | ghi chú |
| --- | ---: | --- |
| night val (29 ảnh) | 96.39% ± 0.20 | in-domain, dùng chọn model |
| day val (38 ảnh) | 91.11% ± 7.27 | biến động seed lớn |
| vcrop grouped test (134 ảnh) | 98.81% ± 0.54 | crop phương tiện ngoài camera |

### 4.5. Tập con 14 xe đồng thuận (40 ảnh)

| Model | mAP@0.5 | mAP@0.5:0.95 |
| --- | ---: | ---: |
| seed_42 ONNX | 97.50% | 78.83% |
| seed_123 ONNX | 97.43% | 78.23% |
| seed_2026 ONNX | 87.50% | 66.96% |
| baseline v2 ONNX | 82.50% | 69.99% |

### 4.6. End-to-end video (production ONNX, stride=4, không gửi API)

| Clip | FPS xử lý | Event | Ghi chú |
| --- | ---: | ---: | --- |
| CAM_IN_01 98s | 13.1 | 5 | 3 biển chốt + 2 UNVERIFIED (đều là xe thật, 1 có candidate `75C10289`); đo lại 2026-12-14 sau fix guard (HEAD=5, bản lỗi=4) |
| CAM_OUT_01 146s | 10.7 | 9 | 8 biển chốt + 1 UNVERIFIED (xe thật, không đọc được biển) |
| night_v2 | 17.6 | 2 | 1 biển chốt + 1 UNVERIFIED candidate `79H16385` (**chưa xác nhận**, không phải biển thật) |

UNVERIFIED audit chi tiết: `docs/P0_UNVERIFIED_AUDIT.md` (precision xe thật 4/4; 2 candidate chưa xác nhận).

### 4.7. Đo lại 2026-12-14 — hồi quy guard UNVERIFIED và cách sửa

- HEAD (`e605004`, `alpr_pipeline.py` trước fix) trên clip CAM_IN_01 98s: **5 event**
  (3 biển + 2 UNVERIFIED), gồm track 6 `UNVERIFIED` lúc 80.4s — xe tải/bus thật ở mép phải khung hình.
- Working tree trước fix ra **4 event**: `_is_departing_exit_remnant` chỉ dựa vào
  "trong 8s sau lần chốt biển + bbox chạm mép" nên chặn oan track 6 (khác class, bbox không
  chồng lấn với xe vừa chốt `75A38201`). Đây là **hồi quy mất sự kiện xe thật**, không phải chủ ý.
- Sau fix (yêu cầu **cùng class phương tiện** với lần chốt biển gần nhất): 5 event trở lại
  (`75C06314`, `75A26747`, `75A38201` + 2 UNVERIFIED), `13.13 FPS`; raw JSON
  `runs/review_check/benchmark_CAM_IN_01_98s_fixed.json`.
- Đồng thời log `WARNING "Xe đứng chờ barie..."` chỉ ghi **1 lần/sự kiện** thay vì mỗi frame
  (trước ~10 dòng/giây khi xe chờ; logic dedup phát event giữ nguyên).
- File so sánh: `runs/review_check/head_CAM_IN_01_98s.json` (HEAD),
  `runs/review_check/benchmark_CAM_IN_01_98s.json` (bản lỗi 4 event), `runs/review_check/track6_debug.log`.

## 5. Giới hạn — KHÔNG được bỏ qua khi báo cáo

1. Holdout chỉ có **17 nhóm xe**, trong đó **12 nhóm biển không đọc được** (`UNREADABLE_BLUR`) và
   chỉ **5 nhóm có biển đọc được**. Vì vậy kiểm tra rò rỉ chắc chắn chỉ thực hiện được với **5 xe**;
   12 nhóm còn lại chỉ loại trừ theo khoảng frame/thời gian, chưa thể đối chiếu biển.
2. Chưa có tập **mưa** có nhãn; chưa nghiệm thu 200 lượt thực địa.
3. Val train-run 99.2% **không phải** bằng chứng tổng quát hóa; holdout 93.5% mới là số nên trích dẫn
   kèm giới hạn trên.
4. Biển ứng viên `79H16385`/`75C10289` chưa được người xác nhận; không ghi là biển thật.
5. Subset 14 xe đồng thuận bị chọn theo model (selection bias) — chỉ dùng để so sánh tương đối.
6. Toàn bộ số liệu đo trên GPU DirectML/CPU Ryzen; FPS phụ thuộc máy, không cam kết cho edge khác.

## 6. Tái lập

~~~powershell
# 1. Dữ liệu train/eval ngoài repo
$env:AI_EXPERIMENTS_CLEAN_DIR = 'D:/datasets/anh-xe-benxehue-clean'
$env:AI_EXPERIMENTS_VIDEO_DIR  = 'D:/videos/cong_dem'
# 2. Cài môi trường
python -m pip install -r requirements-train.txt
# 3. Kiểm weights
python scripts/verify_weights.py
# 4. Eval holdout
python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.onnx --data datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/data.yaml --split val --out-json runs/eval_audit/holdout.json
# 5. Multiseed + holdout (tốn thời gian, cần dữ liệu ngoài repo)
python scripts/ai_experiments/run_multiseed_and_holdout_eval.py
~~~

Manifest dữ liệu: `dataset_manifest.json` (số ảnh, split, SHA danh sách file, nguồn) và
`ai_service/weights/MANIFEST.json` (SHA weights).

### 6.1. Kiểm chứng bằng venv sạch (2026-12-13)

- Tạo venv mới Python 3.14.2 (ngoài repo) và `uv pip install -r requirements-lock.txt`: **OK** (27 gói;
  `onnxruntime-directml==1.24.4` cung cấp `DmlExecutionProvider`). `pyserial==3.5` được thêm vào lock vì
  AI unittest có import Edge bridge (`http_relay_server`, `rfid_hardware_bridge`).
- `python -m unittest test_alpr.py` trong venv: **Ran 127 tests — OK** (2026-12-13).
  Đo lại 2026-12-14 sau fix guard/log: **Ran 134 tests — OK**, `62.1s`.
- Chạy `alpr_pipeline.py --video night_gate_highlight_v2.mp4` trong venv: **PASS**, 2 event
  (1 biển chốt + 1 UNVERIFIED candidate `79H16385`), weights SHA `9a0b63db…` đúng.
- Lưu ý trung thực: FPS đo trong venv sạch ~5.1 FPS so với 14–18 FPS ở môi trường dev (cùng clip,
  cùng provider DirectML) — khác biệt môi trường runtime cần điều tra thêm; không ảnh hưởng correctness.
- Cảnh báo lock: KHÔNG cài cả `onnxruntime` và `onnxruntime-directml` cùng lúc (xem đầu file lock).
