# KẾ HOẠCH VÀ BÁO CÁO TIẾN ĐỘ THỰC HIỆN ĐỒ ÁN TỐT NGHIỆP
## HỆ THỐNG BẾN XE THÔNG MINH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ

* **Cơ quan đào tạo:** Khoa Khoa học máy tính, Trường ĐH CNTT&TT Việt - Hàn (VKU) – Đại học Đà Nẵng
* **Đơn vị phối hợp thực tế:** Công ty Cổ phần Bến xe Huế
* **Sinh viên thực hiện:** Võ Văn Hưng (Mã sinh viên: **22IT126** — Lớp: **22SE1**)
* **Giảng viên hướng dẫn khoa học:** ThS. Phạm Tuấn Anh (Trường ĐH CNTT&TT Việt - Hàn)
* **Đồng hướng dẫn doanh nghiệp:** TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty CP Bến xe Huế)
* **Tên đề tài:** Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế

---

# PHẦN I: BÁO CÁO TIẾN ĐỘ THỰC HIỆN ĐỒ ÁN — TUẦN 5
*(Giai đoạn từ ngày 29/10/2026 đến ngày 04/11/2026)*

### 1. MỤC TIÊU CÔNG VIỆC TRONG TUẦN
1. Hoàn thiện toàn diện cấu trúc học thuật và nội dung bản nháp Chương 1 và Chương 2 của Luận văn tốt nghiệp theo đúng khung hướng dẫn chuẩn của Khoa Khoa học máy tính (VKU).
2. Chuẩn hóa và phân tích sâu các kỹ thuật xử lý trí tuệ nhân tạo trong module huấn luyện: YOLOv8 phát hiện biển số, tiền xử lý cân bằng sáng thích nghi (CLAHE), và ma trận sửa lỗi OCR Rule-based theo Thông tư 24/2023/TT-BCA.
3. Làm việc và tiếp thu ý kiến chỉ đạo của TS. Phạm Trung Đức (Bến xe Huế) về việc thiết lập lộ trình lắp đặt camera thực tế và giải quyết bài toán thu phí tự động không dừng cho xe xuất bến.
4. Triển khai hoàn thiện Phân hệ Ví Đội xe (Fleet Wallet - Chuẩn hóa VETC) phục vụ tự động trừ cước và nâng barie không dừng trong vòng < 1.5 giây.
5. Mở rộng bộ kiểm thử tự động (Automated Test Suite) bảo đảm tính ổn định, toàn vẹn dữ liệu tài chính và an toàn hệ thống.

---

### 2. KẾT QUẢ CÔNG VIỆC CHI TIẾT ĐÃ ĐẠT ĐƯỢC

#### 2.1. Tiến độ biên soạn Luận văn tốt nghiệp (Chuẩn học thuật VKU)
* **Hoàn thiện bản nháp Chương 1: Cơ sở lý thuyết và Tổng quan đề tài**:
  - Phân tích bối cảnh chuyển đổi số ngành giao thông vận tải và thực trạng hạ tầng quản lý phương tiện tại Bến xe phía Nam – Huế.
  - Trình bày toàn diện nguyên lý truyền sóng RFID UHF băng tần 860 – 960 MHz, tiêu chuẩn ISO/IEC 18000-6C, cấu trúc thẻ EPC Class 1 Gen 2 và cơ chế điều chế tán xạ ngược (Backscatter Modulation).
  - Trình bày cơ sở lý thuyết Thị giác máy tính ALPR/ANPR: Kiến trúc mạng YOLO (You Only Look Once), MobileNetV3 và PaddleOCR.
  - Phân tích cơ chế thu phí tự động không dừng ETC tại Việt Nam theo chuẩn VETC/ePass.
* **Hoàn thiện bản nháp Chương 2: Thiết kế hệ thống bến xe thông minh**:
  - Xây dựng sơ đồ kiến trúc phân tầng hệ thống (Perception Layer → Edge / Gateway → Business Engine → Cloud & Dashboard).
  - Thiết kế sơ đồ bố trí thiết bị hiện trường cho 2 làn độc lập tại Cổng số 1 (Làn Vào và Làn Ra), tối ưu góc quét camera 15° – 20° tránh lóa đèn pha.
  - Chuẩn hóa mô hình cơ sở dữ liệu quan hệ (ERD) gồm 9 thực thể chặt chẽ: phương tiện, thẻ RFID, thiết bị đọc, camera, lượt xe ra vào, biểu phí, ví đội xe và lịch sử biến động số dư.
  - Thiết kế lưu đồ giải thuật động cơ dung hợp đa cảm biến (Multi-Sensor Fusion Engine) và giải thuật khử đọc trùng lặp (Sliding Window Deduplication 10 giây).

#### 2.2. Phân tích & Tinh chỉnh Kỹ thuật Mô hình AI (YOLO & OCR)
* **Xây dựng và chuẩn hóa Dataset**: Bộ dữ liệu thực tế gồm 514 ảnh xe chụp tại Việt Nam (358 train, 103 val, 53 test độc lập), gán nhãn chuẩn hóa tọa độ hộp bao (Bounding Box).
* **Các tinh chỉnh cốt lõi trong quy trình huấn luyện**:
  - *Tối ưu hóa mô hình YOLO*: Sử dụng cấu trúc gọn nhẹ YOLOv8n (`imgsz=640`), cơ chế Anchor-free giúp bắt trọn biển số dài và biển số vuông ở các cự ly từ 3m đến 6m.
  - *Bộ tiền xử lý cân bằng sáng CLAHE*: Tự động cân bằng lược đồ độ sáng cục bộ, xử lý triệt để hiện tượng cháy sáng do đèn pha ban đêm và bóng đổ gầm xe vào buổi trưa tại Huế.
  - *Ma trận sửa lỗi quang học OCR Rule-based theo Thông tư 24/2023/TT-BCA*: Áp dụng quy tắc vị trí ký tự để tự động hoán đổi các cặp ký tự dễ nhầm lẫn:
    + Vị trí chữ cái (Series): Tự động sửa số `8` thành `B`, số `0` thành `D`.
    + Vị trí chữ số: Tự động sửa chữ cái `S` thành `5`, `Z` thành `2`, `B` thành `8`.
* **Kết quả thực nghiệm**:
  - Độ chính xác (Precision): **100.0%**.
  - Độ thu hồi (Recall): **98.2%**.
  - Chỉ số mAP@0.5: **98.5%**.
  - Thời gian suy luận: **~70 ms/khung hình trên CPU thông thường** (đáp ứng trơn tru 14 – 15 FPS thời gian thực).

#### 2.3. Triển khai Hệ thống Ví Đội xe Tự động Không dừng (Chuẩn hóa VETC)
Theo chỉ đạo của TS. Phạm Trung Đức về phương án trừ tiền tự động vào ví như trạm thu phí để xe không phải dừng tại cổng ra, sinh viên đã hiện thực hóa thành công **Phương án A (Hệ thống Ví Đội xe - Fleet Wallet)**:
1. **Quản lý CSDL Tài chính an toàn**:
   - Bảng `fleet_wallets`: Quản lý tài khoản ví trả trước của từng nhà xe liên kết (`wallet_code`, `balance`, `min_threshold`).
   - Bảng `wallet_transactions`: Lưu vết đối soát tài chính (`transaction_code`, `amount`, `balance_before`, `balance_after`, `passage_id`).
   - Cơ chế bảo vệ: Sử dụng **Khóa bi quan (`lockForUpdate()`)** trong Transaction nhằm loại trừ triệt để hiện tượng xung đột số dư (Race Condition) khi nhiều xe của cùng một nhà xe xuất bến cùng lúc.
2. **Quy trình Xuất bến Tự động Không dừng**:
   - Khi xe khách (Phương Trang, Tân Quang Dũng...) đến Cổng Ra, hệ thống nhận diện biển số và thẻ RFID, đối soát thời gian đỗ và tự động trừ tiền vào ví đội xe.
   - Cần Barie Cổng Ra được kích hoạt nâng lên góc 90° tức thì trong thời gian **< 1.5 giây**, không yêu cầu tài xế dừng xe trả tiền mặt.
   - Trên màn hình điều hành bốt bảo vệ xuất hiện Banner xanh nổi bật thông báo: *"THANH TOÁN TỰ ĐỘNG KHÔNG DỪNG VETC - Đã trừ ví FUTA Bus Lines: -70.000 đ | Số dư sau trừ: 2.430.000 đ"*.
3. **Phát hành Hóa đơn điện tử (E-Receipt)**:
   - Hệ thống tự động sinh phiếu thu điện tử có đầy đủ mã hóa đơn (`HD-VETC-2026-XXXX`), mã tra cứu bí mật, thông tin doanh nghiệp Bến xe Huế, số tiền bằng chữ và mã giao dịch VETC, sẵn sàng in ấn đối soát theo Nghị định 123/2020/NĐ-CP.
4. **Cơ chế dự phòng linh hoạt (Fallback VietQR)**:
   - Đối với xe vãng lai hoặc xe chưa có ví, barie giữ đóng an toàn, hệ thống tự động tạo mã VietQR Napas 247 động đúng số tiền cước để tài xế quét nhanh qua ứng dụng ngân hàng.
5. **Nâng cấp Bảng Điều khiển Mô phỏng (5 Kịch bản hiện trường)**:
   - Kịch bản 1: *Xe FUTA Vào Bến (VERIFIED - Khớp thẻ và Camera)*.
   - Kịch bản 2: *Cảnh Báo Tráo Thẻ (MISMATCH - Khóa barie khẩn cấp)*.
   - Kịch bản 3: *Xe Vãng Lai Vào (CAMERA ONLY - Nhận diện biển số không thẻ)*.
   - Kịch bản 4: *Xe FUTA Ra Bến (Trừ ví VETC & Mở Barie không dừng)*.
   - Kịch bản 5: *Xe Vãng Lai Ra Bến (Tạo mã VietQR động & Giữ barie)*.

#### 2.4. Kết quả Kiểm thử Tự động (Testing Verification)
Toàn bộ hệ thống phần mềm đã được kiểm tra nghiêm ngặt thông qua bộ kiểm thử tự động của Laravel (PHPUnit):
* **Số lượng bài kiểm thử**: **207 bài kiểm thử (100% Passed)**.
* **Số lượng khẳng định đúng (Assertions)**: **1.011 assertions**.
* **Thời gian thực thi**: 84.70 giây.
* **Nội dung kiểm tra**: Đảm bảo bao phủ toàn bộ luồng đăng nhập, phân quyền, API cảm biến RFID/Camera, Webhook VietQR, logic trừ tiền ví đội xe và giao diện giám sát bốt bảo vệ.

---

### 3. ĐÁNH GIÁ TIẾN ĐỘ & KHỐI LƯỢNG CÔNG VIỆC
* **Đánh giá chung:** Đạt **100% khối lượng công việc** cam kết cho Tuần 5.
* **Tính sẵn sàng của phần mềm:** Phần mềm trên máy chủ thử nghiệm đã hoàn chỉnh 100% các tính năng nghiệp vụ, sẵn sàng thu nhận luồng dữ liệu camera thực địa từ bến xe.

---

### 4. KẾ HOẠCH CÔNG VIỆC TUẦN TIẾP THEO (TUẦN 6)
*(Giai đoạn từ ngày 05/11/2026 đến ngày 11/11/2026)*

1. **Báo cáo và xin ý kiến Thầy hướng dẫn khoa học (ThS. Phạm Tuấn Anh)**:
   - Trình Thầy duyệt nội dung bản nháp Chương 1 và Chương 2 của Luận văn tốt nghiệp.
   - Báo cáo số liệu thực nghiệm huấn luyện mô hình YOLOv8 và kiến trúc dung hợp cảm biến.
2. **Triển khai hiện trường tại Bến xe Huế cùng TS. Phạm Trung Đức**:
   - Hoàn tất mua sắm và lắp đặt 02 camera 2K Imou Bullet 2E tại 2 làn Cổng số 1.
   - Kéo cáp mạng LAN chuyên dụng ngoài trời kết nối vào Switch tại bốt bảo vệ.
   - Cấu hình IP tĩnh, kích hoạt luồng truyền trực tiếp RTSP (Port 554) về máy chủ.
3. **Thu thập dữ liệu thực tế tại cổng bến**:
   - Ghi lại các video xe khách ra vào thực tế tại cổng bến xe trong các điều kiện thời tiết (nắng, mưa, sương mù, ban đêm).
   - Kiểm tra độ ổn định đường truyền mạng và độ sắc nét của hình ảnh biển số xe.
4. **Bắt đầu soạn thảo khung Chương 3**:
   - Xây dựng đề cương chi tiết Chương 3: Hiện thực hóa hệ thống và Đánh giá kết quả thực nghiệm tại Bến xe Huế.

---

# PHẦN II: KẾ HOẠCH TRIỂN KHAI THỰC ĐỊA TẠI BẾN XE HUẾ
*(Đã thống nhất giữa Bến xe Huế và Sinh viên thực hiện)*

### 1. ĐỀ XUẤT THIẾT BỊ CAMERA TẠI CỔNG BẾN XE

Trang bị 02 camera ngoài trời lắp đặt tại Cổng số 1 (01 camera Làn Vào, 01 camera Làn Ra):

| Thiết bị / Model | Thông số kỹ thuật | Đơn giá tham khảo | Mục đích & Đánh giá kỹ thuật |
| :--- | :--- | :---: | :--- |
| **Imou Bullet 2E (IPC-F42FP)** | • Độ phân giải: **4.0 MP (2K QHD)**<br>• Tiêu cự: **3.6mm** (Góc nhìn ~89°)<br>• Chuẩn ngoài trời: **IP67**<br>• Đèn trợ sáng ban đêm: **Full Color (2 LED Spotlight)**<br>• Kết nối: **Cổng LAN RJ45** kéo dây trực tiếp<br>• Giao thức: **RTSP (cổng 554) / ONVIF** | ~850.000 đ / chiếc *(Khuyên dùng)* | • Gom góc tối ưu ở cự ly 3m – 6m trước barie, biển số đạt ≥ 45 px.<br>• Phân biệt rõ biển vàng kinh doanh và biển trắng cá nhân vào ban đêm.<br>• Không phát sinh phí thuê bao đám mây (Cloud) hàng tháng. |
| **Vật tư phụ trợ** | Hộp kỹ thuật chống nước, ống ruột gà, 40m cáp mạng Cat6 outdoor, Switch mạng 4 cổng. | ~450.000 đ | Đảm bảo an toàn điện và tín hiệu ổn định dưới thời tiết mưa gió tại Huế. |

* **Vị trí & Quy cách lắp đặt:** Gắn cố định trên trụ cổng/mái che bốt bảo vệ ở độ cao 1.8m – 2.2m. Hướng camera nghiêng chéo 15° – 20° đón đầu xe, tránh bị đèn pha rọi trực diện 180°.

---

### 2. CƠ CHẾ THANH TOÁN TỰ ĐỘNG KHÔNG DỪNG (ĐỊNH HƯỚNG VETC)

1. **Khấu trừ tự động qua Ví Đội xe (Fleet Wallet - Chuẩn hóa mô hình VETC):**
   * Doanh nghiệp vận tải (Phương Trang, Tân Quang Dũng, HTX Huế...) có tài khoản số dư liên kết với danh sách xe và thẻ RFID.
   * Khi xe qua cổng ra, hệ thống tự động nhận diện biển số/thẻ, đối soát thời gian đỗ, trừ tiền cước trực tiếp vào ví và nâng barie trong vòng **1.5 giây**. Xe lưu thông thông suốt, tài xế không phải dừng xe.
2. **Sẵn sàng cổng tích hợp API chuẩn VETC:**
   * Thiết kế sẵn cổng kết nối mở (Open API Gateway) theo đặc tả kết nối của VETC/ePass. Khi Công ty CP Bến xe Huế ký thỏa thuận đối soát thương mại với VETC, hệ thống sẵn sàng đồng bộ trực tiếp.
3. **Thanh toán nhanh VietQR cho xe vãng lai:**
   * Đối với xe con cá nhân hoặc xe ngoài bến chưa có tài khoản trả trước: Màn hình cổng ra tự động hiển thị mã VietQR động theo đúng số tiền cước thực tế để tài xế quét nhanh không tiền mặt.

---

### 3. LỘ TRÌNH THỜI GIAN THỰC HIỆN CHI TIẾT (01/11/2026 – 15/12/2026)

| Bước | Thời gian thực hiện | Nội dung công việc chi tiết | Sản phẩm / Kết quả bàn giao |
| :---: | :---: | :--- | :--- |
| **BƯỚC 1** | **01/11 – 10/11/2026** | • Mua sắm 02 camera Imou 2K (3.6mm) và vật tư cáp mạng ngoài trời.<br>• Thi công gắn cố định camera tại 2 làn Cổng số 1, kéo dây mạng LAN vào bốt bảo vệ.<br>• Cấu hình IP tĩnh, kích hoạt luồng RTSP (cổng 554).<br>• Thu thập luồng video xe thực tế qua cổng (ban ngày, ban đêm có đèn rọi, trời mưa). | • 02 camera vận hành ổn định tại hiện trường.<br>• Tập dữ liệu video thực tế tại Bến xe Huế (200 – 300 lượt xe). |
| **BƯỚC 2** | **11/11 – 20/11/2026** | • Trích xuất khung hình từ video bến xe và gán nhãn dữ liệu chuẩn.<br>• Huấn luyện, tinh chỉnh mô hình YOLOv8n và PaddleOCR với ma trận sửa lỗi quang học theo Thông tư 24/2023/TT-BCA.<br>• Đo đạc độ chính xác offline trên video cổng bến (độ chính xác ≥ 95%, thời gian xử lý 50 – 70ms trên CPU). | • File trọng số mô hình đã tinh chỉnh (`best_base.pt`).<br>• Báo cáo kiểm định độ chính xác trên dữ liệu thực tế bến xe. |
| **BƯỚC 3** | **21/11 – 25/11/2026** | • Báo cáo kết quả thử nghiệm kênh camera tại hiện trường cho Ban Giám đốc Bến xe và Giảng viên hướng dẫn.<br>• **Mốc chốt phương án RFID (Hạn chót 22/11/2026):**<br>&nbsp;&nbsp;+ *Phương án 1 (Có thiết bị):* Công ty lắp đặt đầu đọc RFID UHF → Đo đạc thực tế cả 2 kênh.<br>&nbsp;&nbsp;+ *Phương án 2 (Chưa kịp thiết bị):* Kích hoạt bộ mô phỏng RFID phòng Lab; kênh Camera và web `benxehue.cloud` tiếp tục chạy dữ liệu thực tế bến xe để đảm bảo tiến độ. | • Biên bản thống nhất phương án thử nghiệm RFID giữa Bến xe và Sinh viên. |
| **BƯỚC 4** | **26/11 – 05/12/2026** | • Tích hợp luồng dữ liệu Camera và RFID vào máy chủ `benxehue.cloud`.<br>• Kích hoạt động cơ dung hợp đa cảm biến (cửa sổ thời gian 5 giây), tự động phát hiện cảnh báo lệch thẻ (`mismatch`).<br>• Tích hợp tính năng trừ cước tự động vào Ví Đội xe không dừng và sinh mã VietQR động.<br>• Kết nối màn hình giám sát cổng thời gian thực (`gate-monitor`). | • Hệ thống phần mềm hoàn chỉnh chạy thử nghiệm trên máy chủ bến xe. |
| **BƯỚC 5** | **06/12 – 15/12/2026** | • Thử nghiệm thực địa với các đoàn xe khách qua cổng bến.<br>• Đo đạc tốc độ thông xe (thời gian xử lý nâng barie < 1.5 giây) và so sánh hiệu quả với quy trình ghi vé thủ công.<br>• Tổng hợp số liệu thực nghiệm đưa vào Chương 3 của Luận văn.<br>• **Xin xác nhận và đánh giá nghiệm thu từ Công ty CP Bến xe Huế** (trước ngày 15/12/2026). | • Bảng số liệu thực nghiệm hoàn chỉnh.<br>• Phiếu nhận xét, đánh giá hiệu quả sử dụng có ký tên và đóng dấu mộc đỏ của Công ty. |
