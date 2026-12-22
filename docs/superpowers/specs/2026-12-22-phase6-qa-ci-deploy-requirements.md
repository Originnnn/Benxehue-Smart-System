# Yêu cầu Phase 6 — QA, CI, triển khai & vận hành 24/7 (G6)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 6 (P6-0.1 → P6-0.6) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) C-15→C-17, §3.5 · [Phase 5 delivery](2026-12-22-phase5-delivery.md).
> **Baseline:** root `9aa94ac`, submodule `kiosk_rental@f30e55c`; backend 813 passed / 7051 assertions; Mobile 216; AI 178; Edge 148; `dart analyze` 0; axe 18/18 0 critical/serious; `PROJECT_FACTS` vẫn snapshot 17:37:01 (Phase 3).
> **Vai trò:** Tech Lead + QA/CI + DevOps/Deployment + Operations 24/7 + Technical Writing.
> **Trạng thái:** APPROVED để thực thi Phase 6.
> **Kết quả 2026-12-22:** **G6 ĐẠT** — harness All PASS=6 + artifact; strict flags + 819/7317; contract 5 + accuracy 4; PCOV 83.43/52.22/87.64; NSSM 9; preflight out 14/14; wiring 0 conflict; facts 22:52:48. Chi tiết [delivery Phase 6](../reports/2026-12-22-phase6-delivery.md).

## 0. Vì sao Phase 6 là blocker

Sau G0–G5 code đã an toàn/đo được nhưng **chưa sẵn sàng vận hành**: CI chưa upload artifact (không có bằng chứng lưu lại), chưa chạy Archify trong CI, chưa bật strict test/có coverage baseline,
`ExampleTest` vô nghĩa còn, thiếu contract test mobile↔API & accuracy regression; Docker compose có DB name/env lệch, image có thể đóng `.env`, nginx mount public read-only không ghi được snapshot,
relay URL 127.0.0.1 trong container; NSSM thiếu service web (reboot → backend không lên); chưa có log rotation/snapshot cleanup rõ ràng; `gate_offline_cache.db` cũ (738 whitelist, latest 18/12) còn đó;
health check dead-letter/queue chưa có. G6 buộc **tái lập + đo lường + tuyên bố giới hạn trung thực** trước khi chốt báo cáo/Phase 7.

## 1. Phạm vi

**Trong phạm vi:** `.github/workflows/governance.yml`, `scripts/harness_check.ps1` + script verifier mới, `kiosk_rental/phpunit.xml` + tests mới, coverage baseline, docker-compose/Dockerfile/.dockerignore/nginx, `scripts/install_edge_services_nssm.ps1`, script vận hành log/snapshot/cache/health, tài liệu vận hành + PROJECT_FACTS. **Ngoài phạm vi:** Phase 7 thực địa; không đổi API/schema nghiệp vụ.

## 2. Phân tích lỗ hổng (đo thực tế)

| ID | Hiện trạng | Hướng sửa |
|---|---|---|
| CI | `.github/workflows/governance.yml` có governance + harness Backend/AI/Edge/Mobile; **không upload artifact**, **không chạy Archify** (harness Archify hard-code binary local không có trên runner); checkout đã `submodules: recursive` + `lfs: true` | thêm artifact + Archify (fallback repo-local evidence verifier khi thiếu CLI) + coverage job |
| Strict | `phpunit.xml` chưa bật `failOnWarning/failOnDeprecation/failOnRisky`; `tests/Unit/ExampleTest.php` còn `assertTrue(true)`; chưa có coverage; chưa có contract test mobile↔route↔payload; chưa có accuracy regression test | bật flags + xử lý warnings; xoá ExampleTest; thêm contract + accuracy test; đo coverage baseline + ngưỡng |
| Harness | in PASS/FAIL nhưng không in số case/exit code/tóm tắt; không tự ghi log artifact; SKIPPED hiện exit 1 (cần giữ + test) | in evidence summary + ghi log; workflow upload; giữ gate SKIPPED fail |
| Docker (C-16) | compose DB mặc định `kiosk_rental`/`bxh_user` lệch `.env` (kiosk_rental_system/root); `.dockerignore` không có → `COPY . .` có thể đóng `.env`; nginx mount `public:ro` khiến app không ghi được `public/snapshots`; relay `127.0.0.1:8787` sai trong container; nginx :80 vs app :8000/9000; không có docker CLI trong môi trường hiện tại | sửa cấu hình hoặc **tuyên bố dev-only** rõ ràng; `.dockerignore`; snapshot volume; extra_hosts/host.docker.internal; đồng nhất port; validate YAML tĩnh + ghi rõ không chạy Docker |
| NSSM (C-17) | 8 service, **thiếu service web** (queue/scheduler/stream/alpr×2/rfid×2/relay); bridge gọi `127.0.0.1:8000`; sau reboot backend không lên → offline hold | thêm `BXH_Web` (php artisan serve :8000 hoặc web server) + `-DryRun` test; tài liệu phụ thuộc |
| Ops 24/7 | chưa có log rotation rõ (NSSM rotate 10MB có); `CleanupSnapshotsCommand` có sẵn cần verify/schedule; `gate_offline_cache.db` 738 whitelist latest 2026-12-18 (stale >> 24h) + 1 buffered_event đã synced; chưa có health check dead-letter/queue; chưa có kịch bản restart sau mất điện | log/snapshot cleanup script/config; prune cache (backup trước); health check; restart simulation + runbook |
| Docs (P6-0.5) | PROJECT_FACTS vẫn P3 (Mobile 151/Backend 801); Phase 4/5 tăng test (216/813); tài liệu relay cũ/CH1-CH2 đã sửa phần lớn Phase 5 nhưng cần rà + một bảng đấu dây duy nhất; AI eval source | regenerate facts sau khi chốt test; sync PROJECT_STATUS/ARCHITECTURE/wiki/API; archive relay cũ; ghi rõ nguồn số |

## 3. Yêu cầu chức năng (FR)

### FR-P6-01 — CI sau commit (P6-0.1)
- **FR-01.1:** Workflow `governance.yml` chạy trên push (và PR); checkout `submodules: recursive`, `lfs: true`; CI xanh từ clean clone (không phụ thuộc file untracked/dirty secrets).
- **FR-01.2:** Thêm job/steps chạy **harness All đầy đủ** — Backend, Mobile (analyze+test), AI, Edge 6 suite, **Archify**. Archify phải chạy được trên runner không có binary toàn cục: fallback verifier đọc trace receipts trong repo (15 sơ đồ đủ 4 sidecar + hash khớp) — không được SKIP; nếu global binary có thì dùng tiếp.
- **FR-01.3:** Upload **artifact** log harness (ít nhất: log từng service + tóm tắt; retention hữu hạn); có `if: always()` để log còn khi fail.
- **FR-01.4:** Job coverage (P6-0.2) chạy trong CI (setup-php `coverage: pcov`/xdebug) và upload artifact coverage; không làm chậm quá timeout.

### FR-P6-02 — Strict test, contract & accuracy, coverage baseline (P6-0.2)
- **FR-02.1:** `kiosk_rental/phpunit.xml` bật `failOnWarning`, `failOnDeprecation`, `failOnRisky`; full backend vẫn xanh; nếu có warning/deprecation/risky thật → sửa gốc hoặc ghi waiver tối thiểu (không tắt flag).
- **FR-02.2:** Xoá `tests/Unit/ExampleTest.php` (`assertTrue(true)`), thay bằng unit test có giá trị (hoặc xoá hoàn toàn nếu suite còn đủ).
- **FR-02.3:** Thêm **contract test mobile↔route↔payload Laravel**: tối thiểu các endpoint mobile chính (vd `/api/v1/auth/me`, `/api/v1/notifications`, `/api/v1/fleet/topup-orders/{code}`, `/api/v1/parking/sessions/{id}` hoặc tương đương hiện có) — route tồn tại/method đúng, payload keys khớp model mobile (AuthCapabilities/VetcTopupOrder/ParkingSession…); có fixture dùng chung hoặc test đọc hằng contract.
- **FR-02.4:** Thêm **test accuracy regression**: đọc raw JSON holdout phase 3 (`scripts/ai_experiments/results/phase3/holdout_best_hue_gate_onnx.json`) + kiểm threshold mAP≥0.93, recall≥0.93, SHA weights khớp; hoặc test consensus floor/emit not lowered. Không phụ thuộc thiết bị.
- **FR-02.5:** Đo **coverage baseline** PHP (PCOV local: `php -d extension=<pcov.dll> -d pcov.enabled=1 vendor/bin/phpunit --coverage-clover=...`; CI: `coverage: pcov`) — lines/classes/methods; lưu `docs/reports/COVERAGE_BASELINE.md` (số đo thật + lệnh + commit/ngày) và script/check ngưỡng không giảm (CI fail nếu line coverage < baseline). Ghi rõ phạm vi (app/ vs toàn bộ) & limitation.

### FR-P6-03 — Harness evidence (P6-0.3)
- **FR-03.1:** `harness_check.ps1` in cuối: số case mỗi suite (Backend tests/assertions, Mobile tests, AI tests, Edge tests), exit code từng suite, summary PASS/FAIL/SKIP rõ; không nuốt exit code.
- **FR-03.2:** `SKIPPED` (và WARN/ERROR) vẫn exit 1; test hồi quy logic gate này (hoặc script test nhỏ) — ghi bằng chứng.
- **FR-03.3:** Harness ghi log vào `logs/harness/<timestamp>/` (hoặc `-LogPath`) để CI artifact upload; `verify_governance.ps1` PASS sau cập nhật + kiểm tra mới nếu cần.

### FR-P6-04 — Deploy (P6-0.4)
- **FR-04.1:** `docker-compose.yml` + `Dockerfile` + nginx: sửa hoặc **tuyên bố DEV-ONLY** rõ ở đầu file + docs (không dùng production). Nếu sửa: `.dockerignore` (không đóng `.env`, node_modules, storage/logs, tests…); DB names/credentials thống nhất env (DB_DATABASE mặc định `kiosk_rental_system`); snapshot volume ghi được (app+nginx); relay URL dùng `host.docker.internal`/extra_hosts; port 80/8000/9000 nhất quán.
- **FR-04.2:** Không có secret trong image/repo; `.dockerignore` tồn tại; validate YAML/static (Python yaml + kiểm tra keys) — nếu không có Docker CLI: ghi rõ limitation, không tuyên bố smoke thật.
- **FR-04.3:** `install_edge_services_nssm.ps1`: thêm service **`BXH_Web`** (php artisan serve --host=127.0.0.1 --port=8000) hoặc tài liệu phụ thuộc rõ; `-DryRun` PASS, liệt kê 9 service; giữ an toàn (không bật auto-close/relay in).
- **FR-04.4:** Preflight `--gate out` chạy lại: `--gate out --skip-reader` **ĐẠT**; live không skip-reader FAIL đúng reader hardware; ghi log.
- **FR-04.5:** Docs deploy ghi rõ: dev-only compose, NSSM dependency, relay host, ports; không còn CH1/CH2 mâu thuẫn (grep).

### FR-P6-05 — Docs vận hành (P6-0.5)
- **FR-05.1:** Regenerate `PROJECT_FACTS.md` bằng `generate_report.ps1 -RunTests` **sau** khi chốt test mới (strict/contract/accuracy) → số mới (backend, mobile, AI, Edge) + timestamp/HEAD; cập nhật `PROJECT_STATUS` khớp facts (timestamp, số test, dirty/counters), `ARCHITECTURE`, wiki/API contract chỗ lệch.
- **FR-05.2:** Archive/dọn tài liệu relay cũ còn mâu thuẫn; tạo/duy trì **một bảng đấu dây duy nhất** (LCUS-2 COM13 CH1=mở làn RA, CH2=đóng làn RA; làn VÀO không nối relay); grep docs CH1/CH2 = 0 mâu thuẫn.
- **FR-05.3:** `docs/AI_SERVICE_EVAL.md` là nguồn số AI duy nhất; các docs khác dẫn link, không chép số mâu thuẫn; `PROJECT_FACTS` fresh.
- **FR-05.4:** Ghi rõ giới hạn go-live chưa đạt: chưa 200 lượt thực địa, chưa mẫu mưa, chưa cảm biến an toàn, chưa nối relay làn vào, chưa 24/7 thực địa; không tuyên bố quá.

### FR-P6-06 — Vận hành 24/7 (P6-0.6)
- **FR-06.1:** Log rotation: kiểm/xác nhận NSSM rotate hoặc logging config daily; script/runbook dọn log cũ an toàn (không xoá log đang ghi). Snapshot cleanup dùng `CleanupSnapshotsCommand` hiện có (hoặc bổ sung) – chạy dry-run/verify + schedule.
- **FR-06.2:** Dọn `scripts/gate_offline_cache.db` cũ: backup trước (logs/), prune whitelist stale (738 → 0 hoặc chỉ giữ active mới), xoá buffered event đã synced=1; báo counts; ghi runbook đồng bộ lại whitelist trước go-live. Không in PII.
- **FR-06.3:** Health check (script/dry-run): offline dead-letter count, queue pending (`jobs`), offline queue, snapshot age, log size; trả exit 0/1; ghi log.
- **FR-06.4:** Kịch bản restart sau mất điện: mô phỏng/dry-run (NSSM `-DryRun`, xác nhận auto-start+web service, order dependencies; có thể test restart app/relay/local script), ghi hạn chế phần cứng. Không thực sự reboot máy.

## 4. Ràng buộc

- Không in secret; không commit `.env`, DB runtime, log runtime. Không phá test/CI hiện có. Không đổi nghiệp vụ.
- Mọi số liệu mới lấy từ công cụ đo thật; nếu không chạy được (Docker/thiết bị thật) ghi rõ limitation, không tuyên bố quá.
- Không xoá dữ liệu thật khi chưa backup; gate_offline_cache.db backup vào logs trước khi prune.
- `verify_governance.ps1` PASS sau cùng; `git diff --check` 0; CI xanh cuối cùng trên commit HEAD.

## 5. Gate G6 — nghiệm thu

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| CI xanh từ clean clone | workflow run success trên HEAD; checkout recursive; không secret/tài nguyên dirty |
| harness All exit 0 có artifact | harness All PASS + upload artifact (log) + Archify fallback PASS |
| Coverage baseline + strict flags | phpunit flags bật, full pass; coverage baseline thật + ngưỡng; CI coverage |
| Docker smoke (hoặc dev-only) PASS | tuyên bố dev-only + validate YAML/static; `.dockerignore`; hoặc docker compose config (nếu có Docker) |
| `docker compose config` không lỗi | nếu không có Docker CLI: ghi rõ limitation + validate YAML tương đương |
| Preflight `--gate out` đúng | `--gate out --skip-reader` ĐẠT; live reader timeout (không che) |
| Không còn tài liệu CH1/CH2 mâu thuẫn | grep/docs + một bảng đấu dây |
| PROJECT_STATUS khớp facts | facts regenerate, số test/HEAD/timestamp khớp |

## 6. Ma trận truy vết

| Plan | FR |
|---|---|
| P6-0.1 | FR-P6-01 |
| P6-0.2 | FR-P6-02 |
| P6-0.3 | FR-P6-03 |
| P6-0.4 | FR-P6-04 |
| P6-0.5 | FR-P6-05 |
| P6-0.6 | FR-P6-06 |
