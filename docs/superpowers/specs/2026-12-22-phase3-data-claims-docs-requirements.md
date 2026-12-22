# Yêu cầu Phase 3 — Dữ liệu, số liệu, tài liệu (G3)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 3 (P3-0.1 → P3-0.6) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) §3.2/3.3 · [Phase 2 delivery](2026-12-22-phase2-delivery.md).
> **Baseline:** root `5b5f104`, submodule `kiosk_rental@8cafa22`; backend 801 passed / 6968 assertions; AI 178 tests; Edge 148 tests (6 suite); Mobile 151; `PROJECT_FACTS.md` vẫn là bản 12-22 12:04 (dirty, 675/…).
> **Vai trò:** Tech Lead + góc nhìn Data/AI Evaluation + QA/Measured-Facts + Technical Writing + Architecture.
> **Trạng thái:** APPROVED để thực thi Phase 3.
> **Kết quả 2026-12-22:** **G3 ĐẠT (có residual)** — dataset canonical 0 cặp leak; holdout 93.50/93.62; facts 17:37:01 (801/6980, 151, 178, 148); governance PASS; harness All 5/5. Xem [delivery Phase 3](../reports/2026-12-22-phase3-delivery.md).

## 0. Vì sao Phase 3 là blocker báo cáo

Code đã qua G0–G2 nhưng **bằng chứng số liệu trong tài liệu không còn trung thực**: dataset có rò rỉ train–val/test
(nên các số val/day/night bị lạc quan), docs vẫn nêu ≥98–99.4% không có raw JSON, luận văn dùng số cũ
(609/119.692/668/5.239/148) trong khi facts 12-22 là 675/5.930/151/150/69 — và sau Phase 1/2 thì facts
đã tăng tiếp (801/178/148). `generate_report.ps1` còn bỏ sót holdout 47 ảnh, đếm dirty thiếu submodule,
LOC gộp test, cột Edge thiếu module mới. Phase 3 phải trả lời: **mỗi con số trong báo cáo đến từ đâu, đo khi nào, có tái lập được không?**

## 1. Phạm vi

**Trong phạm vi:** P3-0.1 → P3-0.6: dataset leak audit/rebuild + manifest, đánh giá lại & nguồn số AI, dọn claim cũ, đồng bộ số liệu/tài liệu, sửa `generate_report.ps1` + regenerate facts, cập nhật quy định/skill.
**Ngoài phạm vi:** Phase 4–7; không sửa logic backend/AI/edge ngoài lỗi tài liệu/QA; không huấn luyện lại model mới (multiseed raw JSON đã có — xác minh/tái chạy evaluation nếu khả thi).

## 2. Phân tích lỗ hổng hiện trạng (từ audit 12-22)

| ID | Lỗ hổng | Hướng sửa |
|---|---|---|
| D-01 | Dataset rò rỉ: cùng SHA train/test; 25 cặp train–val, 28 train–test, 8 val–test dHash≤6; day val 22/38 thuộc 9 nhóm train; night 29/29 val thuộc 3 nhóm train. | Rebuild split theo nhóm plate/source-vehicle; loại trùng SHA/dHash; audit script tái lập → 0 cặp chéo split. |
| D-02 | 3 ảnh `pos_` label rỗng; weather 201/258 ảnh chưa label vẫn trong `data.yaml`; holdout 47 ảnh bị bỏ khỏi kiểm kê facts (`hue_gate_night_eval 0`). | Loại/sửa; data.yaml chỉ ảnh có label; manifest ghi rõ frame-level + holdout 47. |
| D-03 | Claim cũ ≥98–99.4% còn trong nhiều docs; raw JSON 'Test 98.5%' không có; `training_metrics.json` ghi model `yolov8n.pt` (nghi vấn provenance); nguồn trung thực: holdout 93.50% mAP / recall 93.62% / 3-seed 87.80%±6.65. | Sửa mọi claim cũ; ghi nguồn + giới hạn; đối chiếu JSON; disclaimer. |
| D-04 | Docs lệch số: PROJECT_STATUS 609/4.581/148; TOAN_VAN 119.692/1.035/668/5.239/148; LUAN_VAN_CH3 668/5.239/91; KICH_BAN 609; docs 01–03 stale 158 ngày; docs/02 Laravel cũ; API contract thiếu endpoint; CH1/CH2 relay mâu thuẫn; Archify 2/15 sơ đồ thiếu trace; ARCHITECTURE thiếu endpoint, '52 ô' khi thực 99. | Đồng bộ theo facts mới; archive 01–03; fix API/contract/Laravel; thống nhất relay; fix Archify; cập nhật ARCHITECTURE. |
| D-05 | `generate_report.ps1`: dirty thiếu submodule; LOC gộp test/bench; controllers đếm cả base Controller; cột lệnh Edge 5 module cũ (nay 6); timestamp lấy đầu script; không cảnh báo skip; bỏ holdout; hue_gate_night_eval 0 gây hiểu nhầm. | Sửa script; regenerate `PROJECT_FACTS.md` bằng `-RunTests` (exit 0). |
| D-06 | Skill/quy định lỗi thời: QA map ghi 'night 0 ảnh'; mobile_app/AGENTS rule 4 poll `wallet-status` (phải `topup-orders`), rule 6; bxh-mobile-flutter refs 21 file/151 test; rules chép số cứng thay vì link facts. | Cập nhật theo hành vi hiện tại + link facts. |

## 3. Yêu cầu chức năng (FR)

### FR-P3-01 — Dataset không rò rỉ (P3-0.1)
- **FR-01.1:** Có script tái lập trong repo (ví dụ `scripts/ai_experiments/audit_dataset_leakage.py`) tính: SHA-256 file, dHash ảnh, group-id (plate/source-vehicle từ tên file/metadata) cho mọi split; xuất JSON/CSV + summary; exit 0 chỉ khi **0 cặp trùng chéo split** (SHA, dHash≤6, group-id).
- **FR-01.2:** Rebuild split theo group (plate/source-vehicle) — hoặc loại ảnh trùng/khử nhóm nếu không thể tái phân bổ — để sau sửa: 0 cặp trùng SHA/dHash/group giữa train–val/test (holdout vẫn tách riêng, zero-leakage).
- **FR-01.3:** Xử lý dữ liệu xấu: 3 ảnh `pos_` label rỗng (xoá khỏi split hoặc gán label — ghi rõ), weather ảnh chưa label không được trong `data.yaml`; ghi rõ counts.
- **FR-01.4:** `dataset_manifest.json` cập nhật: `available_in_repo`/đường dẫn đúng thực tế, counts frame-level cho day/night val, holdout 47 ảnh/47 label (17 xe) được kiểm kê; ghi `leakage_audit` (timestamp, script, kết quả 0 cặp).
- **FR-01.5:** Nếu rebuild split làm thay đổi val/day/night: ghi rõ ảnh hưởng (không tuyên bố số cũ là 'sạch'); holdout không đổi.

### FR-P3-02 — Số liệu AI trung thực (P3-0.2)
- **FR-02.1:** Chạy lại `evaluate.py` trên holdout 47 ảnh với `best_hue_gate.onnx` (và .pt nếu khả thi); lưu raw JSON + SHA weights; xác nhận holdout ~ mAP@0.5 **93.50%**, recall **93.62%**, precision 100% (17 xe) — khớp `AI_SERVICE_EVAL.md`; nếu khác phải ghi lại số thật.
- **FR-02.2:** Đối chiếu multiseed raw JSON (`runs/eval_multiseed/multiseed_summary.json`): 3 seed 42/123/2026, mean 87.80% ± 6.65 — ghi rõ cách tính; không bịa.
- **FR-02.3:** Làm rõ provenance `training_metrics.json` (model `yolov8n.pt` — không dùng làm số production); `AI_SERVICE_EVAL.md` là nguồn sự thật duy nhất cho số AI + giới hạn (holdout nhỏ, chưa mưa, chưa 24/7); cập nhật số test hiện tại (178) nếu còn 150/127.
- **FR-02.4:** `grep` claim cũ không còn trong docs hiện hành; mọi claim đều có nguồn JSON/SHA.

### FR-P3-03 — Dọn claim cũ (P3-0.3)
- **FR-03.1:** Rà toàn bộ docs hiện hành (luận văn, chương, kịch bản, báo cáo tuần, charter, QA hội đồng, plan tuần…) còn ≥98–99.4%, 'P98.6', 'Test 98.5%', 'mAP99.4', '100%' không nguồn → sửa theo holdout 93.50% mAP / 93.62% recall / 3-seed 87.80%±6.65 + disclaimer.
- **FR-03.2:** Docs lịch sử (audit checkpoint, delivery cũ, archive, scratch) được giữ nguyên hoặc ghi 'superseded'; không xoá bằng chứng lịch sử.
- **FR-03.3:** Thêm disclaimer giới hạn thực địa (chưa 200 lượt, chưa mưa, chưa cảm biến an toàn, chưa 24/7, chưa nối relay làn vào, không tuyên bố ≥98% thực địa).

### FR-P3-04 — Đồng bộ số liệu/tài liệu (P3-0.4)
- **FR-04.1:** `PROJECT_STATUS.md`, luận văn (TOAN_VAN + chương 3), kịch bản demo, README, QA hội đồng, báo cáo tuần… dùng số facts **mới nhất** (sau `generate_report -RunTests`: ~801 backend / 151 mobile / 178 AI / 148 Edge — lấy đúng từ facts, ghi HEAD + thời điểm + working tree). Không còn 609 / 119.692 / 668 / 5.239 / 148 (trong ngữ cảnh số cũ) ở docs hiện hành.
- **FR-04.2:** `docs/04_API_Contract.md` bổ sung endpoint mới (contract/service-fee/transport-contract/parking-availability/vetc/public… theo routes); `docs/02_Architecture_and_Stack.md` sửa Laravel 13; docs 01–03 stale → chuyển `docs/archive/` (hoặc ghi superseded rõ).
- **FR-04.3:** Thống nhất relay CH1/CH2 theo hiện trạng: LCUS-2 CH1=Mở, CH2=Đóng (cùng COM; làn RA); xử lý xung đột tài liệu cũ (CH1/CH2 đảo) — grep docs không còn mâu thuẫn.
- **FR-04.4:** Fix 2 Archify sơ đồ thiếu trace (`parking-dispatch-realtime-workflow`, `public-parking-availability-workflow` hoặc theo audit) → finalize/receipt/browser-check đầy đủ; `harness -Service Archify` PASS.
- **FR-04.5:** `ARCHITECTURE.md`: bổ sung endpoint mới, sửa '52 ô'→số thực (99), khớp routes thực.

### FR-P3-05 — Sửa generate_report.ps1 + regenerate facts (P3-0.5)
- **FR-05.1:** Đếm dirty **cả submodule** (root + `git -C kiosk_rental status --porcelain`) và ghi chi tiết; working tree sạch mới ghi 'clean'.
- **FR-05.2:** LOC tách **app vs test/benchmark**: bảng riêng (ví dụ Backend app/test/migrations; AI production/test/bench; Edge production/test; Mobile lib/test); tổng production và test rõ ràng.
- **FR-05.3:** Bỏ `Controller.php` base khỏi đếm Controllers; cột lệnh Edge đúng **6 module** hiện tại (gồm `test_edge_preflight_check`); timestamp lấy cuối script (end time).
- **FR-05.4:** Báo skip (nếu `skipped=N` → ghi rõ + warning, không khéo lờ); `hue_gate_night_eval 0` không còn gây hiểu nhầm; `hue_bus_station_field/yolo_plate_crop_night_holdout` 47 ảnh được kiểm kê; `dataset_manifest` khớp.
- **FR-05.5:** Chạy `powershell ./scripts/generate_report.ps1 -RunTests` exit 0; `PROJECT_FACTS.md` mới có timestamp/HEAD/working tree đo thật; số test khớp 801/151/178/148 (hoặc đo lại thực tế); `verify_governance.ps1` PASS (cập nhật stale check nếu cần).

### FR-P3-06 — Cập nhật skill/quy định (P3-0.6)
- **FR-06.1:** `bxh-qa-auditor` references: bỏ 'night 0 ảnh' lỗi thời; thay bằng holdout 47 ảnh/17 xe; cập nhật docs stale, counts theo facts; quy tắc `generate_report` mới (dirty submodule/LOC tách/6 suite).
- **FR-06.2:** `mobile_app/AGENTS.md`: rule 4 poll **topup-orders** (không wallet-status); rule 6 (server presets) cập nhật đúng hiện trạng; references mobile: 21 file? cập nhật số test 151/latest + link facts.
- **FR-06.3:** Các rules/skills không chép số cứng dễ cũ — dẫn link `docs/reports/PROJECT_FACTS.md` + ngày; ưu tiên facts làm nguồn.
- **FR-06.4:** `verify_governance.ps1` PASS sau cập nhật (kể cả link tương đối).

## 4. Ràng buộc & chất lượng

- Không viết tay số đo; mọi số lấy từ `PROJECT_FACTS.md` hoặc raw JSON (ghi mốc thời gian/HEAD/working tree).
- Không sửa tay `docs/reports/PROJECT_FACTS.md` — chỉ sinh từ script.
- Giữ tính lịch sử: không sửa audit checkpoint/archive cũ; ghi chú superseded khi cần.
- Không xoá dữ liệu gốc (datasets/raw) khi sửa leak — dùng copy/grouped; ghi rõ nguồn gốc.
- Không tuyên bố 'đạt ≥98% thực địa', '24/7', 'doanh nghiệp' khi chưa có; disclaimer bắt buộc.
- Docs/claims: `git diff --check`; link tương đối hợp lệ; `verify_governance.ps1` PASS; `harness_check.ps1 -Service All` PASS sau cùng.

## 5. Gate G3 — nghiệm thu

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Dataset không rò rỉ | Script kiểm SHA + dHash + group-id → **0 cặp trùng giữa split**; log |
| Số liệu trung thực | Log `evaluate.py` + SHA weights; bảng holdout/multiseed khớp raw JSON; grep claim cũ = 0 |
| Tài liệu đồng bộ | grep không còn 609 / 119.692 / 668 / 5.239 / 148 trong docs hiện hành; `verify_governance.ps1` PASS (cập nhật check mới) |
| Facts tái lập | `generate_report.ps1 -RunTests` exit 0; không còn 'hue_gate_night_eval 0'; holdout được kiểm kê |

## 6. Ma trận truy vết

| Plan | FR |
|---|---|
| P3-0.1 | FR-P3-01 |
| P3-0.2 | FR-P3-02 |
| P3-0.3 | FR-P3-03 |
| P3-0.4 | FR-P3-04 |
| P3-0.5 | FR-P3-05 |
| P3-0.6 | FR-P3-06 |
