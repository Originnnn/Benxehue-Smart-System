# TÀI LIỆU GIẢI THÍCH MỤC ĐÍCH THIẾT BỊ & NĂNG LỰC CHỨC NĂNG
## HỆ THỐNG BẾN XE THÔNG MINH NHẬN DIỆN PHƯƠNG TIỆN TỰ ĐỘNG TẠI BẾN XE HUẾ

---

## I. MỤC ĐÍCH TÀI LIỆU

Tài liệu này được biên soạn nhằm giải thích một cách **trực quan, ngắn gọn, dễ hiểu** cho Ban Lãnh đạo nắm được bức tranh tổng thể về giải pháp công nghệ:
1. Để xây dựng một hệ thống bến xe thông minh nhận diện phương tiện tự động, **cần những thiết bị gì**?
2. **Mục đích của từng thiết bị là gì**, tại sao bắt buộc phải có thiết bị đó trong hệ thống?
3. Khi đưa thiết bị vào vận hành thì hệ thống **làm được những chức năng cụ thể nào** phục vụ công tác quản lý của bến xe?
4. **Tại sao lại cần kết hợp cả Camera AI và Thẻ chip RFID** (Bài toán bù trừ khuyết điểm và chống gian lận)?
5. **Cơ chế an toàn nào đảm bảo cần barie tuyệt đối không bao giờ va đập vào xe** khi xe đang lưu thông qua cổng?

---

## II. NGUYÊN LÝ HOẠT ĐỘNG CỐT LÕI (HÌNH DUNG ĐƠN GIẢN)

Hệ thống bến xe thông minh hoạt động tương tự như một **cơ thể người** phối hợp nhịp nhàng:

* **MẮT NHÌN (Camera IP chuyên dụng):** Quan sát xe đến cổng, chụp ảnh phương tiện và đọc biển số xe.
* **TAI NGHE / CẢM NHẬN TẦM XA (Đầu đọc RFID UHF):** Đón bắt tín hiệu từ tem chip dán trên kính lái từ cự ly 3m - 5m để định danh chính xác xe thuộc nhà xe nào.
* **BỘ NÃO XỬ LÝ (Phần mềm trên máy tính bốt bảo vệ):** Đối soát chéo: Biển số xe Camera đọc được có đúng là chiếc xe được cấp chiếc tem RFID đó hay không? Tính tiền cước đỗ xe và kiểm tra số dư ví.
* **CÁNH TAY HÀNH ĐỘNG (Mạch Relay kết nối Barie):** Tự động bấm nút mở cần barie cho xe qua khi mọi thông tin đều hợp lệ.

---

## III. CHI TIẾT CÁC THIẾT BỊ: MỤC ĐÍCH & CHỨC NĂNG MANG LẠI

### 1. CAMERA IP CHUYÊN DỤNG NGOÀI TRỜI (MẮT THẦN QUAN SÁT)

* **Thiết bị là gì?**  
  Là camera độ nét cao lắp tại làn Vào và làn Ra ở độ cao khoảng 2 mét, hướng chéo vào đầu xe trước barie. Đòi hỏi chuẩn chống nước ngoài trời (IP67), có đèn LED trợ sáng ban đêm và góc quét vừa đủ để bắt trọn biển số.

* **Mục đích của thiết bị:**  
  Thu nhận luồng hình ảnh thực tế của phương tiện khi tiến vào cổng bến để cung cấp đầu vào cho Trí tuệ nhân tạo (AI).

* **Chức năng hệ thống làm được khi có Camera:**
  - **Tự động nhận diện biển số xe (AI ALPR):** Thay vì bảo vệ phải nhìn bằng mắt rồi gõ tay hoặc ghi sổ, Camera AI tự động quét và dịch biển số ra dạng chữ/số trong 0.1 giây (nhận diện chính xác cả biển vàng xe kinh doanh vận tải và biển trắng).
  - **Phân loại phương tiện:** Nhận diện loại xe (xe khách 45 chỗ, 29 chỗ, 16 chỗ, xe tải, xe con) và màu sơn xe.
  - **Lưu trữ bằng chứng hình ảnh (Snapshot Audit):** Tự động chụp và lưu lại ảnh chụp đầu xe lúc vào bến và lúc ra bến kèm ngày giờ chính xác từng giây, giúp giải quyết 100% các trường hợp khiếu nại hoặc đối soát tài chính.
  - **Tự động tính thời gian đỗ & Sinh mã thanh toán VietQR:** Tự tính thời gian xe đã đỗ trong bến và tạo mã QR động hiển thị trên màn hình cho tài xế quét trả tiền cước chính xác.

* **Nếu không có thiết bị này:**  
  Hệ thống hoàn toàn "mù", không thể biết xe nào đang đứng trước cổng, bắt buộc con người phải nhập liệu thủ công.

---

### 2. ĐẦU ĐỌC THẺ TẦM XA RFID UHF & TEM CHIP DÁN KÍNH (CẢM BIẾN ĐỊNH DANH ĐIỆN TỬ)

* **Thiết bị là gì?**  
  - **Đầu đọc RFID UHF:** Là ăng-ten phát sóng vô tuyến tầm xa (3m – 5m) gắn tại cổng.  
  - **Tem chip RFID:** Là tem decal mỏng dán ở mặt trong kính chắn gió xe ô tô (tương tự như thẻ thu phí không dừng VETC/ePass ngoài quốc lộ).

* **Mục đích của thiết bị:**  
  Định danh điện tử phương tiện từ xa mà **hoàn toàn không phụ thuộc vào điều kiện ngoại cảnh** (ánh sáng, góc nghiêng hay độ sạch của biển số).

* **Chức năng hệ thống làm được khi có RFID:**
  - **Định danh xe tức thì khi đang lăn bánh:** Xe vừa tiến vào vùng phủ sóng cách cổng 3-5 mét là đầu đọc đã nhận diện được xe thuộc nhà xe nào (FUTA, Tân Quang Dũng...).
  - **Xuất bến không dừng (< 1.5 giây):** Tài xế không cần dừng xe, không cần hạ kính lái, xe lăn bánh qua cổng êm thuận.
  - **Tự động trừ ví điện tử Đội xe (Fleet Wallet):** Trừ thẳng tiền cước vào tài khoản trả trước của nhà xe đã ký hợp đồng với Bến xe Huế, tự động phát hành biên lai điện tử.

* **Nếu không có thiết bị này:**  
  Xe bắt buộc phải dừng lại trước vạch để camera quét biển số và chờ bảo vệ đối soát hoặc quét mã thanh toán, không thể đạt được tốc độ giải phóng xe "không dừng" tuyệt đối.

---

### 3. MẠCH ĐIỀU KHIỂN RELAY TỰ ĐỘNG (CƠ CẤU CHẤP HÀNH NÂNG BARIE)

* **Thiết bị là gì?**  
  Là một vi mạch nhỏ nối giữa máy tính bốt bảo vệ và tủ điều khiển của thanh barie hiện hữu tại bến.

* **Mục đích của thiết bị:**  
  Đóng vai trò như "ngón tay bấm nút tự động" thay cho nhân viên bảo vệ. Khi máy tính xác nhận xe hợp lệ, nó sẽ gửi lệnh đóng mạch điện để barie tự động nâng lên.

* **Chức năng hệ thống làm được khi có Mạch Relay:**
  - **Tự động nâng barie lên 90°:** Barie tự mở ngay khi đối soát thành công (xe dán thẻ hợp lệ hoặc xe vãng lai quét QR thành công).
  - **Tự động hạ barie an toàn:** Cần barie tự hạ xuống sau khi xe đã đi qua cổng an toàn.

* **Tính an toàn tuyệt đối (Fail-Safe):**  
  Mạch này đấu **song song** với nút bấm cơ và remote cầm tay của bảo vệ. Khi mất điện, mất mạng hoặc máy tính tắt, bảo vệ vẫn bấm nút cơ hoặc tay quay điều khiển barie bình thường, không gây gián đoạn bến xe.

---

### 4. MÁY TÍNH ĐIỀU HÀNH BỐT BẢO VỆ & MẠNG LAN NỘI BỘ (TRUNG TÂM XỬ LÝ)

* **Thiết bị là gì?**  
  Là máy tính để bàn (PC) đặt trong bốt bảo vệ kết nối với các thiết bị qua dây cáp mạng LAN.

* **Mục đích của thiết bị:**  
  Nơi cài đặt phần mềm quản lý, tiếp nhận hình ảnh từ Camera, tín hiệu từ Đầu đọc RFID và hiển thị giao diện cho bảo vệ theo dõi.

* **Chức năng hệ thống làm được:**
  - **Màn hình giám sát trực quan (Live Gate Dashboard):** Nhân viên bảo vệ không cần thao tác gì nhiều, chỉ cần nhìn màn hình để biết thông tin xe: Biển số, ảnh chụp xe, giờ vào, cước phí.
  - **Cảnh báo bất thường bằng chuông & đèn:** Khi có xe vi phạm hoặc sự cố, màn hình nhấp nháy cảnh báo đỏ để bảo vệ can thiệp.
  - **Báo cáo và xuất dữ liệu:** Thống kê lưu lượng xe trong ngày, khung giờ cao điểm và doanh thu cước lưu bến.

---

## IV. TẠI SAO PHẢI KẾT HỢP CẢ CAMERA VÀ RFID? (BÀI TOÁN BÙ TRỪ KHUYẾT ĐIỂM)

Một câu hỏi rất tự nhiên của Ban Lãnh đạo là: *"Tại sao không dùng một loại thôi cho đỡ phức tạp, hoặc chỉ dùng Camera, hoặc chỉ dùng Thẻ chip RFID?"*

Thực tế công nghệ cho thấy mỗi thiết bị đều có **điểm mạnh** và **điểm yếu cố hữu**:

| Công nghệ | Điểm mạnh | Điểm yếu khi dùng một mình |
| :--- | :--- | :--- |
| **Chỉ dùng Camera AI** | • Không cần dán thẻ lên xe.<br>• Nhận diện được cả xe lạ/xe vãng lai.<br>• Có ảnh chụp đối chứng trực quan. | • **Dễ bị ảnh hưởng bởi môi trường:** Khi trời mưa to, sương mù, ban đêm đèn pha rọi ngược, hoặc biển số xe bị bùn đất bám bẩn thì độ chính xác bị giảm.<br>• Xe phải đi chậm hoặc dừng lại trước vạch để camera bắt nét. |
| **Chỉ dùng Thẻ RFID** | • Đọc cực nhanh (< 0.05 giây).<br>• Không bị ảnh hưởng bởi thời tiết mưa gió hay biển số bẩn.<br>• Phù hợp với xe chạy tuyến cố định. | • **Nguy cơ gian lận:** Kẻ gian có thể bóc tem từ xe này dán sang xe khác để đi lậu vé (tráo thẻ).<br>• Không áp dụng được cho xe vãng lai (vì xe vãng lai chưa được dán tem).<br>• Không có bằng chứng hình ảnh đối soát. |

→ **Ý NGHĨA KHI DUNG HỢP CẢ HAI (GIẢI PHÁP CỦA HỆ THỐNG):**
* **Bù trừ hoàn hảo:** Khi trời mưa biển số mờ → Có sóng RFID định danh xe. Khi xe lạ không có tem → Có Camera AI nhận diện biển số.
* **Chống gian lận 100% (Phát hiện tráo thẻ):** Khi xe đến cổng, hệ thống kiểm tra chéo: Mã thẻ RFID đọc được là của xe A, nhưng Camera đọc biển số lại là xe B → Hệ thống lập tức nhận diện đây là hành vi tráo thẻ, khóa chặt cần barie và báo động cho bảo vệ xử lý.

---

## V. CƠ CHẾ AN TOÀN CHỐNG VA ĐẬP BARIE VÀO XE (ANTI-CRUSH SYSTEM)

Một trong những mối quan tâm lớn nhất của Ban Lãnh đạo là: **"Có trường hợp nào xe đang đi qua giữa cổng mà cần barie lại đóng xuống đập vào xe hay không?"**

**Câu trả lời:** **HOÀN TOÀN KHÔNG THỂ XẢY RA.**  
Hệ thống được thiết kế với **4 tầng an toàn độc lập**, bảo đảm cần barie tuyệt đối không bao giờ hạ xuống khi có phương tiện đang ở bên dưới:

1. **Tầng 1 - Cảm biến Vòng từ dưới mặt đường (Loop Detector - Khóa cứng phần cứng):**
   * Một cuộn dây cảm ứng điện từ được chôn dưới lòng đường ngay vùng hạ cần barie.
   * Khi thân xe (khối kim loại) còn đè lên vạch cảm ứng, mạch vòng từ sẽ kích hoạt chế độ **khóa cứng phần cứng** trên bo mạch barie.
   * Chừng nào xe chưa ra khỏi vạch, thì dù phần mềm có gửi lệnh đóng, hay bảo vệ có bấm nhầm nút đóng, trụ barie cũng **từ chối thực thi**.
2. **Tầng 2 - Cảm biến Quang học Hồng ngoại (Photocell Beam Sensor):**
   * Đôi mắt thần hồng ngoại chiếu tia ngang qua làn xe ngay dưới cần barie (độ cao 50cm – 70cm).
   * Nếu thân xe đang chắn tia, barie giữ nguyên trạng thái mở. Nếu cần đang hạ mà có vật cản cắt tia, cần barie **lập tức đảo chiều bật ngược lên 90° tức thì** trong vòng 0.2 giây.
3. **Tầng 3 - Cơ chế Tự đảo chiều của Mô-tơ (Auto-Rebound on Resistance):**
   * Mô-tơ của trụ barie tự động có cảm biến lực (mô-men xoắn). Nếu cần barie hạ xuống chạm nhẹ vào bất kỳ vật cản nào (chỉ cần lực cản 2 - 3 kg), mô-tơ tự động ngắt và nảy ngược cần lên ngay lập tức.
   * Cạnh dưới của cần barie được bọc **dải cao su xốp giảm chấn**, bảo đảm không gây trầy xước bề mặt xe.
4. **Tầng 4 - Logic Phần mềm & Quyền can thiệp của Bảo vệ (Human Override):**
   * Phần mềm chỉ ra lệnh MỞ khi xác thực hợp lệ, **hoàn toàn không can thiệp lệnh ĐÓNG bừa bãi**. Lệnh đóng do chính bo mạch an toàn của barie tự quyết định sau khi các cảm biến xác nhận xe đã thoát làn hoàn toàn.
   * Nhân viên bảo vệ tại bốt luôn có nút bấm khẩn cấp để giữ mở cưỡng bức nếu có sự cố ùn ứ hoặc xe chết máy giữa cổng.

---

## VI. BẢNG TỔNG HỢP: THIẾT BỊ TƯƠNG ỨNG VỚI NĂNG LỰC NGHIỆP VỤ CỦA BẾN XE

| Tên thiết bị | Vai trò kỹ thuật trong hệ thống | Năng lực nghiệp vụ trực tiếp cho Bến xe |
| :--- | :--- | :--- |
| **01. Camera IP chuyên dụng** | Mắt thần quan sát, cung cấp hình ảnh cho AI | • Tự động đọc biển số xe ra/vào bến.<br>• Chụp ảnh lưu trữ bằng chứng đối soát.<br>• Tự động tính thời gian đỗ xe.<br>• Sinh mã VietQR động để thu cước vào tài khoản bến xe. |
| **02. Đầu đọc RFID UHF & Tem chip** | Định danh phương tiện từ xa bằng sóng vô tuyến | • Nhận diện xe thân thiết từ xa (3 - 5 mét).<br>• Hỗ trợ luồng xe xuất bến không dừng.<br>• Tự động trừ cước vào Ví Đội xe (Fleet Wallet). |
| **03. Sự kết hợp giữa Camera và RFID** | Động cơ dung hợp đa cảm biến (Multi-sensor Fusion) | • Chống gian lận tráo đổi tem chip giữa các xe.<br>• Hoạt động ổn định bất kể thời tiết mưa bão, sương mù hay ban đêm. |
| **04. Mạch Relay điều khiển** | Cơ cấu chấp hành nâng hạ cần barie tự động | • Tự động mở cần barie khi phần mềm xác nhận xe hợp lệ.<br>• Giữ nguyên an toàn nút bấm cơ thủ công cho bảo vệ. |
| **05. Cảm biến Vòng từ & Mắt thần quang** | Hệ thống bảo vệ an toàn chống va chạm | • Tuyệt đối không để cần barie hạ đè vào phương tiện đang qua cổng.<br>• Tự động đảo chiều cần barie khi gặp vật cản. |
| **06. Phần mềm & Máy tính bốt** | Trung tâm điều khiển và giám sát | • Màn hình giám sát bốt bảo vệ trực quan thời gian thực.<br>• Báo cáo doanh thu, phân tích lưu lượng xe cao điểm.<br>• Xuất hóa đơn điện tử và dữ liệu thống kê. |
