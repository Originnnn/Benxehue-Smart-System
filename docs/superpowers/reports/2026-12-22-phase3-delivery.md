# Báo cáo hoàn thành Phase 3 — Dữ liệu, số liệu, tài liệu (G3)

**Ngày:** 2026-12-22 · **Người thực hiện:** root agent (Tech Lead) + 5 teammate (p3-data, p3-report, p3-thesis, p3-ops, p3-skills).
**Yêu cầu:** [2026-12-22-phase3-data-claims-docs-requirements.md](../specs/2026-12-22-phase3-data-claims-docs-requirements.md) · [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 3.
**Baseline vào phase:** root `5b5f104`, submodule `kiosk_rental@8cafa22`; backend 801 / 6968 assertions (snapshot Phase 2), AI 178, Edge 148 (6 suite), Mobile 151.
**Kết luận Gate G3:** **ĐẠT (có residual đã ghi rõ)** — dataset canonical 0 cặp trùng chéo split; holdout reeval 93.50% mAP / 93.62% recall khớp raw JSON + SHA; claim cũ 0 trong docs hiện hành; facts tái lập `-RunTests` exit 0; verify_governance PASS; harness All 5/5 PASS.

---

## 1. Tóm tắt điều hành

| Hạng mục | Kết quả |
|---|---|
| P3-0.1 Dataset leak | **XONG** — audit legacy FAIL (sha=1, dHash≤6 = 1.732 cặp, group = 7.838) → rebuild canonical: **0/0/0**, holdout cross 0; manifest schema v2; loại 3 pos label rỗng; weather 201 ảnh chưa label loại khỏi data.yaml |
| P3-0.2 Đánh giá thật | **XONG** — evaluate holdout ONNX 93.50/93.62/100 (47 ảnh/17 xe), SHA `9a0b63db…e598f5`; PT 89.50/89.36/100; multiseed 3 seed 87.80±6.65; verify script PASS; provenance rõ |
| P3-0.3 Dọn claim cũ | **XONG** — 12 file học thuật: old numbers 55→0, claim ≥98–99.4 thay bằng holdout + disclaimer; audit/archive giữ lịch sử |
| P3-0.4 Đồng bộ docs | **XONG** — số mới 1278 test / 801 / 151 / 178 / 148; API contract 236 route; Laravel 13; archive docs 01–03; relay CH1/CH2 thống nhất; Archify **15/15** trace |
| P3-0.5 generate_report + facts | **XONG** — `-RunTests` exit 0 (188s); facts 17:37:01; LOC tách 81.733 prod / 51.630 test / 7.054 bench; Controllers 46; Edge 6 module; holdout; skip 0; verify_governance PASS |
| P3-0.6 Skill/quy định | **XONG** — QA map holdout 47/17 xe, Edge 6, mobile 24 tệp/151 test, topup-orders poll, TLS pin mọi host, rules dẫn PROJECT_FACTS |

**Số đo chốt (PROJECT_FACTS 2026-12-22 17:37:01, HEAD `5b5f104`, working tree DIRTY 60: root 60/sub 0):** Backend **801 passed / 6980 assertions**; Mobile **151**; AI **178**; Edge **148** (6 module); tổng **1.278**; LOC thô **140.417** (production 81.733 / test 51.630 / benchmark 7.054); Controllers **46** (loại base Controller); test files Backend 105, Mobile 24; skipped **0**.

---

## 2. Chi tiết theo nhóm

### P3-0.1 — Dataset không rò rỉ
- Script mới: `scripts/ai_experiments/audit_dataset_leakage.py` (SHA-256, dHash 64-bit Hamming ≤6, group-id union-find theo plate/source-vehicle), `rebuild_leak_free_splits.py`, `build_phase3_manifest.py`; raw JSON/CSV ở `logs/checkpoint/p3/data_leakage_*`.
- Legacy (audit 2026-12-22): **FAIL** — sha=1, dHash≤6 = 1.732 cặp, group=7.838; lưu ý số 25/28/8 của audit cũ không tái lập được (không lưu script) → dùng định nghĩa tường minh mới, ghi trong audit JSON.
- Canonical sau rebuild: day `yolo_plate_crop_grouped` 136/15 (loại 3 ảnh pos label rỗng: `pos_v0_p005_f06456_0010`, `pos_v0_p013_f10464_0025`, `pos_v1_p016_f00760_0037`); night `..._night_grouped` 123/6 (val = 1 xe v2_truck75C); `vietnam_plates_grouped` 358/103/53; `hue_gate_weather_labeled` 57 train-only (201 ảnh chưa label bị loại khỏi data.yaml); holdout giữ **47 ảnh/47 label/17 xe**.
- **Kết quả audit canonical: sha=0, dHash≤6=0, group=0; holdout vs 4 dataset khác: 0 cặp → PASS (exit 0).** Legacy gốc giữ ở `legacy_datasets` trong manifest (không kiểm kê), không xoá dữ liệu gốc.
- `dataset_manifest.json` schema v2: canonical datasets, counts frame-level, leakage_audit `passed=true`, holdout, `legacy_datasets`.

### P3-0.2 — Số liệu AI trung thực
- Chạy lại `evaluate.py` trên holdout 47 ảnh: ONNX `best_hue_gate.onnx` (SHA 9a0b63db…e598f5) — Precision **100%**, Recall **93.62%**, mAP@0.5 **93.50%**, mAP@0.5:0.95 76.46% (17:31:24). PT — 100 / 89.36 / 89.50 / 71.38. Raw JSON: `scripts/ai_experiments/results/phase3/holdout_best_hue_gate_{onnx,pt}.json`.
- Multiseed (`runs/eval_multiseed/multiseed_summary.json`): ONNX holdout 93.50 / 89.41 / 80.50 → mean **87.80%**, std mẫu (ddof=1) **6.65%**; recall 87.94±6.50; precision 99.22±1.34; mAP50-95 70.22±7.32.
- `training_metrics.json` model = `ai_service/weights/yolov8n.pt` (base weights metadata — KHÔNG phải production; không dùng 98.63/99.69/99.43). `verify_ai_evidence_phase3.py` PASS.
- `docs/AI_SERVICE_EVAL.md` = nguồn sự thật duy nhất cho số AI; thêm §0 Phase 3, đánh dấu `night_val/day_val` cũ 91.11/96.39 là LEAKY không reportable; cập nhật 178 test.

### P3-0.3 — Dọn claim cũ
- Rà 12 file học thuật/charter/tuần: 55 old-number hits → **0**; claim ≥98–99.4 / P98.6 / 98.5% / 99.2% không nguồn → thay bằng holdout 93.50% mAP / 93.62% recall (47 ảnh/17 xe) + 3-seed 87.80±6.65 + **disclaimer** (mục tiêu ≥98–99.5% chưa đạt; chưa 200 lượt thực địa, chưa mưa, chưa 24/7, chưa nối relay làn vào).
- Các số cũ (bản chụp before trong `thesis_claim_scan_before.txt`, không nằm trong docs hiện hành) đã được thay bằng facts 17:37:01: **1.278 test** = 801 backend / 151 mobile / 178 AI / 148 Edge; **6.980 assertions**; **140.417 LOC**; 105 test files; 99 migrations, 39 Models, 35 Services, 236 route, 99 ô đỗ, 44 bảng; HEAD `5b5f104`; dirty 60.
- Audit checkpoint, delivery cũ, archive lịch sử giữ nguyên.

### P3-0.4 — Đồng bộ số liệu / tài liệu
- `PROJECT_STATUS.md`, `README.md`, `ARCHITECTURE.md`, `docs/04_API_Contract.md`, `docs/02_Architecture_and_Stack.md`, luận văn + chương 1–3, kịch bản, QA hội đồng, báo cáo tuần, charter… đồng bộ facts 17:37:01; `docs/04` bổ sung parking-availability, service-fees, transport-contracts, payment-exceptions, Smart Gate HMAC/nonce; `docs/02` Laravel 13 + Sanctum; `docs/01–03` archive kèm stub redirect; archive PROJECT_STATUS 12-19.
- CH1/CH2 relay: 8 file (DEPLOYMENT_PLAN, guide làn vào/remote relay, wiki README/tổng quan/barrier/edge relay/RFID bridge) thống nhất **LCUS-2 COM13, CH1 = mở làn RA, CH2 = đóng làn RA**; làn VÀO không nối relay; guide làn vào có banner “KỊCH BẢN CŨ — CHƯA TRIỂN KHAI”.
- Archify: **15/15 trace PASS** — re-finalize `master-system-blueprint` (candidate hash khớp receipt) + `parking-dispatch-realtime-workflow` (bổ sung 3 sidecar ở docs/architecture); validate/deliver/check/browser-check pass, diagnostics 0. `ARCHITECTURE.md`: 99 ô đỗ, 236 route, endpoint mới, mục 9 Phase 1–2.

### P3-0.5 — generate_report.ps1 + facts
- Sửa: dirty đếm **root + submodule** tracked/untracked; LOC tách production/test/benchmark; Controllers bỏ base `Controller.php` → 46; Edge cột 6 module (thêm `test_edge_preflight_check`); timestamp lấy **cuối script**; cảnh báo skipped; kiểm kê holdout 47 ảnh/47 label/17 xe; `hue_gate_night_eval` ghi rõ non-YOLO (video/JSON) không còn “0 ảnh” gây hiểu nhầm; dataset inventory đọc manifest.
- `powershell ./scripts/generate_report.ps1 -RunTests` → **exit 0** (17:33:53→17:37:01, 188s), `PROJECT_FACTS.md` mới 12.621 bytes; `verify_governance.ps1` thêm block [3b] stale check 19 docs hiện hành + 13 check hồi quy facts/script → **PASS** (old HEAD docs 32 hit; docs hiện hành 0 hit). **Lưu ý:** không cấm bare `148` vì Edge hiện = 148 test hợp lệ; chỉ cấm ngữ cảnh cũ của Mobile trước đây (check [3b] đã refine tránh false-positive `Mobile 151 … Edge 148`).
- Assertion count dao động giữa lần chạy (6968→6980); facts 17:37:01 là snapshot chính thức (dirty 60 tại thời điểm đo).

### P3-0.6 — Skill/quy định
- `bxh-qa-auditor` (SKILL + 2 refs): bỏ “night 0 ảnh” → holdout 47 ảnh/17 xe; Edge 6 module; docs facts mới; `bxh-mobile-flutter` (SKILL + 2 refs): 24 file/151 test, topup-orders poll 2,5s, TLS pin mọi host, endpoint map 42, bỏ claim cũ; `mobile_app/AGENTS.md` rule 4 + rule 6; `AGENTS.md` + `ai_service/AGENTS.md`: mục tiêu ≥98–99.5% ghi rõ là mục tiêu chưa đạt + link facts; `scripts/AGENTS.md`, `.agents/README.md` link facts.

---

## 3. Bằng chứng kiểm chứng

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Dataset leak | PASS 0 cặp | `data_leakage_after.log`, `data_leakage_audit_after.json`, `data_leakage_pairs_after.csv` (0 dòng) |
| Dataset legacy | FAIL đúng trước sửa | `data_leakage_before.log` (sha 1, dHash 1732, group 7838), `..._before.json/csv` |
| Holdout reeval | ONNX 93.50 / 93.62 / 100 | `data_eval_holdout_onnx.log`, `..._pt.log`, `scripts/ai_experiments/results/phase3/*.json` |
| Multiseed | 87.80 ± 6.65 | `data_verify_ai_evidence.log`, `evidence_summary.json` |
| Old claims | 55 → 0 | `thesis_claim_scan_before.txt` → `thesis_claim_scan_after.txt`; verify_governance `[3b]` PASS |
| Governance | PASS exit 0 | `final_governance.log`, `report_governance_green.log` |
| Facts tái lập | exit 0, facts mới | `report_facts_run1.md`, `report_run1.log`, `docs/reports/PROJECT_FACTS.md` |
| Harness All | exit 0, 5/5 PASS | `p3-ops_harness_all_final.log` (17:44:59) |
| Archify | 15/15 trace | `p3-ops_archify_trace.log` |
| diff-check | exit 0 | repo-wide |

---

## 4. Quyết định & residual

- **Không huấn luyện lại model / không đổi số holdout 93.50/93.62/100 & 3-seed 87.80±6.65.** Chỉ đánh giá lại holdout với weights production hiện hữu (raw JSON + SHA).
- Số val cũ day 91.11 / night 96.39 **không còn reportable** (split cũ rò rỉ); grouped val quá nhỏ (day 15 ảnh; night 6 ảnh/1 xe) và model đã thấy dữ liệu qua nightboost → **chỉ holdout 47 ảnh/17 xe là độc lập**; không dùng grouped val thay holdout.
- Dataset grouped ngoài repo (`yolo_merged_gate_grouped*`) chưa audit lại được vì không có trên đĩa (ghi residual).
- Số dHash cũ 25/28/8 không tái lập (audit cũ không lưu script) — thay bằng audit tường minh mới; các số mới có thể lớn hơn do định nghĩa rộng hơn (union-find group + dHash 64-bit).
- Facts snapshot 17:37:01 có working tree DIRTY 60 (trước khi thesis/ops hoàn tất các sửa cuối). Không regenerate lại để tránh assertion đổi lần nữa; ghi rõ số liệu đại diện trạng thái 17:37:01, không phải commit HEAD. Assertion count có thể dao động 6968↔6980 (cùng 801 tests).
- Chưa regenerate DOCX/PDF từ markdown sau khi sửa thesis (chỉ sửa Markdown nguồn).
- Archify: chỉ 2 sơ đồ lỗi được re-finalize; các sơ đồ khác giữ nguyên 13/15 đã PASS.
- Phase 3 không có reviewer độc lập riêng; đã có verify_governance + harness + cross-check của 5 teammate.

## 5. Đối chiếu Gate G3

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Dataset không rò rỉ | PASS | `audit_dataset_leakage.py` canonical 0/0/0; holdout cross 0 |
| Số liệu trung thực | PASS | evaluate holdout raw JSON + SHA; multiseed; claim cũ 0 |
| Tài liệu đồng bộ | PASS | verify_governance PASS; grep old numbers 0 trong docs hiện hành |
| Facts tái lập | PASS | generate_report -RunTests exit 0; holdout kiểm kê; hết hiểu nhầm night_eval (ghi rõ non-YOLO: 6 tệp video/JSON) |

## 6. Bước tiếp theo

- G3 đạt → được phép sang **Phase 4 (Mobile — P1)**.
- Residual cần xử lý ở phase sau: dataset grouped ngoài repo chưa audit; thay DOCX/PDF luận văn từ nguồn Markdown; thêm review độc lập; dọn nốt tài liệu lịch sử nếu muốn (không bắt buộc).
