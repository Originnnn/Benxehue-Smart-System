# ĐỀ XUẤT THIẾT BỊ RFID, GIẢI TRÌNH THUẬT TOÁN & LỘ TRÌNH HOÀN THIỆN ĐỒ ÁN

| Thông tin | Chi tiết |
| :--- | :--- |
| **Kính gửi** | **TS. Phạm Trung Đức** – Phó Tổng Giám đốc Công ty CP Bến xe Huế (Đồng hướng dẫn doanh nghiệp) |
| **Người thực hiện** | **Võ Văn Hưng** – MSSV: `22IT126` – Lớp `22SE1` (Trường ĐH CNTT & TT Việt - Hàn, VKU) |
| **Đề tài** | *Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế* |
| **Ngày lập** | 08/12/2026 |
| **Mục tiêu** | Chốt đặt hàng thiết bị RFID tối ưu chi phí; giải trình kiến trúc, 3 khối mã giả thuật toán, định hướng Bài báo khoa học và lộ trình chốt luận văn trước **31/12/2026**. |

---

## 1. Đề xuất Cấu hình Thiết bị RFID Tối ưu (Giai đoạn Test & Luận án)

Để vừa đảm bảo kiểm thử thực nghiệm chuẩn xác, vừa tối ưu ngân sách trong giai đoạn thử nghiệm và hoàn thiện luận án, em kính đề xuất phương án **mua trước 01 đầu đọc tầm xa S130L** và **không cần mua bộ điều khiển trung tâm ZKTeco C3-100** (do đã có sẵn Module Relay điều khiển barie). Phương án này giúp **tiết kiệm ~8.000.000 VNĐ** so với cấu hình 2 đầu đọc kèm ZKTeco C3, đồng thời bảo toàn nguyên vẹn dữ liệu sóng vô tuyến cần thiết cho thuật toán.

### 1.1. Bảng dự trù thiết bị đặt hàng đợt 1

| STT | Hạng mục thiết bị | SL | Đơn giá dự kiến | Thành tiền | Ghi chú kỹ thuật bắt buộc |
| :-: | :--- | :-: | --: | --: | :--- |
| 1 | **Đầu đọc thẻ tầm xa RFID UHF Hopeland S130L — bản TCP/IP (RJ45)** (chip Impinj E310, ISO/IEC 18000-6C, **918,4–923 MHz theo TCVN**, 7–30 dBm, tầm đọc 6–12 m, IP65, có RSSI) | 01 | ~6.500.000 đ | ~6.500.000 đ | Giai đoạn test & luận án dùng 1 đầu đọc, chuyển mode `in/out` trên phần mềm. Chỉ mua đầu thứ 2 khi lắp cố định 2 làn độc lập tại bến. **Nhà cung cấp xác nhận: chỉ có duy nhất một băng tần 918,4–923 MHz (không có bản CN 920–925 / US 902–928); adapter DC 12V và giá đỡ gắn cột đã bao gồm trong giá.** ⚠️ **Giới hạn công suất:** máy cho 7–30 dBm nhưng pháp lý VN chỉ cho **ERP ≤ 500 mW** (mục 39 Phụ lục 2 Thông tư 46/2016/TT-BTTTT, sửa đổi bởi Thông tư 18/2018) → với ăng-ten 9 dBi phải **cấu hình ≤ 20 dBm conducted** (≈ 29,2 dBm EIRP). **Không được chạy 30 dBm.** |
| 2 | **Tem RFID UHF dán kính chắn gió** (Windshield / Anti-Glass Tag, **EPC C1 Gen2 / ISO18000-6C**, 918,4–923 MHz) | 20 | ~10.000 đ | ~200.000 đ | **Bắt buộc** chọn loại dán kính ô tô chuyên dụng (tránh tem giấy thùng carton vì phim cách nhiệt kính xe gây suy hao mạnh). Nhà cung cấp xác nhận chuẩn **EPC C1 Gen2 / ISO18000-6C**, tương thích Impinj E310. |
| 3 | **Cáp mạng RJ45 (Cat5e/Cat6)** | 01 | ~80.000 đ | ~80.000 đ | S130L bản **TCP/IP** đã tích hợp sẵn cổng RJ45 — chỉ cần cáp mạng về switch/PC, **không cần** cáp chuyển USB-to-RS485/RS232. **Adapter DC 12V + giá đỡ gắn cột: đã bao gồm** trong giá đầu đọc (không cộng thêm). |
| 4 | **Module Relay điều khiển barie & Camera IP** | Có sẵn | 0 đ | 0 đ | Sinh viên đã trang bị sẵn để kết nối chạy thử nghiệm End-to-End. |
| — | ~~Bộ điều khiển trung tâm ZKTeco C3-100~~ | **Bỏ** | ~~1.500.000 đ~~ | **Tiết kiệm 1.500.000 đ** | Không cần ở giai đoạn thí điểm kết hợp AI (xem giải thích mục 1.2). |
| | **TỔNG DỰ TRÙ ĐỢT 1** | | | **~6.780.000 đ** | |

*(Lưu ý giới hạn phạm vi thí điểm 1 đầu đọc: Việc chuyển đổi mode `in/out` trên 01 đầu đọc đáp ứng đầy đủ kiểm thử chức năng từng chiều vào/ra, suy hao kính xe và đối soát với AI Camera, nhưng **chưa thể kiểm chứng thực địa tình huống hai làn hoạt động đồng thời hay nhiễu chéo vật lý giữa hai đầu đọc cùng lúc** — nội dung này sẽ được nêu minh bạch trong phần Giới hạn của Luận văn).*

### 1.2. Giải thích kỹ thuật: ZKTeco C3-100 khác gì Module Relay và vì sao hiện tại không cần mua?

| Tiêu chí so sánh | Module Relay (đã mua) | ZKTeco C3-100 (~1.5tr) |
| :--- | :--- | :--- |
| **Bản chất thiết bị** | Công tắc điện tử thụ động (nhận lệnh từ PC để đóng/ngắt tiếp điểm kích barie). | Bộ điều khiển trung tâm (Access Control Panel) tích hợp sẵn Relay + bộ nhớ Flash lưu log offline (30.000 thẻ / 100.000 sự kiện). |
| **Khả năng chạy AI / Ví điện tử** | Không (PC/Server làm bộ não quyết định). | Không (chỉ đối chiếu mã thẻ nội bộ, không chạy được AI Camera hay trừ ví/VietQR). |
| **Giao tiếp với S130L** | PC đọc thẳng S130L qua **TCP/IP (RJ45, cổng 9090)** — bản đang dùng. | Nhận S130L qua cổng **Wiegand 26/34-bit**. |
| **Tác động tới Thuật toán & Bài báo** | **Lấy đủ mã EPC 96-bit (24 ký tự hex) + cường độ sóng RSSI** để chạy thuật toán lọc nhiễu xuyên làn & theo dõi Peak RSSI. | **Chuẩn Wiegand KHÔNG truyền được RSSI và cắt ngắn mã EPC** → làm mất dữ liệu đầu vào cốt lõi của thuật toán khử nhiễu và bài báo khoa học. |

*Kết luận:* Với hệ thống kết hợp **AI Thị giác máy tính + RFID**, bộ não quyết định mở barie nằm trên **PC/Edge Server**. Việc nối thẳng `S130L → PC → Module Relay` vừa tiết kiệm 1.5 triệu, vừa tránh trùng chức năng Relay, vừa bảo toàn 100% thông số **EPC + RSSI** để nghiên cứu thuật toán. *(ZKTeco C3 chỉ cần cân nhắc ở giai đoạn triển khai thương mại nếu bến xe muốn thêm lớp dự phòng mở barie offline thuần túy bằng thẻ cứng khi mất điện/tắt máy tính).*

### 1.3. Checklist cần xác nhận với nhà cung cấp trước khi nhận hàng

> **Trạng thái (cập nhật theo phản hồi báo giá của nhà cung cấp):** nhà cung cấp đã trả lời **6/6 mục**, nhưng **4 mục là từ chối/không cung cấp** (tài liệu giao thức thô, RSSI, chế độ hoạt động, đổi trả) → **2 rủi ro P0** cần xử lý trước khi ký nhận hàng.

1. **Giao tiếp phần cứng & SDK:** ✅ **Đã xác nhận: S130L bản TCP/IP (RJ45), phiên bản duy nhất** — bridge mặc định `RFID_TRANSPORT=tcp`, `RFID_TCP_PORT=9090`. ✅ **Adapter DC 12V + giá đỡ gắn cột đã bao gồm** trong giá. ⚠️ **Còn thiếu:** **IP mặc định của đầu đọc** và **tài liệu giao thức thô (raw protocol) chạy được trên Python** — nhà cung cấp trả lời *"Có SDK và tài liệu hướng dẫn, không hỗ trợ Lập trình"*, tức chỉ giao SDK/demo, **không có tài liệu giao thức thô và không hỗ trợ kỹ thuật lập trình**. Đây là **rủi ro P0**: `S130LDriver` hiện được dựng ngược từ thư viện `hrp` (Clou/Hopeland CL7206), **chưa được vendor xác nhận** → phải test thực địa ngay khi hàng về.
2. **Dữ liệu sóng & Điều khiển công suất:** ⚠️ **Chưa được trả lời.** Cần hỏi lại: gói tin trả về chứa **RSSI đã hiệu chuẩn theo dBm hay giá trị thô**, có trường **`antenna_id` và `timestamp`** không, và có hỗ trợ **điều chỉnh công suất phát RF (0–30 dBm)** để phục vụ thí nghiệm đo khoảng cách / chống cross-read không? *(Bridge đã đọc RSSI từ TLV `pid=1` của khung `0xAA`; cần xác nhận giá trị là dBm signed 1 byte.)*
3. **Chế độ hoạt động:** ⚠️ **Chưa được trả lời.** Đầu đọc xuất xưởng ở **Active Mode** (tự đẩy khung `mtype=0x12`) hay **Answer Mode** (phải gửi lệnh `AA 02 10`)? *(Bridge hỗ trợ cả hai qua `RFID_S130L_ACTIVE_MODE=1|0`.)*
4. **Chủng loại tem & Thời gian giao:** ✅ **Đã xác nhận 20 tem EPC C1 Gen2 / ISO18000-6C** (tương thích Impinj E310, cùng dải 918,4–923 MHz). ⚠️ **Chưa có thời gian giao hàng tới Huế**, giá chốt, VAT và điều khoản thanh toán.
5. **Mã vùng tần số (RF Region) trong lệnh cấu hình:** ⚠️ **Chưa được trả lời.** Hopeland cấu hình vùng tần số bằng mã region (region 0 = GB1 920–925 MHz, region 3 = FCC 902–928 MHz). Với dải **918,4–923 MHz theo TCVN**, cần hỏi **mã region nào** tương ứng và **có khóa kênh trong dải 918–923 MHz được không**. ✅ **Đã bổ sung code:** `rfid_hardware_bridge.py` có `apply_rf_profile()` + `build_rf_profile_commands()` (lệnh `AA 02 03` set region, `AA 02 01` set công suất) và `RfProfile.validate()` chặn công suất vượt trần ERP. **Mặc định TẮT** (`RFID_S130L_CONFIGURE_RF=0`) vì bảng vùng Hopeland công khai **không có mã nào phủ đúng 918–923 MHz** — chỉ bật sau khi đọc được mã vùng thực tế từ máy.
6. **Chính sách đổi trả & bảo hành:** ❌ **Nhà cung cấp trả lời: "Bảo hành theo tiêu chuẩn của hãng, không đổi trả".** Rủi ro mua sắm — cần (a) hỏi rõ **thời hạn bảo hành cụ thể (bao nhiêu tháng, mốc từ ngày nào)**; (b) **nghiệm thu tại chỗ trước khi ký nhận** bằng công cụ đã đóng gói sẵn: `python scripts/rfid_acceptance_check.py --host <IP thật> --port 9090 --out docs/nghiem_thu_rfid` → tự chạy 6 bước (ping → TCP → reader info → vùng tần số → công suất → đọc tem) và xuất **biên bản JSON + Markdown kèm khung hex thô**; (c) giữ lại biên bản làm bằng chứng nếu thiết bị lỗi ngay từ đầu. **Không ký nhận nếu biên bản ghi `KHÔNG ĐẠT`.**

### 1.4. Câu hỏi bổ sung cần gửi nhà cung cấp (soạn sẵn để gửi ngay)

> Kính gửi anh/chị, em đã nhận được báo giá và xác nhận các nội dung sau là **đúng yêu cầu**: S130L bản TCP/IP (RJ45) phiên bản duy nhất, IP65, băng tần 918,4–923 MHz theo TCVN, adapter DC 12V + giá đỡ gắn cột đã bao gồm, 20 tem EPC C1 Gen2 / ISO18000-6C, có demo software/SDK gửi ngay. Em còn 6 nội dung cần anh/chị xác nhận bằng văn bản trước khi đặt hàng:

1. **Tài liệu giao thức thô:** Ngoài SDK .NET/Java, bên em cần **file mô tả giao thức truyền thông (Communication Protocol) dạng PDF** — cấu trúc khung, mã lệnh, định dạng bản tin trả về. Anh/chị có thể gửi file này không? *(Bên em lập trình Python, không dùng được SDK .NET/Java.)*
2. **Chế độ xuất xưởng:** Máy giao ở **Active Mode** (tự đẩy dữ liệu thẻ về TCP client) hay **Answer Mode** (phải gửi lệnh inventory)? Máy chạy ở **chế độ TCP Server hay TCP Client**? Cổng TCP mặc định là bao nhiêu?
3. **IP mặc định & cách đổi IP:** IP mặc định của đầu đọc là gì, đổi IP bằng công cụ nào (web/utility)?
4. **RSSI:** Trường RSSI trả về theo **dBm (giá trị âm)** hay **giá trị thô 0–255**? Có kèm `antenna_id` và `timestamp` không?
5. **Vùng tần số & công suất:** Máy giao cho Việt Nam đã **khóa cứng dải 918,4–923 MHz** chưa, hay còn chọn được vùng khác? Có **điều chỉnh được công suất phát** không (để giới hạn ≤ 20 dBm conducted, tuân thủ ERP ≤ 500 mW với ăng-ten 9 dBi)?
6. **Thương mại:** Thời hạn bảo hành **cụ thể bao nhiêu tháng** (từ ngày giao hay ngày xuất hoá đơn)? Thời gian giao hàng tới Huế? Giá trên đã gồm **VAT** chưa? Điều kiện thanh toán?

> Riêng khoản "không hỗ trợ lập trình", em xin phép ghi nhận. Bên em sẽ tự tích hợp, nhưng **cần tài liệu giao thức thô ở mục 1** để làm được việc đó. Nếu không có tài liệu này, em đề nghị hai bên thống nhất **điều khoản nghiệm thu tại chỗ**: khi nhận hàng, bên em kiểm tra kết nối TCP và đọc được EPC + RSSI của tem mẫu; nếu không đọc được thì **được quyền trả lại hoặc đổi thiết bị**, vì "không đổi trả" áp dụng cho trường hợp đổi ý, không áp dụng cho trường hợp **hàng không hoạt động đúng chức năng cam kết**.

### 1.5. Quy trình nghiệm thu tại chỗ (đã đóng gói thành công cụ, chạy được ngay khi hàng về)

Vì nhà cung cấp **không hỗ trợ lập trình** và **không đổi trả**, khâu nghiệm thu tại chỗ là **lớp bảo vệ duy nhất**. Toàn bộ quy trình đã được đóng gói thành script, không phải làm tay:

```powershell
# 1) Kết nối đầu đọc vào switch/PC cùng dải mạng, xác định IP thực tế (xem tem trên máy hoặc demo software)
ping 192.168.1.190

# 2) Chạy biên bản nghiệm thu (6 bước tự động)
python scripts/rfid_acceptance_check.py --host 192.168.1.190 --port 9090 --out docs/nghiem_thu_rfid
```

| Bước | Nội dung kiểm tra | Đạt khi |
| :-: | :--- | :--- |
| 1 | `ping` tới IP đầu đọc | Có phản hồi ICMP |
| 2 | Mở TCP tới cổng `9090` | Bắt tay TCP thành công |
| 3 | `query_reader_info` (`AA 01 00`) | Nhận khung `mtype=0x01` hợp lệ CRC |
| 4 | `query_rf_band` (`AA 02 04`) | Trả về mã vùng; **ghi lại mã này** để đối chiếu 918–923 MHz |
| 5 | `query_power` (`AA 02 02`) | Công suất ≤ **20 dBm** (trần ERP 500 mW với ăng-ten 9 dBi) |
| 6 | Đọc tem mẫu (`AA 02 10`) | Nhận ≥ 1 khung `mtype=0x12` có **EPC + RSSI âm hợp lý** |

**Đầu ra:** `docs/nghiem_thu_rfid/<timestamp>.json` (dữ liệu thô, gồm tối đa 20 khung hex) + `<timestamp>.md` (biên bản ký nhận). Exit code `0` = **ĐẠT**, `1` = **KHÔNG ĐẠT**.

**Kiểm thử trước khi hàng về:** chạy giả lập để làm quen quy trình —
`python simulators/rfid_tcp_simulator.py --protocol s130l --port 19090 --region 3 --power 20` rồi trỏ script nghiệm thu vào `--port 19090` (kỳ vọng **ĐẠT**); đổi sang `--region 0 --power 30` để thấy biên bản **KHÔNG ĐẠT** (bắt đúng 2 lỗi cấu hình RF).

### 1.6. Cổng go-live: kiểm tra 12 mắt xích trước khi cắm điện

Nghiệm thu đầu đọc chỉ chứng minh **thiết bị chạy**. Nó **không** chứng minh dữ liệu về tới Laravel và barie có nhảy. Chuỗi đó có 12 mắt xích, và trong lần rà soát ngày 08/12/2026 đã phát hiện **5 lỗi độc lập** khiến "cắm điện là chạy" thất bại dù toàn bộ test đều xanh (xem `PITFALL-EDGE-03`).

```powershell
# Chạy cho từng làn, lặp tới khi in "KẾT LUẬN: ĐẠT"
python scripts/edge_preflight_check.py --gate in
python scripts/edge_preflight_check.py --gate out
```

| # | Mắt xích | Đạt khi |
| :-: | :--- | :--- |
| 1 | `GATE_DEVICE_API_KEY` | Có giá trị (rỗng → `VerifyGateDevice` fail-closed trả 401) |
| 2 | Backend reachable | `GET /api/v1/gate/offline-whitelist` phản hồi |
| 3 | HMAC auth | Chữ ký `sha256=<hmac>` được chấp nhận (không 401) |
| 4 | `GATE_BARRIER_DRIVER` | `http_relay` (**`cache` = không bao giờ gọi HTTP**) |
| 5 | Endpoint barie | `GATE_BARRIER_IN_URL` / `OUT_URL` = `http://127.0.0.1:8787/barrier` |
| 6 | Relay server | `GET http://127.0.0.1:8787/health` phản hồi |
| 7 | Relay token | `GATE_BARRIER_RELAY_TOKEN` trùng giữa Laravel và relay |
| 8 | Đầu đọc TCP | Mở được `RFID_TCP_HOST:9090` |
| 9 | `reader_code` | Khớp bảng `gate_readers` (`RFID_IN_01` / `RFID_OUT_01`) |
| 10 | Hồ sơ RF | Vùng tần số phủ 918–923 MHz, công suất ≤ 20 dBm |
| 11 | Tem đã đăng ký | Có tem `active` gán cho xe `is_active = true` |
| 12 | Barie làn VÀO | `openEntryBarrierIfAllowed()` được gọi cho cả RFID **và** camera |

**Ba biến quyết định barie có mở hay không** (thiếu 1 biến là barie đứng im):

```dotenv
GATE_BARRIER_DRIVER=http_relay
GATE_BARRIER_IN_URL=http://127.0.0.1:8787/barrier
GATE_BARRIER_OUT_URL=http://127.0.0.1:8787/barrier
GATE_BARRIER_RELAY_TOKEN=<chuỗi bí mật, trùng với env của http_relay_server.py>
```

Đổi xong phải chạy `php artisan config:clear`.

**Về barie làn VÀO:** trước đây cả 13 call-site `triggerAutoOpen()` đều truyền `'out'`, còn `getLaneData()` chỉ **hiển thị** `open_auto` cho làn `in` mà không phát lệnh phần cứng nào. Nay logic được gom vào `GateBarrierService::openEntryBarrierIfAllowed()`, dùng chung cho `RfidEventProcessor` và `CameraEventProcessor`, với 2 lớp chặn: xe vãng lai / xe bị khoá (`is_active = false`) **không** tự mở, và khoá `barrier_opened:{session_uuid}` bảo đảm **mỗi phiên chỉ mở 1 lần** (chống bám đuôi).

---

## 2. Kiến trúc Đấu nối Thực tế & Phương án Xử lý Xe Vãng lai

### 2.1. Sơ đồ đấu nối phần cứng – phần mềm (Giai đoạn thí điểm)

```text
  [Camera IP RTSP] ──────────────────────────┐
                                             ▼
  [Đầu đọc S130L] ──(TCP/IP RJ45 ───▶ [PC / Edge Service] ───▶ [Laravel Backend]
                      RS-485/232→USB)   • ai_service (ALPR)      • Sensor Fusion 2 chiều
                                        • rfid_bridge.py         • Anti-Passback & Ví/VietQR
                                             │
                                             ▼
                                     [Module Relay đã mua] ───▶ [Barie / Đèn mô phỏng]
```
*(Ghi chú: Cần đồng bộ thời gian **NTP** giữa PC chạy AI/Bridge và hệ thống để cửa sổ đối soát $\pm 5\text{s}$ chính xác. Khi triển khai thực tế tại Bến xe Huế, barie sẽ đấu song song thêm cảm biến vòng từ & photocell chống hạ cần trúng xe — giai đoạn thí điểm trong phòng lab dùng Module Relay mô phỏng đóng/mở).*

### 2.2. Phương án xử lý Xe vãng lai (không gắn thẻ RFID / chưa đăng ký trước)

Hệ thống áp dụng mô hình **Hybrid trên cùng 01 làn** (chưa cần đập phá tách 2 cổng vật lý ngay, nhưng sẵn sàng mở rộng tách làn khi bến bố trí cổng phụ):
* **Xe tuyến cố định / Xe đội có đăng ký & gắn thẻ RFID (`verified`):** Đối soát chéo thành công → Tự động khấu trừ vào **Ví đội xe nội bộ (mô phỏng cơ chế thu phí không dừng ETC)** theo dạng trả trước hoặc hạn mức công nợ B2B → Tự động kích Module Relay mở barie (`APPROVE_ENTER` / `APPROVE_EXIT`).
* **Xe vãng lai không thẻ (`camera_only`) hoặc xe hết số dư ví:**
  * **Lúc vào (`GUEST_ENTRY_PENDING_APPROVAL`):** Camera AI đọc biển số, tự động mở phiên lưu bến và gán vị trí đỗ để tính thời gian lưu trú; barie giữ trạng thái chờ trực ban bốt bấm xác nhận mở (có thể cấu hình tự mở nếu bến áp dụng làn vãng lai không cần kiểm duyệt đầu vào).
  * **Lúc ra (`PENDING_PAYMENT`):** Hệ thống tính cước tự động theo thời gian đỗ → Sinh **mã VietQR động (chuẩn Napas 247)** (xác nhận tự động qua Webhook IPN ngân hàng khi tích hợp đối tác thanh toán, hoặc xác nhận thủ công bởi trực ban khi thu tiền mặt tại bốt có lưu Audit Log) rồi mới kích mở barie.
* **Xe đã đăng ký nhưng bị khóa/tạm ngưng (`REJECT_INACTIVE`):** Tách riêng khỏi xe vãng lai — hệ thống từ chối mở barie, **không tạo phiên và không gán vị trí đỗ**.
* **Xe biển quá mờ / không đạt chuẩn (`UNVERIFIED`):** Hệ thống đẩy ảnh chụp toàn cảnh (`snapshot`) và ảnh cắt biển số (`plate_crop`) lên màn hình giám sát trực ban (`MANUAL_REVIEW_REQUIRED`), đồng thời cho phép nâng cấp tự động (gắn cùng `track_id`) nếu các khung hình tiếp theo đọc rõ biển.

---

## 3. Điểm mới "THÔNG MINH", Định hướng Bài báo & 03 Khối Mã giả

### 3.1. Phân tích điểm vượt trội ("THÔNG MINH") và Giới hạn hiện tại

| Tiêu chí | Bãi xe siêu thị / truyền thống | Trạm thu phí ETC quốc lộ | Hệ thống Bến xe Thông minh (Đề tài) |
| :--- | :--- | :--- | :--- |
| **Đặc thù môi trường** | Xe con di chuyển chậm, trong nhà, ánh sáng ổn định. | Làn cao tốc tách riêng, khoảng cách xe thưa. | **Môi trường bến xe hỗn hợp:** xe khách vỏ kim loại lớn (phản xạ đa đường UHF), ánh sáng đêm lóa đèn pha, xe tuyến cố định & xe vãng lai đi chung làn. |
| **Định danh & Đối soát** | Quẹt thẻ tầm gần hoặc chỉ chụp ảnh tra cứu hậu kiểm. | RFID UHF tầm xa kết hợp camera chuyên dụng. | **Dung hợp đa cảm biến hai chiều thời gian thực (`±5s`)**: hỗ trợ cả RFID trước Camera lẫn Camera trước RFID; bổ sung **Khớp mềm theo Ma trận nhầm lẫn chữ↔số OCR** (chỉ ghép cặp chữ↔số như `0↔O/D`, `8↔B`, `5↔S`, `1↔I/L`; **cấm tuyệt đối chữ↔chữ ở vị trí sê-ri như `75C↔75D` và cấm số↔số liền kề như `...45↔...46`**). |
| **Khử nhiễu & An ninh** | Dễ đọc lặp khi xe dừng chờ hoặc thiếu kiểm tra chéo. | Hạ tầng phần cứng chuyên dụng chi phí đầu tư cao. | **Khóa nguyên tử Idle Timeout (`SET NX EX`) + Lọc `RSSI ≥ -80 dBm` + Đồng bộ Peak RSSI + Anti-Passback + Phát hiện bám đuôi (Tailgating)** với chi phí phần cứng tối ưu. |
| **Hạch toán & Quản trị** | Vé giấy / thu tiền mặt rời rạc. | Tập trung thu phí lượt qua trạm. | **Hybrid Ví đội xe (mô phỏng cơ chế ETC, Idempotent theo `session_uuid`) + VietQR động** liên thông Real-time giữa **Cổng – Web Admin – Mobile App (3 vai trò)**. |

**Định hướng đóng góp mới cho Bài báo khoa học:**
* *Tên hướng nghiên cứu:* **“Dung hợp đa cảm biến hai chiều (Bidirectional RFID–ALPR Sensor Fusion) tích hợp lọc nhiễu RSSI và khớp mềm theo ma trận nhầm lẫn ký tự cho bến xe khách hỗn hợp”**.
* *Lưu ý minh bạch về giới hạn chống giả mạo (nêu rõ trong Luận văn & Bài báo):* Cơ chế hiện tại phát hiện hiệu quả hành vi **tráo thẻ RFID giữa các xe khác biển** và **quay vòng thẻ (Anti-Passback)**, nhưng chưa xử lý bài toán *ảnh biển số in giả (liveness)* hoặc *sao chép mã EPC vật lý mức phần cứng (TID cryptographic authentication)*.

### 3.2. Diễn giải trực quan: Cơ chế Khử nhiễu RFID & Chống tráo thẻ

Để dễ hình dung trước khi đi vào chi tiết mã giả, hai bài toán cốt lõi của phân hệ RFID được hệ thống giải quyết như sau:

* **Thuật toán Khử nhiễu RFID UHF (3 lớp lọc liên tiếp):**
  1. *Lọc nhiễu tín hiệu yếu / Đọc nhầm làn bên cạnh (Cross-Read Filtering):* Đầu đọc UHF tầm xa có thể bắt nhầm sóng phản xạ từ xe đang đỗ xa hoặc xe ở làn đối diện. Hệ thống loại bỏ ngay mọi gói tin có cường độ sóng `RSSI < -80 dBm` (sóng yếu) và chỉ nhận các gói nằm trong vùng đọc sát barie.
  2. *Lọc bão gói tin trùng lặp (Atomic Idle-Timeout 10s):* Khi một xe đi chậm hoặc dừng trước cổng, đầu đọc bắn ra hàng chục gói tin/giây cho cùng một thẻ. Hệ thống dùng **khóa nguyên tử trên RAM (`SET NX EX`)** theo từng làn (`gate:reader:epc`) để chỉ ghi nhận đúng **01 sự kiện duy nhất**, đồng thời **gia hạn thời gian chờ (Idle Timeout)** ở mọi gói trùng để xe đứng chờ barie bao lâu cũng không bị ghi nhận 2 lần hay trừ tiền trùng.
  3. *Theo dõi đỉnh tín hiệu (Peak RSSI Tracking) & Chuẩn hóa định dạng:* Trong khi lọc bỏ các gói trùng, hệ thống vẫn giữ lại và đồng bộ giá trị cường độ sóng mạnh nhất (`Peak RSSI`) xuống CSDL phục vụ đánh giá chất lượng vùng phủ, đồng thời loại bỏ gói nhiễu không đúng định dạng hex EPC.

* **Thuật toán Chống tráo thẻ & Gian lận (3 lớp bảo vệ chéo):**
  1. *Đối soát chéo 2 chiều Camera AI ↔ Thẻ RFID (`Bidirectional Sensor Fusion ±5s`):* Khi xe tiến vào cổng, hệ thống đối chiếu biển số gắn với mã chip RFID và biển số do Camera AI đọc được thực tế trên đầu xe (bất kể RFID đọc trước Camera hay Camera đọc trước RFID). Nếu xe B bóc tem từ xe A dán sang → biển số Camera đọc là B nhưng thẻ RFID báo xe A → hệ thống lập tức gắn cờ **`mismatch`**, **khóa cứng barie (`HOLD_SECURITY_ALERT`)** và gửi cảnh báo đỏ cho trực ban.
  2. *Khớp mềm có điều kiện tránh báo động giả ban đêm (Digit-Letter Confusion Matching):* Để tránh chặn nhầm xe hợp lệ khi trời tối/mưa làm OCR nhầm 1 ký tự chữ↔số (như `8↔B`, `0↔O`, `5↔S`), hệ thống chỉ cho phép khớp mềm khi độ tin cậy OCR thấp (`< 0.85`), ứng viên RFID duy nhất và sai khác thuộc đúng cặp chữ↔số — **cấm tuyệt đối** khớp mềm giữa các xe khác sê-ri (`75C↔75D`) hay các xe cùng hãng biển liền số (`...45↔...46`).
  3. *Chống quay vòng thẻ (Anti-Passback) & Kiểm tra trạng thái thẻ:* Nếu một thẻ đang có phiên mở ở trong bến mà lại được mang ra cổng Vào quét tiếp, hệ thống kích hoạt cảnh báo **`Anti-Passback`** và chặn mở barie. Các thẻ chưa đăng ký (`unregistered`) hoặc thẻ đã bị khóa/báo mất (`inactive`) đều bị tách nhánh riêng và không được phép tạo phiên lưu bến.

### 3.3. Trọn bộ 03 Khối Mã giả Chi tiết (Đồng bộ với Mã nguồn)

*Ghi chú kiểm chứng phần mềm:* Toàn bộ các nâng cấp logic (chặn tác dụng phụ trước quyết định an ninh, tách `REJECT_INACTIVE`, khóa cặp chữ↔chữ trong ma trận nhầm lẫn, chống zombie key, khóa mở barie 1 lần/phiên) đã được kiểm thử bằng bộ test tự động (**58/58** test Python `ai_service/test_alpr.py` và **341/341** test / **1.683 assertions** Backend Laravel). *Các bài test này chứng minh tính đúng đắn của logic phần mềm theo kịch bản thiết kế; hiệu năng ngoài thực địa sẽ được đánh giá riêng bằng thực nghiệm FAR/FRR kèm khoảng tin cậy Wilson 95% ở Chương 3.*

#### Algorithm 1: Pipeline ALPR Đa tầng, Ma trận Nhầm lẫn Chữ↔Số & Nâng cấp `UNVERIFIED`

```text
ALGORITHM 1: Multi-Stage ALPR with Scale-Invariant Sharpness, Circular-24/2023/TT-BCA Parsing,
             Digit-Letter Confusion Dedup and Upgradable Unverified Fallback
------------------------------------------------------------------------------------------------
INPUT & CONSTANTS:
  - Frame_t                    : Khung hình RTSP tại thời điểm t
  - Zone                       : Detection_ROI và Trigger_Zone
  - CANONICAL_SIZE = (160, 64) : Kích thước chuẩn hóa khi tính phương sai Laplace (scale-invariant)
  - SHARPNESS_MIN = 18.0       : Ngưỡng độ nét tối thiểu trên ảnh chuẩn hóa 160x64 (chọn theo thực nghiệm)
  - min_votes = 2, min_ocr_conf = 0.40, dedup_sec = 20.0, unverified_hits = 6
  - CONFUSION_GROUPS           : {0,O,D,Q,C,U}, {1,I,L,J}, {2,Z}, {3,E}, {4,A}, {5,S,F}, {6,G}, {7,T,Y}, {8,B}, {9,P}
                                 (Ràng buộc: chỉ cho phép hoán đổi chữ<->số, CẤM chữ<->chữ như C<->D ở vị trí sê-ri)
  - LookupTables               : Bảng mã tỉnh, sê-ri và ánh xạ theo Thông tư 24/2023/TT-BCA

BEGIN
  1. (Vehicles, Plates, Matches) <- YOLOv8_Detect(Frame_t, Zone.Detection_ROI)
  2. ActiveTracks <- VehicleTracker.Update(Matches, Vehicles)
     // Cập nhật hướng di chuyển (is_advancing / is_retreating) và cờ is_tailgating khi khoảng cách 2 track < ngưỡng
  3.
  4. FOR EACH (vehicle, plate) IN Matches DO
  5.    track <- FindTrackByIoU(ActiveTracks, vehicle.bbox, iou_thresh = 0.25)
  6.    // Nếu đã chốt biển hợp chuẩn -> bỏ qua OCR; nếu mới phát UNVERIFIED -> vẫn đọc tiếp để nâng cấp
  7.    IF track.emitted_plate NOT IN {NULL, "UNVERIFIED"} THEN CONTINUE
  8.
  9.    // Đo độ nét bất biến kích thước trên ảnh gốc đã resize về 160x64 (trước CLAHE để tránh khuếch đại nhiễu)
 10.    Crop_raw  <- CropImage(Frame_t, plate.bbox)
 11.    Crop_norm <- Resize(Grayscale(Crop_raw), CANONICAL_SIZE)
 12.    sharpness <- Variance(Laplacian(Crop_norm))
 13.    track.UpdateBestFrame(Crop_raw, plate.bbox, score = 0.7 * sharpness + 0.3 * (plate.conf * 100))
 14.
 15.    in_trigger <- Zone.InTriggerZone(vehicle.bbox)
 16.    IF in_trigger AND track.emitted_plate IS NULL THEN track.trigger_zone_hits++
 17.
 18.    IF NOT in_trigger AND 0 < sharpness < SHARPNESS_MIN THEN CONTINUE
 19.    Crop_enh <- ApplyCLAHE(PerspectiveRectification(Crop_raw))
 20.    (raw_lines, ocr_conf) <- PlateOcrEngine.Recognize(Crop_enh)
 21.
 22.    plate_std   <- ParseAndCorrectByRegex(JoinLinesTopToBottom(raw_lines), LookupTables)
 23.    plate_color <- ClassifyHSVColor(Crop_raw)
 24.
 25.    IF plate_std IS VALID AND ocr_conf >= min_ocr_conf THEN
 26.       sharp_bonus <- 1.0 + min(max(sharpness, 0.0), 500.0) / 500.0
 27.       track.RecordVote(plate_std, ocr_conf, plate_color, weight = ocr_conf * sharp_bonus, max_len = 15)
 28.    END IF
 29.
 30.    Result <- track.GetWeightedConsensus(min_votes)
 31.    IF Result IS NULL AND in_trigger THEN
 32.       Result <- track.AlignedCharConsensus(min_char_votes = max(3, min_votes + 1), min_avg_conf = 0.72)
 33.    END IF
 34.
 35.    // Nhánh Fallback UNVERIFIED khi biển mờ/không chuẩn (gắn track_id để tự đóng tác vụ thủ công nếu nâng cấp sau)
 36.    IF Result IS NULL AND in_trigger AND track.emitted_plate IS NULL AND track.trigger_zone_hits >= unverified_hits THEN
 37.       IF NOT IsRecentlySent("UNVERIFIED", track.track_id, dedup_sec) THEN
 38.          track.emitted_plate <- "UNVERIFIED"
 39.          EMIT CamEvent("UNVERIFIED", conf = 0.0, track, BestSnapshot = track.best_plate_crop)
 40.       END IF
 41.       CONTINUE
 42.    END IF
 43.
 44.    // Trigger-Zone Gating + Dedup kép (track_id cho phép nâng cấp từ UNVERIFIED + cặp nhầm lẫn chữ<->số)
 45.    IF Result IS NOT NULL AND in_trigger AND NOT track.IsRetreating() THEN
 46.       IF NOT IsRecentlySent(Result.plate, track.track_id, dedup_sec, CONFUSION_GROUPS) THEN
 47.          track.emitted_plate <- Result.plate
 48.          EMIT CamEvent(Result, track, BestSnapshot = track.best_plate_crop)
 49.       END IF
 50.    END IF
 51. END FOR
END
```

#### Algorithm 2: Khử nhiễu RFID UHF (Chống Zombie Key, Locked Peak RSSI & Reverse Fusion)

```text
ALGORITHM 2: RFID UHF Atomic Idle-Timeout, Anti-Zombie Lock, Peak RSSI Sync & Reverse Fusion
------------------------------------------------------------------------------------------------
INPUT & CONSTANTS:
  - Packet                 : (reader_code, gate_type, epc_code, rssi_dbm, timestamp)   // Đồng bộ NTP
  - W_idle = 10s, RSSI_MIN = -80.0 dBm, PING_THROTTLE = 5s

BEGIN
  1. AssertValidRequest(Packet)    // gate ∈ {'in','out'}, epc hex ^[0-9A-Fa-f]{4,64}$, rssi ∈ [-120, 0]
  2. (epc, gate, reader) <- (UpperCase(Trim(Packet.epc_code)), LowerCase(Packet.gate_type), Trim(Packet.reader_code))
  3. IF Cache.SetNX("rfid_reader_ping:" + reader + ":" + gate, TRUE, TTL = PING_THROTTLE) THEN
  4.    Database.UpsertGateReaderOnline(reader, gate, ServerNow())
  5. END IF
  6. IF Packet.rssi_dbm IS NOT NULL AND Packet.rssi_dbm < RSSI_MIN THEN
  7.    RETURN { status: 'ignored_weak_signal', is_duplicate: FALSE, is_ignored: TRUE, rssi: Packet.rssi_dbm }
  8. END IF
  9.
 10. cache_key   <- "rfid_dedup:" + gate + ":" + reader + ":" + epc
 11. owner_token <- GenerateUUID()
 12. acquired    <- Cache.SetNX(cache_key, { owner_token, event_uuid: NULL, rssi: Packet.rssi_dbm, read_count: 1 }, TTL = W_idle)
 13.
 14. IF NOT acquired THEN
 15.    WITH CacheLock("lock:" + cache_key):
 16.       Entry <- Cache.Get(cache_key)
 17.       // Chống hồi sinh zombie key: nếu key vừa hết hạn hoặc bị rollback xóa -> KHÔNG ghi lại event_uuid = NULL
 18.       IF Entry IS NULL THEN RETURN { status: 'ignored_transient_retry', is_duplicate: FALSE, is_ignored: TRUE }
 19.       Entry.read_count++
 20.       IF Packet.rssi_dbm IS NOT NULL AND (Entry.rssi IS NULL OR Packet.rssi_dbm > Entry.rssi) THEN
 21.          Entry.rssi <- Packet.rssi_dbm
 22.          IF Entry.event_uuid IS NOT NULL THEN Database.UpdateVehicleEventRssi(Entry.event_uuid, Entry.rssi)
 23.       END IF
 24.       Cache.Put(cache_key, Entry, TTL = W_idle)                      // Gia hạn Idle Timeout trên key hợp lệ
 25.    END WITH
 26.    RETURN { status: 'ignored_duplicate', event_uuid: Entry.event_uuid, peak_rssi: Entry.rssi, is_duplicate: TRUE }
 27. END IF
 28.
 29. TRY
 30.    Tag <- Database.FindRfidTagWithVehicle(epc)
 31.    (tag_state, Vehicle, plate, conf, proc_status) <- ClassifyTagState(Tag)     // active | inactive | unregistered
 32.    Event <- Database.CreateVehicleEvent(source='rfid', gate, reader, epc, plate, Packet.rssi_dbm, conf, proc_status)
 33.
 34.    WITH CacheLock("lock:" + cache_key):
 35.       Cur <- Cache.Get(cache_key)
 36.       peak_rssi  <- max(Packet.rssi_dbm, Cur?.rssi)
 37.       read_count <- max(1, Cur?.read_count ?? 1)
 38.       Cache.Put(cache_key, { owner_token, event_uuid: Event.uuid, rssi: peak_rssi, read_count }, TTL = W_idle)
 39.    END WITH
 40.    IF peak_rssi > Packet.rssi_dbm THEN Database.UpdateVehicleEventRssi(Event.uuid, peak_rssi)
 41.
 42.    // REVERSE FUSION (Chiều RFID đến sau Camera trong ±5s–10s):
 43.    //   - Cổng IN  : nếu có phiên camera_only cùng biển -> hợp nhất 'verified';
 44.    //                nếu có phiên camera_only khác biển (không thuộc cặp nhầm lẫn chữ<->số) -> đánh 'mismatch' + Push Alert.
 45.    //   - Cổng OUT : nếu phiên đã đóng trong 10s trước (camera_only đã tính cước/VietQR) -> hợp nhất trạng thái mà KHÔNG trừ tiền lại;
 46.    //                nếu chưa đóng -> tính cước, trừ ví (idempotent) và mở barie tối đa 1 lần qua khóa barrier_opened:{session_uuid}.
 47.    Session <- NULL; anti_passback <- FALSE
 48.    IF tag_state == 'active' AND Vehicle IS NOT NULL THEN
 49.       (Session, anti_passback) <- HandleRfidSessionAndReverseFusion(gate, plate, Vehicle, Event)
 50.    ELSE
 51.       LogSecurityWarning(epc, tag_state, reader, gate)
 52.    END IF
 53.    BroadcastRealtimeEvent(Event, Session, gate, plate)
 54.    RETURN { status: 'recorded', event_uuid: Event.uuid, session_uuid: Session?.uuid, tag_state, anti_passback }
 55. CATCH Exception e:
 56.    IF Cache.Get(cache_key)?.owner_token == owner_token THEN Cache.Delete(cache_key)
 57.    RETHROW e
 58. END TRY
END
```

#### Algorithm 3: Dung hợp Đa cảm biến 5 Tầng (Bảo mật trước Tác dụng phụ, `REJECT_INACTIVE` & Khóa Mở Barie 1 Lần)

```text
ALGORITHM 3: 5-Stage Bidirectional Sensor Fusion, Security-First Session & Once-Per-Session Barrier Trigger
------------------------------------------------------------------------------------------------
INPUT & CONSTANTS:
  - CamPayload                : Sự kiện từ Algorithm 1 (camera_code, gate_type, detected_plate,
                                confidence, is_tailgating, event_time)
  - W_cam = 8s, W_fuse = 5s, SOFT_FUZZY_CONF = 0.85
  - CONFUSION_GROUPS          : Ma trận nhầm lẫn chữ<->số (cấm chữ<->chữ như C<->D và số<->số liền kề)

BEGIN
  1. // TẦNG 0: Chuẩn hóa, Tách nhánh UNVERIFIED & Khóa nguyên tử Camera (kèm owner_token)
  2. (plate, gate) <- (NormalizePlate(CamPayload.detected_plate), LowerCase(CamPayload.gate_type))
  3. IF plate IN {'', 'UNKNOWN', 'UNVERIFIED'} THEN
  4.    RecordRawEvent(CamPayload, detected_plate = NULL)
  5.    RETURN { fusion_status: 'camera_only', allow_gate_open: FALSE, decision: 'MANUAL_REVIEW_REQUIRED' }
  6. END IF
  7. cam_key <- "cam_dedup:" + gate + ":" + CamPayload.camera_code + ":" + plate
  8. owner_token <- GenerateUUID()
  9. IF NOT Cache.SetNX(cam_key, { owner_token, conf: CamPayload.confidence }, TTL = W_cam) THEN
 10.    RETURN { status: 'ignored_duplicate', is_duplicate: TRUE }
 11. END IF
 12.
 13. TRY
 14.    // TẦNG 1: SENSOR FUSION (Chỉ đối soát thẻ RFID đã định danh; xếp hạng Gần thời gian -> Peak RSSI)
 15.    Candidates <- Database.QueryRegisteredRfidEvents(gate, detected_plate IS NOT NULL, [t - W_fuse, t + W_fuse])
 16.    Ranked     <- SortBy(Candidates, ASC abs(event_time - CamPayload.event_time), DESC rssi_value)
 17.
 18.    IF Ranked IS EMPTY THEN
 19.       (fusion_status, match_mode, effective_plate) <- ('camera_only', 'none', plate)
 20.    ELSE IF EXISTS c IN Ranked WHERE c.plate == plate THEN
 21.       (fusion_status, match_mode, effective_plate) <- ('verified', 'exact', plate)
 22.    ELSE IF CamPayload.confidence < SOFT_FUZZY_CONF THEN
 23.       SoftSet <- { c.plate FOR c IN Ranked WHERE IsDigitLetterConfusionMatch(c.plate, plate, CONFUSION_GROUPS) }
 24.       IF Count(SoftSet) == 1 THEN
 25.          (fusion_status, match_mode, effective_plate) <- ('verified', 'soft_fuzzy', OnlyElement(SoftSet))
 26.       ELSE
 27.          (fusion_status, match_mode, effective_plate) <- ('mismatch', 'mismatch', plate)
 28.       END IF
 29.    ELSE
 30.       (fusion_status, match_mode, effective_plate) <- ('mismatch', 'mismatch', plate)
 31.    END IF
 32.
 33.    Vehicle <- Database.FindVehicleByNormalizedPlate(effective_plate)
 34.    Event   <- Database.CreateCameraEvent(effective_plate, fusion_status, CamPayload)
 35.
 36.    // TẦNG 2: KIỂM TRA AN NINH & TRẠNG THÁI PHƯƠNG TIỆN TRƯỚC KHI CHẠY TÁC DỤNG PHỤ
 37.    is_inactive          <- (Vehicle IS NOT NULL AND NOT Vehicle.is_active)
 38.    pre_security_blocked <- (fusion_status == 'mismatch' OR CamPayload.is_tailgating)
 39.    anti_passback        <- FALSE
 40.    Session              <- NULL
 41.
 42.    // TẦNG 3 & 4: QUẢN LÝ PHIÊN + GIAO DỊCH ĐỊA PHƯƠNG IDEMPOTENT (Bỏ qua hoàn toàn nếu xe bị khóa is_inactive)
 43.    IF NOT is_inactive THEN
 44.       IF pre_security_blocked THEN
 45.          Session <- RecordSecurityAudit(gate, effective_plate, Vehicle, Event, fusion_status)   // Không slot/trừ tiền
 46.       ELSE IF gate == 'in' THEN
 47.          IF ExistsOpenSessionWithin(effective_plate, 10s) THEN
 48.             Session <- FuseIntoExistingSession(fusion_status, Vehicle)
 49.          ELSE IF ExistsOlderOpenSession(effective_plate) THEN
 50.             anti_passback <- TRUE; Session <- ExistingOpenSession
 51.          ELSE
 52.             Session <- CreateEntrySessionAndAssignSlot(effective_plate, Vehicle, fusion_status)
 53.          END IF
 54.       ELSE IF gate == 'out' THEN
 55.          Session <- FindOpenSessionOrRecentClosed(effective_plate, 10s)
 56.          IF Session IS NULL THEN Session <- CreateEmergencyExitSession(effective_plate, Vehicle, fusion_status)
 57.          fee <- CalculateParkingFee(Vehicle?.vehicle_type ?? 'bus_45', Session.entry_time, Event.event_time)
 58.          SaveSessionFeeAndReleaseSlot(Session, fee)
 59.
 60.          should_open <- (Session.payment_status == 'paid')
 61.          IF NOT should_open AND fusion_status == 'verified' AND Vehicle?.wallet IS NOT NULL THEN
 62.             ref_code <- "GATE_OUT_SESSION_" + Session.session_uuid
 63.             WITH DistributedLock("wallet_deduct_" + wallet.id) AND DB_Transaction(SELECT FOR UPDATE):
 64.                IF NOT ExistsTransaction(wallet.id, ref_code) AND wallet.CanAfford(fee) THEN
 65.                   Txn <- wallet.DeductAndCreateTransaction(fee, effective_plate, Session.id, ref_code)
 66.                   Database.MarkSessionPaid(Session, 'vetc_wallet', Txn.code)
 67.                   should_open <- TRUE
 68.                END IF
 69.             END WITH
 70.          END IF
 71.          // Chỉ kích mở barie TỐI ĐA 1 LẦN cho mỗi session_uuid sau khi commit xong (tránh xe bám đuôi lọt qua)
 72.          IF should_open AND Cache.SetNX("barrier_opened:" + Session.session_uuid, TRUE, TTL = 60s) THEN
 73.             DB.AfterCommit(() -> TriggerAutoOpenBarrier('out', Session.id))
 74.          END IF
 75.       END IF
 76.    END IF
 77.
 78.    // TẦNG 5: QUYẾT ĐỊNH TÁCH BẠCH CHO TỪNG TRẠNG THÁI & TỪNG CỔNG
 79.    IF pre_security_blocked OR anti_passback THEN
 80.       RETURN { fusion_status, anti_passback, allow_gate_open: FALSE, decision: 'HOLD_SECURITY_ALERT' }
 81.    ELSE IF is_inactive THEN
 82.       RETURN { fusion_status, allow_gate_open: FALSE, decision: 'REJECT_INACTIVE' }
 83.    ELSE IF gate == 'out' THEN
 84.       IF Session?.payment_status == 'paid' THEN
 85.          RETURN { fusion_status, allow_gate_open: TRUE, decision: 'APPROVE_EXIT' }
 86.       ELSE
 87.          RETURN { fusion_status, allow_gate_open: FALSE, decision: 'PENDING_PAYMENT' }
 88.       END IF
 89.    ELSE IF Vehicle IS NOT NULL AND Vehicle.is_active THEN
 90.       RETURN { fusion_status, allow_gate_open: TRUE, decision: 'APPROVE_ENTER' }
 91.    ELSE
 92.       RETURN { fusion_status, allow_gate_open: FALSE, decision: 'GUEST_ENTRY_PENDING_APPROVAL' }
 93.    END IF
 94. CATCH Exception e:
 95.    IF Cache.Get(cam_key)?.owner_token == owner_token THEN Cache.Delete(cam_key)
 96.    RETHROW e
 97. END TRY
END
```

---

## 4. Đính chính Minh bạch Chương 3 & Lộ trình Chốt trước 31/12/2026 (kèm Phương án B)

> **Lưu ý về bản Word đã nộp tạm trên hệ thống:** Phần số liệu tại Chương 3 trong bản thảo nộp lên hệ thống hiện mới là **số liệu sơ bộ / khung giữ chỗ** (bao gồm kết quả thử nghiệm ban đầu trên tập mẫu nhỏ và dữ liệu mô phỏng) để tránh khóa cổng nộp. Sau khi thu đủ dữ liệu ban đêm và thực nghiệm trên đầu đọc S130L, em sẽ **thay thế Chương 3 bằng số liệu đo kiểm thực tế** — và **gắn nhãn minh bạch từng bảng là `Đo thực nghiệm` hay `Mô phỏng`**. Việc thu thập và sử dụng hình ảnh/biển số xe phục vụ nghiên cứu trong luận văn cũng sẽ xin xác nhận phép sử dụng từ phía Công ty CP Bến xe Huế.

### 4.1. Kế hoạch 04 Thí nghiệm Thực địa (kèm Cỡ mẫu & Khoảng tin cậy)

1. **Thí nghiệm 1 — Đánh giá ALPR theo điều kiện môi trường & Ablation Study:** Tách rõ độ chính xác Ban ngày / Ban đêm lóa đèn / Góc nghiêng; phân loại chi tiết các ca lỗi (False Negative, nhầm 1 ký tự, nhánh `UNVERIFIED`).
2. **Thí nghiệm 2 — Đo suy hao kính phim cách nhiệt & Hiệu chuẩn `RSSI_MIN`:** Đo phân bố RSSI và tỷ lệ đọc thành công của S130L + tem anti-glass ở cự ly `1m – 6m`.
3. **Thí nghiệm 3 — Đánh giá Khử nhiễu, Sensor Fusion & Tailgating (FAR / FRR kèm khoảng tin cậy Wilson 95%):** Đặt mục tiêu $n \ge 75$ lượt thử cho mỗi kịch bản *(cận trên Wilson 95% dưới 5% khi không quan sát thấy trường hợp lọt; báo cáo kèm số xe/số thẻ khác nhau)* trên các tình huống *(xe chuẩn, xe mờ biển ban đêm nhầm cặp chữ↔số, xe liền số/khác sê-ri tráo thẻ, xe quay vòng Anti-Passback, và xe nối đuôi Tailgating giờ cao điểm)*, đồng thời so sánh trực tiếp `Camera-only` vs. `RFID-only` vs. `Sensor Fusion`.
4. **Thí nghiệm 4 — Đo độ trễ toàn trình End-to-End:** Đo thời gian từ lúc xe tiến vào Trigger Zone / vùng sóng UHF đến khi **Module Relay đóng tiếp điểm mở barie**.

### 4.2. Lộ trình thực hiện (08/12 → 31/12/2026) & Phương án Dự phòng (Plan B)

| Giai đoạn | Thời gian | Đầu việc trọng tâm | Phương án dự phòng (Plan B) |
| :--- | :---: | :--- | :--- |
| **Chặng 1: Chuẩn bị & Hoàn thiện Chương 1–2** | `08/12 – 15/12` | • Chốt đặt 01 S130L + 15–20 tem dán kính (bỏ ZKTeco C3).<br>• Đấu nối Module Relay thật + dựng khung `rfid_bridge.py`.<br>• Thu thêm video ban đêm; cập nhật 3 khối Mã giả & bảng so sánh "THÔNG MINH" vào Chương 1–2. | Nếu đặt hàng trễ 1–2 ngày, ưu tiên hoàn tất trước toàn bộ benchmark Camera ban đêm (Thí nghiệm 1) trên dữ liệu video thực tế. |
| **Chặng 2: Thực nghiệm Tổng lực trên Phần cứng thật** | `16/12 – 24/12` | • Đấu nối S130L vào PC theo SDK SmartID.<br>• Chạy đủ 04 thí nghiệm thực địa (S130L + Camera đêm + Fusion + Relay) & quay video demo E2E. | **Nếu S130L chưa về trước `20/12`:** Chạy Thí nghiệm 1 & 4 trên Camera/Relay thật; phần RFID ở Thí nghiệm 2–3 báo cáo theo kịch bản mô phỏng **có gắn nhãn rõ ràng**, tránh lấp số liệu vội. |
| **Chặng 3: Viết Chương 3 & Chốt Bản chính** | `25/12 – 30/12` | • Hoàn thiện Chương 3 theo dữ liệu đã đo kiểm (đánh dấu rõ thực nghiệm vs. mô phỏng).<br>• Chuẩn bị slide bảo vệ & khung đề cương Bài báo khoa học. | Đảm bảo chốt nộp bản Word/PDF hoàn chỉnh trước hạn **31/12/2026**. |
