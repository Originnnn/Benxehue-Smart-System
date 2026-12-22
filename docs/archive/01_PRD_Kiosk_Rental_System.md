# PRD Kiosk Rental Management System

> ⚠️ **LƯU TRỮ LỊCH SỬ — SUPERSEDED (2026-12-22).** Bản gốc `docs/01_PRD_Kiosk_Rental_System.md` (2026-07-17) là thiết kế ban đầu, **không còn là nguồn sự thật**; giữ lại để đối chiếu lịch sử. 
> Nguồn hiện hành: [ARCHITECTURE.md](../../ARCHITECTURE.md) · [PROJECT_STATUS.md](../../PROJECT_STATUS.md) · [docs/wiki/README.md](../wiki/README.md) (bám code) · [PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (số đo máy sinh) · [docs/04_API_Contract.md](../04_API_Contract.md).


## 1. Mục tiêu sản phẩm
Xây dựng web application quản lý cho thuê kiosk tại bến xe, tập trung vào quy trình từ xem sơ đồ bến, chọn kiosk, gửi yêu cầu thuê, xử lý yêu cầu, tạo hợp đồng, theo dõi thanh toán và báo cáo cho lãnh đạo. Hệ thống không bao gồm quản lý quầy vé.

## 2. Phạm vi MVP
- Public portal xem sơ đồ bến, danh sách kiosk, chi tiết kiosk và gửi yêu cầu thuê.
- Upload tài liệu kèm captcha và email xác nhận.
- Inbox xử lý yêu cầu cho nhân viên, gán người xử lý và theo dõi timeline trao đổi.
- Tạo hợp đồng từ yêu cầu, quản lý lịch thanh toán và ghi nhận thanh toán.
- CRUD kiosk, quản lý vị trí trên sơ đồ và trạng thái trống/đặt/đang thuê.
- CRUD người dùng, gán role, reset mật khẩu, audit logs.
- Dashboard báo cáo cho lãnh đạo, export CSV/PDF.
- RBAC, audit log, API skeleton và tài liệu triển khai.

## 3. Tác nhân
- Khách hàng: xem thông tin kiosk, gửi yêu cầu thuê, theo dõi trạng thái yêu cầu.
- Nhân viên: tiếp nhận, xử lý yêu cầu, tạo hợp đồng, ghi nhận thanh toán, cập nhật vận hành.
- Admin: quản lý tài khoản người dùng, phân quyền, reset mật khẩu, xem audit log.
- Lãnh đạo: chỉ xem báo cáo và dashboard tình trạng kiosk.

## 4. Luồng nghiệp vụ chính
1. Khách hàng xem sơ đồ bến và chọn kiosk.
2. Khách hàng gửi yêu cầu thuê kèm hồ sơ.
3. Nhân viên tiếp nhận, gán xử lý, cập nhật trạng thái và trao đổi theo timeline.
4. Khi yêu cầu được duyệt, nhân viên tạo hợp đồng.
5. Hệ thống theo dõi lịch thanh toán và ghi nhận thanh toán.
6. Lãnh đạo xem dashboard báo cáo và export dữ liệu.

## 5. Yêu cầu chức năng chính
- Xem sitemap và danh sách kiosk theo trạng thái/khu vực.
- Xem chi tiết kiosk với giá, ảnh, mô tả, vị trí.
- Tạo yêu cầu thuê với validate bắt buộc, captcha, file upload.
- Danh sách yêu cầu có filter, sort, pagination.
- Tạo và quản lý hợp đồng, thanh toán, nhắc hạn.
- CRUD kiosk và user, audit log các hành động nhạy cảm.
- Dashboard báo cáo doanh thu, occupancy, funnel, export CSV/PDF.

## 6. Phi chức năng
- Bảo mật bằng JWT access + refresh token.
- HTTPS bắt buộc, RBAC trên mọi endpoint nội bộ.
- Cache sitemap, pagination cho các danh sách dài.
- File upload giới hạn dung lượng, whitelist mime type, virus scan.
- Backup dữ liệu hằng ngày và triển khai trên staging trước production.

## 7. Tiêu chí nghiệm thu tổng quát
- Người dùng public có thể gửi yêu cầu thuê thành công.
- Nhân viên xử lý được request, tạo được hợp đồng và ghi nhận thanh toán.
- Admin quản lý được user và audit log.
- Lãnh đạo xem được dashboard và export báo cáo.
- Hệ thống có schema, API skeleton, seed data và tài liệu triển khai đầy đủ.
