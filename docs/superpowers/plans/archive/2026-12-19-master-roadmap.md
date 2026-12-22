# Master roadmap — Hoàn thiện dự án trước khi hoàn thiện báo cáo

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Ngày:** 2026-12-19  
**Trạng thái:** ĐÃ HOÀN THÀNH (19/12/2026) — P0, P1, P2, P3 + gói báo cáo đã hoàn tất và có bằng chứng test; còn lại việc vận hành của chủ dự án: in/ẩn file, chạy demo trực tiếp, xuất PDF từ PPTX, (tùy chọn) thay ảnh nhúng cũ  
**Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra). Đợt này chưa cần hỗ trợ bến khác/đa bến; P3 chỉ là thiết kế tương lai.
**Đặc tả:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md`

## Thứ tự thực hiện

| Đợt | Mục tiêu | Kế hoạch chi tiết | Phụ thuộc | Ước lượng thô |
|---|---|---|---|---|
| **P0** | Chốt đúng nghiệp vụ tiền & trạng thái cổng | [p0-fee-state-consistency](2026-12-19-p0-fee-state-consistency.md) | — | 0,5–1 ngày |
| **P1** | Gia cố offline & đối soát thanh toán | [p1-offline-payment-resilience](2026-12-19-p1-offline-payment-resilience.md) | P0 xong | 1–2 ngày |
| **P2** | Hợp đồng vận tải định kỳ – kỳ thanh toán – công nợ | [p2-transport-contract-billing](2026-12-19-p2-transport-contract-billing.md) | P1 xong + dữ liệu hợp đồng | 3–5 ngày |
| **P3** | Thiết kế đa làn/đa bến & an toàn phần cứng | [p3-multisite-safety-design](2026-12-19-p3-multisite-safety-design.md) | P2 xong (hoặc song song) | 1–2 ngày (design) |
| **Báo cáo** | Chốt baseline, sửa claim, đối chiếu định hướng, Q&A | [report-hardening](2026-12-19-report-hardening.md) | P0–P1 (+P2/P3 nếu làm) | 1–2 ngày |

## Nguyên tắc điều phối

1. Chỉ bắt đầu đợt kế tiếp khi đợt trước xong Definition of Done trong đặc tả.
2. Mỗi đợt báo cáo: file sửa, test chạy, kết quả, rủi ro còn lại.
3. Không trộn việc báo cáo vào commit code; không viết lại lịch sử git.
4. Không tự bật các mặc định an toàn (auto-close, relay làn vào, close/lock).
5. Mỗi task theo TDD; nếu phát hiện vấn đề mới, ghi vào backlog thay vì sửa ngầm.

## Việc nhỏ nên làm xen kẽ (không phải code)

- Lưu lại output test + lệnh đã chạy để làm bằng chứng bảo vệ.
- Rà các câu quá mức trong luận văn trước khi chốt bất kỳ số liệu nào.
- Không đưa ra tuyên bố “đạt tiêu chuẩn nghiệm thu doanh nghiệp”.

## Trạng thái hiện tại

- [x] Rà soát kiến trúc đối chiếu hướng doanh nghiệp (19/12/2026).
- [x] Chốt backlog ưu tiên & viết spec/plan chi tiết (19/12/2026).
- [x] P0 — hoàn tất: 14 test (156 assertions); full backend lúc chốt P0: 582 pass + 5 RED thuộc P1; báo cáo `logs/p0/P0_REPORT.md`.
- [x] P1 — hoàn tất: offline whitelist snapshot/TTL + dead-letter CLI (AI 150 OK, dead-letter 13 OK) + payment exceptions (6 test/90 assertions, full backend 587 pass); báo cáo `logs/p1-backend/REPORT.md`, `logs/p1-edge/SUMMARY.md`.
- [x] P2 — triển khai thật (API-only, chưa UI Blade): 4 bảng + snapshot + service + coverage + tích hợp cổng + 11 route; **22 test/335 assertions** (18 test + 4 test hồi quy independent review); full backend **609 pass/4581 assertions**; Archify ERD + workflow PASS 4 gate; spec `docs/superpowers/specs/2026-12-19-p2-transport-contract-billing-design.md`; báo cáo `logs/p2/REPORT.md`, remediation `logs/final/review-remediation.md`. Dữ liệu mẫu mô phỏng, chưa thực địa.
- [x] P3 — hoàn tất design-only (TARGET ONLY – NOT IMPLEMENTED): inventory, kiến trúc đa bến, an toàn barie, ADR Proposed, roadmap/go-live, Archify ERD + data-flow; hiện trạng an toàn thực địa **NO-GO**.
- [x] Báo cáo — hoàn tất R1–R7: `docs/superpowers/reports/2026-12-19-hardening-delivery.md`, `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`, luận văn/chương/KICH_BAN đã sửa claim, bảng đối chiếu DN (Bảng 3.13), ma trận truy vết; PPTX đã sửa (25 slide, 118 text replacements + slide 17 + 5 footnote); bản in/ẩn file/demo trực tiếp là việc chủ dự án (chưa thực hiện), PDF chưa xuất lại, ảnh nhúng cũ slide 5/7/8/12/15 còn lại có footnote.

**Bằng chứng tổng (19/12/2026, sau remediation review):** `docs/reports/PROJECT_FACTS.md` sinh **18:03:27** (HEAD `5d5fda9`, working tree chưa commit): Backend **609 passed/4581 assertions**, Mobile 148 tests, AI 150 OK; P2 22 test/335 assertions. Unified harness (`scripts/harness_check.ps1`) **PASS** Backend/Mobile Analyze/Mobile Tests/AI/Edge; Archify **PASS**; log `logs/final/harness-all-final.log`, `logs/final/harness-archify-final.log`. Independent review 1 Critical + 3 Important đã sửa + test (`logs/final/review-remediation.md`); các Minor ghi nhận/deferred.
