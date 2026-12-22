# Yêu cầu Phase 2 — An toàn cổng, offline & AI (G2)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 2 (P2-0.1 → P2-0.11) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) C-05→C-14 + Important 3.2/3.3 · [Phase 1 delivery](2026-12-22-phase1-delivery.md).
> **Baseline:** root `caed755`, submodule `kiosk_rental@ba19535`; backend 764 passed; AI 150 tests; Edge 69 tests; working tree sạch.
> **Vai trò:** Tech Lead + góc nhìn Edge IoT/Relay Safety + ALPR Vision + Backend Gate + QA.
> **Trạng thái:** APPROVED để thực thi Phase 2 (yêu cầu trực tiếp: hoàn thành Phase 2).
> **Kết quả 2026-12-22:** **G2 ĐẠT (có residual)** — AI 178 OK, Edge 148 OK, backend 801/6968, harness All 5/5 PASS. Xem [delivery Phase 2](../reports/2026-12-22-phase2-delivery.md).

## 0. Vì sao Phase 2 là blocker an toàn

G0/G1 đã khoá baseline và đường tiền. Phase 2 xử lý các đường **mở barie sai / kẹt barie / mất sự kiện**:
relay ON không có OFF bảo đảm (kẹt barie), offline sync báo thành công rồi bỏ mất event, offline mở lặp
vô hạn, preflight báo ĐẠT giả, consensus 2 phiếu yếu (0.40) đã chốt biển, frame cũ/trùng vẫn tăng phiếu,
event 120–300s vẫn mở barie, HMAC bị vô hiệu bởi static key + replay, tailgater cùng class bị bỏ sót,
xe tiến–rồi–lùi vẫn mở. Gate G2 yêu cầu **bằng chứng test đỏ→xanh** cho từng nhóm.

## 1. Phạm vi

**Trong phạm vi:** P2-0.1 → P2-0.11. Chạm `scripts/`, `ai_service/`, `kiosk_rental/` (chỉ phần gate/camera/auth), test tương ứng.
**Ngoài phạm vi:** Phase 3–7 (dataset/claim/docs diện rộng, UI, deploy CI nâng cao, thực địa).
Không bật lại cờ nguy hiểm: `GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_ALLOW_AUTODETECT=0`, `RELAY_ALLOW_UNAUTHENTICATED=0`, `RELAY_ALLOWED_GATE_TYPES=out`, `ALPR_ALLOW_MOCK=0`.

## 2. Phân tích lỗ hổng hiện trạng (xác minh từ code baseline)

| ID | Lỗ hổng (baseline) | Nguyên nhân gốc | Hướng sửa |
|---|---|---|---|
| C-05 | `http_relay_server.execute_serial_relay` ghi ON → sleep → OFF không `try/finally`; lỗi giữa chừng/tiến trình chết → công tắc còn ON; `rfid_hardware_bridge` pulse tương tự; không có cờ energized. | Thiếu finally + trạng thái năng lượng + OFF khi shutdown. | `try/finally` + retry OFF + cờ `energized` + safe-deenergize lúc start/stop + test fake serial. |
| C-06 | `edge_offline_resolver.sync_pending_events` nhận HTTP 200 là mark `synced=1` cho **toàn bộ** row_ids, dù `data.errors` còn; backend luôn 200. | Không đối chiếu `synced ∪ skipped`; không backoff; status code luôn 200. | Chỉ mark uuid trong `data.synced ∪ data.skipped`; row lỗi giữ + retry_count/next_retry_at; backend 207/500 khi còn error; test batch partial. |
| C-07 | `resolve_offline` mỗi lần sinh UUID mới & OPEN_BARRIER lặp vô hạn; không nhận RSSI; fallback theo plate khi epc không khớp; offline `rssi=null` vẫn qua. | Thiếu one-shot theo EPC/phiên, min interval, ngưỡng RSSI, khớp EPC exact. | One-shot state + min interval; truyền RSSI + ngưỡng; chỉ nhận EPC khớp; test bấm lặp 2 lần → 1 lệnh mở. |
| C-08 | `edge_preflight_check` dùng `load_bridge_config()` từ env `.env` (RFID_GATE_TYPE=in) bất kể `--gate`; không kiểm hardware allowed types/`/health`; `check_tags` rỗng vẫn PASS; `check_reader_code` có thể PASS khi API không trả readers. | Config không theo profile làn; check dễ dãi. | Profile in/out; kiểm allowed types + relay /health; fail thiếu tags/readers; kiểm URL listen; test mock `--gate out` không kiểm reader in. |
| C-09 | `get_consensus_plate` chỉ cần `count >= min_votes` (2), không sàn avg_conf/weighted; phiếu không gắn frame identity → cùng 1 frame lặp lại đủ 2 phiếu; `high_conf_fast_trigger` chết. | Thiếu sàn tin cậy + dedup frame. | Floor avg_conf (0.78) + weighted floor; frame_key dedup; dùng hoặc xoá `high_conf_fast_trigger`; test 2 phiếu 0.41/0.42 cùng frame → không emit. |
| C-10 | `/snapshot` không `frame_ts`/ETag; camera offline trả ảnh status 200; pipeline HTTP snapshot không biết frame trùng/già; không thấy xe = làn trống → clear_confirmed. | Thiếu freshness + camera health; lane state tính trên frame giả. | Header `X-Frame-Timestamp` + ETag; 503 khi offline; pipeline bỏ frame trùng/già; camera offline không tăng vote/không clear_confirmed. |
| C-11 | `CameraEventProcessor` không kiểm tuổi event; event 120–300s vẫn auto-open. | Thiếu ngưỡng stale + auto-open guard. | `gate.timing.auto_open_max_event_age_seconds` (default 30); event quá tuổi không gọi `triggerAutoOpen`; test 120s; tách accounting sync. |
| C-12 | Client gửi `X-Gate-Api-Key` cùng HMAC → static fallback vô hiệu HMAC; HMAC ±300s, không nonce; không đọc `GATE_DEVICE_KEYS_JSON` phía client. | Protocol HMAC chưa hoàn chỉnh 3 phía. | HMAC 3 thành phần `ts.nonce.raw_body`, nonce + Cache::add; tolerance ≤30s; per-device key; tắt static fallback ở production; client không gửi static key; test replay 401. |
| C-13 | `_is_departing_exit_remnant` trả True chỉ vì cùng class trong 8s → tailgater cùng class bị bỏ sót. | Tiêu chí remnant quá thô (class+time). | Chỉ remnant khi overlap/quỹ đạo với track đã emit; test tailgater cùng class không bị chặn. |
| C-14 | `is_retreating` so `last_anchor_y − first_anchor_y`; xe tiến 400→600→520 vẫn advancing. | Mốc so sai (first thay vì max trong cửa sổ). | So với `max_anchor_y`/cửa sổ trượt; test advance-then-reverse bị chặn. |
| I-10 | `GateMonitorService` hiển thị `open_auto` dù hardware không ack (nhất là làn in bị tắt relay); `dispatchHardware` coi mọi driver khác `http_relay` là `ack=true` (kể cả typo); ROI thiếu config → fail-open; ALPR 4xx direct chỉ log, không dead-letter/event_id; camera↔gate_type không ràng buộc. | Thiếu ràng buộc trạng thái + validate driver + fail-fast + DLQ + binding. | Chỉ `cache`/`http_relay` hợp lệ (typo → ack=false); `open_auto` chỉ khi ack thật còn hiệu lực; ROI thiếu → raise; 4xx → dead-letter + event_id; kiểm GateCamera gate_type; test. |

## 3. Yêu cầu chức năng (FR)

### FR-P2-01 — Relay ON phải có OFF bảo đảm (C-05)
- **FR-01.1:** `execute_serial_relay(action='open')`: sau khi bật ON, mọi đường (sleep lỗi, ghi OFF lỗi, exception) đều phải thử ghi OFF (retry tối thiểu 2–3 lần), rồi mới trả kết quả; không để tiếp điểm ON.
- **FR-01.2:** Cờ `energized` (per-port/channel) bật sau khi ghi ON thành công, tắt sau khi OFF thành công; expose trong `/health`. Nếu OFF thất bại → `energized=true`, log CRITICAL, trả `ack=false`/detail; lần sau/lúc shutdown vẫn thử OFF (`safe_deenergize_all`).
- **FR-01.3:** Khi service start & khi stop (SIGINT/SIGTERM/finally trong `main`) gửi OFF an toàn tới các kênh đang energized; không crash nếu serial không có.
- **FR-01.4:** `rfid_hardware_bridge.trigger_barrier_relay` (direct fallback) và `scripts/test_relay.py` (nếu có) cùng dùng `try/finally` OFF; `RELAY_DRY_RUN=1` vẫn pass.
- **FR-01.5:** Test fake serial: `write` raise khi ON, khi OFF, `sleep` raise; assert OFF được gọi sau lỗi, kết quả `ack=false` và `energized` phản ánh đúng; test behavioral (gọi controller thực via fake serial/executor).

### FR-P2-02 — Offline sync trung thực (C-06)
- **FR-02.1:** `EdgeOfflineResolver.sync_pending_events` chỉ `UPDATE synced=1` cho các `event_uuid` nằm trong `data.synced` ∪ `data.skipped`. Row khác giữ `synced=0`.
- **FR-02.2:** Row lỗi tăng `retry_count`, đặt `next_retry_at` (backoff tăng dần, ví dụ 30s→60s→120s→300s cap), không gửi lại trước mốc; whitelist/backoff env có thể cấu hình. Thêm cột nếu chưa có (ALTER an toàn/idempotent).
- **FR-02.3:** Backend `GateOfflineSyncController::syncEvents`: trả **207** khi có `errors` (đồng thời `synced`/`skipped` hợp lệ), **500** nếu toàn bộ lỗi/exception; **200** chỉ khi không còn error. Response giữ `data.synced`, `data.skipped`, `data.errors`.
- **FR-02.4:** Client chỉ coi là thành công một phần (vẫn tiếp tục các row sau) khi nhận 207/200; 4xx/5xx → giữ row, backoff. Không `except` rồi giả thành công.
- **FR-02.5:** Test: mock 207 partial (1 synced, 1 skipped, 1 error) → đúng 2 row synced=1, row lỗi còn; SUM(synced) khớp; retry sau backoff; backend test 207/200/500.

### FR-P2-03 — Offline one-shot + RSSI (C-07)
- **FR-03.1:** Mỗi EPC (và/hoặc phiên) chỉ được `OPEN_BARRIER` offline **1 lần** trong `OFFLINE_OPEN_MIN_INTERVAL_SEC` (mặc định 30s). Lần lặp lại trả `DENY` (decision `DENY_DUPLICATE_OPEN`) và **không** thêm `buffered_events` mới, không mở barie.
- **FR-03.2:** `resolve_offline(..., rssi=None)` nhận RSSI; ngưỡng `OFFLINE_RSSI_MIN_DBM` (mặc định −80 dBm). `rssi is None` hoặc `< ngưỡng` → `DENY_WEAK_RSSI` (không mở, không buffer). Bridge truyền `ev.rssi` vào.
- **FR-03.3:** Khi có `epc_code`: chỉ chấp nhận match EPC chính xác (không fallback sang plate). Không có epc mới xét plate (tương thích cũ).
- **FR-03.4:** State one-shot lưu bền (SQLite table `offline_open_log(epc_code PK, last_opened_at, ...)`) để restart vẫn không mở lặp; hoặc cập nhật bảng `cached_whitelist` (thêm cột).
- **FR-03.5:** Test: bấm lặp 2 lần → chỉ 1 OPEN_BARRIER/1 buffered_event; RSSI yếu/None → DENY; EPC không khớp → DENY; bridge truyền RSSI.

### FR-P2-04 — Preflight trung thực (C-08)
- **FR-04.1:** `--gate in|out` chọn đúng profile: `gate_type`, `reader_code`, TCP host/port theo làn. Cho phép env override `RFID_IN_*`/`RFID_OUT_*`; default in=`RFID_IN_01` / `192.168.1.116`, out=`RFID_OUT_01` / `192.168.1.191`; không dùng lẫn reader-code của làn kia.
- **FR-04.2:** Kiểm tra `GATE_BARRIER_HARDWARE_GATE_TYPES` + `RELAY_ALLOWED_GATE_TYPES`/relay `/health.allowed_gate_types` có chứa gate_type; `/health` gọi thật; thiếu/không khớp → FAIL.
- **FR-04.3:** `check_tags`: thiếu/không có `rfid_tags`/`tags` → **FAIL** (không PASS kèm ghi chú). `check_reader_code`: API không trả `readers`/`gate_readers` → **FAIL**. `check_reader`: kết nối TCP đúng host/port của làn.
- **FR-04.4:** Kiểm tra URL backend (scheme/host/port) thực sự listen (socket reachable; HTTPS 443 mặc định); lỗi → FAIL kèm fix.
- **FR-04.5:** Có hàm tách `build_gate_profile(gate_type)` + `run(gate_type, skip_reader)` để test; test mock HTTP/socket xác nhận `--gate out` **không** kiểm reader in (`RFID_IN_01` / host in), `--gate in` không kiểm out.

### FR-P2-05 — Consensus có sàn tin cậy + chống frame trùng (C-09)
- **FR-05.1:** `get_consensus_plate(...)` chỉ chấp nhận candidate khi `avg_conf >= min_avg_conf` (mặc định 0.78; cấu hình qua tham số) và `weighted_score >= min_weighted_score` (e.g. `min_votes * 0.78` hoặc tương đương) — không còn 2 phiếu 0.41/0.42.
- **FR-05.2:** Mỗi phiếu gắn `frame_key` (hash frame hoặc frame_ts+hash); cùng frame lặp lại **không** được tính 2 phiếu. `add_plate_vote(..., frame_key=...)`; `get_consensus_plate` loại trùng frame trước khi đếm. Pipeline truyền frame key (hash nội dung frame hoặc timestamp).
- **FR-05.3:** `high_conf_fast_trigger`: hoặc dùng đúng (1 phiếu conf ≥ ngưỡng + frame hợp lệ + trong trigger zone → cho phép emit fast, có test), hoặc xoá khỏi config/model (không để config chết). Ghi quyết định.
- **FR-05.4:** Test: 2 phiếu 0.41/0.42 cùng frame → không emit; 2 phiếu 0.85 khác frame → emit; cùng frame lặp 2 lần → không emit (cần frame khác); char-consensus giữ floor ≥0.78; hồi quy test cũ cập nhật đúng.

### FR-P2-06 — Frame freshness & camera health (C-10)
- **FR-06.1:** `stream_server` `/snapshot/<code>` trả header `X-Frame-Timestamp` (epoch giây của frame) + `ETag` (hash frame); `/health` thêm `last_frame_ts`/`age_seconds` cho từng camera.
- **FR-06.2:** Camera offline/không healthy → `/snapshot/<code>` trả **503** (JSON/text lỗi), KHÔNG trả ảnh status JPEG 200; `/stream` cũng không phát trạng thái giả.
- **FR-06.3:** Pipeline HTTP snapshot loop: đọc `ETag`/`X-Frame-Timestamp`; bỏ qua frame nếu ETag trùng hoặc timestamp già hơn ngưỡng (ví dụ `ALPR_FRAME_MAX_AGE_SEC`, default 5s) hoặc không có timestamp; truyền `frame_ts` vào `process_frame`. Khi 503/lỗi → không xử lý frame, không cộng vote, không clear_confirmed (camera offline không được coi là làn trống).
- **FR-06.4:** Test: frame lặp (cùng ETag) không tăng vote; frame cũ bị bỏ; 503 → không clear lane state; stream server trả 503 khi reader không alive; headers có mặt.

### FR-P2-07 — Event cũ không được auto-open (C-11)
- **FR-07.1:** Config `gate.timing.auto_open_max_event_age_seconds` (default 30; env `GATE_AUTO_OPEN_MAX_EVENT_AGE_SECONDS`). `CameraEventProcessor::process` tính tuổi `event_time`; quá ngưỡng → **không** gọi `triggerAutoOpen`, trả kết quả `rejected_stale` (HTTP 409/422); không tạo phiên/side-effect mở cổng.
- **FR-07.2:** Offline accounting sync (`OfflineGateSyncService`) là luồng riêng — vẫn ghi nhận phiên/sổ phụ; không auto-open từ event cũ. Ghi chú rõ trong test/report.
- **FR-07.3:** Áp dụng tối thiểu cho camera event; nếu RfidEventProcessor cũng có đường auto-open theo event_time cũ → kiểm tương tự (hoặc ghi rõ lý do ngoài phạm vi).
- **FR-07.4:** Test: event 120s → không triggerAutoOpen (mock/spy); event trong ngưỡng → có; response rõ stale; offline sync accounting test vẫn xử lý bình thường.

### FR-P2-08 — HMAC chống replay thật (C-12)
- **FR-08.1:** Protocol HMAC mới: `X-Gate-Timestamp` (unix giây), `X-Gate-Nonce` (random ≥16 chars/hex), `X-Gate-Signature: sha256=HMAC_SHA256(key, "{ts}.{nonce}.{raw_body}")`; `X-Gate-Device-Code` chọn key theo `GATE_DEVICE_KEYS_JSON[device_code]` fallback shared key. Tolerance ≤ **30s** (config default 30; env mẫu).
- **FR-08.2:** Backend `VerifyGateDevice`: HMAC yêu cầu nonce; nonce replay bị từ chối bằng `Cache::add('gate_nonce:...')`; ts ngoài tolerance → 401. Khi request có header HMAC (signature/timestamp/nonce) → **không** fallback sang static key; HMAC sai → 401.
- **FR-08.3:** Static key fallback chỉ khi `gate.device_auth.allow_static_key` (env `GATE_DEVICE_ALLOW_STATIC_KEY`, default false ở production, true ở local/testing để test cũ chạy). Ở production thiếu config → static bị tắt → 401. `.env.example` ghi rõ.
- **FR-08.4:** Client (ai_service `_build_auth_headers`, edge_offline_resolver `_auth_headers`, bridge dùng resolver) **không gửi `X-Gate-Api-Key` khi HMAC**; sinh nonce mỗi request; đọc `GATE_DEVICE_KEYS_JSON` theo device_code; tolerance ≤30s. Grep client không còn gửi X-Gate-Api-Key khi HMAC.
- **FR-08.5:** Test: HMAC mới hợp lệ 200/201; replay cùng nonce lần 2 → 401; ts cũ >30s → 401; device key riêng ↔ shared; static production bị tắt; client headers không có X-Gate-Api-Key; edge/resolver auth headers nonce khác nhau.

### FR-P2-09 — Chống bám đuôi & đi lùi (C-13/C-14)
- **FR-09.1:** `is_retreating`: dùng `max_anchor_y` trong cửa sổ trượt (hoặc `last_anchor_y` so với `max_anchor_y`) → xe 400→600→520 phải bị coi là retreating; không phá test tiến bình thường.
- **FR-09.2:** `_is_departing_exit_remnant`: bỏ tiêu chí 'cùng class trong 8s'; chỉ coi là remnant khi có **overlap/trajectory** với track đã `emitted_plate` (IoU/overlap/trace gần) — test tailgater cùng class (track mới không overlap) không bị chặn → phát UNVERIFIED/bình thường.
- **FR-09.3:** Test: advance-then-reverse → retreating & `_gate_block_reason` trả 'retreating'; tailgater cùng class → không bị remnant; remnant thật (đuôi xe cắt mép trùng vị trí) vẫn bị chặn; hồi quy test cũ.

### FR-P2-10 — Lỗi an toàn mở rộng
- **FR-10.1:** `GateBarrierService::dispatchHardware`: driver chỉ hợp lệ `cache` hoặc `http_relay`; giá trị khác (typo) → `ack=false` + error rõ, không ack giả.
- **FR-10.2:** `GateMonitorService`: trạng thái `open_auto` chỉ khi có hardware ack thật còn hiệu lực (`barrier_ack:{gate}.ack === true`, `action==='open'`, `ack_at` trong cửa sổ); thiếu/không ack → không hiển thị open_auto (closed/deny tuỳ trường hợp).
- **FR-10.3:** ROI thiếu config → **fail-fast**: `AlprPipeline.__init__` (khi `enable_roi=True`) raise `ValueError`/RuntimeError nếu `zone_config` None/không enabled/invalid; không chạy fail-open. Có test `--no-roi` vẫn chạy được.
- **FR-10.4:** ALPR direct 4xx → ghi dead-letter (`offline_camera_events_dead_letter` hoặc bảng tương đương) kèm reason `http_4xx`, status, payload, event_id; không chỉ log. Event payload thêm `event_id` (uuid); backend chấp nhận `event_id` và dedupe theo đó (tránh trùng sau timeout).
- **FR-10.5:** Ràng buộc camera↔gate_type: backend từ chối (422) khi `GateCamera` tồn tại với `gate_type` khác gate của event/lane-state; `/snapshot`/`/health` khớp camera; test.

### FR-P2-11 — Test hồi quy AI/Edge
- Bổ sung test cho toàn bộ: replay HMAC, partial sync, offline one-shot, preflight, tailgater, retreating, consensus floor/frame, frame freshness, stale event, relay OFF, cache driver typo, ROI fail-fast, dead-letter 4xx, camera↔gate.
- `ai_service/test_alpr.py` full PASS; 5 Edge suite PASS (thêm suite mới vào harness nếu tạo module mới); backend full PASS.

## 4. Ràng buộc & chất lượng

- Tuyệt đối không bật lại cờ nguy hiểm (`GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_ALLOW_AUTODETECT=0`, `RELAY_ALLOW_UNAUTHENTICATED=0`, `RELAY_ALLOWED_GATE_TYPES=out`, `ALPR_ALLOW_MOCK=0`).
- Không dùng mock để qua test; không skip test mới; không hạ chuẩn test cũ trừ khi hành vi cũ sai có chủ đích.
- Mọi thay đổi phải giữ tương thích: `--no-roi`/unit tests hiện hữu không gãy vô cớ; API contract cũ vẫn nhận static key ở testing/local (chỉ tắt ở production).
- Test phải chạy nhanh, không cần hardware thật; dùng fake serial/socket/HTTP client. `RELAY_DRY_RUN=1` cho behavioral test.
- Evidence: logs/checkpoint/p2/ (log đỏ→xanh từng nhóm), full AI/Edge/Backend logs, harness local, grep bằng chứng.
- Không `git commit`/`push` cho tới khi Lead review + full suite; cập nhật master plan + delivery report khi xong.

## 5. Gate G2 — nghiệm thu

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| AI + Edge test xanh | `python -m unittest test_alpr.py` PASS; 5 suite Edge PASS; log + exit code |
| Harness toàn hệ thống | `harness_check.ps1 -Service All` exit 0, 5/5 PASS (Backend, Mobile, AI, Edge, Archify) |
| Relay an toàn | fake serial: OFF được gửi sau lỗi; behavioral test; `RELAY_DRY_RUN=1`; log |
| Offline sync không mất event | test partial response giữ row; SUM(synced) đúng; test replay HMAC 401; log |
| Không còn cửa mở nguy hiểm | grep client không gửi X-Gate-Api-Key khi HMAC; ROI thiếu → raise; default auto-close off |
| Chưa bật lại cờ nguy hiểm | `.env` snapshot: auto-close/autodetect off |
| Không phá Phase 1 | full backend test PASS (764 → nhiều hơn), pint PASS, không skip mới |

## 6. Ma trận truy vết

| Plan item | FR |
|---|---|
| P2-0.1 (C-05) | FR-P2-01 |
| P2-0.2 (C-06) | FR-P2-02 |
| P2-0.3 (C-07) | FR-P2-03 |
| P2-0.4 (C-08) | FR-P2-04 |
| P2-0.5 (C-09) | FR-P2-05 |
| P2-0.6 (C-10) | FR-P2-06 |
| P2-0.7 (C-11) | FR-P2-07 |
| P2-0.8 (C-12) | FR-P2-08 |
| P2-0.9 (C-13/C-14) | FR-P2-09 |
| P2-0.10 | FR-P2-10 |
| P2-0.11 | FR-P2-11 |
