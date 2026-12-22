# Edge 06 — Cài đặt dịch vụ Windows bằng NSSM (NSSM Services)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `codebase-map.md` (edge)

---

## 1. Tác dụng

Biến 8 tiến trình Python/PHP rời thành **Windows Service** chạy nền, tự khởi động cùng máy, tự restart khi crash, có log xoay vòng.

Thiếu nó: mỗi lần khởi động lại PC bốt phải mở 8 cửa sổ terminal bằng tay — không thể vận hành thực tế.

---

## 2. Cơ chế

### 2.1 Danh sách 8 service

`scripts/install_edge_services_nssm.ps1:37-46`:

| # | Tên service | Exe | Args | WorkDir | Dòng |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `BXH_QueueWorker` | PHP | `artisan queue:work --sleep=2 --tries=3 --max-time=3600` | `kiosk_rental` | `:38` |
| 2 | `BXH_Scheduler` | PHP | `artisan schedule:work` | `kiosk_rental` | `:39` |
| 3 | `BXH_StreamServer` | Python | `stream_server.py` | `ai_service` | `:40` |
| 4 | `BXH_AlprIn` | Python | `alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01 --snapshots-dir ../kiosk_rental/public/snapshots` | `ai_service` | `:41` |
| 5 | `BXH_AlprOut` | Python | tương tự với `CAM_OUT_01` / `out` | `ai_service` | `:42` |
| 6 | `BXH_RfidBridgeIn` | Python | `rfid_hardware_bridge.py` + env `RFID_GATE_TYPE=in`, `RFID_READER_CODE=RFID_IN_01` | `scripts` | `:43` |
| 7 | `BXH_RfidBridgeOut` | Python | tương tự với `out` / `RFID_OUT_01` | `scripts` | `:44` |
| 8 | `BXH_HttpRelay` | Python | `http_relay_server.py` | `scripts` | `:45` |

**Lưu ý — tài liệu không khớp script:**

| Nguồn | Số service | Danh sách |
| :--- | :--- | :--- |
| Script (thực tế) | **8** | `QueueWorker`, `Scheduler`, `StreamServer`, `AlprIn`, `AlprOut`, `RfidBridgeIn`, `RfidBridgeOut`, `HttpRelay` |
| `codebase-map.md` (edge) `:38` | 8 | nhưng ghi `BXH_ReverbWS` và `BXH_RfidBridge` (một cái, không tách In/Out) — **danh sách cũ** |
| `PROJECT_STATUS.md:68` | **9** | "Script cài 9 NSSM services tự restart 5s" |

`[CẦN XÁC NHẬN]` — script hiện tại định nghĩa 8; `codebase-map.md` liệt kê tên đã lỗi thời (`BXH_ReverbWS` chỉ còn trong danh sách legacy bị gỡ ở `:90`); `PROJECT_STATUS.md` ghi 9.

### 2.2 Cấu hình NSSM mỗi service

`install_edge_services_nssm.ps1:73-86`:

| Thiết lập | Giá trị | Dòng |
| :--- | :--- | :--- |
| `AppDirectory` | `$svc.WorkDir` | `:75` |
| `Start` | `SERVICE_AUTO_START` | `:76` |
| `AppStdout` | `logs/services/{name}.out.log` | `:77` |
| `AppStderr` | `logs/services/{name}.err.log` | `:78` |
| `AppRotateFiles` | `1` | `:79` |
| `AppRotateBytes` | `10485760` (10 MB) | `:80` |
| `AppRestartDelay` | `5000` ms | `:81` |
| `AppEnvironmentExtra` | `$svc.Env` nếu có | `:82-84` |

### 2.3 Env cho RFID bridge

`install_edge_services_nssm.ps1:30-35,43-44`:

Mỗi bridge nhận 6 biến cố định + 4 biến RF profile:

| Biến | Nguồn |
| :--- | :--- |
| `RFID_GATE_TYPE` | `in` / `out` |
| `RFID_READER_CODE` | `RFID_IN_01` / `RFID_OUT_01` |
| `RFID_DRIVER` | `s130l` |
| `RFID_TRANSPORT` | `tcp` |
| `RFID_TCP_HOST` | `$RfidInHost` / `$RfidOutHost` |
| `RFID_TCP_PORT` | `$RfidTcpPort` |
| `RFID_S130L_CONFIGURE_RF` | `$RfidConfigureRf` |
| `RFID_S130L_RF_REGION` | `$RfidRfRegion` |
| `RFID_S130L_POWER_DBM` | `$RfidPowerDbm` |
| `RFID_S130L_ANTENNA_GAIN_DBI` | `$RfidAntennaGainDbi` |

### 2.4 Gỡ cài đặt

`install_edge_services_nssm.ps1:58-65`: `-Uninstall` → `nssm stop` + `nssm remove confirm`.
`install_edge_services_nssm.ps1:89-95`: gỡ thêm 2 service legacy `BXH_RfidBridge`, `BXH_ReverbWS`.

### 2.5 `-DryRun`

`install_edge_services_nssm.ps1:48-54,69-72`: chỉ in ra lệnh sẽ chạy, không thực thi.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| NSSM thay vì Task Scheduler | `[CẦN XÁC NHẬN]` — không có ADR | `install_edge_services_nssm.ps1` |
| `AppRotateBytes = 10 MB` | `[CẦN XÁC NHẬN]` — không có comment | `:80` |
| `AppRestartDelay = 5000` | `[CẦN XÁC NHẬN]` — không có comment | `:81` |
| `--max-time=3600` cho queue worker | `[CẦN XÁC NHẬN]` — không có comment; có vẻ để tránh memory leak | `:38` |
| `--tries=3` | `[CẦN XÁC NHẬN]` — không có comment | `:38` |
| Tách `BXH_AlprIn` / `BXH_AlprOut` | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì mỗi camera cần 1 process riêng | `:41-42` |
| Gỡ `BXH_ReverbWS` legacy | Cho thấy dự án **từng** dùng Reverb rồi bỏ | `:90` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| **8 vs 9 service** | Script định nghĩa 8; `PROJECT_STATUS.md:68` ghi 9; `codebase-map.md:38` liệt kê tên cũ (`BXH_ReverbWS`, `BXH_RfidBridge` gộp) | `install_edge_services_nssm.ps1:37-46`; `PROJECT_STATUS.md:68`; `codebase-map.md:38` |
| `AppEnvironmentExtra` ghi đè `.env` | NSSM env có quyền ưu tiên cao hơn `.env` (theo `edge_env.py:9-11`) → sửa `.env` không có tác dụng cho service | `install_edge_services_nssm.ps1:82-84`; `edge_env.py:64-66` |
| Không set `AppStopMethodSkip` | Python có thể không tắt sạch khi `nssm stop` → cổng COM bị giữ | `[CẦN XÁC NHẬN]` |
| `AppRotateFiles = 1` không nén | Log cũ bị xoá, không lưu trữ | `:79-80` |
| Không kiểm tra port trùng | Nếu chạy 2 `BXH_HttpRelay`, port 8787 xung đột | `[CẦN XÁC NHẬN]` |
| `--snapshots-dir ../kiosk_rental/public/snapshots` | Đường dẫn tương đối so với `WorkDir = ai_service` → đúng, nhưng nếu đổi WorkDir sẽ gãy | `:41-42` |
| Không set `DependOnService` | `BXH_AlprIn` có thể khởi động trước `BXH_StreamServer` → lỗi kết nối ban đầu | `[CẦN XÁC NHẬN]` |
| `BXH_Scheduler` cần `schedule:work` | Nếu Laravel không có lệnh này (Laravel < 8), service chết ngay | `:39`; `composer.json:12` ghi `^13.8` nên OK |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Số service trong script | 8 | `install_edge_services_nssm.ps1:37-46` |
| Số service theo `PROJECT_STATUS.md` | 9 | `PROJECT_STATUS.md:68` |
| Số service theo `codebase-map.md` | 8 (tên cũ) | `codebase-map.md:38` |
| Log rotate | 10,485,760 bytes | `install_edge_services_nssm.ps1:80` |
| Restart delay | 5000 ms | `install_edge_services_nssm.ps1:81` |
| Số service legacy bị gỡ | 2 | `install_edge_services_nssm.ps1:90` |
| Số biến env cho RFID bridge | 10 | `install_edge_services_nssm.ps1:30-35,43-44` |

---

## 6. Giới hạn

1. **Chưa cài thật** — `ARCHITECTURE.md:130-131` ghi phần cứng chưa lắp.
2. **Chưa xác nhận** 8 hay 9 service là đúng. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** thứ tự khởi động có cần `DependOnService`. `[CẦN XÁC NHẬN]`
4. **Chưa kiểm chứng** `nssm stop` có giải phóng cổng COM sạch. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** `BXH_ReverbWS` legacy có còn sót trên máy nào không. `[CẦN XÁC NHẬN]`
