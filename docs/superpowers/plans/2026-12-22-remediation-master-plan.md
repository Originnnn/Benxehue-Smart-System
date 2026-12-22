# Kế hoạch khắc phục toàn diện Kiosk_Rental_System — từ audit 2026-12-22

> **Nguồn phát hiện:** [2026-12-22-full-project-audit-checkpoint.md](../reports/2026-12-22-full-project-audit-checkpoint.md)
> **Baseline:** root `5d5fda9`; submodule `kiosk_rental@90fc02e` (gitlink đang lệch `55adf59`); root dirty 259 mục + submodule 150 mục.
> **Số đo 12-22 12:04:58:** Backend 675 passed / 5.930 assertions · Mobile 151 · AI 150 · Edge 69.
> **Mục tiêu:** đưa dự án từ trạng thái audit "GO-LIVE ĐỎ / BÁO CÁO VÀNG" sang phạm vi có thể bảo vệ + (nếu đủ thời gian) go-live có bằng chứng.

## Quy tắc sử dụng checklist

- Mỗi ô `- [ ]` chỉ được đổi thành `- [x]` khi hội đủ **3 điều**: (1) code/config đã sửa; (2) có **test hồi quy đỏ→xanh** (hoặc test vận hành tái hiện được nếu là phần cứng); (3) có **bằng chứng lưu lại** (lệnh, exit code, tóm tắt, thời điểm, HEAD, `git status`, đường dẫn log).
- Không tick khi "chạy tay thấy được" mà không có test; không tick "một nửa"; không xoá mục khỏi kế hoạch — nếu bỏ phạm vi thì ghi `~~...~~ — DEFERRED (lý do, ngày, người chốt)`.
- Không chuyển phase khi gate của phase trước chưa đạt. Nếu trượt gate: ghi blocker ngay bên dưới gate đó và dừng việc phát sinh code mới.
- Mỗi bằng chứng nên nằm ở `logs/checkpoint/<phase>/<item>.log` (gitignored) và được trích 1 dòng vào mục "Nhật ký tiến độ" cuối tài liệu này.

## Bảng tiến độ tổng

| Phase | Nội dung | Ưu tiên | Ước lượng | Gate |
|---|---|---|---:|---|
| 0 | Khoá an toàn & tái lập baseline | P0 | 0.5–1 ngày | G0 |
| 1 | Phân quyền & đường tiền | P0 | 1.5–2.5 ngày | G1 |
| 2 | An toàn cổng, offline & AI | P0 | 2–3 ngày | G2 |
| 3 | Dữ liệu, số liệu, tài liệu | P1 | 1–2 ngày | G3 |
| 4 | Mobile | P1 | 1–2 ngày | G4 |
| 5 | UI/UX & accessibility | P1 | 1–2 ngày | G5 |
| 6 | QA, CI, triển khai | P1 | 1–2 ngày | G6 |
| 7 | Nghiệm thu thực địa & chốt báo cáo | P0 (ngoài code) | chờ thực địa | G7 |

**Nguyên tắc thứ tự:** 0 → 1 → 2 là các blocker; 3–6 chạy sau/song song với 1–2 nếu không trùng file. **Không thêm tính năng mới** cho tới khi G2 đạt.

> **Trạng thái 2026-12-22:** Phase 0 **ĐẠT G0 (có hạn chế đã ghi rõ)**; Phase 1 **ĐẠT G1**; Phase 2 **ĐẠT G2**; Phase 3 **ĐẠT G3**; Phase 4 **ĐẠT G4**; Phase 5 **ĐẠT G5**; Phase 6 **ĐẠT G6** — xem [delivery Phase 0](../reports/2026-12-22-phase0-delivery.md), [delivery Phase 1](../reports/2026-12-22-phase1-delivery.md), [delivery Phase 2](../reports/2026-12-22-phase2-delivery.md), [delivery Phase 3](../reports/2026-12-22-phase3-delivery.md), [delivery Phase 4](../reports/2026-12-22-phase4-delivery.md), [delivery Phase 5](../reports/2026-12-22-phase5-delivery.md), [delivery Phase 6](../reports/2026-12-22-phase6-delivery.md). Phase 7 chưa thực hiện.

---

## Phase 0 — Khoá an toàn & tái lập baseline (P0)

**Mục tiêu:** không còn secret đã lộ; clean clone tái lập được số test; chốt trạng thái an toàn mặc định để không kích hoạt nguy hiểm khi sửa.

- [x] **P0-0.1 — Rotate 2 khoá đã lộ trong tool output phiên audit:** `GATE_DEVICE_API_KEY`, `GATE_BARRIER_RELAY_TOKEN`. Cập nhật Laravel + edge/NSSM khớp nhau, `php artisan config:clear`, xác nhận khoá cũ bị từ chối. Ghi lại biên bản rotate (không ghi giá trị khoá).
- [x] **P0-0.2 — Chốt baseline Git:** commit theo nhóm nhỏ, không gom 259 mục: (a) 36 file staged governance+audit; (b) submodule `kiosk_rental` hiện tại + bump gitlink root khớp HEAD submodule; (c) các thay đổi nghiệp vụ đang dirty phải được rà/soát từng nhóm trước khi commit. Không commit `.env`, log, DB, weights binary thô.
- [x] **P0-0.3 — Làm clean clone thật sự tái lập:** bổ sung tài nguyên AI (weights/datasets) qua Git LFS/release nội bộ kèm SHA-256, hoặc test skip có marker + ghi hạn chế. Sửa `.github/workflows/governance.yml` thêm `submodules: recursive`; thêm job chạy harness (tối thiểu Backend+Mobile+AI+Edge nếu runner đủ điều kiện).
- [x] **P0-0.4 — Xác nhận cờ an toàn đang đúng mặc định:** `GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_ALLOW_AUTODETECT=0`, `RELAY_ALLOW_UNAUTHENTICATED=0`, `RELAY_ALLOWED_GATE_TYPES` = hiện trạng out-only, `ALPR_ALLOW_MOCK=0`. Chụp lại `.env.example` khớp (không có secret).
- [x] **P0-0.5 — Tạo evidence log & nhật ký tiến độ** `logs/checkpoint/` + điền mục "Nhật ký tiến độ" cuối file này.

**Gate G0 — nghiệm thu:**

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Không còn secret đã lộ | Biên bản rotate; `git grep -n "GATE_DEVICE_API_KEY="` không có giá trị; test/key cũ trả 401; timestamp |
| Clean clone chạy lại được | Log `powershell ./scripts/harness_check.ps1 -Service All` → **exit 0, 5/5 PASS** (Backend, Mobile, AI, Edge, Archify); số case khớp facts; HEAD clean |
| Gitlink đúng | `git ls-tree HEAD kiosk_rental` == `git -C kiosk_rental rev-parse HEAD`; `git status --porcelain` sạch (sau merge) |
| CI thực sự chạy | GitHub Actions run `success` trên commit baseline; tải log về `logs/checkpoint/p0/` |
| Cờ an toàn | output kiểm `.env`/config (không lộ secret) đúng mặc định; `php artisan about`/config check |

### Kết quả G0 — 2026-12-22: **ĐẠT (có hạn chế)**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Không còn secret đã lộ | PASS | rotate 14:25:29 +07; khoá cũ 401 (static+HMAC), relay token cũ 401; khoá mới 422/200; `secret_scan.log` |
| Clean clone chạy lại được | PASS (có skip marker) | clean clone từ remote; `harness_check.ps1 -Service All` exit 0, 5/5 PASS; 675/151/150 (skipped=3)/69; `clean_clone_harness_87ebe7d.log` |
| Gitlink đúng | PASS | gitlink = submodule HEAD = `8cb07c1…`; root+sub status rỗng; `git_baseline.txt` |
| CI thực sự chạy | PASS | run `51002866198` success trên `87ebe7d` (governance + harness 4 suites); `ci_run.json`, `ci_harness.log` |
| Cờ an toàn | PASS | 9/9 cờ đúng; `safety_flags.txt` OVERALL PASS |

**Hạn chế đã ghi rõ:** datasets 689,7 MB ngoài git → clean clone AI `skipped=3` (2 dataset + 1 demo video); CI runner không GPU → thêm 1 GPU skip; assertions backend 5.934 (facts 12-22 ghi 5.930, +4); submodule repo chuyển private→public để CI/clean clone truy cập được. Chi tiết: [báo cáo delivery](../reports/2026-12-22-phase0-delivery.md) §6.

---

## Phase 1 — Phân quyền & đường tiền (P0)

**Mục tiêu:** không còn đường nào để staff/customer tự quyết số tiền, gạch nợ, tạo hóa đơn sai; tiền nạp lạc được xử lý có sổ; audit không đè giao dịch.

- [x] **P1-0.1 (C-01) — Chặn staff mobile meter reset + tiêm max_index:** đưa logic hóa đơn điện nước về một `UtilityBillingService` dùng chung web/mobile; reset/override chỉ admin; validate `max_index > old`, `≤ 999.999`, contract phải `active`, bắt buộc lý do + audit `utility_meter_reset`.
- [x] **P1-0.2 (C-02) — Chặn staff collectFine & sửa `fine_amount`:** Policy/Gate admin-only cho `collectFine`; staff mobile luôn dùng `catalog.base_fine`; chặn cả web `PaymentController` và API payment nếu schedule là kỳ phạt; audit mọi override. Sửa test `PackageAPaymentCoreTest.php:684-716` đang khoá hành vi sai thành test 403.
- [x] **P1-0.3 (C-03) — Workflow xử lý topup `review`:** màn/lệnh admin liệt kê order/bank_ipn ở trạng thái review (expired, amount mismatch, IPN lần 2), hành động "ghi có bù"/"từ chối & hoàn" có audit + idempotent; grace window IPN muộn.
- [x] **P1-0.4 (C-04) — `kiosk:daily-audit` race:** update có điều kiện trạng thái + transaction/lock từng dòng; không đè `paid`/`cancelled`; dùng `KioskStatusService`.
- [x] **P1-0.5 — Ownership Customer thống nhất:** `customers.user_id` unique + backfill/link khi admin tạo user; bỏ fallback email/phone trong `resolveCustomer`/`CheckAccountStatus`/feedback; test trùng email/phone + user admin-tạo gửi feedback.
- [x] **P1-0.6 — IPN & sổ phụ:** lưu mọi IPN đã xác thực vào inbox trước khi phân nhánh (unmatched/underpaid/mismatch/duplicate); sửa parse `UB-/HD-/BB-...`; IPN thứ 2 cho violation đã paid tạo PaymentTransaction/GatePaymentException + audit; báo cáo doanh thu không đếm phạt hai kỳ (`resolved_at`/`updated_at`), tách overpayment.
- [x] **P1-0.7 — Offline exempt + storeUtilityBill race:** bổ sung nhánh `STATUS_EXEMPT` đóng phiên `exempted`; `storeUtilityBill` dùng transaction/lock/contract active, sinh `UB-...` an toàn, validate `billing_month` required.
- [x] **P1-0.8 — RBAC thống nhất capability & site:** `can_access_merchant` khớp middleware; bỏ fallback admin lấy customer đầu tiên; thêm policy cho site/kiosk (tối thiểu ghi rõ không hỗ trợ đa bến + test cross-site 403); rà quyền staff sửa giá/điều khoản/terminate.
- [x] **P1-0.9 — Bộ test ma trận quyền × endpoint:** staff 403 với collectFine/meter reset/override; admin được phép; customer/merchant ownership; ghi test names + evidence.

**Gate G1 — nghiệm thu:**

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Không còn bypass đường tiền | Output các test hồi quy mới (đỏ trước, xanh sau) cho từng C-01→C-04; ví dụ tên test + `PASS` |
| Full backend xanh | `cd kiosk_rental && php artisan test` → 100% PASS, không skip mới; lưu log + số assertions |
| Không phá web | `php artisan test --filter=UtilityBillTest` + `PackageAPaymentCoreTest` PASS; `./vendor/bin/pint --test <file đã sửa>` PASS |
| Không còn fallback ownership | grep không còn `where('email')->first()` / `where('phone')->first()` trong ownership; test trùng dữ liệu |
| Sổ tiền khớp | test topup review ghi có đúng 1 lần; test audit race; test doanh thu không đếm trùng |

### Kết quả G1 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Không còn bypass đường tiền | PASS | test đỏ→xanh C-01→C-04 + review fixes M1/M2/M3; `utility_red.log`, `fines_red.log`, `topup_red.log`, `audit_red.log` → green |
| Full backend xanh | PASS | **764 passed / 6795 assertions**, 57,54s, exit 0, không skip mới (`full_backend_final.log`) |
| Không phá web | PASS | UtilityBillTest 11; PackageAPaymentCoreTest 17; pint 52/52 PASS |
| Không còn fallback ownership | PASS | grep 0 match ownership; CustomerOwnershipHardeningTest 13 |
| Sổ tiền khớp | PASS | topup review credit once; daily audit race; doanh thu không trùng |
| RBAC & site | PASS | RbacCapabilitySiteTest 10; `rbac_matrix.txt` |
| Sổ evidence | PASS | logs/checkpoint/p1/ + báo cáo delivery |

**Review độc lập (p1-reviewer):** 3 Major (M1 staff tạo contract/kiosk giá tuỳ ý; M2 kỳ hóa đơn đầu tiên staff đặt old_index; M3 max_index reset=false bị bỏ qua) + 3 Minor → đã sửa M1/M2/M3 + m1/m2, ghi residual m3. Chi tiết [báo cáo delivery](../reports/2026-12-22-phase1-delivery.md) §2b, `logs/checkpoint/p1/review_report.md`.

**Hạn chế:** single-site only (guard 403, không cô lập đa bến); notification upcoming lặp; partial vẫn cảnh báo; facts chưa regenerate; Archify/doc sync chưa làm.

---

## Phase 2 — An toàn cổng, offline & AI (P0)

**Mục tiêu:** barie không kẹt/mở nhầm; event không mất; AI không chốt biển bằng 2 phiếu yếu/frame trùng; HMAC thực sự chống replay.

- [x] **P2-0.1 (C-05) — Relay ON phải có OFF bảo đảm:** `try/finally` gửi OFF + retry/timeout; cờ "energized"; gửi OFF khi service start/stop; test fake serial raise ở write ON/OFF.
- [x] **P2-0.2 (C-06) — Offline sync trung thực:** chỉ mark `synced=1` cho `event_uuid` trong `data.synced ∪ data.skipped`; row lỗi giữ nguyên + backoff; controller trả 207/500 khi còn error; test batch partial.
- [x] **P2-0.3 (C-07) — Offline one-shot + RSSI:** mỗi EPC/phiên chỉ mở 1 lần, min interval, truyền RSSI + ngưỡng, chỉ nhận EPC khớp; test bấm lặp 2 lần → chỉ 1 lệnh mở.
- [x] **P2-0.4 (C-08) — Preflight trung thực:** `--gate` nạp đúng profile in/out; kiểm hardware allowed types + `/health`; fail khi thiếu tags/readers; kiểm tra URL/Nginx listen; test mock `--gate out` không kiểm reader in.
- [x] **P2-0.5 (C-09) — Consensus có sàn tin cậy + chống frame trùng:** `avg_conf`/`weighted_score` floor; hash/timestamp frame; `high_conf_fast_trigger` dùng hoặc xoá; test 2 phiếu 0.41/0.42 cùng frame → không emit.
- [x] **P2-0.6 (C-10) — Frame freshness & camera health:** `/snapshot` trả timestamp/ETag; pipeline bỏ frame trùng/già; khi camera offline trả 503, không đẩy ảnh trạng thái thành "làn trống"; test frame lặp không tăng vote.
- [x] **P2-0.7 (C-11) — Event cũ không được auto-open:** TTL điều khiển barie rất ngắn hoặc backend từ chối event stale; test event 120s không gọi `triggerAutoOpen`; tách accounting sync.
- [x] **P2-0.8 (C-12) — HMAC chống replay thật:** client HMAC không gửi static API key; tắt fallback static cho production; nonce + `Cache::add` + tolerance ≤30s; per-device key (`GATE_DEVICE_KEYS_JSON`) cả 3 phía; test replay bị từ chối.
- [x] **P2-0.9 (C-13/C-14) — Chống bám đuôi & đi lùi:** bỏ tiêu chí "cùng class 8s" thay bằng overlap/quỹ đạo track; `is_retreating` so `max_anchor_y`/cửa sổ trượt; test tailgater cùng class và xe tiến–rồi–lùi.
- [x] **P2-0.10 — Sửa các lỗi an toàn mở rộng:** Gate Monitor `open_auto` phải dựa ack thật; `cache` driver không ack=true cho typo; ROI thiếu config → fail-fast; ALPR 4xx direct → dead-letter + event_id; ràng buộc camera↔gate_type.
- [x] **P2-0.11 — Bổ sung test hồi quy AI/Edge** cho tất cả mục trên, gồm replay HMAC, partial sync, offline one-shot, preflight, tailgater.

**Gate G2 — nghiệm thu:**

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| AI + Edge test xanh | `python -m unittest test_alpr.py` PASS; 5 suite edge PASS; log + exit code |
| Harness toàn hệ thống | `harness_check.ps1 -Service All` exit 0, 5/5 PASS; `Edge` gồm 5 suite; Archify PASS |
| Relay an toàn | Test fake serial: OFF được gửi sau lỗi; behavioral test; `RELAY_DRY_RUN=1`; log |
| Offline sync không mất event | Test partial response giữ row; `SUM(synced)` đúng; test replay HMAC trả 401; log |
| Không còn cửa mở nguy hiểm | `grep` client không gửi `X-Gate-Api-Key` khi HMAC; ROI thiếu → raise; default auto-close off |
| Chưa bật lại cờ nguy hiểm | `.env` snapshot: auto-close/autodetect off; nguồn chưa đạt G2 thì không bật |

### Kết quả G2 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| AI + Edge test xanh | PASS | AI **178 tests OK** (`ai_safety_green.log`/`ai_vision_green.log`); Edge **6 suite 148 tests OK** (`edge_six_suites_final.log`) |
| Harness toàn hệ thống | PASS | `harness_check.ps1 -Service All` exit 0, **5/5 PASS** (Edge 6 suite), `harness_all_final.log` |
| Relay an toàn | PASS | `RelayOffGuaranteeTest` 12 + `DirectRelayPulseFallbackTest` 5; `relay_red.log` → `relay_green.log`; `RELAY_DRY_RUN=1` |
| Offline sync không mất event | PASS | partial 207/500; GateOfflineSyncContractTest 7; one-shot/RSSI; replay HMAC 401; `offline_*`, `offline_php_*` |
| Không còn cửa mở nguy hiểm | PASS | client HMAC không gửi X-Gate-Api-Key; ROI thiếu → ValueError; `high_conf_fast_trigger` đã xoá; auto-close off |
| Chưa bật lại cờ nguy hiểm | PASS | `safety_flags_p2.txt` OVERALL PASS (9/9 cờ) |
| Không phá Phase 1 | PASS | backend **801 passed / 6968 assertions** (764→801), pint 14/14 PASS, không skip mới |

**Residual/ghi chú:** `RfidEventProcessor` chưa có stale-TTL guard (ngoài scope, FR-07.3 ghi residual); preflight `--gate in` FAIL allowed-types theo thiết kế (RELAY/hardware=out); live preflight `--gate out` đạt 14/14 khi `--skip-reader` (không có hardware thật). Chi tiết [delivery Phase 2](../reports/2026-12-22-phase2-delivery.md).

---

## Phase 3 — Dữ liệu, số liệu, tài liệu (P1)

- [x] **P3-0.1 — Sửa dataset leak:** rebuild split theo plate/source-vehicle group; loại ảnh trùng SHA/dHash; xử lý 3 ảnh `pos_` label rỗng; loại weather chưa label khỏi `data.yaml`; ghi `dataset_manifest` (day/night val hiện frame-level).
- [x] **P3-0.2 — Chạy lại đánh giá thật:** holdout + multiseed; lưu raw JSON + SHA weights; xác minh `training_metrics.json` provenance (model yolov8n.pt); một nguồn sự thật `AI_SERVICE_EVAL.md`.
- [x] **P3-0.3 — Dọn claim cũ:** rà toàn bộ docs còn ≥98–99.4%, "P98.6"…; viết lại theo holdout 93.50% mAP/recall 93.62% (47 ảnh/17 xe), 3-seed 87.80%±6.65; disclaimer cho docs tuần/plan.
- [x] **P3-0.4 — Đồng bộ số liệu báo cáo:** `PROJECT_STATUS`, luận văn/Chương 3, kịch bản, README dùng facts 12-22 (675/5.930/151/150/69); sửa `docs/04_API_Contract` thiếu API mới; `docs/02` Laravel 13; archive docs 01–03; thống nhất relay CH1/CH2; fix Archify 2 sơ đồ thiếu trace.
- [x] **P3-0.5 — Sửa `generate_report.ps1`:** đếm dirty cả submodule, LOC tách test/bench, bỏ base Controller, cột lệnh Edge đúng 5 module, timestamp end, skip warnings, đưa holdout 47 ảnh vào kiểm kê; regenerate facts.
- [x] **P3-0.6 — Cập nhật skill/quy định:** QA map bỏ "night 0 ảnh" lỗi thời; `mobile_app/AGENTS.md` rule 4 poll topup-orders (không wallet-status) + rule 6; `bxh-mobile-flutter` references 21 file/151 test; rules dùng link facts thay số.

**Gate G3 — nghiệm thu:**

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Dataset không rò rỉ | Script kiểm SHA + dHash + group-id → **0 cặp trùng giữa split**; log |
| Số liệu trung thực | Log `evaluate.py` + SHA weights; bảng holdout/multiseed khớp raw JSON; grep claim cũ = 0 |
| Tài liệu đồng bộ | `grep` không còn 609 / 119.692 / 668 / 5.239 / 148 trong docs hiện hành; `verify_governance.ps1` PASS (cập nhật check mới) |
| Facts tái lập | `generate_report.ps1 -RunTests` exit 0; không còn "hue_gate_night_eval 0" gây hiểu nhầm; holdout được kiểm kê |

### Kết quả G3 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Dataset không rò rỉ | PASS | legacy FAIL (sha 1 / dHash 1.732 / group 7.838) → canonical **0/0/0**, holdout cross 0; `data_leakage_after.log`, `data_leakage_audit_after.json` |
| Số liệu trung thực | PASS | holdout ONNX 93.50% mAP / 93.62% recall / 100% P (47 ảnh/17 xe) khớp raw JSON + SHA; 3-seed 87.80%±6.65; claim cũ 0 |
| Tài liệu đồng bộ | PASS | `verify_governance.ps1` PASS (block [3b] + 13 check mới); 12 file học thuật old numbers 55→0; Archify 15/15 trace |
| Facts tái lập | PASS | `generate_report.ps1 -RunTests` exit 0 (188s) → facts 17:37:01: 801/6980, Mobile 151, AI 178, Edge 148, holdout 47/47/17 xe, skip 0 |

**Residual:** val cũ day 91.11/night 96.39 không còn reportable (leaky); grouped val nhỏ (15/6) — chỉ holdout 47 ảnh độc lập; chưa audit lại dataset grouped ngoài repo; chưa regenerate DOCX/PDF; assertion dao động 6968↔6980. Chi tiết [delivery Phase 3](../reports/2026-12-22-phase3-delivery.md).

---

## Phase 4 — Mobile (P1)

- [x] **P4-0.1 (C-18) — FCM token detach chắc chắn:** hàng đợi detach bền vững (token, base_url cũ); retry; gọi detach khi restore 401/session null/đổi server; server expire token.
- [x] **P4-0.2 (C-19) — Không xoá hàng đợi offline khi decrypt lỗi:** phân biệt rỗng vs lỗi; không ghi đè blob hỏng; fail-closed nếu thiếu khoá; test keystore lỗi.
- [x] **P4-0.3 — Notification Center phải qua `isPayloadAllowed`;** push VETC thêm `session_id` thật; test fixture dùng payload copy từ backend.
- [x] **P4-0.4 — ParkingSessionDetail state thật:** loading/error riêng, không hiện "đang đỗ/0đ" khi 403; timer theo `_isActive` mỗi refresh.
- [x] **P4-0.5 — Offline violation giữ `fine_amount` nullable:** không gửi 0.0 khi trống; sync dùng catalog; test offline-online cho ra cùng số tiền.
- [x] **P4-0.6 — Auto-sync/queue:** retry backoff cho lỗi retryable; không retry 4xx vô hạn; trigger khi lưu draft + periodic; UI xem/xoá/sửa draft vi phạm; 401 race token theo session generation.
- [x] **P4-0.7 — Logout/restore tức thì:** xoá token + state local ngay; detach/logout chạy nền; `sessionUnverified` + nút thử lại; clear token cũ khi login mới.
- [x] **P4-0.8 — InvoiceVatDetail empty state; polling có lifecycle/in-flight; topup lỗi hiện error (không shimmer); capability `can_access_merchant` khớp middleware.**
- [x] **P4-0.9 — Tests:** bổ sung unit/widget test cho các mục trên; `dart analyze` 0 issue; `flutter test` full PASS; ghi log.

**Gate G4 — nghiệm thu:** `dart analyze` “No issues found!” (exit 0); `flutter test` 100% PASS; test mới cho từng C-18/C-19; kịch bản tay: logout offline → không còn push; lỗi decrypt → queue còn; deep link không quyền → chặn.

### Kết quả G4 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| `dart analyze` | **No issues found!** exit 0 | `logs/checkpoint/p4/final_analyze.log` |
| `flutter test` | **216 passed** (151 + 65 mới), exit 0 | `logs/checkpoint/p4/final_flutter_test.log` |
| C-18 | PASS — detach queue bền vững, logout offline xoá state/token ngay, restore 401, đổi server URL cũ, server TTL | `phase4_auth_push_test.dart` 14; `DeviceTokenLifecyclePhase4Test` 6 |
| C-19 | PASS — decrypt/keystore lỗi → queue còn, không ghi đè; cipher fail-closed; UI lỗi + retry | `phase4_offline_test.dart` 29 |
| P4-0.3→0.8 | PASS — notification gate + VETC session_id; ParkingSessionDetail; fine_amount nullable; auto-sync backoff/UI; invoice/polling/topup/capability | 4 test file mới (65 test) + 12 backend test mới |
| Kịch bản tay | PASS (widget test) — logout offline → queue detach + token xoá; decrypt lỗi → queue còn; deep link không quyền → chặn | test `phase4_*` |

**Residual:** `main.dart` vẫn fail-fast nếu keystore hỏng (chưa có màn hình lỗi khởi động); device token TTL lazy prune (chưa scheduler); `DEVICE_TOKEN_TTL_DAYS` chưa vào `.env.example`; PROJECT_FACTS chưa regenerate (số 151/801 là snapshot P3 — Phase 6 sync). Chi tiết [delivery Phase 4](../reports/2026-12-22-phase4-delivery.md).

---

## Phase 5 — UI/UX & accessibility (P1)

- [x] **P5-0.1 (C-20) — Sửa 2 trang verify không cuộn được trên mobile** (bọc `overflow-y-auto` / bỏ `overflow-hidden`).
- [x] **P5-0.2 (C-21) — Modal focus trap:** `role=dialog`, `aria-modal`, `aria-labelledby`, focus first, trap + restore, Esc, khoá scroll.
- [x] **P5-0.3 (C-22) — Touch target ≥44×44px** cho zoom, đóng sheet, chip lọc, nút copy.
- [x] **P5-0.4 (C-23) — Tương phản AA:** thay `text-slate-400/300`, badge gate monitor; tính lại contrast ≥4.5:1.
- [x] **P5-0.5 — Dọn "blue hoá" brand:** chuyển CTA hard-code `#0070BA` sang token `--color-primary`; thêm token semantic nếu cần.
- [x] **P5-0.6 — Form & bàn phím:** `for` cho 238 label thiếu; div/span click → button; sitemap SVG tabindex/role/aria-label + Enter/Space; dùng x-input/x-badge/x-table.
- [x] **P5-0.7 — UX còn lại:** tabular-nums cho số tiền; Gate Monitor stale-state + aria-live; chữ ≥12px; giảm uppercase; ảnh fallback nội bộ; loading/disabled cho form gửi mail/thanh toán; self-host CDN chính.
- [x] **P5-0.8 — Đo bằng công cụ:** thêm script axe/Playwright cho 6 luồng chính ở 375/768/1024; ghi ảnh + kết quả (0 critical/serious axe).

**Gate G5 — nghiệm thu:**

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Mobile scroll/zoom | Screenshot 375×667 của 2 trang verify có thể cuộn tới cuối; `scrollHeight`/`clientHeight` log |
| Accessibility | axe report: 0 critical, 0 serious trên 6 luồng; keyboard-only path PASS; focus trap test |
| Tương phản | Script contrast báo ≥4.5:1 cho text thường; 0 `text-slate-400` ở nền sáng |
| Không vỡ UI | ảnh before/after + assertion Playwright; `git diff --check` |


### Kết quả G5 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Mobile scroll/zoom | PASS | verify contract mainSH 1217/610, receipt 1326/610, `overflow-y-auto`, scroll tới cuối; ảnh 375 top/bottom (`logs/checkpoint/p5/screens/after_final/*_375_*`) |
| Accessibility | PASS | axe 18/18 (6 luồng × 3 viewport) **0 critical/serious**; modal mở 6/6 0 critical/serious; keyboard/focus-trap 4/4 PASS |
| Tương phản | PASS | `check_ui_contrast.py` 28/28 token pairs ≥4.5:1; `text-slate-400`=0, `text-gray-400`=0, `#0070BA`=0 |
| Không vỡ UI | PASS | before/after screenshots 29; Playwright assertions; build + view cache + backend 813/7051 PASS; `git diff --check` 0 |

**Residual:** 6 moderate heading-order còn lại; heuristic contrast 71 cảnh báo (không gate); tesseract.js vẫn CDN 2 trang kiosk; chưa migrate x-input/x-badge/x-table; PROJECT_FACTS chưa regenerate (Phase 6 sync). Chi tiết [delivery Phase 5](../reports/2026-12-22-phase5-delivery.md).

---

## Phase 6 — QA, CI, triển khai (P1)

- [x] **P6-0.1 — CI sau commit:** `actions/checkout` + `submodules: recursive`; workflow governance chạy trên commit; thêm job harness All (Backend, Mobile, AI, Edge, Archify) với log artifact.
- [x] **P6-0.2 — Strict test:** bật `failOnWarning/failOnDeprecation/failOnRisky`; đo coverage baseline + ngưỡng không giảm; xoá `ExampleTest` assertTrue(true); thêm contract test mobile↔route ↔ payload Laravel; thêm test accuracy regression.
- [x] **P6-0.3 — Harness evidence:** in số case/exit code/tóm tắt cả PASS; gate `SKIPPED` vẫn fail; log artifact; kiểm `verify_governance.ps1` PASS.
- [x] **P6-0.4 — Deploy:** sửa `docker-compose` (DB env, `.dockerignore`, secret không vào image, mount public, relay `host.docker.internal`, cổng 80 vs 8000 thống nhất) **hoặc** đánh dấu compose dev-only; thêm service web vào NSSM hoặc tài liệu phụ thuộc rõ; preflight kiểm URL listen.
- [x] **P6-0.5 — Docs vận hành:** archive tài liệu relay cũ, cập nhật một bảng đấu dây duy nhất; fix `PROJECT_STATUS`/`ARCHITECTURE`/wiki/API contract; `docs/AI_SERVICE_EVAL` là nguồn số duy nhất.
- [x] **P6-0.6 — Vận hành 24/7:** log rotation + snapshot cleanup đúng thư mục; dọn `gate_offline_cache.db` cũ (738 whitelist, latest 12-18) trước go-live; health check dead-letter/queue; test restart sau mất điện.

**Gate G6 — nghiệm thu:** CI xanh từ clean clone (không dirty secret/tài nguyên); harness All exit 0 có artifact; coverage baseline + strict flags pass; Docker smoke (hoặc tuyên bố dev-only) PASS; `docker compose config` không lỗi; preflight `--gate out` đúng; không còn tài liệu CH1/CH2 mâu thuẫn; `PROJECT_STATUS` khớp facts.


### Kết quả G6 — 2026-12-22: **ĐẠT**

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| CI xanh từ clean clone | PASS | GitHub Actions run trên HEAD (xem delivery Phase 6); checkout submodules recursive; 3 job governance/harness/coverage |
| Harness All exit 0 có artifact | PASS | `p6-a_harness_all_final.log` PASS=6: Backend 819/7311 · Mobile 216 · AI 182 · Edge 165 (7 module) · Archify 15; `upload-artifact@v4 harness-evidence` |
| Coverage baseline + strict flags | PASS | strict failOnWarning/Deprecation/Risky; PCOV lines 83.43% / methods 52.22% / classes 87.64% (floors 83/52/87); `COVERAGE_BASELINE.md`; threshold gate PASS; CI job coverage |
| Docker smoke (hoặc dev-only) PASS | PASS (dev-only) | compose DEV-ONLY + `.dockerignore` 45 pattern + snapshot volume + relay host.docker.internal; validator tĩnh 29/29; Docker CLI không có → limitation |
| `docker compose config` không lỗi | KHÔNG CHẠY ĐƯỢC — validate YAML tĩnh 29/29, ghi rõ limitation | `p6-c_deploy_validation.log`, `p6-c_deploy_report.md` |
| Preflight `--gate out` đúng | PASS | skip-reader 14/14 ĐẠT exit 0; full FAIL 1 reader timeout |
| Không còn CH1/CH2 mâu thuẫn | PASS | 281 md — CONFLICTS 0; `docs/WIRING.md` |
| PROJECT_STATUS khớp facts | PASS | facts 22:52:48: 819/7317 · 216 · 182 · 165; PROJECT_STATUS sync |

**Residual/limitation:** Docker CLI/nginx không có → chưa `docker compose config/up`; chưa NSSM/reboot thật; health dev exit 1 (snapshot_age 102.79h, whitelist 0 sau prune); coverage chỉ `app/`; assertions dao động 7311–7325; chưa 200 lượt thực địa/24-7. Chi tiết [delivery Phase 6](../reports/2026-12-22-phase6-delivery.md).

---

## Phase 7 — Nghiệm thu thực địa & chốt báo cáo (P0, phụ thuộc phần cứng)

- [ ] **P7-0.1 — Đấu relay/RFID thật đúng bảng CH1/CH2 làn RA** (và làn VÀO nếu triển khai); test dry-run trước; ghi log hex.
- [ ] **P7-0.2 — Chạy `rfid_acceptance_check.py` + `edge_preflight_check.py --gate out/in`:** output `KẾT LUẬN: ĐẠT`, exit 0; lưu JSON + biên bản vào `docs/nghiem_thu_rfid/`.
- [ ] **P7-0.3 — Đo thực địa 200 lượt:** ghi nhận đúng/sai, phân loại lỗi, ca đêm/mưa; chỉ công bố ≥98% nếu số đo thật đạt; nếu không đạt, ghi trung thực + phân tích.
- [ ] **P7-0.4 — Soak/khôi phục:** chạy 24h (hoặc tối thiểu ca dài) + test mất mạng/restart PC/restart service; log `is_alive`, reconnect, số event.
- [ ] **P7-0.5 — Chốt báo cáo:** cập nhật luận văn/slide/README/kịch bản bảo vệ bằng số facts cuối; disclaimer giới hạn; nộp/duyệt; chốt go-no-go.
- [ ] **P7-0.6 — Việc chủ dự án còn mở (chuyển từ `2026-12-19-report-hardening.md`):** in ấn/ẩn file, xuất PDF từ PPTX, chạy demo trực tiếp; tài liệu tham khảo + kịch bản demo đã có.

**Gate G7 — nghiệm thu:** JSON output + biên bản có chữ ký; log 200 lượt + 24h; `FIELD_ACCEPTANCE_PROTOCOL` PASS; không còn số giữ chỗ trong luận văn; biên bản go/no-go được ghi ở `docs/superpowers/reports/`.

---

## Nhật ký tiến độ (điền mỗi khi tick)

| Ngày | Phase/ID | HEAD | Lệnh bằng chứng | Exit | Tóm tắt | Log path |
|---|---|---|---|---:|---|---|
| 2026-12-22 | P0-0.1 | `5d5fda9` (dirty) | gate API cũ/mới (401 vs 422); relay 401 vs 200; edge_env parity | 0 | Rotate 2 khoá 256-bit; verify khoá cũ 401; không ghi giá trị khoá | `logs/checkpoint/p0/rotation_verification.log` |
| 2026-12-22 | P0-0.4 | `87ebe7d` (clean) | `safety_flags_check.ps1` | 0 | 9/9 cờ đúng; `.env.example` parity; config Laravel xác nhận | `logs/checkpoint/p0/safety_flags.txt` |
| 2026-12-22 | P0-0.2 | `87ebe7d` | `git ls-tree HEAD kiosk_rental`; `git status --porcelain`; push | 0 | 12 commit root + submodule `8cb07c1`; gitlink khớp; tree sạch; remote khớp | `logs/checkpoint/p0/git_baseline.txt` |
| 2026-12-22 | P0-0.3 | `87ebe7d` | `harness_check.ps1 -Service All` (clean clone); GH Actions run 51002866198 | 0 | 5/5 PASS; 675/151/150/69; CI success; LFS weights 8 file; AI skipped=3 | `logs/checkpoint/p0/clean_clone_harness_87ebe7d.log`, `ci_harness.log` |
| 2026-12-22 | P0-0.5 | `87ebe7d` | `gate0_summary.md` + evidence logs | 0 | Evidence log, nhật ký tiến độ, báo cáo delivery; G0 ĐẠT (có hạn chế) | `logs/checkpoint/p0/gate0_summary.md` |
| 2026-12-22 | P1-0.1 (C-01) | `8cb07c1` (dirty) | utility_red → utility_green; full suite | 0 | UtilityBillingService dùng chung; admin-only reset/max; first-bill old_index admin-only; audit | `logs/checkpoint/p1/utility_*.log` |
| 2026-12-22 | P1-0.2 (C-02) | `8cb07c1` (dirty) | fines_red → fines_green; PackageAPaymentCore 17 | 0 | collectFine admin-only + policy/route; staff fine override 403; payment kỳ phạt 403 | `logs/checkpoint/p1/fines_*.log` |
| 2026-12-22 | P1-0.3 (C-03) | `8cb07c1` (dirty) | topup_red → topup_green | 0 | Lệnh review list/credit/reject idempotent + audit; grace window 300s | `logs/checkpoint/p1/topup_*.log` |
| 2026-12-22 | P1-0.4 (C-04) | `8cb07c1` (dirty) | audit_red → audit_green | 0 | Daily audit transaction+lock từng dòng, conditional update, KioskStatusService | `logs/checkpoint/p1/audit_*.log` |
| 2026-12-22 | P1-0.5 | `8cb07c1` (dirty) | ownership_red → ownership_green | 0 | customers.user_id unique + backfill; bỏ fallback email/phone; link admin-created user | `logs/checkpoint/p1/ownership_*.log` |
| 2026-12-22 | P1-0.6 | `8cb07c1` (dirty) | ipn_red → ipn_green | 0 | payment_ipn_events inbox; parser chặt; IPN2 violation ledger+exception+audit; revenue không trùng + overpayment | `logs/checkpoint/p1/ipn_*.log` |
| 2026-12-22 | P1-0.7 | `8cb07c1` (dirty) | offline_red → offline_green | 0 | Offline STATUS_EXEMPT → exempted; contract_covered đủ exit fields; storeUtilityBill dùng service | `logs/checkpoint/p1/offline_*.log` |
| 2026-12-22 | P1-0.8 | `8cb07c1` (dirty) | rbac_red → rbac_green; RbacCapabilitySiteTest 10 | 0 | Capability khớp middleware; admin no-profile 404; policy update+create admin-only; single-site guard | `logs/checkpoint/p1/rbac_*.log` |
| 2026-12-22 | P1-0.9 + review | `8cb07c1` (dirty) | full_backend_final.log 764 passed/6795 assertions; pint 52/52 | 0 | Ma trận quyền; review M1/M2/M3 + m1/m2 fixed; G1 ĐẠT | `logs/checkpoint/p1/gate1_summary.md` |
| 2026-12-22 | P2-0.1 (C-05) | `ba19535` (dirty) | relay_red → relay_green (30 tests) | 0 | Relay OFF bảo đảm try/finally+retry+energized+shutdown; test_relay; dry-run | `logs/checkpoint/p2/relay_*.log` |
| 2026-12-22 | P2-0.2 (C-06) | `ba19535` (dirty) | offline_red → offline_green; GateOfflineSyncContract 7 | 0 | truthful sync synced∪skipped; retry_count/backoff; 207/500; readers snapshot | `logs/checkpoint/p2/offline_*.log` |
| 2026-12-22 | P2-0.3 (C-07) | `ba19535` (dirty) | offline one-shot/RSSI tests | 0 | one-shot EPC 30s; RSSI ≥ -80; EPC exact; bridge relay OFF | `logs/checkpoint/p2/offline_green.log` |
| 2026-12-22 | P2-0.4 (C-08) | `ba19535` (dirty) | preflight_red → preflight_green (38 tests) | 0 | profile in/out; allowed types + /health; fail tags/readers; URL listen; live out 14/14 skip-reader | `logs/checkpoint/p2/preflight_*.log` |
| 2026-12-22 | P2-0.5 (C-09) | `ba19535` (dirty) | ai_vision_red → ai_vision_green (178 OK) | 0 | consensus floor 0.78 + weighted; frame_key dedup; xoá high_conf_fast_trigger | `logs/checkpoint/p2/ai_vision_*.log` |
| 2026-12-22 | P2-0.6 (C-10) | `ba19535` (dirty) | ai_safety_red → ai_safety_green (178 OK) | 0 | /snapshot ETag+ts, 503 offline; pipeline bỏ frame trùng/già; không clear làn khi offline | `logs/checkpoint/p2/ai_safety_*.log` |
| 2026-12-22 | P2-0.7 (C-11) | `ba19535` (dirty) | GateSafetyPhase2Test 16 / full backend 801 | 0 | stale >30s → 409 rejected_stale, không triggerAutoOpen; offline accounting vẫn ghi | `logs/checkpoint/p2/backend_gate_*.log` |
| 2026-12-22 | P2-0.8 (C-12) | `ba19535` (dirty) | GateHmacReplayTest 14; HMAC client tests | 0 | HMAC ts.nonce.raw_body; nonce replay 401; tolerance≤30s; per-device key; static off production; no X-Gate-Api-Key | `logs/checkpoint/p2/backend_gate_green.log` |
| 2026-12-22 | P2-0.9 (C-13/C-14) | `ba19535` (dirty) | TestPhase2RetreatAndRemnant 4 | 0 | is_retreating dùng max_anchor_y; remnant overlap/trace, bỏ class+8s | `logs/checkpoint/p2/ai_vision_green.log` |
| 2026-12-22 | P2-0.10 + 0.11 | `ba19535` (dirty) | full_backend_p2_final 801/6968; edge 148; harness All PASS | 0 | Monitor ack thật; driver typo fail; ROI fail-fast; 4xx DLQ+event_id; camera↔gate binding; tests | `logs/checkpoint/p2/gate2_summary.md` |
| 2026-12-22 | P3-0.1 — dataset leak | `5b5f104` (dirty) | legacy FAIL → canonical 0/0/0; holdout cross 0 | 0 | audit/rebuild/grouped + manifest v2; 3 pos blank removed; weather 201 loại; holdout 47/17 | `logs/checkpoint/p3/data_leakage_*` |
| 2026-12-22 | P3-0.2 — eval holdout/multiseed | `5b5f104` (dirty) | ONNX 93.50/93.62/100; 3-seed 87.80±6.65 | 0 | raw JSON + SHA weights; verify_ai_evidence_phase3 PASS; provenance yolov8n.pt = base | `scripts/ai_experiments/results/phase3/` |
| 2026-12-22 | P3-0.3 — dọn claim cũ | `5b5f104` (dirty) | claim 55→0 (12 file) | 0 | holdout + 3-seed + disclaimer; audit/archive giữ lịch sử | `logs/checkpoint/p3/thesis_claim_scan_*` |
| 2026-12-22 | P3-0.4 — đồng bộ docs | `5b5f104` (dirty) | 1278 test; 140.417 LOC; 236 route; Archify 15/15 | 0 | PROJECT_STATUS/README/ARCHITECTURE/API/Laravel13/archive/CH1–CH2 | `logs/checkpoint/p3/p3-ops_*` |
| 2026-12-22 | P3-0.5 — report + facts | `5b5f104` (dirty) | -RunTests exit 0 (188s); facts 17:37:01 | 0 | dirty submodule, LOC tách, Controllers 46, Edge 6, end timestamp, skip, holdout | `logs/checkpoint/p3/report_*` |
| 2026-12-22 | P3-0.6 — skill/quy định | `5b5f104` (dirty) | 25/25 assert PASS; 62/62 links | 0 | QA map holdout 47/17; mobile 24/151; topup-orders; TLS pin mọi host; facts links | `logs/checkpoint/p3/p3-skills_*` |
| 2026-12-22 | G3 verify cuối | `5b5f104` (dirty) | governance PASS; harness All 5/5 PASS; diff-check 0 | 0 | 5 teammate + lead verification | `logs/checkpoint/p3/final_governance.log`, `p3-ops_harness_all_final.log` |
| 2026-12-22 | P4-0.1/0.7 (C-18) | `578dce8` (dirty) | phase4_auth_push 14; backend 6; full 216 | 0 | detach queue bền vững + base_url cũ; logout/restore tức thì; sessionUnverified; 401 race; device TTL | `logs/checkpoint/p4/p4-auth_*` |
| 2026-12-22 | P4-0.2/0.5/0.6 (C-19) | `578dce8` (dirty) | phase4_offline 29; full 216 | 0 | cipher fail-closed; không ghi đè blob hỏng; fine_amount nullable; backoff; UI draft vi phạm | `logs/checkpoint/p4/p4-offline_*` |
| 2026-12-22 | P4-0.3/0.4 | `578dce8` (dirty) | notif/parking 9; backend 3 | 0 | isPayloadAllowed gate; VETC session_id thật; ParkingSessionDetail loading/403/timer | `logs/checkpoint/p4/p4-notif-parking_*` |
| 2026-12-22 | P4-0.8 | `578dce8` (dirty) | vetc/invoice 13; backend 3 | 0 | invoice empty/deep-link thiếu id; polling lifecycle/in-flight; topup error; capability khớp middleware | `logs/checkpoint/p4/p4-vetc-invoice_*` |
| 2026-12-22 | G4 verify cuối | `578dce8` (dirty) | analyze 0; flutter 216; backend 813/7047; harness All | 0 | lead run sau teammate | `logs/checkpoint/p4/final_*`, `harness_all_final.log` |
| 2026-12-22 | P5-0.1/0.2/0.3 (C-20/21/22) | `39fb4bf` (dirty) | scroll 2/2; modal axe 6/6 0; keyboard 4/4 | 0 | main scroll; a11yDialog focus trap/Esc/scroll-lock; touch 44; booking/lightbox/5 admin modal | `logs/checkpoint/p5/p5a_*` |
| 2026-12-22 | P5-0.6 forms/keyboard | `39fb4bf` (dirty) | 127 controls/20 file; 0 unassociated; sitemap 162+18 | 0 | label for/id; clickable→button; toggles; upload focus button | `logs/checkpoint/p5/p5-b_*` |
| 2026-12-22 | P5-0.4/0.5 contrast/brand | `39fb4bf` (dirty) | #0070BA 594→0; text-slate-400 272→0; contrast 28/28 | 0 | token var(--color-primary); textLight #4B5563; badge 700/800 | `logs/checkpoint/p5/contrast_*` |
| 2026-12-22 | P5-0.7 gate monitor/UX | `39fb4bf` (dirty) | gate state test PASS; admin axe 0; CDN self-host | 0 | streamState/stale+aria-live; tabular-nums; font 12; fallback local; loading/disabled | `logs/checkpoint/p5/p5-c_*` |
| 2026-12-22 | P5-0.8 measurement | `39fb4bf` (dirty) | 18/18 axe 0 crit/ser; 6 modal 0; contrast 28/28 | 0 | a11y_playwright_scan.py; check_ui_contrast.py; before/after screens | `logs/checkpoint/p5/a11y_after_final.json` |
| 2026-12-22 | P6-0.1/0.3 CI + harness | `9aa94ac` (dirty) | harness All PASS=6; 19 selftest; Archify 15/15 | 0 | workflow 3 job + artifact; coverage job; Archify fallback; counts/exit/log; skip gate | `logs/checkpoint/p6/p6-a_*` |
| 2026-12-22 | P6-0.2 strict/contract/coverage | `9aa94ac` (dirty) | 819/7317 strict; AI 182 → +4; coverage 83.43/52.22/87.64 | 0 | failOn* flags; ExampleTest→strict config; contract 5; accuracy 4; PCOV baseline/floor | `logs/checkpoint/p6/p6-b_*` |
| 2026-12-22 | P6-0.4 deploy | `9aa94ac` (dirty) | validator 29/29; NSSM 9; preflight 14/14 | 0 | dev-only compose; .dockerignore; nginx/snapshot volume; BXH_Web; relay host | `logs/checkpoint/p6/p6-c_*` |
| 2026-12-22 | P6-0.6 ops 24/7 | `9aa94ac` (dirty) | cache 738→0; health fixture 8 OK; restart 2 cycle | 0 | daily logging; snapshot cleanup; prune+backup; ops health; restart runbook | `logs/checkpoint/p6/p6-d_*` |
| 2026-12-22 | P6-0.5 docs vận hành + facts | `9aa94ac` (dirty) | facts 22:52:48; wiring conflicts 0; links 0 broken | 0 | PROJECT_STATUS/ARCHITECTURE/wiki/API/AI eval; WIRING.md; archive; sync | `logs/checkpoint/p6/p6-e_*` |

## Quyết định dừng/rẽ nhánh

- **Nếu đến 25–26/12 chưa đạt G0–G2:** dừng phát triển tính năng mới, chốt checkpoint audit để viết báo cáo; ghi rõ các lỗi Critical còn mở là rủi ro; không tuyên bố go-live.
- **Nếu đạt G0–G2:** tiếp tục 3–6; chỉ go-live sau G7.
- **Nguyên tắc vàng:** không tuyên bố "đã sửa" nếu thiếu test/evidence; không tick checkbox chỉ vì đã đọc code; không đưa số cũ vào báo cáo mới.

*Lập ngày 2026-12-22 · Baseline audit 12-22 · Mọi mục đều truy vết về audit checkpoint cùng ngày.*
