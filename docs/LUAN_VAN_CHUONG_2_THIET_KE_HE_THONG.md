# CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG
## (SYSTEM ANALYSIS, DESIGN AND IMPLEMENTATION)

> **Ghi chú phạm vi bằng chứng (cập nhật 22/12/2026):** Chương này mô tả thiết kế và kiểm chứng phần mềm của **nguyên mẫu nghiên cứu**; chưa lắp đặt cố định 24/7 và chưa nghiệm thu vận hành thương mại. Các chỉ tiêu 99.9%/100%/≥98.5% là **mục tiêu thiết kế**, không phải kết quả đã đạt. Số liệu kiểm thử chốt baseline: **tổng 1.278/1.278 PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** — nguồn `docs/reports/PROJECT_FACTS.md`, đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0). Đối chiếu định hướng doanh nghiệp: mục 3.7.

---

### 2.1. KHẢO SÁT HIỆN TRẠNG VÀ PHÂN TÍCH NGHIỆP VỤ TẠI BẾN XE HUẾ

#### 2.1.1. Sơ đồ mặt bằng luồng giao thông Bến xe phía Nam TP. Huế
Bến xe khách phía Nam TP. Huế (trực thuộc Công ty Cổ phần Bến xe Huế) có tổng diện tích mặt bằng gần 20.000 m², bao gồm các phân khu chức năng:
1. **Cổng số 1 (Cổng chính đối ngoại - Mặt tiền Đường An Dương Vương)**: Tiếp nhận toàn bộ lưu lượng phương tiện ra/vào bến. Cổng được phân làn vật lý thành 02 làn riêng biệt:
   * *Làn vào (In-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 camera IP **Imou 3K (`2880×1620`, 20 FPS, `192.168.1.12:554`)**, 01 đầu đọc RFID UHF **Hopeland S130L** (`192.168.1.116:9090`, ăng-ten phân cực tròn `9 dBi`) và cần barie hiện hữu.
   * *Làn ra (Out-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 camera IP **Imou 3K (`2880×1620`, 20 FPS, `192.168.1.13:554`)**, đầu đọc RFID làn ra dự kiến (`RFID_OUT_01`), cần barie đấu qua mạch **USB Relay CH340 LCUS-2 (`COM13`)** và màn hình trực ban hiển thị mã thanh toán VietQR động kèm thông tin phí dịch vụ xe ra vào bến (đã gồm VAT).
2. **Khu vực sân chờ xuất bến và bãi đỗ lưu xe**: Bao gồm **99 ô đỗ xe** hiển thị trên Sitemap Panzoom (`PARK-*` 01–52, `DRIVER-*` 53–69, `WAIT-*` 70–93, 94–99 bổ sung theo lịch Excel) phân chia cho xe khách giường nằm liên tỉnh (Phương Trang - FUTA Bus Lines, Camel Travel...), xe hợp đồng 16 - 29 chỗ, xe taxi và khu vực dịch vụ thương mại Kiosk.
3. **Bốt trực Cổng số 1 (Trạm All-in-One — Phương án A)**: Đặt máy tính điều hành trung tâm (All-in-One PC chạy Nginx/PHP-FPM/MySQL 8.0 + dịch vụ AI ONNX + cầu nối RFID + HTTP Relay Server `:8787` quản lý qua **8 NSSM Windows Services**), kết nối mạng LAN nội bộ `192.168.1.x`.

![](docs/figures/fig_2_1_traffic_layout.png)

*Hình 2.1: Quy hoạch phân luồng giao thông và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe Huế.*

| Khu vực kiểm soát | Hướng di chuyển | Trang thiết bị bố trí hiện trường | Mục đích vận hành |
| :--- | :--- | :--- | :--- |
| **Làn vào (In-Gate)** | Đường An Dương Vương → Vào bãi đỗ | 01 Camera **Imou 3K** (`.12:554`) + 01 Đầu đọc **Hopeland S130L** (`.116:9090`, ăng-ten `9 dBi`) + Barie hiện hữu | Quét biển số, đọc thẻ RFID EPC 96-bit + RSSI, so khớp dung hợp và tạo phiên ra vào tự động |
| **Làn ra (Out-Gate)** | Bãi đỗ xe → Đường An Dương Vương | 01 Camera **Imou 3K** (`.13:554`) + Đầu đọc RFID làn ra (kế hoạch `.191`) + Barie đấu **LCUS-2 (`COM13`)** | Đối soát phiên vào, tính phí `ServiceFeeCalculator` / hợp đồng P2, trừ ví VETC hoặc sinh VietQR động |
| **Trạm Bốt Cổng (Phương án A)** | Trung tâm giữa 2 làn | 01 PC All-in-One (Windows + 8 NSSM Services) + Mạch **USB Relay CH340 LCUS-2** (`COM13`, `CH1/CH2`) | Chạy đồng thời Laravel/MySQL, AI ONNX `:8554`, RFID Bridge, HTTP Relay `:8787` và màn hình `gate-monitor` |
| **Khu vực Sân bãi & Kiosk** | Nội bộ bến xe | 99 ô đỗ xe trên Sitemap + Hệ thống Kiosk thương mại & Mobile App 4 vai trò | Điều phối bãi đỗ, ghi chỉ số điện nước (kèm offline AES-GCM), lập biên bản vi phạm và thu cước Kiosk |

*Bảng 2.1: Quy hoạch phân luồng và bố trí thiết bị hiện trường tại Cổng số 1.*

#### 2.1.2. Quy trình nghiệp vụ tiếp nhận phương tiện
Hệ thống xử lý phân tách rõ các nhóm phương tiện:
* **Phương tiện đăng ký cố định (Fleet / Hợp đồng vận tải)**: Xe thuộc các doanh nghiệp vận tải ký hợp đồng định kỳ với bến xe (ví dụ: Công ty CP Xe khách Phương Trang FUTA, HTX Vận tải Thừa Thiên Huế). Mỗi xe gắn thẻ RFID định danh liên kết tài khoản Ví `FleetWallet` hoặc hợp đồng vận tải định kỳ (`transport_contracts`). Khi qua cổng vào/ra, hệ thống đối soát chéo thẻ RFID và biển số, tự động miễn lượt theo kỳ hợp đồng đã thanh toán (`contract_covered`) hoặc khấu trừ ví VETC theo biểu giá `tariff`.
* **Phương tiện vãng lai chưa đăng ký (Guest Vehicles)**: Xe không gắn thẻ RFID và chưa có hồ sơ hoạt động trong CSDL. Khi xe tiến vào cổng vào (`CAMERA_ONLY`), camera ghi nhận biển số và ảnh chụp nhưng **không tự mở barie** mà giữ trạng thái chờ trực ban xác nhận (`GUEST_ENTRY_PENDING_APPROVAL`, hiển thị `deny_unregistered`) nhằm kiểm soát an ninh đầu vào; khi xe ra bến, hệ thống đối chiếu phiên, tính phí dịch vụ theo lượt ra (`ServiceFeeCalculator`) và sinh mã VietQR động `BXH <BIEN_SO> S<SESSION_ID>` (hoặc trực ban xác nhận thu tiền mặt có Audit Log) trước khi kích mở barie ra.

#### 2.1.3. Quy trình tính phí dịch vụ xe ra vào bến, hợp đồng vận tải và xử lý vi phạm
Từ ngày 19/12/2026, hệ thống áp dụng biểu giá **“Giá dịch vụ xe ra vào bến”** đã chốt với doanh nghiệp (`docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`), thay thế mô hình 4 block giờ cũ:
* *Phí dịch vụ xe ra vào bến (đã gồm VAT)*: Mỗi **lần xe ra bến** phát sinh đúng một lượt thu; cổng vào không thu. Giá tính theo `tariff_class` (15 nhóm trong bảng `service_fee_rates`: xe máy chuyển phát/taxi 5.000 đ, xe khách 16 chỗ 10.000 đ, 17–30 chỗ 15.000 đ, >30 chỗ 20.000 đ, xe tải theo tải trọng 10–20.000 đ, container 60.000 đ, xe vãng lai ≤29 chỗ 20.000 đ / >29 chỗ 25.000 đ...) và **không bóc tách VAT**; xe trung chuyển có vé tháng (`vehicle_monthly_passes`) còn hạn được miễn lượt.
* *Hợp đồng vận tải định kỳ (P2 — `TransportContractService`)*: Xe cấu hình `service_fee_mode=contract` (mặc định fail-closed) được kiểm tra phạm vi bao phủ theo ngày dương lịch của thời điểm xe ra (`exit_time`/`event_time`) trên 4 bảng `transport_contracts*`. Chỉ khi hợp đồng `active`, xe nằm trong khoảng hiệu lực và kỳ thanh toán ở trạng thái `paid` đủ tiền thì trả `service_fee_status=contract_covered` (`payment_status=exempted`, `payment_method=contract`, không sinh QR/không trừ ví, tự mở barie); mọi trường hợp thiếu kỳ, chưa trả, `per_trip` hoặc chồng lấn nhiều hợp đồng đều trả `contract_manual` chờ trực ban, **không fallback thu lượt**.
* *Snapshot giá & ngoại lệ thanh toán (P0/P1)*: `service_fee_status`, `service_fee_reason`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`, `transport_contract_id`, `transport_contract_period_id` được lưu snapshot trên `vehicle_entries_exits`. Mọi ca chuyển thừa hoặc IPN thu trùng khác mã giao dịch đều được ghi vào `gate_payment_exceptions` (`overpayment`/`duplicate_payment`), không tự hoàn tiền và không mở barie lần hai.
* *Phát hiện vi phạm (`mismatch`)*: Khi phát hiện tráo thẻ RFID hoặc sai lệch biển số so với thẻ trong cửa sổ `±5s`, hệ thống ghi `fusion_status='mismatch'`, `mismatch_reason`, trả `HOLD_SECURITY_ALERT`, **không sinh VietQR** (webhook trả `409`) và yêu cầu trực ban đối chiếu tay (**manual review**) trước khi xác nhận thanh toán.
* *Lưu ý lịch sử thiết kế*: Mô hình 4 block giờ (`ParkingFeeCalculator`, bật khi tắt cờ `SERVICE_FEE_TARIFF_ENABLED=false`) chỉ còn giữ phục vụ tương thích test legacy (lưu ý ngay cả ở nhánh legacy cũng không có miễn phí 15 phút và tính lưu đêm theo tổng thời lượng `> 720 phút`, không tách theo mốc 24:00). Luồng hiện hành dùng thống nhất `ServiceFeeCalculator` + `TransportContractService`.

#### 2.1.4. Điểm tích hợp với hệ thống máy chủ `benxehue.cloud`
Hệ thống mới được đóng gói thành các Module tích hợp trực tiếp vào nhân của nền tảng `benxehue.cloud`:
* Module Quản lý phương tiện và thẻ RFID (`VehicleController`, `RfidTagController`).
* Module Giám sát cổng thời gian thực (`GateMonitorController`).
* Module Ví đội xe và Hạch toán dòng tiền (`FleetWalletController`).
* Cổng tiếp nhận Webhook ngân hàng cho giao dịch VietQR (`PaymentWebhookController`).

---

### 2.2. PHÂN TÍCH YÊU CẦU HỆ THỐNG

#### 2.2.1. Yêu cầu chức năng (Functional Requirements - FR)
Hệ thống phải đáp ứng đầy đủ 12 yêu cầu chức năng cốt lõi sau:
* **FR-01 (Định danh xe không dừng)**: Nhận diện phương tiện chạy qua cổng với tốc độ đến 20 km/h, tự động điều khiển đóng/mở barie tự động trong thời gian dưới 1.5 giây.
* **FR-02 (Dung hợp đa cảm biến đồng bộ)**: Tiếp nhận song song tín hiệu RFID UHF và luồng video camera trong cửa sổ thời gian đồng bộ $\Delta t \le 5.0$ giây.
* **FR-03 (Lọc khử đọc trùng tần số cao)**: Loại bỏ các gói tin đọc trùng do hiện tượng bão dội sóng của thẻ RFID bằng thuật toán cửa sổ trượt động với bộ đệm bộ nhớ đệm (Cache TTL).
* **FR-04 (Nhận diện và chuẩn hóa biển số ALPR)**: Cắt và nắn thẳng biển số, nhận dạng ký tự quang học theo quy chuẩn biển số Việt Nam (Thông tư 24/2023/TT-BCA).
* **FR-05 (Nhận diện màu sơn và loại xe)**: Trích xuất màu sơn xe và phân loại chủng loại xe (Bus, Sedan, Truck, Van) phục vụ xác thực đối chiếu chéo.
* **FR-06 (Phát hiện gian lận và cảnh báo lệch thẻ)**: Lập tức kích hoạt cảnh báo đỏ (`status = mismatch`) và giữ barie đóng khi biển số nhận dạng từ camera sai lệch so với hồ sơ đăng ký của thẻ RFID.
* **FR-07 (Chế độ suy giảm linh hoạt khi khuyết kênh)**: Đảm bảo xe vãng lai (không có thẻ) hoặc xe bị che khuất biển số (chỉ có thẻ) vẫn được xử lý an toàn có kiểm soát.
* **FR-08 (Quản lý hồ sơ xe và cấp phát thẻ)**: Cho phép thêm mới, chỉnh sửa, gán thẻ và thu hồi thẻ RFID của phương tiện.
* **FR-09 (Quản lý ví trả trước doanh nghiệp)**: Quản lý số dư ví Fleet Wallet, nạp tiền trực tuyến và tự động trừ phí dịch vụ xe ra vào bến không dừng.
* **FR-10 (Thanh toán động VietQR Napas 247)**: Tự động sinh mã VietQR động chứa số tiền phí dịch vụ xe ra vào bến cho xe vãng lai tại cổng ra và mở barie ngay khi Webhook xác nhận thanh toán.
* **FR-11 (Giám sát cổng trực tiếp Realtime)**: Cung cấp giao diện trực quan hiển thị hình ảnh camera trực tiếp, đồng hồ máy chủ, trạng thái barie và lịch sử xe qua cổng.
* **FR-12 (Báo cáo thống kê và kiểm toán)**: Kết xuất báo cáo lưu lượng xe, doanh thu thu phí và danh sách vi phạm bến bãi theo ngày/tuần/tháng.

#### 2.2.2. Yêu cầu phi chức năng (Non-Functional Requirements - NFR)
* **NFR-01 (Độ trễ xử lý)**: Tổng thời gian từ lúc phương tiện đi vào vùng quét đến khi hệ thống ra quyết định điều khiển barie $\le 1.5$ giây.
* **NFR-02 (Độ tin cậy nhận diện — chỉ tiêu thiết kế)**: Mục tiêu tỷ lệ nhận diện đúng tổng thể khi kết hợp 2 kênh đạt $\ge 98.5\%$ và phát hiện đầy đủ các ca tráo thẻ theo kịch bản kiểm thử. **Chưa nghiệm thu thực địa**: mới đo holdout đêm 93.50% mAP@0.5 (47 ảnh/17 xe), trung bình 3 seed 87.80% ± 6.65; chưa tuyên bố đạt ≥98%.
* **NFR-03 (Khả năng chịu tải đồng thời)**: Máy chủ có khả năng xử lý thông suốt lưu lượng cực đại đạt 60 xe/phút trên toàn bộ các làn bến xe mà không bị rớt gói tin.
* **NFR-04 (Tính sẵn sàng cao — mục tiêu thiết kế)**: Mục tiêu đề xuất tỷ lệ sẵn sàng vận hành $99.9\%$ — **chưa nghiệm thu thực địa**; có cơ chế lưu đệm ngoại tuyến (Offline Buffering) và whitelist snapshot có TTL khi gián đoạn mạng LAN.
* **NFR-05 (Bảo mật thông tin)**: Xác thực thiết bị cổng qua chữ ký **HMAC-SHA256** (`X-Gate-Signature` + `X-Gate-Timestamp` chống replay `±300s`, fail-closed `401`); ứng dụng di động Release bắt buộc **HTTPS**, giới hạn host theo allowlist, hỗ trợ **TLS Certificate Pinning SHA-256**, mã hóa bản nháp offline **AES-256-GCM** (`BXHENC1`) và tắt sao lưu đám mây (`allowBackup="false"`); tuân thủ Nghị định `13/2023/NĐ-CP` [9] về bảo vệ dữ liệu cá nhân.
* **NFR-06 (Giao diện người dùng & Tính nhất quán)**: Giao diện Web Portal và ứng dụng Mobile dùng chung hệ thống thiết kế nhận diện thương hiệu **Emerald Pine (`#006C53`) chế độ sáng chuẩn (light-only)**, tương thích máy tính trực chốt và thiết bị di động (touch target ≥ `48 dp`); riêng bảng điều hành trực chốt (`gate-monitor`) và thanh đầu sơ đồ bãi đỗ dùng nền tối tương phản cao cố định (`slate-900/950`) tối ưu cho giám sát ca đêm.

#### 2.2.3. Sơ đồ Use Case tổng quát
Hệ thống bao gồm **4 vai trò chính** (`users.role`: `admin`, `staff`, `fleet`, `customer`) tương tác trên cả Web Portal và Ứng dụng di động (điều hướng động theo `AuthCapabilities`):

![](docs/figures/fig_2_2_use_cases.png)

*Hình 2.2: Sơ đồ Use Case tổng quát của Hệ thống Bến xe Thông minh và Quản trị Kiosk.*

| Nhóm tác nhân (Role DB) | Vai trò trong hệ thống | Quyền hạn và nghiệp vụ chính |
| :--- | :--- | :--- |
| **Quản trị viên (`admin`)** | Ban Lãnh đạo & IT Bến xe | Cấu hình biểu phí (`service-fees`), hợp đồng vận tải (P2), xử lý ngoại lệ thanh toán (P1), cấp tài khoản/thẻ RFID, xem chỉ-đọc ví nhà xe (`AdminFleetWalletsScreen`), dùng đủ **5 tab** trên Mobile |
| **Nhân viên vận hành (`staff`)** | Nhân viên trực chốt & hiện trường | Giám sát cổng (`gate-monitor`), mở barie khẩn cấp 2 bước, xác nhận thu tiền mặt/sửa biển, ghi chỉ số điện nước (có offline AES-GCM), lập biên bản vi phạm có chữ ký số, điều phối 99 vị trí bãi đỗ (**4 tab** Mobile) |
| **Nhà xe / Doanh nghiệp (`fleet`)** | Đơn vị vận tải (Phương Trang,...) | Quản lý đội xe, xem Thẻ ảo VETC 3D, tạo đơn nạp VietQR `TOPUP_<ULID>`, xem lịch sử qua cổng kèm ảnh chụp & báo lỗi phiên (**3 tab** Mobile) |
| **Tiểu thương Kiosk (`customer`)** | Chủ quầy ki-ốt thương mại | Xem hợp đồng thuê, đề nghị gia hạn, xem hóa đơn điện nước/tiền thuê/VAT PDF, thanh toán VietQR, gửi giải trình vi phạm kèm ảnh (**4 tab** Mobile) |

*Bảng 2.2: Ma trận phân quyền và phạm vi chức năng của 4 vai trò hệ thống.*

Để cụ thể hóa phạm vi tác nghiệp cho ứng dụng di động đa vai trò (Flutter), sơ đồ Use Case được phân rã chi tiết theo các nhóm nghiệp vụ cốt lõi (Staff Ops, Fleet VETC, Merchant Hub; vai trò `admin` kế thừa toàn bộ quyền quản trị tương ứng qua `AuthCapabilities`):

![](docs/figures/fig_2_12_usecase_roles.png)

*Hình 2.3: Sơ đồ phân rã Use Case theo các phân hệ vai trò ứng dụng di động (Admin, Staff Ops, Fleet VETC, Merchant Hub).*

#### 2.2.4. Sơ đồ hoạt động (Activity Diagrams) cho 2 luồng Check-in và Check-out

##### Luồng 1: Phương tiện qua Cổng vào (Check-in Activity)

![](docs/figures/fig_2_3_checkin_activity.png)

*Hình 2.4: Sơ đồ hoạt động quy trình phương tiện qua Cổng Vào (Check-in Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe lăn bánh vào vùng phủ sóng | Camera **Imou 3K (`2880×1620`)** & Đầu đọc **Hopeland S130L** (`:9090`) | Ghi nhận khung hình video RTSP và tín hiệu thẻ EPC 96-bit + RSSI |
| **Bước 2** | Khử đọc trùng lặp bản tin | Thuật toán Sliding Window Cache (`10s`, lọc `RSSI < -80 dBm`) | Loại bỏ bão đọc dội sóng, cập nhật đỉnh `peak_rssi` |
| **Bước 3** | Nhận diện biển số và đọc EPC | `YOLOv8n ONNX` + `FastPlateOCR` (`LPRNet` dự phòng) + `VehicleTracker` | Xuất chuỗi biển số chuẩn TT24, ảnh `snapshot_path`/`plate_crop_path` và mã EPC |
| **Bước 4** | Dung hợp dữ liệu đa cảm biến | `CameraEventProcessor` & `RfidEventProcessor` (cửa sổ `±5s`, đồng bộ) | Xác thực tương quan thẻ ↔ biển số (`verified` / `mismatch` / `camera_only` / `rfid_only`) |
| **Bước 5** | Khởi tạo phiên ra vào | Backend Laravel API & MySQL 8.0 (`vehicle_entries_exits`) | Tạo bản ghi phiên (`exit_time = NULL`, `payment_status = 'pending'`) |
| **Bước 6** | Ra quyết định điều khiển Barie | `GateBarrierService` (HTTP `:8787` → USB Relay CH340 LCUS-2) | Mở tự động với xe hợp lệ đã đăng ký; xe vãng lai (`GUEST_ENTRY_PENDING_APPROVAL`) & `MISMATCH` không cấp lệnh mở *(lưu ý phần cứng hiện chỉ đấu relay làn RA)* |
| **Bước 7** | Cập nhật màn hình giám sát | **SSE (`/admin/gate-monitor/stream`)** + fallback polling `1000/1500 ms` | Hiển thị biển số, ảnh cắt biển, trạng thái dung hợp và barie tức thời |

*Bảng 2.3: Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Vào (In-Gate).*

##### Luồng 2: Phương tiện qua Cổng ra (Check-out Activity)

![](docs/figures/fig_2_4_checkout_activity.png)

*Hình 2.5: Sơ đồ hoạt động quy trình phương tiện qua Cổng Ra (Check-out Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe tiến vào vùng kiểm soát Cổng Ra | Camera Imou 3K Cổng Ra & Đầu đọc RFID Cổng Ra | Thu nhận hình ảnh biển số và mã thẻ RFID |
| **Bước 2** | Truy vấn phiên ra vào | `CameraEventProcessor` / `RfidEventProcessor` | Khớp phiên xe vào chưa đóng tương ứng trên `vehicle_entries_exits` |
| **Bước 3** | Tính phí dịch vụ hoặc đối soát hợp đồng | `ServiceFeeCalculator` + `TransportContractService` (P2) | Áp dụng biểu giá 15 nhóm (đã gồm VAT), vé tháng hoặc kỳ hợp đồng `contract_covered`; ghi đầy đủ snapshot phí |
| **Bước 4** | Xử lý thanh toán cước | Phân luồng: Miễn hợp đồng / Ví VETC (`Cache::lock` + `lockForUpdate`) / VietQR động | Tự miễn (`exempted`), trừ ví VETC, hoặc sinh VietQR `BXH <BIEN_SO> S<SESSION_ID>` *(phiên `mismatch`/`contract_manual` chờ trực ban)* |
| **Bước 5** | Xác nhận giao dịch thành công | Banking IPN Webhook (`POST /api/v1/payment/webhook`) / Trực ban thu tiền mặt | Cập nhật `payment_status = 'paid'` (hoặc `'exempted'`); ghi `GatePaymentException` nếu trả thừa/thu trùng |
| **Bước 6** | Kích hoạt mở Barie Cổng Ra | `GateBarrierService` → HTTP `:8787` → **USB Relay CH340 LCUS-2 (`COM13`, `CH1`, xung `0.5s`)** | Mở cần barie cho xe xuất bến an toàn *(chặn cứng lệnh `close`/`lock` khi chưa có cảm biến an toàn)* |
| **Bước 7** | Hoàn tất lưu vết kiểm toán | `audit_logs`, `bank_ipn_events`, `wallet_transactions` | Lưu vết đầy đủ giao dịch tài chính, ngoại lệ và lịch sử thao tác |

*Bảng 2.4: Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Ra (Out-Gate).*

Bên cạnh hai luồng kiểm soát cổng, phân hệ ứng dụng di động còn số hóa hai quy trình tác nghiệp hiện trường trọng yếu của nhân viên bến xe là ghi chỉ số điện/nước tự động và lập biên bản vi phạm Kiosk kèm ảnh chụp hiện trường (`StaffMobileController`):

![](docs/figures/fig_2_14_activity_kiosk_ops.png)

*Hình 2.6: Sơ đồ hoạt động tác nghiệp hiện trường trên Mobile App (Ghi chỉ số điện/nước & Lập biên bản vi phạm Kiosk).*

---

### 2.3. THIẾT KẾ KIẾN TRÚC TỔNG THỂ VÀ BỐ TRÍ HÌNH HỌC THIẾT BỊ HIỆN TRƯỜNG

#### 2.3.1. Kiến trúc phân tầng hệ thống
Hệ thống được thiết kế theo mô hình kiến trúc phân tầng rời rạc 4 lớp (Decoupled Multi-Tier Architecture), phân định rõ ràng trách nhiệm giữa từng lớp:

![](docs/figures/fig_2_5_tiered_architecture.png)

*Hình 2.7: Kiến trúc phần mềm 4 tầng phân rã của Hệ thống Bến xe Thông minh.*

| Phân tầng kiến trúc | Module phần mềm / Phần cứng | Nhiệm vụ chính và công nghệ áp dụng |
| :--- | :--- | :--- |
| **Tầng 4: Trình diễn & Người dùng cuối** | Web Portal (Blade + Tailwind CSS 4 + Alpine.js + Panzoom) & Mobile App **Flutter 3.44 / Dart 3.12 / Riverpod 3.5** [17] | Gate Monitor SSE + MJPEG `:8554`, Sitemap 99 ô đỗ xe, Mobile 4 vai trò (Admin 5 tab, Staff, Fleet, Merchant), AES-GCM offline, FCM, QR Scanner |
| **Tầng 3: Ứng dụng Backend & CSDL Trung tâm** | **Laravel 13.20 / PHP 8.5.8**, **MySQL 8.0.46** (44 bảng, 99 migrations), Redis 7 / Cache | Quản lý phiên ra vào, `ServiceFeeCalculator`, hợp đồng P2 (`TransportContractService`), ví VETC, `wallet_topup_orders`, `GatePaymentException`, 236 routes (Sanctum RBAC + HMAC-SHA256) |
| **Tầng 2: Xử lý Biên IoT & AI Thị giác** | Edge Engine Python (`ONNX Runtime DirectML/CPU`, `YOLOv8n ONNX`, `FastPlateOCR`, `LPRNet`), `stream_server.py` (`:8554`), `rfid_hardware_bridge.py`, `http_relay_server.py` (`:8787`), 8 NSSM Services | Nhận diện biển số 2 tầng + Two-Zone ROI + `VehicleTracker`, cầu nối Hopeland S130L TCP, đệm ngoại tuyến SQLite (TTL `300s`/`24h`), điều khiển relay LCUS-2 |
| **Tầng 1: Thiết bị Ngoại vi Hiện trường** | **02 Camera Imou 3K (`2880×1620`, 20 FPS)**, **Đầu đọc Hopeland S130L** (1 ăng-ten `9 dBi`, TCP `:9090`, `920,75 MHz / 20 dBm`), **USB Relay CH340 LCUS-2 (`COM13`)** | Thu luồng RTSP 3K, quét thẻ EPC 96-bit + RSSI hợp quy VN, xuất xung 0,5s mở barie làn RA qua remote không dây |

*Bảng 2.5: Kiến trúc phần mềm 4 tầng phân rã của hệ thống Bến xe Thông minh.*

#### 2.3.2. Tính toán quang học và bố trí hình học Camera
Vị trí lắp đặt camera được tính toán tối ưu dựa trên định lý hình học tam giác nhằm triệt tiêu hiện tượng méo phối cảnh và đảm bảo mật độ điểm ảnh của tấm biển số:
* **Độ cao lắp đặt ($H$)**: 2.0 m so với mặt đường, đặt trên trụ thép chắc chắn, chống rung lắc khi có xe tải nặng chạy qua.
* **Góc chúi xuống ($\alpha$)**: $18^\circ \pm 2^\circ$. Góc này triệt tiêu hiện tượng phản xạ gương từ đèn pha ô tô vào ban đêm, đồng thời thu trọn vẹn cả biển số và nắp calăng xe.
* **Độ lệch góc ngang ($\beta$)**: Lắp đặt lệch tâm làn xe một khoảng 1.2 m về phía cột cabin để không cản trở chiều cao lưu thông của xe khách 2 tầng (3.8 - 4.2 m).
* **Tiêu cự thấu kính ($f$)**: Sử dụng ống kính tiêu cự 3.6 mm cho cảm biến CMOS 1/2.8". Tại khoảng cách chụp nét 4.5 m, chiều rộng vùng quan sát là $W \approx 4.0\text{ m}$, tấm biển số có chiều rộng xấp xỉ 180 - 240 pixels trên khung hình 2K (vượt xa ngưỡng tối thiểu 120 pixels cần thiết cho mô hình OCR).

#### 2.3.3. Tính toán bức xạ ăng-ten RFID UHF
* **Vị trí gắn ăng-ten**: Gắn trên giàn khung trên cao ở độ cao 2.5 m, góc nghiêng hướng xuống $30^\circ$ vào giữa làn đường.
* **Đặc tính ăng-ten**: Ăng-ten dạng tấm phẳng phân cực tròn (Circular Polarization) với hệ số tăng ích 9.0 dBi, góc mở búp sóng (3dB Beamwidth) là $70^\circ \times 70^\circ$.
* **Vùng bao phủ hiệu dụng**: Tạo thành một elip quét sóng điện từ có kích thước $3.5\text{ m} \times 5.0\text{ m}$ trên mặt đường, đặt cách cần barie từ 3.0 m đến 7.0 m. Vùng đọc này trùng khớp tuyệt đối với tiêu điểm lấy nét của camera AI, đảm bảo cả 2 cảm biến cùng bắt được dữ liệu xe ở cùng một thời điểm.

![](docs/figures/fig_2_6_sensor_geometry.png)

*Hình 2.8: Sơ đồ tính toán quang học Camera và vùng phủ bức xạ Ăng-ten RFID UHF tại cổng.*

---

### 2.4. THIẾT KẾ CƠ SỞ DỮ LIỆU QUAN HỆ (DATABASE DESIGN & ERD)

#### 2.4.1. Sơ đồ thực thể liên kết (ERD hệ thống chuẩn hóa 3NF)
Cơ sở dữ liệu hệ thống trong MySQL 8.0 (`kiosk_rental_system`) được xây dựng qua **99 tệp migration**, hình thành tổng cộng **44 bảng chuẩn hóa 3NF** (tương ứng **39 Eloquent Models** và **16 CHECK nghiệp vụ được đặt tên** trong migration hardening ngày `20/12/2026`; số bảng đo trên schema SQLite sau khi chạy đủ 99 migration ngày 22/12/2026: **44 bảng** nghiệp vụ/hệ thống không kể bảng `migrations` (45 nếu kể cả `migrations`) — log `logs/checkpoint/p3/thesis_measured_extra.txt`). Kiến trúc CSDL phân tách thành 3 nhóm miền nghiệp vụ rõ ràng: (1) Kiểm soát cổng thông minh, AI/RFID & Điều phối bãi đỗ; (2) Tài chính VETC, Biểu giá dịch vụ, Ngoại lệ thanh toán (P1) & Hợp đồng vận tải định kỳ (P2); và (3) Quản trị mặt bằng Kiosk, Hợp đồng thương mại, Điện/Nước, Vi phạm & RBAC. Sơ đồ và Bảng 2.6 dưới đây tập trung vào các thực thể cốt lõi nhất:

![](docs/figures/fig_2_7_database_erd.png)

*Hình 2.9: Sơ đồ thực thể liên kết (ERD) các bảng cốt lõi trong CSDL 44 bảng Hệ thống Bến xe Thông minh & Quản trị Kiosk.*

| Bảng CSDL | Khóa chính (PK) | Khóa ngoại (FK) | Mục đích lưu trữ và ràng buộc quan hệ |
| :--- | :--- | :--- | :--- |
| `users` | `id` | `created_by → users` | Tài khoản xác thực Sanctum (`email`, `phone` unique), `must_change_password` & phân quyền RBAC `ENUM('admin','staff','customer','fleet')` |
| `fleet_wallets` | `id` | `user_id → users` | Số dư ví VETC trả trước (`prepaid`) và hạn mức công nợ trả sau B2B (`postpaid`), `wallet_code` unique |
| `wallet_transactions`, `wallet_topup_orders`, `bank_ipn_events` | `id` | `fleet_wallet_id`, `passage_id`, `user_id` | Sổ cái ví (khóa unique `(fleet_wallet_id, reference_code)`), đơn nạp VietQR `TOPUP_<ULID>` (TTL `300s`) và hộp thư IPN chống cộng trùng (`external_transaction_id` unique toàn cục) |
| `vehicles` & `rfid_tags` | `id` | `fleet_wallet_id`, `vehicle_id` | Danh mục phương tiện (`plate_normalized` unique, 6 loại `vehicle_type`, `service_fee_mode`, `tariff_class`) và thẻ RFID UHF (`epc_code` unique, `tid_code`, tối đa 1 thẻ active/xe) |
| `gate_cameras`, `gate_readers`, `vehicle_events` | `id` | *(device_code)* | Cấu hình camera/đầu đọc cổng và sự kiện thô (`event_uuid` unique, `source_type`, `gate_type`, `rssi_value`, `tailgating`, `snapshot_path`, `plate_crop_path`) |
| `vehicle_entries_exits` | `id` | `vehicle_id`, `entry/exit_event_id`, `parking_slot_id`, `service_fee_rate_id`, `transport_contract*_id` | Phiên ra vào: thời điểm vào/ra, `fusion_status`, `payment_status` (`pending|paid|exempted`), snapshot biểu giá `service_fee_*` và snapshot hợp đồng vận tải P2 |
| `service_fee_rates`, `vehicle_monthly_passes`, `gate_payment_exceptions` | `id` | `vehicle_id`, `vehicle_entry_exit_id`, `resolved_by` | Biểu giá 15 nhóm có hiệu lực theo ngày (gồm VAT), vé tháng xe trung chuyển, và nhật ký ngoại lệ `overpayment`/`duplicate_payment` (P1) |
| `transport_contracts`, `*_vehicles`, `*_periods`, `*_payments` | `id` | `contract_id`, `vehicle_id`, `period_id` | Miền nghiệp vụ **hợp đồng vận tải định kỳ (P2 — 4 bảng)** tách biệt khỏi hợp đồng thuê Kiosk, hỗ trợ đối soát kỳ `paid` fail-closed |
| `parking_slots` & `parking_slot_schedules` | `id` | `current_session_id → vehicle_entries_exits` | Quản lý sơ đồ 99 ô đỗ xe trên Sitemap và lịch gán lốt xe |
| `kiosks`, `booking_requests`, `contracts`, `contract_payment_schedules` | `id` | `rental_type_id`, `kiosk_id`, `customer_id` | Quản lý mặt bằng Kiosk, nguồn màu loại hình (`rental_types.color`), yêu cầu đặt thuê, hợp đồng thương mại và lịch thu tiền |
| `utility_bills`, `kiosk_violations`, `payment_transactions`, `audit_logs`, `user_device_tokens` | `id` | `contract_id`, `kiosk_id`, `customer_id`, `user_id` | Hóa đơn điện nước & biên bản vi phạm (có `idempotency_key` unique chống gửi trùng từ Mobile offline), biên lai thanh toán, nhật ký kiểm toán và token FCM |

*Bảng 2.6: Cấu trúc các bảng cốt lõi trong tổng số 44 bảng CSDL của hệ thống.*

#### 2.4.2. Từ điển dữ liệu và Chiến lược thiết lập chỉ mục
Để đảm bảo truy vấn nhanh cho các tác vụ đối soát xe qua cổng, sổ cái ví và báo cáo hiện trường, các chỉ mục thực tế được thiết lập trực tiếp trong các Laravel Migrations (`2026_10_28_*`, `2026_12_06_*`, `2026_12_15_*`, `2026_12_20_*`):
* Trên bảng `vehicles`: chỉ mục `idx_vehicles_plate_normalized (plate_normalized)` và ràng buộc duy nhất `vehicles_plate_normalized_unique` hỗ trợ tra cứu tức thời biển số chuẩn hóa.
* Trên bảng `vehicle_events`: chỉ mục phức hợp `idx_events_gate_time (gate_type, event_time)` và chỉ mục trạng thái `processed_status` tối ưu truy vấn quét cửa sổ dung hợp $\pm 5.0\text{ s}$.
* Trên bảng `vehicle_entries_exits`: các chỉ mục `idx_session_times (entry_time, exit_time)`, `idx_entries_plate_normalized`, `idx_entries_exit_time` và `idx_entries_fusion_created` phục vụ tìm phiên vào chưa đóng và tổng hợp màn hình `gate-monitor`.
* Trên nhóm tài chính: khóa duy nhất `wallet_txns_wallet_ref_unique (fleet_wallet_id, reference_code)` trên `wallet_transactions`, `external_transaction_id` unique toàn cục trên `bank_ipn_events`, và `UNIQUE(type, transaction_id)` trên `gate_payment_exceptions`.

Trên nền tảng lược đồ CSDL chuẩn hóa 3NF, tầng nghiệp vụ Laravel Backend được tổ chức hướng đối tượng rõ ràng giữa các lớp Thực thể (Eloquent Models) và các lớp Dịch vụ nghiệp vụ (Services) như minh họa trong Biểu đồ lớp dưới đây:

![](docs/figures/fig_2_17_class_diagram.png)

*Hình 2.10: Biểu đồ lớp (Class Diagram) các Models và Services cốt lõi trong Laravel Backend.*

---

### 2.5. THUẬT TOÁN LỌC KHỬ ĐỌC TRÙNG RFID (SLIDING WINDOW DE-DUPLICATION)

#### 2.5.1. Phân tích hiện tượng "Bão đọc dội sóng" (Tag Chatter)
Đặc tính kỹ thuật của đầu đọc RFID UHF công nghiệp là quét sóng liên tục với chu kỳ 30 - 50 lần/giây. Khi một xe khách chạy qua với tốc độ 15 km/h, thẻ dán trên xe nằm trong búp sóng ăng-ten khoảng 1.5 - 2.5 giây, khiến đầu đọc phát sinh từ 40 đến hơn 100 bản tin đọc hợp lệ. Nếu ghi trực tiếp toàn bộ các bản tin này vào cơ sở dữ liệu sẽ gây nghẽn kết nối I/O, tạo hàng loạt bản ghi rác và làm sai lệch thuật toán tính thời gian đỗ.

#### 2.5.2. Thuật toán Cửa sổ trượt động với độ phức tạp O(1)
Thuật toán được xây dựng trên tầng bộ nhớ đệm tốc độ cao (Memory Cache TTL) với độ phức tạp tìm kiếm cố định $\mathcal{O}(1)$:

![](docs/figures/fig_2_8_sliding_window_flow.png)

*Hình 2.11: Sơ đồ thuật toán Cửa sổ trượt động khử đọc trùng RFID O(1).*

| Bước thực thi | Thao tác giải thuật | Cơ chế kỹ thuật | Độ phức tạp thời gian |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Tiếp nhận bản tin thô | Đọc gói tin `{epc, gate_type, rssi, timestamp}` | $\mathcal{O}(1)$ |
| **Bước 2** | Sinh khóa định danh Cache | Tạo chuỗi định danh `rfid_dedup:{gate_type}:{reader_code}:{epc}` (lọc nhiễu `RSSI < -80 dBm` nếu có) | $\mathcal{O}(1)$ |
| **Bước 3** | Khóa nguyên tử trong Cache | Gọi `Cache::add(key, data, TTL=10s)` (tách biệt theo làn & đầu đọc) | $\mathcal{O}(1)$ |
| **Bước 4A** | Nếu khóa đã tồn tại (Đọc trùng) | Bỏ qua bản tin (DROP), gia hạn TTL và cập nhật đỉnh `peak_rssi` vào `vehicle_events.rssi_value` | $\mathcal{O}(1)$ |
| **Bước 4B** | Nếu khóa chưa tồn tại (Mới) | Ghi bản ghi `VehicleEvent` vào MySQL và gọi đồng bộ `RfidEventProcessor` xử lý dung hợp | $\mathcal{O}(1)$ |

*Bảng 2.7: Các bước thực thi giải thuật khử trùng lặp sóng vô tuyến RFID.*

**Mã giả thuật toán Khử đọc trùng (cài đặt trong `RfidEventProcessor.php`):**
```python
def process_rfid_event(epc_code, gate_type, reader_code, rssi, timestamp):
    if rssi is not None and rssi < -80.0:
        return Response(status=200, action="ignored_weak_rssi")

    cache_key = f"rfid_dedup:{gate_type}:{reader_code}:{epc_code}"
    event_uuid = generate_uuid()
    # Cache.add thao tác nguyên tử (atomic) tránh race condition khi đọc liên tiếp
    is_new = Cache.add(cache_key, {'event_uuid': event_uuid, 'peak_rssi': rssi}, ttl=10)

    if not is_new:
        cached = Cache.get(cache_key)
        if rssi is not None and rssi > cached['peak_rssi']:
            cached['peak_rssi'] = rssi
            VehicleEvent.update_rssi(cached['event_uuid'], rssi)
        Cache.put(cache_key, cached, ttl=10)  # Gia hạn idle timeout
        return Response(status=200, action="ignored_duplicate")

    event = VehicleEvent.create(
        event_uuid=event_uuid,
        source_type='rfid',
        gate_type=gate_type,
        device_code=reader_code,
        epc_code=epc_code,
        rssi_value=rssi,
        event_time=timestamp,
        processed_status='pending'
    )

    result = RfidEventProcessor.fuse_and_decide(event)  # Xử lý đồng bộ ±5s
    return Response(status=201, action="recorded", data=result)
```

#### 2.5.3. Thuật toán phân định chiều chuyển động của xe (Antenna Pair Direction Logic)
Tại các làn có bố trí cặp ăng-ten trước - sau (Antenna 1 và Antenna 2), chiều di chuyển của phương tiện được xác định chính xác dựa trên mốc thời gian phát hiện đỉnh sóng RSSI:
$$\Delta t_{dir} = t_{\text{peak}}(\text{Antenna 2}) - t_{\text{peak}}(\text{Antenna 1})$$
* Nếu $\Delta t_{dir} > 0$: Phương tiện đang di chuyển từ ngoài vào trong bến (`direction = 'IN'`).
* Nếu $\Delta t_{dir} < 0$: Phương tiện đang di chuyển từ trong bến ra ngoài (`direction = 'OUT'`).

#### 2.5.4. Cơ chế lưu đệm ngoại tuyến Fail-Safe tại biên (Edge Offline Buffering)
Khi xảy ra gián đoạn mạng LAN hoặc máy chủ Backend tạm bận, cả hai nhánh biên đều kích hoạt chế độ chịu lỗi fail-closed trên SQLite cục bộ:
* **Phân hệ RFID (`scripts/edge_offline_resolver.py`, tệp `gate_offline_cache.db`)**: Đồng bộ toàn bộ snapshot whitelist mỗi `15 phút` (`GET /api/v1/gate/offline-whitelist`) trong một giao dịch nguyên tử; áp dụng hạn sử dụng **`OFFLINE_WHITELIST_MAX_AGE_SEC = 86400` giây (24 giờ)** — quá hạn hoặc thiếu mốc đồng bộ trả `DENY_STALE_WHITELIST` (fail-closed, không mở barie). Khi offline, chỉ cho phép mở làn VÀO theo whitelist còn hạn và **giữ đóng làn RA (`RFID_OFFLINE_ALLOW_EXIT=0`)** để chống thất thoát cước; bộ đệm `buffered_events` tự đồng bộ FIFO mỗi `30 giây` (50 bản ghi/lần) lên `POST /api/v1/gate/sync-offline-events` kèm chữ ký HMAC-SHA256.
* **Phân hệ AI ALPR (`ai_service/alpr_pipeline.py`)**: Lưu hàng đợi SQLite chế độ WAL đặt **ngoài web root** (`ai_service/data/offline_queue/edge_offline_alpr_<cam>.db`), tự động flush mỗi `15 giây`. Các sự kiện quá hạn **`ALPR_OFFLINE_MAX_EVENT_AGE_SEC = 300` giây** hoặc nhận lỗi `4xx` không phục hồi được chuyển sang bảng `offline_camera_events_dead_letter` (không tự động phát lại tránh mở barie muộn) để quản trị viên đối soát qua công cụ chỉ đọc `scripts/review_alpr_dead_letters.py`.

---

### 2.6. PIPELINE THỊ GIÁC MÁY TÍNH NHẬN DẠNG PHƯƠNG TIỆN (3-STAGE ALPR PIPELINE)

Quy trình xử lý luồng video từ camera Imou 3K được tổ chức thành 3 giai đoạn liên hoàn kết hợp theo dõi đa khung hình (`ai_service/detector.py`, `ocr_engine.py`, `tracker.py`, `alpr_pipeline.py`):

![](docs/figures/fig_2_9_alpr_pipeline.png)

*Hình 2.12: Pipeline Thị giác máy tính 3 giai đoạn nhận dạng biển số (YOLOv8n ONNX + Glare/CLAHE + FastPlateOCR/LPRNet).*

| Giai đoạn | Thuật toán / Kỹ thuật thực tế | Đầu vào → Đầu ra | Vai trò trong chuỗi xử lý |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1: Dò tìm 2 tầng & ROI 2 vùng** | `yolov8n.onnx` (`640`) + `best_hue_gate.onnx` (`416`, `v3_nightboost`), Cross-class NMS, `detection_roi` vs `trigger_zone` | Khung hình RTSP 3K → BBox xe, BBox biển số (+`padded_crop +6%`), loại dương tính giả kính lái (`plate_cy_rel ≥ 0.30`) | Đọc sớm (Pre-Read) ở `detection_roi`, chỉ kích hoạt khi xe tiến vào `trigger_zone`, chặn xe đi lùi (`reject_retreating`) |
| **Giai đoạn 2: Tiền xử lý đa lượt & Khử chói** | Clean-first → `reduce_headlight_glare` (HSV `V≥235`, `γ=1.4/1.8`, Top/Black-Hat `3×3`) + `CLAHE(2.8)` + Gaussian `5×5` + Warp Perspective + tách 2 dòng Sobel-X (`32%–68%`) | Ảnh crop biển số tối/nghiêng/lóa đèn → Ảnh chuẩn hóa tương phản cao | Giữ nguyên ảnh nét ở Pass 1; chỉ tăng cường hình học & khử lóa ở Pass 2/2b khi biển mờ hoặc độ tin cậy `< 0.75` |
| **Giai đoạn 3: OCR ONNX, Chuẩn hóa & Bỏ phiếu** | **`FastPlateOCR` (`cct-s-v2-global-model`, ONNX)** + dự phòng **`LPRNet` ONNX (`lprnet_vn.onnx`)** + `PlateParser` TT24 + `VehicleTracker` (15 phiếu theo độ nét Laplacian `160×64`) | Ảnh biển chuẩn hóa → Biển số chốt (`emitted_plate`) hoặc fallback `UNVERIFIED` sau 6 hit chờ barie + cờ `tailgating` | Chống nhiễu từng khung hình bằng bỏ phiếu đa khung; tránh kẹt cổng im lặng bằng `UNVERIFIED` và bỏ qua OCR sau khi đã chốt biển |

*Bảng 2.8: Phân tích 3 giai đoạn trong chuỗi xử lý thị giác máy tính ALPR thực tế.*

#### 2.6.1. Ma trận Sửa lỗi Quang học Biển số Việt Nam (`ai_service/plate_parser.py`)
Do đặc trưng phông chữ dập nổi của biển số xe cơ giới Việt Nam, các mô hình OCR vẫn có thể nhầm lẫn giữa các ký tự có hình thái tương đồng. Lớp `PlateParser` áp dụng ma trận sửa lỗi phụ thuộc vị trí cú pháp theo Thông tư `24/2023/TT-BCA` [8]:

$$\text{Char}_{corrected} = \mathcal{M}_{pos}(\text{Char}_{raw}) \tag{2.1}$$

*Quy tắc ánh xạ thực tế trong `plate_parser.py` (`DIGIT_TO_LETTER_MAP`, `LETTER_TO_DIGIT_MAP`, `VALID_SERIES_LETTERS`, `VALID_PROVINCE_CODES`):*
* **Vị trí chỉ số 0 và 1 (Mã tỉnh/thành phố)**: Ép kiểu về chữ số (`{'O','D','Q'} → '0'`, `{'I','L'} → '1'`, `{'Z'} → '2'`, `{'A'} → '4'`, `{'S'} → '5'`, `{'G'} → '6'`, `{'B'} → '8'`) và **đối chiếu chặt tập 65 mã tỉnh hợp lệ `VALID_PROVINCE_CODES`** (chặn các mã không tồn tại như `13, 39–42, 44–46, 87, 91, 96`).
* **Vị trí chỉ số 2 (Ký tự sê-ri đăng ký)**: Ánh xạ chữ số sang chữ cái hợp lệ bằng `DIGIT_TO_LETTER_MAP` (**`'1' → 'H'`**, `'0' → 'D'`, `'2' → 'Z'`, `'3' → 'E'`, `'4' → 'A'`, `'5' → 'S'`, `'6' → 'G'`, `'7' → 'T'`, `'8' → 'B'`, `'9' → 'P'`). Đồng thời sửa các chữ cái bị cấm theo Thông tư 24 (`'O' → 'D'`, `'Q' → 'G'`, `'I' → 'L'`) và **từ chối tuyệt đối 5 chữ cái cấm `I, O, Q, J, W`** (`VALID_SERIES_LETTERS = ABCDEFGHKLMNPSTUVXYZ`).
* **Phần số thứ tự (4 hoặc 5 chữ số cuối)**: Ép kiểu toàn bộ về chữ số (`0–9`), đồng thời chặn biển 5 số bị cắt cụt sau dấu chấm (`_has_truncated_dot_number`).

Sau khi loại bỏ ký tự phân cách và chuẩn hóa, chuỗi được kiểm định bằng 2 biểu thức chính quy trong `plate_parser.py`:
```regex
^([1-9][0-9])([A-Z])([0-9]{4,5})$        # Biển ô tô/xe khách/xe tải tiêu chuẩn
^([1-9][0-9])([A-Z]{2})([0-9]{4,5})$     # 12 sê-ri 2 chữ đặc biệt (LD, DA, MK, NG, QT, NN, CV, CD, MD, KT, HC, RM)
```
Chuỗi hợp lệ được chuẩn hóa thành `normalized_plate` (vd `75B01234`) để đối soát CSDL và `display_plate` (vd `75B-012.34`) để hiển thị. *(Giới hạn phạm vi hiện tại: `PlateParser` tối ưu cho biển ô tô/xe khách/xe tải 1–2 dòng, chưa mở rộng cho định dạng biển xe máy có chữ số ở vị trí thứ 4 như `75F1-123.45`.)*

#### 2.6.2. Thiết kế module Phân loại loại xe và Nhận dạng màu sơn xe
* **Phân loại loại xe (`detector.py`)**: Ánh xạ trực tiếp lớp phương tiện từ `yolov8n.onnx` (`car`, `truck`, `bus_45`, kèm heuristic $h/w > 1.1 \rightarrow \text{coach\_29}$) và gửi trường `vehicle_type` về Backend.
* **Nhận dạng màu sơn thân xe & màu biển (`color_classifier.py`, `plate_parser.py`)**: Module `VehicleColorClassifier` cắt ROI thân xe (`y: 30%–80%`, `x: 15%–85%`), chuyển sang không gian màu HSV để phân loại **9 màu cơ bản + phối 2 tông màu** (`detected_color`); song song, `PlateParser.determine_plate_color()` nhận diện 4 màu biển `yellow / white / blue / red` (`plate_color`) phục vụ đối chiếu chéo nghiệp vụ vận tải.

---

### 2.7. THUẬT TOÁN HỢP NHẤT CẢM BIẾN ĐA NGUỒN (MULTI-SENSOR FUSION ENGINE)

#### 2.7.1. Định nghĩa bài toán dung hợp đa cảm biến bất đối xứng độ trễ
Kênh RFID có thời gian phản hồi vật lý cực nhanh ($T_{rfid} \approx 15 - 30\text{ ms}$), trong khi kênh Camera AI cần thời gian truyền stream và suy diễn mạng Deep Learning ($T_{vision} \approx 65 - 80\text{ ms}$). Để kết hợp chính xác hai nguồn dữ liệu không đồng bộ, hệ thống thiết lập **Cửa sổ thời gian dung hợp (Temporal Fusion Window)** $\Delta t_{window} = 5.0\text{ giây}$:

$$|t_{rfid} - t_{vision}| \le \Delta t_{window} = 5.0\text{ s} \tag{2.4}$$

Mọi sự kiện đến cổng được lưu tạm vào hàng đợi sự kiện. Khi một sự kiện xuất hiện tại thời điểm $t_1$, động cơ dung hợp sẽ quét toàn bộ các sự kiện của kênh còn lại có thời điểm $t_2$ thỏa mãn bất đẳng thức trên.

![](docs/figures/fig_2_10_fusion_fsm.png)

*Hình 2.13: Mô hình Máy trạng thái hữu hạn Động cơ Dung hợp Cảm biến Đa nguồn (Multi-Sensor Fusion FSM).*

| Trạng thái hiện tại | Sự kiện kích hoạt | Điều kiện kiểm tra logic | Trạng thái tiếp theo và Hành động |
| :--- | :--- | :--- | :--- |
| `IDLE` (Chờ sự kiện) | Nhận sự kiện từ cổng | Kênh RFID hoặc Kênh Camera phát hiện xe | Chuyển sang `EVENT_CAPTURED` |
| `EVENT_CAPTURED` | Kiểm tra bộ đệm trượt | Có sự kiện kênh đối ứng trong $\Delta t \le 5\text{s}$ | Chuyển sang `EVALUATE_MATCH` |
| `EVALUATE_MATCH` | So khớp EPC và Biển số | Biển số tra cứu từ EPC trùng với Biển số OCR | `VALID_MATCH` → Mở Barie (Hợp lệ) |
| `EVALUATE_MATCH` | So khớp EPC và Biển số | Biển số tra cứu từ EPC khác Biển số OCR | `FRAUD_ALERT` → Khóa Barie (Báo động gian lận) |
| `EVENT_CAPTURED` | Hết thời gian chờ ($\Delta t > 5\text{s}$) | Chỉ có Camera đọc được biển số (Không có RFID) | `GUEST_VEHICLE` → Phát sinh phiên xe vãng lai |
| `EVENT_CAPTURED` | Hết thời gian chờ ($\Delta t > 5\text{s}$) | Chỉ có RFID đọc được thẻ (Camera bị mờ/che) | `FALLBACK_RFID` → Mở dự phòng + Lưu cờ cảnh báo |

*Bảng 2.9: Bảng chuyển đổi trạng thái (FSM) của Động cơ Dung hợp Cảm biến Đa nguồn.*

#### 2.7.2. Ma trận quyết định và Điểm tin cậy Dung hợp (S_fusion)
Điểm tin cậy dung hợp tổng hợp được xác định theo mô hình tính điểm trọng số:

$$S_{fusion} = w_{rfid} \cdot C_{rfid} + w_{plate} \cdot C_{plate} + w_{match} \cdot \mathbb{I}(\text{Plate}_{rfid} == \text{Plate}_{ocr}) \tag{2.5}$$

Trong đó các trọng số được tối ưu hóa: $w_{rfid} = 0.35$, $w_{plate} = 0.35$, $w_{match} = 0.30$.

| Trạng thái Dung hợp | Kênh RFID | Kênh Camera AI | Mức độ tin cậy thiết kế | Quyết định điều khiển Barie | Hành vi Nghiệp vụ tương ứng |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`VERIFIED` (Khớp hoàn toàn)** | Thẻ hợp lệ | Biển số trùng khớp với thẻ | **Rất cao (Đồng thuận 2 nguồn)** | **Mở tự động (`open_auto`)** | Cho xe qua không dừng, tự động khấu trừ ví Fleet VETC / ghi nợ công nợ B2B. |
| **`MISMATCH` (Lệch thẻ - Nghi vấn gian lận)** | Thẻ Xe A | Biển số nhận dạng là Xe B | **Cảnh báo tức thời (Lệch chéo)** | **KHÔNG CẤP LỆNH MỞ (`HOLD_SECURITY_ALERT`)** | Giữ nguyên barie đóng (không gửi xung đóng vật lý vì `allow_close_actions=false`), không sinh VietQR, webhook trả `409`, báo động đỏ và đẩy FCM cho trực ban đối chiếu tay. |
| **`CAMERA_ONLY` (Đơn nguồn Camera)** | Không có thẻ | Biển số hợp lệ | **Trung bình (Đơn nguồn Camera)** | **Mở có điều kiện** | Cổng vào: xe đã đăng ký `is_active=true` mở tự động (`APPROVE_ENTER`), **xe vãng lai chờ duyệt (`GUEST_ENTRY_PENDING_APPROVAL`)**; cổng ra không tự trừ ví mà giữ `PENDING_PAYMENT` chờ VietQR/tiền mặt hoặc RFID đọc muộn. |
| **`RFID_ONLY` (Suy giảm linh hoạt)** | Thẻ hợp lệ | Không đọc được biển (bùn che) | **Trung bình (Đơn nguồn RFID)** | **Xử lý dự phòng** | Kiểm tra trạng thái hoạt động của xe trong DB; nếu hợp lệ xử lý dự phòng và lưu cờ cảnh báo. |

Trình tự trao đổi thông điệp thời gian thực giữa các cảm biến hiện trường (Camera Imou, Đầu đọc RFID UHF), lớp xử lý biên (Edge AI & Hardware Bridge), Động cơ Dung hợp Laravel, CSDL Ví VETC và mạch USB Relay điều khiển Barie được mô hình hóa chi tiết trong Biểu đồ tuần tự sau:

![](docs/figures/fig_2_15_sequence_gate_fusion.png)

*Hình 2.14: Biểu đồ tuần tự (Sequence Diagram) luồng định danh phương tiện không dừng và dung hợp cảm biến đa nguồn.*

---

### 2.8. THIẾT KẾ PHÂN HỆ GIÁM SÁT THỜI GIAN THỰC VÀ THANH TOÁN ĐỘNG

#### 2.8.1. Thiết kế Giao diện Giám sát Cổng Trực tiếp (`gate-monitor`) & Sơ đồ Bãi đỗ
Giao diện điều hành trực tiếp (`resources/views/admin/gate/monitor.blade.php`) được xây dựng bằng Laravel Blade, Tailwind CSS 4 (hệ thống token **Emerald Pine `#006C53` light-only**, riêng cockpit cổng dùng nền tối tương phản `slate-900/950`) và Alpine.js:
* **Đồng bộ thời gian thực qua SSE & Đồng hồ máy chủ**: Nhận cập nhật tức thời qua **Server-Sent Events (`EventSource` tới `/admin/gate-monitor/stream`)**, tự động chuyển sang JSON polling `/admin/gate-monitor/live-data` chu kỳ `1000 ms` (production) hoặc `1500 ms` (dev CLI) khi mất luồng SSE. Đồng hồ `tickClock()` bước nhảy 1 giây tự hiệu chỉnh theo `server_iso` mỗi khi độ lệch vượt `> 2000 ms`.
* **Chế độ Live MJPEG `:8554` & Ảnh sự kiện kèm Ảnh cắt biển số**: Hỗ trợ chuyển linh hoạt giữa luồng live MJPEG (`stream_server.py:8554`, nơi OpenCV `draw_live_ai_overlay()` vẽ trực tiếp khung nhận diện, trạng thái tracking `locked/pre_read/retreating/voting` và 2 vùng đa giác ROI `detection_roi`/`trigger_zone`) với ảnh chụp sự kiện (`snapshot_path`) kèm **ảnh cắt biển số `plate_crop_path`** (có guard kiểm tra file tồn tại và fallback khi lỗi).
* **Bảng giám sát song song 2 làn & Công cụ can thiệp trực ban**: Hiển thị song song Làn Vào và Làn Ra với viền màu/nhãn trạng thái (`emerald`/`blue`/`amber`/`red`), gợi ý `candidate_plate` cho ca `UNVERIFIED`, nút sửa biển nhanh (`correct-plate`), xác nhận thu tiền mặt/biên lai và điều khiển mở barie khẩn cấp có ghi `audit_logs`.
* **Sơ đồ Bãi đỗ & Kiosk Panzoom (`/admin/parking-map` & `sitemap.blade.php`)**: Quản lý trực quan **99 ô đỗ xe** (`PARK-*`/`DRIVER-*`/`WAIT-*`) và hệ thống Kiosk thương mại sử dụng bảng màu chuẩn hóa từ CSDL (`rental_types.color`, đối chiếu bản đồ gốc `benxehue.vn/so-do-ben-xe`) kèm 4 nhóm chấm màu chờ/đứng tài.

![](docs/figures/fig_2_11_gate_monitor_osd.png)

*Hình 2.15: Thiết kế Giao diện Giám sát Cổng (Gate Monitor) và lớp phủ OSD minh họa kịch bản mô phỏng.*

#### 2.8.2. Động cơ tính phí dịch vụ xe ra vào bến & Hợp đồng vận tải định kỳ (P0/P2)
Từ baseline 19/12/2026, việc tính phí được thực hiện thống nhất bởi **`ServiceFeeCalculator`** kết hợp **`TransportContractService` (P2)** theo biểu giá **“Giá dịch vụ xe ra vào bến” (đã gồm VAT)**, thay cho mô hình 4 block giờ cũ:
* *Đơn vị thu*: mỗi **lần xe ra bến** phát sinh đúng một lượt thu theo `tariff_class` (15 nhóm giá trong `service_fee_rates`); cổng vào không thu.
* *Điều kiện áp dụng (Fail-Closed)*: `service_fee_mode=tariff` → tra `service_fee_rates` hiệu lực theo ngày ra và ghi `service_fee_status=chargeable`; `exempt` → miễn theo quy trình (`payment_method=exempt`); `contract` (mặc định) → gọi `TransportContractService::resolveCoverage()` kiểm tra 4 bảng `transport_contracts*` theo ngày dương lịch của `exit_time`/`event_time`: chỉ hợp đồng `active` + xe thuộc kỳ + kỳ `paid` đủ mới trả **`contract_covered`** (`parking_fee=0`, `payment_status=exempted`, `payment_method=contract`, tự mở barie); thiếu/chưa trả/`per_trip`/chồng lấn → **`contract_manual`** chờ trực ban (trả `422` nếu cố xác nhận thu sai trạng thái); thiếu rate/`tariff_class` → `error`, **không fallback im lặng**.
* *Vé tháng xe trung chuyển* (`vehicle_monthly_passes`): còn hạn → miễn lượt; hết hạn → thu theo giá vãng lai cùng `seat_count`; thiếu `seat_count` → chờ trực ban.
* *Snapshot*: Lưu đầy đủ `service_fee_status`, `service_fee_reason`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`, `transport_contract_id`, `transport_contract_period_id` trên `vehicle_entries_exits`.

#### 2.8.3. Tích hợp Cổng thanh toán VietQR Napas 247, Đơn nạp Ví & Xử lý Ngoại lệ (P1)
Tại cổng ra, đối với phương tiện trả phí chuyển khoản, `GateMonitorService` gọi `VietQrGenerator` sinh mã QR chuẩn EMVCo (CRC-16/CCITT-FALSE, cấu hình ngân hàng động qua `config/bank.php`, mặc định Vietcombank `VCB` `9911167799`) với cú pháp chuẩn **`BXH <CLEAN_PLATE> S<SESSION_ID>`**:
```
https://img.vietqr.io/image/{BANK_ID}-{ACCOUNT_NO}-compact2.png?amount={FEE}&addInfo=BXH%20{CLEAN_PLATE}%20S{SESSION_ID}
```
Đối với luồng nạp tiền ví VETC trên Mobile App, `WalletTopupService::createTopupOrder()` khởi tạo một bản ghi **`wallet_topup_orders`** riêng (`topup_code = TOPUP_<ULID>`, TTL `300 giây`) với cú pháp **`NAP TOPUP_<ULID>`** (Mobile chỉ poll trạng thái cuối `paid/expired/review` từ máy chủ qua `GET /api/v1/fleet/topup-orders/{topupCode}`, bỏ hoàn toàn heuristic tự suy đoán số dư). Nhánh tương thích ngược `NAP <MA_VI|BIEN_SO>` vẫn giữ nhưng chỉ khớp chính xác.

Webhook tiếp nhận biến động số dư (`POST /api/v1/payment/webhook` và alias `/api/v1/webhook/banking-ipn`) thực hiện xác thực fail-closed theo `BANK_WEBHOOK_AUTH_MODE` (`hmac` / `secret` / `either`), lưu bền bản tin vào bảng **`bank_ipn_events`** (`external_transaction_id` duy nhất toàn cục) trước khi chạm ví (`Cache::lock` + `lockForUpdate()`). Các ca trả thừa (`amount - expectedFee > 0.009`), IPN khác mã vào phiên đã `paid`, hoặc tiền chuyển nhầm vào phiên hợp đồng (`409`) đều được ghi nhận vào bảng **`gate_payment_exceptions`** (`overpayment` / `duplicate_payment`) để quản trị viên xử lý tay có Audit Log (`gate_payment_exception_resolved`), không tự hoàn tiền và không mở barie lần hai.

![](docs/figures/fig_2_13_activity_vietqr_webhook.png)

*Hình 2.16: Sơ đồ hoạt động thanh toán VietQR Napas 247 và đối soát Banking IPN Webhook (Idempotency & Pessimistic Locking).*

![](docs/figures/fig_2_16_sequence_payment_ipn.png)

*Hình 2.17: Biểu đồ tuần tự (Sequence Diagram) sinh mã VietQR động và đối soát giao dịch ngân hàng tự động (IPN).*

---

### 2.9. TRIỂN KHAI KỸ THUẬT VÀ ĐẢM BẢO CHẤT LƯỢNG (TECHNICAL IMPLEMENTATION & QA)

#### 2.9.1. Thiết kế Bộ công cụ Giả lập Kiểm thử (Simulation Engine)
Để phục vụ phát triển và kiểm thử liên thông trước khi lắp cố định phần cứng ngoài trụ cổng, hệ thống cung cấp `GateSimulationService` tích hợp trên trang điều hành (`simulateEvent`, khóa bởi `role:admin` và cờ `GATE_SIMULATION_ENABLED=false` ở production) với **6 kịch bản vận hành**:
1. **Xe FUTA hợp lệ (`futa_verified`)**: Giả lập xe khách Phương Trang mang thẻ RFID hợp lệ vào cổng → dung hợp `VERIFIED`, kích mở barie vào.
2. **Lệch thẻ gian lận (`mismatch_alert`)**: Giả lập xe khác gắn thẻ RFID xe FUTA → kích hoạt cảnh báo đỏ `MISMATCH`, trả `HOLD_SECURITY_ALERT` không cấp lệnh mở.
3. **Xe vãng lai cổng vào (`guest_camera_only`)**: Giả lập xe không thẻ RFID → ghi nhận `CAMERA_ONLY`, giữ `GUEST_ENTRY_PENDING_APPROVAL` chờ trực ban duyệt.
4. **Xe ra bến thanh toán VETC (`futa_exit_vetc` / `bus_exit_billing`)**: Tính phí dịch vụ `ServiceFeeCalculator` và khấu trừ tự động ví VETC (hoặc đối soát hợp đồng P2).
5. **Vượt hạn mức công nợ (`futa_over_credit`)**: Kiểm chứng từ chối trừ ví an toàn (`WalletDeductionRejectedException`), giữ phiên `pending` không sinh lỗi 500.
6. **Xe vãng lai ra bến VietQR (`guest_exit_vietqr`)**: Sinh mã VietQR động `BXH <BIEN_SO> S<SESSION_ID>` chờ IPN ngân hàng mở barie ra.

#### 2.9.2. Kết quả Kiểm thử Tự động hóa (Automated Testing Battery)
Hệ thống được kiểm soát chất lượng thông qua Unified Harness (`scripts/harness_check.ps1`) và bộ sinh báo cáo đo tự động (`scripts/generate_report.ps1 -RunTests`) trên đủ **4 phân hệ**. **Số liệu chốt baseline: tổng 1.278/1.278 test cases PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** — đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0); nguồn máy sinh `docs/reports/PROJECT_FACTS.md`.

| Phân hệ Kiểm thử | File mã nguồn Test tiêu biểu | Phạm vi kiểm tra & Ràng buộc logic |
| :--- | :--- | :--- |
| **Sliding Window & RFID API** | `SlidingWindowDeduplicationTest.php` (5), `RfidEventApiTest.php` (15) | Khử trùng lặp nguyên tử `Cache::add`, cập nhật đỉnh RSSI, lọc `< -80 dBm`, cô lập 2 làn |
| **Camera API & Gate Monitor** | `CameraEventApiTest.php` (22), `GateMonitorTest.php` (28) | Chuẩn hóa biển số, dung hợp 4 chế độ, SSE/live-data, sửa biển, mở barie khẩn & giả lập |
| **VietQR, Top-up Order & Banking IPN** | `VietQrPaymentTest.php` (7), `VetcWalletTopupFlowTest.php`, `VetcWalletRaceTest.php`, `PaymentApiHardeningTest.php` | EMVCo CRC-16, `wallet_topup_orders` (`TOPUP_<ULID>`), `bank_ipn_events`, `Cache::lock` + `lockForUpdate` |
| **Biểu giá dịch vụ & Nhất quán cổng (P0)** | `ServiceFeeCalculatorTest.php`, `ServiceFeeGateIntegrationTest.php`, `ServiceFeeStateConsistencyTest.php` | 15 nhóm giá gồm VAT, vé tháng, snapshot; chặn `contract_manual`/`error` tự mở; `mismatch` không sinh VietQR |
| **Ngoại lệ thanh toán & Offline (P1)** | `GatePaymentExceptionTest.php`, `OfflineGateResilienceTest.php` | Trả thừa/thu trùng ghi `gate_payment_exceptions`, không tự hoàn; offline whitelist TTL `24h` fail-closed |
| **Hợp đồng vận tải định kỳ (P2 — API-only)** | `tests/Feature/TransportContract/*Test.php` (4 tệp, **22 test / 335 assertions**) | 4 bảng miền hợp đồng vận tải + snapshot 2 cột; coverage fail-closed; 11 route `/api/v1/admin/transport-contracts`; chưa có UI Blade |
| **Mobile Flutter (24 tệp)** | `flutter test` + `dart analyze` (`p0_*`, `p1_*`, `p2_*`, `vetc_topup_order_sheet_test`, `dynamic_navigation_rbac_test`...) | **151 tests passed** (`0` lỗi analyze): 4 vai trò RBAC, AES-256-GCM offline drafts, FCM deep link, QR Scanner, TLS pinning |
| **AI Vision Service (27 lớp)** | `ai_service/test_alpr.py` | **178 tests OK**: `PlateParser`, khử lóa đèn pha, `VehicleTracker`, Two-Zone ROI, fail-fast OCR, SQLite WAL dead-letter, `MANIFEST.json` SHA-256 |
| **Edge IoT Bridges (6 bộ)** | `test_rfid_driver_transport.py` (27), `test_rfid_bridge_characterization.py` (31), `test_rfid_acceptance.py` (9), `test_http_relay_server.py` (30), `test_review_alpr_dead_letters.py` (13), `test_edge_preflight_check.py` (38) | **148 tests OK**: khung `0xAA` Hopeland S130L, kiểm tra hợp quy `20 dBm`, LCUS-2 `COM13` chặn lệnh đóng, dead-letter CLI chỉ đọc |
| **Toàn bộ Hệ thống (4 phân hệ)** | **`powershell ./scripts/harness_check.ps1`** | **1.278/1.278 test cases PASS (Backend 801/6.980 + Mobile 151 + AI 178 + Edge 148)** — nguồn `PROJECT_FACTS.md` (`2026-12-22 17:37:01`, HEAD `5b5f104`) |

*Bảng 2.10: Các nhóm kiểm thử tự động hóa chính trên 4 phân hệ; số liệu chốt từ `docs/reports/PROJECT_FACTS.md`.*

#### 2.9.3. Kiến trúc triển khai Phương án A (All-in-One) và 8 dịch vụ nền NSSM
Thay vì chia cắt nhiều máy chủ phân tán làm tăng điểm lỗi mạng, hệ thống chốt **Phương án A (All-in-One tại PC bốt Cổng chính số 01)** phục vụ 01 cặp làn Vào/Ra, vận hành liên tục bằng bộ cài **8 Windows Services qua NSSM** (`scripts/install_edge_services_nssm.ps1`: `BXH_QueueWorker`, `BXH_Scheduler`, `BXH_StreamServer`, `BXH_AlprIn`, `BXH_AlprOut`, `BXH_RfidBridgeIn`, `BXH_RfidBridgeOut`, `BXH_HttpRelay`, tự khởi động lại sau 5 giây, xoay log 10 MB) kết hợp Docker Compose 6 container (Nginx SSE + PHP-FPM + MySQL 8.0 + Redis + Queue + Scheduler — đã gỡ bỏ hoàn toàn Reverb). Mọi mở rộng sang 4 làn/2 bến và cảm biến an toàn phần cứng được tách thành thiết kế mục tiêu **P3 (`TARGET ONLY – NOT IMPLEMENTED`)**.

---

### 2.10. TÓM TẮT CHƯƠNG 2

Chương 2 đã hoàn thành công tác phân tích, thiết kế và triển khai kiến trúc kỹ thuật cho Hệ thống Bến xe Thông minh tại Bến xe Huế:
1. **Phân tích hiện trạng và nghiệp vụ Cổng số 01**: Xây dựng sơ đồ mặt bằng, Use Case 4 vai trò (`admin`, `staff`, `fleet`, `customer`) và quy trình Check-in/Check-out, phản ánh trung thực cơ chế kiểm soát xe vãng lai (`GUEST_ENTRY_PENDING_APPROVAL`) và an toàn barie (`GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false`).
2. **Thiết kế hình học và phần cứng hợp quy**: Bố trí 02 camera Imou 3K (`2880×1620`), đầu đọc Hopeland S130L khóa kênh 36 (`920,75 MHz / 20 dBm` tuân thủ Thông tư `08/2021/TT-BTTTT`) và mạch USB Relay CH340 LCUS-2 (`COM13`).
3. **Thiết kế CSDL 44 bảng chuẩn hóa 3NF (99 migrations, 39 Models)**: Đặc tả 11 nhóm thực thể cốt lõi kèm chiến lược chỉ mục B-Tree và ràng buộc toàn vẹn `UNIQUE`/`CHECK`.
4. **Cài đặt 2 giải thuật cốt lõi & đệm ngoại tuyến fail-closed**: Sliding Window khử đọc trùng RFID $\mathcal{O}(1)$ (`RfidEventProcessor`), Dung hợp đa cảm biến ($\Delta t \le 5.0\text{ s}$) và hàng đợi SQLite biên (TTL `24h` cho whitelist RFID; TTL `300s` + dead-letter cho ALPR).
5. **Hoàn thiện Pipeline ALPR 3 giai đoạn trên ONNX Runtime**: Kết hợp 2 tầng `YOLOv8n ONNX` (`best_hue_gate.onnx`), Two-Zone ROI, `reduce_headlight_glare` + `CLAHE(2.8)` + Sobel-X `32%–68%`, **`FastPlateOCR` (`CCT-S v2`)** + dự phòng **`LPRNet` ONNX**, `PlateParser` TT24 (65 mã tỉnh, 5 chữ cấm) và `VehicleTracker` bỏ phiếu 15 khung hình.
6. **Tích hợp đầy đủ nghiệp vụ tài chính & Mobile hardening**: Giao diện `gate-monitor` SSE + MJPEG `:8554`, Sitemap 99 ô đỗ xe, biểu giá `ServiceFeeCalculator` 15 nhóm + P2 `TransportContractService` (API-only), đơn nạp VietQR `wallet_topup_orders` (`TOPUP_<ULID>`) + P1 `GatePaymentException`, cùng Mobile Flutter 4 vai trò mã hóa AES-256-GCM offline và TLS Pinning.
7. **Kiểm chứng tự động 4 phân hệ**: Tổng **1.278/1.278 ca kiểm thử PASS** (**Backend 801/801 / 6.980 assertions; Mobile 151; AI 178; Edge 148** — nguồn `PROJECT_FACTS.md`, `2026-12-22 17:37:01`, HEAD `5b5f104`). Kết quả kiểm thử phần mềm không thay thế nghiệm thu thực địa.

---

---
