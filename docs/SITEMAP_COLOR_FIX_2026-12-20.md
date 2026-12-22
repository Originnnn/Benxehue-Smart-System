# SITEMAP COLOR FIX — 2026-12-20

## Bối cảnh

Người dùng phát hiện **màu phân loại trên sitemap bị sai** tại https://benxehue.cloud/. Đối chiếu với bản đồ cũ https://benxehue.vn/so-do-ben-xe?ben=phia-nam (ảnh gốc `public/template/html/images/map-phianam.jpg`, 1829×1272) và DB local cho thấy nhiều lỗi chồng nhau.

## Nguyên nhân gốc

1. **Hai nguồn màu**: sidebar dùng `rental_types.color`; ô bản đồ dùng `colorMap`/`facilityColors` hard-code trong JS → khi DB/JS lệch nhau thì BV-0109 có header xanh nhạt `#3FA9F5` nhưng ô bản đồ xanh đậm `#0070BA`.
2. **Tô màu theo trạng thái thay vì phân loại**: `getKioskColor()` trả `#DD3433` cho mọi KIOSK `available`, bỏ qua `rental_type_id`. Sau cleanup local, 67 kiosk available thuộc đủ loại đều thành đỏ.
3. **Đỗ xe bị tô kín ô theo 4 màu nhóm**: bản đồ cũ dùng nền cam `#F7921E` cho toàn bộ ô đỗ xe + 4 **chấm màu**; code mới tô cả ô, lại gộp 2 nhóm “đứng tài xe” vào cùng `#5281de`.
4. **Dữ liệu live cũ**: 10 kiosk bị gán sai loại (5 Văn phòng giao dịch → Bán Vé; 2 Phòng nghỉ → Dịch vụ khác; PN-0238/0239 → Mặt bằng; MB-0037 → Bán Vé) nên màu cũng sai; live thiếu 2 nhóm Văn phòng/Phòng nghỉ.
5. **Live thiếu CSS build**: `app-Cskp2b27.css` cũ thiếu class responsive → desktop `#map-wrapper` rộng 0, trang chỉ còn danh sách. Local đã build `app-DNkOyk-A.css` (có `xl:w-[390px]`, `lg:w-[360px]`, …).

## Chuẩn màu từ bản đồ cũ

| Loại hình | Màu cũ | Loại hình | Màu cũ |
| :--- | :--- | :--- | :--- |
| Kho | `#93268F` | Đỗ xe | `#F7921E` |
| Gara | `#2D3192` | Ăn uống | `#8DC73F` |
| Bán Vé | `#3FA9F5` | Dịch vụ khác | `#FF7BAD` |

- Văn phòng giao dịch `#F15A24`, Phòng nghỉ lái phụ xe `#D81B60`, Mặt bằng cho thuê `#DD3433`, Kiểm soát & Bảo vệ `#0070BA` (các loại mới, không có trong bản đồ cũ).
- 4 nhóm chờ/đứng tài xe: chờ giường nằm `#FFF100` (70, 78–83, 88–90); chờ 29 ghế `#FE0000` (71–77, 84–87, 91–93); đứng giường nằm `#15D2F2` (53–58, 69); đứng 29 ghế `#18EC3F` (59–68).

## Thay đổi đã thực hiện

- `resources/views/components/sitemap.blade.php`:
  - nhận `rentalTypes` từ controller, xuất `window.kioskTypeColors` (đơn nguồn màu loại hình);
  - bỏ hoàn toàn `colorMap`/`facilityColors`/nhánh `available → đỏ`; màu ô = `rental_types.color`;
  - thêm 41 chấm màu (`#parking-group-dots`) cho 4 nhóm chờ/đứng; nền tất cả ô Đỗ xe = `#F7921E`;
  - thêm chú thích chấm màu bên dưới bản đồ (không đè lên map).
- `resources/views/public/kiosks/index.blade.php`: truyền `rentalTypes`; bỏ đoạn JS cũ cưỡng bức mọi FACILITY thành `#ffb825`.
- `resources/views/public/kiosks/show.blade.php`: truyền `rentalTypes` cho sitemap ở trang chi tiết.
- `database/seeders/RentalTypeSeeder.php`: palette cũ (1–6) + màu mới 7–10.
- `database/migrations/2026_12_20_000009_align_sitemap_colors_and_classifications.php`: cập nhật các palette, tạo loại hình 7/8 nếu thiếu và sửa 10 kiosk gán sai nhóm; không tạo master data trong DB test trống.
- `tests/Feature/Portal/SitemapColorPaletteTest.php`: 3 test mới (palette từ DB/không còn colorMap, migration, seeder).
- Build lại Vite: `public/build/manifest.json` → `app-DNkOyk-A.css`; `public/build` bị `.gitignore`, cần upload/deploy riêng.

## Kiểm chứng

- `php artisan test`: **659 passed / 5.146 assertions** — `PROJECT_FACTS` sinh lúc **2026-12-20 13:19:50** (3 test mới).
- Render Playwright 1440 px sau khi bỏ `public/hot` (dùng build CSS): map rộng **1049 px**, sidebar 390 px; không tràn ngang; 0 JS error.
- Màu pin theo loại sau fix: Kho 2×`#93268F`, Gara 11×`#2D3192`, Bán Vé 16×`#3FA9F5` (+1 chưa có svg), Đỗ xe 97×`#F7921E`, Ăn uống 12×`#8DC73F`, Dịch vụ khác 2×`#FF7BAD`, VP 5×`#F15A24`, Phòng nghỉ 4×`#D81B60`, Mặt bằng 12×`#DD3433`, Kiểm soát 1×`#0070BA`.
- 41 chấm: 10 vàng `#FFF100`, 14 đỏ `#FE0000`, 7 cyan `#15D2F2`, 10 xanh lá `#18EC3F` — đúng số ô của bản đồ cũ.
- Trước/sau: [trước](figures/sitemap-color-before-2026-12-20.png) · [sau](figures/sitemap-color-after-2026-12-20.png).

## Còn lại / cần deploy

- **Bản live `benxehue.cloud` chưa được deploy** trong phiên này (không có quyền truy cập hosting). Khi deploy local code: phải chạy `php artisan migrate --force` để áp migration màu + phân loại, và **upload `public/build`** (đang bị gitignore) để hết lỗi desktop-mobile; sau đó `php artisan optimize:clear`.
- 2 kiosk chưa có `svg_id` nên không được tô màu: `MB-0027` và `VE-0114` — cần gán `kiosk_positions.svg_id` để hiển thị.
- ~~`admin/kiosks` có script `getKioskColor` riêng ... chưa nằm trong phạm vi~~ → **đã xử lý ở mục 9 (bổ sung sau khi người dùng báo lỗi).**

## 9. Bổ sung — Sitemap quản trị `/admin/kiosks` (cùng lỗi màu & tên)

Người dùng báo `/admin/kiosks` hiển thị màu và tên chưa đúng. Đối chiếu lại code cho thấy bản fix sitemap công khai trước đó **chưa áp dụng cho trang admin** — trang này vẫn có đường màu riêng.

### Nguyên nhân gốc (admin)

1. `KioskController::index()` trả `mapKiosks` nhưng **thiếu `classification`, `group_name`, `rental_type_color`** → JS `getKioskColor()` không bao giờ vào nhánh FACILITY; mọi kiosk `available` rơi vào màu đỏ `#DD3433`. Vì vậy toàn bộ 163 ô sẵn sàng đỏ (ảnh before).
2. JS admin còn `facilityColors` và `colorMap` hard-code, lệch palette `rental_types.color` (ví dụ Đỗ xe `#FFB825` thay vì `#F7921E`, Ăn uống `#7AC943` thay vì `#8DC73F`, Kho `#93288F` thay vì `#93268F`…).
3. 4 nhóm chờ/đứng tài bị tô kín ô (2 nhóm đứng dùng chung `#5281de`) thay vì nền cam + chấm màu như sitemap cũ.
4. Nhãn trong ô lấy `kiosk.code` (FAC-053, FNB-0012…) thay vì `kiosk.name` → sai "tên"; nhãn dài tràn ô; `initSvgMap()` bị gọi hai lần (100ms/400ms) nên chữ bị nhân đôi.
5. Legend tĩnh dùng tên rút gọn/không đủ và màu cũ ("DV khác", "Bến đỗ", "Chờ tài"…), thiếu "Mặt bằng cho thuê", "Kiểm soát & Bảo vệ".

### Fix đã làm

- `KioskController::index()`: bổ sung `classification`, `group_name`, `rental_type_color` vào từng phần tử `mapKiosks`; truyền `parkingZoneLegend` (4 nhóm, đúng quy ước cũ); sắp `rentalTypes` theo `sort_order`.
- `admin/kiosks/index.blade.php`:
  - `getKioskColor()` nhánh mặc định trả `rentalTypeColors[rental_type_id]` (nguồn `rental_types.color`) → không còn `facilityColors`/`colorMap` hay `available → đỏ`;
  - thêm `renderParkingGroupDots()` vẽ chấm màu 4 nhóm chờ/đứng tài trên nền cam `#F7921E`;
  - nhãn ô dùng `kiosk.name` (ưu tiên) rồi mới `kiosk.code`, tự co chữ/xuống dòng/cắt đuôi theo bbox;
  - `initSvgMap()` idempotent (guard `dataset.kioskMapInitialized`) tránh nhân đôi nhãn/dot/listener;
  - state mới: `rentalTypeColors`, `parkingGroupDotColors`.
- `admin/kiosks/partials/map-view.blade.php`: chế độ mặc định đổi tên "Trạng thái" → **"Loại hình"**; legend sinh động từ `$rentalTypes` (đủ tên + màu DB) và `$parkingZoneLegend` (4 chấm màu).
- Test mới `AdminKioskMapTest::test_admin_sitemap_uses_db_type_colors_names_and_facility_group_metadata`.

### Bằng chứng

- `php artisan test tests/Feature/Admin/AdminKioskMapTest.php tests/Feature/Portal/SitemapColorPaletteTest.php tests/Feature/Admin/AdminPagesTest.php`: **22 passed / 78 assertions**.
- Reload Brave (đang đăng nhập admin) — ảnh trước/sau:
  [before](figures/admin-sitemap-color-before-2026-12-20.png) · [after](figures/admin-sitemap-color-after-2026-12-20.png).
- Sau fix: ô Kho/Gara/Bán Vé/Ăn uống/DV khác/Văn phòng/Phòng nghỉ/Mặt bằng/Kiểm soát theo đúng `rental_types.color`; các ô bãi xe nền cam kèm 4 chấm (vàng chờ giường nằm, đỏ chờ 29 ghế, cyan đứng giường nằm, xanh lá đứng 29 ghế); nhãn hiện tên thật (Tý lóp, Cà phê Win, số 53…).

## 10. Bổ sung — Bộ lọc Loại hình trên map `/admin/kiosks` không tác dụng

Người dùng chọn "Văn phòng giao dịch" ở dropdown Loại hình nhưng sơ đồ không đổi.

### Nguyên nhân

- `get filteredMapKiosks()` chỉ lọc theo `selectedZone`, `searchQuery`, `selectedStatus` — **thiếu hoàn toàn điều kiện `selectedType`**.
- `init()` chỉ `$watch` `selectedZone`, `searchQuery`, `selectedStatus` — thiếu watcher `selectedType`.
- `applyFilters()` chỉ xử lý khi `currentView === 'table'` (đổi URL/reload); ở map view gọi `applyFilters()` không làm gì.
- Nhãn `<text>` và chấm màu là sibling ngoài `.kiosk-svg-item` nên khi ô bị làm mờ, chữ/chấm vẫn sáng (gây cảm giác lọc chưa ăn).

### Fix đã làm (`admin/kiosks/index.blade.php`)

- Thêm `$watch('selectedType', () => this.applySvgFilters())`.
- Thêm điều kiện lọc `String(k.rental_type_id) !== String(this.selectedType)` trong `filteredMapKiosks`.
- `applyFilters()` cập nhật URL cho cả map view bằng `history.replaceState` (F5 giữ bộ lọc); `resetFilters()` gọi `applyFilters()` ở map view để xoá query `rental_type_id` khỏi URL.
- Gắn `data-kiosk-id` cho nhãn text và chấm màu; `applySvgFilters()` ẩn nhãn/chấm của các ô bị loại khỏi bộ lọc.

### Kiểm chứng

- Chọn "Văn phòng giao dịch": 5 ô Văn phòng giao dịch sáng đúng màu `#F15A24`, các loại khác bị làm mờ; URL thành `/admin/kiosks?rental_type_id=7`; F5 vẫn giữ lọc.
- Bấm "Đặt lại": dropdown về "Tất cả loại thuê", URL về `/admin/kiosks`, toàn bộ map sáng màu lại.
- Ảnh: [admin-kiosks-filter-van-phong-2026-12-20.png](figures/admin-kiosks-filter-van-phong-2026-12-20.png)
- `AdminKioskMapTest`: **2 passed / 27 assertions** (có assert cho watcher + điều kiện lọc loại hình).
