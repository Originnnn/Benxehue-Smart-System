# Sổ tay Lỗi Thực địa — Mobile App (`bxh-mobile-flutter`)

> Tài liệu này lưu trữ **các sự cố, ngoại lệ vận hành và bài học thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-mobile-flutter` bắt buộc đọc tệp này trước khi thiết kế hoặc sửa luồng điều hướng, thanh toán, đồng bộ offline và thông báo.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-MOBILE-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Thiết bị, phiên bản Android/iOS, chất lượng mạng (4G/Wi-Fi bến), thời điểm và thao tác của nhân viên/tiểu thương
- **Triệu chứng**: Ứng dụng hiển thị gì / rớt ở khâu nào (`navigation`, `api`, `offline`, `push`, `qr`)
- **Nguyên nhân gốc**: Lý do kỹ thuật hoặc nghiệp vụ thực tế
- **Quy tắc xử lý bắt buộc**: Bất biến mới phải giữ khi sửa code
- **Cách kiểm chứng**: Tên test trong `mobile_app/test/` hoặc bước kiểm tra thủ công trên máy thật

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-MOBILE-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Nhân viên ghi chỉ số điện nước tại bốt khi mất Wi-Fi bến, hoặc tiểu thương mở app lúc mạng 4G chập chờn.
- **Triệu chứng**: Ví dụ: Bản nháp không đồng bộ, tab bị ẩn sai vai trò, hoặc mã VietQR quay mãi không cập nhật số dư.
- **Nguyên nhân gốc**: Mô tả nguyên nhân thực tế quan sát được (mạng, thiết bị, thao tác sai).
- **Quy tắc xử lý bắt buộc**: Bất biến cần áp dụng (ví dụ: cấm xoá nháp lỗi, cấm poll dày).
- **Cách kiểm chứng**: Tên test trong `mobile_app/test/...` hoặc bước tái hiện trên thiết bị.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (cập nhật 2026-12-22)**: Chưa có dữ liệu chạy thử trên thiết bị thật tại bến; hiện mới kiểm thử bằng `flutter test` (**24 tệp · 151 test** tại 2026-12-22 — xem [PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md)) trên môi trường phát triển. Chuyên gia phải lưu ý hành vi mạng thật (4G chập chờn, Wi-Fi bến quá tải), thời lượng pin/khởi động nguội và luồng push notification trên thiết bị thật **chưa được kiểm chứng thực tế**.
