# 00 — LUỒNG XUYÊN SERVICE: Mobile → Laravel → RTSP → AI Service → Relay → Barie

> ⚠️ **Cập nhật 19–22/12/2026:** phần mô tả relay 2 cổng COM và HMAC cũ bên dưới là ảnh chụp 11/12; hiện trạng relay = LCUS-2 **COM13**, CH1 mở làn RA, CH2 đóng làn RA (chỉ làn RA) — bảng đấu dây duy nhất: [docs/WIRING.md](../WIRING.md); HMAC nonce theo [ARCHITECTURE.md](../../ARCHITECTURE.md) §3. Nguồn hiện hành: ARCHITECTURE.md.

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phương pháp:** **ĐỌC TAY** toàn bộ chuỗi. Không dùng CodeGraph để suy ra luồng — xem mục [Vì sao phải đọc tay](#vì-sao-phải-đọc-tay).

---

## 1. Tác dụng

Trang này mô tả **một lượt xe đi qua cổng** xuyên 4 tiến trình độc lập: ứng dụng Mobile (Flutter), backend Laravel, luồng camera RTSP + AI Service (Python), và cầu nối phần cứng (Relay CH340 / đầu đọc RFID). Thiếu bất kỳ mắt xích nào thì:

- Thiếu **AI Service** → không có biển số, cổng chỉ còn RFID (xe không thẻ bị chặn).
- Thiếu **Laravel** → không có quyết định mở barie, không trừ ví, không sinh VietQR.
- Thiếu **Relay** → quyết định đúng nhưng barie vật lý không nhảy (`PITFALL-EDGE-03` lỗi 3).
- Thiếu **Mobile** → trực ban không can thiệp được khi biển mờ/lệch thẻ.

---

## 2. Cơ chế — chuỗi 8 chặng (đọc tay)

### Chặng 1 — Camera → Stream Server (RTSP)

`stream_server.py` giữ registry 2 camera, mặc định `CAM_IN_01` = `192.168.1.12`, `CAM_OUT_01` = `192.168.1.13` (`ai_service/stream_server.py:47-58`). Cấu hình RTSP thật được nạp theo thứ tự ưu tiên **CLI > OS ENV > `.env` > SQLite `gate_cameras` > mặc định** (`ai_service/stream_server.py:85-137`), đọc `CAM_IN_01_RTSP` / `CAM_OUT_01_RTSP` từ `kiosk_rental/.env` (`stream_server.py:63-83`).

`RTSPStreamReader` mở kết nối với `CAP_PROP_BUFFERSIZE` (zero-latency), tự encode `@` trong mật khẩu thành `%40` (`ai_service/stream_reader.py:108-118,159`), chịu tối đa `max_consecutive_drops=5` rồi reconnect backoff (`stream_reader.py:55,64`).

HTTP surface: `GET /health`, `GET /snapshot/<code>` (ảnh sạch), `GET /stream/<code>` (MJPEG có overlay), `POST /overlay/<code>` (TTL ngắn, tối đa 64 KB) — `ai_service/stream_server.py:525-575`, `MAX_OVERLAY_BODY_BYTES = 65536` (`stream_server.py:60`). Bảo vệ tùy chọn bằng `STREAM_SERVER_TOKEN` (`stream_server.py:448`).

### Chặng 2 — AI Service đọc frame và nhận diện

`AlprPipeline` khởi tạo 4 tầng: detector YOLO, OCR engine, color classifier, tracker (`ai_service/alpr_pipeline.py:88-171`). Vòng lặp `process_frame()` (`alpr_pipeline.py:478`) chạy: detect → ROI/track → OCR đa lượt → bỏ phiếu → chốt biển.

Tham số mặc định: `dedup_seconds=20.0`, `min_votes=2`, `min_ocr_conf=0.40`, `unverified_trigger_hits=6` (`alpr_pipeline.py:102-113`).

### Chặng 3 — AI Service → Laravel (HMAC)

`send_to_laravel()` POST JSON tới `http://127.0.0.1:8000/api/v1/camera/event` với timeout 2s (`alpr_pipeline.py:1006-1031`). Header do `_build_auth_headers()` sinh: `X-Gate-Device-Code`, `X-Gate-Timestamp`, `X-Gate-Signature: sha256=<hmac>`, `X-Gate-Api-Key`; chuỗi ký là `"{ts}.{raw_body}"` (`alpr_pipeline.py:917-933`).

Xử lý lỗi: HTTP `>=500` hoặc `RequestException` → đệm vào SQLite `edge_offline_alpr_<cam>.db`; HTTP `4xx` → chỉ log, **không** đệm (`alpr_pipeline.py:1013-1031`). Luồng nền flush mỗi 15s, tối đa 10 bản ghi/lần (`alpr_pipeline.py:947-1004`).

### Chặng 4 — Laravel xác thực thiết bị

Route `POST /api/v1/camera/event` nằm trong nhóm `['gate.device', 'throttle:180,1']` (`kiosk_rental/routes/api.php:78-80`). `VerifyGateDevice` fail-closed: nếu `gate.device_auth.enabled=true` mà không có secret → `401` (`kiosk_rental/app/Http/Middleware/VerifyGateDevice.php:33-36`). Chấp nhận HMAC trong cửa sổ `±300s` (`VerifyGateDevice.php:42-55`) hoặc API key tĩnh (`:57-65`).

### Chặng 5 — Laravel dung hợp & quyết định

`CameraGateController::handleEvent()` gọi `CameraEventProcessor::process()` (`kiosk_rental/app/Http/Controllers/Api/CameraGateController.php:26-45`). Bên trong:

1. Khử trùng lặp bằng `Cache::add("cam_dedup:{gate}:{cam}:{plate}", …, 8s)` (`CameraEventProcessor.php:20,116-137`).
2. Dung hợp RFID trong cửa sổ `±5s` (`FUSION_WINDOW_SECONDS = 5`, `CameraEventProcessor.php:25`; truy vấn `:344-357`).
3. Ra quyết định: `APPROVE_ENTER` / `APPROVE_EXIT` / `PENDING_PAYMENT` / `HOLD_SECURITY_ALERT` / `REJECT_INACTIVE` / `GUEST_ENTRY_PENDING_APPROVAL` / `MANUAL_REVIEW_REQUIRED` (`CameraEventProcessor.php:178,255-279`).

### Chặng 6 — Laravel → Relay → Barie

`GateBarrierService::triggerAutoOpen()` gọi `dispatchHardware()` (`kiosk_rental/app/Services/GateBarrierService.php:18-52,150`). Nếu `gate.barrier.driver !== 'http_relay'` thì trả ACK giả `driver: 'cache'` và **không gọi HTTP** (`GateBarrierService.php:154-165`; mặc định `cache` tại `kiosk_rental/config/gate.php:63`). Với `http_relay`, POST JSON tới endpoint làn tương ứng, timeout `max(0.3, relay_timeout_ms/1000)` = 1.5s (`GateBarrierService.php:167-215`; `config/gate.php:69`).

`http_relay_server.py` nhận lệnh, xác thực Bearer bằng `hmac.compare_digest`, dùng chung `COM13` (LCUS-2: CH1 mở làn RA / CH2 đóng làn RA; chỉ làn RA), ghi `A0 01 01 A2` → ngủ 0.5s → `A0 01 00 A1` (`scripts/http_relay_server.py:26-27,59-110,112-178`).

### Chặng 7 — Laravel → Web Gate Monitor (SSE)

`VehicleDetectedEvent` ghi `Cache::put('gate_monitor_last_update', microtime(true), 60)` ngay trong constructor (`kiosk_rental/app/Events/VehicleDetectedEvent.php:34-35`). `GateMonitorController::streamLiveData()` phát `event: initial` rồi vòng lặp 50s, mỗi 150ms (hoặc 1s nếu cache driver = database) kiểm tra cache và đẩy `event: update`; heartbeat 5s (`kiosk_rental/app/Http/Controllers/Admin/GateMonitorController.php:58-121`). Trình duyệt dùng `new EventSource(route('admin.gate.stream'))` (`kiosk_rental/resources/views/admin/gate/monitor.blade.php:1559-1598`).

### Chặng 8 — Mobile → Laravel (Sanctum) và can thiệp barie

Mobile dùng `Dio` với `baseUrl` mặc định `https://benxehue.cloud/api` (`mobile_app/lib/core/config/env_config.dart:10-13`), interceptor gắn `Authorization: Bearer <token>` và xoá token khi `401` (`mobile_app/lib/core/network/api_client.dart:74-90`).

Trực ban mở barie khẩn: `GateEmergencyScreen` poll mỗi **3 giây** (`mobile_app/lib/features/staff_ops/presentation/gate_emergency_screen.dart:37`) qua `GET /v1/staff/gate-monitor/live` (`mobile_app/lib/features/staff_ops/data/staff_repository.dart:137-148`), rồi `POST /v1/staff/gate-monitor/barrier-override` (`staff_repository.dart:153-173`). Backend route: `kiosk_rental/routes/api.php:144-145`, controller `StaffMobileController::gateMonitorLive()` uỷ quyền cho `GateMonitorController::getLiveData()` (`kiosk_rental/app/Http/Controllers/Api/StaffMobileController.php:525-529`).

---

## 3. Sơ đồ chuỗi (đọc tay, không phải CodeGraph)

```mermaid
sequenceDiagram
    autonumber
    participant CAM as Camera Imou (RTSP)
    participant SS as stream_server.py :8554
    participant AI as alpr_pipeline.py
    participant API as Laravel /api/v1/camera/event
    participant PROC as CameraEventProcessor
    participant BAR as GateBarrierService
    participant REL as http_relay_server.py :8787
    participant HW as Relay LCUS-2 COM13 (CH1 mở RA / CH2 đóng RA)
    participant WEB as Gate Monitor (SSE)
    participant MOB as Mobile App

    CAM->>SS: RTSP frame
    SS->>AI: GET /snapshot/CAM_IN_01
    AI->>AI: YOLO + OCR + vote (min_votes=2)
    AI->>API: POST JSON + X-Gate-Signature (HMAC)
    API->>PROC: process(validated)
    PROC->>PROC: dedup 8s + fusion ±5s
    PROC->>BAR: triggerAutoOpen / openEntryBarrierIfAllowed
    BAR->>REL: POST /barrier (Bearer)
    REL->>HW: A0 01 01 A2 → 0.5s → A0 01 00 A1
    PROC-->>WEB: Cache gate_monitor_last_update
    WEB->>WEB: EventSource update
    MOB->>API: GET /v1/staff/gate-monitor/live (3s)
    MOB->>API: POST barrier-override (khi cần)
```

---

## 4. Lý do chọn

Chỉ ghi những gì tài liệu/comment nói rõ:

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| SSE thay polling/Reverb cho Gate Monitor | ADR: "Ban đầu polling 1,5–2s (`70ccf25`), chuyển SSE (`aeb4932`) với độ trễ <100ms; gói Reverb chưa từng được cài, chỉ có cấu hình hạ tầng và đã gỡ ở `9447a45` (`ISS-06`). Luồng một chiều server→trình duyệt, SSE đủ dùng." | `ARCHITECTURE.md:157`; `GateMonitorController.php:58-121` |
| SQLite offline queue tại Edge | ADR: "Đảm bảo cổng vẫn vận hành khi đứt Internet và đồng bộ FIFO lại server không xung đột khóa ngoại/trùng lặp" | `ARCHITECTURE.md:155`; `scripts/edge_offline_resolver.py:6-7` |
| Đầu đọc RFID → PC → Relay (bỏ C3-100) | ADR: "Chuẩn Wiegand không truyền RSSI và cắt ngắn EPC; nối trực tiếp PC qua Ethernet giữ đủ 96-bit EPC + RSSI (TLV pid=1 của khung `0xAA`) và tiết kiệm 1,5 triệu đ" | `ARCHITECTURE.md:156`; `scripts/rfid_hardware_bridge.py:91-242` |
| YOLOv8n + ONNX | ADR: "Gọn nhẹ (~6.2 MB `.pt`), Anchor-free bắt tốt biển dài/vuông 3–6m; export ONNX + onnxslim chạy đa provider (CPU/DirectML/CUDA/OpenVINO) trên Edge" | `ARCHITECTURE.md:152` |
| Vì sao Mobile **không** hiển thị luồng MJPEG từ `:8554` | `[CẦN XÁC NHẬN]` — grep toàn bộ `mobile_app/lib` không có `8554`, `/stream/`, `/snapshot/`; Mobile chỉ nhận JSON từ `/v1/staff/gate-monitor/live` | grep 0 kết quả; `staff_repository.dart:137-148` |

---

## 5. Ràng buộc và bẫy

Trích từ `known-pitfalls.md` (3 sổ tay) và `PROJECT_STATUS.md`:

| Mã | Ràng buộc | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-03` lỗi 3 | `GATE_BARRIER_DRIVER` phải là `http_relay` ở môi trường thật; mặc định `cache` chỉ để test | `known-pitfalls.md` (edge) mục PITFALL-EDGE-03 |
| `PITFALL-EDGE-03` lỗi 4 | Barie làn VÀO phải đi qua `GateBarrierService::openEntryBarrierIfAllowed()`; trước đây 13 call-site chỉ truyền `'out'` | `known-pitfalls.md` (edge); `GateBarrierService.php:55-80` |
| `PITFALL-EDGE-03` lỗi 5 | Trạng thái barie phải tách nguồn `barrier_source` (`auto`/`manual`); `alert_mismatch` phải thắng `open_auto` | `known-pitfalls.md` (edge); `GateMonitorService.php:227-245` |
| `PITFALL-EDGE-01` | Mọi module Python in tiếng Việt phải gọi `configure_console_encoding()` trước `print()` | `known-pitfalls.md` (edge) |
| `PITFALL-EDGE-02` | Không có tài liệu giao thức thô S130L → bắt buộc nghiệm thu tại chỗ trước khi ký nhận | `known-pitfalls.md` (edge) |
| `F2-BUG-01` | Lần đầu lazy-load EasyOCR + PyTorch làm đóng băng worker 11–14s | `docs/BENCHMARK_F2_REPORT.md:10-19`; `ocr_engine.py:155-167` |
| `ISS-11` | `GET /api/v1/payment/wallet-status` public vẫn trả `balance`/`available_balance`/`used_credit` — rủi ro chấp nhận có điều kiện | `PROJECT_STATUS.md:54`; `PublicPaymentLookupController.php:531-536` |
| `ISS-10` | Route Web khai `role:admin,manager,staff` nhưng enum `users.role` không có `manager` | `PROJECT_STATUS.md:53`; `routes/web.php:70` |

---

## 6. Dẫn chứng — số đo

> ⚠️ **Số liệu dưới đây là ảnh chụp 11/12 (lịch sử, trước Phase 1–6) — không dùng làm số hiện hành.** Số hiện hành chỉ lấy từ [docs/reports/PROJECT_FACTS.md](../reports/PROJECT_FACTS.md) (máy sinh, kèm thời điểm + HEAD + working tree) và [PROJECT_STATUS.md](../../PROJECT_STATUS.md) §2.

| Số đo | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Backend tests | `382/382 passed`, `1,960 assertions`, `22.9s` | `PROJECT_STATUS.md:19` |
| Mobile tests | `57/57 passed`, ~12s | `PROJECT_STATUS.md:22` |
| AI Service tests | `65/65 OK`, `25.9s` (12 `ResourceWarning`) | `PROJECT_STATUS.md:23` |
| Edge RFID tests | `38/38 OK`, `0.5s` | `PROJECT_STATUS.md:24` |
| LOC toàn hệ | `73,044` (PHP 21,016 app + 13,908 test + 3,490 migration; Python 9,475 AI + 6,565 edge; Dart 18,590) | `docs/reports/PROJECT_FACTS.md` mục 1 |
| CodeGraph index | 574 tệp, 7,522 nodes, 15,243 edges, 104.79 MB | `docs/reports/PROJECT_FACTS.md` mục 3 |
| **`unresolved_refs` thực đo** | **39,736** (php 17,821 · dart 10,583 · python 10,305 · js 905 · kotlin 56 · ts 50 · swift 16) | truy vấn trực tiếp `.codegraph/codegraph.db` bảng `unresolved_refs` |
| Test liên quan chuỗi | `GateExitP0bSafetyTest` (8 test), `SlidingWindowDeduplicationTest` (5), `GateRealtimeSseTest` (4), `GateMonitorPlateCropTest` (1) | `kiosk_rental/tests/Feature/…`, `kiosk_rental/tests/Unit/…` |

> ⚠️ **Lệch số với đề bài:** yêu cầu ghi `39,631 unresolved_refs`; đo lại trên index hiện tại (`lastIndexed 2026-12-11T10:45:16Z`) ra **39,736**. Chênh 105 dòng — có thể do index được dựng lại sau khi đề bài soạn. Ghi nhận cả hai, dùng số đo được.

---

## 7. Vì sao phải đọc tay

CodeGraph index hiện có **39,736 unresolved refs**, trong đó **32,722 là `calls`** và **17,821 thuộc PHP** (truy vấn `.codegraph/codegraph.db`). Nghĩa là phần lớn quan hệ gọi hàm — đúng loại cạnh cần cho một luồng xuyên service — **không phân giải được**. Ví dụ điển hình: các `imports` của Laravel (`Illuminate\Console\Command`, `Illuminate\Support\Facades\DB`) đều `status = failed` vì CodeGraph không thấy vendor.

Hệ quả: nếu dựng luồng bằng CodeGraph, ta sẽ thấy "không có cạnh" giữa `CameraGateController` và `CameraEventProcessor` dù thực tế có (`CameraGateController.php:29`). Vì vậy toàn bộ mục 2 của trang này được **đọc tay từng file**, đối chiếu số dòng.

---

## 8. Giới hạn

1. **Chưa kiểm chứng thực địa:** chưa có dữ liệu vận hành ngoài thực tế (mất mạng, treo COM13, cúp điện) — `known-pitfalls.md` (edge) ghi rõ trạng thái `2026-12-08`.
2. **Chưa đấu nối cần barie thật:** `ARCHITECTURE.md:130` ghi "Chưa đấu nối cần barie thật tại bốt cổng".
3. **Chưa lắp đầu đọc RFID:** `PROJECT_STATUS.md:56-58` (mục 5) (Blocker bên ngoài).
4. **`benxehue.cloud` chỉ là bản chạy thử, chưa có dữ liệu thật** — `ARCHITECTURE.md:54`.
5. **Chặng 8 (Mobile) chưa có test E2E xuyên service:** test Mobile là widget/unit (`mobile_app/test/*.dart`), không có test gọi thật sang Laravel.
6. **Đường dẫn `:8554` không xuất hiện trong Mobile** — nghĩa là Mobile không xem được ảnh live; đây là quan sát từ grep, chưa có tài liệu xác nhận đây là chủ ý.
