# KẾ HOẠCH NÂNG CẤP HỆ THỐNG THANH TOÁN BẾN XE KHÔNG DỪNG (CHUẨN MÔ HÌNH VETC & CÔNG NỢ B2B)

> **Mã kế hoạch:** `PLAN-VETC-UPGRADE-2026`  
> **Cơ sở thực tiễn:** Định hướng chuyên môn từ **TS. Phạm Trung Đức** (Phó TGĐ Công ty Cổ phần Bến xe Huế) ngày 06/11/2026.  
> **Mục tiêu:** Chuyển hóa toàn diện hệ thống thanh toán sang chuẩn **Thu phí Không dừng (VETC/ePass)**: Tự động hóa 100% nạp tiền VietQR, cấp hạn mức công nợ cho doanh nghiệp tuyến cố định, phân cấp tài khoản xe cá nhân vs đội xe.

---

## 🎯 CÁC TRỤ CỘT NÂNG CẤP CỐT LÕI

```
                                  HỆ THỐNG VETC BẾN XE HUẾ
                                              │
    ┌─────────────────────────┬───────────────┴───────────────┬─────────────────────────┐
    ▼                         ▼                               ▼                         ▼
[HẠN MỨC CÔNG NỢ]     [AUTO TOP-UP WEBHOOK]         [PHÂN CẤP TÀI KHOẢN]        [UI/UX THẺ VETC]
• Credit Limit B2B    • Nhận diện NAP <BIEN_SO>     • Cá nhân: 1 Xe = 1 Ví      • Giao diện xanh VETC
• Âm số dư hợp lệ     • Tự cộng tiền 1-2 giây       • Doanh nghiệp: N Xe = 1 Ví • Tra cứu số dư/hạn mức
• Chốt nợ cuối tháng  • Khử trùng lặp Idempotent    • Đổi xe / Thêm xe linh hoạt • Nút nạp QR tức thời
```

---

## 📋 BẢNG THEO DÕI TIẾN ĐỘ THỰC HIỆN (CHECKLIST)

### Giai đoạn 1: Thiết kế Cơ sở Dữ liệu & Cấu trúc Mô hình (Database & Models)
- [x] **1.1. Migration mở rộng bảng `fleet_wallets`**:
  - [x] Bổ sung trường `wallet_type`: `enum('personal', 'enterprise')` (Mặc định `enterprise`).
  - [x] Bổ sung trường `billing_type`: `enum('prepaid', 'postpaid')` (Trả trước hoặc Công nợ trả sau).
  - [x] Bổ sung trường `credit_limit`: `decimal(14, 2)` (Hạn mức công nợ được cấp, ví dụ: 20.000.000 đ - 50.000.000 đ).
  - [x] Bổ sung trường `billing_cycle`: `enum('daily', 'weekly', 'monthly')` (Kỳ chốt đối soát công nợ).
- [x] **1.2. Migration mở rộng bảng `fleet_wallet_transactions`**:
  - [x] Thêm các loại giao dịch mới: `credit_usage` (Sử dụng hạn mức nợ), `credit_settlement` (Thanh toán nợ định kỳ), `auto_topup` (Nạp tiền tự động qua Webhook).
  - [x] Bổ sung trường `reference_code`: Mã giao dịch ngân hàng / Mã phiên qua cổng để phục vụ kiểm toán đối chiếu.
- [x] **1.3. Cập nhật Model Eloquent & Business Logic**:
  - [x] Cập nhật Model `FleetWallet` với các helper methods: `isPostpaid()`, `isPrepaid()`, `isEnterprise()`, `isPersonal()`, `getAvailableBalanceAttribute()` ($Số\ dư\ khả\ dụng = Balance + CreditLimit$), `getUsedCreditAttribute()`, `canAfford(amount)`.
  - [x] Nâng cấp hàm `deduct()` và `topup()` trên `FleetWallet` hỗ trợ cả 2 mô hình Trả trước & Công nợ B2B và mã tham chiếu `reference_code`.
  - [x] Cập nhật Model `Vehicle`: Bổ sung `fleet_wallet_id`, quan hệ `fleetWallet()` và helper `getEffectiveWallet()`.

---

### Giai đoạn 2: Nâng cấp Động cơ Khấu trừ & Giám sát Cổng (Gate Deduction Engine)
- [x] **2.1. Cập nhật Thuật toán Trừ cước Không dừng (`GateMonitorController::processExitDeduction`)**:
  - [x] Nếu là ví **Trả trước (Prepaid)**: Kiểm tra $Balance \ge Fee$, trừ tiền bình thường; nếu thiếu báo lỗi cảnh báo vàng/đỏ.
  - [x] Nếu là ví **Công nợ (Postpaid)**: Kiểm tra $Balance - Fee \ge -CreditLimit$:
    - [x] Nếu hợp lệ: Cho phép trừ tiền (số dư âm hợp lệ), ghi nhận phiên thành công, tự động mở Barie 90°.
    - [x] Nếu vượt hạn mức ($Balance - Fee < -CreditLimit$): Chặn barie, kích hoạt cảnh báo `OVER_CREDIT_LIMIT`, hiển thị mã VietQR thanh toán cước lượt tại bốt.
- [x] **2.2. Bảo vệ Tranh chấp Dữ liệu (Pessimistic Locking)**:
  - [x] Đảm bảo cơ chế `lockForUpdate()` bao trọn cả logic kiểm tra hạn mức công nợ để chống gian lận khi nhiều xe cùng xuất bến.
- [x] **2.3. Cập nhật giao diện Dashboard Giám sát Cổng (Real-time Audit Trail)**:
  - [x] Bổ sung thẻ badge trạng thái: `TRẢ TRƯỚC` (Xanh dương) vs `CÔNG NỢ` (Tím nhạt).
  - [x] Cảnh báo trực quan khi xe thuộc diện công nợ đã sử dụng trên 80% hạn mức tín dụng.
  - [x] Bổ sung nút kịch bản mô phỏng số 6: `futa_over_credit` trực tiếp trên UI để demo phòng thi và nghiệm thu đồ án.

---

### Giai đoạn 3: Tự động hóa Nạp tiền Ví Tức thời qua VietQR Webhook (Instant Auto Top-up)
- [x] **3.1. Thiết kế Chuẩn Cú pháp Chuyển khoản (Transfer Syntax)**:
  - [x] Cú pháp nạp theo Biển số: `NAP 75B01234` hoặc `NAP 75B-012.34`.
  - [x] Cú pháp nạp theo Mã ví: `NAP VETC_HTX_03`, `NAP VETC_TQD_02`, `NAP VETC_FUTA_01`.
- [x] **3.2. Xây dựng API Webhook Ngân hàng (`/api/v1/webhook/banking-ipn` & `/api/v1/payment/webhook`)**:
  - [x] Nhận dữ liệu biến động số dư (Payload chuẩn Napas 247 / Casso / SeABank / Vietcombank / PayOS).
  - [x] Bộ parser Regex thông minh: Trích xuất Biển số xe hoặc Mã ví từ nội dung chuyển khoản `content` / `description`.
  - [x] Xử lý an toàn Idempotent: Kiểm tra `reference_code` (`transaction_id` ngân hàng) để chống nạp trùng lặp tuyệt đối.
  - [x] Tự động cộng tiền vào ví trong DB Transaction với Pessimistic Lock và tạo lịch sử giao dịch tức thời (< 1 giây).
  - [x] Tự động phân định `credit_settlement` (nếu ví công nợ đang có dư nợ âm) vs `auto_topup` (trả trước hoặc ví dương).
- [x] **3.3. Trình giả lập Thanh toán (Bank Transfer Simulator)**:
  - [x] API Endpoint `POST /api/v1/payment/simulate-transfer` cho phép bắn Webhook mô phỏng không cần tiền thật.
  - [x] Modal UI "⚡ Giả Lập Ngân Hàng Báo Tiền Về" tích hợp trực tiếp trên trang Giám sát Cổng (`/admin/gate-monitor`) với các nút nạp mẫu nhanh (FUTA, Tân Quang Dũng, HTX Huế) phục vụ bảo vệ đồ án.

---

### Giai đoạn 4: Phân hệ Báo cáo Đối soát Công nợ Doanh nghiệp (`/admin/fleet/reconciliation`)
- [ ] **4.1. Cập nhật Thuật toán Cân đối Sổ cái Doanh nghiệp**:
  - [ ] Hiển thị rõ ràng 4 chỉ số tài chính:
    1. *Hạn mức công nợ được cấp (Credit Limit)*
    2. *Số dư / Dư nợ hiện tại (Current Balance / Outstanding Debt)*
    3. *Hạn mức khả dụng còn lại (Available Credit)*
    4. *Tổng cước phát sinh trong kỳ cần quyết toán (Billing Amount)*
- [ ] **4.2. Biểu mẫu Đối soát A4 Chuẩn Doanh nghiệp**:
  - [ ] Bổ sung mục "Phương thức thanh toán: Hạn mức công nợ trả sau" vào đầu biên bản.
  - [ ] Bảng tổng hợp dòng tiền chốt kỳ gửi đại diện nhà xe và Ban Giám đốc Bến xe Huế ký duyệt.
- [ ] **4.3. Xuất file Excel / PDF Đối soát Công nợ**:
  - [ ] Xuất bảng kê chi tiết toàn bộ lượt xe ghi nợ trong tháng kèm thời gian, cước phí và trạng thái thanh toán.

---

### Giai đoạn 5: Nâng cấp Cổng Tra cứu Thẻ VETC Bến xe Huế (`/tra-cuu-thanh-toan`)
- [ ] **5.1. Thiết kế lại Thẻ Định danh Phương tiện phong cách VETC**:
  - [ ] Tông màu nhận diện Xanh lá cây - Trắng thương hiệu VETC (như ảnh thực tế Thầy Đức gửi).
  - [ ] Hiển thị Biển số xe dập nổi, Chip RFID UHF ID, Mã tài khoản giao thông.
  - [ ] Hiển thị thanh tiến trình hạn mức công nợ (Credit Progress Bar) trực quan.
- [ ] **5.2. Widget Quét VietQR Nạp tiền Thông minh**:
  - [ ] Sinh mã QR kèm sẵn cú pháp nạp tiền chuẩn xác (`NAP <BIEN_SO>`), người dùng quét bằng app ngân hàng là điền sẵn toàn bộ thông tin.
  - [ ] Trạng thái lắng nghe thời gian thực: Khi tiền vào tài khoản, thẻ VETC trên màn hình tự động nhảy số dư kèm hiệu ứng chúc mừng thành công.
- [ ] **5.3. Tab Lịch sử Qua Cổng & Hóa đơn Điện tử**:
  - [ ] Liệt kê chi tiết các lần ra vào bến, số tiền đã trừ, tải biên lai điện tử từng lượt.

---

### Giai đoạn 6: Kiểm thử Tự động Toàn diện (Automated Testing & QA)
- [ ] **6.1. Unit & Feature Test cho Nghiệp vụ Công nợ**:
  - [ ] Test ca xe công nợ qua cổng với số dư âm trong hạn mức -> Thành công, Barie mở.
  - [ ] Test ca xe công nợ vượt hạn mức tín dụng -> Bị chặn, sinh cảnh báo quá hạn mức.
- [ ] **6.2. Feature Test cho Webhook Nạp tiền Ngân hàng**:
  - [ ] Test webhook nạp đúng cú pháp biển số xe -> Số dư tăng chính xác.
  - [ ] Test webhook gửi lại cùng một giao dịch (Idempotency) -> Không bị cộng tiền 2 lần.
  - [ ] Test webhook nội dung không hợp lệ -> Bỏ qua an toàn, ghi log cảnh báo.
- [ ] **6.3. Đảm bảo Bộ kiểm thử đạt 100% Green (Mục tiêu: 30+ tests, 200+ assertions)**.

---

## 📅 LỊCH TRÌNH DỰ KIẾN (TUẦN 6)

| Ngày | Hạng mục công việc trọng tâm | Kết quả bàn giao (Deliverable) |
| :--- | :--- | :--- |
| **Ngày 1 - 2** | Triển khai CSDL & Động cơ Công nợ (Giai đoạn 1 & 2) | Migration, Model helper, Logic trừ nợ tại bốt |
| **Ngày 3** | Triển khai Auto Top-up Webhook VietQR (Giai đoạn 3) | API Webhook, Parser cú pháp, Simulator demo |
| **Ngày 4** | Nâng cấp Biên bản Đối soát Kế toán & Excel (Giai đoạn 4) | Biểu mẫu đối soát công nợ chuẩn Bến xe Huế |
| **Ngày 5** | Nâng cấp Giao diện Thẻ VETC Tra cứu (Giai đoạn 5) | Giao diện thẻ VETC, QR nạp tiền động |
| **Ngày 6** | Viết Test tự động & Chạy thử nghiệm toàn hệ thống | 100% Test case passed |
| **Ngày 7** | Gửi video demo & Báo cáo kết quả lại cho TS. Phạm Trung Đức | Hoàn tất mục tiêu Tuần 6 |
