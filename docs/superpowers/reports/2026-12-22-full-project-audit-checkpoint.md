# Audit toàn diện Kiosk_Rental_System — checkpoint 2026-12-22

**Thời điểm:** 2026-12-22 (khoảng 12:23–12:55 Asia/Saigon) · **Tính chất:** READ-ONLY audit, không sửa file, không commit.
**Nguồn:** 8 nhánh chuyên gia song song (backend/fintech, mobile, ALPR, edge IoT, kiến trúc, QA, UI/UX, RBAC) + tổng hợp của Tech Lead.

## 0. Snapshot dùng để chốt báo cáo

| Hạng mục | Giá trị |
|---|---|
| Root HEAD | `5d5fda9` (2026-12-14) |
| Submodule `kiosk_rental` HEAD | `90fc02e` — **gitlink ở root chỉ trỏ `55adf59`** (lệch 3 commit) |
| Working tree | root **259** mục (98 tracked modified + 27 added staged + 3 deleted + 126 untracked); submodule **150** mục |
| Số đo 12-22 12:04:58 | Backend **675 passed / 5.930 assertions**, Mobile **151 tests**, AI **150 tests**, Edge **69 tests** (tổng 1.045 case) |
| LOC | 120.055 dòng theo `PROJECT_FACTS` (chưa tách test/benchmark — xem QA-I2) |
| Tài liệu stale | `docs/01`, `docs/02`, `docs/03` quá hạn 158 ngày |
| CodeGraph | `[OK] Index is up to date` (718 file tại thời điểm QA kiểm) |

**Cảnh báo bảo mật trong phiên:** một subagent đã vô tình in giá trị `GATE_DEVICE_API_KEY` và `GATE_BARRIER_RELAY_TOKEN` từ `kiosk_rental/.env` vào tool output (không ghi vào repo, không lặp lại trong báo cáo). **Phải rotate 2 khoá này trước go-live/chia sẻ log.**

---

## 1. Kết luận điều hành

### 1.1. Go-live 24/7: **CHƯA ĐẠT — ĐỎ**

Có nhiều lỗi đường tiền, phân quyền và an toàn barie ở mức Critical. Đặc biệt: staff mobile có thể tự quyết số tiền hóa đơn điện nước / tiền phạt; offline sync báo thành công rồi bỏ mất event; relay có thể bị kẹt ON; AI chốt biển với 2 phiếu chỉ 0,40; HMAC bị vô hiệu bởi static key; event cũ 300 giây vẫn được backend dùng để mở barie; clean clone không tái lập được test.

### 1.2. Viết báo cáo đồ án: **CÓ THỂ — VÀNG**

Có đủ bằng chứng để viết báo cáo trung thực nếu:
- dùng số 12-22 (675/5.930/151/150/69; 1.045 case) thay cho 609/148, 668/5.239, 119.692 LOC còn sót trong luận văn/`PROJECT_STATUS`;
- ghi rõ giới hạn thực địa: chưa có 200 lượt thực địa, chưa có dữ liệu đêm/mưa đầy đủ (holdout 47 ảnh mới có sau 19/12), chưa nối relay làn VÀO, chưa có cảm biến an toàn, chưa go-live 24/7; **không tuyên bố ≥98% thực địa**;
- không dùng các claim cũ "P98.6 / mAP99.4 / test 100%" khi raw JSON không tồn tại hoặc thuộc split rò rỉ;
- coi đây là **kết quả nghiên cứu + pilot**, không phải sản phẩm đã nghiệm thu doanh nghiệp.

### 1.3. Thứ tự việc phải làm nếu tiếp tục hoàn thiện

1. Chặn lỗi đường tiền/phân quyền: RBAC C-01→C-04 (staff meter reset, staff collect fine, fine_amount override, topup review, daily-audit race).
2. Chặn lỗi an toàn cổng: C-05→C-14 (relay ON/OFF, offline sync partial, offline one-shot/RSSI, preflight, consensus, frame stale, event 300s, HMAC replay, tailgater, retreating).
3. Làm repo tái lập được: commit submodule + gitlink, commit staged, thêm submodule cho CI, commit weights/datasets qua LFS/artifact hoặc test skip rõ ràng.
4. Sửa tài liệu/claim và số liệu luận văn; bổ sung API contract; xoá/archive tài liệu hướng dẫn relay cũ.
5. Bổ sung test hồi quy cho từng lỗi ở trên; coverage + strict flags + test contract.
6. UI/UX & accessibility (C-20…C-23 + I-UI).
7. Rotate khoá bị lộ.

---

## 2. CRITICAL — Danh sách chặn phát hành

### 2.1. Phân quyền & đường tiền

**C-01 — Staff mobile tự bật "quay vòng công tơ" + tiêm `max_index` tuỳ ý → tự quyết số tiền hóa đơn.** [verified code]
- `routes/api.php:150,157` cho `role:admin,staff`; `app/Http/Controllers/Api/StaffMobileController.php:217-229,295-312` nhận `is_meter_reset`, đọc `electricity_max_index`/`water_max_index` **không có trong validate**, không kiểm role, không kiểm `contract->status`.
- Web thì chỉ admin được reset (`Admin/UtilityBillController.php:256-258,306,342-353`). Ví dụ old=12.000, gửi max=999.999, new=0 → 987.999 kWh.
- Sửa: dùng chung service web/mobile; reset admin-only; validate max > old, ≤ 999.999; contract active; audit + lý do.

**C-02 — Staff được "gạch nợ" tiền phạt và tự sửa `fine_amount` trên Mobile.** [verified code]
- `KioskViolationController::collectFine` (`Admin/KioskViolationController.php:336-448`) nằm trong nhóm `role:admin,staff` (`routes/web.php:126,188`) và không kiểm role; `docs/08...:131,924` + chính UI ghi Staff không có quyền xoá nợ; test `PackageAPaymentCoreTest.php:684-716` đang **khoá hành vi staff thành công**.
- `StaffMobileController.php:456,504-506,534` lấy `fine_amount` client gửi (0 hoặc rất lớn) không audit, trái web `Admin/KioskViolationController.php:220-230` chỉ admin override.
- Sửa: Gate/Policy admin-only cho collectFine; chặn staff ở cả web `PaymentController` và API payment nếu schedule là kỳ phạt; non-admin luôn dùng `catalog.base_fine`; audit override; sửa test.

**C-03 — Tiền nạp ví rơi vào `review` nhưng không có workflow/UI ghi có/hoàn → tiền kẹt ngoài sổ.** [verified code]
- `WalletTopupService.php:308-379` (expired→review, amount mismatch→review, IPN thứ 2→review); TTL 300 giây (`config/bank.php:21`); không có route/controller/Blade nào đọc `BankIpnEvent` hoặc order `review` (grep routes/views).
- Sửa: màn/lệnh admin duyệt `review` (idempotent + audit); grace window IPN muộn; đưa vào `kiosk:reconcile-data`.

**C-04 — `kiosk:daily-audit` đọc-rồi-update không khoá/không điều kiện → đè giao dịch vừa thu, có thể thu 2 lần.** [verified code]
- `DailySystemAuditCommand.php:66-84,105-132,153-168,173-187`; webhook/admin pay khoá ở `PaymentWebhookController.php:333-336,475-478`; audit đọc `pending` rồi `update(['status'=>'overdue'])` không kiểm lại status. `UtilityBillController::pay` chỉ chặn `paid/cancelled` (`:551`) → có thể tạo 2 PaymentTransaction.
- Sửa: update có điều kiện + transaction/lock từng dòng; dùng `KioskStatusService`; test race.

### 2.2. An toàn cổng, AI & offline

**C-05 — Xung mở relay không bảo đảm gửi lệnh OFF (kẹt barie).** [verified code + mô phỏng]
- `scripts/http_relay_server.py:108-127` ghi ON → sleep → ghi OFF, **không `finally`**; lỗi khi ghi OFF / tiến trình chết giữa chừng → công tắc còn ON. Cùng pattern `scripts/rfid_hardware_bridge.py:816-828`, `scripts/test_relay.py:95-118`.
- Sửa: `try/finally` gửi OFF, retry/timeout, cờ "energized", gửi OFF khi service start/stop, test.

**C-06 — Offline sync: HTTP 200 kèm `error_count>0` vẫn đánh dấu cả batch `synced=1` → mất sự kiện.** [verified code; edge + arch xác nhận độc lập]
- `GateOfflineSyncController.php:52-58` luôn trả 200 (kể cả partial); `OfflineGateSyncService.php:194-214` trả `errors`; `scripts/edge_offline_resolver.py:284-292` chỉ xét status_code 200 rồi `UPDATE ... synced=1` cho toàn bộ row_ids.
- Sửa: chỉ mark các `event_uuid` trong `synced ∪ skipped`; giữ errors + backoff; trả 207/422 khi partial; test.

**C-07 — Offline mở barie lặp vô hạn, không one-shot, không lọc RSSI.** [verified; hiện làn VÀO đang bị tắt nên là rủi ro tiềm ẩn]
- `scripts/edge_offline_resolver.py:178,217-234` sinh UUID mới mỗi lần gọi nếu `is_active=1`; bridge chỉ dedup 5s (`rfid_hardware_bridge.py:1174-1177`); online có chặn RSSI < -80 (`RfidEventProcessor.php:53-63`) nhưng offline không nhận RSSI, `rssi=null` vẫn qua.
- Sửa: one-shot EPC/phiên + min interval; truyền RSSI + ngưỡng; chỉ nhận EPC khớp.

**C-08 — `edge_preflight_check.py` báo "KẾT LUẬN: ĐẠT" giả; `--gate out` kiểm nhầm đầu đọc VÀO.** [verified code + mock]
- `edge_preflight_check.py:326-348` `load_bridge_config()` lấy env không theo `--gate`; `.env` đang `RFID_GATE_TYPE=in`, `RFID_READER_CODE=RFID_IN_01`, host .116 → `--gate out` vẫn kiểm đầu đọc VÀO. Không kiểm `GATE_BARRIER_HARDWARE_GATE_TYPES`/`RELAY_ALLOWED_GATE_TYPES`/`/health` → `--gate in` vẫn có thể ĐẠT dù relay 403. `check_tags` (`:301-323`) và `check_reader_code` (`:232-268`) trả PASS khi API không trả `tags/readers`.
- Sửa: nạp đúng profile service theo `--gate`; kiểm `/health` allowed types; gọi thử event/barrier dry-run; fail khi thiếu tags/readers.

**C-09 — Consensus 2 phiếu tin cậy 0,40 đã chốt biển/mở barie; cùng một frame lặp lại vẫn đủ 2 phiếu.** [verified code + probe]
- `ai_service/alpr_pipeline.py:210-211` (`min_votes=2`, `min_ocr_conf=0.40`), `:1813-1828`, `:1889-1944`: emit khi có consensus, **không có sàn avg_conf/weighted**; `high_conf_fast_trigger` (`roi_zone.py:25,159`) không được dùng; `tracker.py:232-248` xếp hạng không yêu cầu confidence tối thiểu. Test `test_alpr.py:430-445` vote trên cùng 1 frame.
- Sửa: sàn avg_conf 0.75–0.85, chống frame trùng bằng hash/timestamp, dùng hoặc xoá `high_conf_fast_trigger`.

**C-10 — Vòng `/snapshot` không chống frame cũ/trùng; ảnh "camera offline" bị coi là làn trống.** [verified code]
- `alpr_pipeline.py:2648-2672` nhận `--stream-url http://127.0.0.1:8554/snapshot/...`, không `frame_ts`/ETag/hash; `stream_server.py:360-367,410-419` trả frame cache hoặc JPEG "camera offline". `alpr_pipeline.py:474-531` coi không thấy xe = trống → `clear_confirmed`; bật auto-close sẽ đóng barie khi camera chết.
- Sửa: header timestamp/ETag; bỏ frame trùng/già; endpoint 503 khi mất camera; chỉ coi trống khi camera healthy.

**C-11 — Event offline tới 300 giây vẫn được backend dùng để mở barie.** [verified code]
- `alpr_pipeline.py:95-96,2254-2308` TTL 300s; backend `CameraEventProcessor.php:112,190,677-696` không kiểm tuổi event, `CameraEventRequest.php:36` chỉ `nullable|date`; `config/gate.php` không có ngưỡng stale.
- Sửa: TTL rất ngắn cho event điều khiển barie; backend từ chối event quá tuổi với auto-open; tách accounting sync khỏi gate action.

**C-12 — HMAC bị vô hiệu bởi fallback static API key; replay ±300s không nonce.** [verified code — 3 nguồn độc lập]
- `alpr_pipeline.py:2155-2171` và `edge_offline_resolver.py:94-111` ký HMAC **nhưng vẫn gửi `X-Gate-Api-Key`**; `VerifyGateDevice.php:28-65` chấp nhận key tĩnh không cần chữ ký, HMAC chỉ check timestamp ±300s không nonce/dedup; client không đọc `GATE_DEVICE_KEYS_JSON`.
- Sửa: client HMAC không gửi static key; tắt fallback static cho production; nonce + Cache::add; tolerance ≤30s; per-device key.

**C-13 — Guard "tàn dư xe" chặn nhầm tailgater cùng class trong 8 giây → bỏ sót bám đuôi.** [verified code]
- `alpr_pipeline.py:847-859,946-955,1026-1033,1098-1105`: track không biển chạm mép + có named emit **cùng class** trong 8s → coi remnant; test chỉ phủ case khác class.
- Sửa: chỉ chặn khi thực sự trùng overlap/quỹ đạo với track đã emit; thêm test tailgater cùng class.

**C-14 — `reject_retreating` chỉ xét lùi ròng từ đầu track; xe tiến rồi lùi vẫn đủ điều kiện mở.** [verified code + probe]
- `tracker.py:347-361` `last_anchor_y - first_anchor_y`; `alpr_pipeline.py:545-559`. Track 400→600→520: `is_retreating=False`, `is_advancing=True`.
- Sửa: so với `max_anchor_y` hoặc cửa sổ trượt; thêm test "advance then reverse".

### 2.3. Tái lập & triển khai

**C-15 — "Test xanh" không tái lập từ clean clone/CI.** [verified]
- Root gitlink `kiosk_rental` = `55adf59` (64 file test) nhưng submodule HEAD `90fc02e` (trên đĩa 93 file test; 24 file untracked, 15 modified); `datasets/`, `runs/`, `*.onnx/*.pt` bị gitignore; `ai_service/weights` chỉ có manifest/metrics, thiếu weights bắt buộc. `verify_weights.py:112-140` raise nếu thiếu.
- `.github/workflows/governance.yml:11` `actions/checkout@v4` không có `submodules: recursive` → chắc chắn đỏ khi chạy; workflow/script chưa có trong HEAD (13/22 file bắt buộc chỉ ở index).
- Sửa: commit submodule + bump gitlink; commit staged; phát hành weights/datasets qua LFS/release + SHA; CI checkout submodules; thêm job harness.

**C-16 — Docker compose & cổng ingress không chạy đúng cấu hình thật.** [verified tĩnh — chưa dựng Docker]
- DB: compose tạo `kiosk_rental` / `bxh_user` (`docker-compose.yml:87-90`) nhưng `.env` dùng `kiosk_rental_system` / `root`; relay URL `127.0.0.1:8787` trong container trỏ chính nó; Dockerfile `COPY . .` không `.dockerignore` → đóng `.env` vào image; nginx mount public read-only trong khi app ghi upload/snapshot; Nginx `:80` vs AI/RFID/offline default `:8000` (`alpr_pipeline.py:2523`, `rfid_hardware_bridge.py:714`, `edge_offline_resolver.py:113`); NSSM không truyền URL.
- Sửa: một nguồn env, .dockerignore, mount chung public, relay `host.docker.internal`, thống nhất cổng 8000/80; hoặc tuyên bố compose dev-only.

**C-17 — Tài liệu hướng dẫn relay mâu thuẫn CH1/CH2, COM13/COM14 → nguy cơ đấu sai dây.** [verified text]
- Hiện hành: CH1=MỞ làn RA, CH2=ĐÓNG làn RA, chỉ làn RA (`.env.example:122`, NSSM `RELAY_OUT_CHANNEL=1/RELAY_OUT_CLOSE_CHANNEL=2`, `AUTO_CLOSE_LAN_RA_NOTES.md:10-13`). Tài liệu cũ `docs/DEPLOYMENT_PLAN.md:39`, `PROJECT_STATUS.md:76,120`, `docs/HUONG_DAN_TRIEN_KHAI_THUC_DIA_LAN_VAO.md:8,38,54`, wiki lại ghi CH1=VÀO/CH2=RA hoặc COM13/14.
- Sửa: archive/đánh dấu HẾT HIỆU LỰC tài liệu cũ; một bảng đấu dây duy nhất.

### 2.4. Mobile

**C-18 — FCM token không được gỡ chắc chắn khi logout offline / 401 lúc restore / đổi server.** [verified code]
- `auth_controller.dart:142-159` `handleUnauthorized` return sớm khi session null; `auth_repository.dart:81-87` restore 401 chỉ clearToken; `push_notification_client.dart:178-201` detach lỗi nuốt; `api_client.dart:204-212` đổi server rồi mới gọi onUnauthorized; backend `DeviceTokenController.php:25-33,57` token còn đến khi detach.
- Hậu quả: push biển số/số tiền/mã Kiosk vẫn hiện trên thiết bị đã đăng xuất/chuyển server.
- Sửa: detach hàng đợi bền vững + retry; detach khi session null; server expire token theo last_seen.

**C-19 — Hàng đợi offline bị xoá âm thầm khi decrypt/keystore lỗi.** [verified code]
- `offline_utility_storage.dart:43-56,59-77`, `offline_violation_storage.dart:39-51,54-90` catch → trả `[]` rồi lần lưu sau đọc list rỗng ghi đè; `offline_draft_cipher.dart:26-58` key tạm RAM; UI báo "Hàng đợi trống".
- Sửa: phân biệt rỗng vs không giải mã được; trả lỗi/null; không ghi đè blob hỏng; fail-closed nếu chưa có khoá ổn định.

### 2.5. UI/UX & accessibility

**C-20 — Trang verify hợp đồng/biên lai không cuộn được trên điện thoại** (`portal/contracts/verify.blade.php:6`, `portal/receipts/verify.blade.php:6` nằm trong layout `public.blade.php:35,188` `overflow-hidden`).
**C-21 — Modal/lightbox thiếu role=dialog/aria-modal/focus trap/Esc** (`public/kiosks/index.blade.php:650-655,1222-1229`, `show.blade.php:641-646`, `admin/contracts/show.blade.php:741,801`).
**C-22 — Touch target <44px** (zoom bản đồ `index.blade.php:292,297`, đóng sheet `:588`, chip lọc `:150,261`, copy `payments/lookup.blade.php:371,387,...`).
**C-23 — Tương phản dưới AA** (`text-slate-400` 272 chỗ, `text-gray-400` 85 chỗ; gate badges `bg-emerald-500 text-white` 2.54:1 — `admin/gate/monitor.blade.php:138,340,352`).

---

## 3. IMPORTANT (tóm tắt theo miền — đều có bằng chứng trong code)

### 3.1. Backend/fintech & RBAC
- **Ownership Customer không nhất quán:** `resolveCustomer` dùng fallback email/phone (`MerchantMobileController.php:25-60`) trong khi feedback chỉ so `customer->user_id` (`:588-589`); user admin tạo không có Customer → xem được list nhưng 403 feedback; `customers.email` không unique, `user_id` không unique → nguy cơ lộ dữ liệu khi trùng.
- **IPN không khớp chỉ log, không có inbox** (payment webhook các nhánh `:338-343,480-485,624-629,710-715,941-948,1062-1073`); parse token cuối có thể lấy "TIEN" làm ref; underpaid/duplicate cần đối soát. **IPN lần 2 cho biên bản đã paid bị nuốt** (`:662-690`), không có PaymentTransaction.
- **Offline sync không đóng phiên `exempt`** (`OfflineGateSyncService.php:325-359` thiếu nhánh STATUS_EXEMPT) → phiên kẹt pending, ẩn QR/chặn tiền mặt.
- **`storeUtilityBill` mobile không transaction/lock/ không check contract active** (`StaffMobileController.php:236-240,253-361`); sinh mã `UB-YYYYMM-NNN` bằng max quét → race 500. **`billing_month` nullable**.
- **Báo cáo doanh thu có thể đếm phạt 2 kỳ** (`RevenueReportingService.php:514-563`) do dùng `resolved_at` HOẶC `updated_at`; overpayment rent cộng toàn bộ vào doanh thu (`:416-421`).
- **`can_access_merchant` lệch middleware**: capability true với staff/fleet có customerProfile nhưng route `/merchant/*` chỉ role customer/admin → tab hiện nhưng API 403; admin fallback lấy customer đầu tiên khác tenant (mobile I10).
- **Không có scoping theo site/kiosk/hợp đồng**: mọi staff/admin global (ADR P3 design-only đã ghi); staff được sửa giá kiosk, điều khoản tiền thuê/cọc, terminate/lock customer (Policy/quyền rộng).
- **Tra cứu vi phạm công khai**: biết SĐT/CCCD là xem được reference_code + mức phạt + (sau verify 4 số CCCD/SĐT) toàn bộ hồ sơ/ảnh; chỉ throttle 15/phút (`PortalController.php:190-219,263-301`, view index `:98,168`).
- **Cấp quyền/tài chính khác:** `PaymentWebhookController` nhiều mismatch trả 409 không lưu exception; `DeviceTokenController` cho chiếm FCM token; `idempotency_key` nullable ở nạp/rút ví admin; đổi biển số khi có phiên mở; `AuthController` đổi mật khẩu policy yếu hơn web; `Fcm` ...
- **Gate monitor báo open_auto làn VÀO dù relay in bị tắt** (`GateMonitorService.php:356-359` không xét ack); **driver cache trả ack=true cho mọi giá trị không phải http_relay** (`GateBarrierService.php:200-210`); `gate.device` HMAC replay.
- **Test**: `phpunit.xml:34` tắt `SERVICE_FEE_TARIFF_ENABLED` (production bật); test tautology không chạm code; thiếu test race/offline exempt/topup review/HMAC replay.

### 3.2. AI/ALPR
- **Dataset rò rỉ train–val/test:** cùng SHA-256 giữa test/train `vn_plate_012...`/`vn_plate_001...`; 25 cặp train–val, 28 train–test, 8 val–test dHash ≤6; `hue_bus_station_field/...yolo_plate_crop` val 22/38 ảnh thuộc 9 nhóm train; night 29/29 val thuộc 3 nhóm train. Các số val/day/night vì vậy lạc quan; holdout sạch (0 cặp).
- **Claim cũ ≥98–99.4% còn sót** trong `docs/PLAN_PHAN_HE_IV...:195`, `Bao_Cao_Tien_Do...Tuan_4:68`, `Tuan_6_va_7:23,64`, `KHUNG_SUON...:212,274`, `HUONG_DAN_MO...:43`; raw JSON "Test 98.5%" không có; `training_metrics.json` ghi model `yolov8n.pt` (nghi vấn provenance); nguồn trung thực hiện tại là `AI_SERVICE_EVAL.md` holdout 93.50% mAP / recall 93.62% / 3-seed 87.80%±6.65.
- **ROI fail-open:** thiếu/sai `roi_config.json` → `zone_config=None` vẫn chạy, `_gate_block_reason` trả None (`alpr_pipeline.py:299-304,541-544`; `roi_zone.py:134-150`).
- **Direct POST 4xx bị bỏ** (chỉ log, không dead-letter, `alpr_pipeline.py:2500-2510`); payload không event_id → dedup 8s có thể trùng sau timeout.
- **Nhãn dataset:** 3 ảnh `pos_` có label rỗng; weather 201/258 ảnh chưa label vẫn trong data.yaml; **holdout 47 ảnh/47 label bị bỏ khỏi kiểm kê** của `PROJECT_FACTS` (đang chỉ báo `hue_gate_night_eval` 0 ảnh).
- **Không ràng buộc camera↔gate_type/lane**: `alpr_pipeline.py:203-236,2607-2615`; backend `CameraGateController.php:28-46` không kiểm camera thuộc làn out; auto-close hard-code out.
- **Ngưỡng confidence hard-code rải rác; config chết `high_conf_fast_trigger`; `.env.example` thiếu 6 biến ALPR**.
- **Nuốt exception OCR/overlay** (`ocr_engine.py:577-...`, `alpr_pipeline.py:638-639`); `_event_age_seconds` có thể TypeError timezone-aware timestamp.
- **PlateParser nhận chuỗi rác bao quanh**: `ABC75B01234`, `XX75C12345EXTRA` vẫn is_valid (re.search không neo, `plate_parser.py:232-254,430-436`).

### 3.3. Edge IoT
- **Offline whitelist fail-open khi thu hồi:** response `rfid_tags: []` coi là lỗi nên giữ snapshot cũ tới 24h (`edge_offline_resolver.py:130-132,145,152,201-216`).
- **Auto-close đóng trước khi xe tới:** chỉ cần `clear_confirmed` 3s, không yêu cầu `occupied→clear` (`http_relay_server.py:224-240,289-322`; test khoá hành vi sai). Hiện tắt trong .env.
- **`test_relay.py` fallback `ports[0]`, mặc định pulse; `fix_relay_com13.bat` tự kích xung; `run_smart_gate_system.bat` chạy webcam ALPR tự kích relay CH1** (bypass Laravel/HMAC).
- **`edge_env.load_dotenv` dừng ở file đầu; resolver dùng mặc định `EDGE_IPC_01`** → event OK nhưng whitelist/sync 401 nếu dùng per-device key.
- **Cấu hình RF không đọc ACK** (`rfid_hardware_bridge.py:1045-1078,1111,1151`), lỗi vẫn phát sóng; RfProfile validate chỉ cảnh báo.
- **NSSM thiếu service web** (8 service, không web/không Reverb; bridge gọi :8000); sau reboot backend không tự lên → offline hold; Docker không map 8000.
- **Test Edge 56 tests không phủ** `EdgeOfflineResolver`, preflight, token handler, lỗi giữa xung.
- **`gate_offline_cache.db` cũ**: 738 whitelist, latest sync 2026-12-18 (quá TTL 24h so 12-22); 1 delayed event synced=1; cần đồng bộ lại trước go-live. (Không in PII.)

### 3.4. Mobile (ngoài C-18/C-19)
- Notification Center bỏ qua `isPayloadAllowed` → mở InvoiceVatDetail/GateEmergency theo payload trái capability (`notifications_center_screen.dart:211-229`).
- Push VETC deduction thiếu `session_id` thật (backend `PushNotificationService.php:111-118`), mobile test bịa `'session_id':'88'` → bấm push chỉ tới Notification Center.
- ParkingSessionDetail mặc định "đang đỗ, 0đ, timer" khi 403/lỗi; timer không theo refresh (`parking_session_detail_screen.dart:22-27,87-145`).
- Offline violation khi bỏ trống ô tiền → gửi `fine_amount: 0.0` (online backend lấy catalog) → mất công nợ (`violation_report_screen.dart:276,455`, `staff_repository.dart:124`).
- Auto-sync chỉ theo connectivity; lỗi 500/429 không retry, 422 retry vô hạn; không UI xem/xoá draft vi phạm.
- Logout chờ 8–12s mới xoá state; restore lỗi mạng vẫn clear session dù token còn; UI thông báo "giữ phiên" nhưng không có nút thử lại.
- InvoiceVatDetail không có empty state → hiển thị hóa đơn 0đ; deep link thiếu id mở list.first.
- Polling 3s không lifecycle/backoff; topup lỗi hiện shimmer mãi; race 401 cũ xoá token phiên mới (nghi vấn).
- Cấu hình: preset đầu dùng nguyên API_BASE_URL dù `requireHttps`; TLS pin cho mọi host; iOS thiếu `NSPhotoLibraryUsageDescription`; IndexedStack gọi API mọi tab; docs rule 4 poll wallet-status đã lỗi thời.

### 3.5. Kiến trúc, tài liệu, QA
- **Tài liệu trạng thái lỗi thời:** `PROJECT_STATUS.md:3` vẫn 609/4.581/148; `docs/TOAN_VAN...` vẫn 119.692 LOC / 1.035 test / 668/5.239 / 148; `LUAN_VAN_CHUONG_3:155,170` 668/5.239/91 tệp; `KICH_BAN_DEMO:10` 609; facts 12-22: 675/5.930/151/1.045/120.055/93. `docs/04_API_Contract` thiếu toàn bộ API mới (`parking-availability`, `transport-contracts`, `service-fees`, `wallet-topup`, `payment-exceptions`); `docs/02` vẫn Laravel 11; `docs/01` vẫn JWT. `PROJECT_FACTS` chấm 04 API "OK" vì mtime, không vì nội dung.
- **`PROJECT_FACTS` phương pháp:** dirty chỉ đếm root (259) không thấy submodule (215 tracked + 193 untracked = 408); tracked 668 bỏ 548 file submodule; Controllers 47 gồm abstract base (thật 46); LOC gồm test/benchmark (AI 14.493 gồm `test_alpr.py` 4.656, service thật 7.154; Edge 12.355 gồm 2.755 test); "LOC thực tế" gọi sai; freshness theo mtime.
- **Lệnh Edge trong PROJECT_FACTS sai:** ghi `python -m unittest scripts.test_rfid_* ...` → ImportError; lệnh chạy thật liệt kê 5 module. Thời điểm sinh = lúc bắt đầu (12:04:58) không phải lúc ghi 12:08:25. `.phpunit.result.cache` còn 141 defect cũ (98 fail/43 error) dù chạy lại 2 class PASS; có 22 tên test không còn tồn tại.
- **`generate_report` bỏ holdout 47 ảnh**, ghi "hue_gate_night_eval 0" → QA skill "đêm rỗng" lỗi thời; `AI_SERVICE_EVAL` holdout 93.5% có raw JSON + SHA khớp.
- **Chất lượng test:** không coverage; phpunit không fail on warning/deprecation/risky; `ExampleTest` assertTrue(true); AI có test static đọc nội dung file; harness không in evidence PASS (chỉ chữ PASS). Dart analyze 0 issue (verified 12-22).
- **Archify:** 2/15 sơ đồ không đạt trace (hash master khác receipt, thiếu finalize/browser-check cho parking-dispatch); `ARCHITECTURE.md` thiếu endpoint mới, ghi "52 ô" khi thực 99.
- **Mâu thuẫn quy tắc mobile AGENTS rule 4** (poll wallet-status vs thực tế poll topup-orders) — cần sửa mới chính xác; rule 6 env cũng khác.
- **Frontend/UI Important:** brand bị "blue hóa" (`#0070BA` 594 lần; CTA xanh dương lẫn emerald); 238/263 label thiếu `for`; 43 div/span/td click không keyboard; sitemap SVG `<g>` không focus; 7/34 ô tiền thiếu `tabular-nums`; gate monitor `isStreamConnected=true` vô điều kiện, lỗi polling chỉ console; chữ 9–11px 971 chỗ + uppercase tiếng Việt; ảnh fallback Unsplash; thiếu loading/disabled cho form gửi mail/thanh toán; nhiều CDN.

---

## 4. Điểm mạnh đã xác minh (nên ghi vào báo cáo)

- **Nền tài chính cơ bản tốt:** unique idempotency key, unique (wallet, reference_code), unique bank IPN event, gate_payment_exceptions; các luồng chính dùng DB::transaction + lockForUpdate + Cache::lock; FleetWallet khóa 2 lớp; webhook fail-closed khi thiếu secret, hash_equals, chỉ nhận secret qua header; `UtilityBillPolicy` chặn xóa hóa đơn paid; web utility chặt (contract active, admin-only meter reset, max index).
- **Gate IoT fail-closed:** relay token bắt buộc (hmac.compare_digest), close/lock bị chặn 2 lớp, cô lập cổng, dry-run, auto-close/autodetect tắt, `.env` out-only; offline TTL + is_active; test 56 tests OK.
- **AI:** weights SHA khớp MANIFEST; mock chỉ khi `ALPR_ALLOW_MOCK=1`; `evaluate.py` fail-fast, không bịa số; holdout 93.50% mAP/recall 93.62% (47 ảnh/17 xe) + 3-seed 87.80%±6.65 được ghi trung thực; không có test skip; 150 test có assertion thực; ROI/tailgating đã có nhiều cải tiến.
- **Mobile:** token secure storage, không log; allowlist host, HTTPS release, clear token khi 401 (có session), dựng tab theo AuthCapabilities; offline AES-GCM, idempotency; VietQR/VETC topup order server-side, simulate-transfer chỉ dev; 151 tests.
- **Repo/QA:** 675/5.930, 151, 150, 69 case đều pass tại 12-22; 4.306 assert backend, 782 expect mobile; governance script vừa thêm PASS; `dart analyze` 0 issue; CodeGraph up-to-date; 13/15 Archify HTML có receipt; 41/41 path mobile khớp route; HMAC `ts.raw_body` khớp 3 phía (về thuật toán), schema/payload AI–RFID khớp.
- **Tài liệu trung thực:** `AI_SERVICE_EVAL.md` và luận văn chương 3 nêu rõ chưa đạt ≥98% thực địa, chưa nghiệm thu 24/7, working tree dirty; P3 là design-only, hiện trạng an toàn thực địa NO-GO.

---

## 5. Ghi chú cho báo cáo đồ án

- **Số hiện hành duy nhất:** 675 Backend / 5.930 assertions; 151 Mobile; 150 AI; 69 Edge; 93 test file backend; 1.045 case.
- **Không viết "hệ thống đạt ≥98%"** — chỉ báo holdout 93.50% mAP/recall 93.62% (47 ảnh, 17 xe), 3-seed 87.80%±6.65; nêu giới hạn dataset/đêm/mưa.
- **Không viết "HMAC chống replay"** cho tới khi C-12 được sửa.
- **Không viết "đạt chuẩn doanh nghiệp/24-7"** — còn P0.1/P0.3/P0.4/P1.1/P1.4, chưa có 200 lượt thực địa, chưa nối relay làn vào, chưa cảm biến an toàn.
- Trích dẫn luận văn hiện dùng số cũ (609, 119.692, 1.035, 668, 5.239, 148) → cần đồng bộ lại theo facts 12-22.
- `PROJECT_STATUS.md` mục 3.13 "Bảng đối chiếu DN" và các claim "đã hoàn thành" cần rà lại so với Critical list này.

## 6. Trạng thái / việc tiếp theo đề xuất

- **Checkpoint:** AUDIT READ-ONLY ngày 2026-12-22 — không sửa code trong phiên này.
- **Stop & write report:** chấp nhận được nếu ghi đúng số + disclaimer + không dùng claim cũ.
- **Continue:** ưu tiên 4 nhóm (P0):
  1. RBAC/tiền: C-01→C-04.
  2. An toàn cổng/AI: C-05→C-14.
  3. Repo/CI/deploy: C-15→C-17.
  4. Mobile/UX: C-18→C-23.
- **Rotate ngay:** `GATE_DEVICE_API_KEY`, `GATE_BARRIER_RELAY_TOKEN` (đã lộ trong tool output phiên audit).

*Sinh bởi Tech Lead + 8 subagent read-only. Mọi finding có file:line trong báo cáo chi tiết tương ứng; các mục ghi "nghi vấn" cần runtime reproduce trước khi khẳng định.*
