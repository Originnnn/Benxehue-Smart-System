# Plan — Lớp “Tình trạng chỗ đỗ” công khai trên sitemap & vị trí điều độ cho nhà xe (mobile)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


> Ngày: 2026-12-22 · Trạng thái: đã chốt yêu cầu, bắt đầu triển khai
> Nguồn quyết định: câu trả lời người dùng tại phiên 2026-12-22 (1: A B C D · 2: A · 3: F · 4: A · 5: A · 6: A · 7: A · 8: A · 9: A · 10: triển khai ngay)

## 1. Mục tiêu

- Thêm **lớp bật/tắt “Tình trạng chỗ đỗ”** vào sitemap công khai hiện có (`/` — Sơ đồ bến & Kiosk), không tạo bản đồ mới, không mở `/admin/parking-map`.
- Dữ liệu **chỉ ở mức tổng hợp theo khu**: Trống / Đang sử dụng / Bảo trì + tổng, kèm nguồn và giờ cập nhật. Không biển số, không tài xế, không SĐT, không ảnh, không phí, không lịch.
- Áp dụng cho **tất cả 99 vị trí / 7 khu** (ZONE_A, ZONE_B, ZONE_C, ZONE_D, ZONE_DRIVER, ZONE_WAIT, ZONE_WAIT_EXT).
- **Cache 60 giây phía máy chủ**; lớp tự làm mới 60 giây/lần **khi tab đang hiển thị**; không SSE, không poll 2 giây.
- Đổi nhãn bộ lọc cũ “Vị trí đậu xe” → **“Vị trí cho thuê”** để tách khỏi dữ liệu bãi đỗ vận hành.
- Mobile (Flutter): chỉ thêm **“Vị trí được điều độ”** (mã ô + khu) vào màn chi tiết phiên đỗ của fleet; không thêm bản đồ công khai vào app.
- Giữ nguyên toàn bộ RBAC của `/admin/parking-map/*` (`role:admin,staff`).

## 2. Ngoài phạm vi

- Không tô trạng thái từng ô, không công khai `slot_code`/biển số/session trên endpoint công khai.
- Không đổi schema CSDL, không migration mới.
- Không thêm màn hình mới cho customer (chủ kiosk) hay hành khách trong mobile app.
- Không đổi `getMapPayload()`/admin console.
- Không làm tra cứu biển số tự do cho tài xế.

## 3. Kiến trúc dữ liệu

```
public sitemap (Blade + Alpine)
   └─ bật lớp → GET /api/parking-availability (guest, throttle:60,1)
        └─ PublicParkingAvailabilityController@index
             └─ ParkingSlotService::getPublicAvailability()
                  └─ Cache::remember('public_parking_availability:v1', 60s)
                       └─ ParkingSlot: groupBy(zone_code) → total/available/occupied/maintenance

fleet mobile (Flutter)
   └─ ParkingSessionDetailScreen ← FleetSession.parkingSlotCode / parkingZoneName
        └─ GET /api/v1/fleet/sessions[/{id}]  (Sanctum, ownership scoping hiện có)
             └─ VehicleEntryExit::parkingSlot() → ParkingSlot.slot_code/zone_name
```

### Hợp đồng JSON công khai (whitelist)

```json
{
  "success": true,
  "data": {
    "updated_at": "2026-12-22T10:15:00+07:00",
    "updated_at_label": "10:15 22/12/2026",
    "source": "Cổng Camera AI & RFID UHF",
    "note": "Theo ghi nhận cổng vào/ra, không phải cảm biến tại ô.",
    "summary": {"total": 99, "available": 0, "occupied": 0, "maintenance": 0},
    "zones": [
      {"zone_code": "ZONE_A", "zone_name": "Khu A - Xe khách 45 chỗ & Giường nằm", "total": 18, "available": 0, "occupied": 0, "maintenance": 0}
    ]
  },
  "error": null
}
```

### Trường bổ sung cho fleet (nullable)

- `parking_slot_code` (vd `P-42`)
- `parking_zone_name` (vd `Khu A - Xe khách 45 chỗ & Giường nằm`)

## 4. Danh sách file dự kiến sửa/thêm

| File | Thay đổi |
|---|---|
| `kiosk_rental/routes/api.php` | Thêm route public `GET /parking-availability` + `use` controller, `throttle:60,1` |
| `kiosk_rental/app/Http/Controllers/Api/PublicParkingAvailabilityController.php` | Mới — trả `respondSuccess(service->getPublicAvailability())` |
| `kiosk_rental/app/Services/ParkingSlotService.php` | Thêm hằng cache + `getPublicAvailability()` (chỉ aggregate, cache 60s) |
| `kiosk_rental/resources/views/public/kiosks/index.blade.php` | Include lớp; rename bộ lọc “Vị trí đậu xe” → “Vị trí cho thuê”; khai báo `parkingAvailabilityPanel()` |
| `kiosk_rental/resources/views/public/kiosks/partials/parking-availability-layer.blade.php` | Mới — nút bật/tắt + panel 7 khu, trạng thái loading/error/empty |
| `kiosk_rental/app/Http/Controllers/Api/FleetMobileController.php` | Eager load `parkingSlot`; thêm 2 trường vào sessions + showSession |
| `mobile_app/lib/features/vetc_portal/domain/vetc_models.dart` | `FleetSession` thêm `parkingSlotCode`, `parkingZoneName` + parse |
| `mobile_app/lib/features/vetc_portal/presentation/parking_session_detail_screen.dart` | Dòng “Vị trí được điều độ: P-xx · Khu …” |
| `kiosk_rental/tests/Feature/PublicParkingAvailabilityTest.php` | Mới — hợp đồng, whitelist PII, cache, 99 slot, RBAC admin còn khóa |
| `kiosk_rental/tests/Feature/FleetParkingSlotExposureTest.php` | Mới — fleet thấy slot của xe mình, không thấy xe người khác, null khi chưa gán |
| `mobile_app/test/p1_hardening_test.dart` | Test parse `FleetSession` có/không có trường mới |
| `mobile_app/test/new_screens_test.dart` | Test widget hiển thị “Vị trí được điều độ” |

## 5. Task breakdown & thứ tự thực hiện

- [x] **T1 — Backend public aggregate**: thêm `getPublicAvailability()` + controller + route + throttle; phiên bản cache `v1`, TTL 60s.
- [x] **T2 — Feature test backend public**: 7 khu/99 slot; cộng đúng; whitelist key; không PII; cache; guest 200; admin RBAC giữ nguyên.
- [x] **T3 — Web sitemap layer**: partial Alpine (toggle, loading/success/empty/error, nút làm mới tay, auto-refresh 60s khi tab visible, dừng khi đóng).
- [x] **T4 — Rename bộ lọc cũ**: “Vị trí đậu xe” → “Vị trí cho thuê” (label, menu, map names, comment).
- [x] **T5 — Fleet API**: eager load `parkingSlot`; thêm `parking_slot_code`, `parking_zone_name`; test scoping.
- [x] **T6 — Mobile Flutter**: `FleetSession` parse 2 trường; hiển thị dòng “Vị trí được điều độ”; test model + widget.
- [x] **T7 — Kiểm chứng**: `php artisan test --filter=PublicParkingAvailability`, `--filter=ParkingSlotMap`, `--filter=FleetParkingSlotExposure`; `pint --test`; `flutter analyze`; `flutter test` (2 file liên quan).
- [x] **T8 — Tài liệu/Archify**: cập nhật plan (tick), vẽ workflow mới trong `docs/architecture/` theo Archify protocol; ghi báo cáo kết quả kèm log.

## 6. Ma trận ca kiểm thử

| Ca | Kỳ vọng |
|---|---|
| Guest gọi `/api/parking-availability` | 200, `success=true`, 7 zone, summary.total=99 |
| Có 1 ô occupied + 1 ô maintenance | summary/zone cộng đúng; trường còn lại = 0 |
| Payload công khai | không chứa plate/driver/phone/snapshot/plan/session/operator/estimate |
| Gọi lần 2 trong 60s sau khi DB đổi | vẫn dữ liệu cũ (cache); sau 61s ra dữ liệu mới |
| `customer` gọi API admin parking | vẫn 403/302 như cũ |
| Thiếu migration? | chỉ đọc `parking_slots` hiện có, không migration |
| Sitemap công khai | có nút “Tình trạng chỗ đỗ”, không còn nhãn bộ lọc “Vị trí đậu xe” (đổi “Vị trí cho thuê”) |
| Fleet xem sessions | có `parking_slot_code`, `parking_zone_name` cho xe của mình; không lộ xe fleet khác |
| Fleet session chưa gán ô | 2 trường = null; UI hiển thị “Chưa được điều độ” |
| Flutter parse thiếu trường | không crash, null an toàn |

## 7. Ghi chú vận hành & rủi ro

- `occupied` = phiên mở + ô được điều độ chỉ định (không có cảm biến từng ô) — câu `note` trong payload và UI phải thể hiện đúng điều này.
- Cache 60s: sau thao tác gán/giải phóng trên console, sitemap công khai có thể trễ tối đa ~60s + nhịp làm mới — đúng lựa chọn người dùng.
- Không dùng lại `getMapPayload()` (chứa PII + nặng). Endpoint public chỉ chạy trên 99 dòng `parking_slots` và `Cache::remember`.
- Toàn bộ public layer là đọc; không có endpoint ghi nào được mở cho guest.
- Font/icon: dùng FontAwesome & token hiện có (Emerald `#006C53`), vùng chạm ≥44px, focus ring rõ.

## 8. Lệnh kiểm chứng

```powershell
cd kiosk_rental
php artisan test --filter=PublicParkingAvailabilityTest
php artisan test --filter=ParkingSlotMapTest
php artisan test --filter=FleetParkingSlotExposureTest
./vendor/bin/pint --test
cd ..\mobile_app
flutter analyze
flutter test test/p1_hardening_test.dart test/new_screens_test.dart
```

---

## 9. Kết quả thực hiện (2026-12-22)

- **Backend public**: thêm `GET /api/parking-availability` (guest, `throttle:60,1`) → `PublicParkingAvailabilityController@index` → `ParkingSlotService::getPublicAvailability()`; chỉ trả summary + 7 zone (99 slot), whitelist field, không PII; `Cache::remember('public_parking_availability:v1', 60)`.
- **Web**: partial `public/kiosks/partials/parking-availability-layer.blade.php` + `parkingAvailabilityPanel()` trong `public/kiosks/index.blade.php`; toggle, loading/success/empty/error, nút làm mới, auto-refresh 60s khi tab visible, dừng khi đóng; đổi nhãn bộ lọc cũ → “Vị trí cho thuê”.
- **Fleet API**: `FleetMobileController` eager-load `parkingSlot`; payload sessions + showSession thêm `parking_slot_code`, `parking_zone_name` (nullable, ownership scoping giữ nguyên).
- **Mobile**: `FleetSession` parse 2 trường mới (an toàn khi thiếu); `ParkingSessionDetailScreen` hiển thị “Vị trí được điều độ: P-xx · Khu …” / “Chưa được điều độ”.
- **Archify**: `.archify/public-parking-availability-20261222/candidate.json` → `docs/architecture/public-parking-availability-workflow.html` (finalize: validate pass / deliver pass / check pass / browser-check pass).

### Bằng chứng kiểm chứng

- `php artisan test --filter=PublicParkingAvailabilityTest` → 6 passed (671 assertions).
- `php artisan test --filter=FleetParkingSlotExposureTest` → 1 passed (18 assertions).
- `php artisan test --filter="PublicParkingAvailabilityTest|ParkingSlotMapTest|FleetParkingSlotExposureTest|ParkingDispatchScheduleTest|SitemapColorPaletteTest"` → 37 passed (950 assertions).
- Full backend suite: `php artisan test` → **675 passed (5,926 assertions)** · 73.25s.
- Full Flutter suite: `flutter test` → **151 tests passed**.
- Browser smoke (Chrome headless 159, CDP): trang `/` load OK, Alpine active, click `btn-parking-availability` mở panel — hiển thị 7 khu, tổng 99 ô (dev DB: 99 trống), 0 exception JS; ảnh chụp kiểm tra sau khi chỉnh nút sang góc phải dưới để tránh chatbot.
- `flutter analyze` crash analysis-server (exit 255, lỗi môi trường) — đã dùng `dart analyze` (No issues found) và `flutter test` làm bằng chứng thay thế.
- `./vendor/bin/pint --test` trên 6 file backend đã sửa → PASS.
- `dart analyze` → No issues found (exit 0). `flutter analyze` bị analysis-server crash môi trường, đã dùng `dart analyze` thay thế.
- `flutter test test/p1_hardening_test.dart test/new_screens_test.dart` → 14 passed.
- `php artisan view:cache` + clear → OK; render `/` trả 200, 3 inline script đều parse hợp lệ bằng Node; có nút `btn-parking-availability`, không còn nhãn cũ.
- `php artisan route:list --path=parking-availability` → `GET|HEAD api/parking-availability ... PublicParkingAvailabilityController@index`.
