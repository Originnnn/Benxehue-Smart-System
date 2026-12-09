# CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG
## (SYSTEM ANALYSIS, DESIGN AND IMPLEMENTATION)

---

### 2.1. KHẢO SÁT HIỆN TRẠNG VÀ PHÂN TÍCH NGHIỆP VỤ TẠI BẾN XE HUẾ

#### 2.1.1. Sơ đồ mặt bằng luồng giao thông Bến xe phía Nam TP. Huế
Bến xe khách phía Nam TP. Huế (trực thuộc Công ty Cổ phần Bến xe Huế) có tổng diện tích mặt bằng gần 20.000 m², bao gồm các phân khu chức năng:
1. **Cổng số 1 (Cổng chính đối ngoại - Mặt tiền Đường An Dương Vương)**: Tiếp nhận toàn bộ lưu lượng phương tiện ra/vào bến. Cổng được phân làn vật lý thành 02 làn riêng biệt:
   * *Làn vào (In-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 cần barie nâng tự động, 01 camera IP 2K nhận diện biển số và 01 ăng-ten RFID UHF góc quét hướng ra ngoài đón đầu xe.
   * *Làn ra (Out-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 cần barie hạ chốt, 01 camera IP 2K kiểm tra đối soát biển số xe xuất bến, 01 ăng-ten RFID UHF và màn hình hiển thị mã thanh toán VietQR động kèm thông tin cước lưu bến.
2. **Khu vực sân chờ xuất bến và bãi đỗ lưu xe**: Phân chia thành các dãy đỗ cố định cho xe khách giường nằm liên tỉnh (các hãng lớn như Phương Trang - FUTA Bus Lines, Camel Travel), xe hợp đồng 16 - 29 chỗ, bãi đỗ xe taxi và khu vực đỗ xe máy cho khách gửi qua đêm.
3. **Nhà điều hành trung tâm và cabin trực chốt**: Nơi đặt máy chủ dịch vụ bến xe cục bộ (Edge IPC), kết nối mạng LAN cáp quang nội bộ Gigabit tới hệ thống thiết bị cổng và bộ điều khiển I/O Relay.

![](docs/figures/fig_2_1_traffic_layout.png)

*Hình 2.1: Quy hoạch phân luồng giao thông và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe Huế.*

| Khu vực kiểm soát | Hướng di chuyển | Trang thiết bị bố trí hiện trường | Mục đích vận hành |
| :--- | :--- | :--- | :--- |
| **Làn vào (In-Gate)** | Đường An Dương Vương → Vào bãi đỗ | 01 Camera IP 2K + 01 Ăng-ten RFID UHF + 01 Barie tự động | Quét biển số, đọc thẻ RFID, so khớp và tạo phiên lưu bến tự động |
| **Làn ra (Out-Gate)** | Bãi đỗ xe → Đường An Dương Vương | 01 Camera IP 2K + 01 Ăng-ten RFID UHF + 01 Barie tự động | Đối soát phiên vào, tính cước lưu đỗ, trừ ví VETC/quét VietQR |
| **Trạm điều hành Cổng** | Trung tâm giữa 2 làn | 01 Máy tính công nghiệp Edge IPC + Bộ điều khiển I/O Relay | Chạy động cơ AI/RFID, điều khiển đóng/mở barie và màn hình giám sát |
| **Lối nội bộ CBCNV** | Khu vực tòa nhà văn phòng | 01 Đầu đọc RFID tầm trung + 01 Camera kiểm soát | Phục vụ phân kỳ 1: Thí điểm thẻ xe máy cán bộ công nhân viên |

*Bảng 2.1: Quy hoạch phân luồng và bố trí thiết bị hiện trường tại Cổng số 1.*

#### 2.1.2. Quy trình nghiệp vụ tiếp nhận phương tiện
Hệ thống xử lý phân tách làm 2 đối tượng phương tiện riêng biệt:
* **Phương tiện thuộc đội xe đăng ký cố định (Fleet Vehicles)**: Xe thuộc các doanh nghiệp vận tải có ký hợp đồng định kỳ với bến xe (ví dụ: Công ty CP Xe khách Phương Trang FUTA, HTX Vận tải Thừa Thiên Huế). Mỗi xe được cấp phát một thẻ RFID định danh gắn cố định sau gương chiếu hậu hoặc trên kính chắn gió và liên kết với tài khoản Ví điện tử trả trước (Fleet Wallet). Khi xe lưu thông qua cổng vào hoặc cổng ra, hệ thống tự động nhận diện cả thẻ RFID và biển số, đối soát chéo và trừ tiền ví tự động mà tài xế không cần dừng xe cơ học.
* **Phương tiện vãng lai (Guest Vehicles)**: Xe khách vãng lai, xe hợp đồng đưa đón đoàn du lịch không dán thẻ RFID. Khi xe tiến vào cổng vào, camera ghi nhận biển số và thời điểm vào để mở barie tự động (không phát sinh vé giấy). Khi xe đến cổng ra, hệ thống tự động đối chiếu biển số vào/ra, tính thời gian lưu bến, hiển thị mã VietQR động để tài xế thanh toán không tiền mặt. Sau khi nhận được thông báo giao dịch thành công (Webhook ngân hàng), barie tự động nâng lên cho xe rời bến.

#### 2.1.3. Quy trình tính toán giá dịch vụ lưu bến và xử lý vi phạm
Biểu phí dịch vụ ra vào bến được thiết kế lũy tiến theo quyết định ban hành của Công ty Cổ phần Bến xe Huế:
* *Khoảng thời gian miễn phí (Grace Period)*: Phương tiện vào đón trả khách dưới 15 phút được miễn phí hoàn toàn.
* *Khung giờ trong ngày (Block Rate)*: Tính theo khối 1 giờ, từ 1h - 4h, và từ 4h - 12h.
* *Lưu qua đêm (Overnight Block)*: Phương tiện đỗ qua mốc 24:00 sẽ tự động áp mức cước lưu đêm theo chủng loại xe (xe 16 chỗ, 29 chỗ, 45 chỗ).
* *Phát hiện vi phạm*: Nếu phương tiện vào bến quá thời gian đăng ký chạy tuyến hoặc có hành vi tráo thẻ RFID (thẻ gắn trên xe 16 chỗ nhưng xe thực tế là 45 chỗ), hệ thống tự động ghi nhận vào sổ nhật ký vi phạm (`mismatch_reason`) và khóa quyền mở barie tự động.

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
* **FR-09 (Quản lý ví trả trước doanh nghiệp)**: Quản lý số dư ví Fleet Wallet, nạp tiền trực tuyến và tự động trừ phí lưu bến không dừng.
* **FR-10 (Thanh toán động VietQR Napas 247)**: Tự động sinh mã VietQR động chứa số tiền cước lưu bến cho xe vãng lai tại cổng ra và mở barie ngay khi Webhook xác nhận thanh toán.
* **FR-11 (Giám sát cổng trực tiếp Realtime)**: Cung cấp giao diện trực quan hiển thị hình ảnh camera trực tiếp, đồng hồ máy chủ, trạng thái barie và lịch sử xe qua cổng.
* **FR-12 (Báo cáo thống kê và kiểm toán)**: Kết xuất báo cáo lưu lượng xe, doanh thu thu phí và danh sách vi phạm bến bãi theo ngày/tuần/tháng.

#### 2.2.2. Yêu cầu phi chức năng (Non-Functional Requirements - NFR)
* **NFR-01 (Độ trễ xử lý)**: Tổng thời gian từ lúc phương tiện đi vào vùng quét đến khi hệ thống ra quyết định điều khiển barie $\le 1.5$ giây.
* **NFR-02 (Độ tin cậy nhận diện)**: Tỷ lệ nhận diện đúng tổng thể khi kết hợp 2 kênh đạt $\ge 98.5\%$; tỷ lệ phát hiện gian lận tráo thẻ đạt $100\%$.
* **NFR-03 (Khả năng chịu tải đồng thời)**: Máy chủ có khả năng xử lý thông suốt lưu lượng cực đại đạt 60 xe/phút trên toàn bộ các làn bến xe mà không bị rớt gói tin.
* **NFR-04 (Tính sẵn sàng cao)**: Tỷ lệ sẵn sàng vận hành của hệ thống đạt $99.9\%$, hỗ trợ cơ chế lưu đệm ngoại tuyến (Offline Buffering) khi gián đoạn mạng LAN.
* **NFR-05 (Bảo mật thông tin)**: Mã hóa toàn bộ giao tiếp API qua TLS 1.3, xác thực thiết bị cổng qua Bearer Token SHA-256 và tuân thủ Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân.
* **NFR-06 (Giao diện người dùng)**: Giao diện web tương thích hoàn toàn trên cả màn hình máy tính trực chốt và thiết bị bảng cầm tay, hỗ trợ chế độ tương phản cao ban đêm.

#### 2.2.3. Sơ đồ Use Case tổng quát
Hệ thống bao gồm 4 tác nhân chính tương tác với các phân hệ chức năng:

![](docs/figures/fig_2_2_use_cases.png)

*Hình 2.2: Sơ đồ Use Case tổng quát của Hệ thống Bến xe Thông minh và Quản trị Kiosk.*

| Nhóm tác nhân | Vai trò trong hệ thống | Quyền hạn và nghiệp vụ chính |
| :--- | :--- | :--- |
| **Quản trị viên (Admin)** | Ban Lãnh đạo & IT Bến xe | Cấu hình biểu phí, quản trị tài khoản, cấp phát thẻ RFID, xem báo cáo doanh thu |
| **Nhân viên trực chốt (Guard)**| Nhân viên an ninh cổng bến | Theo dõi luồng xe trực tiếp (Live Stream), mở barie khẩn cấp, lập biên bản vi phạm |
| **Chủ xe / Doanh nghiệp (Fleet)**| Đơn vị vận tải (Phương Trang,...) | Quản lý đội xe, theo dõi thẻ ảo VETC, nạp tiền VietQR, nhận cảnh báo hết hạn |
| **Tiểu thương Bến xe (Merchant)**| Chủ quầy ki-ốt thương mại | Xem hóa đơn điện nước/mặt bằng, thanh toán một chạm VietQR, gửi yêu cầu sự cố |

*Bảng 2.2: Ma trận phân quyền và phạm vi chức năng của các tác nhân hệ thống.*

Để cụ thể hóa phạm vi tác nghiệp cho ứng dụng di động đa vai trò (Flutter), sơ đồ Use Case được phân rã chi tiết thành 03 phân hệ độc lập tương ứng với nhân viên hiện trường (Staff Ops), chủ đội xe/nhà xe (Fleet VETC) và tiểu thương quầy ki-ốt (Merchant Hub):

![](docs/figures/fig_2_12_usecase_roles.png)

*Hình 2.3: Sơ đồ phân rã Use Case theo 03 phân hệ vai trò ứng dụng di động (Staff Ops, Fleet VETC, Merchant Hub).*

#### 2.2.4. Sơ đồ hoạt động (Activity Diagrams) cho 2 luồng Check-in và Check-out

##### Luồng 1: Phương tiện qua Cổng vào (Check-in Activity)

![](docs/figures/fig_2_3_checkin_activity.png)

*Hình 2.4: Sơ đồ hoạt động quy trình phương tiện qua Cổng Vào (Check-in Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe lăn bánh vào vùng phủ sóng | Camera IP 2K & Ăng-ten RFID UHF | Ghi nhận khung hình video và nhận tín hiệu sóng vô tuyến |
| **Bước 2** | Khử đọc trùng lặp bản tin | Thuật toán Sliding Window Cache (10s) | Loại bỏ các bản tin lặp thừa, giải phóng tải CPU |
| **Bước 3** | Nhận diện biển số và đọc EPC | YOLOv8n + PaddleOCR & Chip RFID | Xuất chuỗi biển số xe và mã định danh thẻ RFID |
| **Bước 4** | Dung hợp dữ liệu đa cảm biến | Động cơ Multi-Sensor Fusion Engine | Xác thực tương quan giữa Thẻ và Biển số (Phát hiện tráo thẻ) |
| **Bước 5** | Khởi tạo phiên lưu bến | Backend Laravel API & CSDL MySQL | Tạo bản ghi `vehicle_entries_exits` (`exit_time = NULL`, `payment_status = 'pending'`) |
| **Bước 6** | Điều khiển nâng Barie | Tín hiệu I/O Relay qua USB / TCP | Gửi lệnh mở chốt barie tự động cho phương tiện hợp lệ đi qua |
| **Bước 7** | Cập nhật màn hình giám sát | WebSockets & Giao diện Staff Gate | Hiển thị biển số, ảnh chụp và trạng thái xe vào thành công |

*Bảng 2.3: Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Vào (In-Gate).*

##### Luồng 2: Phương tiện qua Cổng ra (Check-out Activity)

![](docs/figures/fig_2_4_checkout_activity.png)

*Hình 2.5: Sơ đồ hoạt động quy trình phương tiện qua Cổng Ra (Check-out Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe tiến vào vùng kiểm soát Cổng Ra | Camera Cổng Ra & Đầu đọc RFID Cổng Ra | Thu nhận hình ảnh biển số và mã thẻ RFID |
| **Bước 2** | Truy vấn phiên lưu bến | Service Tra cứu CSDL Backend | Khớp với phiên xe vào chưa đóng tương ứng |
| **Bước 3** | Tính toán thời gian & cước phí | Module Pricing Engine tự động | Xác định số phút đỗ, áp dụng biểu phí loại xe và cước lưu đêm |
| **Bước 4** | Xử lý thanh toán cước | Phân luồng: Ví VETC / Mã VietQR | Trừ tiền ví điện tử hoặc sinh mã VietQR động thanh toán tức thì |
| **Bước 5** | Xác nhận giao dịch thành công | Webhook / Polling trạng thái thanh toán| Chuyển trạng thái phiên sang `COMPLETED` |
| **Bước 6** | Kích hoạt mở Barie Cổng Ra | Bộ điều khiển I/O Relay | Barie mở cho xe xuất bến an toàn |
| **Bước 7** | Hoàn tất lưu vết kiểm toán | Database Audit Log | Ghi nhận lịch sử giao dịch và doanh thu cho bến xe |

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
| **Tầng 4: Trình diễn & Người dùng cuối** | Giao diện Giám sát Cổng Realtime (Blade + Tailwind) & Mobile App Flutter 3.44 | Hiển thị OSD camera, đồng hồ máy chủ, ví Fleet VETC 3D, mã VietQR một chạm, tác nghiệp Staff & Merchant |
| **Tầng 3: Ứng dụng Backend & CSDL Trung tâm** | Backend Laravel 13.8 / PHP 8.5, MySQL 8.0 & Cache | Quản lý phiên đỗ, ví VETC, thanh toán VietQR Napas 247, Webhook IPN, RESTful API Sanctum RBAC |
| **Tầng 2: Xử lý Biên IoT & AI Thị giác** | Edge Engine Python 3.11 (YOLOv8n, PaddleOCR, Sliding Window) | Trích xuất biển số xe, khử trùng lặp thẻ RFID, cầu nối phần cứng và dung hợp đa cảm biến tại trạm |
| **Tầng 1: Thiết bị Ngoại vi Hiện trường** | 02 Camera Imou IP RTSP, 02 Đầu đọc RFID UHF (9 dBi), 02 Barie điện cơ & USB Relay | Thu thập tín hiệu quang học và sóng vô tuyến thời gian thực, thực thi lệnh đóng/mở barie tự động |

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
Cơ sở dữ liệu được thiết kế đạt chuẩn hóa dạng 3NF (Third Normal Form), tổng hợp đầy đủ từ cấu trúc Migration và Eloquent Models thực tế của Laravel 13.8, phân tách rõ ràng hai phân hệ: (1) Kiểm soát cổng thông minh, AI/RFID & Ví VETC và (2) Quản trị mặt bằng Kiosk, Hợp đồng, Điện/Nước, Vi phạm & RBAC:

![](docs/figures/fig_2_7_database_erd.png)

*Hình 2.9: Sơ đồ thực thể liên kết (ERD) Cơ sở dữ liệu Hệ thống Bến xe Thông minh và Quản trị Kiosk.*

| Bảng CSDL | Khóa chính (PK) | Khóa ngoại (FK) | Mục đích lưu trữ và ràng buộc quan hệ |
| :--- | :--- | :--- | :--- |
| `users` | `id` | *(Không)* | Tài khoản xác thực Sanctum & phân quyền RBAC (`admin`, `staff`, `fleet`, `merchant`) |
| `fleet_wallets` | `id` | `user_id` | Số dư ví VETC trả trước (`prepaid`) và hạn mức công nợ trả sau B2B (`postpaid`) |
| `vehicles` | `id` | `fleet_wallet_id` | Danh mục phương tiện (Biển số chuẩn hóa, màu biển, loại xe, đơn vị vận tải) |
| `rfid_tags` | `id` | `vehicle_id` | Mã định danh thẻ RFID UHF (`epc_code`, `tid_code`) và trạng thái gắn xe |
| `vehicle_events` | `id` | *(device_code)* | Sự kiện thô từ Camera AI và Đầu đọc RFID tại cổng (`source_type`, `gate_type`, `event_time`) |
| `vehicle_entries_exits` | `id` | `vehicle_id`, `entry_event_id`, `exit_event_id` | Phiên lưu bến vào/ra: thời gian đỗ, cước phí, trạng thái dung hợp (`fusion_status`) & thanh toán |
| `wallet_transactions` | `id` | `fleet_wallet_id`, `passage_id` | Nhật ký biến động số dư ví & mã tham chiếu ngân hàng (`reference_code` đảm bảo Idempotency) |
| `kiosks` & `contracts` | `id` | `rental_type_id`, `kiosk_id`, `customer_id`, `booking_request_id` | Quản lý danh mục mặt bằng Kiosk, yêu cầu đặt thuê và hợp đồng thuê thương mại |
| `utility_bills` & `kiosk_violations` | `id` | `contract_id`, `kiosk_id`, `customer_id`, `violation_catalog_id` | Hóa đơn điện/nước hàng tháng kèm ảnh đồng hồ và biên bản vi phạm Kiosk kèm ảnh hiện trường |

*Bảng 2.6: Cấu trúc thực thể và từ điển quan hệ cơ sở dữ liệu cốt lõi.*

#### 2.4.2. Từ điển dữ liệu và Chiến lược thiết lập chỉ mục
Để đảm bảo tốc độ truy vấn thấp cho các tác vụ kiểm tra xe qua cổng và tra cứu hiện trường, các chỉ mục (Indexes) được thiết lập trực tiếp trong Laravel Migrations:
* Chỉ mục `INDEX (plate_number)`, `INDEX (vehicle_type)` và `INDEX (operator_name)` trên bảng `vehicles`.
* Chỉ mục phức hợp `INDEX idx_events_gate_time (gate_type, event_time)` và `INDEX (processed_status)` trên bảng `vehicle_events` nhằm tối ưu hóa câu truy vấn quét cửa sổ trượt $\pm 5.0\text{ s}$.
* Chỉ mục trên cột `plate_number`, `entry_time` và `exit_time` trên bảng `vehicle_entries_exits` để định vị nhanh phiên vào chưa đóng khi xe đến cổng ra.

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
| **Bước 2** | Sinh khóa định danh Cache | Tạo chuỗi định danh `rfid_dedup:{gate_type}:{epc}` | $\mathcal{O}(1)$ |
| **Bước 3** | Kiểm tra sự tồn tại trong Cache | Truy vấn Redis `EXISTS` với TTL = 10 giây | $\mathcal{O}(1)$ |
| **Bước 4A** | Nếu khóa đã tồn tại (Đọc trùng) | Bỏ qua bản tin (DROP), cập nhật lại RSSI mạnh nhất | $\mathcal{O}(1)$ |
| **Bước 4B** | Nếu khóa chưa tồn tại (Mới) | Lưu vào Cache với TTL = 10s và đẩy sang Engine Dung hợp | $\mathcal{O}(1)$ |

*Bảng 2.7: Các bước thực thi giải thuật khử trùng lặp sóng vô tuyến RFID.*

**Mã giả thuật toán Khử đọc trùng (Sliding Window Deduplication):**
```python
def ingest_rfid_event(epc_code, gate_type, rssi, timestamp):
    cache_key = f"rfid_dedup:{gate_type}:{epc_code}"
    cached_data = Cache.get(cache_key)
    
    if cached_data is not None:
        # Trường hợp đọc trùng trong khoảng thời gian cửa sổ TTL
        if rssi > cached_data['max_rssi']:
            cached_data['max_rssi'] = rssi
            Cache.put(cache_key, cached_data, ttl=10) # Cập nhật đỉnh sóng
        return Response(status=200, action="ignored_duplicate")
    
    # Trường hợp xe mới bắt đầu xuất hiện
    event_uuid = generate_uuid()
    Cache.put(cache_key, {'event_uuid': event_uuid, 'max_rssi': rssi}, ttl=10)
    
    # Ghi nhận sự kiện hợp lệ vào CSDL
    event = GateEvent.create(
        event_uuid=event_uuid,
        source_type='rfid',
        gate_type=gate_type,
        epc_code=epc_code,
        rssi_value=rssi,
        event_time=timestamp,
        processed_status='pending'
    )
    
    SensorFusionEngine.evaluate(event)
    return Response(status=201, action="recorded")
```

#### 2.5.3. Thuật toán phân định chiều chuyển động của xe (Antenna Pair Direction Logic)
Tại các làn có bố trí cặp ăng-ten trước - sau (Antenna 1 và Antenna 2), chiều di chuyển của phương tiện được xác định chính xác dựa trên mốc thời gian phát hiện đỉnh sóng RSSI:
$$\Delta t_{dir} = t_{\text{peak}}(\text{Antenna 2}) - t_{\text{peak}}(\text{Antenna 1})$$
* Nếu $\Delta t_{dir} > 0$: Phương tiện đang di chuyển từ ngoài vào trong bến (`direction = 'IN'`).
* Nếu $\Delta t_{dir} < 0$: Phương tiện đang di chuyển từ trong bến ra ngoài (`direction = 'OUT'`).

#### 2.5.4. Cơ chế lưu đệm ngoại tuyến (Offline Buffering)
Khi xảy ra sự cố gián đoạn đường truyền mạng LAN nội bộ giữa cabin cổng và máy chủ backend, thiết bị Edge IPC tự động kích hoạt chế độ **Offline Buffering**:
* Các sự kiện đọc RFID và ảnh chụp biển số được ghi vào hàng đợi cục bộ SQLite/Redis trên máy tính biên.
* Ngay khi mạng LAN phục hồi, tiến trình `SyncWorker` tự động đồng bộ tuần tự các bản ghi ngoại tuyến lên máy chủ trung tâm kèm timestamp gốc, bảo đảm toàn vẹn $100\%$ dữ liệu lịch sử phiên lưu bến.

---

### 2.6. PIPELINE THỊ GIÁC MÁY TÍNH NHẬN DẠNG PHƯƠNG TIỆN (3-STAGE ALPR PIPELINE)

Quy trình xử lý luồng video camera từ cổng bến xe được tách biệt thành 3 tầng liên hoàn:

![](docs/figures/fig_2_9_alpr_pipeline.png)

*Hình 2.12: Pipeline Thị giác máy tính 3 giai đoạn nhận dạng biển số (3-Stage ALPR Pipeline).*

| Giai đoạn | Thuật toán / Kỹ thuật | Đầu vào → Đầu ra | Vai trò trong chuỗi xử lý |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1: Dò tìm đối tượng** | Mạng nơ-ron học sâu YOLOv8n | Khung hình Camera RTSP → Tọa độ Bounding Box biển số | Xác định nhanh vùng chứa biển số & thân phương tiện |
| **Giai đoạn 2: Tiền xử lý ảnh** | Cân bằng sáng thích nghi CLAHE + Warp Perspective | Vùng ảnh crop tối/nghiêng → Ảnh chuẩn hóa độ tương phản cao | Khử chói đèn pha, cân bằng sáng và nắn thẳng góc nhìn 0° |
| **Giai đoạn 3: Nhận dạng ký tự** | Mạng quang học PaddleOCR (DBNet + SVTR/CRNN) | Vùng ảnh ký tự chuẩn hóa → Chuỗi biển số chuẩn Thông tư 24/2023 | Giải mã chuỗi ký tự (CTC Loss) và áp ma trận sửa lỗi vị trí |
| **Tổng chuỗi xử lý** | **Toàn bộ Pipeline ALPR** | **Khung hình thô → Biển số xe chuẩn hóa bàn giao Fusion Engine** | *(Độ trễ thực tế sẽ đo kiểm sau khi đấu nối luồng camera cổng)* |

*Bảng 2.8: Phân tích 3 giai đoạn trong chuỗi xử lý thị giác máy tính ALPR.*

#### 2.6.1. Ma trận Sửa lỗi Quang học Biển số Việt Nam
Do đặc trưng phông chữ dập nổi của biển số xe tại Việt Nam, các mô hình OCR thường xuyên xảy ra nhầm lẫn quang học giữa các ký tự có hình thái tương đồng. Hệ thống áp dụng quy tắc sửa lỗi phụ thuộc vào vị trí cú pháp:

$$\text{Char}_{corrected} = \mathcal{M}_{pos}(\text{Char}_{raw}) \tag{2.1}$$

*Quy tắc ánh xạ cụ thể theo Thông tư 24/2023/TT-BCA:*
* **Vị trí chỉ số 0 và 1 (Mã vùng địa phương 11 - 99)**: Chuyển đổi chữ cái nhầm lẫn sang chữ số:  
  `{'O', 'D', 'Q'} → '0'; {'I', 'L'} → '1'; {'Z'} → '2'; {'A'} → '4'; {'S'} → '5'; {'G'} → '6'; {'B'} → '8'`
* **Vị trí chỉ số 2 (Sê-ri đăng ký A - Z)**: Chuyển đổi chữ số nhầm lẫn sang chữ cái:  
  `{'0'} → 'D'; {'1'} → 'I'; {'2'} → 'Z'; {'4'} → 'A'; {'5'} → 'S'; {'8'} → 'B'`
* **Các vị trí cuối (4 hoặc 5 số thứ tự đăng ký)**: Ép kiểu chặt chẽ toàn bộ về chữ số:  
  `{'O', 'D'} → '0'; {'B'} → '8'; {'S'} → '5'; {'Z'} → '2'; {'I', 'L'} → '1'`

Sau bước sửa lỗi, chuỗi được kiểm tra tính hợp lệ bằng biểu thức chính quy (Regex):
```regex
^(1[1-9]|[2-9][0-9])[A-Z]([0-9]{4,5}|-[0-9]{3}\.[0-9]{2})$
```
Đảm bảo $100\%$ chuỗi biển số bàn giao cho máy chủ là chuỗi chuẩn hóa, không bị biến dạng ký tự.

#### 2.6.2. Thiết kế module Phân loại loại xe và Nhận dạng màu sơn xe
* **Phân loại loại xe**: Tận dụng bounding box thân xe từ mô hình YOLOv8 để phân loại phương tiện thành các nhóm: `Bus` (xe khách lớn), `Van` (xe 16 chỗ), `Sedan` (xe con), `Truck` (xe tải).
* **Nhận dạng màu sơn xe**: Trích xuất vùng nắp ca-pô (ROI thân xe), chuyển đổi sang không gian màu HSV và tính toán histogram kênh Hue ($H$). Đối soát màu sơn nhận diện với màu đăng ký trong hồ sơ CSDL bến xe (ví dụ: `RED` đặc trưng xe FUTA) để tăng thêm 1 lớp xác thực chống giả mạo biển số.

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
| **`MISMATCH` (Lệch thẻ - Nghi vấn gian lận)** | Thẻ Xe A | Biển số nhận dạng là Xe B | **Cảnh báo tức thời (Lệch chéo)** | **GIỮ CHẶT BARIE (`closed`)** | Khóa cần barie, kích hoạt cảnh báo đỏ và gửi ảnh bằng chứng lên màn hình trực chốt. |
| **`CAMERA_ONLY` (Xe vãng lai)** | Không có thẻ | Biển số hợp lệ | **Trung bình (Đơn nguồn Camera)** | **Mở có điều kiện** | Ghi nhận phiên vãng lai; tại cổng ra sinh mã VietQR động để thu phí không tiền mặt. |
| **`RFID_ONLY` (Suy giảm linh hoạt)** | Thẻ hợp lệ | Không đọc được biển (bùn che) | **Trung bình (Đơn nguồn RFID)** | **Xử lý dự phòng** | Kiểm tra trạng thái hoạt động của xe trong DB; nếu hợp lệ xử lý dự phòng và lưu cờ cảnh báo. |

Trình tự trao đổi thông điệp thời gian thực giữa các cảm biến hiện trường (Camera Imou, Đầu đọc RFID UHF), lớp xử lý biên (Edge AI & Hardware Bridge), Động cơ Dung hợp Laravel, CSDL Ví VETC và mạch USB Relay điều khiển Barie được mô hình hóa chi tiết trong Biểu đồ tuần tự sau:

![](docs/figures/fig_2_15_sequence_gate_fusion.png)

*Hình 2.14: Biểu đồ tuần tự (Sequence Diagram) luồng định danh phương tiện không dừng và dung hợp cảm biến đa nguồn.*

---

### 2.8. THIẾT KẾ PHÂN HỆ GIÁM SÁT THỜI GIAN THỰC VÀ THANH TOÁN ĐỘNG

#### 2.8.1. Thiết kế Giao diện Giám sát Cổng Trực tiếp (`gate-monitor`)
Giao diện điều hành trực tiếp được xây dựng bằng Laravel Blade kết hợp CSS Tailwind hiện đại và JavaScript bất đồng bộ:
* **Đồng hồ thời gian thực máy chủ (Server Clock Synchronization)**: Đồng bộ với mốc giờ máy chủ với độ chính xác mili-giây, cơ chế bù trễ (drift compensation) và bộ đếm bước nhảy 1 giây mượt mà độc lập với chu kỳ lấy dữ liệu sự kiện (polling 2000 ms).
* **Màn hình CCTV Snapshot kèm lớp phủ OSD thông minh**: Hiển thị ảnh chụp trực tiếp từ luồng camera với thông tin OSD chuyên nghiệp (Tên camera, độ phân giải 2K, tọa độ cổng, nhãn thời gian ISO). Khi phát hiện phương tiện, hệ thống tự động vẽ khung chữ nhật (Bounding Box) màu xanh lá nếu hợp lệ (`VERIFIED`), màu xanh dương nếu thanh toán (`CHECKOUT`), màu hổ phách nếu xe vãng lai (`CAMERA_ONLY`) và màu đỏ rực kèm chữ cảnh báo nếu phát hiện lệch thẻ (`MISMATCH`).
* **Bảng giám sát song song 2 làn (Dual-Lane Monitor)**: Hiển thị song song đồng thời trạng thái Làn Vào (Cổng 1 Vào) và Làn Ra (Cổng 1 Ra), chi tiết biển số xe, nhà xe, mã thẻ, số tiền cước và trạng thái barie trực quan.

![](docs/figures/fig_2_11_gate_monitor_osd.png)

*Hình 2.15: Thiết kế Giao diện Giám sát Cổng (Gate Monitor) và lớp phủ OSD minh họa kịch bản mô phỏng.*

#### 2.8.2. Động cơ tính phí lưu bến tự động (Dynamic Pricing Engine)
Được cài đặt trong lớp dịch vụ `TariffBillingService.php`, tự động tính toán thời gian lưu bến theo công thức:

$$\Delta T = t_{exit} - t_{entry} \quad (\text{phút}) \tag{2.2}$$

Hàm tính cước phí dịch vụ lưu bến lũy tiến:

$$\text{Fee}(\Delta T, \text{VehicleType}) = \begin{cases} 0 & \text{nếu } \Delta T \le 15 \\ C_{base}(\text{Type}) & \text{nếu } 15 < \Delta T \le 60 \\ C_{base}(\text{Type}) + \left\lceil \frac{\Delta T - 60}{60} \right\rceil \cdot C_{block}(\text{Type}) + C_{night} & \text{nếu } \Delta T > 60 \end{cases} \tag{2.3}$$

*Trong đó:*
* $\Delta T \le 15\text{ phút}$: Cước phí = 0 VNĐ (Miễn phí đón trả khách nhanh).
* $15 < \Delta T \le 60\text{ phút}$: Áp dụng mức cước block cơ bản $C_{base}$ theo chủng loại xe.
* $\Delta T > 60\text{ phút}$: Tính lũy tiến theo số giờ thực tế, tự động cộng thêm phí lưu đêm $C_{night}$ nếu phiên đỗ qua mốc 24:00.

#### 2.8.3. Tích hợp Cổng thanh toán VietQR Napas 247
Tại cổng ra, đối với các phương tiện phải trả phí bằng chuyển khoản, hệ thống gọi dịch vụ `VietQrGenerator` sinh mã QR theo chuẩn EMVCo:
```
https://img.vietqr.io/image/{BANK_ID}-{ACCOUNT_NO}-compact2.png?amount={FEE}&addInfo={PAY_BXH_PASSAGE_UUID}
```
Webhook tiếp nhận thông báo biến động số dư từ ngân hàng (`PaymentWebhookController`) kiểm tra xác thực chữ ký (`X-Webhook-Secret`), thực hiện cơ chế chống cộng trùng giao dịch (**Idempotency Check** theo `reference_code`), khóa bi quan bản ghi ví (**Pessimistic Locking** `lockForUpdate()`) để chống tranh chấp dữ liệu đồng thời, tự động cộng tiền Ví VETC hoặc cập nhật `payment_status = 'paid'` kèm lệnh mở chốt barie cổng ra:

![](docs/figures/fig_2_13_activity_vietqr_webhook.png)

*Hình 2.16: Sơ đồ hoạt động thanh toán VietQR Napas 247 và đối soát Banking IPN Webhook (Idempotency & Pessimistic Locking).*

![](docs/figures/fig_2_16_sequence_payment_ipn.png)

*Hình 2.17: Biểu đồ tuần tự (Sequence Diagram) sinh mã VietQR động và đối soát giao dịch ngân hàng tự động (IPN).*

---

### 2.9. TRIỂN KHAI KỸ THUẬT VÀ ĐẢM BẢO CHẤT LƯỢNG (TECHNICAL IMPLEMENTATION & QA)

#### 2.9.1. Thiết kế Bộ công cụ Giả lập Kiểm thử (Simulation Engine)
Để phục vụ quá trình phát triển và kiểm thử toàn diện ngay cả khi chưa hoàn tất lắp đặt phần cứng tại bến xe, hệ thống xây dựng bộ giả lập kiểm thử tích hợp trực tiếp trên trang điều hành (`simulateEvent`):
1. **Kịch bản 1: Xe FUTA hợp lệ (`futa_verified`)**: Giả lập xe khách Phương Trang `75B-012.34` mang thẻ RFID hợp lệ vào cổng; hệ thống kích hoạt dung hợp `VERIFIED`, gửi lệnh mở barie vào tự động.
2. **Kịch bản 2: Lệch thẻ gian lận (`mismatch`)**: Giả lập xe sedan `43A-567.89` nhưng gắn thẻ RFID của xe khách `75B-012.34`; hệ thống kích hoạt cảnh báo đỏ `MISMATCH`, khóa barie.
3. **Kịch bản 3: Xe vãng lai (`guest_camera_only`)**: Giả lập xe cá nhân `75A-123.45` không có thẻ RFID; hệ thống định danh qua camera, ghi nhận `CAMERA_ONLY`, mở barie cấp vé điện tử.
4. **Kịch bản 4: Xe ra bến thanh toán (`exit_checkout`)**: Giả lập xe `75B-012.34` ra cổng; hệ thống hạch toán tiền lưu bến 70.000 đ, kiểm tra ví trả trước hoặc thanh toán VietQR để nâng barie ra.

#### 2.9.2. Kết quả Kiểm thử Tự động hóa (Automated Testing Battery)
Hệ thống được kiểm soát chất lượng nghiêm ngặt thông qua bộ kiểm thử tự động hóa PHPUnit với **287 test cases (1.383 assertions)** trên toàn bộ nền tảng Laravel, kết hợp **54 test cases** trên ứng dụng di động Flutter:

| Phân hệ Kiểm thử | File mã nguồn Test | Phạm vi kiểm tra & Ràng buộc logic | Số lượng Ca kiểm thử | Tỷ lệ Đạt (Pass Rate) |
| :--- | :--- | :--- | :---: | :---: |
| **Sliding Window Unit Test** | `tests/Unit/SlidingWindowDeduplicationTest.php` | Khử trùng lặp bộ nhớ đệm, cập nhật đỉnh RSSI, cô lập 2 làn vào/ra | 4 tests | **100% PASSED** |
| **RFID API Feature Test** | `tests/Feature/RfidEventApiTest.php` | Xác thực token, chống bão đọc, xác định chiều đi, tính phí | 6 tests | **100% PASSED** |
| **Camera API Feature Test** | `tests/Feature/CameraEventApiTest.php` | Chuẩn hóa biển số, dung hợp 3 chế độ (`verified`, `mismatch`, `camera_only`) | 7 tests | **100% PASSED** |
| **Gate Monitor Feature Test** | `tests/Feature/GateMonitorTest.php` | Bảng điều khiển trực tiếp, clock ticker, 4 kịch bản giả lập, barie | 13 tests | **100% PASSED** |
| **VietQR & Banking IPN Test** | `tests/Feature/VietQrPaymentTest.php` & `BankingWebhookTest.php` | Sinh mã EMVCo CRC-16, Idempotency chống cộng trùng, Pessimistic Lock | 14 tests | **100% PASSED** |
| **Toàn bộ Nền tảng Backend** | **Laravel Test Suite (`php artisan test`)** | **Toàn bộ phân hệ cổng, VETC, Mobile API, Kiosk, hợp đồng, RBAC** | **287 tests (1.383 assertions)** | **100% PASSED** |

*Bảng 2.10: Kết quả kiểm thử tự động hóa toàn diện hệ thống.*

#### 2.9.3. Kế hoạch thí điểm thực tế 2 phân kỳ tại Bến xe Huế
Nhằm đảm bảo an toàn tuyệt đối cho luồng giao thông bến bãi và bám sát tiến độ đề cương, đề tài đề xuất lộ trình thí điểm 2 phân kỳ:
* **Phân kỳ 1 (Thí điểm Thẻ xe máy CBCNV)**: Cấp phát thẻ RFID UHF dán đầu xe máy cho 50 cán bộ công nhân viên Công ty CP Bến xe Huế. Mục tiêu: Đo kiểm độ bền của thẻ, độ nhạy đọc sóng qua cổng lối nội bộ và kiểm tra hoạt động của thuật toán khử đọc trùng trong điều kiện thời tiết mưa bão thực tế tại Huế.
* **Phân kỳ 2 (Mở rộng toàn diện Xe khách Liên tỉnh)**: Triển khai toàn bộ thiết bị tại Cổng số 1, cấp thẻ RFID cho các đơn vị vận tải đối tác chiến lược (Phương Trang FUTA, HTX Bến xe Huế), kích hoạt tính năng trừ ví tự động và thanh toán VietQR động cho xe vãng lai.

---

### 2.10. TÓM TẮT CHƯƠNG 2

Chương 2 đã hoàn thành toàn diện công tác phân tích, thiết kế và triển khai kiến trúc kỹ thuật cho Hệ thống Bến xe Thông minh tại Bến xe Huế:
1. **Phân tích chi tiết hiện trạng bến xe**: Nắm bắt luồng giao thông thực tế tại Cổng số 1 Bến xe phía Nam Huế, xây dựng đầy đủ các sơ đồ Use Case và sơ đồ hoạt động (Activity Diagrams) cho 2 chu trình cốt lõi: Check-in và Check-out.
2. **Thiết kế hình học và quang học tối ưu**: Tính toán góc đặt camera $18^\circ$, tiêu cự 3.6 mm và búp sóng ăng-ten phân cực tròn $70^\circ \times 70^\circ$ bảo đảm vùng quét chồng khớp $3.5\text{ m} \times 5.0\text{ m}$ trước barie.
3. **Xây dựng CSDL 7 bảng chuẩn hóa 3NF**: Đặc tả chi tiết các thực thể liên kết, thiết lập chỉ mục kép tối ưu hóa truy vấn dung hợp thời gian thực dưới 10 ms.
4. **Cài đặt 2 giải thuật then chốt**: Thuật toán khử đọc trùng RFID Sliding Window đạt độ phức tạp cố định $\mathcal{O}(1)$ và Động cơ Dung hợp Đa cảm biến (Multi-Sensor Fusion Engine) trong cửa sổ $\Delta t = 5.0\text{ s}$ với cơ chế suy giảm linh hoạt (Graceful Degradation).
5. **Hoàn thiện Pipeline Thị giác máy tính 3 tầng**: Kết hợp YOLOv8n, cân bằng sáng cục bộ CLAHE, nắn thẳng góc phối cảnh và PaddleOCR kèm ma trận sửa lỗi quang học độc quyền theo quy chuẩn Thông tư 24/2023/TT-BCA.
6. **Tích hợp nghiệp vụ doanh nghiệp hoàn chỉnh**: Phát triển thành công giao diện Giám sát Cổng Realtime (`gate-monitor`), bộ công cụ giả lập 4 kịch bản vận hành, động cơ tính cước tự động, ví Fleet Wallet và cổng thanh toán nhanh VietQR Napas 247.
7. **Đảm bảo chất lượng nghiêm ngặt**: Xác thực thông qua **287 ca kiểm thử tự động Backend (1.383 assertions) và 54 ca kiểm thử Mobile Flutter đạt tỷ lệ Passed tuyệt đối 100%**, tạo tiền đề vững chắc cho việc đánh giá số liệu thực nghiệm tại Chương 3.

---
