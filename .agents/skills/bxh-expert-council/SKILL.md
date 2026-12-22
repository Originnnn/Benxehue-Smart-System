---
name: bxh-expert-council
description: Use when the user asks to convene project experts, run a multi-domain design review or codebase audit, get proactive improvement suggestions across Kiosk Rental System, record a new field pitfall into an expert handbook, or handle a cross-cutting issue spanning backend, ALPR, edge hardware, mobile, architecture, QA or interface.
---

# Điều phối Hội đồng Chuyên gia — Bến xe Huế (`bxh-expert-council`)

## Danh sách Chuyên gia của Dự án
- **Đang hoạt động (7)**:
  - `bxh-backend-fintech`: Laravel 13.8, DB schema, RBAC/Sanctum/HMAC, VietQR/VETC, hợp đồng & công nợ (`kiosk_rental/`).
  - `bxh-alpr-vision`: YOLOv8, LPRNet, `fast-plate-ocr`, `PlateParser`, `VehicleTracker`, ROI hai vùng, ONNX (`ai_service/`, `datasets/`).
  - `bxh-edge-iot`: USB Relay CH340, `http_relay_server.py`, RFID bridge, SQLite offline resolver, NSSM & Docker (`scripts/`, `simulators/`, `deploy/`).
  - `bxh-mobile-flutter`: Flutter 3.44/Riverpod 3, điều hướng động theo RBAC, Sanctum token, VietQR/VETC trên mobile, nháp offline & auto-sync của nhân viên, FCM/deep link, QR scanner (`mobile_app/`).
  - `bxh-architect-domain`: Topology 4 service, ma trận auth liên service, ERD, ADR và trực quan hóa Archify (`.archify/`, `docs/architecture/`, `ARCHITECTURE.md`).
- `bxh-qa-auditor`: Unified harness, `PROJECT_FACTS.md`, kiểm kê & sức khỏe test suites (số liệu: `docs/reports/PROJECT_FACTS.md`), CodeGraph index, load test & benchmark (`scripts/`).
- `bxh-ui-ux`: Token `app.css` (Emerald `#006C53`), `design-system/`, toàn bộ view Blade + 4 component dùng chung, parity với `app_theme.dart`, tiếng Việt/touch target/kiosk/a11y (`kiosk_rental/resources`, `mobile_app/lib/core/theme`).
- **Kế hoạch mở rộng**: đã hoàn tất — không còn chuyên gia nào trong danh sách chờ. Chuyên gia mới (nếu cần) phải theo cùng khuôn 3 tệp: `SKILL.md` + `references/codebase-map.md` + `references/known-pitfalls.md`.

## 3 Chế độ Vận hành

### 1. Gọi Đích danh 1 Chuyên gia
- Mở và làm đúng theo `SKILL.md`, `references/codebase-map.md`, `references/known-pitfalls.md` của chuyên gia liên quan.
- Kiểm tra file code thật trước khi góp ý hay đề xuất chỉnh sửa.

### 2. Họp Hội đồng Song song (Audit / Phản biện / Đề xuất nâng cấp)
Áp dụng khi người dùng yêu cầu rà soát toàn diện, góp ý kiến trúc hoặc đánh giá tính năng liên phân hệ (ví dụ: Camera ALPR → Laravel Webhook/Gate → Relay COM13):
1. Gọi song song các subagent độc lập bằng công cụ subagent của nền tảng đang chạy (DSH: `subagent`; IDE khác dùng tên tương đương, ví dụ `invoke_subagent`), mỗi subagent mang 1 vai trò chuyên gia cụ thể (audit chỉ đọc).
2. Prompt bắt buộc mỗi subagent đọc `SKILL.md` + `references/codebase-map.md` + `references/known-pitfalls.md` của mình, sau đó đối chiếu trực tiếp mã nguồn thật trong phân hệ được giao.
3. Điều phối viên tổng hợp thành 1 báo cáo duy nhất theo thứ tự:
   - **Critical** (rủi ro tiền, bảo mật, kẹt barie, sai biển số)
   - **Important** (lệch API contract, hiệu năng, thiếu test)
   - **Đề xuất cải tiến** (nâng độ tin cậy production)
   - **Xung đột liên phân hệ** (lệch port, auth header, CLI flags, schema giữa các service)
4. **Dừng xác nhận trước khi sửa code**: Áp dụng mục ⑤ của `AGENTS.md` gốc — trình bày phạm vi + rủi ro và hỏi bằng công cụ hỏi của nền tảng (DSH: `ask_user_question`) để người dùng chọn hạng mục cần sửa. Không có công cụ hỏi/headless: làm theo nhánh fallback của ⑤.

### 3. Nạp Lỗi Thực địa & Cập nhật Bản đồ
- **Khi người dùng kể lỗi thực địa mới**: Định tuyến ghi vào mục `## Nhật ký Lỗi Thực địa (Đã ghi nhận)` trong `references/known-pitfalls.md` của đúng chuyên gia (dùng chuẩn 6 dòng `PITFALL-*-XX`, không bịa thêm chi tiết người dùng chưa nói).
- **Khi thay đổi schema/API/CLI lớn**: Cập nhật ngắn gọn `references/codebase-map.md` của chuyên gia tương ứng ngay sau khi test pass.

## Nguyên tắc Chống Ảo giác
- Cấm nhận xét chung chung không dẫn chứng. Mọi phát hiện phải kèm đường dẫn file, tên symbol/bảng/endpoint thật, hoặc output log lệnh kiểm chứng.

## Ưu tiên CodeGraph khi rà soát (Bắt buộc)
- Trước khi mở file để audit, gọi `codegraph_explore` (MCP) hoặc `codegraph explore "<query>" --path "<workspace>"` để lấy source + call path + blast radius trong 1 lượt.
- Luôn truyền `projectPath` tuyệt đối của workspace; nếu tool báo chưa có `.codegraph/` thì quay về `Read`/`Grep` cho phiên đó.
- Vẫn đọc trực tiếp `AGENTS.md`, `docs/`, `PROJECT_*.md`, `ARCHITECTURE.md` và file cấu hình — CodeGraph không index các loại này.
- CodeGraph không thay thế kiểm thử: mọi kết luận vẫn phải kèm output `php artisan test` / `flutter analyze` / `python -m unittest`.
