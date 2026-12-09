# Sổ tay Lỗi Thực địa — Phần cứng Edge & IoT (`bxh-edge-iot`)

> Tài liệu này lưu trữ **các sự cố phần cứng, cổng COM, mạng, điện và vận hành barie thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-edge-iot` bắt buộc đọc tệp này trước khi sửa logic relay, RFID bridge, bộ đệm offline hoặc dịch vụ NSSM.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-EDGE-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Hoàn cảnh xảy ra (mất mạng, cúp điện, khởi động lại IPC, đổi cổng USB...)
- **Triệu chứng**: Biểu hiện thực tế ở barie, đèn relay hoặc đầu đọc RFID
- **Nguyên nhân gốc**: Nguyên nhân phần cứng/driver/hệ điều hành/quy trình trực ban
- **Quy tắc xử lý bắt buộc**: Quy trình fail-safe hoặc thao tác phần cứng bắt buộc phải giữ
- **Cách kiểm chứng**: Lệnh test (`test_relay.py`, dry-run, offline test) hoặc kịch bản xác nhận

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-EDGE-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Ví dụ: Mất mạng LAN/Internet tại bốt gác hoặc barie bị kẹt/cúp điện đột ngột.
- **Triệu chứng**: Xe qua cổng bị kẹt hoặc relay không phản hồi đúng trạng thái.
- **Nguyên nhân gốc**: Mô tả nguyên nhân phần cứng/mạng thực tế tại bốt barie.
- **Quy tắc xử lý bắt buộc**: Quy trình fail-safe hoặc thao tác dự phòng bắt buộc cho phần mềm & trực ban.
- **Cách kiểm chứng**: Kịch bản mô phỏng offline hoặc test relay cần chạy lại.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-08)**: Chưa có dữ liệu vận hành ngoài thực tế (mất mạng: chưa có; treo `COM13`: chưa gặp; cúp điện: chưa có). Chuyên gia phải coi các kịch bản lỗi vật lý/mất điện/mất mạng tại bốt gác là **chưa được kiểm chứng thực địa** khi đánh giá rủi ro.
