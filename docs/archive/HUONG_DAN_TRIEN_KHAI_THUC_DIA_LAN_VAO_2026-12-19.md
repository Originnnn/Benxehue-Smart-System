> 📦 **ARCHIVED 2026-12-22 (Phase 6 — P6-0.5):** tài liệu này là kịch bản cũ cho **làn VÀO** (trước 19/12), **chưa từng triển khai**. Giữ lại làm lịch sử; **không dùng để đấu dây**. Bảng đấu dây duy nhất hiện hành: [docs/WIRING.md](../WIRING.md).

# SỔ TAY TRIỂN KHAI & KIỂM THỬ THỰC ĐỊA LÀN VÀO (`CAM_IN_01` + `RFID_IN_01`)

> ⚠️ **KỊCH BẢN CŨ — CHƯA TRIỂN KHAI, KHÔNG DÙNG CHO ĐẤU DÂY HIỆN TẠI (cập nhật 22/12/2026).** Tài liệu này viết cho phương án relay phục vụ **làn VÀO** (trước 19/12) và **chưa từng triển khai thực địa**. Hiện trạng duy nhất: relay LCUS-2 **chỉ làn RA**, chung **COM13**: **CH1 = mở barie làn RA**, **CH2 = đóng barie làn RA**; làn VÀO chỉ xử lý nghiệp vụ, **không nối relay**. Đấu dây theo [HUONG_DAN_DAU_NOI_RELAY_REMOTE.md](../HUONG_DAN_DAU_NOI_RELAY_REMOTE.md); kiến trúc: [ARCHITECTURE.md](../../ARCHITECTURE.md); auto-close: [AUTO_CLOSE_LAN_RA_NOTES.md](../AUTO_CLOSE_LAN_RA_NOTES.md).

> **Đối tượng áp dụng:** Triển khai thực tế & kiểm thử kỹ thuật làn **VÀO (`in`)** tại Bến xe Huế với xe điện **VinFast VF2 (`75A-197.90`)**.  
> **Cấu hình phần cứng đã chốt:**
> - **Camera IP:** Imou **5MP (3K `2880×1620` @ 20 FPS — đang dùng mức cao nhất trong 3 mức `5MP / 3MP / 720p`)** — lắp cố định lên trụ thép/mái che, cấu hình mạng LAN theo `kiosk_rental/.env` (`192.168.1.12:554`).
> - **Đầu đọc RFID UHF:** Hopeland S130L bản **TCP/IP (RJ45, IP mặc định `192.168.1.116`, cổng `9090`)** + tem UHF dán kính (`E2801190A50300630EE489E7` đã nghiệm thu 6/6 ĐẠT, khoá kênh `36 = 920.75 MHz`, `20 dBm`, `RFID_S130L_ACTIVE_MODE=0`).
> - **Hạ tầng mạng & máy tính:** 01 Laptop/PC duy nhất tại bốt + Switch/Router LAN đi dây cáp mạng RJ45 chung lớp mạng (`192.168.1.x`).
> - **Điều khiển Barie:** Module **LCUS-2 (2 relay 5V USB Type-C)** dùng chung 1 cổng COM (`CH1 = Mở làn RA`, `CH2 = Đóng làn RA` — hiện trạng 19/12; làn VÀO **không** nối relay; xem banner đầu tài liệu), kế hoạch thực địa **đấu nối vào mạch remote không dây của Bến xe Huế** (nhấp xung `RELAY_PULSE_SEC=0.5s` vào nút MỞ tương ứng 2 cổng).
> - **Phương tiện test:** `75A-197.90` (xe con, biển trắng, xanh lá nhạt — đã đăng ký kèm thẻ thật `E2801190A50300630EE489E7` trong CSDL chính thức **MySQL `kiosk_rental_system`**).
> - **Môi trường hiện tại:** Toàn bộ hệ thống (`https://benxehue.cloud` / Cloudflare Tunnel / Nginx+PHP-FPM) hiện đang chạy và kiểm thử **trên local** với **MySQL `kiosk_rental_system`**.

---

## 1. Sơ đồ Kết nối & Quy hoạch IP / Cổng Dịch vụ

### 1.1 Sơ đồ vật lý & mạng LAN tại hiện trường

```text
                       [ Router / Switch LAN (192.168.1.1) ]
                        /               |                 \
           (Cáp RJ45)  /     (Cáp RJ45) |        (Cáp RJ45) \
                      v                 v                    v
        +-------------------+  +-------------------+  +-------------------------+
        | Imou 5MP (3K)     |  | Hopeland S130L    |  | Laptop / PC tại bốt     |
        | IP: 192.168.1.12  |  | IP: 192.168.1.116 |  | IP: 192.168.1.10        |
        | RTSP Port: 554    |  | TCP Port: 9090    |  | - MySQL       (:3306)   |
        | Nguồn: DC 12V     |  | Nguồn: DC 12V/PoE |  | - Laravel API (:8000)   |
        +-------------------+  +-------------------+  | - Stream MJPEG(:8554)   |
                                                      | - AI ALPR     (Python)  |
                                                      | - RFID Bridge (Python)  |
                                                      | - HTTP Relay  (:8787)   |
                                                      +-----------+-------------+
                                                                  | (Cáp USB Type-C)
                                                                  v
                                                      +-------------------------+
                                                      | USB Relay LCUS-2 (2 CH) |
                                                      | Cổng: COM13 (9600 8N1)  |
                                                      | CH1=Mở RA, CH2=Đóng RA  |
                                                      | [ĐẤU REMOTE KHÔNG DÂY]  |
                                                      +-------------------------+
```

### 1.2 Bảng quy hoạch địa chỉ chuẩn (khuyến nghị đặt IP tĩnh / DHCP Reservation)

| Thành phần | Địa chỉ IP / Cổng | Ghi chú bắt buộc |
| :--- | :--- | :--- |
| Router / Gateway | `192.168.1.1` | Subnet Mask `255.255.255.0` |
| Laptop / PC tại bốt | `192.168.1.10` | Nối dây RJ45 vào Switch; tắt Firewall chặn cổng nội bộ nếu cần |
| Camera Imou `CAM_IN_01` | `192.168.1.12` · Port `554` | Khớp cấu hình mặc định trong `stream_server.py` và `VehicleAndRfidSeeder` |
| Đầu đọc RFID `RFID_IN_01` | `192.168.1.116` · Port `9090` | Đã nghiệm thu 6/6 ĐẠT (`docs/nghiem_thu_rfid/s130l.md`); khoá kênh `36 = 920.75 MHz`, `20 dBm`, `ACTIVE_MODE=0` |
| Backend Laravel + Gate Monitor | `http://127.0.0.1:8000` | Giao diện trực ban: `/admin/gate-monitor` (heartbeat RFID mỗi 30s qua `/api/v1/rfid/heartbeat`) |
| RTSP→MJPEG Stream Server | `http://127.0.0.1:8554` | Snapshot: `/snapshot/CAM_IN_01` · Overlay: `/overlay/CAM_IN_01` |
| HTTP Relay Bridge | `http://127.0.0.1:8787/barrier` | Xác thực `Bearer GATE_BARRIER_RELAY_TOKEN` |
| USB Relay CH340 (`LCUS-2` Type-C) | `COM13` (`CH1=mở làn RA`, `CH2=đóng làn RA`, xung `0.5s`) | Baudrate `9600`; CH1 `A0 01 01 A2`/`A0 01 00 A1`, CH2 `A0 02 01 A3`/`A0 02 00 A2` — đấu vào remote không dây |

### 1.3 Checklist Chuẩn bị Riêng cho Laptop Kiểm thử (đo thực tế trên máy)
Laptop đang dùng (`AMD Ryzen 5 5600H` + `NVIDIA RTX 3050 4GB`, `RAM 13.9 GB`, `Realtek PCIe GbE`, `Python 3.14.2`, `onnxruntime DirectML`, `MySQL :3306`) đã đạt chuẩn phần cứng AI và đã test thành công `COM13`, **nhưng bắt buộc thực hiện 5 mục sau trước khi cắm dây test ngoài hiện trường**:

1. **Tắt VPN `vgate0` (`Rust Wintun Tunnel`):** VPN đang chạy có thể chiếm route và chặn gói tin vào lớp LAN nội bộ `192.168.1.0/24` (làm timeout RTSP Imou và TCP `9090` của S130L). Tắt hoàn toàn VPN trong suốt buổi test.
2. **Gán IP tĩnh cho cổng `Ethernet` (*Realtek PCIe GbE*) mà KHÔNG đặt Default Gateway:**
   - Mở *Network Connections* → `Ethernet` → *Internet Protocol Version 4 (TCP/IPv4)*:
     - **IP address:** `192.168.1.10`
     - **Subnet mask:** `255.255.255.0`
     - **Default gateway:** *(để trống)*
     - **DNS server:** *(để trống)*
   - *Lợi ích:* Dù ra bãi chỉ cắm **Switch thường (không có Router DHCP)** thì laptop vẫn giao tiếp thẳng với Imou (`192.168.1.12`) và S130L (`192.168.1.190`), đồng thời vẫn giữ nguyên Internet qua Wi-Fi/4G (`10.39.227.x`).
   - *Lưu ý thêm cho Imou:* Nếu ra bãi chỉ mang Switch (không có Router Wi-Fi), **bắt buộc kích hoạt & gán sẵn IP tĩnh `192.168.1.12` cho Imou ở nhà/văn phòng trước** rồi mới mang ra trụ.
3. **Giải phóng RAM trước khi bật 5 tiến trình:** Laptop hiện chỉ còn trống `~3.6 GB / 13.9 GB`. Trước khi chạy full stack (MySQL + Laravel + Stream 2K + AI ALPR DirectML + RFID + Chrome), đóng toàn bộ ứng dụng nặng (MuMuPlayer, VirtualBox, IDE/tab trình duyệt thừa) để có **≥ 6 GB RAM trống**.
4. **Cắm nguồn điện & tắt chế độ ngủ cổng USB:**
   - Cắm sạc laptop (hoặc chuyển *Power Mode* sang **Best Performance**) để RTX 3050 chạy đủ xung.
   - Đặt *Screen / Sleep* = **Never** và tắt **USB Selective Suspend** trong *Edit Power Plan → Advanced* để Windows không tự ngắt nguồn cổng USB `COM13` khi đang trực cổng.
5. **Cố định lỗ USB của Relay `COM13` & lưu ý driver `3.9.2024.9`:**
   - Mạch hiện tại trên `COM13` (`USB-SERIAL CH340`, driver `3.9.2024.9`) đã **test xung `0.5s` thành công** (`A00101A2` → `A00100A1`). Luôn cắm đúng lỗ USB hiện tại để Windows giữ nguyên tên `COM13`.
   - Nếu sau này cắm lại gặp lỗi `WinError 31` (`SetCommState`), chạy ngay `fix_relay_com13.bat` ở thư mục gốc để hạ về driver **v3.4 WHQL**.

---

## 2. PHA 1 — Kiểm tra "bàn nguội" (Bench Test) TRƯỚC khi leo trụ lắp cố định

> ⚠️ **Nguyên tắc vàng ngoài hiện trường:** Phải cấu hình xong IP, mật khẩu RTSP, nghiệm thu đầu đọc S130L, lấy mã EPC thật và test nhảy Relay **ngay trên mặt bàn** rồi mới mang Camera + RFID lên trụ khoan bắt vít. Làm ngược lại sẽ rất vất vả khi phải leo tháo thiết bị xuống sửa.

### Bước 2.1 — Kiểm tra Module USB Relay CH340 (không tải)
1. Cắm module USB Relay CH340 vào cổng USB của Laptop (giữ cố định 1 cổng USB vật lý để Windows không đổi số COM).
2. Mở PowerShell tại thư mục gốc dự án `Kiosk_Rental_System\` và quét cổng COM:
   ```powershell
   python scripts/test_relay.py --action scan
   ```
3. Ghi lại tên cổng COM của thiết bị `USB-SERIAL CH340` (ví dụ `COM13` hoặc `COM5`).
4. Bắn thử 1 xung `0.5s` trực tiếp xuống mạch (thay `COM13` bằng cổng COM vừa thấy):
   ```powershell
   python scripts/test_relay.py --port COM13 --action pulse --duration 0.5
   ```
   - **Đạt khi:** Nghe rõ 2 tiếng **"tạch – tạch"** cách nhau `0.5s` và đèn LED trạng thái trên board relay sáng rồi tắt.
   - **Nếu báo `WinError 31` / `PermissionError` (lỗi driver CH340 v3.9):** Chạy file `fix_relay_com13.bat` ở thư mục gốc (hoặc `scripts/ch341_pilinux/CH341SER-master/SETUP.EXE`) để hạ về driver **v3.4 WHQL**, rút cắm lại USB rồi test lại.

### Bước 2.2 — Nghiệm thu & cấu hình Đầu đọc RFID Hopeland S130L
1. Cấp nguồn `12V DC` (hoặc PoE nếu đúng bản PoE) cho đầu đọc S130L và cắm dây mạng RJ45 vào Switch chung với Laptop.
2. Xác định IP hiện tại của đầu đọc (xem tem đáy thiết bị, bảng DHCP trên Router, hoặc phần mềm demo đi kèm của hãng) và đặt IP tĩnh về **`192.168.1.190`**, cổng TCP **`9090`**.
3. Chạy script nghiệm thu 6 bước (bắt buộc theo `PITFALL-EDGE-02` vì hãng không cung cấp tài liệu giao thức thô):
   ```powershell
   python scripts/rfid_acceptance_check.py --host 192.168.1.190 --port 9090 --seconds 20 --out docs/nghiem_thu_rfid
   ```
   - Trong lúc script chạy bước 6 (20 giây), **đưa lần lượt 2 tem UHF** ra trước mặt anten đầu đọc ở cự ly 1m và 3m:
     - **Tem #1:** Dành để dán lên xe thử nghiệm **`75A-197.90`**.
     - **Tem #2:** Tem dự phòng dùng để test kịch bản lệch thẻ (`mismatch`).
4. Kiểm tra kết quả in ra & biên bản trong `docs/nghiem_thu_rfid/`:
   - **Bắt buộc đạt:** Ping OK, TCP `9090` OK, đọc được chuỗi **EPC** (ví dụ `E280...`) và giá trị **RSSI** (phải lớn hơn `-80 dBm` ở cự ly 1–3m; nếu RSSI ra số dương bất thường thì dừng lại báo để đối chiếu log `raw_frames`).
   - **Băng tần & công suất hợp quy Việt Nam (Thông tư 08/2021/TT-BTTTT):**
     - Dải tần hợp quy: **918,4–923 MHz**, trần phát xạ **≤ 500 mW ERP** (với anten 9 dBi tích hợp, công suất đầu ra **tối đa `20 dBm`**, tuyệt đối không nâng lên `30 dBm`).
     - Giữ nguyên **`RFID_S130L_CONFIGURE_RF=0`** trong `.env` để bridge không tự ghi đè vùng tần số của máy.
   - **Ghi chép lại chính xác 2 mã EPC thật:** `EPC_XE_TEST` (Tem #1) và `EPC_LECH_THE` (Tem #2).

### Bước 2.3 — Cấu hình Camera Imou Bullet 2E (`IPC-F42FP`) & kiểm tra luồng RTSP
1. Cấp nguồn `12V DC` cho Camera Imou Bullet 2E và cắm **cáp mạng RJ45** vào Switch LAN (không dùng Wi-Fi để tránh giật/rớt frame RTSP).
2. Kích hoạt camera bằng ứng dụng **Imou Life** (trên điện thoại cùng Wi-Fi Router):
   - Quét mã QR mặt dưới camera, giữ lại **Safety Code** (8 ký tự trên tem nhãn thiết bị — đây là mật khẩu RTSP mặc định).
   - Nếu đổi mật khẩu thiết bị mới, **tránh dùng các ký tự đặc biệt** (`@`, `#`, `:`, `/`, `?`) hoặc nếu có `@` phải mã hóa URL thành `%40` trong chuỗi RTSP (ví dụ `@Admin123` → `%40Admin123`).
   - Vào cài đặt Router đặt **DHCP Reservation (gán IP tĩnh theo MAC)** cho Imou là **`192.168.1.12`**.
   - Trong app Imou Life / ConfigTool (Dahua): đảm bảo đã bật **RTSP / Local Network Access** (port `554`).
3. Kiểm tra luồng RTSP 2K Main Stream (`subtype=0`) trực tiếp trên Laptop bằng lệnh Python nhanh (thay `<PASS>` bằng Safety Code / mật khẩu của camera):
   ```powershell
   python -c "import cv2; cap=cv2.VideoCapture('rtsp://admin:<PASS>@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0'); ok,f=cap.read(); print('RTSP_OK=', ok, 'SHAPE=', None if f is None else f.shape); cap.release()"
   ```
   - **Đạt khi:** In `RTSP_OK= True` và độ phân giải dạng `(1440, 2560, 3)` (2K QHD 4MP) hoặc `(1080, 1920, 3)`.
   - Giơ thử ảnh/biển số `75A-197.90` trước cam để kiểm tra nét ảnh trước khi mang ra trụ.

---

## 3. PHA 2 — Hướng dẫn Lắp đặt Cơ khí ngoài Làn Vào (Trụ thép / Mái che)

### 3.1 Thông số lắp đặt Đầu đọc RFID Hopeland S130L
| Thông số | Khuyến nghị chuẩn thực địa | Lý do kỹ thuật |
| :--- | :--- | :--- |
| **Vị trí dọc theo làn** | Cách vạch dừng/barie **2.5m – 4.0m** về phía xe đi vào | Đọc kịp tem khi xe vừa tiến vào vùng kích hoạt để hợp nhất với Camera trong cửa sổ ±5–10 giây |
| **Chiều cao lắp đặt** | **1.8m – 2.2m** (gắn trụ bên hông làn) hoặc **2.2m – 2.8m** (gắn xà ngang/mái che) | Đảm bảo vùng quét phủ kính lái của cả xe con thấp (VF2) lẫn xe khách 45 chỗ |
| **Góc nghiêng** | Chúc xuống **15° – 25°**; nếu gắn trụ hông thì xoay vào tim làn **15° – 20°** | Tránh sóng bắn tràn sang làn RA kế bên gây đọc nhầm (`cross-read`) |
| **Cách ly kim loại (BẮT BUỘC)** | Lắp qua **giá đỡ chữ L / ống thép vươn ra cách thân trụ ≥ 10–15 cm** | Ốp sát mặt lưng/viền đầu đọc lên cột thép hoặc mái tôn sẽ làm lệch cộng hưởng anten UHF và tụt cự ly đọc xuống < 1m |
| **Chống mưa/ẩm** | Dùng hộp nối IP65 + chụp chống nước đầu RJ45 + tạo **vòng uốn nhỏ giọt (drip loop)** cho cáp | Tránh nước mưa chảy dọc theo dây cáp vào giắc RJ45 hoặc giắc nguồn 12V |

### 3.2 Hướng dẫn dán Tem UHF lên xe điện VinFast VF2 (`75A-197.90`)
1. **Không bóc keo dán chết ngay!** Dán tạm bằng **băng keo giấy** để test cường độ tín hiệu trước.
2. **Vị trí ưu tiên số 1:** Mặt trong kính lái, góc trên phía ghế phụ hoặc ngay sau gương chiếu hậu, **cách khung viền kim loại nóc xe / cột A ít nhất 5–10 cm**.
3. **Cảnh báo phim cách nhiệt kim loại (rất hay gặp ở xe con/xe điện):**
   - Phim cách nhiệt có tráng phủ kim loại sẽ chắn sóng UHF 918 MHz làm đầu đọc không đọc được hoặc RSSI yếu (`< -80 dBm`).
   - **Cách kiểm tra nhanh:** Để xe `75A-197.90` cách trụ RFID lần lượt **2m, 4m, 6m**, quan sát log đọc thẻ. Nếu đứng ngoài kính đọc tốt (`-55` đến `-68 dBm`) nhưng đưa vào sau kính lái lại mất tín hiệu → chuyển sang dán ở **vùng chấm đen (frit area)** gần gương chiếu hậu, hoặc dán **mặt ngoài chóa đèn pha** (bắt buộc dùng tem UHF chống nước ngoài trời).

### 3.3 Thông số lắp đặt Camera Imou Bullet 2E (`IPC-F42FP` — ống kính `3.6mm`)
| Thông số | Khuyến nghị chuẩn thực địa | Lý do kỹ thuật |
| :--- | :--- | :--- |
| **Chiều cao lắp đặt** | **1.5m – 2.0m** tính từ mặt đường | Quá cao (> 2.8m) góc nhìn bị dốc khiến biển 2 dòng (`75A / 197.90`) bị bẹp, giảm độ chính xác OCR |
| **Cự ly tới điểm chốt biển** | **3.5m – 5.5m** (tối ưu **4.0m – 4.5m** với ống kính `3.6mm` 4MP) | Đảm bảo độ rộng biển số đạt `≥ 3.4%` chiều rộng khung hình (`min_plate_width_ratio = 0.034` trong `roi_config.json`) |
| **Góc chụp** | Góc chúc xuống **≤ 25°**, góc lệch ngang so với trục biển **≤ 20°** | Tránh biến dạng phối cảnh mạnh và tránh cột/thanh chắn che mất chữ số cuối |
| **Ánh sáng & chống lóa** | Tránh chĩa thẳng về hướng mặt trời thấp; trên app Imou bật **WDR**, tắt đèn rọi Spotlight tự động khi test đêm | Hạn chế cháy sáng biển trắng phản quang và lóa đèn pha xe đi vào |
| **Đi dây cáp** | Đi dây mạng Cat5e/Cat6 ngoài trời + cấp nguồn 12V trong ống ruột gà; đầu nối RJ45 của Imou phải nằm trong hộp kỹ thuật kín nước | Imou có đuôi cáp RJ45 dễ oxy hóa khi phơi mưa ngoài trời |

---

## 4. PHA 3 — Cấu hình Phần mềm, CSDL & Vùng ROI trên Laptop tại bốt

### Bước 4.1 — Cập nhật tệp `kiosk_rental/.env`
Mở tệp `kiosk_rental/.env`, điều chỉnh đúng 3 khối sau (thay `<PASS>` và `COM13` bằng giá trị thật vừa kiểm tra ở Pha 1):

```dotenv
# 1. Nguồn Camera thật làn VÀO (thay thế dòng video MP4 demo ở cuối file .env)
CAM_IN_01_RTSP="rtsp://admin:<PASS>@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0"
# Comment dòng CAM_OUT_01_RTSP hoặc giữ nguyên nếu chưa dùng làn RA
# CAM_OUT_01_RTSP=...

# 2. Cổng COM thật của USB Relay CH340 làn VÀO
GATE_BARRIER_DRIVER=http_relay
GATE_BARRIER_IN_URL=http://127.0.0.1:8787/barrier
RELAY_IN_PORT=COM13
RELAY_BAUDRATE=9600
RELAY_ALLOW_AUTODETECT=0

# 3. Cấu hình đầu đọc RFID Hopeland S130L làn VÀO (thêm mới vào cuối .env)
RFID_GATE_TYPE=in
RFID_READER_CODE=RFID_IN_01
RFID_DRIVER=s130l
RFID_TRANSPORT=tcp
RFID_TCP_HOST=192.168.1.190
RFID_TCP_PORT=9090
RFID_S130L_CONFIGURE_RF=0
RFID_S130L_ANTENNA_GAIN_DBI=9.0
```

Sau khi lưu `.env`, **bắt buộc xóa cache cấu hình Laravel**:
```powershell
Set-Location kiosk_rental
php artisan config:clear
```

### Bước 4.2 — Đồng bộ thông số thiết bị & gán mã EPC thật cho xe `75A-197.90` trong CSDL
Chạy đoạn lệnh sau trong thư mục `kiosk_rental/` (thay `<PASS>`, `<EPC_XE_TEST>`, và `<EPC_LECH_THE>` bằng giá trị thật đã ghi ở Bước 2.2 và 2.3):

```powershell
Set-Location kiosk_rental
@'
<?php
require __DIR__ . '/vendor/autoload.php';
$app = require __DIR__ . '/bootstrap/app.php';
$app->make(\Illuminate\Contracts\Console\Kernel::class)->bootstrap();

// 1. Cập nhật thông số Camera thật CAM_IN_01
\App\Models\GateCamera::updateOrCreate(
    ['camera_code' => 'CAM_IN_01'],
    [
        'gate_type'  => 'in',
        'ip_address' => '192.168.1.12',
        'rtsp_url'   => 'rtsp://admin:<PASS>@192.168.1.12:554/cam/realmonitor?channel=1&subtype=0',
        'model_name' => 'Imou Bullet 2E (IPC-F42FP)',
        'resolution' => '2K QHD (4.0 MP)',
        'lens_type'  => '3.6mm',
        'is_online'  => true,
    ]
);

// 2. Cập nhật thông số Đầu đọc RFID thật RFID_IN_01 (cổng TCP 9090, không dùng 5084 cũ)
\App\Models\GateReader::updateOrCreate(
    ['reader_code' => 'RFID_IN_01'],
    [
        'gate_type'     => 'in',
        'ip_address'    => '192.168.1.190',
        'port'          => 9090,
        'antenna_count' => 1,
        'is_online'     => true,
        'last_ping_at'  => now(),
    ]
);

// 3. Gán Tem #1 (<EPC_XE_TEST>) cho xe thử nghiệm 75A-197.90
$testVehicle = \App\Models\Vehicle::where('plate_normalized', '75A19790')->firstOrFail();
\App\Models\RfidTag::updateOrCreate(
    ['epc_code' => strtoupper('<EPC_XE_TEST>')],
    [
        'vehicle_id'  => $testVehicle->id,
        'tag_status'  => 'active',
        'issued_date' => now()->toDateString(),
        'notes'       => 'Tem UHF thật dán kính xe test VF2 75A-197.90',
    ]
);

// 4. (Tùy chọn cho Kịch bản 4 - Mismatch) Gán Tem #2 (<EPC_LECH_THE>) vào 1 xe hợp lệ KHÁC trong CSDL
$otherVehicle = \App\Models\Vehicle::where('plate_normalized', '!=', '75A19790')
    ->where('is_active', true)
    ->first();
if ($otherVehicle && '<EPC_LECH_THE>' !== '') {
    \App\Models\RfidTag::updateOrCreate(
        ['epc_code' => strtoupper('<EPC_LECH_THE>')],
        [
            'vehicle_id'  => $otherVehicle->id,
            'tag_status'  => 'active',
            'issued_date' => now()->toDateString(),
            'notes'       => 'Tem mồi test cảnh báo lệch thẻ mismatch',
        ]
    );
    echo "Đã gán tem mismatch cho xe khác: {$otherVehicle->plate_number}\n";
}

echo "Hoàn tất đồng bộ thiết bị & RFID cho xe {$testVehicle->plate_number} (ID={$testVehicle->id}).\n";
'@ | php
```

### Bước 4.3 — Căn chỉnh vùng ROI (`ai_service/roi_config.json`) theo góc máy thật
`ai_service/roi_config.json` hiện đang lưu tọa độ 7 đỉnh của video demo. Sau khi gắn camera Imou lên trụ thật:
1. **Chạy lượt kiểm tra góc ảnh ban đầu (tạm tắt ROI bằng `--no-roi`):** Xác nhận AI nhận diện được đúng xe VF2 và đọc chuẩn `75A19790` trước khi vẽ vùng lọc.
2. **Chụp 1 ảnh nền từ camera thật** sau khi bật `stream_server.py`: mở trình duyệt truy cập `http://127.0.0.1:8554/snapshot/CAM_IN_01` và lưu ảnh lại.
3. **Vẽ lại 2 đa giác chuẩn hóa (`0.0` → `1.0`) cho `CAM_IN_01` trong `ai_service/roi_config.json`:**
   - `detection_roi` (vùng đọc sớm — khung xanh lớn): bao trọn phần mặt đường làn vào nơi xe bắt đầu thấy rõ biển (cách barie ~6–10m trở vào), **cắt bỏ** làn đối diện, vỉa hè và xe đậu bên ngoài.
   - `trigger_zone` (vùng kích mở barie — khung nhỏ phía gần barie): bao vùng bánh trước xe đi vào cách barie ~2–4.5m. Nhớ rằng AI lấy điểm neo là **giữa cạnh dưới bbox xe `(cx, y2)`**.
   - Lưu ý tham số `"require_forward_motion": true`: xe phải **chạy tiến** vào vùng `trigger_zone` (nếu đứng im sẵn trong vùng trước khi bật app AI thì sẽ chờ đến ngưỡng `stationary_fallback_hits`).
4. Sau khi lưu `ai_service/roi_config.json`, khởi động lại `alpr_pipeline.py` **không có `--no-roi`** và quan sát khung ROI vẽ đè trực tiếp trên `/admin/gate-monitor`.

---

## 5. PHA 4 — Trình tự Khởi động 5 Tiến trình & Chạy Cổng Preflight 12 Mắt xích

> ⚠️ **Lưu ý:** Không dùng `run_smart_gate_system.bat` (file đó chỉ chạy `test_webcam_alpr.py` bằng webcam laptop). Để test phần cứng thật ngoài hiện trường, mở **5 cửa sổ PowerShell** theo đúng thứ tự dưới đây:

### Thứ tự bật dịch vụ (đảm bảo MySQL trên máy đã chạy)

| Cửa sổ | Thư mục làm việc | Lệnh khởi chạy | Vai trò |
| :---: | :--- | :--- | :--- |
| **1** | `kiosk_rental\` | `php artisan serve --host=0.0.0.0 --port=8000` | Backend Laravel + API + Gate Monitor |
| **2** | `Kiosk_Rental_System\` | `python scripts/http_relay_server.py` | HTTP Relay Bridge (`127.0.0.1:8787` → `COMx`) |
| **3** | `ai_service\` | `python stream_server.py` | Cầu nối RTSP Imou → MJPEG/Snapshot (`:8554`) |
| **4** | `ai_service\` | `python alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01 --snapshots-dir ../kiosk_rental/public/snapshots` | AI ALPR nhận diện biển + đẩy overlay & gọi API *(lượt căn góc đầu có thể thêm `--no-roi`)* |
| **5** | `scripts\` | `python rfid_hardware_bridge.py` | Cầu nối đọc thẻ Hopeland S130L (`:9090`) → Laravel |

### Cổng kiểm tra bắt buộc trước khi đánh xe vào làn
Mở thêm 1 cửa sổ PowerShell ở thư mục gốc `Kiosk_Rental_System\` và chạy:
```powershell
python scripts/edge_preflight_check.py --gate in
```
- **Điều kiện Go-Live:** Tất cả 12 mắt xích phải báo `[ĐẠT]` và dòng cuối in **`KẾT LUẬN: ĐẠT` (exit code `0`)**. Nếu còn bất kỳ dòng `[KHÔNG ĐẠT]` nào, xử lý theo đúng gợi ý `-> Khắc phục` của script rồi chạy lại.
- Mở trình duyệt tới **`http://127.0.0.1:8000/admin/gate-monitor`** (đăng nhập tài khoản Admin/Staff) để theo dõi luồng video trực tiếp, trạng thái `CAM_IN_01`, `RFID_IN_01` và trạng thái barie theo thời gian thực.

---

## 6. PHA 5 — Kịch bản Kiểm thử Thực địa (5 Kịch bản + Reset Anti-Passback)

### 6.1 Lệnh Reset nhanh giữa các lượt test lặp của xe `75A-197.90`
Vì đợt này chỉ test **1 làn vào** (không có làn ra đóng phiên), sau mỗi lượt mở barie thành công, bảng `vehicle_entries_exits` sẽ giữ 1 phiên mở (`exit_time IS NULL`) và cache khử trùng lặp sẽ giữ khóa trong `8–10 giây`. Trước khi chạy lượt kế tiếp, chạy lệnh sau trong `kiosk_rental/` để đóng sạch phiên test của `75A-197.90` và xóa khóa cache lặp:

```powershell
Set-Location kiosk_rental
@'
<?php
require __DIR__ . '/vendor/autoload.php';
$app = require __DIR__ . '/bootstrap/app.php';
$app->make(\Illuminate\Contracts\Console\Kernel::class)->bootstrap();

$closed = \App\Models\VehicleEntryExit::where('plate_normalized', '75A19790')
    ->whereNull('exit_time')
    ->update(['exit_time' => now(), 'payment_status' => 'exempted']);

\Illuminate\Support\Facades\Cache::flush();
echo "Đã đóng {$closed} phiên mở của 75A-197.90 và xả cache dedup/barrier. Sẵn sàng lượt test mới!\n";
'@ | php
```

### 6.2 Phiếu Kiểm thử 5 Kịch bản Kỹ thuật (Làn VÀO — Relay không tải)

| Kịch bản | Thao tác thực hiện ngoài làn | Kết quả BẮT BUỘC trên Gate Monitor & Log API | Phản ứng USB Relay CH340 | Đạt? |
| :--- | :--- | :--- | :--- | :---: |
| **KB-1: Happy Path (Camera + RFID khớp)** | Dán Tem #1 trên kính lái `75A-197.90`. Cho xe chạy thẳng từ ngoài vào vùng `trigger_zone` với tốc độ chậm (5–15 km/h). | • Camera đọc đúng `75A19790` (`confidence` cao)<br>• RFID đọc đúng Tem #1 (`RSSI > -80 dBm`)<br>• Hợp nhất `fusion_status = verified`<br>• Quyết định `APPROVE_ENTER`, trạng thái `open_auto` | **Nhảy ĐÚNG 1 xung `0.5s` duy nhất** (nghe 1 cặp "tạch–tạch", KHÔNG nhảy 2 lần) | `[ ]` |
| **KB-2: Chỉ Camera (Camera-Only)** | Chạy lệnh Reset 6.1. Tạm gỡ Tem #1 khỏi xe (hoặc tạm dừng Cửa sổ 5 — RFID Bridge). Cho `75A-197.90` chạy vào làn. | • `vehicle_known = true`, `fusion_status = camera_only`<br>• Quyết định `APPROVE_ENTER`, trạng thái `open_auto` | **Nhảy 1 xung `0.5s`** | `[ ]` |
| **KB-3: Chỉ RFID (RFID-Only)** | Chạy lệnh Reset 6.1. Bật lại Cửa sổ 5 (RFID Bridge), tạm dừng Cửa sổ 4 (AI ALPR) hoặc che biển số. Cầm Tem #1 đi qua vùng quét S130L. | • `tag_state = active`, nhận diện biển `75A-197.90`<br>• Mở phiên mới trong `vehicle_entries_exits`, trạng thái `open_auto` | **Nhảy 1 xung `0.5s`** | `[ ]` |
| **KB-4: An ninh Lệch thẻ (`mismatch`)** | Chạy lệnh Reset 6.1. Bật đủ cả 5 cửa sổ. Gỡ Tem #1 khỏi xe, đặt **Tem #2** (gắn với xe khác ở Bước 4.2) trong xe `75A-197.90` rồi chạy vào làn sao cho Camera và RFID bắt trong vòng ±5s. | • Camera đọc `75A19790`, RFID đọc biển xe khác<br>• `fusion_status = mismatch`, `decision = HOLD_SECURITY_ALERT`<br>• Gate Monitor bật cảnh báo đỏ `alert_mismatch` | **KHÔNG NHẢY** (Relay im lặng hoàn toàn) | `[ ]` |
| **KB-5: Xe vãng lai chưa đăng ký** | Không gắn tem RFID. Cho 1 phương tiện khác chưa có trong CSDL (hoặc giơ biển số lạ chưa đăng ký, vd `75A-999.99`) đi qua camera làn vào. | • `vehicle_known = false`<br>• `decision = GUEST_ENTRY_PENDING_APPROVAL`<br>• Hiện nút mở barie thủ công cho trực ban | **KHÔNG NHẢY** (chỉ nhảy khi trực ban bấm nút mở thủ công trên Web) | `[ ]` |
| **KB-5B (Phụ): Kiểm chứng Anti-Passback** | Sau khi KB-1 vừa chạy xong, **KHÔNG chạy lệnh Reset 6.1**, chờ > 12 giây rồi cho `75A-197.90` chạy vào làn vào lần thứ 2. | • `anti_passback = true`<br>• `decision = HOLD_SECURITY_ALERT` (cảnh báo xe đã có phiên mở trong bến) | **KHÔNG NHẢY** | `[ ]` |

---

## 7. Bảng Xử lý Sự cố nhanh ngoài Hiện trường

| Triệu chứng | Nguyên nhân gốc hay gặp nhất | Cách xử lý ngay |
| :--- | :--- | :--- |
| `test_relay.py` hoặc `http_relay_server.py` lỗi `WinError 31` / không mở được `COM13` | Cắm sang lỗ USB khác đổi số COM, hoặc Windows tự cập nhật driver CH340 v3.9 | Chạy `python scripts/test_relay.py --action scan` lấy COM mới cập nhật `RELAY_IN_PORT`; nếu lỗi `WinError 31` chạy `fix_relay_com13.bat` |
| Gate Monitor báo `open_auto` nhưng **Relay im lặng** | `GATE_BARRIER_DRIVER` vẫn là `cache` hoặc sửa `.env` quên xóa config cache | Kiểm tra `.env` có `GATE_BARRIER_DRIVER=http_relay`, chạy `php artisan config:clear`, khởi động lại `php artisan serve`, kiểm tra log Cửa sổ 2 (`http_relay_server.py`) |
| Bridge RFID hoặc AI ALPR bị trả về **HTTP `401`** | Thiếu/lệch `GATE_DEVICE_API_KEY` hoặc lệch giờ hệ thống quá 300s (nếu chạy 2 máy) | Kiểm tra `GATE_DEVICE_API_KEY` trong `kiosk_rental/.env`, chạy lại `php artisan config:clear` và kiểm tra bằng `edge_preflight_check.py --gate in` |
| `stream_server.py` báo mất kết nối RTSP Imou | Sai Safety Code/mật khẩu, chứa ký tự `@` chưa encode `%40`, hoặc Imou khác lớp IP `192.168.1.x` | Ping `192.168.1.12`; kiểm tra URL RTSP bằng lệnh `cv2.VideoCapture` ở Bước 2.3; thay `@` thành `%40` |
| S130L kết nối TCP `9090` OK nhưng **không đọc được tem trong xe VF2** | Kính lái dán phim cách nhiệt kim loại, hoặc đầu đọc ốp sát cột thép làm suy hao sóng | Test cầm tem bên ngoài xe ở 2m: nếu ngoài đọc được mà trong kính không đọc được → chuyển tem sang vùng chấm đen gần gương chiếu hậu hoặc mặt đèn pha; kéo đầu đọc ra khỏi trụ thép ≥ 15 cm |
| Camera thấy rõ xe trên `/admin/gate-monitor` nhưng **AI không bắn sự kiện** | Đa giác `trigger_zone` trong `ai_service/roi_config.json` chưa khớp góc lắp cam thật, hoặc kích thước biển nhỏ hơn `0.034` | Chạy thử `alpr_pipeline.py` với cờ `--no-roi` để cô lập lỗi; nếu tắt ROI mà nhận tốt → chụp ảnh nền `/snapshot/CAM_IN_01` và vẽ lại tọa độ `detection_roi` / `trigger_zone` |
| Lỗi `UnicodeEncodeError: 'charmap'` khi chạy script Python trên Windows | Một script mới chạy ngoài môi trường UTF-8 | Đặt `$env:PYTHONIOENCODING="utf-8"` trong phiên PowerShell đó và kiểm tra hàm `_configure_console_encoding()` |