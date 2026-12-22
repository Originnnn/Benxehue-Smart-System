# KHÔI PHỤC ĐỊNH DẠNG GỐC SAU ĐỒNG BỘ — 21/12/2026

**Tài liệu:** link gốc `1zFlWF2ES-TgYbcH2M4KrPLu_ugz-eSoLt8Jvg4fhT5g`.
**Yêu cầu:** chỉ thay nội dung; định dạng khôi phục như bản gốc trước đồng bộ (backup `1KmVJ8…`).

## Đã làm

- Đọc `documentStyle` và `namedStyles` từ backup gốc 30/11 (`1KmVJ8…`) và áp lại lên file gốc bằng Docs API `batchUpdate` (10 request: 1 updateDocumentStyle + 9 updateNamedStyle).
- Khôi phục lề gốc: top/bottom/right = 56.7pt, left = 85.04pt (thay vì 70.85/99.2 của bản 21-12); giữ pageSize A4 và marginHeader/Footer 36pt.
- Khôi phục toàn bộ Named Styles gốc: NORMAL_TEXT 13pt Times New Roman, TITLE 18pt Times New Roman, HEADING_1 16pt, H2 14pt, H3–H6 13pt — bỏ màu xanh/heading mới của bản 21-12; line spacing cấp style về 115%.
- Nội dung và ảnh KHÔNG bị thay đổi: cùng text SHA-256 `dc41003d6369d08b32e2f837820868efa81287d12a4ac0dea1ce6bbb72d074ef`, 197.632 ký tự, 37 bảng, 28 ảnh.
- API từ chối trường `useCustomHeaderFooterMargins` (không cho set); giá trị còn true nhưng marginHeader/Footer vẫn 36pt như cũ, không khác hiển thị.
- Một số định dạng trực tiếp (alignment/lineSpacing) của các đoạn mới theo cấu trúc bản 21-12 vẫn còn — vì nội dung mới dài hơn/có đoạn mới nên không thể map từng đoạn 1:1 sang bản 30/11.

## Trạng thái

- `documentStyle` hiện khớp backup gốc (trừ `useCustomHeaderFooterMargins`: true — không ghi được qua API).
- Named styles khớp backup; chỉ khác mặc định vô hại `pageBreakBefore=false` không trả về.
- Link gốc vẫn `shared=true`, `anyone → commenter`, cùng URL/ID.

---

## Đợt bổ sung (18:10–18:16) — khôi phục định dạng đoạn theo bản gốc

- Nhận xét lần trước chỉ khôi phục cấp tài liệu (`documentStyle` + named styles), chưa khôi phục định dạng đoạn trực tiếp.
- Áp lại theo quy ước bản backup 30/11: 16 H1 (căn giữa, 130%, trước 16pt, sau 10pt, pageBreakBefore); 129 H2–H5 (130%, 10/4pt); 125 đoạn thân dài ≥200 ký tự (căn đều JUSTIFIED, 135%, thụt đầu dòng 36pt, sau 4pt); 73 bullet (JUSTIFIED 135%, spacingMode COLLAPSE_LISTS); 55 caption (căn giữa, 115%, 4/6pt).
- Với 712 đoạn có chữ trùng khớp tuyệt đối bản 30/11 (126 ngoài bảng + 586 trong bảng): chép lại đúng `paragraphStyle` cũ (bỏ pageBreakBefore cho ô bảng theo API).
- Tổng cộng 383 + 126 + 586 yêu cầu `updateParagraphStyle`; mọi batch HTTP 200.
- Text hash vẫn `dc41003d6369d08b32e2f837820868efa81287d12a4ac0dea1ce6bbb72d074ef` — 197.632 ký tự, 37 bảng, 28 ảnh; không đổi nội dung.
- Sau bổ sung: alignment = START 1372 / JUSTIFIED 201 / CENTER 293 (trước bổ sung: START 1397 / JUSTIFIED 198 / CENTER 271; bản gốc 30/11 ~ START 1028 / JUSTIFIED 434 / CENTER 362 trên nội dung ngắn hơn).
- Giới hạn còn lại: các đoạn mới/viết lại không có đối tượng tương ứng trong bản 30/11 nên vẫn theo trật tự 21-12; hàng bảng đã khôi phục cho phần text trùng khớp.
