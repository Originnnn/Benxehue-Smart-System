# Kho lưu trữ tài liệu lịch sử (`docs/archive/`)

> **Ngày archive:** 2026-12-22 (Phase 3 — P3-0.4; bổ sung Phase 6 — P6-0.5: kịch bản làn VÀO cũ). Mục đích: giữ bằng chứng lịch sử, **không** dùng làm nguồn sự thật hiện hành.

## Nội dung

| Tệp | Bản gốc | Lý do archive | Nguồn thay thế |
| :--- | :--- | :--- | :--- |
| [01_PRD_Kiosk_Rental_System.md](01_PRD_Kiosk_Rental_System.md) | `docs/01_PRD_Kiosk_Rental_System.md` (2026-07-17) | Stale 158 ngày: còn `JWT`, role `Lãnh đạo`, chức năng MVP cũ | [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/04_API_Contract.md](../04_API_Contract.md), [docs/wiki/README.md](../wiki/README.md) |
| [02_Architecture_and_Stack.md](02_Architecture_and_Stack.md) | `docs/02_Architecture_and_Stack.md` (2026-07-17) | Stale: Laravel 11 / JWT; đã sửa tối thiểu Laravel 13 + Sanctum trước khi archive | [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/architecture/](../architecture/) |
| [03_Database_Schema.md](03_Database_Schema.md) | `docs/03_Database_Schema.md` (2026-07-17) | Stale: bảng `roles`, `rental_requests`, `payments` đã xóa/đổi tên | [ARCHITECTURE.md](../../ARCHITECTURE.md) §4, migrations `kiosk_rental/database/migrations/` |
| [PROJECT_STATUS_2026-12-19.md](PROJECT_STATUS_2026-12-19.md) | `PROJECT_STATUS.md` (bản 2026-12-19/20) | Ảnh chụp lịch sử trước Phase 1/2; có số cũ (609/4.581/148) — không dùng làm số hiện hành | [PROJECT_STATUS.md](../../PROJECT_STATUS.md), [PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) |
| [HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO_2026-12-19.md](HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO_2026-12-19.md) | `docs/HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO.md` (kịch bản làn VÀO trước 19/12) | Kịch bản cũ cho làn VÀO, chưa từng triển khai; còn nhắc relay làn VÀO / CH1 cũ — **không dùng để đấu dây** | [docs/WIRING.md](../WIRING.md) (bảng đấu dây duy nhất), [HUONG_DAN_DAU_NOI_RELAY_REMOTE.md](../HUONG_DAN_DAU_NOI_RELAY_REMOTE.md) |

## Quy ước
- Ba tệp `docs/01_PRD_*`, `docs/02_Architecture_*`, `docs/03_Database_*` tại đường dẫn cũ nay là **stub chuyển hướng** (link cũ vẫn sống) trỏ về thư mục này.
- Không sửa nội dung lịch sử trong `docs/archive/` (trừ ghi chú superseded/banner đã thêm khi archive); nếu phát hiện sai, tạo ghi chú mới trong báo cáo hiện hành.
- Số liệu hiện hành chỉ lấy từ [docs/reports/PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (máy sinh) — không chép số từ archive.
- Audit checkpoint/delivery cũ trong `docs/superpowers/reports/` được giữ nguyên (lịch sử), không thuộc thư mục archive này.