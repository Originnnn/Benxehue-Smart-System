# PROJECT STATUS — HIỆN TRẠNG THẬT DỰ ÁN `Kiosk_Rental_System`

> **Cập nhật gần nhất: 2026-12-22 — sau Phase 0–4 remediation và sau Phase 5 (UI/UX & accessibility) — G5 ĐẠT.**
> **Baseline máy sinh:** [docs/reports/PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) lúc **2026-12-22 17:37:01**, repo gốc `main` @ `5b5f104`, submodule `kiosk_rental@8cafa22`, **working tree DIRTY** (60 mục — root 60: 50 tracked + 10 untracked; submodule 0 — còn thay đổi Phase 3 chưa commit). Số đo đại diện trạng thái working tree đó, **không** phải riêng commit HEAD.
> **Số đo hiện hành (trích từ PROJECT_FACTS):** Backend **801 passed / 6980 assertions** · Mobile **151** · AI **178** · Edge **148** (6 suite) · `dart analyze` 0 issue · unified harness **5/5 PASS** · Archify **15/15** sơ đồ đủ trace.
> **Gate:** G0 **ĐẠT** · G1 **ĐẠT** · G2 **ĐẠT** · G3 (Phase 3) **ĐẠT** · G4 (Phase 4 Mobile) **ĐẠT** · G5 (Phase 5 UI/UX & a11y) **ĐẠT** — xem [master plan](docs/superpowers/plans/2026-12-22-remediation-master-plan.md), [yêu cầu Phase 3](docs/superpowers/specs/2026-12-22-phase3-data-claims-docs-requirements.md), [yêu cầu Phase 4](docs/superpowers/specs/2026-12-22-phase4-mobile-requirements.md), [yêu cầu Phase 5](docs/superpowers/specs/2026-12-22-phase5-ui-accessibility-requirements.md). Phase 6–7 chưa thực hiện.
> **Nguồn số hiện hành DUY NHẤT:** [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) (máy sinh — không sửa tay). Tài liệu này chỉ phân tích, không thay thế facts.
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
| Phase 6–7 | G6–G7 | **Chưa thực hiện** (QA/CI, nghiệm thu thực địa) | master plan |

## 2. Số liệu đo hiện hành

> Trích từ [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) lúc **2026-12-22 17:37:01**; HEAD `5b5f104` (submodule `8cafa22`); working tree DIRTY (60 mục — root 60, submodule 0). Khi working tree dirty, số liệu chỉ đại diện trạng thái đo — không ghi “khớp commit HEAD”. Sinh lại bằng `powershell ./scripts/generate_report.ps1 -RunTests`.

| Hạng mục | Kết quả đo |
| :--- | :--- |
| Backend (PHPUnit) | **801 passed / 6980 assertions**, exit 0, không skip mới |
| Mobile (flutter test) | **151 passed**; `dart analyze` 0 issue |
| AI Vision (unittest) | **178 tests OK** |
| Edge IoT (unittest) | **148 tests OK** — 6 suite |
| Unified harness | exit 0 — **5/5 PASS** (Backend, Mobile, AI, Edge 6 suite, Archify) |
| Archify | **15/15** sơ đồ đủ trace (candidate ↔ finalize ↔ delivery ↔ browser-check) |

Chi tiết LOC (tách production/test), số bảng/migration, metrics AI, độ tươi tài liệu… xem trực tiếp trong [PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) — không chép lại số dễ cũ vào đây.

### 2.1 Số liệu AI trung thực (một nguồn: [AI_SERVICE_EVAL.md](docs/AI_SERVICE_EVAL.md))
- Holdout đêm độc lập **47 ảnh / 17 xe**: mAP@0.5 **93.50%**, recall **93.62%**, precision **100%** (`best_hue_gate.onnx`).
- Multiseed 3 seed (42/123/2026): **87.80% ± 6.65** (cách tính trong `runs/eval_multiseed/multiseed_summary.json` + AI_SERVICE_EVAL).
- **Không tuyên bố ≥98% thực địa**, không tuyên bố 24/7: chưa có 200 lượt thực địa, chưa có clip mưa, chưa có cảm biến an toàn, chưa nối relay làn vào. `training_metrics.json` (model `yolov8n.pt`) chỉ là provenance base model — không dùng làm số production.

## 3. Kết quả chính Phase 0–2 (2026-12-22)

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

## 4. Hiện trạng kỹ thuật & cấu hình quan trọng

- **Kiến trúc & endpoint:** [ARCHITECTURE.md](ARCHITECTURE.md) · [docs/04_API_Contract.md](docs/04_API_Contract.md) (cập nhật 22/12, 236 route) · [docs/architecture/](docs/architecture/) (15 sơ đồ Archify).
- **Relay LCUS-2 (hiện trạng thống nhất):** chung **COM13**; **CH1 = MỞ làn RA**, **CH2 = ĐÓNG làn RA**; xung 0.5s; chỉ làn RA (`enabled_gate_types=out`); làn VÀO không tới relay. `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` (chặn close/lock), auto-close **mặc định TẮT**.
- **RFID:** Hopeland S130L TCP/IP `192.168.1.116:9090` (làn VÀO) đã nghiệm thu trên bàn 6/6 ĐẠT; **chưa lắp thực địa**; đầu đọc làn RA chưa xác nhận. Chi tiết: [docs/nghiem_thu_rfid/s130l.md](docs/nghiem_thu_rfid/s130l.md).
- **Số ô đỗ:** **99** (`ParkingSlotSeeder`: 01–52 PARK-*; 53–69 DRIVER-*; 70–93 WAIT-*; 94–99 bổ sung theo lịch Excel) — không còn “52 ô”.
- **Cờ an toàn mặc định:** `GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_ALLOW_AUTODETECT=0`, `RELAY_ALLOW_UNAUTHENTICATED=0`, `RELAY_ALLOWED_GATE_TYPES=out`, `ALPR_ALLOW_MOCK=0`, `GATE_DEVICE_ALLOW_STATIC_KEY=false` (production).
- **Backup/ops:** lịch `kiosk:daily-audit`, `kiosk:reconcile-data`, `parking:reconcile-slots`, `kiosk:expire-topup-orders`, `kiosk:cleanup-snapshots` (`routes/console.php`).

## 5. Giới hạn, residual & tuyên bố trung thực

- **Chưa go-live thực địa:** chưa đo 200 lượt xe, chưa có thử nghiệm mưa/ban đêm trên bộ dữ liệu sạch sau rebuild, chưa có cảm biến an toàn (radar/loop/E-stop), chưa 24/7, chưa nối relay làn VÀO; `benxehue.cloud` mới là bản chạy thử local.
- **Single-site only:** guard 403 nếu khai báo site lạ, không cô lập dữ liệu đa bến.
- **Residual Phase 1:** partial schedule vẫn cảnh báo overdue; notification “upcoming” có thể lặp mỗi lần chạy; IPN 2 violation giữ HTTP 200 + `action=idempotent_duplicate` để tương thích cũ.
- **Residual Phase 2:** `RfidEventProcessor` chưa có stale-TTL guard; preflight/relay thực địa cần hardware thật (mới mock/dry-run + timeout thật); chưa có reviewer độc lập riêng cho Phase 2.
- **AI:** số holdout/multiseed ở mục 2.1; không dùng số val trong train-run (đã rò rỉ trước rebuild) làm generalization; xem disclaimer trong [AI_SERVICE_EVAL.md](docs/AI_SERVICE_EVAL.md).
- **Tài liệu:** `docs/01–03` đã archive (chỉ còn stub) — xem [docs/archive/README.md](docs/archive/README.md); audit checkpoint/delivery cũ giữ nguyên lịch sử, không phải số hiện hành.

## 6. Việc tiếp theo (Phase 3 → 4–7)
1. **Hoàn tất G3:** facts mới + `verify_governance.ps1` PASS + `harness_check.ps1 -Service All` PASS sau lần sửa cuối (log `logs/checkpoint/p3/`).
2. **Phase 4 Mobile:** FCM detach bền vững, offline decrypt fail-closed, notification allowlist, ParkingSessionDetail state thật, offline violation `fine_amount` nullable, auto-sync backoff…
3. **Phase 5 UI/UX & accessibility**, **Phase 6 QA/CI/deploy**, **Phase 7 nghiệm thu thực địa & chốt báo cáo** — theo [master plan](docs/superpowers/plans/2026-12-22-remediation-master-plan.md).

## 7. Tài liệu tham chiếu
- [ARCHITECTURE.md](ARCHITECTURE.md) — kiến trúc hiện hành (nguồn chính, cập nhật 22/12).
- [docs/04_API_Contract.md](docs/04_API_Contract.md) — hợp đồng API hiện hành (236 route).
- [docs/reports/PROJECT_FACTS.md](docs/reports/PROJECT_FACTS.md) — số đo máy sinh (duy nhất).
- [docs/wiki/README.md](docs/wiki/README.md) — wiki bám code theo thành phần.
- [docs/architecture/](docs/architecture/) · [.archify/](.archify/) — sơ đồ Archify + candidate + receipt.
- Báo cáo: [Phase 0](docs/superpowers/reports/2026-12-22-phase0-delivery.md) · [Phase 1](docs/superpowers/reports/2026-12-22-phase1-delivery.md) · [Phase 2](docs/superpowers/reports/2026-12-22-phase2-delivery.md) · [audit checkpoint 12-22](docs/superpowers/reports/2026-12-22-full-project-audit-checkpoint.md) (lịch sử).
- Lịch sử: [PROJECT_STATUS bản 2026-12-19](docs/archive/PROJECT_STATUS_2026-12-19.md) · [archive docs 01–03](docs/archive/README.md).
