# Báo cáo gói báo cáo — Hardening luận văn/slide/demo, đối chiếu doanh nghiệp, truy vết & Q&A

**Ngày:** 2026-12-19  
**Trạng thái:** **GIAI ĐOẠN 3 — HOÀN TẤT (đồng bộ baseline sau independent review; R1–R7; trừ bản in/backup vận hành là việc chủ dự án)**  
**Phạm vi:** R1–R7 theo `docs/superpowers/plans/archive/2026-12-19-report-hardening.md`; đối chiếu `docs/superpowers/specs/2026-12-19-hardening-program-design.md` và `docs/superpowers/plans/archive/2026-12-19-master-roadmap.md`  
**Người soạn:** report-docs (nhóm báo cáo)  
**Phase 3:** baseline hậu review — C-1/I-1/I-2/I-3 đã sửa; xem mục 3A.  
**Mốc số liệu chốt:** **đo lúc 2026-12-19 18:03:27, HEAD `5d5fda9`, working tree còn thay đổi chưa commit**; nguồn máy sinh `docs/reports/PROJECT_FACTS.md` (không sửa tay).

> **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra). Chưa cần hỗ trợ bến khác/đa bến trong đợt này; P3 (`sites`/`lanes`/`site_id`, 4 làn/2 bến) chỉ là thiết kế tương lai, **TARGET ONLY – NOT IMPLEMENTED**.

| Bộ test | Kết quả chốt | Nguồn / log |
| :--- | :--- | :--- |
| Backend (PHPUnit) | **609 passed / 4.581 assertions** (45,82 giây) | `docs/reports/PROJECT_FACTS.md`; `logs/final/backend-after-review-fixes.log` |
| Mobile (Flutter) | **148 tests passed** (00:21) | `docs/reports/PROJECT_FACTS.md`; `logs/final/harness-all-final.log` |
| AI Service (unittest) | **Ran 150 tests in 56.101s — OK** | `docs/reports/PROJECT_FACTS.md`; `logs/p1-edge/ai-full-green.log` |
| Unified harness | **PASS toàn bộ** (Backend / Mobile Analyze / Mobile Tests / AI / Edge RFID) | `logs/final/harness-all-final.log` |
| Harness Archify | **PASS** | `logs/final/harness-archify-final.log` |

> **Tóm tắt 1 câu:** Đã điền số chốt hậu review (**Backend 609 passed / 4.581 assertions; Mobile 148; AI 150; P2 22 test / 335 assertions**) vào luận văn/chương/KICH_BAN/báo cáo; cập nhật ma trận truy vết bằng log thật (P0/P1/P2/P3, harness, Archify); **sửa slide PPTX** khỏi các claim cũ (2.850 ảnh, 250 epochs, 287/54/24 test, 99.43%, 120.4/542.8 ms, 99.9%, 06 làn, 100%/tuyệt đối/“thấu chi an toàn”); ghi nhận **independent review C-1/I-1/I-2/I-3 đã sửa + test mới**; giữ nguyên thông điệp **nguyên mẫu nghiên cứu – chưa thực địa – chưa đạt ≥98%/1.000 lượt**.

---

## 1. Tóm tắt điều hành

1. **R1 — baseline cuối đã chốt (sau independent review):** Backend **609 passed / 4.581 assertions** (45,82 giây), Mobile **148 tests passed** (00:21), AI **Ran 150 tests in 56.101s — OK**, đo lúc **2026-12-19 18:03:27**, HEAD `5d5fda9`, working tree chưa commit; `PROJECT_FACTS.md` được máy sinh lại (không sửa tay). Trước review: 605/4.535, P2 18/289.
2. **R2 — claim vượt bằng chứng:** đã hạ về mục tiêu thiết kế/kết quả đo thật; giữ phân biệt **val train-run 99.20% (không phải generalization)** với **holdout đêm 47 ảnh/17 xe: mAP@0.5 93.50%, recall 93.62%**, 3-seed **87.80% ± 6.65**; chưa có tập mưa; chưa đạt ≥98%; chưa 1.000 lượt/bến.
3. **R3 — đối chiếu doanh nghiệp:** Bảng 3.13 (9 hạng mục) đã cập nhật **P2 đã triển khai phần mềm API-only + 22 test** (dữ liệu mẫu mô phỏng, chưa UI Blade, chưa thực địa) và **P3 design-only**; câu chốt giữ nguyên.
4. **R4 — ma trận truy vết:** đã bỏ toàn bộ `⏳`; mỗi dòng có log/test thật hoặc ghi rõ “chưa có bằng chứng”; P0/P1/P2/P3 có log riêng; harness + Archify được dẫn.
5. **R5 — số liệu & thuật ngữ:** đã điền hết ô chờ số; không còn mâu thuẫn trạng thái P2; thuật ngữ “phí dịch vụ xe ra vào bến (đã gồm VAT)”, “phiên ra vào”, `service_fee_status`, `mismatch`, `manual review`; mô hình 4 block giờ chỉ còn ghi chú lịch sử.
6. **R6 — Q&A/demo/slide:** `QA_HOI_DONG_VA_DEMO_2026-12-19.md` + `KICH_BAN_DEMO…md` đã cập nhật số chốt; **PPTX đã sửa** (118 thay thế + 2 chỉnh slide 9 + thay hình slide 17 bằng bảng số chốt + 5 footnote; 25 slide giữ nguyên; mở lại + render kiểm tra); Phase 3 đồng bộ tiếp 609/4.581, 22/335, 18:03:27.
7. **R7 — kiểm tra cuối:** đối chiếu 3 nguồn (luận văn – slide – facts) hoàn tất; **independent review của final-reviewer** (1 Critical + 3 Important) đã được Lead sửa + test hồi quy (mục 3A); harness all + Archify PASS; backup kỹ thuật bản gốc có tại `logs/report/report-docs-baseline/`; **bản in/ẩn file/demo tại máy bảo vệ là việc chủ dự án — chưa thực hiện**.

---

## 2. Baseline trước / sau

### 2.1. Trước thay đổi (mốc do Lead cung cấp — **chưa phải số cuối**)

| Hạng mục | Giá trị | Ghi chú |
| :--- | :--- | :--- |
| Backend | **567 passed / 4.000 assertions** | baseline TRƯỚC thay đổi (19/12, Lead cung cấp) — không dùng trong luận văn |
| AI Service | **142 OK** | baseline TRƯỚC thay đổi (`logs/p1-edge/SUMMARY.md` ghi 142 → 150) |
| Mobile | chưa có số | — |
| `PROJECT_FACTS.md` | sinh 2026-12-11 20:06:43, HEAD `d312bf7` | mốc cũ, đã thay |

### 2.2. Sau baseline (chốt)

| Hạng mục | Số cuối | Log / nguồn |
| :--- | :--- | :--- |
| Backend (PHPUnit) | **609 passed / 4.581 assertions**, 45,82 giây, 0 fail | `docs/reports/PROJECT_FACTS.md` (2026-12-19 18:03:27); `logs/final/backend-after-review-fixes.log`; harness `logs/final/harness-all-final.log` |
| Mobile (Flutter) | **148 tests passed** (00:21) | `docs/reports/PROJECT_FACTS.md`; `logs/final/harness-all-final.log` |
| AI Service (unittest) | **Ran 150 tests in 56.101s — OK** | `docs/reports/PROJECT_FACTS.md`; `logs/p1-edge/ai-full-green.log` |
| Edge RFID regression | **26 tests OK** (http_relay + dead-letter CLI) | `logs/p1-edge/edge-cli-regression.log` |
| Harness All | **PASS** — Backend, Mobile Analyze (0 issue), Mobile Tests, AI Service, Edge RFID | `logs/final/harness-all-final.log` |
| Harness Archify | **PASS** | `logs/final/harness-archify-final.log` |
| `PROJECT_FACTS.md` | sinh **2026-12-19 18:03:27**, HEAD `5d5fda9`, nhánh `main`, 50 commit, 641 file tracked | `docs/reports/PROJECT_FACTS.md` |
| Working tree | **có thay đổi chưa commit** | `git status` — không commit theo quy định |

**Mốc cũ → mới:** Backend +42 test / +581 assertions so với baseline trước thay đổi (567/4.000 → 609/4.581); AI +8 test (142 → 150); Mobile 148; P2 **+22 test / +335 assertions** (so với trước review 18/289: **+4 test / +46 assertions**); full backend 609.

---

## 3. Phạm vi P0–P3 (trạng thái cuối)

| Đợt | Nội dung | Trạng thái cuối | Bằng chứng / log | Giới hạn |
| :--- | :--- | :--- | :--- | :--- |
| **P0** | Nhất quán phí–trạng thái cổng: admin override dùng `ServiceFeeCalculator` + snapshot; chặn `contract_manual`/`error` tự mở; `mismatch` → manual review | **HOÀN THÀNH (phần mềm)** | `ServiceFeeStateConsistencyTest` **14 test / 156 assertions** — `logs/p0/16-green-guard-exit-time.txt`; 9 file liên quan 131 passed/996 assertions (`logs/p0/04-related-suite.txt`); báo cáo `logs/p0/P0_REPORT.md` | Chưa thực địa; test phần mềm |
| **P1** | Whitelist snapshot + TTL 24h fail-closed; `gate_payment_exceptions` (trả thừa/thu trùng, không tự hoàn); CLI dead-letter không auto replay | **HOÀN THÀNH (phần mềm)** | Backend: `GatePaymentExceptionTest` **6 test / 90 assertions** (`logs/p1-backend/04-green-filter.log`, báo cáo `logs/p1-backend/REPORT.md`); Edge: AI **150 tests OK** (`logs/p1-edge/ai-full-green.log`), dead-letter **13 test OK** (`logs/p1-edge/task2-green.log`), báo cáo `logs/p1-edge/SUMMARY.md`; Archify `docs/architecture/p1-payment-exception-workflow.html` | Chưa thực địa; hoàn tiền thủ công; chưa diễn tập mất mạng thực địa |
| **P2** | Hợp đồng vận tải định kỳ: 4 bảng `transport_contracts`, `transport_contract_vehicles`, `transport_contract_periods`, `transport_contract_payments`; snapshot 2 cột trên `vehicle_entries_exits`; `TransportContractService`; `contract_covered`/`contract_manual`; 11 route `/api/v1/admin/transport-contracts`; IPN contract (có/không `S<id>`) → 409 + exception đối soát | **HOÀN THÀNH (phần mềm) — API-only** (đã sửa C-1/I-1/I-2/I-3) | **22 test / 335 assertions** (gồm 4 test review-fix + plate-only IPN) — `logs/p2/15-transport-after-review-fixes.log`; full backend **609 passed / 4581 assertions** — `logs/final/backend-after-review-fixes.log`; route `logs/p2/11-routes.log`; báo cáo `logs/p2/REPORT.md`; Archify `docs/architecture/p2-transport-contract-erd.html` + `p2-transport-contract-workflow.html` | **API-only — chưa có UI Blade quản trị**; dữ liệu mẫu mô phỏng, chưa có hợp đồng thật; thanh toán kỳ thủ công; `per_trip` luôn chờ trực ban; **chưa thực địa**; hoàn tiền thủ công |
| **P3** | Đa làn/đa bến & an toàn barie — **design-only** | **HOÀN THÀNH ở mức thiết kế (TARGET ONLY – NOT IMPLEMENTED)** | `docs/architecture/p3-multisite-target-design.md`, `p3-hardware-safety-design.md`, `p3-hardcoded-single-site-inventory.md`; `docs/ADR/ADR-2026-12-19-multisite-safety.md`; Archify `p3-multisite-target-erd.html`, `p3-two-site-dataflow.html` | Không sửa schema, không chạm phần cứng; **chưa đạt tiêu chí an toàn doanh nghiệp** |

**Archify (do task-8/Lead xác nhận):** P1 workflow PASS 4 gate (5 lane/11 node/11 edge, provenance current); P2 ERD + workflow PASS 4 gate; P3 ERD + dataflow đã có. **Ghi chú trung thực:** các artifact được kiểm bằng gate kỹ thuật; **chưa có perceptual review/screenshot thủ công** trong đợt báo cáo này.

---

## 3A. Independent review & remediation (Phase 3)

**Review độc lập:** do **final-reviewer** thực hiện (read-only; chỉ ghi `logs/final/*`), thời điểm 2026-12-19 ~18:05; biên bản `logs/final/review.md`. Kết quả: **01 Critical (C-1) + 03 Important (I-1, I-2, I-3)**; probe của reviewer (`logs/final/ReviewProbeTest.php`, `logs/final/review-probe.log`, 4/4 pass) chứng minh hành vi lỗi trước sửa; test hiện có khi đó không phủ 4 finding. Lead đã sửa code + thêm test; baseline mới `PROJECT_FACTS.md` 18:03:27. Remediation: `logs/final/review-remediation.md` (đã có; đã đối chiếu với test/log).

| Mã | Finding (trước sửa) | Remediation (sau sửa) | Test mới / log |
| :--- | :--- | :--- | :--- |
| **C-1 (Critical)** | 3 processor (`CameraEventProcessor`, `RfidEventProcessor`, `OfflineGateSyncService`) gọi `applyQuoteToSession($session, $vehicle)` không truyền `exit_time`/`eventTime` → coverage hợp đồng & biểu giá xét theo **ngày xử lý** (`now()`), không theo **ngày xe ra**. Event trễ/offline qua biên kỳ có thể được xếp `contract_covered` theo kỳ khác (rò tiền) hoặc `contract_manual` oan. | 3 processor truyền `exit_time`/`eventTime` vào `applyQuoteToSession` → coverage/biểu giá xét **ngày xe ra**. | `TransportContractIntegrationTest::test_delayed_camera_exit_uses_exit_event_time_not_processing_time_for_coverage`: HĐ 01–02/2027 (kỳ 01 đã trả, kỳ 02 chưa trả), event_time `2027-01-31 23:59:58`, xử lý `2027-02-01 00:00:05` → `contract_covered` theo **kỳ tháng 1** (không dùng kỳ 2), `exempted`, không trừ ví/không QR; `test_offline_sync_paid_contract_marks_contract_covered_without_wallet` + test biên liên quan; **22 test / 335 assertions** (`logs/p2/15-transport-after-review-fixes.log`); full backend **609 / 4.581** (`logs/final/backend-after-review-fixes.log`). |
| **I-1 (Important)** | `confirmPayment` chặn 422 mọi phiên `contract_covered` còn `pending` nhưng **vẫn commit** `exit_time` + audit; phiên covered + mismatch không còn đường staff `confirm` sau đối chiếu. | `confirmPayment` với `contract_covered` (**không mismatch**) trả **422 trước khi ghi** `exit_time`/audit (không side effect); **mismatch + `contract_covered`** được staff `confirm` cash sau đối chiếu (fee 0) và mở barie có audit. | `test_admin_override_on_covered_contract_returns_422_without_side_effects` (DB không đổi, 0 audit, không barrier); `test_staff_can_confirm_covered_session_with_mismatch_after_manual_review` (200, paid/cash, barrier open, audit `payment_confirm`). |
| **I-2 (Important)** | `GateMonitorService::correctSessionPlate()` ghi lại trạng thái phí nhưng **bỏ snapshot** `transport_contract_id`/`transport_contract_period_id` → mất căn cứ hợp đồng, undercount báo cáo. | Ghi đủ **2 cột snapshot** hợp đồng/kỳ khi sửa biển số. | `test_correct_plate_preserves_contract_snapshot` (`contract_covered`, đủ `transport_contract_id` + `transport_contract_period_id`). |
| **I-3 (Important)** | IPN ngân hàng **chỉ có biển số** (không `S<id>`) cho phiên contract (`contract_manual`/`contract_covered`/`error`/`exempted`) trả **404**, không tạo exception → mất dấu đối soát. | Tìm được phiên contract/exempt kể cả khi thiếu `S<id>` → trả **409 `contract_requires_manual_review`** (cho cả content có và không `S<id>`); khi chỉ có biển số → ghi **`GatePaymentException` `overpayment`** với `expected_amount=0`, `received_amount` = số tiền nhận, `status=open` để đối soát; thêm guard `payment_status=exempted` → 409 `session_already_exempted`; **không auto-credit / không mở barie**; hoàn tiền vẫn **thủ công**. | `test_camera_exit_paid_contract_marks_contract_covered_and_opens_without_wallet` (content `BXH <plate>` cho phiên `exempted` → 409 + exception expected 0, không barrier); `test_camera_exit_unpaid_contract_stays_pending_and_hides_qr` (phiên `contract_manual` → 409 + exception, vẫn pending, không barrier). |

**Tác động số liệu:** P2 **18 → 22 test** (289 → 335 assertions); full backend **605 → 609 passed** (4.535 → 4.581 assertions); Mobile 148 (00:21), AI 150 (56.101s); `PROJECT_FACTS.md` sinh lại **18:03:27**, HEAD `5d5fda9`, working tree chưa commit. **Không thay đổi phạm vi/giới hạn:** chưa thực địa, API-only, chưa UI Blade, chưa ≥98%/1.000 lượt; hoàn tiền thủ công.

**File bằng chứng (đã có, đã đối chiếu):** `logs/final/review.md` (review gốc, final-reviewer); `logs/final/review-remediation.md` (remediation của Lead, C-1/I-1/I-2/I-3 + Minor deferred); `logs/final/harness-all-final.log` (**PASS** — Backend, Mobile Analyze, Mobile Tests, AI, Edge RFID; exit 0); `logs/final/harness-archify-final.log` (**PASS**; exit 0); `logs/final/backend-after-review-fixes.log` (609 passed / 4581 assertions, 45.82s); `logs/p2/15-transport-after-review-fixes.log` (22 passed / 335 assertions).

---

## 4. Bảng đối chiếu định hướng doanh nghiệp (bản rút gọn — bản đầy đủ: luận văn mục 3.7 / Bảng 3.13)

| Hạng mục | Đã chứng minh trong đồ án | Có nền tảng – chưa nghiệm thu | Hướng phát triển theo thuyết minh |
| :--- | :--- | :--- | :--- |
| **ANPR không tự quyết định** | Fusion `verified`/`mismatch`/`camera_only`; `mismatch` giữ barie; P0 mismatch → không QR, webhook 409, manual review (14 test) | Test phần mềm; chưa có log thực địa | Trực ban + audit đầy đủ theo thuyết minh |
| **Thu theo lượt có giá/snapshot** | `ServiceFeeCalculator` + biểu giá 19/12 (15 nhóm, VAT included) + snapshot; P0 admin override (14 test) | Giá thực tế doanh nghiệp, đối soát doanh thu thực địa (15.000đ chỉ tạm) | Bảng giá chính thức |
| **Chống thu trùng** | Idempotency webhook + `gate_payment_exceptions` (P1; 6 test/90 assertions); không tự hoàn tiền | Đối soát ngân hàng thực địa; hoàn tiền thủ công | Quy trình hoàn/đối soát đầy đủ |
| **Fail-safe offline** | Whitelist snapshot + TTL 24h, fail-closed; bridge làn ra mặc định giữ đóng; AI 150 test OK | Diễn tập mất mạng thực địa; chưa có cảm biến an toàn | Offline + hardware interlock |
| **4 làn / 2 bến** | Hiện chỉ 1 bến – **Bến xe phía Nam – Bến xe Huế** – với 1 cặp làn; chưa có `site_id` | P3 thiết kế mục tiêu (design-only, TARGET ONLY) | 4 làn/2 bến theo thuyết minh |
| **Radar chống hạ cần** | **Chưa có** cảm biến an toàn; auto-close tắt | P3 thiết kế safety interlock — **chưa đạt tiêu chí an toàn** | Radar/loop/nút khẩn/UPS |
| **HikCentral** | **Chưa tích hợp** (Imou RTSP + edge Python) | RTSP module hóa; chưa kiểm chứng HikCentral | HikCentral/thiết bị thương mại |
| **Hợp đồng vận tải định kỳ** | **P2 đã triển khai:** 4 bảng + service + 11 route API + snapshot; `contract_covered`/`contract_manual`; **22 test / 335 assertions**; full backend 609 | Dữ liệu mẫu mô phỏng; **API-only, chưa có UI Blade**; thanh toán kỳ thủ công; `per_trip` chờ trực ban; **chưa thực địa** | Thu theo kỳ + công nợ theo thuyết minh |
| **≥98% / 1.000 lượt** | Val 99.20% (không phải generalization); holdout 93.50% mAP@0.5 / recall 93.62%; 3-seed 87.80% ± 6.65; **chưa đạt ≥98%, chưa 1.000 lượt** | Pipeline + protocol đo (`FIELD_ACCEPTANCE_PROTOCOL.md`); chưa kết quả thực địa | Tiêu chuẩn nghiệm thu tương lai |

**Câu chốt:** *Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.*

---

## 5. Ma trận truy vết yêu cầu → bằng chứng (R4) — bản cuối

**Quy ước:** `✅` = đã có log/test pass ở mốc chốt 2026-12-19 18:03:27 (hoặc harness/Archify PASS); `—` = chưa có bằng chứng / ngoài phạm vi. Mọi test backend liệt kê đều nằm trong full suite **609 passed / 4.581 assertions** (`logs/final/backend-after-review-fixes.log`) trừ khi ghi log riêng. **Không tuyên bố ≥98%, 1.000 lượt, 99.9% sẵn sàng, 4 làn, radar, HikCentral hay hợp đồng thực địa.**

| Mã | Nội dung yêu cầu | Giải pháp / file | Test / log | Giới hạn |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | Định danh xe không dừng (RFID + camera) | `ai_service/alpr_pipeline.py`, `roi_zone.py`; `CameraEventProcessor.php`, `RfidEventProcessor.php` | ✅ `CameraEventApiTest.php`, `RfidEventApiTest.php` — trong full suite 609 (`logs/final/backend-after-review-fixes.log`) | Chưa lắp camera/đầu đọc thực địa; 1 cặp làn |
| **FR-02** | Fusion đồng bộ Δt ≤ 5s | Fusion FSM, `GateMonitorService`, `scripts/rfid_hardware_bridge.py` | ✅ `ai_service/test_alpr.py` (150 OK — `logs/p1-edge/ai-full-green.log`); `CameraEventApiTest`, `GateMonitorTest` | Test logic/kịch bản; chưa đo đồng bộ phần cứng thực địa |
| **FR-03** | Khử đọc trùng RFID O(1) | dedup + cache `rfid_dedup:*` | ✅ `tests/Unit/SlidingWindowDeduplicationTest.php` — trong full suite 609 | Chưa đo bão đọc nhiều đầu đọc thực địa |
| **FR-04** | ALPR + chuẩn hóa biển số | `alpr_pipeline.py`, `ocr_engine.py` (FastPlateOCR CCT-S v2; PaddleOCR dự phòng), plate parser TT24 | ✅ `ai_service/test_alpr.py` 150 OK; số đo AI: `docs/AI_SERVICE_EVAL.md` (holdout 47 ảnh/17 xe: mAP@0.5 93.50%, recall 93.62%) | Holdout nhỏ; 3-seed 87.80% ± 6.65; chưa mưa; chưa ≥98%; chưa thực địa |
| **FR-06** | Phát hiện mismatch, giữ barie | Fusion FSM, `GateMonitorService`, `GateSimulationService` (`mismatch_alert`) | ✅ `GateMonitorTest`, `ServiceFeeStateConsistencyTest` (14 passed / 156 assertions — `logs/p0/16-green-guard-exit-time.txt`) | Chưa có tỷ lệ phát hiện thực địa; mismatch = HOLD chờ trực ban |
| **FR-07** | Suy giảm mềm khi khuyết kênh (`camera_only`/`rfid_only`) | Fusion FSM, `CameraEventProcessor`, `GateSimulationService` (`guest_camera_only`) | ✅ `CameraEventApiTest`, `GateMonitorTest`, `ai_service/test_alpr.py` 150 OK | Kịch bản test; chưa thực địa |
| **FR-09** | Ví Fleet Wallet/VETC + hạn mức B2B | `FleetWallet`, `GateDeductionService`, `VetcWallet*` | ✅ `MobileFleetVetcApiTest`, `FleetManagementTest`, `VetcWalletRaceTest`, `VetcWalletTopupFlowTest` — trong full suite 609 | Không có giao dịch ngân hàng thật; chưa đối soát thực địa |
| **FR-10** | VietQR động + webhook mở barie | `VietQrGenerator`, `PaymentWebhookController` | ✅ `VietQrPaymentTest`, `BankingWebhookTest`, `GatePaymentExceptionTest` — full suite 609 | Webhook giả lập; chưa giao dịch thật; mismatch → 409 (P0) |
| **FR-11** | Gate Monitor realtime + OSD | `GateMonitorController`, `GateMonitorService`, `monitor.blade.php` | ✅ `GateMonitorTest`, `GateRealtimeSseTest`, `GateMonitorPlateCropTest` — full suite 609 | Dữ liệu mô phỏng; chưa camera thật |
| **FR-12** | Báo cáo, audit | báo cáo đối soát, `AuditLog` | ✅ `FleetReconciliationReportTest`, `PackageFReportingAndRepairTest`, `Audit/UserActionTrackingTest` — full suite 609 | Chưa có kỳ vận hành thực tế đối chiếu |
| **NFR-01** | Độ trễ ≤ 1.5s | pipeline AI + API | ✅/đo phòng thí nghiệm: `docs/AI_SERVICE_EVAL.md` §4.6 (10.7–17.6 FPS end-to-end video ≈57–93 ms/khung); `BENCHMARK_F2_REPORT.md` | **Chưa đo trên xe qua cổng thực tế**; phụ thuộc máy |
| **NFR-02** | Độ tin cậy nhận diện ≥98.5% / ≥98% | pipeline + fusion + đối soát | ✅ số đo: holdout 93.50% mAP@0.5, recall 93.62%; 3-seed 87.80% ± 6.65 (`AI_SERVICE_EVAL.md`); test logic 150 OK | **Chưa đạt ≥98% ngoài thực địa; chưa 1.000 lượt/bến**; 12/17 nhóm biển không đọc được; chưa có tập mưa |
| **NFR-03** | Tải 60 xe/phút | kiến trúc queue/DB | — **chưa có benchmark tải trong phạm vi đã rà** | Không tuyên bố |
| **NFR-04** | Sẵn sàng 99.9% | offline buffer, whitelist snapshot | ✅ cơ chế: `ai_service/test_alpr.py` (whitelist/TTL), `OfflineGateResilienceTest`; — chưa có số đo availability | **Mục tiêu thiết kế – chưa nghiệm thu thực địa** |
| **NFR-05** | Bảo mật: HMAC, Sanctum/RBAC, TLS, NĐ13 | `VerifyGateDevice`, `PaymentWebhookController`, RBAC, policy | ✅ `Security/TransactionSecurityAndHmacTest`, `Security/P0HardeningRegressionTest`, `MobileRbacSecurityTest`, `Authorization/RoleAccessControlTest`, `Auth/SecurityAuditTest` — full suite 609 | Chưa pentest; TLS thực địa chưa nghiệm thu |
| **NFR-06** | UI web/mobile, tương phản cao | Blade + Flutter | ✅ Mobile **148 tests passed** (`PROJECT_FACTS.md`; harness Mobile Tests PASS); test-drive thủ công Xiaomi | Chưa đo FPS/120Hz; chưa thực địa; iOS chưa kiểm thử |
| **P0-1** | Admin override dùng `ServiceFeeCalculator` + snapshot; `contract_manual`/`error` → 422 | `GateMonitorController::confirmPayment` (P0), `ServiceFeeCalculator` | ✅ `ServiceFeeStateConsistencyTest`: `test_admin_override_tariff_vehicle_quotes_new_service_fee`, `...contract_mode_stays_pending_and_does_not_open`, `...missing_rate_returns_422_not_legacy_price`, `...exempt_vehicle_only_accepts_exempt_payment_method` — 14/156 (`logs/p0/16-green-guard-exit-time.txt`) | Chưa thực địa; cờ biểu giá tắt giữ legacy |
| **P0-2** | `GateDeductionService` từ chối `contract_manual`/`error` (không tự mở) | `GateDeductionService` (P0) | ✅ `test_gate_deduction_service_refuses_contract_manual_session`, `...refuses_error_status_session`, `...still_treats_exempt_status_as_free` — 14/156 | Test phần mềm |
| **P0-3** | Mismatch → không QR, webhook 409, manual review | `GateMonitorService::getLaneData`, `PaymentWebhookController` (P0), `confirmPayment` | ✅ `test_no_entry_mismatch_session_hides_vietqr_until_manual_review`, `test_vietqr_webhook_rejects_mismatch_session_and_does_not_open_out_barrier`, `test_staff_confirm_payment_resolves_mismatch_session_after_review` — 14/156 | Test phần mềm; mức 15.000đ chỉ tạm, chờ chủ dự án chốt |
| **P1-1** | Whitelist snapshot replace + TTL 24h fail-closed | `scripts/edge_offline_resolver.py`; `.env` `OFFLINE_WHITELIST_MAX_AGE_SEC=86400` | ✅ `ai_service/test_alpr.py`: `test_update_whitelist_from_server_replaces_old_snapshot`, `test_failed_whitelist_refresh_keeps_previous_snapshot`, `test_offline_whitelist_denies_when_snapshot_is_stale`, `test_offline_whitelist_ttl_defaults_to_86400_and_honors_env`, `test_rfid_bridge_single_hardware_owner_and_offline_exit_hold` — 150 OK (`logs/p1-edge/ai-full-green.log`); `OfflineGateResilienceTest` | Chưa diễn tập mất mạng thực địa |
| **P1-2** | Trả thừa/thu trùng → `gate_payment_exceptions`, không tự hoàn | migration `2026_12_20_000001_...`, `GatePaymentException`, `PaymentWebhookController`, admin routes | ✅ `GatePaymentExceptionTest` **6 passed / 90 assertions** (`logs/p1-backend/04-green-filter.log`): overpayment, duplicate payment, replay idempotent, list/RBAC, resolve+audit, resolve lần 2 | Chưa thực địa; **chưa tự động hoàn tiền** (admin xử lý thủ công) |
| **P1-3** | CLI đối soát dead-letter, **không auto replay** | `scripts/review_alpr_dead_letters.py`; `docs/ALPR_DEAD_LETTER_RUNBOOK.md` | ✅ `scripts/test_review_alpr_dead_letters.py` **13 passed** (`logs/p1-edge/task2-green.log`); `ai_service/test_alpr.py` (`test_http_4xx_moves_rows_to_dead_letter_and_does_not_block_next_rows`, `test_expired_event_goes_to_dead_letter_without_http_post`) — 150 OK | Test phần mềm; chưa có dead-letter thực địa |
| **P2** | Hợp đồng vận tải định kỳ – kỳ thanh toán – công nợ; coverage/biểu giá theo **ngày xe ra**; IPN contract (có/không `S<id>`) → 409 + exception đối soát | 4 bảng + snapshot 2 cột; `TransportContractService`; `ServiceFeeCalculator` (`contract_covered`); API `TransportContractController`; 11 route `/api/v1/admin/transport-contracts`; Archify P2; sửa C-1/I-1/I-2/I-3 (mục 3A) | ✅ `TransportContractSchemaTest` (3), `TransportContractServiceTest` (7), `TransportContractIntegrationTest` (**9** — gồm `test_delayed_camera_exit_uses_exit_event_time_not_processing_time_for_coverage`, `test_admin_override_on_covered_contract_returns_422_without_side_effects`, `test_correct_plate_preserves_contract_snapshot`, `test_staff_can_confirm_covered_session_with_mismatch_after_manual_review`, plate-only IPN), `TransportContractAdminApiTest` (3) — **22 passed / 335 assertions** (`logs/p2/15-transport-after-review-fixes.log`); full backend **609 passed / 4581 assertions** (`logs/final/backend-after-review-fixes.log`) | **API-only, chưa có UI Blade**; dữ liệu mẫu mô phỏng; chưa có hợp đồng thật; thanh toán kỳ thủ công; `per_trip` chờ trực ban; **chưa thực địa**; IPN chỉ có biển số → exception `overpayment` expected 0, không auto-credit/mở barie, **hoàn tiền thủ công** |
| **P3** | 4 làn/2 bến + radar an toàn (design-only) | `docs/architecture/p3-multisite-target-design.md`, `p3-hardware-safety-design.md`, `p3-hardcoded-single-site-inventory.md`; `docs/ADR/ADR-2026-12-19-multisite-safety.md`; Archify P3 | — chỉ tài liệu; không code/test | **TARGET ONLY – NOT IMPLEMENTED**; **chưa đạt tiêu chí an toàn** |
| **E2E** | Luồng phần mềm: event → fusion → phiên → phí → cổng (và hợp đồng → `contract_covered`) | các processor/service; test tích hợp | ✅ `CameraEventApiTest`, `RfidEventApiTest`, `GateMonitorTest`, `ServiceFeeGateIntegrationTest`, `OfflineGateResilienceTest`, `VietQrPaymentTest`, `TransportContractIntegrationTest` — trong full suite 609; E2E video: `AI_SERVICE_EVAL.md` §4.6 (phòng thí nghiệm) | **Không có E2E phần cứng/thực địa**; chưa có một test E2E xuyên Web+Mobile+Edge trong cùng lần chạy |
| **HARNESS** | Unified harness + Archify (sau review fixes) | `scripts/harness_check.ps1` | ✅ `logs/final/harness-all-final.log`: Backend PASS, Mobile Analyze PASS (0 issue), Mobile Tests PASS, AI PASS, Edge RFID PASS; `logs/final/harness-archify-final.log`: **PASS** | Chạy trên môi trường dev; không thay thế nghiệm thu thực địa |
| **G1 (ngoài phạm vi)** | 4 làn / 2 bến | P3 design-only; chưa có `sites`/`lanes`/`site_id` trong schema | — | **Ngoài phạm vi triển khai** |
| **G2 (ngoài phạm vi)** | Radar chống hạ cần, loop, nút khẩn, UPS | P3 `p3-hardware-safety-design.md` (TARGET ONLY) | — | **Ngoài phạm vi; chưa đạt tiêu chí an toàn doanh nghiệp** |
| **G3 (ngoài phạm vi)** | HikCentral / thiết bị thương mại | Chưa tích hợp; hiện Imou RTSP + edge Python | — | **Ngoài phạm vi**; không nói tương thích |
| **G4 (ngoài phạm vi thực địa)** | Hợp đồng vận tải định kỳ theo dữ liệu thật | P2 đã có phần mềm API-only (22 test); dữ liệu mẫu mô phỏng | `TransportContract*` — 22/335 | **Chưa có hợp đồng thật, chưa thực địa, chưa có UI Blade** |

**Ghi chú ma trận:**
- Mọi ô `✅` đều có test pass ở mốc 19/12/2026 18:03:27 hoặc log riêng nêu trong ô; không còn ô `⏳`.
- Các số AI (holdout 93.50%, 3-seed 87.80% ± 6.65) là mốc `AI_SERVICE_EVAL.md` 13/12 — không phải số test và không phải nghiệm thu thực địa.
- E2E ở đây là **E2E phần mềm** (API + DB + service), không phải E2E phần cứng/thực địa.
- Archify: P1/P2/P3 artifact đã tồn tại; gate PASS; **chưa perceptual review/screenshot thủ công**.

---

## 6. Hạn chế còn lại (phải nêu trong luận văn/slide/demo)

1. **Chưa thực địa:** chưa lắp camera/đầu đọc/relay tại cổng; mọi kết quả là kiểm thử phần mềm + thực nghiệm phòng thí nghiệm; chưa nghiệm thu vận hành.
2. **AI chưa đủ bằng chứng:** holdout đêm 47 ảnh/17 xe (chỉ 5 nhóm biển đọc được); mAP@0.5 93.50%, recall 93.62%; 3-seed 87.80% ± 6.65; chưa có tập mưa; chưa đạt ≥98%; chưa 1.000 lượt/bến; chưa 200 lượt thực địa; FPS phụ thuộc máy.
3. **Chưa có cảm biến an toàn:** radar chống hạ cần, loop/photocell, nút dừng khẩn, đèn tín hiệu; camera không phải cảm biến an toàn; auto-close mặc định tắt; **chưa đạt tiêu chí an toàn doanh nghiệp**.
4. **P2 mới ở mức phần mềm API-only:** 4 bảng + service + 11 route + 22 test; **chưa UI Blade**, dữ liệu mẫu mô phỏng, chưa có hợp đồng thật, thanh toán kỳ thủ công, `per_trip` chờ trực ban; chưa thực địa.
5. **Chưa mở rộng:** 4 làn/2 bến, `site_id`, HikCentral/thiết bị thương mại; P3 chỉ thiết kế.
6. **Tài chính:** giá 15.000đ chỉ tạm; chưa có hoàn tiền tự động (P1 chỉ ghi exception; IPN cho phiên contract — kể cả khi chỉ có biển số — nay trả 409 + ghi `GatePaymentException` `overpayment` expected 0 để đối soát; **không auto-credit/mở barie**; hoàn tiền thủ công); chưa đối soát ngân hàng thực địa.
7. **NFR chưa đo:** NFR-03 (tải 60 xe/phút) chưa có benchmark; NFR-04 (99.9%) là mục tiêu; chưa pentest; chưa đo FPS/tần số quét; iOS chưa kiểm thử.
8. **Hình ảnh nhúng trong PPTX:** đã sửa text và thay hình tổng hợp test ở slide 17; các **hình/biểu đồ nhúng** ở slide 5, 7, 8, 12, 15 vẫn là ảnh gốc (một số còn nhãn “PaddleOCR”, biểu đồ val 0.994 của mô hình nền) — đã chú thích/footnote là mô hình nền/val, không phải holdout; muốn đồng bộ tuyệt đối cần xuất lại hình ở đợt sau.
9. **`PROJECT_STATUS.md`** đã được Lead cập nhật ghi chú đầu trang với baseline 609/4581, 148, 150 và đánh dấu các mục số liệu 14/12 là ảnh chụp lịch sử; báo cáo này, luận văn và slide dùng `PROJECT_FACTS.md` (18:03:27) làm mốc hiện hành.

---

## 7. Q&A rút gọn (bản đầy đủ: `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`)

| Câu hỏi | Trả lời 1 câu |
| :--- | :--- |
| Đã nghiệm thu thực địa chưa? 4 làn/2 bến, radar? | **Chưa.** Nguyên mẫu nghiên cứu; 1 bến/1 cặp làn; chưa có radar/cảm biến an toàn; chưa đạt tiêu chí an toàn; P3 design-only. |
| Vì sao 99.4%/≥98%? Holdout 93.5% là gì? | 99.43% là val train-run (không phải generalization); holdout đêm 47 ảnh/17 xe đạt 93.50% mAP@0.5, recall 93.62%; 3-seed 87.80% ± 6.65; **chưa tuyên bố đạt ≥98% ngoài thực địa**. |
| HikCentral? | **Chưa tích hợp**; dùng Imou RTSP + edge Python; là hướng phát triển theo thuyết minh. |
| Hợp đồng vận tải định kỳ? | **P2 đã triển khai** 4 bảng + service + 11 route API + 22 test/335 assertions; `contract_covered`/`contract_manual`; coverage/biểu giá xét **ngày xe ra**; IPN contract (có/không `S<id>`) → 409 + exception `overpayment` expected 0; **API-only, chưa UI Blade, dữ liệu mẫu mô phỏng, chưa thực địa, hoàn tiền thủ công**. |
| Offline/ANPR tự quyết định? | ANPR không tự quyết định; `mismatch` HOLD, manual review. Offline: whitelist snapshot + TTL 24h, quá hạn fail-closed; làn ra mặc định giữ đóng. Chưa diễn tập mất mạng thực địa. |
| Thu trùng/trả thừa? | Idempotency + `gate_payment_exceptions` (P1; 6 test/90 assertions; IPN biển số cho phiên contract → overpayment expected 0); không tự hoàn tiền; admin xử lý có audit. |
| P0–P3? | P0 14 test (156 assertions); P1 6 test (90 assertions) + AI 150 + dead-letter 13; P2 22 test (335 assertions), API-only; P3 design-only. Backend 609 passed / 4.581 assertions; Mobile 148; AI 150 (mốc 2026-12-19 18:03:27). Thuyết minh là tiêu chuẩn tương lai; đồ án chưa tuyên bố đạt. |

---

## 8. Slide PPTX — ĐÃ SỬA (Phase 2 + đồng bộ Phase 3)

- **File:** `docs/SLIDE_BAO_VE_TOT_NGHIEP_VKU_VO_VAN_HUNG.pptx` — vẫn **25 slide** (không thêm slide), mở lại bằng python-pptx OK; bản gốc backup tại `logs/report/report-docs-baseline/SLIDE_BAO_VE_TOT_NGHIEP_VKU_VO_VAN_HUNG.pptx`.
- **Cách sửa:** python-pptx, thay text **trong run** (118 thay thế, **0 paragraph bị collapse** → giữ style run); 2 chỉnh bổ sung slide 9; thay ảnh tổng hợp test cũ ở slide 17 bằng bảng số chốt; thêm 5 footnote cảnh báo (slide 15, 16, 17, 19, 21) — đã render kiểm tra và tinh chỉnh vị trí/màu.
- **Các claim đã bỏ/sửa chính:**
  - `2,850 ảnh` → `514 ảnh biển số Việt Nam (bộ base, 20 epochs) + 258 ảnh thời tiết + 330 ảnh hiện trường; chưa có tập mưa có nhãn` (slide 4, 8);
  - `250 Epochs, Batch 32` → `mô hình nền 20 epochs/batch 16; production cổng Huế 12 epochs/imgsz 416` (slide 8);
  - `MAP@0.5 99.43% / 285 ảnh thực địa` → **`MAP@0.5 (holdout đêm) 93.50% / 47 ảnh-17 xe`**; Precision 100.00%, Recall 93.62% (slide 15);
  - `287/287`, `54/54`, `24/24`, `PASSED (100%)` → **`609/609`, `148/148`, `150/150`**, PASSED/OK; thay hình cũ (248/1.224/16 test) ở slide 17 bằng bảng số chốt + P2 22 test;
  - `120.4 ms (GPU) / 542.8 ms (CPU)` → ghi rõ `pipeline cũ` trong bảng và thay bằng số production hiện hành `10.7–17.6 FPS (≈57–93 ms/khung) – phòng thí nghiệm` (slide 6, 16, 20, 21);
  - `99.9%`, `99.8%`, `99.1%` khỏi ngữ cảnh “đã đạt”; chỉ còn “mục tiêu thiết kế”/caveat (slide 9, 20, 25);
  - `06 làn vào/ra tại 2 bến` → `Mục tiêu 4 làn/2 bến (P3 design-only – TARGET ONLY, chưa triển khai)` (slide 19);
  - `100%`/“tuyệt đối”/“thấu chi an toàn 1 lần”/“365 test cases”/“giảm 90–85%”/“loại bỏ 100% ùn tắc” → kỳ vọng/ước tính hoặc HOLD theo kịch bản `futa_over_credit`;
  - `PaddleOCR Mobile` → **FastPlateOCR (CCT-S v2)**, PaddleOCR là backend dự phòng (slide 4, 5, 7, 9, 16, 17, 18);
  - Thêm thông điệp **“NGUYÊN MẪU NGHIÊN CỨU – CHƯA THỰC ĐỊA”** (slide 1) và **“chưa đạt ≥98%/1.000 lượt”** (slide 3, 15, 17, 19, 21).
- **Kiểm chứng:** `logs/report/pptx_text_before.txt` (trước) → `logs/report/pptx_text_after.txt` (sau); `grep` sau sửa: không còn `2,850`, `250 Epochs`, `287`, `54 / 54`, `24 / 24`, `99.43`, `99.9` (chỉ còn caveat “mục tiêu”), `06 làn`, `100%`, `PaddleOCR Mobile`; reopen + render 20+ slide (LibreOffice) đã kiểm tra bố cục/footnote.
- **Còn lại (ghi rõ):** ảnh nhúng trong slide 5, 7, 8, 12, 15 vẫn chứa nhãn/biểu đồ gốc (PaddleOCR, biểu đồ val 0.994) — không sửa được text trong ảnh; đã chú thích/footnote; đề xuất xuất lại hình nếu muốn đồng bộ tuyệt đối.
- **PDF cùng tên chưa xuất lại** (chưa có trong đợt này); nếu cần bản PDF, xuất lại từ PPTX đã sửa.
- **Phase 3 — đồng bộ baseline hậu review:** đã thay trong slide: `605/605` → **`609/609`**; `4.535 assertions` → **`4.581 assertions`**; `57,55 giây` → **`45,82 giây`**; `P2 22 test / 335 assertions`; mốc `17:43:11` → **`18:03:27`**; `00:22` → **`00:21`**; `57.890s` → **`56.101s`**; footnote slide 17 `P2: 22 test / 335 assertions`. Reopen python-pptx OK; dump `pptx_text_after.txt` làm mới; không thêm slide.

---

## 9. Checklist R7 (cuối)

- [x] **R1 — Chốt baseline:** mốc 2026-12-19 18:03:27, HEAD `5d5fda9`, working tree chưa commit; log thô đã lưu (Backend, AI, Mobile, harness); `PROJECT_FACTS.md` sinh lại.
- [x] **Independent review & remediation:** final-reviewer (độc lập, read-only) phát hiện **01 Critical (C-1) + 03 Important (I-1, I-2, I-3)**; Lead đã sửa code + thêm 4 test P2 + plate-only IPN; test P2 18→22, full backend 605→609; xem mục 3A, `logs/final/review.md`.
- [x] Chạy `generate_report.ps1 -RunTests` (Lead) và trích `PROJECT_FACTS.md`; **không sửa tay**.
- [x] **R4/R5 — Điền số cuối** vào KICH_BAN, luận văn (hết placeholder), bảng 3.8/3.9, báo cáo; xác nhận P0–P3; P2 API-only 22 test; P3 design-only.
- [x] **R7 — Đối chiếu 3 nguồn:** luận văn – slide – `PROJECT_FACTS`; không còn “đã đạt 98%”, “đã nghiệm thu thực địa”, “287/54/24”, “2.850 ảnh”, “99.43% đã đạt”.
- [x] **R7 — Chạy test cuối (sau review fixes):** Lead chạy `generate_report.ps1 -RunTests` (18:03:27) + `harness_check.ps1` all + Archify; log `logs/final/backend-after-review-fixes.log`, `logs/final/harness-all-final.log` (**PASS**), `logs/final/harness-archify-final.log` (**PASS**), remediation `logs/final/review-remediation.md`; **sau đó chỉ sửa docs/PPTX, không sửa code** nên không chạy lại test.
- [x] Backup kỹ thuật: bản gốc 6 file → `logs/report/report-docs-baseline/`; bản trước Phase 3 (sau Phase 2) → `logs/report/report-docs-baseline/phase2-final/`.
- [ ] **Bản in, ẩn file, demo chạy trực tiếp tại máy bảo vệ:** **chưa thực hiện — việc chủ dự án** (kịch bản demo + phương án dự phòng đã có).
- [x] **Slide:** đã sửa PPTX + kiểm tra reopen/render; PDF chưa xuất lại.
- [x] **Rà thuật ngữ lần cuối:** “phí dịch vụ xe ra vào bến (đã gồm VAT)”, “phiên ra vào”, `service_fee_status`, `mismatch`, `manual review`; còn cụm “lưu bến” trong Ch1 mô tả bối cảnh lịch sử — giữ có chủ ý.
- [x] Kiểm tra chéo `PROJECT_FACTS.md` mới khớp số trong báo cáo/QA/KICH_BAN/luận văn/slide.

---

## 10. File đã sửa / tạo

**Sửa (Phase 3 — đồng bộ baseline hậu review):**
- 8 file tài liệu: **277 vị trí số cũ** được thay qua `logs/report/sync_phase3_docs.py` (605→609: 65; 4.535/4535→4.581/4581: 44; 17:43:11→18:03:27: 49; P2 18 test/289 → 22 test/335 + biến thể: 37; 57,55→45,82: 18; 00:22→00:21: 15; 57.890→56.101: 9; đường dẫn log full-backend/P2/harness: 39; 605/605→609/609: 1).
- `docs/superpowers/reports/2026-12-19-hardening-delivery.md` — thêm **mục 3A Independent review & remediation**; R4 P2 22/335 + 4 test mới + IPN; limitations/Q&A/checklist/slide.
- `docs/LUAN_VAN_CHUONG_3_THUC_NGHIEM_VA_DANH_GIA_KET_QUA.md` + `docs/TOAN_VAN…md` — P2 row/§3.7: IPN contract 409 (có/không `S<id>`) + `GatePaymentException` overpayment expected 0, không auto-credit/mở barie, hoàn tiền thủ công; số 22/335, 609/4.581, 18:03:27.
- `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`, `docs/KICH_BAN_DEMO_BAO_VE_DATN_VKU.md`, `docs/superpowers/plans/archive/2026-12-19-report-hardening.md` — IPN claim + số hậu review + ghi Phase 3.
- `docs/SLIDE_BAO_VE_TOT_NGHIEP_VKU_VO_VAN_HUNG.pptx` — đồng bộ 609/609, 4.581, 22/335, 18:03:27, 00:21, 56.101s; reopen OK.
- `logs/report/report-docs-baseline/phase2-final/` — backup trước Phase 3; `logs/report/sync_phase3_docs.py`, `logs/report/fix_pptx_phase3.py`, `fix_pptx_phase3b.py`, `fix_pptx_phase3c.py`, `pptx_text_after.txt`.

**Sửa (Phase 2):**
- `docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md` — điền số baseline (nay 609/4.581, 148, 150 + mốc 18:03:27); P2 đã triển khai; TOC/danh mục; Kết luận/Hạn chế; đồng bộ 3 chương.
- `docs/LUAN_VAN_CHUONG_2_THIET_KE_HE_THONG.md` — số cuối + P2 row trong bảng 2.10; Tóm tắt Chương 2.
- `docs/LUAN_VAN_CHUONG_3_THUC_NGHIEM_VA_DANH_GIA_KET_QUA.md` — số cuối; thêm P2 row; §3.6.1/§3.7/Bảng 3.13 cập nhật P2 (API-only, 22 test); Tóm tắt Chương 3.
- `docs/KICH_BAN_DEMO_BAO_VE_DATN_VKU.md` — số chốt, P2/P3, trỏ QA, bỏ “nếu có tại mốc chốt”, bỏ “3 giây”.
- `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md` — Q4/Q7/B.0/B.3/B.4/checklist/footer cập nhật số cuối + P2.
- `docs/SLIDE_BAO_VE_TOT_NGHIEP_VKU_VO_VAN_HUNG.pptx` — sửa toàn diện như mục 8.
- `docs/superpowers/plans/archive/2026-12-19-report-hardening.md` — tick R1–R7 phù hợp (R7 backup/in ghi rõ chưa thực hiện).

**Tạo mới (Phase 1, giữ):** `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`, `docs/superpowers/reports/2026-12-19-hardening-delivery.md` (báo cáo này), `logs/report/*` (backup, dump, script sửa PPTX, text before/after).

**Không sửa (trong gói báo cáo):** `docs/reports/PROJECT_FACTS.md` (máy sinh), `docs/AI_SERVICE_EVAL.md`, `ARCHITECTURE.md`, `docs/architecture/`, `docs/ADR/`, code/schema. `PROJECT_STATUS.md` do Lead cập nhật ghi chú baseline riêng (không thuộc Phase 2). Không commit.

---

## 11. Việc còn lại / bàn giao

1. **Chủ dự án:** in ấn + ẩn file + chạy demo trực tiếp (Phương án A test; Phương án B mô phỏng); xuất PDF từ PPTX nếu cần.
2. **Cân nhắc (không bắt buộc):** thay các ảnh nhúng cũ ở slide 5, 7, 8, 12, 15 (PaddleOCR/val chart) bằng hình xuất mới; bổ sung perceptual review cho Archify nếu thời gian.
3. **Không còn placeholder/số chờ.** Mốc chốt duy nhất: **2026-12-19 18:03:27, HEAD `5d5fda9`, working tree chưa commit** — nếu chạy lại test sau mốc này, phải cập nhật đồng bộ `PROJECT_FACTS` và tài liệu.
4. **Tồn đọng sau review:** C-1/I-1/I-2/I-3 đã đóng; các **Minor** (M-1…M-7) được ghi nhận/deferred trong `logs/final/review-remediation.md` mục 3 — không chặn phát hành, cần xử lý trước khi vận hành thật (M-2/M-3/M-4/M-5/M-6/M-7).

*Hết báo cáo Giai đoạn 3 (bản cuối sau independent review). `task-7` và `task-11` được đánh dấu complete sau khi lưu báo cáo này.*
