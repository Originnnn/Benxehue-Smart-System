# Bản đồ Kỹ thuật QA, Harness & Dữ liệu Đo (`bxh-qa-auditor`)

Nguồn: `scripts/harness_check.ps1` · `scripts/generate_report.ps1` · `docs/reports/PROJECT_FACTS.md` · `scripts/benchmark_edge_load.py` · các bộ test trong `kiosk_rental/tests/`, `mobile_app/test/`, `ai_service/`, `scripts/`.

---

## 1. Unified Harness — `scripts/harness_check.ps1`

Tham số: `-Service { All | Backend | Mobile | AI | Edge | Archify }`, mặc định `All`. `All` chạy tuần tự **5 nhánh** (gồm cả `Archify`). Kết thúc bằng bảng `[SUMMARY]` và `exit 0` / `exit 1`.

| Nhánh | Lệnh thực thi bên trong | Điều kiện PASS |
| :--- | :--- | :--- |
| `Backend` | `php artisan --version` → `php artisan test` | exit code `0` |
| `Mobile` | `dart analyze` → `flutter test` | cả hai exit code `0` (`dart analyze` phải **0 issue**) |
| `AI` | `python -m unittest test_alpr.py` (trong `ai_service/`) | exit code `0` |
| `Edge` | `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters scripts.test_edge_preflight_check` | exit code `0` |
| `Archify` | `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs doctor` | exit code `0` |

Ghi chú hành vi (từ 2026-12-22): nhánh nào thiếu tệp đầu vào sẽ ghi `[FAIL]` + `SKIPPED` và **đặt `$hasFailure`**; `WARN` cũng đổi thành `FAIL`. Cuối script kiểm `$results.Values` — chỉ cần một giá trị khác `PASS` là `exit 1`. Muốn biết chi tiết vẫn đọc bảng summary.

## 2. Sinh số liệu — `scripts/generate_report.ps1`

| Tham số | Mặc định | Ý nghĩa |
| :--- | :--- | :--- |
| `-OutputPath` | `docs/reports/PROJECT_FACTS.md` | Nơi ghi báo cáo |
| `-RunTests` | tắt | Chạy test thật để điền số test (tốn ~3 phút) |
| `-StaleDays` | `30` | Ngưỡng cảnh báo tài liệu cũ |

Ghi tệp bằng `UTF8Encoding($false)` (UTF-8 không BOM). `PROJECT_FACTS.md` không được sửa tay — lần sinh sau sẽ ghi đè.

**Các mục của báo cáo** (đánh số tự động): (1) Quy mô mã nguồn — **LOC thô tách production / test / benchmark** (tổng hợp theo loại + chi tiết từng phân hệ; ghi chú đếm dòng thô, không phải SLOC) · (2) Số lượng thành phần (Controllers đã loại base `Controller.php`; có Test files (Mobile)) · (3) Chỉ mục CodeGraph · (4) Metrics mô hình AI đọc từ JSON gốc · (5) Kiểm kê dataset đọc `dataset_manifest.json` + đếm thực tế trên đĩa · (6) Phiên bản toolchain · (7) Kết quả kiểm thử (chỉ khi `-RunTests`) · (8) Kiểm kê tài liệu & độ tươi · (9) Cảnh báo tự động phát hiện.

**Quy tắc mới (từ 2026-12-22, Phase 3):**
- **Working tree đếm cả root + submodule** (`git status --porcelain` + `git -C kiosk_rental status --porcelain`): bảng riêng root/submodule/tổng, tracked/untracked, chi tiết tối đa 25 mục mỗi kho; chỉ ghi `sạch (clean)` khi cả hai sạch. Tệp tracked tách root/submodule/tổng (bỏ gitlink).
- **LOC tách production / test / benchmark** — Backend: `app`+`migrations` production vs `tests`; AI: service production vs `test_*.py` vs `benchmark_detector.py`/`evaluate.py`/`prepare_benchmark_dataset.py`; Edge: `scripts/*.py` production vs `test_*.py` vs `benchmark_edge_load.py`/`scripts/ai_experiments/**`; Mobile: `lib` production vs `test`. Có tổng từng loại; không cộng test/bench vào LOC production.
- **Controllers** không đếm base `Controller.php`; **Edge** đủ **6 module** (thêm `scripts.test_edge_preflight_check`); **timestamp** lấy cuối script (`Thời điểm sinh (cuối script)`), có `Thời điểm bắt đầu chạy` riêng.
- **Cảnh báo skipped**: đọc `skipped` PHPUnit / `~N` Flutter / `skipped=N` unittest; ghi rõ ở bảng kết quả + mục cảnh báo (không tuyên bố phủ đầy đủ nếu >0); cảnh báo khi không đọc được tóm tắt.
- **Dataset**: kiểm kê từ `dataset_manifest.json` + đối chiếu đĩa cho từng split (ảnh/label/chưa label, trạng thái OK/lệch); holdout `yolo_plate_crop_night_holdout` 47 ảnh/47 label/17 xe (EVAL ONLY); `hue_gate_night_eval` là video/JSON benchmark — **không phải dataset YOLO** (trước đây bị đếm nhầm thành dataset rỗng); đọc `leakage_audit` từ manifest và cảnh báo nếu thiếu/chưa pass.

Số liệu hiện hành: đọc trực tiếp đầu tệp [docs/reports/PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md) (thời điểm sinh, `HEAD lúc đo`, `Working tree`). Không chép tay các con số vào đây.

## 3. Kiểm kê Test Suites (số đo thật)

Số case hiện hành: xem mục "Kết quả kiểm thử" trong [docs/reports/PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md) (chỉ có khi sinh bằng `-RunTests`). Không chép lại số ở đây.

- Backend: `php artisan test` (PHPUnit); đếm case: `php artisan test --list-tests`.
- Mobile: `dart analyze` + `flutter test` — 24 tệp `test/*.dart` / 151 test tại 2026-12-22 (xem `PROJECT_FACTS.md` mục "Số lượng thành phần" → Test files (Mobile)).
- AI Service: `python -m unittest test_alpr` (trong `ai_service/`).
- Edge: 6 module — `scripts.test_rfid_driver_transport`, `scripts.test_rfid_bridge_characterization`, `scripts.test_rfid_acceptance`, `scripts.test_http_relay_server`, `scripts.test_review_alpr_dead_letters`, `scripts.test_edge_preflight_check`.

## 4. Load test & Benchmark

- `scripts/benchmark_edge_load.py`: đo tải luồng edge; kết quả ghi vào `runs/benchmark_edge_load*`.
- `ai_service/benchmark_detector.py`: so sánh tốc độ ONNX vs PyTorch.
- `ai_service/evaluate.py`: đánh giá độ chính xác trên dataset.
- Quy tắc an toàn: luôn dùng `RELAY_DRY_RUN=1` hoặc `--no-relay` khi benchmark để không kích xung COM thật.

## 5. Cổng chất lượng (Quality Gates)

| Cổng | Ngưỡng |
| :--- | :--- |
| `harness_check.ps1` | exit `0` và **mọi** nhánh được chọn đều `PASS`; `SKIPPED`/`WARN`/`FAIL`/`ERROR` đều fail |
| `dart analyze` | **0 issue** (0 error, 0 warning, 0 info) |
| `php artisan test` | toàn bộ PASS |
| `python -m unittest` (AI + Edge) | toàn bộ PASS |
| CodeGraph | `codegraph status` báo `[OK] Index is up to date` |
| Tài liệu | tuổi ≤ `-StaleDays` (mặc định 30) |
| Số liệu báo cáo | phải ghi rõ `HEAD lúc đo` + `Working tree` (root + submodule); dirty thì không được coi là "khớp HEAD" |
| Nguồn số | [PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md) là nguồn máy sinh; số AI chỉ từ [AI_SERVICE_EVAL.md](../../../../docs/AI_SERVICE_EVAL.md) + raw JSON |

Ghi chú `scripts/verify_governance.ps1` (cập nhật 2026-12-22): mục [3b] quét 19 tài liệu hiện hành theo các pattern số cũ khai báo trong `$currentStalePatterns` (xem script). **bare `148` là hợp lệ vì Edge = 148 test** — không bị coi là stale; audit checkpoint / delivery lịch sử / archive / scratch được miễn check. Mục [3] cấm pattern stale đã biết trong văn bản quy định; mục [4] kiểm link tương đối của 6 file quy định.

## 6. Trạng thái đo

Không lưu snapshot số liệu ở đây (sẽ lệch ngay sau lần đo kế tiếp). Chạy `powershell ./scripts/generate_report.ps1 -RunTests` và đọc `docs/reports/PROJECT_FACTS.md`.

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)

1. **Không pipe output harness qua `Out-String`.** Lần chạy `-Service All` đầu tiên bị treo >25 phút ở bước `dart analyze` (tiến trình `cmd.exe` quay CPU, **không** sinh `dart.exe` con) khi output bị bọc `| Out-String`. Chạy trực tiếp (để output stream) thì PASS bình thường. Khuyến nghị: chạy `harness_check.ps1` không pipe, hoặc redirect ra file.
2. **`pwsh` không có trên máy này** — chỉ có Windows PowerShell 5.1. Mọi lệnh trong `AGENTS.md` dùng `powershell`, đừng đổi sang `pwsh`.
3. **`generate_report.ps1` quét động mọi thư mục `.agents/skills/bxh-*`** (SKILL.md + references/*.md) và thêm `docs/05`, `docs/06` vào bảng độ tươi (cập nhật 2026-12-22). Chuyên gia mới chỉ cần đúng khuôn 3 tệp là tự được theo dõi.
4. **Dataset đánh giá ban đêm — đọc đúng manifest**: holdout đêm hợp lệ là `datasets/hue_bus_station_field/yolo_plate_crop_night_holdout` — **47 ảnh / 47 label / 17 xe** (EVAL ONLY; `leakage_audit.passed=true` — 0 cặp chéo split, xem `dataset_manifest.json`). `datasets/hue_gate_night_eval` **không phải dataset YOLO** — chỉ là video clip + JSON benchmark, nên facts không còn ghi nhầm nó là dataset rỗng. Số AI hiện hành (holdout, 3-seed) chỉ trích từ [AI_SERVICE_EVAL.md](../../../../docs/AI_SERVICE_EVAL.md), không dùng val train-run cũ (lạc quan do leakage).
5. **Danh sách tài liệu quá hạn** đọc từ mục "Kiểm kê tài liệu & độ tươi" của `PROJECT_FACTS.md` sau khi sinh lại; không dùng tài liệu bị đánh dấu CŨ để trích schema/metrics.

## 7. Lệnh Kiểm chứng

- Toàn bộ: `powershell ./scripts/harness_check.ps1`
- Sinh số liệu: `powershell ./scripts/generate_report.ps1 -RunTests`
- Đếm case PHP: `cd kiosk_rental && php artisan test --list-tests`
- Đếm case Flutter: `cd mobile_app && flutter test --reporter expanded`
- Index: `codegraph status`
