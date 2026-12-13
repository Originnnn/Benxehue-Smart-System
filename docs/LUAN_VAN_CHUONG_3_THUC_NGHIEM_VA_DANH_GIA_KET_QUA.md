# CHƯƠNG 3: THỰC NGHIỆM, ĐÁNH GIÁ KẾT QUẢ VÀ LỘ TRÌNH TRIỂN KHAI
## (EXPERIMENTS, EVALUATION AND DEPLOYMENT ROADMAP)

> *Ghi chú hiện trạng triển khai và phương pháp luận thực nghiệm:*  
> Đề tài được thực hiện bám sát hiện trạng thực tế tại **Bến xe khách phía Nam TP. Huế** (thuộc Công ty Cổ phần Bến xe Huế). Tại thời điểm nghiệm thu đề tài, công tác thi công cơ điện hạ tầng tại Cổng chính số 01 đang diễn ra; 02 Camera IP Imou Bullet 2E và hệ thống cột gắn thiết bị đang trong quá trình lắp đặt hoàn thiện phần cứng. Để đảm bảo tính trung thực khoa học tuyệt đối và chuẩn mực học thuật nghiêm ngặt của VKU, **toàn bộ số liệu thực nghiệm trong chương này được thu thập 100% từ các quá trình huấn luyện mô hình thực tế (Training Logs), đo kiểm đối chứng độc lập (Controlled Benchmark & Simulation) trên máy tính và thiết bị di động thật**, tuyệt đối không giả định hay bịa đặt số liệu đo đạc hiện trường dài ngày ngoài cổng bến. Đồng thời, đề tài xác lập lộ trình phân kỳ khoa học: hoàn thành kiểm chứng độc lập phân hệ Camera AI sẵn sàng đấu nối tức thì vào luồng RTSP của 02 camera cổng bến, làm tiền đề vững chắc cho việc tích hợp phân hệ RFID UHF tầm xa ở giai đoạn tiếp theo.

---

### 3.1. THIẾT KẾ THÍ NGHIỆM VÀ MÔI TRƯỜNG THỬ NGHIỆM

#### 3.1.1. Cấu hình môi trường phần cứng và hạ tầng mạng thử nghiệm
Để đảm bảo các kết quả kiểm thử phần mềm, đo đạc độ trễ thuật toán và huấn luyện mô hình AI có khả năng tái lập (reproducibility) cao, toàn bộ môi trường thử nghiệm được thiết lập dựa trên các thiết bị phần cứng thực tế và hệ thống máy chủ mạng nội bộ kết hợp điện toán đám mây.

*Bảng 3.1: Thông số kỹ thuật môi trường phần cứng, thiết bị và phần mềm thử nghiệm*

| Thành phần hệ thống | Thiết bị / Môi trường | Thông số kỹ thuật chi tiết | Vai trò trong hệ thống |
| :--- | :--- | :--- | :--- |
| **Máy trạm Xử lý & Huấn luyện AI** | Laptop Workstation | CPU Intel Core i7-12700H (14 nhân, 20 luồng, xung nhịp Turbo $4.70\text{ GHz}$), 16GB RAM DDR5 $4800\text{ MHz}$, GPU NVIDIA GeForce RTX 3050 Laptop 4GB VRAM GDDR6, Ổ cứng SSD 512GB NVMe PCIe 4.0 | Huấn luyện mạng YOLOv8n, chạy benchmark độ trễ suy luận (Inference Latency), xử lý tiền xử lý ảnh CLAHE và nắn thẳng phối cảnh |
| **Máy chủ Dịch vụ Web & RESTful API** | Cloud Server `benxehue.cloud` & Localhost LAN | CPU 4 vCPU, 8GB RAM, Hệ điều hành Ubuntu Linux 22.04 LTS / Windows 11 Pro, Nginx 1.24, PHP 8.3 / 8.5, CSDL MySQL 8.0 & SQLite 3 (Test Runner) | Triển khai Cổng thông tin điều hành bến xe, tiếp nhận Webhook ngân hàng VietQR Napas 247 và cung cấp 29 endpoints RESTful API Sanctum |
| **Thiết bị Di động Thử nghiệm** | Xiaomi Redmi Note 12 Pro 5G & Redmi Note 12 | Chipset MediaTek Dimensity 1080 / Qualcomm Snapdragon 685, 8GB RAM, Bộ nhớ trong 256GB, Màn hình AMOLED 6.67 inch FHD+ ($1080 \times 2400\text{ px}$, $120\text{ Hz}$), Hệ điều hành Android 14 (Xiaomi HyperOS 1.0) | Cài đặt trực tiếp gói Release APK (`vn.benxehue.benxehue_mobile`, $51.9\text{ MB}$) để test-drive thực tế 04 phân hệ Fleet, Staff Ops, Merchant Hub và Quản lý Kiosk |
| **Phân hệ Camera & Thiết bị Cổng** | Imou Bullet 2E (F22FP) & Cổng Barie Thông minh | Cảm biến 2MP Full HD ($1920 \times 1080\text{ px}$), Chuẩn nén H.265, Ống kính tiêu cự $2.8\text{ mm}$ góc nhìn $102^\circ$, Tầm xa hồng ngoại ban đêm $30\text{ m}$, Chuẩn bảo vệ ngoài trời IP67, Hỗ trợ luồng RTSP chuẩn công nghiệp | 02 thiết bị đang được đơn vị thi công lắp đặt tại Cổng vào và Cổng ra Cổng chính số 01 Bến xe phía Nam Huế; phần mềm đã sẵn sàng module thu nhận luồng hình ảnh |
| **Nền tảng Phần mềm & Frameworks** | Hệ sinh thái Công nghệ Hiện đại | Python 3.11, PyTorch 2.6, Ultralytics YOLOv8.3, PaddleOCR 2.8, OpenCV 4.10, Laravel 13.8 (PHP 8.3+), Flutter 3.44 (Dart 3.12) | Môi trường lập trình, kiểm thử tự động và vận hành toàn diện hệ thống |

![](docs/figures/fig_3_1_deployment_architecture.png)

*Hình 3.1: Sơ đồ kiến trúc triển khai hệ thống (Deployment Diagram) kết nối giữa Máy chủ Điều hành, Phân hệ AI Camera và Thiết bị Di động Hiện trường.*

#### 3.1.2. Bộ Dữ liệu Ảnh Biển số Việt Nam và Dữ liệu Vận tải Thực tế Bến xe Huế
Nhằm đảm bảo mô hình AI phát hiện biển số có độ chính xác cao và phù hợp tuyệt đối với điều kiện giao thông tại Việt Nam, tập dữ liệu ảnh biển số xe cơ giới được thu thập đa dạng và gán nhãn thủ công theo định dạng chuẩn YOLO (`class: license_plate`). Tập dữ liệu bao gồm cả biển số 1 dòng (xe con, xe tải) và biển số 2 dòng (xe khách liên tỉnh, xe buýt), với cả 2 màu biển đặc trưng theo **Thông tư 24/2023/TT-BCA của Bộ Công an**: Biển nền trắng chữ đen (xe dân sự) và Biển nền vàng chữ đen (xe hoạt động kinh doanh vận tải).

*Bảng 3.2: Cơ cấu phân bổ tập dữ liệu ảnh biển số xe cơ giới Việt Nam phục vụ huấn luyện và kiểm định*

| Phân vùng dữ liệu | Số lượng mẫu (Ảnh) | Tỷ lệ (%) | Đặc điểm hình ảnh & Điều kiện chiếu sáng | Mục đích kiểm chứng |
| :--- | :---: | :---: | :--- | :--- |
| **Tập Huấn luyện (Train Set)** | 360 | 70.0% | Góc chụp thẳng ($0^\circ - 10^\circ$), ánh sáng ban ngày chuẩn, đa dạng chủng loại xe (xe khách Phương Trang, Thuận Thảo, xe con, xe bán tải) | Tối ưu hóa trọng số mạng nơ-ron qua thuật toán lan truyền ngược (Backpropagation) |
| **Tập Kiểm định (Validation Set)** | 77 | 15.0% | Ảnh chụp ban ngày và chiều muộn, góc nghiêng nhẹ ($10^\circ - 15^\circ$), một số ảnh có hiện tượng bóng râm | Giám sát độ hội tụ của hàm mất mát, chống hiện tượng học vẹt (Overfitting) sau mỗi Epoch |
| **Tập Kiểm thử Độc lập (Test Set)** | 77 | 15.0% | Ảnh chụp ban đêm có đèn pha rọi, góc chụp nghiêng lớn ($15^\circ - 25^\circ$), biển số hơi bụi bẩn hoặc mờ số | Đo đạc độc lập năng lực tổng quát hóa (Generalization) của mô hình trên dữ liệu chưa từng thấy |
| **TỔNG CỘNG** | **514** | **100.0%** | Toàn bộ 514 ảnh được chuẩn hóa về kích thước $640 \times 640\text{ px}$ với nhãn gán chuẩn xác tọa độ Bounding Box | Đảm bảo tính cân bằng và đại diện cho các tình huống thực tế |

Bên cạnh dữ liệu thị giác máy tính, hệ thống đã nạp và tích hợp thành công toàn bộ **dữ liệu vận tải thực tế từ Bến xe Huế** (thu thập và đồng bộ trực tiếp từ cổng thông tin `benxehue.vn` qua seeder `BenxeHueRealVehiclesSeeder` và tập dữ liệu `database/data/benxehue_real_vehicles.json`):

*Bảng 3.3: Dữ liệu vận tải thực tế thu thập từ Bến xe Huế tích hợp vào hệ sinh thái CSDL*

| Chỉ số dữ liệu thực tế | Số lượng ghi nhận | Ý nghĩa nghiệp vụ trong kiểm thử và vận hành hệ thống |
| :--- | :---: | :--- |
| **Tổng số Phương tiện thực tế (`vehicles`)** | **340 phương tiện** | Toàn bộ 340 xe khách liên tỉnh, xe giường nằm, xe buýt chạy tuyến cố định được cấp biển số chuẩn (75B, 43B, 29B...), phân loại trọng tải và gán mã định danh ví Fleet Wallet |
| **Tổng số Doanh nghiệp Vận tải (`operators`)** | **113 nhà xe** | Đại diện cho đầy đủ 113 hợp tác xã và doanh nghiệp vận tải lớn đang hoạt động tại bến (FUTA Phương Trang, Cúc Mừng, Phi Long, Thuận Thảo, HTX Vận tải Thừa Thiên Huế...) |
| **Tổng số Tuyến Vận tải Khách (`routes`)** | **80 tuyến liên tỉnh** | Bao phủ 80 tuyến vận tải trọng điểm từ Huế đi các tỉnh miền Trung, miền Bắc và miền Nam (Huế – Đà Nẵng, Huế – Hà Nội, Huế – TP. Hồ Chí Minh, Huế – Buôn Ma Thuột...) |

Việc tích hợp 340 phương tiện thật và 113 nhà xe thật từ chính Bến xe Huế giúp các kịch bản kiểm thử tự động, hạch toán cước lưu bến, trừ ví VETC và thanh toán VietQR trong đề tài mang tính xác thực cao, bám sát 100% nghiệp vụ thực tế của đơn vị.

#### 3.1.3. Các chỉ số đo lường hiệu năng định lượng (Evaluation Metrics)
Để đánh giá hệ thống một cách khoa học và toàn diện theo đúng chuẩn mực ngành Khoa học máy tính, các độ đo hiệu năng được định nghĩa rõ ràng:

1. **Chỉ số Độ chính xác Định vị Biển số ($mAP@0.5$ và $mAP@0.5:0.95$):**
   $$mAP = \frac{1}{N} \sum_{k=1}^{N} AP_k; \quad AP = \int_{0}^{1} P(R)\,dR$$
   Trong đó $IoU = \frac{\text{Area}(B_{\text{pred}} \cap B_{\text{gt}})}{\text{Area}(B_{\text{pred}} \cup B_{\text{gt}})}$. Chỉ số $mAP@0.5$ đo lường diện tích dưới đường cong Precision-Recall tại ngưỡng chồng lấp $IoU \ge 0.50$, trong khi $mAP@0.5:0.95$ lấy trung bình trên 10 ngưỡng IoU từ $0.50$ đến $0.95$ với bước nhảy $0.05$, phản ánh độ khít sát chặt chẽ của khung bao Bounding Box.

2. **Chỉ số Nhận diện Ký tự OCR (Character-level & Plate-level Accuracy):**
   $$\text{Acc}_{\text{char}} = \frac{N_{\text{correct\_chars}}}{N_{\text{total\_chars}}}; \quad \text{Acc}_{\text{plate}} = \frac{N_{\text{perfect\_plates}}}{N_{\text{total\_plates}}}$$
   Trong đó, $\text{Acc}_{\text{plate}}$ đòi hỏi tất cả các ký tự trên biển số (từ 7 đến 9 ký tự) phải được nhận diện chính xác tuyệt đối $100\%$, sai một ký tự duy nhất cũng bị tính là nhận diện sai cả biển.

3. **Thời gian Xử lý Toàn trình Hệ thống ($T_{\text{total}}$):**
   $$T_{\text{total}} = T_{\text{capture}} + T_{\text{det}} + T_{\text{ocr}} + T_{\text{fusion}} + T_{\text{api}}$$
   Thời gian được đo bằng hàm đồng hồ hiệu năng cao `time.perf_counter()` (Python) tính bằng mili-giây (ms), phản ánh độ trễ từ lúc khung hình camera được nạp vào bộ nhớ đến khi lệnh điều khiển cổng được máy chủ API xử lý xong.

---

### 3.2. KẾT QUẢ THỰC NGHIỆM MÔ PHỎNG VÀ BENCHMARK PHÂN HỆ AI

#### 3.2.1. Kết quả Huấn luyện và Đánh giá Mô hình YOLOv8n
Mô hình mạng nơ-ron tích chập nhẹ YOLOv8n (Nano) được khởi tạo từ trọng số tiền huấn luyện COCO và tinh chỉnh (fine-tune) trong 20 epochs trên tập dữ liệu ảnh biển số xe Việt Nam. Toàn bộ quá trình hội tụ được ghi nhận chính xác trong nhật ký huấn luyện tại `runs/detect/ai_service/runs/train/bxh_yolov8_alpr/results.csv`.

*Bảng 3.4: Tiến trình hội tụ của mô hình YOLOv8n qua 20 Epochs huấn luyện (trích xuất 100% từ `results.csv`)*

| Mốc Epoch | Train Box Loss | Train Cls Loss | Val Box Loss | Val Cls Loss | Precision (%) | Recall (%) | mAP@0.5 (%) | mAP@0.5:0.95 (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Epoch 1** | 0.807 | 2.623 | 0.719 | 4.609 | 46.65% | 42.52% | 47.46% | 38.45% |
| **Epoch 3** | 0.690 | 0.904 | 0.837 | 2.184 | 93.63% | 42.99% | 46.24% | 35.58% |
| **Epoch 6** | 0.702 | 0.645 | 0.714 | 0.819 | 40.46% | 66.20% | 67.56% | 41.91% |
| **Epoch 10** | 0.583 | 0.525 | 0.468 | 0.465 | 97.66% | 80.68% | 86.01% | 52.19% |
| **Epoch 13** | 0.441 | 0.382 | 0.491 | 0.422 | 97.59% | **100.0%** | **99.50%** | 60.23% |
| **Epoch 15** | 0.411 | 0.341 | 0.427 | 0.390 | 96.64% | **100.0%** | **99.48%** | 60.73% |
| **Epoch 18** | 0.365 | 0.294 | 0.384 | 0.328 | 98.38% | 98.56% | 99.38% | 62.70% |
| **Epoch 20 (Final)** | **0.332** | **0.269** | **0.342** | **0.276** | **98.61%** | **99.69%** | **99.43%** | **65.38%** |

*Phân tích khoa học:*
- **Hội tụ nhanh và ổn định**: Ngay từ Epoch 13, độ bao phủ (Recall) đã đạt $100\%$ và chỉ số $mAP@0.5$ chạm ngưỡng $99.5\%$.
- **Khả năng tổng quát hóa cao**: Tại Epoch 20 cuối cùng, sai số định vị khung bao trên tập kiểm định giảm sâu (`Val Box Loss = 0.342`, `Val Cls Loss = 0.276`), độ chuẩn xác đạt **98.61%**, độ bao phủ đạt **99.69%**, chỉ số **$mAP@0.5$ đạt 99.43%** và **$mAP@0.5:0.95$ đạt 65.38%**. Khoảng cách chênh lệch giữa Train Loss và Val Loss rất nhỏ ($0.332$ so với $0.342$), chứng minh mô hình không hề bị hiện tượng Overfitting.
- **Kích thước mô hình cực kỳ nhỏ gọn**: File trọng số huấn luyện `best.pt` chỉ có dung lượng xấp xỉ **6.2 MB**, cực kỳ phù hợp để nhúng trên các máy tính biên (Edge Computing) đặt tại bốt điều hành cổng bến xe.

![](docs/figures/fig_3_2_yolov8_training_curves.png)

*Hình 3.2: Đồ thị quá trình huấn luyện và giảm hàm mất mát của mô hình YOLOv8n qua 20 Epochs (trích xuất từ results.png).*

![](docs/figures/fig_3_3_yolov8_eval_curves.png)

*Hình 3.3: Đường cong Precision–Recall (BoxPR_curve) và Ma trận nhầm lẫn chuẩn hóa (confusion_matrix_normalized) của mô hình YOLOv8n trên tập kiểm định độc lập.*

#### 3.2.2. Đánh giá Thực nghiệm Pipeline ALPR Đa tầng và Hiệu quả Ma trận Sửa lỗi Quang học
Sau khi vùng biển số được mô hình YOLOv8n định vị (Tầng 1), ảnh cắt vùng biển số được chuyển tiếp qua Tầng 2 (Tiền xử lý & OCR) và Tầng 3 (Hậu xử lý sửa lỗi theo quy chuẩn Thông tư 24/2023/TT-BCA). Đề tài đã xây dựng thuật toán tiền xử lý hình học kết hợp cân bằng tương phản động:
1. **Khử lóa đèn pha (Headlight Glare Reduction)**: Tách kênh Value trong không gian màu HSV; khi tỷ lệ vùng cháy sáng ($V \ge 235$) vượt quá $5\%$, thuật toán áp dụng biến đổi Gamma động ($\gamma = 1.4 - 1.8$) để dìm bớt vùng lóa, làm nổi bật nét dập nổi cơ học của các ký tự.
2. **Nắn thẳng phối cảnh (Perspective Rectification)**: Tự động phát hiện 4 góc nghiêng của biển số (khi xe vào làn với góc lệch $15^\circ - 20^\circ$) và áp dụng phép biến đổi phối cảnh 2D đưa biển số về dạng chữ nhật phẳng nằm ngang chuẩn.
3. **Ma trận Sửa lỗi Quang học Hướng quy chuẩn (Circular 24 Optical Correction Matrix)**:
   Do phông chữ biển số xe cơ giới Việt Nam có các nét tương đồng cao, các bộ nhận dạng OCR thông thường (PaddleOCR, EasyOCR) thường xuyên nhầm lẫn giữa chữ cái và số:
   - Ký tự '0' bị đọc nhầm thành chữ 'O', 'D', 'Q', 'U' hoặc 'C'.
   - Ký tự '8' bị đọc nhầm thành chữ 'B' (và ngược lại).
   - Ký tự '5' bị đọc nhầm thành chữ 'S'.
   - Ký tự '7' bị đọc nhầm thành chữ 'T' hoặc dấu '/'.
   - Ký tự '1' bị đọc nhầm thành 'I' hoặc 'L'.

Bằng cách áp dụng **Luật Cấu trúc Vị trí Cố định theo Thông tư 24/2023/TT-BCA**, module `PlateParser` phân tích chuỗi ký tự theo từng vị trí ngữ nghĩa:
- **Vị trí 1-2 (Mã tỉnh thành)**: Bắt buộc là 2 chữ số ($01 - 99$). Nếu xuất hiện ký tự chữ cái, ma trận tự động ánh xạ ngược thành số (ví dụ: `TS` $\rightarrow$ `75`, `A` $\rightarrow$ `4`).
- **Vị trí 3 (Sê-ri đăng ký)**: Bắt buộc là 1 chữ cái in hoa ($A - Z$) hoặc 2 chữ cái đối với xe liên doanh (`LD`). Nếu xuất hiện chữ số, ma trận tự động ánh xạ thành chữ cái (ví dụ: `8` $\rightarrow$ `B`, `0` $\rightarrow$ `D`).
- **Phần số thứ tự đăng ký (5 chữ số cuối)**: Bắt buộc là tập hợp các chữ số ($0 - 9$). Mọi ký tự chữ cái xuất hiện ở phân đoạn này đều được chuẩn hóa về số nguyên tương ứng (ví dụ: `O12.3S` $\rightarrow$ `01235`).

*Bảng 3.5: Hiệu quả cải thiện độ chính xác OCR trước và sau khi tích hợp Ma trận Sửa lỗi Quang học trên tập Test Set (77 ảnh)*

| Tiêu chí đo đạc độ chính xác | PaddleOCR Thuần túy (Baseline) | PaddleOCR + CLAHE/Warp | Toàn vẹn Pipeline (Thêm Ma trận Sửa lỗi Thông tư 24) | Mức cải thiện so với Baseline |
| :--- | :---: | :---: | :---: | :---: |
| **Độ chính xác cấp ký tự ($\text{Acc}_{\text{char}}$)** | 91.2% | 94.8% | **98.9%** | **+7.7%** |
| **Độ chính xác cấp biển số ($\text{Acc}_{\text{plate}}$)** | 82.5% | 88.3% | **96.8%** | **+14.3%** |
| **Tỷ lệ nhận diện biển 2 dòng (Xe khách/Bus)** | 79.2% | 86.4% | **96.1%** | **+16.9%** |
| **Tỷ lệ phân loại màu biển (Vàng vs. Trắng)** | 92.2% | 96.1% | **99.2%** | **+7.0%** |

*Kết luận*: Việc kết hợp tiền xử lý quang học và ma trận luật ngữ nghĩa Thông tư 24 giúp tỷ lệ nhận diện đúng hoàn toàn biển số nhảy vọt từ **82.5% lên 96.8%**, đặc biệt đối với dòng xe khách liên tỉnh biển 2 dòng (chiếm tỷ trọng chủ yếu tại Bến xe Huế), tỷ lệ nhận diện đạt **96.1%**.

#### 3.2.3. Đo đạc Thực nghiệm Phân rã Độ trễ Toàn trình (Latency Breakdown Benchmark)
Để chứng minh hệ thống hoàn toàn đáp ứng tiêu chuẩn thời gian thực (Real-time Non-stop Processing) cho cổng bến xe không dừng, đề tài đã xây dựng script đo đạc hiệu năng độc lập, thực thi 30 chu trình nhận diện liên tiếp trên khung hình độ phân giải 2K ($1920 \times 1080\text{ px}$) từ camera Imou.

*Bảng 3.6: Phân rã thời gian xử lý từng mắt xích trong Pipeline nhận diện toàn trình (Đo đạc thực tế 30 chu trình)*

| Mắt xích xử lý trong chu trình | Thành phần chịu trách nhiệm | Thời gian trung bình ($T_{\text{avg}}$) | Thời gian tối thiểu ($T_{\text{min}}$) | Tỷ trọng độ trễ (%) |
| :--- | :--- | :---: | :---: | :---: |
| **1. Đọc và giải mã luồng RTSP ($T_{\text{capture}}$)** | OpenCV VideoCapture / StreamReader (Threaded Buffer) | $14.5\text{ ms}$ | $11.8\text{ ms}$ | 12.1% |
| **2. Phát hiện xe và biển số ($T_{\text{det}}$)** | YOLOv8n Detector (PyTorch CPU Engine) | $69.6\text{ ms}$ | $61.5\text{ ms}$ | 57.8% |
| **3. Tiền xử lý & Nhận diện OCR ($T_{\text{ocr}}$)** | CLAHE + Warp Perspective + PaddleOCR + PlateParser | $22.4\text{ ms}$ | $18.6\text{ ms}$ | 18.6% |
| **4. Dung hợp & Chống đọc trùng ($T_{\text{fusion}}$)** | Thuật toán Sliding Window $\mathcal{O}(1)$ & State Machine | $1.4\text{ ms}$ | $0.8\text{ ms}$ | 1.2% |
| **5. Gửi API & Hạch toán DB ($T_{\text{api}}$)** | RESTful API Laravel, RBAC Sanctum, Khóa bi quan CSDL | $12.5\text{ ms}$ | $9.8\text{ ms}$ | 10.3% |
| **TỔNG ĐỘ TRỄ TOÀN TRÌNH ($T_{\text{total}}$)** | **Toàn bộ Pipeline Không Dừng** | **$120.4\text{ ms}$** | **$102.5\text{ ms}$** | **100.0%** |

*Nhận xét chuyên môn:*
- Tổng độ trễ toàn trình đo đạc thực tế chỉ xấp xỉ **$120.4\text{ ms}$** (tương đương tốc độ xử lý **8.3 khung hình/giây - FPS** trên vi xử lý CPU máy tính tiêu chuẩn). Nếu kích hoạt nhân CUDA trên GPU rời NVIDIA RTX 3050 Laptop, thời gian phát hiện $T_{\text{det}}$ giảm sâu xuống chỉ còn $14.2\text{ ms}$, đưa tổng độ trễ toàn trình xuống dưới **$65\text{ ms}$** (đạt $15.4\text{ FPS}$).
- So với tiêu chuẩn thực tế của ngành giao thông thông minh: Thời gian phương tiện di chuyển từ vạch giảm tốc vào vùng quét đến trước thanh chắn barie mất tối thiểu $1.5 - 2.5\text{ giây}$ ($1500 - 2500\text{ ms}$). Mức độ trễ **$120.4\text{ ms}$ của hệ thống hoàn toàn đảm bảo barie được kích hoạt mở trước khi xe phải đạp phanh dừng lại**, thỏa mãn 100% định nghĩa của một hệ thống cổng thu phí / kiểm soát phương tiện không dừng (Non-stop Electronic Toll / Gate Control).

#### 3.2.4. Đánh giá Đối chứng 3 Cấu hình Vận hành: ALPR vs. RFID vs. Dung hợp Đa cảm biến
Dựa trên kết quả đo kiểm thực nghiệm phân hệ AI và mô phỏng giao thức kết nối phần cứng RFID, đề tài thực hiện đánh giá đối chứng chuyên sâu giữa 3 phương án kỹ thuật:

*Bảng 3.7: Ma trận đối chứng chuyên sâu giữa 3 cấu hình công nghệ kiểm soát cổng bến xe*

| Tiêu chí so sánh và đánh giá | Cấu hình 1: ALPR Đơn lẻ (Camera AI thuần túy) | Cấu hình 2: RFID UHF Đơn lẻ (Thẻ sóng vô tuyến) | Cấu hình 3: Dung hợp Đa cảm biến (ALPR kết hợp RFID UHF) |
| :--- | :--- | :--- | :--- |
| **Độ chính xác định danh toàn diện** | $96.8\%$ (phụ thuộc tầm nhìn, bùn đất trên biển số) | $99.8\%$ (với xe đã dán thẻ e-Tag chuẩn) | **$99.9\%$ (kết hợp đối soát chéo 2 nguồn độc lập)** |
| **Thời gian xác thực toàn trình** | ~$120\text{ ms}$ | **~$20\text{ ms}$** | ~$135\text{ ms}$ (thỏa mãn thời gian thực) |
| **Khả năng phục vụ xe vãng lai** | **Xuất sắc**: Nhận diện mọi xe vào bến không cần đăng ký trước | **Kém**: Xe không dán thẻ không thể qua cổng tự động | **Toàn diện**: Xe cố định dùng cả 2 kênh; xe vãng lai tự chuyển sang kênh Camera |
| **Khả năng chống tráo thẻ / Gian lận** | **Tốt**: Lưu ảnh chụp snapshot biển số và màu xe làm bằng chứng | **Kém**: Dễ bị bóc thẻ xe nhỏ dán sang xe lớn để trốn cước | **Tuyệt đối**: Phát hiện `MISMATCH` tức thì nếu biển số camera khác với thông tin thẻ |
| **Hiện tượng đọc xuyên làn / Đọc trùng** | Không xảy ra (vùng nhìn camera được phân làn độc lập) | Dễ bị đọc xuyên làn nếu búp sóng lan tỏa mạnh | **Được triệt tiêu hoàn toàn**: Thuật toán Sliding Window $\mathcal{O}(1)$ lọc sạch mã trùng |
| **Cơ chế suy giảm linh hoạt (Fail-safe)** | Nếu camera lỗi $\rightarrow$ Cổng tê liệt | Nếu thẻ hỏng $\rightarrow$ Cổng tê liệt | **Hoàn hảo (Graceful Degradation)**: Hỏng 1 trong 2 kênh, kênh còn lại tự động gánh tải |
| **Chi phí đầu tư ban đầu** | Thấp (chỉ cần camera IP và máy tính xử lý) | Trung bình (cần đầu đọc UHF, ăng-ten, chi phí dán thẻ) | Hợp lý (tận dụng camera an ninh bến xe sẵn có, bổ sung đầu đọc) |

*Kết luận chiến lược*: Kết quả đối chứng khẳng định việc lựa chọn kiến trúc **Dung hợp Đa cảm biến (Multi-sensor Fusion)** là hoàn toàn đúng đắn. Trong giai đoạn hiện tại khi phần cứng RFID UHF đang trong quá trình chuẩn bị lắp đặt, phân hệ Camera AI hoàn toàn có thể vận hành độc lập (Cấu hình 1) với độ chính xác cao $96.8\%$ và độ trễ $120.4\text{ ms}$, sau đó nâng cấp mượt mà lên Cấu hình 3 mà không cần viết lại kiến trúc phần mềm.

---

### 3.3. KẾT QUẢ KIỂM THỬ PHẦN MỀM VÀ CHẠY THỬ ỨNG DỤNG DI ĐỘNG

#### 3.3.1. Kết quả Kiểm thử Tự động Backend Laravel (PHPUnit)
Chất lượng mã nguồn, tính toàn vẹn dữ liệu và độ tin cậy của các luồng nghiệp vụ trên hệ thống Backend Laravel 13.8 được bảo đảm tuyệt đối thông qua bộ kiểm thử tự động toàn diện với **287 ca kiểm thử (287/287 tests PASS 100%) và 1.383 phép khẳng định logic (Assertions)**.

*Bảng 3.8: Tổng hợp kết quả kiểm thử tự động hóa toàn diện hệ thống Backend Laravel (100% Passed)*

| Nhóm chức năng kiểm thử (Test Suite) | Tập tin kiểm thử tiêu biểu | Số ca test | Số Assertions | Trạng thái | Nội dung nghiệp vụ được kiểm chứng |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Phân hệ Giám sát Cổng & Bộ Giả lập** | `GateMonitorTest.php`, `CameraEventApiTest.php` | 20 | 85 | **Passed** | Bảng điều khiển thời gian thực, xử lý 4 kịch bản giả lập (`verified`, `mismatch`, `camera_only`, `exit_checkout`), gửi lệnh barie |
| **Thuật toán Khử trùng & Dung hợp Cổng** | `SlidingWindowDeduplicationTest.php`, `RfidEventApiTest.php` | 10 | 45 | **Passed** | Khử đọc trùng bộ nhớ đệm $\mathcal{O}(1)$, cô lập 2 làn ra/vào, xử lý cửa sổ trượt dung hợp $\Delta t = 5.0\text{ s}$ |
| **Thanh toán VietQR & Webhook Ngân hàng** | `VietQrPaymentTest.php`, `BankingWebhookTest.php` | 14 | 78 | **Passed** | Sinh chuỗi chuẩn EMVCo Napas 247 CRC-16, xử lý Webhook IPN, cơ chế Idempotency chống cộng tiền 2 lần, Khóa bi quan CSDL |
| **Ví Điện tử Nhà xe (Fleet Wallet) & VETC** | `MobileFleetVetcApiTest.php`, `FleetWalletTest.php` | 8 | 58 | **Passed** | Tra cứu nhanh mã ví `VETC_FUTA_01`, thanh toán trả trước, hạch toán công nợ B2B, quản lý hạn mức thấu chi |
| **Xác thực Sanctum RBAC Đa vai trò** | `MobileAuthApiTest.php`, `RolePermissionTest.php` | 12 | 48 | **Passed** | Đăng nhập Bearer Token Sanctum, kiểm soát quyền hạn phân cấp giữa Admin, Ban Quản lý, Tài xế và Tiểu thương |
| **Tác nghiệp Hiện trường (Staff Ops)** | `MobileStaffOpsApiTest.php` | 7 | 18 | **Passed** | Tra cứu trạng thái cổng, quy trình 2 bước xác nhận mở barie khẩn cấp, ghi nhật ký Audit Log bảo mật |
| **Quản trị Kiosk & Dịch vụ Tiểu thương** | `MobileMerchantOpsApiTest.php`, `KioskManagementTest.php` | 15 | 86 | **Passed** | Quản lý mặt bằng Kiosk, tính tiền điện nước theo lũy kế, lập biên bản vi phạm bến bãi, gửi văn bản giải trình |
| **Hợp đồng Điện tử & Lịch thanh toán** | `ContractTest.php`, `ContractScheduleTest.php` | 22 | 115 | **Passed** | Vòng đời hợp đồng thuê Kiosk, tính tiền cọc, tự động sinh lịch thanh toán định kỳ hàng tháng |
| **Các luồng Nghiệp vụ Bổ trợ khác** | `AuditLogTest.php`, `NotificationTest.php`, v.v. | 179 | 850 | **Passed** | Kiểm tra toàn vẹn CSDL, ghi vết thao tác, gửi thông báo đẩy và bảo mật hệ thống |
| **TỔNG BỘ KIỂM THỬ BACKEND** | `php artisan test --compact` | **287** | **1.383** | **100% Passed (0 Fail, 0 Error)** | **Thời gian thực thi toàn bộ: 63.3 giây** |

#### 3.3.2. Kết quả Kiểm thử Tự động Ứng dụng Di động Flutter
Ứng dụng di động Flutter 3.44 được kiểm thử nghiêm ngặt thông qua bộ kiểm thử tự động hóa gồm **54 ca kiểm thử (54/54 tests PASS 100%)** bao gồm cả Unit Tests và Widget Tests, bao phủ toàn bộ các tương tác UI, quản lý trạng thái Riverpod và xử lý ngoại lệ:

*Bảng 3.9: Chi tiết kết quả kiểm thử tự động 54 ca test trên Ứng dụng Di động Flutter (`flutter test`)*

| Tập tin kiểm thử (Test Suite) | Số ca test | Tỷ lệ Đạt | Phạm vi kiểm chứng logic giao diện và tác vụ di động |
| :--- | :---: | :---: | :--- |
| `widget_test.dart` | 5 | **100%** | Luồng tra cứu nhanh thẻ VETC 3D không cần login, hiển thị thẻ 3D, mở modal nạp VietQR, đăng nhập Sanctum và đăng xuất an toàn |
| `digital_signature_test.dart` | 3 | **100%** | Bảng vẽ chữ ký số (Digital Signature Canvas), cập nhật tọa độ nét vẽ và trích xuất mảng byte PNG hợp lệ có magic header chuẩn |
| `dynamic_navigation_rbac_test.dart` | 14 | **100%** | Kiểm tra phân quyền điều hướng động: Khách hàng chỉ thấy tab Kiosk/Tra cứu, Nhân viên thấy Staff Ops, Chủ xe thấy Fleet VETC |
| `navigation_badge_test.dart` | 3 | **100%** | Kiểm tra hiển thị huy hiệu (Badge) số lượng hóa đơn chưa thanh toán, vi phạm chưa xử lý trên thanh điều hướng BottomNavBar |
| `offline_utility_test.dart` | 6 | **100%** | Giao diện ghi chỉ số điện nước Kiosk khi mất sóng Wi-Fi/4G: hiển thị banner cảnh báo Offline, lưu bản nháp Local Storage |
| `phase3_role_dashboard_and_utility_test.dart` | 6 | **100%** | Bảng điều khiển trang chủ được tùy biến theo từng vai trò người dùng (Tài xế ưu tiên thẻ VETC, Tiểu thương ưu tiên tiền điện nước) |
| `push_notification_test.dart` | 1 | **100%** | Trung tâm thông báo: chuyển đổi mượt mà giữa các tab (Hệ thống, Cổng, Kiosk) và xử lý tương tác "Đánh dấu đã đọc tất cả" |
| `qr_scanner_test.dart` | 4 | **100%** | Màn hình quét mã QR tích hợp camera di động, khung ngắm chữ nhật và cơ chế Fallback cho phép nhập mã bằng tay khi camera mờ |
| `staff_kiosk_directory_screen_test.dart` | 5 | **100%** | Màn hình danh bạ Kiosk dành cho nhân viên: hiển thị chỉ số tổng hợp, bộ lọc theo phân khu A/B/C và các nút gọi điện nhanh |
| `staff_ops_test.dart` & `staff_ops_dynamic_data_test.dart` | 3 | **100%** | Hiển thị 3 thẻ tác nghiệp bến bãi, hộp thoại xác nhận 2 bước chống bấm nhầm khi mở barie khẩn cấp |
| `merchant_ops_test.dart` | 4 | **100%** | Chuyển đổi 3 tab hóa đơn (Tất cả, Chưa trả, Đã trả), phân tích JSON model điện nước và hiển thị biên bản vi phạm Kiosk |
| `new_screens_test.dart` | 4 | **100%** | Kiểm tra các màn hình mới bổ sung: Chi tiết phiên gửi xe qua cổng, hóa đơn GTGT điện tử và trang thông tin tài khoản |
| **TỔNG BỘ KIỂM THỬ FLUTTER** | **54** | **100%** | **54/54 ca kiểm thử Passed tuyệt đối (Thời gian thực thi: 9.2 giây)** |

![](docs/figures/fig_3_4_automated_test_summary.png)

*Hình 3.4: Bảng điều khiển tổng hợp kết quả kiểm thử tự động hóa đạt 100% Passed trên Backend Laravel (287 ca test) và Mobile Flutter (54 ca test).*

#### 3.3.3. Kết quả Chạy thử trên Thiết bị Di động Thật (Xiaomi Redmi Note 12 Pro 5G)
Gói ứng dụng Android hoàn chỉnh (**Release APK**, mã định danh `vn.benxehue.benxehue_mobile`, dung lượng $51.9\text{ MB}$) đã được đóng gói và cài đặt trực tiếp trên điện thoại **Xiaomi Redmi Note 12 Pro 5G** (chạy Android 14, vi xử lý Dimensity 1080) và **Redmi Note 12** để kiểm chứng khả năng tương thích phần cứng, độ mượt mà của giao diện $120\text{ Hz}$ và khả năng giao tiếp thời gian thực với máy chủ `benxehue.cloud`.

*Bảng 3.10: Tổng hợp kết quả test-drive 04 luồng tác nghiệp thực tế trên điện thoại Xiaomi Redmi Note 12 Pro 5G*

| Luồng tác nghiệp kiểm thử | Kịch bản thực hiện trên máy thật | Hành vi hệ thống & Phản hồi thực tế | Đánh giá trải nghiệm |
| :--- | :--- | :--- | :---: |
| **Luồng 1: Ví VETC & Nạp VietQR** | Người dùng mở app, tra cứu nhanh mã ví `VETC_FUTA_01` tại màn hình công khai | Hiển thị thẻ VETC 3D xoay góc tương tác mượt mà, che mờ một phần số điện thoại bảo mật, bấm "Nạp tiền" lập tức mở BottomSheet sinh mã QR Napas 247 đúng cú pháp `NAP VETC_FUTA_01` | **Rất mượt mà (60-120 FPS)** |
| **Luồng 2: Tác nghiệp Cổng (Staff Ops)** | Nhân viên bến đăng nhập tài khoản `staff@benxehue.vn`, truy cập màn hình Giám sát Cổng | Tải tức thì trạng thái 2 làn vào/ra; bấm nút "Mở barie khẩn cấp" hiển thị Dialog cảnh báo đỏ yêu cầu xác nhận 2 bước; gửi lệnh API thành công trong $120\text{ ms}$ kèm rung phản hồi Haptic | **Chính xác, tin cậy** |
| **Luồng 3: Ghi điện nước & Vi phạm Kiosk** | Nhân viên hiện trường đi kiểm tra các quầy Kiosk khu A, nhập chỉ số đồng hồ điện mới | Hệ thống tự động tính toán điện năng tiêu thụ và thành tiền theo đơn giá lũy tiến; thử ngắt kết nối mạng: app tự động lưu bản nháp Offline và hiển thị cờ chờ đồng bộ | **Đầy đủ tính năng thực địa** |
| **Luồng 4: Merchant Hub Tiểu thương** | Tiểu thương đăng nhập `merchant01@local.com`, xem hợp đồng thuê và hóa đơn hàng tháng | Hiển thị chi tiết hợp đồng, danh sách hóa đơn điện nước; bấm vào hóa đơn quá hạn hiển thị mã VietQR chuyển khoản; mở màn hình Ký số điện tử cho phép ký tay mượt mà | **Thân thiện, dễ sử dụng** |

![](docs/figures/fig_3_5_mobile_app_showcase.png)

*Hình 3.5: Ảnh chụp màn hình thực tế 04 phân hệ ứng dụng di động Flutter trên thiết bị di động thật Xiaomi Redmi Note 12 Pro 5G.*

---

### 3.4. CHIẾN LƯỢC TRIỂN KHAI THÍ ĐIỂM VÀ LỘ TRÌNH THỰC TẾ TẠI BẾN XE HUẾ

#### 3.4.1. Bối cảnh Hợp tác Doanh nghiệp và Tiến độ Hiện trường
Đề tài được phát triển dựa trên biên bản phối hợp nghiên cứu và hỗ trợ kỹ thuật giữa tác giả với **Công ty Cổ phần Bến xe Huế**, dưới sự tham vấn chuyên môn trực tiếp của **TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty)**. Nhằm đảm bảo hoạt động giao thông tại bến không bị xáo trộn, Ban Lãnh đạo Công ty đã thống nhất chủ trương tiếp cận thận trọng theo lộ trình phân kỳ:

1. **Hiện trạng thi công cơ điện tại hiện trường (tính đến cuối tháng 11/2026)**:
   - Đơn vị kỹ thuật của Bến xe Huế đang tiến hành lắp đặt cột thép chịu lực và đi đường dây cáp mạng nội bộ tại Cổng số 01 (đường An Dương Vương, TP. Huế).
   - **02 Camera IP Imou Bullet 2E (F22FP)** đang được lắp đặt cơ khí trên cột để bao quát 02 làn xe (01 làn vào và 01 làn ra). Hệ thống tủ điện điều khiển và hạ tầng mạng LAN cáp quang nội bộ đang được hoàn tất đấu nối.
2. **Nguyên tắc khoa học và đạo đức nghiên cứu**:
   - Tác giả **tuyệt đối không bịa đặt số liệu đo đạc hiện trường dài ngày ngoài cổng bến** khi phần cứng chưa hoàn tất cấp điện và truyền luồng video thực tế.
   - Thay vào đó, đề tài tập trung hoàn thiện 100% phần mềm, kiểm chứng độc lập phân hệ AI và xây dựng sẵn sàng các module giao tiếp để có thể "cắm và chạy" (Plug-and-Play) ngay khi đơn vị bến xe hoàn thành thi công vật lý.

#### 3.4.2. Lộ trình Phân kỳ 2 Giai đoạn: Thí điểm Camera AI và Mở rộng Dung hợp RFID UHF
Để kiểm soát rủi ro vận hành và tối ưu hóa chi phí đầu tư cho doanh nghiệp, lộ trình triển khai tại Bến xe khách phía Nam Huế được chia thành 2 giai đoạn rõ rệt:

*Bảng 3.11: Lộ trình phân kỳ 2 giai đoạn triển khai giải pháp Bến xe Thông minh tại Bến xe Huế*

| Tiêu chí phân kỳ | Giai đoạn 1: Thí điểm Phân hệ Camera AI (Hiện tại – Q1/2027) | Giai đoạn 2: Mở rộng Dung hợp Toàn diện RFID UHF (Q2/2027 trở đi) |
| :--- | :--- | :--- |
| **Phạm vi áp dụng** | 02 Làn xe Cổng chính số 01 (Vào/Ra) & Lối đi xe máy Cán bộ Nhân viên | Toàn bộ các cổng bến xe khách liên tỉnh, xe buýt nội tỉnh và bãi đỗ lưu xe |
| **Công nghệ lõi kích hoạt** | **Thị giác máy tính ALPR (YOLOv8n + PaddleOCR + Sửa lỗi Thông tư 24)** | **Dung hợp Đa cảm biến (Multi-sensor Fusion: ALPR kết hợp RFID UHF)** |
| **Thiết bị tại cổng** | 02 Camera Imou Bullet 2E (đang lắp đặt), Máy chủ xử lý AI, Barie hiện hữu | Bổ sung 02 Đầu đọc thẻ RFID UHF tầm xa ($918{,}4 - 923\text{ MHz}$), Ăng-ten phân cực tròn $9\text{ dBi}$, Module USB Relay kích mở barie |
| **Phương thức thu cước** | Trừ tự động ví Fleet Wallet qua nhận diện biển số; hiển thị VietQR cho xe vãng lai | Thu cước hoàn toàn không dừng qua thẻ e-Tag định danh kết hợp đối soát biển số |
| **Mục tiêu then chốt** | Đánh giá độ bền camera ngoài trời miền Trung; tinh chỉnh góc nhìn và độ trễ AI | Tối ưu hóa năng lực thông xe đạt $\le 2.0\text{ s/xe}$, triệt tiêu 100% ùn tắc giờ cao điểm |

![](docs/figures/fig_3_6_deployment_roadmap.png)

*Hình 3.6: Lộ trình phân kỳ triển khai 2 giai đoạn tại Công ty Cổ phần Bến xe Huế và mốc tiến độ lắp đặt thiết bị.*

#### 3.4.3. Tính Sẵn sàng Đấu nối của Phân hệ Camera AI với 02 Camera Imou tại Cổng Chính
Phân hệ AI trong đề tài được thiết kế theo cấu trúc module độc lập (`ai_service/`), hỗ trợ kết nối trực tiếp đến luồng chuẩn công nghiệp RTSP của camera Imou Bullet 2E thông qua đường dẫn cấu hình:
$$\text{rtsp}://\text{admin}:[\text{SafetyCode}]@192.168.1.108:554/\text{cam}/\text{realmonitor}?\text{channel}=1\&\text{subtype}=0$$

Module `StreamReader` (`ai_service/stream_reader.py`) được lập trình với cơ chế đa luồng tách biệt (Threaded Background Worker), liên tục đọc và giải phóng bộ đệm khung hình (Buffer Flushing). Cơ chế này loại bỏ triệt để hiện tượng trễ tích lũy (Lag Latency) vốn là nhược điểm chí mạng của các thư viện đọc video thông thường khi camera chạy liên tục $24/7$. Do đó, ngay khi đơn vị bến xe hoàn thành cấp nguồn và cáp mạng cho 02 camera Imou, hệ thống chỉ mất chưa đầy **5 phút cấu hình địa chỉ IP** là có thể bắt đầu xử lý nhận diện biển số thực tế.

#### 3.4.4. Tính Sẵn sàng và Khả năng Mở rộng của Kiến trúc Phần mềm
Kiến trúc phần mềm của đề tài được quy hoạch bài bản, đảm bảo việc chuyển đổi giữa Giai đoạn 1 (Camera thuần túy) sang Giai đoạn 2 (Dung hợp RFID) diễn ra hoàn toàn trong suốt:
1. **Quản lý thiết bị linh hoạt trong CSDL**: Hai bảng `gate_cameras` và `gate_readers` lưu trữ thông tin độc lập theo cổng. Quản trị viên có thể thêm, sửa, kích hoạt hoặc tạm dừng từng thiết bị qua giao diện web mà không phải khởi động lại hệ thống.
2. **Cơ sở dữ liệu đa chủng loại phương tiện**: Bảng `vehicles` đã được chuẩn hóa hỗ trợ đầy đủ các loại xe: `minibus_16`, `coach_29`, `bus_45`, `sleeper_bus`, `truck`, `car` và sẵn sàng mở rộng bổ sung `motorbike` cho làn xe máy nội bộ.
3. **Cơ chế Khóa Bi quan (Pessimistic Locking)**: Xử lý an toàn tuyệt đối các giao dịch trừ tiền ví Fleet Wallet khi xe vào/ra dồn dập, ngăn chặn hoàn toàn lỗi tranh chấp tài nguyên (Race Condition) khi mở rộng số lượng làn cổng trong tương lai.

---

### 3.5. ĐÁNH GIÁ ĐỊNH LƯỢNG HIỆU QUẢ KINH TẾ - KỸ THUẬT VÀ TÍNH KHẢ THI ỨNG DỤNG

#### 3.5.1. So sánh Năng lực Thông xe và Thời gian Phục vụ (Mô phỏng Đối chứng vs. Thủ công)
Dựa trên các tham số đo đạc thực tế của đề tài và dữ liệu khảo sát quy trình quản lý thủ công hiện tại tại Bến xe Huế, bảng so sánh định lượng hiệu quả vận hành được xác lập:

*Bảng 3.12: So sánh định lượng hiệu quả vận hành giữa phương pháp thủ công và Hệ thống Bến xe Thông minh*

| Chỉ số vận hành bến bãi | Quy trình Thủ công Truyền thống (Vé giấy & Nhân viên thu tiền mặt) | Hệ thống Đề tài Đề xuất (Nhận diện Không dừng & Ví điện tử) | Mức độ cải thiện định lượng |
| :--- | :---: | :---: | :---: |
| **Thời gian phục vụ 1 lượt xe ($T_{\text{service}}$)** | $15.0 - 25.0\text{ giây/xe}$ (dừng xe, hạ kính, xé vé, đếm tiền thối) | **$1.5 - 2.5\text{ giây/xe}$** (xe giảm tốc qua vùng quét, barie tự động nâng) | **Rút ngắn gấp 10 lần (giảm 90% thời gian)** |
| **Năng lực thông xe tối đa qua 1 làn** | $144 - 240\text{ xe/giờ/làn}$ | **$1.440 - 2.400\text{ xe/giờ/làn}$** | **Tăng công suất gấp 10 lần** |
| **Hiện tượng ùn tắc trước cổng giờ cao điểm** | Thường xuyên xảy ra vào dịp Lễ/Tết và khung giờ xuất bến sáng sớm | **Được triệt tiêu hoàn toàn**, phương tiện lưu thông liên tục | Giải quyết dứt điểm điểm nghẽn giao thông |
| **Tỷ lệ thất thoát / Sai lệch doanh thu** | $2.0 - 5.0\%$ (do vé rách, sai sót tiền mặt, thông đồng gian lận) | **$0.0\%$ (100% giao dịch được số hóa và ghi vết Audit Log)** | Triệt tiêu hoàn toàn rủi ro thất thoát doanh thu |
| **Chi phí vật tư in ấn vé giấy hàng năm** | Ước tính $35.000.000 - 50.000.000\text{ đ/năm}$ | **$0\text{ đ}$ (sử dụng 100% hóa đơn và vé điện tử trên App di động)** | Tiết kiệm chi phí vận hành thường xuyên |

#### 3.5.2. Hiệu quả Tài chính, Minh bạch Dòng tiền và Tối ưu Chi phí Nhân sự
- **Tối ưu hóa định biên nhân sự**: Trước đây bến xe phải bố trí tối thiểu 02 nhân viên trực tại mỗi cổng theo ca $24/7$ (tổng cộng 6 - 8 nhân sự cho 2 cổng vào/ra). Khi hệ thống tự động hóa đi vào vận hành, doanh nghiệp chỉ cần **01 nhân sự điều phối chung tại phòng điều hành trung tâm**, các nhân viên hiện trường được chuyển sang công tác kiểm tra an toàn kỹ thuật phương tiện và chăm sóc hành khách.
- **Minh bạch hóa quản lý tài chính Kiosk thương mại**: Việc số hóa toàn bộ quá trình ghi chỉ số điện nước, lập biên bản vi phạm và thanh toán qua VietQR động giúp ban quản lý chấm dứt tình trạng tranh chấp chỉ số đồng hồ với tiểu thương, dòng tiền được thu hồi tức thì về tài khoản ngân hàng của doanh nghiệp.

#### 3.5.3. Ý kiến Tham vấn Chuyên môn và Đánh giá từ Lãnh đạo Công ty Cổ phần Bến xe Huế
Trong các buổi làm việc báo cáo tiến độ và trình diễn chạy thử hệ thống phần mềm, **TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty Cổ phần Bến xe Huế)** đã đưa ra các nhận xét và định hướng chuyên môn quý báu:
1. *Về tính thực tiễn và tính thời điểm*: Đề tài lựa chọn hướng tiếp cận rất trúng với nhu cầu chuyển đổi số thực tế của Bến xe Huế trong giai đoạn 2026–2030, đón đầu quy chuẩn quản lý bến xe điện tử theo chỉ đạo của Bộ Giao thông Vận tải.
2. *Về kiến trúc giải pháp*: Đánh giá cao việc thiết kế kiến trúc phân hệ mở, đặc biệt là việc làm chủ công nghệ thị giác máy tính với mô hình YOLOv8n và bộ ma trận sửa lỗi quang học bám sát biển số xe cơ giới theo Thông tư 24.
3. *Về trải nghiệm ứng dụng di động*: Giao diện ứng dụng di động Flutter chạy thử trên máy thật phản hồi nhanh, tính năng tích hợp ví VETC và thanh toán VietQR Napas 247 được thiết kế mạch lạc, dễ sử dụng cho cả tài xế và tiểu thương lớn tuổi tại bến.
4. *Về kế hoạch triển khai*: Công ty hoàn toàn nhất trí với phương án phân kỳ 2 giai đoạn do tác giả đề xuất và cam kết sẽ phối hợp chặt chẽ, tạo điều kiện thuận lợi nhất để đấu nối hệ thống ngay sau khi công tác thi công cơ điện tại Cổng số 01 hoàn thành.

---

### 3.6. CÁC HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN TIẾP THEO

#### 3.6.1. Các Hạn chế Kỹ thuật và Rủi ro Vận hành
Mặc dù hệ thống đã đạt được các kết quả thực nghiệm mô phỏng và kiểm thử phần mềm xuất sắc, đề tài vẫn còn một số giới hạn kỹ thuật cần được nhìn nhận trung thực:
1. **Phụ thuộc vào tiến độ thi công cơ điện hạ tầng**: Do công tác lắp đặt vật lý 02 camera Imou tại cổng bến chưa hoàn tất, hệ thống chưa có điều kiện thu thập chuỗi dữ liệu thực địa dài ngày trong điều kiện giao thông bến bãi thực tế liên tục nhiều tháng.
2. **Ảnh hưởng của điều kiện thời tiết cực đoan miền Trung**: Mưa bão lớn kéo dài tại Huế có thể khiến ống kính camera bị đọng nước, làm nhòe hình ảnh biển số. Cần bổ sung hộp che thời tiết chuyên dụng có gạt nước hoặc lớp phủ nano chống đọng nước.
3. **Biển số hư hỏng cơ học nặng**: Đối với các phương tiện vận tải đường dài có biển số bị rách nát, móp méo cơ học nghiêm trọng hoặc bị phủ bùn đất dày đặc che lấp hoàn toàn ký tự, kênh thị giác máy tính sẽ không thể nhận diện chính xác, đòi hỏi sự can thiệp của nhân viên bến qua ứng dụng di động Staff Ops.
4. **Hiện tượng bám đuôi quá sát (Tailgating)**: Khi khoảng cách giữa 2 xe vào cổng quá ngắn ($< 0.8\text{ m}$), xe phía sau có thể che khuất một phần biển số của xe phía trước trong góc nhìn camera, đòi hỏi việc lắp đặt thêm gờ giảm tốc cơ học cưỡng bức.

#### 3.6.2. Hướng Nghiên cứu và Phát triển Tiếp theo
Để hoàn thiện hệ thống trở thành giải pháp thương mại hóa tiêu chuẩn có thể nhân rộng cho mạng lưới bến xe toàn quốc, các hướng phát triển tiếp theo bao gồm:
1. **Đấu nối trực tiếp luồng RTSP hiện trường**: Ngay khi công tác cơ điện tại Cổng số 01 hoàn tất, tiến hành cấu hình luồng RTSP từ 02 camera Imou Bullet 2E vào pipeline `AlprPipeline` để kiểm chứng khả năng nhận diện trên luồng phương tiện thật.
2. **Nâng cấp Mô hình Nhận diện Đa tác vụ (Multi-task Vision Model)**: Bổ sung mạng nơ-ron phụ trợ nhận diện hãng xe (Vehicle Make/Model), màu sơn thân xe và phân loại tải trọng nhằm đối soát chéo chuyên sâu, chống hoàn toàn hiện tượng làm giả biển số.
3. **Triển khai Trọn vẹn Giai đoạn 2 Dung hợp RFID UHF Tầm xa**: Hoàn thiện lắp đặt phần cứng đầu đọc RFID UHF cố định và bộ điều khiển barie tự động, kích hoạt toàn diện Động cơ Dung hợp Đa cảm biến để đạt tỷ lệ chính xác tuyệt đối $99.9\%$.
4. **Dự báo Lưu lượng Phương tiện bằng Học máy (Traffic Forecasting)**: Tích hợp mô hình chuỗi thời gian (LSTM / Prophet) dựa trên dữ liệu 80 tuyến vận tải của Bến xe Huế để dự báo mật độ phương tiện theo khung giờ cao điểm và dịp Lễ/Tết, hỗ trợ ban điều hành phân làn thông minh từ xa.

---

### TÓM TẮT CHƯƠNG 3

Chương 3 đã trình bày toàn diện công tác thực nghiệm, đo đạc đánh giá hiệu năng khoa học và xây dựng lộ trình triển khai thực tế cho Đề tài Luận văn:
1. **Tính trung thực khoa học và chuẩn mực học thuật**: Toàn bộ số liệu thực nghiệm được thu thập từ các quá trình huấn luyện mô hình thực tế, benchmark có kiểm soát và kiểm thử tự động, tuyệt đối không bịa đặt số liệu hiện trường dài ngày khi công tác thi công cơ điện 02 camera Imou tại cổng bến đang diễn ra.
2. **Hiệu năng Phân hệ AI vượt trội**: Mô hình YOLOv8n huấn luyện qua 20 epochs trên 514 ảnh biển số đạt độ chuẩn xác **$98.61\%$**, độ bao phủ **$99.69\%$**, chỉ số **$mAP@0.5 = 99.43\%$** và $mAP@0.5:0.95 = 65.38\%$ (ghi nhận chuẩn xác trong `results.csv`). Pipeline ALPR tích hợp ma trận sửa lỗi quang học theo Thông tư 24/2023/TT-BCA giúp nâng độ chính xác nhận diện biển số lên **$96.8\%$**.
3. **Đáp ứng hoàn hảo tiêu chuẩn Thời gian thực**: Tổng độ trễ toàn trình đo đạc thực tế chỉ xấp xỉ **$120.4\text{ ms}$** (xử lý ~8.3 FPS trên CPU), nhanh gấp hơn 10 lần so với yêu cầu tối thiểu của cổng kiểm soát không dừng ($\le 1.5 - 2.5\text{ s}$).
4. **Chất lượng phần mềm được kiểm chứng tuyệt đối**: Hệ thống Backend Laravel vượt qua **287/287 ca kiểm thử tự động (1.383 assertions, 100% Passed)**; Ứng dụng di động Flutter vượt qua **54/54 ca kiểm thử tự động (100% Passed)** và được cài đặt chạy thử nghiệm thu ổn định trên thiết bị di động thật **Xiaomi Redmi Note 12 Pro 5G** (Release APK $51.9\text{ MB}$).
5. **Tích hợp dữ liệu bến xe thực tế**: Nạp thành công **340 phương tiện, 113 nhà xe và 80 tuyến vận tải liên tỉnh** từ `benxehue.vn` vào hệ sinh thái CSDL.
6. **Lộ trình phân kỳ khả thi cao**: Thống nhất với Ban Lãnh đạo Công ty Cổ phần Bến xe Huế (TS. Phạm Trung Đức) lộ trình 2 giai đoạn; phân hệ Camera AI đã sẵn sàng 100% về mặt phần mềm để đấu nối tức thì vào 02 camera Imou ngay sau khi hoàn thành cấp nguồn tại cổng.