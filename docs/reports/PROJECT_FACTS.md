# BÁO CÁO SỐ LIỆU ĐO ĐƯỢC — Kiosk Rental System

> ⚠️ **TỆP NÀY ĐƯỢC SINH TỰ ĐỘNG — KHÔNG SỬA TAY.**
> Mọi con số đều đo tại thời điểm chạy. Sinh lại bằng:
> `powershell ./scripts/generate_report.ps1`

| Thuộc tính | Giá trị |
| :--- | :--- |
| Thời điểm sinh (cuối script) | 2026-12-22 22:52:48 |
| Thời điểm bắt đầu chạy | 2026-12-22 22:48:58 |
| HEAD lúc đo | `9aa94ac` |
| Nhánh | `main` |
| Tổng commit | 80 |
| Tệp được git theo dõi (root, không kể gitlink) | 902 |
| Tệp được git theo dõi (submodule `kiosk_rental`) | 696 |
| Tổng tệp được git theo dõi | 1598 |
| Working tree | DIRTY — 47 mục (root 37, submodule 10) |

**Dirty theo kho (root + submodule):**

| Kho | Mục dirty | Tracked | Untracked |
| :--- | ---: | ---: | ---: |
| Root repo (`.`) | 37 | 24 | 13 |
| Submodule `kiosk_rental` | 10 | 7 | 3 |
| **Tổng** | **47** | **31** | **16** |

> ⚠️ **Working tree DIRTY (47 mục: root 37, submodule 10)** — số liệu dưới đây đo trên trạng thái working tree tại thời điểm sinh, **KHÔNG** phải riêng commit `9aa94ac`. Sinh lại sau khi commit/stash nếu cần số liệu tương ứng một commit sạch.

Chi tiết mục dirty (tối đa 25 mỗi kho — chạy `git status --porcelain` để xem đủ):

- root: `M .agents/skills/bxh-architect-domain/references/codebase-map.md`
- root: `M .agents/skills/bxh-edge-iot/SKILL.md`
- root: `M .agents/skills/bxh-edge-iot/references/codebase-map.md`
- root: `M .github/workflows/governance.yml`
- root: `M ARCHITECTURE.md`
- root: `M GLOSSARY.md`
- root: `M ai_service/test_alpr.py`
- root: `M deploy/nginx/default.conf`
- root: `M docker-compose.yml`
- root: `M docs/DEPLOYMENT_PLAN.md`
- root: `D docs/HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO.md`
- root: `M docs/archive/README.md`
- root: `M docs/wiki/00-tong-quan-luong-xuyen-service.md`
- root: `M docs/wiki/README.md`
- root: `M docs/wiki/backend/03-barrier-control.md`
- root: `M docs/wiki/cau-hoi-can-xac-nhan.md`
- root: `M docs/wiki/edge/01-http-relay-server.md`
- root: `M docs/wiki/edge/05-edge-env-preflight.md`
- root: `M docs/wiki/edge/06-nssm-services.md`
- root: `M kiosk_rental`
- root: `M scripts/generate_report.ps1`
- root: `M scripts/harness_check.ps1`
- root: `M scripts/install_edge_services_nssm.ps1`
- root: `M scripts/verify_governance.ps1`
- root: `?? docs/OPERATIONS_24_7.md`
- root: … và 12 mục khác
- submodule: `M .env.example`
- submodule: `M Dockerfile`
- submodule: `M app/Http/Controllers/Admin/GateMonitorController.php`
- submodule: `M app/Http/Middleware/VerifyGateDevice.php`
- submodule: `M config/logging.php`
- submodule: `M phpunit.xml`
- submodule: `D tests/Unit/ExampleTest.php`
- submodule: `?? .dockerignore`
- submodule: `?? tests/Feature/Contract/`
- submodule: `?? tests/Unit/PhpUnitStrictConfigTest.php`


## 1. Quy mô mã nguồn (LOC thô — tách production / test / benchmark)


**Tổng hợp theo loại:**

| Loại | LOC |
| :--- | ---: |
| Production (app + migrations + service/lib) | 87168 |
| Test | 57058 |
| Benchmark/eval | 7064 |
| **Tổng** | **151290** |

**Chi tiết:**

| Phân hệ | Hạng mục | Loại | Ngôn ngữ | LOC |
| :--- | :--- | :--- | :--- | ---: |
| Backend — ứng dụng | `kiosk_rental/app` | production | PHP | 36000 |
| Backend — migrations | `kiosk_rental/database/migrations` | production | PHP | 5546 |
| Backend — test | `kiosk_rental/tests` | test | PHP | 34403 |
| AI Vision — service | `ai_service/*.py` (trừ test/bench) | production | Python | 9893 |
| AI Vision — test | `ai_service/test_*.py` | test | Python | 5870 |
| AI Vision — benchmark/eval | `benchmark_detector.py`, `evaluate.py`, `prepare_benchmark_dataset.py` | benchmark | Python | 424 |
| Edge / Scripts — service | `scripts/*.py` (trừ test/bench) | production | Python | 7887 |
| Edge / Scripts — test | `scripts/test_*.py` | test | Python | 5285 |
| Edge / Scripts — benchmark | `scripts/benchmark_edge_load.py`, `scripts/ai_experiments/**` | benchmark | Python | 6640 |
| Mobile — ứng dụng | `mobile_app/lib` | production | Dart | 27842 |
| Mobile — test | `mobile_app/test` | test | Dart | 11500 |

> Đếm **dòng thô** (gồm dòng trống/chú thích — không phải SLOC); không gồm `vendor`/`node_modules`/`build`/`.dart_tool`. Test/benchmark tách riêng, không cộng vào LOC production.

## 2. Số lượng thành phần (đếm tệp thật)

| Thành phần | Số lượng |
| :--- | ---: |
| Controllers (Laravel, không gồm base Controller) | 46 |
| Models (Eloquent) | 39 |
| Services | 35 |
| Migrations | 99 |
| Test files (Backend) | 109 |
| Test files (Mobile) | 29 |
| Module Python (AI Service) | 25 |
| Tệp Dart (Mobile, lib) | 67 |

> Ghi chú: đã loại 1 tệp base `Controller.php` khỏi số Controllers; Test files (Backend) đếm `*Test.php` (gồm tests/Feature, tests/Unit).

## 3. Chỉ mục CodeGraph

| Chỉ số | Giá trị |
| :--- | ---: |
| Tệp được index | 766 |
| Nodes (symbol) | 12,730 |
| Edges (quan hệ) | 30,787 |
| Kích thước DB | 104.79 MB |
| Trạng thái | Cập nhật |

Phân bổ theo ngôn ngữ:

| Ngôn ngữ | Tệp |
| :--- | ---: |
| php | 526 |
| python | 108 |
| dart | 96 |
| javascript | 13 |
| yaml | 7 |
| kotlin | 4 |
| xml | 4 |
| swift | 3 |
| properties | 2 |
| c | 1 |
| liquid | 1 |
| typescript | 1 |

## 4. Metrics mô hình AI (đọc từ JSON gốc)

**YOLOv8n — biển số (base)** — `ai_service\weights\training_metrics.json`

| Chỉ số | Giá trị |
| :--- | ---: |
| epochs | 20 |
| batch_size | 16 |
| img_size | 640 |
| device | cpu |
| training_time_seconds | 4256.42 |
| precision | 0.9863 |
| recall | 0.9969 |
| map50 | 0.9943 |
| map50_95 | 0.6543 |
| inference_time_ms | 56.44 |
| created_at | 2026-10-28 12:07:08 |

**YOLOv8n — cổng Huế (fine-tune)** — `ai_service\weights\hue_gate_training_metrics.json`

| Chỉ số | Giá trị |
| :--- | ---: |
| epochs | 12 |
| batch_size | 16 |
| img_size | 416 |
| device | cpu |
| training_time_seconds | 1745.92 |
| precision | 0.9703 |
| recall | 0.9773 |
| map50 | 0.992 |
| map50_95 | 0.8009 |
| inference_time_ms | 23.68 |
| created_at | 2026-12-13 13:20:02 |


## 5. Kiểm kê dataset (đọc dataset_manifest.json + đếm thực tế trên đĩa)


Nguồn: `dataset_manifest.json` (generated_at: 2026-12-22T17:36:12+07:00). Số ảnh/label đếm thực tế trên đĩa; đối chiếu `datasets[*].splits` của manifest.

| Dataset | Split | Ảnh thực tế | Label thực tế | Ảnh chưa label | Manifest (ảnh/label) | Trạng thái |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `hue_bus_station_field/yolo_plate_crop_grouped` | train | 136 | 136 | 0 | 136 / 136 | OK |
| `hue_bus_station_field/yolo_plate_crop_grouped` | val | 15 | 15 | 0 | 15 / 15 | OK |
| `hue_bus_station_field/yolo_plate_crop_night_grouped` | train | 123 | 123 | 0 | 123 / 123 | OK |
| `hue_bus_station_field/yolo_plate_crop_night_grouped` | val | 6 | 6 | 0 | 6 / 6 | OK |
| `hue_bus_station_field/yolo_plate_crop_night_holdout` | val | 47 | 47 | 0 | 47 / 47 | OK |
| `vietnam_plates_grouped` | train | 358 | 358 | 0 | 358 / 358 | OK |
| `vietnam_plates_grouped` | val | 103 | 103 | 0 | 103 / 103 | OK |
| `vietnam_plates_grouped` | test | 53 | 53 | 0 | 53 / 53 | OK |
| `hue_gate_weather_labeled` | train | 57 | 57 | 0 | 57 / 57 | OK |

**Dataset không phải YOLO:**

- `hue_gate_night_eval` — 6 tệp (video/JSON benchmark); **không phải YOLO dataset** (không có ảnh/label để chấm mAP), không tính vào kiểm kê ảnh/label.

**Holdout (eval-only, tách riêng — ảnh/label đếm thực tế):**

- `hue_bus_station_field/yolo_plate_crop_night_holdout` (val): **47 ảnh / 47 label / 17 xe** — EVAL ONLY, không dùng huấn luyện.

**Leakage audit (từ manifest):** passed=True; cặp chéo split — SHA=0, dHash≤6=0, group=0.

- script: `scripts/ai_experiments/audit_dataset_leakage.py`; generated_at: 2026-12-22T17:36:00+07:00; report: `logs/checkpoint/p3/data_leakage_audit_after.json`

**Manifest inventory:** canonical_datasets=6; canonical_images=898; canonical_labels=898; holdout_images=47; holdout_labels=47; holdout_vehicles=17; day_grouped_train_images=136; day_grouped_val_images=15; night_grouped_train_images=123; night_grouped_val_images=6; weather_labeled_images=57; weather_unlabeled_excluded=201.


## 6. Phiên bản toolchain (đo tại máy chạy)

| Thành phần | Phiên bản |
| :--- | :--- |
| PHP | PHP 8.5.8 (cli) (built: Jul  1 2026 04:02:00) (ZTS Visual C++ 2022 x64) |
| Laravel | Laravel Framework 13.20.0 |
| Dart | Dart SDK version: 3.12.0 (stable) (Fri May 8 01:51:14 2026 -0700) on "windows_x64" |
| Python | Python 3.14.2 |
| Node.js | v25.8.0 |
| CodeGraph | 1.5.0 |

## 7. Kết quả kiểm thử (chạy thật tại thời điểm sinh báo cáo)

| Bộ test | Lệnh | Kết quả |
| :--- | :--- | :--- |
| Backend (PHPUnit) | `php artisan test` | **PASS** — 819 passed, 7317 assertions |
| Mobile (Flutter) | `flutter test` | **PASS** — 216 tests passed (00:31) |
| AI Service (unittest) | `python -m unittest test_alpr` | **PASS** — Ran 182 tests in 71.610s — OK |
| Edge IoT (unittest, 7 module) | `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters scripts.test_edge_preflight_check scripts.test_ops_runtime` | **PASS** — Ran 165 tests in 25.340s — OK (7 module) |

## 8. Kiểm kê tài liệu & độ tươi

| Tài liệu | KB | Cập nhật | Tuổi (ngày) | Trạng thái |
| :--- | ---: | :--- | ---: | :--- |
| `AGENTS.md` | 24.3 | 2026-12-22 | 0 | OK |
| `ARCHITECTURE.md` | 54.2 | 2026-12-22 | 0 | OK |
| `PROJECT_STATUS.md` | 11.7 | 2026-12-22 | 0 | OK |
| `PROJECT_CHARTER.md` | 15.1 | 2026-12-22 | 0 | OK |
| `GLOSSARY.md` | 7.4 | 2026-12-22 | 0 | OK |
| `README.md` | 19.1 | 2026-12-22 | 0 | OK |
| `docs\AI_SERVICE_EVAL.md` | 16.7 | 2026-12-22 | 0 | OK |
| `docs\04_API_Contract.md` | 19.1 | 2026-12-22 | 0 | OK |
| `docs\05_UI_Design_Guidelines.md` | 3.2 | 2026-12-22 | 0 | OK |
| `docs\06_Coding_Conventions.md` | 2.4 | 2026-12-22 | 0 | OK |
| `docs\superpowers\reports\2026-12-22-phase3-delivery.md` | 11.7 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-alpr-vision\SKILL.md` | 3.6 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-alpr-vision\references\codebase-map.md` | 10.7 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-alpr-vision\references\known-pitfalls.md` | 2.5 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-architect-domain\SKILL.md` | 4.7 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-architect-domain\references\codebase-map.md` | 8.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-architect-domain\references\known-pitfalls.md` | 2.5 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-backend-fintech\SKILL.md` | 3.2 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-backend-fintech\references\codebase-map.md` | 17.6 | 2026-12-22 | 1 | OK |
| `.agents\skills\bxh-backend-fintech\references\known-pitfalls.md` | 2.2 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-edge-iot\SKILL.md` | 8.8 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-edge-iot\references\codebase-map.md` | 11.8 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-edge-iot\references\known-pitfalls.md` | 12.9 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-expert-council\SKILL.md` | 5.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-mobile-flutter\SKILL.md` | 5.3 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-mobile-flutter\references\codebase-map.md` | 17.1 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-mobile-flutter\references\known-pitfalls.md` | 2.7 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-qa-auditor\SKILL.md` | 5.5 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-qa-auditor\references\codebase-map.md` | 9.5 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-qa-auditor\references\known-pitfalls.md` | 2.5 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-ui-ux\SKILL.md` | 5.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-ui-ux\references\codebase-map.md` | 9.7 | 2026-12-15 | 8 | OK |
| `.agents\skills\bxh-ui-ux\references\known-pitfalls.md` | 4.7 | 2026-12-12 | 10 | OK |

## 9. Cảnh báo tự động phát hiện

Không có tài liệu nào vượt ngưỡng 30 ngày.

Test bị skipped: **0** (không có test nào bị skipped trong 4 bộ đã chạy).

---

_Sinh bởi `scripts/generate_report.ps1` — thời điểm ghi (cuối script): 2026-12-22 22:52:48; thời lượng: 230 giây._
