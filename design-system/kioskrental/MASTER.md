# Quy chuẩn Giao diện — KioskRental

> ## ⚠️ `app.css` LÀ NGUỒN SỰ THẬT DUY NHẤT
>
> Mọi giá trị **màu, font, bo góc, đổ bóng và khoảng cách** sống trong token của
> `kiosk_rental/resources/css/app.css`. Tệp này **cố ý không chép lại** bất kỳ giá trị nào —
> đó là cách duy nhất để nó không bao giờ lệch khỏi code.
>
> - Cần một giá trị cụ thể? → đọc `app.css`, **không** đọc tệp này.
> - Cần một giá trị **chưa có** token? → thêm token vào `app.css` trước, rồi mới dùng.
> - Tệp này và code bất đồng? → **code thắng**, và phải sửa lại tệp này.
> - Nội dung dưới đây chỉ gồm thứ token **không** diễn đạt được: nguyên tắc, quy ước và checklist.

---

## 1. Nguyên tắc

1. **Token trước, view sau.** View và component không được tự chọn màu, bo góc hay đổ bóng; chỉ dùng token và class có sẵn trong `app.css`.
2. **Component trước, copy-paste sau.** Ưu tiên component dùng chung trong `resources/views/components/`. Thiếu khả năng thì **mở rộng component**, không dán markup vào từng view.
3. **Component dùng chung không tự chọn màu.** Mọi biến thể (primary/success/warning/danger/secondary) phải ánh xạ về token, không dùng palette thô.
4. **Một nguồn cho số liệu.** Số tiền, sản lượng điện nước dùng `.tabular-nums` và canh phải để không giật layout khi số thay đổi.
5. **Motion phải có lý do.** Không `transition-all`; `animate-pulse` chỉ cho trạng thái thực sự đang sống; tôn trọng `prefers-reduced-motion`.
6. **Nền sáng, một brand.** Giao diện hiện là light-only (không có `dark:` variant nào). Đừng thêm dark mode nửa vời — muốn có thì làm thành một hạng mục riêng, đủ cả hệ.
7. **Đổi brand là đổi hai nơi.** Web (`app.css`) và mobile (`mobile_app/lib/core/theme/app_theme.dart`) phải khớp; đổi một bên là lỗi.

## 2. Quy ước tiếng Việt

- Nhãn tiếng Việt có dấu thường **dài hơn** nhãn tiếng Anh tương đương: ưu tiên nhãn ngắn, và luôn kiểm tra ở bề rộng hẹp nhất.
- **Không** viết hoa toàn bộ kèm tracking rộng cho nhãn dài — dấu tiếng Việt bị phá, khó đọc ở cỡ nhỏ.
- Không cắt chữ bằng ellipsis cho nhãn nghiệp vụ (tên kiosk, trạng thái hợp đồng, lý do vi phạm) — cho xuống dòng thay vì cắt.
- Nhãn, nút, tiêu đề ngắn **không** kết thúc bằng dấu chấm. Không dùng dấu chấm than trong giao diện.
- Số tiền: một định dạng thống nhất trong cùng một màn; không trộn kiểu có/không có phần thập phân.
- Không dùng emoji làm icon nhãn — dùng icon vector.
- Không dùng từ thổi phồng trong UI (siêu tốc, đột phá, mượt mà, tuyệt đỉnh…).

## 3. Touch target & vận hành cảm ứng

- Vùng chạm tối thiểu **44×44 CSS px**; nút nhỏ về hình nhưng vùng bấm phải đủ lớn.
- Khoảng cách giữa hai vùng chạm liền kề đủ xa để không bấm nhầm.
- **Không** để hành động bắt buộc chỉ dựa vào `hover` — trên cảm ứng không có hover.
- Focus ring phải nhìn thấy rõ khi thao tác bàn phím.
- Mọi hành động phải có phản hồi tức thì: trạng thái `disabled` và `loading` rõ ràng, chặn bấm hai lần.

## 4. Kiosk ngoài trời tại bốt

- Tương phản chữ/nền tối thiểu **4.5:1**; chữ phụ cũng không được thấp hơn ngưỡng này.
- Tránh nét mảnh, viền nhạt, gradient nhẹ và chữ cỡ nhỏ cho thông tin nghiệp vụ — nắng ngoài trời làm mất hết.
- Ưu tiên diện tích nút lớn và **ít lựa chọn mỗi màn**; nhân viên thao tác nhanh, đứng, có thể đeo găng.
- Trạng thái lỗi/cảnh báo phải đọc được **từ xa và không chỉ bằng màu** — kèm icon và chữ.
- Giảm hiệu ứng chuyển động; máy bốt cấu hình thấp và ánh sáng mạnh.

## 5. Checklist trước bàn giao

- [ ] Không có hex mới hay palette thô (`purple/indigo/violet`, `blue/green/yellow`…) trong view hoặc component
- [ ] Không có emoji làm icon
- [ ] Không dùng `style="..."` inline cho thứ đã có class/token
- [ ] Vùng chạm ≥ 44×44 px
- [ ] Không có hành động nào chỉ dựa vào hover
- [ ] Focus ring hiển thị rõ
- [ ] Số tiền/số liệu dùng `tabular-nums`, canh phải
- [ ] Đã thử ở 375 / 768 / 1024 / 1440 px
- [ ] Không tràn hay cắt chữ tiếng Việt
- [ ] Không `transition-all`, không `animate-pulse` thừa
- [ ] Nếu có đổi brand: đã đối chiếu `app_theme.dart` của mobile
- [ ] Đã dùng component dùng chung thay vì dựng lại markup

## 6. Tra cứu nhanh

| Cần gì | Xem ở đâu |
| :--- | :--- |
| Nhóm token đang có | `--color-*`, `--font-sans`, `--radius-*`, `--shadow-*` trong khối `@theme` của `app.css` |
| Màu, font, bo góc, đổ bóng, khoảng cách | `kiosk_rental/resources/css/app.css` (khối `@theme`) |
| Tiện ích số liệu / GPU / skeleton | `.tabular-nums`, `.gpu-accelerated`, `.shimmer-skeleton` trong `app.css` |
| Component dùng chung | `kiosk_rental/resources/views/components/` |
| Theme mobile | `mobile_app/lib/core/theme/app_theme.dart` |
| Số liệu đo của dự án | `docs/reports/PROJECT_FACTS.md` |
| Quy chuẩn gốc của dự án | `AGENTS.md` |

## 7. Override theo trang

Nếu có `design-system/kioskrental/pages/<ten-trang>.md`, tệp đó được phép **override quy ước bố cục/nội dung** của trang đó. Nó **không** được override giá trị token — token vẫn chỉ nằm ở `app.css`.

Thư mục `pages/` hiện **rỗng**.
