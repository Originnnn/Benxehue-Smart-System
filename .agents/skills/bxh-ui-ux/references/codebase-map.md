# Bản đồ Kỹ thuật Giao diện (`kiosk_rental/resources` + `mobile_app`) — `bxh-ui-ux`

Stack web: **Blade Templates**, **Tailwind CSS 4** (`@import 'tailwindcss'` + `@theme`, không có `tailwind.config.js`), **Alpine.js**, **Panzoom.js**, build bằng **Vite**. Stack mobile: **Flutter 3.44 + Material 3** (`app_theme.dart`).

---

## 1. Nguồn Sự thật & Tầng Token

**Nguồn sự thật duy nhất: `kiosk_rental/resources/css/app.css`** (88 dòng).

| Nhóm | Token | Giá trị |
| :--- | :--- | :--- |
| Brand | `--color-primary` | `#006C53` (Emerald Pine) |
| Brand | `--color-primary-hover` / `--color-primaryHover` | `#12A480` |
| Brand | `--color-primary-light` / `--color-primary-dark` | `#E6F4F1` / `#004D3B` |
| Chrome | `--color-sidebar` / `--color-sidebarActive` | `#1E293B` / `#006C53` |
| Text | `--color-textDark` / `--color-textLight` / `--color-textMutedOnDark` | `#1F2937` / `#6B7280` / `#90A1B9` |
| Surface | `--color-bgGray` / `--color-cardBorder` | `#F9FAFB` / `#E5E7EB` |
| Semantic | `--color-dangerText` / `--color-warningText` | `#DC2626` / `#B45309` |
| Radius | `sm/md/lg/xl` · `card/sheet/pill` | `8/12/16/20` · `16/20/9999` |
| Shadow | `--shadow-card` · `--shadow-card-hover` · `--shadow-sheet` | 3 cấp, đều neutral |
| Font | `--font-sans` | `Inter` |

Tiện ích có sẵn trong `app.css`: `.tabular-nums` (chống giật layout số tiền), `.gpu-accelerated` (Panzoom), `.shimmer-skeleton` (skeleton 60fps).

**Bản đồ đọc hiểu:** đây là hệ token **light-only, nền sáng**. Không có `dark:` variant nào trong toàn bộ view.

**Quy tắc chọn token chữ muted (bất biến, đã đo):** ứng dụng có **hai** loại bề mặt, nên phải dùng **hai** token khác nhau — không được dùng một class cho cả hai:

| Bề mặt | Token đúng | Tỉ lệ đo |
| :--- | :--- | :--- |
| Nền sáng (`#ffffff`, `#f9fafb`, `#f7f9fb`) | `text-textLight` `#6B7280` | 4.83:1 trên trắng |
| Nền tối (`#0f172b`, `#1d293d`, `#1e293b`, sidebar) | `text-textMutedOnDark` `#90A1B9` | 6.78 / 5.56 / 5.56:1 |

Đảo ngược hai token này là lỗi: `#6B7280` trên `#0f172b` chỉ còn **3.69:1** (trượt AA).

**`--color-warningText` đã được làm đậm** từ `#D97706` (3.19:1 — tự nó trượt AA) sang `#B45309`: 5.02:1 trên trắng, 4.84:1 trên `bg-amber-50`, **4.51:1 trên `bg-amber-100`** (sát ngưỡng — nếu sau này dùng `amber-100` nhiều, cân nhắc `#92400E` = 6.37:1).

## 2. Bản đồ View (64 tệp `*.blade.php`)

| Thư mực | Số tệp | Ghi chú |
| :--- | ---: | :--- |
| `admin/` | 40 | Toàn bộ khu quản trị (hợp đồng, kiosk, hóa đơn, vi phạm, cổng, đội xe, báo cáo) |
| `portal/` | 5 | Cổng tiểu thương |
| `public/` | 5 | Trang công khai (sơ đồ bến, tra cứu) |
| `auth/` | 3 | Đăng nhập/đổi mật khẩu |
| `layouts/` | 3 | `admin.blade.php` (28.391 B) · `public.blade.php` (14.361 B) · `internal.blade.php` (2.562 B) |
| `components/` | 4 | `badge` `input` `table` `sitemap` (61.430 B) |
| `emails/` | 2 | Template email |
| `maps/` | 1 | Bản đồ (Panzoom) |
| `pdf/` | 1 | Template xuất PDF |
| Tệp ở gốc | 0 | — |

## 3. Tầng Component Dùng chung — đang gần như bỏ không

| Component | Kích thước | Số lần dùng | Vấn đề đã xác minh |
| :--- | ---: | ---: | :--- |
| `x-input` | 736 B | **5** | Hard-code `focus:border-[#006C53]` (không dùng token); `border-gray-300` palette thô |
| `x-badge` | 517 B | **0** | ✅ Đã sửa 2026-12-12: `primary` → `bg-primary-light text-primary` (tương phản 5.68:1). 4 biến thể còn lại vẫn dùng palette thô (`green/yellow/red/gray`) — chờ token hoá |
| `x-table` | 637 B | **0** | `bg-gray-50`/`divide-gray-200` palette thô; tiêu đề `uppercase tracking-wider` |
| `x-sitemap` | 61.430 B | 2 | Khối lớn, gần như một trang riêng |

**Hệ quả kiến trúc:** 40 view admin tự dựng lại markup thay vì dùng component → mỗi view tự chọn màu/bo góc/khoảng cách → đây là **nguyên nhân gốc** của việc lệch token (mục 6).

## 4. Quy ước Tương tác

| Kỹ thuật | Số lần | Ý nghĩa |
| :--- | ---: | :--- |
| Alpine `x-data` | 26 | State cục bộ/UI tương tác |
| Alpine `@click` | **294** | Tương tác dày đặc — mọi thay đổi phải giữ được hành vi này |
| Panzoom | 36 | Sơ đồ bến & bản đồ (cần `.gpu-accelerated`) |
| `aria-*` | **21** | Tiếp cận a11y còn mỏng so với 294 `@click` |
| `transition-all` | 29 | Nên thu hẹp về thuộc tính cụ thể |
| `animate-pulse` | 27 | Phải chỉ dùng cho trạng thái "đang sống" |
| `dark:` | **0** | Không có dark mode — xem watchout #6 |

## 5. Đồng bộ Web ↔ Mobile

`mobile_app/lib/core/theme/app_theme.dart` khai báo **cùng brand** với web:

| Vai trò | Web (`app.css`) | Mobile (`app_theme.dart`) | Khớp |
| :--- | :--- | :--- | :--- |
| Brand primary | `#006C53` | `brandPrimary = 0xFF006C53` | ✅ |
| Brand hover / emerald | `#12A480` | `brandEmerald = 0xFF12A480` | ✅ |
| Brand light / dark | `#E6F4F1` / `#004D3B` | `brandPrimaryLight = 0xFFE6F4F1` / `brandPrimaryDark = 0xFF004D3B` | ✅ |
| Surface / Card border | `#F9FAFB` / `#E5E7EB` | `surfaceBg = 0xFFF9FAFB` / `cardBorder = 0xFFE5E7EB` | ✅ |
| Warning / Danger text | `#B45309` / `#DC2626` | `warningText = 0xFFB45309` / `dangerText = 0xFFDC2626` | ✅ |
| Muted on dark | `#90A1B9` | `textMutedOnDark = 0xFF90A1B9` | ✅ |
| Text/navy | `#1F2937` | `darkSlate = 0xFF0B1C30` | ⚠️ khác sắc độ nhẹ |
| Muted on light | `#6B7280` | `textMuted = 0xFF64748B` | ⚠️ khác sắc độ nhẹ |
| Gradient | brand hero/profile | `[0xFF004D3C, 0xFF006C53, 0xFF12A480]` | ✅ |

Quy tắc: đổi brand phải sửa **cả hai** nơi và ghi vào bảng này.

## 6. Kiểm kê Anti-pattern (đo lại 2026-12-15 sau Web Gói 1 + Gói 2 trên 64 view)

| Dấu hiệu | Số lần | Số tệp |
| :--- | ---: | ---: |
| `purple/indigo/violet` (ngoài bảng token) | **0** *(giảm từ 192 → 111 → 0)* | **0** |
| `rounded-3xl` (ngoài thang radius) | **0** *(giảm từ 43 → 0)* | **0** |
| `transition-all` | **0** *(giảm từ 29 → 0)* | **0** |
| Emoji làm icon trên các view chính | **0** *(chỉ còn 4 dòng trong `emails/`, `layouts/internal`, comment JS)* | — |

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)

1. **`design-system/kioskrental/MASTER.md` đã được viết lại (2026-12-12)**: bản cũ sinh `2026-08-26` từng khai `Primary #0F172A`, `Accent #EF4444`, font **Playfair Display**, nền tối `#020617` — trái ngược hoàn toàn với code (`#006C53` + nền sáng), lại tự mâu thuẫn (*"no shadows"* nhưng định nghĩa 4 cấp shadow; viền focus trên nền tối ≈ 1.1:1). Bản mới **cố ý không chứa bất kỳ giá trị màu/font/radius/shadow nào** (đã kiểm: 0 mã hex, 0 tên font), chỉ còn nguyên tắc + checklist + quy ước tiếng Việt/touch/kiosk và **trỏ thẳng về `app.css`**. Quy tắc bất biến: **cấm chép lại giá trị thiết kế vào MASTER.md**; cần giá trị mới thì thêm token vào `app.css` trước. `pages/` vẫn rỗng, và tệp trong đó chỉ được override quy ước bố cục, không được override token.
2. **`x-badge` dùng màu xanh dương cho `primary`** (`bg-blue-100 text-blue-800`) — sai brand ngay trong tầng component dùng chung.
3. **`x-input` hard-code hex `#006C53`** thay vì `--color-primary` → đổi brand sau này sẽ bỏ sót chỗ này.
4. **Component adoption ≈ 0**: `x-badge` và `x-table` không được dùng lần nào; `x-input` chỉ 5 lần. Đây là gốc rễ của drift màu — không phài lỗi "AI viết xấu" mà là **thiếu kỷ luật tầng component**.
5. **Không có dark mode trong thực tế** (`dark:` = 0), trong khi MASTER.md mô tả theme tối. Nếu ai đó "làm theo MASTER.md" sẽ phá giao diện sáng hiện tại.
6. **Không có công cụ kiểm chứng giao diện**: dự án **chưa có** Playwright/Puppeteer, ảnh chụp màn hình hay visual regression; harness cũng không có bước kiểm tra UI. Vì vậy mọi đánh giá giao diện hiện chỉ là **tĩnh (đọc code)** — phải nêu rõ giới hạn này, không được tuyên bố "đã đạt" như bằng chứng.
7. **Motion chưa kỷ luật**: `transition-all` 29 + `animate-pulse` 27 trên 64 view — dễ gây hiệu ứng thừa và tốn GPU trên máy bốt cấu hình thấp.
8. **`Inter` được khai báo nhưng KHÔNG được bundle** — `--font-sans` mở đầu bằng `"Inter"`, nhưng bản build chỉ sinh `@font-face` cho **Instrument Sans** (6 tệp woff/woff2), không có `@font-face` nào cho Inter. Nghĩa là giao diện thực tế render bằng **Instrument Sans**, Inter chỉ dùng nếu máy người dùng đã cài sẵn. Muốn đổi typography phải sửa đúng font đang chạy; muốn dùng thật Inter thì phải bundle nó (hoặc chấp nhận Instrument Sans và bỏ Inter khỏi khai báo).

## 7. Lệnh Kiểm chứng

- Dựng app: `cd kiosk_rental && php artisan serve --host=127.0.0.1 --port=8000`
- Asset: `cd kiosk_rental && npm run dev` (đang sửa) hoặc `npm run build` (kiểm tra cuối)
- Đếm màu ngoài token:
  `Get-ChildItem kiosk_rental\resources\views -Recurse -Filter *.blade.php | Select-String -Pattern 'purple-[0-9]{3}|indigo-[0-9]{3}|violet-[0-9]{3}' -AllMatches`
- Đếm emoji: thay pattern bằng `'[\u2700-\u27BF]'`
- Đếm dùng component: `Select-String -Pattern '<x-(badge|input|table|sitemap)'`
- Mobile theme: `mobile_app/lib/core/theme/app_theme.dart`
- Harness toàn dự án: `powershell ./scripts/harness_check.ps1` (**không** có bước kiểm tra UI)
