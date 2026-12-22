# CHƯƠNG 1: TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT
## (INTRODUCTION AND THEORETICAL BACKGROUND)

> **Ghi chú phạm vi bằng chứng (cập nhật 22/12/2026):** Đồ án là **nguyên mẫu nghiên cứu** đã kiểm thử phần mềm tự động trên 4 phân hệ (1.278/1.278 PASS), thực nghiệm video thực địa và nghiệm thu đầu đọc RFID trên bàn; **chưa lắp đặt cố định 24/7 lên trụ cổng và chưa nghiệm thu vận hành thương mại**. Các chỉ tiêu 99.9%/100%/≥98% trong chương là **mục tiêu thiết kế**, không phải kết quả đã nghiệm thu. Số đo AI hiện có: `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt mAP@0.5 **93.50%** / Recall **93.62%** trên holdout đêm 47 ảnh/17 xe; trung bình 3 seed **87.80% ± 6.65** (`docs/AI_SERVICE_EVAL.md`). Đối chiếu định hướng doanh nghiệp: xem mục 3.7.

---

### 1.1. BỐI CẢNH VÀ VẤN ĐỀ NGHIÊN CỨU TẠI BẾN XE HUẾ

#### 1.1.1. Thực trạng hạ tầng và luồng vận hành phương tiện tại Bến xe khách phía Nam TP. Huế
Công ty Cổ phần Bến xe Huế hiện đang quản lý và khai thác các bến xe trọng điểm trên địa bàn TP. Huế theo Quy chuẩn kỹ thuật quốc gia về Bến xe khách `QCVN 45:2012/BGTVT` [7] và Quy chế quản lý, vận hành nội bộ của doanh nghiệp [10]. Trong đó, Bến xe khách phía Nam (tọa lạc tại số 57 đường An Dương Vương và mở rộng tiếp giáp đường Hoàng Quốc Việt, phường An Đông, TP. Huế) là đầu mối giao thông huyết mạch. Bến tiếp nhận và điều độ hàng trăm lượt phương tiện vận tải hành khách liên tỉnh (các tuyến cố định đi Đà Nẵng, Quảng Trị, Hà Nội, TP. Hồ Chí Minh,... của các hãng xe lớn như Phương Trang - FUTA Bus Lines, Camel Travel, The Sinh Tourist), xe hợp đồng du lịch, xe buýt nội tỉnh và hàng ngàn lượt phương tiện cá nhân của hành khách mỗi ngày.

Theo số liệu khảo sát hiện trường, bến tiếp nhận trung bình từ 350 đến 500 lượt phương tiện xe khách xuất nhập bến mỗi ngày. Tuy nhiên, việc tổ chức kiểm soát phương tiện qua cổng tại bến xe vẫn chịu sự chi phối lớn từ các thao tác thủ công:
1. **Dừng xe cơ học tại cổng**: Mọi phương tiện khi vào hoặc ra khỏi bến đều phải dừng hẳn trước barie để nhân viên trực chốt phát/thu thẻ từ tầm ngắn (hoặc ghi vé giấy), đối chiếu lệnh điều động và ghi nhận biển số bằng mắt thường. Quá trình dừng xe, hạ kính và thao tác thủ công kéo dài từ 25 đến 40 giây cho mỗi lượt phương tiện.
2. **Ùn tắc cục bộ giờ cao điểm**: Vào các khung giờ xuất bến tập trung (sáng sớm từ 05:00 – 08:00 và chiều tối từ 17:00 – 20:00), lưu lượng xe khách cỡ lớn (giường nằm 40 – 45 chỗ) dồn ứ tại cổng số 1 gây tắc nghẽn luồng lưu thông nội bộ, ảnh hưởng trực tiếp đến an toàn giao thông trên trục đường An Dương Vương.
3. **Rủi ro thất thoát doanh thu**: Việc tính toán thời gian phương tiện lưu bến (để tính giá dịch vụ đậu đỗ, lưu đêm) phụ thuộc vào đối soát biên lai giấy, dễ xảy ra sai sót, tiêu cực hoặc bỏ sót các phương tiện lưu bến quá giờ quy định.
4. **Thiếu hụt dữ liệu điều hành thời gian thực**: Ban Điều hành không nắm bắt được chính xác tức thời số lượng xe hiện diện trong bãi đỗ, công suất bãi còn trống hay tình trạng các phương tiện có vi phạm nội quy bến bãi hay không.

#### 1.1.2. Hiện trạng hệ thống quản lý tập trung (`benxehue.cloud`) và các hạn chế cần nâng cấp
Trong quá trình khảo sát và phát triển nền tảng số cho Công ty Cổ phần Bến xe Huế, phân hệ phần mềm quản lý điều hành bến xe và cho thuê mặt bằng Kiosk (định danh tên miền thử nghiệm `benxehue.cloud` — hiện đang ở trạng thái bản chạy thử trên môi trường cục bộ / DNS Cloudflare, **chưa go-live Cloudflare Tunnel vận hành thực tế**) đã được xây dựng làm nền tảng tiền đề (baseline platform). Phân hệ cơ sở này giải quyết các bài toán nghiệp vụ hành chính:
* Quản lý danh mục mặt bằng, ki-ốt cho thuê và hợp đồng dịch vụ bến bãi.
* Theo dõi và lập biên bản vi phạm nội quy của các đơn vị vận tải.
* Tích hợp cổng thanh toán trực tuyến qua mã VietQR tĩnh/động cho các khoản phí mặt bằng định kỳ.
* Phân quyền người dùng và bảng điều khiển (Dashboard) quản trị doanh nghiệp.

Tuy nhiên, hệ thống cơ sở tồn tại **"khoảng trống công nghệ vật lý"** mang tính cốt lõi:
* Chưa có phân hệ kết nối tầng Internet vạn vật (IoT Layer) để thu thập dữ liệu vào/ra tự động tại cổng.
* Chưa có cơ chế định danh phương tiện không dừng theo thời gian thực (Real-time Non-stop Identification).
* Chưa có sự liên kết tự động giữa hành vi xe lăn bánh qua cổng với biến động số dư tài khoản của nhà xe (Fleet Wallet) và phí dịch vụ xe ra vào bến (đã gồm VAT).

Do đó, việc nghiên cứu bổ sung lớp công nghệ thông minh (kết hợp sóng vô tuyến RFID và Thị giác máy tính) vào nền tảng `benxehue.cloud` sẵn có là một giải pháp mang tính kế thừa, tối ưu hóa chi phí đầu tư và có tính ứng dụng thực tiễn cao nhất.

#### 1.1.3. Bài toán kiểm soát không dừng tại cổng và yêu cầu kỹ thuật
Để chuyển đổi từ cổng kiểm soát dừng truyền thống sang mô hình kiểm soát không dừng (Non-stop Gate Control), hệ thống phải đáp ứng đồng thời các tiêu chí kỹ thuật khắt khe:
* **Tốc độ thông xe (Throughput & Latency)**: Xe lưu thông qua cổng với vận tốc từ 10 - 20 km/h, thời gian từ lúc cảm biến nhận tín hiệu đến khi hoàn tất quyết định nâng cần barie không được vượt quá 1.5 - 2.0 giây.
* **Tính toàn vẹn và chống gian lận (Anti-fraud & Integrity)**: Ngăn chặn triệt để tình trạng tráo thẻ RFID giữa các xe, dùng biển số giả hoặc mượn danh nghĩa xe ưu đãi nội bộ để trốn phí bến bãi.
* **Khả năng thích ứng đa đối tượng (Heterogeneous Traffic)**: Xử lý đồng thời cả hai nhóm phương tiện:
  * *Xe đăng ký cố định (Fleet vehicles)*: Có gắn thẻ RFID định danh, liên kết ví điện tử trả trước, cho phép lưu thông tự động không dừng hoàn toàn.
* *Xe vãng lai (Guest vehicles)*: Không có thẻ RFID, bắt buộc định danh qua camera thị giác, tự động phát sinh phiên ra vào và hỗ trợ thanh toán không tiền mặt tức thời (VietQR Napas 247).

#### 1.1.4. Mục tiêu, nhiệm vụ và phạm vi nghiên cứu của đề tài
Căn cứ Đề cương chi tiết đã được Hội đồng Khoa Khoa học máy tính - Trường ĐH CNTT&TT Việt - Hàn và Ban Giám đốc Công ty Cổ phần Bến xe Huế phê duyệt, đề tài xác định rõ:
* **Mục tiêu tổng quát**: Thiết kế, xây dựng và thử nghiệm hệ thống nhận diện phương tiện không dừng thông minh kết hợp hai kênh độc lập là sóng vô tuyến UHF RFID và thị giác máy tính ALPR cho Bến xe Huế, tích hợp trực tiếp vào hệ sinh thái quản lý điều hành `benxehue.cloud`.
* **Mục tiêu cụ thể**:
  1. Phân tích luồng vận hành và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe phía Nam Huế.
  2. Xây dựng phân hệ thu nhận RFID với thuật toán lọc khử đọc trùng trong thời gian $\mathcal{O}(1)$.
  3. Xây dựng pipeline thị giác máy tính nhận dạng biển số (ALPR), phân loại loại xe và nhận diện màu sơn với độ chính xác trên 90%.
  4. Thiết kế động cơ dung hợp hai kênh (Multi-Sensor Fusion Engine) theo cửa sổ thời gian đồng bộ, phát hiện các hành vi tráo thẻ hoặc lệch biển số trong phạm vi cửa sổ dung hợp (kiểm chứng bằng kiểm thử phần mềm theo kịch bản; chưa nghiệm thu thực địa).
  5. Tự động hóa tính phí dịch vụ xe ra vào bến (đã gồm VAT), trừ ví Fleet Wallet và hỗ trợ thanh toán VietQR động cho xe vãng lai.
  6. Xây dựng giao diện giám sát thời gian thực (`gate-monitor`) có lớp phủ OSD trực quan.
* **Phạm vi nghiên cứu**:
  * *Địa điểm thực nghiệm*: Cổng kiểm soát số 01 (Làn vào Ingate và Làn ra Outgate) Bến xe khách phía Nam TP. Huế.
  * *Đối tượng nghiên cứu*: Chuẩn sóng vô tuyến UHF EPCglobal Class 1 Gen 2 (`918,4 – 923 MHz` theo Thông tư `08/2021/TT-BTTTT` [15]), luồng video CCTV RTSP **Imou 3K (`2880×1620 @ 20 FPS`)**, biển số xe cơ giới theo Thông tư `24/2023/TT-BCA` [8].
  * *Thời gian thực hiện*: Từ tháng 09/2026 đến tháng 12/2026.
  * *Phương án triển khai đã chốt*: Áp dụng **Phương án A (All-in-One trên PC bốt cổng)** triển khai trực tiếp tại **Cổng chính số 01 (01 cặp làn Vào/Ra)** của Bến xe khách phía Nam TP. Huế; thiết kế mở rộng đa bến/đa làn và cảm biến an toàn phần cứng được quy hoạch riêng trong pha thiết kế mục tiêu **P3** (`TARGET ONLY – NOT IMPLEMENTED`).
  * *Đối chiếu với định hướng của doanh nghiệp*: Bảng đối chiếu 3 mức độ (đã chứng minh trong đồ án / có nền tảng – chưa nghiệm thu / hướng phát triển theo thuyết minh) được trình bày tại **mục 3.7**. Thuyết minh doanh nghiệp (`06/PA-BXH`) [10] là hướng đi và tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt.

---

### 1.2. CƠ SỞ LÝ THUYẾT VỀ CÔNG NGHỆ RFID BĂNG TẦN SIÊU CAO (UHF RFID)

#### 1.2.1. Cấu trúc hệ thống RFID UHF thụ động và Tiêu chuẩn EPCglobal Class 1 Gen 2
Hệ thống nhận dạng bằng sóng vô tuyến băng tần siêu cao (Ultra High Frequency Radio Frequency Identification - UHF RFID) hoạt động trong dải tần 860 - 960 MHz. Một hệ thống hoàn chỉnh gồm 3 thành phần chính:
1. **Thẻ RFID thụ động (Passive Tag)**: Không chứa pin nguồn bên trong. Thẻ hoạt động dựa trên nguyên lý tán xạ ngược (Backscatter Modulation). Khi đi vào vùng từ trường của ăng-ten phát, cuộn ăng-ten của thẻ thu năng lượng sóng điện từ, kích hoạt vi mạch silicon (IC), sau đó biến điệu và phản xạ ngược lại tín hiệu chứa mã định danh duy nhất về đầu đọc.
2. **Đầu đọc RFID (RFID Interrogator/Reader)**: Thiết bị phát sóng mang liên tục (Continuous Wave - CW) để cấp năng lượng cho thẻ, đồng thời giải điều chế tín hiệu phản xạ yếu từ thẻ.
3. **Ăng-ten phân cực (Antenna)**: Đóng vai trò truyền dẫn sóng điện từ vào không gian và thu hồi sóng phản xạ.

![](docs/figures/fig_1_1_rfid_communication.png)

*Hình 1.1: Sơ đồ nguyên lý giao tiếp sóng vô tuyến RFID UHF thụ động theo chuẩn EPC Gen 2.*

| Thành phần | Đặc tính kỹ thuật | Vai trò trong chu trình truyền thông sóng vô tuyến |
| :--- | :--- | :--- |
| **Bộ xử lý RF & DSP (Hopeland S130L)** | Dải tần hợp quy `918,4 – 923 MHz` (Thông tư `08/2021/TT-BTTTT` [15]); khóa kênh `36 = 920,75 MHz`, **công suất phát dẫn vận hành `20 dBm`** để tuân thủ `ERP ≤ 500 mW` với ăng-ten `9 dBi` | Phát sóng mang liên tục (CW) và giải điều chế dữ liệu phản xạ qua giao tiếp TCP/IP `:9090` |
| **Ăng-ten phân cực tròn** | Độ lợi 9 dBi, Góc phủ sóng 65° ngang / 65° dọc | Truyền dẫn trường điện từ năng lượng cao đến vùng quét xe |
| **Kênh truyền sóng vô tuyến** | Không gian tự do (Khoảng cách nhận diện 3 - 8 mét) | Lan truyền sóng CW cấp nguồn và sóng tán xạ ngược chứa mã EPC |
| **Ăng-ten thẻ chip (Tag)** | Lưỡng cực (Dipole) gập, nhạy sóng thụ động | Thu nhận năng lượng cảm ứng điện từ để cấp nguồn cho chip bán dẫn |
| **Vi mạch Silicon (IC)** | Bộ nhớ EPC 96-bit, TID 64-bit, chuẩn ISO/IEC 18000-6C | Kích hoạt bộ nhớ, điều chế tán xạ ngược (Backscatter Modulation) |

*Bảng 1.1: Đặc tính kỹ thuật và chu trình trao đổi tín hiệu sóng vô tuyến UHF EPC Gen 2.*

Tiêu chuẩn quốc tế **EPCglobal Class 1 Gen 2 (ISO/IEC 18000-6C)** [1] quy định kiến trúc bộ nhớ thẻ thành 4 phân vùng độc lập:
* **Bank 00 (Reserved)**: Chứa mật khẩu truy cập (Access Password) và mật khẩu vô hiệu hóa (Kill Password), độ dài 32-bit mỗi vùng.
* **Bank 01 (EPC - Electronic Product Code)**: Vùng nhớ chứa mã định danh thương mại của đối tượng (độ dài thông dụng 96-bit hoặc 128-bit), đây là vùng nhớ được đầu đọc quét liên tục trong quá trình xe lưu thông.
* **Bank 10 (TID - Tag Identifier)**: Vùng nhớ do nhà sản xuất chip nạp sẵn tại nhà máy và bị khóa vĩnh viễn (Read-only), chứa mã nhận dạng vật lý của chip silicon, không thể làm giả hay ghi đè.
* **Bank 11 (User Memory)**: Vùng nhớ tự do dành cho nhà phát triển lưu trữ dữ liệu nghiệp vụ riêng (biển số xe, ngày hết hạn, mã doanh nghiệp vận tải).

#### 1.2.2. Dải băng tần vận hành theo Quy chuẩn Việt Nam
Tần số phát sóng RFID phải tuân thủ nghiêm ngặt quy định quản lý phổ tần số vô tuyến điện của từng quốc gia để tránh can nhiễu với mạng thông tin di động (GSM/LTE/5G) và thông tin quân sự.
Tại Việt Nam, Bộ Thông tin và Truyền thông ban hành **Thông tư số 08/2021/TT-BTTTT** [15] (hợp nhất từ Thông tư 46/2016/TT-BTTTT và Thông tư 18/2018/TT-BTTTT) quy định dải băng tần miễn cấp phép cho thiết bị nhận dạng vô tuyến RFID UHF là:
$$f_{\text{VN}} \in [918.4, 923.0] \text{ MHz}$$
với công suất phát xạ hiệu dụng tối đa (**ERP**) cho phép là **500 mW (`26,99 dBm ERP`)**. Khi ghép với ăng-ten phân cực tròn có độ lợi `9 dBi` (`≈ 6,85 dBd`), công suất phát dẫn (conducted power) cực đại được phép tại đầu đọc là **`20 dBm`** (`20 + 6,85 = 26,85 dBm ERP ≤ 26,99 dBm ERP`). Trong mã nguồn cầu nối `scripts/rfid_hardware_bridge.py`, lớp kiểm tra `RfProfile.validate()` chặn cứng mọi cấu hình vượt ngưỡng pháp lý này.

#### 1.2.3. Cường độ tín hiệu nhận được (RSSI) và Hiện tượng truyền sóng đa đường
Cường độ tín hiệu nhận được (Received Signal Strength Indicator - RSSI) là chỉ số đo lường công suất tín hiệu phản xạ ngược mà đầu đọc thu được từ thẻ, tính bằng đơn vị dBm [11].
Theo phương trình truyền sóng Friis mở rộng cho tán xạ ngược radar:

$$P_r = \frac{P_t \cdot G_t^2 \cdot G_{tag}^2 \cdot \lambda^4 \cdot \sigma}{(4\pi \cdot d)^4} \tag{1.1}$$

Bước sóng vô tuyến $\lambda$ được xác định theo vận tốc ánh sáng $c$:

$$\lambda = \frac{c}{f} \approx \frac{3 \times 10^8 \text{ m/s}}{920.7 \times 10^6 \text{ Hz}} \approx 0.326 \text{ m} \tag{1.2}$$

*Trong đó:*
* $P_r$: Công suất tín hiệu đầu đọc nhận được (W).
* $P_t$: Công suất phát của đầu đọc (W).
* $G_t$: Hệ số tăng ích của ăng-ten đầu đọc (dBi).
* $G_{tag}$: Hệ số tăng ích của ăng-ten trên thẻ RFID.
* $\lambda$: Bước sóng vô tuyến ($\approx 0.326\text{ m}$ tại tần số trung tâm $920.7\text{ MHz}$ của dải 918,4–923 MHz).
* $d$: Khoảng cách giữa ăng-ten đầu đọc và thẻ RFID (m).
* $\sigma$: Diện tích tán xạ radar hiệu dụng của thẻ (Radar Cross Section - RCS).

Trong bối cảnh thực tế tại cổng Bến xe Huế, tín hiệu RF chịu tác động nặng nề bởi **hiện tượng tán xạ đa đường (Multipath fading)**: sóng điện từ không chỉ truyền theo đường truyền thẳng (Line of Sight - LOS) mà còn phản xạ từ mặt đường nhựa bê tông, hàng rào sắt, và các vách tôn của nhà xe lân cận. Sự giao thoa sóng cùng pha hoặc ngược pha làm giá trị RSSI dao động thất thường (biến thiên từ -45 dBm đến -75 dBm). Do đó, RSSI chỉ được hệ thống sử dụng như một đại lượng tương đối để ước lượng khoảng cách gần/xa và xác định hướng chuyển động của phương tiện, chứ không dùng làm điều kiện tuyệt đối để xác định tọa độ không gian của xe.

#### 1.2.4. Thuật toán chống va chạm (Anti-collision Q-Algorithm)
Khi một đoàn xe hoặc nhiều phương tiện cùng tiến vào vùng phủ sóng của ăng-ten, hàng chục thẻ RFID có thể cùng phản hồi tín hiệu tán xạ ngược một lúc, gây ra hiện tượng xung đột/va chạm tín hiệu (Tag Collision).
Chuẩn EPCglobal Gen2 sử dụng **Thuật toán Slotted ALOHA thích ứng (Q-Algorithm)** [1], [18]:
1. Đầu đọc gửi lệnh `Query` chứa tham số nguyên $Q$ ($0 \le Q \le 15$).
2. Khung thời gian phản hồi được chia thành $2^Q$ khe thời gian (slots).
3. Mỗi thẻ trong vùng nhận diện tự chọn ngẫu nhiên một giá trị bộ đếm slot $S \in [0, 2^Q - 1]$.
4. Thẻ có $S = 0$ sẽ phản hồi chuỗi 16-bit ngẫu nhiên (`RN16`) ngay lập tức; các thẻ có $S > 0$ sẽ đợi và giảm dần $S$ sau mỗi lệnh `QueryRep` từ đầu đọc.
5. Nếu chỉ có 1 thẻ phản hồi trong slot: Giao tiếp thành công, đầu đọc gửi mã xác nhận `ACK` và đọc mã EPC.
6. Nếu xảy ra va chạm (nhiều thẻ cùng $S = 0$): Đầu đọc tăng tham số $Q$ ($Q \leftarrow \min(15, Q + c)$ với $c \approx 0.1 - 0.5$). Nếu có quá nhiều khe rỗng: Đầu đọc giảm $Q$ ($Q \leftarrow \max(0, Q - c)$).

Nhờ cơ chế Q-Algorithm thích nghi, hệ thống có khả năng đọc chính xác đồng thời lên tới 200 thẻ/giây mà không bị tắc nghẽn giao thức.

#### 1.2.5. Các yếu tố vật lý đặc thù và tốc độ chuyển động phương tiện
Quá trình khảo sát hiện trường tại Bến xe phía Nam Huế kết hợp lý thuyết trường điện từ UHF [11] xác định 4 rào cản vật lý trọng yếu cần xử lý:
1. **Ảnh hưởng của bề mặt kim loại (Metal Detuning Effect)**: Thân vỏ xe khách chủ yếu là khung thép và tôn tấm. Nếu dán thẻ RFID trực tiếp lên bề mặt kim loại mà không có lớp đệm điện môi, trở kháng của ăng-ten thẻ bị biến đổi làm lệch tần số cộng hưởng, triệt tiêu năng lượng cảm ứng khiến thẻ không thể kích hoạt. Giải pháp: Sử dụng loại thẻ dán kính chuyên dụng (Windshield RFID Tag dán mặt trong kính lái) hoặc thẻ chống kim loại (On-metal ABS Tag dán trước mặt calăng/đèn pha).
2. **Hấp thụ sóng do nước và độ ẩm (Moisture & Rain Absorption)**: Phân tử nước có hằng số điện môi cao ($\epsilon_r \approx 80$), hấp thụ mạnh năng lượng sóng vô tuyến ở tần số 900 MHz. Vào mùa mưa tại miền Trung, lớp màng nước mưa bao phủ kính xe làm suy hao tín hiệu từ 3 dB đến 6 dB, thu hẹp tầm đọc của ăng-ten từ 8m xuống còn 4.5 - 5.0m.
3. **Lựa chọn phân cực ăng-ten (Antenna Polarization)**: Ăng-ten phân cực tuyến tính (Linear Polarization) cho tầm đọc xa nhưng phụ thuộc góc dán của thẻ. Ngược lại, **ăng-ten phân cực tròn (Circular Polarization)** cho phép sóng điện từ quay tròn liên tục trong không gian, bảo đảm đọc ổn định bất kể thẻ dán nằm ngang hay nghiêng theo độ dốc của kính chắn gió ô tô ($30^\circ - 45^\circ$).
4. **Mối quan hệ giữa tốc độ phương tiện và thời gian lưu trong búp sóng (Dwell Time)**:
Khi xe di chuyển với vận tốc $v$ qua vùng phủ sóng có chiều dài $L_{zone}$, thời gian thẻ lưu lại trong búp sóng được tính theo công thức:

$$t_{dwell} = \frac{L_{zone}}{v} \tag{1.3}$$

Với tốc độ quét của đầu đọc công nghiệp là $R_{scan}$ (reads/giây), số lượng bản tin đọc lý thuyết phát sinh từ thẻ là:

$$N_{reads} = t_{dwell} \cdot R_{scan} = \frac{L_{zone}}{v} \cdot R_{scan} \tag{1.4}$$

*Ví dụ thực nghiệm*: Với vùng quét hiệu dụng $L_{zone} = 4.5\text{ m}$, phương tiện di chuyển qua cổng với tốc độ $v = 15\text{ km/h} \approx 4.17\text{ m/s}$, thời gian lưu trong búp sóng là $t_{dwell} \approx 1.08\text{ giây}$. Với đầu đọc quét ở tốc độ $R_{scan} = 40\text{ lần/giây}$, một lượt xe qua cổng sẽ tạo ra $N_{reads} \approx 43\text{ bản tin đọc}$. Số lượng bản tin này chứng minh sự dư thừa dữ liệu cực lớn, khẳng định tính bắt buộc của việc áp dụng thuật toán lọc khử đọc trùng tại tầng biên.

---

### 1.3. CƠ SỞ LÝ THUYẾT VỀ THỊ GIÁC MÁY TÍNH VÀ NHẬN DIỆN PHƯƠNG TIỆN (ALPR)

#### 1.3.1. Tổng quan bài toán ALPR/ANPR trong giao thông thông minh
Nhận dạng biển số xe tự động (Automatic License Plate Recognition - ALPR) là bài toán then chốt trong các hệ thống giao thông thông minh (ITS) [5]. Quy trình ALPR kinh điển gồm 3 pha liên hoàn:
Ảnh toàn cảnh CCTV $\rightarrow$ [Pha 1: Phát hiện Bounding Box biển số (ROI)] $\rightarrow$ [Pha 2: Tiền xử lý nắn phẳng & lọc nhiễu] $\rightarrow$ [Pha 3: Nhận dạng quang học OCR] $\rightarrow$ Chuỗi ký tự biển số chuẩn.

Trong bối cảnh bến xe khách ngoài trời, bài toán ALPR đối mặt với nhiều thách thức hơn so với bãi đỗ xe trong nhà: góc nghiêng camera lớn, xe di chuyển liên tục, bụi bẩn bám trên biển số xe khách đường dài, sự đan xen giữa biển số 1 dòng (dài) và 2 dòng (vuông), và biến thiên ánh sáng mạnh giữa ban ngày chói gắt và ban đêm đèn pha rọi ngược.

#### 1.3.2. Mạng nơ-ron tích chập và Kiến trúc mô hình YOLOv8
Mô hình phát hiện đối tượng YOLOv8 do Ultralytics phát triển năm 2023 [2], [3] được kế thừa và tối ưu hóa vượt bậc từ các thế hệ YOLO trước, mang lại sự cân bằng hoàn hảo giữa độ chính xác nhận dạng và tốc độ suy diễn trên CPU:
* **Backbone (Xương sống trích xuất đặc trưng)**: Sử dụng kiến trúc C2f (Cross-Stage Partial bottleneck with two convolutions) cải tiến, tăng cường các kết nối tắt (shortcut connections) giúp dòng gradient lan truyền sâu hơn, tối ưu khả năng biểu diễn đặc trưng biên cạnh, góc nét của tấm biển số.
* **Neck (Cổ mạng liên kết đa tỉ lệ)**: Sử dụng kiến trúc PAN-FPN (Path Aggregation Network - Feature Pyramid Network) kết hợp các tầng đặc trưng từ nông đến sâu, giúp phát hiện hiệu quả cả các biển số ở khoảng cách xa (kích thước nhỏ trên khung hình) lẫn khoảng cách gần.
* **Head (Đầu suy diễn Anchor-free)**: Khác biệt hoàn toàn với các phiên bản dùng khung neo (Anchor-based), YOLOv8 là mô hình **Anchor-free**, trực tiếp dự đoán tọa độ tâm đối tượng và khoảng cách đến 4 cạnh biên. Thiết kế này loại bỏ việc tinh chỉnh siêu tham số anchor box thủ công, tăng tốc độ tính toán NMS (Non-Maximum Suppression) và giảm đáng kể số lượng dự đoán dương tính giả.

![](docs/figures/fig_1_2_yolov8_architecture.png)

*Hình 1.2: Kiến trúc phân lớp và các module chức năng trong mô hình YOLOv8 ALPR.*

| Khối mạng | Lớp xử lý thành phần | Chức năng chi tiết trong nhận diện biển số |
| :--- | :--- | :--- |
| **Backbone (C2f Extractor)** | Conv 3x3 (Stride 2), Module C2f (Bottlenecks), SPPF | Trích xuất bản đồ đặc trưng đa tỷ lệ từ khung hình RTSP 3K (`2880×1620`) / 1080p |
| **Neck (PANet & FPN)** | Upsample 2x, Concat, Module C2f đa cấp độ | Dung hợp thông tin ngữ nghĩa sâu và chi tiết cục bộ đa phân giải |
| **Head (Decoupled)** | Nhánh Phân loại (Cls Head), Nhánh Định vị (Reg Head - DFL) | Tách biệt hoàn toàn việc dự đoán xác suất nhãn và tọa độ Bounding Box |
| **Output** | Danh sách Bounding Box `[x, y, w, h]`, Điểm tự tin `Confidence`, Lớp `Plate` | Vùng ROI chứa biển số được chuẩn hóa xuất ra cho bộ tiền xử lý |

*Bảng 1.2: Kiến trúc phân lớp và chức năng các module trong mạng YOLOv8n ALPR.*

Hàm mất mát tổng thể của mô hình YOLOv8 là sự kết hợp có trọng số của 3 hàm mất mát thành phần:

$$L_{total} = \lambda_{cls} \cdot L_{cls} + \lambda_{box} \cdot L_{CIoU} + \lambda_{dfl} \cdot L_{DFL} \tag{1.5}$$

Trong đó, hàm mất mát khoảng cách và tỷ lệ khung bao hoàn chỉnh (Complete IoU Loss - $L_{CIoU}$) được xác định bởi:

$$L_{CIoU} = 1 - \text{IoU} + \frac{\rho^2(b, b_{gt})}{c^2} + \alpha \cdot v \tag{1.6}$$

Hệ số đo lường sự nhất quán về tỷ lệ khung hình $v$ và trọng số cân bằng $\alpha$ được tính toán như sau:

$$v = \frac{4}{\pi^2} \left( \arctan\frac{w_{gt}}{h_{gt}} - \arctan\frac{w}{h} \right)^2 \tag{1.7}$$

$$\alpha = \frac{v}{(1 - \text{IoU}) + v} \tag{1.8}$$

*Giải thích các tham số:*
* $b, b_{gt}$: Tọa độ tâm của khung bao dự đoán và khung bao thực tế ground-truth.
* $\rho(b, b_{gt})$: Khoảng cách Euclid giữa hai tâm khung bao.
* $c$: Độ dài đường chéo của khung chữ nhật nhỏ nhất bao bọc cả hai khung bao.
* $w, h, w_{gt}, h_{gt}$: Chiều rộng và chiều cao của khung bao dự đoán và khung bao thực tế.

Hàm mất mát phân phối tiêu điểm phân giải cao (Distribution Focal Loss - $L_{DFL}$) hỗ trợ mô hình học phân phối xác suất quanh tọa độ biên:

$$L_{DFL}(S_i, S_{i+1}) = - \left( (y_{i+1} - y) \log(S_i) + (y - y_i) \log(S_{i+1}) \right) \tag{1.9}$$

#### 1.3.3. Các thuật toán tiền xử lý hình học, khử chói đèn pha và nâng cao chất lượng ảnh
Sau khi vùng bao biển số được mô hình YOLOv8 cắt ra (Crop ROI kèm mở rộng viền `padded_crop +6%` khi cần thử lại), ảnh thường bị nghiêng, thiếu sáng hoặc cháy lóa đèn pha ban đêm. Đề tài áp dụng chuỗi kỹ thuật xử lý ảnh số [6], [12] cài đặt trong `ai_service/ocr_engine.py`:
1. **Khử lóa đèn pha thích ứng (`reduce_headlight_glare`)**: Chuyển ảnh sang không gian màu HSV để đo tỷ lệ điểm ảnh cháy sáng ($V \ge 235$). Khi tỷ lệ lóa vượt ngưỡng $5\%$, áp dụng biến đổi Gamma động ($\gamma = 1.4$; nếu vượt $20\%$ tăng lên $\gamma = 1.8$ với nghịch đảo $1/\gamma$) kết hợp phép toán hình thái học Top-Hat và Black-Hat (kernel $3 \times 3$) nhằm nén vùng chói gắt và giữ lại viền ký tự dập nổi.
2. **Cân bằng biểu đồ độ xám thích nghi cục bộ (CLAHE)** [6]: Thực hiện trên kênh sáng $L$ của không gian màu LAB với lưới $8 \times 8$ và ngưỡng cắt **`clipLimit = 2.8`** (nhánh làm nét siêu phân giải dùng `clipLimit = 2.4` kết hợp Unsharp Masking), đi kèm nâng sáng gamma thích ứng ($0.65 / 0.80$) khi độ sáng trung bình $L < 65$.
3. **Lọc nhiễu Gaussian & Biến đổi phối cảnh (Perspective Transform)** [12]: Trong hàm `rectify_perspective`, ảnh được làm mịn bằng bộ lọc **Gaussian kernel $5 \times 5$**, tách biên tìm 4 góc đỉnh của đường bao đa giác biển số và áp dụng ma trận chuyển đổi đồng nhất $\mathbf{H}$ kích thước $3 \times 3$ để nắn phẳng (Dewarping) biển số về hình chữ nhật chính diện chuẩn góc $0^\circ$:

$$\begin{bmatrix} x' \\ y' \\ 1 \end{bmatrix} \sim \mathbf{H} \begin{bmatrix} x \\ y \\ 1 \end{bmatrix} = \begin{bmatrix} h_{11} & h_{12} & h_{13} \\ h_{21} & h_{22} & h_{23} \\ h_{31} & h_{32} & h_{33} \end{bmatrix} \begin{bmatrix} x \\ y \\ 1 \end{bmatrix} \tag{1.10}$$

4. **Tách dòng thích ứng theo biên Sobel-X cho biển 2 dòng**: Thay vì cắt cứng theo tỷ lệ cố định, hàm `split_two_line_plate` (khi tỷ lệ $w/h < 2.2$) tính đồ thị chiếu ngang năng lượng biên Sobel-X (`ksize = 3`) để tìm rãnh phân cách có cường độ biên nhỏ nhất trong khoảng `32% – 68%` chiều cao biển (có vùng chồng lấp `±2 px`), đảm bảo không cắt phạm vào nét chữ khi biển bị nghiêng.

#### 1.3.4. Công nghệ nhận dạng ký tự quang học (OCR) trên nền ONNX Runtime
Thay vì phụ thuộc vào các bộ OCR đa ngôn ngữ nặng nề yêu cầu PyTorch ở môi trường biên, đồ án sử dụng kiến trúc OCR đa tầng ưu tiên suy diễn nhẹ qua **ONNX Runtime** [4] trong `ai_service/ocr_engine.py`:
* **Backend chính (Production) — FastPlateOCR (`cct-s-v2-global-model`)** [20]: Mạng Compact Convolutional Transformer (`CCT-S v2`) chuyên biệt cho nhận dạng biển số xe, chạy trực tiếp qua **ONNX Runtime** (`fast-plate-ocr 1.1.0`) cùng runtime với YOLOv8 ONNX, không cần phân đoạn ký tự thủ công và đạt tốc độ suy diễn chỉ `~7 – 18 ms/biển` (profiling trung bình `20,3 – 22,7 ms/khung hình` trên luồng thực tế).
* **Backend dự phòng nội bộ — LPRNet ONNX (`lprnet_vn.onnx`)** [14]: Mạng nơ-ron tích chập siêu nhẹ gồm các khối `SmallBasicBlock` kết hợp giải mã **CTC (Connectionist Temporal Classification)** trên 32 lớp ký tự biển số Việt Nam (`ai_service/lprnet.py`, trọng số tự huấn luyện dung lượng `1,75 MB`).
* **So sánh với PP-OCR (PaddleOCR)** [19]: PP-OCR (DBNet + SVTR/CRNN + CTC) là kiến trúc OCR tổng quát mạnh cho tài liệu tự nhiên, tuy nhiên trong bài toán cổng bến xe thời gian thực, việc ghép thêm tầng phát hiện chữ DBNet làm tăng độ trễ và kích thước phụ thuộc. Do đó, nhánh `paddle` chỉ được giữ lại ở lớp giao diện dự phòng bậc 3 trong mã nguồn và **không cài đặt trong gói runtime biên (`requirements-lock.txt`)**. Tương tự, nhánh `easyocr` mặc định **tắt** (`ALPR_ENABLE_EASYOCR_FALLBACK=0`) nhằm loại bỏ lỗi đóng băng 11–14 giây do lazy-load PyTorch giữa ca trực (`F2-BUG-01`).

![](docs/figures/fig_1_3_ocr_pipeline.png)

*Hình 1.3: Chuỗi quy trình nhận dạng ký tự quang học FastPlateOCR (CCT-S v2 ONNX) kết hợp dự phòng LPRNet ONNX.*

Hàm mất mát CTC Loss sử dụng trong huấn luyện mô hình dự phòng LPRNet [14] tối đa hóa xác suất có điều kiện của chuỗi nhãn đích $l$ trên chuỗi đặc trưng $\mathbf{x}$:

$$L_{CTC} = - \ln P(l \mid \mathbf{x}) = - \ln \sum_{\pi \in \mathcal{B}^{-1}(l)} P(\pi \mid \mathbf{x}) \tag{1.11}$$

trong đó $\mathcal{B}$ là hàm ánh xạ loại bỏ các ký tự trống (blank tokens) và ký tự trùng lặp liên tiếp.

#### 1.3.5. Chuẩn hóa biển số xe cơ giới Việt Nam theo Thông tư 24/2023/TT-BCA
Từ ngày 15/08/2023, Bộ Công an ban hành **Thông tư 24/2023/TT-BCA** [8] quy định chi tiết về biển số định danh phương tiện:
* **Quy cách kích thước**:
  * *Biển số ngắn (biển vuông)*: Chiều cao 165 mm, chiều dài 330 mm. Bố cục thành 2 dòng: Dòng trên là mã địa phương (ví dụ `75B`) và sê-ri đăng ký; dòng dưới là dãy số thứ tự xe gồm 5 chữ số (ví dụ `012.34`).
  * *Biển số dài*: Chiều cao 110 mm, chiều dài 520 mm. Bố cục trên 1 hàng ngang duy nhất (ví dụ `75B-012.34`).
* **Quy cách màu sắc đại diện nghiệp vụ**:
  * *Biển vàng, chữ số đen*: Phương tiện hoạt động kinh doanh vận tải (xe khách FUTA, taxi, xe buýt liên tỉnh).
  * *Biển trắng, chữ số đen*: Phương tiện cá nhân, xe hợp đồng gia đình (xe vãng lai).
  * *Biển xanh, chữ số trắng*: Xe của các cơ quan quản lý nhà nước, lực lượng công quyền.

![](docs/figures/fig_1_4_license_plate_standards.png)

*Hình 1.4: Phân tích quy chuẩn biển số xe cơ giới Việt Nam theo Thông tư 24/2023/TT-BCA.*

#### 1.3.6. Cơ sở lý thuyết về Phân loại loại xe và Nhận diện màu sơn hỗ trợ đối chiếu
Để gia tăng độ tin cậy trong quá trình đối soát chéo, hệ thống bổ sung hai tác vụ phân tích phụ trợ tích hợp trực tiếp vào `alpr_pipeline.py`:
1. **Phân loại chủng loại phương tiện từ tầng phát hiện YOLOv8n (`detector.py`)**:
Tận dụng trực tiếp các lớp phương tiện tiền huấn luyện COCO từ `yolov8n.onnx` mà không cần thêm mạng phân loại rời: ánh xạ lớp `car (2) → car`, `truck (7) → truck`, và `bus (5) → bus_45` (kèm luật heuristic tỷ lệ khung bao $h/w > 1.1 \rightarrow \text{coach\_29}$). Kết quả `vehicle_type` được gửi kèm bản tin sự kiện về Backend để hỗ trợ trực ban đối soát chéo. *(Giới hạn hiện hành: phân tách chi tiết 16/29/45 chỗ mới dựa trên heuristic tỷ lệ hình học, chưa huấn luyện mạng phân loại dòng xe chuyên biệt.)*
2. **Nhận diện màu sơn thân xe và màu biển số trong không gian màu HSV (`color_classifier.py`, `plate_parser.py`)** [12]:
Không gian màu RGB truyền thống chịu sự phụ thuộc nặng nề vào cường độ chiếu sáng ngoài trời. Do đó, hệ thống chuyển đổi vùng thân xe (`y: 30%–80%`, `x: 15%–85%`) và vùng biển số sang không gian màu HSV (Hue - Saturation - Value), trong đó sắc độ màu ($H$) được tách biệt khỏi cường độ sáng ($V$):

$$V = \max(R, G, B) \tag{1.12}$$

$$S = \begin{cases} 0 & \text{nếu } V = 0 \\ \frac{V - \min(R,G,B)}{V} & \text{ngược lại} \end{cases}$$

Module `VehicleColorClassifier` phân định **9 màu cơ bản** cùng cơ chế nhận diện **phối 2 tông màu** (khi màu phụ chiếm $> 22\%$), còn `PlateParser.determine_plate_color()` phân biệt 4 màu biển `yellow / white / blue / red`.

---

### 1.4. KIẾN TRÚC THU NHẬN DỮ LIỆU THIẾT BỊ IOT VÀ XỬ LÝ SỰ KIỆN PHÂN TÁN

#### 1.4.1. So sánh các mô hình giao thức truyền thông công nghiệp (HTTP REST vs SSE vs WebSocket vs MQTT)
Việc lựa chọn giao thức truyền tải tín hiệu từ thiết bị cổng (Đầu đọc RFID, Camera AI) về máy chủ xử lý trung tâm và đẩy trạng thái lên màn hình giám sát quyết định trực tiếp đến độ trễ và tính ổn định của hệ thống.

| Tiêu chí kỹ thuật | HTTP/RESTful API | Server-Sent Events (SSE) | WebSocket (RFC 6455) | MQTT (v3.1.1 / v5.0) |
| :--- | :--- | :--- | :--- | :--- |
| **Mô hình kết nối** | Request - Response không trạng thái | Đẩy sự kiện 1 chiều Server → Client qua HTTP | Full-duplex 2 chiều liên tục | Publish - Subscribe qua Broker |
| **Giao thức nền tảng** | TCP / HTTP 1.1 / HTTP 2 | TCP / HTTP chuẩn (dễ đi qua Nginx/Cloudflare) | TCP (HTTP Upgrade) | TCP / TLS |
| **Độ trễ truyền tải** | Thấp trên mạng LAN (`10 – 50 ms`) | Thấp (`150 ms` chu kỳ vòng SSE) | Rất thấp (`5 – 20 ms`) | Rất thấp (`10 – 30 ms`) |
| **Độ phức tạp vận hành** | Rất thấp, dễ kiểm soát auth & retry | Thấp, tự động reconnect bằng `EventSource`, không cần daemon phụ | Cần daemon riêng (vd. Reverb/WS server) | Cần Broker riêng (Mosquitto/EMQX) |
| **Ứng dụng trong đồ án** | **API tiếp nhận sự kiện từ Edge AI & Đầu đọc RFID (ký HMAC-SHA256)** | **Đồng bộ màn hình giám sát `gate-monitor` (`/admin/gate-monitor/stream`, fallback polling `1000/1500 ms`)** | Không dùng (đã gỡ bỏ cấu hình Reverb để đơn giản hóa hạ tầng biên) | Lựa chọn mở rộng cho mạng cảm biến phân tán |

*Bảng 1.3: So sánh các giao thức truyền thông trong kiến trúc IoT bến xe.*

*Quyết định thiết kế*: Đề tài áp dụng mô hình **Kiến trúc Lai (HTTP REST + SSE + Edge SQLite Buffer)**:
* Cầu nối đầu đọc RFID (`rfid_hardware_bridge.py`) và dịch vụ AI (`alpr_pipeline.py`) gửi sự kiện nhận diện về Backend qua giao thức **HTTP POST RESTful kèm chữ ký HMAC-SHA256 (`X-Gate-Signature` + `X-Gate-Timestamp`, chống replay `±300s`)** trên mạng LAN nội bộ.
* Màn hình giám sát cổng (`gate-monitor`) dùng **Server-Sent Events (`EventSource`)** qua Nginx (`fastcgi_buffering off`, `gzip off`) và tự động chuyển sang **JSON Polling (`1000 ms` trên production / `1500 ms` trên dev CLI)** khi kết nối SSE bị gián đoạn — không sử dụng WebSocket hay Laravel Reverb.

#### 1.4.2. Kiến trúc tiếp nhận sự kiện và cơ chế đệm ngoại tuyến tại biên (Edge Buffering)
Hệ thống tách bạch rõ trách nhiệm giữa thiết bị biên và máy chủ nghiệp vụ thông qua các bản tin sự kiện chuẩn hóa:
* `POST /api/v1/rfid/event` và `POST /api/v1/rfid/heartbeat`: Mang mã EPC, `device_code`, `gate_type`, cường độ RSSI và mốc thời gian đọc từ đầu đọc Hopeland S130L.
* `POST /api/v1/camera/event` và `POST /api/v1/camera/lane-state`: Mang chuỗi biển số chuẩn hóa, `confidence`, `vehicle_type`, `plate_color`, `detected_color`, cờ `tailgating`, đường dẫn ảnh chụp `snapshot_path` và ảnh cắt biển `plate_crop_path`.
* **Xử lý đồng bộ tại Backend và đệm bất đồng bộ tại biên (Edge SQLite Queue)**:
  - Trên máy chủ Backend, `CameraGateController` và `RfidGateController` gọi trực tiếp `CameraEventProcessor` và `RfidEventProcessor` **đồng bộ ngay trong vòng đời HTTP request** để trả về quyết định mở barie tức thời trong cùng một lượt gọi (không qua Laravel Redis Queue cho luồng ingest cổng; `VehicleDetectedEvent` chỉ cập nhật khóa cache `gate_monitor_last_update` đánh thức luồng SSE, không dùng `ShouldQueue`/`ShouldBroadcast`).
  - Khả năng chịu lỗi khi mất mạng LAN hoặc máy chủ bận được đảm bảo bằng **hàng đợi ngoại tuyến SQLite đặt ngay tại máy tính biên**: `ai_service/data/offline_queue/edge_offline_alpr_<cam>.db` (WAL mode, đặt ngoài web root, tự flush mỗi `15s`, TTL `300s` quá hạn chuyển bảng `dead_letter` tránh mở barie muộn) và `gate_offline_cache.db` của cầu nối RFID (đồng bộ FIFO mỗi `30s` qua `/api/v1/gate/sync-offline-events`, whitelist snapshot TTL `24h` fail-closed). *(Lưu ý: `Laravel Queue Worker` chỉ phục vụ các tác vụ nền bất đồng bộ không chặn cổng như gửi email và thông báo đẩy FCM.)*

---

### 1.5. CÔNG NGHỆ NỀN TẢNG VÀ AN TOÀN THÔNG TIN

#### 1.5.1. Nền tảng Backend Laravel 13.20 và Kiến trúc Service-Repository
Backend đóng vai trò là "bộ não" điều phối toàn bộ nghiệp vụ bến xe. Đề tài lựa chọn framework **Laravel 13.20.0** (`^13.8`, chạy trên nền `PHP 8.5.8` tại môi trường đo thực tế, yêu cầu tối thiểu `PHP ^8.3`) kèm `Laravel Sanctum 4.3` [16]:
* *Kiến trúc phân tách Service Layer*: Toàn bộ logic nghiệp vụ phức tạp (tính phí `ServiceFeeCalculator`, hợp đồng vận tải `TransportContractService`, dung hợp cổng `CameraEventProcessor`/`RfidEventProcessor`, ví VETC `FleetWallet`, nạp ví `WalletTopupService`, điều khiển barie `GateBarrierService`) được tách khỏi Controller vào 34 lớp Service chuyên biệt, giúp mã nguồn dễ kiểm thử tự động và bảo trì.
* *Database Transaction, Distributed Lock & Pessimistic Locking*: Khi xử lý trừ tiền ví `FleetWallet` của nhà xe tại cổng ra, hệ thống kết hợp khóa phân tán `Cache::lock("wallet_tx_lock:{id}", 10)` và khóa dòng bi quan (`SELECT ... FOR UPDATE` trong `DB::transaction`), đồng thời kiểm tra idempotency trên cặp `(fleet_wallet_id, reference_code)` để ngăn tranh chấp dữ liệu (Race Condition) khi nhiều xe cùng nhà xe xuất bến đồng thời.

#### 1.5.2. Hệ quản trị cơ sở dữ liệu quan hệ MySQL 8.0 và Tối ưu chỉ mục B-Tree
Hệ quản trị CSDL chính thức là **MySQL 8.0 (`8.0.46`)** (chế độ SQLite fallback được tắt mặc định trên production để tránh lệch dữ liệu). Việc thiết lập hệ thống 99 migrations tạo **44 bảng chuẩn hóa** (không kể bảng `migrations`; 45 nếu kể cả `migrations` — đo trên schema SQLite sau migrate đầy đủ 22/12/2026, log `logs/checkpoint/p3/thesis_measured_extra.txt`) kèm các chỉ mục đơn và chỉ mục phức hợp B-Tree (như `idx_vehicles_plate_normalized`, `idx_events_gate_time (gate_type, event_time)`, `idx_session_times (entry_time, exit_time)`, và các ràng buộc `UNIQUE`/`CHECK`) đảm bảo truy vấn đối soát sự kiện cổng và sổ cái ví có độ phức tạp $\mathcal{O}(\log N)$.

#### 1.5.3. Dịch vụ Thị giác Máy tính Biên trên nền tảng Python & ONNX Runtime
Phân hệ thị giác máy tính (`ai_service/`) được đóng gói thành cụm tiến trình độc lập viết bằng **Python** (môi trường đo thực tế `Python 3.14.2`, khuyến nghị deploy biên `Python 3.12.16`), sử dụng **OpenCV**, **ONNX Runtime (`onnxruntime-directml 1.24.4`)** [4] và **FastPlateOCR (`1.1.0`)** [20] — **không phụ thuộc `FastAPI` hay `PyTorch` ở tầng thực thi biên**:
* `stream_server.py` sử dụng thư viện chuẩn **`http.server.ThreadingHTTPServer`** lắng nghe cục bộ tại `127.0.0.1:8554`, cung cấp luồng live MJPEG kèm lớp phủ AI (`/stream/<code>`), ảnh chụp tức thời (`/snapshot/<code>`), kiểm tra sức khỏe (`/health`) và API cập nhật overlay (`POST /overlay/<code>`).
* `stream_reader.py` áp dụng mô hình đa luồng Producer–Consumer (`buffersize = 1`, RTSP over TCP) đọc liên tục khung hình từ camera Imou 3K nhằm triệt tiêu độ trễ đệm (Zero Frame Buffer Lag); `alpr_pipeline.py` thực thi chuỗi suy diễn `yolov8n.onnx` + `best_hue_gate.onnx` + `FastPlateOCR` qua `CUDAExecutionProvider` / `DmlExecutionProvider` / `CPUExecutionProvider` (riêng bước huấn luyện mô hình offline dùng `PyTorch 2.14.1` và `Ultralytics 8.4.191`).

#### 1.5.4. Cổng thanh toán tự động VietQR Napas 247
Đối với phương tiện trả phí chuyển khoản tại cổng ra và nghiệp vụ nạp ví VETC, hệ thống tích hợp chuẩn **VietQR EMVCo** của Công ty Cổ phần Thanh toán Quốc gia Việt Nam (NAPAS) [13] với kiểm tra toàn vẹn `CRC-16/CCITT-FALSE` (`VietQrGenerator`):
* Cấu hình ngân hàng thụ hưởng động qua biến môi trường `BANK_*` trong `config/bank.php` (mặc định liên kết **Vietcombank — VCB**, mã BIN `970436`, STK `9911167799`, chủ tài khoản `CONG TY CO PHAN BEN XE HUE`), không khóa cứng duy nhất một ngân hàng.
* **Cú pháp giao dịch chuẩn hóa**:
  - Thanh toán lượt xe ra bến: **`BXH <BIEN_SO> S<SESSION_ID>`** (ví dụ `BXH 75B01234 S298`).
  - Nạp tiền ví VETC theo đơn (chuẩn mới): **`NAP TOPUP_<ULID>`** gắn với bảng `wallet_topup_orders` (TTL `300s`), bên cạnh nhánh tương thích ngược `NAP <MA_VI|BIEN_SO>` khớp chính xác.
* Webhook tiếp nhận biến động số dư (`POST /api/v1/payment/webhook` và alias `/api/v1/webhook/banking-ipn`) lưu bền bản tin vào bảng `bank_ipn_events` (khóa `external_transaction_id` duy nhất toàn cục) trước khi cộng tiền hoặc gạch nợ; mọi ca chuyển thừa/thu trùng được ghi vào `gate_payment_exceptions` để kế toán xử lý tay thay vì tự hoàn hay mở barie lần hai.

#### 1.5.5. An toàn thông tin và Tuân thủ bảo vệ dữ liệu cá nhân
Hệ thống áp dụng các biện pháp bảo vệ nhiều lớp bám sát **Nghị định số 13/2023/NĐ-CP** [9] về Bảo vệ dữ liệu cá nhân:
* **Xác thực thiết bị cổng (`VerifyGateDevice`)**: Sử dụng cơ chế **HMAC-SHA256** qua cặp header `X-Gate-Signature` (ký trên `"<timestamp>.<raw_body>"` bằng khóa riêng theo thiết bị `GATE_DEVICE_KEYS_JSON` hoặc `GATE_DEVICE_API_KEY`) kết hợp `X-Gate-Timestamp` chống phát lại trong cửa sổ **`±300 giây`** (fail-closed trả `401` khi thiếu khóa; hỗ trợ nhánh phụ static API key so bằng `hash_equals`).
* **Bảo mật truyền tải & trạng thái hiện hành**: Bản Mobile Release bắt buộc **HTTPS**, giới hạn host theo allowlist (`API_ALLOWED_HOSTS`) và hỗ trợ **TLS Certificate Pinning SHA-256**; trên mạng LAN cổng thử nghiệm hiện chạy HTTP `:8000` (TLS 1.3 sẽ bật tại lớp biên Cloudflare Tunnel / Nginx khi go-live chính thức).
* **Bảo vệ dữ liệu cá nhân & dữ liệu hiện trường**: Gỡ bỏ tra cứu VETC công khai không mật khẩu (mọi truy vấn `/api/v1/public/vetc/*` đều yêu cầu `auth:sanctum` và che mờ SĐT); bản nháp offline và ảnh chụp trên ứng dụng Mobile được mã hóa **AES-256-GCM** (`BXHENC1`) với khóa lưu trong Android Keystore/iOS Keychain và tắt sao lưu đám mây (`allowBackup="false"`).

---

### 1.6. KHẢO SÁT CÁC CÔNG TRÌNH LIÊN QUAN VÀ KHOẢNG TRỐNG NGHIÊN CỨU (RESEARCH GAP)

#### 1.6.1. Khảo sát các giải pháp thu phí không dừng ETC trên cao tốc (VETC, ePass)
Hệ thống thu phí tự động không dừng (Electronic Toll Collection - ETC) đang triển khai trên toàn bộ hệ thống quốc lộ và đường cao tốc tại Việt Nam (do VETC và VDTC/ePass vận hành) sử dụng công nghệ RFID UHF thụ động tiêu chuẩn ISO/IEC 18000-6C kết hợp ăng-ten phân cực tròn công suất cao.
* *Ưu điểm*: Tốc độ quét cực nhanh, xe có thể đi qua trạm thu phí với vận tốc 40 - 60 km/h, tỷ lệ đọc thành công đạt xấp xỉ 99%.
* *Rào cản khi áp dụng vào Bến xe đô thị*:
  * Hạ tầng ETC cao tốc đòi hỏi chi phí đầu tư thiết bị rất lớn (hàng tỷ đồng cho mỗi làn trạm bao gồm giá long môn, dàn ăng-ten mảng pha đa hướng, camera phân loại làn chuyên dụng).
  * Chỉ phục vụ được phương tiện đã đăng ký tài khoản giao thông liên ngân hàng; không hỗ trợ xử lý linh hoạt các tình huống nghiệp vụ đặc thù của bến xe như: phân loại 15 nhóm giá dịch vụ xe ra vào bến, đối soát hợp đồng vận tải định kỳ theo kỳ thanh toán, vé tháng xe trung chuyển, hay phát hiện gian lận tráo thẻ nội bộ bến xe.

#### 1.6.2. Khảo sát các hệ thống bãi xe thông minh thuần thị giác máy tính (LPR-only Smart Parking)
Hiện nay, phần lớn các bãi giữ xe thương mại tại các trung tâm thương mại và tòa nhà văn phòng tại Việt Nam (như giải pháp của Vincom, SPM, Futech) chủ yếu dựa vào camera nhận dạng biển số (LPR-only) [5]:
* *Ưu điểm*: Chi phí đầu tư phần cứng thấp (chỉ cần camera IP thông dụng), không cần phát hành thẻ vật lý dán lên phương tiện.
* *Nhược điểm trí mạng trong bến xe khách*:
  * Phụ thuộc hoàn toàn vào điều kiện thời tiết và quang học: Khi trời mưa lớn, bùn đất bám kín biển số xe khách chạy đường dài, hoặc biển số bị lóa do đèn pha xe đối diện vào ban đêm, độ chính xác nhận dạng giảm mạnh xuống dưới 85%, gây nghẽn cổng nghiêm trọng.
  * Hiện tượng làm giả biển số hoặc dùng biển số xe khác gắn vào xe mình (gian lận vé) mà camera không thể phát hiện nếu chỉ so khớp chuỗi ký tự.

#### 1.6.3. Bảng so sánh tổng hợp các giải pháp hiện nay

![](docs/figures/fig_1_5_comparison_approaches.png)

*Hình 1.5: Sơ đồ so sánh 4 thế hệ công nghệ kiểm soát cổng bến xe.*

| Tiêu chí so sánh | Phương pháp 1: Thủ công truyền thống | Phương pháp 2: ETC Cao tốc (Chỉ dùng RFID) | Phương pháp 3: Thuần Camera (LPR-Only) | Phương pháp 4: Đề tài đề xuất (Dung hợp RFID + AI) |
| :--- | :--- | :--- | :--- | :--- |
| **Cơ chế nhận diện** | Nhân viên bấm vé / Thẻ từ tầm ngắn | Sóng vô tuyến UHF RFID tầm xa | Camera IP + Thuật toán OCR quang học | **Kết hợp sóng vô tuyến UHF RFID + Camera AI YOLOv8** |
| **Thời gian thông xe** | 25 - 40 giây / phương tiện | < 1.0 giây / phương tiện | 3 - 5 giây / phương tiện | **≤ 1.5 - 2.0 giây / phương tiện** |
| **Tỷ lệ nhận diện đúng** | Phụ thuộc con người (80 - 90%) | Rất cao (98 - 99%) | Trung bình (85 - 92%, giảm khi mưa) | **Chỉ tiêu thiết kế ≥98%; hiện mới đo trên holdout đêm 93.50% mAP@0.5 (47 ảnh/17 xe) — chưa đạt tiêu chí ngoài thực địa** |
| **Chống gian lận tráo thẻ**| Thấp, dễ thông đồng tiêu cực | Không có (Nếu xe A lấy thẻ xe B) | Kém (Dễ bị qua mặt bởi biển giả) | **Cao: cơ chế đối chiếu chéo thẻ ↔ biển số phát hiện `mismatch` và giữ barie (kiểm chứng bằng test phần mềm; chưa đo tỷ lệ thực địa)** |
| **Khả năng phục vụ xe vãng lai**| Ghi vé thủ công | Không phục vụ được | Tốt | **Tự động hóa hoàn toàn (Cấp vé điện tử VietQR)** |
| **Thích ứng thời tiết xấu**| Chịu ảnh hưởng gián tiếp | Rất tốt (Sóng vô tuyến xuyên mưa) | Kém (Ảnh bị nhòe/mờ/lóa đèn) | **Tốt (Cơ chế suy giảm linh hoạt Graceful Degradation)** |
| **Chi phí đầu tư triển khai**| Rất thấp ban đầu, tốn nhân sự | Cực kỳ tốn kém (Hàng tỷ đồng) | Thấp đến trung bình | **Hợp lý, tối ưu hóa cho doanh nghiệp bến xe** |

*Bảng 1.4: Bảng so sánh toàn diện 4 thế hệ công nghệ kiểm soát cổng bến xe.*

#### 1.6.4. Khoảng trống công nghệ (Research Gap) và Hướng giải quyết của Đề tài
Qua khảo sát toàn diện các công trình nghiên cứu và sản phẩm thương mại hiện nay, tác giả xác định được **3 khoảng trống công nghệ then chốt**:
1. **Thiếu hụt cơ chế đối soát chéo vật lý - quang học trong bến xe đô thị**: Chưa có hệ thống thương mại nào tại các bến xe Việt Nam kết hợp đồng thời kênh sóng RF (thẻ dán trên kính) và kênh thị giác AI (biển số thực tế dập nổi trước xe) để tạo thành vòng kiểm soát gian lận kép.
2. **Sự đứt gãy giữa định danh phần cứng và hạch toán tài chính doanh nghiệp**: Các giải pháp phần cứng barrier hiện nay hoạt động độc lập, không tích hợp sâu vào hệ sinh thái quản lý tài khoản trả trước của các hãng xe vận tải (Fleet Wallet) và tự động tính toán thời gian đỗ xe thực tế để sinh mã VietQR.
3. **Thiếu hụt giải thuật dung hợp chịu lỗi linh hoạt (Fault-tolerant Soft Fusion)**: Hầu hết các hệ thống kết hợp đều dùng phép logic cứng `AND` (bắt buộc có cả thẻ lẫn biển số) hoặc `OR` đơn giản, dẫn đến việc barie bị kẹt khi xe khách bị bùn che mất 1 ký tự biển số dù thẻ RFID đã được xác thực hợp lệ.

**Giải pháp đề xuất của Đề tài**:
Đề tài xây dựng một **Động cơ Dung hợp Đa cảm biến (Multi-Sensor Fusion Engine)** với cơ chế suy giảm linh hoạt (Graceful Degradation):
* Khi cả 2 kênh đều hợp lệ và trùng khớp với hồ sơ đăng ký trong cơ sở dữ liệu: Hệ thống kích hoạt trạng thái `VERIFIED`, tự động mở barie (khi xe đủ điều kiện phí/hợp đồng) và trừ ví điện tử; độ trễ mục tiêu ≤ 1.5 giây (kiểm chứng bằng kiểm thử phần mềm, chưa nghiệm thu thực địa).
* Khi phát hiện thẻ RFID đăng ký cho xe A nhưng camera lại ghi nhận biển số xe B: Hệ thống lập tức kích hoạt trạng thái cảnh báo đỏ `MISMATCH`, **không cấp lệnh mở barie (`HOLD_SECURITY_ALERT`)**, chụp ảnh bằng chứng, không sinh VietQR tự động và báo động nhân viên trực ban đối chiếu tay.
* Khi xe tiến vào cổng không có thẻ RFID (`CAMERA_ONLY`): Xe đã đăng ký hoạt động trong hệ thống (`is_active = true`) được mở barie vào tự động (`APPROVE_ENTER`); **xe vãng lai chưa đăng ký giữ trạng thái chờ trực ban duyệt (`GUEST_ENTRY_PENDING_APPROVAL`)** và tại cổng ra thanh toán qua VietQR động hoặc tiền mặt.
* Khi xe có thẻ hợp lệ nhưng biển số bị bùn đất che khuất: Hệ thống kích hoạt chế độ suy giảm linh hoạt `RFID_ONLY`, đối chiếu hồ sơ và xử lý dự phòng kèm cảnh báo kiểm tra biển số.

#### 1.6.5. Tóm tắt Chương 1
Chương 1 đã thiết lập bức tranh tổng quan và nền tảng lý thuyết học thuật vững chắc cho toàn bộ đề tài:
1. Đã phân tích thực trạng bến bãi, luồng giao thông tại Bến xe khách phía Nam TP. Huế [7], [10], xác định rõ điểm nghẽn thủ công và khoảng trống công nghệ vật lý cần bổ sung cho nền tảng `benxehue.cloud`.
2. Đã trình bày nguyên lý sóng vô tuyến UHF EPC Gen 2 [1], [11], quy chuẩn tần số Việt Nam Thông tư `08/2021/TT-BTTTT` (`918,4–923 MHz`, `ERP ≤ 500 mW`, `20 dBm` với ăng-ten `9 dBi`) [15], phương trình lan truyền sóng radar, hiện tượng đa đường, thuật toán chống va chạm Q-Algorithm [18] và thời gian lưu thẻ.
3. Đã làm rõ lý thuyết thị giác máy tính [5], cấu trúc mạng học sâu YOLOv8n Anchor-free [2], [3], các hàm mất mát CIoU và DFL, chuỗi tiền xử lý khử lóa đèn pha + CLAHE `2.8` [6] + biến đổi phối cảnh [12] + tách 2 dòng Sobel-X, tầng OCR nhẹ chạy **ONNX Runtime** [4] với **FastPlateOCR (`CCT-S v2`)** [20] và dự phòng **LPRNet** [14] (so sánh với PP-OCR [19]), quy chuẩn biển số Việt Nam Thông tư `24/2023/TT-BCA` [8] và phân loại màu sơn HSV.
4. Đã so sánh giao thức truyền thông IoT (`HTTP REST` + `SSE` + đệm biên SQLite), trình bày kiến trúc Laravel 13.20 [16], MySQL 8.0, VietQR Napas 247 [13], chữ ký thiết bị HMAC-SHA256 và tuân thủ Nghị định `13/2023/NĐ-CP` [9].
5. Đã khảo sát các công trình liên quan, xác định 3 khoảng trống công nghệ cốt lõi và đề xuất giải pháp dung hợp cảm biến mềm linh hoạt.

Toàn bộ các phân tích, thiết kế chi tiết kiến trúc, cơ sở dữ liệu và thuật toán của giải pháp đề xuất sẽ được trình bày cụ thể trong **Chương 2**.

---
