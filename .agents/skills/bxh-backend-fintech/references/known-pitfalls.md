# Sổ tay Lỗi Thực địa — Backend & Fintech (`bxh-backend-fintech`)

> Tài liệu này lưu trữ **các sự cố, ngoại lệ vận hành và bài học thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-backend-fintech` bắt buộc đọc tệp này trước khi thiết kế hoặc sửa logic tài chính, webhook, hợp đồng và công nợ.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-FIN-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Hoàn cảnh phát sinh (ngân hàng nào, giờ cao điểm, thao tác kế toán/trực ban...)
- **Triệu chứng**: Biểu hiện thực tế quan sát được
- **Nguyên nhân gốc**: Lý do kỹ thuật hoặc nghiệp vụ thực tế
- **Quy tắc xử lý bắt buộc**: Bất biến mới phải giữ khi viết/sửa code
- **Cách kiểm chứng**: Test case hoặc bước đối soát để chứng minh không tái diễn

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-FIN-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Chuyển khoản ngân hàng ngoài giờ hoặc nội dung thiếu/thừa ký tự từ app ngân hàng của nhà xe.
- **Triệu chứng**: Webhook nhận tiền nhưng trạng thái đơn/ví không khớp ngay.
- **Nguyên nhân gốc**: Format nội dung chuyển khoản thực tế bị biến đổi hoặc webhook gửi trễ/lặp.
- **Quy tắc xử lý bắt buộc**: Mô tả quy tắc chuẩn hóa/đối soát bắt buộc.
- **Cách kiểm chứng**: Tên test trong `tests/Feature/...` hoặc quy trình đối soát.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-08)**: Chưa có dữ liệu đối soát thực địa; hiện mới test trên môi trường sandbox. Chuyên gia phải lưu ý các biến thể nội dung chuyển khoản và độ trễ IPN ngân hàng thật chưa được kiểm chứng thực tế.
