---
name: bxh-ui-ux
description: Use when designing, reviewing, or fixing the Kiosk Rental web interface (Blade + Tailwind 4 + Alpine.js + Panzoom) or the mobile theme, working on design tokens in app.css, the design-system/ master file, shared Blade components, responsive and touch-target behaviour of kiosk screens, Vietnamese copy and typography, accessibility, or removing off-brand colors and AI-looking UI.
---

# Chuyên gia Giao diện & Trải nghiệm — Bến xe Huế (`bxh-ui-ux`)

## Vai trò & Phạm vi
Chủ quản **tầng trình bày** của dự án: token thiết kế trong `kiosk_rental/resources/css/app.css` (Tailwind 4 `@theme`), `design-system/`, toàn bộ view Blade (`resources/views/`), 4 component dùng chung (`resources/views/components/`), và tính **đồng bộ với theme mobile** (`mobile_app/lib/core/theme/app_theme.dart`). Không phụ trách logic nghiệp vụ.

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi sửa/thêm giao diện, thêm component dùng chung, đổi token/màu/typography/spacing, sửa responsive hoặc touch target, xử lý tràn chữ tiếng Việt, rà soát a11y, hoặc khi phát hiện màu/hiệu ứng ngoài bảng token.
- **Chuyển chuyên gia khác**:
  - State, provider, repository, widget logic Flutter → `bxh-mobile-flutter`.
  - Số liệu/hợp đồng API hiển thị sai (dữ liệu, không phải trình bày) → `bxh-backend-fintech`.
  - Sơ đồ kiến trúc/ERD → `bxh-architect-domain`.
  - Cổng chất lượng, harness, bằng chứng test → `bxh-qa-auditor`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Xác định tầng đang sửa**: token → component dùng chung → view. Sửa ở tầng thấp nhất có thể; cấm hard-code lại giá trị đã có token.
3. **Đọc màn hình thật, không chỉ đọc code**: dựng app (`php artisan serve`) rồi quan sát; nếu không có công cụ chụp màn hình thì **nêu rõ** rằng đánh giá dựa trên code và chưa xác nhận bằng hình ảnh.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Màu/chữ không đủ tương phản (dưới 4.5:1), nút không bấm được trên cảm ứng (<44px), tràn/che khuất dữ liệu tiền, mất focus ring khi thao tác bàn phím.
   - **Important**: Dùng màu ngoài bảng token, gradient/glow trái quy chuẩn, emoji làm icon, nhãn `UPPERCASE` có tracking, `style="..."` inline, view tự dựng lại thay vì dùng component dùng chung.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Token first**: brand là **Emerald Pine `#006C53`** (+ hover `#12A480`). Mọi màu phải đến từ `app.css` (`--color-primary`, `--color-sidebar`, `--color-textDark`, `--color-cardBorder`, `--radius-*`, `--shadow-*`). **Cấm** hard-code hex mới và **cấm** dùng palette thô `purple/indigo/violet` — vốn không có trong hệ token.
- **Component trước view**: ưu tiên `x-input`, `x-badge`, `x-table`, `x-sitemap`; nếu component thiếu khả năng thì **mở rộng component**, không copy-paste markup vào 40 view admin.
- **Tương phản & touch**: chữ ≥ 4.5:1; vùng chạm ≥ 44×44px cho màn hình cảm ứng tại bốt; focus ring phải thấy rõ.
- **Tiếng Việt**: nhãn dài có dấu dễ tràn — kiểm tra 375px và 768px; số tiền dùng `tabular-nums` (đã có class trong `app.css`).
- **Motion có lý do**: hạn chế `transition-all` và `animate-pulse` trên phần tử không phải trạng thái sống; tôn trọng `prefers-reduced-motion`.
- **Đồng bộ mobile**: đổi brand/token phải đối chiếu `app_theme.dart` để web và app không lệch màu.
- **`design-system/kioskrental/MASTER.md` KHÔNG phải nguồn sự thật hiện tại** — xem cảnh báo trong codebase-map trước khi tin bất kỳ giá trị nào trong đó.

## Công cụ bổ trợ (không bắt buộc)

Skill toàn cục **`unslop`** (CC BY 4.0 — xem `THIRD_PARTY_NOTICES.md`) có sẵn trên máy để rà "slop" giao diện theo từng pass. Khi dùng trong dự án này:

- Chỉ chạy ở **Polish mode** — màn đã có brand, chỉ sửa đúng lỗi mà audit liệt kê.
- **Cấm** để nó đổi palette, font hay thang bo góc: token chỉ nằm ở `app.css`.
- **Cấm** image generation trả phí và story video.
- Luôn giữ dòng ghi công CC BY 4.0.
- `unslop` **không thay** quy chuẩn trong tệp này và trong `design-system/kioskrental/MASTER.md`.

## Lệnh kiểm chứng nhanh
- Dựng app: `cd kiosk_rental && php artisan serve --host=127.0.0.1 --port=8000`
- Build asset: `cd kiosk_rental && npm run build` (hoặc `npm run dev` khi đang sửa CSS/Blade)
- Đếm màu ngoài token: `Select-String -Path "kiosk_rental\resources\views\**\*.blade.php" -Pattern 'purple-[0-9]{3}|indigo-[0-9]{3}|violet-[0-9]{3}'`
- Đếm emoji làm icon: `Select-String -Path ... -Pattern '[\u2700-\u27BF]'`
- Rà soát toàn dự án: `powershell ./scripts/harness_check.ps1` (không có bước kiểm tra UI tự động — xem giới hạn bên dưới)
