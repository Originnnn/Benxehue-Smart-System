# VETC Wallet Top-up Hardening — Design

**Ngày:** 2026-12-18  
**Phạm vi:** `kiosk_rental/` (FleetWallet, webhook ngân hàng, API mobile), `mobile_app/` (vòng nạp VietQR), tài liệu API/kiến trúc liên quan.  
**Điều kiện:** Người dùng yêu cầu dùng `/goal`, tự mô tả yêu cầu và hoàn thành; không chờ phê duyệt từng bước.

## Mục tiêu

1. Một QR nạp tiền chỉ có thể ghi có vào đúng ví đã chọn; không nhận biển số/mã ví khác do client chèn.
2. Mỗi IPN ngân hàng được lưu bền trước khi xử lý; khóa idempotency toàn cục theo mã giao dịch ngân hàng; trùng mã khác nội dung phải bị từ chối, không trả thành công giả.
3. Mỗi lần nạp là một đơn (`wallet_topup_orders`) có mã riêng, số tiền, ví, hạn dùng; webhook tất toán đúng đơn; mobile poll trạng thái đơn thay vì đoán theo giao dịch mới nhất/chênh lệch số dư.
4. Trường hợp không thể tự tất toán (sai số tiền, quá hạn, ví không hoạt động, đơn đã trả nhưng phát sinh giao dịch mới) được lưu ở trạng thái cần đối soát, không mất dữ liệu.
5. Race cạn ví trong luồng tự động trừ cước tại cổng trả về trạng thái chờ thanh toán thay vì ném lỗi 500.

## Phương án

- **A — Chỉ vá heuristic mobile:** giữ webhook cộng trực tiếp và tiếp tục đoán theo số dư/giao dịch mới nhất. Rẻ nhưng không giải quyết được việc không có mã tương quan, dễ báo nhầm hoặc bỏ sót; đã loại.
- **B — Top-up order + IPN inbox (chọn):** thêm bảng đơn nạp và hộp thư IPN; QR mới nhúng mã đơn duy nhất; webhook khóa/tất toán đơn rồi mới cộng ví; mobile poll trạng thái đơn. Đáp ứng cả truy vết, idempotency và xác nhận; vẫn giữ đường nạp trực tiếp cũ ở chế độ tương thích với phân giải chính xác, không fuzzy.
- **C — Thay toàn bộ bằng cổng thanh toán ngoài:** đúng chuẩn lâu dài nhưng vượt phạm vi, yêu cầu hợp đồng/khóa và thay đổi giao diện lớn; loại.

## Thiết kế chọn

### `wallet_topup_orders`

- `topup_code` unique (`TOPUP_<ULID>`), `fleet_wallet_id`, `user_id` (người tạo), `amount decimal(14,2)`, `status` (`pending|paid|expired|review|cancelled`), `expires_at`, `paid_at`, `external_transaction_id` nullable, `wallet_transaction_id` nullable.
- Tạo đơn qua `WalletTopupService::createTopupOrder()`; `transfer_syntax` là `NAP <topup_code>`. Không dùng biển số trong QR nạp mới.
- Hạn dùng mặc định 300 giây, cấu hình `bank.wallet_topup_ttl_seconds`.
- API tạo QR cũ vẫn giữ URL `/topup-qr` để tương thích nhưng trả payload có `topup_code`, `expires_at`, `status`; `wallet_code`/`operator_name` vẫn có để UI hiển thị.
- `GET /fleet/topup-orders/{topupCode}` trả `order` (gồm trạng thái đã áp dụng hết hạn phía server) + `wallet` tóm tắt. Nhà xe chỉ xem đơn ví mình; admin được xem; staff không.

### `bank_ipn_events`

- `external_transaction_id` unique toàn cục, `bank_content`, `amount`, `status` (`received|processed|review|failed`), trạng thái HTTP và response JSON đã trả, `wallet_topup_order_id`/`fleet_wallet_id`/`wallet_transaction_id`, `raw_payload`, `error_message`, `processed_at`.
- Webhook ví ghi inbox trước; nếu mã đã có thì so khớp số tiền + nội dung chuẩn hóa. Cùng nội dung trả response đã lưu (successful → `idempotent_duplicate`), khác nội dung trả 409.
- Mọi nhánh không thể tự cộng tiền (mã không tồn tại, ví khóa, quá hạn, sai tiền, đơn đã trả) được lưu event `review` và trả mã lỗi tương ứng; không xóa dấu vết.
- Chỉ nhánh nạp ví dùng inbox trong giai đoạn này; các nhánh hóa đơn/lượt cổng giữ nguyên để giới hạn rủi ro hồi quy.

### Tất toán

- Trong một transaction: lock IPN event → lock order → kiểm tra pending + chưa hết hạn + đúng amount → gọi `FleetWallet::topup()` với reference xác định theo đơn → đánh dấu order `paid`, event `processed`.
- Hai IPN khác mã cùng một đơn: IPN đầu cộng tiền; IPN sau thấy đơn đã paid → event `review`, không cộng trùng.
- Cùng mã IPN toàn cục: inbox unique chặn trước khi chạm ví, kể cả hai ví khác nhau.
- Đường legacy `NAP <wallet_code|plate>` vẫn được xử lý chính xác (bỏ fallback `operator_name LIKE`), ghi inbox nhưng không có order.
- `WalletTopupService::resolveLegacyWalletExact()` chỉ nhận mã ví chính xác hoặc biển số chuẩn hóa chính xác; không đoán tên nhà xe.

### Mobile

- `VietQrPayload` nhận thêm `topupCode`, `expiresAt`, `status`.
- `VetcRepository.pollTopupOrder(topupCode)` gọi endpoint trạng thái đơn; model `VetcTopupOrder` đọc `order`.
- Bỏ baseline/heuristic `VetcTopupConfirmation`; đơn `paid` mới báo thành công; `expired|cancelled` thì dừng poll và ẩn QR (hiện CTA tạo mã mới); `review` hiện thông báo cần đối soát, không báo thành công.
- Countdown chỉ để hiển thị; khi về 0 gọi kiểm tra server một lần cuối, trạng thái hết hạn do server trả quyết định.
- Gọi tạo QR nạp luôn qua endpoint fleet theo `walletId` khi người dùng là owner; không gửi `plate_number` lên server.

### Xử lý race cổng ra

- `FleetWallet::deduct()` giữ nguyên; các điểm gọi trong Camera/RFID/Offline bắt `RuntimeException` khi hết tiền/khóa ví để không làm rollback toàn bộ và giữ phiên `pending`. Không che lỗi bằng cách cộng/trừ sai sổ.

## Kiểm thử chấp nhận

- Tạo QR với `plate_number` của ví khác: order vẫn thuộc ví mình và syntax không chứa biển số kia.
- Cùng một `transaction_id` ngân hàng cho hai ví: lần hai 409, ví hai không đổi số dư.
- Cùng `transaction_id` cùng nội dung: idempotent_duplicate, một lần cộng.
- Order sai số tiền/ví khóa/quá hạn/đã trả: event `review`, đúng trạng thái/HTTP, không cộng trùng.
- API trạng thái đơn: owner xem được; fleet khác 403; order hết hạn được server đánh dấu `expired`.
- Mobile: parse payload có `topup_code`; poll trả `paid` mới success; `expired` ẩn QR; `review` không báo thành công.
- Regression: topup legacy qua biển số/mã ví vẫn hoạt động; lookup VETC không tạo QR trước; không có fuzzy operator cho tiền vào.

## Ngoài phạm vi

- Không thay payment gateway, không tích hợp VETC/ePass quốc gia, không xây UI admin đối soát đầy đủ trong cùng thay đổi; dữ liệu `review` đủ để xử lý tiếp.
- Không thay đổi nhánh thanh toán hóa đơn/hợp đồng/lượt cổng ngoài việc giữ nguyên hành vi.
