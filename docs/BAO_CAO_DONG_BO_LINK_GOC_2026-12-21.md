# ĐỒNG BỘ LINK GỐC — 21/12/2026 17:50–17:56 (+07)

**Link gốc được đồng bộ:** https://docs.google.com/document/d/1zFlWF2ES-TgYbcH2M4KrPLu_ugz-eSoLt8Jvg4fhT5g/edit
**Nguồn nội dung chuẩn:** bản `Bản đồng bộ 21-12-2026` — `1yGeSM_3c3GvpIimV6Kk1LU0bLTrrtK8C2YFV7S42_Jg`.

## Thao tác

1. Backup bản gốc 30/11 trước khi sửa: `1KmVJ8Jdvh7L3-uDs0qI-iMUEJNN5N0sNoVoqgTG28AU` — “LUẬN VĂN TỐT NGHIỆP - VÕ VĂN HƯNG - VKU - BACKUP BẢN GỐC 30-11 trước đồng bộ 21-12-2026”.
2. Xuất bản 21-12 thành DOCX trung gian (`scratch/sync_source_1yGe_21-12_final.docx`, 5.365.953 bytes) rồi ghi vào ĐÚNG file ID gốc `1zFlWF…` qua Drive API `files.update?uploadType=media` — **không tạo file thay thế**.
3. Thử trên bản copy tạm trước (`17wIK…`, đã xoá vào thùng rác sau test): text hash trùng 100%, 37 bảng, 28 ảnh, 1979 paragraph; sau đó mới áp dụng cho file gốc.
4. Không đổi tên file gốc, không đổi URL, không đổi quyền.

## Kết quả xác minh sau đồng bộ

- `gdoc_read` link gốc: **197.632 ký tự** (trước: 122.033; nguồn 21-12: 197.632), không cắt.
- Text hash SHA-256: `dc41003d6369d08b32e2f837820868efa81287d12a4ac0dea1ce6bbb72d074ef` — **trùng tuyệt đối** với bản 21-12.
- Cấu trúc: content 590, **37 bảng, 28 ảnh nhúng, 1.979 paragraph, 28 inlineObjects** — trùng bản 21-12.
- Nội dung cũ đã hết: không còn `PaddleOCR` ở vai trò OCR chính; `FastPlateOCR` có mặt; ghi chú kiểm chứng Luồng 4 không còn.
- `modifiedTime` mới: `2026-12-21T10:55:40.118Z` (17:55:40 +07).
- **Quyền giữ nguyên:** `shared=true`, `anyone → commenter` (như trước), owner vohung20180511@gmail.com; mimeType vẫn `application/vnd.google-apps.document`, URL vẫn `/document/d/1zFlWF…/edit`.
- File forward sẽ dùng link gốc `1zFlWF…` cho mọi chỉnh sửa tiếp; bản 21-12 `1yGeSM…` giữ làm bản đối chiếu, bản backup `11gIl…` là bản trước sửa.
- `confirmMutations` tạm tắt để thực hiện ghi, đã bật lại `true` sau khi hoàn tất.
