# HƯỚNG DẪN ĐẤU NỐI RELAY LCUS-2 VỚI REMOTE BARIE LÀN RA (bản 19/12 — thay thế bản 2 remote 17/12)

> ⚠️ **CẬP NHẬT 19/12/2026 — PHẠM VI ĐÃ ĐỔI, ĐỌC TRƯỚC KHI ĐẤU LẠI DÂY:**
> Dự án chuyển sang **chỉ dùng LCUS-2 cho làn RA với 2 nút**: **CH1 (COM1+NO1) → nút MỞ làn RA**, **CH2 (COM2+NO2) → nút ĐÓNG cùng remote làn RA**. Làn VÀO vẫn xử lý nghiệp vụ nhưng **không còn tới relay**. Các phần bên dưới nói “CH1 = làn VÀO”, “Không đấu nút ĐÓNG”… là **phương án cũ trước 19/12** và **không còn hiệu lực**. Thiết kế/chỉ dẫn tự động đóng mới: xem `docs/AUTO_CLOSE_LAN_RA_NOTES.md`.
>
> Cấu hình mới trong `.env`: `RELAY_OUT_CHANNEL=1`, `RELAY_OUT_CLOSE_CHANNEL=2`, `RELAY_ALLOWED_GATE_TYPES=out`, `GATE_BARRIER_HARDWARE_GATE_TYPES=out`. Tự động đóng đang mặc định tắt (`GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_AUTO_CLOSE_ENABLED=0`) — chỉ bật sau khi đấu dây xong và có người giám sát.

> **Phiên bản:** 19/12/2026 · sửa 22/12 cho khớp hiện trạng · **Phạm vi:** thí điểm local, 01 đầu đọc S130L, 01 module LCUS-2, **01 remote làn RA**
> **Mục tiêu:** CH1 song song nút **MỞ** remote làn RA; CH2 song song nút **ĐÓNG** của cùng remote làn RA (chỉ dùng cho auto-close, mặc định TẮT). **Không đấu relay cho làn VÀO.**
> Phần thân còn nhắc “2 remote/remote VÀO” là thao tác cũ 17/12 — chỉ áp dụng cho remote làn RA; bỏ mọi thao tác trên remote làn VÀO. Xem kỹ mục 8 và 9 trước khi cấp điện.

---

## 0. Tóm tắt nhanh

| Kênh relay | Tiếp điểm dùng | Nối với |
|---|---|---|
| **CH1 — mở làn RA** | **COM1 + NO1** | 2 chân tiếp điểm của nút **MỞ (OPEN)** trên remote **làn RA** |
| **CH2 — đóng làn RA** | **COM2 + NO2** | 2 chân tiếp điểm của nút **ĐÓNG (关 / CLOSE)** trên **cùng remote làn RA** |
| — | NC1, NC2 | **Không dùng** — để trống |

- Hai dây COM/NO **không phân cực**.
- Luôn đấu **song song** với nút MỞ gốc; **không tháo** nút gốc và **không cắt** dây cũ.
- **Không cấp thêm điện áp** vào mạch nút remote; relay chỉ đóng tiếp điểm khô.
- CH1 đấu nút **MỞ**; CH2 (nút ĐÓNG) **chỉ dùng cho auto-close** khi đã bật có giám sát (`GATE_AUTO_CLOSE_ENABLED=false` mặc định — xem `AUTO_CLOSE_LAN_RA_NOTES.md`). Không nối relay cho làn VÀO; không dùng STOP nếu chưa có thiết kế an toàn.

---

## 1. Linh kiện và dụng cụ

- Module relay **LCUS-2** — “2 Channel USB Serial Relay”, 2 relay TONGLING **JQC-3FF-S-Z 5VDC**
  - Nhãn relay ghi tiếp điểm **10A 250VAC / 15A 125VAC** (đọc trên ảnh thực tế; kiểm tra lại trên board của bạn).
  - Cổng USB-C cấp nguồn và giao tiếp; trên Windows là **COM13**, 9600 bps 8N1.
  - 6 vít đầu ra, trên mặt sau có in: `NC1  COM1  NO1  NC2  COM2  NO2`.
- 2 remote cần đấu (xem mục 2):
  - Remote 4 nút, PCB ghi **T26-1528-V1.03**.
  - Remote 3 nút, PCB ghi **RTK-RYS01 V1.2** (mặt nút ghi 关 / 停 / 开).
- Dụng cụ: đồng hồ vạn năng có thang thông mạch, mỏ hàn + thiếc + nhựa trợ hàn, kìm/cắt dây, tuốt dây, dây mảnh 24–26 AWG, co nhiệt/băng dính điện, keo nóng, tua-vít nhỏ.

---

## 2. Xác định đúng remote và đúng nút MỞ

1. **Dán nhãn IN / OUT lên 2 remote trước khi tháo.** Nếu chưa chắc remote nào điều khiển barie nào: đứng ở khu vực an toàn, bấm thử nút MỞ của từng remote để xem barie nào mở, rồi dán nhãn.
2. Xác định nút MỞ theo ảnh mặt PCB:

| Remote | Bo mạch | Nút MỞ cần dùng |
|---|---|---|
| Remote 4 nút | `T26-1528-V1.03` | Nút **ngoài cùng bên phải** — silkscreen cạnh nút ghi **OPEN**, gần LED13; phía pin ở bên trái như trong ảnh |
| Remote 3 nút | `RTK-RYS01 V1.2` | Nút **ngoài cùng bên phải** — nút **开 = MỞ** (ở giữa là 停, bên trái là 关) |

> ⚠️ **Không dùng**: nút 关/CLOSE (đóng), nút 停/STOP, nút CLOSE của remote 4 nút. Chỉ dùng nút MỞ.

3. Trước khi tháo pin, có thể bấm thử nút MỞ gốc của remote (barie ở khu vực trống) để xác nhận đúng nút. Sau đó **tháo pin A23** khỏi remote.

---

## 3. Xác định 2 chân tiếp điểm của nút MỞ

Nút bấm là loại tactile 4 chân. Bên trong thường có 2 cặp chân thông nhau sẵn; khi bấm, hai phe mới được nối với nhau.

1. Tháo pin remote; đặt đồng hồ ở thang **thông mạch / Ω**.
2. Đặt 2 que đo vào một cặp chân của nút MỞ:
   - **Không bấm:** phải **hở** (không kêu).
   - **Giữ bấm nút MỞ:** phải **thông** (kêu, gần 0 Ω).
3. Cặp chân nào có đúng hành vi “nhả hở — bấm kín” thì hàn 2 dây relay vào cặp đó.
4. Không dùng cặp chân thông nhau sẵn khi chưa bấm — nối vào đó tương đương **giữ nút MỞ liên tục**, hao pin và barie có thể mở liên tục.
5. Đo lại sau khi hàn: không bấm thì hở, bấm thì thông; không chập sang chân kế bên. Không có đồng hồ đo thì nên nhờ thợ điện tử xác định.

---

## 4. Sơ đồ đấu dây

```text
                        ┌──────────── Remote VÀO ────────────┐
                        │        nút OPEN (2 chân đã đo)     │
                        │   chân A ─────────────── COM1      │
                        │   chân B ─────────────── NO1       │
                        │   (nút gốc A–B vẫn được giữ lại)   │
                        └─────────────────────────────────────┘
                              LCUS-2 kênh 1 — NC1 để trống

                        ┌──────────── Remote RA ─────────────┐
                        │        nút 开 (2 chân đã đo)       │
                        │   chân C ─────────────── COM2      │
                        │   chân D ─────────────── NO2       │
                        │   (nút gốc C–D vẫn được giữ lại)   │
                        └─────────────────────────────────────┘
                              LCUS-2 kênh 2 — NC2 để trống
```

**Cách hiểu tiếp điểm relay:** khi chưa kích, `COM–NO` hở và `COM–NC` kín. Khi kích relay, `COM–NO` đóng (nối với nhau) trong lúc nhả xung rồi hở lại. Vì vậy dùng **COM + NO**, không dùng NC.

**Vị trí vít trên board:** lật mặt sau board để đọc trực tiếp hàng chữ `NC1  COM1  NO1  NC2  COM2  NO2`. Nếu không chắc ốc nào tương ứng với nhãn nào, dùng đồng hồ thông mạch đối chiếu (COM–NC kín khi relay chưa kích; COM–NO hở). Không đoán thứ tự theo ảnh.

---

## 5. Các bước thi công

1. **Tắt nguồn barie** (nếu có thể thì cắt aptomat điều khiển) và **tháo pin A23** khỏi cả 2 remote.
2. Mở vỏ remote, lấy bo mạch ra; chọn đúng nút MỞ đã xác định ở mục 2.
3. Đo và đánh dấu 2 chân tiếp điểm của nút MỞ như mục 3.
4. Hàn 2 dây mảnh vào 2 chân đó (mỗi chân 1 dây, mối hàn gọn, không chảy sang chân bên cạnh). Thời gian giữ mỏ hàn mỗi chân khoảng 2–3 giây để tránh hỏng nút.
5. Đi dây ra ngoài vỏ qua khe nhỏ; cố định bằng keo nóng/điểm nhựa để không kéo căng chân nút; tránh dây chạm anten/linh kiện khác.
6. Lắp lại remote; lắp pin; thử **nút MỞ gốc** trước khi nối relay: barie phải mở như bình thường.
7. Nối 2 dây từ remote VÀO vào **COM1 + NO1** của board relay. Nối 2 dây từ remote RA vào **COM2 + NO2**. Siết vít chắc, không để sợi đồng thừa chạm dây bên cạnh; kéo nhẹ thử độ chắc.
8. Kiểm tra lại: **không** nối NC1/NC2; không nối tắt giữa 2 kênh; không cấp nguồn ngoài vào đầu vít relay.
9. Mới cấp nguồn cho barie trở lại và cắm USB-C cho board relay.

---

## 6. Kiểm tra trước khi test chức năng

- [ ] Đã tắt nguồn khi hàn và đã lắp pin đúng chiều.
- [ ] Nút MỞ gốc của cả 2 remote vẫn mở được barie bình thường.
- [ ] COM–NO1 và COM–NO2 **hở** khi relay chưa kích; COM–NC1/NC2 kín.
- [ ] Ngay khi cắm USB, board không tự đóng tiếp điểm; không có tiếng relay click liên tục.
- [ ] Dây không bị chạm vỏ/kim loại; vỏ remote đóng được mà không kẹp dây.
- [ ] Chỉ đấu CH1→nút MỞ remote làn RA, CH2→nút ĐÓNG cùng remote làn RA; **không đấu relay làn VÀO**; không đấu nhầm CH1 sang nút 关/CLOSE.
- [ ] Khu vực dưới cần barie trống; có người theo dõi; biết nút dừng khẩn cấp.

---

## 7. Test relay và test tích hợp

### 7.1 Test trực tiếp relay (chưa cần Laravel)

Khi Laravel và `http_relay_server.py` **đang tắt** (để không chiếm COM13):

```powershell
cd "C:\Users\vohun\OneDrive\Máy tính\BenxeHue\Kiosk_Rental_System"
python scripts\test_relay.py --port COM13 --action pulse --channel 1 --duration 0.5
python scripts\test_relay.py --port COM13 --action pulse --channel 2 --duration 0.5
```

Kỳ vọng: CH1 kích **mở barie làn RA**; CH2 kích **đóng barie làn RA** (chỉ thử CH2 khi bật auto-close có giám sát); mỗi lần một xung ~0,5 giây. Nếu ngược hoặc không kêu, xem mục 10 rồi xử lý ngay, không vận hành tiếp.

### 7.2 Test tích hợp phần mềm

Chạy đủ các thành phần: MySQL80, Laravel (`php artisan serve --host=127.0.0.1 --port=8000`), `python scripts/http_relay_server.py`, rồi `python -u rfid_hardware_bridge.py`. Có thể kiểm tra nhanh:

```powershell
python scripts\edge_preflight_check.py --gate out
```

Quét tem thật (làn RA; đặt `RFID_GATE_TYPE=out`, `RFID_READER_CODE=RFID_OUT_01` trong cửa sổ bridge) → xem log bridge/Laravel → barie làn RA mở. Làn VÀO không còn tới relay.

### 7.3 Test bắt buộc sau khi đấu dây

- Thử quét tem cho **làn RA** → CH1 kích đúng nút MỞ remote làn RA, barie RA mở.
- Thử CH2 (khi bật auto-close, có giám sát) → kích nút ĐÓNG trên cùng remote làn RA.
- **Mặc định không có lệnh đóng tự động** (`GATE_AUTO_CLOSE_ENABLED=false`); `action=close/lock` thủ công bị chặn ở cả Laravel và HTTP relay; auto-close đi đường riêng `lane-state` (xem `AUTO_CLOSE_LAN_RA_NOTES.md`).
- Rút USB relay hoặc tắt máy → nút MỞ gốc và remote cầm tay vẫn phải hoạt động; cắm lại không tự kích.
- Tắt/cấp lại nguồn bo barie: kiểm tra barie không tự hạ cần khi có xe/vật cản.

---

## 8. Cực kỳ quan trọng: barie có thể tự đóng theo bo điều khiển

Mặc định phần mềm **chỉ gửi xung MỞ** và **đã khoá lệnh close/lock thủ công**; auto-close phần mềm mặc định TẮT. Bộ điều khiển barie vẫn có thể có chức năng **auto-close** (tự hạ cần theo thời gian hoặc theo cảm biến vòng từ/photocell) hoạt động hoàn toàn độc lập với phần mềm.

Trước khi cho chạy thật:

1. Kiểm tra bộ điều khiển barie có bật auto-close không; nếu có, xem thời gian đóng.
2. Kiểm tra cảm biến vòng từ / radar / photocell / rìa an toàn có hoạt động không.
3. Thử cho người hoặc vật chắn dưới cần barie: cần phải **giữ nguyên, không hạ**; khi vật đi qua xong mới được hoạt động tiếp.
4. Nếu chưa xác nhận được cảm biến an toàn, hãy tắt auto-close (hoặc chạy chế độ thủ công) trong lúc thử nghiệm.

> **Không viết tắt hoặc bỏ qua bước này.** Việc “phần mềm không gửi lệnh đóng” không thay thế được cảm biến an toàn của barie.

---

## 9. Cấu hình phần mềm liên quan

Các giá trị đang dùng cho thí điểm (`.env`):

```dotenv
GATE_BARRIER_DRIVER=http_relay
GATE_BARRIER_HARDWARE_GATE_TYPES=out
GATE_BARRIER_IN_URL=http://127.0.0.1:8787/barrier
GATE_BARRIER_OUT_URL=http://127.0.0.1:8787/barrier
GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false
RELAY_ALLOW_CLOSE_ACTIONS=0
RELAY_IN_PORT=COM13
RELAY_OUT_PORT=COM13
RELAY_OUT_CHANNEL=1
RELAY_OUT_CLOSE_CHANNEL=2
RELAY_ALLOWED_GATE_TYPES=out
RELAY_PULSE_SEC=0.5
RELAY_ALLOW_AUTODETECT=0
RELAY_AUTO_CLOSE_ENABLED=0
```

- `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false`: `GateBarrierService` từ chối `close/lock` trước khi gọi bất kỳ driver nào, trả `hardware_ack=false` và không đổi trạng thái barie.
- `RELAY_ALLOW_CLOSE_ACTIONS=0`: `http_relay_server.py` trả HTTP **403** cho `action=close/lock`, kể cả khi gọi trực tiếp.
- Vì vậy nút **“Khóa khẩn cấp”** trên Gate Monitor sẽ báo lỗi/vô hiệu — đây là chủ ý an toàn, không phải lỗi kết nối.
- Giữ hai cờ này `false`/`0` (chặn close/lock thủ công). CH2 (nút ĐÓNG) chỉ dùng qua đường auto-close `lane-state` khi `GATE_AUTO_CLOSE_ENABLED=true`, có người giám sát và đã xác nhận cảm biến an toàn; mặc định TẮT.

---

## 10. Xử lý sự cố nhanh

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Gửi xung nhưng relay không kêu | Sai COM, mất USB, driver CH340, dây vít lỏng | Kiểm tra `test_relay.py --action scan`; cắm lại USB; siết vít |
| Relay kêu nhưng barie không mở | Sai chân nút, remote hết pin, remote ngoài tầm, nhầm nút 关/停 | Đo lại cặp chân hở–kín; thay pin A23; thử remote gốc; xác định lại nút OPEN |
| CH1/CH2 kích nhầm chức năng (mở/đóng) | Nhầm dây hoặc nhầm kênh | Kiểm tra `RELAY_OUT_CHANNEL=1` (mở) / `RELAY_OUT_CLOSE_CHANNEL=2` (đóng); đổi dây nếu cần — chưa bật auto-close thì CH2 không được kích |
| Relay kích liên tục | Hàn nhầm cặp chân thông sẵn của nút | Tháo ngay, đo lại cặp chân “nhả hở — bấm kín” rồi hàn lại |
| Barie tự hạ cần khi xe đang qua | Auto-close của bo điều khiển barie, không phải lệnh từ phần mềm | Dừng test, tắt auto-close hoặc sửa cảm biến an toàn trước |
| Gate Monitor báo lỗi khi bấm “Khóa khẩn cấp” | Cờ an toàn đang chặn close/lock | Đúng thiết kế; không dùng chức năng này để đóng thay remote |

---

## 11. Ghi chú vận hành và rollback

- Nguồn relay lấy từ USB-C; khi máy tắt/rút USB, tiếp điểm NO mở và remote gốc vẫn dùng bình thường.
- Muốn tháo: tắt nguồn barie → rút USB relay → tháo 2 dây COM/NO ở vít relay → hàn tháo 2 dây khỏi nút → kiểm tra lại nút gốc → lắp vỏ. Vì nút gốc vẫn được giữ nguyên, không cần khôi phục mạch cũ.
- Không rút dây khi barie đang chạy; không để dây trần chạm nhau.
- Không nối relay vào nguồn 220V/động cơ/đèn báo; chỉ dùng tiếp điểm khô song song nút MỞ của remote.
- Tài liệu này chỉ áp dụng cho 2 remote và board relay đã chụp ngày 17/12/2026. Nếu thay board/remote khác phải xác định lại nút MỞ và 2 chân tiếp điểm bằng đồng hồ.

---

## 12. Checklist cuối trước khi chạy thật

- [ ] Đã xác nhận đúng remote VÀO/RA và nút MỞ.
- [ ] Cả 2 remote vẫn hoạt động bằng nút gốc sau khi hàn.
- [ ] CH1 = COM1+NO1 → nút MỞ remote làn RA; CH2 = COM2+NO2 → nút ĐÓNG cùng remote làn RA; không đấu relay làn VÀO.
- [ ] Relay không tự kích khi cấp USB.
- [ ] Test xung riêng từng kênh đúng chiều, đúng barie.
- [ ] Đã kiểm tra auto-close/cảm biến an toàn của bo barie (mục 8).
- [ ] Có người theo dõi barie, khu vực trống, biết nút dừng khẩn cấp.
