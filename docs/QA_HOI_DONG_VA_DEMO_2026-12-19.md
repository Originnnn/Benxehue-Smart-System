# Q&A HỘI ĐỒNG & KỊCH BẢN DEMO (bản trung thực) — 19/12/2026

**Phạm vi:** tài liệu hỗ trợ bảo vệ ĐATN VKU (Võ Văn Hưng — 22IT126). Không thay thế luận văn.
**Nguồn số liệu:** `docs/AI_SERVICE_EVAL.md` (mốc 2026-12-13), `docs/reports/PROJECT_FACTS.md` (bản cập nhật 22/12/2026 — mốc đo, HEAD và working tree xem đầu facts), `docs/superpowers/plans/2026-12-19-*`, `docs/superpowers/reports/2026-12-19-hardening-delivery.md`, log `logs/p0/`, `logs/p1-backend/`, `logs/p1-edge/`, `logs/p2/`, `logs/final/` (independent review `review.md`, remediation `review-remediation.md`, `backend-after-review-fixes.log`, harness final). **Số test chốt hiện hành: Backend 801 passed / 6.980 assertions; Mobile 151 tests passed; AI 178 tests OK; Edge 148 tests OK (6 bộ); P2 22 test / 335 assertions.**
**Trạng thái bằng chứng:** đồ án là **nguyên mẫu nghiên cứu** — đã kiểm thử phần mềm và thực nghiệm phòng thí nghiệm; **chưa lắp đặt thực địa, chưa nghiệm thu vận hành tại bến xe**. Không tuyên bố đạt ≥98% đọc đúng, 1.000 lượt/bến, 99.9% sẵn sàng hay 100% chính xác.

**Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra); chưa cần hỗ trợ bến khác/đa bến trong đợt này — P3 chỉ là thiết kế tương lai.

---

## PHẦN A — 7 CÂU HỎI HỘI ĐỒNG DỰ KIẾN & CÂU TRẢ LỜI NGẮN

> Nguyên tắc trả lời: nói rõ **đã làm được gì / chưa làm gì / bằng chứng ở đâu / giới hạn**. Không nói “đã nghiệm thu thực địa”, “đạt 98%”, “100%”, “sẵn sàng thương mại”.

### Q1. Hệ thống đã được nghiệm thu thực địa chưa? Có đủ 4 làn/2 bến và radar chống hạ cần chưa?
**Trả lời ngắn:** Chưa. Đồ án đang ở giai đoạn nguyên mẫu nghiên cứu: đã kiểm thử phần mềm và thực nghiệm phòng thí nghiệm; chưa lắp đặt thực địa, chưa nghiệm thu vận hành. Hiện chỉ có **1 bến – Bến xe phía Nam, Bến xe Huế – với 1 cặp làn** (`CAM_IN_01`, `CAM_OUT_01`); **chưa có 4 làn/2 bến**, chưa có `site_id`. **Chưa có radar chống hạ cần**, vòng từ/photocell, nút dừng khẩn hay đèn tín hiệu; camera không được dùng làm cảm biến an toàn và auto-close mặc định tắt. Vì vậy hệ thống **chưa đạt tiêu chí an toàn của doanh nghiệp**.
**Bằng chứng / nói thêm:** `docs/superpowers/plans/archive/2026-12-19-p3-multisite-safety-design.md` (thiết kế mục tiêu, `TARGET ONLY – NOT IMPLEMENTED`); `docs/superpowers/specs/2026-12-19-hardening-program-design.md` mục 3 (ngoài phạm vi); `docs/LUAN_VAN_CHUONG_3_...md` mục 3.6–3.7. Hướng phát triển: P3 lập thiết kế đa bến + safety interlock, chưa sửa schema/chưa chạm phần cứng.

### Q2. Vì sao luận văn có số 99.4%/≥98%? Holdout 93.5% nghĩa là gì?
**Trả lời ngắn:** 99.4% (chính xác hơn: mAP@0.5 99.43%) là **val trong train-run của mô hình nền YOLOv8n (20 epochs, 514 ảnh)** — cùng phân phối dữ liệu train, dùng để chọn mô hình nên **không phải bằng chứng tổng quát hóa**. Mô hình production hiện hành (`v3_nightboost/seed_42`, ONNX `best_hue_gate.onnx`) được đánh giá trên **holdout đêm độc lập 47 ảnh/17 xe**: **mAP@0.5 93.50%, recall 93.62%, precision 100%**; **trung bình 3 seed: mAP@0.5 87.80% ± 6.65**. Vì vậy luận văn **không tuyên bố đạt ≥98% ngoài thực địa**; **chưa chạy 1.000 lượt/bến** (chưa có 200 lượt thực địa), **chưa có tập mưa có nhãn**.
**Bằng chứng / nói thêm:** `docs/AI_SERVICE_EVAL.md` mục 4.1–4.3 và mục 5 (holdout chỉ có 17 nhóm xe, 12 nhóm biển không đọc được, chỉ 5 nhóm biển đọc được; biển ứng viên `79H16385`/`75C10289` chưa xác nhận). Nếu Hội đồng hỏi “vậy đạt 98% chưa?”: trả lời thẳng **chưa đạt tiêu chí doanh nghiệp**, đang có kế hoạch đo thực địa (`FIELD_ACCEPTANCE_PROTOCOL.md`).

### Q3. HikCentral và thiết bị thương mại (DS-TCG406-E, BX-C13A, DS-TMG035…) có được tích hợp không?
**Trả lời ngắn:** Chưa. Hệ thống hiện dùng **camera IP Imou qua RTSP + edge Python**; **chưa tích hợp HikCentral** hay thiết bị thương mại nào. Kiến trúc thu nhận RTSP được module hóa nên có thể cấu hình thiết bị khác, nhưng chưa kiểm chứng với HikCentral. HikCentral là **hướng phát triển theo thuyết minh doanh nghiệp**, nằm ngoài phạm vi đã làm.
**Bằng chứng / nói thêm:** `docs/LUAN_VAN_CHUONG_3_...md` mục 3.7; `docs/superpowers/specs/2026-12-19-hardening-program-design.md` mục 3 (ngoài phạm vi). Không nói “tương thích HikCentral”.

### Q4. Hợp đồng vận tải định kỳ đã được tự động hóa chưa? Khác gì hợp đồng thuê kiosk?
**Trả lời ngắn:** **P2 đã triển khai** miền mới `transport_contracts` (hợp đồng – xe thuộc hợp đồng – kỳ thanh toán – công nợ), tách khỏi `contracts` (hợp đồng thuê kiosk). Coverage/biểu giá xét theo **ngày xe ra** (`exit_time`/`event_time`), không theo ngày xử lý. Khi kỳ `paid` và ngày ra nằm trong kỳ → `contract_covered` (không thu theo lượt, không tạo VietQR/không trừ ví); chưa thanh toán/không có hợp đồng/ambiguous → `contract_manual` (chờ trực ban); `per_trip` luôn chờ trực ban. Kết quả: 4 bảng, snapshot 2 cột trên `vehicle_entries_exits`, `TransportContractService`, 11 route API `/api/v1/admin/transport-contracts`, **22 test / 335 assertions**, full backend 801 passed. **IPN ngân hàng cho phiên hợp đồng** (`contract_manual`/`contract_covered`/`error`/`exempted`): dù nội dung có `S<id>` hay **chỉ có biển số**, hệ thống tìm thấy phiên → **409 `contract_requires_manual_review`**; khi chỉ có biển số, ghi `GatePaymentException` `overpayment` (expected 0) để đối soát; **không auto-credit / không mở barie**; hoàn tiền vẫn thủ công. **Giới hạn: API-only, chưa có UI Blade quản trị; dữ liệu hợp đồng mẫu là mô phỏng, chưa có hợp đồng thật; thanh toán kỳ thủ công; chưa thực địa; không tự động thu tiền ngân hàng cho hợp đồng định kỳ.**
**Bằng chứng / nói thêm:** `docs/superpowers/plans/archive/2026-12-19-p2-transport-contract-billing.md`, spec `docs/superpowers/specs/2026-12-19-p2-transport-contract-billing-design.md`, báo cáo `logs/p2/REPORT.md`; test `kiosk_rental/tests/Feature/TransportContract/` (`TransportContractSchemaTest`, `TransportContractServiceTest`, `TransportContractIntegrationTest`, `TransportContractAdminApiTest`); log `logs/p2/15-transport-after-review-fixes.log` (22 passed / 335 assertions), `logs/final/backend-after-review-fixes.log` (log lịch sử 19/12); số chốt hiện hành theo `docs/reports/PROJECT_FACTS.md`: Backend 801 passed / 6.980 assertions; Archify `docs/architecture/p2-transport-contract-*.html`.

### Q5. Mất mạng/offline thì hệ thống xử lý thế nào? ANPR có tự quyết định mở cổng không?
**Trả lời ngắn:** **ANPR không tự quyết định**: fusion engine phân loại `verified` / `mismatch` / `camera_only`; `mismatch` giữ barie đóng và chờ trực ban. Với phiên `mismatch` ở làn ra (P0): **không tự sinh VietQR**, webhook trả **409**, trực ban đối chiếu tay (**manual review**) rồi `confirm` mới xử lý. **Offline:** edge tra whitelist snapshot cục bộ; snapshot được thay thế toàn bộ mỗi lần sync và có **TTL 24 giờ** (`OFFLINE_WHITELIST_MAX_AGE_SEC=86400`); snapshot quá hạn → **fail-closed `DENY_STALE_WHITELIST`**, không ghi buffer mở cổng. Với làn ra, mặc định bridge **không cho mở offline** (`RFID_OFFLINE_ALLOW_EXIT` mặc định tắt) → **làn ra giữ đóng**, chờ có mạng/trực ban. Chưa diễn tập mất mạng thực địa; đây là kiểm thử phần mềm.
**Bằng chứng / nói thêm:** `scripts/edge_offline_resolver.py`; `ai_service/test_alpr.py` (`test_update_whitelist_from_server_replaces_old_snapshot`, `test_offline_whitelist_denies_when_snapshot_is_stale`, `test_rfid_bridge_single_hardware_owner_and_offline_exit_hold`); `kiosk_rental/tests/Feature/ServiceFeeStateConsistencyTest.php` (mismatch → HOLD); `OfflineGateResilienceTest.php`. Luật nghiệp vụ: D3–D4 trong spec hardening.

### Q6. Chống thu trùng và trả thừa thế nào? Có tự hoàn tiền không?
**Trả lời ngắn:** Webhook dùng idempotency theo `transaction_id`/`reference_code` và khóa bi quan; cùng một giao dịch gửi lặp không cộng tiền hai lần. P1 bổ sung bảng `gate_payment_exceptions`: **trả thừa** (amount > expected) vẫn đánh dấu phiên `paid` nhưng ghi exception `overpayment` (không tự hoàn); **thu trùng** với `transaction_id` khác trên phiên đã paid → ghi exception `duplicate_payment`, **không đổi trạng thái/không mở barie lần nữa**; replay cùng `transaction_id` không tạo exception trùng. Với phiên hợp đồng, IPN có hoặc **không `S<id>`** đều trả **409**; nếu chỉ có biển số → ghi exception `overpayment` (expected 0) để đối soát, không auto-credit. Admin xem danh sách, xử lý `resolved`/`dismissed` kèm ghi chú + audit; **chưa có tự động hoàn tiền** — xử lý thủ công. Chưa đối soát thực địa với ngân hàng.
**Bằng chứng / nói thêm:** `kiosk_rental/tests/Feature/GatePaymentExceptionTest.php`; `TransportContractIntegrationTest.php` (plate-only IPN → 409 + exception expected 0); `BankingWebhookTest.php`, `VietQrPaymentTest.php`; migration `2026_12_20_000001_create_gate_payment_exceptions_table.php`; D5 trong spec hardening.

### Q7. P0–P3 là gì? Đã làm đến đâu, có phải phạm vi luận văn không?
**Trả lời ngắn:** P0–P3 là **chương trình gia cố 19/12/2026** theo định hướng doanh nghiệp, không phải toàn bộ phạm vi luận văn:
- **P0 — nhất quán phí–trạng thái cổng:** admin override dùng `ServiceFeeCalculator` + ghi snapshot; `contract_manual`/`error` trả 422, không chuyển paid/không mở; `GateDeductionService` từ chối `SERVICE_FEE_MANUAL_REVIEW`; phiên `mismatch` → manual review. **Đã có mã + test phần mềm** (`ServiceFeeStateConsistencyTest`), chưa thực địa.
- **P1 — offline/payment exceptions:** whitelist snapshot + TTL; `gate_payment_exceptions`; CLI đối soát dead-letter **không auto replay**. **Đã có mã + test phần mềm**, chưa thực địa.
- **P2 — hợp đồng vận tải định kỳ:** **đã triển khai phần mềm API-only** — 4 bảng, `TransportContractService`, 11 route API, coverage theo ngày xe ra, IPN contract (có/không `S<id>`) → 409 + exception `overpayment` expected 0, **22 test / 335 assertions** (full backend 801 passed); **chưa có UI Blade, dữ liệu mẫu mô phỏng, chưa có hợp đồng thật, chưa thực địa, hoàn tiền thủ công**.
- **P3 — đa làn/đa bến & an toàn phần cứng:** **chỉ thiết kế (design-only, TARGET ONLY)**; tài liệu `docs/architecture/p3-*`, `docs/ADR/ADR-2026-12-19-multisite-safety.md`; không sửa schema, không chạm phần cứng.
**Review độc lập:** final-reviewer (read-only, ~18:05) phát hiện **01 Critical (C-1: coverage/biểu giá theo ngày xử lý) + 03 Important (I-1: confirm 422 còn side effect + mismatch covered; I-2: mất snapshot khi sửa biển; I-3: IPN thiếu `S<id>` trả 404)**; Lead đã sửa + thêm 4 test P2 + plate-only IPN → P2 **18 → 22 test** (full backend tại thời điểm đó tăng tương ứng; số chốt hiện hành: 801 passed / 6.980 assertions); xem mục 3A của `docs/superpowers/reports/2026-12-19-hardening-delivery.md`, `logs/final/review.md`.
**Câu chốt:** thuyết minh doanh nghiệp là **hướng đi/tiêu chuẩn nghiệm thu tương lai**; đồ án **chưa tuyên bố đạt**, đây là khoảng cách và lộ trình. Số test chốt hiện hành (`docs/reports/PROJECT_FACTS.md`, bản 22/12/2026): Backend **801 passed / 6.980 assertions**, Mobile **151 tests passed**, AI **178 tests OK**, Edge **148 tests OK (6 bộ)**. Chi tiết: `docs/superpowers/reports/2026-12-19-hardening-delivery.md`; bảng đối chiếu đầy đủ: luận văn mục 3.7 (Bảng 3.13).
**Bằng chứng / nói thêm:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md`; `docs/superpowers/plans/2026-12-19-p0..p3*.md`; log `logs/p0/P0_REPORT.md`, `logs/p1-backend/REPORT.md`, `logs/p1-edge/SUMMARY.md`, `logs/p2/REPORT.md`.

---

## PHẦN B — KỊCH BẢN DEMO (mô phỏng, không cần mạng Internet/hardware)

> **Nguyên tắc vàng:** mọi bước dưới đây là **mô phỏng** trên phần mềm với dữ liệu test hoặc bộ giả lập. **Không** nói “camera thật đã đọc”, “barie thật đã mở”, “đã nghiệm thu thực địa”. Khi trình bày, nói rõ: *“Đây là kịch bản mô phỏng trên phần mềm; phần cứng thực địa chưa lắp đặt.”*
> **Không cần mạng Internet, không cần camera/đầu đọc/relay thật.** Có thể chạy hoàn toàn local (SQLite/test) hoặc bằng bộ giả lập trên Gate Monitor.

### B.0. Chuẩn bị (5 phút trước khi vào)
1. **Phương án A — chỉ chạy test (an toàn nhất, không cần web/relay):** mở terminal tại thư mục gốc; chuẩn bị sẵn 3 lệnh (chạy trước để chắc chắn xanh, lưu log):
   - `cd kiosk_rental; php artisan test --filter="ServiceFeeStateConsistencyTest|GatePaymentExceptionTest|ServiceFeeCalculatorTest|GateMonitorTest"`
   - `cd ai_service; python -m unittest test_alpr -q`
   - `python -m unittest scripts.test_review_alpr_dead_letters -q` (13 test — log `logs/p1-edge/task2-green.log`)
2. **Phương án B — Gate Monitor giả lập (nếu máy chiếu được web local):** chạy local, `APP_ENV=local` để `GATE_SIMULATION_ENABLED` mặc định bật (hoặc đặt `GATE_SIMULATION_ENABLED=true`); đăng nhập admin; mở `/admin/gate-monitor`. Không cần bật relay thật — nếu relay không chạy, chỉ trình bày trạng thái/phiên và nói phần “mở barie” là mô phỏng.
3. **Dữ liệu mô phỏng:** `futa_verified`, `mismatch_alert`, `guest_camera_only`, `futa_exit_vetc` / `guest_exit_vietqr` (bộ giả lập `GateSimulationService`); dữ liệu test trong `kiosk_rental/tests` và `ai_service/test_alpr.py`.
4. **Không** bật auto-close, không đổi `enabled_gate_types`, không gọi ngân hàng/relay thật.

### B.1. Luồng demo chính (8–10 phút) — “event camera → fusion → phiên”

| Bước | Thao tác (mô phỏng) | Kết quả kỳ vọng | Điều phải nói |
|---|---|---|---|
| **1. Event camera → fusion → phiên (xe hợp lệ)** | Gate Monitor → chạy kịch bản **“Xe FUTA vào bến (khớp RFID & Camera)”** (`futa_verified`) — hoặc test `GateMonitorTest` / `CameraEventApiTest`. | Sự kiện RFID + camera được ghi nhận; fusion ra `VERIFIED`; **phiên vào** (`vehicle_entries_exits`, `exit_time=NULL`, `payment_status=pending`) được tạo; barie **mô phỏng** mở. | “Camera/RFID ở đây là dữ liệu mô phỏng; phần cứng thực địa chưa lắp.” |
| **2. Mismatch → HOLD (không tự mở)** | Chạy kịch bản **“Cảnh báo tráo thẻ (lệch RFID vs biển số)”** (`mismatch_alert`): thẻ FUTA `75B01234` nhưng camera đọc `43A56789`. | Fusion `MISMATCH`; barie **giữ đóng**, không tự mở; cảnh báo cho trực ban. | “ANPR không tự quyết định; mismatch là HOLD, trực ban đối chiếu.” |
| **3. Mismatch phiên ra → manual review** | Nếu có thời gian: chạy test `ServiceFeeStateConsistencyTest`: `test_no_entry_mismatch_session_hides_vietqr_until_manual_review`, `test_vietqr_webhook_rejects_mismatch_session_and_does_not_open_out_barrier`, `test_staff_confirm_payment_resolves_mismatch_session_after_review`. | Phiên không có lượt vào: **không sinh VietQR**; webhook bị từ chối **409**, không mở barie; trực ban `confirm` sau đối chiếu mới xử lý. | “P0 đã chốt miệng lỗ này bằng test phần mềm.” |
| **4. VETC → mở làn ra** | Chạy kịch bản **“Xe FUTA ra bến — trừ ví VETC”** (`futa_exit_vetc`): xe `75B01234` ra, ví `VETC_FUTA_01` đủ điều kiện. | Phiên ra được tính phí theo biểu giá 19/12 đang hiệu lực; trừ ví Fleet Wallet; `payment_status=paid`; barie **mô phỏng** mở. | “Đây là mô phỏng luồng ví VETC; chưa có giao dịch thật tại bến.” |
| **5. VietQR → chờ thanh toán rồi mới mở** | Chạy kịch bản **“Xe vãng lai ra bến — VietQR”** (`guest_exit_vietqr`): xe `75A12345` ra, chưa thanh toán. | Hệ thống hiển thị mã VietQR; **barie vẫn đóng** vì `payment_status=pending`. Sau khi có xác nhận thanh toán (giả lập chuyển khoản/webhook hoặc test `VietQrPaymentTest`/`BankingWebhookTest`) → `paid`, mở làn ra (mô phỏng). | “Thanh toán xong mới mở; chưa gọi ngân hàng thật, không có giao dịch thật.” |
| **6. Offline → làn ra giữ đóng** | Chạy `python -m unittest test_alpr -q` với các test whitelist/TTL; hoặc test bridge `test_rfid_bridge_single_hardware_owner_and_offline_exit_hold`: offline + làn ra, mặc định `RFID_OFFLINE_ALLOW_EXIT` tắt, snapshot quá hạn → `DENY_STALE_WHITELIST`. | **Không mở barie làn ra** khi offline; whitelist quá hạn bị từ chối (fail-closed); sự kiện không ghi buffer mở cổng. | “Đây là kiểm thử phần mềm; chưa diễn tập mất mạng thực địa. Làn vào có thể cho xe trong whitelist còn hạn vào bãi; làn ra mặc định giữ đóng.” |

### B.2. Phương án dự phòng khi không có mạng/không có hardware/không chiếu được web
- **Chỉ dùng terminal + test:** trình diễn đúng 4 điểm trên bằng output test (PASS) và log/ảnh chụp có sẵn:
  1. `futa_verified` → test `GateMonitorTest` / `CameraEventApiTest` (fusion + phiên).
  2. `mismatch_alert` → test mismatch HOLD (`ServiceFeeStateConsistencyTest`).
  3. `futa_exit_vetc` / `guest_exit_vietqr` → test `ServiceFeeCalculatorTest`, `ServiceFeeGateIntegrationTest`, `VietQrPaymentTest`, `BankingWebhookTest`.
  4. offline → `ai_service/test_alpr.py` (whitelist TTL, bridge offline-exit-hold).
- **Nếu không chạy được test lúc bảo vệ:** dùng log đã lưu trong `logs/report/` + ảnh chụp màn hình (không nói là chạy trực tiếp). Ghi rõ “log chạy ngày …”.
- **Nếu không có web:** KHÔNG cố mở Gate Monitor; chuyển thẳng Phương án A. Chỉ trình bày số đã chốt trong `PROJECT_FACTS.md` (801/151/178/148 — Backend/Mobile/AI/Edge) — không dùng số cũ 287/54/24.

### B.3. Giới hạn phải nói rõ (cuối phần demo)
- **Chưa thực địa:** chưa lắp camera/đầu đọc/relay tại cổng; mọi “mở barie” trong demo là **mô phỏng**.
- **Chưa có cảm biến an toàn:** radar chống hạ cần, vòng từ/photocell, nút dừng khẩn, đèn tín hiệu; camera không phải cảm biến an toàn; auto-close mặc định tắt.
- **Chưa đủ bằng chứng AI:** holdout đêm 47 ảnh/17 xe; mAP@0.5 93.50%, recall 93.62%; 3-seed 87.80% ± 6.65; chưa có tập mưa; chưa đạt ≥98% ngoài thực địa; chưa chạy 1.000 lượt/bến.
- **Chưa có:** 4 làn/2 bến, HikCentral/thiết bị thương mại, hợp đồng vận tải thực địa (P2 đã có phần mềm API-only, 22 test, dữ liệu mẫu mô phỏng, chưa có UI Blade), POS/hoàn tiền tự động.
- **Thuật ngữ thống nhất khi nói:** “phí dịch vụ xe ra vào bến (đã gồm VAT)”, “phiên ra vào”, `service_fee_status`, `mismatch`, `manual review`.

### B.4. Những câu KHÔNG được nói khi demo
- “Hệ thống đã chạy thực tế tại bến / đã nghiệm thu thực địa / sẵn sàng chuyển giao thương mại.”
- “Đạt 98–99.9% / chính xác 100% / 1.000 lượt/bến / 4 làn / có radar.”
- “Tích hợp HikCentral” hoặc “hợp đồng vận tải đã tự động thu tiền”.
- “100% test Passed”, số test cũ (287/54/24), “120Hz”; chỉ dùng số chốt 801/151/178/148 (Backend/Mobile/AI/Edge) kèm mốc đo và HEAD ghi trong `docs/reports/PROJECT_FACTS.md`.

---

## PHẦN C — CHECKLIST TRƯỚC BẢO VỆ
- [x] Chạy bộ test cuối + lưu log (Lead, 2026-12-19 18:03:27; facts + log `logs/final/backend-after-review-fixes.log`, `logs/p1-edge/ai-full-green.log`, `logs/p1-edge/task2-green.log`). Không chạy lại test trong lúc sửa tài liệu (chỉ sửa docs).
- [x] Điền số cuối vào KICH_BAN, luận văn, báo cáo tổng hợp từ `docs/reports/PROJECT_FACTS.md`: Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148.
- [x] Kiểm tra chéo luận văn – slide – báo cáo facts: đã sửa slide PPTX; không còn “99.9% đã đạt”, “100%”, “đã thực địa”.
- [ ] Chuẩn bị bản in + file backup: **chưa thực hiện (việc chủ dự án)**; link tài liệu tham chiếu đã kiểm tra; demo Phương án A/B đã có kịch bản.
- [x] Xác nhận câu chốt trong tài liệu: **“thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.”**

---

*Tài liệu này đã cập nhật Giai đoạn 2 (19/12/2026) và đồng bộ số liệu Phase 3 (22/12/2026): số liệu chốt theo `docs/reports/PROJECT_FACTS.md` (bản 22/12/2026 — xem mốc đo/HEAD/working tree ở đầu facts). Không sửa tay `docs/reports/PROJECT_FACTS.md`.*
