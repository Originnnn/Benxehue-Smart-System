# Sổ tay Lỗi Thực địa — Giao diện & Trải nghiệm (`bxh-ui-ux`)

> Tài liệu này lưu trữ **các sự cố, ngoại lệ vận hành và bài học thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-ui-ux` bắt buộc đọc tệp này trước khi sửa token, component hoặc bố cục màn hình.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-UI-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Thiết bị/màn hình (kiosk cảm ứng, điện thoại nhân viên, PC bốt), ánh sáng (nắng chói ngoài trời / trong nhà), trình duyệt, thao tác người dùng
- **Triệu chứng**: Người dùng thấy gì / bấm không được gì / chữ tràn ở đâu
- **Nguyên nhân gốc**: Lý do thiết kế hoặc CSS thực tế
- **Quy tắc xử lý bắt buộc**: Bất biến giao diện phải giữ từ nay
- **Cách kiểm chứng**: Màn hình/kích thước cần thử lại hoặc test cụ thể

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-UI-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Nhân viên trực ban thao tác trên kiosk cảm ứng ngoài nắng, đeo găng tay.
- **Triệu chứng**: Ví dụ: Không bấm trúng nút, chữ nhãn tiếng Việt bị cắt, bảng số tiền khó đọc.
- **Nguyên nhân gốc**: Mô tả nguyên nhân thực tế (kích thước vùng chạm, tương phản, bố cục).
- **Quy tắc xử lý bắt buộc**: Bất biến cần áp dụng (ví dụ: vùng chạm ≥ 44px, tương phản ≥ 4.5:1).
- **Cách kiểm chứng**: Kích thước màn hình và bước thử lại trên thiết bị.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-12)**: **Chưa có** lần kiểm thử giao diện nào trên thiết bị thật tại bến (kiosk cảm ứng ngoài trời, điện thoại nhân viên, PC bốt). Toàn bộ nhận định hiện tại đến từ **đọc mã Blade/CSS và quét tĩnh**, chưa có ảnh chụp hay đo tương phản thực tế. Chuyên gia phải nêu rõ điều này mỗi khi báo cáo, và không được tuyên bố "giao diện đã đạt" khi chưa có bằng chứng hình ảnh.

- **Cập nhật (2026-12-12, phiên Pass 1)**: đã có **đo tương phản thật tại runtime** bằng Playwright/Chromium (đăng nhập, dựng 3 màn, đọc computed style + quy đổi màu qua canvas để xử lý `oklch()` của Tailwind 4). Ảnh chụp có lưu nhưng **agent không đọc được ảnh** (model text-only) — nên mọi kết luận dưới đây dựa trên **số đo**, không dựa trên quan sát hình.

---

### PITFALL-UI-01 — Một class phục vụ hai nền thì tuyệt đối không đổi hàng loạt
- **Mã sự cố**: `PITFALL-UI-01 — Đổi `text-slate-400` sang một token duy nhất làm hỏng nền tối`
- **Mức độ tin cậy**: `Quan sát sơ bộ` — xác nhận bằng **đo runtime trong phiên**, chưa phải thực địa
- **Điều kiện thực địa**: `text-slate-400` được dùng cho chữ muted ở **cả** bề mặt sáng (`#ffffff`, `#f7f9fb`, `#f9fafb`) **và** bề mặt tối (`#0f172b`, `#1d293d`, sidebar `#1e293b`) — 465 chỗ trên 39 tệp
- **Triệu chứng**: Thay hàng loạt `text-slate-400` → `text-textLight` (`#6B7280`) làm chữ trên nền sáng đạt 4.83:1 (tốt), nhưng chữ trên nền tối **tụt từ 5.56:1 xuống 3.69:1** — trượt AA; đo lại mới phát hiện
- **Nguyên nhân gốc**: Một class duy nhất bị dùng cho hai loại bề mặt có nhu cầu tương phản ngược nhau. Thay máy móc theo tên class là sai vì **ngữ cảnh nền** mới quyết định token đúng
- **Quy tắc xử lý bắt buộc**: Phải phân loại theo **nền của từng chỗ** rồi mới đổi: nền sáng → `text-textLight`, nền tối → `text-textMutedOnDark`. Chỗ không xác định được nền thì **liệt kê để duyệt, không đoán**. Cấm regex hàng loạt cho class đa ngữ cảnh
- **Cách kiểm chứng**: Đo lại tương phản runtime và tách riêng nhóm nền sáng / nền tối. Bài học phụ: phép đo đầu tiên báo `transition-property: all` trên 3.100+ phần tử là **sai** — đó là giá trị khởi tạo CSS (`duration: 0s`); số thật chỉ 40. Và `oklch()` của Tailwind 4 phải quy đổi qua canvas trước khi tính tương phản
