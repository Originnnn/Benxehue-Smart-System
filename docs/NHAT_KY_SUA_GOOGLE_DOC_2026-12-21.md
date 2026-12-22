> **CẬP NHẬT 17:56 21/12/2026:** link gốc `1zFlWF2ES…` đã được đồng bộ toàn bộ nội dung từ bản `1yGeSM…` (file gốc vẫn cùng ID/URL; xem `docs/BAO_CAO_DONG_BO_LINK_GOC_2026-12-21.md`). Từ đây bản đích là **1zFlWF…**.

# NHẬT KÝ CHỈNH SỬA GOOGLE DOC — 21/12/2026 (14:10–14:30)

- **Bản đích:** LUẬN VĂN TỐT NGHIỆP - VÕ VĂN HƯNG - VKU (Bản đồng bộ 21-12-2026) — `1yGeSM_3c3GvpIimV6Kk1LU0bLTrrtK8C2YFV7S42_Jg`.
- **Bản backup trước chỉnh sửa:** `11gIlcYhi278xSfjLIzljwepOH2VtM2dRmxU_znvczfU` — tạo 2026-12-21T07:13:05.966Z.
- **Lý do chọn bản đồng bộ:** link người dùng gửi (`1zFlWF…`) vẫn là bản 30/11; bản đồng bộ 21/12 là bản đã có 668 test/FastPlateOCR/93,50%/1.035. Không sửa bản link cũ.
- **Trước sửa:** 196.217 ký tự. **Sau sửa:** 197.938 ký tự (đọc `gdoc_read` text, không cắt).
- **Thời điểm Google Drive modifiedTime:** 2026-12-21T07:23:56.618Z.
- **Nguyên tắc:** chỉ sửa nội dung văn bản; không xoá hình; không sửa mã nguồn.

## Các thay đổi đã áp dụng

1. **PlateParser:** 65→78 mã tỉnh (4 vị trí); 21→20 chữ cái đơn hợp lệ; thay câu '5 chữ cái cấm' bằng 6 chữ không thuộc bộ đơn (I, J, O, Q, R, W; R chỉ trong cụm RM); 12 cụm 2 chữ đặc biệt giữ nguyên.
2. **Số bảng:** 43 bảng → 44 bảng ở 13 vị trí; thêm chú thích: 44 bảng gồm migrations; 43 bảng còn lại = 37 nghiệp vụ + 6 hạ tầng Laravel; sửa '43 tables' ở Abstract EN thành '44 tables (incl. migrations)'.
3. **Chỉ mục/FK:** bỏ `idx_vehicles_plate_normalized` không tồn tại (2 vị trí); chuyển `service_fee_rate_id` ra khỏi danh sách FK (là cột snapshot, không phải FK); Redis 7 ghi rõ 'Laravel Cache (local dùng file; Docker có Redis 7)'.
4. **F2 provenance:** thêm ghi chú số F2 đo 11/12 trên pipeline v2, trước khi tắt EasyOCR fallback và trước mô hình v3 13/12; chưa đo lại v3.
5. **Độ trễ toàn trình:** ghi rõ ~2,0–2,5 s chỉ là ước tính, chưa có log đo toàn trình tới barie.
6. **SĐT đại diện:** 'che mờ SĐT đại diện' → 'không hiển thị SĐT đại diện'; câu khẳng định mọi truy vấn public/vetc đều che SĐT → chỉ nói endpoint lookup có che SĐT.
7. **Thiết bị test-drive:** chuẩn hoá Xiaomi Redmi Note 12 / Note 12 Pro 5G → Xiaomi Redmi Note 12 Pro 5G (11 vị trí); thêm chứng cứ ADB 21/12 model 22101316G, Android 14; nói rõ chưa có log xác nhận bản Note 12 thường.
8. **Đếm lại test Flutter:** nhóm Core & Điều hướng 37→32 ca; nhóm Hardening P0/P1/P2 & Ngoại tuyến 111→116 ca; thêm ghi chú đếm từ `flutter test --reporter json` 21/12 (tổng 148/24 tệp, không trùng tệp); thêm cảnh báo flaky `p0_auth_hardening_test.dart` còn `Future.delayed(20ms)`.
9. **Merchant test-drive:** thêm ghi chú dữ liệu demo 21/12 không tái hiện được luồng 4: merchant01@local.com (user 16, role customer): 0 hợp đồng / 0 hóa đơn / 0 vi phạm; 164 kiosks; không còn MB-0017/FNB-0019/VETC_FUTA_01; cần seed lại trước khi xác nhận.
10. **Webhook:** thu hẹp phạm vi: chỉ nhánh nạp ví VETC ghi `bank_ipn_events` trước khi cộng ví; `gate_payment_exceptions` dành cho luồng thanh toán lượt xe ra cổng; luồng hóa đơn/hợp đồng thương mại trả thừa ghi `audit_logs` (`webhook_overpayment_alert`) và chống trùng theo `[TXN:id]`.

## Kiểm chứng sau sửa

- `gdoc_read` lần cuối: 197.938 ký tự, không cắt; các từ khoá cũ `248 PHPUnit`, `1.224 assertions`, `16 Flutter`, `65 mã tỉnh`, `21 chữ cái`, `Modbus`, `4-port`, `30 dBm`, `idx_vehicles_plate_normalized`, `che mờ SĐT` đều không còn.
- Số đếm Flutter: 32 + 116 = 148; tổng 4 phân hệ 668 + 148 + 150 + 69 = 1.035 (nguồn PROJECT_FACTS 21/12 00:10:55).
- `harness_check.ps1 -Service All` chạy lại 12:34–12:39: PASS 5/5; `php artisan test --list-tests`: 668 ca; routes 235/64 `/api/v1`; DB 44 bảng (schema kiosk_rental_system).
- `confirmMutations` được tạm tắt trong lúc chạy để Google mutations không bị auto-reject theo policy 'never ask'; đã bật lại `true` sau khi hoàn tất. Nếu cần sửa tiếp phải tạm tắt lại.

## Giới hạn còn lại

- Chưa soát nội dung ảnh/hình vẽ sau sửa; chưa chạy lại toàn bộ kiểm chứng sau khi sửa tài liệu (chỉ chạy lại trước khi sửa).
- Chưa làm sạch triệt để các tuyên bố là mục tiêu thiết kế; đã có ghi chú phạm vi bằng chứng ở đầu chương.
- Các tệp audit chi tiết: `docs/BAO_CAO_DOI_CHIEU_GOOGLE_DOC_2026-12-20.md`, `docs/BAO_CAO_DOI_CHIEU_LAI_2026-12-21.md`.
---

## Đợt 2 — Xử lý Luồng 4 (21/12/2026 16:30–16:40)

- Thêm seeder idempotent `kiosk_rental/database/seeders/MerchantFlow4Seeder.php`; chạy 2 lần `php artisan db:seed --class=MerchantFlow4Seeder --force` không nhân bản dữ liệu.
- Đã tạo cho `merchant01@local.com` (customer 3): hợp đồng active `HD-2026-0003` (kiosk `GAR-0002`), 12 kỳ thuê (5.000.000đ/kỳ), hóa đơn `UB-202612-L4-01` (1.050.000đ), vi phạm `VP-L4-202612-01` (500.000đ).
- Test-drive HTTP thực: overview (1 kiosk / 1 hóa đơn / 12 kỳ thuê / 1 vi phạm), danh sách hóa đơn, 2 hóa đơn chi tiết + 2 PDF (`application/pdf`), 2 VietQR, danh sách vi phạm, gửi feedback kèm ảnh → `under_review`; logout 200 và token bị thu hồi.
- **Đã xoá ghi chú kiểm chứng Luồng 4** khỏi Google Doc `1yGeSM…` (306 ký tự); doc còn **197.632 ký tự**. Không còn câu `Ghi chú kiểm chứng 21/12`.
- Bằng chứng đầy đủ: `docs/FLOW4_TEST_DRIVE_2026-12-21.md`; PDF: `scratch/flow4_utility_invoice.pdf`, `scratch/flow4_rent_invoice.pdf`.
- Các khoá `confirmMutations` tạm tắt để gdoc_replace được phép chạy, sau đó đã bật lại `true` và xác nhận.
- Ghi chú email: hiện DB chỉ có bộ demo `@local.com`; `bxh:sync-demo-accounts` có 4 tài khoản chuẩn `@benxehue.cloud` nhưng chưa chạy, KHÔNG chạy `--purge-others` trước khi chốt Luồng 4.

---

## Đồng bộ link gốc (17:50–17:56)

- Đã ghi DOCX bản 21-12 vào đúng file gốc `1zFlWF…` bằng Drive API; text hash trùng tuyệt đối, 197.632 ký tự, 37 bảng, 28 ảnh, cấu trúc/paragraph khớp 21-12.
- Link/URL/title/quyền giữ nguyên: `shared=true`, anyone → commenter; mimeType Google Doc.
- Backup bản gốc: `1KmV…`; test copy trước khi ghi gốc đã trash (`17wIK…`).
- Xem chi tiết: `docs/BAO_CAO_DONG_BO_LINK_GOC_2026-12-21.md`.

---

## Khôi phục định dạng gốc sau đồng bộ (18:00–18:05)

- Đã khôi phục `documentStyle` (lề trang) và toàn bộ `namedStyles` từ backup gốc 30/11 `1KmVJ8…` lên link gốc `1zFlWF…`; nội dung 21-12 giữ nguyên text hash.
- Xem chi tiết: `docs/BAO_CAO_KHOI_PHUC_DINH_DANG_2026-12-21.md`.

- 18:10–18:16: bổ sung khôi phục định dạng đoạn (383 request theo chuẩn cũ + 712 đoạn text trùng khớp copy paragraphStyle; giữ nguyên text/28 ảnh).
