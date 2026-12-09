# 🤖 Kiosk Rental System - Agent Skills Portfolio

Thư mục này chứa danh mục các kỹ năng (Skills) dành cho AI Coding Assistants (Antigravity, Claude Code, Cursor, OpenHands...) khi tham gia phát triển dự án **Kiosk Rental System**.

---

## 🏛️ 0. Bến xe Huế Domain Experts (Chuyên gia Chuyên biệt Dự án)

Bộ chuyên gia nắm bản đồ codebase thật, quy tắc bất biến và sổ tay lỗi thực địa của dự án:

### Điều phối Hội đồng
* **`bxh-expert-council`** ([SKILL.md](./skills/bxh-expert-council/SKILL.md)): Điều phối gọi đích danh 1 chuyên gia, họp Hội đồng song song đa phân hệ, hoặc nạp lỗi thực địa mới vào sổ tay.

### Các Chuyên gia Đang Hoạt động (Giai đoạn 1)
* **`bxh-backend-fintech`** ([SKILL.md](./skills/bxh-backend-fintech/SKILL.md) | [codebase-map](./skills/bxh-backend-fintech/references/codebase-map.md) | [known-pitfalls](./skills/bxh-backend-fintech/references/known-pitfalls.md)): Laravel 13.8, DB schema, RBAC/Sanctum/HMAC, VietQR/VETC, webhook, hợp đồng & công nợ.
* **`bxh-alpr-vision`** ([SKILL.md](./skills/bxh-alpr-vision/SKILL.md) | [codebase-map](./skills/bxh-alpr-vision/references/codebase-map.md) | [known-pitfalls](./skills/bxh-alpr-vision/references/known-pitfalls.md)): YOLOv8, LPRNet, `fast-plate-ocr`, `PlateParser` TT24/2023, `VehicleTracker`, ROI hai vùng, ONNX.
* **`bxh-edge-iot`** ([SKILL.md](./skills/bxh-edge-iot/SKILL.md) | [codebase-map](./skills/bxh-edge-iot/references/codebase-map.md) | [known-pitfalls](./skills/bxh-edge-iot/references/known-pitfalls.md)): USB Relay CH340, `http_relay_server.py`, UHF RFID bridge, `edge_offline_resolver.py`, NSSM & Docker.

### Quy chuẩn Cục bộ Tự động Kích hoạt (`AGENTS.md`)
* [kiosk_rental/AGENTS.md](../kiosk_rental/AGENTS.md) · [ai_service/AGENTS.md](../ai_service/AGENTS.md) · [scripts/AGENTS.md](../scripts/AGENTS.md)

### Cách gọi nhanh trong chat
* *"Gọi chuyên gia `bxh-backend-fintech` kiểm tra webhook VietQR xem có rủi ro double-charge không."*
* *"Họp hội đồng chuyên gia rà soát toàn bộ luồng cổng thông minh và đề xuất nâng cấp."*
* *"Nạp lỗi thực địa mới cho chuyên gia `bxh-edge-iot`: khi mất mạng thì barie xử lý như sau..."*

### Lộ trình Mở rộng (Giai đoạn 2)
* `bxh-mobile-flutter` (Flutter/Riverpod 3 vai trò) · `bxh-architect-domain` (Nghiệp vụ tổng thể & Archify) · `bxh-qa-auditor` (Harness & Load Test).

---

## 🎨 1. UI / UX & Design Skills (Giao diện & Thiết kế)
* **`banner-design`**: Thiết kế banner, hình ảnh quảng bá và truyền thông.
* **`brand`**: Quy chuẩn nhận diện thương hiệu, màu sắc, typography của Kiosk Rental.
* **`design` & `design-system`**: Hệ thống design tokens, layout chuẩn và components.
* **`slides`**: Tạo slide thuyết trình và tài liệu giới thiệu hệ thống.
* **`ui-styling` & `ui-ux-pro-max`**: Thiết kế UI hiện đại với Tailwind CSS, Blade Templates và Alpine.js.

---

## ⚡ 2. Engineering & SDLC Skills (Kỹ thuật & Quy trình từ Superpowers)

### 📌 Khởi động & Kiểm soát quy trình (Bootstrap & Meta)
* **`using-superpowers`**: Kỹ năng bootstrap nền tảng — bắt buộc agent kiểm tra và kích hoạt kỹ năng phù hợp trước khi gõ code.
* **`writing-skills` & `diagnosing-superpowers`**: Tự viết thêm kỹ năng mới hoặc chẩn đoán phiên làm việc khi kỹ năng không hoạt động như mong đợi.

### 🧠 Lập kế hoạch & Thiết kế (Planning & Brainstorming)
* **`brainstorming`**: Đặt câu hỏi làm rõ yêu cầu, trade-offs và thiết kế trước khi bắt đầu code.
* **`writing-plans`**: Phân rã tính năng thành các task nhỏ (2–5 phút/task) kèm tiêu chí nghiệm thu rõ ràng.
* **`executing-plans`**: Thực thi tuần tự kế hoạch với các điểm checkpoint kiểm tra.

### 🧪 Kỹ thuật & Kiểm thử (Testing & Debugging)
* **`test-driven-development` (TDD)**: Cưỡng chế quy trình Red-Green-Refactor. Trong dự án này, áp dụng trực tiếp với **PHPUnit** trong `kiosk_rental` (`php artisan test`).
* **`systematic-debugging` & `root-cause-tracing`**: Tìm nguyên nhân gốc rễ 4 bước cho các lỗi thanh toán (VietQR), webhook và camera event. Không sửa chắp vá bề mặt.

### 🔍 Đánh giá & Bàn giao (Review & Verification)
* **`requesting-code-review` & `receiving-code-review`**: Tách biệt vai trò Author và Reviewer (Critical, Important, Minor).
* **`subagent-driven-development` & `dispatching-parallel-agents`**: Điều phối các subagents thực thi song song hoặc theo chu kỳ ngắn.
* **`using-git-worktrees`**: Cách ly workspace làm việc (thực hiện bên trong `kiosk_rental` hoặc root git).
* **`verification-before-completion`**: Chạy toàn bộ test suite (`php artisan test`) và linter trước khi xác nhận hoàn tất.
* **`finishing-a-development-branch`**: Kiểm tra toàn diện trước khi merge và dọn dẹp branch/worktree.
