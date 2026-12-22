# Báo cáo hoàn thành Phase 4 — Mobile: tin cậy phiên, offline & trạng thái thật (G4)

**Ngày:** 2026-12-22 · **Người thực hiện:** root agent (Tech Lead) + 4 teammate (p4-auth, p4-offline, p4-notif-parking, p4-vetc-invoice).
**Yêu cầu:** [2026-12-22-phase4-mobile-requirements.md](../specs/2026-12-22-phase4-mobile-requirements.md) · [master plan](../plans/2026-12-22-remediation-master-plan.md) Phase 4.
**Baseline vào phase:** root `578dce8`, submodule `kiosk_rental@8cafa22`; Mobile 24 tệp / 151 tests; `dart analyze` 0; backend 801 passed; AI 178; Edge 148.
**Kết luận Gate G4:** **ĐẠT** — `dart analyze` **No issues found!** exit 0; `flutter test` **216 passed** exit 0; test mới cho C-18 (detach queue/logout/restore), C-19 (decrypt fail-closed) và P4-0.3→0.8; kịch bản tay (qua widget test) đạt.

---

## 1. Tóm tắt điều hành

| Hạng mục | Kết quả |
|---|---|
| P4-0.1 (C-18) FCM token detach chắc chắn | **XONG** — queue bền vững `{fcm_token, base_url, attempts, next_attempt_at, created_at}`; detach dùng base URL cũ; retry backoff; gọi khi logout/401/restore-401/đổi server kể cả session null; backend `last_seen_at` + TTL 30 ngày (lazy prune) |
| P4-0.2 (C-19) Không xoá queue khi decrypt lỗi | **XONG** — phân biệt rỗng/decrypt lỗi/key lỗi; fail-closed không ghi đè blob; cipher không sinh khoá RAM tạm; UI báo lỗi + Thử lại |
| P4-0.3 Notification gate + VETC session_id | **XONG** — Notification Center gọi `isPayloadAllowed` trước khi mở; backend push VETC có `session_id` thật (từ `$passageId`); fixture copy payload backend |
| P4-0.4 ParkingSessionDetail | **XONG** — state loading/ready/forbidden/error; 403 không hiện “đang đỗ/0đ”; timer sync theo `_isActive` mỗi refresh |
| P4-0.5 fine_amount nullable | **XONG** — `double?`; không gửi `0.0` khi trống; sync truyền nullable để backend lấy catalog; offline-online thống nhất |
| P4-0.6 Auto-sync & queue | **XONG** — backoff retryable (network/5xx/429); 4xx dừng; trigger lưu draft + periodic; UI xem/sửa/xoá draft vi phạm; 401 race theo token/session generation |
| P4-0.7 Logout/restore tức thì | **XONG** — logout xoá token/state ngay, detach + `/auth/logout` nền; restore lỗi mạng → `sessionUnverified` + banner Thử lại; login mới clear cũ |
| P4-0.8 Invoice/polling/topup/capability | **XONG** — InvoiceVatDetail empty/error state, deep-link thiếu id báo lỗi; polling pause/resume theo lifecycle + in-flight; topup lỗi hiện error+retry (không shimmer); `can_access_merchant` khớp middleware (test 4 role) |
| P4-0.9 Tests | **XONG** — 216 mobile tests (151 + 65 mới), 813 backend tests (801 + 12 mới); `dart analyze` 0 issue |

**Số đo cuối (logs/checkpoint/p4/, chưa regenerate PROJECT_FACTS — sẽ sinh lại ở Phase 6):** Mobile **216 passed** (28 tệp test, +65); Backend **813 passed / 7047 assertions** (log cuối; assertions dao động 7045–7055); AI 178; Edge 148; `dart analyze` No issues found; harness All 5/5 PASS (xem §3).

---

## 2. Chi tiết theo nhóm

### P4-0.1 + P4-0.7 — Auth/FCM (C-18)
- `push_notification_client.dart`: `PendingDeviceTokenDetach` + queue SharedPreferences `benxehue_fcm_detach_queue` (token, base_url cũ, attempts, next_attempt_at, created_at); `enqueueDetach`/`flushDetachQueue`/`pendingDetachEntries`; backoff 30s→1h; 5xx/429 retry, 4xx non-retryable bỏ; detach gửi absolute URL tới base_url cũ (skipAuth/skipUnauthorized).
- `api_client.dart`: 401 chỉ clear token/onUnauthorized nếu bearer của request **đúng bằng token hiện hành** (chống race phiên cũ xoá phiên mới); `skipAuth`/`skipUnauthorized`; `updateBaseUrl` gọi `onBeforeBaseUrlChange(old)` để enqueue detach URL cũ → áp URL mới → clear token → `onServerChanged(old)`.
- `auth_controller.dart`: `sessionUnverified`; `_sessionGeneration`; logout xoá state/token **ngay** rồi chạy nền detach + `/auth/logout`; `handleUnauthorized` luôn enqueue detach kể cả session null; `handleServerChanged`; `waitForBackgroundTasks()` cho test.
- `auth_repository.dart`: login clear token cũ; restore 401 conditional clear; `logoutWithToken(String?)`. `welcome_screen.dart`: banner “Không thể xác minh phiên đăng nhập” + nút Thử lại.
- Backend: `config/device.php` (`DEVICE_TOKEN_TTL_DAYS`, default 30), `UserDeviceToken` (ttlDays/expiryCutoff/scopeActive/isExpired/pruneExpired), `DeviceTokenController` cập nhật `last_seen_at` + prune khi register, `PushNotificationService` prune + chỉ gửi token active.
- **Tests:** `phase4_auth_push_test.dart` 14 (queue persist/restart, retry/backoff/4xx, URL cũ khi đổi server, logout offline, restore 401, sessionUnverified + retry widget, 401 race, login mới) + `DeviceTokenLifecyclePhase4Test` 6.

### P4-0.2 — Offline decrypt fail-closed (C-19)
- `offline_draft_cipher.dart`: `OfflineDraftKeyUnavailable` / `OfflineDraftDecryptException`; không sinh khoá RAM tạm khi chưa có khoá ổn định; keystore đọc lỗi không ghi đè key; `ensureInitialized` retry được; tamper → lỗi.
- `offline_utility_storage.dart` + `offline_violation_storage.dart`: phân biệt rỗng hợp lệ vs decrypt/key lỗi (`OfflineDraftReadException`); save/delete/clear/sync fail-closed, không ghi đè blob hỏng; notifier có `readError` + reload tự ensureInitialized.
- UI: `OfflineDraftsSheet`, `UtilityRecordingScreen`, `ViolationOfflineDraftsSheet`, `ViolationReportScreen` banner lỗi + nút “Thử lại” (không báo “Hàng đợi trống” giả).
- `test/flutter_test_config.dart` khởi tạo key mock toàn cục cho test suite (lead-approved).

### P4-0.5 + P4-0.6 — Offline violation & auto-sync
- `OfflineViolationDraft.fineAmount` → `double?`; `toJson` bỏ field khi null; legacy 0.0 → null; `staff_repository` bỏ `fine_amount` khi null/≤0; sync truyền nullable để backend dùng catalog.
- `offline_retry_policy.dart`: attempts/nextRetryAt/retryable/lastStatusCode; backoff 30s→60s→…cap 30m cho network/5xx/429; 4xx non-retryable dừng auto retry (force thủ công được).
- `offline_auto_sync_service.dart`: trigger khi lưu draft + periodic timer (chỉ khi đến hạn) + không spam khi backoff.
- UI mới `violation_offline_drafts_sheet.dart`: xem/sửa/xoá/sync draft vi phạm, hiện lỗi + attempts; sửa draft không nhân đôi; xoá không mất draft khác.
- Fix phụ: Row “Ước tính tổng tiền” overflow 40px ở 432px → `Expanded` + `FittedBox`.
- Tests: `phase4_offline_test.dart` 29; related cũ 19/19 + p0_critical 20/20.

### P4-0.3 — Notification permission & VETC session_id
- `notifications_center_screen.dart`: onTap lấy session hiện tại → `NotificationDeepLinkRouter.isPayloadAllowed(payload, session)`; không đủ quyền/session null → SnackBar “Bạn không có quyền mở thông báo này.”, không điều hướng.
- Backend: `PushNotificationService::notifyVetcDeduction(..., ?int $sessionId=null)` thêm `session_id` int khi >0; `FleetWallet::deduct` truyền `$passageId` thật; null không bịa. Test backend `VetcPushSessionIdPhase4Test` 3 (payload, notification API meta, no fabricated session).
- Tests mobile 9 (`phase4_notifications_parking_test.dart`) gồm fixture VETC copy payload backend `session_id: 1` int.

### P4-0.4 — ParkingSessionDetail
- State machine loading/ready/forbidden/error; 403 → màn hình forbidden riêng + “Quay lại”, không render “ĐANG LƯU BẾN”/0đ; lỗi khác → error + “Thử lại”; `_secondsElapsed` cập nhật theo dữ liệu mới; `_syncTimer()` theo `_isActive` mỗi refresh; dispose cancel.
- Test 4 nhóm: loading ban đầu; 403; network error + retry; active→inactive dừng timer và inactive→active chạy lại.

### P4-0.8 — Invoice / polling / topup / capability
- `invoice_vat_detail_screen.dart`: loading/empty/error state; empty “Chưa có hóa đơn nào” + Tải lại; deep link thiếu `invoice_id`/type/id≤0 → lỗi “Thiếu thông tin chứng từ”, không gọi list, không `list.first`; vẫn giữ prefill chứng từ dựng sẵn.
- `vietqr_topup_sheet.dart`: `WidgetsBindingObserver` dừng poll khi inactive/hidden/paused/detached, resumed poll ngay nếu còn pending; `_isCheckingStatus` in-flight + generation guard; ≥3 poll lỗi → banner, tiếp tục retry, tự xoá khi thành công; `qr == null` → error card “Không tạo được mã VietQR” + Thử lại (không shimmer vô hạn).
- `AuthCapabilities.can_access_merchant` vốn đã role-based `['customer','admin']` khớp middleware `role:customer,admin` → bổ sung test `AuthCapabilityPhase4Test` 3 (4 role, admin không profile → capability true + `/merchant/overview` 404, staff/fleet 403). Không sửa code PHP capability.
- Tests: `phase4_vetc_invoice_test.dart` 13.

---

## 3. Kiểm chứng cuối (lead chạy sau khi tất cả teammate dừng)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| `dart analyze` | **No issues found!** exit 0 | `final_analyze.log` |
| `flutter test` | **+216: All tests passed!** exit 0 | `final_flutter_test.log` |
| Backend full | **813 passed / 7047 assertions** (55,09s) exit 0 | `final_backend.log` |
| Harness All | 5/5 PASS (xem log) | `harness_all_final.log` |
| diff-check | root 0 / sub 0 | — |
| Test mới | Mobile +65 (151→216), Backend +12 (801→813) | `phase4_*_red.log` → `phase4_*_green.log` |
| Kịch bản tay (widget test) | logout offline → state null + token xoá + detach queue còn; decrypt lỗi → queue error còn, không ghi đè; deep link không quyền → chặn | `phase4_auth_push_test`, `phase4_offline_test`, `phase4_notifications_parking_test` |

### Red → green
- p4-auth: `p4-auth_red.log` (compile error do thiếu API mới) → `p4-auth_green.log` 14/14; backend 6/6; full 216 PASS; analyze 0.
- p4-offline: `p4-offline_red.log` → `p4-offline_green.log` 29/29; full 216 PASS; analyze 0.
- p4-notif-parking: `p4-notif-parking_red.log` 4 pass/5 fail → `p4-notif-parking_green.log` 9/9; backend 3/3; full 216 PASS; analyze 0.
- p4-vetc-invoice: `p4-vetc-invoice_red.log` 10 fail/2 pass → `p4-vetc-invoice_green.log` 13/13; backend 3/3; full 216 PASS; analyze 0.

---

## 4. Quyết định & residual

- **PROJECT_FACTS chưa regenerate ở Phase 4**: snapshot 17:37:01 vẫn là mốc Phase 3 (Mobile 151, Backend 801/6980). Phase 4 làm tăng Mobile 151→216, Backend 801→813; số hiện hành ghi trong `logs/checkpoint/p4/final_*`; **Phase 6 sẽ regenerate facts và đồng bộ lại tài liệu** (hoặc sinh lại trước khi chốt báo cáo). Không sửa tay PROJECT_FACTS.
- `main.dart` vẫn `await OfflineDraftCipher.ensureInitialized()` không try/catch: keystore hỏng vĩnh viễn → app fail-fast khi khởi động (không âm thầm), chưa có màn hình lỗi khởi động — UX nằm ngoài scope Phase 4.
- Device-token TTL là **lazy prune** (khi register-token/send push); chưa thêm scheduler; `DEVICE_TOKEN_TTL_DAYS` chưa thêm vào `.env.example` (config default 30).
- Pint: 2 file cũ `PushNotificationService.php`/`DeviceTokenController.php` còn style debt có sẵn từ HEAD (không format toàn file để tránh nhiễu); file mới PASS.
- Chưa test thiết bị thật/FCM/Keystore thật — dùng mock theo spec; chưa có reviewer độc lập riêng.
- `flutter_test_config.dart` (mock secure storage toàn cục) đã sửa regression `navigation_badge_test` qua hành vi `restoreSession` chỉ reset badge khi có token cũ; file test này về nguyên trạng HEAD (không diff).

## 5. Đối chiếu Gate G4

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| `dart analyze` "No issues found!" exit 0 | PASS | `final_analyze.log` |
| `flutter test` 100% PASS | PASS | `final_flutter_test.log` (+216) |
| Test mới cho C-18/C-19 | PASS | `phase4_auth_push_test.dart` 14; `phase4_offline_test.dart` 29 |
| Kịch bản tay: logout offline → không còn push | PASS (widget test) | queue detach còn + token xoá; xem test |
| Kịch bản tay: lỗi decrypt → queue còn | PASS | storage read error + blob không ghi đè |
| Kịch bản tay: deep link không quyền → chặn | PASS | `isPayloadAllowed` gate test |

## 6. Bước tiếp theo

- G4 đạt → được phép sang **Phase 5 (UI/UX & accessibility)**.
- Nhớ regenerate `PROJECT_FACTS.md` và đồng bộ số test mới (216/813) ở Phase 6; cân nhắc thêm màn hình lỗi khởi động khi keystore unavailable.
