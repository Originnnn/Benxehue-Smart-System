# Bản đồ Kỹ thuật Edge, Phần cứng & Triển khai (`bxh-edge-iot`)

---

## 1. Bản đồ Tệp Trọng yếu

### `scripts/` & Root `.bat`
| Tệp | Vai trò | Cổng / COM / Env chính |
| :--- | :--- | :--- |
| `scripts/http_relay_server.py` | HTTP server duy nhất điều khiển USB Relay CH340 **LCUS-2 (2 relay 5V Type-C đấu vào remote không dây của bến xe)** hoặc LCUS-1 rời cho Laravel `GateBarrierService` (khóa luồng per-port, `flush()`, fail-closed token, chọn kênh `CH1`/`CH2`). | HTTP `127.0.0.1:8787` (`GET /health`, `POST /barrier`, `/api/barrier`, `/`); LCUS-2 dùng chung 1 cổng COM (`RELAY_IN_PORT=COM13`, `RELAY_OUT_PORT=COM13`, `RELAY_IN_CHANNEL=1`, `RELAY_OUT_CHANNEL=1` (CH1 mở làn RA), `RELAY_OUT_CLOSE_CHANNEL=2` (CH2 đóng làn RA), `RELAY_ALLOWED_GATE_TYPES=out`, `RELAY_PULSE_SEC=0.5`) @ `9600 bps`; Env: `RELAY_HTTP_HOST`, `RELAY_HTTP_PORT`, `GATE_BARRIER_RELAY_TOKEN`, `RELAY_DRY_RUN`, `RELAY_ALLOW_UNAUTHENTICATED`, `RELAY_ALLOW_AUTODETECT`. |
| `scripts/rfid_hardware_bridge.py` | Cầu nối đầu đọc UHF **Hopeland S130L — biến thể TCP/IP (RJ45)** (khung `0xAA` + CRC-16/BUYPASS, RSSI từ TLV `pid=1`) -> `POST /api/v1/rfid/event` (`handle_rfid_scan()`, online để Laravel điều khiển barie; offline fallback qua `http_relay_server` & `EdgeOfflineResolver`). Có `apply_rf_profile()` áp vùng tần số + công suất hợp quy VN (`HOPELAND_RF_REGIONS`, `max_conducted_power_dbm()`). Driver legacy `PK101USerialDriver` (khung `0xA0`, không RSSI) vẫn giữ qua `RFID_DRIVER=pk101u`. | **Mặc định TCP**: `RFID_TRANSPORT=tcp` -> `RFID_TCP_HOST:RFID_TCP_PORT` (`9090`). Bản RS232/RS485: `RFID_TRANSPORT=serial` -> `RFID_COM_PORT` (`COM3`) @ `RFID_BAUDRATE` (`57600`). Relay HTTP `RFID_RELAY_HTTP_URL`/`GATE_BARRIER_{IN,OUT}_URL` (`:8787/barrier`); Env: `LARAVEL_RFID_API_URL`, `RFID_GATE_TYPE` (`in`), `RFID_READER_CODE`, `GATE_DEVICE_API_KEY`, `RFID_DRIVER` (`s130l`), `RFID_S130L_ACTIVE_MODE` (`1`), `RFID_S130L_ANTENNAS` (`1`), `RFID_S130L_CONFIGURE_RF` (`0`), `RFID_S130L_RF_REGION` (`3`), `RFID_S130L_POWER_DBM` (`20`), `RFID_S130L_ANTENNA_GAIN_DBI` (`9`), `RFID_OFFLINE_ALLOW_EXIT` (`0`). |
| `scripts/rfid_acceptance_check.py` | **Biên bản nghiệm thu đầu đọc tại chỗ** (6 bước: ping → TCP → reader info → vùng tần số → công suất → đọc tem), xuất JSON + Markdown kèm khung hex thô. Exit `0` = ĐẠT, `1` = KHÔNG ĐẠT. | `--host`, `--port` (`9090`), `--seconds` (`10`), `--timeout` (`3`), `--antenna-gain` (`9`), `--out` (`docs/nghiem_thu_rfid`), `--skip-ping`. |
| `scripts/edge_env.py` | **Bộ nạp `.env` dùng chung cho mọi tiến trình Edge** (`parse_env_file()`, `candidate_env_paths()`, `load_dotenv(override=False)`). Đọc theo thứ tự `kiosk_rental/.env` → `.env` → `scripts/.env` và **không bao giờ ghi đè `os.environ`** để `AppEnvironmentExtra` của NSSM luôn thắng. Không phụ thuộc `python-dotenv`. | `REPO_ROOT`; Env: không có (chỉ đọc). |
| `scripts/edge_preflight_check.py` | **Chẩn đoán 12 mắt xích trước khi cắm điện** ("cắm điện là chạy chưa?"): Gate API Key → backend reachable → HMAC auth → `GATE_BARRIER_DRIVER` → endpoint barie → relay server → relay token → đầu đọc TCP → `reader_code` khớp `gate_readers` → hồ sơ RF hợp quy → tem đã đăng ký. In gợi ý "Khắc phục:" bằng tiếng Việt cho từng mắt xích hỏng. Exit `0` = ĐẠT, `1` = KHÔNG ĐẠT. | `--gate in|out`, `--skip-reader`, `--json <path>`. |
| `scripts/edge_offline_resolver.py` | Bộ đệm SQLite `scripts/gate_offline_cache.db` + luồng sync nền whitelist & sự kiện offline FIFO. | `GET /api/v1/gate/offline-whitelist`, `POST /api/v1/gate/sync-offline-events`; Env: `GATE_DEVICE_API_KEY` (ký HMAC-SHA256 + `X-Gate-Api-Key`). |
| `scripts/test_relay.py` | CLI chẩn đoán LCUS-1/LCUS-2 CH340 (`scan`, `pulse`, `on`, `off`), phát hiện lỗi driver v3.9 (`WinError 31`). | Auto-detect CH340 hoặc `--port COM13`, `9600 bps`, `--channel 1|2`, `--duration 0.5`. |
| `scripts/test_webcam_alpr.py` | Chạy thử ALPR webcam + HUD + kích relay trực tiếp + POST `/api/v1/camera/event` + đối soát nhanh `benxehue_real_vehicles.json`. | Webcam DirectShow `1280x720`; `--cam`, `--relay-port`, `--no-relay`, `--debounce 4.0`, `--vote-thresh 2`, `--test-frames`. |
| `scripts/install_edge_services_nssm.ps1` | Cài/gỡ 9 Windows Services NSSM 24/7 (`BXH_RfidBridgeIn`/`Out` có `AppEnvironmentExtra` gồm cả cấu hình RF hợp quy VN, `BXH_AlprIn`/`Out` trỏ `--snapshots-dir ../kiosk_rental/public/snapshots`, xoay log 10MB tại `logs/services/`). | `-NssmPath`, `-PhpPath`, `-PythonPath`, `-RfidInHost`, `-RfidOutHost`, `-RfidTcpPort` (`9090`), `-RfidConfigureRf` (`0`), `-RfidRfRegion` (`3`), `-RfidPowerDbm` (`20`), `-RfidAntennaGainDbi` (`9.0`), `-Uninstall`, `-DryRun`. |
| `scripts/harness_check.ps1` | Script kiểm chứng hợp nhất (`Backend`, `Mobile`, `AI`, `Archify`, `All`). | `-Service All|Backend|Mobile|AI|Archify`. |
| `scripts/ch341_pilinux/` | Bộ driver WHQL CH340/CH341 v3.4 (`CH341SER.INF`) thay thế bản v3.9 bị `WinError 31`. | Gọi qua `fix_relay_com13.bat`. |
| `scripts/crawl_benxehue_vehicles.py` & `generate_sample_plates.py` | Crawl dữ liệu xe thật từ `benxehue.vn/tuyen-xe` -> JSON / Sinh ảnh biển số mẫu TT 24/2023 vào `sample_plates/`. | HTTPS outbound / Local PNGs. |
| `fix_relay_com13.bat` / `run_gate_camera.bat` / `run_smart_gate_system.bat` | Tự nâng quyền Admin cài CH340 v3.4 + test `COM13` / Chạy `test_webcam_alpr.py` / Auto-start `php artisan serve --port=8000` + webcam ALPR. | `:8000`, `COM13`. |

### `simulators/`, `deploy/` & `docker-compose.yml`
| Tệp | Vai trò | Cổng / Flags |
| :--- | :--- | :--- |
| `simulators/rfid_simulator.py` | Giả lập burst UHF Gen2 (`MOCK_TAGS`, RSSI parabol `-78..-42 dBm`) cho chế độ `single`, `platoon` (3 xe), `noisy` (rớt 20%). | POST `:8000/api/v1/rfid/event`; `--url`, `--mode`, `--gate in|out`. |
| `simulators/load_test_gate_api.py` | Stress test đa luồng (50% RFID + 50% Camera), thống kê dedup & latency P95/P99 ra `simulators/benchmark_result.json`. | `--url`, `--concurrency 10`, `--requests 50`, `--out`. |
| `docker-compose.yml` | Stack 7 container: `app` (PHP 8.3-FPM `:9000`), `nginx` (`:80`), `reverb` (`:8080`), `queue` (Redis), `scheduler`, `mysql` (`:3306`), `redis` (`:6379`). | Ép `CACHE_STORE`/`QUEUE_CONNECTION`/`SESSION_DRIVER=redis`, `BROADCAST_CONNECTION=reverb`. |
| `deploy/nginx/default.conf` & `deploy/supervisor/kiosk-workers.conf` | Nginx proxy `/app` WebSocket -> `reverb:8080`, PHP -> `app:9000` (`32M` body) / Supervisor bare-metal cho `queue` (2 workers), `scheduler`, `reverb`. | `:80`, `:8080`. |

---

## 2. Luồng Dữ liệu Phần cứng & Edge Topology

1. **Điều khiển Barie (Backend → Edge Relay)**: `GateBarrierService` (`driver=http_relay`) POST JSON (`gate_type`, `action`: `open|close|lock|auto`, `hold_seconds`) kèm `Authorization: Bearer <GATE_BARRIER_RELAY_TOKEN>` tới `http_relay_server.py` (`:8787/barrier`) → mở `COM13` (LCUS-2: CH1 mở làn RA / CH2 đóng làn RA; chỉ làn RA — `docs/WIRING.md`) (9600 bps) xuất lệnh LCUS → trả `200 ACK` (Laravel cache `barrier_ack:{gate}` 300s).
2. **Đầu đọc UHF RFID (`rfid_hardware_bridge.py`)**: Kết nối **TCP/IP tới `RFID_TCP_HOST:9090`** (S130L bản RJ45; dedup cục bộ 5s) → trích EPC + RSSI → ký HMAC POST `/api/v1/rfid/event` (`timeout=2s`); khi online **chỉ Laravel `GateBarrierService` kích barie** (chống mở vượt rào & chống xung kép). Khi mất kết nối Laravel: làn `out` giữ đóng chờ trực ban (trừ khi đặt `RFID_OFFLINE_ALLOW_EXIT=1`); làn `in` tra `EdgeOfflineResolver.resolve_offline()` và mở qua `http_relay_server.py` (`:8787`).
3. **8 Windows Services 24/7 (`install_edge_services_nssm.ps1`)**: `BXH_QueueWorker`, `BXH_Scheduler`, `BXH_ReverbWS` (`:8080`), `BXH_StreamServer` (`:8554`), `BXH_AlprIn` (`CAM_IN_01`), `BXH_AlprOut` (`CAM_OUT_01`), `BXH_RfidBridge`, `BXH_HttpRelay` (`:8787`).

---

## 3. Quy tắc Bất biến (Fail-Safe, Auth & Offline Sync)

- **Bảng cổng chuẩn**: Laravel `:8000` (local) / Nginx `:80` (Docker) | Reverb `:8080` | StreamServer `:8554` | HTTP Relay `:8787` | MySQL `:3306` | Redis `:6379`.
- **Giao thức Relay LCUS (`9600 bps`, 8N1)**:
  - Kênh 1 BẬT: `A0 01 01 A2` | Kênh 1 TẮT: `A0 01 00 A1` (Kênh 2: `A0 02 01 A3` / `A0 02 00 A2`).
  - `open`/`pulse`: khóa luồng per-port (`_get_port_lock`) → BẬT + `flush()` → ngủ `0.5s` → TẮT + `flush()` + `settle_sec=0.05s`; `close`/`lock`: TẮT + `flush()`; `auto`: ACK không chạm Serial.
  - **Cấm nhảy cổng làn đối diện**: Mặc định `allow_autodetect=False` — relay lỗi trả `HTTP 503`, tuyệt đối không fallback cổng khác. Hiện chỉ 1 module LCUS-2 chung `COM13` (CH1 mở làn RA / CH2 đóng làn RA; làn VÀO không tới relay — `docs/WIRING.md`); khi bật `RELAY_ALLOW_AUTODETECT=1`, `detect_ch340_port(exclude_ports=...)` vẫn loại trừ cổng làn đối diện.
- **SQLite Offline (`scripts/gate_offline_cache.db`)**:
  - Bảng `cached_whitelist` (`epc_code PK`, `plate_number`, `vehicle_type`, `is_active`, `last_synced_at`) & `buffered_events` (`event_uuid UNIQUE`, `gate_type`, `detected_plate`, `epc_code`, `device_code`, `event_time`, `offline_decision`, `synced`).
  - Chỉ cho mở offline (`OPEN_BARRIER`) khi `is_active == 1`. Luồng nền `edge-offline-sync` đồng bộ FIFO tối đa `50` bản ghi/lần mỗi `30s` (khóa `threading.Lock`) và làm mới whitelist mỗi `15 phút` (`900s`). Backend `OfflineGateSyncService` chống trùng theo `event_uuid`.
- **Auth & Timeouts**:
  - `VerifyGateDevice` (`throttle:180,1`): hỗ trợ HMAC-SHA256 (`X-Gate-Timestamp` ±300s + `X-Gate-Signature`) hoặc `X-Gate-Api-Key` / `Bearer`. Fail-closed `401` nếu bật auth mà thiếu key.
  - `http_relay_server.py`: kiểm tra `GATE_BARRIER_RELAY_TOKEN` qua `hmac.compare_digest` — **fail-closed (`401`)** nếu token trống (chỉ cho phép khi đặt `RELAY_ALLOW_UNAUTHENTICATED=1`).
  - Timeout: Laravel → HTTP Relay mặc định `1500ms` (tối thiểu `300ms`); `config/gate.php`: `recent_event=15s`, `auto_open=25s`, `manual_override=30s`, `heartbeat_timeout=120s`.

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)
1. **Simulator chưa gắn HMAC header**: `simulators/rfid_simulator.py`, `simulators/load_test_gate_api.py` và `scripts/test_webcam_alpr.py` không gửi header xác thực `VerifyGateDevice` → khi test local phải tắt `GATE_DEVICE_AUTH_ENABLED=false` hoặc bổ sung header.

---

## 4. Lệnh Kiểm chứng & Mô phỏng

| Mục tiêu | Lệnh thực thi |
| :--- | :--- |
| **Unified Harness** | `powershell ./scripts/harness_check.ps1` (hoặc `-Service Backend|Mobile|AI|Archify`) |
| **Quét COM / Test Relay** | `python scripts/test_relay.py --action scan` / `python scripts/test_relay.py --port COM13 --action pulse --duration 0.5` |
| **Test HTTP Relay (Dry-Run)** | `$env:RELAY_DRY_RUN="1"; $env:GATE_BARRIER_RELAY_TOKEN="dev-secret"; python scripts/http_relay_server.py` |
| **Sửa driver CH340 (WinError 31)** | `.\fix_relay_com13.bat` |
| **Mô phỏng RFID / Tải cổng** | `python simulators/rfid_simulator.py --mode single --gate in` / `python simulators/load_test_gate_api.py --concurrency 10 --requests 50` |
| **Test Offline & Relay Unit** | `cd ai_service; python -m unittest test_alpr.TestRoiAndTwoZoneGating.test_edge_offline_resolver_background_sync test_alpr.TestRoiAndTwoZoneGating.test_rtsp_stream_reader_drop_tolerance_and_http_relay` |
| **Test Backend Offline Sync** | `cd kiosk_rental; php artisan test tests/Feature/OfflineGateResilienceTest.php tests/Feature/GateMonitorTest.php` |
| **Dry-Run NSSM Services** | `powershell ./scripts/install_edge_services_nssm.ps1 -DryRun` |