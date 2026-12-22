# Yêu cầu Phase 4 — Mobile: tin cậy phiên, offline & trạng thái thật (G4)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 4 (P4-0.1 → P4-0.9) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) C-18, C-19, §3.4 · [Phase 3 delivery](2026-12-22-phase3-delivery.md).
> **Baseline:** root `578dce8`, submodule `kiosk_rental@8cafa22`; Mobile 24 tệp / **151 tests**; `dart analyze` 0 issue; tests trước Phase 4 chưa có hồi quy C-18/C-19.
> **Vai trò:** Tech Lead + Mobile/Flutter (Riverpod, push/FCM, offline queue) + Backend device token + QA.
> **Trạng thái:** APPROVED để thực thi Phase 4.
> **Kết quả 2026-12-22:** **G4 ĐẠT** — `dart analyze` 0 issue; `flutter test` 216 passed; C-18/C-19 + P4-0.3→0.8 tests xanh; backend 813/7047; harness All 5/5. Xem [delivery Phase 4](../reports/2026-12-22-phase4-delivery.md).

## 0. Vì sao Phase 4 là blocker

Backend/Edge/AI đã qua G2–G3, nhưng **mobile vẫn có thể gửi push của tài khoản đã đăng xuất**, **xoá sạch hàng đợi offline** khi decrypt/keystore lỗi,
mở màn hình theo payload trái quyền, hiển thị “đang đỗ/0đ” khi bị 403, gửi `fine_amount: 0.0` thay cho catalog, retry vô hạn 422 hoặc
không retry 5xx, logout chờ 8–12s và không có nút thử lại khi restore lỗi mạng. G4 yêu cầu: **token detach chắc chắn — kể cả offline
và sau đổi server; decrypt lỗi không mất dữ liệu; mọi trạng thái UI phản ánh đúng server (loading/empty/error/forbidden); `dart analyze` 0 issue; `flutter test` 100% PASS**.

## 1. Phạm vi

**Trong phạm vi:** mobile_app (`lib/`, `test/`) các luồng auth/FCM/offline/notifications/parking detail/invoice/topup; backend tối thiểu cho device-token expiry, push payload VETC `session_id`, `can_access_merchant` khớp middleware. **Ngoài phạm vi:** Phase 5 UI/UX, Phase 6 CI, Phase 7 thực địa; không đổi API contract khác.

## 2. Phân tích lỗ hổng (từ audit 12-22)

| ID | Lỗ hổng | Hướng sửa |
|---|---|---|
| C-18 | `auth_controller.handleUnauthorized` return sớm nếu session null; `auth_repository.restoreSession` 401 chỉ clearToken; `push_notification_client.unregisterDeviceToken` nuốt lỗi, không hàng đợi; `api_client.updateBaseUrl` đổi server rồi mới `onUnauthorized`; backend token còn đến khi detach. | Hàng đợi detach bền vững (token + base_url cũ), retry; gọi detach khi logout/401/restore-401/đổi server; server expire token theo last_seen. |
| C-19 | `offline_utility_storage`/`offline_violation_storage` catch decrypt → trả `[]`; lần lưu sau đọc list rỗng ghi đè blob; `offline_draft_cipher` tạo key tạm RAM khi secure storage lỗi. UI báo hàng đợi trống. | Phân biệt rỗng vs decrypt/keystore lỗi; trả lỗi/null; không ghi đè blob hỏng; fail-closed khi thiếu khoá ổn định; UI báo lỗi + thử lại. |
| P4-0.3 | Notification Center gọi `resolveTargetScreen` bỏ qua `isPayloadAllowed`; push VETC thiếu `session_id` thật; test bịa `'session_id':'88'`. | Gate `isPayloadAllowed` trước khi mở; backend push VETC thêm session_id thật; fixture copy payload backend. |
| P4-0.4 | ParkingSessionDetail mặc định “đang đỗ, 0đ, timer” khi 403/lỗi; timer không theo refresh. | loading/error/forbidden riêng; retry; timer theo `_isActive` mỗi refresh. |
| P4-0.5 | Ô tiền phạt trống → draft/offline `fineAmount: 0.0` (online backend lấy catalog) → mất công nợ. | `double? fineAmount`; không gửi 0.0; sync dùng catalog; test offline-online cùng số tiền. |
| P4-0.6 | Auto-sync chỉ theo connectivity; 5xx/429 không retry, 422 retry vô hạn; không UI xem/xoá/sửa draft vi phạm; 401 cũ có thể xoá token phiên mới. | Backoff retryable; 4xx non-retryable dừng; trigger khi lưu + periodic; UI quản lý draft; session generation cho 401 race. |
| P4-0.7 | Logout chờ 8–12s mới xoá state; restore lỗi mạng vẫn clear session dù token còn; thông báo “giữ phiên” nhưng không có nút thử lại; login mới chưa chắc xoá token cũ. | Xoá token/state tức thì; detach/logout chạy nền; `sessionUnverified` + retry; clear token cũ khi login mới. |
| P4-0.8 | InvoiceVatDetail không empty state → hiện 0đ; deep link thiếu id mở list.first; polling 3s không lifecycle/in-flight; topup lỗi shimmer mãi; `can_access_merchant` lệch middleware. | Empty/error state; deep-link thiếu id báo lỗi; pause/resume theo lifecycle + in-flight; topup lỗi hiện error; capability khớp role/middleware. |
| P4-0.9 | Chưa có test hồi quy cho các mục trên. | Thêm test; `dart analyze` 0 issue; `flutter test` full PASS. |

## 3. Yêu cầu chức năng (FR)

### FR-P4-01 — FCM token detach chắc chắn (C-18)
- **FR-01.1:** Có **hàng đợi detach bền vững** (SharedPreferences hoặc tương đương, KHÔNG mất khi app restart): mỗi entry `{fcm_token, base_url, attempts, next_attempt_at, created_at}`; lưu entry trước khi gọi mạng.
- **FR-01.2:** `PushNotificationClient` expose API queue/flush; mọi đường logout/401/restore-401/đổi server đều enqueue detach (kể cả khi `state.session == null`); flush retry theo backoff (network/5xx/429) và không bỏ entry khi lỗi; thành công → xoá entry; 4xx không retry vô hạn.
- **FR-01.3:** Detach dùng **base_url cũ** lưu trong entry (không dùng baseUrl mới sau đổi server) — token trên server cũ vẫn được gỡ; server mới không nhận token cũ.
- **FR-01.4:** `api_client.updateBaseUrl`/đổi server: enqueue detach cho token + URL cũ trước/song song, rồi mới áp URL mới; logout/restore không chặn UI vì detach.
- **FR-01.5:** Backend: `DeviceTokenController` cập nhật `last_seen_at`; token quá hạn (config `DEVICE_TOKEN_TTL_DAYS`, mặc định 30) bị expire/prune; `detach-token` vẫn idempotent; test.
- **FR-01.6:** Test: logout offline → entry tồn tại + token local đã xoá; online lại → POST detach đúng base_url cũ → entry xóa; lỗi mạng giữ entry + backoff; restore 401 enqueue; `handleUnauthorized` khi session null vẫn enqueue; đổi server dùng URL cũ; server expiry.

### FR-P4-02 — Không mất hàng đợi offline khi decrypt/keystore lỗi (C-19)
- **FR-02.1:** Storage (utility + violation) phân biệt **empty hợp lệ** vs **decrypt lỗi** vs **keystore/key lỗi**; không `catch → []`; expose kết quả/exception rõ (ví dụ `OfflineDraftReadException`).
- **FR-02.2:** Khi đọc lỗi: mọi thao tác ghi (save/delete/sync) **fail-closed** — throw/không ghi đè blob cũ; không lấy list rỗng rồi ghi đè; dữ liệu hỏng còn nguyên để phục hồi.
- **FR-02.3:** `OfflineDraftCipher`: không sinh khoá tạm RAM khi chưa có khoá ổn định từ secure storage → raise `OfflineDraftKeyUnavailable` (fail-closed); keystore đọc lỗi không ghi đè key; `ensureInitialized` lỗi lan truyền rõ (UI/startup báo lỗi thay vì âm thầm).
- **FR-02.4:** UI drafts hiển thị **trạng thái lỗi** (không phải “Hàng đợi trống”) khi đọc/decrypt lỗi, có nút thử lại; count không hồi về 0 giả.
- **FR-02.5:** Test: ciphertext hỏng → getDrafts báo lỗi, saveDraft không ghi đè; thiếu key → fail-closed; keystore throw → lỗi, blob còn; storage rỗng thật → empty OK; UI hiện lỗi.

### FR-P4-03 — Notification Center qua `isPayloadAllowed` + VETC session_id
- **FR-03.1:** `NotificationsCenterScreen.onTap` phải kiểm `NotificationDeepLinkRouter.isPayloadAllowed(payload, session hiện tại)` trước khi `resolveTargetScreen`; không đủ capability → màn hình từ chối/không điều hướng; dùng session từ auth provider.
- **FR-03.2:** Backend `PushNotificationService`: payload VETC deduction/gate phải có `session_id` thật (int > 0) của phiên; test backend xác nhận; test mobile fixture copy payload từ backend (không `'88'` bịa).
- **FR-03.3:** Deep link gate vẫn giữ; test: merchant payload với fleet session → chặn; staff payload với staff → mở; VETC payload với session_id thật → mở đúng ParkingSessionDetail.

### FR-P4-04 — ParkingSessionDetail trạng thái thật
- **FR-04.1:** Khi mở bằng `sessionId` cần fetch: có `loading` ban đầu (không render “đang đỗ/0đ” giả); thành công → render; 403 → trạng thái forbidden riêng (“không có quyền xem phiên” + quay lại), không hiện dữ liệu default; lỗi khác → error + nút thử lại.
- **FR-04.2:** Timer đồng bộ theo `_isActive` **mỗi lần refresh**: session không active → dừng timer; active → chạy; `_secondsElapsed` cập nhật theo dữ liệu mới; dispose cancel.
- **FR-04.3:** Test: 403 → forbidden (không “đang đỗ”/0đ); lỗi mạng → error + retry; refresh chuyển active→inactive dừng timer; inactive→active tiếp tục; dữ liệu hiển thị theo `_liveSession`.

### FR-P4-05 — Offline violation giữ `fine_amount` nullable
- **FR-05.1:** `OfflineViolationDraft.fineAmount` là `double?`; ô tiền trống → `null` (không `0.0`); `toJson` không ghi 0 giả; `fromJson` legacy `0.0` không tự hiểu là có nhập.
- **FR-05.2:** `staff_repository.reportViolation` chỉ gửi `fine_amount` khi non-null; offline sync truyền đúng giá trị nullable; backend lấy catalog khi thiếu; test offline-online cùng số tiền/cùng catalog.
- **FR-05.3:** UI hiển thị tiền trống đúng (không “0đ”); test roundtrip draft nullable + sync body.

### FR-P4-06 — Auto-sync & queue
- **FR-06.1:** Retry backoff cho lỗi retryable (network/5xx/429): draft giữ `attempts`, `nextRetryAt`; `OfflineAutoSyncService` có periodic timer + trigger khi lưu draft; không spam mỗi connectivity event; backoff tăng dần.
- **FR-06.2:** 4xx non-retryable (422/403/400…): dừng retry, giữ draft với error rõ; không vòng lặp vô hạn; cho phép sửa/xoá thủ công.
- **FR-06.3:** UI **xem/xoá/sửa** draft vi phạm (như utility); hiển thị lỗi/attempt; thao tác xoá/sửa không làm mất dữ liệu khác.
- **FR-06.4:** 401 race: response 401 của phiên cũ không được xoá token/state của phiên mới (session generation / token compare); test.
- **FR-06.5:** Test: 5xx retry after backoff; 422 không retry; trigger save + periodic; UI quản lý draft; race 401.

### FR-P4-07 — Logout/restore tức thì
- **FR-07.1:** `logout()` xoá token local + state phiên **ngay** (đồng bộ trước khi await mạng); detach FCM + gọi `/auth/logout` chạy nền (queue); UI không chờ 8–12s.
- **FR-07.2:** Restore lỗi mạng/5xx: **giữ token**, state `sessionUnverified=true` (không coi là đăng xuất); có UI thông báo + nút **Thử lại** gọi restore; 401 → clear token + enqueue detach.
- **FR-07.3:** Login mới: clear token cũ/session cũ/`sessionUnverified`, reset state & queue liên quan trước khi dùng token mới; không để 401 cũ xoá phiên mới.
- **FR-07.4:** Test: logout offline hoàn tất ngay state null; token đã xoá; queue detach còn; restore mạng lỗi → `sessionUnverified` + retry → thành công; login mới clear cũ; 401 race.

### FR-P4-08 — InvoiceVatDetail / polling / topup / capability
- **FR-08.1:** InvoiceVatDetail có **empty state** khi không có hóa đơn/chứng từ (không hiển thị hóa đơn 0đ); deep link thiếu `invoice_id`/id → state lỗi/“thiếu thông tin chứng từ” thay vì mở `list.first`; test.
- **FR-08.2:** Polling topup (2,5s) dừng/tiếp tục theo `AppLifecycleState` (background/inactive → pause; resume → poll ngay nếu còn pending); in-flight guard (`_isCheckingStatus`) giữ; dispose dừng; test lifecycle + in-flight.
- **FR-08.3:** Topup lỗi tạo QR/không có QR → hiển thị error + nút thử lại, không shimmer vô hạn; `_consecutivePollFailures` ≥3 → error + tiếp tục retry (không quay shimmer).
- **FR-08.4:** `can_access_merchant` của `AuthCapabilities` khớp middleware `/merchant/*`: staff/fleet có customerProfile nhưng không phải customer/admin → capability **false** (hoặc middleware mở đúng quyền nếu chủ đích — chọn một và test cả hai phía); test backend capability + mobile tab.
- **FR-08.5:** Test: empty state, deep link thiếu id, lifecycle pause/resume, lỗi QR không shimmer, capability.

### FR-P4-09 — Test & chất lượng
- Bổ sung test hồi quy cho toàn bộ mục (C-18, C-19, P4-0.3→0.8). Test cũ cập nhật nếu hành vi cũ sai có chủ đích.
- `dart analyze` → "No issues found!" exit 0; `flutter test` 100% PASS; ghi log `logs/checkpoint/p4/`.
- "Kịch bản tay" mô phỏng bằng test/widget: logout offline → không còn push (queue detach tồn tại, token local xoá); lỗi decrypt → queue còn; deep link không quyền → chặn.

## 4. Ràng buộc & chất lượng

- Không phá RBAC, token secure storage, allowlist host, HTTPS release, API contract. Không log token. Không nới bảo mật để qua test.
- TOKEN/FCM: không gửi static secret; detach endpoint là public + throttle sẵn.
- Test dùng fake/mocked secure storage, connectivity, dio; không cần thiết bị thật. Không `skip`.
- Mọi thay đổi phải giữ `flutter analyze` 0 issue; không sửa ngoài mobile + backend tối thiểu (device token/push/capability).

## 5. Gate G4 — nghiệm thu

| Tiêu chí | Bằng chứng bắt buộc |
|---|---|
| `dart analyze` | "No issues found!", exit 0 |
| `flutter test` | 100% PASS, log tổng (151 → nhiều hơn từ test mới) |
| C-18 | test detach queue + logout offline → không còn push; log đỏ→xanh |
| C-19 | test decrypt/keystore lỗi → queue còn, không ghi đè; log đỏ→xanh |
| Kịch bản tay | logout offline → queue detach + token xoá; decrypt lỗi → queue còn; deep link không quyền → chặn |
| Các mục P4-0.3→0.8 | test cho từng mục + cuối cùng `flutter test` full xanh |
| Không hồi quy | harness Mobile PASS; backend tests mới xanh; `dart analyze` 0 |

## 6. Ma trận truy vết

| Plan | FR |
|---|---|
| P4-0.1 (C-18) | FR-P4-01 |
| P4-0.2 (C-19) | FR-P4-02 |
| P4-0.3 | FR-P4-03 |
| P4-0.4 | FR-P4-04 |
| P4-0.5 | FR-P4-05 |
| P4-0.6 | FR-P4-06 |
| P4-0.7 | FR-P4-07 |
| P4-0.8 | FR-P4-08 |
| P4-0.9 | FR-P4-09 |
