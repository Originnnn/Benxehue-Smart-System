# Yêu cầu Phase 5 — UI/UX & accessibility (G5)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 5 (P5-0.1 → P5-0.8) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) C-20→C-23, §3.5 · [Phase 4 delivery](2026-12-22-phase4-delivery.md).
> **Baseline:** root `39fb4bf`, submodule `kiosk_rental@fca8806`; axe-core 4.10.2 + Playwright (Python 1.58, Chromium) chạy được trên Laravel local + Vite production build; screenshot `logs/checkpoint/p5/screens/before/`; `scroll_metrics_before.json`.
> **Vai trò:** Tech Lead + UI/UX & Accessibility (WCAG 2.1 AA) + Frontend Blade/Alpine + QA measurement.
> **Trạng thái:** APPROVED để thực thi Phase 5.
> **Kết quả 2026-12-22:** **G5 ĐẠT** — axe 18/18 0 critical/serious; modal 6/6 0; scroll 2/2; keyboard 4/4; contrast 28/28; backend 813/7051; build PASS. Xem [delivery Phase 5](../reports/2026-12-22-phase5-delivery.md).

## 0. Vì sao Phase 5 là blocker

Backend/Edge/AI/Mobile đã qua G0–G4, nhưng **giao diện web còn chặn người dùng thật**: 2 trang xác thực điện tử không cuộn được trên điện thoại (C-20);
modal/lightbox không có role/aria-modal/focus trap/Esc (C-21); touch target <44px (C-22); tương phản dưới AA (C-23: text-slate-400 272 chỗ,
text-gray-400 85, badge gate monitor 2.54:1); brand bị ‘blue hoá’ 594 chỗ `#0070BA`; form thiếu `for`, div/span click không keyboard, sitemap SVG không focus;
còn tiền thiếu tabular-nums, Gate Monitor stale/aria-live chưa thật, chữ 9–11px, uppercase tiếng Việt, ảnh fallback Unsplash, thiếu loading/disabled, CDN ngoài.
G5 yêu cầu **đo được bằng công cụ**: ảnh 375×667 + scrollHeight/clientHeight; axe 0 critical/serious trên 6 luồng; contrast ≥4.5:1; không vỡ UI; `git diff --check`.

## 1. Phạm vi

**Trong phạm vi:** `kiosk_rental/resources/views/**`, `resources/css/app.css`, `resources/js/app.js`, components, script đo a11y/axe Playwright mới; tài liệu Phase 5; không đổi logic nghiệp vụ/API/schema.
**Ngoài phạm vi:** Phase 6 (CI/deploy), Phase 7 (thực địa); không thay toàn bộ design system; không refactor ngoài mục tiêu a11y/UX.

## 2. Phân tích hiện trạng (đo thực tế trước sửa)

| ID | Hiện trạng (bằng chứng) |
|---|---|
| C-20 | `layouts/public.blade.php`: body `overflow-hidden` + main `overflow-hidden`; verify contract `main.scrollHeight=1190` / `clientHeight=610`, verify receipt 1299/610, `overflowY=hidden`, `window.scrollY` không đổi → **không cuộn được** ở 375×667 (scroll_metrics_before.json) |
| C-21 | modal booking (public kiosks index), sheet bộ lọc, image lightbox (kiosks/show), modal gửi mail/terminate/cancel/renew/deposit (admin/contracts/show) thiếu role=dialog/aria-modal/aria-labelledby; không focus trap/restore/Esc/scroll-lock |
| C-22 | zoom bản đồ (±), nút đóng sheet, chip lọc, nút copy <44×44px; cần min-h/min-w 44px |
| C-23 | axe 1280: home 14 color-contrast, kiosk_detail 3, verify_contract 4, verify_receipt 2; **text-slate-400 = 272** (29 file), **text-gray-400 = 85** (11 file); gate badge `bg-emerald-500 text-white` 2.54:1; `--color-textLight` #6B7280 < 4.5 trên nền nhạt |
| P5-0.5 | `#0070BA` = 594 chỗ / 42 file (542 Tailwind arbitrary `[#0070BA]`, 5 inline style, 2 khác); `--color-primary` đã có #006C53 trong app.css |
| P5-0.6 | thiếu `for` label (audit 238/263); clickable div/span/td không keyboard; sitemap `<g>` không focus/role/Enter; chưa dùng x-input/x-badge/x-table đồng nhất |
| P5-0.7 | ô tiền thiếu tabular-nums; gate monitor `isStreamConnected=true` vô điều kiện/không aria-live cho stale; chữ 9–11px/uppercase; ảnh fallback Unsplash; form mail/payment thiếu loading+disabled; Google Fonts/FontAwesome/Alpine CDN |
| Baseline axe 1280 (critical/serious) | home: 1 critical (`color-contrast`)? No — home serious contrast 14; kiosk_detail: button-name 1, image-alt 1, contrast 3; verify_contract contrast 4; verify_receipt contrast 2; payment_lookup 0 crit/ser; violation_lookup 0 → tổng critical/serious ban đầu: home 14 serious + kiosk 2 critical+3 serious + contract 4 serious + receipt 2 serious. Bằng chứng `axe_initial_1280.json` |

## 3. Yêu cầu chức năng (FR)

### FR-P5-01 — Mobile scroll/zoom 2 trang verify (C-20)
- **FR-01.1:** 2 trang `/verify-contract/{ref}`, `/verify-receipt/{uuid}` ở 375×667 phải cuộn tới phần cuối; sửa layout: main thành vùng cuộn (`flex-1 overflow-y-auto`) hoặc bỏ ràng buộc `overflow-hidden` gây cắt; không làm hỏng header cố định/trang public khác.
- **FR-01.2:** Đo bằng Playwright: `main.scrollHeight > main.clientHeight`, `overflowY` auto/scroll, thao tác cuộn (wheel/scrollTop) tới cuối, `last element bottom` trong viewport; chụp ảnh 375×667 đầu + cuối.
- **FR-01.3:** Test/assert: 2 trang verify `scrollable=true`; các trang public khác không hồi quy (không bị mất header, không cuộn kép).

### FR-P5-02 — Modal/lightbox accessibility (C-21)
- **FR-02.1:** Modal/lightbox chính (booking modal + filter sheet ở public/kiosks index; image lightbox ở kiosks/show; ít nhất 5 modal ở admin/contracts/show: send-email, terminate, cancel, renew, deposit) có `role="dialog"`, `aria-modal="true"`, `aria-labelledby` trỏ heading/title thật.
- **FR-02.2:** Khi mở: focus chuyển vào phần tử đầu tiên tương tác được (hoặc dialog), lưu focus trước; Tab/Shift+Tab **trap trong modal**; Esc đóng; đóng → focus restore; body scroll bị khoá (`overflow:hidden`) khi modal mở.
- **FR-02.3:** Có helper JS dùng chung (trong `resources/js/app.js`) cho focus trap + Escape + scroll lock + restore, dùng được cho modal Alpine `x-show` và modal thuần JS; không phá hành vi hiện có.
- **FR-02.4:** Test Playwright keyboard-only: mở modal → focus nằm trong dialog → Tab vòng không thoát ra ngoài → Esc đóng → focus trở lại nút mở; scroll-lock; ảnh/nút đóng có tên.

### FR-P5-03 — Touch target ≥44×44px (C-22)
- **FR-03.1:** Các nút zoom bản đồ (+/−), nút đóng sheet/modal, chip lọc, nút copy, nút đóng lightbox… đạt vùng chạm ≥44×44px (min-w-[44px] min-h-[44px] hoặc padding/utility tương đương) — không làm vỡ layout; đo bounding box bằng Playwright (≥44 cả width/height) trên 375.
- **FR-03.2:** Các nút nhỏ khác trong 6 luồng (back link, icon button) cũng ≥44 nếu có thể; ghi resdual nếu không.

### FR-P5-04 — Tương phản AA (C-23)
- **FR-04.1:** Thay `text-slate-400`/`text-gray-400` trên nền sáng bằng màu đạt ≥4.5:1 (ví dụ `text-slate-600`/`text-gray-600`); giữ `text-slate-300` chỉ trên nền tối (hoặc dùng token `text-textMutedOnDark`); **0 text-slate-400 ở nền sáng**.
- **FR-04.2:** Tăng `--color-textLight` (vd #4B5563) để đạt ≥4.5:1; sửa badge Gate Monitor `bg-emerald-500 text-white` (2.54:1) → màu tối hơn (vd emerald-700/800) đạt ≥4.5; badge amber/red tương tự nếu axe báo.
- **FR-04.3:** Có script kiểm tra contrast (`scripts/check_ui_contrast.py` hoặc tương đương) tính ratio cho các cặp token/class chính và trả exit 0 khi ≥4.5:1 cho text thường; grep xác nhận 0 `text-slate-400` trên nền sáng.
- **FR-04.4:** axe: 0 critical/serious color-contrast trên 6 luồng ở 3 viewport.

### FR-P5-05 — Dọn blue hoá brand (P5-0.5)
- **FR-05.1:** `#0070BA` (594 chỗ) chuyển sang token `--color-primary` / `var(--color-primary)` (Tailwind arbitrary `[var(--color-primary)]`); hover xanh cũ (#005C99) → `var(--color-primary-dark)`; giữ token emerald #006C53 hiện hành. Không còn `#0070BA` trong resources.
- **FR-05.2:** Build lại Vite thành công; kiểm tra các class var sinh CSS; screenshot before/after; không vỡ layout.

### FR-P5-06 — Form & bàn phím (P5-0.6)
- **FR-06.1:** Thêm `for` cho label thiếu (ưu tiên automated script + rà soát): label nào gắn input/select/textarea id hợp lệ → thêm for; input không có label → aria-label/aria-labelledby; cập nhật số liệu trước/sau (audit 238/263 → giảm mạnh; phần còn lại có lý do).
- **FR-06.2:** Các div/span/td click hiện hữu (43 chỗ) chuyển thành `<button type="button">` hoặc thêm `role="button" tabindex="0"` + Enter/Space handler; ưu tiên 6 luồng + modal; không phá Alpine `@click`.
- **FR-06.3:** Sitemap SVG: `<g>`/vùng click có `tabindex="0"`, `role="button"`, `aria-label`, Enter/Space kích hoạt; focus ring hiển thị.
- **FR-06.4:** Dùng component `x-input`/`x-badge`/`x-table` nhất quán ở các form/bảng chính (không cần chuyển 100% nếu rủi ro; ghi phần còn lại).
- **FR-06.5:** axe 0 critical/serious (button-name, label, select-name, image-alt, aria…) và keyboard-only path PASS trên 6 luồng.

### FR-P5-07 — UX còn lại (P5-0.7)
- **FR-07.1:** Các ô tiền còn thiếu `tabular-nums` (7/34) → thêm `tabular-nums`; chữ nhỏ 9–11px → tối thiểu 12px cho nội dung đọc (trừ icon/badge phụ có lý do); giảm uppercase tiếng Việt dài (chỉ giữ label ngắn/badge có chủ đích).
- **FR-07.2:** Gate Monitor: `isStreamConnected` chỉ true khi kết nối thực; khi polling/SSE lỗi → hiển thị stale state (`aria-live="polite"`/`role="status"`), không quay vòng giả; giữ timestamp cập nhật cuối.
- **FR-07.3:** Ảnh fallback nội bộ (không Unsplash/CDN ngoài): dùng `asset('images/...')` placeholder local; form gửi mail/thanh toán có loading + disabled khi submit; CDN chính (Google Fonts/FontAwesome/Alpine) self-host hoặc ghi rõ residual nếu không khả thi.
- **FR-07.4:** Test/axe không báo thêm; screenshot before/after.

### FR-P5-08 — Đo bằng công cụ (P5-0.8)
- **FR-08.1:** Thêm script Playwright+axe trong repo (vd `scripts/a11y_playwright_scan.py`) chạy 6 luồng chính (home, kiosk detail, payment lookup, verify contract, verify receipt, violation lookup) tại **375×667, 768×1024, 1280×900**; inject axe-core; lưu JSON + screenshot (before/after); exit ≠0 nếu có violation critical/serious; in tóm tắt.
- **FR-08.2:** Script đo scroll 2 trang verify 375×667 (scrollHeight/clientHeight, cuộn tới cuối, screenshot đầu/cuối); test focus trap/keyboard path; tổng hợp báo cáo `logs/checkpoint/p5/` + báo cáo delivery.
- **FR-08.3:** Bằng chứng trước/sau: `axe_initial_1280.json`, `before/`, `after/`; kết quả cuối 0 critical/serious; `git diff --check`.

## 4. Ràng buộc

- Không phá logic nghiệp vụ/JS hiện hữu, không đổi route/API; chỉ UI/accessibility/JS helper.
- Không dùng ảnh/CDN ngoài mới; ưu tiên nội bộ. Không tuyên bố WCAG conformance toàn site nếu chưa đo hết.
- Mọi thay đổi phải build được (`npm run build`), `git diff --check`, và 6 flow axe vẫn 0 critical/serious; giữ `harness -Service All` xanh.

## 5. Gate G5 — nghiệm thu

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| Mobile scroll/zoom | Ảnh 375×667 2 trang verify cuộn tới cuối; `scrollHeight`/`clientHeight` log; `scrollable=true` |
| Accessibility | axe 0 critical/serious trên 6 luồng × 3 viewport; keyboard-only path PASS; focus trap test |
| Tương phản | Script contrast ≥4.5:1; 0 `text-slate-400` trên nền sáng |
| Không vỡ UI | ảnh before/after + assertion Playwright; `git diff --check` |

## 6. Ma trận truy vết

| Plan | FR |
|---|---|
| P5-0.1 (C-20) | FR-P5-01 |
| P5-0.2 (C-21) | FR-P5-02 |
| P5-0.3 (C-22) | FR-P5-03 |
| P5-0.4 (C-23) | FR-P5-04 |
| P5-0.5 | FR-P5-05 |
| P5-0.6 | FR-P5-06 |
| P5-0.7 | FR-P5-07 |
| P5-0.8 | FR-P5-08 |
