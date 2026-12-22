# BÁO CÁO TIẾN ĐỘ THỰC HIỆN ĐỒ ÁN TỐT NGHIỆP

**Họ và tên sinh viên**: Võ Văn Hưng  
**Mã sinh viên**: 22IT126 — **Lớp**: 22SE1 — **Ngành**: Khoa học máy tính  
**Đơn vị đào tạo**: Khoa Khoa học máy tính, Trường ĐH CNTT&TT Việt - Hàn (VKU)  
**Đơn vị đồng hành**: Công ty Cổ phần Bến xe Huế  
**Người hướng dẫn khoa học**: ThS. Phạm Tuấn Anh (VKU)  
**Đồng hướng dẫn doanh nghiệp**: TS. Phạm Trung Đức (Phó TGĐ Công ty Cổ phần Bến xe Huế)  
**Tên đề tài**: **THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ**  

> **GHI CHÚ SỐ LIỆU (cập nhật 22/12/2026):** Báo cáo tuần 4 là tài liệu lịch sử (28/10/2026); các số test/AI của tuần 4 được giữ để truy vết và đã được đối chiếu, thay thế bằng số đo chốt hiện hành. Nguồn: `docs/reports/PROJECT_FACTS.md` — **Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 (6 bộ)**; `docs/AI_SERVICE_EVAL.md` — mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 93,50% / recall 93,62% / precision 100,00%** trên **holdout đêm độc lập 47 ảnh/17 xe**, trung bình 3 seed **87,80% ± 6,65**. Các số AI ước tính ban đầu trong bản nháp tuần 4 (Precision 100,0%, Recall 98,2%, mAP@0.5 98,5%, 70 ms) **không có raw JSON và đã bị thay thế**. **Chưa tuyên bố đạt ≥98% thực địa.**

---

### Tuần 1 (Từ 17/09/2026 đến 23/09/2026)
* **Nội dung công việc thực hiện**:
  - Khảo sát thực tế quy trình kiểm soát phương tiện và thu phí tại cổng Bến xe phía Nam – Huế.
  - Trao đổi và thống nhất định hướng nghiên cứu đề tài với giảng viên hướng dẫn.
* **Kết quả đạt được**:
  - Nắm rõ quy trình soát vé hiện tại, các điểm nghẽn giờ cao điểm và nguy cơ thất thoát cước lưu bến.
  - Hoàn thiện đề cương sơ bộ của đồ án tốt nghiệp.

---

### Tuần 2 (Từ 24/09/2026 đến 30/09/2026)
* **Nội dung công việc thực hiện**:
  - Làm việc với Công ty Cổ phần Bến xe Huế để xin văn bản đồng hành và hỗ trợ dữ liệu nghiên cứu.
  - Khảo sát hệ thống quản trị bến xe hiện hữu để xác định phạm vi tích hợp module nhận diện không dừng.
* **Kết quả đạt được**:
  - Nhận được văn bản đồng ý hướng dẫn và hỗ trợ thử nghiệm thực tế từ đại diện doanh nghiệp.
  - Thiết lập môi trường phát triển và cơ sở dữ liệu thử nghiệm độc lập.

---

### Tuần 3 (Từ 08/10/2026 đến 21/10/2026)
* **Nội dung công việc thực hiện**:
  - Tiếp thu ý kiến góp ý của Thầy về giải pháp dự phòng khi chưa có phần cứng RFID và rủi ro tráo đổi thẻ.
  - Bổ sung kênh nhận diện thứ hai bằng Camera AI (biển số, loại xe) chạy song song với sóng RFID.
  - Khảo sát thông số camera ngoài trời phù hợp điều kiện thời tiết tại Huế để chuẩn bị lắp đặt.
* **Kết quả đạt được**:
  - Hoàn thiện bản đề xuất cấu hình Camera 2K ngoài trời chuẩn IP67, ống kính 3.6mm, hỗ trợ giao thức RTSP.
  - Thiết kế kiến trúc dung hợp cảm biến đa nguồn (Sensor Fusion) đảm bảo hệ thống vận hành liên tục.

---

### Tuần 4 (Từ 22/10/2026 đến 28/10/2026) — *Nộp báo cáo tối 28/10, Báo cáo tối 29/10/2026*

* **Nội dung công việc thực hiện (Trọng tâm)**:
  1. **Xây dựng Dashboard Giám sát Cổng Real-time & Barie tự động**:
     - Thiết kế giao diện giám sát 2 làn In/Out độc lập tại bốt bảo vệ, tích hợp đồng hồ thời gian thực máy chủ.
     - Tích hợp lớp phủ hình ảnh Camera an ninh 2K QHD có thông số kỹ thuật OSD chuẩn bến bãi, lưới ngắm ALPR ROI.
     - Lập trình cơ chế cảnh báo âm thanh và hiệu ứng chớp đỏ khi phát hiện gian lận lệch thẻ (Mismatch), mô phỏng góc nâng barie 90° động.
  2. **Tích hợp Cổng thanh toán VietQR Động Napas 247**:
     - Lập trình module sinh mã VietQR động theo chuẩn EMVCo/Napas 247 liên kết tài khoản Vietcombank của Bến xe Huế.
     - Tự động tính cước lưu bến theo khung giờ đỗ và loại xe, sinh cú pháp chuyển khoản định danh duy nhất theo từng lượt xe.
     - Cài đặt Webhook xác nhận thanh toán tức thời, tự động nâng Barie Cổng Ra khi nhận tín hiệu tiền về tài khoản.
  3. **Quản trị Đội xe, Cấp phát Thẻ RFID & CSDL bến bãi**:
     - Hoàn thiện cấu trúc CSDL 7 bảng: phương tiện, thẻ chip RFID, thiết bị cổng, phiên ra vào và biểu phí lưu bến.
     - Khởi tạo dữ liệu thực tế của 50 xe khách thuộc các nhà xe lớn tại Huế (Phương Trang FUTA, Tân Quang Dũng, Hoàng Long...).
     - Lập trình thuật toán khử đọc trùng sóng RFID (Sliding Window Dedup 10 giây).
  4. **Thu thập Dữ liệu & Huấn luyện Mô hình AI YOLOv8**:
     - Thu thập và chuẩn hóa bộ dữ liệu 514 ảnh chụp thực tế xe và biển số tại Việt Nam (358 train, 103 val, 53 test độc lập).
     - Huấn luyện tinh chỉnh mô hình YOLOv8n qua 20 epochs, tích hợp kỹ thuật cân bằng sáng cục bộ (CLAHE) và ma trận sửa lỗi OCR đặc thù cho biển số Việt Nam.
  5. **Soạn thảo Bản nháp Chương 2 Luận văn & Kiểm thử tự động**:
     - Hoàn thiện toàn bộ bản nháp Chương 2 theo chuẩn học thuật (sơ đồ kiến trúc, sơ đồ CSDL, lưu đồ giải thuật dung hợp cảm biến).
     - Xây dựng bộ kiểm thử tự động toàn diện kiểm chứng toàn bộ luồng nghiệp vụ.

* **Kết quả đạt được**:
  - **Về Phần mềm & Tự động hóa**: Hoàn thành 100% khối lượng kỹ thuật 4 phân hệ lõi; tại thời điểm tuần 4, bộ kiểm thử tự động đạt **40/40 test cases (100% passed)** với **250 khẳng định kiểm tra hợp lệ** *(số lịch sử của tuần 4; số chốt hiện hành theo `docs/reports/PROJECT_FACTS.md`: Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 — 6 bộ)*.
  - **Về Trí tuệ Nhân tạo (YOLOv8)**: Mô hình nền YOLOv8n (20 epochs, 514 ảnh, `358/103/53`) có chỉ số **val trong train-run** tại `ai_service/weights/training_metrics.json`: **Precision 98,63%**, **Recall 99,69%**, **mAP@0.5 99,43%**, suy diễn CPU **56,44 ms**. Các số ước tính ban đầu ở bản nháp tuần 4 (Precision 100,0%, Recall 98,2%, mAP@0.5 98,5%, 70 ms) **không có raw JSON và đã được thay thế**. Số đo tổng quát hóa trung thực hiện hành: `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 93,50% / Recall 93,62% / Precision 100,00%** trên **holdout đêm độc lập 47 ảnh/17 xe**, trung bình 3 seed **87,80% ± 6,65** (`docs/AI_SERVICE_EVAL.md`). **Chưa tuyên bố đạt ≥98% thực địa.**
  - **Về Ứng dụng Thực tế**: Xây dựng thành công bộ mô phỏng 4 kịch bản thực tế (Xe hợp lệ, Cảnh báo tráo thẻ, Xe vãng lai, Xe xuất bến thanh toán VietQR) với hình ảnh camera an ninh 2K trực quan, sẵn sàng đấu nối luồng RTSP khi bến xe lắp camera vật lý.
  - **Về Tài liệu Luận văn**: Hoàn thành bản nháp Chương 2 của Luận văn tốt nghiệp kèm đầy đủ sơ đồ và số liệu thực nghiệm để báo cáo trực tiếp với Thầy hướng dẫn.

* **Kế hoạch tuần tiếp theo (Tuần 5: Từ 29/10/2026 đến 04/11/2026)**:
  - Báo cáo tiến độ trực tiếp và demo hệ thống với ThS. Phạm Tuấn Anh tại phòng D2.303 vào tối Thứ Năm 29/10/2026.
  - Tiếp thu ý kiến đóng góp của hai Thầy để bổ sung cơ chế trừ ví ký quỹ tự động (Prepaid Fleet Wallet) cho các nhà xe cố định.
  - Phối hợp với Bến xe Huế chuẩn bị khảo sát vị trí lắp đặt camera 2K và triển khai module nhận diện RTSP thực địa.

---

### Tuần 5 (Từ 29/10/2026 đến 05/11/2026) — *Nộp & Báo cáo tiến độ tuần 5*

* **Nội dung công việc thực hiện (Trọng tâm)**:
  1. **Xây dựng Ví điện tử cho các nhà xe (Ví ETC Đội xe)**:
     - Tạo tài khoản ví trả trước cho các đơn vị vận tải lớn (Phương Trang, Tân Quang Dũng, HTX Ô tô Thừa Thiên Huế).
     - Hệ thống tự động trừ phí bến bãi vào số dư ví khi xe xuất bến, tài xế không cần dừng xe thao tác hay trả tiền mặt.
     - Xử lý an toàn dữ liệu, chống lỗi trừ trùng tiền khi có nhiều xe của cùng một nhà xe qua cổng cùng một lúc.
     - Bổ sung chức năng hoàn tiền từ ví về tài khoản ngân hàng của nhà xe khi cần thanh lý hoặc giải quyết sự cố.
  2. **Cổng tra cứu cước phí công khai cho tài xế và chủ xe (`/tra-cuu-thanh-toan`)**:
     - Cho phép nhập Biển số xe, Tên nhà xe, Mã ví hoặc Số điện thoại để tra cứu ngay lịch sử ra vào và số dư ví.
     - Tích hợp mã VietQR Napas 247 trên màn hình để chủ xe có thể dùng ứng dụng ngân hàng quét mã nạp tiền nhanh vào ví bất cứ lúc nào.
  3. **Biên bản đối soát cước bến bãi cho kế toán (`/admin/fleet/reconciliation`)**:
     - Tự động lập biểu mẫu A4 in ấn / xuất PDF chuẩn hành chính - kế toán của Bến xe Huế, có đầy đủ nơi ký của 4 bên (Người lập biểu, Kế toán trưởng, Đại diện nhà xe, Ban Giám đốc bến xe).
     - Tự động tổng hợp và cân đối dòng tiền: Số dư đầu kỳ + Nạp tiền - Cước lưu bến - Hoàn tiền = Số dư cuối kỳ (khớp tuyệt đối 100%, không lệch tiền).
     - Bảng kê chi tiết từng chuyến xe (biển số, giờ vào, giờ ra, số phút đỗ, số tiền, hình thức trả cước).
     - Hỗ trợ xuất dữ liệu ra file Excel hiển thị font tiếng Việt rõ ràng, dễ đọc.
  4. **Nâng cao độ chính xác nhận diện xe qua cổng**:
     - Kết hợp dữ liệu giữa đầu đọc thẻ và camera AI: Mỗi xe qua cổng chỉ tạo đúng 1 lượt xe duy nhất, triệt tiêu hoàn toàn tình trạng bị ghi nhận trùng lặp.
     - Khắc phục lỗi cơ sở dữ liệu để hệ thống lưu trữ thông tin nhà xe ổn định và chuẩn xác.
  5. **Quy hoạch thiết kế ứng dụng trên điện thoại (Mobile App)**:
     - Hoàn thiện bản tài liệu thiết kế tính năng app di động cho tài xế/chủ xe (xem số dư ví, nhận thông báo khi xe qua trạm) và cho kiểm soát viên bến (kiểm tra xe nhanh tại bốt).
  6. **Kiểm tra và rà soát toàn bộ phần mềm**:
     - Kiểm thử kỹ lưỡng toàn bộ các chức năng ra vào bến, trừ tiền ví, quét mã QR và xuất biên bản; đảm bảo phần mềm hoạt động trơn tru không phát sinh lỗi.

* **Kết quả đạt được**:
  - **Xe qua cổng nhanh chóng, chính xác**: Quy trình nhận diện và kiểm soát phương tiện diễn ra tự động, không còn hiện tượng nhận diện trùng lặp hay gây nghẽn tại cổng.
  - **Thu phí minh bạch, không dùng tiền mặt**: Các nhà xe cố định được trừ tiền tự động không cần dừng xe; xe vãng lai hoặc tài xế có thể tự tra cứu và quét mã QR chuyển khoản nhanh gọn ngay trên điện thoại.
  - **Đối soát số liệu kế toán dễ dàng**: Bến xe và các doanh nghiệp vận tải có biên bản và file Excel chi tiết từng lượt xe, dòng tiền rõ ràng, không sợ thất thoát hay tranh chấp cước phí.
  - **Phần mềm vận hành ổn định**: Đã chạy thử nghiệm toàn bộ quy trình từ cổng vào đến cổng ra, sẵn sàng cho việc báo cáo với Thầy hướng dẫn và demo thực tế tại bến xe.
