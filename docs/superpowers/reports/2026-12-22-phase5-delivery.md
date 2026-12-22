# Báo cáo hoàn thành Phase 5 — UI/UX & accessibility (G5)

**Ngày:** 2026-12-22 · **Người thực hiện:** root agent (Tech Lead) + 4 teammate (p5-a11y-core, p5-forms, p5-gate-ux, p5-measure).
**Yêu cầu:** [2026-12-22-phase5-ui-accessibility-requirements.md](../specs/2026-12-22-phase5-ui-accessibility-requirements.md) · [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 5.
**Baseline vào phase:** root `39fb4bf`, submodule `kiosk_rental@fca8806`; axe+Playwright chạy local (6 luồng × 3 viewport); baseline screenshot `logs/checkpoint/p5/screens/before/`.
**Kết luận Gate G5:** **ĐẠT** — axe **18/18 scan 0 critical/serious** (6 modal states cũng 0), scroll 2/2 trang verify cuộn được ở 375×667, keyboard/focus-trap 4/4 PASS, contrast 28/28 token pair ≥4.5:1, `text-slate-400`=0, `#0070BA`=0, backend 813 tests PASS, build + view cache PASS.

---

## 1. Tóm tắt điều hành

| Hạng mục | Kết quả |
|---|---|
| P5-0.1 (C-20) Mobile scroll | **XONG** — `layout public` main → `overflow-y-auto`; verify contract mainSH 1217/610, receipt 1326/610; cuộn tới cuối; ảnh 375×667 đầu/cuối |
| P5-0.2 (C-21) Modal focus trap | **XONG** — `window.a11yDialog` (focus first, trap Tab, Esc, scroll lock, restore focus); booking modal, image lightbox, parking-availability, 5 modal admin contracts đủ role/aria-modal/labelledby; test 4/4 PASS |
| P5-0.3 (C-22) Touch ≥44px | **XONG** — zoom 44, reset 85×44, chip 78/92×44, đóng sheet/modal/lightbox 44, 22 copy button 44×44 (payments lookup), hủy 58×44, submit 144×44 |
| P5-0.4 (C-23) Contrast AA | **XONG** — bulk text-slate-400 272→0, text-gray-400 85→0; `--color-textLight` #6B7280→#4B5563; badge 500→700/800; script 28/28 token pairs ≥4.5:1; axe contrast 0 critical/serious |
| P5-0.5 Dọn blue brand | **XONG** — `#0070BA` 594→0, thay token `var(--color-primary)`; hover #005C99→`var(--color-primary-dark)`; build lại Vite |
| P5-0.6 Form & bàn phím | **XONG phần chính** — 127 control/20 file thêm id+for; scope 0 label thiếu for, controls 187/187 labeled; clickable → button/role=button+Enter/Space; sitemap 162 `.kiosk-svg-item` + 18 `.kiosk-slot` keyboard; x-input/badge/table 0 usage → residual (không migrate) |
| P5-0.7 UX còn lại | **XONG phần chính** — Gate Monitor streamState thật + stale + role=status aria-live polite + cập nhật cuối; tabular-nums; font 9–11px→12px; bớt uppercase; ảnh Unsplash→fallback nội bộ; loading+disabled form thanh toán/contract; self-host CDN chính (Alpine/Chart/panzoom/FA/Inter/Tinos) trừ tesseract.js |
| P5-0.8 Đo bằng công cụ | **XONG** — `scripts/a11y_playwright_scan.py` (6 flows × 3 viewports + modal states + scroll + keyboard + contrast) + `scripts/check_ui_contrast.py`; before/after JSON + screenshots + `a11y_summary.md` |

---

## 2. Chi tiết theo nhóm

### P5-0.1/0.2/0.3 — Core a11y (p5-a11y-core)
- `layouts/public.blade.php`: main thành vùng cuộn `flex-1 overflow-y-auto`; icon mobile 44px; aria mobile menu; flash close 44+label; nav min-h 44.
- `resources/js/app.js`: helper `window.a11yDialog` dùng chung: focus first, trap Tab/Shift+Tab, Esc, scroll lock body+html+scrollable ancestors, focus restore; MutationObserver tự theo dõi modal (mở/đóng), mode manual cho lightbox.
- Modal: public kiosks booking modal (role=dialog, aria-modal, aria-labelledby, data-a11y-dialog), quick-filter aria-expanded/aria-controls + Esc, parking-availability dialog, image lightbox, 5 modal admin contracts (send-email, terminate, cancel, renew, deposit) + autofocus + label for/id.
- Verify pages: badge AA safe (thay emerald-500 fail 2.47:1), back link slate-600 + ≥44, pb-28 chống chatbot che footer.
- Touch: zoom 44, reset 85×44, chip 78/92×44, details close 44, booking close 44/Hủy 58×44/submit 144×44, lightbox close 44, 22 copy button payments lookup 44×44; `public/js/id-card-verifier.js` bỏ opacity-75 (3.04:1) → ring amber giữ màu AA.
- Contrast home accordion: tính màu chữ theo luminance màu DB (9 node → 0); verify contract/receipt links/badges → 0.

### P5-0.6 — Form & keyboard (p5-forms)
- Label/for: **127 controls / 20 file** thêm id+for (prefix p5b-*), 13 label tĩnh → span/div; scope cuối **155/168 có for + 13 wrap, 0 unassociated**; controls **187/187 labeled**; 0 dangling for, 0 duplicate id; 3 nhóm radio/checkbox role=group/radiogroup + aria-labelledby.
- Clickable: users table `<td @click>` → role=button tabindex=0 + Enter/Space; portal violations gallery → role=button + Enter/Space; lightbox dùng a11yDialog; 5 toggle mật khẩu auth + 3 eye profile → button 44px aria-label/pressed/controls; 29 icon-only button aria-label; 4 upload dropzone thêm sr-only button focus-visible 177×44 (Enter mở filechooser).
- Sitemap SVG: 162 `.kiosk-svg-item` + 18 `.kiosk-slot` tabindex=0, role=button, aria-label, Enter/Space mở details; focus ring.
- **Residual:** không migrate x-input/x-badge/x-table (0 usage toàn site, migrate 20+ form rủi ro); 32 clickable non-button còn lại là backdrop/panel @click.away/role=button/dropzone (đã có đường bàn phím).

### P5-0.7 — Gate Monitor & UX (p5-gate-ux)
- Gate Monitor: `isStreamConnected` chỉ true khi fetch/SSE nhận dữ liệu thật; `streamState` connecting/live/stale; SSE watchdog 6s + freshness watchdog 15s; `role=status aria-live=polite`; badge LIVE/MẤT KẾT NỐI/CHƯA KẾT NỐI; giữ `Cập nhật lần cuối: HH:MM:SS dd/mm/yyyy`. Test live→abort→recover→never-connected PASS.
- Contrast badge gate monitor: emerald/red/amber-500 → 700/800; VETC badge white/25→emerald-950; sidebar badge active; badge component danger → red-800; text-emerald/orange/amber-600 → 700/800; `tabular-nums` cho ô tiền; font 9–11px→12px; giảm uppercase dài; loading+disabled submit payment form + contract create; label/for + select-name ở payments form + contracts create/edit.
- Pagination Laravel bị `aria-prohibited-attr` → tạo `components/pagination.blade.php` dùng cho payments/contracts index.
- Chatbot widget: tách badge 2 button không nested; X aria-label 44px; CSS ẩn badge khi dialog mở; badge danger red-800.
- CDN self-host: `public/vendor/` ~2.3MB (Alpine 3.14.9, Chart.js 4.4.7, panzoom 4.5.1, FA 6.5.1, Inter 300–900, Tinos); layouts/admin, layouts/public, components/sitemap, print/print_annex/receipt, auth, layouts/internal dùng local; admin sau login 0 external request; avatar fallback initials. **Residual:** tesseract.js vẫn CDN ở 2 trang kiosk.

### P5-0.8 — Measurement (p5-measure)
- `scripts/a11y_playwright_scan.py`: Playwright Python + axe-core 4.10.2, 6 flows × 3 viewport (375×667, 768×1024, 1280×900), modal states (booking/image lightbox), scroll 375, keyboard focus trap, contrast merge; output JSON + screenshots; exit !=0 nếu critical/serious; retry 429/--delay-ms chống throttle.
- `scripts/check_ui_contrast.py`: đọc app.css + built CSS, tính contrast WCAG 2.1 AA cho 28 token pair chính + cờ `text-slate-400`/`text-gray-400`/`#0070BA` = 0.
- Final: `a11y_after_final.json` (passed=true, 20:14:22), `a11y_summary.md`, `contrast_after.json`, screens after_final 29 ảnh, before giữ `screens/before/`; before `axe_before_1280.json`, after-bulk `axe_after_bulk_1280.txt`.

---

## 3. Bằng chứng kiểm chứng

| Hạng mục | Kết quả |
|---|---|
| axe 6 flows × 3 viewport | **18/18 HTTP 200 — 0 critical / 0 serious**, moderate 6 (heading-order); before 1280: 25 crit/ser → sau bulk 14 → final **0** |
| axe modal states | booking modal + image lightbox × 3 viewport: **6/6 0 critical/serious**; admin contracts 5 modal: PASS |
| Scroll 375 | verify contract mainSH 1217/mainCH 610, receipt 1326/610, OY auto, scroll tới đáy (607/716), last bottom trong viewport; 4 flow khác không double-scroll |
| Keyboard/focus-trap | 4/4 PASS (booking 1280/375, image 1280/375): Tab/Shift+Tab trap, Esc, focus restore, scroll lock + restore |
| Contrast | 28/28 token pairs ≥4.5:1; forbidden 0; review pairs 0; 71 heuristic warnings (không gate, chủ yếu icon/tile/chữ lớn) |
| Touch | zoom 44, reset 85×44, chip 78/92×44, close 44, copy 22×44×44; small non-svg [] |
| Labels/keyboard | 155/168 for + 13 wrap; 187/187 controls labeled; 0 dangling/duplicate id; sitemap 162+18 keyboard; upload focus test PASS |
| Gate monitor | state test live→abort→recover→never-connected PASS; aria-live role=status |
| Backend | **813 passed / 7051 assertions** (62,14s) exit 0 — sau fix regression heading-order lane text |
| Build | `npm run build` exit 0 (app-Do7B48rD.js); `php artisan view:cache` exit 0; `git diff --check` root 0 / sub 0 |
| Governance | `verify_governance.ps1` PASS exit 0 |

**Sự cố trong lúc chạy:** full backend ban đầu fail `GateMonitorTest > admin and staff can view gate monitor dashboard` do p5-gate-ux đổi heading `Làn 01: Cổng vào (Lane In)` (case) + compiled view cache; đã sửa heading về `Làn 01: Cổng Vào` / `Làn 02: Cổng Ra`, `php artisan view:clear`, rerun GateMonitor 28/28 và full backend 813/7051 PASS. Lượt axe 20:10 bị 429 throttle `violation_lookup_768` do quét song song → chờ, thêm `--delay-ms 1200` + retry 429, chạy lại 18/18 200 → `passed=true`.

---

## 4. Residual / hạn chế

- Không tuyên bố WCAG toàn site: chỉ đo 6 luồng public + modal states + 5 modal admin contracts; admin còn vài moderate heading-order/axe pre-existing ngoài scope (đã ghi trong p5-b_summary/p5-c_evidence).
- 6 moderate `heading-order` còn lại trên kiosk_detail (3) + payment_lookup (3); 5 moderate modal; không critical/serious.
- 71 contrast heuristic same-element warnings (icon/tile/chữ lớn) — không gated; `--color-primary-hover` 3.16:1 (hover state).
- `tesseract.js` vẫn CDN ở 2 trang kiosk; chưa self-host (worker/wasm nặng, residual P5-0.7).
- x-input/x-badge/x-table không có usage toàn site → chưa migrate 20+ form; ghi residual.
- Sitemap keyboard làm tab-order tới booking opener 27→189 (đề xuất roving tabindex tương lai); chat FAB phủ nhẹ góc trái footer verify 375.
- PROJECT_FACTS chưa regenerate sau Phase 4/5 (snapshot 17:37:01 P3: Mobile 151, Backend 801/6980); Phase 5 không đổi test count (mobile 216, backend 813) → Phase 6 sync; round này docs Phase 5 chỉ ghi kết quả đo trong logs.
- Chưa chạy harness All lại sau Phase 5 (chỉ backend full + build + view cache + governance); CI sẽ chạy full harness.
- Không có reviewer độc lập riêng; chưa test trên thiết bị thật/ScreenReader thật (axe + Playwright headless).

## 5. Đối chiếu Gate G5

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Mobile scroll/zoom | PASS | 2 ảnh 375 top/bottom + scroll_metrics: mainSH/mainCH 1217/610, 1326/610; scrollable=true |
| Accessibility | PASS | axe 18/18 0 crit/ser; modal 6/6 0; keyboard 4/4; focus trap |
| Tương phản | PASS | contrast 28/28 ≥4.5:1; forbidden 0; axe color-contrast 0 crit/ser |
| Không vỡ UI | PASS | before/after ảnh 29; assertion Playwright; backend 813; build; diff-check 0 |

## 6. Bước tiếp theo

- G5 đạt → được phép sang **Phase 6 (QA, CI, triển khai)**.
- Phase 6: regenerate PROJECT_FACTS + sync tài liệu (số test Phase 4/5); strict test; deploy/compose/NSSM; docs vận hành; 24/7 hardening.
