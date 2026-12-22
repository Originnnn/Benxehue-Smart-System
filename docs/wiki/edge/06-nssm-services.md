# Edge 06 — Cài đặt dịch vụ Windows bằng NSSM (NSSM Services)

> **Trạng thái:** cập nhật Phase 6 (2026-12-22) · **Ngày gốc:** 2026-12-11 · **Commit gốc:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** `scripts/install_edge_services_nssm.ps1` (hiện hành), `docs/DEPLOYMENT_PLAN.md`, `docs/WIRING.md`.
> **Thay đổi Phase 6:** thêm **`BXH_Web`** → **9 service** (trước đây 8; `PROJECT_STATUS` từng ghi 9 — nay khớp); xem §2.1.

---

## 1. Tác dụng

Biến **9** tiến trình Python/PHP rời thành **Windows Service** chạy nền, tự khởi động cùng máy (`SERVICE_AUTO_START`), tự restart khi crash, có log xoay vòng.

Thiếu nó: mỗi lần khởi động lại PC bốt phải mở 9 cửa sổ terminal bằng tay — không thể vận hành thực tế. Đặc biệt, từ Phase 6 **`BXH_Web`** (Laravel API `:8000`) phải lên cùng máy: thiếu nó sau reboot → backend không lên → bridge/ALPR rơi vào offline hold.

---

## 2. Cơ chế

### 2.1 Danh sách 9 service

`$Services` trong `scripts/install_edge_services_nssm.ps1`:

| # | Tên service | Exe | Args | WorkDir |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `BXH_Web` | PHP | `artisan serve --host=127.0.0.1 --port=8000 --no-reload` | `kiosk_rental` |
| 2 | `BXH_QueueWorker` | PHP | `artisan queue:work --sleep=2 --tries=3 --max-time=3600` | `kiosk_rental` |
| 3 | `BXH_Scheduler` | PHP | `artisan schedule:work` | `kiosk_rental` |
| 4 | `BXH_StreamServer` | Python | `stream_server.py` | `ai_service` |
| 5 | `BXH_AlprIn` | Python | `alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01 --snapshots-dir ../kiosk_rental/public/snapshots` | `ai_service` |
| 6 | `BXH_AlprOut` | Python | tương tự với `CAM_OUT_01` / `out` | `ai_service` |
| 7 | `BXH_RfidBridgeIn` | Python | `rfid_hardware_bridge.py` + env `RFID_GATE_TYPE=in`, `RFID_READER_CODE=RFID_IN_01` | `scripts` |
| 8 | `BXH_RfidBridgeOut` | Python | tương tự với `out` / `RFID_OUT_01` | `scripts` |
| 9 | `BXH_HttpRelay` | Python | `http_relay_server.py` | `scripts` |

**Đã xử lý mâu thuẫn 8 vs 9 (Phase 6):** script trước đây định nghĩa 8 service thiếu `BXH_Web`; nay thêm `BXH_Web` (đứng đầu `$Services`) → **9 service**, khớp `PROJECT_STATUS.md` và wiki. `codebase-map.md` (edge) cũng đã sửa mapping relay; danh sách tên cũ `BXH_ReverbWS`/`BXH_RfidBridge` chỉ còn trong legacy-uninstall.

> **Lưu ý vận hành:** `php artisan serve` trên Windows là built-in server **đơn tiến trình**; SSE Gate Monitor giữ worker tới ~50 s → trước go-live cần Nginx + PHP-FPM cho tải đồng thời (xem `docs/DEPLOYMENT_PLAN.md` §9.2).

### 2.2 Cấu hình NSSM mỗi service

| Thiết lập | Giá trị |
| :--- | :--- |
| `AppDirectory` | `$svc.WorkDir` |
| `Start` | `SERVICE_AUTO_START` |
| `AppStdout` | `logs/services/{name}.out.log` |
| `AppStderr` | `logs/services/{name}.err.log` |
| `AppRotateFiles` | `1` |
| `AppRotateBytes` | `10485760` (10 MB) |
| `AppRestartDelay` | `5000` ms |
| `AppEnvironmentExtra` | `$svc.Env` nếu có |

### 2.3 Env cho RFID bridge + HTTP relay

- Mỗi RFID bridge nhận 6 biến cố định (`RFID_GATE_TYPE`, `RFID_READER_CODE`, `RFID_DRIVER=s130l`, `RFID_TRANSPORT=tcp`, `RFID_TCP_HOST`, `RFID_TCP_PORT=9090`) + 4 biến RF profile (`RFID_S130L_CONFIGURE_RF`, `RFID_S130L_RF_REGION`, `RFID_S130L_POWER_DBM`, `RFID_S130L_ANTENNA_GAIN_DBI`).
- `BXH_HttpRelay` nhận `$RelayEnv`: `RELAY_IN_PORT=COM13`, `RELAY_OUT_PORT=COM13`, `RELAY_IN_CHANNEL=1`, `RELAY_OUT_CHANNEL=1` (CH1 mở làn RA), `RELAY_OUT_CLOSE_CHANNEL=2` (CH2 đóng làn RA), `RELAY_ALLOWED_GATE_TYPES=out`, `RELAY_AUTO_CLOSE_ENABLED=0` (mặc định TẮT), `RELAY_AUTO_CLOSE_CLEAR_SEC=3.0`, `RELAY_PULSE_SEC=0.5`. Chi tiết đấu dây: [docs/WIRING.md](../../WIRING.md).
- Host RFID mặc định trong script: `-RfidInHost 192.168.1.116` (đã nghiệm thu trên bàn), `-RfidOutHost 192.168.1.191` (**chưa xác nhận / chưa lắp**).

### 2.4 Gỡ cài đặt & `-DryRun`

- `-Uninstall`: `nssm stop` + `nssm remove confirm` cho 9 service; gỡ thêm 2 service legacy `BXH_RfidBridge`, `BXH_ReverbWS`.
- `-DryRun`: chỉ in `[INSTALL]`/`[ENV]` và `[DRYRUN] Tổng số service: 9 — không thay đổi dịch vụ hệ thống.`
- Thứ tự khởi động: `BXH_Web` được khai báo đầu tiên (cài/khởi động trước trong vòng lặp); script **chưa** đặt `DependOnService` — xem §4.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| NSSM thay vì Task Scheduler | `[CẦN XÁC NHẬN]` — không có ADR | `install_edge_services_nssm.ps1` |
| `AppRotateBytes = 10 MB` | `[CẦN XÁC NHẬN]` — không có comment | script |
| `AppRestartDelay = 5000` | `[CẦN XÁC NHẬN]` — không có comment | script |
| `--max-time=3600` cho queue worker | `[CẦN XÁC NHẬN]` — không có comment; có vẻ để tránh memory leak | script |
| `--tries=3` | `[CẦN XÁC NHẬN]` — không có comment | script |
| Tách `BXH_AlprIn` / `BXH_AlprOut` | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì mỗi camera cần 1 process riêng | script |
| Thêm `BXH_Web` đầu danh sách | Sau reboot backend phải lên trước bridge/ALPR (`127.0.0.1:8000`); thiếu → offline hold | comment trong script; `docs/DEPLOYMENT_PLAN.md` |
| Gỡ `BXH_ReverbWS` legacy | Cho thấy dự án **từng** dùng Reverb rồi bỏ | script (`$legacyName`) |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| ~~8 vs 9 service~~ | **Đã giải quyết Phase 6:** script nay định nghĩa 9 (thêm `BXH_Web`) | `install_edge_services_nssm.ps1` `$Services` |
| `AppEnvironmentExtra` ghi đè `.env` | NSSM env có quyền ưu tiên cao hơn `.env` (theo `edge_env.py`) → sửa `.env` không có tác dụng cho service | `install_edge_services_nssm.ps1`; `edge_env.py` |
| Không set `AppStopMethodSkip` | Python có thể không tắt sạch khi `nssm stop` → cổng COM bị giữ | `[CẦN XÁC NHẬN]` |
| `AppRotateFiles = 1` không nén | Log cũ bị xoá, không lưu trữ | script |
| Không kiểm tra port trùng | Nếu chạy 2 `BXH_HttpRelay`, port 8787 xung đột | `[CẦN XÁC NHẬN]` |
| `--snapshots-dir ../kiosk_rental/public/snapshots` | Đường dẫn tương đối so với `WorkDir = ai_service` → đúng, nhưng nếu đổi WorkDir sẽ gãy | script |
| Không set `DependOnService` | `BXH_AlprIn` có thể khởi động trước `BXH_StreamServer` / `BXH_Web` → lỗi kết nối ban đầu; cần kiểm chứng khi reboot thật | script |
| `BXH_Web` = `artisan serve` đơn tiến trình | SSE giữ worker ~50 s → tải đồng thời kém; trước go-live dùng Nginx + PHP-FPM | `docs/DEPLOYMENT_PLAN.md` §9.2 |
| `BXH_Scheduler` cần `schedule:work` | Laravel `^13.8` có lệnh này | `composer.json` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Số service trong script | **9** (có `BXH_Web`) | `install_edge_services_nssm.ps1` `$Services` |
| Số service theo `PROJECT_STATUS.md` | 9 | `PROJECT_STATUS.md` |
| Log rotate | 10,485,760 bytes | script |
| Restart delay | 5000 ms | script |
| Số service legacy bị gỡ | 2 (`BXH_RfidBridge`, `BXH_ReverbWS`) | script |
| Số biến env cho RFID bridge | 10 (6 + 4 RF profile) | script |
| Bằng chứng `-DryRun` Phase 6 | `logs/checkpoint/p6/p6-c_nssm_dryrun.log` (9 service) | `docs/superpowers/reports/` Phase 6 delivery |

---

## 6. Giới hạn

1. **Chưa cài thật** — chưa chạy `nssm install` trên PC bốt; mới `-DryRun`. Phần cứng chưa lắp thực địa.
2. **Chưa reboot thật** — chưa kiểm chứng thứ tự khởi động sau mất điện; script chưa đặt `DependOnService`.
3. **Chưa xác nhận** `nssm stop` có giải phóng cổng COM sạch.
4. **Chưa xác nhận** `BXH_ReverbWS` legacy có còn sót trên máy nào không.
5. **Chưa xác nhận** `RfidOutHost=192.168.1.191` (đầu đọc làn RA chưa lắp).
