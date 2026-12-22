# GOAL — Sơ đồ điều độ chờ tài xuất bến theo thời gian thực

> Ngày lập: 2026-12-20 · Phạm vi: `kiosk_rental/` (+ tài liệu/Archify) · Trạng thái: đang thực hiện
> Nguồn nghiệp vụ: `sơ đồ chờ tài xuất bến bxpn.xlsx` (99 vị trí) và `(92-83)-(28-49) ( daungang).xlsx`

## 1. Bối cảnh và vấn đề

`/admin/parking-map` hiện là sơ đồ **52 ô P-01..P-52** lấy từ nhóm `PARK-0001` của sitemap.
Mỗi ô có một `vehicle_type` cố định, ba trạng thái `available/occupied/maintenance`, gắn với
`vehicle_entries_exits.parking_slot_id` và `parking_slots.current_session_id`.

Camera AI và RFID UHF đã có luồng fusion tại cổng: đối soát ±5 giây, tạo `VehicleEntryExit`, gọi
`ParkingSlotService::assignAvailableSlotForSession()` khi vào và `releaseSlotForSession()` khi ra.
`/admin/parking-map/live-data` được poll 2–3 giây nên trạng thái ô đã cập nhật gần thời gian thực.

Hai file Excel cho thấy nghiệp vụ thật là **điều độ theo thời gian** trên **99 vị trí**:
- Một ô có thể có nhiều lượt/nhà xe/tuyến trong ngày (ví dụ ô 56 có 10 lượt).
- Một ô có thể đổi loại xe theo giờ (ví dụ ô 35: Ngọc Thông 1 34 chỗ 4h30–17h00, sau đó 2 xe
  trung chuyển 16 chỗ 17h00–4h30).
- Có trạng thái Chờ tài / Đứng tài / Chờ tài - xuất bến / qua đêm / full 24/24 / xe khác ghép vào.
- File 2 chi tiết đến biển số, giờ đến → giờ đứng tài → xuất bến và ghi chú dùng thêm ô trống.

Sitemap đã có hình cho các mã 01–93 (PARK-0001 01–52; DRIVER-0001 53–69; WAIT-0001 70–93).
Mã 94–99 có trong file Excel nhưng **chưa có hình trong sitemap**.

## 2. Mục tiêu (Goal)

Nâng `/admin/parking-map` từ bản đồ 52 ô tĩnh thành **sơ đồ điều độ chờ tài xuất bến**:

1. Lưu được lịch theo thời gian cho 99 vị trí (nhiều lịch/ô/ngày, có qua đêm, có nhóm ô dùng chung).
2. Trả về mỗi ô: trạng thái thực tế + kế hoạch đang/ sắp tới + trạng thái suy diễn + độ lệch.
3. Khi Camera/RFID tạo phiên, ưu tiên gán ô theo kế hoạch (nhà xe/tuyến/thời gian; biển nếu có),
   fallback về logic cũ; không phá vỡ fusion ±5s, chống trùng, chống tráo thẻ, chống tailgating.
4. Không tự coi kế hoạch là thực tế: lịch không tự chiếm ô, không tự giải phóng ô.
5. Cập nhật gần thời gian thực (poll 2–3 giây hiện có + cache bump, tuỳ chọn SSE).
6. Có cảnh báo: đã đến giờ mà chưa thấy xe vào, xe đã vào nhưng lệch kế hoạch, quá giờ xuất bến.
7. Có migration, model, seeder, importer dữ liệu đã làm sạch, test hồi quy và tài liệu Archify.

## 3. Ngoài phạm vi (Non-goals)

- Không có cảm biến từng ô: **không** khẳng định “xe đang đỗ vật lý tại ô X” nếu chưa có xác nhận tại ô.
  Trạng thái thực tế chỉ là “phiên xe đang mở trong bến + ô được điều độ chỉ định”.
- Không tự giải phóng ô khi đồng hồ vượt giờ xuất bến.
- Không sửa pipeline nhận diện/OCR/tracker/ROI; không đổi cửa sổ fusion ±5 giây, dedup 8/10 giây.
- Không tự chọn một trong hai file khi chúng xung đột: file 1 là lịch nền đã chuẩn hoá; file 2 là
  nguồn chi tiết dùng cho ca kiểm thử/cập nhật sau khi nghiệp vụ xác nhận.
- Không bịa toạ độ hình học cho 94–99: đưa vào dữ liệu nhưng ghi rõ “chưa có trên sơ đồ”.

## 4. Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Vị trí / slot | Mã 01–99, map sang `parking_slots.slot_code = P-XX` |
| Lịch (schedule) | Một dòng kế hoạch: nhà xe, tuyến, khung giờ, giờ xuất bến, ghi chú |
| Nhóm ô (slot_group) | Tên sheet nhiều ô, ví dụ `15-16-17-18-19-20` — một lượt dùng được một ô trống trong nhóm |
| Phiên (session) | `VehicleEntryExit` — xe thực sự vào/ra bến |
| Fusion | Kết quả đối soát Camera ↔ RFID: `verified`, `camera_only`, `rfid_only`, `mismatch` |
| Plan state | Trạng thái suy diễn từ lịch + phiên thực tế |

## 5. Yêu cầu chức năng

### FR-01 — Mở rộng 99 vị trí
- Seeder tạo đủ P-01..P-99, không trùng `slot_code`/`svg_id`.
- 01–52 giữ nguyên zone/type hiện có (không phá test cũ).
- 53–69 → zone `ZONE_DRIVER` (đứng tài); 70–93 → `ZONE_WAIT` (chờ tài); 94–99 → `ZONE_WAIT_EXT`.
- `vehicle_type` cho 53–93 theo nhóm sitemap (giường nằm = `sleeper_bus`, 29 ghế = `coach_29`);
  94–99 lấy theo lịch (`coach_29`).
- View map hiển thị thêm nhóm `DRIVER-0001` và `WAIT-0001` (lấy đúng hình học từ sitemap).
  94–99 không vẽ bịa; vẫn có trong payload/DB với `has_map_geometry = false`.

### FR-02 — Lưu lịch theo thời gian
Bảng `parking_slot_schedules`: khoá ngoài tuỳ chọn `parking_slot_id` (ô cụ thể) HOẶC
`slot_group` (nhóm ô trong sheet); `operator_name`, `route`, `plate_number`, `plate_normalized`,
`seat_label`, `vehicle_type`, `window_start`, `window_end`, `is_overnight`, `is_all_day`,
`arrival_time`, `stand_time`, `departure_time`, `departure_label`, `status_label`, `note`,
`note_2`, `source_file`, `source_sheet`, `source_row`, `is_active`, `sort_order`.
Một dòng nguồn không được nhập hai lần (unique source_file+sheet+row).

### FR-03 — Chuẩn hoá dữ liệu từ Excel
- Script/nguồn dữ liệu chuẩn hoá đặt trong repo (không phụ thuộc đường dẫn Downloads khi chạy).
- Quy tắc giờ: khoảng `[start, end)`; nếu `end < start` → qua đêm (end +24h).
  Hỗ trợ `24/7`.
- `loại` 16→`minibus_16`, 29→`coach_29`, 34/44/45→`bus_45`, 5–7 chỗ→`car`, 22→`coach_29` (ghi
  nhận seat_label gốc để người dùng đối chiếu).
- Bản ghi lỗi giờ rõ ràng (122h45, 7h300, 7hh30, 5h thiếu đuôi) được **loại khỏi lịch hoạt động**
  và ghi vào báo cáo lỗi — không tự sửa bừa.
- Sheet nhiều ô: lưu `slot_group` = tên sheet; khi gán chọn một ô trống phù hợp trong nhóm.

### FR-04 — Suy diễn trạng thái kế hoạch
Với thời điểm `now` (Asia/Ho_Chi_Minh), mỗi ô có:
- `current_plan`: lịch đang trong khoảng hiện tại (ưu tiên lịch có `parking_slot_id` khớp ô;
  nếu nhóm thì khớp qua `slot_group`).
- `next_plan`: lịch bắt đầu sau `now` gần nhất.
- `plan_state`: `maintenance` | `on_track` | `off_plan` | `overdue` | `waiting_vehicle` |
  `upcoming` | `empty`.
  - `on_track`: có phiên đang mở và `vehicle_entries_exits.parking_schedule_id` = lịch hiện tại.
  - `off_plan`: có phiên mở nhưng không khớp lịch hiện tại (hoặc lịch khác).
  - `overdue`: có phiên khớp lịch nhưng đã quá `departure_time` (hoặc `window_end`) mà chưa ra.
  - `waiting_vehicle`: trong khung lịch nhưng chưa có phiên.
  - `upcoming`: có lịch sắp tới trong 30 phút, chưa có phiên.
  - `empty`: không có lịch hiện/sắp tới và không có phiên.
- `deviation`: null hoặc `expected_not_arrived`, `occupied_off_plan`, `overdue_departure`.

### FR-05 — Gán ô ưu tiên kế hoạch
- Thứ tự: (1) lịch khớp biển chuẩn hoá nếu có → (2) lịch khớp `operator_name` + tuyến →
  (3) lịch khớp nhà xe → (4) fallback logic hiện tại (ưu tiên assigned_operator, tương thích cỡ).
- Chỉ dùng lịch đang hiệu lực tại `event_time` của phiên (không phải lúc cron chạy).
- Ô đích phải `available`, không bảo trì, tương thích kích thước. Không cướp ô của phiên khác.
- Ghi `vehicle_entries_exits.parking_schedule_id` + `allocation_source` (`plan`/`fallback`/`manual`).
- Khi lịch chỉ định ô cụ thể mà ô đó đang bận → thử ô khác cùng `slot_group` (nếu nhóm), rồi mới
  fallback; ghi cảnh báo.
- Không thay đổi các chốt an ninh: mismatch/tailgating/inactive không gán ô.
- Mọi thao tác nằm trong `DB::transaction` + `lockForUpdate` hiện có.

### FR-06 — Payload realtime
`GET /admin/parking-map/live-data` (và `initialPayload`) bổ sung:
- mỗi slot: `plan.current`, `plan.next`, `plan.items` (toàn bộ lịch đang active hôm nay),
  `plan_state`, `deviation`, `plan_label`.
- top-level: `plan_summary` (số ô có lịch hôm nay, waiting_vehicle, on_track, off_plan, overdue).
- `server_time` tiếp tục có; các field cũ giữ nguyên tương thích.
- Khi gán/chuyển/giải phóng ô, cache marker `gate_monitor_last_update` tiếp tục được bump → polling
  2–3 giây thấy ngay. Thêm SSE tuỳ chọn `GET /admin/parking-map/stream` nếu môi trường FPM hỗ trợ.

### FR-07 — Hiển thị trên UI
- Chọn ô → panel chi tiết có khối “Kế hoạch chờ tài hôm nay”: giờ, nhà xe, tuyến, trạng thái,
  xuất bến, ghi chú; đánh dấu lịch hiện tại/sắp tới.
- Badge `plan_state` + % độ lệch; không dùng chữ “đang đỗ tại ô” khi chỉ có dữ liệu cổng.
- Thêm nhãn/legend trạng thái kế hoạch; dữ liệu thực tế (occupied/maintenance) vẫn là màu nền chính.
- Không phá các chức năng cũ: gán/chuyển/giải phóng/cập nhật cấu hình/lọc/tìm kiếm.

### FR-08 — Kiểm thử và tài liệu
- Unit/Feature test: đủ 99 slot; import source row unique; state suy diễn (on_track/off_plan/overdue/
  waiting_vehicle/upcoming/empty); gán ưu tiên kế hoạch; fallback khi hết lịch; không cướp ô;
  không tự giải phóng khi quá giờ; payload tương thích.
- Chạy `php artisan test --filter=Parking` và các test liên quan gate/fusion; `./vendor/bin/pint --test`.
- Tài liệu Archify mô tả workflow (data flow Camera/RFID → session → plan-aware allocator → map).

## 6. Tiêu chí nghiệm thu (Definition of Done)

- [x] Migration chạy sạch (chạy cả trường hợp rollback/forward trên test SQLite/MySQL).
- [x] `ParkingSlotSeeder` tạo đủ 99 vị trí; test cũ được cập nhật phù hợp.
- [x] Có tối thiểu 1 lịch mẫu trong seeder cho 99 vị trí đã làm sạch; import idempotent.
- [x] `live-data` trả plan + derived state; map hiển thị khối kế hoạch khi chọn ô.
- [x] Camera/RFID gán phiên vào ô theo lịch (test bằng session/vehicle, không cần camera thật).
- [x] Có test cho overnight, slot_group, overdue, fallback; tất cả xanh.
- [x] Không tự giải phóng ô khi quá giờ; không gán ô cho mismatch.
- [x] Tài liệu yêu cầu + Archify hoàn tất.

## 7. Rủi ro và quyết định còn mở

| Rủi ro | Cách xử lý trong gói này |
|---|---|
| Hai file lệch nhau (chỉ 6/29 vị trí trùng nhà xe) | Dùng file 1 làm lịch nền; file 2 chỉ test/ghi chú, không trộn |
| Giờ là dữ liệu text, nhiều lỗi | Parser sinh `window_start/end`; row lỗi bị loại và ghi báo cáo |
| 1 ô nhiều lượt, nhiều loại xe | Mô hình schedule theo giờ; type chỉ là gợi ý, cảnh báo size mismatch |
| 94–99 chưa có hình | `has_map_geometry=false`; không bịa toạ độ |
| Cần xác nhận tại ô | UI ghi “ô được chỉ định”, không nói “đang đỗ thực tế” |
| Đồng hồ lệch / event trễ | Dùng event_time; schema chưa đổi; ghi chú kiểm thử |

---

## 8. Kết quả thực hiện (2026-12-20)

- **Dữ liệu**: `scripts/normalize_parking_dispatch_schedule.py` → `kiosk_rental/database/data/parking_slot_schedules.json`: 136 dòng nguồn → **132 lịch hợp lệ**, loại 5 dòng lỗi/dòng rỗng (danh sách `excluded` trong JSON); 109 lịch ô cụ thể + 23 lịch nhóm.
- **Schema**: migration `2026_12_20_000010_create_parking_slot_schedules_table` (bảng mới + `vehicle_entries_exits.parking_schedule_id` + `allocation_source`).
- **Vị trí**: `ParkingSlotSeeder` tạo đủ **99** slot; thêm `ZONE_DRIVER` (53–69), `ZONE_WAIT` (70–93), `ZONE_WAIT_EXT` (94–99); view map nhúng thêm đúng 41 shape DRIVER/WAIT từ sitemap (tổng cộng 93 shape, không trùng id). 94–99 chỉ có trong DB/payload với `has_map_geometry=false`.
- **Nghiệp vụ**: `ParkingScheduleService` tính `plan_state`/`deviation`, `findMatchingSchedulesForSession()`; `ParkingSlotService::assignAvailableSlotForSession()` ưu tiên kế hoạch và fallback vẫn hoạt động; ghi `parking_schedule_id`, `allocation_source`.
- **Payload/UI**: `getMapPayload()` trả `plan_state`, `plan_label`, `deviation`, `plan.{current,next,next_start_at,next_starts_in_minutes,items}`, `plan_summary`; view có khối kế hoạch hôm nay + badge tổng hợp + legend; `shortZoneLabel` cho các zone mới.
- **Realtime**: polling hiện có (2–3 giây) thấy thay đổi do gán/chuyển/giải phóng (cache `gate_monitor_last_update` đã được bump trong `ParkingSlotService`); thêm route SSE tuỳ chọn `GET /admin/parking-map/stream` (trên cli-server trả initial rồi kết thúc).
- **Test**: `ParkingDispatchScheduleTest` (8 test/60 assertion) + `ParkingSlotMapTest` (19 test/175 assertion). Full backend suite (lần chạy cuối): **667 passed**; `PackageEGateSafetyTest`: 26 passed; `--filter=Parking`: 32 passed. `pint --test` sạch trên 12 file thay đổi.
- **Archify**: `.archify/parking-dispatch-realtime-20261220/candidate.json` → `docs/architecture/parking-dispatch-realtime-workflow.html` (finalize showcase + browser-check pass).
- **Còn mở (không nằm trong DoD)**: chưa có cảm biến/ROI từng ô để xác nhận vị trí vật lý; 94–99 chưa có toạ độ sitemap; file 2 chưa được trộn vào lịch nền; việc đồng bộ danh mục xe/thẻ cho 39 biển số file 2 cần bước nhập liệu nghiệp vụ.