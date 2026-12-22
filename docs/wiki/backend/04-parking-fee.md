# Backend 04 — Tính phí lưu bến (Parking Fee)

> **LƯU Ý (19/12/2026):** Mô tả bên dưới là mô hình block giờ **legacy**, chỉ còn dùng khi
> `SERVICE_FEE_TARIFF_ENABLED=false` (chủ yếu cho test hồi quy). Mô hình vận hành mới là
> biểu giá “dịch vụ xe ra vào bến” trong
> `docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`; nguồn tính mới là
> `App\Services\ServiceFeeCalculator` + bảng `service_fee_rates`.

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-backend-fintech` · **Nguồn:** code + `codebase-map.md` (backend)

---

## 1. Tác dụng

Quy đổi **thời gian đỗ** thành **số tiền** theo biểu cước 4 block × 5 loại xe. Là đầu vào bắt buộc của: trừ ví VETC, sinh VietQR, hiển thị làn RA trên Gate Monitor, và đồng bộ offline.

Thiếu nó: không có số tiền → không thể thu, không thể đối soát doanh thu.

---

## 2. Cơ chế

### 2.1 Nguồn sự thật duy nhất — `ParkingFeeCalculator`

`kiosk_rental/app/Services/ParkingFeeCalculator.php`:

**Phân block** (`:13-28`):

| Thời gian đỗ | `block_type` |
| :--- | :--- |
| `> 720` phút (12h) | `overnight` |
| `> 240` phút (4h) | `4h_to_12h` |
| `> 60` phút (1h) | `1h_to_4h` |
| `<= 60` phút | `under_1h` |

**Tra bảng** (`:33-55`): `ParkingRate::where(vehicle_type, block_type, is_active=true)->first()`.
Không tìm thấy → `config('gate.default_parking_fee', 20000.0)` + `Log::warning` (`:42-52`).

### 2.2 Biểu cước thực tế (seeder)

`kiosk_rental/database/seeders/BenxeHueRealVehiclesSeeder.php:80-103` (đơn vị: đồng):

| Loại xe | `under_1h` | `1h_to_4h` | `4h_to_12h` | `overnight` |
| :--- | ---: | ---: | ---: | ---: |
| `car` | 10.000 | 20.000 | 40.000 | 60.000 |
| `minibus_16` | 15.000 | 35.000 | 60.000 | 90.000 |
| `coach_29` | 25.000 | 50.000 | 90.000 | 130.000 |
| `bus_45` | 35.000 | 70.000 | 120.000 | 180.000 |
| `sleeper_bus` | 40.000 | 80.000 | 140.000 | 200.000 |

Bản sao y hệt ở `kiosk_rental/database/seeders/VehicleAndRfidSeeder.php:74-91`.

### 2.3 Bốn call-site

| Call-site | Đường dẫn | Dòng |
| :--- | :--- | :--- |
| Camera (xe ra) | `CameraEventProcessor::calculateParkingFee()` → `app(ParkingFeeCalculator::class)->calculate()` | `:649-652` |
| RFID (xe ra) | `RfidEventProcessor::calculateParkingFee()` → cùng delegate | `:471-474` |
| Offline sync | `OfflineGateSyncService::calculateParkingFee()` → cùng delegate | `:260-263` |
| Gate Monitor (sửa biển) | `GateMonitorService::calculateParkingFee()` → **tự cài lại logic** | `:410-427` |

### 2.4 Phí mismatch

Xe ra không tìm được phiên vào → `config('gate.mismatch_parking_fee')` = `15.000` (`kiosk_rental/config/gate.php:54`).

### 2.5 Phí offline

`OfflineGateSyncService.php:237`: `$durationMinutes = max(1, $entryTime->diffInMinutes($exitTime))` — clamp tối thiểu 1 phút để tránh phí 0 khi hai mốc trùng giây.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| 4 block cố định thay vì luỹ tiến theo giờ | `[CẦN XÁC NHẬN]` — không có tài liệu/comment giải thích | `ParkingFeeCalculator.php:13-28` |
| Tách `ParkingFeeCalculator` thành service riêng | Comment: "Tính phí lưu bến **thống nhất** cho cả luồng online (Camera/RFID) và offline sync" | `ParkingFeeCalculator.php:30-32` |
| Fallback `20.000` | `[CẦN XÁC NHẬN]` — không rõ vì sao chọn 20.000 | `config/gate.php:53` |
| `max(1, diffInMinutes)` | `[CẦN XÁC NHẬN]` — không có comment | `OfflineGateSyncService.php:237` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| **Hai fallback khác nhau** | `ParkingFeeCalculator` fallback `20.000` (`:43`), nhưng `GateMonitorService::calculateParkingFee` fallback **`50.000`** hard-code (`:426`). Cùng một phiên, sửa biển trên dashboard có thể ra phí khác luồng camera | `ParkingFeeCalculator.php:43` vs `GateMonitorService.php:426` |
| **Hai logic phân block khác nhau** | `ParkingFeeCalculator` dùng `> 720 / > 240 / > 60`; `GateMonitorService` dùng `> 60 && <= 240 / > 240 && <= 720 / > 720`. Với `durationMinutes = 240` cả hai ra `1h_to_4h`, nhưng cấu trúc điều kiện khác nhau nên dễ lệch khi sửa một bên | `ParkingFeeCalculator.php:15-27` vs `GateMonitorService.php:412-419` |
| Thiếu `ParkingRate` | Nếu seeder chưa chạy, mọi lượt xe rơi vào fallback và ghi `Log::warning` mỗi lần — log phình nhanh | `ParkingFeeCalculator.php:44-49` |
| `vehicle_type` null | `GateMonitorService.php:152` mặc định `'bus_45'`; `RfidEventProcessor.php:352` mặc định `'coach_29'` — hai mặc định khác nhau | `GateMonitorService.php:152`; `RfidEventProcessor.php:352` |
| `is_active=false` | Đổi giá bằng cách tắt rate cũ + thêm rate mới; nếu quên bật rate mới → fallback | `ParkingFeeCalculator.php:39` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test tính phí | `GateMonitorTest` (nhánh tính phí) | `kiosk_rental/tests/Feature/GateMonitorTest.php` |
| Test phí offline | `OfflineGateResilienceTest` | `kiosk_rental/tests/Feature/OfflineGateResilienceTest.php` |
| Test phí mismatch | `GateExitP0bSafetyTest` (nhánh mismatch) | `kiosk_rental/tests/Feature/GateExitP0bSafetyTest.php` |
| Số block | 4 (`under_1h`, `1h_to_4h`, `4h_to_12h`, `overnight`) | `ParkingFeeCalculator.php:13-28` |
| Số loại xe | 5 (`car`, `minibus_16`, `coach_29`, `bus_45`, `sleeper_bus`) | `BenxeHueRealVehiclesSeeder.php:80-103` |
| Tổng số dòng rate | 20 (5 × 4) | cùng nguồn |

---

## 6. Giới hạn

1. **Chưa xác nhận** biểu cước trên là biểu cước chính thức đang áp dụng tại Bến xe Huế hay chỉ là dữ liệu mẫu. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** quy tắc làm tròn — code trả `float`, không có bước `round()`. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** chính sách miễn phí (xe hợp đồng? xe buýt tuyến cố định?) — `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở về "free-parking policy".
4. **Chưa có test** khoá sự khác biệt `20.000` vs `50.000` — hiện là lỗi tiềm ẩn chưa được phát hiện.
