# Báo cáo hoàn thành Phase 2 — An toàn cổng, offline & AI (G2)

**Ngày:** 2026-12-22 · **Người thực hiện:** root agent (Tech Lead) + 6 teammate chuyên trách (relay, offline, preflight, backend gate, AI vision, AI safety).
**Yêu cầu:** [2026-12-22-phase2-gate-offline-ai-requirements.md](../specs/2026-12-22-phase2-gate-offline-ai-requirements.md) · [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 2.
**Baseline vào phase:** root `caed755` (code `371b750`), submodule `kiosk_rental@ba19535` — backend 764 passed; AI 150 tests; Edge 69 tests.
**Kết luận Gate G2:** **ĐẠT (có residual đã ghi rõ)** — AI 178 tests OK; Edge 6 suite 148 tests OK; backend 801 passed / 6968 assertions; harness All exit 0, 5/5 PASS; toàn bộ test hồi quy C-05→C-14 đỏ→xanh.

---

## 1. Tóm tắt điều hành

| Hạng mục | Kết quả |
|---|---|
| P2-0.1 (C-05) Relay ON → OFF bảo đảm | **XONG** — try/finally + retry OFF + cờ `energized` + safe-deenergize start/stop/SIGTERM; bridge direct relay cũng vậy |
| P2-0.2 (C-06) Offline sync trung thực | **XONG** — chỉ mark `data.synced ∪ data.skipped`; retry_count/backoff; backend 207/500 khi còn lỗi |
| P2-0.3 (C-07) Offline one-shot + RSSI | **XONG** — 1 lần/EPC trong 30s (persisted); RSSI ≥ −80; EPC exact; bridge truyền RSSI |
| P2-0.4 (C-08) Preflight trung thực | **XONG** — profile in/out; allowed types + relay /health; fail thiếu tags/readers; URL listen; 38 test |
| P2-0.5 (C-09) Consensus floor + frame dedup | **XONG** — `min_avg_conf=0.78` + weighted floor; frame_key dedupe; `high_conf_fast_trigger` **đã xoá** |
| P2-0.6 (C-10) Frame freshness & camera health | **XONG** — `/snapshot` X-Frame-Timestamp + ETag, 503 offline; pipeline bỏ frame trùng/già; không clear làn khi offline |
| P2-0.7 (C-11) Event cũ không auto-open | **XONG** — event >30s → 409 `rejected_stale`, không `triggerAutoOpen`; offline accounting vẫn ghi |
| P2-0.8 (C-12) HMAC chống replay thật | **XONG** — `ts.nonce.raw_body`; nonce Cache::add; tolerance ≤30s; per-device key; static tắt ở production; client bỏ static key |
| P2-0.9 (C-13/C-14) Tailgater & đi lùi | **XONG** — remnant chỉ overlap/quỹ đạo (bỏ class+8s); `is_retreating` dùng `max_anchor_y` |
| P2-0.10 Lỗi an toàn mở rộng | **XONG** — monitor ack thật; driver typo fail; ROI fail-fast; 4xx DLQ+event_id; camera↔gate binding |
| P2-0.11 Test hồi quy AI/Edge | **XONG** — +28 AI test, +79 Edge test, +37 backend test |

**Số liệu:** backend **801 passed / 6968 assertions** (66,56s, exit 0); AI **178 tests OK** (64,66s); Edge **6 suite 148 tests OK** (19,69s); harness All exit 0, **5/5 PASS**; Pint 14/14 file PHP PASS; không skip mới.

---

## 2. Chi tiết theo nhóm

### P2-0.1 — Relay ON phải có OFF bảo đảm (C-05)
- `http_relay_server.execute_serial_relay`: ON → sleep → OFF trong `try/finally`; OFF retry 3 lần; lỗi giữa chừng → vẫn gửi OFF, `ack=false`; cờ `energized` per (port, channel) expose `/health` + response; OFF fail → CRITICAL + 503; `safe_deenergize_all()` chạy lúc start & stop (SIGINT/SIGTERM); dry-run không mở COM.
- `rfid_hardware_bridge.trigger_barrier_relay`: cùng try/finally+retry; `get_energized_relays`/shutdown; `scripts/test_relay.py` cũng an toàn.
- Test: `RelayOffGuaranteeTest` (12) + `DirectRelayPulseFallbackTest` (5) — fake serial write raise ON/OFF/sleep, retry, `/health`, SIGTERM, thiếu serial, dry-run.

### P2-0.2 — Offline sync trung thực (C-06)
- `EdgeOfflineResolver.sync_pending_events`: chỉ `synced=1` cho uuid trong `data.synced ∪ data.skipped`; row lỗi giữ nguyên + `retry_count`, `next_retry_at`, `last_error`; backoff `OFFLINE_RETRY_BACKOFF_SECONDS` 30,60,120,300 (cap); 4xx/5xx/conn giữ row.
- `GateOfflineSyncController`: 200 chỉ khi không error; 207 partial; 500 all-failed/exception; vẫn trả `data.synced/skipped/errors`. Snapshot whitelist thêm `data.readers` (reader_code, gate_type, is_online, last_ping_at) + summary.total_readers cho preflight.
- Test: `GateOfflineSyncContractTest` 7; offline characterization +24 test; partial/207, backoff, replay HMAC 401.

### P2-0.3 — Offline one-shot + RSSI (C-07)
- `offline_open_log` (SQLite, persisted) + `OFFLINE_OPEN_MIN_INTERVAL_SEC=30`: mỗi EPC/plate chỉ OPEN_BARRIER 1 lần trong cửa sổ; lặp → `DENY_DUPLICATE_OPEN` (không buffer, không mở).
- `resolve_offline(..., rssi)`: `rssi=None` hoặc < `OFFLINE_RSSI_MIN_DBM=-80` → `DENY_WEAK_RSSI`; khi có epc chỉ match EPC chính xác (bỏ fallback plate); bridge truyền `ev.rssi`.
- Test: bấm lặp 2 lần → 1 OPEN_BARRIER/1 buffered_event; weak/None RSSI; EPC sai; bridge RSSI.

### P2-0.4 — Preflight trung thực (C-08)
- `build_gate_profile(gate)`: in=`RFID_IN_01`/`192.168.1.116`, out=`RFID_OUT_01`/`192.168.1.191`; override `RFID_IN_*`/`RFID_OUT_*`; env chung chỉ dùng khi `RFID_GATE_TYPE` trùng làn.
- Kiểm `GATE_BARRIER_HARDWARE_GATE_TYPES`, `RELAY_ALLOWED_GATE_TYPES`, GET relay `/health.allowed_gate_types`; fail khi thiếu/không khớp; `check_tags` FAIL nếu thiếu/0 tem; `check_reader_code` FAIL nếu API thiếu readers; kiểm URL backend listen (scheme/host/port); hint tolerance 30s.
- Test: `scripts/test_edge_preflight_check.py` 38 test (red 36→green 38); mock `--gate out` không kiểm reader in; live `--gate out --skip-reader` → **14/14 ĐẠT, exit 0**; live không skip-reader FAIL đúng `192.168.1.191:9090` timeout; `--gate in` FAIL allowed-types theo thiết kế (chỉ out được bật).

### P2-0.5 — Consensus floor + frame dedup (C-09)
- `get_consensus_plate`: `min_avg_conf=0.78` + `min_weighted_score` (mặc định `min_votes*min_avg_conf`); char-consensus floor 0.72→0.78; `frame_key` (`ts:...:sha1(frame)`) dedupe — cùng frame chỉ tính 1 phiếu (giữ conf cao nhất); 2 phiếu 0.41/0.42 khác frame → None; 2 phiếu 0.85 khác frame → emit; 1 phiếu 0.99 → không emit.
- **Quyết định:** xoá `high_conf_fast_trigger` khỏi `roi_zone.py`, `roi_config*.json`, docs (không bật fast-trigger 1 phiếu).
- Test: `TestPhase2ConsensusFloorFrameDedup` 9; cập nhật test cũ dùng frame_ts khác nhau.

### P2-0.6 — Frame freshness & camera health (C-10)
- `stream_server`: `/snapshot` 200 kèm `X-Frame-Timestamp` + `ETag`; camera offline/unhealthy → **503 JSON**; `/health` thêm `last_frame_ts`/`age_seconds`; `/stream` dừng khi mất healthy.
- Pipeline HTTP loop: đọc ETag/timestamp; bỏ frame trùng ETag, già hơn `ALPR_FRAME_MAX_AGE_SEC=5`, hoặc thiếu timestamp; truyền `frame_ts` vào process_frame; 503/lỗi → `_note_camera_unavailable()` reset lane-state về unknown (không clear_confirmed).
- Test: `TestPhase2AiSafety` 15 (headers/503/dup/stale/offline lane); cập nhật test stream/live-loop cũ.

### P2-0.7 — Event cũ không auto-open (C-11)
- `gate.timing.auto_open_max_event_age_seconds` (default 30; env mẫu 30): `CameraEventProcessor` quá tuổi → `rejected_stale`, HTTP **409**, không tạo event/phiên, không gọi `triggerAutoOpen`.
- `event_id` (uuid4) từ AI safety: backend dùng làm `event_uuid`, dedupe retry (kể cả race unique) → retry 200 `ignored_duplicate` không mở barrier lần 2.
- Offline accounting (`OfflineGateSyncService`) vẫn ghi event cũ nhưng không auto-open (test riêng).
- Test: `GateSafetyPhase2Test` 16 gồm stale 120s, 31s, fresh auto-open, configurable, accounting, event_id retry.

### P2-0.8 — HMAC chống replay thật (C-12)
- **Protocol:** `X-Gate-Timestamp` (unix giây) + `X-Gate-Nonce` (32 hex) + `X-Gate-Signature: sha256=HMAC(key, "{ts}.{nonce}.{raw_body}")` + `X-Gate-Device-Code`; key = `GATE_DEVICE_KEYS_JSON[device_code]` fallback shared; tolerance ≤30s (clamp còn 30); nonce `Cache::add('gate_nonce:...')` TTL ≥120s.
- `VerifyGateDevice`: có bất kỳ header HMAC nào mà sai → **401, không fallback static**; nonce replay 401; ts cũ 401; device_code lệch payload → 401; static chỉ khi `gate.device_auth.allow_static_key` (env `GATE_DEVICE_ALLOW_STATIC_KEY`, mặc định false ở production, true ở testing/local).
- Client: `ai_service._build_auth_headers` + `edge_offline_resolver._auth_headers` dùng nonce mới mỗi request, per-device key, **bỏ X-Gate-Api-Key**.
- Test: `GateHmacReplayTest` 14; `GateSafetyPhase2`; AI `test_hmac_headers_*`; các test static-key cũ vẫn xanh nhờ allow_static_key testing.

### P2-0.9 — Tailgater & đi lùi (C-13/C-14)
- `is_retreating` = `(max_anchor_y − last_anchor_y) > frame_h*margin` → 400→600→520 bị coi là retreating; `_gate_block_reason='retreating'`.
- `_is_departing_exit_remnant`: bỏ hẳn tiêu chí cùng class+8s; chỉ remnant khi chưa có biển + chạm mép + overlap/trace với track đã chốt (IoU/overlap-ratio/trace 8 bbox hoặc kề sát hướng ra mép). Tailgater cùng class từ mép phải không bị chặn → UNVERIFIED.
- Test: `TestPhase2RetreatAndRemnant` 4 + cập nhật test remnant cũ cho đúng quỹ đạo.

### P2-0.10 — Lỗi an toàn mở rộng
- `GateBarrierService::dispatchHardware`: driver chỉ `cache`/`http_relay`; typo → `ack=false` + error, không ghi `barrier_ack`/`manual_barrier`.
- `GateMonitorService`: `open_auto` chỉ khi ack thật còn hiệu lực (`ack===true`, `action==='open'`, trong cửa sổ); thiếu/sai/quá hạn → không `open_auto`.
- ROI thiếu/disabled/invalid khi `enable_roi=True` → `ValueError` fail-fast trước DB/detector; `--no-roi` vẫn chạy.
- ALPR direct 4xx → dead-letter `http_4xx` (status/error/payload/event_id) + `event_id` trong payload; giữ event_id khi retry 5xx.
- Camera ↔ gate_type: event/lane-state lệch `GateCamera.gate_type` → 422; khớp mới nhận.
- Test: `GateSafetyPhase2Test` (16), `TestPhase2AiSafety` (15), `GateHmacReplayTest` (14).

---

## 3. Bằng chứng kiểm thử (đỏ → xanh)

| Nhóm | RED | GREEN | Log |
|---|---|---|---|
| Relay | 28 tests: 6 fail + 8 error | 30 OK | `relay_red.log` → `relay_green.log` |
| Offline | py 31 fail; php 3 fail | characterization+driver 58 OK; edge 5 suite 110 OK; contract 7 | `offline_*_red.log` → `offline_green.log` |
| Preflight | 36 tests: 12 fail + 18 error | 38 OK | `preflight_red.log` → `preflight_green.log` |
| Backend gate | 22 fail / 7 pass | 30 pass (2 file mới) | `backend_gate_red.log` → `backend_gate_green.log` |
| AI vision | 13 tests: 6 fail + 5 error | 13 OK; full 178 OK | `ai_vision_red.log` → `ai_vision_green.log` |
| AI safety | 15 tests: 9 fail + 4 error | 15 OK; full 178 OK | `ai_safety_red.log` → `ai_safety_green.log` |

**Final:** backend **801 passed / 6968 assertions**, 66,56s, exit 0 (`full_backend_p2_final.log`); AI **178 tests OK** (`ai_vision_green.log`); Edge 6 suite **148 tests OK** 19,69s (`edge_six_suites_final.log`); harness All **exit 0, 5/5 PASS** (`harness_all_final.log`); Pint **14/14 PASS** (`pint_final.log`); `git diff --check` 0 (root+sub); safety flags 9/9 **OVERALL PASS** (`safety_flags_p2.txt`).

---

## 4. Quyết định & ghi chú

1. **`high_conf_fast_trigger` xoá** (không bật fast-trigger 1 phiếu); consensus vẫn ≥2 phiếu khác frame + sàn 0.78; docs/wiki/ARCHITECTURE cập nhật.
2. **Stale TTL 30s** chỉ áp cho `CameraEventProcessor`; `RfidEventProcessor` chưa có guard (residual, ngoài phạm vi Phase 2 theo FR-07.3).
3. **Static API key** vẫn được phép ở testing/local (để test cũ), **tắt mặc định ở production** (`GATE_DEVICE_ALLOW_STATIC_KEY=false`); env mẫu đã ghi.
4. Preflight `--gate in` FAIL 2 mắt xích allowed-types là ĐÚNG hiện trạng an toàn (chỉ làn OUT bật relay); muốn làn IN phải do chủ dự án bật cấu hình.
5. Live preflight `--gate out` đạt 14/14 khi `--skip-reader`; không skip-reader thì FAIL đúng vì không có hardware thật (192.168.1.191:9090 timeout) — không báo ĐẠT giả.
6. Đã bổ sung env mẫu: `GATE_DEVICE_ALLOW_STATIC_KEY`, `GATE_DEVICE_NONCE_TTL_SECONDS`, `GATE_AUTO_OPEN_MAX_EVENT_AGE_SECONDS`, tolerance 30; `OFFLINE_OPEN_MIN_INTERVAL_SEC`, `OFFLINE_RSSI_MIN_DBM`, `OFFLINE_RETRY_BACKOFF_SECONDS`; `ALPR_FRAME_MAX_AGE_SEC`.
7. Cập nhật docs: ARCHITECTURE (HMAC mới + snapshot headers), wiki ROI (xoá high_conf), cau-hoi, `ai_service/AGENTS.md` (env + bất biến).
8. Không bật lại cờ nguy hiểm; `.env` snapshot still 9/9 PASS (auto-close/autodetect/unauth/out-only/ALPR_ALLOW_MOCK=0).

## 5. Hạn chế / residual

- `RfidEventProcessor`: chưa áp stale-TTL guard (đã nêu trong FR-07.3; cần phase sau nếu muốn RFID cũng chặn event cũ).
- Live preflight/relay thực địa cần hardware thật (reader S130L out) — hiện chỉ test bằng mock/dry-run + timeout thật; không tuyên bố đã nghiệm thu hardware.
- Chưa chạy `generate_report.ps1 -RunTests` để chốt facts mới (Phase 3); `PROJECT_FACTS` vẫn baseline 12-22.
- Chưa tạo sơ đồ Archify mới cho thay đổi Phase 2; cập nhật tài liệu vận hành sâu (wiki 11–12 mắt xích → 15) để Phase 3.
- Không có reviewer độc lập riêng cho Phase 2 (khác Phase 1); đã dùng test hồi quy + lead review diff.

## 6. Đối chiếu Gate G2

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| AI + Edge test xanh | PASS | AI 178 OK; Edge 6 suite 148 OK |
| Harness toàn hệ thống | PASS | harness All exit 0, 5/5 PASS, Edge 6 suite |
| Relay an toàn | PASS | RelayOffGuaranteeTest 12; DirectRelay 5; dry-run |
| Offline sync không mất event | PASS | partial 207/500; one-shot; replay HMAC 401 |
| Không còn cửa mở nguy hiểm | PASS | client no X-Gate-Api-Key; ROI raise; high_conf xoá; auto-close off |
| Chưa bật lại cờ nguy hiểm | PASS | safety_flags_p2.txt 9/9 PASS |
| Không phá Phase 1 | PASS | backend 801 (764→801); Pint 14/14; no skip |

## 7. Bước tiếp theo

- G2 đạt → được phép sang **Phase 3 (Dữ liệu, số liệu, tài liệu)**.
- Residual: Rfid stale TTL; hardware field acceptance; regenerate facts; Archify/doc sync; wiki newer than 15 checks.
