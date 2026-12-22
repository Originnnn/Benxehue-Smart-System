# KỊCH BẢN DEMO BẢO VỆ ĐỒ ÁN TỐT NGHIỆP VKU (bản trung thực — cập nhật 22/12/2026)
## THỜI LƯỢNG: 05–10 PHÚT — PHƯƠNG ÁN CHÍNH: DEMO MÔ PHỎNG TRÊN PHẦN MỀM

* **Đề tài:** Hệ thống Bến xe Thông minh kết hợp RFID và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế
* **Sinh viên trình bày:** Võ Văn Hưng (22IT126 - 22SE1)
* **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra); chưa cần hỗ trợ bến khác/đa bến trong đợt này.

> **PHẠM VI & GIỚI HẠN — phải nói rõ khi demo:** Đây là **kịch bản demo mô phỏng** trên phần mềm với dữ liệu test/bộ giả lập; **không cần mạng Internet, không cần camera/đầu đọc/relay thật**. Đồ án là **nguyên mẫu nghiên cứu**: đã kiểm thử phần mềm và thực nghiệm phòng thí nghiệm; **chưa lắp đặt thực địa, chưa nghiệm thu vận hành tại bến xe**. Không tuyên bố đạt ≥98% đọc đúng, 1.000 lượt/bến, 99.9% sẵn sàng hay 100% chính xác; **chưa có cảm biến an toàn** (radar chống hạ cần, vòng từ, nút khẩn), chưa có 4 làn/2 bến, chưa tích hợp HikCentral; hợp đồng vận tải định kỳ (P2) **đã triển khai phần mềm API-only** (22 test) nhưng chưa có UI Blade, dữ liệu mẫu mô phỏng, chưa thực địa; P3 chỉ ở mức thiết kế.  
> **Tài liệu đi kèm (đọc trước khi demo):** `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md` — Q&A hội đồng, kịch bản demo chi tiết, phương án dự phòng không mạng/không hardware.  
> **Số liệu kiểm thử (nguồn máy sinh `docs/reports/PROJECT_FACTS.md`, cập nhật 22/12/2026 — mốc đo và trạng thái working tree xem đầu facts):** **Backend 801 passed / 6.980 assertions; Mobile 151 tests passed; AI 178 tests OK; Edge 148 tests OK (6 bộ)** — tổng 1.278 ca. Không dùng số test cũ trong bản thảo trước hay “100% Green/120Hz”. Số liệu AI: holdout đêm 47 ảnh/17 xe đạt mAP@0.5 93,50% / recall 93,62% / precision 100%; 3 seed 87,80% ± 6,65 (`docs/AI_SERVICE_EVAL.md`); **chưa tuyên bố đạt ≥98% thực địa**.

---

## PHƯƠNG ÁN A (KHUYẾN NGHỊ) — DEMO LÕI CỔNG BẰNG MÔ PHỎNG (~8 PHÚT)

> Mục tiêu: đi đủ chuỗi **event camera → fusion → phiên**, **mismatch → HOLD**, **VietQR/VETC → mở làn ra**, **offline → làn ra giữ đóng**. Mọi bước là **mô phỏng**; nói rõ “đây là dữ liệu mô phỏng, phần cứng thực địa chưa lắp đặt”.

**Chuẩn bị (không cần mạng/hardware):**
1. Cách an toàn nhất: mở terminal tại thư mục gốc, chạy trước và lưu log:
   - `cd kiosk_rental; php artisan test --filter="ServiceFeeStateConsistencyTest|GatePaymentExceptionTest|ServiceFeeCalculatorTest|GateMonitorTest"`
   - `cd ai_service; python -m unittest test_alpr -q`
   - `python -m unittest scripts.test_review_alpr_dead_letters -q` (13 test — log `logs/p1-edge/task2-green.log`)
2. Nếu chiếu được web local: `APP_ENV=local` (hoặc `GATE_SIMULATION_ENABLED=true`), đăng nhập admin, mở `/admin/gate-monitor`. **Không** bật relay thật/auto-close; nếu relay không chạy, chỉ trình bày trạng thái/phiên — phần “mở barie” là mô phỏng.
3. KHÔNG đổi `enabled_gate_types`, `allow_close_actions`, `auto_close.enabled`; không gọi ngân hàng/relay thật.

| Phút | Thao tác (mô phỏng) | Kết quả kỳ vọng | Lời thoại/ghi chú |
|---|---|---|---|
| **01** | Kịch bản **“Xe FUTA vào bến (khớp RFID & Camera)”** (`futa_verified`) — hoặc test `GateMonitorTest`/`CameraEventApiTest`. | Sự kiện RFID + camera → fusion `VERIFIED` → **phiên vào** (`vehicle_entries_exits`, `exit_time=NULL`, `payment_status=pending`); barie mô phỏng mở. | “Đây là dữ liệu mô phỏng: event camera → fusion → phiên. Chưa có camera thật tại cổng.” |
| **02** | Kịch bản **“Cảnh báo tráo thẻ”** (`mismatch_alert`): thẻ FUTA `75B01234`, camera đọc `43A56789`. | Fusion `MISMATCH`; **HOLD** — barie giữ đóng, cảnh báo trực ban, không tự mở. | “ANPR không tự quyết định; mismatch là HOLD.” |
| **03** | Chạy test `ServiceFeeStateConsistencyTest` (3 test mismatch): `test_no_entry_mismatch_session_hides_vietqr_until_manual_review`, `test_vietqr_webhook_rejects_mismatch_session_and_does_not_open_out_barrier`, `test_staff_confirm_payment_resolves_mismatch_session_after_review`. | Phiên mismatch không có lượt vào: **không sinh VietQR**; webhook trả **409**, không mở barie; trực ban đối chiếu tay (**manual review**) rồi `confirm` mới xử lý. | “Đây là P0 — chốt bằng kiểm thử phần mềm, chưa thực địa.” |
| **04** | Kịch bản **“Xe FUTA ra bến — trừ ví VETC”** (`futa_exit_vetc`): `75B01234`, ví `VETC_FUTA_01`. | Tính **phí dịch vụ xe ra vào bến (đã gồm VAT)** theo biểu giá 19/12; trừ ví; `paid`; barie mô phỏng mở. | “Luồng VETC mô phỏng, không có giao dịch thật.” |
| **05** | Kịch bản **“Xe vãng lai ra bến — VietQR”** (`guest_exit_vietqr`): `75A12345` chưa thanh toán. | Hiển thị VietQR; **barie vẫn đóng** (`pending`). Sau xác nhận thanh toán (giả lập chuyển khoản/webhook; test `VietQrPaymentTest`/`BankingWebhookTest`) → `paid`, mở làn ra (mô phỏng). | “Thanh toán xong mới mở; chưa gọi ngân hàng thật.” |
| **06** | Offline: chạy `ai_service/test_alpr.py` (whitelist TTL) và test bridge offline-exit-hold. | Snapshot quá hạn → `DENY_STALE_WHITELIST`; làn ra offline mặc định **giữ đóng** (`RFID_OFFLINE_ALLOW_EXIT` tắt). | “Đây là kiểm thử phần mềm; chưa diễn tập mất mạng thực địa.” |
| **07** | Chốt: chiếu Bảng 3.13 “Đối chiếu định hướng doanh nghiệp” / slide “nguyên mẫu – chưa thực địa”. | Nêu rõ: P2 hợp đồng vận tải định kỳ đã có **phần mềm API-only + 22 test** (dữ liệu mô phỏng, chưa thực địa); coverage theo ngày xe ra; IPN contract (có/không `S<id>`) → 409 + exception `overpayment` expected 0, hoàn tiền thủ công; P3 design-only. Khoảng cách còn lại: 4 làn/2 bến, radar an toàn, HikCentral, ≥98%/1.000 lượt — **hướng phát triển/tiêu chuẩn tương lai**, chưa đạt. | “Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.” |

**Nếu không chiếu được web:** chỉ dùng test (cách 1). **Nếu không chạy được test lúc bảo vệ:** dùng log đã lưu trong `logs/report/` + ảnh chụp, nói rõ “log chạy ngày …”, không nói là chạy trực tiếp. Chi tiết + câu hỏi hội đồng: xem `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md`.

---

## PHƯƠNG ÁN B — DEMO ỨNG DỤNG DI ĐỘNG (05 PHÚT; chỉ khi có thiết bị/emulator và máy chiếu)

* **Chuẩn bị:** điện thoại Xiaomi Redmi Note 12 (hoặc emulator) + web local; mở sẵn ứng dụng `Bến xe Huế VETC`. Nếu không có mạng LAN, dùng Phương án A. Đây là **demo phần mềm**, không phải nghiệm thu thực địa.

```mermaid
journey
    title HÀNH TRÌNH DEMO 5 PHÚT (phần mềm, không phải thực địa)
    section 1. VETC & VietQR
      Tra cứu Thẻ VETC 3D không mật khẩu: 5: Sinh viên
      Mở Bottom Sheet nạp VietQR động Napas 247: 5: Hội đồng
    section 2. Tác nghiệp Nhân viên
      Ghi chỉ số điện nước Kiosk MB-0017: 5: Sinh viên
      Mở barie khẩn cấp 2 làn & Audit Log: 5: Hội đồng
    section 3. Tiểu thương Kiosk
      Xem mặt bằng quầy Kiosk FNB-0019: 4: Sinh viên
      Hóa đơn điện nước & Giải trình vi phạm: 5: Hội đồng
    section 4. Lộ trình Triển khai
      Giải trình chiến lược 2 pha xe máy & xe khách: 5: Doanh nghiệp & GVHD
```

---

### PHÚT 01: TRA CỨU NHANH THẺ VETC & NẠP QUỸ VIETQR (KHÔNG CẦN ĐĂNG NHẬP)
* **Thao tác:**
  1. Tại màn hình Welcome, bấm vào chip gợi ý nhanh **`VETC_FUTA_01`**.
  2. Bấm nút **"Xem Thẻ VETC & Nạp VietQR"**.
* **Lời thoại thuyết trình:**
  > *"Kính thưa Hội đồng, đây là phân hệ phục vụ tài xế và chủ phương tiện tra cứu tức thời tại hiện trường mà không cần nhớ mật khẩu tài khoản. Màn hình hiển thị Thẻ ảo VETC 3D của Công ty Xe khách Phương Trang (FUTA) với hạn mức công nợ B2B trả sau 50 triệu đồng. Cơ chế bảo mật tự động ẩn số điện thoại đại diện để bảo vệ quyền riêng tư cá nhân theo Nghị định 13.*
  > 
  > *Khi tài xế bấm nút **Nạp VietQR**, hệ thống phát sinh mã QR động chuẩn Napas 247 liên kết tài khoản Vietcombank của Bến xe Huế kèm cú pháp định danh `NAP VETC_FUTA_01` (mô phỏng trên phần mềm; chưa có giao dịch ngân hàng thật trong buổi demo)."*

---

### PHÚT 02: PHÂN HỆ ĐIỀU HÀNH NHÀ XE (ROLE FLEET)
* **Thao tác:**
  1. Bấm Back về màn hình Welcome.
  2. Bấm nút **"Điền Demo Nhà xe FUTA"** $\rightarrow$ Bấm **"Đăng nhập Sanctum"**.
* **Lời thoại thuyết trình:**
  > *"Khi đại diện nhà xe FUTA đăng nhập chính thức bằng tài khoản Sanctum, hệ thống tự động phân quyền theo vai trò (RBAC). Nhà xe có thể quản lý danh sách đội xe của mình, theo dõi hạn mức công nợ khả dụng, lịch sử các lượt thông xe qua cổng và chủ động nạp thêm tiền vào ví đội xe. Đây là dữ liệu demo phục vụ trình diễn."*

---

### PHÚT 03: TÁC NGHIỆP HIỆN TRƯỜNG BẾN BÃI (ROLE STAFF OPS)
* **Thao tác:**
  1. Bấm nút Đăng xuất $\rightarrow$ Bấm nút **"Điền Demo Nhân viên"** $\rightarrow$ Bấm **"Đăng nhập"**.
  2. Bấm **"MỞ BẢN ĐIỀU KHIỂN TÁC NGHIỆP"**.
  3. Bấm vào **"Ghi Chỉ Số Điện & Nước"** $\rightarrow$ Nhập `MB-0017` $\rightarrow$ Bấm **"Tìm"**.
  4. Gõ thử số điện mới (ví dụ: `1600`) $\rightarrow$ Chỉ tay vào thanh Bottom Bar tự động tính tiền.
  5. Bấm Back $\rightarrow$ Chọn **"Giám Sát Cổng Bến"** $\rightarrow$ Bấm **"Mở Barie Cổng Vào Khẩn Cấp"** $\rightarrow$ Xuất hiện hộp thoại chọn lý do can thiệp.
* **Lời thoại thuyết trình:**
  > *"Đây là công cụ hỗ trợ nhân viên bến bãi tác nghiệp thực địa ngoài trời:
  > - Thứ nhất, công tác ghi chỉ số điện nước cuối tháng cho 26 quầy ki-ốt được số hóa: Chỉ cần gõ mã Kiosk `MB-0017`, thông tin hợp đồng và công tơ cũ được tải về. Khi nhân viên nhập chỉ số mới, hệ thống **tự động tính tiền điện nước theo thời gian thực** và hỗ trợ chụp ảnh đồng hồ làm minh chứng.
  > - Thứ hai, màn hình Giám sát Cổng bến hiển thị trạng thái 2 làn xe. Trong trường hợp khẩn cấp (như xe cứu thương 115, xe cứu hỏa), nhân viên dùng nút mở khẩn cấp từ xa. Hệ thống yêu cầu xác nhận 2 bước và ghi nhận nhật ký an ninh (Audit Log) để chống lạm quyền. **Lưu ý:** đây là lệnh mô phỏng trên phần mềm, chưa có barie thật tại cổng."*

---

### PHÚT 04: PHÂN HỆ TIỂU THƯƠNG THUÊ KIOSK (ROLE MERCHANT HUB)
* **Thao tác:**
  1. Bấm Back về màn hình chính $\rightarrow$ Đăng xuất $\rightarrow$ Bấm nút **"Điền Demo Tiểu thương"** $\rightarrow$ Bấm **"Đăng nhập"**.
  2. Bấm **"MỞ BẢN ĐIỀU KHIỂN TIỂU THƯƠNG"**.
  3. Mở mục **"Mặt Bằng & Hợp Đồng Kiosk"** $\rightarrow$ Mở mục **"Hóa Đơn Điện Nước & VietQR"**.
* **Lời thoại thuyết trình:**
  > *"Đối với các tiểu thương thuê ki-ốt kinh doanh tại Bến xe Huế, ứng dụng cung cấp kênh quản lý minh bạch: Tiểu thương theo dõi được diện tích mặt bằng, hợp đồng thuê quầy `FNB-0019`, nhận thông báo hóa đơn điện nước hàng tháng và quét mã VietQR thanh toán tiền điện nước ngay trên điện thoại mà không cần mang tiền mặt lên phòng kế toán."*

---

### PHÚT 05: TỔNG KẾT & LỘ TRÌNH TRIỂN KHAI THỰC TẾ VỚI DOANH NGHIỆP
* **Thao tác:** Chiếu slide tóm tắt lộ trình 2 pha (và Bảng 3.13 đối chiếu định hướng doanh nghiệp).
* **Lời thoại thuyết trình:**
  > *"Kính thưa Quý Thầy Cô Hội đồng, hệ sinh thái phần mềm từ Web Admin, AI Service đến Mobile App đã được kiểm thử tự động; **kết quả chốt theo báo cáo `PROJECT_FACTS` (bản cập nhật 22/12/2026)**: **Backend 801 passed / 6.980 assertions; Mobile 151 tests passed; AI 178 tests OK; Edge 148 tests OK — tổng 1.278 ca kiểm thử tự động**. Ứng dụng đã được đóng gói Release APK và chạy thử trên thiết bị Xiaomi Redmi Note 12 Pro 5G. **Đây là kiểm thử phần mềm và test-drive, chưa phải nghiệm thu thực địa; chưa có số đo FPS/tần số quét được lưu.***
  > 
  > *Về triển khai thực tế, theo trao đổi với Ban Giám đốc Công ty Cổ phần Bến xe Huế, dự án áp dụng chiến lược **Triển khai thí điểm 2 phân kỳ**:*
  > - ***Phân kỳ 1:** Lắp đặt thí điểm Camera AI và RFID tại **Lối đi xe máy dành cho cán bộ công nhân viên bến xe** để kiểm soát an ninh, đánh giá độ bền ngoài trời xứ Huế và kiểm thử quy trình vận hành nội bộ.*
  > - ***Phân kỳ 2:** Sau khi công ty nghiệm thu Phân kỳ 1, mở rộng lắp đặt tại **02 Làn xe khách Cổng chính**, hướng tới mục tiêu thông xe dưới 2 giây và tự động trừ ví VETC.*
  > 
  > *Đồ án là **nguyên mẫu nghiên cứu**: chưa lắp đặt thực địa, chưa có cảm biến an toàn (radar chống hạ cần), chưa có 4 làn/2 bến, chưa tích hợp HikCentral, chưa có hợp đồng vận tải định kỳ thực địa (P2 mới triển khai phần mềm API-only, 22 test, dữ liệu mẫu mô phỏng, chưa có UI Blade) và **chưa đạt tiêu chí ≥98% / 1.000 lượt**. Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đây là khoảng cách và lộ trình.*
  > 
  > *Em xin trân trọng cảm ơn Quý Thầy Cô và kính mời Hội đồng đặt câu hỏi đóng góp cho đề tài!"*

---

### MẸO GHI ĐIỂM KHI BẢO VỆ:
1. **Tự tin về tính thực tiễn nhưng trung thực:** bạn đã có ứng dụng chạy trên máy thật, bộ kiểm thử phần mềm và bộ giả lập mô phỏng; **không nói quá** thành đã nghiệm thu thực địa/đạt 98%. Khi nói “mở barie” trong demo, nói rõ “mô phỏng”.
2. **Khi Thầy Cô hỏi về phần cứng/an toàn/4 làn/HikCentral/98%:** trả lời theo `docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md` — nêu rõ chưa có, đang là hướng phát triển/tiêu chuẩn tương lai. Không nhận “đã làm” những gì chưa có bằng chứng.
3. **Khi Thầy Cô hỏi số test:** dẫn `docs/reports/PROJECT_FACTS.md` (máy sinh, mốc chốt baseline) — không đọc số test cũ trong bản thảo trước.
