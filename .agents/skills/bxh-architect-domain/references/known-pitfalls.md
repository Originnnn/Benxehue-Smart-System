# Sổ tay Lỗi Thực địa — Kiến trúc & Nghiệp vụ Tổng thể (`bxh-architect-domain`)

> Tài liệu này lưu trữ **các sự cố, ngoại lệ vận hành và bài học thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-architect-domain` bắt buộc đọc tệp này trước khi thay đổi topology, hợp đồng giữa service hoặc sinh lại sơ đồ kiến trúc.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-ARCH-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Thời điểm, phân hệ liên quan, môi trường (bốt cổng / cloud / lab)
- **Triệu chứng**: Hệ quả quan sát được (service không gọi được nhau, lệch số liệu, barie không mở...)
- **Nguyên nhân gốc**: Lý do kiến trúc hoặc cấu hình thực tế
- **Quy tắc xử lý bắt buộc**: Bất biến kiến trúc phải giữ từ nay
- **Cách kiểm chứng**: Lệnh/sơ đồ/test chứng minh không tái diễn

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-ARCH-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Đổi địa chỉ IP của PC bốt cổng khi triển khai tại bến, hoặc chuyển backend từ máy lab sang cloud.
- **Triệu chứng**: Ví dụ: AI service vẫn POST về IP cũ; mobile không đăng nhập được; sơ đồ kiến trúc vẫn thể hiện luồng đã bỏ.
- **Nguyên nhân gốc**: Mô tả nguyên nhân thực tế (cấu hình phân tán, tài liệu không cập nhật).
- **Quy tắc xử lý bắt buộc**: Bất biến phải giữ (ví dụ: mọi thay đổi port/host phải rà đủ 4 service + sơ đồ).
- **Cách kiểm chứng**: Lệnh kiểm tra hoặc sơ đồ Archify đã cập nhật.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-12)**: Chưa có sự cố kiến trúc nào được ghi nhận từ vận hành thật tại bến; các ràng buộc hiện có trong `codebase-map.md` được rút ra từ **đọc mã nguồn và tài liệu**, chưa qua đối chứng thực địa. Chuyên gia phải nêu rõ mức tin cậy khi trích dẫn các ràng buộc này.
