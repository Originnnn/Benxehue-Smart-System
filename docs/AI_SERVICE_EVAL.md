# AI SERVICE EVALUATION — số liệu thật và giới hạn (cập nhật 2026-12-22, Phase 3 + Phase 6)

> Tài liệu này là **nguồn sự thật duy nhất cho số liệu AI**; phân biệt rõ **val trong train-run** (có thể lạc quan)
> với **holdout độc lập** (nguồn đo trung thực để báo cáo). Không tuyên bố đạt ≥98% ngoài thực địa.
>
> **Phase 3 (2026-12-22):** đã audit rò rỉ dataset (SHA-256 + dHash≤6 + group-id), rebuild split zero-leak,
> chạy lại holdout (raw JSON + SHA weights) và đối chiếu multiseed. Chi tiết §0; raw JSON trong
> `scripts/ai_experiments/results/phase3/`; log trong `logs/checkpoint/p3/data_*`.

## 0. Phase 3 (2026-12-22) — audit rò rỉ, rebuild split, chạy lại holdout

### 0.1. Dataset trước → sau (zero-leak)

- Script tái lập: `scripts/ai_experiments/audit_dataset_leakage.py` — SHA-256 file, dHash 64-bit (ảnh xám 9×8,
  Hamming ≤ 6), group-id theo passage/xe/biển/clip; exit 0 chỉ khi 0 cặp chéo split.
- **Trước (legacy gốc):** 1 cặp SHA trùng chéo split (`vn_plate_001_futa_bus_75B01234` ↔
  `vn_plate_012_test_futa_exit_75B01234`), **1732** cặp dHash≤6, **7838** cặp group; day val **22/38** ảnh
  thuộc 9 nhóm train; night **29/29** val thuộc nhóm train. (Số 25/28/8 ở audit 12-22 không tái lập được vì
  không lưu script/biến thể dHash; dùng số tái lập ở `data_leakage_audit_before.json`.) → FAIL.
- **Sau (canonical grouped):** **0 / 0 / 0** cặp chéo split; holdout 47 ảnh so với 4 dataset canonical khác
  cũng **0** cặp (SHA/dHash/group) → **PASS**. Raw: `logs/checkpoint/p3/data_leakage_audit_before.json`,
  `data_leakage_audit_after.json`, `data_leakage_{before,after}.log`, `data_leakage_pairs_*.csv`.
- Rebuild: `scripts/ai_experiments/rebuild_leak_free_splits.py` (union-find group-id + SHA + dHash≤6; không sửa
  dataset gốc — chỉ tạo bản `*_grouped`/`hue_gate_weather_labeled`). Manifest: `dataset_manifest.json` v2
  (`leakage_audit`, `inventory`, `legacy_datasets`).

| Dataset canonical | Train | Val | Test | Ghi chú |
| --- | ---: | ---: | ---: | --- |
| `yolo_plate_crop_grouped` | 136 | 15 | – | 3 ảnh `pos_` label rỗng bị loại; val = 14 pos + 1 neg |
| `yolo_plate_crop_night_grouped` | 123 | 6 | – | val = 1 xe `v2_truck75C` |
| `vietnam_plates_grouped` | 358 | 103 | 53 | đổi thành viên, giữ nguyên kích thước |
| `hue_gate_weather_labeled` | 57 | – | – | chỉ ảnh CÓ label; 201 ảnh chưa label bị loại khỏi `data.yaml`; train-only |
| `yolo_plate_crop_night_holdout` (EVAL ONLY) | – | 47 | – | 17 xe; KHÔNG đổi |

- **Ảnh hưởng:** val day 38→15, val night 29→6. Các số `night_val`/`day_val` cũ (96.39% / 91.11%) thuộc split
  có rò rỉ → **KHÔNG còn là số reportable** (xem §4.4). Holdout giữ nguyên 47 ảnh/17 xe.
- **Limitation:** checkpoint production (v3_nightboost/seed_42) đã huấn luyện trên `yolo_merged_gate_grouped_nightboost`
  (gatenight chứa dữ liệu night gốc) nên val grouped mới **không phải holdout** cho model hiện tại; chỉ holdout
  47 ảnh là độc lập. Các dataset grouped ngoài repo (`yolo_merged_gate_grouped*`) không có trong repo nên
  không audit lại được — holdout là bằng chứng ngoài-domain duy nhất.

### 0.2. Chạy lại holdout 47 ảnh (raw JSON + SHA weights)

| Model | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 | Raw JSON (2026-12-22) |
| --- | ---: | ---: | ---: | ---: | --- |
| seed_42 ONNX (production) | 100.00% | 93.62% | **93.50%** | 76.46% | `scripts/ai_experiments/results/phase3/holdout_best_hue_gate_onnx.json` |
| seed_42 PT | 100.00% | 89.36% | 89.50% | 71.38% | `scripts/ai_experiments/results/phase3/holdout_best_hue_gate_pt.json` |

- Lệnh: `python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.onnx --data datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/data.yaml --split val --out-json ...`
  (log `logs/checkpoint/p3/data_eval_holdout_onnx.log`; PT: `data_eval_holdout_pt.log`).
- SHA weights trong raw JSON: ONNX `9a0b63db…e598f5`, PT `ae2a7dfb…dea5c7` — khớp `ai_service/weights/MANIFEST.json`.
- **Kết quả trùng khít số công bố** (93.50 / 93.62 / 100.00; PT 89.50 / 89.36 / 100.00) — không đổi.
- Multiseed 3 seed (42/123/2026, ONNX): mAP@0.5 từng seed **93.50 / 89.41 / 80.50** → mean **87.80%**,
  **std mẫu (ddof=1, n−1) = 6.65%**; recall 87.94% ± 6.50; precision 99.22% ± 1.34; mAP50-95 70.22% ± 7.32.
  Đối chiếu tự động: `scripts/ai_experiments/verify_ai_evidence_phase3.py` → **PASS**;
  `scripts/ai_experiments/results/phase3/evidence_summary.json`; raw per-seed `runs/eval_multiseed/seed*_onnx_night_holdout.json`
  và `multiseed_summary.json`.
- **Provenance:** `ai_service/weights/training_metrics.json` có `model = ai_service/weights/yolov8n.pt` — đó là
  **model nền YOLOv8n** (train_yolo.py ghi field `model` = base weights truyền vào), **KHÔNG phải** model production;
  không dùng 98.63 / 99.69 / 99.43 làm số production. `hue_gate_training_metrics.json` là val trong train-run
  (đã dùng chọn model/epoch) → không phải generalization. Số production chỉ lấy từ holdout ở trên.
- **Tests AI:** `python -m unittest test_alpr.py` → **Ran 182 tests — OK** (2026-12-22 Phase 6, `logs/checkpoint/p6/p6-b_ai_full_final.log`; +4 accuracy regression tests).
- **Accuracy regression (Phase 6, 2026-12-22):** thêm 4 test `TestPhase3HoldoutAccuracyRegression` trong `ai_service/test_alpr.py`: mAP@0.5 ≥ 0.93, recall ≥ 0.93, SHA weights khớp raw JSON + đĩa, protocol holdout khóa (val, conf 0.45, iou 0.5, 47 ảnh/47 label, class license_plate), đối chiếu `evidence_summary.json`. Chạy riêng: **Ran 4 tests — OK** (`logs/checkpoint/p6/p6-b_accuracy_1.log`); full AI: **Ran 182 tests — OK** (`logs/checkpoint/p6/p6-b_ai_full_final.log`).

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

> Lưu ý: đây là **val trong train-run** (đã dùng chọn model/epoch) — không phải generalization. Số này cũng không tái lập được sau rebuild vì split val cũ có rò rỉ; chỉ giữ để đối chứng.

### 4.2. Holdout đêm độc lập (47 ảnh / 17 xe)

| Model | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
| --- | ---: | ---: | ---: | ---: |
| seed_42 ONNX (production) | 100.00% | 93.62% | **93.50%** | 76.46% |
| seed_42 PT | 100.00% | 89.36% | 89.50% | 71.38% |
| baseline v2 ONNX (cũ) | 100.00% | 69.85% | 70.50% | 59.83% |
| v3 grouped ONNX | 100.00% | 80.85% | 80.50% | 59.93% |

**Chạy lại 2026-12-22 (Phase 3):** seed_42 ONNX ra đúng 100.00% / 93.62% / 93.50% / 76.46%, PT đúng 100.00% / 89.36% / 89.50% / 71.38% — raw JSON + SHA weights xem §0.2. Các dòng baseline v2 / v3 grouped là số lịch sử 2026-12-13 (không chạy lại).

### 4.3. Mean ± std 3 seed trên holdout (ONNX)

| Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
| ---: | ---: | ---: | ---: |
| 99.22% ± 1.34 | 87.94% ± 6.50 | **87.80% ± 6.65** | 70.22% ± 7.32 |

(PT: mAP50 86.50% ± 5.20; recall 86.52% ± 4.91.)

Cách tính (đối chiếu 2026-12-22 bởi `scripts/ai_experiments/verify_ai_evidence_phase3.py`): mAP@0.5 ONNX từng seed = 93.50 / 89.41 / 80.50 (seed 42/123/2026); mean = trung bình cộng = 87.80%; std = **độ lệch chuẩn mẫu (ddof=1, n−1)** = 6.65%. Recall 93.62/89.36/80.85 → 87.94 ± 6.50; precision 100/97.67/100 → 99.22 ± 1.34. Raw per-seed: `runs/eval_multiseed/seed42|123|2026_onnx_night_holdout.json`; tổng hợp: `runs/eval_multiseed/multiseed_summary.json`.

### 4.4. Các tập khác (ONNX, mean 3 seed) — LEGACY LEAKY SPLIT, KHÔNG REPORTABLE

| Tập | mAP@0.5 | ghi chú |
| --- | ---: | --- |
| night val cũ (29 ảnh) | ~~96.39% ± 0.20~~ | **RÒ RỈ** — 29/29 val thuộc nhóm train; KHÔNG dùng |
| day val cũ (38 ảnh) | ~~91.11% ± 7.27~~ | **RÒ RỈ** — 22/38 val thuộc 9 nhóm train; KHÔNG dùng |
| vcrop grouped test (134 ảnh) | 98.81% ± 0.54 | dataset ngoài repo, chưa audit lại được; chỉ tham khảo |

Sau rebuild (§0.1), val day mới = 15 ảnh và val night mới = 6 ảnh/1 xe — quá nhỏ và model production đã thấy dữ liệu này khi train, nên **không chạy lại để thay holdout** và không dùng để kết luận. Số tổng quát hóa duy nhất vẫn là holdout 93.50% mAP / 93.62% recall.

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
7. **Dataset leak (đã sửa 2026-12-22):** split day/night/vn gốc có rò rỉ (xem §0.1); các số `night_val`/`day_val` cũ **không reportable**. Split canonical grouped mới zero-leak nhưng val quá nhỏ (day 15 ảnh; night 6 ảnh/1 xe) và model production đã thấy dữ liệu này khi train → không thay được holdout.
8. `yolo_merged_gate_grouped*` (dataset train production) nằm ngoài repo → không audit lại được; holdout 47 ảnh là bằng chứng độc lập duy nhất.
9. `training_metrics.json` (`model = yolov8n.pt`) là model nền, không phải production; không trích dẫn 98.63/99.69/99.43 như kết quả hệ thống.

## 6. Tái lập

~~~powershell
# 1. Audit rò rỉ: legacy (FAIL baseline) rồi canonical (PASS 0 cặp)
python scripts/ai_experiments/audit_dataset_leakage.py --scope legacy --out-json logs/checkpoint/p3/data_leakage_audit_before.json --out-csv logs/checkpoint/p3/data_leakage_pairs_before.csv
python scripts/ai_experiments/audit_dataset_leakage.py --scope canonical --out-json logs/checkpoint/p3/data_leakage_audit_after.json --out-csv logs/checkpoint/p3/data_leakage_pairs_after.csv
# 2. Rebuild zero-leak (idempotent; không sửa dataset gốc) + manifest
python scripts/ai_experiments/rebuild_leak_free_splits.py
python scripts/ai_experiments/build_phase3_manifest.py
# 3. Eval holdout (raw JSON + SHA weights) — 2026-12-22
python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.onnx --data datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/data.yaml --split val --out-json scripts/ai_experiments/results/phase3/holdout_best_hue_gate_onnx.json
python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.pt --data datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/data.yaml --split val --out-json scripts/ai_experiments/results/phase3/holdout_best_hue_gate_pt.json
# 4. Đối chiếu multiseed + provenance + SHA (PASS)
python scripts/ai_experiments/verify_ai_evidence_phase3.py
python scripts/verify_weights.py
# 5. Multiseed + holdout đầy đủ (tốn thời gian, cần dữ liệu ngoài repo)
$env:AI_EXPERIMENTS_CLEAN_DIR = 'D:/datasets/anh-xe-benxehue-clean'
$env:AI_EXPERIMENTS_VIDEO_DIR  = 'D:/videos/cong_dem'
python scripts/ai_experiments/run_multiseed_and_holdout_eval.py
~~~

Manifest dữ liệu: `dataset_manifest.json` v2 (canonical datasets + `leakage_audit` + `inventory` +
`legacy_datasets` để đối chứng) và `ai_service/weights/MANIFEST.json` (SHA weights).

### 6.1. Kiểm chứng bằng venv sạch (2026-12-13)

- Tạo venv mới Python 3.14.2 (ngoài repo) và `uv pip install -r requirements-lock.txt`: **OK** (27 gói;
  `onnxruntime-directml==1.24.4` cung cấp `DmlExecutionProvider`). `pyserial==3.5` được thêm vào lock vì
  AI unittest có import Edge bridge (`http_relay_server`, `rfid_hardware_bridge`).
- `python -m unittest test_alpr.py` trong venv: **Ran 127 tests — OK** (2026-12-13).
  Đo lại 2026-12-14 sau fix guard/log: **Ran 134 tests — OK**, `62.1s`.
- Cập nhật 2026-12-22 (Phase 3): chạy lại `python -m unittest test_alpr.py` → **Ran 178 tests — OK**
  (`logs/checkpoint/p3/data_ai_unittest.log`).
- Cập nhật 2026-12-22 (Phase 6): +4 test accuracy regression → **Ran 182 tests — OK**
  (`logs/checkpoint/p6/p6-b_ai_full_final.log`; `p6-b_accuracy_1.log`).
- Chạy `alpr_pipeline.py --video night_gate_highlight_v2.mp4` trong venv: **PASS**, 2 event
  (1 biển chốt + 1 UNVERIFIED candidate `79H16385`), weights SHA `9a0b63db…` đúng.
- Lưu ý trung thực: FPS đo trong venv sạch ~5.1 FPS so với 14–18 FPS ở môi trường dev (cùng clip,
  cùng provider DirectML) — khác biệt môi trường runtime cần điều tra thêm; không ảnh hưởng correctness.
- Cảnh báo lock: KHÔNG cài cả `onnxruntime` và `onnxruntime-directml` cùng lúc (xem đầu file lock).
