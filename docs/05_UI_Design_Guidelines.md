# UI Design Guidelines

> ⚠️ Bản cũ (2026-07-17). Nguồn hiện hành cho UI/design tokens: skill `.agents/skills/bxh-ui-ux/SKILL.md` và `references/codebase-map.md`; màu primary hiện tại là Emerald `#006C53`.

## 1. Mục tiêu giao diện
Giao diện cần rõ ràng, chuyên nghiệp, thiên về vận hành nghiệp vụ, ưu tiên đọc nhanh dữ liệu, thao tác ít bước và phù hợp với lãnh đạo, nhân viên vận hành lẫn khách hàng public.

## 2. Định hướng phong cách
- Business dashboard tối giản, gọn, có nhịp điệu thị giác rõ.
- Tách bạch public portal và khu vực nội bộ bằng bố cục, màu và mật độ thông tin.
- Ưu tiên tính thực dụng hơn hiệu ứng phức tạp.
- Biểu đồ và số liệu phải đọc được ngay trong 1 đến 2 giây.

## 3. Hệ thống màu
- Primary: xanh dương hoặc xanh teal để thể hiện tính tin cậy.
- Secondary: xám trung tính cho nền và bảng.
- Success: xanh lá.
- Warning: vàng cam.
- Danger: đỏ.
- Tránh dùng quá nhiều màu cạnh tranh trên cùng một màn hình.

## 4. Typography
- Dùng font sans serif hiện đại, dễ đọc trên dashboard.
- Heading rõ cấp độ, body text đủ tương phản.
- Số liệu KPI cần nổi bật hơn phần mô tả.

## 5. Layout
### Public portal
- Hero nhẹ, có sơ đồ bến nổi bật.
- Danh sách kiosk dạng card hoặc bảng lọc nhanh.
- Màn chi tiết kiosk có ảnh, giá, trạng thái, thông số và CTA gửi yêu cầu.

### Internal portal
- Sidebar điều hướng rõ ràng.
- Header chứa search, notification, profile.
- Mỗi màn hình nên có filter bar, KPI strip, bảng dữ liệu và action zone.

### Leadership dashboard
- KPI cards ở đầu.
- Biểu đồ doanh thu, occupancy, funnel và top zones.
- Bộ lọc thời gian cố định rõ ràng.

## 6. Sitemap interaction
- Sitemap dùng background raster và overlay JSON tọa độ kiosk.
- Hover hiển thị tooltip trạng thái và giá.
- Click mở panel chi tiết kiosk.
- Chế độ admin cho phép kéo thả và lưu vị trí.

## 7. Component guidelines
- Table cần hỗ trợ sort, filter, pagination.
- Form cần có inline validation và trạng thái loading.
- Modal chỉ dùng cho thao tác ngắn.
- Timeline cần hiển thị trạng thái theo thứ tự thời gian.
- Badge trạng thái phải nhất quán toàn hệ thống.

## 8. Accessibility
- Tương phản màu đạt mức đọc tốt.
- Có focus state cho mọi control.
- Không phụ thuộc màu sắc để truyền tải trạng thái.
- Tooltip và label phải có nội dung thay thế cho biểu tượng.

## 9. Responsive behavior
- Public portal phải dùng tốt trên mobile.
- Dashboard nội bộ ưu tiên desktop nhưng vẫn co giãn tốt ở tablet.
- Bảng lớn cần có horizontal scroll có kiểm soát.

## 10. Export and reporting
- Màn báo cáo cần hiển thị bộ lọc áp dụng hiện tại trước khi export.
- CSV/PDF phải giữ đúng ngữ cảnh thời gian, khu vực và chỉ số đã lọc.
