# Delivery — Lớp “Tình trạng chỗ đỗ” công khai trên sitemap & vị trí điều độ cho nhà xe

**Ngày:** 2026-12-22 · **Trạng thái:** đã triển khai + kiểm chứng, chờ nghiệm thu
**Phạm vi:** `kiosk_rental/` (web công khai + API), `mobile_app/` (fleet detail), `docs/`, `.archify/`
**Plan:** [2026-12-22-public-parking-availability.md](../plans/archive/2026-12-22-public-parking-availability.md)

## 1. Quyết định yêu cầu đã chốt

| # | Nội dung | Lựa chọn |
|---|---|---|
| 1 | Đối tượng | A B C D — khách vãng lai, fleet, tài xế, staff |
| 2 | Mức chi tiết | A — tổng hợp theo khu |
| 3 | Khu vực | F — tất cả 99 vị trí (7 khu, gồm ZONE_WAIT_EXT 94–99) |
| 4 | Trạng thái | A — Trống / Đang sử dụng / Bảo trì + nguồn + giờ cập nhật |
| 5 | Gắn sitemap | A — lớp bật/tắt “Tình trạng chỗ đỗ” |
| 6 | Bộ lọc cũ | A — đổi nhãn “Vị trí đậu xe” → “Vị trí cho thuê” |
| 7 | Độ tươi | A — Cache 60s + tự làm mới khi tab hiển thị |
| 8 | Mobile | A — thêm vị trí được điều độ cho fleet |
| 9 | Kế hoạch | A — đặc tả + lộ trình + file/test |
| 10 | Ưu tiên | Triển khai ngay |

## 2. Đã giao

### 2.1. Backend công khai

- `GET /api/parking-availability` (guest, `throttle:60,1`) → `PublicParkingAvailabilityController@index` → `ParkingSlotService::getPublicAvailability()`.
- Dữ liệu whitelist: `updated_at`, `updated_at_label`, `source`, `note`, `summary` (4 khoá), `zones` (7 phần tử, mỗi phần tử 6 khoá). Không có biển số/tài xế/SĐT/ảnh/phí/lịch/session.
- `Cache::remember('public_parking_availability:v1', 60)`; tổng hợp từ 99 dòng `parking_slots` (groupBy zone_code).
- Không sửa migration/schema; `/admin/parking-map/*` vẫn `role:admin,staff`.

### 2.2. Sitemap công khai

- Partial mới `resources/views/public/kiosks/partials/parking-availability-layer.blade.php`: nút “Tình trạng chỗ đỗ” (góc phải dưới), panel 7 khu + tổng 3 trạng thái; loading / success / empty / error; nút làm mới tay; Esc đóng; `aria-expanded`, `role=dialog`, vùng chạm 44px, focus ring.
- `parkingAvailabilityPanel()` trong `public/kiosks/index.blade.php`: fetch khi mở, tự làm mới 60s khi tab visible, bỏ qua khi tab ẩn, mở lại sau >60s thì gọi ngay.
- Đổi nhãn bộ lọc cũ → “Vị trí cho thuê” (label, menu, map names, comment) — tách khỏi số liệu bãi đỗ vận hành.
- Đã chỉnh vị trí nút sang phải dưới sau khi ảnh chụp đầu tiên cho thấy chatbot che mất nút.

### 2.3. Fleet API + mobile

- `FleetMobileController::sessions()` + `showSession()`: eager load `parkingSlot`, thêm `parking_slot_code`, `parking_zone_name` (nullable). Ownership scoping giữ nguyên.
- `FleetSession` (Dart) thêm `parkingSlotCode`, `parkingZoneName`; parse an toàn khi thiếu.
- `ParkingSessionDetailScreen`: dòng “Vị trí được điều độ: P-xx · Khu …” hoặc “Chưa được điều độ”.

### 2.4. Tài liệu / Archify

- Plan: `docs/superpowers/plans/archive/2026-12-22-public-parking-availability.md` (đã tick + ghi bằng chứng).
- Archify: `.archify/public-parking-availability-20261222/candidate.json` → `docs/architecture/public-parking-availability-workflow.html` (validate pass · deliver pass · check pass · browser-check pass).
- Cập nhật `codebase-map.md` của `bxh-backend-fintech` với endpoint mới.

## 3. File thay đổi chính

| File | Loại |
|---|---|
| `kiosk_rental/routes/api.php` | sửa — route guest mới |
| `kiosk_rental/app/Http/Controllers/Api/PublicParkingAvailabilityController.php` | thêm |
| `kiosk_rental/app/Services/ParkingSlotService.php` | sửa — `getPublicAvailability()` + 2 hằng cache |
| `kiosk_rental/resources/views/public/kiosks/index.blade.php` | sửa — include + JS component + rename bộ lọc |
| `kiosk_rental/resources/views/public/kiosks/partials/parking-availability-layer.blade.php` | thêm |
| `kiosk_rental/app/Http/Controllers/Api/FleetMobileController.php` | sửa — 2 trường slot |
| `kiosk_rental/tests/Feature/PublicParkingAvailabilityTest.php` | thêm |
| `kiosk_rental/tests/Feature/FleetParkingSlotExposureTest.php` | thêm |
| `mobile_app/lib/features/vetc_portal/domain/vetc_models.dart` | sửa |
| `mobile_app/lib/features/vetc_portal/presentation/parking_session_detail_screen.dart` | sửa |
| `mobile_app/test/p1_hardening_test.dart`, `mobile_app/test/new_screens_test.dart` | sửa — test mới |

## 4. Bằng chứng kiểm chứng

| Lệnh / bước | Kết quả |
|---|---|
| `php artisan test --filter=PublicParkingAvailabilityTest` | 6 passed (671 assertions) |
| `php artisan test --filter=FleetParkingSlotExposureTest` | 1 passed (18 assertions) |
| Filter 5 test class liên quan (Public, ParkingSlotMap, FleetExposure, DispatchSchedule, SitemapColorPalette) | 37 passed (950 assertions) |
| `php artisan test` (full backend) | **675 passed (5,926 assertions)**, 73.25s |
| `flutter test` (full mobile) | **151 tests passed** |
| `dart analyze` | No issues found (exit 0) |
| `./vendor/bin/pint --test` (6 file backend đã sửa) | PASS |
| `php artisan view:cache` / `view:clear` | OK |
| Render `/` + Node syntax check | 3 inline script hợp lệ; có nút mới; không còn nhãn cũ |
| Chrome headless 159 (CDP): load `/`, click nút | panel mở, 7 khu, tổng 99 ô, 0 exception JS; ảnh chụp kiểm tra OK |
| `php artisan route:list --path=parking-availability` | `GET\|HEAD api/parking-availability` → PublicParkingAvailabilityController@index |

## 5. Lưu ý / giới hạn

- `flutter analyze` crash analysis-server (exit 255) hai lần — lỗi môi trường; đã thay bằng `dart analyze` (0 issue) + full `flutter test` (151 pass). Đã xoá 2 log crash tạm.
- Chưa có cảm biến từng ô: “Đang sử dụng” = phiên mở + ô được điều độ chỉ định; câu note hiển thị trong panel.
- Cache 60s → sau thao tác trên console, sitemap công khai có thể trễ tối đa ~60s + nhịp làm mới (đúng lựa chọn đã chốt).
- Không có migration; không đổi dữ liệu hiện có.
