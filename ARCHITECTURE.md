# ARCHITECTURE — KIẾN TRÚC HỆ THỐNG KIOSK RENTAL & SMART GATE (BẾN XE HUẾ)

> **Phạm vi:** Tài liệu kỹ thuật tóm gọn cho AI trợ lý không truy cập repo. Mọi thông số trích từ code/config thật tại repo gốc `cf82376` & submodule `kiosk_rental@5f91838` (2026-12-11), kèm [DEPLOYMENT_PLAN.md](./docs/DEPLOYMENT_PLAN.md) & [BENCHMARK_F2_REPORT.md](./docs/BENCHMARK_F2_REPORT.md).

---

## 1. Luồng Dữ liệu Tổng thể (Data Flow)

```mermaid
flowchart LR
    subgraph EDGE["Edge PC tại Bốt Cổng (Windows)"]
        CAM["2x Camera Imou 3K<br/>RTSP :554"] --> SS["stream_server.py<br/>MJPEG/Snapshot :8554"]
        SS --> ALPR["alpr_pipeline.py<br/>YOLO ONNX + FastPlateOCR"]
        ALPR -->|lỗi mạng / HTTP>=500| Q1[(SQLite<br/>edge_offline_alpr_*.db)]
        RFID["Đầu đọc RFID UHF Hopeland S130L<br/>TCP/IP RJ45 :9090 (bản đang dùng)"] --> RB["rfid_hardware_bridge.py"]
        RB -->|mất mạng| Q2[(SQLite<br/>gate_offline_cache.db)]
        RELAY["http_relay_server.py<br/>127.0.0.1:8787"] --> USB["USB Relay CH340 LCUS-1<br/>COM13 IN / COM14 OUT"]
    end

    subgraph CORE["Backend Core — Laravel 13.20 (kiosk_rental/)"]
        API["REST API /api/v1/*<br/>gate.device HMAC/Key"]
        PROC["CameraEventProcessor &<br/>RfidEventProcessor (±5s fusion)"]
        WALLET["FleetWallet VETC<br/>Cache::lock + lockForUpdate"]
        QR["VietQrGenerator +<br/>PaymentWebhookController HMAC"]
        DB[(MySQL 8.0 / SQLite fallback)]
        SSE["GateMonitorController<br/>SSE /admin/gate-monitor/stream"]
        FCM["PushNotificationService<br/>FCM HTTP v1"]
        API --> PROC --> DB
        PROC --> WALLET --> DB
        PROC --> QR
        PROC --> FCM
        DB --> SSE
    end

    ALPR -->|"POST /api/v1/camera/event<br/>X-Gate-Signature"| API
    Q1 -.->|flush 15s| API
    RB -->|"POST /api/v1/rfid/event<br/>X-Gate-Signature"| API
    Q2 -.->|"sync 30s /api/v1/gate/sync-offline-events"| API
    PROC -->|"GateBarrierService<br/>Bearer token"| RELAY
    RB -.->|"offline IN only"| RELAY
    BANK["Ngân hàng / Napas247"] -->|"POST /api/v1/payment/webhook<br/>X-Signature HMAC"| QR
    SSE -->|"EventSource / poll 1.5s"| WEB["Web Admin Gate Monitor<br/>Blade + Alpine.js"]
    FCM --> MOB["Mobile App Flutter 3.44<br/>Fleet / Staff / Merchant"]
    MOB <-->|"Sanctum Bearer<br/>/api/v1/{fleet,staff,merchant}"| API
```
*(nguồn: `ai_service/stream_server.py:524-554`, `ai_service/alpr_pipeline.py:90-133,909-1022`, `scripts/rfid_hardware_bridge.py:38-67,91-242,321-406,407-470,550-585`, `scripts/http_relay_server.py:114-136,189-248`, `kiosk_rental/routes/api.php:77-168`, `kiosk_rental/routes/web.php:70-85`, `kiosk_rental/app/Services/CameraEventProcessor.php`)*

---

## 2. Bảng Thành phần & Phiên bản Thật

| Thành phần | Vai trò | Thư mục | Công nghệ & Phiên bản thật | Cổng / URL | Máy chạy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Backend & Web Portal** | Kiosk, Hợp đồng, Công nợ, Smart Gate API, SSE Monitor | `kiosk_rental/` | PHP `^8.3`, Laravel `13.20.0` (`^13.8`), Sanctum `^4.0`, DomPDF `^3.1`, PHPWord, Tailwind `^4.0`, Vite `^8.0`, PHPUnit `^12.5.12` *(nguồn: `kiosk_rental/composer.json:8-29`; `kiosk_rental/package.json`; `harness_check.ps1`)* | Dev `:8000`; Docker Nginx `:80` → FPM `:9000`; `benxehue.cloud` (chỉ là bản chạy thử, chưa có dữ liệu thật) *(nguồn: `docker-compose.yml:1-40`; `docs/DEPLOYMENT_PLAN.md:16-19`)* | PC bốt cổng (All-in-One — **Phương án A đã chốt**) + Cloudflare Tunnel |
| **CSDL & Cache** | Lưu OLTP, khóa phân tán, hàng đợi | `kiosk_rental/` | MySQL `8.0` / SQLite auto-fallback (`DatabaseFallbackService.php`), Redis `7-alpine` *(nguồn: `docker-compose.yml:82-113`)* | MySQL `127.0.0.1:3306` (Docker), Redis nội bộ Docker | PC bốt cổng / Local |
| **AI Stream & ALPR** | Đọc RTSP, MJPEG overlay, detect YOLO + OCR + tracking | `ai_service/` | Python `3.14.2` (local), `opencv-python>=4.8`, `onnxruntime>=1.18` (DirectML/CPU), `fast-plate-ocr>=1.0`, `numpy>=1.24`, `pydantic>=2.0` *(nguồn: `ai_service/requirements.txt:1-7`)* | Stream `:8554`; gọi API `:8000` | PC bốt cổng (Windows) |
| **Edge IoT Bridges** | Đọc UHF RFID, đóng/mở Relay CH340, cache offline | `scripts/` | Python + `pyserial` + SQLite (`gate_offline_cache.db`), NSSM Windows Services *(nguồn: `scripts/http_relay_server.py`, `rfid_hardware_bridge.py`, `edge_offline_resolver.py`, `install_edge_services_nssm.ps1`)* | Relay `:8787` (`COM13`/`COM14`), RFID **TCP/IP `:9090`** (S130L bản RJ45) | PC bốt cổng (Windows) |
| **Mobile App** | Tác nghiệp đa vai trò (Fleet, Staff, Merchant, Public VETC) | `mobile_app/` | Flutter `3.44.0`, Dart `3.12.0` (`^3.12.0`), `flutter_riverpod ^3.5`, `dio ^5.11.1`, `mobile_scanner ^7.5`, `firebase_messaging ^17.1`, `shared_preferences ^2.5.6` *(nguồn: `mobile_app/pubspec.yaml:19-55`)* | Gọi `http://<IP>:8000/api/v1` hoặc `https://benxehue.cloud/api/v1` (bản chạy thử) | Điện thoại Android (iOS chưa build) |
| **Simulators & Deploy** | Giả lập RFID (Serial/TCP), load test, cấu hình Docker/Nginx/Supervisor | `simulators/`, `deploy/` | Python scripts (`rfid_tcp_simulator.py`, `benchmark_edge_load.py`), Nginx, Supervisor (`bxh-queue`, `bxh-scheduler`; đã gỡ Reverb) *(nguồn: `deploy/nginx/default.conf`; `deploy/supervisor/kiosk-workers.conf`)* | Nginx `:80` (`CF-Connecting-IP` + SSE `fastcgi_buffering off`) | Lab / PC bốt cổng |

---

## 3. Endpoints API Quan trọng (`kiosk_rental/routes/api.php` & `routes/web.php`)

| Method | Path | Auth / Middleware | Mục đích & Nguồn |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/sitemap`, `/api/kiosks`, `/api/kiosks/{id}` | Public (`throttle:60,1`) | Sơ đồ và danh mục kiosk *(nguồn: `api.php:23-25`)* |
| `POST` | `/api/requests`, `/api/rental-requests` | Public (`throttle:10,1`) | Gửi yêu cầu thuê kiosk *(nguồn: `api.php:26,28`)* |
| `GET` | `/api/requests/public/{reference_code}` | Public (`throttle:15,1`) | Tra cứu công khai tiến độ hồ sơ thuê *(nguồn: `api.php:27`)* |
| `POST` | `/api/rental-requests/verify-card-preview` | Public (`throttle:30,1`) | Kiểm tra trước ảnh CCCD khi đăng ký thuê *(nguồn: `api.php:29`)* |
| `POST` | `/api/portal/chat` | Public (`throttle:20,1`) | Chatbot hỗ trợ khách hàng trên cổng công khai *(nguồn: `api.php:30`)* |
| `POST` | `/api/v1/camera/event`, `/api/v1/rfid/event` | `gate.device` (HMAC/Key) + `throttle:180,1` | Nhận sự kiện ALPR & RFID từ Edge *(nguồn: `api.php:78-80`)* |
| `GET/POST` | `/api/v1/gate/offline-whitelist`, `/api/v1/gate/sync-offline-events` | `gate.device` + `throttle:180,1` | Kéo whitelist & đồng bộ FIFO sự kiện offline *(nguồn: `api.php:81-82`)* |
| `POST` | `/api/v1/payment/webhook`, `/api/v1/webhook/banking-ipn` | `BANK_WEBHOOK_AUTH_MODE` (`hmac`/`secret`/`either`), `throttle:120,1` | IPN ngân hàng gạch nợ VietQR / nạp ví *(nguồn: `api.php:84-85`; `PaymentWebhookController.php:32-84`)* |
| `POST` | `/api/v1/payment/simulate-transfer` | `auth:sanctum`, `role:admin`, `throttle:20,1` | Giả lập chuyển khoản webhook phục vụ kiểm thử *(nguồn: `api.php:86-87`; `PaymentWebhookController.php`)* |
| `GET` | `/api/v1/payment/wallet-status` | Public (`throttle:40,1`) — trả dữ liệu rút gọn, khớp chính xác | Poll trạng thái số dư ví khi nạp QR (bỏ `operator_name`/`credit_limit`/chi tiết giao dịch) *(nguồn: `api.php:88`; `PublicPaymentLookupController.php:479-545`)* |
| `GET/POST` | `/api/v1/public/vetc/{presets,lookup,topup-qr}` | Public (`throttle:60,1`) | Tra cứu nhanh VETC & tạo QR nạp không cần login *(nguồn: `api.php:97-101`)* |
| `POST/GET` | `/api/v1/auth/{login,me,logout,change-password}` | Public (`/login`) / `auth:sanctum` | Đăng nhập & quản lý phiên Mobile App *(nguồn: `api.php:95,103-106`)* |
| `GET/POST` | `/api/v1/notifications/{,read-all,{id}/read}` | `auth:sanctum` | Hộp thông báo in-app trên Mobile *(nguồn: `api.php:108-112`)* |
| `GET/POST` | `/api/v1/fleet/{wallets,vehicles,sessions}` | `auth:sanctum`, `role:admin,staff,fleet` | Ví VETC, nạp QR, lịch sử ra vào của nhà xe *(nguồn: `api.php:114-123`)* |
| `GET/POST` | `/api/v1/staff/{kiosks,utility-bills,violations,gate-monitor/live,gate-monitor/barrier-override}` | `auth:sanctum`, `role:admin,staff` | Ghi điện nước, lập vi phạm, giám sát & mở barie khẩn *(nguồn: `api.php:130-146`)* |
| `GET/POST` | `/api/v1/merchant/{overview,utility-bills,rent-schedules,invoices,violations}` | `auth:sanctum`, `role:customer,admin` | Hóa đơn, tạo QR, gia hạn HĐ, giải trình vi phạm *(nguồn: `api.php:153-164`)* |
| `POST` | `/api/v1/devices/register-token` | `auth:sanctum` | Đăng ký FCM device token *(nguồn: `api.php:167`)* |
| `GET/POST` | `/admin/gate-monitor/{stream,live-data,barrier-override,payment/confirm,receipt/{sessionId},sessions/{id}/correct-plate}` | Web Session, `role:admin,manager,staff` | SSE stream, polling, điều khiển barie, xác nhận thu tiền/biên lai, sửa biển *(nguồn: `web.php:70-77`)* |
| `GET/POST/PUT` | `/admin/parking-map/{,live-data,slots/{slot}/assign,release,{slot}}` | Web Session, `role:admin,manager,staff` | Sơ đồ 52 ô đỗ xe trên Sitemap & gán/nhả chỗ *(nguồn: `web.php:80-84`)* |

---

## 4. Schema CSDL Chính & Quan hệ (`kiosk_rental/database/migrations/`)

* **Nhóm Kiosk & Hợp đồng:**
  * `users` (`id`, `email` UQ, `role` enum `admin|staff|customer|fleet`, `status`, `must_change_password`, `created_by→users.id`) *(nguồn: `2026_11_12_000001:16`)*
  * `customers` (`id`, `user_id→users`, `customer_code` UQ, `id_card_number` UQ, `phone`) *(nguồn: `2026_11_12_000001:32`)*
  * `kiosks` (`id`, `code` UQ, `rental_type_id→rental_types`, `area`, `price`, `status`, `is_rent_paused`, `facilities` JSON) *(nguồn: `2026_09_06_100005:28,68-85`)*
  * `booking_requests` (`id`, `kiosk_id→kiosks`, `handled_by→users`, `contract_id→contracts`, `id_card_verification_status`, `status` enum `pending|processing|resolved|rejected`) *(nguồn: `2026_09_20_000001:17-25`)*
  * `contracts` (`id`, `reference_code` UQ, `booking_request_id→booking_requests`, `kiosk_id→kiosks`, `customer_id→customers`, `payment_cycle`, `total_amount`, `custom_*_rate`, `created_by/updated_by→users`) *(nguồn: `2026_09_20_231859:29-31`)*
  * `contract_payment_schedules` (`id`, `contract_id→contracts`, `due_date`, `amount`, `remaining_debt`, `status`) → `payment_transactions` (`contract_payment_schedule_id→schedules`, `amount`, `received_by→users`) *(nguồn: `2026_07_24_161015:14-21`)*
  * `utility_bills` (`reference_code` UQ, `contract_id`, `kiosk_id`, `customer_id`, `billing_month`, chỉ số điện/nước, `total_amount`, `status`) *(nguồn: `2026_08_30_020000:14-53`)*
  * `kiosk_violations` (`reference_code` UQ, `target_type`, `vehicle_plate`, `kiosk_id?`, `customer_id?`, `violation_catalog_id`, `fine_amount`, `status`) *(nguồn: `2026_12_07_000002:15-24`)*
* **Nhóm Smart Gate, Ví VETC & Hệ thống:**
  * `fleet_wallets` (`operator_name` UQ, `wallet_code` UQ, `user_id→users`, `wallet_type` `enterprise|personal`, `billing_type` `prepaid|postpaid`, `balance`, `credit_limit`, `min_threshold=500000`, `status`) → `wallet_transactions` (`transaction_code` UQ, `reference_code` IDX, `UQ(fleet_wallet_id, reference_code)` `wallet_txns_wallet_ref_unique`, `fleet_wallet_id`, `passage_id`, `type`, `amount`, `balance_before/after`) *(nguồn: `2026_11_03_000001:15-46`; `2026_11_08_000001:16-48`; `2026_12_10_000001:12`)*
  * `vehicles` (`plate_number` UQ, `plate_normalized` IDX, `plate_color` `yellow|white`, `vehicle_type` 5 loại, `fleet_wallet_id→fleet_wallets`) ← `rfid_tags` (`epc_code` UQ, `vehicle_id→vehicles`, `tag_status`) *(nguồn: `2026_10_28_000001..02`; `2026_12_06_000001:16-20`)*
  * `gate_readers` (`reader_code` UQ, `gate_type`, `ip_address`, `port=5084`) & `gate_cameras` (`camera_code` UQ, `gate_type`, `rtsp_url`, `model_name`, `resolution`) *(nguồn: `2026_10_28_000003:15-44`)*
  * `vehicle_events` (`event_uuid` UQ, `source_type` `rfid|camera`, `gate_type`, `device_code`, `detected_plate`, `epc_code`, `rssi_value`, `confidence`, `tailgating`, `snapshot_path`, `plate_crop_path`, `processed_status`) *(nguồn: `2026_10_28_000004`; `2026_12_07_000001:15-24`)*
  * `vehicle_entries_exits` (`session_uuid` UQ, `transaction_ref` UQ, `vehicle_id`, `parking_slot_id→parking_slots`, `entry_event_id`, `exit_event_id`, `duration_minutes`, `parking_fee`, `payment_status`, `fusion_status` `verified|mismatch|camera_only|rfid_only`) *(nguồn: `2026_10_28_000005`; `2026_12_08_000001:20`)*
  * `parking_rates` (`vehicle_type`, `block_type` `under_1h|1h_to_4h|4h_to_12h|overnight`, `fee_amount`, `is_active`) *(nguồn: `2026_10_28_000006:14-24`)*
  * `parking_slots` (`slot_code` UQ, `svg_id` UQ, `current_session_id→vehicle_entries_exits`), `audit_logs` (`user_id`, `action`, `target_type`, `target_id`, `metadata` JSON), `user_device_tokens` (`fcm_token` UQ, `user_id`).
  * *Bảng đã xóa/đổi tên:* xóa `payments`, `roles`, `request_files`, `request_timeline`, `rental_requests` *(nguồn: `2026_09_06_100002:14-17`; `2026_09_06_100004:98`)*; đổi `kiosk_categories→rental_types` *(nguồn: `2026_08_17_155204:15`)*.

---

## 5. Cấu hình Quan trọng của AI Service (`ai_service/`)

| Nhóm | Tham số & Giá trị thực tế | Nguồn |
| :--- | :--- | :--- |
| **Detector** | `prefer_onnx=True`, `device="auto"`, vehicle `yolov8n.onnx` (`imgsz=640`), plate `best_hue_gate.onnx` (`imgsz=416`), `conf=0.35` (có ROI) / `0.45` (không ROI), `plate_conf=min(conf,0.25)`, `plate_pad_ratio=0.0` + `padded_crop=+6%`, cross-class NMS `iou=0.55`, `contain=0.82`, lọc hộp `plate_cy_rel>=0.30` | `ai_service/detector.py:222-342,436,472-531,590`; `alpr_pipeline.py:483` |
| **OCR & Glare** | Ưu tiên: `fast_plate_ocr` (`cct-s-v2-global-model`) → `lprnet` → `paddle` → `easyocr` (lazy fallback chỉ khi `len>=3`). Giảm chói: HSV `V>=235`, `glare_ratio>0.05` → `gamma=1.4` (`>0.20` → `1.8`, `inv_gamma=1/gamma`) + Top-hat/Black-hat 3×3 + `CLAHE(2.8, 8×8)`. Thử lại `padded_crop` nếu `!valid` hoặc `conf<0.85`. **Bug mở `F2-BUG-01`:** lần đầu lazy-load `EasyOCR` + PyTorch làm đóng băng worker 11–14s | `ai_service/ocr_engine.py:38-157,209-257,469-554`; `alpr_pipeline.py:653-667`; `BENCHMARK_F2_REPORT.md:10-19` |
| **ROI & Motion** | 2 đa giác 7 đỉnh chuẩn hóa (`CAM_IN_01` / `CAM_OUT_01`, khuyết góc dưới phải tránh watermark): `min_plate_width_ratio` `0.034`/`0.028`, `min_plate_height_ratio` `0.024`/`0.022` (biển 1 dòng `aspect>=2.2` giảm `0.70x`), `high_conf_fast_trigger=0.90`, `reject_retreating=true` (`margin=0.06`), `require_forward_motion=true` (`min_forward=0.025`) | `ai_service/roi_config.json:2-57`; `roi_zone.py:109` |
| **Tracker & Voting** | `iou_threshold=0.35`, `max_age=15`, `min_hits=1` (pipeline), lưu tối đa `15` votes, `min_votes=2`, `min_ocr_conf=0.40`, char consensus `>=max(3, min_votes+1)` (`conf>=0.65`, `avg>=0.72`), refine `pre_read` khi diện tích `>=1.35x` hoặc `conf<0.96`; tailgating: `Δx < 0.40*avg_w` & `gap_y < 1.35*avg_h`; bỏ qua OCR sau khi `emitted_plate` đã chốt | `ai_service/tracker.py:62-196,248,395-402`; `alpr_pipeline.py:90-105,157,512-557` |
| **Dedup & Edge I/O** | Pipeline `dedup_seconds=20.0`, `--interval=0.10` (giới hạn thực tế ~10 FPS trên nguồn 20 FPS), `--stride=4`; snapshot & `_crop.jpg` lưu tại `kiosk_rental/public/snapshots`; auth `X-Gate-Signature` HMAC-SHA256 + `X-Gate-Timestamp` + `X-Gate-Api-Key`; offline queue `edge_offline_alpr_<cam>.db` (flush 15s) | `ai_service/alpr_pipeline.py:50-55,90-133,420-444,909-1037`; `BENCHMARK_F2_REPORT.md:85` |

---

## 6. Phần cứng & Môi trường

| Hạng mục | Thực tế xác nhận trong repo / test | Kế hoạch / Đề xuất (chưa test thực địa) | Nguồn |
| :--- | :--- | :--- | :--- |
| **Camera cổng** | 2× Imou 3K (`2880×1620`, 20 FPS): `A2D1FCEPFB20999` (`CAM_IN_01`, `.12:554`) & `A2D1FCEPFB072C1` (`CAM_OUT_01`, `.13:554`) — có video MP4 thực địa | Luận văn ghi Imou Bullet 2E F22FP (2MP) / IPC-F42FP (4MP) (số giữ chỗ) | `docs/TODO_CAI_THIEN_VAN_HANH_THUC_TE.md:14,71-79`; `stream_server.py:42-47`; `LUAN_VAN_CHUONG_3...:21` |
| **PC Edge / Dev** | Windows 11 `26H2`; `test_alpr.py` chạy `DmlExecutionProvider` (DirectML). Laptop đo kiểm F2 xác nhận Ryzen 5 + AMD Radeon iGPU (DirectML) + RTX 3050 (DirectML) — quá nhiệt CPU `101–102.9 °C` ở ma trận tải dài (`BENCHMARK_F2_REPORT.md:45-50,80-84`). ⚠️ CHƯA XÁC MINH: cấu hình chính thức của PC đặt tại bốt cổng Bến xe Huế | Luận văn Bảng 3.1 ghi i7-12700H / 16GB / RTX 3050 (số giữ chỗ) | `PLAN_TOAN_DIEN_...:47`; `test_alpr.py:1257-1307`; `BENCHMARK_F2_REPORT.md:45-84`; `DE_XUAT_RFID_31_12.md:369` |
| **Relay barie** | USB Relay 1 kênh CH340 `LCUS-1/2` (`COM13` IN, `COM14` OUT, 9600 bps); driver WHQL v3.4 (`fix_relay_com13.bat`) tránh `WinError 31` v3.9 | Chưa đấu nối cần barie thật tại bốt cổng | `scripts/http_relay_server.py:3,114-116`; `fix_relay_com13.bat:20-23`; `bxh-edge-iot/known-pitfalls.md:30` |
| **Đầu đọc RFID** | **Hopeland S130L — biến thể TCP/IP (RJ45)** (UHF Impinj E310, ISO/IEC 18000-6C, **918,4–923 MHz theo TCVN/Thông tư 08/2021/TT-BTTTT**, 7–30 dBm nhưng **vận hành ≤ 20 dBm conducted** để tuân thủ **ERP ≤ 500 mW** với ăng-ten 9 dBi, 6–12 m, IP65, có RSSI). Kết nối chính qua Ethernet: `TcpTransport` → `RFID_TCP_HOST:9090` (mặc định, Hopeland default port); `S130LDriver` giải mã khung `0xAA` + CRC-16/BUYPASS và trích **RSSI từ TLV pid=1**. Cấu hình vùng tần số/công suất qua `apply_rf_profile()` (`RFID_S130L_CONFIGURE_RF`, mặc định **tắt** vì bảng vùng Hopeland công khai không có mã nào phủ đúng 918–923 MHz). Bản RS232/RS485 vẫn dùng được bằng `RFID_TRANSPORT=serial` (`COM3/4`, 57600 bps). `PK101USerialDriver` (khung `0xA0`, `rssi=None`) giữ làm legacy | Đã chốt thiết bị & biến thể TCP/IP; **chưa lắp đặt thực địa** (dự kiến thử nghiệm 1 làn RFID trước). Nghiệm thu tại chỗ bằng `scripts/rfid_acceptance_check.py` | `scripts/rfid_hardware_bridge.py:91-242`; `scripts/rfid_acceptance_check.py`; `simulators/rfid_tcp_simulator.py` |
| **Server & Mạng** | **Phương án A đã chốt:** Backend + MySQL + Nginx + AI + Relay chạy All-in-One trên PC bốt cổng qua Cloudflare Tunnel. `benxehue.cloud` (`A 103.77.162.29`, LiteSpeed P.A. Việt Nam) hiện **chỉ là bản chạy thử chưa có dữ liệu thật**; đã hoàn tất chuyển DNS/NS sang Cloudflare (`10/12/2026`). ⚠️ CHƯA XÁC MINH: IP tĩnh/VLAN nội bộ chính thức tại Bến xe Huế | Ubuntu 22.04, 4 vCPU, 8GB RAM, Nginx 1.24, MySQL 8.0 (luận văn — số giữ chỗ) | `docs/DEPLOYMENT_PLAN.md:16-19,53-56`; `HUONG_DAN_TRIEN_KHAI_MOBILE_APP.md:19,55-64`; `LUAN_VAN_CHUONG_3...:19` |
| **Mobile test** | Xiaomi Redmi Note 12 / Note 12 Pro 5G (Android 14, ADB `j77plrkrknnfw4u8`) | Build iOS `.ipa` cần macOS/CI | `PLAN_MOBILE_APP_MASTER_PLAN.md:18-19`; `LUAN_VAN_CHUONG_3...:20` |

---

## 7. Quy tắc Nghiệp vụ Cốt lõi

* **Biểu phí bến (`parking_rates`):** 4 khung `under_1h` (≤60p), `1h_to_4h` (61–240p), `4h_to_12h` (241–720p), `overnight` (>720p): `car` 10/20/40/60k; `minibus_16` 15/35/60/90k; `coach_29` 25/50/90/130k; `bus_45` 35/70/120/180k; `sleeper_bus` 40/80/140/200k đ; fallback `20.000đ` *(nguồn: `ParkingFeeCalculator.php:13-55`; `CameraEventProcessor.php:645-648`; `OfflineGateSyncService.php:260-263`; `BenxeHueRealVehiclesSeeder.php:80-103`)*. Cả online và offline sync đã dùng chung `ParkingFeeCalculator`, `reference_code` cố định `GATE_OUT_SESSION_<session_uuid>` (`OfflineGateSyncService.php:286`, `2026_12_10_000001`), và clamp `duration_minutes >= 1` khi lệch đồng hồ (`clock skew`). *Lưu ý:* code chưa áp dụng ngưỡng miễn phí <15p/<30p như một số tài liệu (`⚠️ CHƯA XÁC MINH`).
* **Trừ ví `FleetWallet` (VETC):** Kiểm tra idempotency theo `(fleet_wallet_id, reference_code)` → `Cache::lock("wallet_deduct_{id}", 5)` → `DB::transaction` + `lockForUpdate()`. `prepaid`: yêu cầu `balance >= amount`; `postpaid`: cho phép `balance - amount >= -credit_limit` (ghi loại `credit_usage` khi âm). Thiếu tiền/vượt hạn mức → giữ trạng thái `pending` (`PENDING_PAYMENT`), không mở barie. `min_threshold` (500k) chỉ dùng cảnh báo, không chặn trừ *(nguồn: `FleetWallet.php:127-233`; `CameraEventProcessor.php:608`)*.
* **Sinh VietQR động & hiển thị ảnh cắt biển:** Tự động sinh trong `GateMonitorService::getLaneData()` khi làn `out`, `parking_fee > 0`, chưa `paid`; cú pháp `BXH <BIEN_SO> S<SESSION_ID>`, đồng thời trả `plate_crop_path` (có guard kiểm tra file tồn tại) lên UI Gate Monitor *(nguồn: `GateMonitorService.php:253-276`; `VietQrGenerator.php:31-66`)*. Webhook IPN xác thực fail-closed theo `BANK_WEBHOOK_AUTH_MODE` (`hmac` | `secret` | `either`, mặc định `either` — trả `401` nếu `BANK_WEBHOOK_SECRET` rỗng hoặc mode không hợp lệ), ánh xạ field/header từ `config/bank.php`, và trả `422` nếu thiếu `transaction_id` *(nguồn: `PaymentWebhookController.php:32-106`; `config/bank.php:13-41`)*.
* **Đối soát ALPR–RFID & Xe không RFID:** Cửa sổ dung hợp `±5s` *(nguồn: `CameraEventProcessor.php:25`; `RfidEventProcessor.php:258-259`)*. Có RFID khớp (hoặc khớp mềm 1 ứng viên ký tự dễ nhầm khi OCR `<0.85`) → `verified` (đủ điều kiện trừ ví VETC tự động ở cổng ra). Không có RFID → `camera_only`: cổng vào cho qua nếu xe đã đăng ký (`APPROVE_ENTER`), xe vãng lai chờ duyệt (`GUEST_ENTRY_PENDING_APPROVAL`); cổng ra **không** tự trừ ví mà giữ `PENDING_PAYMENT` chờ VietQR/tiền mặt hoặc RFID đọc muộn *(nguồn: `CameraEventProcessor.php:255-281,355-419,606`)*.
* **Tráo thẻ (`mismatch`), Đi lùi, Bám đuôi & Chống lặp:** RFID ≠ Camera trong `±5s` → `fusion_status='mismatch'`, `HOLD_SECURITY_ALERT` (`alert_mismatch`), khóa barie & bắn push FCM; xe ra không có phiên vào → thu phí mismatch `15.000đ` *(nguồn: `CameraEventProcessor.php:234,258-265,548-560`; `RfidEventProcessor.php:254-281`)*. Đi lùi (`is_retreating`) bị chặn tại AI service; bám đuôi (`tailgating=true`) gắn cờ cảnh báo lên `vehicle_events`; dedup: AI `20s`, Camera API `8s`, RFID API `10s` + lọc RSSI `< -80 dBm` chỉ áp dụng khi `rssi !== null` *(nguồn: `CameraEventProcessor.php:20`; `RfidEventProcessor.php:21,44,51`; `tracker.py:186,395`)*.
* **Chế độ ngoại tuyến (Offline Fail-Safe):** Khi mất mạng, `rfid_hardware_bridge.py` tự mở làn **Vào** theo whitelist SQLite nhưng **khóa giữ làn Ra** (`RFID_OFFLINE_ALLOW_EXIT=0`, tránh thất thoát cước); `alpr_pipeline.py` đệm sự kiện vào SQLite và tự flush sau mỗi 15s *(nguồn: `rfid_hardware_bridge.py:407-470,550-585`; `alpr_pipeline.py:968-1022`)*.

---

## 8. Nhật ký Quyết định Kiến trúc (ADR rút gọn)

| Quyết định | Lý do ghi nhận trong docs / code | Nguồn |
| :--- | :--- | :--- |
| **YOLOv8n + ONNX** | Gọn nhẹ (~6.2 MB `.pt`), Anchor-free bắt tốt biển dài/vuông 3–6m; export ONNX + onnxslim chạy đa provider (CPU/DirectML/CUDA/OpenVINO) trên Edge | `docs/KE_HOACH_...BEN_XE_HUE.md:42`; `PLAN_TOAN_DIEN_...md:40,45` |
| **FastPlateOCR là engine OCR chính** | *(Xác định hồi tố ngày 11/12/2026)* Chạy ONNX Runtime, ~7–18 ms/biển (CCT-S v2), cùng runtime với YOLO ONNX nên pipeline gọn. Chưa có benchmark so sánh PaddleOCR/LPRNet tại thời điểm chọn. | `ai_service/ocr_engine.py:66`; `ai_service/requirements.txt:6`; `AGENTS.md:12` |
| **Hybrid Web + Flutter App** | Giữ Web Laravel cho kế toán, hợp đồng Word/PDF, bảng kê CSV, Gate Monitor 2 làn; chỉ đưa lên Mobile các tác nghiệp hiện trường cần di động | `docs/PLAN_MOBILE_APP_MASTER_PLAN.md:6` |
| **SQLite Offline Queue** | Đảm bảo cổng vẫn vận hành khi đứt Internet và đồng bộ FIFO lại server không xung đột khóa ngoại/trùng lặp | `scripts/edge_offline_resolver.py:6-7`; `PLAN_TOAN_DIEN_...md:65-67` |
| **Đầu đọc RFID → PC → Relay (Hopeland S130L bản TCP/IP, bỏ C3-100)** | Chuẩn Wiegand không truyền RSSI và cắt ngắn EPC; nối trực tiếp PC qua Ethernet giữ đủ 96-bit EPC + RSSI (TLV pid=1 của khung `0xAA`) và tiết kiệm 1,5 triệu đ | `docs/DE_XUAT_RFID_THUAT_TOAN_VA_LO_TRINH_31_12.md:36-39`; `scripts/rfid_hardware_bridge.py:91-242` |
| **SSE thay polling và Reverb cho Gate Monitor** | *(Xác định hồi tố ngày 11/12/2026)* Ban đầu polling 1,5–2s (`70ccf25`), chuyển SSE (`aeb4932`) với độ trễ <100ms; gói Reverb chưa từng được cài, chỉ có cấu hình hạ tầng và đã gỡ ở `9447a45` (`ISS-06`). Luồng một chiều server→trình duyệt, SSE đủ dùng. | `GateMonitorController.php:58-121`; `kiosk_rental@70ccf25`, `aeb4932`; `9447a45` |
| **Riverpod 3.5 (State Management Mobile)** | *(Xác định hồi tố ngày 11/12/2026)* Chưa có ghi chép lý do. Kế hoạch ban đầu ghi `riverpod` hoặc `bloc`, sau đó dự án dùng Riverpod. Đánh giá hồi tố: ít boilerplate hơn BLoC, phù hợp dự án một người làm. | `PLAN_MOBILE_APP_MASTER_PLAN.md:81`; `mobile_app/pubspec.yaml:38` |
| **Xử lý `F2-BUG-01` (lazy-load `EasyOCR`)** | ⚠️ CHƯA CHỐT: pre-load, bỏ fallback hay chạy bất đồng bộ — chưa có telemetry Pass 3, đã thêm counter `pass3_invoked`/`pass3_rescued` để quyết định | `ai_service/ocr_engine.py:145-157,537-545`; `docs/BENCHMARK_F2_REPORT.md:10-19` |
