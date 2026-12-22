# HƯỚNG DẪN KỸ THUẬT LẮP ĐẶT ĐẦU ĐỌC RFID UHF HOPELAND S130L TẠI THỰC ĐỊA

> **Phiên bản:** 18/12/2026 (bản cập nhật thực địa lắp chung cột camera) · **Dự án:** Hệ thống Cổng thông minh & Quản trị Kiosk — Bến xe Huế  
> **Phạm vi áp dụng:**
> - **Giai đoạn hiện tại (Thí điểm 1 đầu đọc):** Lắp **01 đầu đọc Hopeland S130L (TCP/IP RJ45)** theo **phương án chính là gắn chung cột thép camera hiện hữu sát hộp barie làn VÀO (`1,8 m – 2,2 m`)** (có phương án dự phòng dựng trụ đứng riêng cách barie `2,5–4,0 m`), hỗ trợ chuyển đổi cấu hình phần mềm sang test làn RA.
> - **Giai đoạn mở rộng (2 làn cố định):** Chuẩn bị hạ tầng và quy chuẩn chống nhiễu chéo khi bổ sung đầu đọc thứ 2 cho làn RA (`RFID_OUT_01`, ưu tiên bắt trực tiếp lên mảng tường gạch cạnh barie làn RA).
>
> **Căn cứ máy thật đã nghiệm thu:** Biên bản `docs/nghiem_thu_rfid/s130l.md` (14/12/2026 — **6/6 ĐẠT**), firmware `2.7.0.1 / HLRFQM_Dec 26 2023`, MAC `04-EE-E8-1E-4E-BC`, IP `192.168.1.116:9090`.  
> **Tài liệu liên quan:** Đấu nối điều khiển barie xem riêng tại `docs/HUONG_DAN_DAU_NOI_RELAY_REMOTE.md`.

---

## 0. Tóm tắt nhanh thông số chốt ngoài hiện trường

Bảng dưới đây dùng để kỹ thuật viên và thợ lắp đặt đối chiếu nhanh trực tiếp tại cột:

| Hạng mục | Thông số kỹ thuật bắt buộc | Ghi chú thực địa |
| :--- | :--- | :--- |
| **Thiết bị đầu đọc** | Hopeland **S130L** bản TCP/IP (RJ45), chip Impinj E310, anten tích hợp **9 dBi**, chuẩn **IP65** | Không dùng cổng Wiegand (Wiegand mất RSSI & cắt ngắn EPC) |
| **IP & Cổng TCP** | `192.168.1.116` · Cổng **`9090`** (`RFID_IN_01`) | Đã nghiệm thu 6/6 ĐẠT; Laptop/PC đặt IP tĩnh `192.168.1.10` |
| **Tần số hợp quy VN** | Vùng `3` (FCC) + khoá cứng chế độ **Specified**, **kênh `36 = 920,75 MHz`** | Tuân thủ Thông tư 08/2021/TT-BTTTT (`918,4–923,0 MHz`). **Cấm để Auto** |
| **Công suất phát RF** | **≤ `20 dBm` conducted** (tối ưu hiện trường `16–20 dBm`) | Anten `9 dBi` (`6,85 dBd`) + `20 dBm` ≤ `500 mW ERP`. **Tuyệt đối không đặt `30 dBm`** |
| **Kiểu lắp cơ khí (chính)** | **Gắn chung cột camera hiện hữu sát hộp barie**, tâm anten cao **1,8 m – 2,2 m**, cách thân camera `≥ 25–30 cm` | Nằm hoàn toàn **ngoài hành trình cần barie mở `90°`** và không lọt khung hình Camera ALPR |
| **Góc hướng anten (cột sát barie)** | Xoay đón xe về phía trước (Azimuth) **25° – 40°** · Cúi xuống (Tilt) **15° – 20°** | **Quy tắc "như mặt gương":** mặt trắng soi thẳng vào kính lái xe ở vùng `3–5 m` trước barie; hai làn quay **ngược chiều nhau** |
| **Phương án dự phòng** | Dựng trụ thép đứng riêng cách vạch dừng/barie **2,5 m – 4,0 m** (Tilt `15°–25°`, Azimuth `15°–25°`) | Dùng khi cột camera bị vật cản che đường ngắm `3–5 m` hoặc không đủ khoảng hở tránh cần barie |
| **Cách ly kim loại** | Dùng giá đỡ chữ L / tay vươn **cách thân trụ thép ≥ 10 – 15 cm** | **BẮT BUỘC** — ốp sát cột thép/tôn/vỏ barie sẽ tụt tầm đọc xuống `< 1 m` |
| **Nguồn & Cáp mạng** | Nguồn **DC 12V** (adapter đặt trong bốt/UPS) + **Cat5e/Cat6 ngoài trời** (`< 90 m`) | Hộp nối **IP65** dưới cổ trụ + tạo **vòng uốn nhỏ giọt (drip loop)** |
| **Ngưỡng RSSI tốt** | Đọc ổn định `-45` đến `-70 dBm` ở `2,5 – 5,0 m` | Ngưỡng lọc phần mềm `RSSI_MIN_DBM = -80,0 dBm` |

---

## 1. Thiết bị, vật tư và dụng cụ cần chuẩn bị

### 1.1 Thiết bị chính
- **01 Đầu đọc UHF Hopeland S130L** (bản TCP/IP RJ45, kèm bộ giá đỡ gắn cột & adapter nguồn DC 12V đi kèm).
- **Tem RFID UHF dán kính chắn gió** (Windshield / Anti-Glass Tag chuẩn EPC C1 Gen2 / ISO 18000-6C, dải `918,4–923 MHz`).
  - Tem mẫu đã nghiệm thu: `E2801190A50300630EE489E7` (đang gắn cho xe thử nghiệm `75A-197.90`).
  - Nên chuẩn bị thêm **01–02 tem ngoài trời chống nước** (loại dán chóa đèn pha) để dự phòng cho xe dán phim cách nhiệt kim loại dày.
- **01 Switch LAN** trong bốt bảo vệ (nối chung lớp mạng `192.168.1.0/24` với Laptop/PC và Camera `CAM_IN_01`).
- **01 Bộ lưu điện (UPS)** tại bốt bảo vệ để cấp nguồn ổn định cho PC, Switch và Adapter 12V của đầu đọc.

### 1.2 Vật tư thi công cơ khí & điện nhẹ ngoài trời
- **Khi lắp chung cột camera hiện hữu (phương án chính):**
  - **Tay vươn / giá đỡ chữ L** (đi kèm S130L hoặc gia công thêm) kèm bu-lông chữ U (U-bolt) inox vừa đường kính cột camera, bảo đảm mặt lưng đầu đọc **cách thân cột thép ≥ 10–15 cm** và đẩy đầu đọc ra khỏi vùng quét của cần barie `90°`.
  - **Thanh giằng thép gia cố cột** (dự phòng trường hợp cột camera làn VÀO hơi mảnh, bị rung lắc khi gió lớn hoặc đóng/mở barie làm mờ khung hình camera).
  - **Tắc-kê nở sắt/inox** (dùng khi mở rộng làn RA gắn trực tiếp giá đỡ lên mảng tường gạch trạm kỹ thuật).
- **Khi dựng trụ mới (phương án dự phòng):** Trụ thép đứng ống tròn Ø60–Ø76 mm hoặc thép hộp 60×60 / 75×75 mm, sơn chống rỉ, cao tối thiểu **2,3 m – 2,5 m**, chân đế bắt tắc-kê nở hoặc đổ bê tông chắc chắn.
- **01 Hộp kỹ thuật chống nước chuẩn IP65** (kích thước tối thiểu `150×110×70 mm`) gắn dưới cổ trụ để cất giắc RJ45 và giắc nguồn DC 12V.
- **Chụp chống nước (waterproof gland / RJ45 boot)** cho giắc mạng đuôi cáp S130L.
- **Cáp mạng Cat5e hoặc Cat6 ngoài trời** (vỏ PE đen chống tia UV, lõi đồng nguyên chất — tránh cáp hợp kim nhôm CCA nếu kéo dài > 20 m).
- **Dây nguồn DC 12V** (tiết diện tối thiểu `2×1,0 mm²` hoặc `2×1,5 mm²` nếu kéo từ bốt ra trụ dài trên 10 m; xem mục 4.2).
- **Ống ruột gà chống cháy / ống HDPE** bảo vệ toàn tuyến cáp từ trụ về bốt bảo vệ, dây rút nhựa đen chịu UV, băng keo điện 3M, silicon trung tính trám lỗ luồn cáp.
- **Cọc tiêu phản quang / gờ bảo vệ chân trụ** (nếu trụ đặt gần mép làn xe khách ra vào).
- **Băng keo giấy** (dùng dán tạm tem lên kính lái để đo RSSI trước khi bóc keo dán chết) và **bút sơn trắng** (đánh dấu vị trí chốt góc anten sau khi căn chỉnh).

### 1.3 Dụng cụ kiểm tra hiện trường
- Thước dây (≥ 5 m), thước đo độ nghiêng (hoặc ứng dụng đo góc nghiêng trên điện thoại).
- Kìm bấm mạng RJ45, đầu hạt mạng RJ45 loại tốt, hộp test thông mạch 8 sợi LAN.
- Đồng hồ vạn năng (đo điện áp DC 12V thực tế tại đầu trụ trước khi cắm đầu đọc).
- Bộ cờ-lê/mỏ-lết siết U-bolt và khớp xoay giá đỡ, máy khoan/tắc-kê (nếu cố định chân trụ mới).
- Laptop kỹ thuật đã cài sẵn repo `Kiosk_Rental_System` và Python để chạy `rfid_acceptance_check.py` và `edge_preflight_check.py`.

---

## 2. PHA 1 — Kiểm tra "bàn nguội" (Bench Test) TRƯỚC khi leo trụ

> ⚠️ **Nguyên tắc bắt buộc:** Phải test kết nối TCP, xác nhận kênh hợp quy `ch 36 = 920,75 MHz`, công suất `≤ 20 dBm` và đọc thử tem mẫu **ngay trên mặt bàn** trước khi mang thiết bị lên trụ khoan bắt vít.

### 2.1 Chuẩn bị mạng trên Laptop/PC kiểm thử
1. **Tắt toàn bộ VPN** (như `vgate0` / Wintun Tunnel) trong suốt quá trình test để tránh chặn route nội bộ `192.168.1.0/24`.
2. Gán IP tĩnh cho cổng **Ethernet (RJ45)** của máy tính:
   - **IP address:** `192.168.1.10`
   - **Subnet mask:** `255.255.255.0`
   - **Default gateway / DNS:** *(để trống nếu dùng Switch nội bộ và giữ Internet qua Wi-Fi/4G)*.
3. Cấp nguồn DC 12V cho S130L và nối cáp mạng RJ45 qua Switch LAN.

### 2.2 Chạy nghiệm thu 6 bước tự động
Mở PowerShell tại thư mục gốc `Kiosk_Rental_System\` và chạy:

```powershell
python scripts/rfid_acceptance_check.py --host 192.168.1.116 --port 9090 --seconds 20 --out docs/nghiem_thu_rfid
```

Trong 20 giây của bước 6, đưa tem UHF mẫu ra trước mặt anten ở khoảng cách `1 m` và `3 m`.

### 2.3 Tiêu chí ĐẠT bắt buộc trước khi mang ra cột
- **Bước 1 & 2 (Mạng):** `Ping 192.168.1.116` thông, mở TCP cổng `9090` thành công.
- **Bước 3 (Thiết bị):** Nhận phản hồi `reader_info` hợp lệ CRC (`firmware 2.7.0.1 / HLRFQM_Dec 26 2023`).
- **Bước 4 (Tần số hợp quy VN):** Báo mã vùng **`3` (FCC)** đã khoá chế độ **`Specified`** tại **kênh `36 = 920,75 MHz`** (nằm gọn trong dải hợp quy VN `918,4–923,0 MHz` theo Thông tư 08/2021/TT-BTTTT).
  - *Cảnh báo:* Nếu máy ở chế độ `Auto`, firmware sẽ nhảy tần ra `924,75–925,75 MHz` (vi phạm quy định tần số VN). Bật `RFID_S130L_CONFIGURE_RF=1` và chạy `rfid_hardware_bridge.py` 1 lần để tự khoá lại về kênh `36` và công suất `20 dBm`, sau đó chạy lại script nghiệm thu.
- **Bước 5 (Công suất RF):** Báo `ant1 = 20 dBm` (hoặc nhỏ hơn). Với anten `9 dBi` (`6,85 dBd`), mức `20 dBm conducted` tương ứng `26,85 dBm ERP` (< giới hạn pháp lý `26,99 dBm ERP = 500 mW`). **Tuyệt đối không để `30 dBm`.**
- **Bước 6 (Đọc thẻ + RSSI):** Đọc đúng chuỗi EPC 24 ký tự hex (ví dụ `E2801190A50300630EE489E7`) kèm giá trị **RSSI âm hợp lý** (khoảng `-45` đến `-65 dBm` ở cự ly `1–2 m`).

---

## 3. PHA 2 — Thiết kế lắp đặt cơ khí tại cổng Bến xe Huế

### 3.1 Phương án chính — Lắp chung cột gắn camera hiện hữu sát barie (`1,8 m – 2,2 m`)

Qua khảo sát thực tế mặt bằng cổng Bến xe Huế, **hai cột/vị trí camera hiện hữu nằm sẵn ở hai mép ngoài sát hai hộp barie vàng**. Việc lắp chung đầu đọc S130L lên cột camera là phương án tối ưu vì tận dụng được hạ tầng cáp ngắn từ phòng Trưởng ca, không phải đào nền dựng trụ mới, đồng thời hai đầu đọc của hai làn quay lưng ngược chiều nhau giúp tự nhiên chống giao thoa.

#### a) Sơ đồ mặt bằng 2 làn quay ngược chiều — Quy tắc "chiếu như mặt gương"

> **Quy tắc kiểm tra góc bằng mắt tại hiện trường:** Tưởng tượng mặt phẳng màu trắng phía trước đầu đọc S130L như **một chiếc gương phẳng (hoặc đèn pin góc rộng ~65°)**. Khi xe đang tiến tới cách barie **`3 – 5 m`**, người ngồi trên xe nhìn lên đầu đọc thấy **mặt trắng của đầu đọc đang "soi thẳng" vào kính lái xe mình** (và hơi cúi xuống như gương cầu lồi) là đúng hướng.

```text
                       PHÍA NGOÀI ĐƯỜNG (AN DƯƠNG VƯƠNG)
            │                                            ▲
            │ Xe VÀO (đi từ ngoài vào)                   │ Xe RA (đi từ bến ra)
            ▼                                            │
     [ Kính lái xe ]  <-- vùng đọc 3-5m                  │
          ▲                                              │
         /   (mặt đầu đọc quay RA NGOÀI,                 │
        /     chếch vào tim làn 25°-40°,                 │
       /      cúi xuống 15°-20°)                         │
  [S130L VÀO]                                            │
  (Cột)──═══════ BARIE VÀO ═══════[Trụ giữa]═══════ BARIE RA ═══════──(Cột/Tường gạch)
  (Minh Đức / Trưởng ca)                                              [S130L RA]
            │                                                         /
            │                                                        / (mặt đầu đọc quay VÀO TRONG,
            │                                                       /   chếch vào tim làn 25°-40°,
            ▼                                                      ▼    cúi xuống 15°-20°)
                                                  [ Kính lái xe ] <-- vùng đọc 3-5m
                        PHÍA TRONG SÂN BẾN XE HUẾ
```

#### b) Sơ đồ mặt cắt đứng gắn chung cột camera sát hộp barie

```text
            |  <- Cần barie khi mở 90° (GIỮ KHOẢNG HỞ AN TOÀN, KHÔNG ĐỂ S130L VƯỚNG!)
            |
          ( O ) Cột thép camera hiện hữu (sát hộp barie vàng)
            |=== [ S130L ]     <-- Tâm anten cao 1.8m - 2.2m (tay vươn cách cột >= 10-15 cm)
            |       \  \           Cúi xuống (Tilt): 15° - 20° hướng về vùng 3-5m trước barie
            |        \  \
            |=== [ Camera ]    <-- Cách thân S130L >= 25-30 cm, không để đầu đọc lọt khung hình
            |          \  \
       [Hộp IP65]       \  \   Nón sóng UHF phủ kính lái xe con (1.2-1.5m) & xe khách (1.4-2.2m)
       (Drip loop)       \  v
         [Barie vàng]     \    [ Vùng đọc trước barie 3.0m - 5.0m ]
    ========+==============+================================================ Mặt đường
```

#### c) Bảng thông số lắp đặt cho phương án gắn chung cột camera sát barie

| Thông số | Giá trị chuẩn | Lý do kỹ thuật & lưu ý thi công |
| :--- | :--- | :--- |
| **Chiều cao tâm anten (H)** | **1,8 m – 2,2 m** tính từ mặt đường | Phủ trọn kính lái xe con/xe điện gầm thấp (`~1,2–1,4 m`) lẫn phần kính lái dưới xe khách 29–45 chỗ (`~1,5–2,2 m`). |
| **Khoảng cách tới Camera ALPR** | **≥ 25 – 30 cm** (ưu tiên lắp phía **trên** camera; hoặc bên dưới nếu vẫn cao `≥ 1,8 m`) | Bảo đảm thân đầu đọc (`~26×26 cm`) và tay vươn không lọt vào góc nhìn biển số của camera. |
| **Hành trình cần barie (`90°`)** | **Nằm ngoài hoàn toàn mặt phẳng quét của cần barie** | Bắt buộc nâng/hạ thử cần barie hết hành trình `90°` trước khi khoan/siết chặt giá đỡ; đặt đầu đọc lệch về phía trước hoặc sau mặt phẳng cần. |
| **Góc xoay ngang (Azimuth)** | **25° – 40°** chĩa xiên về phía trước barie (đón mặt xe chạy tới ở cự ly `3–5 m`) | Do cột nằm ngay vạch barie, cần xoay đón mạnh hơn phương án trụ riêng để đọc kịp **trước khi xe chạm barie** và không bắn sóng ngang sang làn kế bên. |
| **Góc chúc xuống (Tilt)** | **15° – 20°** so với phương ngang | Hơi ngẩng hơn trụ riêng một chút để tia sóng vươn tới kính lái ở `3–5 m`, nhưng vẫn cắm xuống mặt đường để **không đọc nhầm xe chạy ngoài đường lớn hoặc xe buýt đậu sâu trong sân**. |
| **Cách ly kim loại (BẮT BUỘC)** | Mặt lưng đầu đọc **cách thân cột thép ≥ 10 – 15 cm** qua tay vươn chữ L | Sóng UHF `920 MHz` (bước sóng `~32,6 cm`) sẽ bị lệch cộng hưởng, tụt tầm đọc `< 1 m` nếu mặt lưng ốp sát cột sắt, vỏ hộp barie vàng hay trụ tôn. |
| **Khoảng thụt an toàn mép làn** | Mặt ngoài cùng của S130L thụt vào sau mép vỉa hè **`≥ 20 – 30 cm`** | Tránh gương chiếu hậu xe khách 45 chỗ ôm cua sát vỉa hè quẹt gãy đầu đọc. |

#### d) Lưu ý khảo sát thực tế cho từng cột cổng Bến xe Huế
- **Cột làn VÀO (cột thép tròn sát hộp barie vàng, trước nhà xe Minh Đức & phòng Trưởng ca):**
  1. **Kiểm tra độ cứng chống rung cột:** Cột thép tròn hiện tại khá mảnh trong khi S130L nặng hơn camera (`~1,5–2 kg`) và bản mặt vuông đón gió lớn. Sau khi gá thử, kiểm tra xem cột có bị rung khi gió thổi hoặc khi barie đóng/mở không — nếu rung sẽ làm **nhòe biển số trên Camera ALPR**, cần hàn/bắt thêm 1 thanh giằng cố định vào tường/trụ bên cạnh hoặc thay ống thép dày `Ø60–Ø76 mm`.
  2. **Kiểm tra vật cản kim loại bên hông:** Ngay sát cột có **trụ bọc tôn/alu xanh chữ "XE GIƯỜNG NẰM"** và **hộp sắt barie vàng**. Đứng tại vị trí dự kiến gắn S130L nhìn ra hướng xe vào `3–5 m` kiểm tra xem mép trụ tôn có che khuất đường ngắm thẳng (Line-of-Sight) hay không; chỉnh độ vươn giá đỡ phù hợp nhưng vẫn giữ khoảng thụt tránh gương xe khách.
  3. **Ưu thế dây dẫn:** Rất gần phòng Trưởng ca/bốt bảo vệ (`~5–8 m`), kéo dây nguồn DC 12V và cáp LAN cực ngắn, gần như không sụt áp.
- **Vị trí làn RA (cạnh trạm gạch, tủ điện đỏ & tán cây xanh — dùng khi mở rộng làn RA):**
  1. **Ưu tiên bắt trực tiếp lên mảng tường gạch:** Camera hiện đang gắn trên tường gạch rất vững chắc. Khi lắp đầu đọc thứ 2 cho làn RA, bắt giá đỡ vươn trực tiếp vào mảng tường gạch (tránh tủ điện sắt màu đỏ bên trái và cao hơn tầm che của hộp barie vàng) sẽ **không lo rung camera và ít kim loại phía sau hơn cột sắt**.
  2. **Tỉa gọn tán cây xanh:** Tán cây trên nóc trạm gạch rủ khá thấp; khi trời mưa Huế, tán lá ướt nước chắn trước mặt anten sẽ hấp thụ sóng `920 MHz` rất mạnh → bắt buộc tỉa thoáng toàn bộ cành lá nằm trong nón quét phía trước đầu đọc.
- **Mẹo kiểm tra 10 phút trước khi khoan cố định:** Nhờ 1 người giữ tạm đầu đọc đúng vị trí dự kiến trên cột (cách cột `10–15 cm`, xoay đón xe `3–5 m`), chạy thử xe mẫu qua làn VÀO (xác nhận đọc ổn định `RSSI > -70 dBm`) và cầm tem đứng tim làn RA (xác nhận không đọc tràn) rồi mới siết cứng / khoan tắc-kê.

### 3.2 Phương án dự phòng — Dựng trụ thép đứng riêng cách barie `2,5 m – 4,0 m`

Chỉ áp dụng phương án này nếu khảo sát thực tế cho thấy **cột camera hiện hữu bị cột tôn/tường che khuất đường ngắm `3–5 m`**, hoặc **không đủ không gian tránh hành trình cần barie `90°`**:

| Thông số (trụ đứng riêng) | Giá trị chuẩn | Ghi chú |
| :--- | :--- | :--- |
| **Vị trí dọc làn (D)** | Cách vạch dừng / cần barie **`2,5 m – 4,0 m`** về phía xe đi vào | Đọc kịp tem ngay khi xe vào `trigger_zone` camera (cửa sổ `±5s`). |
| **Chiều cao tâm anten (H)** | **`1,8 m – 2,2 m`** tính từ mặt đường | Đặt mép ngoài bên ghế phụ, cách mép làn `0,3–0,6 m`, có cọc tiêu chống va. |
| **Góc hướng anten** | Tilt **`15° – 25°`** · Azimuth **`15° – 25°`** hướng vào tim làn | Đón mặt xe tiến vào; không quay ngang `90°` sang làn bên cạnh. |
| **Cách ly kim loại** | Tay vươn cách thân trụ thép **`≥ 10 – 15 cm`** | Giữ nón sóng `±35°` phía trước hoàn toàn thông thoáng. |

### 3.3 Các lỗi cơ khí cần tuyệt đối tránh
1. **Dựng mặt đầu đọc thẳng đứng `90°` song song cột** → tia sóng bay xa `8–12 m` ra ngoài đường An Dương Vương hoặc sâu vào sân đậu xe buýt, gây đọc nhầm xe chưa vào làn.
2. **Dùng 1 đầu đọc chĩa ngang qua đường để bắt cả 2 làn VÀO + RA cùng lúc** → lẫn lộn chiều xe, không thể tự động quyết định đúng barie.
3. **Gắn vướng hành trình mở `90°` của cần barie hoặc để thân đầu đọc che khung hình Camera ALPR**.
4. **Bắt ốp trực tiếp mặt lưng S130L sát cột thép, vỏ hộp barie vàng hoặc vách tôn** → lệch cộng hưởng anten, tầm đọc tụt xuống `< 1 m`.
5. **Bỏ qua độ rung cột mảnh hoặc tán lá cây ướt chắn trước anten** → làm mờ ảnh camera biển số hoặc rớt đọc thẻ khi trời mưa.
6. **Siết chết toàn bộ khớp góc trước khi chạy Walk Test** → chỉ siết vừa đủ giữ trọng lượng đầu đọc, đợi hoàn tất căn góc ở **Mục 6** mới siết cứng và vạch sơn trắng cố định.

---

## 4. PHA 3 — Đấu nối nguồn điện, cáp mạng LAN & chống mưa ẩm

### 4.1 Sơ đồ đấu nối vật lý từ trụ về bốt bảo vệ

```text
   [ Đầu đọc Hopeland S130L ] (trên trụ 1.8m - 2.2m)
        |  (Đuôi cáp RJ45 + Giắc nguồn DC 12V)
        v
   ( Vòng uốn nhỏ giọt - Drip Loop, võng xuống 8-10 cm )
        |  (Đi từ đáy hộp lên qua ốc siết cáp kín nước)
        v
   [ Hộp nối kỹ thuật IP65 ] (gắn dưới cổ trụ)
        |  - Nối giắc RJ45 có chụp chống nước
        |  - Nối nguồn DC 12V (cố định bằng domino / co nhiệt)
        v
   === Ống ruột gà chống cháy / ống HDPE (cách dây điện 220V >= 10-15 cm) ===
        |                                     |
        | (Cáp mạng Cat5e/Cat6 outdoor)       | (Dây nguồn DC 12V)
        v                                     v
   [ Switch LAN trong bốt ]            [ Adapter DC 12V của S130L ]
        |                                     |
        +---> [ Laptop / PC Edge ]            +---> [ Bộ lưu điện UPS ]
        |     (IP: 192.168.1.10)
        +---> [ Camera Imou CAM_IN_01 ]
              (IP: 192.168.1.12:554)
```

### 4.2 Quy chuẩn đi dây nguồn DC 12V (chống sụt áp & an toàn điện)
- **Không đặt adapter AC-DC 12V ngoài trời mưa.** Đặt adapter bên trong bốt bảo vệ (nối vào **UPS**) rồi kéo dây DC 12V ra trụ, hoặc nếu bắt buộc kéo nguồn 220V ra trụ thì phải đặt trong **tủ điện ngoài trời kín nước IP65 có CB chống giật riêng**.
- **Chọn tiết diện dây nguồn DC 12V theo chiều dài** để tránh sụt áp khi đầu đọc phát sóng RF (sụt áp dưới `11,0 V` làm S130L tự khởi động lại liên tục hoặc rớt TCP `9090`):

| Chiều dài dây DC từ bốt ra trụ | Tiết diện dây đồng khuyến nghị | Ghi chú |
| :--- | :--- | :--- |
| Dưới `10 m` | `2 × 0,75 mm²` hoặc `2 × 1,0 mm²` | Đạt chuẩn điện áp ổn định |
| Từ `10 m – 25 m` | **`2 × 1,5 mm²`** | Hạn chế sụt áp khi phát xung RF |
| Trên `25 m` | Kéo AC 220V vào tủ IP65 tại trụ (có CB + chống sét) rồi đặt adapter tại trụ, hoặc dùng nguồn trung gian phù hợp | Không kéo dây DC 12V mỏng đi quá xa |

- **Kiểm tra cực tính trước khi cắm:** Dùng đồng hồ vạn năng đo ngay tại giắc đầu trụ xác nhận đúng **cực dương (`+12V`, lõi trong)**, **cực âm (`GND`, vỏ ngoài)** và điện áp nằm trong khoảng **`11,5 V – 12,5 V DC`** trước khi cắm vào đầu đọc.

### 4.3 Quy chuẩn đi cáp mạng LAN RJ45
- Dùng **cáp mạng Cat5e/Cat6 ngoài trời** (vỏ đen chống UV, 8 sợi đồng), bấm thẳng chuẩn **`T568B`** ở cả hai đầu, test sáng đủ 8 đèn từ `1→8` bằng hộp test mạng trước khi cấp nguồn.
- Tổng chiều dài tuyến cáp mạng từ S130L đến Switch không vượt quá **`90 m`**.
- **Không đi bó chung cáp mạng LAN và dây nguồn DC 12V sát dây điện lực 220V / dây động cơ barie** — đặc biệt lưu ý khi gắn chung cột camera nằm sát hộp barie vàng: bắt buộc tách ống ruột gà riêng, giữ khoảng cách tối thiểu **`10 – 15 cm`** để tránh nhiễu điện từ (EMI) gây rớt gói TCP `9090` mỗi lần motor barie đóng/mở.
- Dán nhãn đánh dấu 2 đầu dây tại Switch và tại hộp IP65 (ví dụ: **`RFID_IN_01 — 192.168.1.116`**).

### 4.4 Chống nước mưa, độ ẩm và chống sét (đặc thù khí hậu Huế)
- **Vòng uốn nhỏ giọt (Drip Loop — BẮT BUỘC):** Mọi sợi cáp đi vào đầu đọc và đi vào hộp nối IP65 phải được uốn võng thành hình chữ `U` thấp hơn cổ lỗ cáp **ít nhất `8 – 10 cm`** trước khi đi lên vào giắc. Tuyệt đối không để dây đi dốc từ trên cao cắm thẳng xuống giắc (nước mưa sẽ chảy men theo vỏ cáp vào ngập chân đồng RJ45).
- **Hướng lắp hộp nối IP65:** Lỗ luồn cáp phải nằm ở **mặt đáy hộp** (không khoan lỗ trên nắp hoặc đỉnh hộp), dùng ốc siết cáp (PG gland) có ron cao su và trám thêm silicon trung tính.
- **Độ kín giắc RJ45:** Gắn đủ chụp chống nước cho đầu RJ45 đuôi cáp S130L, quấn thêm 1 lớp băng keo cao su non (self-amalgamating tape) ngoài khớp nối nếu không đặt gọn được trong hộp.
- **Tiếp địa & chống sét lan truyền (khuyến nghị khi vận hành 24/7):** Trụ thép ngoài trời nên được nối tiếp địa cơ bản và bổ sung thiết bị chống sét lan truyền RJ45/nguồn DC đặt phía đầu vào bốt để bảo vệ Switch và PC Edge trong mùa mưa dông.

---

## 5. PHA 4 — Quy chuẩn dán tem UHF lên phương tiện

> ⚠️ **Lưu ý quan trọng:** Tem UHF hoạt động ở tần số `920,75 MHz`, rất nhạy với kim loại và **phim cách nhiệt tráng kim loại** trên kính lái xe con / xe điện (như VinFast VF2).

### 5.1 Quy trình dán tem 3 bước (không bóc keo dán chết ngay)
1. **Bước 1 — Dán thử bằng băng keo giấy:** Giữ nguyên lớp giấy bảo vệ keo của tem, dùng băng keo giấy cố định tạm tem tại vị trí dự kiến trên xe.
2. **Bước 2 — Đo kiểm RSSI ở 3 mốc cự ly (`2 m`, `4 m`, `6 m`):** Đưa xe vào làn và quan sát log đọc thẻ của `rfid_hardware_bridge.py` hoặc `rfid_acceptance_check.py`.
   - Thử xoay tem nằm **ngang** rồi **dọc** để chọn hướng cho giá trị RSSI mạnh nhất (yêu cầu đạt **`-45` đến `-70 dBm`** tại cự ly `3–4 m`; vượt an toàn ngưỡng lọc phần mềm `RSSI_MIN_DBM = -80,0 dBm`).
3. **Bước 3 — Vệ sinh & dán cố định:** Lau sạch kính bằng cồn/khăn khô, bóc lớp bảo vệ và miết phẳng tem một lần duy nhất (không bóc đi dán lại vì dễ gãy mạch anten bên trong tem).

### 5.2 Vị trí dán tem chuẩn theo từng loại xe
- **Ưu tiên số 1 (xe khách, xe tải, xe con không dán phim kim loại):** Mặt trong kính lái, góc trên **phía ghế phụ** (cùng phía đặt trụ RFID) hoặc ngay dưới khu vực gương chiếu hậu, **cách khung viền kim loại nóc xe và cột A ít nhất `5 – 10 cm`**.
- **Xử lý xe dán phim cách nhiệt kim loại (thường gặp trên xe con / xe điện):**
  - *Cách kiểm tra nhanh:* Đứng cầm tem **bên ngoài** kính lái cách trụ `3 m` (nếu đọc tốt `-55` đến `-68 dBm`), sau đó đưa tem **vào sát mặt trong kính lái** — nếu mất hẳn tín hiệu hoặc RSSI tụt dưới `-80 dBm` thì kính đó có phim kim loại chắn sóng.
  - *Cách khắc phục:*
    1. Chuyển tem vào **vùng chấm đen (frit area)** xung quanh chân gương chiếu hậu (vùng này thường không dán phim cách nhiệt); hoặc
    2. Dùng **tem UHF chống nước ngoài trời** dán ở **mặt ngoài chóa đèn pha** (bên phía trụ RFID) hoặc mặt kính đèn không có lớp phủ kim loại.
- **Gán mã EPC vào hệ thống:** Sau khi dán xong, đăng ký mã EPC thật cho đúng biển số xe trong Web Admin (**Quản lý đội xe → Gán tem RFID**) hoặc đồng bộ bảng `rfid_tags` (`tag_status = 'active'`, xe `is_active = true`). Tem chưa đăng ký sẽ bị hệ thống đánh dấu `unregistered` và **không tự mở barie**.

---

## 6. PHA 5 — Căn chỉnh góc anten & kiểm tra chống đọc tràn làn

Sau khi đã gắn đầu đọc lên trụ (siết ốc vừa đủ giữ góc) và cấp nguồn/LAN thành công, thực hiện 3 bài test thực địa sau trước khi khóa chết bu-lông:

### 6.1 Bài test 1 — Vùng đọc dọc làn VÀO (Walk Test & Drive Test)
1. Bật `rfid_hardware_bridge.py` (hoặc chạy `rfid_acceptance_check.py --seconds 60`) để xem log EPC + RSSI trực tiếp.
2. Cầm tem mẫu (cao khoảng `1,4 m` ngang tầm kính lái) đi bộ dọc tim làn VÀO từ ngoài vào sát barie, sau đó chạy thử xe thật tốc độ **`5 – 15 km/h`**.
3. **Yêu cầu ĐẠT:**
   - Bắt đầu đọc ổn định khi đầu xe cách barie khoảng **`4,0 m – 6,0 m`** và duy trì đọc tốt đến sát vạch dừng (**`2,0 m – 3,0 m`**).
   - Đỉnh RSSI nằm trong khoảng **`-45` đến `-70 dBm`** (ổn định, không nhảy chập chờn dưới `-80 dBm`).
   - Không có điểm mù khi xe đi lệch trái/phải trong khổ làn VÀO.

### 6.2 Bài test 2 — Chống đọc tràn làn kế bên (Cross-Read Test — BẮT BUỘC)
1. Cầm tem mẫu (hoặc chạy xe mẫu) đi dọc theo **tim làn RA** (làn liền kề sát bên).
2. **Yêu cầu ĐẠT:** Đầu đọc làn VÀO **không bắt được tem** từ làn RA (hoặc nếu tia rìa chạm nhẹ thì RSSI phải `< -80 dBm` để bộ lọc loại bỏ hoàn toàn).
3. **Cách tinh chỉnh nếu bị đọc tràn sang làn RA (làm theo thứ tự từ ưu tiên 1 → 3):**
   - **Cách 1 (Cơ khí — ưu tiên nhất):** Tăng góc chúc xuống (Tilt) thêm **`3° – 5°`** (ví dụ từ `15°` lên `20°–25°`) để cắt bớt tia sóng vươn ngang.
   - **Cách 2 (Cơ khí):** Xoay ngang (Azimuth) khép thêm về phía đón xe dọc theo trục làn VÀO (giảm hướng bắn ngang cắt qua dải phân cách).
   - **Cách 3 (Công suất RF):** Hạ dần `RFID_S130L_POWER_DBM` theo từng nấc **`20 → 18 → 16 dBm`** trong `.env`, khởi động lại bridge rồi đo lại cả **Bài test 1** (làn VÀO vẫn phải đạt `3–4 m`) và **Bài test 2** (làn RA sạch cross-read).

### 6.3 Chốt góc cơ khí & đánh dấu
Khi cả hai bài test đều ĐẠT:
- Siết chặt hoàn toàn toàn bộ ốc U-bolt và bu-lông khớp xoay Tilt/Azimuth.
- Dùng **bút sơn trắng kẻ một đường vạch thẳng cắt ngang khớp xoay** trên giá đỡ và thân trụ. Trong quá trình vận hành, nhân viên chỉ cần nhìn vạch sơn này để biết ngay sau gió bão hay va chạm đầu đọc có bị xoay lệch góc hay không.

---

## 7. PHA 6 — Đồng bộ cấu hình phần mềm & Cổng Go-Live 12 mắt xích

### 7.1 Cấu hình chuẩn trong `kiosk_rental/.env` (đã xác minh trên máy thật)

```dotenv
# === CẤU HÌNH ĐẦU ĐỌC RFID HOPELAND S130L (LÀN VÀO) ===
RFID_GATE_TYPE=in
RFID_READER_CODE=RFID_IN_01
RFID_DRIVER=s130l
RFID_TRANSPORT=tcp
RFID_TCP_HOST=192.168.1.116
RFID_TCP_PORT=9090

# Chế độ đọc & cấu hình RF hợp quy VN (TT 08/2021/TT-BTTTT)
RFID_S130L_ACTIVE_MODE=0
RFID_S130L_CONFIGURE_RF=1
RFID_S130L_RF_REGION=3
RFID_S130L_WORK_FREQ_CHANNEL=36
RFID_S130L_POWER_DBM=20
RFID_S130L_ANTENNA_GAIN_DBI=9.0
```

> **Lưu ý cấu hình bắt buộc liên quan:**
> - Đảm bảo `GATE_BARRIER_DRIVER=http_relay`, `GATE_BARRIER_IN_URL=http://127.0.0.1:8787/barrier`, `GATE_BARRIER_RELAY_TOKEN` khớp giữa Laravel và `http_relay_server.py`.
> - Đảm bảo `RFID_READER_CODE=RFID_IN_01` khớp chính xác với cột `reader_code` trong bảng `gate_readers` (không dùng `READER_IN_01`).
> - Sau mọi thay đổi `.env`, bắt buộc xóa cache cấu hình Laravel:
>   ```powershell
>   Set-Location kiosk_rental
>   php artisan config:clear
>   ```

### 7.2 Khởi chạy Bridge & kiểm tra cổng Go-Live 12 mắt xích
1. Đảm bảo MySQL, Laravel (`:8000`) và `http_relay_server.py` (`:8787`) đã chạy.
2. Khởi chạy cầu nối RFID tại thư mục gốc `Kiosk_Rental_System\`:
   ```powershell
   python -u scripts/rfid_hardware_bridge.py
   ```
3. Chạy **cổng kiểm tra Go-Live 12 mắt xích** (bắt buộc trước khi cho xe qua cổng):
   ```powershell
   python scripts/edge_preflight_check.py --gate in
   ```
   - **Tiêu chuẩn ĐẠT:** Cả 12/12 mắt xích đều `[ĐẠT]` và dòng cuối in **`KẾT LUẬN: ĐẠT` (exit code `0`)**.
4. Mở **`http://127.0.0.1:8000/admin/gate-monitor`**: kiểm tra thẻ thiết bị **`RFID_IN_01`** hiển thị trạng thái **Online** (bridge tự gửi heartbeat mỗi `30s` về `/api/v1/rfid/heartbeat`).

### 7.3 Chuyển đổi thí điểm 1 đầu đọc sang test làn RA (khi cần)
Trong giai đoạn thí điểm dùng chung 01 máy S130L cho cả hai chiều, để chuyển sang test làn RA chỉ cần đổi tạm biến môi trường trong cửa sổ PowerShell chạy bridge (không cần sửa mạch):

```powershell
$env:RFID_GATE_TYPE="out"
$env:RFID_READER_CODE="RFID_OUT_01"
python -u scripts/rfid_hardware_bridge.py
```

*(Lưu ý: Kiểm tra lại `python scripts/edge_preflight_check.py --gate out` và nhớ kiểm tra an toàn barie làn RA theo `docs/HUONG_DAN_DAU_NOI_RELAY_REMOTE.md` mục 8 trước khi cho xe chạy thật.)*

---

## 8. Phương án chuẩn bị & mở rộng lên 2 đầu đọc cố định (Làn VÀO + Làn RA)

Khi bến xe trang bị thêm **đầu đọc S130L thứ 2** cho làn RA để vận hành song song 2 làn độc lập 24/7, cần tuân thủ 4 hạng mục chuẩn bị dưới đây:

### 8.1 Chuẩn bị hạ tầng ngay từ đợt thi công 1 làn
- **Tại bốt bảo vệ:** Dùng Switch LAN tối thiểu **8 cổng** (dư cổng cho `PC Edge`, `CAM_IN_01`, `CAM_OUT_01`, `RFID_IN_01`, `RFID_OUT_01` và 1 cổng dự phòng bảo trì).
- **Ống luồn cáp ngầm/nổi:** Nếu phải đào rãnh cắt đường hoặc đi máng cáp qua làn, nên đặt sẵn **ống dự phòng Ø25–Ø32 mm có dây mồi** sang vị trí trụ làn RA để đỡ đục phá lần 2.

### 8.2 Quy hoạch IP & định danh 2 đầu đọc
| Thiết bị | `reader_code` | `gate_type` | Địa chỉ IP tĩnh | Cổng TCP | Kênh RF khuyến nghị |
| :--- | :--- | :---: | :--- | :---: | :--- |
| Đầu đọc làn VÀO | `RFID_IN_01` | `in` | `192.168.1.116` | `9090` | **Kênh `36` (`920,75 MHz`)** |
| Đầu đọc làn RA | `RFID_OUT_01` | `out` | `192.168.1.117` | `9090` | **Kênh `39` (`922,25 MHz`)** |

> ⚠️ **Lưu ý tránh trùng IP:** Đầu đọc mới xuất xưởng cũng có thể mang IP mặc định `192.168.1.116`. Bắt buộc cắm riêng máy mới vào Laptop, đổi IP tĩnh sang **`192.168.1.117`** bằng phần mềm cấu hình của hãng rồi chạy `rfid_acceptance_check.py --host 192.168.1.117 --port 9090` trước khi cắm chung Switch với máy số 1.

### 8.3 Bố trí cơ khí & phân kênh RF chống nhiễu chéo giữa 2 anten
1. **Tận dụng lợi thế 2 mặt anten quay ngược chiều nhau (theo sơ đồ Mục 3.1a):**
   - Lắp 2 đầu đọc tại **hai mép ngoài của hai làn** (cột camera làn VÀO cạnh Minh Đức & tường gạch làn RA cạnh trạm kỹ thuật): mặt anten `RFID_IN_01` quay **ra phía ngoài đường** đón xe vào, mặt anten `RFID_OUT_01` quay **vào phía trong sân bến** đón xe ra.
   - Do hai anten quay lưng ngược chiều nhau và cách nhau trọn chiều rộng 2 làn xe (`≥ 6–8 m`), nhiễu chéo vật lý giữa 2 đầu đọc giảm xuống mức thấp nhất. *(Nếu dùng phương án trụ riêng, đặt 2 trụ lệch nhau dọc làn `≥ 2–3 m` và không chĩa thẳng mặt vào nhau.)*
2. **Phân tách kênh tần số trong dải hợp quy VN (`918,4–923,0 MHz`):**
   Theo công thức trong `scripts/rfid_hardware_bridge.py` (`902,75 + channel × 0,5 MHz`), các kênh FCC hợp quy tại Việt Nam gồm 9 kênh liên tiếp:

   | Kênh FCC | Tần số (MHz) | Gợi ý phân bổ |
   | :---: | :---: | :--- |
   | `32` | `918,75` | Dự phòng |
   | `33` | `919,25` | Có thể dùng cho làn RA (cách `ch 36` là `1,5 MHz`) |
   | `34` | `919,75` | Dự phòng |
   | `35` | `920,25` | *(Tránh đặt sát `ch 36`)* |
   | **`36`** | **`920,75`** | **Làn VÀO (`RFID_IN_01` — đang dùng)** |
   | `37` | `921,25` | *(Tránh đặt sát `ch 36`)* |
   | `38` | `921,75` | Dự phòng |
   | **`39`** | **`922,25`** | **Làn RA (`RFID_OUT_01` — khuyến nghị, cách `ch 36` đúng `1,5 MHz`)** |
   | `40` | `922,75` | Dự phòng |

   Việc tách cách nhau **`≥ 1,5 MHz`** (giữa `ch 36` và `ch 39` hoặc `ch 33`) kết hợp công suất `≤ 20 dBm` giúp 2 đầu đọc hoạt động đồng thời mà không gây nhiễu đồng kênh (co-channel interference).

### 8.4 Vận hành 24/7 bằng Windows Service (NSSM)
Khi chạy cố định 2 làn, đăng ký 2 tiến trình bridge độc lập (`RFID_IN_01` và `RFID_OUT_01`) thông qua `scripts/install_edge_services_nssm.ps1` (luôn chạy thử cờ `-DryRun` trước):
- Mỗi service nhận bộ biến môi trường riêng qua `AppEnvironmentExtra` (`RFID_GATE_TYPE`, `RFID_READER_CODE`, `RFID_TCP_HOST`, `RFID_S130L_WORK_FREQ_CHANNEL`).
- Giữ nguyên nguyên tắc fail-safe: làn VÀO cho phép mở offline theo whitelist SQLite khi mất mạng (`edge_offline_resolver.py`), **làn RA giữ khoá `RFID_OFFLINE_ALLOW_EXIT=0`** để chống thất thoát cước.

---

## 9. Bảng xử lý sự cố nhanh tại hiện trường

| Hiện tượng tại hiện trường | Nguyên nhân gốc hay gặp nhất | Cách kiểm tra & khắc phục ngay |
| :--- | :--- | :--- |
| Không `ping` được `192.168.1.116` | Laptop đang bật VPN (`vgate0`), chưa đặt IP tĩnh `192.168.1.10`, bấm sai hạt mạng RJ45, hoặc mất nguồn 12V tại trụ | Tắt VPN; kiểm tra LED cổng Switch; test cáp 8 sợi; đo điện áp DC 12V tại giắc trụ bằng đồng hồ vạn năng |
| Ping thông nhưng TCP `9090` timeout / rớt liên tục | Một phần mềm Demo của hãng đang giữ kết nối TCP tới S130L, hoặc sụt áp dây nguồn DC làm máy tự reboot | Tắt phần mềm Demo/SDK của hãng (S130L giới hạn kết nối TCP đồng thời); đo điện áp DC ngay lúc đọc thẻ xem có tụt dưới `11,0 V` không |
| Đầu đọc chạy nhưng tầm đọc rất ngắn (`< 1 m`) | Mặt lưng đầu đọc ốp sát cột thép/mái tôn, hoặc công suất bị hạ quá thấp | Lắp tay vươn đẩy đầu đọc **cách trụ thép ≥ 10–15 cm**; kiểm tra không có vật kim loại chắn trước mặt anten; kiểm tra `RFID_S130L_POWER_DBM` |
| Giơ tem ngoài xe đọc tốt (`-55 dBm`), đưa vào sau kính lái lại mất tín hiệu | Kính lái xe dán phim cách nhiệt tráng kim loại chắn sóng `920 MHz` | Chuyển tem vào vùng chấm đen (**frit area**) gần gương chiếu hậu, hoặc đổi sang tem UHF ngoài trời dán mặt ngoài chóa đèn pha |
| Xe đi ở làn RA nhưng `RFID_IN_01` vẫn đọc nhầm (`cross-read`), hoặc đọc nhầm xe chạy ngoài đường / xe buýt đậu sâu trong sân | Mặt anten dựng quá thẳng (`Tilt < 10°`), xoay quá ngang sang làn bên, hoặc công suất `20 dBm` hơi mạnh với mặt bằng hiện trường | Tăng góc cúi xuống lên **`18°–25°`**; xoay azimuth đón đúng vùng `3–5 m` trước barie; giảm dần `RFID_S130L_POWER_DBM` về `18` hoặc `16 dBm` rồi test lại |
| Camera ALPR bị nhòe/rung biển số sau khi gắn thêm S130L lên cột camera | Cột thép tròn hiện hữu hơi mảnh, tải thêm đầu đọc (`~1,5–2 kg`) bị rung khi gió hoặc khi barie đóng/mở | Hàn/bắt thêm **thanh giằng cố định cột** vào tường/trụ bên cạnh, hoặc chuyển sang ống thép dày `Ø60–Ø76 mm` |
| Trời mưa đọc kém hẳn ở cột làn RA | Tán lá cây ướt nước phía trước mặt anten hấp thụ sóng `920 MHz`, hoặc nước mưa thấm giắc RJ45 | Tỉa thoáng toàn bộ cành lá trong nón sóng trước mặt anten; kiểm tra lại hộp IP65 và drip loop |
| Script nghiệm thu báo lỗi vùng tần số / vượt trần ERP | Đầu đọc bị reset về chế độ `Auto` (`924,75–925,75 MHz`) hoặc công suất `30 dBm` | Kiểm tra `.env` có `RFID_S130L_CONFIGURE_RF=1`, `RFID_S130L_RF_REGION=3`, `RFID_S130L_WORK_FREQ_CHANNEL=36`, `RFID_S130L_POWER_DBM=20`; chạy bridge rồi nghiệm thu lại |
| Bridge đọc được EPC nhưng API trả về HTTP **`401`** | Thiếu/lệch `GATE_DEVICE_API_KEY` trong `kiosk_rental/.env` hoặc chưa `php artisan config:clear` | Đối chiếu `GATE_DEVICE_API_KEY`, chạy `php artisan config:clear`, chạy lại `python scripts/edge_preflight_check.py --gate in` |
| Bridge gửi `200 OK` nhưng Dashboard không hiện `RFID_IN_01` Online | Sai `RFID_READER_CODE` (để `READER_IN_01` thay vì `RFID_IN_01`) nên tạo reader "ma" | Kiểm tra `SELECT reader_code FROM gate_readers;` và đặt khớp chính xác `RFID_READER_CODE=RFID_IN_01` |

---

## 10. Phiếu Checklist & Biên bản nghiệm thu lắp đặt tại trụ

**Ngày lắp đặt:** `____ / ____ / 2026` · **Vị trí cổng:** `Cổng số 1 — Bến xe Huế`  
**Mã thiết bị:** `RFID_IN_01` · **Model / MAC:** `Hopeland S130L / 04-EE-E8-1E-4E-BC` · **IP:** `192.168.1.116:9090`

### 10.1 Thông số đo thực tế tại trụ (điền khi thi công)

| Hạng mục đo kiểm | Tiêu chuẩn yêu cầu | Giá trị đo thực tế | Đạt? |
| :--- | :--- | :--- | :---: |
| Chiều cao tâm anten tính từ mặt đường | `1,8 m – 2,2 m` | `________ m` | `[ ]` |
| Khoảng cách tới Camera ALPR / hành trình cần barie `90°` | `≥ 25–30 cm` / **Không va chạm & không che FOV** | `________ cm` | `[ ]` |
| Khoảng thụt an toàn sau mép vỉa hè (tránh gương xe 45 chỗ) | `≥ 20 – 30 cm` | `________ cm` | `[ ]` |
| Khoảng cách ly mặt lưng anten tới thân cột thép | `≥ 10 – 15 cm` | `________ cm` | `[ ]` |
| Góc cúi xuống (Tilt) / Xoay đón xe trước barie (Azimuth) | `15°–20°` / `25°–40°` *(trụ riêng: `15°–25°` / `15°–25°`)* | `____°` / `____°` | `[ ]` |
| Điện áp DC đo tại giắc đầu cột (khi có tải) | `11,5 – 12,5 V DC` | `________ V` | `[ ]` |
| Kết quả `rfid_acceptance_check.py` (6 bước) | `6/6 ĐẠT` (`ch 36 = 920,75 MHz`, `≤ 20 dBm`) | `________` | `[ ]` |
| Vùng đọc làn VÀO & RSSI đỉnh (tại `2 m` / `4 m` / `6 m` trước barie) | Bắt ổn định `3–5 m`, `RSSI > -70 dBm` | `___` / `___` / `___ dBm` | `[ ]` |
| Test chống đọc tràn làn RA & xe đậu/chạy ngoài đường xa | Không đọc (hoặc `< -80 dBm`) | `________` | `[ ]` |
| Kết quả `edge_preflight_check.py --gate in` | `12/12 ĐẠT` (exit `0`) | `________` | `[ ]` |

### 10.2 Checklist hoàn thiện trước khi bàn giao vận hành
- [ ] Đã kiểm tra bàn nguội (`6/6 ĐẠT`) và lưu biên bản tại `docs/nghiem_thu_rfid/`.
- [ ] Đã nâng/hạ thử cần barie hết hành trình **`90°`** xác nhận đầu đọc không va chạm, không che góc nhìn Camera ALPR và cột không rung làm mờ ảnh.
- [ ] Cáp LAN & dây nguồn DC đi ống riêng, tách xa dây điện `220V` của motor barie `≥ 10–15 cm`.
- [ ] Giắc RJ45 và giắc nguồn DC nằm gọn trong hộp nối IP65 gắn dưới cổ trụ; đã tạo **drip loop** chống nước mưa chảy dọc dây.
- [ ] Adapter nguồn DC 12V đặt khô ráo trong phòng Trưởng ca / bốt bảo vệ và cắm qua **UPS**.
- [ ] Đã siết cứng toàn bộ bu-lông trụ/giá đỡ và **vạch sơn trắng** đánh dấu khớp góc anten.
- [ ] Đã kiểm tra mặt đầu đọc soi đúng hướng xe vào (quy tắc mặt gương), đọc ổn định tốc độ `5–15 km/h` và không đọc nhầm làn RA hay xe ngoài đường.
- [ ] Thiết bị `RFID_IN_01` hiển thị **Online** ổn định trên `/admin/gate-monitor`.

**Kỹ thuật lắp đặt:** `________________________` &nbsp;&nbsp;&nbsp;&nbsp; **Đại diện vận hành Bến xe:** `________________________`
