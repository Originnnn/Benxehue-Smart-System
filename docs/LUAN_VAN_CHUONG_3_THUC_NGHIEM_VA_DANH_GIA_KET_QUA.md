# CHƯƠNG 3: THỰC NGHIỆM, ĐÁNH GIÁ KẾT QUẢ VÀ LỘ TRÌNH TRIỂN KHAI
## (EXPERIMENTS, EVALUATION AND DEPLOYMENT ROADMAP)

> *Ghi chú hiện trạng triển khai và phương pháp luận thực nghiệm (cập nhật 22/12/2026):*
> Đề tài được thực hiện bám sát hiện trạng thực tế tại **Bến xe khách phía Nam TP. Huế** (thuộc Công ty Cổ phần Bến xe Huế). Tại thời điểm hoàn thiện luận văn, nhóm đã thu thập video thực địa từ **02 Camera IP Imou 3K (`2880×1620 @ 20 FPS`)**, chạy benchmark tải 2 làn song song trong phòng thí nghiệm và **nghiệm thu trên bàn đầu đọc RFID thật Hopeland S130L đạt 6/6** (`192.168.1.116:9090`); tuy nhiên công tác lắp đặt cố định 24/7 lên trụ cổng (barie, RFID làn vào/ra, cảm biến an toàn) chưa hoàn tất. Vì vậy, **toàn bộ số liệu trong chương này là kết quả kiểm thử tự động, thực nghiệm trên video thực địa và nghiệm thu thiết bị trên bàn**, **không phải số liệu vận hành thương mại dài ngày**. Đồ án là **nguyên mẫu nghiên cứu**: chưa nghiệm thu vận hành 24/7 tại bến xe, chưa có cảm biến an toàn (`P3: NO-GO`), chưa có tập ảnh mưa gán nhãn, chưa tuyên bố đạt ≥ 98% đọc đúng hay 1.000 lượt/bến ngoài thực địa.  
> Mốc số liệu AI: mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 93.50% / Recall 93.62% / Precision 100.00%** trên **holdout đêm độc lập 47 ảnh/17 xe**; trung bình 3 seed **87.80% ± 6.65** (`docs/AI_SERVICE_EVAL.md`, `2026-12-13`). Số liệu kiểm thử phần mềm chốt baseline: **tổng 1.278/1.278 PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (5 tệp)** — đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0); nguồn máy sinh `docs/reports/PROJECT_FACTS.md`.
> Phương án triển khai đã chốt: **Phương án A (All-in-One tại PC bốt Cổng chính số 01)** phục vụ 01 cặp làn Vào/Ra; mở rộng đa làn/đa bến và cảm biến an toàn thuộc pha thiết kế tương lai **P3**.

---

### 3.1. THIẾT KẾ THÍ NGHIỆM VÀ MÔI TRƯỜNG THỬ NGHIỆM

#### 3.1.1. Cấu hình môi trường phần cứng và hạ tầng mạng thử nghiệm
Để đảm bảo các kết quả kiểm thử phần mềm, đo đạc độ trễ thuật toán, nghiệm thu phần cứng trên bàn và đánh giá mô hình AI có khả năng tái lập cao (reproducibility), toàn bộ môi trường thực nghiệm được thiết lập và ghi nhận trung thực trong Bảng 3.1.

*Bảng 3.1: Thông số kỹ thuật môi trường phần cứng, thiết bị và phần mềm thử nghiệm*

| Thành phần hệ thống | Thiết bị / Môi trường | Thông số kỹ thuật chi tiết | Vai trò trong hệ thống |
| :--- | :--- | :--- | :--- |
| **Máy thực nghiệm & Benchmark AI/Edge** | Laptop thực nghiệm (Windows 11 `26H2`) | CPU AMD Ryzen 5, AMD Radeon iGPU (DirectML) + GPU NVIDIA GeForce RTX 3050 Laptop (DirectML), chạy benchmark 3 cấu hình `gpu`/`igpu`/`cpu` *(Lưu ý: cấu hình PC chính thức đặt tại bốt Cổng 1 hiện chưa chốt)* | Huấn luyện tinh chỉnh YOLOv8n (`best_hue_gate.onnx`), đo benchmark tải F2 2 làn song song 10 phút, chạy kiểm thử toàn hệ thống |
| **Máy chủ Dịch vụ Web & API (Phương án A)** | All-in-One cục bộ (Localhost `:8000` / Docker Nginx `:80` → PHP-FPM) | PHP `8.5.8`, Laravel `13.20.0`, MySQL `8.0.46` (44 bảng, 99 migrations), Redis 7, 236 routes (Sanctum RBAC + HMAC-SHA256) *(Tên miền `benxehue.cloud` đang trỏ DNS Cloudflare bản chạy thử, chưa go-live Cloudflare Tunnel)* | Điều hành Web Portal (`gate-monitor` SSE, Sitemap 99 vị trí), tiếp nhận sự kiện cổng, IPN VietQR và phục vụ API Mobile |
| **Thiết bị Di động Thử nghiệm** | Xiaomi Redmi Note 12 / Redmi Note 12 Pro 5G | Android 14 (HyperOS), 8GB RAM, màn hình AMOLED 6.67" FHD+ ($1080 \times 2400\text{ px}$) | Cài đặt bản Release APK (`vn.benxehue.benxehue_mobile`; mốc đo cũ `51,9 MB` trước khi bật R8 minify & nhúng font `BeVietnamPro`) để chạy thử 4 luồng nghiệp vụ |
| **Thiết bị Hiện trường & Biên Cổng 1** | 02 Camera **Imou 3K** + Đầu đọc **Hopeland S130L** + Mạch **LCUS-2** | 2× Imou 3K (5MP, `2880×1620 @ 20 FPS`, `.12:554` & `.13:554`); Hopeland S130L (1 ăng-ten `9 dBi`, TCP `:9090`, firmware `2.7.0.1`, khóa kênh 36 = `920,75 MHz / 20 dBm`, **6/6 ĐẠT** trên bàn); USB Relay CH340 LCUS-2 (`COM13`, làn RA, chặn `close/lock`) | Thu video thực địa cổng Huế, nghiệm thu giao tiếp RFID chuẩn VN và mô phỏng/kiểm thử kích mở barie qua HTTP `:8787` |
| **Nền tảng Phần mềm & Frameworks** | Hệ sinh thái Công nghệ Hiện đại | **Runtime biên:** Python `3.14.2` (khuyến nghị biên `3.12.16`), `onnxruntime-directml 1.24.4`, `fast-plate-ocr 1.1.0` (`cct-s-v2-global-model`), `LPRNet ONNX`, OpenCV; **Train:** `PyTorch 2.14.1`, `Ultralytics 8.4.191`; **Backend/Mobile:** Laravel `13.20.0`, Flutter `3.44.0` (Dart `3.12.0`, Riverpod `3.5`) | Môi trường lập trình, kiểm thử tự động (1.278 tests) và vận hành trọn vẹn 4 phân hệ |

![](docs/figures/fig_3_1_deployment_architecture.png)

*Hình 3.1: Sơ đồ kiến trúc triển khai Phương án A (All-in-One PC Bốt Cổng số 01) cập nhật 22/12/2026.*

#### 3.1.2. Bộ Dữ liệu Ảnh Biển số Việt Nam, Dữ liệu Thực địa Cổng Huế và Dữ liệu Vận tải Thực tế
Phân hệ AI được huấn luyện và kiểm định dựa trên hai tầng dữ liệu: (1) tập nền **514 ảnh biển số Việt Nam** (`datasets/vietnam_plates/images`, kiểm kê thực tế trên đĩa và `dataset_manifest.json` gồm **`358` train / `103` val / `53` test**), và (2) bộ **dữ liệu thực địa thu trực tiếp từ 02 camera Imou 3K tại Cổng số 01 Bến xe Huế** (`hue_bus_station_field` 330 ảnh gồm 154 ảnh ban ngày, 129 ảnh ban đêm và **47 ảnh holdout đêm độc lập 17 xe** tách zero-leakage; cùng `hue_gate_weather` 258 ảnh thời tiết/đêm).

*Bảng 3.2: Cơ cấu phân bổ tập dữ liệu ảnh biển số nền (514 ảnh) và dữ liệu thực địa cổng Bến xe Huế*

| Tập dữ liệu / Phân vùng | Số lượng ảnh | Tỷ lệ / Vai trò | Đặc điểm hình ảnh & Điều kiện chiếu sáng | Mục đích kiểm chứng |
| :--- | :---: | :---: | :--- | :--- |
| **`vietnam_plates` — Train** | **358** | 69,65% | Biển 1 dòng & 2 dòng (trắng/vàng theo Thông tư 24/2023/TT-BCA), đa dạng góc chụp | Huấn luyện mô hình nền `yolov8n` (`best_base`) |
| **`vietnam_plates` — Val** | **103** | 20,04% | Ảnh ban ngày và chiều muộn, góc nghiêng nhẹ | Giám sát hội tụ trong train-run (`training_metrics.json`) |
| **`vietnam_plates` — Test** | **53** | 10,31% | Ảnh thử thách biên, ánh sáng yếu/nghiêng | Kiểm thử tách biệt trên tập nền (Tổng: **514 ảnh**) |
| **`hue_bus_station_field` — Ngày** | **154** (`116/38`) | Fine-tune ngày | Trích xuất từ video Imou 3K thực địa tại Cổng 1 Bến xe Huế | Tinh chỉnh mô hình thích nghi góc đặt camera cổng Huế |
| **`hue_bus_station_field` — Đêm** | **129** (`100/29`) | Fine-tune đêm | Clip đêm 07/12/2026 có lóa đèn pha và ánh sáng yếu | Tăng cường khả năng bắt biển ban đêm (`v3_nightboost`) |
| **`hue_bus_station_field` — Holdout đêm** | **47** (17 xe) | **EVAL ONLY** | Tách theo xe (zero-leakage), clip đêm 12/12 & phần chưa dùng 07/12 | **Đánh giá tổng quát hóa độc lập** (không dùng để train/chọn epoch) |
| **`hue_gate_weather` (Mưa/Đêm)** | **258** (`207/51`) | Bổ sung (57 đã nhãn) | Khung hình thời tiết xấu/ẩm ướt tại cổng *(chưa đủ nhãn cho tập test mưa riêng)* | Dự trữ mở rộng dữ liệu huấn luyện giai đoạn tiếp theo |

Bên cạnh dữ liệu thị giác máy tính, hệ thống đã nạp và tích hợp thành công toàn bộ **dữ liệu vận tải thực tế từ Bến xe Huế** (thu thập và đồng bộ trực tiếp từ cổng thông tin `benxehue.vn` qua seeder `BenxeHueRealVehiclesSeeder` và tập dữ liệu `database/data/benxehue_real_vehicles.json`):

*Bảng 3.3: Dữ liệu vận tải thực tế thu thập từ Bến xe Huế tích hợp vào hệ sinh thái CSDL*

| Chỉ số dữ liệu thực tế | Số lượng ghi nhận | Ý nghĩa nghiệp vụ trong kiểm thử và vận hành hệ thống |
| :--- | :---: | :--- |
| **Tổng số Phương tiện thực tế (`vehicles`)** | **340 phương tiện** | Toàn bộ 340 xe khách liên tỉnh, xe giường nằm, xe buýt chạy tuyến cố định được cấp biển số chuẩn (75B, 43B, 29B...), phân loại trọng tải và gán mã định danh ví Fleet Wallet |
| **Tổng số Doanh nghiệp Vận tải (`operators`)** | **113 nhà xe** | Đại diện cho đầy đủ 113 hợp tác xã và doanh nghiệp vận tải lớn đang hoạt động tại bến (FUTA Phương Trang, Cúc Mừng, Phi Long, Thuận Thảo, HTX Vận tải Thừa Thiên Huế...) |
| **Tổng số Tuyến Vận tải Khách (`routes`)** | **80 tuyến liên tỉnh** | Bao phủ 80 tuyến vận tải trọng điểm từ Huế đi các tỉnh miền Trung, miền Bắc và miền Nam (Huế – Đà Nẵng, Huế – Hà Nội, Huế – TP. Hồ Chí Minh, Huế – Buôn Ma Thuột...) |

Việc tích hợp 340 phương tiện thật và 113 nhà xe thật từ chính Bến xe Huế giúp các kịch bản kiểm thử tự động, hạch toán phí dịch vụ xe ra vào bến, trừ ví VETC và thanh toán VietQR trong đề tài mang tính xác thực cao, bám sát nghiệp vụ thực tế của đơn vị.

#### 3.1.3. Các chỉ số đo lường hiệu năng định lượng (Evaluation Metrics)
Để đánh giá hệ thống một cách khoa học và toàn diện theo đúng chuẩn mực ngành Khoa học máy tính, các độ đo hiệu năng được định nghĩa rõ ràng:

1. **Chỉ số Độ chính xác Định vị Biển số ($mAP@0.5$ và $mAP@0.5:0.95$):**
   $$mAP = \frac{1}{N} \sum_{k=1}^{N} AP_k; \quad AP = \int_{0}^{1} P(R)\,dR$$
   Trong đó $IoU = \frac{\text{Area}(B_{\text{pred}} \cap B_{\text{gt}})}{\text{Area}(B_{\text{pred}} \cup B_{\text{gt}})}$. Chỉ số $mAP@0.5$ đo lường diện tích dưới đường cong Precision-Recall tại ngưỡng chồng lấp $IoU \ge 0.50$, trong khi $mAP@0.5:0.95$ lấy trung bình trên 10 ngưỡng IoU từ $0.50$ đến $0.95$ với bước nhảy $0.05$, phản ánh độ khít sát chặt chẽ của khung bao Bounding Box.

2. **Chỉ số Nhận diện Ký tự OCR (Character-level & Plate-level Accuracy):**
   $$\text{Acc}_{\text{char}} = \frac{N_{\text{correct\_chars}}}{N_{\text{total\_chars}}}; \quad \text{Acc}_{\text{plate}} = \frac{N_{\text{perfect\_plates}}}{N_{\text{total\_plates}}}$$
   Trong đó, $\text{Acc}_{\text{plate}}$ đòi hỏi tất cả các ký tự trên biển số (từ 7 đến 9 ký tự) phải khớp hoàn toàn (100% ký tự đúng), sai một ký tự duy nhất cũng bị tính là nhận diện sai cả biển.

3. **Thời gian Xử lý Toàn trình Hệ thống ($T_{\text{total}}$):**
   $$T_{\text{total}} = T_{\text{capture}} + T_{\text{det}} + T_{\text{ocr}} + T_{\text{fusion}} + T_{\text{api}}$$
   Thời gian được đo bằng hàm đồng hồ hiệu năng cao `time.perf_counter()` (Python) tính bằng mili-giây (ms), phản ánh độ trễ từ lúc khung hình camera được nạp vào bộ nhớ đến khi lệnh điều khiển cổng được máy chủ API xử lý xong.

---

### 3.2. KẾT QUẢ THỰC NGHIỆM MÔ PHỎNG VÀ BENCHMARK PHÂN HỆ AI

#### 3.2.1. Kết quả Huấn luyện Mô hình nền YOLOv8n (mốc tham chiếu) và Đánh giá Mô hình Production trên Holdout Độc lập
Mô hình nền YOLOv8n (Nano, `imgsz=640`, `batch=16`) được tinh chỉnh trong 20 epochs trên tập 514 ảnh (`358/103/53`, tổng thời gian huấn luyện CPU `4.256,42 s`), chỉ số chốt lưu nguyên bản tại `ai_service/weights/training_metrics.json` (**Precision = `98,63%`**, **Recall = `99,69%`**, **mAP@0.5 = `99,43%`**, **mAP@0.5:0.95 = `65,43%`**, suy diễn CPU `56,44 ms`). *(Lưu ý nguồn chứng cứ: bản train nền ngày `28/10/2026` lưu kết quả chốt trong `training_metrics.json`, không còn giữ tệp `results.csv` gốc trên đĩa; 5 tệp `results.csv` hiện có trong repo thuộc các đợt huấn luyện mô hình cổng Huế v3 `runs/detect/runs/train_exp/hue_gate_v3_*`.)* **Bảng 3.4 chỉ dùng làm mốc tham chiếu trong train-run, không dùng kết luận tổng quát hóa.**

*Bảng 3.4: Tổng hợp chỉ số huấn luyện mô hình nền `yolov8n` (`training_metrics.json`) và fine-tune cổng Huế `best_hue_gate.onnx` (`hue_gate_training_metrics.json`) — val trong train-run, chỉ tham khảo*

| Mô hình / Trọng số | Tập & Cấu hình | Epochs | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 | Suy diễn CPU | Nguồn JSON gốc |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **YOLOv8n Base (`best_base`)** | `vietnam_plates` (`358/103/53`, `imgsz=640`, `batch=16`) | 20 | 98,63% | 99,69% | 99,43% | 65,43% | 56,44 ms | `ai_service/weights/training_metrics.json` (`2026-10-28`) |
| **YOLOv8n Cổng Huế v3 (`best_hue_gate.onnx`, `seed_42`)** | `v3_nightboost` (`imgsz=416`, `batch=16`, `1.745,92s`) | 12 | 97,03% | 97,73% | 99,20% | 80,09% | 23,68 ms | `ai_service/weights/hue_gate_training_metrics.json` (`2026-12-13`) |

*Phân tích khoa học:*
- Việc giảm `imgsz` từ `640` xuống `416` và tinh chỉnh theo dữ liệu cổng Huế (`v3_nightboost`) giúp tăng mạnh độ khít khung bao **mAP@0.5:0.95 từ `65,43%` lên `80,09%`** và rút ngắn hơn một nửa thời gian suy diễn CPU (từ `56,44 ms` xuống `23,68 ms`).
- Tuy nhiên, cả hai dòng trên đều là **val trong train-run**, nên tuyệt đối **không dùng để tuyên bố đạt ≥ 98% ngoài thực địa**; năng lực tổng quát hóa được đánh giá độc lập tại mục 3.2.1.1 và 3.2.2 bên dưới.

![](docs/figures/fig_3_2_yolov8_training_curves.png)

*Hình 3.2: Đồ thị quá trình huấn luyện mô hình nền YOLOv8n (mốc tham khảo 514 ảnh).*

![](docs/figures/fig_3_3_yolov8_eval_curves.png)

*Hình 3.3: Đường cong Precision–Recall và Ma trận nhầm lẫn chuẩn hóa của mô hình nền YOLOv8n.*

##### 3.2.1.1. Đánh giá mô hình production trên holdout đêm độc lập & E2E 3 clip thực địa (`docs/AI_SERVICE_EVAL.md`)

Mô hình production hiện hành (`v3_nightboost/seed_42`, ONNX `best_hue_gate.onnx`, kiểm toàn vẹn SHA-256 lúc khởi động qua `ai_service/weights/MANIFEST.json`) được đánh giá trên **holdout đêm độc lập**, tách theo xe, zero-leakage, chỉ dùng để đánh giá (EVAL ONLY): **47 ảnh / 17 xe** (`runs/eval_multiseed/seed42_onnx_night_holdout.json`, `conf=0.45`), cùng chạy end-to-end trên **3 video thực địa từ 02 camera Imou 3K** tại Cổng 1 Bến xe Huế:

*Bảng 3.5: Kết quả đánh giá `best_hue_gate.onnx` trên holdout đêm độc lập (47 ảnh/17 xe) và E2E 3 clip thực địa cổng Huế*

| Phép đo / Tập đánh giá | Cấu hình / Mẫu | Kết quả đo thật | Tốc độ / Độ trễ | Bằng chứng tệp nguồn |
| :--- | :--- | :--- | :---: | :--- |
| **Holdout đêm độc lập — `seed_42` ONNX (production)** | 47 ảnh / 17 xe (`conf=0.45`) | `P=100,00%`, `R=93,62%`, **`mAP@0.5=93,50%`**, `mAP@0.5:0.95=76,46%` | `21,07 ms/ảnh` | `runs/eval_multiseed/seed42_onnx_night_holdout.json` |
| **Holdout đêm độc lập — Trung bình 3 seed (42, 123, 2026)** | 47 ảnh / 17 xe (ONNX) | `P=99,22% ± 1,34`, `R=87,94% ± 6,50`, **`mAP@0.5=87,80% ± 6,65`** | `~21–23 ms/ảnh` | `docs/AI_SERVICE_EVAL.md` |
| **Holdout đêm độc lập — Baseline `v2` ONNX (cũ)** | 47 ảnh / 17 xe | `P=100,00%`, `R=69,85%`, `mAP@0.5=70,50%`, `mAP@0.5:0.95=59,83%` | — | `docs/AI_SERVICE_EVAL.md` |
| **E2E clip ngày `CAM_IN_01` (98 giây)** | Imou 3K (`stride=4`) | **5 sự kiện** (3 biển chốt + 2 `UNVERIFIED` đều là xe thật) | **`13,13 FPS`** | `runs/review_check/benchmark_CAM_IN_01_98s_fixed.json` |
| **E2E clip ngày `CAM_OUT_01` (146 giây)** | Imou 3K (`stride=4`) | **9 sự kiện** (8 biển chốt + 1 `UNVERIFIED` là xe thật) | **`10,68 FPS`** | `runs/eval_audit/unverified_review/cam_out.json` |
| **E2E clip đêm `night_v2` (39,1 giây)** | Clip đêm (`stride=4`) | **2 sự kiện** (audit `UNVERIFIED` toàn đợt: precision xe thật **`4/4 = 100%`**) | **`17,60 FPS`** | `docs/AI_SERVICE_EVAL.md`, `docs/P0_UNVERIFIED_AUDIT.md` |

**Giới hạn phải nêu khi trích dẫn:** (1) holdout chỉ có **17 nhóm xe**, trong đó **12 nhóm biển không đọc được** (`UNREADABLE_BLUR`) và chỉ **5 nhóm có biển đọc được**; (2) **chưa có tập mưa có nhãn**, chưa nghiệm thu 200–1.000 lượt thực địa liên tục; (3) **chưa tuyên bố đạt ≥ 98% đọc đúng ngoài thực địa** (trời tối còn khó, cần bổ sung đèn LED trắng chiếu xiên tắt IR); (4) FPS phụ thuộc phần cứng máy đo.

#### 3.2.2. Đánh giá Profiling từng mắt xích, Benchmark Chịu tải 2 Làn F2 và Nghiệm thu RFID Hopeland S130L
Để loại bỏ hoàn toàn các con số ước lượng chưa có log, luận văn trình bày trực tiếp 3 nhóm bằng chứng đo thực tế đã lưu log trong repo:
1. **Profiling từng mắt xích (`docs/AI_SERVICE_PERF.md`, clip `night_gate_highlight_v2.mp4`, DirectML ONNX, `stride=4`)**: Giải mã khung hình (`decode`): `29,8 – 33,7 ms`; phát hiện 2 tầng `detector.detect()` (xe + biển): **`66,8 – 68,8 ms`**; tiền xử lý + `FastPlateOCR` (`ocr_engine.recognize()`): **`20,3 – 22,7 ms`**; theo dõi `tracker.update()`: **`0,3 ms`** → tổng `process_frame()` đạt **`89,7 – 90,2 ms/khung`** (cộng decode ≈ `120 – 123 ms/khung`, tương đương `8,1 – 8,3 FPS` khi có tải nền và `10,7 – 17,6 FPS` khi máy rảnh).
2. **Benchmark tải song song 2 làn F2 10 phút @ 20 FPS (`docs/BENCHMARK_F2_REPORT.md`)**: Chạy đồng thời 2 pipeline `CAM_IN_01` + `CAM_OUT_01` (`--interval 0.10`) trên 3 chế độ thiết bị `gpu` (RTX 3050 DML), `igpu` (Radeon DML) và `cpu`.
3. **Nghiệm thu phần cứng trên bàn đầu đọc RFID thật Hopeland S130L (`docs/nghiem_thu_rfid/s130l.md`, ngày `18/12/2026`)**: Kiểm tra trực tiếp trên máy thật `192.168.1.116:9090` (MAC `04-EE-E8-1E-4E-BC`, firmware `2.7.0.1`), khóa cứng hợp quy VN kênh `36 = 920,75 MHz` @ `20 dBm`, Answer Mode (`ACTIVE_MODE=0`), đọc thành công **42/42 lượt thẻ thật `E2801190A50300630EE489F7` @ `-62,0 dBm`**, kèm heartbeat 30s (`POST /api/v1/rfid/heartbeat`) — kết quả **6/6 hạng mục ĐẠT**.

*Bảng 3.6: Kết quả Benchmark chịu tải 2 làn song song F2 (10 phút @ 20 FPS) và Nghiệm thu trên bàn đầu đọc RFID S130L*

| Cấu hình / Hạng mục đo | Độ trễ khung hình `p50 / p95` | Độ trễ quyết định `p50 / p95` | FPS thực tế | Độ chính xác / Kết quả đo thật | Giới hạn ghi nhận |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **F2 — `gpu` (RTX 3050 DML)** | `39,2–41,4 / 64,2–67,9 ms` | **`392,4 / 472,1 ms`** | `~9,85 FPS` | IN `13/14` · OUT `11/12` (1 ca nhầm 1 ký tự `75H→15H`) | Đã tắt mặc định EasyOCR fallback để triệt lỗi treo `F2-BUG-01` |
| **F2 — `igpu` (Radeon DML)** | `57,0–58,7 / 90,7–100,8 ms` | **`429,3 / 635,2 ms`** | `~9,40 FPS` | IN **`14/14`** · OUT **`11/12`** | Phù hợp PC bốt không cần GPU rời đắt tiền |
| **F2 — `cpu` (ONNX CPU)** | `153,8–155,7 / 241,0–266,9 ms` | **`626,2 / 768,9 ms`** | `~4,80 FPS` | IN `13/14` · OUT `10/12` | Độ trễ `p95 > 240 ms`; laptop đo bị quá nhiệt CPU (`102,9 °C`) nên chưa chạy bền 7h |
| **RFID Hopeland S130L (trên bàn)** | TCP `:9090` (khung `0xAA` + CRC-16) | Khóa kênh `36 = 920,75 MHz`, `20 dBm` | 42 lượt đọc liên tục | **6/6 ĐẠT** (thẻ thật `E280...89F7`, RSSI `-62,0 dBm`, E2E API + heartbeat 30s) | Mới nghiệm thu trên bàn; chờ lắp lên trụ Cổng 1 & bổ sung đầu đọc làn RA |

*Nhận xét chuyên môn:*
- Các số đo F2 trung thực cho thấy **độ trễ quyết định AI nằm trong khoảng `392 – 635 ms` (`p50–p95` trên GPU/iGPU)** — lớn hơn mốc lý thuyết `200 ms` trước đây do phải cộng dồn đa khung hình bỏ phiếu (và thêm `~2,0 – 2,5 s` nếu tính toàn trình qua Laravel + HTTP Relay tới lúc cần barie mở xong), nhưng vẫn hoàn toàn đáp ứng nhịp lưu thông xe khách vào bến (`10 – 20 km/h`).
- Kết quả trên chế độ **`igpu` DirectML (`14/14` IN, `11/12` OUT, `~9,4 FPS`)** chứng minh giải pháp ONNX Runtime + FastPlateOCR vận hành ổn định trên phần cứng tầm trung mà không bắt buộc trang bị GPU rời cao cấp; đồng thời chỉ ra yêu cầu bắt buộc dùng **PC công nghiệp/case tản nhiệt tốt** thay vì laptop khi vận hành 24/7 tại bốt cổng.

#### 3.2.3. Đánh giá Đối chứng 3 Cấu hình Vận hành: ALPR vs. RFID vs. Dung hợp Đa cảm biến
Dựa trên kết quả đo kiểm thực nghiệm phân hệ AI (Bảng 3.5–3.6) và nghiệm thu trên bàn đầu đọc Hopeland S130L, đề tài thực hiện đánh giá đối chứng giữa 3 phương án kỹ thuật:

*Bảng 3.7: Ma trận đối chứng chuyên sâu giữa 3 cấu hình công nghệ kiểm soát cổng bến xe*

| Tiêu chí so sánh và đánh giá | Cấu hình 1: ALPR Đơn lẻ (Camera AI thuần túy) | Cấu hình 2: RFID UHF Đơn lẻ (Thẻ sóng vô tuyến) | Cấu hình 3: Dung hợp Đa cảm biến (ALPR kết hợp RFID UHF) |
| :--- | :--- | :--- | :--- |
| **Độ chính xác định danh** | Holdout đêm `93,50% mAP@0.5` (3-seed `87,80% ± 6,65`); F2 2 làn `igpu` `25/26` lượt | Nghiệm thu trên bàn Hopeland S130L `6/6 ĐẠT` (`42/42` lượt đọc @ `-62 dBm`); chưa đo thực địa trên xe chạy | **Mục tiêu thiết kế ≥ 98%; chưa nghiệm thu thực địa** |
| **Độ trễ xử lý đo được** | Khung hình `39–101 ms`, quyết định `392–635 ms` (GPU/iGPU DirectML) | Phản hồi TCP `< 50 ms` trên bàn | Cửa sổ dung hợp `±5,0 s`; toàn trình tới barie `~2,0–2,5 s` (phòng thí nghiệm) |
| **Khả năng phục vụ xe vãng lai** | **Tốt**: Nhận diện mọi xe không cần gắn thẻ (`GUEST_ENTRY_PENDING_APPROVAL` ở cổng vào; VietQR cổng ra) | **Kém**: Xe không dán thẻ không thể qua cổng tự động | **Toàn diện**: Xe cố định dùng cả 2 kênh; xe vãng lai xử lý qua kênh Camera + VietQR |
| **Khả năng chống tráo thẻ / Gian lận** | **Trung bình**: Có ảnh `snapshot_path` & `plate_crop_path` đối chiếu nhưng dễ bị biển giả | **Kém**: Dễ bị bóc thẻ xe nhỏ dán sang xe lớn để trốn cước | **Phát hiện `mismatch`** bằng đối chiếu chéo thẻ ↔ biển số, giữ `HOLD_SECURITY_ALERT` không sinh VietQR (test phần mềm; chưa đo thực địa) |
| **Chống đọc trùng & suy giảm mềm** | Dedup 20s + `VehicleTracker` 15 phiếu + `UNVERIFIED` sau 6 hit chờ | Sliding Window $\mathcal{O}(1)$ 10s + lọc `RSSI < -80 dBm` + offline whitelist TTL `24h` | Kết hợp đầy đủ cơ chế suy giảm mềm (`CAMERA_ONLY`, `RFID_ONLY`, `UNVERIFIED`) và đệm SQLite fail-closed ở cả 2 kênh |
| **Chi phí đầu tư ban đầu** | Thấp (2× Imou 3K + PC All-in-One) | Trung bình (Hopeland S130L + ăng-ten `9 dBi` + thẻ dán kính) | Hợp lý (tận dụng camera Imou 3K sẵn có, bỏ bộ điều khiển C3-100 nối thẳng S130L qua Ethernet tiết kiệm chi phí) |

*Kết luận chiến lược*: Kiến trúc **Dung hợp Đa cảm biến (Multi-sensor Fusion)** cân bằng tối ưu giữa an ninh chống gian lận và tính liên tục khi một kênh suy giảm. Tuy nhiên, mọi ưu thế định lượng ngoài hiện trường **chưa được nghiệm thu thực địa 24/7** — đây là ranh giới trung thực của đồ án.

---

### 3.3. KẾT QUẢ KIỂM THỬ PHẦN MỀM VÀ CHẠY THỬ ỨNG DỤNG DI ĐỘNG

#### 3.3.1. Kết quả Kiểm thử Tự động Backend Laravel (PHPUnit)
Chất lượng mã nguồn, tính toàn vẹn CSDL 44 bảng và độ tin cậy của toàn bộ luồng nghiệp vụ trên Backend Laravel `13.20.0` (PHP `8.5.8`) được kiểm chứng bằng bộ kiểm thử tự động toàn diện. **Số liệu chốt baseline: `801/801 passed`, `6.980 assertions` trên `91` tệp test (`91,3s`, `0 fail`, `0 error`)**, đo lúc **`2026-12-22 17:37:01`**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0) — nguồn máy sinh `docs/reports/PROJECT_FACTS.md`. Kết quả kiểm thử phần mềm chứng minh tính đúng đắn logic theo kịch bản thiết kế, không thay thế nghiệm thu thực địa.

*Bảng 3.8: Các nhóm kiểm thử tự động chính của Backend Laravel (`php artisan test` — 801/801 passed, 6.980 assertions)*

| Nhóm chức năng kiểm thử (Test Suite) | Tập tin kiểm thử tiêu biểu | Nội dung nghiệp vụ được kiểm chứng |
| :--- | :--- | :--- |
| **Phân hệ Giám sát Cổng & Bộ Giả lập** | `GateMonitorTest.php` (28), `CameraEventApiTest.php` (21), `GateAutoCloseTest.php` | SSE/live-data, 6 kịch bản giả lập, `plate_crop_path`, sửa biển, khóa cứng `close/lock`, auto-close mặc định tắt |
| **Thuật toán Khử trùng & Dung hợp Cổng** | `SlidingWindowDeduplicationTest.php` (5), `RfidEventApiTest.php` (15), `GateEventTimezoneTest.php` | Khử đọc trùng nguyên tử `Cache::add` $\mathcal{O}(1)$, `peak_rssi`, lọc `< -80 dBm`, cửa sổ dung hợp $\Delta t = 5,0\text{ s}$ |
| **Thanh toán VietQR, Top-up Order & Webhook** | `VietQrPaymentTest.php` (7), `VetcWalletTopupFlowTest.php`, `VetcWalletRaceTest.php`, `PaymentApiHardeningTest.php` | EMVCo CRC-16, đơn nạp `wallet_topup_orders` (`TOPUP_<ULID>`), `bank_ipn_events` idempotency toàn cục, `Cache::lock` + `lockForUpdate` |
| **Xác thực Sanctum, HMAC & RBAC Đa vai trò** | `MobileAuthApiTest.php` (6), `MobileRbacSecurityTest.php`, `TransactionSecurityAndHmacTest.php`, `UserCreationAndForcePasswordChangeTest.php` | Sanctum RBAC 4 vai trò (`admin/staff/fleet/customer`), `must_change_password`, `VerifyGateDevice` HMAC-SHA256 `±300s` |
| **Tác nghiệp Hiện trường & Kiosk Tiểu thương** | `MobileStaffOpsApiTest.php` (9), `MobileMerchantOpsApiTest.php` (7), `MobileFleetVetcApiTest.php` (5), `DeviceTokenDetachTest.php` | Mở barie khẩn 2 bước, ghi điện nước + quay vòng công tơ + `idempotency_key`, vi phạm, hợp đồng Kiosk, FCM detach |
| **Sơ đồ Bãi đỗ, Sitemap & Toàn vẹn CSDL** | `SitemapColorPaletteTest.php`, `ParkingSlotMapTest.php`, `ParkingDispatchScheduleTest.php`, `DatabaseQueryHardeningTest.php`, `DataIntegrityCommandsTest.php` | Chuẩn hóa bảng màu Sitemap (`rental_types.color`), 99 ô đỗ xe, 16 CHECK nghiệp vụ đặt tên & đối soát sổ cái (`critical=0`) |
| **Biểu giá dịch vụ (19/12) & Trạng thái cổng (P0)** | `ServiceFeeCalculatorTest.php`, `ServiceFeeGateIntegrationTest.php`, `ServiceFeeStateConsistencyTest.php`, `ServiceFeeAdminApiTest.php` | 15 nhóm giá gồm VAT, vé tháng, snapshot; chặn `contract_manual`/`error` tự mở; `mismatch` không sinh VietQR |
| **Ngoại lệ thanh toán & Offline (P1)** | `GatePaymentExceptionTest.php`, `OfflineGateResilienceTest.php` | `gate_payment_exceptions` (`overpayment`/`duplicate_payment`), xử lý tay có audit; đồng bộ FIFO offline |
| **Hợp đồng vận tải định kỳ (P2 — API-only)** | `tests/Feature/TransportContract/*Test.php` (4 tệp — **22 test / 335 assertions**) | 4 bảng miền hợp đồng vận tải + snapshot 2 cột; coverage fail-closed; 11 route `/api/v1/admin/transport-contracts`; IPN contract `409` + exception; **chưa có UI Blade** |
| **TỔNG BỘ KIỂM THỬ BACKEND** | **`php artisan test` (105 tệp `*Test.php`)** | **`801/801 passed`, `6.980 assertions` (`0 fail`)** — nguồn `PROJECT_FACTS.md` (`2026-12-22 17:37:01`, HEAD `5b5f104`) |

#### 3.3.2. Kết quả Kiểm thử Tự động trên Mobile Flutter, AI Service và Edge IoT
Ngoài Backend, cả 3 phân hệ còn lại đều được kiểm chứng tự động thông qua Unified Harness (`powershell ./scripts/harness_check.ps1`) với kết quả **100% PASS** (`2026-12-22 17:37:01`, HEAD `5b5f104`):

*Bảng 3.9: Tổng hợp kiểm thử tự động trên Mobile Flutter (151 tests), AI Vision Service (178 tests) và Edge IoT (148 tests)*

| Phân hệ / Tệp kiểm thử | Số lượng ca test | Phạm vi kiểm chứng kỹ thuật |
| :--- | :---: | :--- |
| **Mobile Flutter — Core & Điều hướng 4 vai trò** (`widget_test`, `dynamic_navigation_rbac_test`, `navigation_badge_test`, `phase3_role_dashboard_and_utility_test`, `new_screens_test`, `staff_ops*`, `merchant_ops_test`) | 37 | Xác thực Sanctum bắt buộc, điều hướng động theo `AuthCapabilities` (`admin` 5 tab, `staff`/`customer` 4 tab, `fleet` 3 tab), badge thông báo, Staff Ops 2 bước, Merchant Hub |
| **Mobile Flutter — Hardening P0/P1/P2 & Ngoại tuyến** (`p0_auth_hardening_test`, `p0_critical_fixes_test`, `p0_offline_draft_security_test`, `p0_offline_sync_hardening_test`, `p0_release_connectivity_test`, `p1_admin_wallet_context_test`, `vetc_topup_order_sheet_test`, `p1_contract_and_ux_test`, `p1_hardening_test`, `p2_ui_ux_and_a11y_test`, `mobile_hardening_test`, `offline_utility_test`, `digital_signature_test`, `push_notification_test`, `qr_scanner_test`, `staff_kiosk_directory_screen_test`) | 111 | Mã hóa **AES-256-GCM** bản nháp offline + ảnh/chữ ký `BXHENC1`, cô lập cache theo `userId`, auto-sync, `ForcePasswordChangeScreen`, đơn nạp `TOPUP_<ULID>`, tách quyền xem/nạp ví Admin vs Fleet, HTTPS + host allowlist + **TLS Pinning**, FCM deep link có RBAC gate, QR Scanner, chữ ký số 2 bên, A11y touch target ≥ `48 dp` |
| **Tổng Mobile (`flutter test` + `dart analyze`)** | **151 passed** (`24` tệp) | **`dart analyze`: 0 lỗi, 0 cảnh báo** |
| **AI Vision Service (`ai_service/test_alpr.py`)** | **178 OK** (`27` lớp) | `PlateParser` TT24, `VehicleColorClassifier`, khử lóa đèn pha, `VehicleTracker`, Two-Zone ROI, fail-fast OCR/model, SQLite WAL dead-letter/TTL `300s`, chặn `exit_remnant`, directional tailgating, xác thực SHA-256 `MANIFEST.json`, holdout leakage guard |
| **Edge IoT Bridges (`scripts/test_*.py`)** | **148 OK** (`6` bộ) | `test_rfid_driver_transport` (27), `test_rfid_bridge_characterization` (31), `test_rfid_acceptance` (9), `test_http_relay_server` (30), `test_review_alpr_dead_letters` (13), `test_edge_preflight_check` (38) — khung `0xAA` S130L, kiểm tra trần `20 dBm`, LCUS-2 `COM13` chặn lệnh đóng, dead-letter CLI chỉ đọc |
| **TỔNG TOÀN HỆ THỐNG (4 PHÂN HỆ)** | **1.278/1.278 PASS** | **Backend `801` + Mobile `151` + AI `178` + Edge `148` (`0 fail`, `0 error`)** |

![](docs/figures/fig_3_4_automated_test_summary.png)

*Hình 3.4: Tổng hợp kết quả kiểm thử tự động hóa 4 phân hệ (1.278/1.278 PASS — nguồn `docs/reports/PROJECT_FACTS.md` ngày `22/12/2026`).*

#### 3.3.3. Kết quả Chạy thử trên Thiết bị Di động Thật (Xiaomi Redmi Note 12 / Note 12 Pro 5G)
Ứng dụng Android (`vn.benxehue.benxehue_mobile`, Flutter `3.44.0` / Dart `3.12.0` / Riverpod `3.5`) đã được đóng gói bản Release APK (mốc đo cũ `51,9 MB` trước khi bật R8 `isMinifyEnabled`/`isShrinkResources` và nhúng font offline `BeVietnamPro`; bản phát hành mới tắt hoàn toàn nút điền demo và khóa HTTPS-only) và chạy thử trực tiếp trên thiết bị vật lý **Xiaomi Redmi Note 12 / Note 12 Pro 5G** (Android 14). Đây là **test-drive thủ công trên thiết bị thật**, không thay thế nghiệm thu thực địa.

*Bảng 3.10: Tổng hợp kết quả test-drive 04 luồng tác nghiệp thực tế trên điện thoại Xiaomi Redmi Note 12 / Note 12 Pro 5G*

| Luồng tác nghiệp kiểm thử | Kịch bản thực hiện trên máy thật | Hành vi hệ thống & Phản hồi thực tế | Đánh giá trải nghiệm |
| :--- | :--- | :--- | :---: |
| **Luồng 1: Ví VETC 3D & Nạp VietQR theo đơn** | Đăng nhập tài khoản Nhà xe (`fleet`) qua Sanctum (gỡ bỏ tra cứu không mật khẩu), mở thẻ VETC 3D, tạo đơn nạp tiền | Hiển thị thẻ VETC 3D, che mờ SĐT đại diện; bấm "Nạp VietQR" gọi `POST /api/v1/fleet/wallets/{id}/topup-qr` tạo đơn `TOPUP_<ULID>` (TTL `300s`), sinh QR Vietcombank (`9911167799`) cú pháp `NAP TOPUP_<ULID>` và poll trạng thái `paid/expired/review` từ máy chủ *(tài khoản Admin mở `AdminFleetWalletsScreen` ở chế độ chỉ xem, ẩn nút nạp)* | **Đúng luồng & bảo mật chặt** |
| **Luồng 2: Tác nghiệp Cổng (Staff Ops)** | Nhân viên đăng nhập (`staff`), truy cập màn hình Giám sát Cổng (`/v1/staff/gate-monitor/live`) | Tải trạng thái 2 làn kèm cảnh báo mất kết nối/dữ liệu cũ; bấm "Mở barie khẩn cấp" yêu cầu xác nhận 2 bước + chọn lý do và ghi `audit_logs` qua `POST /v1/staff/gate-monitor/barrier-override` | **Chính xác, tin cậy** |
| **Luồng 3: Ghi điện nước & Vi phạm Offline AES-GCM** | Quét mã QR Kiosk (`QrScannerScreen`), nhập chỉ số điện nước (kiểm tra quay vòng công tơ `UtilityMeterMath`), ngắt mạng Wi-Fi/4G và ký biên bản vi phạm | App tự mã hóa bản nháp + ảnh/chữ ký 2 bên bằng **AES-256-GCM (`BXHENC1`)** cô lập theo `userId`, hiển thị cờ chờ đồng bộ và tự đẩy lên server kèm `idempotency_key` chống trùng ngay khi có mạng trở lại (`OfflineAutoSyncService`) | **Đủ luồng hiện trường & chịu mất mạng** |
| **Luồng 4: Merchant Hub Tiểu thương** | Tiểu thương (`customer`) đăng nhập `merchant01@local.com`, xem hợp đồng Kiosk, hóa đơn VAT PDF và giải trình vi phạm | Hiển thị tổng quan mặt bằng (`/v1/merchant/overview`), hóa đơn điện nước/tiền thuê kèm VietQR động, tải PDF hóa đơn GTGT (`/v1/merchant/invoices/{type}/{id}/pdf`) và gửi giải trình vi phạm kèm ảnh | **Thân thiện, dễ sử dụng** |

![](docs/figures/fig_3_5_mobile_app_showcase.png)

*Hình 3.5: Ảnh chụp màn hình 04 phân hệ ứng dụng di động Flutter trên thiết bị di động thật Xiaomi Redmi Note 12 / Note 12 Pro 5G (test-drive thủ công, không phải nghiệm thu thực địa).*

---

### 3.4. CHIẾN LƯỢC TRIỂN KHAI PHƯƠNG ÁN A VÀ LỘ TRÌNH THỰC TẾ TẠI BẾN XE HUẾ

#### 3.4.1. Bối cảnh Hợp tác Doanh nghiệp và Hiện trạng Thực địa
Đề tài được phát triển bám sát nhu cầu thực tế của **Công ty Cổ phần Bến xe Huế** dưới sự đồng hướng dẫn của **TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty)**. Sau quá trình rà soát kỹ thuật và tối ưu chi phí/độ tin cậy (`docs/DEPLOYMENT_PLAN.md`), dự án thống nhất bỏ phương án chia nhỏ sang lối xe máy nội bộ để tập trung trực tiếp vào **Phương án A (All-in-One tại PC bốt Cổng chính số 01 — 01 cặp làn Vào/Ra ô tô khách)**:

1. **Hiện trạng đã hoàn thành kiểm chứng (tính đến `22/12/2026`)**:
   - Đã thu thập video thực địa ngày/đêm từ **02 Camera IP Imou 3K (`2880×1620 @ 20 FPS`)** tại Cổng số 01 (`.12:554`, `.13:554`) và cấu hình sẵn 2 đa giác ROI 7 đỉnh riêng cho từng làn (`ai_service/roi_config.json`).
   - Đã **nghiệm thu trên bàn đầu đọc RFID thật Hopeland S130L đạt 6/6** (`192.168.1.116:9090`, khóa kênh 36 = `920,75 MHz / 20 dBm` hợp quy VN) và hoàn thiện cầu nối **USB Relay CH340 LCUS-2 (`COM13`)** đấu vào remote không dây của bến (làn RA, khóa cứng lệnh đóng an toàn).
   - Đã hoàn thiện bộ cài **8 NSSM Windows Services**, cấu hình Nginx SSE/Docker Compose 6 container và kiểm tra tiền triển khai (`scripts/edge_preflight_check.py`).
2. **Hạng mục còn chờ thi công thực địa (giữ nguyên tính trung thực khoa học)**:
   - Lắp đặt cố định đầu đọc `S130L` lên trụ làn vào, bổ sung đầu đọc làn ra (`RFID_OUT_01`), hàn/đấu cố định mạch LCUS-2 vào remote tại bốt cổng, chốt cấu hình PC bốt chính thức và tạo Cloudflare Tunnel cho `benxehue.cloud`.
   - Đo kiểm thực địa 200–1.000 lượt xe liên tục (ngày/đêm/mưa) và bổ sung phần cứng an toàn (radar/loop/photocell/E-stop) trước khi bật chế độ tự đóng barie hoặc mở rộng đa bến (**P3**).

#### 3.4.2. Lộ trình Triển khai: Từ Phương án A (Cổng số 01) đến Mở rộng Doanh nghiệp (P3)

*Bảng 3.11: Lộ trình triển khai Phương án A tại Cổng chính số 01 và định hướng mở rộng P3 tại Bến xe Huế*

| Tiêu chí phân kỳ | Giai đoạn 0: Đã hoàn tất (`22/12/2026`) | Giai đoạn 1: Triển khai Phương án A — Cổng chính số 01 (Thí điểm thực địa) | Giai đoạn 2 (P3 — Thiết kế tương lai): Mở rộng Đa làn/Đa bến & An toàn |
| :--- | :--- | :--- | :--- |
| **Phạm vi áp dụng** | Phần mềm, AI ONNX, Mobile 4 vai trò & Nghiệm thu RFID trên bàn | **Cổng chính số 01 — Bến xe phía Nam Huế** (01 cặp làn Vào/Ra) | Mở rộng **4 làn / 2 bến** (`sites` / `lanes` / `site_id`) theo thuyết minh `06/PA-BXH` |
| **Hạ tầng & Thiết bị** | 2× Imou 3K (video thực địa), Hopeland S130L (6/6 ĐẠT trên bàn), LCUS-2 (unit/dry-run) | PC All-in-One tại bốt cổng + 8 NSSM Services + gắn trụ S130L/LCUS-2 + bổ sung đèn LED trắng chiếu xiên ban đêm + Cloudflare Tunnel | Bổ sung **cảm biến an toàn phần cứng** (radar chống hạ cần, loop/photocell, nút dừng khẩn E-stop, đèn/còi, UPS) & tích hợp thiết bị thương mại/HikCentral |
| **Nghiệp vụ tài chính** | `ServiceFeeCalculator` 15 nhóm, P2 `TransportContract` (API-only), `wallet_topup_orders`, P1 `GatePaymentException` | Vận hành song song thu phí/đối soát có trực ban giám sát; hoàn thiện UI Blade cho P2 hợp đồng vận tải & P1 ngoại lệ thanh toán | Tự động hóa toàn diện có khóa liên động an toàn phần cứng (`safety_blocked`/`sensor_fault`) |
| **Tiêu chí nghiệm thu** | **1.278/1.278 tests PASS**, `best_hue_gate` holdout đêm `93,50%` | Đo kiểm thực địa **200 lượt** liên tục (ngày/đêm/mưa), bổ sung nhãn tập mưa, chốt cấu hình PC bốt | Đạt chuẩn nghiệm thu doanh nghiệp **≥ 98% đọc đúng trên 1.000 lượt/bến**, sai số hạch toán `0%` |

![](docs/figures/fig_3_6_deployment_roadmap.png)

*Hình 3.6: Lộ trình triển khai Phương án A tại Cổng chính số 01 và định hướng mở rộng P3 tại Công ty Cổ phần Bến xe Huế.*

#### 3.4.3. Tính Sẵn sàng Đấu nối Hạ tầng Cổng số 01 (RTSP, RFID TCP & HTTP Relay)
Toàn bộ lớp giao tiếp phần cứng tại biên đã được cấu hình sẵn theo dải mạng LAN `192.168.1.x` của Bến xe Huế (`ai_service/stream_server.py`, `scripts/install_edge_services_nssm.ps1`):
* **Luồng Camera RTSP 3K**: `CAM_IN_01` (`192.168.1.12:554`) và `CAM_OUT_01` (`192.168.1.13:554`) đọc qua `RTSPStreamReader` (đa luồng `buffersize=1`, RTSP over TCP) đẩy về `stream_server.py:8554` và 2 tiến trình `alpr_pipeline.py` (kèm xác thực SHA-256 trọng số qua `MANIFEST.json`).
* **Đầu đọc RFID UHF TCP/IP**: `RFID_IN_01` (`192.168.1.116:9090`) kết nối qua `rfid_hardware_bridge.py` khóa kênh 36 (`920,75 MHz / 20 dBm`), gửi sự kiện ký HMAC-SHA256 kèm heartbeat 30s và đệm ngoại tuyến `gate_offline_cache.db` (TTL `24h`).
* **Điều khiển Barie an toàn**: `GateBarrierService` gọi `http_relay_server.py` (`127.0.0.1:8787`, Bearer token) xuất xung `0,5s` khung 4 byte LCUS ra `COM13`; cờ `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` và `GATE_AUTO_CLOSE_ENABLED=false` giữ nguyên cho tới khi lắp đủ cảm biến an toàn.

#### 3.4.4. Tính Sẵn sàng và Khả năng Mở rộng của Kiến trúc Phần mềm
1. **Quản lý thiết bị theo cấu hình CSDL**: Bảng `gate_cameras` và `gate_readers` lưu cấu hình độc lập từng làn, cho phép kích hoạt/tạm dừng thiết bị hoặc bổ sung đầu đọc làn ra (`RFID_OUT_01`) mà không phải sửa mã nguồn lõi.
2. **Cơ sở dữ liệu đa chủng loại phương tiện**: Bảng `vehicles` hỗ trợ chuẩn hóa **6 giá trị `vehicle_type`** (`minibus_16`, `coach_29`, `bus_45`, `sleeper_bus`, `car`, `truck`) kết hợp **`15` hạng mục `tariff_class`** trong `service_fee_rates` (bao gồm cả nhóm `courier_motorcycle` cho xe máy chuyển phát khi cần cấu hình biểu giá).
3. **Chống tranh chấp tài chính & Mở rộng P3**: Cơ chế khóa kết hợp `Cache::lock` + `lockForUpdate()` trên `FleetWallet`, idempotency toàn cục trên `bank_ipn_events` và hồ sơ kiến trúc mục tiêu `ADR-2026-12-19-multisite-safety.md` tạo nền tảng sạch cho việc nhân rộng đa làn/đa bến ở pha P3.

---

### 3.5. ĐÁNH GIÁ ĐỊNH LƯỢNG HIỆU QUẢ KINH TẾ - KỸ THUẬT VÀ TÍNH KHẢ THI ỨNG DỤNG

#### 3.5.1. So sánh Năng lực Thông xe và Thời gian Phục vụ (Mô phỏng Đối chứng vs. Thủ công)
Dựa trên các tham số đo đạc thực tế của đề tài và dữ liệu khảo sát quy trình quản lý thủ công hiện tại tại Bến xe Huế, bảng so sánh định lượng hiệu quả vận hành được xác lập:

*Lưu ý: Bảng 3.12 là mô hình ước tính/so sánh dựa trên tham số thiết kế và khảo sát quy trình thủ công; **chưa có số đo thực địa** (chưa lắp đặt, chưa vận hành thử qua cổng). Các mức "gấp 10 lần", "0%" là kỳ vọng, không phải kết quả nghiệm thu.*

*Bảng 3.12: So sánh định lượng (ước tính) hiệu quả vận hành giữa phương pháp thủ công và Hệ thống Bến xe Thông minh*

| Chỉ số vận hành bến bãi | Quy trình Thủ công Truyền thống (Vé giấy & Nhân viên thu tiền mặt) | Hệ thống Đề tài Đề xuất (Nhận diện Không dừng & Ví điện tử) | Mức độ cải thiện định lượng |
| :--- | :---: | :---: | :---: |
| **Thời gian phục vụ 1 lượt xe ($T_{\text{service}}$)** | $15.0 - 25.0\text{ giây/xe}$ (dừng xe, hạ kính, xé vé, đếm tiền thối) | **$1.5 - 2.5\text{ giây/xe}$** (mục tiêu thiết kế; xe giảm tốc qua vùng quét, barie tự động nâng) | **Kỳ vọng rút ngắn ~10 lần (ước tính thiết kế; chưa đo thực địa)** |
| **Năng lực thông xe tối đa qua 1 làn** | $144 - 240\text{ xe/giờ/làn}$ | **$1.440 - 2.400\text{ xe/giờ/làn}$** (ước tính từ mục tiêu 1.5–2.5 giây/xe) | **Kỳ vọng tăng công suất (ước tính; chưa kiểm chứng)** |
| **Hiện tượng ùn tắc trước cổng giờ cao điểm** | Thường xuyên xảy ra vào dịp Lễ/Tết và khung giờ xuất bến sáng sớm | **Kỳ vọng giảm đáng kể** (chưa kiểm chứng thực địa) | Giảm điểm nghẽn giao thông (kỳ vọng) |
| **Tỷ lệ thất thoát / Sai lệch doanh thu** | $2.0 - 5.0\%$ (do vé rách, sai sót tiền mặt, thông đồng gian lận) | **Giảm thiểu nhờ số hóa và Audit Log; chưa có số đo thực địa** | Giảm rủi ro thất thoát (kỳ vọng) |
| **Chi phí vật tư in ấn vé giấy hàng năm** | Ước tính $35.000.000 - 50.000.000\text{ đ/năm}$ | **Kỳ vọng tiến tới ~$0\text{ đ}$** (hóa đơn và vé điện tử trên App di động) | Tiết kiệm chi phí vận hành (ước tính) |

#### 3.5.2. Hiệu quả Tài chính, Minh bạch Dòng tiền và Tối ưu Chi phí Nhân sự
- **Tối ưu hóa định biên nhân sự**: Trước đây bến xe phải bố trí tối thiểu 02 nhân viên trực tại mỗi cổng theo ca $24/7$ (tổng cộng 6 - 8 nhân sự cho 2 cổng vào/ra). Khi hệ thống tự động hóa đi vào vận hành, doanh nghiệp chỉ cần **01 nhân sự điều phối chung tại phòng điều hành trung tâm**, các nhân viên hiện trường được chuyển sang công tác kiểm tra an toàn kỹ thuật phương tiện và chăm sóc hành khách.
- **Minh bạch hóa quản lý tài chính Kiosk thương mại**: Việc số hóa quá trình ghi chỉ số điện nước, lập biên bản vi phạm và thanh toán qua VietQR động hướng tới giảm tranh chấp chỉ số đồng hồ với tiểu thương và ghi nhận dòng tiền về tài khoản doanh nghiệp; hiệu quả thực tế chưa được nghiệm thu.

#### 3.5.3. Ý kiến Tham vấn Chuyên môn và Đánh giá từ Lãnh đạo Công ty Cổ phần Bến xe Huế
Trong các buổi làm việc báo cáo tiến độ và trình diễn chạy thử hệ thống phần mềm, **TS. Phạm Trung Đức (Phó Tổng Giám đốc Công ty Cổ phần Bến xe Huế)** đã đưa ra các nhận xét và định hướng chuyên môn quý báu:
1. *Về tính thực tiễn và tính thời điểm*: Đề tài lựa chọn hướng tiếp cận rất trúng với nhu cầu chuyển đổi số thực tế của Bến xe Huế trong giai đoạn 2026–2030, đón đầu quy chuẩn quản lý bến xe điện tử theo chỉ đạo của Bộ Giao thông Vận tải.
2. *Về kiến trúc giải pháp*: Đánh giá cao việc thiết kế kiến trúc phân hệ mở, đặc biệt là việc làm chủ công nghệ thị giác máy tính với mô hình YOLOv8n và bộ ma trận sửa lỗi quang học bám sát biển số xe cơ giới theo Thông tư 24.
3. *Về trải nghiệm ứng dụng di động*: Giao diện ứng dụng di động Flutter chạy thử trên máy thật phản hồi nhanh, tính năng tích hợp ví VETC và thanh toán VietQR Napas 247 được thiết kế mạch lạc, dễ sử dụng cho cả tài xế và tiểu thương lớn tuổi tại bến.
4. *Về kế hoạch triển khai*: Công ty nhất trí với phương án phân kỳ 2 giai đoạn do tác giả đề xuất và sẵn sàng phối hợp, tạo điều kiện đấu nối hệ thống sau khi công tác thi công cơ điện tại Cổng số 01 hoàn thành.

---

### 3.6. CÁC HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN TIẾP THEO

#### 3.6.1. Các Hạn chế Kỹ thuật và Rủi ro Vận hành
Mặc dù hệ thống đã có kết quả kiểm thử phần mềm và thực nghiệm phòng thí nghiệm, đề tài vẫn còn nhiều giới hạn cần được nhìn nhận trung thực:
1. **Phụ thuộc vào tiến độ thi công cơ điện hạ tầng**: Do công tác lắp đặt vật lý 02 camera Imou tại cổng bến chưa hoàn tất, hệ thống chưa có điều kiện thu thập chuỗi dữ liệu thực địa dài ngày trong điều kiện giao thông bến bãi thực tế liên tục nhiều tháng.
2. **Ảnh hưởng của điều kiện thời tiết cực đoan miền Trung**: Mưa bão lớn kéo dài tại Huế có thể khiến ống kính camera bị đọng nước, làm nhòe hình ảnh biển số. Cần bổ sung hộp che thời tiết chuyên dụng có gạt nước hoặc lớp phủ nano chống đọng nước.
3. **Biển số hư hỏng cơ học nặng**: Đối với các phương tiện vận tải đường dài có biển số bị rách nát, móp méo cơ học nghiêm trọng hoặc bị phủ bùn đất dày đặc che lấp hoàn toàn ký tự, kênh thị giác máy tính sẽ không thể nhận diện chính xác, đòi hỏi sự can thiệp của nhân viên bến qua ứng dụng di động Staff Ops.
4. **Hiện tượng bám đuôi quá sát (Tailgating)**: Khi khoảng cách giữa 2 xe vào cổng quá ngắn ($< 0.8\text{ m}$), xe phía sau có thể che khuất một phần biển số của xe phía trước trong góc nhìn camera, đòi hỏi việc lắp đặt thêm gờ giảm tốc cơ học cưỡng bức.
5. **Chưa có cảm biến an toàn cho barie**: Hệ thống hiện chưa có radar chống hạ cần, vòng từ/photocell, nút dừng khẩn hay đèn tín hiệu; camera không được dùng làm cảm biến an toàn. Auto-close mặc định tắt. Vì vậy hệ thống **chưa đạt tiêu chí an toàn của doanh nghiệp**; phần thiết kế an toàn (P3) chỉ ở mức tài liệu, chưa triển khai.
6. **Chất lượng dữ liệu AI và phạm vi đo**: Holdout đêm chỉ có **47 ảnh/17 xe**, trong đó chỉ 5 nhóm biển đọc được; 3-seed mean mAP@0.5 **87.80% ± 6.65**; **chưa có tập mưa có nhãn**; chưa đủ 200 lượt/1.000 lượt thực địa; các số FPS phụ thuộc máy đo. Chưa có bằng chứng để tuyên bố đạt **≥98% đọc đúng** hay **1.000 lượt/bến**.
7. **Chưa mở rộng đa làn/đa bến và tích hợp thiết bị thương mại**: Hiện chỉ có 1 bến/1 cặp làn (`CAM_IN_01`, `CAM_OUT_01`); chưa có `site_id`, chưa có 4 làn/2 bến, chưa tích hợp HikCentral/thiết bị thương mại (DS-TCG406-E, BX-C13A, DS-TMG035...). Đây là hướng phát triển theo thuyết minh doanh nghiệp, không phải phạm vi đã làm. **Hợp đồng vận tải định kỳ (P2)**: đã triển khai miền nghiệp vụ + test phần mềm (22 test / 335 assertions), nhưng **API-only, chưa có UI Blade quản trị**, dữ liệu mẫu là mô phỏng, chưa có hợp đồng thật và chưa thực địa; **P3** (4 làn/2 bến, an toàn phần cứng) chỉ ở mức thiết kế (design-only).

#### 3.6.2. Hướng Nghiên cứu và Phát triển Tiếp theo
Để hoàn thiện hệ thống trở thành giải pháp thương mại hóa tiêu chuẩn có thể nhân rộng cho mạng lưới bến xe toàn quốc, các hướng phát triển tiếp theo bao gồm:
1. **Hoàn thiện lắp đặt thực địa Phương án A tại Cổng số 01**: Gắn trụ đầu đọc `Hopeland S130L`, bổ sung đầu đọc làn ra (`RFID_OUT_01`), đấu cố định mạch `LCUS-2`, lắp đèn LED trắng chiếu xiên ban đêm, chạy đo kiểm liên tục 200–1.000 lượt xe và hoàn thiện giao diện Blade cho P2 hợp đồng vận tải & P1 ngoại lệ thanh toán.
2. **Nâng cấp Mô hình Nhận diện Đa tác vụ & Mở rộng Biển xe máy**: Huấn luyện mô hình phân loại dòng xe chuyên sâu (thay thế heuristic $h/w$ cho `bus_45`/`coach_29`), bổ sung tập ảnh trời mưa gán nhãn và mở rộng `PlateParser` hỗ trợ định dạng biển xe máy có số ở vị trí thứ 4.
3. **Hiện thực hóa Pha An toàn & Mở rộng Đa bến (P3)**: Lắp đặt cảm biến an toàn vật lý (radar chống hạ cần, vòng từ/photocell, nút dừng khẩn E-stop, UPS), mở rộng kiến trúc `sites`/`lanes`/`site_id` cho 4 làn / 2 bến và tích hợp thiết bị thương mại/HikCentral theo thuyết minh `06/PA-BXH` [10].
4. **Dự báo Lưu lượng Phương tiện bằng Học máy (Traffic Forecasting)**: Ứng dụng mô hình chuỗi thời gian (LSTM / Transformer) dựa trên dữ liệu 80 tuyến vận tải của Bến xe Huế để dự báo mật độ phương tiện theo giờ cao điểm và dịp Lễ/Tết.

---

### 3.7. ĐỐI CHIẾU VỚI ĐỊNH HƯỚNG CỦA DOANH NGHIỆP

Mục này đối chiếu kết quả đồ án với **Bản thuyết minh hệ thống kiểm soát ra vào và thu tiền dịch vụ điện tử** của doanh nghiệp (ký hiệu `06/PA-BXH` ngày `24/10/2026`) [10]. Cột “Đã chứng minh trong đồ án” chỉ ghi nhận những gì đã có bằng chứng kiểm thử phần mềm/thực nghiệm phòng thí nghiệm trong repo; **“Có nền tảng – chưa nghiệm thu”** là phần đã có thiết kế/mã nguồn/kiểm thử nhưng chưa có bằng chứng vận hành thực địa; **“Hướng phát triển theo thuyết minh”** là tiêu chuẩn doanh nghiệp đặt ra cho tương lai, nằm ngoài phạm vi đã làm.

| Hạng mục định hướng | Đã chứng minh trong đồ án | Có nền tảng – chưa nghiệm thu | Hướng phát triển theo thuyết minh |
| :--- | :--- | :--- | :--- |
| **ANPR không tự quyết định** | Fusion engine phân loại `verified` / `mismatch` / `camera_only`; `mismatch` giữ `HOLD_SECURITY_ALERT` và chờ trực ban. P0: phiên `mismatch` không tự sinh VietQR, webhook trả `409`, trực ban `confirm` sau **manual review** (`ServiceFeeStateConsistencyTest`). | Quyết định mở cổng tự động chỉ khi hồ sơ hợp lệ và thanh toán được xác nhận; mới kiểm chứng bằng test phần mềm, chưa có log vận hành thực địa 24/7. | Quy trình trực ban và audit đầy đủ theo thuyết minh doanh nghiệp. |
| **Thu theo lượt có giá/snapshot** | `ServiceFeeCalculator` + biểu giá 19/12 (15 nhóm, đã gồm VAT, mỗi lần ra một lượt thu); snapshot `service_fee_*` trên phiên. P0: admin override tính lại bằng `ServiceFeeCalculator`; `contract_manual`/`error` trả `422`, không chuyển `paid`. | Giá doanh nghiệp áp dụng thực tế và đối soát doanh thu thực địa; mức phí mẫu đang chờ chủ dự án chốt chính thức. | Bảng giá chính thức và quy trình thu theo thuyết minh. |
| **Chống thu trùng** | Idempotency webhook toàn cục qua `bank_ipn_events` (`external_transaction_id`), đơn nạp `wallet_topup_orders` (`TOPUP_<ULID>`), `Cache::lock` + `lockForUpdate`; P1 ghi `gate_payment_exceptions` cho trả thừa/thu trùng, không tự hoàn tiền (`GatePaymentExceptionTest`). | Đối soát thực địa với ngân hàng; UI Blade xử lý ngoại lệ & hoàn tiền tự động chưa có — admin xử lý qua API có audit. | Quy trình hoàn tiền/đối soát đầy đủ theo thuyết minh. |
| **Fail-safe offline** | Edge offline resolver ghi `buffered_events`; whitelist snapshot thay thế nguyên tử với TTL `86400s` fail-closed `DENY_STALE_WHITELIST`; làn RA giữ đóng (`RFID_OFFLINE_ALLOW_EXIT=0`); ALPR offline SQLite WAL TTL `300s` + dead-letter CLI chỉ đọc (`148` Edge tests + `178` AI tests PASS). | Diễn tập mất mạng/đứt LAN thực địa dài ngày và thời gian phục hồi; chưa có cảm biến an toàn vật lý. | Offline đầy đủ kèm hardware interlock theo thuyết minh. |
| **4 làn / 2 bến** | Hiện triển khai theo Phương án A cho 1 bến / 1 cặp làn (`CAM_IN_01`, `CAM_OUT_01`) với ROI riêng; chưa có `site_id`. | P3 lập **thiết kế mục tiêu** (`sites` + `site_id`, data-flow 2 bến) — design-only, chưa sửa schema, chưa triển khai. | 4 làn/2 bến theo thuyết minh doanh nghiệp. |
| **Radar chống hạ cần** | **Chưa có** cảm biến an toàn; `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` chặn cứng lệnh `close`/`lock`; camera-only auto-close mặc định tắt. | P3 thiết kế yêu cầu safety interlock (radar/loop/nút khẩn/UPS, trạng thái `sensor_fault`, `safety_blocked`) — design-only; **NO-GO an toàn doanh nghiệp**. | Radar chống hạ cần và phần cứng an toàn theo thuyết minh. |
| **HikCentral** | **Chưa tích hợp**; hệ thống dùng 2× camera Imou 3K qua RTSP + edge Python ONNX. | Kiến trúc thu nhận RTSP module hóa có thể cấu hình thiết bị khác; chưa kiểm chứng với HikCentral. | HikCentral / thiết bị thương mại (DS-TCG406-E, BX-C13A, DS-TMG035...) theo thuyết minh. |
| **Hợp đồng vận tải định kỳ** | **P2 đã triển khai:** 4 bảng `transport_contracts*` + snapshot 2 cột trên `vehicle_entries_exits`; `TransportContractService`; coverage fail-closed theo **ngày xe ra**; kỳ `paid` → `contract_covered` (không QR/không trừ ví), chưa trả → `contract_manual`; 11 route `/api/v1/admin/transport-contracts`; IPN phiên hợp đồng trả `409` + ghi `GatePaymentException`; **22 test / 335 assertions** (full Backend **801/801 passed**). | **API-only, chưa có UI Blade quản trị**; dữ liệu hợp đồng mẫu là mô phỏng, chưa có hợp đồng thật; thanh toán kỳ thủ công; `per_trip` luôn chờ trực ban; chưa thực địa. | Thu theo năm/tháng/chuyến theo hợp đồng, liên thông hợp đồng – kỳ thanh toán – công nợ theo thuyết minh. |
| **≥98% / 1.000 lượt** | Holdout đêm 47 ảnh/17 xe: `mAP@0.5 = 93,50%`, `Recall = 93,62%`; 3-seed `87,80% ± 6,65`; benchmark F2 2 làn `igpu` `25/26` lượt; nghiệm thu Hopeland S130L trên bàn `6/6 ĐẠT`. **Chưa đạt ≥ 98% ngoài thực địa; chưa chạy 1.000 lượt/bến.** | Pipeline tái lập được + quy trình đo (`FIELD_ACCEPTANCE_PROTOCOL.md`) + kế hoạch go-live P3 (1.000 lượt/bến, ngưỡng 98% đọc đúng); chưa có kết quả thực địa. | ≥ 98% đọc đúng và 1.000 lượt/bến là tiêu chuẩn nghiệm thu tương lai theo thuyết minh. |

*Bảng 3.13: Đối chiếu với định hướng của doanh nghiệp — đã chứng minh trong đồ án / có nền tảng – chưa nghiệm thu / hướng phát triển theo thuyết minh.*

**Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.** Toàn bộ số liệu kiểm thử chốt theo `docs/reports/PROJECT_FACTS.md` (đo lúc **`2026-12-22 17:37:01`**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0)): **140.417 LOC**, **1.278/1.278 ca kiểm thử tự động PASS** (**Backend `801/801` passed / `6.980` assertions; Mobile `151` tests passed; AI `178` tests OK; Edge IoT `148` tests OK**).

---

### TÓM TẮT CHƯƠNG 3

Chương 3 đã trình bày công tác thực nghiệm, đo đạc đánh giá hiệu năng định lượng và lộ trình triển khai thực tế cho Đề tài Luận văn:
1. **Tính trung thực khoa học tuyệt đối**: Toàn bộ số liệu được đo từ nguồn gốc có log trong repo (`PROJECT_FACTS.md`, `AI_SERVICE_EVAL.md`, `AI_SERVICE_PERF.md`, `BENCHMARK_F2_REPORT.md`, `docs/nghiem_thu_rfid/s130l.md`), tách bạch rõ thực nghiệm phòng thí nghiệm/trên bàn với vận hành thực địa 24/7.
2. **Hiệu năng AI & Benchmark tải F2**: Mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 `93,50%` / Recall `93,62%`** trên holdout đêm độc lập (47 ảnh/17 xe; 3-seed `87,80% ± 6,65`), chạy E2E 3 clip Imou 3K đạt `10,68–17,60 FPS`, benchmark tải 2 làn 10 phút trên `igpu` đạt `25/26` lượt (độ trễ quyết định `429,3 / 635,2 ms`).
3. **Nghiệm thu thiết bị RFID thật trên bàn**: Đầu đọc **Hopeland S130L** (`192.168.1.116:9090`, khóa kênh `36 = 920,75 MHz / 20 dBm`) đạt **6/6 hạng mục** với 42 lượt đọc thẻ thật @ `-62,0 dBm`.
4. **Chất lượng phần mềm toàn diện trên 4 phân hệ**: Tổng **1.278/1.278 ca kiểm thử PASS** (**Backend `801/801` / `6.980` assertions; Mobile `151` tests; AI `178` tests; Edge `148` tests** — mốc `2026-12-22 17:37:01`, HEAD `5b5f104`), đã chạy thử thủ công trên thiết bị thật Xiaomi Redmi Note 12 / Note 12 Pro 5G.
5. **Tích hợp dữ liệu vận tải thật & Phương án A**: Nạp **340 phương tiện, 113 nhà xe, 80 tuyến** từ `benxehue.vn`; thống nhất triển khai **Phương án A (All-in-One)** tại Cổng chính số 01 và lập lộ trình rõ ràng lên **P3** (mục 3.7).

---
