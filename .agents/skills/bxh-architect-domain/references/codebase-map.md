# Bản đồ Kỹ thuật Kiến trúc & Nghiệp vụ Tổng thể (`bxh-architect-domain`)

Nguồn sự thật: `ARCHITECTURE.md` (26.298 bytes, 8 mục) · `docs/DEPLOYMENT_PLAN.md` · `docker-compose.yml` · `kiosk_rental/routes/api.php` · `deploy/nginx/default.conf` · sơ đồ sinh bởi Archify trong `docs/architecture/`.

---

## 1. Bản đồ Tài liệu & Nguồn Sự thật

| Loại | Tệp / thư mục | Vai trò | Ai được sửa |
| :--- | :--- | :--- | :--- |
| Phân tích kiến trúc | `ARCHITECTURE.md` | Bản đồ data flow, thành phần, port, schema, ADR rút gọn | **Người/agent viết tay**, cập nhật thủ công |
| Số liệu đo | `docs/reports/PROJECT_FACTS.md` | LOC, số thành phần, metrics AI, dataset, toolchain, độ tươi tài liệu | **Chỉ máy sinh** — cấm sửa tay |
| Triển khai | `docs/DEPLOYMENT_PLAN.md`, `docker-compose.yml`, `deploy/` | Hạ tầng Nginx/Supervisor/Redis/MySQL | Theo kế hoạch triển khai |
| Sơ đồ đã phát hành | `docs/architecture/*.html` + `*.finalize.json` + `*.browser-check.json` + `*.delivery.json` | HTML tự chứa, receipt, kết quả kiểm tra trình duyệt | **Chỉ sinh bằng Archify** |
| Nguồn ứng viên của sơ đồ | `.archify/<blueprint>/candidate.json` + `review-N/` | Đầu vào Archify; `review-N` giữ lịch sử từng lần finalize | Do agent soạn, rồi `finalize` |
| Hiến chương & thuật ngữ | `PROJECT_CHARTER.md`, `GLOSSARY.md` | Phạm vi dự án, từ vựng nghiệp vụ | Người/agent cập nhật |

Hiện có **4 sơ đồ đã phát hành**: `master-system-blueprint`, `gate-monitor-architecture`, `p0-security-architecture`, `p1-realtime-edge-architecture` (mỗi HTML ≈ 0,94–0,97 MB).

## 2. Topology 4 Service & Cổng

| Thành phần | Thư mục | Công nghệ | Cổng / URL | Máy chạy |
| :--- | :--- | :--- | :--- | :--- |
| Backend & Web Portal | `kiosk_rental/` | PHP `^8.3`, Laravel `13.20.0`, Sanctum `^4.0`, PHPUnit `^12.5.12`, Tailwind `^4.0`, Vite `^8.0` | Dev `:8000`; Docker Nginx `:80` → FPM `:9000`; `benxehue.cloud` (bản chạy thử, **chưa có dữ liệu thật**) | PC bốt cổng (All-in-One, Phương án A) + Cloudflare Tunnel |
| CSDL & Cache | `kiosk_rental/` | MySQL `8.0` / SQLite auto-fallback (`DatabaseFallbackService`), Redis `7-alpine` | MySQL `127.0.0.1:3306`; Redis nội bộ Docker | PC bốt cổng / Local |
| AI Stream & ALPR | `ai_service/` | Python `3.14.2`, `onnxruntime>=1.18` (DirectML/CPU), `fast-plate-ocr>=1.0` | Stream `:8554`; RTSP camera `:554`; gọi API `:8000` | PC bốt cổng (Windows) |
| Edge IoT Bridges | `scripts/` | Python, `pyserial`, SQLite, NSSM | Relay `:8787` (LCUS-2 **`COM13`**: CH1 mở làn RA / CH2 đóng làn RA; làn VÀO không nối relay — `docs/WIRING.md`); RFID **TCP/IP `:9090`** | PC bốt cổng (Windows) |
| Mobile App | `mobile_app/` | Flutter `3.44.0`, Dart `3.12.0`, Riverpod `^3.5`, dio `^5.11.1` | Gọi `http://<IP>:8000/api/v1` hoặc `https://benxehue.cloud/api/v1` | Android (iOS chưa build) |

## 3. Ma trận Xác thực giữa Service

| Đường đi | Cơ chế | Biến cấu hình | Fail-closed |
| :--- | :--- | :--- | :--- |
| ALPR/RFID → Laravel (`/api/v1/camera/event`, `/rfid/event`) | Middleware `gate.device` + `X-Gate-Signature` (HMAC) | `GATE_DEVICE_API_KEY` | Có — `401` khi bật xác thực mà thiếu secret |
| Ngân hàng → Laravel (`/api/v1/payment/webhook`) | `X-Signature` (HMAC) hoặc secret | `BANK_WEBHOOK_SECRET`, `BANK_WEBHOOK_AUTH_MODE` (`hmac`\|`secret`\|`either`) | Có — `401` nếu thiếu/không hợp lệ, `422` nếu thiếu `transaction_id` |
| Mobile → Laravel | Sanctum Bearer | Token lưu trong `flutter_secure_storage` | Có — `401` xoá token |
| Laravel → Relay barie | Bearer token | `GATE_BARRIER_RELAY_TOKEN` | Có |

## 4. Bất biến Nghiệp vụ Liên phân hệ

- **Dung hợp ALPR–RFID**: cửa sổ `±5s`. Khớp → `verified`; không RFID → `camera_only` (cổng vào cho xe đã đăng ký, cổng ra **không** tự trừ ví, giữ `PENDING_PAYMENT`); lệch → `mismatch` + `HOLD_SECURITY_ALERT` + khóa barie + push FCM; xe ra không có phiên vào → phí mismatch `15.000đ`.
- **Chống lặp 3 tầng**: AI `20s`, Camera API `8s`, RFID API `10s`; lọc RSSI `< -80 dBm` **chỉ** khi `rssi !== null`.
- **Offline fail-safe**: RFID tự mở làn **vào** theo whitelist SQLite nhưng **khóa giữ làn ra** (`RFID_OFFLINE_ALLOW_EXIT=0`); ALPR đệm SQLite và flush mỗi `15s`; gate sync `30s`.
- **Biểu phí bến**: 4 khung `under_1h` / `1h_to_4h` / `4h_to_12h` / `overnight`, dùng chung `ParkingFeeCalculator` cho cả online và offline; `reference_code` cổng ra cố định `GATE_OUT_SESSION_<session_uuid>`; clamp `duration_minutes >= 1`.
- **Trừ ví VETC**: idempotency `(fleet_wallet_id, reference_code)` → `Cache::lock("wallet_deduct_{id}", 5)` → `DB::transaction` + `lockForUpdate()`; `prepaid` cần `balance >= amount`, `postpaid` cho âm tới `credit_limit`.
- **VietQR cổng ra**: sinh tự động khi làn `out`, `parking_fee > 0`, chưa `paid`; cú pháp `BXH <BIEN_SO> S<SESSION_ID>`.

## 5. Pipeline Archify (Visual Protocol)

```
.archify/<blueprint>/candidate.json
        │  archify validate <type> <candidate.json> --quality showcase
        ▼
   finalize <type> candidate.json docs/architecture/<name>.html --quality showcase --browser-check --out-dir .archify/<blueprint>/review-N
        ▼
   <name>.html  +  <name>.finalize.json  +  <name>.finalize-summary.json
                +  <name>.browser-check.json  +  <name>.delivery.json
```

- **Types hỗ trợ**: `architecture`, `workflow`, `sequence`, `dataflow`, `lifecycle`, `erd`, `tree`, `class`, `timeline`, `waterfall`, `explainer`.
- **Bắt buộc theo mục ④ `AGENTS.md`** khi: thêm/tái cấu trúc API + Sanctum flow, đổi schema CSDL, đổi luồng cross-platform.
- **Cấm** tự viết tay HTML sơ đồ — phải qua `finalize` để có receipt và `browser-check`.

## 6. Nhật ký Quyết định Kiến trúc (ADR) hiện có

`ARCHITECTURE.md` mục 8 ghi **8 quyết định**: YOLOv8n + ONNX; FastPlateOCR là engine OCR chính; Hybrid Web + Flutter; SQLite Offline Queue; RFID Hopeland S130L bản TCP/IP (bỏ C3-100, giữ 96-bit EPC + RSSI); SSE thay polling & gỡ Reverb; Riverpod 3.5; `F2-BUG-01` **chưa chốt**.

Quy ước: quyết định mới phải thêm một dòng vào bảng ADR kèm **nguồn dẫn chứng** (file:line hoặc commit), không ghi chung chung.

## Lưu ý đã kiểm chứng từ mã nguồn (Code-Verified Watchouts)

1. **`.archify/architecture-master-blueprint/candidate.json` đang có thay đổi chưa commit**, trong khi `docs/architecture/master-system-blueprint.html` là kết quả `finalize` của lần trước. Candidate và HTML đã phát hành **có thể đã lệch nhau** — cần `finalize` lại và commit đồng thời cả hai, nếu không sơ đồ trong tài liệu luận văn sẽ khác nguồn.
2. **4 tài liệu nền đã quá cũ 147 ngày** (`docs/01_PRD_...`, `02_Architecture_and_Stack`, `03_Database_Schema`, `04_API_Contract`) — `PROJECT_FACTS.md` mục 8 tự cảnh báo. Không được trích số liệu/schema từ 4 tệp này; dùng `ARCHITECTURE.md` + code thật.
3. **Sơ đồ HTML rất nặng** (~0,94–0,97 MB/tệp × 4 ≈ 3,8 MB, có trong git). Không thêm biến thể sơ đồ mới nếu chỉ để thử nghiệm — dùng `.archify/.../review-N/` cho bản nháp.
4. **`ARCHITECTURE.md` tự khai báo phạm vi dữ liệu**: `benxehue.cloud` chỉ là bản chạy thử, **chưa có dữ liệu thật**; mọi tuyên bố về độ chính xác ALPR ngoài thực địa đều chưa được xác nhận.

## 7. Lệnh Kiểm chứng

- Archify: `powershell ./scripts/harness_check.ps1 -Service Archify` → `archify doctor`
- Validate/sinh sơ đồ: `archify validate <type> <json> --quality showcase` → `archify finalize <type> <json> <html> --quality showcase --browser-check`
- Kiểm tra HTML: `archify check <output.html>` · `archify browser-check <output.html> --summary`
- Đối chiếu index: `codegraph status`
- Số liệu kiến trúc: `powershell ./scripts/generate_report.ps1` (xem `docs/reports/PROJECT_FACTS.md`)