# Đặc tả: Biểu giá dịch vụ xe ra vào bến

**Ngày chốt:** 2026-12-19  
**Trạng thái:** Đã chốt nghiệp vụ với chủ dự án, sẵn sàng triển khai  
**Phạm vi:** `kiosk_rental/`, dữ liệu MySQL/SQLite demo, tài liệu vận hành; mobile chỉ cập nhật nhãn/hiển thị nếu cần.

## 1. Nguồn và phạm vi

- Bảng “GIÁ DỊCH VỤ XE RA VÀO BẾN” trong ảnh chủ dự án cung cấp **còn hiệu lực** và là nguồn giá nghiệp vụ.
- **Thay thế hoàn toàn** mô hình `parking_rates` theo 4 block thời gian hiện tại; không sửa vài `fee_amount` cũ.
- Mỗi **lần xe ra bến** phát sinh đúng một lượt thu; cổng vào không thu.
- **Giá đã bao gồm VAT**. Chỉ dùng tổng giá; không bóc thuế suất/tiền thuế.
- Xe tuyến cố định/ký hợp đồng: thu theo hợp đồng riêng; hiện chưa có đơn giá số hoá nên **không tự tính/không tự trừ**, chuyển trực ban xử lý.
- Toàn bộ xe hiện hữu khi migrate mặc định `service_fee_mode=contract` (hợp đồng riêng — không tự trừ). Admin phải cấu hình rõ từng xe mới tự động thu.

## 2. Bảng giá và quy tắc phân loại

`tariff_class` là mã phân loại giá độc lập với `vehicles.vehicle_type` vật lý (xe con/taxi vẫn dùng chỗ đỗ xe con).

| `tariff_class` | Nhóm | Thu mỗi lần ra |
| :--- | :--- | ---: |
| `courier_motorcycle` | Xe máy chuyển phát hàng hóa | 5.000đ |
| `taxi` | Taxi ra/vào đón trả khách | 5.000đ |
| `bus_16` | Xe khách đúng 16 chỗ (ưu tiên trước nhóm 16–30) | 10.000đ |
| `bus_17_30` | Xe khách trên 16 đến 30 chỗ | 15.000đ |
| `bus_over_30` | Xe khách trên 30 chỗ | 20.000đ |
| `other_passenger_bus` | Dòng 13 — xe khách không xác định số chỗ/không thuộc nhóm 6–8 | 20.000đ |
| `truck_under_2t` | Xe tải dưới 2 tấn | 10.000đ |
| `truck_2_to_under_3_5t` | Xe tải từ 2 đến dưới 3,5 tấn | 15.000đ |
| `truck_3_5t_up` | Xe tải từ 3,5 tấn trở lên | 20.000đ |
| `container` | Xe vận chuyển container | 60.000đ |
| `visitor_le_29` | Xe vãng lai ≤29 chỗ ngồi | 20.000đ |
| `visitor_gt_29` | Xe vãng lai >29 chỗ ngồi | 25.000đ |
| `shuttle_under_7` | Xe trung chuyển dưới 7 chỗ | Thu tháng ngoài hệ thống |
| `shuttle_7_16` | Xe trung chuyển 7–16 chỗ | Thu tháng ngoài hệ thống |
| `shuttle_over_16` | Xe trung chuyển trên 16 chỗ | Thu tháng ngoài hệ thống |

Quy ước biên (đã chốt “tính mốc trên”):

- Đúng **16 chỗ** → `bus_16` 10.000đ, không phải nhóm 16–30.
- Xe tải đúng **2 tấn** → `truck_2_to_under_3_5t` 15.000đ.
- Xe tải đúng **3,5 tấn** → `truck_3_5t_up` 20.000đ.
- Dòng 13 chỉ là fallback `other_passenger_bus` 20.000đ cho xe khách không xác định được số chỗ/không thuộc nhóm 6–8; không dùng cho xe đã phân loại được và không dùng để thu trùng.
- Mức tháng xe trung chuyển (180.000/360.000/720.000đ) là tham chiếu; **không thu online**. Hệ thống chỉ ghi nhận vé tháng do admin đánh dấu.

## 3. Cấu hình theo xe

`vehicles` có tối thiểu:

- `service_fee_mode`: `contract` | `tariff` | `exempt`; **default `contract`**.
- `tariff_class`: mã ở mục 2, bắt buộc khi `service_fee_mode=tariff`.
- `seat_count` (nullable): số chỗ thực tế; bắt buộc với xe trung chuyển/khách để xác định fallback vãng lai khi vé tháng hết hạn.
- `monthly_pass_required` hoặc suy ra từ nhóm `shuttle_*`: vé tháng chỉ áp dụng cho xe trung chuyển.
- Vé tháng lưu bảng `vehicle_monthly_passes`: `vehicle_id`, `valid_from`, `valid_to`, `note`, `created_by`, `revoked_at`; nhiều kỳ không chồng lấn. Admin thêm/thu hồi, không phát sinh giao dịch tiền. Có audit log (`vehicle_service_fee_profile_changed`, `vehicle_monthly_pass_changed`).

Quy tắc tính khi một phiên/xe ra cổng:

1. `service_fee_mode=contract`: không tự tính; phiên chờ trực ban; không sinh VietQR, không trừ VETC tự động, không tự mở barie.
2. `service_fee_mode=exempt`: phí 0, `payment_method=exempt`, mở barie theo luồng miễn hiện có.
3. `service_fee_mode=tariff`:
   - Nếu là xe trung chuyển và có `vehicle_monthly_passes` còn hạn tại thời điểm ra → miễn lượt này (`exempt`, lý do vé tháng); không trừ ví.
   - Nếu không có vé tháng hợp lệ → xe trung chuyển hết hạn thu theo giá vãng lai cùng số chỗ: `seat_count <= 29` → `visitor_le_29` 20.000đ; `seat_count > 29` → `visitor_gt_29` 25.000đ.
   - Còn lại tra `tariff_class` → đúng một mức giá ở mục 2.
4. Không fallback im lặng sang 20.000đ khi thiếu rate hoặc thiếu `tariff_class`: trả trạng thái lỗi nghiệp vụ rõ ràng, không tự mở barie/không trừ tiền.

## 4. Lưu trữ và phiên bản giá

- Tạo rate card mới `service_fee_rates` (hoặc tên tương đương): `name`, `amount`, `billing_unit` (`per_exit` | `per_month`), `vat_included=true`, `legal_document`, `valid_from`, `valid_to` nullable, `is_active`, `notes`, timestamps; unique `(code, valid_from)` để một mã có nhiều phiên bản theo thời gian, nhưng không trùng cùng ngày hiệu lực.
- Không dùng `parking_rates.block_type` cho luồng mới. Bảng cũ chỉ giữ để rollback/đối chiếu lịch sử, không còn được calculator sử dụng.
- Khi tính phí phải chọn rate còn hiệu lực theo ngày xe ra; snapshot `tariff_class`, `service_fee_rate_id`, `amount`, `vat_included`, `fees_source` lên `vehicle_entries_exits` hoặc bảng snapshot tương đương để không tính lại lịch sử bằng giá mới.
- Nếu nhiều rate cùng code trùng hiệu lực → từ chối cấu hình/không chọn đại; test khóa bất biến này.

## 5. Tích hợp luồng

- Thay `ParkingFeeCalculator` theo block giờ ở Camera/RFID/offline/gate-monitor/parking-map bằng `ServiceFeeCalculator` (hoặc tên tương đương); toàn bộ phải dùng cùng một nguồn duy nhất.
- VETC: chỉ trừ ví khi có phí xác định >0; số tiền âm/0/lỗi cấu hình đi theo nhánh miễn/trực ban, không tự mở barie.
- VietQR: QR cước lượt dùng đúng số phí mới; không tạo QR cho xe hợp đồng riêng/exempt.
- Phiếu thu/verification/report: đổi nhãn “Phí dịch vụ xe ra vào bến”, ghi “đã bao gồm VAT”, thể hiện nhóm giá; không bóc VAT.
- Mobile/admin: hiển thị đúng nhãn; giữ nguyên API contract trả `parking_fee` để tương thích, chỉ đổi bản chất số tiền. Không buộc phát hành mobile nếu contract không đổi.
- `seat_count` được dùng cho fallback hết hạn vé tháng; nếu thiếu ở xe trung chuyển hết hạn → trạng thái “cần cấu hình/trực ban”, không đoán.

## 6. Dữ liệu demo sau triển khai

- `75A-197.90` (ID 395 MySQL) → `service_fee_mode=tariff`, `tariff_class=taxi`; phí mỗi lần ra 5.000đ.
- Giữ ví demo `VETC_DEMO_75A19790` ở **10.000đ** = đủ 2 lượt taxi.
- Các xe khác giữ `service_fee_mode=contract` mặc định, không tự trừ cho đến khi admin cấu hình.
- Không phát sinh giao dịch tiền khi cập nhật cấu hình demo.

## 7. Tiêu chí nghiệm thu

1. Test đơn vị cho toàn bộ 15 nhóm + các biên 16 chỗ, 2 tấn, 3,5 tấn, dòng 13 fallback, vãng lai ≤29/>29, container.
2. Test: `contract` không tạo QR/không trừ ví/không tự mở; `exempt` miễn hợp lệ; rate thiếu → lỗi rõ ràng, không fallback 20.000đ.
3. Test vé tháng: còn hạn → miễn; hết hạn → vãng lai cùng số chỗ; thiếu `seat_count` → không đoán.
4. Test tích hợp Camera, RFID, offline, VETC, VietQR, receipt/report dùng cùng số tiền; hết 24h/multiple exits vẫn thu theo mỗi lần ra, không cộng block giờ.
5. Test snapshot giá/version; đổi rate sau không làm thay đổi phiên cũ.
6. Migration rollback được; không xoá dữ liệu lịch sử; MySQL local và SQLite test cùng schema.
7. Toàn bộ backend tests liên quan pass; Dart tests/analyze pass nếu có đổi mobile; bằng chứng cụ thể ngày chạy.

## 8. Ngoài phạm vi

- Không thu tiền vé tháng trực tuyến trong đợt này (chỉ admin đánh dấu).
- Không số hoá hợp đồng riêng cho xe tuyến cố định; trực ban xử lý.
- Không xuất hóa đơn tách VAT; giá đã gồm VAT.
- Không tự động suy đoán số chỗ/tải trọng chưa có; admin cấu hình hoặc trực ban xử lý.
