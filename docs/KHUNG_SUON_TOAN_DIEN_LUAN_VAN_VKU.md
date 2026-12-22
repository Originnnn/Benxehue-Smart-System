# KHUNG SƯỜN TOÀN DIỆN LUẬN VĂN TỐT NGHIỆP ĐẠI HỌC
## CHUẨN KHOA KHOA HỌC MÁY TÍNH - TRƯỜNG ĐH CNTT & TRUYỀN THÔNG VIỆT - HÀN (VKU)

> **GHI CHÚ CẬP NHẬT (22/12/2026):** Đây là khung sườn dàn ý lập ngày 11/12/2026. Các số liệu ước tính ban đầu trong khung sườn (204 test, mAP 98,5%, 70 ms, 99,2% dung hợp, 97,8%/94,2%/91,6%…) **không còn hiệu lực** và đã được thay bằng số đo chốt trong luận văn hiện hành (`docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md`, `docs/reports/PROJECT_FACTS.md`, `docs/AI_SERVICE_EVAL.md`): holdout đêm 47 ảnh/17 xe đạt **mAP@0.5 93,50% / recall 93,62% / precision 100%**, 3 seed **87,80% ± 6,65**; chỉ số 99,4% (P 98,6%, R 99,7%) là val trong train-run, không phải bằng chứng tổng quát hóa. Số test chốt hiện hành: **Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 (6 bộ)**. **Chưa tuyên bố đạt ≥98% thực địa.**

> **Văn bản căn cứ pháp lý & học thuật:**
> 1. Quy định Đồ án tốt nghiệp Đại học - Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn (Đại học Đà Nẵng).
> 2. Đề cương chi tiết ĐATN đã được Hội đồng Khoa và Doanh nghiệp phê duyệt ngày 14/09/2026 (`docs/De_cuong_chi_tiet_DATN.docx`).
> 3. Mẫu Luận văn chuẩn lưu chiểu tại Tiểu ban 8 & Khoa KHMT các khóa 20IT, 21IT, 21AD.

---

### THÔNG TIN HÀNH CHÍNH ĐỀ TÀI
*   **Tên đề tài (Tiếng Việt):** THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ
*   **Tên đề tài (Tiếng Anh):** DESIGN AND IMPLEMENTATION OF A SMART BUS STATION SYSTEM COMBINING RFID AND COMPUTER VISION FOR NON-STOP VEHICLE IDENTIFICATION AT HUE BUS STATION
*   **Sinh viên thực hiện:** Võ Văn Hưng
*   **Mã số sinh viên:** 22IT126
*   **Lớp sinh hoạt:** 22SE1
*   **Ngành:** Công nghệ Thông tin (Chuyên ngành Kỹ thuật Phần mềm)
*   **Khoa:** Khoa học máy tính
*   **Người hướng dẫn khoa học:** ThS. Phạm Tuấn Anh (Khoa Khoa học máy tính, Trường VKU)
*   **Đồng hướng dẫn (Doanh nghiệp):** TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty Cổ phần Bến xe Huế)
*   **Đơn vị phối hợp & Ứng dụng:** Công ty Cổ phần Bến xe Huế (Bến xe phía Nam, TP. Huế)
*   **Thời gian thực hiện:** 14/09/2026 – 20/12/2026

---

## MA TRẬN TỔNG QUAN KIẾN TRÚC LUẬN VĂN (3 CHƯƠNG CHUẨN VKU)

```mermaid
graph TD
    A["MỞ ĐẦU & PHẦN ĐẦU<br/>(Front Matter)"] --> B["CHƯƠNG 1: TỔNG QUAN & CƠ SỞ LÝ THUYẾT<br/>(Introduction & Theoretical Background)"]
    B --> C["CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ & TRIỂN KHAI<br/>(System Analysis, Design & Implementation)"]
    C --> D["CHƯƠNG 3: THỰC NGHIỆM & ĐÁNH GIÁ KẾT QUẢ<br/>(Experiments, Evaluation & Discussion)"]
    D --> E["KẾT LUẬN & HƯỚNG PHÁT TRIỂN<br/>(Conclusion & Future Work)"]
    E --> F["TÀI LIỆU THAM KHẢO & PHỤ LỤC<br/>(References & Appendices)"]

    style A fill:#1e293b,stroke:#94a3b8,stroke-width:2px,color:#ffffff
    style B fill:#075985,stroke:#38bdf8,stroke-width:2px,color:#ffffff
    style C fill:#065f46,stroke:#34d399,stroke-width:2px,color:#ffffff
    style D fill:#92400e,stroke:#f59e0b,stroke-width:2px,color:#ffffff
    style E fill:#6b21a8,stroke:#c084fc,stroke-width:2px,color:#ffffff
    style F fill:#1e293b,stroke:#94a3b8,stroke-width:2px,color:#ffffff
```

---

# CHI TIẾT BỐ CỤC NỘI DUNG TỪNG PHẦN

## PHẦN ĐẦU (FRONT MATTER)
*Các trang bắt buộc xếp theo đúng thứ tự quy chuẩn lưu chiểu thư viện VKU:*

1.  **Trang bìa chính (Cover Page)**: Bìa cứng mạ chữ vàng/đen theo mẫu VKU (Đại học Đà Nẵng - Trường ĐH CNTT&TT Việt - Hàn - Khoa KHMT, Tên đề tài, Tên SV, MSV, Tên GVHD, Năm 2026).
2.  **Trang bìa phụ (Sub-cover Page)**: Giấy trắng in nội dung tương tự bìa chính, bổ sung thông tin Đồng hướng dẫn doanh nghiệp.
3.  **Bản nhận xét của Cán bộ hướng dẫn khoa học (Supervisor's Evaluation Form)**: Kèm chữ ký của ThS. Phạm Tuấn Anh và thang điểm đánh giá quá trình.
4.  **Bản xác nhận & đánh giá của Đơn vị đồng hành (Enterprise Evaluation Form)**: Đóng dấu mộc đỏ Công ty Cổ phần Bến xe Huế, chữ ký của TS. Phạm Trung Đức.
5.  **Bản nhận xét của Cán bộ phản biện (Reviewer's Evaluation Form)**: Dành cho giảng viên phản biện tại buổi bảo vệ.
6.  **Lời cam đoan (Declaration of Authorship)**: Cam kết công trình nghiên cứu trung thực, mã nguồn và số liệu thực nghiệm được triển khai thực tế tại Bến xe Huế.
7.  **Lời cảm ơn (Acknowledgements)**: Tri ân Quý Thầy/Cô Khoa KHMT VKU, Ban Giám đốc Công ty CP Bến xe Huế, Thầy Phạm Tuấn Anh và Thầy Phạm Trung Đức.
8.  **Tóm tắt đề tài (Abstract)**:
    *   *Tóm tắt Tiếng Việt* (Khoảng 250 - 350 từ: Bối cảnh, mục tiêu, giải pháp kết hợp RFID UHF + YOLOv8 ALPR, kết quả đạt được).
    *   *Abstract Tiếng Anh* (Bản dịch chuẩn thuật ngữ chuyên ngành).
9.  **Mục lục (Table of Contents)**: Tự động phân cấp tối đa 4 cấp (1.1, 1.1.1, 1.1.1.1).
10. **Danh mục chữ viết tắt (List of Abbreviations)**: RFID, UHF, ALPR, ANPR, OCR, EPC, RSSI, CLAHE, IoU, mAP, RTSP, API, VietQR, POS, ...
11. **Danh mục Bảng biểu (List of Tables)**: Tự động đánh số theo chương (Bảng 1.1, Bảng 2.1, Bảng 3.1,...).
12. **Danh mục Hình vẽ & Đồ thị (List of Figures)**: Tự động đánh số theo chương (Hình 1.1, Hình 2.1, Hình 3.1,...).

---

## PHẦN MỞ ĐẦU (INTRODUCTION)
*   **Lý do chọn đề tài (Problem Rationale)**:
    *   Thực trạng quản lý phương tiện thủ công, ghi sổ/vé giấy tại các bến xe truyền thống; rủi ro thất thoát doanh thu lưu bến và ùn tắc cục bộ tại cổng ra/vào giờ cao điểm.
    *   Xu thế chuyển đổi số giao thông thông minh (ITS) và kế hoạch hiện đại hóa hạ tầng Bến xe Huế (benxehue.cloud).
    *   Hạn chế nếu chỉ dùng 1 công nghệ độc lập: RFID dễ bị tráo thẻ/mất thẻ; Camera ANPR bị ảnh hưởng bởi bùn đất, thời tiết mưa gió miền Trung hoặc góc nghiêng phương tiện. Nhu cầu cấp thiết của giải pháp **Dung hợp đa cảm biến (Multi-sensor Fusion)**.
*   **Mục tiêu và Nhiệm vụ nghiên cứu**:
    *   *Mục tiêu tổng quát*: Xây dựng hệ thống nhận diện phương tiện không dừng thông minh kết hợp RFID UHF và Thị giác máy tính ALPR cho Bến xe Huế.
    *   *Mục tiêu cụ thể*: Chống đọc trùng RFID ($\Delta t$), nhận diện biển số đạt độ chính xác cao, tự động hạch toán ví fleet và thanh toán động VietQR.
*   **Đối tượng và Phạm vi nghiên cứu**:
    *   *Đối tượng*: Sóng vô tuyến UHF EPC Gen2 (918,4–923 MHz theo TCVN), luồng video CCTV RTSP Full HD/2K, biển số xe cơ giới theo Thông tư 24/2023/TT-BCA.
    *   *Phạm vi*: Cổng kiểm soát số 01 (Làn vào & Làn ra) tại Bến xe phía Nam Huế.
*   **Phương pháp nghiên cứu**:
    *   Phương pháp nghiên cứu lý thuyết (Lý thuyết sóng RF, xử lý ảnh số, Deep Learning Object Detection).
    *   Phương pháp thực nghiệm (Xây dựng testbench, thu thập tập dữ liệu biển số xe khách thực tế tại Huế, đo đạc độ trễ và độ chính xác).
*   **Ý nghĩa khoa học và Giá trị thực tiễn của đồ án**:
    *   *Ý nghĩa khoa học*: Chuẩn hóa mô hình suy diễn dung hợp thời gian thực giữa hai nguồn tín hiệu phi đồng bộ.
    *   *Giá trị thực tiễn*: Bàn giao trực tiếp vào vận hành thương mại tại Công ty CP Bến xe Huế, sẵn sàng làm mô hình mẫu nhân rộng.
*   **Bố cục của Luận văn**: Giới thiệu tóm lược nội dung 3 chương tiếp theo.

---

## CHƯƠNG 1: TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT (INTRODUCTION AND BACKGROUND)
*(Khối lượng dự kiến: 20 – 25 trang. Tập trung nền tảng học thuật vững chắc, không viết dàn trải đại trà mà bám sát kiến trúc đề tài)*

### 1.1. Bối cảnh và Vấn đề nghiên cứu tại Bến xe Huế
*   1.1.1. Thực trạng hạ tầng và luồng vận hành phương tiện tại Bến xe khách phía Nam TP. Huế.
*   1.1.2. Hiện trạng hệ thống quản lý tập trung hiện hữu (`benxehue.cloud`) và các hạn chế cần nâng cấp.
*   1.1.3. Bài toán kiểm soát không dừng tại cổng: Yêu cầu thông xe nhanh, chống gian lận biển số và tự động hóa thu phí lượt/lưu đêm.

### 1.2. Cơ sở lý thuyết về Công nghệ RFID băng tần siêu cao (UHF RFID)
*   1.2.1. Cấu trúc hệ thống RFID UHF thụ động (Passive UHF) và tiêu chuẩn giao thức EPCglobal Class 1 Gen 2 (ISO/IEC 18000-6C).
*   1.2.2. Dải băng tần vận hành tại Việt Nam (918,4 – 923 MHz theo Thông tư 08/2021/TT-BTTTT — thiết bị nhận dạng vô tuyến điện, ≤ 500 mW ERP).
*   1.2.3. Cường độ tín hiệu nhận được (RSSI) và hiện tượng đa đường (Multipath fading).
*   1.2.4. Cơ chế chống va chạm (Anti-collision protocols: Q-Algorithm, Slotted ALOHA).
*   1.2.5. Các yếu tố vật lý ảnh hưởng đến bến xe: Phản xạ kim loại thân vỏ xe khách, hấp thụ sóng do nước mưa, góc phân cực của ăng-ten (Circular vs Linear Polarization).

### 1.3. Cơ sở lý thuyết về Thị giác máy tính và Nhận diện biển số tự động (ALPR)
*   1.3.1. Tổng quan bài toán Nhận dạng biển số phương tiện tự động (ALPR - Automatic License Plate Recognition).
*   1.3.2. Mạng nơ-ron tích chập (CNN) và kiến trúc mô hình phát hiện đối tượng YOLOv8 (You Only Look Once phiên bản 8).
*   1.3.3. Các thuật toán tiền xử lý thị giác máy tính: Cân bằng biểu đồ độ xám cục bộ CLAHE, lọc nhiễu Gaussian, biến đổi phối cảnh Perspective Transform.
*   1.3.4. Công nghệ nhận dạng ký tự quang học (OCR) trên cơ sở Deep Learning (PaddleOCR / CRNN / CTC Loss).
*   1.3.5. Tiêu chuẩn biển số phương tiện giao thông đường bộ Việt Nam (Quy chuẩn kích thước, màu sắc biển vàng/trắng/xanh, phân bổ 1 dòng và 2 dòng theo Thông tư 24/2023/TT-BCA).
*   1.3.6. Bài toán phân loại loại xe (Bus, Sedan, Truck, Van) và nhận diện màu sơn hỗ trợ đối chiếu.

### 1.4. Kiến trúc thu nhận dữ liệu thiết bị IoT và Xử lý sự kiện phân tán
*   1.4.1. So sánh mô hình kết nối truyền thông công nghiệp: Giao thức HTTP RESTful, WebSocket và MQTT.
*   1.4.2. Kiến trúc hướng sự kiện (Event-Driven Architecture) trong kiểm soát trạm vào/ra.
*   1.4.3. Cơ chế đệm hàng đợi (Message Queue / Asynchronous Job Processing) bảo đảm chống nghẽn và toàn vẹn dữ liệu khi lưu lượng xe tăng đột biến.

### 1.5. Tổng quan công nghệ nền tảng và An toàn thông tin
*   1.5.1. Nền tảng Backend Laravel 11/12 (PHP 8.3+) và kiến trúc MVC/Service Repository.
*   1.5.2. Hệ quản trị cơ sở dữ liệu quan hệ MySQL và kỹ thuật tối ưu đánh chỉ mục (B-Tree Indexing).
*   1.5.3. Dịch vụ AI Microservice trên nền tảng Python (FastAPI, OpenCV, PyTorch, Ultralytics).
*   1.5.4. Giao thức thanh toán tự động VietQR Napas 247 và Webhook đối soát tài chính ngân hàng.
*   1.5.5. An toàn thông tin và bảo vệ dữ liệu cá nhân theo Nghị định 13/2023/NĐ-CP (mã hóa đường truyền, ẩn danh dữ liệu biển số khi lưu trữ).

### 1.6. Khảo sát các công trình liên quan và Khoảng trống nghiên cứu (State of the Art & Research Gap)
*   1.6.1. Khảo sát các giải pháp thu phí không dừng ETC trên cao tốc (VETC, ePass) và rào cản khi áp dụng vào bến xe đô thị.
*   1.6.2. Khảo sát các hệ thống bãi xe thông minh thuần thị giác máy tính (LPR-only parking).
*   1.6.3. Bảng so sánh tổng hợp các giải pháp hiện nay (Ưu điểm, Nhược điểm, Chi phí, Khả năng mở rộng).
*   1.6.4. Khoảng trống công nghệ (Research Gap) và giải pháp tiếp cận của đề tài: Kết hợp động RFID + Camera với cơ chế dung hợp mềm (Soft Fusion) giải quyết triệt để rủi ro lệch thẻ và xe vãng lai.

---

## CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG (SYSTEM ANALYSIS, DESIGN AND IMPLEMENTATION)
*(Khối lượng dự kiến: 35 – 40 trang. Đây là chương xương sống kỹ thuật, phản ánh mã nguồn thực tế và sáng tạo công nghệ)*

### 2.1. Khảo sát hiện trạng và Phân tích nghiệp vụ tại Bến xe Huế
*   2.1.1. Sơ đồ mặt bằng luồng giao thông Bến xe phía Nam Huế (Cổng số 1: Làn vào Ingate, Làn ra Outgate, Bãi đỗ, Nhà chờ).
*   2.1.2. Quy trình nghiệp vụ tiếp nhận phương tiện định kỳ (Xe hợp đồng, xe tuyến cố định FUTA, Thành Bưởi,...) và xe vãng lai.
*   2.1.3. Quy trình tính toán giá dịch vụ lưu bến, phát hiện phương tiện quá giờ và xử lý vi phạm.
*   2.1.4. Điểm tích hợp (Integration Points) giữa phân hệ mới và hệ thống máy chủ `benxehue.cloud`.

### 2.2. Phân tích yêu cầu hệ thống
*   2.2.1. Yêu cầu chức năng (Functional Requirements - FR1 đến FR12: Đăng ký thẻ, Giám sát cổng trực tiếp, Quản lý ví đội xe, Hạch toán giao dịch VietQR, Nhật ký kiểm soát audit log,...).
*   2.2.2. Yêu cầu phi chức năng (Non-Functional Requirements - NFR: Thời gian phản hồi $\le 1.5s$, độ khả dụng $99.9\%$, tải tối đa 60 xe/phút, bảo mật token API).
*   2.2.3. Sơ đồ Use Case tổng quát và Usecase chi tiết các tác nhân (Admin bến xe, Nhân viên trực cổng, Chủ doanh nghiệp vận tải, Tài xế).
*   2.2.4. Sơ đồ hoạt động (Activity Diagrams) cho 2 luồng: Xe qua cổng vào (Check-in) và Xe qua cổng ra (Check-out).

### 2.3. Thiết kế kiến trúc tổng thể và Bố trí hình học thiết bị hiện trường
*   2.3.1. Kiến trúc phân tầng hệ thống (Physical Device Layer $\rightarrow$ Edge AI/IoT Processing Layer $\rightarrow$ Application Backend Server $\rightarrow$ Client Presentation Layer).
*   2.3.2. Tính toán quang học và bố trí hình học Camera: Tiêu cự 3.6mm/6.0mm, góc nghiêng $15^\circ - 18^\circ$, khoảng cách lấy nét tối ưu $3.5m - 5.5m$.
*   2.3.3. Tính toán bức xạ ăng-ten RFID UHF: Góc mở búp sóng (Beamwidth $70^\circ \times 70^\circ$), tầm quét bao phủ vùng đọc $4.0m - 6.0m$ đồng bộ với tiêu điểm camera.

### 2.4. Thiết kế Cơ sở dữ liệu quan hệ (Database Design & ERD)
*   2.4.1. Sơ đồ quan hệ thực thể (ERD 7 bảng cốt lõi):
    *   `vehicles` (Quản lý hồ sơ định danh xe, biển số, loại xe, màu sắc).
    *   `rfid_tags` (Mã EPC, TID, ngày kích hoạt, trạng thái hoạt động).
    *   `vehicle_tag_assignments` (Lịch sử liên kết xe - thẻ, chống tráo thẻ).
    *   `gate_devices` (Quản lý đầu đọc RFID IP, Camera RTSP, Barrier GPIO).
    *   `gate_events` (Nhật ký sự kiện quét thô: timestamp, raw EPC, raw plate, confidence).
    *   `gate_passages` (Phiên lưu bến hoàn chỉnh: check-in, check-out, thời gian lưu bến, phí dịch vụ).
    *   `fleet_wallets` & `wallet_transactions` (Tài khoản trả trước doanh nghiệp, trừ tiền tự động không dừng).
*   2.4.2. Từ điển dữ liệu chi tiết và chiến lược thiết lập khóa ngoại, chỉ mục tìm kiếm tối ưu.

### 2.5. Thuật toán Lọc khử đọc trùng RFID (Sliding Window De-duplication)
*   2.5.1. Phân tích hiện tượng "Bão đọc RFID" (Tag chatter: 1 xe chạy qua sinh ra 30 - 50 gói tin đọc/giây).
*   2.5.2. Thiết kế thuật toán cửa sổ trượt động với độ phức tạp thời gian $\mathcal{O}(1)$:
    *   *Mã giả thuật toán (Pseudocode)*.
    *   Cơ chế Cache TTL Memory (Redis/RAM Cache) khóa thẻ trong khoảng $\Delta t_{cool} = 15$ giây.
*   2.5.3. Thuật toán phân định chiều chuyển động xe dựa trên chênh lệch pha/cường độ RSSI giữa hai ăng-ten (Antenna Pair Direction Logic).

### 2.6. Pipeline Thị giác máy tính nhận dạng phương tiện (3-Stage ALPR Pipeline)
*   2.6.1. Giai đoạn 1 (Giai đoạn Dò tìm): Phát hiện vùng bao biển số phương tiện (Bounding Box Detection) bằng mô hình YOLOv8n/YOLOv8s.
*   2.6.2. Giai đoạn 2 (Giai đoạn Chuẩn hóa): Cắt vùng biển số (ROI Crop), cân bằng sáng thích nghi CLAHE, nắn thẳng góc xoay phối cảnh (Warp Perspective).
*   2.6.3. Giai đoạn 3 (Giai đoạn Nhận dạng Ký tự): Trích xuất chuỗi ký tự bằng PaddleOCR, giải thuật đối chiếu Regex định dạng biển số Việt Nam (Khử nhầm lẫn O-0, I-1, B-8, Z-2).
*   2.6.4. Phân loại loại phương tiện và nhận dạng màu sơn xe bằng mô hình ResNet50 trích xuất đặc trưng màu sắc không gian HSV.

### 2.7. Thuật toán Hợp nhất Cảm biến Đa nguồn (Multi-Sensor Fusion Engine)
*   2.7.1. Định nghĩa bài toán dung hợp thời gian thực giữa 2 luồng sự kiện bất đối xứng về độ trễ ($T_{rfid} \approx 20ms$ vs $T_{vision} \approx 70ms$).
*   2.7.2. Giải thuật ghép cặp theo cửa sổ thời gian (Temporal Window Matching $\Delta t_{window} \le 5.0s$).
*   2.7.3. Ma trận quyết định và tính toán điểm tin cậy tổng hợp ($S_{fusion}$):
    *   **Trạng thái 1: Verified (Khớp hoàn toàn)** $\rightarrow$ Mức tin cậy 100%, tự động mở barrier, trừ ví fleet.
    *   **Trạng thái 2: Mismatch (Lệch thẻ - Nghi vấn gian lận)** $\rightarrow$ Kích hoạt cảnh báo đỏ, giữ barrier đóng, thông báo nhân viên an ninh.
    *   **Trạng thái 3: Camera-Only (Xe vãng lai)** $\rightarrow$ Mở luồng cấp vé điện tử VietQR động, hạch toán tiền mặt/chuyển khoản.
    *   **Trạng thái 4: RFID-Only (Biển số bị che khuất/bùn bẩn)** $\rightarrow$ Cơ chế suy giảm linh hoạt (Graceful Degradation), đối chiếu danh bạ đội xe để xử lý có điều kiện.

### 2.8. Thiết kế phân hệ Giám sát Thời gian thực và Thanh toán Động
*   2.8.1. Thiết kế Giao diện Giám sát Cổng trực tiếp (`GateMonitorController` & View Blade Responsive): Bộ đếm thời gian thực đồng bộ đồng hồ máy chủ, camera snapshot hiển thị tức thì, OSD Overlay thông tin xe.
*   2.8.2. Động cơ tính phí lưu bến tự động (Dynamic Pricing Engine): Biểu phí lũy tiến theo loại xe (xe dưới 16 chỗ, 29 chỗ, 45 chỗ) và khoảng thời gian (dưới 30 phút miễn phí, theo giờ, qua đêm).
*   2.8.3. Tích hợp cổng thanh toán VietQR Napas 247: Tự động phát sinh mã QR kèm mã giao dịch duy nhất, Webhook tiếp nhận biến động số dư ngân hàng theo thời gian thực.

### 2.9. Triển khai và Kiểm thử phần mềm
*   2.9.1. Thiết kế bộ công cụ giả lập kiểm thử (Simulation Engine): Giả lập 4 kịch bản vận hành thực tế tại cổng để kiểm thử logic và hiệu năng.
*   2.9.2. Triển khai bộ kiểm thử tự động hóa đa phân hệ (PHPUnit/Flutter/unittest): số test chốt hiện hành theo `docs/reports/PROJECT_FACTS.md` — Backend 801 passed / 6.980 assertions; Mobile 151; AI 178; Edge 148 (6 bộ).

---

## CHƯƠNG 3: THỰC NGHIỆM, ĐÁNH GIÁ VÀ KẾT LUẬN (EXPERIMENTS, EVALUATION AND CONCLUSION)
*(Khối lượng dự kiến: 20 – 25 trang. Báo cáo số liệu thực chứng, biểu đồ định lượng và nhận xét khoa học)*

### 3.1. Thiết kế thí nghiệm và Môi trường thực nghiệm
*   3.1.1. Cấu hình môi trường phần cứng và máy chủ thử nghiệm (CPU Intel Core i7, GPU NVIDIA RTX, RAM 16GB, Camera IP Hikvision 2K, Đầu đọc RFID UHF 4 cổng Impinj/Chafon).
*   3.1.2. Mô tả bộ dữ liệu thực nghiệm (Dataset):
    *   514 hình ảnh và video thực tế thu thập tại Bến xe phía Nam Huế trong các điều kiện: Ban ngày, Ban đêm ngược sáng, Trời mưa, Xe di chuyển tốc độ $10 - 30 km/h$.
*   3.1.3. Các chỉ số đánh giá định lượng (Evaluation Metrics): Precision, Recall, F1-Score, mAP@0.5, Tỷ lệ đọc đúng thẻ (Read Rate), Độ trễ phản hồi (End-to-End Latency).

### 3.2. Kết quả thực nghiệm Kênh RFID UHF
*   3.2.1. Tỷ lệ đọc đúng theo khoảng cách quét ($1m, 3m, 5m, 7m$) và vị trí dán thẻ (Kính lái, Đèn pha, Gương chiếu hậu).
*   3.2.2. Ảnh hưởng của tốc độ phương tiện ($10 km/h, 20 km/h, 30 km/h$) đến xác suất nhận diện thẻ.
*   3.2.3. Hiệu quả của giải thuật khử đọc trùng Sliding Window: Giảm $98.4\%$ tải xử lý dư thừa cho máy chủ backend *(ước tính thiết kế — chưa đo)*.

### 3.3. Kết quả thực nghiệm Kênh Thị giác máy tính ALPR
*   3.3.1. Kết quả huấn luyện mô hình nền YOLOv8n (20 epochs, 514 ảnh) — chỉ số val trong train-run tại `ai_service/weights/training_metrics.json`: Precision 98,63%, Recall 99,69%, mAP@0.5 99,43% (chỉ tham khảo, không phải bằng chứng tổng quát hóa).
*   3.3.2. Đánh giá độ chính xác nhận diện biển số trên **holdout đêm độc lập 47 ảnh/17 xe**: Precision 100,00%, Recall 93,62%, **mAP@0.5 93,50%**; trung bình 3 seed **87,80% ± 6,65** (`docs/AI_SERVICE_EVAL.md`). **Chưa đạt ≥98% thực địa.**
*   3.3.3. Đánh giá theo điều kiện môi trường: **chưa có tập mưa có nhãn**; holdout đêm chỉ có 17 nhóm xe (12 nhóm biển không đọc được, 5 nhóm đọc được) — không tuyên bố các tỷ lệ ngày/đêm/mưa khi chưa có số đo.
*   3.3.4. Đánh giá thời gian xử lý (Latency benchmark) theo profiling thực tế: khung hình 39–101 ms; quyết định 392–635 ms (GPU/iGPU DirectML) — xem Bảng 3.6 luận văn và `docs/AI_SERVICE_PERF.md`.

### 3.4. Đánh giá Hiệu năng Hệ thống Dung hợp Đa cảm biến (Multi-sensor Fusion)
*   3.4.1. Bảng so sánh thực nghiệm 3 cấu hình vận hành:
    1.  Cấu hình A: Chỉ sử dụng RFID UHF (RFID-only).
    2.  Cấu hình B: Chỉ sử dụng Thị giác máy tính (Camera ALPR-only).
    3.  Cấu hình C: Dung hợp đa nguồn (RFID + Camera Fusion - Giải pháp đề tài).
*   3.4.2. Đối chứng 3 cấu hình: **chưa nghiệm thu thực địa** — chỉ nêu chỉ tiêu thiết kế (mục tiêu ≥98%) và số đo phòng thí nghiệm: holdout đêm 93,50% mAP@0.5 (3 seed 87,80% ± 6,65), benchmark F2 2 làn `igpu` 25/26 lượt, nghiệm thu trên bàn RFID Hopeland S130L 6/6 ĐẠT; chưa có bảng đo tỷ lệ nhận diện/thời gian thông xe thực địa (xem Bảng 3.7 luận văn).

### 3.5. Đánh giá Thực tế từ Doanh nghiệp ứng dụng (Công ty CP Bến xe Huế)
*   3.5.1. Báo cáo đánh giá của Ban Điều hành Bến xe phía Nam Huế về tính tiện dụng và độ ổn định của giao diện `gate-monitor`.
*   3.5.2. Hiệu quả kinh tế - xã hội: Giảm thiểu $100\%$ thất thoát tiền mặt lưu bến, loại bỏ ùn tắc cục bộ tại cổng ra đường Hoàng Quốc Việt.

### 3.6. Các hạn chế và Mối đe dọa đến tính hợp lệ (Threats to Validity)
*   3.6.1. Hạn chế về phần cứng pilot RFID diện rộng (phụ thuộc tiến độ đấu thầu lắp đặt của công ty vào cuối 2026).
*   3.6.2. Thách thức nhận diện khi biển số bị biến dạng cơ học nặng hoặc xe đi quá sát nhau (tailgating).

---

## KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN (CONCLUSION AND FUTURE WORK)
*   **Kết luận**:
    *   Tổng kết toàn bộ các kết quả đạt được đối chiếu với 6 nhiệm vụ đặt ra trong Đề cương chi tiết: Xây dựng thành công hệ thống tích hợp hoàn chỉnh phần mềm quản lý bến xe, giải thuật khử trùng RFID, pipeline nhận dạng ALPR tối ưu và bộ mô phỏng trực quan.
*   **Hướng phát triển trong tương lai**:
    *   1. Mở rộng mô hình hỗ trợ nhiều cổng song song (Multi-gate scaling).
    *   2. Ứng dụng mô hình chuỗi thời gian (LSTM/Transformer) dự báo lưu lượng xe cao điểm phục vụ phân luồng thông minh.
    *   3. Tích hợp cổng thanh toán giao thông quốc gia VETC / ePass mở rộng.

---

## TÀI LIỆU THAM KHẢO (REFERENCES - IEEE STANDARD)
*Tập hợp danh mục tối thiểu 20 – 30 tài liệu tham khảo trong nước và quốc tế được định dạng chuẩn IEEE, bao gồm:*
*   [1] EPCglobal, *"EPC™ Radio-Frequency Identity Protocols Generation-2 UHF RFID Standard,"* Specification for RFID Air Interface, 2015.
*   [2] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, *"You Only Look Once: Unified, Real-Time Object Detection,"* in IEEE CVPR, 2016.
*   [3] Bộ Giao thông Vận tải, *"Quy chuẩn kỹ thuật quốc gia về Bến xe khách (QCVN 45:2012/BGTVT),"* Nhà xuất bản Giao thông Vận tải, 2012.
*   [4] Bộ Công an, *"Thông tư số 24/2023/TT-BCA quy định về cấp, thu hồi đăng ký, biển số xe cơ giới,"* ban hành ngày 01/07/2023.
*   [5] Y. Du et al., *"PP-OCR: A Practical Ultra Lightweight OCR System,"* arXiv preprint arXiv:2009.09941, 2020.
*   *(Và các bài báo quốc tế uy tín về Multi-sensor Fusion, Smart Parking, IoT Data Collection).*

---

## PHỤ LỤC (APPENDICES)
*   **Phụ lục A:** Sơ đồ chi tiết thiết kế Cơ sở dữ liệu và Data Dictionaries.
*   **Phụ lục B:** Mã nguồn thuật toán cốt lõi (Sliding Window RFID & Dung hợp sự kiện PHP/Python).
*   **Phụ lục C:** Bản ghi nhật ký kiểm thử tự động (204 Automated Unit/Feature Tests Report).
*   **Phụ lục D:** Biên bản khảo sát thực địa và Phiếu xác nhận đánh giá của Công ty CP Bến xe Huế.

---

## BẢNG KIỂM TRA CHẤT LƯỢNG (COMPLIANCE CHECKLIST CHỐNG SAI LỆCH)

| Tiêu chí | Yêu cầu chuẩn VKU | Trạng thái dự án | Mã nguồn / Tài liệu đối soát |
| :--- | :--- | :---: | :--- |
| **Bố cục tổng thể** | 3 Chương (Lý thuyết $\rightarrow$ Thiết kế $\rightarrow$ Đánh giá) | Đạt chuẩn 100% | Khung sườn này |
| **Đề cương chi tiết** | Khớp 6 tiểu mục Chương 1, 9 tiểu mục Chương 2 | Khớp 100% | `docs/De_cuong_chi_tiet_DATN.docx` |
| **Bản nháp Chương 2** | Thiết kế hệ thống, ERD, Sơ đồ lớp, Giải thuật | Đã hoàn thành | `docs/LUAN_VAN_CHUONG_2_THIET_KE_HE_THONG.md` |
| **Bản nháp Chương 1** | Tổng quan công nghệ, RFID UHF, YOLOv8, ALPR | Sẵn sàng viết | Chuẩn bị triển khai theo khung sườn |
| **Số liệu thực nghiệm** | Dataset 514 ảnh + holdout đêm 47 ảnh/17 xe; mAP@0.5 93,50%; test theo `PROJECT_FACTS.md`; latency theo profiling thực tế | Đã có thực chứng | `ai_service/`, `tests/Feature/`, `docs/AI_SERVICE_EVAL.md` |
| **Tài liệu tham khảo** | Định dạng số thứ tự ngoặc vuông IEEE `[1]` | Đúng quy định | Phù hợp chuẩn quốc tế VKU |
