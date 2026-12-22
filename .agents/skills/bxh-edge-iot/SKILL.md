---
name: bxh-edge-iot
description: Use when working on scripts/, simulators/, deploy/, docker-compose.yml, USB Relay CH340 (LCUS-2 COM13; docs/WIRING.md), http_relay_server.py, rfid_hardware_bridge.py, edge_offline_resolver.py, barrier fail-safe/offline handling, NSSM Windows services, or gate hardware testing.
---

# Chuyên gia Phần cứng Edge & IoT — Bến xe Huế (`bxh-edge-iot`)

## Vai trò & Phạm vi
Phụ trách toàn bộ hạ tầng Edge & phần cứng tại cổng bến xe trong `scripts/`, `simulators/`, `deploy/`, `docker-compose.yml` và các file `.bat` ở gốc: USB Relay CH340 (LCUS-2 `COM13`; bảng đấu dây [docs/WIRING.md](../../../docs/WIRING.md)), `http_relay_server.py`, `rfid_hardware_bridge.py`, `edge_offline_resolver.py`, `install_edge_services_nssm.ps1`, và `harness_check.ps1`.

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi sửa/debug điều khiển barie, driver CH340, đầu đọc UHF RFID, bộ đệm offline SQLite, NSSM 24/7 services, Docker/Nginx/Supervisor, hoặc simulator/load test cổng.
- **Chuyển chuyên gia khác**:
  - Lỗi logic API Laravel `/api/v1/rfid/event`, `/gate/*`, hay tính tiền VETC → chuyển `bxh-backend-fintech`.
  - Lỗi nhận diện camera, OCR, tracker, ROI → chuyển `bxh-alpr-vision`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức dự án**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Ưu tiên tuyệt đối An toàn Barie & Fail-Safe**: Mọi thay đổi phải trả lời được câu hỏi: *đứt mạng / mất kết nối Laravel / treo cổng COM / lặp sự kiện thì barie làm gì để không kẹt và không mở nhầm?*
3. **Kiểm chứng an toàn**: Luôn test relay bằng `RELAY_DRY_RUN=1` hoặc `--no-relay` trước khi chạm phần cứng thật.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Kẹt barie, mở nhầm xe lạ, mất sự kiện khi offline, lệch CLI/auth khiến service NSSM chết.
   - **Important**: Sai timeout/retry, thiếu auto-detect CH340, hardcode cổng COM.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Giao thức LCUS & Driver CH340**: Chuẩn `9600 bps` 8N1 (`A0 01 01 A2` bật / `A0 01 00 A1` tắt), giữ fallback `detect_ch340_port()`, cảnh giác lỗi `WinError 31` của driver v3.9 (dùng v3.4 WHQL trong `scripts/ch341_pilinux/`).
- **Giao thức Hopeland S130L (RFID — đã đối chiếu chính thức từ SDK `RFIDReaderAPI.dll` v4.50 & đo máy thật `192.168.1.116:9090`)**: Khung `0xAA | mtype | mid | len(2B BE) | payload | CRC16(2B BE)`, CRC-16/BUYPASS (poly `0x8005`, init `0x0000`) tính trên `frame[1:]`. Tag upload `mtype=0x12, mid=0x00`; payload `EPC(var) | tag_pc(2B) | antenna(1B) | TLV` (đủ 20 mã TLV `0x01..0x14` theo `Tag_Model.Init6C`). **RSSI**: `pid=0x01` là **1 byte không dấu** quy đổi dBm qua `hopeland_raw_rssi_to_dbm()` (`20*log10(2^exp*(1+man/8)) - 105`), còn **`pid=0x11`** là **1 byte có dấu dBm trực tiếp** (ưu tiên nếu có). Lệnh đọc EPC `AA 02 10 00 02 <ant_mask> 01 <crc>` (byte ăng-ten là **bitmask** `eAntennaNo`: Ant1=`0x01`, Ant1+2=`0x03`, Ant1..4=`0x0F`), dừng `AA 02 FF 00 00 A4 0F`. **Thiết bị đang dùng là biến thể TCP/IP (RJ45) → `RFID_TRANSPORT=tcp` là mặc định**, IP gốc `192.168.1.116`, cổng **9090**.
- **Băng tần & Vùng RF (đã kiểm chứng trên máy thật firmware `2.7.0.1 / HLRFQM_Dec 26 2023`)**: Dải hợp quy VN là **918,4–923 MHz** (Thông tư 08/2021/TT-BTTTT, ≤ 500 mW ERP). SDK Hopeland có mã vùng `18` (`VIE_920_to_923MHz`), **nhưng máy thật hiện tại (`rf_capability 02 00`) chỉ có duy nhất mã vùng `3` (`FCC 902–928 MHz`)** và từ chối mã `18` (`RX: 01`). Khi để `Auto`, máy nhảy ra `924,75–925,75 MHz` (vi phạm). **Cách khoá hợp quy đã xác minh trên máy thật**: đặt `SetReaderWorkFrequency` (`02 05`) sang `mode=0 (Specified)`, kênh **`36 = 920,75 MHz`** (`AA 02 05 00 05 00 01 00 01 24 D6 00` → ACK `0x00`) kết hợp `Ant1 = 20 dBm` (`RFID_S130L_CONFIGURE_RF=1`, `RFID_S130L_RF_REGION=3`, `RFID_S130L_WORK_FREQ_CHANNEL=36`, `RFID_S130L_POWER_DBM=20`).
- **Trần công suất ERP (dễ tính sai)**: 500 mW ERP = 26,99 dBm **ERP**; ERP dùng **dBd**, EIRP mới dùng **dBi** (`dBd = dBi − 2,15`). Với ăng-ten 9 dBi → trần **20 dBm conducted** (`max_conducted_power_dbm()`); với 6 dBi → 23 dBm. Tuyệt đối không dùng 30 dBm (sẽ vượt ERP ~10 lần).
- **Rủi ro nhà cung cấp S130L**: Báo giá ghi *"Có SDK và tài liệu hướng dẫn, không hỗ trợ Lập trình"* và *"bảo hành theo hãng, không đổi trả"* → **không có tài liệu giao thức thô** để đối chiếu `S130LDriver` (đang dựng ngược từ thư viện `hrp`). Bắt buộc **nghiệm thu tại chỗ** bằng `scripts/rfid_acceptance_check.py` (ping → TCP `9090` → reader info → vùng tần số → công suất → đọc EPC + RSSI tem mẫu → xuất biên bản JSON/Markdown + log hex thô) trước khi ký nhận. Xem `PITFALL-EDGE-02`.
- **Auth & Đồng bộ Offline**: `http_relay_server.py` kiểm tra `GATE_BARRIER_RELAY_TOKEN` bằng `hmac.compare_digest`; `edge_offline_resolver.py` giữ FIFO `gate_offline_cache.db` (tối đa 50 dòng/batch, `event_uuid` chống trùng, chỉ mở offline khi `is_active == 1`).
- **Nạp `.env` cho tiến trình Edge**: Mọi script trong `scripts/` chạy tay **phải** gọi `from edge_env import load_dotenv` **trước** khi đọc `os.environ`. `edge_env.load_dotenv(override=False)` đọc `kiosk_rental/.env` → `.env` → `scripts/.env` và **không ghi đè** env có sẵn, nên `AppEnvironmentExtra` của NSSM luôn thắng. Thiếu bước này → `GATE_DEVICE_API_KEY` rỗng → `VerifyGateDevice` fail-closed trả **401** cho mọi sự kiện.
- **Barie làn VÀO (dễ tưởng đã xong mà chưa)**: `getLaneData()` chỉ **hiển thị** `open_auto`; lệnh phần cứng thật phải đi qua `GateBarrierService::openEntryBarrierIfAllowed()`, dùng chung cho `RfidEventProcessor` **và** `CameraEventProcessor`. Hàm chặn `$vehicle === null || !$vehicle->is_active` (xe vãng lai / xe khoá **không** tự mở) và dùng `Cache::add("barrier_opened:{session_uuid}")` để **mỗi phiên chỉ mở 1 lần** (chống bám đuôi).
- **Tách nguồn trạng thái barie**: `triggerAutoOpen()` ghi `barrier_source:{gate} = 'auto'` (chỉ khi chưa là `'manual'`), `manualOverride()` ghi `'manual'`. `getLaneData()` xếp nhánh: `close` → `closed_manual`; `open` + `manual` → `open_manual`; `mismatch` → `alert_mismatch` (**cảnh báo an ninh thắng auto-open**); `open` + `auto` → `open_auto`. Gộp chung khoá `manual_barrier:{gate}` sẽ che mất `open_auto` và `alert_mismatch`.
- **`reader_code` phải khớp `gate_readers`**: seed chuẩn là `RFID_IN_01` / `RFID_OUT_01` (không phải `READER_IN_01`). Lệch → `GateReader::updateOrCreate` tạo reader "ma", dashboard không thấy thiết bị.
- **`GATE_BARRIER_DRIVER` phải là `http_relay`** ở môi trường thật; `cache` (mặc định trong `config/gate.php`) trả ACK giả và **không gọi HTTP** → barie đứng im dù mọi test xanh. Đổi xong phải `php artisan config:clear`.
- **Nhất quán Vận hành**: Đối chiếu cổng (`8000`, `8080`, `8554`, `8787`, `9090`), HMAC headers (`VerifyGateDevice`), và CLI flags giữa `install_edge_services_nssm.ps1` với các script Python.

## Lệnh kiểm chứng nhanh
- Quét cổng COM / Test Relay: `python scripts/test_relay.py --action scan`
- HTTP Relay Dry-Run: `$env:RELAY_DRY_RUN="1"; python scripts/http_relay_server.py`
- Dry-Run NSSM Services: `powershell ./scripts/install_edge_services_nssm.ps1 -DryRun`
- Simulator S130L (khung `0xAA` + RSSI): `python simulators/rfid_tcp_simulator.py --protocol s130l --port 9090`
- Simulator S130L giả lập sai cấu hình RF (dùng để test bắt lỗi): `python simulators/rfid_tcp_simulator.py --protocol s130l --port 19090 --region 0 --power 30`
- **Nghiệm thu đầu đọc tại chỗ (bắt buộc trước khi ký nhận)**: `python scripts/rfid_acceptance_check.py --host 192.168.1.190 --port 9090 --out docs/nghiem_thu_rfid`
- **Cổng go-live 12 mắt xích (bắt buộc trước khi cắm cổng)**: `python scripts/edge_preflight_check.py --gate in` và `--gate out` → phải in `KẾT LUẬN: ĐẠT` (exit `0`)
- Simulator & Load Test: `python simulators/rfid_simulator.py --mode single --gate in` / `python simulators/load_test_gate_api.py --concurrency 10 --requests 50`
- Test driver/transport RFID: `python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance`
- Harness toàn hệ thống: `powershell ./scripts/harness_check.ps1` (hoặc `-Service Edge`)
