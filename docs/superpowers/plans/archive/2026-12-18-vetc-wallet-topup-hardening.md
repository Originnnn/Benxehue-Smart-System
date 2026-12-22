# VETC Wallet Top-up Hardening — Plan

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Mục tiêu:** Khắc phục các lỗi Critical/Important đã nêu trong `docs/superpowers/specs/2026-12-18-vetc-wallet-topup-hardening-design.md`.

**Kiến trúc:** `wallet_topup_orders` + `bank_ipn_events` + `WalletTopupService` + API trạng thái đơn; mobile poll theo đơn.

**Stack:** Laravel/PHPUnit/SQLite memory; Flutter/Riverpod/Dart test.

## Task 1 — Backend regression tests

**Files:** tạo `kiosk_rental/tests/Feature/VetcWalletTopupFlowTest.php`.

- [x] Viết test thất bại cho: biển số ví khác không làm lệch đích; order đúng tiền → paid/cộng ví; sai tiền/quá hạn/đã trả → review; trùng mã IPN khác nội dung → 409, không cộng trùng; trùng cùng nội dung → idempotent; legacy direct còn chạy; status owner/other fleet; ví bị khóa → event review.
- [x] Chạy `php artisan test tests/Feature/VetcWalletTopupFlowTest.php` — xác nhận đỏ đúng thiết kế (bảng/model/endpoint chưa có).

## Task 2 — Schema + model + service

**Files:** migration mới, `WalletTopupOrder`, `BankIpnEvent`, `WalletTopupService`, `config/bank.php`.

- [x] Thêm migration `wallet_topup_orders`, `bank_ipn_events` với unique/khóa ngoại/index.
- [x] Cài model/casts/relations/constants.
- [x] `WalletTopupService`: tạo order + QR; resolve legacy exact; xử lý IPN inbox (claim/conflict), tất toán, trạng thái hết hạn; format order.
- [x] Chạy test Task 1 dần dần đến khi xanh.

## Task 3 — Controller, route, webhook, race cổng

**Files:** `FleetMobileController`, `VetcPublicApiController`, `PaymentWebhookController`, `routes/api.php`, `RfidEventProcessor`, `CameraEventProcessor`.

- [x] `FleetMobileController`: thêm status endpoint; topup tạo order; bỏ pre-generate QR khỏi get detail; bỏ nhận `plate_number`.
- [x] `VetcPublicApiController`: lookup bỏ `topup_qr`; topup resolve exact và tạo order.
- [x] `PaymentWebhookController`: nhánh ví delegate `WalletTopupService`; giữ nguyên nhánh merchant/passage.
- [x] Bắt `RuntimeException` trong các settlement VETC của Camera/RFID để giữ pending; thêm test race hết tiền.
- [x] Chạy các test liên quan.

## Task 4 — Mobile

**Files:** `vetc_models.dart`, `vetc_repository.dart`, `vietqr_topup_sheet.dart`, `vetc_card_screen.dart`, fake/test liên quan.

- [x] Thêm `VetcTopupOrder`; bỏ heuristic `VetcTopupConfirmation`.
- [x] `pollTopupOrder` + parse payload order; endpoint trạng thái.
- [x] `_generateQr` luôn tạo order; poll trạng thái; hết hạn/ review/ paid hiển thị đúng; ẩn QR khi hết hạn; không gửi plate.
- [x] Sửa fake repository trong `widget_test.dart`; thay test heuristic cũ bằng test order; thêm test parse.
- [x] Chạy `flutter test` các file liên quan, `flutter analyze`.

## Task 5 — Docs + Archify + verification

- [x] Cập nhật `ARCHITECTURE.md`, hướng dẫn triển khai mobile, README nếu còn mô tả public không đăng nhập.
- [x] Tạo/cập nhật sơ đồ Archify cho workflow nạp tiền (nếu CLI sẵn sàng), ghi receipt.
- [x] Chạy backend targeted + full test tương ứng; mobile test + analyze; rà diff; báo cáo bằng chứng.
