# Sổ tay Lỗi Thực địa — QA, Harness & Dữ liệu Đo (`bxh-qa-auditor`)

> Tài liệu này lưu trữ **các sự cố, ngoại lệ vận hành và bài học thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-qa-auditor` bắt buộc đọc tệp này trước khi kết luận "đã đạt" hoặc trích số liệu cho luận văn.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-QA-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Máy chạy, phiên bản toolchain, thời điểm, lệnh đã dùng
- **Triệu chứng**: Harness/test báo gì (exit code, service nào đỏ, log nào)
- **Nguyên nhân gốc**: Lý do thực tế (môi trường, thiếu dependency, xung đột tiến trình...)
- **Quy tắc xử lý bắt buộc**: Cách chạy/kiểm chứng đúng từ nay
- **Cách kiểm chứng**: Lệnh tái hiện và output mong đợi

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-QA-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Chạy `harness_check.ps1` trên PC bốt cổng khi đang có tiến trình IDE giữ file.
- **Triệu chứng**: Ví dụ: Một nhánh treo lâu bất thường, hoặc báo PASS nhưng exit code khác 0.
- **Nguyên nhân gốc**: Mô tả nguyên nhân thực tế.
- **Quy tắc xử lý bắt buộc**: Bất biến khi chạy harness (ví dụ: không pipe output qua `Out-String`).
- **Cách kiểm chứng**: Lệnh chạy lại và exit code mong đợi.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (cập nhật 2026-12-22)**: Lần chạy harness gần nhất (Phase 2, 2026-12-22) xanh ở máy phát triển với **5 nhánh** (Backend, Mobile — gồm `dart analyze` + `flutter test`, AI, Edge — **6 suite**, Archify). Số case hiện hành đọc từ [PROJECT_FACTS.md](../../../../docs/reports/PROJECT_FACTS.md); không chép tay vào đây. **Chưa** có lần chạy nào trên PC bốt cổng thật với phần cứng đang hoạt động; toàn bộ kết quả hiện tại đến từ máy phát triển. Chuyên gia không được tuyên bố "đã kiểm chứng thực địa" chỉ dựa trên các lần chạy này.
