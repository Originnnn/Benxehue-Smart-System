# HƯỚNG DẪN MỞ & KHỞI TẠO CÁC CUỘC HỘI THOẠI QUẢN LÝ DỰ ÁN
**Đề tài**: Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế  
**Sinh viên thực hiện**: Võ Văn Hưng (22IT126 - 22SE1) — **Trường**: ĐH CNTT&TT Việt - Hàn (VKU)  

---

> **Cách mở một cuộc hội thoại mới trong Antigravity IDE**:
> 1. Bấm vào biểu tượng dấu **`+`** (New Chat) ở góc trên bên phải khung chat, hoặc dùng phím tắt **`Ctrl + L`** (hoặc `Ctrl + Shift + L`).
> 2. Sao chép (Copy) đoạn **Prompt Khởi Tạo** tương ứng bên dưới và dán (Paste) vào ô chat mới rồi nhấn Enter.
> 3. Cuộc hội thoại mới sẽ lập tức nhận diện đầy đủ bối cảnh dự án, mã nguồn và các file liên quan để bắt tay vào làm việc ngay.

---

### 1. Cuộc hội thoại: Luận văn Tốt nghiệp & Hồ sơ Đồ án
* **Mục tiêu**: Ghép nối bản thảo toàn văn (Chương 1, 2, 3, Mở đầu, Kết luận), chuẩn hóa format VKU (Times New Roman 13pt, lề trang, mục lục tự động, chuẩn trích dẫn IEEE) và xuất file nộp duyệt.
* **File liên quan**:
  - `docs/LUAN_VAN_CHUONG_1_CO_SO_LY_THUYET_VA_TONG_QUAN.md`
  - `docs/LUAN_VAN_CHUONG_2_THIET_KE_HE_THONG.md`
  - `docs/LUAN_VAN_CHUONG_3_THUC_NGHIEM_VA_DANH_GIA_KET_QUA.md`
  - `docs/KHUNG_SUON_TOAN_DIEN_LUAN_VAN_VKU.md`
* **Prompt Khởi Tạo (Copy & Paste vào chat mới)**:
```text
Tôi đang thực hiện Đồ án Tốt nghiệp VKU: "Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế" (SV: Võ Văn Hưng - 22IT126). 

Cuộc hội thoại này chuyên trách việc: BIÊN SOẠN VÀ HOÀN THIỆN TOÀN VĂN LUẬN VĂN TỐT NGHIỆP.
Các tài liệu Chương 1, Chương 2, Chương 3 đã được viết tại thư mục `docs/`. 
Nhiệm vụ của chúng ta trong luồng này là ghép nối toàn văn, viết Phần Mở đầu, Kết luận & Hướng phát triển, chuẩn hóa danh mục tài liệu tham khảo theo IEEE, định dạng font Times New Roman theo quy định VKU và xuất file hoàn chỉnh để nộp cho GVHD ThS. Phạm Tuấn Anh duyệt.
Hãy bắt đầu bằng việc rà soát lại cấu trúc tổng thể của 3 chương đã có!
```

---

### 2. Cuộc hội thoại: Slide Thuyết trình & Luyện tập Bảo vệ Hội đồng
* **Mục tiêu**: Thiết kế Slide thuyết trình bảo vệ đồ án (25-30 slides súc tích, trực quan), tối ưu kịch bản demo thực chiến 5 phút trên thiết bị thật Xiaomi Redmi Note 12 và chuẩn bị bộ câu hỏi phản biện.
* **File liên quan**:
  - `docs/KICH_BAN_DEMO_BAO_VE_DATN_VKU.md`
  - `mobile_app/build/app/outputs/flutter-apk/app-release.apk`
* **Prompt Khởi Tạo (Copy & Paste vào chat mới)**:
```text
Tôi đang thực hiện Đồ án Tốt nghiệp VKU: "Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế" (SV: Võ Văn Hưng - 22IT126).

Cuộc hội thoại này chuyên trách việc: THIẾT KẾ SLIDE BÁO CÁO & CHUẨN BỊ KỊCH BẢN BẢO VỆ TRƯỚC HỘI ĐỒNG.
Hệ thống đã hoàn thiện backend Laravel, Mobile App Flutter (bản Release APK 51.9 MB đã chạy thử trên máy thật Redmi Note 12), mô hình AI YOLOv8n (holdout đêm 47 ảnh/17 xe: mAP@0.5 93,50%, recall 93,62%; 3 seed 87,80% ± 6,65; chưa đạt ≥98% thực địa) và kịch bản demo 5 phút tại `docs/KICH_BAN_DEMO_BAO_VE_DATN_VKU.md`.
Nhiệm vụ của chúng ta là:
1. Thiết kế dàn ý và nội dung chi tiết cho bộ Slide báo cáo 25 - 30 trang.
2. Chuẩn bị bộ câu hỏi phản biện tiềm năng của Hội đồng VKU và các câu trả lời thuyết phục (đặc biệt về lộ trình 2 giai đoạn xe máy và xe khách).
3. Tối ưu hóa các thao tác demo thực chiến 5 phút trên máy chiếu.
Hãy bắt đầu với dàn ý chi tiết của Slide báo cáo!
```

---

### 3. Cuộc hội thoại: Báo cáo Tiến độ Định kỳ & Google Docs
* **Mục tiêu**: Theo dõi công việc hàng tuần, tổng hợp các đầu việc kỹ thuật và đồng bộ trực tiếp lên Google Docs tiến độ của Giảng viên hướng dẫn.
* **File liên quan & Link**:
  - Google Docs: `https://docs.google.com/document/d/1Rp0QQ9UdkATjn0PJDChpHkH4FkOG4oqkvZJfDpQ0jBU/edit`
  - `docs/Bao_Cao_Tien_Do_DATN_Tuan_4.md`
  - `docs/Bao_Cao_Tien_Do_DATN_Tuan_6_va_7.md`
* **Prompt Khởi Tạo (Copy & Paste vào chat mới)**:
```text
Tôi đang thực hiện Đồ án Tốt nghiệp VKU: "Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế" (SV: Võ Văn Hưng - 22IT126).

Cuộc hội thoại này chuyên trách việc: THEO DÕI VÀ CẬP NHẬT TIẾN ĐỘ ĐỒ ÁN LÊN GOOGLE DOCS HÀNG TUẦN.
Link tài liệu Google Docs tiến độ: https://docs.google.com/document/d/1Rp0QQ9UdkATjn0PJDChpHkH4FkOG4oqkvZJfDpQ0jBU/edit
Quy chuẩn báo cáo: Viết ngắn gọn, súc tích, theo đúng cấu trúc các tuần trước (Nội dung công việc thực hiện -> Kết quả đạt được), không thêm thắt bảng biểu dài dòng, giữ nguyên chuẩn font chữ tiếng Việt.
Hôm nay tôi muốn cập nhật nội dung tiến độ cho tuần tiếp theo.
```

---

### 4. Cuộc hội thoại: Triển khai Thực địa Bến xe Huế (Doanh nghiệp)
* **Mục tiêu**: Quản lý kế hoạch hợp tác kỹ thuật với Công ty CP Bến xe Huế (TS. Phạm Trung Đức), khảo sát lắp đặt camera/RFID lối xe máy CBCNV (Phân kỳ 1) và chuẩn bị hồ sơ nghiệm thu thực tế.
* **File liên quan**:
  - `docs/De_Xuat_Camera_Va_Lo_Trinh.docx`
  - `docs/KE_HOACH_CHI_TIET_TRIEN_KHAI_BEN_XE_HUE.md`
* **Prompt Khởi Tạo (Copy & Paste vào chat mới)**:
```text
Tôi đang thực hiện Đồ án Tốt nghiệp VKU hợp tác cùng Công ty Cổ phần Bến xe Huế: "Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế" (Đồng hướng dẫn doanh nghiệp: TS. Phạm Trung Đức - Phó TGĐ Công ty CP Bến xe Huế).

Cuộc hội thoại này chuyên trách việc: TRIỂN KHAI THỰC ĐỊA BẾN XE HUẾ & HỒ SƠ DOANH NGHIỆP.
Hiện tại doanh nghiệp đã thống nhất lộ trình 2 giai đoạn:
- Phân kỳ 1: Thí điểm lối xe máy Cán bộ công nhân viên (camera AI + RFID).
- Phân kỳ 2: Mở rộng 02 làn xe khách Cổng chính sau khi nghiệm thu Phân kỳ 1.
Nhiệm vụ của chúng ta là soạn thảo các văn bản kỹ thuật, khảo sát vị trí lắp đặt camera RTSP, biên bản kiểm thử thực địa và hồ sơ nghiệm thu có xác nhận của Bến xe Huế.
Hãy giúp tôi kiểm tra các đầu việc cần làm việc cùng TS. Phạm Trung Đức trong tuần này!
```

---

### 5. Cuộc hội thoại: Kỹ thuật Hệ thống (Mobile Flutter & Backend Laravel)
* **Mục tiêu**: Bảo trì mã nguồn, sửa lỗi phát sinh, tối ưu hóa hiệu năng, cập nhật API hoặc bổ sung tính năng nâng cao (Push Notification, Webhook...).
* **Mã nguồn liên quan**:
  - `kiosk_rental/` (Backend Laravel 13.x)
  - `mobile_app/` (Mobile App Flutter 3.44)
* **Prompt Khởi Tạo (Copy & Paste vào chat mới)**:
```text
Tôi đang phát triển hệ thống phần mềm Đồ án Tốt nghiệp: "Hệ thống Bến xe Thông minh kết hợp RFID và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế".
Mã nguồn gồm:
1. Backend Laravel 13.x tại thư mục `kiosk_rental/` (801 passed / 6.980 assertions, Sanctum API, VETC, VietQR, Kiosk billing).
2. Mobile App Flutter tại thư mục `mobile_app/` (151 tests passed, Flutter 3.44, Riverpod, 3 roles: Fleet, Staff Ops, Merchant Hub).
3. AI Service (178 tests) và Edge IoT (148 tests — 6 bộ) — số chốt theo `docs/reports/PROJECT_FACTS.md`.

Cuộc hội thoại này chuyên trách việc: BẢO TRÌ, TỐI ƯU HÓA MÃ NGUỒN VÀ PHÁT TRIỂN TÍNH NĂNG KỸ THUẬT.
Yêu cầu Agent tuân thủ nghiêm ngặt quy chuẩn tại `AGENTS.md`: Sửa tận gốc (Root-Cause First), tự lên kịch bản ma trận luồng dữ liệu (Scenario Matrix), tự mình test-drive kiểm thử thực tế trên cả Web lẫn Mobile (artisan test, flutter analyze/test) và chỉ báo hoàn thành khi có bằng chứng log/output pass 100%.

Hôm nay tôi muốn xử lý/nâng cấp tính năng kỹ thuật sau: [Nhập yêu cầu kỹ thuật của bạn tại đây]
```
