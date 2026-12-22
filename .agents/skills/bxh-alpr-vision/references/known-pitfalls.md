# Sổ tay Lỗi Thực địa — AI Vision & ALPR (`bxh-alpr-vision`)

> Tài liệu này lưu trữ **các sự cố ánh sáng, thời tiết, góc camera và biển số thực tế tại cổng Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-alpr-vision` bắt buộc đọc tệp này trước khi tinh chỉnh ngưỡng OCR, CLAHE/glare, tracker hay ROI.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-ALPR-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Thời điểm (ngày/đêm/mưa), loại xe, mức lóa đèn pha hoặc góc tiếp cận thực tế
- **Triệu chứng**: Biển số bị đọc sai thành gì / rớt ở khâu nào (`detector`, `ocr`, `tracker`, `roi`)
- **Nguyên nhân gốc**: Lý do hình ảnh hoặc cấu hình thực tế
- **Quy tắc xử lý bắt buộc**: Ngưỡng/bước xử lý cần giữ hoặc tuyệt đối không được nới lỏng
- **Cách kiểm chứng**: Clip test trong `datasets/hue_gate_night_eval/` hoặc test case cụ thể

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-ALPR-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Quan sát sơ bộ`
- **Điều kiện thực địa**: Ví dụ: Xe khách bật đèn pha ban đêm hoặc biển số bám bùn/mưa tại cổng vào.
- **Triệu chứng**: Sai ký tự ở mức nào, hay bị `UNVERIFIED` / nhầm biển.
- **Nguyên nhân gốc**: Mô tả nguyên nhân thực tế quan sát được tại bến.
- **Quy tắc xử lý bắt buộc**: Ràng buộc thuật toán hoặc ngưỡng cần áp dụng.
- **Cách kiểm chứng**: Tên clip benchmark hoặc test trong `test_alpr.py`.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-08)**: Chưa test ngoài thực tế tại cổng bến; hiện mới kiểm thử bằng ảnh/video mẫu. Chuyên gia không được suy diễn tỷ lệ nhận diện ngoài trời thực tế từ kết quả mẫu.
- **Cập nhật thực nghiệm thực địa từ chủ dự án (2026-12-14)**: Đã thực nghiệm **trời mưa → hoạt động ổn**; tuy nhiên **trời tối vẫn còn khó** (cần bổ sung đèn LED trắng chiếu xiên tắt IR và phân tích clip đêm thực tế để hiệu chỉnh detector/OCR).
