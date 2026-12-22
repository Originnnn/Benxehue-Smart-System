# Chương trình gia cố Kiosk_Rental_System theo định hướng doanh nghiệp

**Ngày lập:** 2026-12-19  
**Trạng thái:** ĐỀ XUẤT — chưa thực thi; chờ chủ dự án duyệt kế hoạch trước khi sửa mã nguồn  
**Bổ sung cho:** `docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`  
**Tham chiếu định hướng:** Bản thuyết minh hệ thống kiểm soát ra vào và thu tiền dịch vụ điện tử (ảnh chụp 12 trang, ký hiệu 06/PA-BXH ngày 24/10/2026)

> Văn bản doanh nghiệp là hướng đi và tiêu chuẩn nghiệm thu tương lai, không phải checklist phạm vi luận văn. Đồ án đang ở giai đoạn nguyên mẫu hoàn thiện để bảo vệ.

> **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra). Đợt này chưa cần hỗ trợ bến khác/đa bến; P3 đa bến chỉ là thiết kế tương lai, không thuộc phạm vi triển khai hiện tại.

## 1. Mục tiêu chương trình

1. Loại bỏ các lệch nghiệp vụ tiền/trạng thái đã phát hiện khi rà soát ngày 19/12/2026.
2. Gia cố tính toàn vẹn offline và khả năng tra soát thanh toán.
3. Chuẩn bị nền nghiệp vụ cho hướng doanh nghiệp: hợp đồng vận tải định kỳ, đa làn/đa bến, an toàn phần cứng — theo mức độ phù hợp để bảo vệ.
4. Sau khi chương trình xong: chốt baseline, cập nhật luận văn/báo cáo theo đúng kết quả đo.

## 2. Trạng thái nền tại ngày lập

- Working tree ngày 19/12/2026; HEAD `5d5fda9` (14/12/2026), còn nhiều thay đổi chưa commit (gồm gói biểu giá 19/12).
- Chưa lắp đặt thực địa; kết quả hiện có là kiểm thử phòng thí nghiệm và nghiệm thu RFID trên bàn.
- Runtime flags đã xác nhận bằng `php artisan tinker`: `gate.barrier.enabled_gate_types=["out"]`, `allow_close_actions=false`, `auto_close.enabled=false`, `service_fee_tariff_enabled=true`, driver `http_relay`.
- `phpunit.xml` đặt `SERVICE_FEE_TARIFF_ENABLED=false` để giữ các test mô hình block giờ cũ; mọi test mới bật cờ phải tự set `config(['gate.service_fee_tariff_enabled' => true])` và seed `ServiceFeeRateSeeder`.
- Tài liệu `docs/reports/PROJECT_FACTS.md` sinh ngày 11/12 (HEAD cũ) — không trích số liệu hiện hành từ đây; số liệu mới phải sinh lại sau khi chốt baseline.

## 3. Phạm vi và phi phạm vi

### Trong phạm vi chương trình

| Đợt | Nội dung | Plan |
|---|---|---|
| P0 | Chốt đúng nghiệp vụ tiền & trạng thái cổng | `docs/superpowers/plans/archive/2026-12-19-p0-fee-state-consistency.md` |
| P1 | Gia cố offline & đối soát thanh toán | `docs/superpowers/plans/archive/2026-12-19-p1-offline-payment-resilience.md` |
| P2 | Thiết kế + triển khai hợp đồng vận tải định kỳ (sau khi chốt dữ liệu) | `docs/superpowers/plans/archive/2026-12-19-p2-transport-contract-billing.md` |
| P3 | Thiết kế đa làn/đa bến & an toàn phần cứng (không chạm phần cứng) | `docs/superpowers/plans/archive/2026-12-19-p3-multisite-safety-design.md` |
| Báo cáo | Chốt baseline, sửa claim, bảng đối chiếu định hướng, Q&A | `docs/superpowers/plans/archive/2026-12-19-report-hardening.md` |

### Ngoài phạm vi (ghi rõ là hướng phát triển, không tuyên bố đã làm)

- Lắp đặt thực địa, radar chống hạ cần, đèn tín hiệu, nút khẩn, UPS, 4 làn/2 bến.
- HikCentral / thiết bị thương mại (DS-TCG406-E, BX-C13A, DS-TMG035…).
- POS / chuyển khoản định danh; hợp đồng vận tải được ký với đối tác chưa có dữ liệu thật.
- Tuyên bố đạt ≥98% đọc đúng hoặc 1.000 lượt/bến khi chưa có thực địa.

## 4. Quyết định thiết kế đề xuất (chủ dự án cần duyệt trước khi thực thi)

| ID | Quyết định | Đợt |
|---|---|---|
| D1 | Khi cờ biểu giá bật, admin override tính lại phí phải dùng `ServiceFeeCalculator` + ghi snapshot; `contract_manual`/`error` trả 422, không chuyển paid, không mở cổng; `exempt` chỉ đi qua `payment_method=exempt`. Cờ tắt giữ đường legacy. | P0 |
| D2 | `GateDeductionService` với `service_fee_status` thuộc `contract_manual|error` trả thất bại `SERVICE_FEE_MANUAL_REVIEW`, không đổi trạng thái, không mở cổng. | P0 |
| D3 | Phiên có `mismatch_reason` (điển hình: không có lượt vào) là **manual-review**: không sinh VietQR tự động, webhook từ chối (409), không tự mở; trực ban dùng `payment/confirm` sau khi đối chiếu, audit giữ nguyên. Mức 15.000đ hiện hành chỉ là tạm, chờ chủ dự án chốt. | P0 |
| D4 | Whitelist offline là snapshot thay thế: response hợp lệ → xoá toàn bộ bản cũ rồi chèn bản mới; response lỗi → giữ snapshot cũ. TTL mặc định 24h qua biến `OFFLINE_WHITELIST_MAX_AGE_SEC=86400`; quá hạn → fail-closed `DENY_STALE_WHITELIST`. | P1 |
| D5 | Trả thừa / thu trùng IPN được ghi thành `gate_payment_exceptions` (mở → đã xử lý/bỏ qua), không tự hoàn tiền; admin xem và xử lý có audit. | P1 |
| D6 | Sự kiện ALPR quá TTL 300s vẫn nằm dead-letter; **không auto-post lại**; cung cấp CLI xuất báo cáo để đối soát tay. | P1 |
| D7 | Hợp đồng vận tải định kỳ là miền mới (`transport_contracts`, kỳ thanh toán, xe thuộc hợp đồng). Chưa tự động hoá tới khi chốt dữ liệu thật và spec riêng. | P2 |
| D8 | Đa làn/đa bến: bổ sung `site_id` xuyên suốt; chỉ lập thiết kế + ADR, không sửa schema trong chương trình này nếu chưa có yêu cầu. | P3 |

## 5. Cổng chất lượng (Definition of Done) cho mỗi đợt

- Có test hồi quy được viết trước và thấy FAIL đúng lý do, sau đó PASS.
- Chạy bộ test liên quan + tối thiểu các test full backend liên quan; không để lại test đỏ mới.
- Cập nhật `ARCHITECTURE.md` cho hành vi thay đổi; nếu đổi API/schema/flow liên phân hệ, cập nhật Archify theo quy chuẩn dự án.
- Không viết tay số liệu vào `docs/reports/`; nếu cần số đo, chạy `scripts/generate_report.ps1` sau khi chốt baseline.
- Không đổi các mặc định an toàn: `enabled_gate_types=out`, `allow_close_actions=false`, `auto_close.enabled=false` trừ khi có quyết định riêng bằng văn bản.
- Không commit gộp các thay đổi đang dở của người dùng; chỉ stage file thuộc task sau khi review diff.
- Cuối mỗi đợt: báo cáo ngắn (file đã sửa, test đã chạy, kết quả, rủi ro còn lại) trước khi sang đợt kế.

## 6. Câu hỏi mở

1. Chủ dự án xác nhận D3 (chặn tự động thanh toán phiên mismatch) và mức phí 15.000đ tạm thời?
2. TTL whitelist offline 24h có phù hợp vận hành bến không?
3. P2/P3 có nằm trong thời gian bảo vệ không, hay chỉ dừng ở P0/P1?
4. Dữ liệu hợp đồng vận tải nào có thể mô phỏng được (mã HĐ, kỳ, giá, công nợ) để thiết kế P2?
