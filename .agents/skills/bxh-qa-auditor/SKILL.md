---
name: bxh-qa-auditor
description: Use when running or repairing the unified harness, generating measured project reports (PROJECT_FACTS.md), auditing test coverage and quality gates across Backend/Mobile/AI/Edge, checking CodeGraph index health, or running load and benchmark tests.
---

# Chuyên gia QA, Harness & Dữ liệu Đo — Bến xe Huế (`bxh-qa-auditor`)

## Vai trò & Phạm vi
Phụ trách **năng lực kiểm chứng** của dự án: `scripts/harness_check.ps1` (unified harness 5 thành phần), `scripts/generate_report.ps1` + `docs/reports/PROJECT_FACTS.md` (số liệu đo), kiểm kê và sức khỏe các bộ test (PHPUnit / `flutter test` / Python `unittest`), trạng thái index CodeGraph, và load/benchmark (`scripts/benchmark_edge_load.py`, `runs/`).

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi cần chạy/khôi phục harness, thu số liệu cho luận văn hoặc báo cáo, audit độ phủ test và cổng chất lượng, kiểm tra index CodeGraph, hoặc chạy benchmark tải.
- **Chuyển chuyên gia khác** (chuyên gia này **không** sửa logic nghiệp vụ):
  - Test PHP/Laravel đỏ do logic, migration, webhook → `bxh-backend-fintech`.
  - `flutter analyze`/`flutter test` đỏ do widget/state → `bxh-mobile-flutter`.
  - Test ALPR đỏ do ngưỡng/OCR → `bxh-alpr-vision`.
  - Test RFID/relay đỏ do driver/phần cứng → `bxh-edge-iot`.
  - Sơ đồ kiến trúc lỗi thời → `bxh-architect-domain`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Chạy trước, kết luận sau**: luôn lấy output thật (`harness_check.ps1`, `php artisan test`, `dart analyze`, `flutter test`, `python -m unittest`) — không suy đoán trạng thái test.
3. **Số liệu phải đo, không viết tay** (mục ⑦ `AGENTS.md`): mọi con số trong báo cáo/luận văn lấy từ [docs/reports/PROJECT_FACTS.md](../../../docs/reports/PROJECT_FACTS.md) (máy sinh), kèm mốc thời gian sinh, `HEAD lúc đo` và trạng thái `Working tree`; số AI lấy từ [docs/AI_SERVICE_EVAL.md](../../../docs/AI_SERVICE_EVAL.md).
4. **Định dạng đầu ra khi audit**:
   - **Critical**: Harness đỏ, test fail, `dart analyze` có issue, exit code bị nuốt.
   - **Important**: Số liệu báo cáo lệch/cũ, tài liệu quá `StaleDays`, test thiếu cho tính năng mới, index CodeGraph lỗi thời.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Cổng chất lượng tối thiểu**: `harness_check.ps1` exit `0`; `dart analyze` **0 issue**; `php artisan test` toàn bộ PASS; `python -m unittest` PASS.
- **Trung thực của exit code**: harness chỉ trả `0` khi **mọi** nhánh được chọn đều `PASS`; `SKIPPED`/`WARN`/`FAIL`/`ERROR` đều phải là exit `1` (từ 2026-12-22 script đã sửa; nếu thấy vi phạm → báo lỗi governance).
- **Governance [3b]**: `verify_governance.ps1` cấm số cũ trong 19 tài liệu hiện hành — **bare `148` hợp lệ** (Edge = 148 test); audit/delivery lịch sử/archive không bị check. Pattern đầy đủ: `$currentStalePatterns` trong script.
- **Số liệu đo**: đọc `HEAD lúc đo` + `Working tree` (đếm cả root + submodule) trong [PROJECT_FACTS.md](../../../docs/reports/PROJECT_FACTS.md); nếu HEAD hoặc working tree đã đổi thì sinh lại trước khi trích số. Working tree dirty thì số liệu chỉ đại diện trạng thái đó — không được ghi "khớp commit HEAD".
- **Dataset & AI**: holdout đêm hợp lệ là `datasets/hue_bus_station_field/yolo_plate_crop_night_holdout` — **47 ảnh / 17 xe** (theo `dataset_manifest.json`); `datasets/hue_gate_night_eval` chỉ là video clip + JSON benchmark, không phải dataset YOLO. Số AI chỉ trích từ [AI_SERVICE_EVAL.md](../../../docs/AI_SERVICE_EVAL.md) + raw JSON.
- **Edge suite**: harness chạy đủ **6 module** unittest (gồm `scripts.test_edge_preflight_check`); thiếu 1 module là fail.
- **Độ tươi tài liệu**: mục "Kiểm kê tài liệu & độ tươi" của `PROJECT_FACTS.md` tự cảnh báo tài liệu quá `-StaleDays` (mặc định 30). Danh sách cụ thể đọc từ báo cáo; không chép tay số ở đây.
- **Index CodeGraph**: `codegraph status` phải báo `[OK] Index is up to date`; nếu stale thì nhắc build lại, **không** tự chạy `codegraph init`.
- **Load test**: chỉ chạy `benchmark_edge_load.py` khi đã xác nhận không ảnh hưởng barie thật (`RELAY_DRY_RUN=1` / `--no-relay`).

## Lệnh kiểm chứng nhanh
- Toàn bộ: `powershell ./scripts/harness_check.ps1`
- Từng phần: `-Service Backend` · `-Service Mobile` · `-Service AI` · `-Service Edge` · `-Service Archify`
- Sinh số liệu: `powershell ./scripts/generate_report.ps1` (thêm `-RunTests` để chạy test thật, ~3 phút)
- Backend: `cd kiosk_rental && php artisan test` · đếm case: `php artisan test --list-tests`
- Mobile: `cd mobile_app && dart analyze && flutter test`
- AI: `cd ai_service && python -m unittest test_alpr.py`
- Edge (6 suite): `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters scripts.test_edge_preflight_check`
- Index: `codegraph status`
- Governance: `powershell ./scripts/verify_governance.ps1`
