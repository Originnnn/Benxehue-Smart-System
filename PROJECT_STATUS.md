# PROJECT STATUS — HIỆN TRẠNG THẬT DỰ ÁN `Kiosk_Rental_System`

> **Cập nhật gần nhất: 2026-12-22 — sau Phase 0–6 (QA/CI/deploy/ops) — G0–G6 ĐẠT (G6 có limitation công cụ ghi rõ).**
> **Baseline máy sinh:** [docs/reports/PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) lúc **2026-12-22 22:52:48**, repo gốc `main` @ `9aa94ac`, submodule `kiosk_rental@f30e55c`, **working tree DIRTY** (47 mục — root 37: 24 tracked + 13 untracked; submodule 10: 7 tracked + 3 untracked; thay đổi Phase 6 chưa commit). Số đo đại diện trạng thái working tree đó, **không** phải riêng commit HEAD.
> **Số đo hiện hành (trích từ PROJECT_FACTS):** Backend **819 passed / 7317 assertions** · Mobile **216** · AI **182** · Edge **165** (7 module) · `dart analyze` 0 issue · unified harness **PASS=6/6** (exit 0; Backend, Mobile Analyze, Mobile Tests, AI, Edge, Archify) · Archify **15/15** sơ đồ đủ trace · Coverage PCOV: lines **83.43%** · methods **52.22%** · classes **87.64%** (floor 83/52/87).
> **Gate:** G0 **ĐẠT** · G1 **ĐẠT** · G2 **ĐẠT** · G3 **ĐẠT** · G4 **ĐẠT** · G5 **ĐẠT** · **G6 ĐẠT** (có limitation công cụ: Docker CLI/nginx, NSSM/reboot thật) — CI 3 job + artifact; strict flags; contract+accuracy; PCOV baseline; harness PASS=6; NSSM `BXH_Web` 9 service; compose DEV-ONLY; WIRING; xem [delivery Phase 6](docs/superpowers/reports/2026-12-22-phase6-delivery.md). **Phase 7 CHƯA thực hiện** (phụ thuộc thực địa). Xem [master plan](docs/superpowers/plans/2026-12-22-remediation-master-plan.md).
> **Nguồn số hiện hành DUY NHẤT:** [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) (máy sinh — không sửa tay). Tài liệu này chỉ phân tích, không thay thế facts. Số AI: [docs/AI_SERVICE_EVAL.md](docs/AI_SERVICE_EVAL.md).
> **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra); chưa hỗ trợ đa bến — P3 (`sites`/`lanes`/`site_id`) chỉ là thiết kế tương lai, **TARGET ONLY – NOT IMPLEMENTED** (xem [ADR P3](docs/ADR/ADR-2026-12-19-multisite-safety.md)).

## 1. Tóm tắt trạng thái theo giai đoạn

| Giai đoạn | Gate | Kết quả | Bằng chứng |
| :--- | :--- | :--- | :--- |
| Phase 0 — Khoá an toàn & baseline | G0 | **ĐẠT (có hạn chế đã ghi)** — rotate 2 khoá, clean clone tái lập, gitlink đúng, CI chạy | [delivery Phase 0](docs/superpowers/reports/2026-12-22-phase0-delivery.md) |
| Phase 1 — Phân quyền & đường tiền | G1 | **ĐẠT** — chặn staff meter reset/collectFine; topup review; daily-audit race; ownership; IPN inbox | [delivery Phase 1](docs/superpowers/reports/2026-12-22-phase1-delivery.md) |
| Phase 2 — An toàn cổng, offline & AI | G2 | **ĐẠT** — relay ON→OFF, offline sync trung thực, HMAC nonce replay, consensus floor, tailgater/retreating | [delivery Phase 2](docs/superpowers/reports/2026-12-22-phase2-delivery.md) |
| Phase 3 — Dữ liệu, số liệu, tài liệu | G3 | **ĐẠT** — dataset leak audit/rebuild, đánh giá holdout/multiseed, dọn claim cũ, đồng bộ docs, facts, skill | [delivery Phase 3](docs/superpowers/reports/2026-12-22-phase3-delivery.md); `logs/checkpoint/p3/` |
| Phase 4 — Mobile | G4 | **ĐẠT** — detach FCM bền vững, logout/restore tức thì, decrypt fail-closed, notification gate, ParkingSessionDetail, fine_amount nullable, auto-sync, invoice/polling | [delivery Phase 4](docs/superpowers/reports/2026-12-22-phase4-delivery.md); `logs/checkpoint/p4/` |
| Phase 5 — UI/UX & accessibility | G5 | **ĐẠT** — scroll verify 375; axe 18/18 0 critical/serious; focus trap; contrast 28/28; brand token; forms/keyboard; gate monitor a11y; CDN self-host | [delivery Phase 5](docs/superpowers/reports/2026-12-22-phase5-delivery.md); `logs/checkpoint/p5/` |
| Phase 6 — QA/CI, triển khai & vận hành 24/7 | G6 | **ĐẠT (có limitation công cụ)** — CI 3 job + artifact; strict flags; contract tests; accuracy regression; PCOV baseline + floor; harness evidence + Archify fallback; NSSM `BXH_Web` (9 service); compose DEV-ONLY; preflight out; cache prune; health check; WIRING | [delivery Phase 6](docs/superpowers/reports/2026-12-22-phase6-delivery.md); `logs/checkpoint/p6/` |
| Phase 7 — Nghiệm thu thực địa | G7 | **Chưa thực hiện** (phụ thuộc phần cứng/thực địa) | [master plan](docs/superpowers/plans/2026-12-22-remediation-master-plan.md) |

## 2. Số liệu đo hiện hành

> Trích từ [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) lúc **2026-12-22 22:52:48**; HEAD `9aa94ac` (submodule `f30e55c`); working tree DIRTY (47 mục — root 37, submodule 10). Khi working tree dirty, số liệu chỉ đại diện trạng thái đo — không ghi “khớp commit HEAD”. Sinh lại bằng `powershell ./scripts/generate_report.ps1 -RunTests`.

| Hạng mục | Kết quả đo |
| :--- | :--- |
| Backend (PHPUnit strict) | **819 passed / 7317 assertions**, exit 0, skipped 0 |
| Mobile (flutter test) | **216 passed**; `dart analyze` 0 issue |
| AI Vision (unittest) | **182 tests OK** |
| Edge IoT (unittest) | **165 tests OK** — 7 module (thêm `test_ops_runtime` 17 tests) |
| Unified harness | exit 0 — **PASS=6** (Backend, Mobile Analyze, Mobile Tests, AI, Edge 7 module, Archify); `[TALLY] PASS=6` |
| Archify | **15/15** sơ đồ đủ trace (candidate ↔ finalize ↔ delivery ↔ browser-check) |
| Coverage PHP (PCOV, scope `app/`) | **lines 83.43%** (16.702/20.018) · **methods 52.22%** (518/992) · **classes 87.64%** (156/178); floor 83.0 / 52.0 / 87.0 |

Chi tiết LOC (tách production/test), số bảng/migration, metrics AI, độ tươi tài liệu… xem trực tiếp trong [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) — không chép lại số dễ cũ vào đây. Tóm tắt quy mô từ facts: Production **87.168** · Test **57.058** · Benchmark **7.064** · Tổng **151.290** LOC thô; 99 migrations; 109 test file Backend; 29 test file Mobile; 67 tệp Dart (lib).

### 2.1 Số liệu AI trung thực (một nguồn: [AI_SERVICE_EVAL.md](docs/AI_SERVICE_EVAL.md))
- Holdout đêm độc lập **47 ảnh / 17 xe**: mAP@0.5 **93.50%**, recall **93.62%**, precision **100%** (`best_hue_gate.onnx`).
- Multiseed 3 seed (42/123/2026): **87.80% ± 6.65** (cách tính trong `runs/eval_multiseed/multiseed_summary.json` + AI_SERVICE_EVAL).
- **Không tuyên bố ≥98% thực địa**, không tuyên bố 24/7: chưa có 200 lượt thực địa, chưa có clip mưa, chưa có cảm biến an toàn, chưa nối relay làn vào. `training_metrics.json` (model `yolov8n.pt`) chỉ là provenance base model — không dùng làm số production.
- **Accuracy regression (Phase 6):** +4 test trong `ai_service/test_alpr.py` (`TestPhase3HoldoutAccuracyRegression`) — mAP@0.5 ≥ 0.93, recall ≥ 0.93, SHA weights khớp raw JSON + đĩa, protocol holdout khóa (47 ảnh/47 label), đối chiếu `evidence_summary.json`.

### 2.2 Coverage baseline (Phase 6 — [docs/reports/COVERAGE_BASELINE.md](docs/reports/COVERAGE_BASELINE.md))
- PCOV local: lines **83.43%** (16.702/20.018), methods **52.22%** (518/992), classes **87.64%** (156/178); 178 file `kiosk_rental/app/**`; clover `logs/checkpoint/p6/coverage-clover.xml` (đo 22:44:35; HEAD `9aa94ac`/`f30e55c`, dirty).
- Cổng chống giảm: `python scripts/check_coverage_threshold.py --clover <clover.xml>` — floor **83.0 / 52.0 / 87.0**; exit 0 đạt, 1 dưới ngưỡng, 2 thiếu/hỏng clover. CI coverage job gọi script này.
- Phạm vi: chỉ `app/`; không gồm routes/config/views/mobile/AI/Edge; không branch coverage (PCOV); đo trên SQLite `:memory:`. Cần `<ini name="memory_limit" value="1G"/>` trong `phpunit.xml` cho full suite + PCOV.

## 3. Kết quả chính Phase 0–6 (2026-12-22)

### 3.1 Phase 1 — Phân quyền & đường tiền (G1)
- `UtilityBillingService` dùng chung web/mobile: reset/override chỉ số chỉ admin, `max_index > old`, ≤ 999.999, contract `active`, bắt buộc lý do + audit `utility_meter_reset`.
- `collectFine` / sửa `fine_amount` admin-only; staff luôn dùng `catalog.base_fine`; chặn thu tiền sai kỳ phạt; IPN lần 2 cho vi phạm đã paid tạo PaymentTransaction + `GatePaymentException`.
- Topup `review`: `php artisan kiosk:wallet-topup-review --list|--credit|--reject` (có `--actor`, audit, một lần); IPN inbox ghi trước khi phân nhánh; báo cáo doanh thu không đếm phạt 2 kỳ, tách overpayment.
- `kiosk:daily-audit` có điều kiện trạng thái + lock; `storeUtilityBill` transaction/lock/contract active; offline exempt đóng phiên `exempted`.
- Ownership Customer thống nhất (`customers.user_id` unique + backfill); RBAC capability/site khớp middleware; single-site guard 403.

### 3.2 Phase 2 — An toàn cổng, offline & AI (G2)
- Relay ON luôn có OFF bảo đảm (`try/finally`, retry OFF, cờ `energized`, `/health`, safe-deenergize start/stop).
- Offline sync chỉ mark `synced=1` cho `data.synced ∪ data.skipped`; 207 partial / 500 khi còn lỗi; backoff; one-shot 30s + RSSI ≥ −80 dBm; EPC khớp chính xác.
- Event cũ > 30s → 409 `rejected_stale`, không auto-open; `event_id` retry → 200 `ignored_duplicate`.
- HMAC chống replay thật: `ts.nonce.raw_body`, nonce `Cache::add`, tolerance ≤ 30s, per-device key, static key tắt ở production; client không gửi static key.
- Consensus floor `avg_conf ≥ 0.78` + weighted floor; dedupe theo `frame_key` (cùng frame = 1 phiếu); xoá `high_conf_fast_trigger`; `/snapshot` có timestamp/ETag + 503 khi camera offline.
- Tailgater/remnant theo overlap/quỹ đạo; `is_retreating` theo `max_anchor_y`; ROI thiếu → fail-fast; camera↔gate binding; 4xx direct → dead-letter + `event_id`.

### 3.3 Phase 3 — Dữ liệu, số liệu & tài liệu (G3)
- Audit rò rỉ dataset (SHA-256 + dHash≤6 + group-id) → rebuild split zero-leak **0/0/0**; holdout tách riêng 47 ảnh/17 xe (EVAL ONLY); manifest v2.
- Holdout ONNX 93.50% mAP@0.5 / 93.62% recall / 100% precision; multiseed 3 seed 87.80% ± 6.65; raw JSON + SHA weights + `verify_ai_evidence_phase3.py` PASS.
- Dọn claim cũ (55→0), archive `docs/01`–`03`, cập nhật API contract 236 route, Laravel 13, Archify 15/15; PROJECT_FACTS + skill/quy định.

### 3.4 Phase 4–5 — Mobile & UI/UX/accessibility (G4–G5)
- **Mobile (G4):** detach FCM bền vững (queue + retry), logout/restore tức thì, decrypt/keystore fail-closed, notification allowlist, `ParkingSessionDetail` state thật, `fine_amount` nullable, auto-sync backoff/UI, invoice/polling lifecycle — **216 test** (`151 + 65` mới), `dart analyze` 0 issue.
- **UI/UX & a11y (G5):** scroll verify 375 (2 trang), modal focus trap + Esc, touch target ≥44, contrast 28/28 ≥4.5:1, `#0070BA`→token, label `for`/keyboard, Gate Monitor stale + aria-live, CDN self-host; **axe 18/18 (6 luồng × 3 viewport) 0 critical/serious**; 6 modal 0; keyboard 4/4.

### 3.5 Phase 6 — QA/CI/deploy/ops (G6)
- **CI (P6-0.1):** `.github/workflows/governance.yml` 3 job: `governance`, `harness` (windows-latest; checkout `submodules: recursive` + `lfs: true`), `coverage`. Harness job chạy `scripts.test_harness_evidence` (19 test), Archify evidence fallback (`scripts/verify_archify_evidence.py` — 15 sơ đồ, 4 sidecar, hash chain), rồi `harness_check.ps1 -Service All -LogPath logs/harness/all`; upload artifact **`harness-evidence`** (`logs/harness/`, retention 14 ngày, `if: always()`). Coverage job: setup-php `coverage: pcov`, PHPUnit clover → `python scripts/check_coverage_threshold.py --clover logs/coverage/coverage-clover.xml`; artifact **`coverage-clover`** (`if: always()`).
- **Strict test (P6-0.2):** `phpunit.xml` bật `failOnWarning`/`failOnDeprecation`/`failOnRisky` (+ `memory_limit=1G`); xoá `tests/Unit/ExampleTest.php`; thêm `tests/Feature/Contract/MobileApiContractTest.php` (5 test: route+method+controller+auth và khoá payload khớp model Dart — auth/me, notifications, fleet/topup-orders/{code}, fleet/sessions/{id}) + `tests/Unit/PhpUnitStrictConfigTest.php` (2 test khoá cờ strict); accuracy regression +4 test AI. Probe chứng minh cờ strict có hiệu lực (exit 1) — `p6-b_strict_flag_probe.log`.
- **Harness evidence (P6-0.3):** `harness_check.ps1` in bảng SUMMARY (Status/Exit/Tests/Assertions), `[COUNTS]`/`[TALLY]`, ghi log từng suite + `summary.txt`/`summary.json` qua `-LogPath`; `SKIPPED`/WARN/ERROR vẫn exit 1; `-SelfTest`; `verify_governance.ps1` PASS.
- **Deploy (P6-0.4):** `docker-compose.yml` **DEV-ONLY** (name `bxh-dev`; services app/nginx/queue/scheduler/mysql/redis; host `127.0.0.1:8000` → nginx `:80` → php-fpm `:9000`; DB `kiosk_rental_system`; MySQL/Redis không publish port; relay `host.docker.internal:8787` + extra_hosts; snapshot volume RW; `.dockerignore`; Dockerfile; `deploy/nginx/default.conf`). **Không có Docker CLI/nginx** → không chạy `docker compose config/up`; chỉ validate tĩnh **28/28 PASS** (`p6-c_deploy_validation.log`). NSSM: **9 service**, `BXH_Web` đứng đầu (`php artisan serve --host=127.0.0.1 --port=8000 --no-reload`), `-DryRun` exit 0. Preflight: `--gate out --skip-reader` **14/14 ĐẠT** (exit 0); `--gate out` live **14 ĐẠT + 1 KHÔNG ĐẠT** đúng `Đầu đọc S130L 192.168.1.191:9090 timed out` (chưa lắp).
- **Vận hành 24/7 (P6-0.6):** `python scripts/ops_health_check.py` (8 check; exit 0/1; `--json`, `--strict`); `python scripts/cleanup_edge_runtime.py {cache|logs|all} [--dry-run]`; `powershell scripts/ops_cleanup.ps1 [-DryRun]`; `scripts/ops_queue_probe.php`; runbook [docs/OPERATIONS_24_7.md](docs/OPERATIONS_24_7.md). Prune `gate_offline_cache.db` 22:40: whitelist **738→0**, buffered synced **1→0**, integrity ok, 122.880→32.768 B, backup `logs/checkpoint/p6/p6-d_gate_offline_cache_backup_20261222-154009.db`. Health thật 22:49: exit 1 (OK=5 WARN=2 FAIL=1 — `snapshot_age` 102.79h do máy dev không camera; whitelist 0 WARN; log_size 11.37MB WARN); fixture healthy exit 0 (8 OK). Log rotation: default `daily`, `LOG_DAILY_DAYS=30`, 0 call site `Log::channel('single')`. Snapshot cleanup: schedule 03:00; probe 60 ngày dry-run/actual xoá 1.
- **Harness All cuối (22:56):** PASS 6/6 — Backend 819/7313 · Mobile 216 · AI 182 · Edge 165 · Archify 15; `-LogPath logs/checkpoint/p6/p6-a_harness_all_final` (`summary.txt`, `summary.json`, log từng suite; `p6-a_harness_all_final.log`).
- **Tài liệu (P6-0.5):** PROJECT_FACTS regenerated lúc **22:52:48**; [docs/WIRING.md](docs/WIRING.md) = **bảng đấu dây duy nhất** (LCUS-2 `COM13`: CH1 mở làn RA / CH2 đóng làn RA; làn VÀO không nối relay); archive kịch bản làn VÀO cũ; scan CH1/CH2 toàn docs hiện hành **0 mâu thuẫn** (`logs/checkpoint/p6/p6-e_wiring_audit_raw.txt`); sửa mapping cũ trong GLOSSARY + 2 skill map; `docs/AI_SERVICE_EVAL.md` là nguồn số AI duy nhất.

## 4. Hiện trạng kỹ thuật & cấu hình quan trọng

- **Kiến trúc & endpoint:** [ARCHITECTURE.md](ARCHITECTURE.md) · [docs/04_API_Contract.md](docs/04_API_Contract.md) (cập nhật 22/12, **236 route**) · [docs/architecture/](docs/architecture/) (15 sơ đồ Archify).
- **Đấu dây chuẩn:** [docs/WIRING.md](docs/WIRING.md) — LCUS-2 chung **COM13**; **CH1 = MỞ làn RA**, **CH2 = ĐÓNG làn RA**; xung 0.5s; chỉ làn RA (`enabled_gate_types=out`); làn VÀO không tới relay. `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` (chặn close/lock), auto-close **mặc định TẮT**.
- **RFID:** Hopeland S130L TCP/IP `192.168.1.116:9090` (làn VÀO) đã nghiệm thu trên bàn 6/6 ĐẠT; **chưa lắp thực địa**; đầu đọc làn RA (`192.168.1.191`) chưa xác nhận. Chi tiết: [docs/nghiem_thu_rfid/s130l.md](docs/nghiem_thu_rfid/s130l.md).
- **Số ô đỗ:** **99** (`ParkingSlotSeeder`: 01–52 PARK-*; 53–69 DRIVER-*; 70–93 WAIT-*; 94–99 bổ sung theo lịch Excel) — không còn “52 ô”.
- **Cờ an toàn mặc định:** `GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_ALLOW_AUTODETECT=0`, `RELAY_ALLOW_UNAUTHENTICATED=0`, `RELAY_ALLOWED_GATE_TYPES=out`, `ALPR_ALLOW_MOCK=0`, `GATE_DEVICE_ALLOW_STATIC_KEY=false` (production).
- **NSSM (Phase 6):** **9 service** — `BXH_Web` (đầu tiên), `BXH_QueueWorker`, `BXH_Scheduler`, `BXH_StreamServer`, `BXH_AlprIn`, `BXH_AlprOut`, `BXH_RfidBridgeIn`, `BXH_RfidBridgeOut`, `BXH_HttpRelay`; auto-start, rotate 10MB, restart 5s. Chưa cài thật/không reboot thật; chưa đặt `DependOnService`.
- **Docker (Phase 6):** compose **DEV-ONLY** tham chiếu (không production); chưa smoke Docker (không có Docker CLI). Chi tiết [docs/DEPLOYMENT_PLAN.md](docs/DEPLOYMENT_PLAN.md) §9.
- **Ops:** `scripts/ops_health_check.py`, `scripts/cleanup_edge_runtime.py`, `scripts/ops_cleanup.ps1`, `scripts/ops_queue_probe.php`; runbook [docs/OPERATIONS_24_7.md](docs/OPERATIONS_24_7.md). Lịch `kiosk:daily-audit`, `kiosk:reconcile-data`, `parking:reconcile-slots`, `kiosk:expire-topup-orders`, `kiosk:cleanup-snapshots` (`routes/console.php`).
- **Chất lượng/CI:** `.github/workflows/governance.yml` (3 job; artifact `harness-evidence`, `coverage-clover`); `scripts/verify_archify_evidence.py`; `scripts/test_harness_evidence.py`; `scripts/check_coverage_threshold.py`; `docs/reports/COVERAGE_BASELINE.md`.

## 5. Giới hạn, residual & tuyên bố trung thực

- **Chưa go-live thực địa:** chưa đo 200 lượt xe, chưa có thử nghiệm mưa/ban đêm trên bộ dữ liệu sạch sau rebuild, chưa có cảm biến an toàn (radar/loop/E-stop), chưa 24/7 thực địa, chưa nối relay làn VÀO; `benxehue.cloud` mới là bản chạy thử local.
- **Phase 6 — CI:** workflow 3 job (governance/harness/coverage) đã chạy trên GitHub Actions sau push; kết quả/artifact xem `logs/checkpoint/p6/ci_p6_*` + [delivery Phase 6](docs/superpowers/reports/2026-12-22-phase6-delivery.md).
- **Phase 6 — Docker/nginx:** không có Docker CLI/nginx trong môi trường → **không** chạy `docker compose config/up`, không smoke container; chỉ validate YAML/tĩnh 28/28 PASS. Không tuyên bố đã smoke Docker.
- **Phase 6 — NSSM/reboot:** chưa cài NSSM thật, chưa reboot thật; chưa đặt `DependOnService`; `BXH_Web` dùng `artisan serve` đơn tiến trình (SSE giữ worker ~50s) → trước go-live cần Nginx+PHP-FPM. Chưa đăng ký Task Scheduler thật cho `ops_cleanup.ps1`.
- **Phase 6 — Health thật:** trên máy dev 22:49 exit 1 đúng kỳ vọng (snapshot_age 102.79h do không camera; whitelist 0 sau prune; log_size 11.37MB WARN). Trên PC bốt thật phải đồng bộ lại whitelist + có ảnh mới + `LOG_CHANNEL=daily` và đạt exit 0 trước go-live.
- **Phase 6 — Coverage:** chỉ `app/` (178 file), không branch coverage, đo SQLite `:memory:`; assertions backend dao động nhẹ 7313–7325 giữa các lần (test count ổn định 819; facts 22:52:48 = 7317, harness All 22:56 = 7313); coverage dao động 0.01–0.10pp; floor đặt dưới min quan sát.
- **Single-site only:** guard 403 nếu khai báo site lạ, không cô lập dữ liệu đa bến.
- **Residual Phase 1:** partial schedule vẫn cảnh báo overdue; notification “upcoming” có thể lặp mỗi lần chạy; IPN 2 violation giữ HTTP 200 + `action=idempotent_duplicate` để tương thích cũ.
- **Residual Phase 2:** `RfidEventProcessor` chưa có stale-TTL guard; preflight/relay thực địa cần hardware thật (mới mock/dry-run + timeout thật); chưa có reviewer độc lập riêng cho Phase 2.
- **Residual Phase 4–5:** `main.dart` fail-fast nếu keystore hỏng; device token TTL lazy prune; 6 moderate heading-order; 71 heuristic contrast warnings; tesseract.js CDN 2 trang kiosk; chưa migrate x-input/x-badge/x-table.
- **AI:** số holdout/multiseed ở mục 2.1; không dùng số val trong train-run (đã rò rỉ trước rebuild) làm generalization; xem disclaimer trong [AI_SERVICE_EVAL.md](docs/AI_SERVICE_EVAL.md).
- **Tài liệu:** `docs/01–03` đã archive; kịch bản triển khai làn VÀO cũ đã archive (banner lịch sử); audit checkpoint/delivery cũ giữ nguyên lịch sử, không phải số hiện hành.

## 6. Việc tiếp theo (Phase 7)
1. **Commit/push Phase 6** (khi được phép) → chạy workflow thật trên GitHub: xác nhận CI xanh, artifact `harness-evidence`/`coverage-clover`.
2. **NSSM thật + reboot test:** cài 9 service, kiểm tra `BXH_Web` lên trước; cân nhắc `DependOnService`; chuyển SSE sang Nginx+PHP-FPM trước tải thật.
3. **Nghiệm thu thực địa:** đấu relay/RFID đúng [WIRING.md](docs/WIRING.md), `edge_preflight_check.py --gate out` (reader thật), đo 200 lượt, mưa/đêm, 24/7 soak, cảm biến an toàn.
4. **Trước go-live:** đồng bộ lại whitelist (sau prune), chạy `ops_health_check.py` exit 0, bật `LOG_CHANNEL=daily`, đăng ký Task Scheduler, kiểm UPS/auto power-on.
5. **Chốt báo cáo:** cập nhật luận văn/slide bằng số facts cuối + disclaimer giới hạn; chốt go/no-go (Phase 7).

## 7. Tài liệu tham chiếu
- [ARCHITECTURE.md](ARCHITECTURE.md) — kiến trúc hiện hành (nguồn chính, cập nhật 22/12).
- [docs/WIRING.md](docs/WIRING.md) — **bảng đấu dây duy nhất** (LCUS-2 COM13; CH1 mở RA / CH2 đóng RA; làn VÀO không nối relay).
- [docs/04_API_Contract.md](docs/04_API_Contract.md) — hợp đồng API hiện hành (236 route).
- [docs/reports/PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) — số đo máy sinh (duy nhất).
- [docs/reports/COVERAGE_BASELINE.md](docs/reports/COVERAGE_BASELINE.md) — coverage baseline + floor.
- [docs/OPERATIONS_24_7.md](docs/OPERATIONS_24_7.md) · [docs/DEPLOYMENT_PLAN.md](docs/DEPLOYMENT_PLAN.md) — vận hành 24/7 & triển khai.
- [docs/wiki/README.md](docs/wiki/README.md) — wiki bám code theo thành phần.
- [docs/architecture/](docs/architecture/) · [.archify/](.archify/) — sơ đồ Archify + candidate + receipt.
- Báo cáo: [Phase 0](docs/superpowers/reports/2026-12-22-phase0-delivery.md) · [Phase 1](docs/superpowers/reports/2026-12-22-phase1-delivery.md) · [Phase 2](docs/superpowers/reports/2026-12-22-phase2-delivery.md) · [Phase 5](docs/superpowers/reports/2026-12-22-phase5-delivery.md) · [audit checkpoint 12-22](docs/superpowers/reports/2026-12-22-full-project-audit-checkpoint.md) (lịch sử).
- Lịch sử: [PROJECT_STATUS bản 2026-12-19](docs/archive/PROJECT_STATUS_2026-12-19.md) · [archive docs 01–03](docs/archive/README.md).
