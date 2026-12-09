# KỊCH BẢN DEMO THỰC CHIẾN BẢO VỆ ĐỒ ÁN TỐT NGHIỆP VKU
## THỜI LƯỢNG: 05 PHÚT — THIẾT BỊ: ĐIỆN THOẠI XIAOMI REDMI NOTE 12 & WEB PORTAL

* **Đề tài:** Hệ thống Bến xe Thông minh kết hợp RFID và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế
* **Sinh viên trình bày:** Võ Văn Hưng (22IT126 - 22SE1)
* **Chuẩn bị trước buổi bảo vệ:**
  1. Máy tính kết nối cùng mạng Wi-Fi với điện thoại (hoặc cắm cáp ADB đã reverse port 8000).
  2. Bật màn hình máy chiếu phản chiếu điện thoại qua phần mềm (Scrcpy / Vysor / Cast màn hình) hoặc cầm trực tiếp trên tay.
  3. Mở sẵn ứng dụng `Bến xe Huế VETC` trên điện thoại Xiaomi.

---

```mermaid
journey
    title HÀNH TRÌNH DEMO 5 PHÚT TRƯỚC HỘI ĐỒNG BẢO VỆ VKU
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
  > *Khi tài xế bấm nút **Nạp VietQR**, hệ thống lập tức phát sinh mã QR động chuẩn Napas 247 liên kết trực tiếp tài khoản Vietcombank của Bến xe Huế kèm cú pháp định danh `NAP VETC_FUTA_01`, cho phép tài xế dùng bất kỳ ứng dụng ngân hàng nào quét để nạp tiền trong 3 giây."*

---

### PHÚT 02: PHÂN HỆ ĐIỀU HÀNH NHÀ XE (ROLE FLEET)
* **Thao tác:**
  1. Bấm Back về màn hình Welcome.
  2. Bấm nút **"Điền Demo Nhà xe FUTA"** $\rightarrow$ Bấm **"Đăng nhập Sanctum"**.
* **Lời thoại thuyết trình:**
  > *"Khi đại diện nhà xe FUTA đăng nhập chính thức bằng tài khoản Sanctum, hệ thống tự động phân quyền theo vai trò (RBAC). Nhà xe có thể quản lý danh sách toàn bộ đội xe của mình, theo dõi hạn mức công nợ khả dụng, lịch sử các lượt thông xe qua cổng và chủ động nạp thêm tiền vào ví đội xe."*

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
  > - Thứ nhất, công tác ghi chỉ số điện nước cuối tháng cho 26 quầy ki-ốt được số hóa hoàn toàn: Chỉ cần gõ mã Kiosk `MB-0017`, thông tin hợp đồng và công tơ cũ lập tức tải về. Khi nhân viên nhập chỉ số mới, hệ thống **tự động tính tiền điện nước theo thời gian thực (Real-time)** và hỗ trợ chụp ảnh đồng hồ làm minh chứng.
  > - Thứ hai, màn hình Giám sát Cổng bến hiển thị thời gian thực trạng thái 2 làn xe. Trong trường hợp khẩn cấp (như xe cứu thương 115, xe cứu hỏa), nhân viên dùng nút mở khẩn cấp từ xa. Hệ thống yêu cầu xác nhận 2 bước và ghi nhận nhật ký an ninh (Audit Log) để chống lạm quyền."*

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
* **Thao tác:** Chiếu slide tóm tắt lộ trình 2 pha.
* **Lời thoại thuyết trình:**
  > *"Kính thưa Quý Thầy Cô Hội đồng, toàn bộ hệ sinh thái phần mềm từ Web Admin, AI Service đến Mobile App trên tay em đã được kiểm thử tự động với 287 tests Backend (1.383 assertions) và 54 tests Mobile Flutter đạt 100% Green, đóng gói Release APK chạy mượt mà ở tần số 120Hz.
  > 
  > Về mặt triển khai thực tế, theo chỉ đạo và thỏa thuận với Ban Giám đốc Công ty Cổ phần Bến xe Huế, dự án áp dụng chiến lược **Triển khai thí điểm 2 phân kỳ**:
  > - **Phân kỳ 1:** Lắp đặt thí điểm Camera AI và RFID tại **Lối đi xe máy dành cho cán bộ công nhân viên bến xe** để kiểm soát an ninh, đánh giá độ bền ngoài trời xứ Huế và kiểm thử quy trình vận hành nội bộ.
  > - **Phân kỳ 2:** Sau khi công ty nghiệm thu Phân kỳ 1, hệ thống sẽ mở rộng lắp đặt đồng bộ tại **02 Làn xe khách Cổng chính**, giải quyết triệt để bài toán thông xe không dừng dưới 2 giây và tự động trừ ví VETC.
  > 
  > Em xin trân trọng cảm ơn Quý Thầy Cô và kính mời Hội đồng đặt câu hỏi đóng góp cho đề tài!"*

---

### MẸO GHI ĐIỂM KHI BẢO VỆ:
1. **Tuyệt đối tự tin về tính thực tiễn:** Bạn đã có ứng dụng thật chạy trên điện thoại thật, có tài khoản ngân hàng Vietcombank thật của Bến xe Huế, có 4 nút demo một chạm không lo quên mật khẩu.
2. **Khi Thầy Cô hỏi về phần cứng:** Trả lời rành mạch theo đúng lộ trình 2 phân kỳ đã thống nhất với TS. Phạm Trung Đức (Phó TGĐ Công ty CP Bến xe Huế) — đây là câu trả lời mang tầm tư duy quản trị dự án thực thụ!
