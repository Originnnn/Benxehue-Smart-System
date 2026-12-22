# P1 — Gia cố offline & đối soát thanh toán (implementation plan)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


> **For agentic workers:** thực hiện tuần tự task; TDD: test đỏ → code tối thiểu → test xanh; chạy lại các bộ test liên quan sau mỗi task. Dùng checkbox để theo dõi.

**Goal:** Gia cố tính toàn vẹn dữ liệu offline (whitelist snapshot + TTL), thêm công cụ đối soát ALPR dead-letter, và ghi nhận các ca trả thừa/thu trùng vào hàng đợi xử lý thay vì chỉ ghi log.

**Architecture:** Edge (Python/SQLite) vẫn sở hữu quyết định mở offline theo whitelist; Laravel nhận payment webhook; bảng mới `gate_payment_exceptions` lưu ngoại lệ tài chính; CLI Python đọc dead-letter SQLite (không auto replay). Không thay đổi luồng auto-open hiện có.

**Tech Stack:** Python 3.14 unittest/sqlite3/requests; Laravel 13.20 + PHPUnit 12.5 + SQLite; Blade/route admin; không dùng hardware.

**Spec:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md` (D4–D6)

## Global Constraints

- Không tự động POST lại dead-letter; không bật lại entry relay; không đổi mặc định an toàn.
- Whitelist offline vẫn chỉ dùng `is_active == 1`; chỉ thêm điều kiện snapshot fresh và snapshot replace, không nới quyền.
- Không gọi API ngân hàng thật; test dùng HTTP fake/webhook secret như hiện có.
- `OFFLINE_WHITELIST_MAX_AGE_SEC` mặc định 86400; phải ghi rõ trong `.env.example`, `ARCHITECTURE.md`.
- Mọi thay đổi schema phải có migration rollback được; cập nhật `ARCHITECTURE.md`; Archify nếu đổi flow nghiệp vụ liên phân hệ.
- Không sửa tay `docs/reports/PROJECT_FACTS.md`; nếu cần số liệu, sinh bằng script sau khi chốt baseline.

## Review Focus

- Server trả danh sách rỗng / thiếu `rfid_tags` / HTTP lỗi: không được xoá nhầm whitelist tốt đang có.
- Tag bị thu hồi trước đó không được sống lại trong cache offline sau lần sync snapshot kế tiếp.
- Whitelist cũ quá hạn phải fail-closed, không mở offline.
- Webhook trả thừa vẫn ghi nhận đủ cảnh báo/exception, không tự hoàn tiền; thu trùng IPN lặp lại không đẻ hàng loạt bản ghi exception.
- Test cũ dùng `last_synced_at` cố định (vd 2026-12-07) phải cập nhật giờ động — không được nới TTL để test cũ chạy.

---

## Task 1 — Whitelist offline: snapshot replace + TTL (Python)

**Files:**
- Modify: `scripts/edge_offline_resolver.py` (`update_whitelist_from_server` ~80–109, `resolve_offline` ~111–163, `__init__` ~23–30).
- Test: `ai_service/test_alpr.py` — class `TestRoiAndTwoZoneGating` (đang chứa `test_edge_offline_resolver_background_sync`).
- Docs: `ARCHITECTURE.md` mục 7, `.env.example`.

- [x] **Step 1.1:** Viết test `test_update_whitelist_from_server_replaces_old_snapshot()`: temp SQLite; chèn EPC cũ `OLD000…`; mock `edge_offline_resolver.requests.get` trả 200 với `rfid_tags=[new]`, `vehicles=[{plate_number, vehicle_type, is_active:true}]`; gọi `update_whitelist_from_server()`; assert trả `True`; query DB: EPC cũ absent, EPC mới hiện diện.
- [x] **Step 1.2:** Viết test `test_offline_whitelist_denies_when_snapshot_is_stale()`: chèn EPC active với `last_synced_at` = now−25h; gọi `resolve_offline(epc, gate_type='in')`; assert `action='DENY'`, `decision='DENY_STALE_WHITELIST'`, không có bản ghi mới trong `buffered_events`.
- [x] **Step 1.3:** Viết test `test_failed_whitelist_refresh_keeps_previous_snapshot()`: mock HTTP 500; gọi update; assert trả `False`; EPC cũ vẫn còn trong DB.
- [x] **Step 1.4:** Cập nhật fixture `test_edge_offline_resolver_background_sync` (dòng ~1846): thay `'2026-12-07T00:00:00Z'` bằng thời điểm `datetime.now(timezone.utc).isoformat()`. Không đổi kỳ vọng test.
- [x] **Step 1.5:** Chạy `cd ai_service && python -m unittest test_alpr.TestRoiAndTwoZoneGating -q` → 3 test mới FAIL đúng (hiện chưa replace, chưa TTL).
- [x] **Step 1.6:** Trong `EdgeOfflineResolver.__init__`, đọc `OFFLINE_WHITELIST_MAX_AGE_SEC` (mặc định `86400`) → `self.whitelist_max_age_sec`.
- [x] **Step 1.7:** Trong `update_whitelist_from_server`: validate `data['rfid_tags']` là list và mỗi tag có `epc_code`; nếu không hợp lệ → trả `(False, 'Phản hồi API không hợp lệ.')`, KHÔNG xoá DB. Nếu hợp lệ: trong một lần `with sqlite3.connect` → `DELETE FROM cached_whitelist` → chèn toàn bộ; `commit()` cuối. Gán `last_synced_at` đồng nhất `datetime.now(timezone.utc).isoformat()`.
- [x] **Step 1.8:** Trong `resolve_offline`: helper `_snapshot_age_seconds(last_synced_at)` (parse ISO/Z; lỗi → stale). Nếu tag hợp lệ nhưng `last_synced_at` rỗng/quá `self.whitelist_max_age_sec` → return `{'action':'DENY','decision':'DENY_STALE_WHITELIST','plate_number':...,'event_uuid':..., 'is_offline':True, 'message':'...'}` trước khi ghi `buffered_events`. Không ghi event buffer khi deny.
- [x] **Step 1.9:** Chạy lại `python -m unittest test_alpr.TestRoiAndTwoZoneGating -q` → PASS. Chạy `python -m unittest test_alpr -q` toàn bộ để chắc không hồi quy (hiện ~142 test).
- [x] **Step 1.10:** Ghi `OFFLINE_WHITELIST_MAX_AGE_SEC=86400` vào `kiosk_rental/.env.example`; thêm mô tả vào `ARCHITECTURE.md` mục fail-safe offline.

## Task 2 — CLI đối soát ALPR dead-letter (không auto replay)

**Files:**
- Create: `scripts/review_alpr_dead_letters.py`.
- Create: `scripts/test_review_alpr_dead_letters.py`.
- Create: `docs/ALPR_DEAD_LETTER_RUNBOOK.md`.

- [x] **Step 2.1:** Viết test (unittest) cho hàm `collect_dead_letters(db_paths: list[str], camera: str|None=None, since: datetime|None=None) -> list[dict]`: tạo DB tạm với bảng `offline_camera_events_dead_letter` đúng schema hiện tại (`payload_json`, `created_at`, `http_status`, `error_preview`, `reason`, `failed_at`); chèn 2 dòng (payload có `event_uuid`, `detected_plate`, `event_time`, `gate_type`, `snapshot_path`); assert trả đủ cột, lọc `reason='expired_ttl'` đúng.
- [x] **Step 2.2:** Viết test CLI `main(['--dir', tmpdir, '--format', 'json'])` in JSON parse được; `--format csv` có header; không có side effect (không sửa DB/không POST).
- [x] **Step 2.3:** Tạo script: CLI argparse `--dir` (default `ai_service/data/offline_queue`), `--camera`, `--since` (ISO optional), `--format json|csv`, `--out`; tìm file `edge_offline_alpr_*.db`; đọc bảng dead-letter (nếu thiếu bảng → bỏ qua kèm cảnh báo); decode payload; xuất cột: `camera_code, failed_at, reason, http_status, event_uuid, detected_plate, event_time, gate_type, snapshot_path`.
- [x] **Step 2.4:** Tạo runbook: mục đích, lệnh chạy, cách đọc kết quả, **không auto-post**, khuyến nghị lưu CSV vào hồ sơ ca/đối soát, nêu rõ giới hạn TTL 300s.
- [x] **Step 2.5:** Chạy `python -m unittest scripts.test_review_alpr_dead_letters -q` → PASS. Chạy thử CLI trên thư mục trống → output rỗng hợp lệ, exit 0.

## Task 3 — Schema + model ngoại lệ thanh toán

**Files:**
- Create: `kiosk_rental/database/migrations/2026_12_20_000001_create_gate_payment_exceptions_table.php`.
- Create: `kiosk_rental/app/Models/GatePaymentException.php`.
- Create test: `kiosk_rental/tests/Feature/GatePaymentExceptionTest.php`.

**Cột:** `id`, `vehicle_entry_exit_id` nullable FK→vehicle_entries_exits (nullOnDelete), `type` (`overpayment|duplicate_payment`), `transaction_id` nullable string indexed, `expected_amount` decimal(15,2), `received_amount` decimal(15,2) nullable, `status` default `open` (`open|resolved|dismissed`), `note` text nullable, `resolution_note` text nullable, `resolved_by` nullable FK→users, `resolved_at` timestamp nullable, timestamps.

- [x] **Step 3.1:** Viết test model/migration: `GatePaymentException::create([...])` lưu được; cast amounts float/decimal; constants; relation `vehicleEntryExit()`; `getConnectionName` test SQLite.
- [x] **Step 3.2:** Chạy migration mới trong test → PASS; chạy `php artisan test --filter=GatePaymentExceptionTest`.
- [x] **Step 3.3:** Tạo model với `$fillable`, `$casts`, constants `TYPE_OVERPAYMENT`, `TYPE_DUPLICATE`, `STATUS_OPEN/RESOLVED/DISMISSED`, relations.

## Task 4 — Ghi nhận trả thừa / thu trùng từ webhook

**Files:**
- Modify: `kiosk_rental/app/Http/Controllers/Api/PaymentWebhookController.php` (`handlePassagePayment`, khoảng 846–1011).
- Test: thêm vào `GatePaymentExceptionTest.php`.

**Hành vi:**
- `amount > expectedFee` (dung sai 0.009): vẫn đánh dấu phiên `paid` như hiện tại (không tự hoàn); tạo `GatePaymentException` type `overpayment` với expected/received; trả JSON success kèm `payment_exception_id`.
- Phiên đã paid nhưng nhận `transaction_id` khác với `transaction_ref` hiện tại trên phiên: tạo exception type `duplicate_payment`, **không** đổi payment/không mở barie lần nữa.
- Replay cùng `transaction_id`: không tạo exception trùng (idempotent theo `transaction_id` + type; dùng `firstOrCreate`).

- [x] **Step 4.1:** Viết test `test_overpayment_is_recorded_and_session_marked_paid()` (session pending, expected 5000, payload amount 10000, content đúng `BXH <plate> S<id>`; post webhook như pattern `GateExitP0bSafetyTest`; assert 200, paid, exception open overpayment expected 5000 received 10000, barrier mở một lần).
- [x] **Step 4.2:** Viết test `test_duplicate_payment_new_transaction_creates_exception_without_second_open()`: session đã paid với `transaction_ref=TX1`, post `TX2` amount đủ → tạo exception duplicate, payment_status paid, không reset paid_at; assert exception count 1.
- [x] **Step 4.3:** Viết test `test_overpayment_replay_does_not_duplicate_exception()`: post cùng transaction_id hai lần → exception count 1, status ban đầu; idempotent.
- [x] **Step 4.4:** Chạy filter → RED; cài đặt thay đổi trên webhook; chạy lại xanh + `BankingWebhookTest.php`, `GateExitP0bSafetyTest.php`.

## Task 5 — Admin xem & xử lý ngoại lệ (tối thiểu API + audit)

**Files:**
- Modify: `kiosk_rental/app/Http/Controllers/Admin/GateMonitorController.php` (thêm method mới).
- Modify: `kiosk_rental/routes/web.php` (trong nhóm `/admin/gate-monitor`, xem route hiện tại dòng 69–94).
- Test: thêm vào `GatePaymentExceptionTest.php`.

- [x] **Step 5.1:** `GET /admin/gate-monitor/payment-exceptions?status=open` (role admin): trả JSON list `id, type, transaction_id, expected_amount, received_amount, status, plate, created_at, session_id, note`; filter status optional; sắp xếp mới nhất.
- [x] **Step 5.2:** `POST /admin/gate-monitor/payment-exceptions/{exception}/resolve` (role admin): validate `decision in resolved,dismissed`, `resolution_note required|string|min:5`; ghi `status`, `resolution_note`, `resolved_by`, `resolved_at`; AuditLog `gate_payment_exception_resolved` với metadata exception_id/decision/note.
- [x] **Step 5.3:** Test: admin xem được list; staff nhận 403; resolve thiếu note 422; resolve hợp lệ 200 + DB + AuditLog; exception đã resolved không resolve lại (409 hoặc 422).
- [x] **Step 5.4:** (tùy chọn thấp) thêm thẻ hiển thị cảnh báo ngoại lệ trên `admin/gate/monitor.blade.php`; không bắt buộc cho DoD nếu thời gian eo hẹp.
- [x] **Step 5.5:** Chạy: `php artisan test --filter=GatePaymentExceptionTest`, `GateMonitorTest`, `BankingWebhookTest` → PASS.

## Task 6 — Tài liệu & tổng kiểm chứng P1

- [x] **Step 6.1:** Cập nhật `ARCHITECTURE.md`: whitelist snapshot + TTL, dead-letter CLI, gate payment exceptions; nêu rõ không auto replay.
- [x] **Step 6.2:** Chạy `python -m unittest test_alpr -q` (AI), `python -m unittest scripts.test_http_relay_server scripts.test_review_alpr_dead_letters -q`; `cd kiosk_rental && php artisan test` toàn bộ; ghi log kết quả.
- [x] **Step 6.3:** Nếu đổi flow thanh toán (exception) → cập nhật Archify/tài liệu liên quan theo quy chuẩn dự án (nếu CLI Archify sẵn sàng).
- [x] **Step 6.4:** Báo cáo ngắn P1 (file sửa, test, kết quả, rủi ro) trước khi sang P2.

