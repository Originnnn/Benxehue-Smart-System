# Sổ tay Lỗi Thực địa — Phần cứng Edge & IoT (`bxh-edge-iot`)

> Tài liệu này lưu trữ **các sự cố phần cứng, cổng COM, mạng, điện và vận hành barie thực tế tại Bến xe Huế** do chủ dự án trực tiếp cung cấp (không suy đoán từ code). Chuyên gia `bxh-edge-iot` bắt buộc đọc tệp này trước khi sửa logic relay, RFID bridge, bộ đệm offline hoặc dịch vụ NSSM.

## Quy chuẩn ghi nhận sự cố mới
Mỗi mục ghi theo cấu trúc 7 dòng cố định:
- **Mã sự cố**: `PITFALL-EDGE-XX — <Tên ngắn gọn>`
- **Mức độ tin cậy**: `Quan sát sơ bộ` | `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Hoàn cảnh xảy ra (mất mạng, cúp điện, khởi động lại IPC, đổi cổng USB...)
- **Triệu chứng**: Biểu hiện thực tế ở barie, đèn relay hoặc đầu đọc RFID
- **Nguyên nhân gốc**: Nguyên nhân phần cứng/driver/hệ điều hành/quy trình trực ban
- **Quy tắc xử lý bắt buộc**: Quy trình fail-safe hoặc thao tác phần cứng bắt buộc phải giữ
- **Cách kiểm chứng**: Lệnh test (`test_relay.py`, dry-run, offline test) hoặc kịch bản xác nhận

---

### [MẪU ĐỊNH DẠNG — KHÔNG PHẢI SỰ CỐ THẬT]
- **Mã sự cố**: `PITFALL-EDGE-00 — (Mẫu tham khảo)`
- **Mức độ tin cậy**: `Đã xác nhận thực địa`
- **Điều kiện thực địa**: Ví dụ: Mất mạng LAN/Internet tại bốt gác hoặc barie bị kẹt/cúp điện đột ngột.
- **Triệu chứng**: Xe qua cổng bị kẹt hoặc relay không phản hồi đúng trạng thái.
- **Nguyên nhân gốc**: Mô tả nguyên nhân phần cứng/mạng thực tế tại bốt barie.
- **Quy tắc xử lý bắt buộc**: Quy trình fail-safe hoặc thao tác dự phòng bắt buộc cho phần mềm & trực ban.
- **Cách kiểm chứng**: Kịch bản mô phỏng offline hoặc test relay cần chạy lại.

---

## Nhật ký Lỗi Thực địa (Đã ghi nhận)

- **Trạng thái thực địa (2026-12-08)**: Chưa có dữ liệu vận hành ngoài thực tế (mất mạng: chưa có; treo `COM13`: chưa gặp; cúp điện: chưa có). Chuyên gia phải coi các kịch bản lỗi vật lý/mất điện/mất mạng tại bốt gác là **chưa được kiểm chứng thực địa** khi đánh giá rủi ro.

---

### PITFALL-EDGE-01 — `UnicodeEncodeError: 'charmap' codec` khi in log tiếng Việt
- **Mã sự cố**: `PITFALL-EDGE-01 — Console cp1258 không mã hoá được dấu tiếng Việt`
- **Mức độ tin cậy**: `Đã xác nhận trên máy dev` (Windows 11, Python 3.14, console code page `cp1258`)
- **Điều kiện thực địa**: Chạy bất kỳ script Python nào trong `scripts/`, `simulators/`, `ai_service/` có `print()` chứa tiếng Việt, khi `sys.stdout.encoding == 'cp1258'` (mặc định của Windows tiếng Việt) và không đặt `PYTHONIOENCODING=utf-8`.
- **Triệu chứng**: Tiến trình chết giữa chừng với `UnicodeEncodeError: 'charmap' codec can't encode character '\xe3'`; test suite báo `FAILED (errors=N)` dù logic đúng; log NSSM service rỗng hoặc dừng đột ngột.
- **Nguyên nhân gốc**: Python trên Windows lấy encoding của console (cp1258) làm encoding mặc định cho `sys.stdout`. Bảng mã cp1258 là bảng mã **tổ hợp** (combining diacritics) nên không chứa các ký tự dựng sẵn như `ã` (U+00E3), `ế` (U+1EBF) → không thể encode.
- **Quy tắc xử lý bắt buộc**: Mọi module Python có in tiếng Việt **phải** gọi `configure_console_encoding()` (từ `ai_service/console_encoding.py`) hoặc `_configure_console_encoding()` (bản local trong `scripts/`, `simulators/`) **ngay sau docstring, trước mọi `print()`**. Tuyệt đối không dựa vào biến môi trường `PYTHONIOENCODING` vì NSSM service không kế thừa shell env.
- **Cách kiểm chứng**: `python -m unittest test_alpr` (trong `ai_service/`) và `python -m unittest scripts.test_rfid_driver_transport` phải trả exit code `0` **khi không** set `PYTHONIOENCODING`. Kiểm tra nhanh: `python -c "import sys; print(sys.stdout.encoding)"` → phải in `utf-8` sau khi module được import.

---

### PITFALL-EDGE-02 — Nhà cung cấp S130L không cung cấp tài liệu giao thức thô & không đổi trả
- **Mã sự cố**: `PITFALL-EDGE-02 — Vendor S130L: "Có SDK và tài liệu hướng dẫn, không hỗ trợ Lập trình" + "không đổi trả"`
- **Mức độ tin cậy**: `Đã xác nhận bằng văn bản báo giá của nhà cung cấp` (phản hồi RFQ, đợt mua 1)
- **Điều kiện thực địa**: Khi cần sửa/đối chiếu `S130LDriver` trong `scripts/rfid_hardware_bridge.py` (khung `0xAA`, CRC-16/BUYPASS, TLV `pid=1` = RSSI) hoặc khi thiết bị lỗi ngay sau khi nhận.
- **Triệu chứng**: Không có PDF *Communication Protocol* thô để đối chiếu; chỉ có SDK .NET/Java + demo software. Khi parser sai (ví dụ offset TLV lệch, RSSI ra giá trị dương vô lý), **không có nguồn tham chiếu chính thức** để phân xử. Nếu thiết bị chết khi nhận hàng → **không được đổi trả**, chỉ bảo hành theo hãng.
- **Nguyên nhân gốc**: Nhà cung cấp là đại lý thương mại, không phải đơn vị tích hợp; họ không cam kết hỗ trợ lập trình. `S130LDriver` hiện được **dựng ngược từ thư viện `hrp`** (Clou/Hopeland CL7206) — **chưa được vendor xác nhận**.
- **Quy tắc xử lý bắt buộc**:
  1. **Nghiệm thu tại chỗ trước khi ký nhận**: chạy `python scripts/rfid_acceptance_check.py --host <IP thật> --port 9090 --out docs/nghiem_thu_rfid`. Script tự thực hiện 6 bước (ping → TCP → reader info → vùng tần số → công suất → đọc tem) và xuất **biên bản JSON + Markdown** kèm khung hex thô. **Không ký nhận nếu biên bản ghi `KHÔNG ĐẠT`** (exit code `1`).
  2. **Lưu log hex thô** (`raw`) của ít nhất 20 khung `mtype=0x12` thật vào `docs/` để làm bộ dữ liệu đối chiếu; nếu parser sai thì có bằng chứng. Script nghiệm thu đã tự lưu tối đa 20 khung vào `raw_frames` của biên bản.
  3. **Không giả định** giá trị RSSI là dBm cho tới khi đo thực tế: đặt thẻ ở 1 m / 3 m / 6 m và ghi lại giá trị thô, so với ngưỡng `RSSI_MIN_DBM = -80.0` trong `RfidEventProcessor`.
  4. **Cấu hình vùng tần số**: dải hợp quy VN là **918,4–923 MHz** (Thông tư 08/2021/TT-BTTTT, ≤ 500 mW ERP), **không phải** 920–925 MHz như tài liệu cũ. Bridge có `apply_rf_profile()` + `RFID_S130L_CONFIGURE_RF` (mặc định **TẮT**) để tự set vùng/công suất, nhưng **chỉ bật sau khi** đọc được mã vùng thực tế của máy (bước 4 của script nghiệm thu in ra `query_rf_band`). Bảng `HOPELAND_RF_REGIONS` công khai **không có mã nào phủ đúng 918–923 MHz** → nếu máy trả về mã `3` (FCC 902–928) thì phải xin văn bản xác nhận của nhà cung cấp rằng máy đã khoá kênh trong 918–923 MHz.
  5. **Trần công suất**: 500 mW ERP = 26,99 dBm ERP; ERP dùng dBd (`dBd = dBi − 2,15`). Ăng-ten 9 dBi → **20 dBm conducted**. `RfProfile.validate()` sẽ **raise** nếu `RFID_S130L_POWER_DBM` vượt trần này.
- **Cách kiểm chứng**: `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_acceptance` (42+ test) phải xanh; sau đó chạy `python scripts/rfid_acceptance_check.py --host 192.168.1.116 --port 9090 --out docs/nghiem_thu_rfid/s130l` và lưu biên bản vào `docs/nghiem_thu_rfid/`.
- **Cập nhật đã xác minh từ SDK chính hãng (`RFIDReaderAPI.dll` v4.50) & máy thật `192.168.1.116:9090` (2026-12-14)**:
  - Đã đối chiếu chính xác toàn bộ khung lệnh, 20 mã TLV (`pid=0x01..0x14`), công thức `ConvertRssi2dB` (`pid=0x01` unsigned Impinj 8-bit float vs `pid=0x11` signed dBm) và bitmask ăng-ten `eAntennaNo`.
  - Máy thật (`firmware 2.7.0.1 / HLRFQM_Dec 26 2023`, MAC `04-EE-E8-1E-4E-BC`) chỉ hỗ trợ vùng `3 (FCC 902–928 MHz)` trong `rf_capability (02 00)`, từ chối vùng `18 (VIE)` (`RX: 01`) và mặc định nhảy ra `924,75–925,75 MHz` @ `30 dBm`. Đã khắc phục bằng cách hạ công suất về `20 dBm` (`AA020100020114F628`) và khoá kênh `Specified` tại kênh `36 = 920,75 MHz` (`AA020500050001000124D600`), đồng bộ `.env` (`RFID_S130L_CONFIGURE_RF=1`, `RFID_S130L_RF_REGION=3`, `RFID_S130L_WORK_FREQ_CHANNEL=36`). Còn lại bước cầm tem thật đưa trước ăng-ten để nghiệm thu khung `mtype=0x12` + RSSI thực địa.

---

### PITFALL-EDGE-03 — Chuỗi 5 lỗi liên hoàn khiến "cắm điện là chạy" thất bại dù mọi test đều xanh
- **Mã sự cố**: `PITFALL-EDGE-03 — Chuỗi ingest RFID → barie bị đứt ở 5 điểm độc lập`
- **Mức độ tin cậy**: `Đã xác nhận trên máy dev` (truy vết toàn chuỗi + test hồi quy)
- **Điều kiện thực địa**: Lần đầu cắm điện đầu đọc S130L thật và quẹt thẻ; hoặc bất kỳ lần đổi `reader_code`, đổi `.env`, đổi driver barie.
- **Triệu chứng**: Thẻ quẹt **không có sự kiện nào** trong `vehicle_events`; hoặc có sự kiện nhưng dashboard hiện `open_auto` mà **barie vật lý không nhảy**; hoặc barie làn RA mở được nhưng làn VÀO thì không; hoặc cảnh báo an ninh `alert_mismatch` bị che thành `open_manual`.
- **Nguyên nhân gốc (5 lỗi độc lập, cùng một chuỗi)**:
  1. **`reader_code` lệch**: bridge mặc định `READER_IN_01`/`READER_OUT_01` nhưng seeder `VehicleAndRfidSeeder` và `GateMonitorService::buildHardwareSnapshot()` dùng `RFID_IN_01`/`RFID_OUT_01` → `GateReader::updateOrCreate` tạo reader "ma", dashboard không thấy thiết bị.
  2. **Bridge không nạp `.env`**: `rfid_hardware_bridge.py` chỉ đọc `os.environ` nên khi chạy tay (`python scripts/rfid_hardware_bridge.py`) thì `GATE_DEVICE_API_KEY` rỗng → `VerifyGateDevice` fail-closed trả **401** cho mọi sự kiện.
  3. **`GATE_BARRIER_DRIVER=cache`**: `GateBarrierService::dispatchHardware()` trả ACK giả `driver: 'cache'` và **không gọi HTTP** → barie không bao giờ nhận lệnh, dù mọi thứ khác đúng.
  4. **Barie làn VÀO chưa bao giờ được kích**: cả 13 call-site `triggerAutoOpen()` đều truyền `'out'`; `getLaneData()` suy ra `barrierState = 'open_auto'` cho làn `in` **chỉ để hiển thị** (`$isRecent && $isApproved`), không có lệnh phần cứng nào.
  5. **Gộp khoá cache auto/manual**: `triggerAutoOpen()` và `manualOverride()` cùng ghi `manual_barrier:{gate}` → `getLaneData()` không phân biệt được tự động với thủ công, khiến `open_auto` và `alert_mismatch` bị nhánh `open_manual` che mất.
- **Quy tắc xử lý bắt buộc**:
  1. **`reader_code` phải khớp bảng `gate_readers`**: seed chuẩn là `RFID_IN_01` / `RFID_OUT_01`. Trước khi chạy, kiểm tra `SELECT reader_code FROM gate_readers;` và đặt `RFID_READER_CODE` tương ứng.
  2. **Mọi tiến trình Edge phải nạp `.env` qua `scripts/edge_env.py`** (`from edge_env import load_dotenv`) **trước** khi đọc `os.environ`. Hàm này không ghi đè env có sẵn nên `AppEnvironmentExtra` của NSSM vẫn thắng.
  3. **`GATE_BARRIER_DRIVER` phải là `http_relay`** ở môi trường thật (mặc định `cache` chỉ để test). Đổi xong phải `php artisan config:clear`.
  4. **Barie làn VÀO phải đi qua `GateBarrierService::openEntryBarrierIfAllowed()`** — dùng chung cho cả `RfidEventProcessor` và `CameraEventProcessor`. Hàm này chặn `$vehicle === null || !$vehicle->is_active` (xe vãng lai / xe bị khoá **không** tự mở) và dùng `Cache::add("barrier_opened:{session_uuid}")` làm khoá **một lần mỗi phiên** (chống bám đuôi).
  5. **Trạng thái barie phải tách nguồn**: `triggerAutoOpen()` ghi `barrier_source:{gate} = 'auto'` (chỉ khi chưa là `'manual'`), `manualOverride()` ghi `'manual'`. `getLaneData()` đọc `getBarrierSource()` và xếp nhánh theo thứ tự: `close` → `closed_manual`; `open` + `manual` → `open_manual`; `mismatch` → `alert_mismatch` (**cảnh báo an ninh phải thắng auto-open**); `open` + `auto` → `open_auto`.
  6. **Cổng go-live bắt buộc**: chạy `python scripts/edge_preflight_check.py --gate in` và `--gate out` cho tới khi in `KẾT LUẬN: ĐẠT` (exit `0`). Script kiểm 12 mắt xích và chỉ đúng tên biến còn thiếu.
- **Cách kiểm chứng**: `php artisan test --filter=RfidEventApiTest` (13 test) và `--filter=CameraEventApiTest` (20 test) phải xanh, trong đó có 4 test RFID + 4 test camera khoá hành vi mở barie làn VÀO qua `Http::fake()`; `--filter=GateMonitorTest` (24 test) khoá phân biệt `open_auto` / `open_manual` / `alert_mismatch`.

