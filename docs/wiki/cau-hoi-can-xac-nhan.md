# Danh sách câu hỏi cần xác nhận

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Mục đích:** gom **toàn bộ** `[CẦN XÁC NHẬN]` rải trong 27 trang wiki thành **150 câu hỏi** đánh số, nhóm theo phân hệ (A: 3 · B: 51 · C: 48 · D: 38 · E: 10).
> **Cách dùng:** trả lời trực tiếp vào cột "Gợi ý từ code" hoặc ghi chú bên dưới mỗi câu. Khi có câu trả lời, cập nhật trang wiki tương ứng và đổi trạng thái trang từ `nháp` sang `đã xác nhận`.
> **Gợi ý đáp án** chỉ là suy luận từ code — **không** phải sự thật đã xác nhận.

---

## A. Luồng xuyên service (Mobile → Laravel → RTSP → AI Service)

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| A1 | Vì sao Mobile App **không** dùng stream `:8554` mà chỉ polling JSON 3 giây/lần? | `mobile_app/lib` không chứa `8554`, `/stream/`, `/snapshot/`; `gate_emergency_screen.dart:37` dùng `Timer.periodic(3s)` | [00](00-tong-quan-luong-xuyen-service.md) |
| A2 | CodeGraph báo `39,736` unresolved refs, tài liệu ghi `39,631` — con số nào đúng tại thời điểm bàn giao? | Đo trực tiếp `.codegraph/codegraph.db` ngày 2026-12-11 = `39,736`; chênh 105 do index dựng lại | [00](00-tong-quan-luong-xuyen-service.md) |
| A3 | Ai là người dùng cuối của trang Gate Monitor — trực ban bốt hay quản lý từ xa? | `routes/web.php:70` giới hạn `role:admin,manager,staff` | [00](00-tong-quan-luong-xuyen-service.md) |

---

## B. Phân hệ Backend (`bxh-backend-fintech`)

### B1. Thu nhận sự kiện cổng

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B1.1 | Vì sao chọn `throttle:180,1` cho nhóm `gate.device`? | `routes/api.php:78` — không có comment | [01](backend/01-gate-event-ingest.md) |
| B1.2 | `180 req/phút` có đủ cho 2 camera 20 FPS + 2 đầu đọc RFID không? | AI Service gửi 1 request/sự kiện, không phải mỗi frame | [01](backend/01-gate-event-ingest.md) |
| B1.3 | Vì sao tách `CameraEventRequest` / `RfidEventRequest` thay vì validate inline như các controller khác? | `codebase-map.md` backend ghi "các controller khác validate inline" | [01](backend/01-gate-event-ingest.md) |

### B2. Dung hợp cảm biến

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B2.1 | Vì sao cửa sổ dung hợp là **±5 giây**? | `CameraEventProcessor.php:25` — không có comment | [02](backend/02-sensor-fusion.md) |
| B2.2 | Vì sao khớp mềm yêu cầu **đúng 1 ứng viên**? | `CameraEventProcessor.php:397-406` — có guard, không có comment | [02](backend/02-sensor-fusion.md) |
| B2.3 | Ngưỡng `RSSI_MIN_DBM = -80` có đúng với S130L thật? | `RfidEventProcessor.php:26`; `PITFALL-EDGE-02` yêu cầu đo thẻ 1m/3m/6m trước | [02](backend/02-sensor-fusion.md) |
| B2.4 | Cửa sổ 10 giây hợp nhất tại cổng VÀO có đủ cho xe buýt dừng lâu? | `CameraEventProcessor.php:441-447`; `RfidEventProcessor.php:230-236` | [02](backend/02-sensor-fusion.md) |
| B2.5 | Tỷ lệ `mismatch` thật và tỷ lệ khớp mềm thật là bao nhiêu? | Chưa có số đo — cần log thực địa | [02](backend/02-sensor-fusion.md) |

### B3. Điều khiển barie

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B3.1 | Vì sao `relay_timeout_ms = 1500`? | `config/gate.php:69` — không có comment | [03](backend/03-barrier-control.md) |
| B3.2 | `hold_seconds = 25` có khớp thời gian mở thực tế của cần barie? | `config/gate.php:43` | [03](backend/03-barrier-control.md) |
| B3.3 | Nghiệp vụ `action='auto'` thực sự làm gì ở phần cứng? | `http_relay_server.py:76-77` chỉ trả ACK, không chạm Serial | [03](backend/03-barrier-control.md) |
| B3.4 | Nếu relay trả `200` nhưng tiếp điểm không đóng (relay hỏng cơ), hệ thống phát hiện bằng cách nào? | Hiện **không** phát hiện — tin ACK HTTP | [03](backend/03-barrier-control.md) |

### B4. Tính phí lưu bến

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B4.1 | Vì sao dùng **4 block cố định** thay vì luỹ tiến theo giờ? | `ParkingFeeCalculator.php:13-28` — không có comment | [04](backend/04-parking-fee.md) |
| B4.2 | **Hai fallback khác nhau**: `ParkingFeeCalculator` = `20.000`, `GateMonitorService` = `50.000`. Cái nào đúng? | `ParkingFeeCalculator.php:43` vs `GateMonitorService.php:426` | [04](backend/04-parking-fee.md) |
| B4.3 | Biểu cước trong seeder (`car` 10k/20k/40k/60k …) có phải biểu cước chính thức đang áp dụng? | `BenxeHueRealVehiclesSeeder.php:80-103` | [04](backend/04-parking-fee.md) |
| B4.4 | Quy tắc làm tròn phí là gì? Code trả `float`, không `round()` | `ParkingFeeCalculator.php:54` | [04](backend/04-parking-fee.md) |
| B4.5 | Chính sách miễn phí: xe hợp đồng / xe buýt tuyến cố định có được miễn? | `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở | [04](backend/04-parking-fee.md) |
| B4.6 | Vì sao `vehicle_type` mặc định khác nhau: `bus_45` (GateMonitor) vs `coach_29` (RfidEventProcessor)? | `GateMonitorService.php:152`; `RfidEventProcessor.php:352` | [04](backend/04-parking-fee.md) |

### B5. Ví VETC

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B5.1 | `refCode = GATE_OUT_{id}_{random6}` **không idempotent** — đây là bug hay chủ ý? | `GateDeductionService.php:81`; so sánh `OfflineGateSyncService.php:286` dùng `session_uuid` | [05](backend/05-vetc-wallet.md) |
| B5.2 | `Cache::lock` chạy trên driver nào ở production? | `FleetWallet.php:161` — cần `redis`/`database`, không dùng `file`/`array` | [05](backend/05-vetc-wallet.md) |
| B5.3 | Khi Postpaid vượt hạn mức, chặn cứng (`OVER_CREDIT_LIMIT`) có đúng nghiệp vụ? | `GateDeductionService.php:62-70` | [05](backend/05-vetc-wallet.md) |
| B5.4 | `operator_name` có phải khoá nghiệp vụ ổn định để fallback ví? | `GateDeductionService.php:129-131` | [05](backend/05-vetc-wallet.md) |
| B5.5 | Tiêu chí phân loại `credit_usage` vs `deduct` là `after < 0` — có đúng? | `FleetWallet.php:199` — không có comment | [05](backend/05-vetc-wallet.md) |

### B6. VietQR & webhook

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B6.1 | Vì sao dùng `img.vietqr.io` thay vì tự render QR từ payload EMVCo? | `VietQrGenerator.php:41` — không có ADR | [06](backend/06-vietqr-webhook.md) |
| B6.2 | **Tài khoản nhận tiền chính thức**: Vietcombank `9911167799` hay VietinBank `115000020521`? | `config/bank.php:17` = VCB; `PROJECT_STATUS.md:106-116` (mục 10) hỏi | [06](backend/06-vietqr-webhook.md) |
| B6.3 | Ngân hàng nào gửi IPN và cấu trúc JSON thực tế ra sao? | `config/bank.php:31-40` có mapping nhưng chưa test thật | [06](backend/06-vietqr-webhook.md) |
| B6.4 | Chính sách khi chuyển **thừa** tiền? | `PaymentWebhookController.php:570-581` chỉ chặn thiếu, không xử lý thừa | [06](backend/06-vietqr-webhook.md) |
| B6.5 | Vì sao luồng B dùng `Cache` cho idempotency còn luồng A dùng DB? | `PaymentWebhookController.php:160` vs `:357` | [06](backend/06-vietqr-webhook.md) |
| B6.6 | `img.vietqr.io` có SLA cam kết? Nếu chết thì fallback thế nào? | `VietQrGenerator.php:41` — không có fallback | [06](backend/06-vietqr-webhook.md) |

### B7. Gate Monitor & SSE

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B7.1 | Vì sao chọn **SSE** thay vì Reverb/WebSocket? | `GateMonitorController.php:56` chỉ ghi "< 100ms"; `composer.json` không có reverb | [07](backend/07-gate-monitor-sse.md) |
| B7.2 | Độ trễ thực tế đo được là bao nhiêu? | Comment ghi "< 100ms" nhưng không có số đo | [07](backend/07-gate-monitor-sse.md) |
| B7.3 | SSE qua Nginx/Apache production có bị buffer không? | `X-Accel-Buffering: no` đã set (`:119`) nhưng chưa test | [07](backend/07-gate-monitor-sse.md) |
| B7.4 | Số client đồng thời tối đa? Mỗi client giữ 1 PHP worker 50s | `GateMonitorController.php:84` | [07](backend/07-gate-monitor-sse.md) |
| B7.5 | Vì sao sleep 1s khi cache driver = `database`, 150ms khi khác? | `GateMonitorController.php:112` — không có comment | [07](backend/07-gate-monitor-sse.md) |

### B8. Đồng bộ offline

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B8.1 | Phiên tổng hợp 30 phút (`entry_time = event_time - 30m`) có hoàn tiền phần thu thừa? | `OfflineGateSyncService.php:226` | [08](backend/08-offline-sync.md) |
| B8.2 | Gán `fusion_status = 'verified'` cho sự kiện offline có phải chủ ý? | `OfflineGateSyncService.php:194,233` | [08](backend/08-offline-sync.md) |
| B8.3 | Vì sao `LIMIT 50` mỗi batch? | `edge_offline_resolver.py:171` — không có comment | [08](backend/08-offline-sync.md) |
| B8.4 | Vì sao chu kỳ 30s (sự kiện) / 900s (whitelist)? | `edge_offline_resolver.py:225-226` | [08](backend/08-offline-sync.md) |
| B8.5 | `device_code` mặc định `EDGE_IPC_01` — nhiều trạm có ghi cùng mã? | `OfflineGateSyncService.php:82` | [08](backend/08-offline-sync.md) |

### B9. Hợp đồng & tác vụ định kỳ

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B9.1 | `diffInMonths` làm tròn — quy tắc tính đơn giá tháng có đúng nghiệp vụ? | `PaymentScheduleService.php:25` | [09](backend/09-contract-billing.md) |
| B9.2 | Kỳ cuối khi hợp đồng kết thúc giữa kỳ — tính đủ `stepMonths` hay cắt theo `end_date`? | `PaymentScheduleService.php:28,34` — hiện tính đủ | [09](backend/09-contract-billing.md) |
| B9.3 | Có guard chống gọi `generateAdvanceSchedules()` 2 lần cho cùng hợp đồng? | `PaymentScheduleService.php:36-43` — không thấy guard | [09](backend/09-contract-billing.md) |
| B9.4 | `kiosk:daily-audit` có chống bắn trùng thông báo khi chạy 2 lần/ngày? | `DailySystemAuditCommand.php` — chưa xác nhận | [09](backend/09-contract-billing.md) |
| B9.5 | 45 ngày lưu ảnh snapshot có đủ cho tra cứu/kiểm toán? | `routes/console.php:22`; `CleanupSnapshotsCommand.php:10` | [09](backend/09-contract-billing.md) |
| B9.6 | Vì sao `cleanup-snapshots` quét cả `../ai_service/snapshots`? | `CleanupSnapshotsCommand.php:24` | [09](backend/09-contract-billing.md) |

### B10. Xác thực & phân quyền

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| B10.1 | Vì sao chọn **Sanctum** thay vì JWT? | `composer.json:13` chỉ có Sanctum; `docs/02` vẫn ghi JWT | [10](backend/10-auth-rbac.md) |
| B10.2 | Role `manager` có được thêm chính thức không? | `routes/web.php:70` dùng `role:admin,manager,staff` nhưng enum chỉ `admin/staff/customer/fleet` | [10](backend/10-auth-rbac.md) |
| B10.3 | `logout()` chỉ xoá token hiện tại — có phải chủ ý? | `AuthController.php:94-106` | [10](backend/10-auth-rbac.md) |
| B10.4 | `CheckAccountStatus` có áp cho API route không? Nếu không, user bị khoá vẫn dùng token cũ | **Đã xác nhận KHÔNG**: grep `routes/api.php` 2026-12-11 chỉ thấy `auth:sanctum`, không có `check.status` | [10](backend/10-auth-rbac.md) |
| B10.5 | Chính sách hết hạn token Sanctum? | Chưa thấy `expiration` config | [10](backend/10-auth-rbac.md) |
| B10.6 | `ISS-11`: endpoint `public/vetc/wallet-status` trả `balance`/`used_credit` cho bất kỳ ai — có sửa? | `PROJECT_STATUS.md:54`; `PublicPaymentLookupController.php:531-536` | [10](backend/10-auth-rbac.md) |

---

## C. Phân hệ ALPR (`bxh-alpr-vision`)

### C1. Pipeline orchestrator

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C1.1 | Vì sao `min_votes = 2`? | `alpr_pipeline.py:103` — không có comment | [01](alpr/01-pipeline-orchestrator.md) |
| C1.2 | Vì sao `dedup_seconds = 20.0`? | `alpr_pipeline.py:102` | [01](alpr/01-pipeline-orchestrator.md) |
| C1.3 | Vì sao `4xx` **không** được đệm offline (mất sự kiện)? | `alpr_pipeline.py:1013-1021` | [01](alpr/01-pipeline-orchestrator.md) |
| C1.4 | Vì sao chu kỳ flush 15s / batch 10? | `alpr_pipeline.py:976-1004` | [01](alpr/01-pipeline-orchestrator.md) |
| C1.5 | `unverified_trigger_hits = 6` — cơ sở nào? | `alpr_pipeline.py:113` | [01](alpr/01-pipeline-orchestrator.md) |
| C1.6 | FPS thực tế trên phần cứng bến xe? | `--interval 0.10` = 10 FPS (`:1033-1051`) | [01](alpr/01-pipeline-orchestrator.md) |

### C2. Detector

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C2.1 | Vì sao `plate_imgsz = 416` cho `best_hue_gate`? | `detector.py:327`; `PROJECT_FACTS.md:66-101` (mục 4) ghi train ở `imgsz 416` | [02](alpr/02-detector.md) |
| C2.2 | Vì sao hạ `plate_conf_thresh` xuống `0.25`? | `detector.py:444` | [02](alpr/02-detector.md) |
| C2.3 | 7 ngưỡng lọc biển (`bw >= 24`, `ratio 0.95–6.0`, `bw <= w*0.18`, `cy_rel >= 0.30` …) có hiệu chỉnh cho xe buýt cao? | `detector.py:480-501` | [02](alpr/02-detector.md) |
| C2.4 | Bonus `0.08` khi `plate_cy_rel >= 0.42` — cơ sở nào? | `detector.py:503` | [02](alpr/02-detector.md) |
| C2.5 | `prefer_onnx` được set ở đâu, mặc định là gì? | **Đã xác nhận**: `prefer_onnx: bool = True` (`detector.py:230,244`) — luôn ưu tiên ONNX khi có file `.onnx` | [02](alpr/02-detector.md) |
| C2.6 | Dataset 216 train / 67 val có đủ đại diện 5 loại xe? | `PROJECT_FACTS.md:66-101` (mục 4) | [02](alpr/02-detector.md) |
| C2.7 | Precision/recall trên dữ liệu ban đêm / mưa? | Chưa có số đo | [02](alpr/02-detector.md) |

### C3. OCR Engine

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C3.1 | Vì sao vẫn giữ **EasyOCR** ở tầng 4 khi `AGENTS.md` mục 0 cấm dùng EasyOCR tiếng Anh tổng quát? | `ocr_engine.py:136-150`; `AGENTS.md` mục 0 | [03](alpr/03-ocr-engine.md) |
| C3.2 | Comment "~7-18ms/biển" là đo thực tế hay ước lượng? | `ocr_engine.py:76` | [03](alpr/03-ocr-engine.md) |
| C3.3 | Ngưỡng lóa `V >= 235`, kích hoạt `> 5%` — cơ sở nào? | `ocr_engine.py:219,223` | [03](alpr/03-ocr-engine.md) |
| C3.4 | Gamma `1.8` / `1.4` và `clipLimit = 2.8` — cơ sở nào? | `ocr_engine.py:225,267` | [03](alpr/03-ocr-engine.md) |
| C3.5 | Allowlist bỏ `I, J, O, W, Y` — lý do từng ký tự? | `ocr_engine.py:67` | [03](alpr/03-ocr-engine.md) |
| C3.6 | `pass3_invoked` / `pass3_rescued` được báo cáo ở đâu? | **Đã xác nhận**: in log `[OCR PASS3] invoked=… rescued=…` (`ocr_engine.py:571`), có test khoá (`test_alpr.py:186-218`) | [03](alpr/03-ocr-engine.md) |
| C3.7 | Độ chính xác từng backend trên dữ liệu thực địa? | Chưa có số đo | [03](alpr/03-ocr-engine.md) |

### C4. Plate Parser

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C4.1 | Danh mục **78** mã tỉnh (đo trực tiếp) có đầy đủ theo Thông tư 24/2023? Thiếu `13, 39–42, 44–46, 87, 91, 96` | `plate_parser.py:22-30` | [04](alpr/04-plate-parser.md) |
| C4.2 | 12 series 2 chữ (`LD, DA, MK, NG, QT, NN, CV, CD, MD, KT, HC, RM`) có nguồn pháp lý? | `plate_parser.py:34` | [04](alpr/04-plate-parser.md) |
| C4.3 | `_has_truncated_dot_number()` được dùng ở đâu? | `plate_parser.py:80-83` — chỉ định nghĩa | [04](alpr/04-plate-parser.md) |
| C4.4 | `LETTER_TO_DIGIT_MAP` 20 mục — cơ sở từng cặp? | `plate_parser.py:37-48` | [04](alpr/04-plate-parser.md) |
| C4.5 | Tỷ lệ parser sửa đúng trên dữ liệu thực địa? | Chưa có số đo | [04](alpr/04-plate-parser.md) |

### C5. Tracker & Voting

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C5.1 | Tailgating đánh dấu **cả hai** xe — chủ ý (an toàn) hay thiếu sót? | `tracker.py:404-407` | [05](alpr/05-tracker-voting.md) |
| C5.2 | Vì sao giữ tối đa 15 phiếu? | `tracker.py:62` | [05](alpr/05-tracker-voting.md) |
| C5.3 | `min_char_votes = max(3, min_votes+1)` — cơ sở nào? | `tracker.py:113` | [05](alpr/05-tracker-voting.md) |
| C5.4 | `avg_conf >= 0.72` — cơ sở nào? | `tracker.py:159` | [05](alpr/05-tracker-voting.md) |
| C5.5 | `gap_y < 1.35 * avg_h` — cơ sở nào? | `tracker.py:402` | [05](alpr/05-tracker-voting.md) |
| C5.6 | `max_age = 15` có phù hợp FPS thực tế? | `alpr_pipeline.py:165` | [05](alpr/05-tracker-voting.md) |
| C5.7 | Ngưỡng tailgating có đánh dấu nhầm 2 xe buýt đỗ song song? | `tracker.py:395,402` | [05](alpr/05-tracker-voting.md) |

### C6. ROI hai vùng

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C6.1 | Polygon 7 đỉnh trong `roi_config.json` có đúng góc đặt camera thực tế? | `roi_config.json:4-21` | [06](alpr/06-roi-two-zone.md) |
| C6.2 | `high_conf_fast_trigger = 0.90` được dùng ở đâu? | Grep 2026-12-11: chỉ có ở `roi_zone.py:25,145`, `roi_config.json:24,52`, `test_alpr.py:954` — **không** nơi tiêu thụ trong pipeline — **đã xoá 2026-12-22 (Phase 2)**: consensus cần ≥2 phiếu khác frame + sàn avg_conf 0.78 | [06](alpr/06-roi-two-zone.md) |
| C6.3 | `require_forward_motion = true` có chặn nhầm xe buýt dừng lâu? | `roi_config.json:27,55` | [06](alpr/06-roi-two-zone.md) |
| C6.4 | Vì sao `CAM_IN_01` dùng `0.034` còn `CAM_OUT_01` dùng `0.028`? | `roi_config.json:22,50` | [06](alpr/06-roi-two-zone.md) |
| C6.5 | `roi_config.json` được vẽ trên độ phân giải nào? | Chưa ghi trong file | [06](alpr/06-roi-two-zone.md) |
| C6.6 | Vì sao `det_conf` hạ xuống `0.35` khi có ROI? | `alpr_pipeline.py:491` | [06](alpr/06-roi-two-zone.md) |

### C7. Stream Server

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C7.1 | Vì sao chọn **MJPEG** thay vì WebRTC/HLS? | `stream_server.py:562-611` — không có ADR | [07](alpr/07-stream-server.md) |
| C7.2 | `STREAM_SERVER_TOKEN` có được set trong production? | `stream_server.py:454-455` — token rỗng = mở toàn bộ | [07](alpr/07-stream-server.md) |
| C7.3 | Băng thông MJPEG thực tế với 2 camera? | Chưa đo | [07](alpr/07-stream-server.md) |
| C7.4 | Vì sao port `8554` (trùng port RTSP chuẩn nhưng đây là HTTP)? | `stream_server.py:622` | [07](alpr/07-stream-server.md) |
| C7.5 | Hành vi sau 10 lần reconnect thất bại — có tự khởi động lại? | `stream_reader.py:51` | [07](alpr/07-stream-server.md) |
| C7.6 | `/health` không cần auth — có lộ IP camera? | `stream_server.py:527,532-543` | [07](alpr/07-stream-server.md) |

### C8. Device & Provider

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| C8.1 | Cấu hình PC trạm bến xe (CPU/GPU/RAM)? | `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở | [08](alpr/08-device-provider.md) |
| C8.2 | `ALPR_DEVICE` có được set trong `.env` production? | `device_utils.py:38` | [08](alpr/08-device-provider.md) |
| C8.3 | Chênh lệch tốc độ CPU vs GPU trên model thật? | Chưa đo | [08](alpr/08-device-provider.md) |
| C8.4 | Vì sao thứ tự CUDA trước DML? | `device_utils.py:19-25` | [08](alpr/08-device-provider.md) |

---

## D. Phân hệ Edge (`bxh-edge-iot`)

### D1. HTTP Relay Server

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D1.1 | `pulse_sec = 0.5s` có đủ để barie thật nhận tín hiệu? | `http_relay_server.py:63` | [01](edge/01-http-relay-server.md) |
| D1.2 | `settle_sec = 0.05s` — cơ sở nào? | `http_relay_server.py:67` | [01](edge/01-http-relay-server.md) |
| D1.3 | Nghiệp vụ `action='auto'` thực sự làm gì ở phần cứng? | `http_relay_server.py:76-77` chỉ trả ACK | [01](edge/01-http-relay-server.md) |
| D1.4 | `detect_ch340_port` nhận đúng cả 2 module CH340 khi cắm cùng lúc? | `http_relay_server.py:44-56` | [01](edge/01-http-relay-server.md) |
| D1.5 | `RELAY_ALLOW_UNAUTHENTICATED` có bị bật nhầm ở production? | `http_relay_server.py:251` mặc định `0` | [01](edge/01-http-relay-server.md) |

### D2. RFID Bridge

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D2.1 | `antenna_id = 1` cứng có đúng với lắp đặt thực tế? | `rfid_hardware_bridge.py:749` | [02](edge/02-rfid-bridge.md) |
| D2.2 | `RFID_S130L_RF_REGION` đúng mã vùng Việt Nam là gì? | `rfid_hardware_bridge.py:602` mặc định `0` | [02](edge/02-rfid-bridge.md) |
| D2.3 | `RFID_S130L_POWER_DBM = 20` có hợp quy công suất VN (500 mW ERP)? | `rfid_hardware_bridge.py:603`; trần = 20 dBm với anten 9 dBi | [02](edge/02-rfid-bridge.md) |
| D2.4 | `RFID_DIRECT_RELAY_FALLBACK` mặc định TẮT — có phải để tránh 2 đường tranh nhau? | `rfid_hardware_bridge.py:617` | [02](edge/02-rfid-bridge.md) |
| D2.5 | `4xx` không đệm offline — chủ ý hay thiếu sót? | `rfid_hardware_bridge.py:775-782` | [02](edge/02-rfid-bridge.md) |
| D2.6 | Timeout API `2.0s` — cơ sở nào? | `rfid_hardware_bridge.py:765` | [02](edge/02-rfid-bridge.md) |

### D3. Giao thức Hopeland & RF Profile

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D3.1 | Mã vùng thực tế của máy S130L giao cho bến là gì? | Chỉ mã `3` (FCC 902–928) phủ trọn 918–923 về toán học, nhưng FCC không phải dải VN; 8/9 mã còn lại không phủ (`rfid_hardware_bridge.py:110-113`) | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.2 | Anten thực tế là bao nhiêu dBi? | `rfid_hardware_bridge.py:131` mặc định `9.0` | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.3 | `S130L_HARDWARE_POWER_RANGE_DBM = (7, 30)` có đúng datasheet? | `rfid_hardware_bridge.py:132` | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.4 | CRC-16/BUYPASS có đúng với firmware S130L thật? | `rfid_hardware_bridge.py:270` | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.5 | RSSI là signed 8-bit? | `rfid_hardware_bridge.py:306` | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.6 | `HOPELAND_MAX_FRAME_PAYLOAD = 4096` có được kiểm tra khi build frame? | `rfid_hardware_bridge.py:108` | [03](edge/03-rfid-protocol-rf-profile.md) |
| D3.7 | Vì sao vùng sai chỉ **cảnh báo** mà không chặn? | `rfid_hardware_bridge.py:185-192` | [03](edge/03-rfid-protocol-rf-profile.md) |

### D4. Offline Resolver

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D4.1 | Vì sao **không** ghi `buffered_events` khi `DENY_UNKNOWN`? | `edge_offline_resolver.py:153-163` — mất dấu vết kiểm toán | [04](edge/04-offline-resolver.md) |
| D4.2 | Chính sách dọn `buffered_events` đã sync (`synced = 1`)? | `edge_offline_resolver.py:208` — không xoá | [04](edge/04-offline-resolver.md) |
| D4.3 | 15 phút refresh whitelist có đủ nhanh khi có xe mới? | `edge_offline_resolver.py:226` | [04](edge/04-offline-resolver.md) |
| D4.4 | `INSERT OR REPLACE` có reset cột khi schema thay đổi? | `edge_offline_resolver.py:101-104` | [04](edge/04-offline-resolver.md) |
| D4.5 | `vehicle_type` mặc định `coach_29` khi thiếu — có gây tính phí sai? | `edge_offline_resolver.py:97` | [04](edge/04-offline-resolver.md) |

### D5. Edge Env & Preflight

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D5.1 | Vì sao chỉ nạp **1 file** `.env` đầu tiên tìm thấy? | `edge_env.py:59-67` — `scripts/.env` bị bỏ qua nếu `kiosk_rental/.env` tồn tại | [05](edge/05-edge-env-preflight.md) |
| D5.2 | 11 mắt xích preflight có đủ cho go-live? | `edge_preflight_check.py:329-346` | [05](edge/05-edge-env-preflight.md) |
| D5.3 | Vì sao không có check NSSM service state và camera RTSP? | `edge_preflight_check.py:329-346` | [05](edge/05-edge-env-preflight.md) |
| D5.4 | `parse_env_file` có xử lý đúng mọi `.env` thực tế (multiline, `${VAR}`)? | `edge_env.py:21-42` — không hỗ trợ | [05](edge/05-edge-env-preflight.md) |

### D6. NSSM Services

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D6.1 | **8 hay 9 service**? → **Đã trả lời (Phase 6, 22/12):** **9 service** — script thêm `BXH_Web`; `PROJECT_STATUS` khớp | `install_edge_services_nssm.ps1` `$Services` (9) | [06](edge/06-nssm-services.md) |
| D6.2 | Có cần `DependOnService` để `BXH_AlprIn` chờ `BXH_StreamServer`? | `install_edge_services_nssm.ps1:73-86` — không set | [06](edge/06-nssm-services.md) |
| D6.3 | `nssm stop` có giải phóng cổng COM sạch? | Không set `AppStopMethodSkip` | [06](edge/06-nssm-services.md) |
| D6.4 | `BXH_ReverbWS` legacy còn sót trên máy nào? | `install_edge_services_nssm.ps1:90` gỡ khi `-Uninstall` | [06](edge/06-nssm-services.md) |
| D6.5 | `AppRotateBytes = 10 MB` có đủ cho log 20 FPS? | `install_edge_services_nssm.ps1:80` | [06](edge/06-nssm-services.md) |
| D6.6 | Vì sao `--max-time=3600` cho queue worker? | `install_edge_services_nssm.ps1:38` | [06](edge/06-nssm-services.md) |

### D7. Acceptance Check

| # | Câu hỏi | Gợi ý từ code | Trang |
| :--- | :--- | :--- | :--- |
| D7.1 | 6 bước nghiệm thu có đủ? | `rfid_acceptance_check.py:415-430` | [07](edge/07-acceptance-check.md) |
| D7.2 | Bước 5 có so sánh công suất thực tế với trần hợp pháp? | `rfid_acceptance_check.py:429` — chỉ in trần | [07](edge/07-acceptance-check.md) |
| D7.3 | Bước 4 có cảnh báo khi mã vùng không phủ dải VN? | `rfid_acceptance_check.py:428` — không gọi `region_covers_vn_band` | [07](edge/07-acceptance-check.md) |
| D7.4 | `--seconds 20` có đủ để đọc thẻ ở xa? | `rfid_acceptance_check.py:393` | [07](edge/07-acceptance-check.md) |
| D7.5 | Đã có mẫu biên bản ký với nhà cung cấp chưa? | `rfid_acceptance_check.py:445-450` sinh file nhưng chưa có mẫu | [07](edge/07-acceptance-check.md) |

---

## E. Câu hỏi chung toàn dự án

| # | Câu hỏi | Nguồn |
| :--- | :--- | :--- |
| E1 | Ngày go-live chính thức tại Bến xe Huế? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E2 | Cấu hình PC trạm (CPU, RAM, GPU, SSD)? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E3 | Sơ đồ IP / VLAN của camera, đầu đọc, PC trạm? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E4 | Tiến độ lắp đặt RFID và barie thực tế? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E5 | Log thô ban ngày của baseline model còn lưu không? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E6 | ADR cho FastPlateOCR / SSE / Riverpod có tồn tại? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E7 | Ngày bảo vệ luận văn? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E8 | Các số `[PLACEHOLDER]` trong báo cáo đã có số thật chưa? | `PROJECT_STATUS.md:106-116` (mục 10) |
| E9 | `known-pitfalls.md` của backend và ALPR vẫn là template rỗng — có sự cố thực địa nào chưa ghi? | `.agents/skills/bxh-backend-fintech/references/known-pitfalls.md`; `.agents/skills/bxh-alpr-vision/references/known-pitfalls.md` |
| E10 | `docs/01`–`docs/04` đã 147 ngày tuổi — có kế hoạch cập nhật hay bỏ? | `PROJECT_FACTS.md:123-142` (mục 7) |

---

## Phụ lục — Mâu thuẫn tài liệu vs code (đã kiểm chứng)

| # | Tài liệu ghi | Code thực tế | Nguồn |
| :--- | :--- | :--- | :--- |
| X1 | "Laravel 11" | `laravel/framework ^13.8` | `docs/02:14` vs `composer.json:12` |
| X2 | "JWT Authentication" | Sanctum Personal Access Token | `docs/02:15,64` vs `composer.json:13` |
| X3 | Role "Lãnh đạo" | 4 role: `admin/staff/customer/fleet` | `docs/01_PRD:20` vs `2026_11_12_000001:16` |
| X4 | Bảng `roles`, `rental_requests`, `payments` | Đã xoá | `docs/03:8,14,19` vs `2026_09_06_100002:14-17` |
| X5 | `GET /api/requests/{reference_code}` | `GET /api/requests/public/{reference_code}` | `docs/04:31` vs `routes/api.php:27` |
| X6 | Role `Manager` | Không tồn tại trong enum | `README.md:43` vs `2026_11_12_000001:16` |
| X7 | "Laravel 11" trong harness | `^13.8` | `scripts/harness_check.ps1:39` |
| X8 | ~~9 NSSM service~~ **Đã giải quyết (Phase 6):** script nay 9 (thêm `BXH_Web`) | 8 trong script (bản cũ) | `install_edge_services_nssm.ps1` `$Services` |
| X9 | `39,631` unresolved refs | `39,736` đo trực tiếp | tài liệu vs `.codegraph/codegraph.db` |
