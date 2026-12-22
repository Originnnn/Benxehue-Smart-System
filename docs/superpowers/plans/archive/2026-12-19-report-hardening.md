# Báo cáo — chốt baseline & hoàn thiện luận văn (plan)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Goal:** Sau khi chốt code (P0–P1 tối thiểu), đưa toàn bộ luận văn/slide/demo về một baseline trung thực, nhất quán, không nói quá, có bảng đối chiếu định hướng doanh nghiệp.
**Phụ thuộc:** kết quả P0–P1 (hoặc quyết định dừng ở đâu).
**Phase 3 (sau independent review):** final-reviewer phát hiện 1 Critical + 3 Important; Lead sửa C-1/I-1/I-2/I-3 + thêm 4 test P2 + plate-only IPN → baseline mới **2026-12-19 18:03:27**: Backend **609 passed / 4.581 assertions** (45,82s), Mobile **148** (00:21), AI **150** (56.101s), P2 **22 test / 335 assertions**; tài liệu + slide đã đồng bộ lại (xem delivery report mục 3A).

## Task R1 — Chốt baseline
- [x] Chọn ngày/commit làm baseline; ghi rõ working tree nếu có thay đổi chưa commit. → **2026-12-19 18:03:27, HEAD `5d5fda9`, working tree chưa commit**.
- [x] Chạy bộ test/harness cần thiết; lưu output thô (lệnh, thời gian, kết quả pass/fail). → Backend 609/4.581 (45,82s; `logs/final/backend-after-review-fixes.log`); AI 150 OK (`logs/p1-edge/ai-full-green.log`); Mobile 148; harness all + Archify PASS (`logs/final/`).
- [x] Nếu cần số liệu tổng: chạy `scripts/generate_report.ps1` (khi thời điểm thích hợp) và trích `docs/reports/PROJECT_FACTS.md`; không sửa tay. → sinh 2026-12-19 18:03:27.
- [x] Ghi một dòng “mốc số liệu: <ngày/commit>” ở đầu phần kết quả. → ghi trong mọi tài liệu (đầu Chương 3/TOAN_VAN/delivery report).

## Task R2 — Sửa claim vượt bằng chứng
- [x] Rà toàn bộ cụm từ: “nghiệm thu thực tế”, “sẵn sàng chuyển giao, thử nghiệm thương mại”, “99,9%”, “100%”, “chính xác tuyệt đối”, “sẵn sàng 100%”. → đã rà TOAN_VAN, 3 chương, KICH_BAN, PPTX; chi tiết trong delivery report.
- [x] Sửa lời cam đoan/tóm tắt: nói rõ “đã kiểm thử phần mềm và thực nghiệm phòng thí nghiệm; chưa thực địa; là nguyên mẫu nghiên cứu”.
- [x] Thay số 99,9%/100% bằng chỉ tiêu đề xuất hoặc kết quả đo thật kèm điều kiện mẫu (AI_SERVICE_EVAL.md). → holdout 47 ảnh/17 xe: 93.50% mAP@0.5, 93.62% recall; 3-seed 87.80% ± 6.65; val 99.20% không phải generalization.
- [x] Đảm bảo phần hạn chế đã ghi rõ: chưa có điều kiện thực địa dài ngày; chưa đủ dữ liệu ngày/đêm/mưa; chưa có cảm biến an toàn.

## Task R3 — Thêm bảng đối chiếu định hướng doanh nghiệp
- [x] Chèn mục “Đối chiếu với định hướng của doanh nghiệp” (Chương 1 hoặc cuối Chương 3): 3 cột *Đã chứng minh trong đồ án / Có nền tảng – chưa nghiệm thu / Hướng phát triển theo thuyết minh*. → §3.7, Bảng 3.13 (TOAN_VAN + Ch3); dẫn chiếu Ch1 §1.1.4.
- [x] Dòng tối thiểu: ANPR không tự quyết định; thu theo lượt có giá/snapshot; chống thu trùng; fail-safe offline; 4 làn/2 bến; radar chống hạ cần; HikCentral; hợp đồng vận tải định kỳ; ≥98% / 1.000 lượt. → đủ 9 dòng; P2 cập nhật “đã triển khai API-only + 22 test, chưa thực địa”; P3 design-only.
- [x] Ghi câu chốt: “Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.”

## Task R4 — Ma trận truy vết yêu cầu → bằng chứng
- [x] Bảng cột: Mã yêu cầu – Nội dung – Giải pháp/file – Test/log – Giới hạn. → delivery report §5.
- [x] Chỉ trỏ tới test/log đã chạy; không ghi số test tay nếu chưa chạy. → đã đối chiếu tồn tại file + log; bỏ hết `⏳`; ô chưa có bằng chứng ghi `—` (NFR-03).
- [x] Bao gồm các yêu cầu cốt lõi và 4 khoảng trống doanh nghiệp (đánh dấu “ngoài phạm vi”). → FR/NFR + P0–P3 + E2E + HARNESS + G1–G4.

## Task R5 — Đồng bộ số liệu & thuật ngữ
- [x] Rà toàn bộ luận văn: số test, ngày đo, version model, số ca kiểm thử, kết quả metric; chỉ giữ một con số cho một mốc. → 609/4.581; 148; 150 (mốc 18:03:27, HEAD `5d5fda9`); holdout 93.50/93.62/87.80±6.65; 514 ảnh base; FastPlateOCR CCT-S v2 (PaddleOCR dự phòng).
- [x] Thuật ngữ thống nhất: “phí dịch vụ xe ra vào bến (đã gồm VAT)”, “phiên ra vào”, “service_fee_status”, “mismatch”, “manual review”. → Ch2/Ch3/TOAN_VAN/QA.
- [x] Cập nhật lại các bảng/đoạn văn cũ nói về `ParkingFeeCalculator` 4 block; thay bằng biểu giá 19/12 nếu baseline bao gồm gói đó. → §2.1.3, §2.8.2 dùng `ServiceFeeCalculator`; 4 block chỉ còn ghi chú lịch sử.
- [x] Không còn câu nói “đã đạt 98%” hoặc “đã nghiệm thu thực địa”.

## Task R6 — Q&A & demo
- [x] Viết 5–7 câu hỏi hội đồng dự kiến + câu trả lời ngắn trung thực (4 làn, radar, 98%, HikCentral, hợp đồng, offline). → `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md` (7 câu; đã cập nhật P2/22 test).
- [x] Tập demo theo kịch bản: event camera → fusion → phiên; mismatch → HOLD; VietQR/VETC → mở làn ra; offline → làn ra giữ đóng; ghi rõ giới hạn. → KICH_BAN Phương án A + QA Phần B.
- [x] Chuẩn bị phương án demo không cần mạng/không có hardware (dữ liệu test) và ghi rõ là mô phỏng.
- [x] Rà slide: không có số liệu nào khác luận văn; có câu “nguyên mẫu – chưa thực địa”. → đã sửa PPTX (118 thay thế text + slide 17 thay hình + 5 footnote); còn ảnh nhúng cũ ở slide 5/7/8/12/15 (ghi rõ trong báo cáo).

## Task R7 — Kiểm tra cuối
- [x] **Independent review & remediation:** final-reviewer (độc lập, read-only) → `logs/final/review.md`; C-1 (coverage/biểu giá theo ngày xe ra), I-1 (confirm covered 422 không side effect + mismatch covered staff confirm), I-2 (snapshot khi sửa biển), I-3 (IPN thiếu `S<id>` → 409 + exception expected 0) đã sửa; P2 18→22 test, full backend 605→609.
- [x] Đối chiếu 3 nguồn: luận văn – slide – số liệu test baseline; không lệch. → `PROJECT_FACTS` 18:03:27; slide 609/148/150, 93.50/93.62, 514 ảnh; holdout 47/17.
- [x] Chạy lại test cuối sau lần sửa cuối; lưu output. → Lead chạy `generate_report -RunTests` 18:03:27 + harness all/Archify PASS (`logs/final/`); sau đó chỉ sửa docs/PPTX (không sửa code), không chạy lại test.
- [ ] Checklist trước bảo vệ: file backup, phiên bản in, tài liệu tham chiếu, demo chạy được. → backup kỹ thuật gốc: `logs/report/report-docs-baseline/` (xong); tài liệu tham chiếu + kịch bản demo: xong; **bản in/ẩn file/demo trực tiếp: chủ dự án — chưa thực hiện**.
