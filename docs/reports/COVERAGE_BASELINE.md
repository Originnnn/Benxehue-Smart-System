# COVERAGE BASELINE — PHP (PCOV) — 2026-12-22

> FR-P6-02.5 · Phase 6 QA. Đây là **số đo thật** từ PHPUnit + PCOV (không phải mục tiêu).
> Cổng chặn: `scripts/check_coverage_threshold.py` — CI coverage job gọi script này để fail nếu coverage giảm dưới floor.

## 1. Kết quả đo (baseline)

| Metric | Đo được | Floor (gate) | Margin | Cách tính |
|---|---:|---:|---:|---|
| Lines (statements) | **83.43%** | 83.00% | +0.43 pp | `coveredstatements / statements` = 16.702 / 20.018 |
| Methods | **52.22%** | 52.00% | +0.22 pp | `coveredmethods / methods` = 518 / 992 |
| Classes | **87.64%** | 87.00% | +0.64 pp | class có ≥1 statement/method được cover / tổng `<class>` = 156 / 178 |

- Clover: `logs/checkpoint/p6/coverage-clover.xml` — 1.190.613 bytes, SHA-256 `8a060e058f9c50419e79e50c830ea6ef17802223c7854fefe2267202b8f5b2aa`, generated **2026-12-22 22:44:35 +07:00**.
- Project metrics (clover): files 178, LOC 36.175, ncloc 33.544, statements 20.018, coveredstatements 16.702, methods 992, coveredmethods 518, classes (PHPUnit) 174, conditionals 0 (PCOV không đo branch coverage).
- Test run: `OK (819 tests, 7317 assertions)`, `Time: 01:35.764`, `Memory: 164.00 MB`, `Runtime: PHP 8.5.8 with PCOV 1.0.12`, PHPUnit 12.5.31, Laravel 13.20.0. Chạy strict không-coverage sau Pint-fix: `819 passed (7323 assertions)`, 81.86s → `p6-b_strict_full_final2.log`.
- Biến thiên giữa 2 lần chạy cùng suite (cùng ngày): lines 83.44% (16.704) / 83.43% (16.702); methods 52.32% (519) / 52.22% (518); classes 87.64% cả hai; assertions 7.325 / 7.317. Floor đặt dưới mức **min quan sát** (margin 0.43 / 0.22 / 0.64 pp).
- Ghi chú: 178 `<class>` node clover nhiều hơn 174 `project.metrics.classes` của PHPUnit (một số node nội bộ/trùng); cột Classes ở trên đếm trực tiếp `<class>` node có `coveredmethods>0` hoặc `coveredstatements>0`.

## 2. Trạng thái mã nguồn lúc đo

- Root HEAD: `9aa94ac`; submodule `kiosk_rental` HEAD: `f30e55c`.
- Working tree: **DIRTY** (các teammate Phase 6 đang sửa song song) — snapshot 22:44: root 32 paths, `kiosk_rental` 10 paths (gồm `phpunit.xml` strict flags + memory_limit, xoá `tests/Unit/ExampleTest.php`, thêm contract tests).
- Vì vậy số trên đại diện cho **working tree Phase 6**, không phải commit sạch. Nếu `kiosk_rental/app/` thay đổi → đo lại và cập nhật tài liệu này.
- **Xác nhận phạm vi (p6-ops, 22:52):** các sửa `VerifyGateDevice.php`, `GateMonitorController.php`, `config/logging.php`, `.env.example` hoàn tất lúc **22:36:54** (trước mốc đo 22:44:35); sau 22:44:35 p6-ops chỉ sửa `scripts/ops_*`, `scripts/cleanup_edge_runtime.py`, `scripts/test_ops_runtime.py`, `docs/OPERATIONS_24_7.md` — không sửa `kiosk_rental/app/**` hay `config/logging.php`. Vì vậy baseline 22:44:35 đã bao gồm thay đổi đó và **không cần rerun**.

## 3. Phạm vi

- Chỉ `kiosk_rental/app/**` theo `<source><include><directory>app</directory></include></source>` trong `kiosk_rental/phpunit.xml`: 178 file, 36.175 LOC.
- **Không** gồm: `routes/`, `config/`, `database/`, `resources/views`, `tests/`, `vendor/`, `bootstrap/`, `public/`; không đo mobile Flutter / AI Python / Edge Python (các stack đó không nằm trong coverage gate; test count vẫn do harness đo riêng).
- Không phải branch coverage: `<conditionals>` = 0 (PCOV không hỗ trợ branch coverage).

## 4. Lệnh tái lập

```powershell
# 1) Trong kiosk_rental — PCOV local (DLL ở logs/checkpoint/p6/_tools/pcov/, gitignored)
cd kiosk_rental
php -d extension=..\logs\checkpoint\p6\_tools\pcov\php_pcov.dll -d pcov.enabled=1 vendor/bin/phpunit --coverage-clover=..\logs\checkpoint\p6\coverage-clover.xml

# 2) Ở repo root — cổng ngưỡng
python scripts/check_coverage_threshold.py --clover logs/checkpoint/p6/coverage-clover.xml
# -> exit 0 PASS: lines 83.43 / methods 52.22 / classes 87.64 so với floor 83.00 / 52.00 / 87.00
```

- CI (setup-php `coverage: pcov`): trong `kiosk_rental` chạy `php -d pcov.enabled=1 vendor/bin/phpunit --coverage-clover=../coverage-clover.xml`, rồi từ repo root chạy `python scripts/check_coverage_threshold.py --clover coverage-clover.xml`.
- Script mặc định đọc `coverage-clover.xml` ở repo root (resolve theo vị trí script). Exit: **0** đạt, **1** dưới ngưỡng, **2** thiếu/hỏng clover hoặc 0 statements. `--json` cho output máy đọc; `--min-lines/--min-methods/--min-classes` để override (CI không cần).
- Đã kiểm chứng các nhánh: PASS → exit 0; `--min-lines 99` → exit 1; thiếu clover → exit 2. JSON: `logs/checkpoint/p6/p6-b_coverage_metrics.json`; log gate: `p6-b_coverage_gate.log`; probe fail/missing: `p6-b_coverage_gate_fail_probe.log`, `p6-b_coverage_gate_missing_probe.log`.

## 5. Ghi chú kỹ thuật bắt buộc: `memory_limit` cho PCOV

- Lần chạy PCOV đầu tiên với `memory_limit=128M` (mặc định PHP CLI) chết giữa suite: `Fatal error: Premature end of PHP process when running Tests\Feature\Auth\SecurityAuditTest::test_admin_and_staff_can_access_id_card_stream.` (exit 2; log `logs/checkpoint/p6/p6-b_pcov_full_1.log`).
- Nguyên nhân: full suite + PCOV cần ~164MB (> 128MB). Chạy `-d memory_limit=1G` → PASS; sau đó thêm `<ini name="memory_limit" value="1G"/>` vào `kiosk_rental/phpunit.xml` và chạy lại **không cần** `-d memory_limit` → PASS (log `logs/checkpoint/p6/p6-b_pcov_full_3.log`).
- Đây là điều kiện bắt buộc cho CI coverage job; nếu xoá `<ini>` khỏi `phpunit.xml`, coverage job sẽ crash. (p6-ci đã được báo.)

## 6. Ngưỡng & quy tắc cập nhật

- Floor nằm trong `scripts/check_coverage_threshold.py`: `DEFAULT_MIN_LINES=83.0`, `DEFAULT_MIN_METHODS=52.0`, `DEFAULT_MIN_CLASSES=87.0` (baseline floor, thấp hơn min quan sát 0.43 / 0.22 / 0.64 pp để chịu biến thiên nhỏ, vẫn bắt regression thật).
- **Không hạ floor** nếu không cập nhật baseline + review. Khi coverage tăng: nâng floor tương ứng.
- Khi `app/` thay đổi lớn hoặc thêm file: đo lại, ghi run mới (ngày, HEAD, dirty), cập nhật bảng + floor.

## 7. Hạn chế

- Đo trên SQLite `:memory:` trong test suite (`phpunit.xml`), không phải MySQL production.
- PCOV DLL local (`logs/checkpoint/p6/_tools/pcov/`, gitignored — không commit); CI dùng PCOV của setup-php.
- Coverage cao không đồng nghĩa chất lượng: assertion/hành vi vẫn do test suite + harness quyết định.
- Chỉ đo `app/`; Blade, routes, config, mobile, AI, edge không nằm trong gate này.
- Chạy `--filter` sẽ cho coverage thấp hơn → chỉ gate trên full suite.
- Hai lần chạy cùng suite lệch nhỏ (0.01–0.10 pp, assertions 7.317–7.325); nếu CI lệch bất thường cần so log. Floor có margin để không flaky.

## 8. Bằng chứng liên quan

- `logs/checkpoint/p6/p6-b_strict_full_final.log`, `p6-b_strict_full_final2.log` — full backend strict (failOnWarning/failOnDeprecation/failOnRisky) sau thay đổi cuối (819 passed; 7317 / 7323 assertions).
- `logs/checkpoint/p6/p6-b_strict_flag_probe.log` — probe tạm chứng minh cờ strict có hiệu lực (warning+deprecation+risky → exit 1; test tạm đã xoá).
- `logs/checkpoint/p6/p6-b_final_summary.md` — tóm tắt bàn giao p6-tests.
- `logs/checkpoint/p6/p6-b_pcov_full_2.log`, `p6-b_pcov_full_3.log` — full PCOV (1G), lần 2 & 3.
- `logs/checkpoint/p6/p6-b_contract_1.log` — contract test + strict config test.
- `logs/checkpoint/p6/p6-b_accuracy_1.log` — accuracy regression tests (AI).
- `logs/checkpoint/p6/coverage-clover.xml`, `p6-b_coverage_metrics.json`, `p6-b_coverage_gate.log`.
