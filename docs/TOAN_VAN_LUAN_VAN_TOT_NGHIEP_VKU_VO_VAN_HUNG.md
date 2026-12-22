<div align="center">

BỘ GIÁO DỤC VÀ ĐÀO TẠO — ĐẠI HỌC ĐÀ NẴNG  
**TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG VIỆT - HÀN**  
**KHOA KHOA HỌC MÁY TÍNH**  

-----o0o-----

<br/>

<img src="figures/vku_logo_color.png" alt="VKU Logo" width="156"/>

<br/><br/>

**ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC**  
**NGÀNH: CÔNG NGHỆ THÔNG TIN**  
**CHUYÊN NGÀNH: KỸ THUẬT PHẦN MỀM**  

<br/>

**ĐỀ TÀI:**  
**THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ**  

<br/>

| | |
| :--- | :--- |
| **Sinh viên thực hiện** | : Võ Văn Hưng |
| **Mã số sinh viên** | : 22IT126 |
| **Lớp sinh hoạt** | : 22SE1 |
| **Người hướng dẫn khoa học** | : ThS. Phạm Tuấn Anh |
| **Đồng hướng dẫn doanh nghiệp** | : TS. Phạm Trung Đức |
| **Đơn vị phối hợp ứng dụng** | : Công ty Cổ phần Bến xe Huế |

<br/>

**ĐÀ NẴNG, THÁNG 12 NĂM 2026**

</div>

<div align="center">

BỘ GIÁO DỤC VÀ ĐÀO TẠO — ĐẠI HỌC ĐÀ NẴNG  
**TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG VIỆT - HÀN**  
**KHOA KHOA HỌC MÁY TÍNH**  

-----o0o-----

<br/>

<img src="figures/vku_logo_grayscale.png" alt="VKU Logo Grayscale" width="156"/>

<br/><br/>

**ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC**  
**NGÀNH: CÔNG NGHỆ THÔNG TIN**  
**CHUYÊN NGÀNH: KỸ THUẬT PHẦN MỀM**  

<br/>

**ĐỀ TÀI:**  
**THIẾT KẾ VÀ XÂY DỰNG HỆ THỐNG BẾN XE THÔNG MINH KẾT HỢP RFID VÀ THỊ GIÁC MÁY TÍNH NHẬN DIỆN PHƯƠNG TIỆN KHÔNG DỪNG TẠI BẾN XE HUẾ**  

<br/>

| | |
| :--- | :--- |
| **Sinh viên thực hiện** | : Võ Văn Hưng |
| **Mã số sinh viên** | : 22IT126 |
| **Lớp sinh hoạt** | : 22SE1 |
| **Người hướng dẫn khoa học** | : ThS. Phạm Tuấn Anh |
| **Đồng hướng dẫn doanh nghiệp** | : TS. Phạm Trung Đức |
| **Đơn vị phối hợp ứng dụng** | : Công ty Cổ phần Bến xe Huế |

<br/>

**ĐÀ NẴNG, THÁNG 12 NĂM 2026**

</div>

> **GHI CHÚ PHẠM VI BẰNG CHỨNG VÀ MỐC SỐ LIỆU (cập nhật 22/12/2026)**
> Đồ án đang ở giai đoạn **nguyên mẫu nghiên cứu chuẩn doanh nghiệp**: đã kiểm thử phần mềm tự động trên 4 phân hệ, thực nghiệm video thực địa trong phòng thí nghiệm và nghiệm thu trên bàn đầu đọc RFID thật **Hopeland S130L** (`6/6 ĐẠT`); **chưa lắp đặt cố định lên trụ cổng 24/7 và chưa nghiệm thu vận hành thương mại tại bến xe**. Các giới hạn còn mở: chưa có dữ liệu vận hành thực địa dài ngày (200–1.000 lượt liên tục), chưa có tập ảnh trời mưa gán nhãn, chưa có cảm biến an toàn phần cứng (radar chống hạ cần, vòng từ/photocell, nút dừng khẩn E-stop — `P3: TARGET ONLY / NO-GO`), chưa mở rộng 4 làn/2 bến, chưa tích hợp HikCentral, `benxehue.cloud` chưa go-live Cloudflare Tunnel và cấu hình PC đặt chính thức tại bốt cổng chưa chốt.  
> Về AI: mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`, `imgsz=416`) đạt **mAP@0.5 93.50% / Recall 93.62% / Precision 100.00%** trên **holdout đêm độc lập 47 ảnh/17 xe**; trung bình 3 seed **87.80% ± 6.65**. Chỉ số val trong train-run (`99.20%` với `best_hue_gate`, `99.43%` với `yolov8n` base) không phải bằng chứng tổng quát hóa; **chưa tuyên bố đạt ≥ 98% ngoài thực địa** (`docs/AI_SERVICE_EVAL.md`).  
> Về kiểm thử phần mềm (mốc chốt baseline **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0); nguồn máy sinh `docs/reports/PROJECT_FACTS.md`): tổng **140.417 LOC thô** (production 81.733; test 51.630; benchmark/eval 7.054) và **1.278/1.278 ca kiểm thử tự động PASS** — gồm **Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)**.
> Đối chiếu định hướng doanh nghiệp: xem **mục 3.7** — thuyết minh doanh nghiệp (`06/PA-BXH`) là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.

# BẢN NHẬN XÉT ĐỒ ÁN TỐT NGHIỆP

..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................
..................................................................................................................................

<br/>

*Đà Nẵng, ngày ...... tháng ...... năm 2026*  
Người hướng dẫn khoa học  
*(Ký và ghi rõ họ tên)*  

<br/><br/>

ThS. Phạm Tuấn Anh

# LỜI CAM ĐOAN

Tôi xin cam đoan rằng toàn bộ nội dung được trình bày trong cuốn Luận văn tốt nghiệp đại học này với đề tài **"Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế"** là công trình nghiên cứu và phát triển độc lập của cá nhân tôi, dưới sự hướng dẫn khoa học của **ThS. Phạm Tuấn Anh** và sự đồng hành, hỗ trợ kỹ thuật thực địa của **TS. Phạm Trung Đức**.

Tôi xin cam kết:
1. Các số liệu đo kiểm, kết quả khảo sát thực tế tại Bến xe khách phía Nam TP. Huế và hình ảnh minh họa trong luận văn là hoàn toàn trung thực, không sao chép nguyên bản từ bất kỳ công trình nghiên cứu nào khác chưa được công bố.
2. Các lý thuyết, kết quả nghiên cứu kế thừa, thư viện phần mềm mã nguồn mở (YOLOv8, ONNX Runtime, FastPlateOCR, LPRNet, Laravel, Flutter) và các tài liệu tham khảo đều được trích dẫn nguồn gốc rõ ràng, minh bạch theo đúng quy chuẩn học thuật của Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn và chuẩn trích dẫn quốc tế IEEE.
3. Toàn bộ mã nguồn backend, dịch vụ AI/Edge, ứng dụng di động và các bộ kiểm thử tự động của đồ án đã được xây dựng, kiểm thử phần mềm, thực nghiệm trên video thực địa và nghiệm thu phần cứng RFID trên bàn (bao gồm chạy thử trên thiết bị di động thật). **Đồ án là nguyên mẫu nghiên cứu: chưa lắp đặt cố định 24/7 lên trụ cổng, chưa nghiệm thu vận hành thương mại tại bến xe**; các số liệu đo đạc thực địa dài ngày sẽ được bổ sung sau khi hoàn tất thi công lắp đặt.

Nếu có bất kỳ sự gian lận hay vi phạm liêm chính học thuật nào, tôi xin chịu hoàn toàn trách nhiệm trước Hội đồng đánh giá tốt nghiệp và Ban Giám hiệu Nhà trường.

*Đà Nẵng, ngày 21 tháng 12 năm 2026*  
**Sinh viên thực hiện**  
*(Đã ký)*  
**Võ Văn Hưng**

# LỜI CẢM ƠN

Để hoàn thành chương trình đào tạo kỹ sư Kỹ thuật phần mềm tại Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn (VKU) - Đại học Đà Nẵng và hoàn thành cuốn Luận văn tốt nghiệp này, tôi đã nhận được sự quan tâm, chỉ bảo tận tình và giúp đỡ quý báu của nhiều tập thể và cá nhân.

Lời đầu tiên, tôi xin bày tỏ lòng biết ơn sâu sắc và chân thành nhất đến **ThS. Phạm Tuấn Anh** – Giảng viên Khoa Khoa học máy tính, Trường Đại học CNTT&TT Việt - Hàn. Thầy đã luôn định hướng phương pháp nghiên cứu khoa học, tận tâm chỉ dẫn, góp ý sâu sắc từ khâu chọn đề tài, thiết kế kiến trúc dung hợp đa cảm biến cho đến việc rà soát từng chi tiết trong bản thảo luận văn.

Tôi xin gửi lời cảm ơn đặc biệt đến **TS. Phạm Trung Đức** – Phó Tổng Giám đốc Công ty Cổ phần Bến xe Huế (Đồng hướng dẫn doanh nghiệp), cùng toàn thể các anh chị cán bộ, nhân viên tại Bến xe khách phía Nam TP. Huế. Doanh nghiệp đã tạo điều kiện tối đa cho tôi được tiếp cận thực tế hiện trường bến bãi, cung cấp dữ liệu luồng xe, phản hồi sát sườn các yêu cầu nghiệp vụ thực tế và định hướng lộ trình thí điểm 2 phân kỳ vô cùng thiết thực.

Tôi xin chân thành cảm ơn Ban Giám hiệu, Quý Thầy Cô giáo Khoa Khoa học máy tính và các Phòng/Ban chức năng của Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn đã trang bị cho tôi những nền tảng kiến thức chuyên môn vững chắc, tư duy kỹ thuật và đạo đức nghề nghiệp trong suốt những năm tháng học tập dưới mái trường VKU.

Cuối cùng, con xin bày tỏ lòng biết ơn vô hạn đến gia đình, cha mẹ và những người thân yêu đã luôn là chỗ dựa tinh thần vững chắc, động viên và tạo mọi điều kiện tốt nhất để con hoàn thành đồ án tốt nghiệp này. Xin cảm ơn các bạn bè cùng lớp 22SE1 đã luôn đồng hành, chia sẻ kinh nghiệm và hỗ trợ tôi trong suốt quá trình học tập và nghiên cứu.

Kính chúc Quý Thầy Cô và các Quý cơ quan dồi dào sức khỏe, hạnh phúc và gặt hái thêm nhiều thành công mới!

# TÓM TẮT ĐỀ TÀI

Quản lý bến xe khách truyền thống tại Việt Nam hiện nay đang đối mặt với nhiều hạn chế cố hữu: thao tác phát/thu vé giấy và kiểm soát barie thủ công gây ùn tắc cục bộ vào giờ cao điểm, nguy cơ thất thoát cước lưu bến, và dữ liệu điều hành bị phân mảnh. Mặc dù các công nghệ nhận diện tự động như thẻ RFID UHF hay Camera nhận diện biển số (ALPR) đã được áp dụng riêng lẻ ở nhiều trạm thu phí, nhưng khi vận hành độc lập tại môi trường bến xe phức tạp đều bộc lộ điểm yếu: sóng RFID dễ bị gian lận tráo thẻ giữa các phương tiện; trong khi camera ALPR đơn lẻ dễ suy giảm độ chính xác khi biển số bị bùn đất, rung lắc cơ học hoặc thời tiết mưa bão khắc nghiệt miền Trung.

Đồ án tốt nghiệp này đề xuất và hiện thực hóa giải pháp: **"Hệ thống Bến xe Thông minh kết hợp RFID UHF và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế"**. Hệ thống được thiết kế theo kiến trúc 4 tầng tích hợp toàn diện:
1. **Động cơ Thị giác máy tính ALPR (ONNX Runtime)**: Huấn luyện mô hình học sâu **YOLOv8n** phát hiện phương tiện và biển số (tập nền 514 ảnh Việt Nam chia `358/103/53`, kết hợp dữ liệu thực địa cổng Huế `hue_bus_station_field` 330 ảnh và `hue_gate_weather` 258 ảnh); mô hình production hiện hành **`best_hue_gate.onnx` (`v3_nightboost/seed_42`, `imgsz=416`)** đạt **mAP@0.5 93.50% / Recall 93.62% / Precision 100.00%** trên **holdout đêm độc lập 47 ảnh/17 xe** (trung bình 3 seed `87.80% ± 6.65`). Chỉ số val trong train-run (`99.20%`) không phải bằng chứng tổng quát hóa; **chưa tuyên bố đạt ≥ 98% ngoài thực địa**. Kết hợp giảm chói đèn pha (`reduce_headlight_glare`), cân bằng sáng cục bộ thích nghi **CLAHE**, **FastPlateOCR (`cct-s-v2-global-model`, ONNX Runtime)** cùng dự phòng **LPRNet ONNX (`lprnet_vn.onnx`)**, theo dõi đa khung hình `VehicleTracker` (bỏ phiếu 15 khung hình) và `PlateParser` chuẩn hóa theo Thông tư `24/2023/TT-BCA`.
2. **Động cơ Dung hợp Cảm biến Đa nguồn & Cầu nối Phần cứng Biên (Edge IoT)**: Thiết kế và cài đặt cơ chế ghép cặp thời gian thực giữa đầu đọc **Hopeland S130L** (TCP/IP `:9090`, khóa kênh 36 = `920,75 MHz`, `20 dBm` tuân thủ Thông tư `08/2021/TT-BTTTT`, đã nghiệm thu trên bàn **6/6 ĐẠT**) và Camera IP **Imou 3K (`2880×1620 @ 20 FPS`)** theo cửa sổ trượt ($\Delta t \le 5.0\text{ s}$), kết hợp lọc trùng $\mathcal{O}(1)$, đệm ngoại tuyến SQLite fail-closed (TTL 24h cho whitelist RFID; TTL 300s + dead-letter cho ALPR) và mạch **USB Relay CH340 LCUS-2** (`COM13`, chặn cứng lệnh đóng khi chưa có cảm biến an toàn).
3. **Nền tảng Backend Laravel 13.20 (44 bảng CSDL) & Ứng dụng Di động Flutter 3.44 (4 vai trò)**: Vận hành biểu giá dịch vụ xe ra vào bến `ServiceFeeCalculator` (15 nhóm đã gồm VAT), hợp đồng vận tải định kỳ (`TransportContractService`, 4 bảng P2 — API-only), ví đội xe VETC chống tranh chấp (`Cache::lock` + `lockForUpdate`), đơn nạp VietQR động `wallet_topup_orders` (`NAP TOPUP_<ULID>`) + `bank_ipn_events` liên kết mặc định Vietcombank (`9911167799`), xử lý ngoại lệ trả thừa/thu trùng (`GatePaymentException`), giám sát thời gian thực qua **SSE**, và ứng dụng di động Flutter (Admin 5 tab, Staff Ops, Fleet VETC, Merchant) tích hợp mã hóa **AES-256-GCM** bản nháp offline, FCM deep link, QR Scanner và TLS Certificate Pinning.

Hệ thống có quy mô **140.417 LOC thô** (production 81.733; test 51.630; benchmark/eval 7.054; 46 Controllers, 39 Models, 35 Services, 99 Migrations / 45 bảng), được đóng gói chạy thử trên thiết bị di động thật Xiaomi Redmi Note 12 / Note 12 Pro 5G; toàn bộ **1.278/1.278 ca kiểm thử tự động đạt 100% PASS** — gồm **Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** (đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`; nguồn `docs/reports/PROJECT_FACTS.md`). Hệ thống nạp dữ liệu vận tải thực tế từ `benxehue.vn` gồm **340 phương tiện, 113 nhà xe và 80 tuyến liên tỉnh**. Đồ án là **nguyên mẫu nghiên cứu**: đã hoàn thiện phần mềm, thực nghiệm video thực địa và nghiệm thu RFID trên bàn, **chưa lắp đặt cố định 24/7 lên trụ cổng và chưa nghiệm thu vận hành thương mại**; đã chốt **Phương án A (All-in-One tại PC bốt cổng)** triển khai trực tiếp cho Cổng chính số 01 (1 cặp làn vào/ra) tại Bến xe phía Nam TP. Huế.

**Từ khóa**: Bến xe thông minh, Nhận diện không dừng, RFID UHF, Hopeland S130L, Thị giác máy tính, YOLOv8, ONNX Runtime, FastPlateOCR, LPRNet, Dung hợp cảm biến, VietQR, Flutter, Laravel.

# ABSTRACT

Traditional bus station management in Vietnam currently faces significant operational challenges: manual paper ticket issuing and mechanical barrier control lead to severe localized congestion during peak departure hours, revenue leakage from parking fee discrepancies, and fragmented fleet management data. Although automated identification technologies such as passive UHF RFID and Automatic License Plate Recognition (ALPR) cameras have been deployed separately in electronic toll collection (ETC) systems, their standalone application in urban bus stations reveals severe limitations: RFID tags are vulnerable to physical swapping between vehicles, whereas standalone optical cameras suffer accuracy degradation under poor lighting, license plate dirt accumulation, mechanical vibration, and heavy tropical rain conditions characteristic of Central Vietnam.

This graduation thesis proposes and implements an end-to-end cyber-physical architecture: **"Smart Bus Station System Combining UHF RFID and Computer Vision for Non-Stop Vehicle Identification at Hue Bus Station"**. The system is built on a comprehensive four-tier decoupled architecture:
1. **ALPR Computer Vision Pipeline (ONNX Runtime)**: Trains an optimized **YOLOv8n** deep learning detector on a 514-image Vietnamese license plate base dataset (`358/103/53` split) augmented with real Hue Bus Station gate datasets (`330` field images + `258` weather images); the current production model **`best_hue_gate.onnx` (`v3_nightboost/seed_42`, `imgsz=416`)** achieves **mAP@0.5 93.50% / Recall 93.62% / Precision 100.00%** on an **independent night holdout of 47 images / 17 vehicles** (3-seed mean `87.80% ± 6.65`). In-train-run validation scores (`99.20%`) are not generalization claims; **the thesis does not claim ≥ 98% accuracy in field operation**. The pipeline combines headlight glare reduction, **CLAHE**, **FastPlateOCR (`cct-s-v2-global-model`, ONNX Runtime)** with **LPRNet ONNX (`lprnet_vn.onnx`)** fallback, 15-frame temporal majority voting (`VehicleTracker`), and plate parsing conforming to Circular `24/2023/TT-BCA`.
2. **Multi-Sensor Fusion Engine & Edge IoT Bridges**: Implements temporal sliding-window correlation ($\Delta t \le 5.0\text{ s}$) between a bench-accepted **Hopeland S130L** UHF RFID reader (TCP/IP `:9090`, locked to channel 36 = `920.75 MHz` @ `20 dBm` per Circular `08/2021/TT-BTTTT`, **6/6 acceptance PASS**) and **2× Imou 3K (`2880×1620 @ 20 FPS`)** IP cameras, backed by $\mathcal{O}(1)$ sliding-window deduplication, fail-closed SQLite offline buffering (24h TTL whitelist; 300s TTL ALPR queue + dead-letter), and a **CH340 LCUS-2 USB Relay** (`COM13`, close/lock actions hard-disabled without safety sensors).
3. **Enterprise Laravel 13.20 Backend (43 DB Tables) & 4-Role Flutter 3.44 Mobile Suite**: Features per-exit VAT-included pricing (`ServiceFeeCalculator`, 15 categories), periodic transport contract billing (`TransportContractService`, 4 P2 tables — API-only), concurrency-safe VETC fleet wallets (`Cache::lock` + `lockForUpdate`), order-based dynamic VietQR top-ups (`wallet_topup_orders`, `NAP TOPUP_<ULID>`, `bank_ipn_events`) defaulting to Vietcombank (`9911167799`), payment exception reconciliation (`GatePaymentException`), real-time **SSE** gate monitoring, and a 4-role Flutter mobile app (Admin 5-tab, Staff Ops, Fleet VETC, Merchant) with **AES-256-GCM** encrypted offline drafts, FCM deep linking, QR scanning, and TLS certificate pinning.

Spanning **139,381 raw LOC** (81,733 production; 51,630 test; 6,018 benchmark/eval; 46 Controllers, 39 Models, 35 Services, 99 Migrations / 45 tables), the platform was trial-tested on physical Android devices (Xiaomi Redmi Note 12 / Note 12 Pro 5G) and achieves **1,278/1,278 passing automated tests** at the final baseline (**2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 entries (root 60, submodule 0); source: machine-generated `docs/reports/PROJECT_FACTS.md`): **Backend 801/801 passed / 6,980 assertions (105 files); Mobile 151 tests passed (24 files, 0 `dart analyze` issues); AI Service 178 tests OK; Edge IoT 148 tests OK (5 files)**. Real operational data from `benxehue.vn` (**340 vehicles, 113 operators, 80 interprovincial routes**) is integrated. In collaboration with Hue Bus Station JSC (Dr. Pham Trung Duc), **Option A (All-in-One Edge PC at Gate No. 1)** was selected for direct 2-lane entry/exit deployment. **This thesis is a research prototype validated via automated tests, field video benchmarks, and bench RFID acceptance — it has not yet undergone permanent 24/7 physical gate installation or commercial acceptance.**

**Keywords**: Smart Bus Station, Non-Stop Identification, UHF RFID, Hopeland S130L, Computer Vision, YOLOv8, ONNX Runtime, FastPlateOCR, LPRNet, Multi-Sensor Fusion, VietQR, Flutter, Laravel.

# MỤC LỤC

| Mục | Nội dung | Trang |
| :--- | :--- | :--- |
| **LỜI CAM ĐOAN** | Cam đoan liêm chính học thuật và quyền tác giả | i |
| **LỜI CẢM ƠN** | Tri ân Thầy Cô, Doanh nghiệp và Gia đình | ii |
| **TÓM TẮT ĐỀ TÀI** | Tóm tắt mục tiêu, giải pháp và kết quả đề tài | iii |
| **ABSTRACT** | Tóm tắt học thuật bằng tiếng Anh | iv |
| **DANH MỤC CHỮ VIẾT TẮT** | Bảng giải thích các thuật ngữ chuyên ngành viết tắt | v |
| **DANH MỤC BẢNG BIỂU** | Bảng tra cứu các bảng số liệu trong luận văn | vi |
| **DANH MỤC HÌNH VẼ & ĐỒ THỊ** | Bảng tra cứu sơ đồ, đồ thị và hình ảnh kỹ thuật | vii |
| **PHẦN MỞ ĐẦU** | Giới thiệu bài toán, mục tiêu, phạm vi và ý nghĩa đề tài | 1 |
| 1. Lý do chọn đề tài (Tính cấp thiết) | Bối cảnh thực tế tại Bến xe Huế và nhu cầu nhận diện không dừng | 1 |
| 2. Mục tiêu và nhiệm vụ nghiên cứu | Mục tiêu tổng quát và 6 nhiệm vụ kỹ thuật trọng tâm | 2 |
| 3. Đối tượng và phạm vi nghiên cứu | Dải sóng UHF RFID, luồng video CCTV RTSP, Cổng số 1 Bến xe Huế | 3 |
| 4. Phương pháp nghiên cứu | Kết hợp nghiên cứu lý thuyết và thực nghiệm hiện trường bến bãi | 3 |
| 5. Ý nghĩa khoa học và thực tiễn | Chuẩn hóa mô hình dung hợp và chuyển giao ứng dụng thương mại | 4 |
| 6. Bố cục của Luận văn | Cấu trúc phân bổ 3 chương nội dung | 4 |
| **CHƯƠNG 1: TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT** | Cơ sở sóng vô tuyến UHF RFID, ALPR và Kiến trúc phân tán | 5 |
| 1.1. Bối cảnh và Vấn đề nghiên cứu tại Bến xe Huế | Khảo sát thực địa, hệ thống benxehue.cloud và yêu cầu cổng tự động | 5 |
| 1.2. Cơ sở lý thuyết về Công nghệ RFID UHF | Tiêu chuẩn EPC Gen 2, bước sóng, RSSI, thuật toán Q-Algorithm | 7 |
| 1.3. Cơ sở lý thuyết về Thị giác máy tính ALPR | YOLOv8n, tiền xử lý CLAHE, FastPlateOCR/LPRNet ONNX, Thông tư 24/2023/TT-BCA | 11 |
| 1.4. Kiến trúc thu nhận dữ liệu IoT và Hàng đợi | So sánh giao thức HTTP/SSE/MQTT/WebSocket, kiến trúc EDA & đệm biên SQLite | 17 |
| 1.5. Công nghệ nền tảng và An toàn thông tin | Laravel 13.20, MySQL B-Tree, Python ONNX AI Service, VietQR Napas, HMAC-SHA256 | 20 |
| 1.6. Khảo sát công trình liên quan & Khoảng trống | So sánh 4 thế hệ kiểm soát cổng, Research Gap đề tài giải quyết | 23 |
| **CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ VÀ TRIỂN KHAI** | Thiết kế kiến trúc, CSDL, thuật toán và phân hệ điều hành | 27 |
| 2.1. Khảo sát hiện trạng và Phân tích nghiệp vụ | Sơ đồ mặt bằng Cổng số 1, quy trình Check-in/Check-out, cước phí | 27 |
| 2.2. Phân tích yêu cầu hệ thống | Yêu cầu FR/NFR, Sơ đồ Use Case, Sơ đồ hoạt động Activity | 30 |
| 2.3. Thiết kế kiến trúc tổng thể & Bố trí thiết bị | Kiến trúc 4 tầng phân rã, tính toán quang học camera và góc ăng-ten | 35 |
| 2.4. Thiết kế cơ sở dữ liệu quan hệ | Sơ đồ ERD hệ thống (chuẩn hóa 3NF), Biểu đồ lớp, chiến lược chỉ mục | 38 |
| 2.5. Thuật toán lọc khử đọc trùng RFID | Khử bão đọc dội sóng O(1), phân định chiều xe, đệm ngoại tuyến | 41 |
| 2.6. Pipeline thị giác máy tính nhận dạng phương tiện | Ma trận sửa lỗi quang học, phân loại xe, nhận diện màu sơn HSV | 45 |
| 2.7. Thuật toán hợp nhất cảm biến đa nguồn | Máy trạng thái hữu hạn FSM 4 chế độ, công thức điểm tin cậy | 49 |
| 2.8. Thiết kế phân hệ giám sát và Thanh toán động | Giao diện Gate Monitor OSD, Động cơ tính phí dịch vụ xe ra vào bến, VietQR | 53 |
| 2.9. Triển khai kỹ thuật và Đảm bảo chất lượng | Bộ giả lập kiểm thử; tổng 1.278 tests PASS (Backend 801, Mobile 151, AI 178, Edge 148) | 57 |
| **CHƯƠNG 3: THỰC NGHIỆM VÀ ĐÁNH GIÁ KẾT QUẢ** | Thực nghiệm video thực địa, benchmark F2, nghiệm thu RFID, kiểm thử phần mềm và lộ trình | 61 |
| 3.1. Thiết kế thí nghiệm và Môi trường thử nghiệm | Môi trường thử nghiệm, tập 514 ảnh + dữ liệu cổng Huế và 340 xe thực tế benxehue.vn | 61 |
| 3.2. Kết quả thực nghiệm và Benchmark phân hệ AI & Edge | Mô hình nền, holdout đêm 93.50% mAP@0.5, benchmark tải F2, nghiệm thu S130L 6/6 ĐẠT | 63 |
| 3.3. Kết quả kiểm thử phần mềm và Chạy thử ứng dụng di động | 1.278 tests PASS (Backend 801/6.980, Mobile 151, AI 178, Edge 148); test-drive máy thật | 65 |
| 3.4. Chiến lược triển khai và Lộ trình tại Bến xe Huế | Phương án A (All-in-One) tại Cổng chính số 01 (2 làn) và lộ trình mở rộng P3 | 68 |
| 3.5. Đánh giá định lượng hiệu quả kinh tế - kỹ thuật | Ước tính hiệu quả kinh tế - kỹ thuật (chưa thực địa), minh bạch dòng tiền và đánh giá của doanh nghiệp | 70 |
| 3.6. Các hạn chế và Hướng phát triển tiếp theo | Phân tích điều kiện biên và định hướng mở rộng hệ thống thương mại | 71 |
| 3.7. Đối chiếu với định hướng của doanh nghiệp | Đã chứng minh / có nền tảng – chưa nghiệm thu / hướng phát triển theo thuyết minh | 72 |
| **KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN** | Đánh giá hoàn thành mục tiêu, hạn chế và định hướng phát triển | 73 |
| **TÀI LIỆU THAM KHẢO** | Danh mục tài liệu tham khảo trong nước và quốc tế chuẩn IEEE | 75 |
| **PHỤ LỤC** | Phụ lục A (Danh mục API thật từ `routes/api.php`), Phụ lục B (Ma trận OCR TT24), Phụ lục C (Lộ trình Phương án A & P3) | 77 |

# DANH MỤC BẢNG BIỂU

| Ký hiệu bảng | Tên bảng biểu nội dung | Trang |
| :--- | :--- | :--- |
| **Bảng 1.1** | Đặc tính kỹ thuật và chu trình trao đổi tín hiệu sóng vô tuyến UHF EPC Gen 2 | 8 |
| **Bảng 1.2** | Kiến trúc phân lớp và chức năng các module trong mạng YOLOv8n ALPR | 13 |
| **Bảng 1.3** | So sánh các giao thức truyền thông trong kiến trúc IoT bến xe | 18 |
| **Bảng 1.4** | Bảng so sánh toàn diện 4 thế hệ công nghệ kiểm soát cổng bến xe | 25 |
| **Bảng 2.1** | Quy hoạch phân luồng và bố trí thiết bị hiện trường tại Cổng số 1 | 28 |
| **Bảng 2.2** | Ma trận phân quyền và phạm vi chức năng của các tác nhân hệ thống | 32 |
| **Bảng 2.3** | Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Vào (In-Gate) | 33 |
| **Bảng 2.4** | Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Ra (Out-Gate) | 34 |
| **Bảng 2.5** | Kiến trúc phần mềm phân tầng của hệ thống Bến xe Thông minh | 36 |
| **Bảng 2.6** | Cấu trúc thực thể và từ điển quan hệ cơ sở dữ liệu | 39 |
| **Bảng 2.7** | Các bước thực thi giải thuật khử trùng lặp sóng vô tuyến RFID | 42 |
| **Bảng 2.8** | Phân tích 3 giai đoạn trong chuỗi xử lý thị giác máy tính ALPR | 46 |
| **Bảng 2.9** | Bảng chuyển đổi trạng thái (FSM) của Động cơ Dung hợp Cảm biến Đa nguồn | 50 |
| **Bảng 2.10** | Các nhóm kiểm thử tự động chính của hệ thống (1.278 tests PASS: Backend 801, Mobile 151, AI 178, Edge 148) | 58 |
| **Bảng 3.1** | Thông số kỹ thuật môi trường phần cứng, thiết bị và phần mềm thử nghiệm | 61 |
| **Bảng 3.2** | Cơ cấu phân bổ tập dữ liệu ảnh biển số nền (514 ảnh) và dữ liệu thực địa cổng Bến xe Huế | 62 |
| **Bảng 3.3** | Dữ liệu vận tải thực tế thu thập từ Bến xe Huế tích hợp vào hệ sinh thái CSDL | 63 |
| **Bảng 3.4** | Quá trình hội tụ của mô hình nền YOLOv8n (`training_metrics.json`, 20 epochs — mốc tham khảo) | 64 |
| **Bảng 3.5** | Đánh giá mô hình production `best_hue_gate.onnx` trên holdout đêm độc lập (47 ảnh/17 xe) và E2E 3 clip thực địa | 65 |
| **Bảng 3.6** | Kết quả benchmark hiệu năng & chịu tải 2 làn song song F2 (10 phút @ 20 FPS, GPU/iGPU/CPU) và nghiệm thu RFID S130L | 66 |
| **Bảng 3.7** | Ma trận đối chứng chuyên sâu giữa 3 cấu hình công nghệ kiểm soát cổng bến xe | 67 |
| **Bảng 3.8** | Các nhóm kiểm thử tự động chính của Backend Laravel (801/801 passed, 6.980 assertions) | 68 |
| **Bảng 3.9** | Các nhóm kiểm thử tự động trên Mobile Flutter (151 tests), AI Service (178 tests) và Edge IoT (148 tests) | 69 |
| **Bảng 3.10** | Tổng hợp kết quả test-drive 04 luồng tác nghiệp thực tế trên điện thoại Xiaomi Redmi Note 12 / Note 12 Pro 5G | 70 |
| **Bảng 3.11** | Lộ trình triển khai Phương án A (Cổng chính số 01) và định hướng mở rộng P3 tại Bến xe Huế | 71 |
| **Bảng 3.12** | So sánh định lượng (ước tính) hiệu quả vận hành giữa phương pháp thủ công và Hệ thống Bến xe Thông minh | 72 |
| **Bảng 3.13** | Đối chiếu với định hướng của doanh nghiệp: đã chứng minh / có nền tảng – chưa nghiệm thu / hướng phát triển | 72 |

# DANH MỤC HÌNH VẼ & ĐỒ THỊ

| Ký hiệu hình | Tên sơ đồ / hình ảnh kỹ thuật minh họa |
| :--- | :--- |
| **Hình 1.1** | Sơ đồ nguyên lý giao tiếp sóng vô tuyến RFID UHF thụ động theo chuẩn EPC Gen 2 |
| **Hình 1.2** | Kiến trúc phân lớp và các module chức năng trong mô hình YOLOv8 ALPR |
| **Hình 1.3** | Chuỗi quy trình nhận dạng ký tự quang học FastPlateOCR (CCT-S v2 ONNX) kết hợp dự phòng LPRNet ONNX |
| **Hình 1.4** | Phân tích quy chuẩn biển số xe cơ giới Việt Nam theo Thông tư 24/2023/TT-BCA |
| **Hình 1.5** | Sơ đồ so sánh 4 thế hệ công nghệ kiểm soát cổng bến xe |
| **Hình 2.1** | Quy hoạch phân luồng giao thông và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe Huế |
| **Hình 2.2** | Sơ đồ Use Case tổng quát của Hệ thống Bến xe Thông minh và Quản trị Kiosk |
| **Hình 2.3** | Sơ đồ phân rã Use Case theo các vai trò ứng dụng di động (Admin, Staff Ops, Fleet VETC, Merchant Hub) |
| **Hình 2.4** | Sơ đồ hoạt động quy trình phương tiện qua Cổng Vào (Check-in Workflow) |
| **Hình 2.5** | Sơ đồ hoạt động quy trình phương tiện qua Cổng Ra (Check-out Workflow) |
| **Hình 2.6** | Sơ đồ hoạt động tác nghiệp hiện trường trên Mobile App (Ghi chỉ số điện/nước & Lập biên bản vi phạm Kiosk) |
| **Hình 2.7** | Kiến trúc phần mềm 4 tầng phân rã của Hệ thống Bến xe Thông minh |
| **Hình 2.8** | Sơ đồ tính toán quang học Camera và vùng phủ bức xạ Ăng-ten RFID UHF tại cổng |
| **Hình 2.9** | Sơ đồ thực thể liên kết (ERD) các bảng cốt lõi trong CSDL 44 bảng Hệ thống Bến xe Thông minh & Quản trị Kiosk |
| **Hình 2.10** | Biểu đồ lớp (Class Diagram) các Models và Services cốt lõi trong Laravel Backend |
| **Hình 2.11** | Sơ đồ thuật toán Cửa sổ trượt động khử đọc trùng RFID O(1) |
| **Hình 2.12** | Pipeline Thị giác máy tính 3 giai đoạn nhận dạng biển số (YOLOv8n ONNX + Glare/CLAHE + FastPlateOCR/LPRNet) |
| **Hình 2.13** | Mô hình Máy trạng thái hữu hạn Động cơ Dung hợp Cảm biến Đa nguồn (Multi-Sensor Fusion FSM) |
| **Hình 2.14** | Biểu đồ tuần tự (Sequence Diagram) luồng định danh phương tiện không dừng và dung hợp cảm biến đa nguồn |
| **Hình 2.15** | Thiết kế Giao diện Giám sát Cổng (Gate Monitor) và lớp phủ OSD minh họa kịch bản mô phỏng |
| **Hình 2.16** | Sơ đồ hoạt động thanh toán VietQR Napas 247 và đối soát Banking IPN Webhook (Idempotency & Pessimistic Locking) |
| **Hình 2.17** | Biểu đồ tuần tự (Sequence Diagram) sinh mã VietQR động và đối soát giao dịch ngân hàng tự động (IPN) |
| **Hình 3.1** | Sơ đồ kiến trúc triển khai Phương án A (All-in-One PC Bốt Cổng số 01) cập nhật 22/12/2026 |
| **Hình 3.2** | Biểu đồ hội tụ huấn luyện mô hình YOLOv8n qua 20 Epochs (mốc tham khảo tập nền 514 ảnh) |
| **Hình 3.3** | Đường cong Precision–Recall và Ma trận nhầm lẫn chuẩn hóa của mô hình YOLOv8n trên tập nền |
| **Hình 3.4** | Tổng hợp kết quả kiểm thử tự động hóa 4 phân hệ (1.278/1.278 PASS — nguồn `PROJECT_FACTS.md` 22/12/2026) |
| **Hình 3.5** | Ảnh chụp màn hình thực tế 04 phân hệ ứng dụng di động Flutter trên thiết bị Xiaomi Redmi Note 12 / Note 12 Pro 5G |
| **Hình 3.6** | Lộ trình triển khai Phương án A tại Cổng chính số 01 và định hướng mở rộng P3 tại Công ty CP Bến xe Huế |

# DANH MỤC CHỮ VIẾT TẮT

| Ký hiệu | Thuật ngữ tiếng Anh | Ý nghĩa tiếng Việt |
| :--- | :--- | :--- |
| **AI** | Artificial Intelligence | Trí tuệ nhân tạo |
| **ALPR** | Automatic License Plate Recognition | Nhận diện biển số xe tự động |
| **ANPR** | Automatic Number Plate Recognition | Nhận diện biển số tự động |
| **API** | Application Programming Interface | Giao diện lập trình ứng dụng |
| **APK** | Android Package Kit | Định dạng gói cài đặt ứng dụng Android |
| **B2B** | Business-to-Business | Mô hình giao dịch doanh nghiệp với doanh nghiệp |
| **BCA** | Ministry of Public Security | Bộ Công an |
| **BGTVT**| Ministry of Transport | Bộ Giao thông Vận tải |
| **CCTV**| Closed-Circuit Television | Hệ thống truyền hình quan sát an ninh |
| **CLAHE**| Contrast Limited Adaptive Histogram Equalization | Cân bằng sáng thích nghi giới hạn độ tương phản |
| **CNN** | Convolutional Neural Network | Mạng nơ-ron tích chập |
| **CPU** | Central Processing Unit | Bộ vi xử lý trung tâm |
| **CSDL**| Database | Cơ sở dữ liệu |
| **DIY** | Do-It-Yourself | Tự chế tạo / Tự lắp ráp thử nghiệm |
| **EMVCo**| Europay, Mastercard, Visa Standards | Chuẩn thanh toán điện tử quốc tế |
| **EPC** | Electronic Product Code | Mã sản phẩm điện tử trong thẻ chip RFID |
| **ERP** | Effective Radiated Power | Công suất phát xạ hiệu dụng (chuẩn quy định tần số VN) |
| **ETC** | Electronic Toll Collection | Hệ thống thu phí giao thông đường bộ tự động |
| **FCM** | Firebase Cloud Messaging | Dịch vụ gửi thông báo đẩy đa nền tảng |
| **GPU** | Graphics Processing Unit | Bộ vi xử lý đồ họa chuyên sâu |
| **HMAC** | Hash-based Message Authentication Code | Mã xác thực thông điệp dùng hàm băm mật mã |
| **IP** | Ingress Protection / Internet Protocol | Chuẩn kháng bụi nước / Giao thức mạng Internet |
| **IPN** | Instant Payment Notification | Thông báo biến động số dư thanh toán tức thời |
| **LAN** | Local Area Network | Mạng máy tính nội bộ |
| **mAP** | Mean Average Precision | Độ chính xác trung bình toàn diện trong thị giác máy tính |
| **MVC** | Model - View - Controller | Mô hình kiến trúc phần mềm ba tầng |
| **OCR** | Optical Character Recognition | Nhận dạng ký tự quang học |
| **OSD** | On-Screen Display | Lớp phủ hiển thị thông tin trực tiếp trên khung hình |
| **ONNX** | Open Neural Network Exchange | Định dạng chuẩn mở trao đổi và suy diễn mô hình học sâu |
| **RBAC** | Role-Based Access Control | Kiểm soát truy cập phân quyền dựa trên vai trò |
| **REST** | Representational State Transfer | Kiến trúc truyền thông dịch vụ web phi trạng thái |
| **RFID** | Radio Frequency Identification | Công nghệ nhận dạng phương tiện qua sóng vô tuyến |
| **ROI** | Region of Interest | Vùng ảnh chứa thông tin trọng tâm cần xử lý |
| **RTSP** | Real-Time Streaming Protocol | Giao thức truyền luồng video thời gian thực từ camera |
| **SDK** | Software Development Kit | Bộ công cụ phát triển phần mềm |
| **SSE** | Server-Sent Events | Giao thức đẩy sự kiện một chiều từ máy chủ qua HTTP |
| **TTL** | Time-To-Live | Thời gian sống hiệu lực của bản ghi bộ nhớ đệm / hàng đợi |
| **UHF** | Ultra High Frequency | Dải băng tần sóng vô tuyến siêu cao (860 - 960 MHz) |
| **UI/UX**| User Interface / User Experience | Giao diện người dùng / Trải nghiệm người dùng |
| **VETC** | Vehicle Electronic Toll Collection | Dịch vụ thu phí giao thông không dừng tại Việt Nam |
| **VKU** | Vietnam - Korea University of Information and Communication Technology | Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn |
| **YOLO** | You Only Look Once | Họ thuật toán học sâu nhận diện đối tượng thời gian thực |

# PHẦN MỞ ĐẦU

## 1. Lý do chọn đề tài (Tính cấp thiết)
Hệ thống vận tải hành khách liên tỉnh đóng vai trò huyết mạch trong mạng lưới hạ tầng giao thông đô thị và phát triển kinh tế vùng tại Việt Nam. Tại tỉnh Thừa Thiên Huế, Bến xe khách phía Nam (trực thuộc Công ty Cổ phần Bến xe Huế) là đầu mối giao thông cửa ngõ quan trọng kết nối miền Trung với hai đầu đất nước, tiếp nhận hàng trăm lượt xe khách giường nằm liên tỉnh và hàng ngàn lượt phương tiện mỗi ngày.

Tuy nhiên, mô hình vận hành và kiểm soát phương tiện tại cổng bến hiện nay vẫn còn mang tính thủ công:
* **Thời gian thông xe kéo dài**: Phương tiện phải dừng cơ học trước barie để nhân viên trực phát/thu vé giấy hoặc quẹt thẻ tầm ngắn, gây ra tình trạng ùn ứ kéo dài vào các khung giờ cao điểm xuất bến (05:00 – 08:00 sáng và 17:00 – 20:00 tối).
* **Rủi ro thất thoát doanh thu**: Việc tính cước lưu đỗ bến bãi, phạt lưu bến quá giờ quy định còn phụ thuộc vào việc đối soát vé giấy thủ công, dễ phát sinh tiêu cực và thất thoát dòng tiền của doanh nghiệp.
* **Hạn chế của giải pháp công nghệ đơn lẻ**: Sóng vô tuyến RFID tầm xa (UHF RFID) cho phép đọc nhanh nhưng có rủi ro tráo thẻ chip giữa các xe để trốn cước; ngược lại, hệ thống nhận diện biển số (ALPR) bằng camera đơn thuần dễ bị suy giảm độ chính xác khi phương tiện di chuyển trong điều kiện thời tiết mưa bão khắc nghiệt, sương mù hoặc biển số bị bụi bẩn, che khuất.

Do đó, việc nghiên cứu, thiết kế và xây dựng một **"Hệ thống Bến xe Thông minh kết hợp RFID và Thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế"** dựa trên cơ chế **Dung hợp đa cảm biến (Multi-Sensor Fusion)** và tích hợp hệ sinh thái thanh toán không dùng tiền mặt (VietQR, Thẻ ảo VETC) là một bài toán mang tính cấp thiết, có hàm lượng khoa học sâu sắc và giá trị ứng dụng thực tiễn cao cho địa phương.

## 2. Mục tiêu và nhiệm vụ nghiên cứu
* **Mục tiêu tổng quát**: Xây dựng một hệ thống thông tin bến xe thông minh toàn diện, tự động hóa quy trình nhận diện phương tiện không dừng tại cổng với thời gian thông xe ≤ 2.0 giây/xe, loại bỏ nguy cơ gian lận tráo thẻ, tự động hóa hạch toán dòng tiền và cung cấp ứng dụng di động cho các bên tham gia (Nhà xe, Nhân viên bến, Tiểu thương).
* **Nhiệm vụ cụ thể**:
  1. Khảo sát thực tế mặt bằng, luồng xe và quy trình kiểm soát tại Bến xe phía Nam TP. Huế.
  2. Thu thập và gán nhãn bộ dữ liệu biển số xe cơ giới Việt Nam (514 ảnh), huấn luyện mô hình học sâu YOLOv8n kết hợp OCR và cân bằng sáng CLAHE; **mục tiêu thiết kế mAP@0.5 ≥ 98%** — hiện mới đạt 93.50% trên holdout đêm 47 ảnh/17 xe (3-seed 87.80% ± 6.65), chưa tuyên bố đạt ngoài thực địa.
  3. Xây dựng giải thuật khử đọc trùng sóng vô tuyến (Sliding Window Dedup) và giải thuật dung hợp đa cảm biến (Sensor Fusion) phát hiện các hành vi tráo thẻ trong phạm vi cửa sổ dung hợp (kiểm chứng bằng kiểm thử phần mềm theo kịch bản; chưa nghiệm thu thực địa).
  4. Xây dựng hệ thống Backend API (Laravel) bảo vệ giao dịch ví điện tử VETC, hạn mức công nợ B2B và thanh toán VietQR động Napas 247.
  5. Xây dựng ứng dụng di động đa nền tảng Flutter 3.44 / Dart 3.12 phục vụ 4 vai trò tác nghiệp thực tế (`admin`, `staff`, `fleet`, `customer`) với điều hướng động theo năng lực quyền (`AuthCapabilities`) và mã hóa bản nháp offline AES-256-GCM.
  6. Thực nghiệm đo kiểm toàn diện trên video thực địa từ 02 camera Imou 3K, nghiệm thu trên bàn đầu đọc RFID Hopeland S130L, test-drive trên thiết bị di động thật và thống nhất với Ban Lãnh đạo Công ty CP Bến xe Huế phương án triển khai Phương án A (All-in-One tại Cổng chính số 01) kèm lộ trình mở rộng an toàn P3.

## 3. Đối tượng và phạm vi nghiên cứu
* **Đối tượng nghiên cứu**:
  - Giao thức nhận dạng sóng vô tuyến UHF EPC Gen 2 (dải tần `918,4 – 923 MHz`, `ERP ≤ 500 mW` theo Thông tư `08/2021/TT-BTTTT`).
  - Thuật toán thị giác máy tính nhận diện phương tiện và biển số thời gian thực YOLOv8n (suy diễn ONNX Runtime), FastPlateOCR (`cct-s-v2-global-model`) và LPRNet ONNX.
  - Cấu trúc biển số phương tiện cơ giới đường bộ Việt Nam theo Thông tư số `24/2023/TT-BCA`.
  - Chuẩn thanh toán mã QR liên ngân hàng Napas 247, xác thực API Sanctum và chữ ký thiết bị biên HMAC-SHA256.
* **Phạm vi nghiên cứu**:
  - Triển khai thí điểm theo **Phương án A (All-in-One)** tại **Cổng kiểm soát số 01** (01 cặp làn Vào và Ra) thuộc Bến xe khách phía Nam TP. Huế.
  - Đối tượng phục vụ: Xe khách liên tỉnh tuyến cố định, xe hợp đồng, xe vãng lai, xe trung chuyển và các hộ kinh doanh kiosk thương mại trong bến xe.

## 4. Phương pháp nghiên cứu
* **Phương pháp nghiên cứu lý thuyết**: Nghiên cứu lý thuyết truyền sóng điện từ UHF, kỹ thuật xử lý ảnh số, mạng nơ-ron tích chập (CNN), lý thuyết dung hợp cảm biến và an toàn giao dịch cơ sở dữ liệu.
* **Phương pháp thực nghiệm và phát triển hệ thống**:
  - Phát triển phần mềm theo mô hình Agile/Scrum kết hợp kiểm thử tự động đa tầng (`PHPUnit`, `flutter test`, `Python unittest`) và cơ chế đo số liệu tự động (`scripts/generate_report.ps1`).
  - Xây dựng tập dữ liệu biển số Việt Nam (514 ảnh nền + dữ liệu thực địa cổng Huế), huấn luyện tinh chỉnh mô hình trên PyTorch/Ultralytics và xuất ONNX Runtime.
  - Thực nghiệm trên video thực địa từ 02 camera Imou 3K, nghiệm thu trên bàn đầu đọc Hopeland S130L (`192.168.1.116:9090`) và chạy thử trên điện thoại Android vật lý.

## 5. Ý nghĩa khoa học và thực tiễn của đề tài
* **Ý nghĩa khoa học**: Đóng góp giải thuật dung hợp bất đối xứng độ trễ giữa sóng vô tuyến RFID và thị giác máy tính ALPR theo cửa sổ thời gian trượt ($\Delta t \le 5.0\text{ s}$); giải quyết bài toán chống đọc trùng RFID $\mathcal{O}(1)$, theo dõi đa khung hình bỏ phiếu theo độ nét và chuẩn hóa OCR biển số Việt Nam tối ưu trên ONNX Runtime không phụ thuộc GPU chuyên dụng đắt đỏ.
* **Ý nghĩa thực tiễn**: Cung cấp một nguyên mẫu phần mềm hoàn chỉnh (140.417 LOC thô, 1.278/1.278 test PASS trên 4 phân hệ) hướng tới triển khai theo Phương án A tại Công ty Cổ phần Bến xe Huế; là nền tảng để doanh nghiệp hiện đại hóa cơ sở hạ tầng, minh bạch tài chính và nhân rộng cho các bến xe khác trên địa bàn miền Trung. **Đồ án chưa bàn giao vận hành thương mại 24/7 và chưa nghiệm thu thực địa.**

## 6. Bố cục của Luận văn
Nội dung của Luận văn tốt nghiệp được cấu trúc thành 03 chương chính như sau:
* **Chương 1: Tổng quan và Cơ sở lý thuyết** — Trình bày bối cảnh nghiên cứu tại Bến xe Huế, cơ sở lý thuyết về công nghệ sóng vô tuyến UHF RFID (tuân thủ Thông tư `08/2021/TT-BTTTT`), thị giác máy tính ALPR (`YOLOv8n`, `CLAHE`, `FastPlateOCR`/`LPRNet` ONNX), kiến trúc truyền thông IoT (`HTTP REST` + `SSE` + đệm biên SQLite) và khảo sát các giải pháp liên quan.
* **Chương 2: Phân tích, Thiết kế và Triển khai Hệ thống** — Phân tích yêu cầu nghiệp vụ, sơ đồ use case 4 vai trò, kiến trúc 4 tầng, tổng quan CSDL 44 bảng (tập trung thiết kế 11 nhóm bảng lõi Smart Gate & Kiosk), giải thuật khử trùng thẻ RFID $\mathcal{O}(1)$, pipeline ALPR 3 giai đoạn kèm theo dõi đa khung hình, động cơ dung hợp cảm biến, biểu giá `ServiceFeeCalculator` + hợp đồng vận tải P2 + nạp ví `wallet_topup_orders` và phân hệ di động Flutter.
* **Chương 3: Thực nghiệm, Đánh giá Kết quả và Lộ trình Triển khai** — Trình bày môi trường thử nghiệm, tập dữ liệu nền 514 ảnh (`358/103/53`) + tập thực địa cổng Huế + 340 xe thực tế từ `benxehue.vn`, kết quả huấn luyện mô hình nền và đánh giá holdout đêm độc lập (`mAP@0.5 93.50%` trên 47 ảnh/17 xe), benchmark chịu tải 2 làn F2, nghiệm thu đầu đọc Hopeland S130L `6/6 ĐẠT`, tổng hợp 1.278 ca kiểm thử tự động (`PROJECT_FACTS.md` ngày `22/12/2026`), chạy thử ứng dụng trên Xiaomi Redmi Note 12 / Note 12 Pro 5G, lộ trình triển khai Phương án A tại Cổng số 01 và bảng đối chiếu định hướng doanh nghiệp (mục 3.7).

# CHƯƠNG 1: TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT
## (INTRODUCTION AND THEORETICAL BACKGROUND)

> **Ghi chú phạm vi bằng chứng (cập nhật 22/12/2026):** Đồ án là **nguyên mẫu nghiên cứu** đã kiểm thử phần mềm tự động trên 4 phân hệ (1.278/1.278 PASS), thực nghiệm video thực địa và nghiệm thu đầu đọc RFID trên bàn; **chưa lắp đặt cố định 24/7 lên trụ cổng và chưa nghiệm thu vận hành thương mại**. Các chỉ tiêu 99.9%/100%/≥98% trong chương là **mục tiêu thiết kế**, không phải kết quả đã nghiệm thu. Số đo AI hiện có: `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt mAP@0.5 **93.50%** / Recall **93.62%** trên holdout đêm 47 ảnh/17 xe; trung bình 3 seed **87.80% ± 6.65** (`docs/AI_SERVICE_EVAL.md`). Đối chiếu định hướng doanh nghiệp: xem mục 3.7.

### 1.1. BỐI CẢNH VÀ VẤN ĐỀ NGHIÊN CỨU TẠI BẾN XE HUẾ

#### 1.1.1. Thực trạng hạ tầng và luồng vận hành phương tiện tại Bến xe khách phía Nam TP. Huế
Công ty Cổ phần Bến xe Huế hiện đang quản lý và khai thác các bến xe trọng điểm trên địa bàn TP. Huế theo Quy chuẩn kỹ thuật quốc gia về Bến xe khách `QCVN 45:2012/BGTVT` [7] và Quy chế quản lý, vận hành nội bộ của doanh nghiệp [10]. Trong đó, Bến xe khách phía Nam (tọa lạc tại số 57 đường An Dương Vương và mở rộng tiếp giáp đường Hoàng Quốc Việt, phường An Đông, TP. Huế) là đầu mối giao thông huyết mạch. Bến tiếp nhận và điều độ hàng trăm lượt phương tiện vận tải hành khách liên tỉnh (các tuyến cố định đi Đà Nẵng, Quảng Trị, Hà Nội, TP. Hồ Chí Minh,... của các hãng xe lớn như Phương Trang - FUTA Bus Lines, Camel Travel, The Sinh Tourist), xe hợp đồng du lịch, xe buýt nội tỉnh và hàng ngàn lượt phương tiện cá nhân của hành khách mỗi ngày.

Theo số liệu khảo sát hiện trường, bến tiếp nhận trung bình từ 350 đến 500 lượt phương tiện xe khách xuất nhập bến mỗi ngày. Tuy nhiên, việc tổ chức kiểm soát phương tiện qua cổng tại bến xe vẫn chịu sự chi phối lớn từ các thao tác thủ công:
1. **Dừng xe cơ học tại cổng**: Mọi phương tiện khi vào hoặc ra khỏi bến đều phải dừng hẳn trước barie để nhân viên trực chốt phát/thu thẻ từ tầm ngắn (hoặc ghi vé giấy), đối chiếu lệnh điều động và ghi nhận biển số bằng mắt thường. Quá trình dừng xe, hạ kính và thao tác thủ công kéo dài từ 25 đến 40 giây cho mỗi lượt phương tiện.
2. **Ùn tắc cục bộ giờ cao điểm**: Vào các khung giờ xuất bến tập trung (sáng sớm từ 05:00 – 08:00 và chiều tối từ 17:00 – 20:00), lưu lượng xe khách cỡ lớn (giường nằm 40 – 45 chỗ) dồn ứ tại cổng số 1 gây tắc nghẽn luồng lưu thông nội bộ, ảnh hưởng trực tiếp đến an toàn giao thông trên trục đường An Dương Vương.
3. **Rủi ro thất thoát doanh thu**: Việc tính toán thời gian phương tiện lưu bến (để tính giá dịch vụ đậu đỗ, lưu đêm) phụ thuộc vào đối soát biên lai giấy, dễ xảy ra sai sót, tiêu cực hoặc bỏ sót các phương tiện lưu bến quá giờ quy định.
4. **Thiếu hụt dữ liệu điều hành thời gian thực**: Ban Điều hành không nắm bắt được chính xác tức thời số lượng xe hiện diện trong bãi đỗ, công suất bãi còn trống hay tình trạng các phương tiện có vi phạm nội quy bến bãi hay không.

#### 1.1.2. Hiện trạng hệ thống quản lý tập trung (`benxehue.cloud`) và các hạn chế cần nâng cấp
Trong quá trình khảo sát và phát triển nền tảng số cho Công ty Cổ phần Bến xe Huế, phân hệ phần mềm quản lý điều hành bến xe và cho thuê mặt bằng Kiosk (định danh tên miền thử nghiệm `benxehue.cloud` — hiện đang ở trạng thái bản chạy thử trên môi trường cục bộ / DNS Cloudflare, **chưa go-live Cloudflare Tunnel vận hành thực tế**) đã được xây dựng làm nền tảng tiền đề (baseline platform). Phân hệ cơ sở này giải quyết các bài toán nghiệp vụ hành chính:
* Quản lý danh mục mặt bằng, ki-ốt cho thuê và hợp đồng dịch vụ bến bãi.
* Theo dõi và lập biên bản vi phạm nội quy của các đơn vị vận tải.
* Tích hợp cổng thanh toán trực tuyến qua mã VietQR tĩnh/động cho các khoản phí mặt bằng định kỳ.
* Phân quyền người dùng và bảng điều khiển (Dashboard) quản trị doanh nghiệp.

Tuy nhiên, hệ thống cơ sở tồn tại **"khoảng trống công nghệ vật lý"** mang tính cốt lõi:
* Chưa có phân hệ kết nối tầng Internet vạn vật (IoT Layer) để thu thập dữ liệu vào/ra tự động tại cổng.
* Chưa có cơ chế định danh phương tiện không dừng theo thời gian thực (Real-time Non-stop Identification).
* Chưa có sự liên kết tự động giữa hành vi xe lăn bánh qua cổng với biến động số dư tài khoản của nhà xe (Fleet Wallet) và phí dịch vụ xe ra vào bến (đã gồm VAT).

Do đó, việc nghiên cứu bổ sung lớp công nghệ thông minh (kết hợp sóng vô tuyến RFID và Thị giác máy tính) vào nền tảng `benxehue.cloud` sẵn có là một giải pháp mang tính kế thừa, tối ưu hóa chi phí đầu tư và có tính ứng dụng thực tiễn cao nhất.

#### 1.1.3. Bài toán kiểm soát không dừng tại cổng và yêu cầu kỹ thuật
Để chuyển đổi từ cổng kiểm soát dừng truyền thống sang mô hình kiểm soát không dừng (Non-stop Gate Control), hệ thống phải đáp ứng đồng thời các tiêu chí kỹ thuật khắt khe:
* **Tốc độ thông xe (Throughput & Latency)**: Xe lưu thông qua cổng với vận tốc từ 10 - 20 km/h, thời gian từ lúc cảm biến nhận tín hiệu đến khi hoàn tất quyết định nâng cần barie không được vượt quá 1.5 - 2.0 giây.
* **Tính toàn vẹn và chống gian lận (Anti-fraud & Integrity)**: Ngăn chặn triệt để tình trạng tráo thẻ RFID giữa các xe, dùng biển số giả hoặc mượn danh nghĩa xe ưu đãi nội bộ để trốn phí bến bãi.
* **Khả năng thích ứng đa đối tượng (Heterogeneous Traffic)**: Xử lý đồng thời cả hai nhóm phương tiện:
  * *Xe đăng ký cố định (Fleet vehicles)*: Có gắn thẻ RFID định danh, liên kết ví điện tử trả trước, cho phép lưu thông tự động không dừng hoàn toàn.
* *Xe vãng lai (Guest vehicles)*: Không có thẻ RFID, bắt buộc định danh qua camera thị giác, tự động phát sinh phiên ra vào và hỗ trợ thanh toán không tiền mặt tức thời (VietQR Napas 247).

#### 1.1.4. Mục tiêu, nhiệm vụ và phạm vi nghiên cứu của đề tài
Căn cứ Đề cương chi tiết đã được Hội đồng Khoa Khoa học máy tính - Trường ĐH CNTT&TT Việt - Hàn và Ban Giám đốc Công ty Cổ phần Bến xe Huế phê duyệt, đề tài xác định rõ:
* **Mục tiêu tổng quát**: Thiết kế, xây dựng và thử nghiệm hệ thống nhận diện phương tiện không dừng thông minh kết hợp hai kênh độc lập là sóng vô tuyến UHF RFID và thị giác máy tính ALPR cho Bến xe Huế, tích hợp trực tiếp vào hệ sinh thái quản lý điều hành `benxehue.cloud`.
* **Mục tiêu cụ thể**:
  1. Phân tích luồng vận hành và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe phía Nam Huế.
  2. Xây dựng phân hệ thu nhận RFID với thuật toán lọc khử đọc trùng trong thời gian $\mathcal{O}(1)$.
  3. Xây dựng pipeline thị giác máy tính nhận dạng biển số (ALPR), phân loại loại xe và nhận diện màu sơn với độ chính xác trên 90%.
  4. Thiết kế động cơ dung hợp hai kênh (Multi-Sensor Fusion Engine) theo cửa sổ thời gian đồng bộ, phát hiện các hành vi tráo thẻ hoặc lệch biển số trong phạm vi cửa sổ dung hợp (kiểm chứng bằng kiểm thử phần mềm theo kịch bản; chưa nghiệm thu thực địa).
  5. Tự động hóa tính phí dịch vụ xe ra vào bến (đã gồm VAT), trừ ví Fleet Wallet và hỗ trợ thanh toán VietQR động cho xe vãng lai.
  6. Xây dựng giao diện giám sát thời gian thực (`gate-monitor`) có lớp phủ OSD trực quan.
* **Phạm vi nghiên cứu**:
  * *Địa điểm thực nghiệm*: Cổng kiểm soát số 01 (Làn vào Ingate và Làn ra Outgate) Bến xe khách phía Nam TP. Huế.
  * *Đối tượng nghiên cứu*: Chuẩn sóng vô tuyến UHF EPCglobal Class 1 Gen 2 (`918,4 – 923 MHz` theo Thông tư `08/2021/TT-BTTTT` [15]), luồng video CCTV RTSP **Imou 3K (`2880×1620 @ 20 FPS`)**, biển số xe cơ giới theo Thông tư `24/2023/TT-BCA` [8].
  * *Thời gian thực hiện*: Từ tháng 09/2026 đến tháng 12/2026.
  * *Phương án triển khai đã chốt*: Áp dụng **Phương án A (All-in-One trên PC bốt cổng)** triển khai trực tiếp tại **Cổng chính số 01 (01 cặp làn Vào/Ra)** của Bến xe khách phía Nam TP. Huế; thiết kế mở rộng đa bến/đa làn và cảm biến an toàn phần cứng được quy hoạch riêng trong pha thiết kế mục tiêu **P3** (`TARGET ONLY – NOT IMPLEMENTED`).
  * *Đối chiếu với định hướng của doanh nghiệp*: Bảng đối chiếu 3 mức độ (đã chứng minh trong đồ án / có nền tảng – chưa nghiệm thu / hướng phát triển theo thuyết minh) được trình bày tại **mục 3.7**. Thuyết minh doanh nghiệp (`06/PA-BXH`) [10] là hướng đi và tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt.

### 1.2. CƠ SỞ LÝ THUYẾT VỀ CÔNG NGHỆ RFID BĂNG TẦN SIÊU CAO (UHF RFID)

#### 1.2.1. Cấu trúc hệ thống RFID UHF thụ động và Tiêu chuẩn EPCglobal Class 1 Gen 2
Hệ thống nhận dạng bằng sóng vô tuyến băng tần siêu cao (Ultra High Frequency Radio Frequency Identification - UHF RFID) hoạt động trong dải tần 860 - 960 MHz. Một hệ thống hoàn chỉnh gồm 3 thành phần chính:
1. **Thẻ RFID thụ động (Passive Tag)**: Không chứa pin nguồn bên trong. Thẻ hoạt động dựa trên nguyên lý tán xạ ngược (Backscatter Modulation). Khi đi vào vùng từ trường của ăng-ten phát, cuộn ăng-ten của thẻ thu năng lượng sóng điện từ, kích hoạt vi mạch silicon (IC), sau đó biến điệu và phản xạ ngược lại tín hiệu chứa mã định danh duy nhất về đầu đọc.
2. **Đầu đọc RFID (RFID Interrogator/Reader)**: Thiết bị phát sóng mang liên tục (Continuous Wave - CW) để cấp năng lượng cho thẻ, đồng thời giải điều chế tín hiệu phản xạ yếu từ thẻ.
3. **Ăng-ten phân cực (Antenna)**: Đóng vai trò truyền dẫn sóng điện từ vào không gian và thu hồi sóng phản xạ.

![](docs/figures/fig_1_1_rfid_communication.png)

*Hình 1.1: Sơ đồ nguyên lý giao tiếp sóng vô tuyến RFID UHF thụ động theo chuẩn EPC Gen 2.*

| Thành phần | Đặc tính kỹ thuật | Vai trò trong chu trình truyền thông sóng vô tuyến |
| :--- | :--- | :--- |
| **Bộ xử lý RF & DSP (Hopeland S130L)** | Dải tần hợp quy `918,4 – 923 MHz` (Thông tư `08/2021/TT-BTTTT` [15]); khóa kênh `36 = 920,75 MHz`, **công suất phát dẫn vận hành `20 dBm`** để tuân thủ `ERP ≤ 500 mW` với ăng-ten `9 dBi` | Phát sóng mang liên tục (CW) và giải điều chế dữ liệu phản xạ qua giao tiếp TCP/IP `:9090` |
| **Ăng-ten phân cực tròn** | Độ lợi 9 dBi, Góc phủ sóng 65° ngang / 65° dọc | Truyền dẫn trường điện từ năng lượng cao đến vùng quét xe |
| **Kênh truyền sóng vô tuyến** | Không gian tự do (Khoảng cách nhận diện 3 - 8 mét) | Lan truyền sóng CW cấp nguồn và sóng tán xạ ngược chứa mã EPC |
| **Ăng-ten thẻ chip (Tag)** | Lưỡng cực (Dipole) gập, nhạy sóng thụ động | Thu nhận năng lượng cảm ứng điện từ để cấp nguồn cho chip bán dẫn |
| **Vi mạch Silicon (IC)** | Bộ nhớ EPC 96-bit, TID 64-bit, chuẩn ISO/IEC 18000-6C | Kích hoạt bộ nhớ, điều chế tán xạ ngược (Backscatter Modulation) |

*Bảng 1.1: Đặc tính kỹ thuật và chu trình trao đổi tín hiệu sóng vô tuyến UHF EPC Gen 2.*

Tiêu chuẩn quốc tế **EPCglobal Class 1 Gen 2 (ISO/IEC 18000-6C)** [1] quy định kiến trúc bộ nhớ thẻ thành 4 phân vùng độc lập:
* **Bank 00 (Reserved)**: Chứa mật khẩu truy cập (Access Password) và mật khẩu vô hiệu hóa (Kill Password), độ dài 32-bit mỗi vùng.
* **Bank 01 (EPC - Electronic Product Code)**: Vùng nhớ chứa mã định danh thương mại của đối tượng (độ dài thông dụng 96-bit hoặc 128-bit), đây là vùng nhớ được đầu đọc quét liên tục trong quá trình xe lưu thông.
* **Bank 10 (TID - Tag Identifier)**: Vùng nhớ do nhà sản xuất chip nạp sẵn tại nhà máy và bị khóa vĩnh viễn (Read-only), chứa mã nhận dạng vật lý của chip silicon, không thể làm giả hay ghi đè.
* **Bank 11 (User Memory)**: Vùng nhớ tự do dành cho nhà phát triển lưu trữ dữ liệu nghiệp vụ riêng (biển số xe, ngày hết hạn, mã doanh nghiệp vận tải).

#### 1.2.2. Dải băng tần vận hành theo Quy chuẩn Việt Nam
Tần số phát sóng RFID phải tuân thủ nghiêm ngặt quy định quản lý phổ tần số vô tuyến điện của từng quốc gia để tránh can nhiễu với mạng thông tin di động (GSM/LTE/5G) và thông tin quân sự.
Tại Việt Nam, Bộ Thông tin và Truyền thông ban hành **Thông tư số 08/2021/TT-BTTTT** [15] (hợp nhất từ Thông tư 46/2016/TT-BTTTT và Thông tư 18/2018/TT-BTTTT) quy định dải băng tần miễn cấp phép cho thiết bị nhận dạng vô tuyến RFID UHF là:
$$f_{\text{VN}} \in [918.4, 923.0] \text{ MHz}$$
với công suất phát xạ hiệu dụng tối đa (**ERP**) cho phép là **500 mW (`26,99 dBm ERP`)**. Khi ghép với ăng-ten phân cực tròn có độ lợi `9 dBi` (`≈ 6,85 dBd`), công suất phát dẫn (conducted power) cực đại được phép tại đầu đọc là **`20 dBm`** (`20 + 6,85 = 26,85 dBm ERP ≤ 26,99 dBm ERP`). Trong mã nguồn cầu nối `scripts/rfid_hardware_bridge.py`, lớp kiểm tra `RfProfile.validate()` chặn cứng mọi cấu hình vượt ngưỡng pháp lý này.

#### 1.2.3. Cường độ tín hiệu nhận được (RSSI) và Hiện tượng truyền sóng đa đường
Cường độ tín hiệu nhận được (Received Signal Strength Indicator - RSSI) là chỉ số đo lường công suất tín hiệu phản xạ ngược mà đầu đọc thu được từ thẻ, tính bằng đơn vị dBm [11].
Theo phương trình truyền sóng Friis mở rộng cho tán xạ ngược radar:

$$P_r = \frac{P_t \cdot G_t^2 \cdot G_{tag}^2 \cdot \lambda^4 \cdot \sigma}{(4\pi \cdot d)^4} \tag{1.1}$$

Bước sóng vô tuyến $\lambda$ được xác định theo vận tốc ánh sáng $c$:

$$\lambda = \frac{c}{f} \approx \frac{3 \times 10^8 \text{ m/s}}{920.7 \times 10^6 \text{ Hz}} \approx 0.326 \text{ m} \tag{1.2}$$

*Trong đó:*
* $P_r$: Công suất tín hiệu đầu đọc nhận được (W).
* $P_t$: Công suất phát của đầu đọc (W).
* $G_t$: Hệ số tăng ích của ăng-ten đầu đọc (dBi).
* $G_{tag}$: Hệ số tăng ích của ăng-ten trên thẻ RFID.
* $\lambda$: Bước sóng vô tuyến ($\approx 0.326\text{ m}$ tại tần số trung tâm $920.7\text{ MHz}$ của dải 918,4–923 MHz).
* $d$: Khoảng cách giữa ăng-ten đầu đọc và thẻ RFID (m).
* $\sigma$: Diện tích tán xạ radar hiệu dụng của thẻ (Radar Cross Section - RCS).

Trong bối cảnh thực tế tại cổng Bến xe Huế, tín hiệu RF chịu tác động nặng nề bởi **hiện tượng tán xạ đa đường (Multipath fading)**: sóng điện từ không chỉ truyền theo đường truyền thẳng (Line of Sight - LOS) mà còn phản xạ từ mặt đường nhựa bê tông, hàng rào sắt, và các vách tôn của nhà xe lân cận. Sự giao thoa sóng cùng pha hoặc ngược pha làm giá trị RSSI dao động thất thường (biến thiên từ -45 dBm đến -75 dBm). Do đó, RSSI chỉ được hệ thống sử dụng như một đại lượng tương đối để ước lượng khoảng cách gần/xa và xác định hướng chuyển động của phương tiện, chứ không dùng làm điều kiện tuyệt đối để xác định tọa độ không gian của xe.

#### 1.2.4. Thuật toán chống va chạm (Anti-collision Q-Algorithm)
Khi một đoàn xe hoặc nhiều phương tiện cùng tiến vào vùng phủ sóng của ăng-ten, hàng chục thẻ RFID có thể cùng phản hồi tín hiệu tán xạ ngược một lúc, gây ra hiện tượng xung đột/va chạm tín hiệu (Tag Collision).
Chuẩn EPCglobal Gen2 sử dụng **Thuật toán Slotted ALOHA thích ứng (Q-Algorithm)** [1], [18]:
1. Đầu đọc gửi lệnh `Query` chứa tham số nguyên $Q$ ($0 \le Q \le 15$).
2. Khung thời gian phản hồi được chia thành $2^Q$ khe thời gian (slots).
3. Mỗi thẻ trong vùng nhận diện tự chọn ngẫu nhiên một giá trị bộ đếm slot $S \in [0, 2^Q - 1]$.
4. Thẻ có $S = 0$ sẽ phản hồi chuỗi 16-bit ngẫu nhiên (`RN16`) ngay lập tức; các thẻ có $S > 0$ sẽ đợi và giảm dần $S$ sau mỗi lệnh `QueryRep` từ đầu đọc.
5. Nếu chỉ có 1 thẻ phản hồi trong slot: Giao tiếp thành công, đầu đọc gửi mã xác nhận `ACK` và đọc mã EPC.
6. Nếu xảy ra va chạm (nhiều thẻ cùng $S = 0$): Đầu đọc tăng tham số $Q$ ($Q \leftarrow \min(15, Q + c)$ với $c \approx 0.1 - 0.5$). Nếu có quá nhiều khe rỗng: Đầu đọc giảm $Q$ ($Q \leftarrow \max(0, Q - c)$).

Nhờ cơ chế Q-Algorithm thích nghi, hệ thống có khả năng đọc chính xác đồng thời lên tới 200 thẻ/giây mà không bị tắc nghẽn giao thức.

#### 1.2.5. Các yếu tố vật lý đặc thù và tốc độ chuyển động phương tiện
Quá trình khảo sát hiện trường tại Bến xe phía Nam Huế kết hợp lý thuyết trường điện từ UHF [11] xác định 4 rào cản vật lý trọng yếu cần xử lý:
1. **Ảnh hưởng của bề mặt kim loại (Metal Detuning Effect)**: Thân vỏ xe khách chủ yếu là khung thép và tôn tấm. Nếu dán thẻ RFID trực tiếp lên bề mặt kim loại mà không có lớp đệm điện môi, trở kháng của ăng-ten thẻ bị biến đổi làm lệch tần số cộng hưởng, triệt tiêu năng lượng cảm ứng khiến thẻ không thể kích hoạt. Giải pháp: Sử dụng loại thẻ dán kính chuyên dụng (Windshield RFID Tag dán mặt trong kính lái) hoặc thẻ chống kim loại (On-metal ABS Tag dán trước mặt calăng/đèn pha).
2. **Hấp thụ sóng do nước và độ ẩm (Moisture & Rain Absorption)**: Phân tử nước có hằng số điện môi cao ($\epsilon_r \approx 80$), hấp thụ mạnh năng lượng sóng vô tuyến ở tần số 900 MHz. Vào mùa mưa tại miền Trung, lớp màng nước mưa bao phủ kính xe làm suy hao tín hiệu từ 3 dB đến 6 dB, thu hẹp tầm đọc của ăng-ten từ 8m xuống còn 4.5 - 5.0m.
3. **Lựa chọn phân cực ăng-ten (Antenna Polarization)**: Ăng-ten phân cực tuyến tính (Linear Polarization) cho tầm đọc xa nhưng phụ thuộc góc dán của thẻ. Ngược lại, **ăng-ten phân cực tròn (Circular Polarization)** cho phép sóng điện từ quay tròn liên tục trong không gian, bảo đảm đọc ổn định bất kể thẻ dán nằm ngang hay nghiêng theo độ dốc của kính chắn gió ô tô ($30^\circ - 45^\circ$).
4. **Mối quan hệ giữa tốc độ phương tiện và thời gian lưu trong búp sóng (Dwell Time)**:
Khi xe di chuyển với vận tốc $v$ qua vùng phủ sóng có chiều dài $L_{zone}$, thời gian thẻ lưu lại trong búp sóng được tính theo công thức:

$$t_{dwell} = \frac{L_{zone}}{v} \tag{1.3}$$

Với tốc độ quét của đầu đọc công nghiệp là $R_{scan}$ (reads/giây), số lượng bản tin đọc lý thuyết phát sinh từ thẻ là:

$$N_{reads} = t_{dwell} \cdot R_{scan} = \frac{L_{zone}}{v} \cdot R_{scan} \tag{1.4}$$

*Ví dụ thực nghiệm*: Với vùng quét hiệu dụng $L_{zone} = 4.5\text{ m}$, phương tiện di chuyển qua cổng với tốc độ $v = 15\text{ km/h} \approx 4.17\text{ m/s}$, thời gian lưu trong búp sóng là $t_{dwell} \approx 1.08\text{ giây}$. Với đầu đọc quét ở tốc độ $R_{scan} = 40\text{ lần/giây}$, một lượt xe qua cổng sẽ tạo ra $N_{reads} \approx 43\text{ bản tin đọc}$. Số lượng bản tin này chứng minh sự dư thừa dữ liệu cực lớn, khẳng định tính bắt buộc của việc áp dụng thuật toán lọc khử đọc trùng tại tầng biên.

### 1.3. CƠ SỞ LÝ THUYẾT VỀ THỊ GIÁC MÁY TÍNH VÀ NHẬN DIỆN PHƯƠNG TIỆN (ALPR)

#### 1.3.1. Tổng quan bài toán ALPR/ANPR trong giao thông thông minh
Nhận dạng biển số xe tự động (Automatic License Plate Recognition - ALPR) là bài toán then chốt trong các hệ thống giao thông thông minh (ITS) [5]. Quy trình ALPR kinh điển gồm 3 pha liên hoàn:
Ảnh toàn cảnh CCTV $\rightarrow$ [Pha 1: Phát hiện Bounding Box biển số (ROI)] $\rightarrow$ [Pha 2: Tiền xử lý nắn phẳng & lọc nhiễu] $\rightarrow$ [Pha 3: Nhận dạng quang học OCR] $\rightarrow$ Chuỗi ký tự biển số chuẩn.

Trong bối cảnh bến xe khách ngoài trời, bài toán ALPR đối mặt với nhiều thách thức hơn so với bãi đỗ xe trong nhà: góc nghiêng camera lớn, xe di chuyển liên tục, bụi bẩn bám trên biển số xe khách đường dài, sự đan xen giữa biển số 1 dòng (dài) và 2 dòng (vuông), và biến thiên ánh sáng mạnh giữa ban ngày chói gắt và ban đêm đèn pha rọi ngược.

#### 1.3.2. Mạng nơ-ron tích chập và Kiến trúc mô hình YOLOv8
Mô hình phát hiện đối tượng YOLOv8 do Ultralytics phát triển năm 2023 [2], [3] được kế thừa và tối ưu hóa vượt bậc từ các thế hệ YOLO trước, mang lại sự cân bằng hoàn hảo giữa độ chính xác nhận dạng và tốc độ suy diễn trên CPU:
* **Backbone (Xương sống trích xuất đặc trưng)**: Sử dụng kiến trúc C2f (Cross-Stage Partial bottleneck with two convolutions) cải tiến, tăng cường các kết nối tắt (shortcut connections) giúp dòng gradient lan truyền sâu hơn, tối ưu khả năng biểu diễn đặc trưng biên cạnh, góc nét của tấm biển số.
* **Neck (Cổ mạng liên kết đa tỉ lệ)**: Sử dụng kiến trúc PAN-FPN (Path Aggregation Network - Feature Pyramid Network) kết hợp các tầng đặc trưng từ nông đến sâu, giúp phát hiện hiệu quả cả các biển số ở khoảng cách xa (kích thước nhỏ trên khung hình) lẫn khoảng cách gần.
* **Head (Đầu suy diễn Anchor-free)**: Khác biệt hoàn toàn với các phiên bản dùng khung neo (Anchor-based), YOLOv8 là mô hình **Anchor-free**, trực tiếp dự đoán tọa độ tâm đối tượng và khoảng cách đến 4 cạnh biên. Thiết kế này loại bỏ việc tinh chỉnh siêu tham số anchor box thủ công, tăng tốc độ tính toán NMS (Non-Maximum Suppression) và giảm đáng kể số lượng dự đoán dương tính giả.

![](docs/figures/fig_1_2_yolov8_architecture.png)

*Hình 1.2: Kiến trúc phân lớp và các module chức năng trong mô hình YOLOv8 ALPR.*

| Khối mạng | Lớp xử lý thành phần | Chức năng chi tiết trong nhận diện biển số |
| :--- | :--- | :--- |
| **Backbone (C2f Extractor)** | Conv 3x3 (Stride 2), Module C2f (Bottlenecks), SPPF | Trích xuất bản đồ đặc trưng đa tỷ lệ từ khung hình RTSP 3K (`2880×1620`) / 1080p |
| **Neck (PANet & FPN)** | Upsample 2x, Concat, Module C2f đa cấp độ | Dung hợp thông tin ngữ nghĩa sâu và chi tiết cục bộ đa phân giải |
| **Head (Decoupled)** | Nhánh Phân loại (Cls Head), Nhánh Định vị (Reg Head - DFL) | Tách biệt hoàn toàn việc dự đoán xác suất nhãn và tọa độ Bounding Box |
| **Output** | Danh sách Bounding Box `[x, y, w, h]`, Điểm tự tin `Confidence`, Lớp `Plate` | Vùng ROI chứa biển số được chuẩn hóa xuất ra cho bộ tiền xử lý |

*Bảng 1.2: Kiến trúc phân lớp và chức năng các module trong mạng YOLOv8n ALPR.*

Hàm mất mát tổng thể của mô hình YOLOv8 là sự kết hợp có trọng số của 3 hàm mất mát thành phần:

$$L_{total} = \lambda_{cls} \cdot L_{cls} + \lambda_{box} \cdot L_{CIoU} + \lambda_{dfl} \cdot L_{DFL} \tag{1.5}$$

Trong đó, hàm mất mát khoảng cách và tỷ lệ khung bao hoàn chỉnh (Complete IoU Loss - $L_{CIoU}$) được xác định bởi:

$$L_{CIoU} = 1 - \text{IoU} + \frac{\rho^2(b, b_{gt})}{c^2} + \alpha \cdot v \tag{1.6}$$

Hệ số đo lường sự nhất quán về tỷ lệ khung hình $v$ và trọng số cân bằng $\alpha$ được tính toán như sau:

$$v = \frac{4}{\pi^2} \left( \arctan\frac{w_{gt}}{h_{gt}} - \arctan\frac{w}{h} \right)^2 \tag{1.7}$$

$$\alpha = \frac{v}{(1 - \text{IoU}) + v} \tag{1.8}$$

*Giải thích các tham số:*
* $b, b_{gt}$: Tọa độ tâm của khung bao dự đoán và khung bao thực tế ground-truth.
* $\rho(b, b_{gt})$: Khoảng cách Euclid giữa hai tâm khung bao.
* $c$: Độ dài đường chéo của khung chữ nhật nhỏ nhất bao bọc cả hai khung bao.
* $w, h, w_{gt}, h_{gt}$: Chiều rộng và chiều cao của khung bao dự đoán và khung bao thực tế.

Hàm mất mát phân phối tiêu điểm phân giải cao (Distribution Focal Loss - $L_{DFL}$) hỗ trợ mô hình học phân phối xác suất quanh tọa độ biên:

$$L_{DFL}(S_i, S_{i+1}) = - \left( (y_{i+1} - y) \log(S_i) + (y - y_i) \log(S_{i+1}) \right) \tag{1.9}$$

#### 1.3.3. Các thuật toán tiền xử lý hình học, khử chói đèn pha và nâng cao chất lượng ảnh
Sau khi vùng bao biển số được mô hình YOLOv8 cắt ra (Crop ROI kèm mở rộng viền `padded_crop +6%` khi cần thử lại), ảnh thường bị nghiêng, thiếu sáng hoặc cháy lóa đèn pha ban đêm. Đề tài áp dụng chuỗi kỹ thuật xử lý ảnh số [6], [12] cài đặt trong `ai_service/ocr_engine.py`:
1. **Khử lóa đèn pha thích ứng (`reduce_headlight_glare`)**: Chuyển ảnh sang không gian màu HSV để đo tỷ lệ điểm ảnh cháy sáng ($V \ge 235$). Khi tỷ lệ lóa vượt ngưỡng $5\%$, áp dụng biến đổi Gamma động ($\gamma = 1.4$; nếu vượt $20\%$ tăng lên $\gamma = 1.8$ với nghịch đảo $1/\gamma$) kết hợp phép toán hình thái học Top-Hat và Black-Hat (kernel $3 \times 3$) nhằm nén vùng chói gắt và giữ lại viền ký tự dập nổi.
2. **Cân bằng biểu đồ độ xám thích nghi cục bộ (CLAHE)** [6]: Thực hiện trên kênh sáng $L$ của không gian màu LAB với lưới $8 \times 8$ và ngưỡng cắt **`clipLimit = 2.8`** (nhánh làm nét siêu phân giải dùng `clipLimit = 2.4` kết hợp Unsharp Masking), đi kèm nâng sáng gamma thích ứng ($0.65 / 0.80$) khi độ sáng trung bình $L < 65$.
3. **Lọc nhiễu Gaussian & Biến đổi phối cảnh (Perspective Transform)** [12]: Trong hàm `rectify_perspective`, ảnh được làm mịn bằng bộ lọc **Gaussian kernel $5 \times 5$**, tách biên tìm 4 góc đỉnh của đường bao đa giác biển số và áp dụng ma trận chuyển đổi đồng nhất $\mathbf{H}$ kích thước $3 \times 3$ để nắn phẳng (Dewarping) biển số về hình chữ nhật chính diện chuẩn góc $0^\circ$:

$$\begin{bmatrix} x' \\ y' \\ 1 \end{bmatrix} \sim \mathbf{H} \begin{bmatrix} x \\ y \\ 1 \end{bmatrix} = \begin{bmatrix} h_{11} & h_{12} & h_{13} \\ h_{21} & h_{22} & h_{23} \\ h_{31} & h_{32} & h_{33} \end{bmatrix} \begin{bmatrix} x \\ y \\ 1 \end{bmatrix} \tag{1.10}$$

4. **Tách dòng thích ứng theo biên Sobel-X cho biển 2 dòng**: Thay vì cắt cứng theo tỷ lệ cố định, hàm `split_two_line_plate` (khi tỷ lệ $w/h < 2.2$) tính đồ thị chiếu ngang năng lượng biên Sobel-X (`ksize = 3`) để tìm rãnh phân cách có cường độ biên nhỏ nhất trong khoảng `32% – 68%` chiều cao biển (có vùng chồng lấp `±2 px`), đảm bảo không cắt phạm vào nét chữ khi biển bị nghiêng.

#### 1.3.4. Công nghệ nhận dạng ký tự quang học (OCR) trên nền ONNX Runtime
Thay vì phụ thuộc vào các bộ OCR đa ngôn ngữ nặng nề yêu cầu PyTorch ở môi trường biên, đồ án sử dụng kiến trúc OCR đa tầng ưu tiên suy diễn nhẹ qua **ONNX Runtime** [4] trong `ai_service/ocr_engine.py`:
* **Backend chính (Production) — FastPlateOCR (`cct-s-v2-global-model`)** [20]: Mạng Compact Convolutional Transformer (`CCT-S v2`) chuyên biệt cho nhận dạng biển số xe, chạy trực tiếp qua **ONNX Runtime** (`fast-plate-ocr 1.1.0`) cùng runtime với YOLOv8 ONNX, không cần phân đoạn ký tự thủ công và đạt tốc độ suy diễn chỉ `~7 – 18 ms/biển` (profiling trung bình `20,3 – 22,7 ms/khung hình` trên luồng thực tế).
* **Backend dự phòng nội bộ — LPRNet ONNX (`lprnet_vn.onnx`)** [14]: Mạng nơ-ron tích chập siêu nhẹ gồm các khối `SmallBasicBlock` kết hợp giải mã **CTC (Connectionist Temporal Classification)** trên 32 lớp ký tự biển số Việt Nam (`ai_service/lprnet.py`, trọng số tự huấn luyện dung lượng `1,75 MB`).
* **So sánh với PP-OCR (PaddleOCR)** [19]: PP-OCR (DBNet + SVTR/CRNN + CTC) là kiến trúc OCR tổng quát mạnh cho tài liệu tự nhiên, tuy nhiên trong bài toán cổng bến xe thời gian thực, việc ghép thêm tầng phát hiện chữ DBNet làm tăng độ trễ và kích thước phụ thuộc. Do đó, nhánh `paddle` chỉ được giữ lại ở lớp giao diện dự phòng bậc 3 trong mã nguồn và **không cài đặt trong gói runtime biên (`requirements-lock.txt`)**. Tương tự, nhánh `easyocr` mặc định **tắt** (`ALPR_ENABLE_EASYOCR_FALLBACK=0`) nhằm loại bỏ lỗi đóng băng 11–14 giây do lazy-load PyTorch giữa ca trực (`F2-BUG-01`).

![](docs/figures/fig_1_3_ocr_pipeline.png)

*Hình 1.3: Chuỗi quy trình nhận dạng ký tự quang học FastPlateOCR (CCT-S v2 ONNX) kết hợp dự phòng LPRNet ONNX.*

Hàm mất mát CTC Loss sử dụng trong huấn luyện mô hình dự phòng LPRNet [14] tối đa hóa xác suất có điều kiện của chuỗi nhãn đích $l$ trên chuỗi đặc trưng $\mathbf{x}$:

$$L_{CTC} = - \ln P(l \mid \mathbf{x}) = - \ln \sum_{\pi \in \mathcal{B}^{-1}(l)} P(\pi \mid \mathbf{x}) \tag{1.11}$$

trong đó $\mathcal{B}$ là hàm ánh xạ loại bỏ các ký tự trống (blank tokens) và ký tự trùng lặp liên tiếp.

#### 1.3.5. Chuẩn hóa biển số xe cơ giới Việt Nam theo Thông tư 24/2023/TT-BCA
Từ ngày 15/08/2023, Bộ Công an ban hành **Thông tư 24/2023/TT-BCA** [8] quy định chi tiết về biển số định danh phương tiện:
* **Quy cách kích thước**:
  * *Biển số ngắn (biển vuông)*: Chiều cao 165 mm, chiều dài 330 mm. Bố cục thành 2 dòng: Dòng trên là mã địa phương (ví dụ `75B`) và sê-ri đăng ký; dòng dưới là dãy số thứ tự xe gồm 5 chữ số (ví dụ `012.34`).
  * *Biển số dài*: Chiều cao 110 mm, chiều dài 520 mm. Bố cục trên 1 hàng ngang duy nhất (ví dụ `75B-012.34`).
* **Quy cách màu sắc đại diện nghiệp vụ**:
  * *Biển vàng, chữ số đen*: Phương tiện hoạt động kinh doanh vận tải (xe khách FUTA, taxi, xe buýt liên tỉnh).
  * *Biển trắng, chữ số đen*: Phương tiện cá nhân, xe hợp đồng gia đình (xe vãng lai).
  * *Biển xanh, chữ số trắng*: Xe của các cơ quan quản lý nhà nước, lực lượng công quyền.

![](docs/figures/fig_1_4_license_plate_standards.png)

*Hình 1.4: Phân tích quy chuẩn biển số xe cơ giới Việt Nam theo Thông tư 24/2023/TT-BCA.*

#### 1.3.6. Cơ sở lý thuyết về Phân loại loại xe và Nhận diện màu sơn hỗ trợ đối chiếu
Để gia tăng độ tin cậy trong quá trình đối soát chéo, hệ thống bổ sung hai tác vụ phân tích phụ trợ tích hợp trực tiếp vào `alpr_pipeline.py`:
1. **Phân loại chủng loại phương tiện từ tầng phát hiện YOLOv8n (`detector.py`)**:
Tận dụng trực tiếp các lớp phương tiện tiền huấn luyện COCO từ `yolov8n.onnx` mà không cần thêm mạng phân loại rời: ánh xạ lớp `car (2) → car`, `truck (7) → truck`, và `bus (5) → bus_45` (kèm luật heuristic tỷ lệ khung bao $h/w > 1.1 \rightarrow \text{coach\_29}$). Kết quả `vehicle_type` được gửi kèm bản tin sự kiện về Backend để hỗ trợ trực ban đối soát chéo. *(Giới hạn hiện hành: phân tách chi tiết 16/29/45 chỗ mới dựa trên heuristic tỷ lệ hình học, chưa huấn luyện mạng phân loại dòng xe chuyên biệt.)*
2. **Nhận diện màu sơn thân xe và màu biển số trong không gian màu HSV (`color_classifier.py`, `plate_parser.py`)** [12]:
Không gian màu RGB truyền thống chịu sự phụ thuộc nặng nề vào cường độ chiếu sáng ngoài trời. Do đó, hệ thống chuyển đổi vùng thân xe (`y: 30%–80%`, `x: 15%–85%`) và vùng biển số sang không gian màu HSV (Hue - Saturation - Value), trong đó sắc độ màu ($H$) được tách biệt khỏi cường độ sáng ($V$):

$$V = \max(R, G, B) \tag{1.12}$$

$$S = \begin{cases} 0 & \text{nếu } V = 0 \\ \frac{V - \min(R,G,B)}{V} & \text{ngược lại} \end{cases}$$

Module `VehicleColorClassifier` phân định **9 màu cơ bản** cùng cơ chế nhận diện **phối 2 tông màu** (khi màu phụ chiếm $> 22\%$), còn `PlateParser.determine_plate_color()` phân biệt 4 màu biển `yellow / white / blue / red`.

### 1.4. KIẾN TRÚC THU NHẬN DỮ LIỆU THIẾT BỊ IOT VÀ XỬ LÝ SỰ KIỆN PHÂN TÁN

#### 1.4.1. So sánh các mô hình giao thức truyền thông công nghiệp (HTTP REST vs SSE vs WebSocket vs MQTT)
Việc lựa chọn giao thức truyền tải tín hiệu từ thiết bị cổng (Đầu đọc RFID, Camera AI) về máy chủ xử lý trung tâm và đẩy trạng thái lên màn hình giám sát quyết định trực tiếp đến độ trễ và tính ổn định của hệ thống.

| Tiêu chí kỹ thuật | HTTP/RESTful API | Server-Sent Events (SSE) | WebSocket (RFC 6455) | MQTT (v3.1.1 / v5.0) |
| :--- | :--- | :--- | :--- | :--- |
| **Mô hình kết nối** | Request - Response không trạng thái | Đẩy sự kiện 1 chiều Server → Client qua HTTP | Full-duplex 2 chiều liên tục | Publish - Subscribe qua Broker |
| **Giao thức nền tảng** | TCP / HTTP 1.1 / HTTP 2 | TCP / HTTP chuẩn (dễ đi qua Nginx/Cloudflare) | TCP (HTTP Upgrade) | TCP / TLS |
| **Độ trễ truyền tải** | Thấp trên mạng LAN (`10 – 50 ms`) | Thấp (`150 ms` chu kỳ vòng SSE) | Rất thấp (`5 – 20 ms`) | Rất thấp (`10 – 30 ms`) |
| **Độ phức tạp vận hành** | Rất thấp, dễ kiểm soát auth & retry | Thấp, tự động reconnect bằng `EventSource`, không cần daemon phụ | Cần daemon riêng (vd. Reverb/WS server) | Cần Broker riêng (Mosquitto/EMQX) |
| **Ứng dụng trong đồ án** | **API tiếp nhận sự kiện từ Edge AI & Đầu đọc RFID (ký HMAC-SHA256)** | **Đồng bộ màn hình giám sát `gate-monitor` (`/admin/gate-monitor/stream`, fallback polling `1000/1500 ms`)** | Không dùng (đã gỡ bỏ cấu hình Reverb để đơn giản hóa hạ tầng biên) | Lựa chọn mở rộng cho mạng cảm biến phân tán |

*Bảng 1.3: So sánh các giao thức truyền thông trong kiến trúc IoT bến xe.*

*Quyết định thiết kế*: Đề tài áp dụng mô hình **Kiến trúc Lai (HTTP REST + SSE + Edge SQLite Buffer)**:
* Cầu nối đầu đọc RFID (`rfid_hardware_bridge.py`) và dịch vụ AI (`alpr_pipeline.py`) gửi sự kiện nhận diện về Backend qua giao thức **HTTP POST RESTful kèm chữ ký HMAC-SHA256 (`X-Gate-Signature` + `X-Gate-Timestamp`, chống replay `±300s`)** trên mạng LAN nội bộ.
* Màn hình giám sát cổng (`gate-monitor`) dùng **Server-Sent Events (`EventSource`)** qua Nginx (`fastcgi_buffering off`, `gzip off`) và tự động chuyển sang **JSON Polling (`1000 ms` trên production / `1500 ms` trên dev CLI)** khi kết nối SSE bị gián đoạn — không sử dụng WebSocket hay Laravel Reverb.

#### 1.4.2. Kiến trúc tiếp nhận sự kiện và cơ chế đệm ngoại tuyến tại biên (Edge Buffering)
Hệ thống tách bạch rõ trách nhiệm giữa thiết bị biên và máy chủ nghiệp vụ thông qua các bản tin sự kiện chuẩn hóa:
* `POST /api/v1/rfid/event` và `POST /api/v1/rfid/heartbeat`: Mang mã EPC, `device_code`, `gate_type`, cường độ RSSI và mốc thời gian đọc từ đầu đọc Hopeland S130L.
* `POST /api/v1/camera/event` và `POST /api/v1/camera/lane-state`: Mang chuỗi biển số chuẩn hóa, `confidence`, `vehicle_type`, `plate_color`, `detected_color`, cờ `tailgating`, đường dẫn ảnh chụp `snapshot_path` và ảnh cắt biển `plate_crop_path`.
* **Xử lý đồng bộ tại Backend và đệm bất đồng bộ tại biên (Edge SQLite Queue)**:
  - Trên máy chủ Backend, `CameraGateController` và `RfidGateController` gọi trực tiếp `CameraEventProcessor` và `RfidEventProcessor` **đồng bộ ngay trong vòng đời HTTP request** để trả về quyết định mở barie tức thời trong cùng một lượt gọi (không qua Laravel Redis Queue cho luồng ingest cổng; `VehicleDetectedEvent` chỉ cập nhật khóa cache `gate_monitor_last_update` đánh thức luồng SSE, không dùng `ShouldQueue`/`ShouldBroadcast`).
  - Khả năng chịu lỗi khi mất mạng LAN hoặc máy chủ bận được đảm bảo bằng **hàng đợi ngoại tuyến SQLite đặt ngay tại máy tính biên**: `ai_service/data/offline_queue/edge_offline_alpr_<cam>.db` (WAL mode, đặt ngoài web root, tự flush mỗi `15s`, TTL `300s` quá hạn chuyển bảng `dead_letter` tránh mở barie muộn) và `gate_offline_cache.db` của cầu nối RFID (đồng bộ FIFO mỗi `30s` qua `/api/v1/gate/sync-offline-events`, whitelist snapshot TTL `24h` fail-closed). *(Lưu ý: `Laravel Queue Worker` chỉ phục vụ các tác vụ nền bất đồng bộ không chặn cổng như gửi email và thông báo đẩy FCM.)*

### 1.5. CÔNG NGHỆ NỀN TẢNG VÀ AN TOÀN THÔNG TIN

#### 1.5.1. Nền tảng Backend Laravel 13.20 và Kiến trúc Service-Repository
Backend đóng vai trò là "bộ não" điều phối toàn bộ nghiệp vụ bến xe. Đề tài lựa chọn framework **Laravel 13.20.0** (`^13.8`, chạy trên nền `PHP 8.5.8` tại môi trường đo thực tế, yêu cầu tối thiểu `PHP ^8.3`) kèm `Laravel Sanctum 4.3` [16]:
* *Kiến trúc phân tách Service Layer*: Toàn bộ logic nghiệp vụ phức tạp (tính phí `ServiceFeeCalculator`, hợp đồng vận tải `TransportContractService`, dung hợp cổng `CameraEventProcessor`/`RfidEventProcessor`, ví VETC `FleetWallet`, nạp ví `WalletTopupService`, điều khiển barie `GateBarrierService`) được tách khỏi Controller vào 34 lớp Service chuyên biệt, giúp mã nguồn dễ kiểm thử tự động và bảo trì.
* *Database Transaction, Distributed Lock & Pessimistic Locking*: Khi xử lý trừ tiền ví `FleetWallet` của nhà xe tại cổng ra, hệ thống kết hợp khóa phân tán `Cache::lock("wallet_tx_lock:{id}", 10)` và khóa dòng bi quan (`SELECT ... FOR UPDATE` trong `DB::transaction`), đồng thời kiểm tra idempotency trên cặp `(fleet_wallet_id, reference_code)` để ngăn tranh chấp dữ liệu (Race Condition) khi nhiều xe cùng nhà xe xuất bến đồng thời.

#### 1.5.2. Hệ quản trị cơ sở dữ liệu quan hệ MySQL 8.0 và Tối ưu chỉ mục B-Tree
Hệ quản trị CSDL chính thức là **MySQL 8.0 (`8.0.46`)** (chế độ SQLite fallback được tắt mặc định trên production để tránh lệch dữ liệu). Việc thiết lập hệ thống 99 migrations tạo **44 bảng chuẩn hóa** kèm các chỉ mục đơn và chỉ mục phức hợp B-Tree (như `idx_vehicles_plate_normalized`, `idx_events_gate_time (gate_type, event_time)`, `idx_session_times (entry_time, exit_time)`, và các ràng buộc `UNIQUE`/`CHECK`) đảm bảo truy vấn đối soát sự kiện cổng và sổ cái ví có độ phức tạp $\mathcal{O}(\log N)$.

#### 1.5.3. Dịch vụ Thị giác Máy tính Biên trên nền tảng Python & ONNX Runtime
Phân hệ thị giác máy tính (`ai_service/`) được đóng gói thành cụm tiến trình độc lập viết bằng **Python** (môi trường đo thực tế `Python 3.14.2`, khuyến nghị deploy biên `Python 3.12.16`), sử dụng **OpenCV**, **ONNX Runtime (`onnxruntime-directml 1.24.4`)** [4] và **FastPlateOCR (`1.1.0`)** [20] — **không phụ thuộc `FastAPI` hay `PyTorch` ở tầng thực thi biên**:
* `stream_server.py` sử dụng thư viện chuẩn **`http.server.ThreadingHTTPServer`** lắng nghe cục bộ tại `127.0.0.1:8554`, cung cấp luồng live MJPEG kèm lớp phủ AI (`/stream/<code>`), ảnh chụp tức thời (`/snapshot/<code>`), kiểm tra sức khỏe (`/health`) và API cập nhật overlay (`POST /overlay/<code>`).
* `stream_reader.py` áp dụng mô hình đa luồng Producer–Consumer (`buffersize = 1`, RTSP over TCP) đọc liên tục khung hình từ camera Imou 3K nhằm triệt tiêu độ trễ đệm (Zero Frame Buffer Lag); `alpr_pipeline.py` thực thi chuỗi suy diễn `yolov8n.onnx` + `best_hue_gate.onnx` + `FastPlateOCR` qua `CUDAExecutionProvider` / `DmlExecutionProvider` / `CPUExecutionProvider` (riêng bước huấn luyện mô hình offline dùng `PyTorch 2.14.1` và `Ultralytics 8.4.191`).

#### 1.5.4. Cổng thanh toán tự động VietQR Napas 247
Đối với phương tiện trả phí chuyển khoản tại cổng ra và nghiệp vụ nạp ví VETC, hệ thống tích hợp chuẩn **VietQR EMVCo** của Công ty Cổ phần Thanh toán Quốc gia Việt Nam (NAPAS) [13] với kiểm tra toàn vẹn `CRC-16/CCITT-FALSE` (`VietQrGenerator`):
* Cấu hình ngân hàng thụ hưởng động qua biến môi trường `BANK_*` trong `config/bank.php` (mặc định liên kết **Vietcombank — VCB**, mã BIN `970436`, STK `9911167799`, chủ tài khoản `CONG TY CO PHAN BEN XE HUE`), không khóa cứng duy nhất một ngân hàng.
* **Cú pháp giao dịch chuẩn hóa**:
  - Thanh toán lượt xe ra bến: **`BXH <BIEN_SO> S<SESSION_ID>`** (ví dụ `BXH 75B01234 S298`).
  - Nạp tiền ví VETC theo đơn (chuẩn mới): **`NAP TOPUP_<ULID>`** gắn với bảng `wallet_topup_orders` (TTL `300s`), bên cạnh nhánh tương thích ngược `NAP <MA_VI|BIEN_SO>` khớp chính xác.
* Webhook tiếp nhận biến động số dư (`POST /api/v1/payment/webhook` và alias `/api/v1/webhook/banking-ipn`) lưu bền bản tin vào bảng `bank_ipn_events` (khóa `external_transaction_id` duy nhất toàn cục) trước khi cộng tiền hoặc gạch nợ; mọi ca chuyển thừa/thu trùng được ghi vào `gate_payment_exceptions` để kế toán xử lý tay thay vì tự hoàn hay mở barie lần hai.

#### 1.5.5. An toàn thông tin và Tuân thủ bảo vệ dữ liệu cá nhân
Hệ thống áp dụng các biện pháp bảo vệ nhiều lớp bám sát **Nghị định số 13/2023/NĐ-CP** [9] về Bảo vệ dữ liệu cá nhân:
* **Xác thực thiết bị cổng (`VerifyGateDevice`)**: Sử dụng cơ chế **HMAC-SHA256** qua cặp header `X-Gate-Signature` (ký trên `"<timestamp>.<raw_body>"` bằng khóa riêng theo thiết bị `GATE_DEVICE_KEYS_JSON` hoặc `GATE_DEVICE_API_KEY`) kết hợp `X-Gate-Timestamp` chống phát lại trong cửa sổ **`±300 giây`** (fail-closed trả `401` khi thiếu khóa; hỗ trợ nhánh phụ static API key so bằng `hash_equals`).
* **Bảo mật truyền tải & trạng thái hiện hành**: Bản Mobile Release bắt buộc **HTTPS**, giới hạn host theo allowlist (`API_ALLOWED_HOSTS`) và hỗ trợ **TLS Certificate Pinning SHA-256**; trên mạng LAN cổng thử nghiệm hiện chạy HTTP `:8000` (TLS 1.3 sẽ bật tại lớp biên Cloudflare Tunnel / Nginx khi go-live chính thức).
* **Bảo vệ dữ liệu cá nhân & dữ liệu hiện trường**: Gỡ bỏ tra cứu VETC công khai không mật khẩu (mọi truy vấn `/api/v1/public/vetc/*` đều yêu cầu `auth:sanctum` và che mờ SĐT); bản nháp offline và ảnh chụp trên ứng dụng Mobile được mã hóa **AES-256-GCM** (`BXHENC1`) với khóa lưu trong Android Keystore/iOS Keychain và tắt sao lưu đám mây (`allowBackup="false"`).

### 1.6. KHẢO SÁT CÁC CÔNG TRÌNH LIÊN QUAN VÀ KHOẢNG TRỐNG NGHIÊN CỨU (RESEARCH GAP)

#### 1.6.1. Khảo sát các giải pháp thu phí không dừng ETC trên cao tốc (VETC, ePass)
Hệ thống thu phí tự động không dừng (Electronic Toll Collection - ETC) đang triển khai trên toàn bộ hệ thống quốc lộ và đường cao tốc tại Việt Nam (do VETC và VDTC/ePass vận hành) sử dụng công nghệ RFID UHF thụ động tiêu chuẩn ISO/IEC 18000-6C kết hợp ăng-ten phân cực tròn công suất cao.
* *Ưu điểm*: Tốc độ quét cực nhanh, xe có thể đi qua trạm thu phí với vận tốc 40 - 60 km/h, tỷ lệ đọc thành công đạt xấp xỉ 99%.
* *Rào cản khi áp dụng vào Bến xe đô thị*:
  * Hạ tầng ETC cao tốc đòi hỏi chi phí đầu tư thiết bị rất lớn (hàng tỷ đồng cho mỗi làn trạm bao gồm giá long môn, dàn ăng-ten mảng pha đa hướng, camera phân loại làn chuyên dụng).
  * Chỉ phục vụ được phương tiện đã đăng ký tài khoản giao thông liên ngân hàng; không hỗ trợ xử lý linh hoạt các tình huống nghiệp vụ đặc thù của bến xe như: phân loại 15 nhóm giá dịch vụ xe ra vào bến, đối soát hợp đồng vận tải định kỳ theo kỳ thanh toán, vé tháng xe trung chuyển, hay phát hiện gian lận tráo thẻ nội bộ bến xe.

#### 1.6.2. Khảo sát các hệ thống bãi xe thông minh thuần thị giác máy tính (LPR-only Smart Parking)
Hiện nay, phần lớn các bãi giữ xe thương mại tại các trung tâm thương mại và tòa nhà văn phòng tại Việt Nam (như giải pháp của Vincom, SPM, Futech) chủ yếu dựa vào camera nhận dạng biển số (LPR-only) [5]:
* *Ưu điểm*: Chi phí đầu tư phần cứng thấp (chỉ cần camera IP thông dụng), không cần phát hành thẻ vật lý dán lên phương tiện.
* *Nhược điểm trí mạng trong bến xe khách*:
  * Phụ thuộc hoàn toàn vào điều kiện thời tiết và quang học: Khi trời mưa lớn, bùn đất bám kín biển số xe khách chạy đường dài, hoặc biển số bị lóa do đèn pha xe đối diện vào ban đêm, độ chính xác nhận dạng giảm mạnh xuống dưới 85%, gây nghẽn cổng nghiêm trọng.
  * Hiện tượng làm giả biển số hoặc dùng biển số xe khác gắn vào xe mình (gian lận vé) mà camera không thể phát hiện nếu chỉ so khớp chuỗi ký tự.

#### 1.6.3. Bảng so sánh tổng hợp các giải pháp hiện nay

![](docs/figures/fig_1_5_comparison_approaches.png)

*Hình 1.5: Sơ đồ so sánh 4 thế hệ công nghệ kiểm soát cổng bến xe.*

| Tiêu chí so sánh | Phương pháp 1: Thủ công truyền thống | Phương pháp 2: ETC Cao tốc (Chỉ dùng RFID) | Phương pháp 3: Thuần Camera (LPR-Only) | Phương pháp 4: Đề tài đề xuất (Dung hợp RFID + AI) |
| :--- | :--- | :--- | :--- | :--- |
| **Cơ chế nhận diện** | Nhân viên bấm vé / Thẻ từ tầm ngắn | Sóng vô tuyến UHF RFID tầm xa | Camera IP + Thuật toán OCR quang học | **Kết hợp sóng vô tuyến UHF RFID + Camera AI YOLOv8** |
| **Thời gian thông xe** | 25 - 40 giây / phương tiện | < 1.0 giây / phương tiện | 3 - 5 giây / phương tiện | **≤ 1.5 - 2.0 giây / phương tiện** |
| **Tỷ lệ nhận diện đúng** | Phụ thuộc con người (80 - 90%) | Rất cao (98 - 99%) | Trung bình (85 - 92%, giảm khi mưa) | **Chỉ tiêu thiết kế ≥98%; hiện mới đo trên holdout đêm 93.50% mAP@0.5 (47 ảnh/17 xe) — chưa đạt tiêu chí ngoài thực địa** |
| **Chống gian lận tráo thẻ**| Thấp, dễ thông đồng tiêu cực | Không có (Nếu xe A lấy thẻ xe B) | Kém (Dễ bị qua mặt bởi biển giả) | **Cao: cơ chế đối chiếu chéo thẻ ↔ biển số phát hiện `mismatch` và giữ barie (kiểm chứng bằng test phần mềm; chưa đo tỷ lệ thực địa)** |
| **Khả năng phục vụ xe vãng lai**| Ghi vé thủ công | Không phục vụ được | Tốt | **Tự động hóa hoàn toàn (Cấp vé điện tử VietQR)** |
| **Thích ứng thời tiết xấu**| Chịu ảnh hưởng gián tiếp | Rất tốt (Sóng vô tuyến xuyên mưa) | Kém (Ảnh bị nhòe/mờ/lóa đèn) | **Tốt (Cơ chế suy giảm linh hoạt Graceful Degradation)** |
| **Chi phí đầu tư triển khai**| Rất thấp ban đầu, tốn nhân sự | Cực kỳ tốn kém (Hàng tỷ đồng) | Thấp đến trung bình | **Hợp lý, tối ưu hóa cho doanh nghiệp bến xe** |

*Bảng 1.4: Bảng so sánh toàn diện 4 thế hệ công nghệ kiểm soát cổng bến xe.*

#### 1.6.4. Khoảng trống công nghệ (Research Gap) và Hướng giải quyết của Đề tài
Qua khảo sát toàn diện các công trình nghiên cứu và sản phẩm thương mại hiện nay, tác giả xác định được **3 khoảng trống công nghệ then chốt**:
1. **Thiếu hụt cơ chế đối soát chéo vật lý - quang học trong bến xe đô thị**: Chưa có hệ thống thương mại nào tại các bến xe Việt Nam kết hợp đồng thời kênh sóng RF (thẻ dán trên kính) và kênh thị giác AI (biển số thực tế dập nổi trước xe) để tạo thành vòng kiểm soát gian lận kép.
2. **Sự đứt gãy giữa định danh phần cứng và hạch toán tài chính doanh nghiệp**: Các giải pháp phần cứng barrier hiện nay hoạt động độc lập, không tích hợp sâu vào hệ sinh thái quản lý tài khoản trả trước của các hãng xe vận tải (Fleet Wallet) và tự động tính toán thời gian đỗ xe thực tế để sinh mã VietQR.
3. **Thiếu hụt giải thuật dung hợp chịu lỗi linh hoạt (Fault-tolerant Soft Fusion)**: Hầu hết các hệ thống kết hợp đều dùng phép logic cứng `AND` (bắt buộc có cả thẻ lẫn biển số) hoặc `OR` đơn giản, dẫn đến việc barie bị kẹt khi xe khách bị bùn che mất 1 ký tự biển số dù thẻ RFID đã được xác thực hợp lệ.

**Giải pháp đề xuất của Đề tài**:
Đề tài xây dựng một **Động cơ Dung hợp Đa cảm biến (Multi-Sensor Fusion Engine)** với cơ chế suy giảm linh hoạt (Graceful Degradation):
* Khi cả 2 kênh đều hợp lệ và trùng khớp với hồ sơ đăng ký trong cơ sở dữ liệu: Hệ thống kích hoạt trạng thái `VERIFIED`, tự động mở barie (khi xe đủ điều kiện phí/hợp đồng) và trừ ví điện tử; độ trễ mục tiêu ≤ 1.5 giây (kiểm chứng bằng kiểm thử phần mềm, chưa nghiệm thu thực địa).
* Khi phát hiện thẻ RFID đăng ký cho xe A nhưng camera lại ghi nhận biển số xe B: Hệ thống lập tức kích hoạt trạng thái cảnh báo đỏ `MISMATCH`, **không cấp lệnh mở barie (`HOLD_SECURITY_ALERT`)**, chụp ảnh bằng chứng, không sinh VietQR tự động và báo động nhân viên trực ban đối chiếu tay.
* Khi xe tiến vào cổng không có thẻ RFID (`CAMERA_ONLY`): Xe đã đăng ký hoạt động trong hệ thống (`is_active = true`) được mở barie vào tự động (`APPROVE_ENTER`); **xe vãng lai chưa đăng ký giữ trạng thái chờ trực ban duyệt (`GUEST_ENTRY_PENDING_APPROVAL`)** và tại cổng ra thanh toán qua VietQR động hoặc tiền mặt.
* Khi xe có thẻ hợp lệ nhưng biển số bị bùn đất che khuất: Hệ thống kích hoạt chế độ suy giảm linh hoạt `RFID_ONLY`, đối chiếu hồ sơ và xử lý dự phòng kèm cảnh báo kiểm tra biển số.

#### 1.6.5. Tóm tắt Chương 1
Chương 1 đã thiết lập bức tranh tổng quan và nền tảng lý thuyết học thuật vững chắc cho toàn bộ đề tài:
1. Đã phân tích thực trạng bến bãi, luồng giao thông tại Bến xe khách phía Nam TP. Huế [7], [10], xác định rõ điểm nghẽn thủ công và khoảng trống công nghệ vật lý cần bổ sung cho nền tảng `benxehue.cloud`.
2. Đã trình bày nguyên lý sóng vô tuyến UHF EPC Gen 2 [1], [11], quy chuẩn tần số Việt Nam Thông tư `08/2021/TT-BTTTT` (`918,4–923 MHz`, `ERP ≤ 500 mW`, `20 dBm` với ăng-ten `9 dBi`) [15], phương trình lan truyền sóng radar, hiện tượng đa đường, thuật toán chống va chạm Q-Algorithm [18] và thời gian lưu thẻ.
3. Đã làm rõ lý thuyết thị giác máy tính [5], cấu trúc mạng học sâu YOLOv8n Anchor-free [2], [3], các hàm mất mát CIoU và DFL, chuỗi tiền xử lý khử lóa đèn pha + CLAHE `2.8` [6] + biến đổi phối cảnh [12] + tách 2 dòng Sobel-X, tầng OCR nhẹ chạy **ONNX Runtime** [4] với **FastPlateOCR (`CCT-S v2`)** [20] và dự phòng **LPRNet** [14] (so sánh với PP-OCR [19]), quy chuẩn biển số Việt Nam Thông tư `24/2023/TT-BCA` [8] và phân loại màu sơn HSV.
4. Đã so sánh giao thức truyền thông IoT (`HTTP REST` + `SSE` + đệm biên SQLite), trình bày kiến trúc Laravel 13.20 [16], MySQL 8.0, VietQR Napas 247 [13], chữ ký thiết bị HMAC-SHA256 và tuân thủ Nghị định `13/2023/NĐ-CP` [9].
5. Đã khảo sát các công trình liên quan, xác định 3 khoảng trống công nghệ cốt lõi và đề xuất giải pháp dung hợp cảm biến mềm linh hoạt.

Toàn bộ các phân tích, thiết kế chi tiết kiến trúc, cơ sở dữ liệu và thuật toán của giải pháp đề xuất sẽ được trình bày cụ thể trong **Chương 2**.

# CHƯƠNG 2: PHÂN TÍCH, THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG
## (SYSTEM ANALYSIS, DESIGN AND IMPLEMENTATION)

> **Ghi chú phạm vi bằng chứng (cập nhật 22/12/2026):** Chương này mô tả thiết kế và kiểm chứng phần mềm của **nguyên mẫu nghiên cứu**; chưa lắp đặt cố định 24/7 và chưa nghiệm thu vận hành thương mại. Các chỉ tiêu 99.9%/100%/≥98.5% là **mục tiêu thiết kế**, không phải kết quả đã đạt. Số liệu kiểm thử chốt baseline: **tổng 1.278/1.278 PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** — nguồn `docs/reports/PROJECT_FACTS.md`, đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0). Đối chiếu định hướng doanh nghiệp: mục 3.7.

### 2.1. KHẢO SÁT HIỆN TRẠNG VÀ PHÂN TÍCH NGHIỆP VỤ TẠI BẾN XE HUẾ

#### 2.1.1. Sơ đồ mặt bằng luồng giao thông Bến xe phía Nam TP. Huế
Bến xe khách phía Nam TP. Huế (trực thuộc Công ty Cổ phần Bến xe Huế) có tổng diện tích mặt bằng gần 20.000 m², bao gồm các phân khu chức năng:
1. **Cổng số 1 (Cổng chính đối ngoại - Mặt tiền Đường An Dương Vương)**: Tiếp nhận toàn bộ lưu lượng phương tiện ra/vào bến. Cổng được phân làn vật lý thành 02 làn riêng biệt:
   * *Làn vào (In-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 camera IP **Imou 3K (`2880×1620`, 20 FPS, `192.168.1.12:554`)**, 01 đầu đọc RFID UHF **Hopeland S130L** (`192.168.1.116:9090`, ăng-ten phân cực tròn `9 dBi`) và cần barie hiện hữu.
   * *Làn ra (Out-Gate Lane)*: Chiều rộng 3.8 m, trang bị 01 camera IP **Imou 3K (`2880×1620`, 20 FPS, `192.168.1.13:554`)**, đầu đọc RFID làn ra dự kiến (`RFID_OUT_01`), cần barie đấu qua mạch **USB Relay CH340 LCUS-2 (`COM13`)** và màn hình trực ban hiển thị mã thanh toán VietQR động kèm thông tin phí dịch vụ xe ra vào bến (đã gồm VAT).
2. **Khu vực sân chờ xuất bến và bãi đỗ lưu xe**: Bao gồm **99 ô đỗ xe** hiển thị trên Sitemap Panzoom (`PARK-*` 01–52, `DRIVER-*` 53–69, `WAIT-*` 70–93, 94–99 bổ sung theo lịch Excel) phân chia cho xe khách giường nằm liên tỉnh (Phương Trang - FUTA Bus Lines, Camel Travel...), xe hợp đồng 16 - 29 chỗ, xe taxi và khu vực dịch vụ thương mại Kiosk.
3. **Bốt trực Cổng số 1 (Trạm All-in-One — Phương án A)**: Đặt máy tính điều hành trung tâm (All-in-One PC chạy Nginx/PHP-FPM/MySQL 8.0 + dịch vụ AI ONNX + cầu nối RFID + HTTP Relay Server `:8787` quản lý qua **8 NSSM Windows Services**), kết nối mạng LAN nội bộ `192.168.1.x`.

![](docs/figures/fig_2_1_traffic_layout.png)

*Hình 2.1: Quy hoạch phân luồng giao thông và bố trí thiết bị hiện trường tại Cổng số 1 Bến xe Huế.*

| Khu vực kiểm soát | Hướng di chuyển | Trang thiết bị bố trí hiện trường | Mục đích vận hành |
| :--- | :--- | :--- | :--- |
| **Làn vào (In-Gate)** | Đường An Dương Vương → Vào bãi đỗ | 01 Camera **Imou 3K** (`.12:554`) + 01 Đầu đọc **Hopeland S130L** (`.116:9090`, ăng-ten `9 dBi`) + Barie hiện hữu | Quét biển số, đọc thẻ RFID EPC 96-bit + RSSI, so khớp dung hợp và tạo phiên ra vào tự động |
| **Làn ra (Out-Gate)** | Bãi đỗ xe → Đường An Dương Vương | 01 Camera **Imou 3K** (`.13:554`) + Đầu đọc RFID làn ra (kế hoạch `.191`) + Barie đấu **LCUS-2 (`COM13`)** | Đối soát phiên vào, tính phí `ServiceFeeCalculator` / hợp đồng P2, trừ ví VETC hoặc sinh VietQR động |
| **Trạm Bốt Cổng (Phương án A)** | Trung tâm giữa 2 làn | 01 PC All-in-One (Windows + 8 NSSM Services) + Mạch **USB Relay CH340 LCUS-2** (`COM13`, `CH1/CH2`) | Chạy đồng thời Laravel/MySQL, AI ONNX `:8554`, RFID Bridge, HTTP Relay `:8787` và màn hình `gate-monitor` |
| **Khu vực Sân bãi & Kiosk** | Nội bộ bến xe | 99 ô đỗ xe trên Sitemap + Hệ thống Kiosk thương mại & Mobile App 4 vai trò | Điều phối bãi đỗ, ghi chỉ số điện nước (kèm offline AES-GCM), lập biên bản vi phạm và thu cước Kiosk |

*Bảng 2.1: Quy hoạch phân luồng và bố trí thiết bị hiện trường tại Cổng số 1.*

#### 2.1.2. Quy trình nghiệp vụ tiếp nhận phương tiện
Hệ thống xử lý phân tách rõ các nhóm phương tiện:
* **Phương tiện đăng ký cố định (Fleet / Hợp đồng vận tải)**: Xe thuộc các doanh nghiệp vận tải ký hợp đồng định kỳ với bến xe (ví dụ: Công ty CP Xe khách Phương Trang FUTA, HTX Vận tải Thừa Thiên Huế). Mỗi xe gắn thẻ RFID định danh liên kết tài khoản Ví `FleetWallet` hoặc hợp đồng vận tải định kỳ (`transport_contracts`). Khi qua cổng vào/ra, hệ thống đối soát chéo thẻ RFID và biển số, tự động miễn lượt theo kỳ hợp đồng đã thanh toán (`contract_covered`) hoặc khấu trừ ví VETC theo biểu giá `tariff`.
* **Phương tiện vãng lai chưa đăng ký (Guest Vehicles)**: Xe không gắn thẻ RFID và chưa có hồ sơ hoạt động trong CSDL. Khi xe tiến vào cổng vào (`CAMERA_ONLY`), camera ghi nhận biển số và ảnh chụp nhưng **không tự mở barie** mà giữ trạng thái chờ trực ban xác nhận (`GUEST_ENTRY_PENDING_APPROVAL`, hiển thị `deny_unregistered`) nhằm kiểm soát an ninh đầu vào; khi xe ra bến, hệ thống đối chiếu phiên, tính phí dịch vụ theo lượt ra (`ServiceFeeCalculator`) và sinh mã VietQR động `BXH <BIEN_SO> S<SESSION_ID>` (hoặc trực ban xác nhận thu tiền mặt có Audit Log) trước khi kích mở barie ra.

#### 2.1.3. Quy trình tính phí dịch vụ xe ra vào bến, hợp đồng vận tải và xử lý vi phạm
Từ ngày 19/12/2026, hệ thống áp dụng biểu giá **“Giá dịch vụ xe ra vào bến”** đã chốt với doanh nghiệp (`docs/superpowers/specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md`), thay thế mô hình 4 block giờ cũ:
* *Phí dịch vụ xe ra vào bến (đã gồm VAT)*: Mỗi **lần xe ra bến** phát sinh đúng một lượt thu; cổng vào không thu. Giá tính theo `tariff_class` (15 nhóm trong bảng `service_fee_rates`: xe máy chuyển phát/taxi 5.000 đ, xe khách 16 chỗ 10.000 đ, 17–30 chỗ 15.000 đ, >30 chỗ 20.000 đ, xe tải theo tải trọng 10–20.000 đ, container 60.000 đ, xe vãng lai ≤29 chỗ 20.000 đ / >29 chỗ 25.000 đ...) và **không bóc tách VAT**; xe trung chuyển có vé tháng (`vehicle_monthly_passes`) còn hạn được miễn lượt.
* *Hợp đồng vận tải định kỳ (P2 — `TransportContractService`)*: Xe cấu hình `service_fee_mode=contract` (mặc định fail-closed) được kiểm tra phạm vi bao phủ theo ngày dương lịch của thời điểm xe ra (`exit_time`/`event_time`) trên 4 bảng `transport_contracts*`. Chỉ khi hợp đồng `active`, xe nằm trong khoảng hiệu lực và kỳ thanh toán ở trạng thái `paid` đủ tiền thì trả `service_fee_status=contract_covered` (`payment_status=exempted`, `payment_method=contract`, không sinh QR/không trừ ví, tự mở barie); mọi trường hợp thiếu kỳ, chưa trả, `per_trip` hoặc chồng lấn nhiều hợp đồng đều trả `contract_manual` chờ trực ban, **không fallback thu lượt**.
* *Snapshot giá & ngoại lệ thanh toán (P0/P1)*: `service_fee_status`, `service_fee_reason`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`, `transport_contract_id`, `transport_contract_period_id` được lưu snapshot trên `vehicle_entries_exits`. Mọi ca chuyển thừa hoặc IPN thu trùng khác mã giao dịch đều được ghi vào `gate_payment_exceptions` (`overpayment`/`duplicate_payment`), không tự hoàn tiền và không mở barie lần hai.
* *Phát hiện vi phạm (`mismatch`)*: Khi phát hiện tráo thẻ RFID hoặc sai lệch biển số so với thẻ trong cửa sổ `±5s`, hệ thống ghi `fusion_status='mismatch'`, `mismatch_reason`, trả `HOLD_SECURITY_ALERT`, **không sinh VietQR** (webhook trả `409`) và yêu cầu trực ban đối chiếu tay (**manual review**) trước khi xác nhận thanh toán.
* *Lưu ý lịch sử thiết kế*: Mô hình 4 block giờ (`ParkingFeeCalculator`, bật khi tắt cờ `SERVICE_FEE_TARIFF_ENABLED=false`) chỉ còn giữ phục vụ tương thích test legacy (lưu ý ngay cả ở nhánh legacy cũng không có miễn phí 15 phút và tính lưu đêm theo tổng thời lượng `> 720 phút`, không tách theo mốc 24:00). Luồng hiện hành dùng thống nhất `ServiceFeeCalculator` + `TransportContractService`.

#### 2.1.4. Điểm tích hợp với hệ thống máy chủ `benxehue.cloud`
Hệ thống mới được đóng gói thành các Module tích hợp trực tiếp vào nhân của nền tảng `benxehue.cloud`:
* Module Quản lý phương tiện và thẻ RFID (`VehicleController`, `RfidTagController`).
* Module Giám sát cổng thời gian thực (`GateMonitorController`).
* Module Ví đội xe và Hạch toán dòng tiền (`FleetWalletController`).
* Cổng tiếp nhận Webhook ngân hàng cho giao dịch VietQR (`PaymentWebhookController`).

### 2.2. PHÂN TÍCH YÊU CẦU HỆ THỐNG

#### 2.2.1. Yêu cầu chức năng (Functional Requirements - FR)
Hệ thống phải đáp ứng đầy đủ 12 yêu cầu chức năng cốt lõi sau:
* **FR-01 (Định danh xe không dừng)**: Nhận diện phương tiện chạy qua cổng với tốc độ đến 20 km/h, tự động điều khiển đóng/mở barie tự động trong thời gian dưới 1.5 giây.
* **FR-02 (Dung hợp đa cảm biến đồng bộ)**: Tiếp nhận song song tín hiệu RFID UHF và luồng video camera trong cửa sổ thời gian đồng bộ $\Delta t \le 5.0$ giây.
* **FR-03 (Lọc khử đọc trùng tần số cao)**: Loại bỏ các gói tin đọc trùng do hiện tượng bão dội sóng của thẻ RFID bằng thuật toán cửa sổ trượt động với bộ đệm bộ nhớ đệm (Cache TTL).
* **FR-04 (Nhận diện và chuẩn hóa biển số ALPR)**: Cắt và nắn thẳng biển số, nhận dạng ký tự quang học theo quy chuẩn biển số Việt Nam (Thông tư 24/2023/TT-BCA).
* **FR-05 (Nhận diện màu sơn và loại xe)**: Trích xuất màu sơn xe và phân loại chủng loại xe (Bus, Sedan, Truck, Van) phục vụ xác thực đối chiếu chéo.
* **FR-06 (Phát hiện gian lận và cảnh báo lệch thẻ)**: Lập tức kích hoạt cảnh báo đỏ (`status = mismatch`) và giữ barie đóng khi biển số nhận dạng từ camera sai lệch so với hồ sơ đăng ký của thẻ RFID.
* **FR-07 (Chế độ suy giảm linh hoạt khi khuyết kênh)**: Đảm bảo xe vãng lai (không có thẻ) hoặc xe bị che khuất biển số (chỉ có thẻ) vẫn được xử lý an toàn có kiểm soát.
* **FR-08 (Quản lý hồ sơ xe và cấp phát thẻ)**: Cho phép thêm mới, chỉnh sửa, gán thẻ và thu hồi thẻ RFID của phương tiện.
* **FR-09 (Quản lý ví trả trước doanh nghiệp)**: Quản lý số dư ví Fleet Wallet, nạp tiền trực tuyến và tự động trừ phí dịch vụ xe ra vào bến không dừng.
* **FR-10 (Thanh toán động VietQR Napas 247)**: Tự động sinh mã VietQR động chứa số tiền phí dịch vụ xe ra vào bến cho xe vãng lai tại cổng ra và mở barie ngay khi Webhook xác nhận thanh toán.
* **FR-11 (Giám sát cổng trực tiếp Realtime)**: Cung cấp giao diện trực quan hiển thị hình ảnh camera trực tiếp, đồng hồ máy chủ, trạng thái barie và lịch sử xe qua cổng.
* **FR-12 (Báo cáo thống kê và kiểm toán)**: Kết xuất báo cáo lưu lượng xe, doanh thu thu phí và danh sách vi phạm bến bãi theo ngày/tuần/tháng.

#### 2.2.2. Yêu cầu phi chức năng (Non-Functional Requirements - NFR)
* **NFR-01 (Độ trễ xử lý)**: Tổng thời gian từ lúc phương tiện đi vào vùng quét đến khi hệ thống ra quyết định điều khiển barie $\le 1.5$ giây.
* **NFR-02 (Độ tin cậy nhận diện — chỉ tiêu thiết kế)**: Mục tiêu tỷ lệ nhận diện đúng tổng thể khi kết hợp 2 kênh đạt $\ge 98.5\%$ và phát hiện đầy đủ các ca tráo thẻ theo kịch bản kiểm thử. **Chưa nghiệm thu thực địa**: mới đo holdout đêm 93.50% mAP@0.5 (47 ảnh/17 xe), trung bình 3 seed 87.80% ± 6.65; chưa tuyên bố đạt ≥98%.
* **NFR-03 (Khả năng chịu tải đồng thời)**: Máy chủ có khả năng xử lý thông suốt lưu lượng cực đại đạt 60 xe/phút trên toàn bộ các làn bến xe mà không bị rớt gói tin.
* **NFR-04 (Tính sẵn sàng cao — mục tiêu thiết kế)**: Mục tiêu đề xuất tỷ lệ sẵn sàng vận hành $99.9\%$ — **chưa nghiệm thu thực địa**; có cơ chế lưu đệm ngoại tuyến (Offline Buffering) và whitelist snapshot có TTL khi gián đoạn mạng LAN.
* **NFR-05 (Bảo mật thông tin)**: Xác thực thiết bị cổng qua chữ ký **HMAC-SHA256** (`X-Gate-Signature` + `X-Gate-Timestamp` chống replay `±300s`, fail-closed `401`); ứng dụng di động Release bắt buộc **HTTPS**, giới hạn host theo allowlist, hỗ trợ **TLS Certificate Pinning SHA-256**, mã hóa bản nháp offline **AES-256-GCM** (`BXHENC1`) và tắt sao lưu đám mây (`allowBackup="false"`); tuân thủ Nghị định `13/2023/NĐ-CP` [9] về bảo vệ dữ liệu cá nhân.
* **NFR-06 (Giao diện người dùng & Tính nhất quán)**: Giao diện Web Portal và ứng dụng Mobile dùng chung hệ thống thiết kế nhận diện thương hiệu **Emerald Pine (`#006C53`) chế độ sáng chuẩn (light-only)**, tương thích máy tính trực chốt và thiết bị di động (touch target ≥ `48 dp`); riêng bảng điều hành trực chốt (`gate-monitor`) và thanh đầu sơ đồ bãi đỗ dùng nền tối tương phản cao cố định (`slate-900/950`) tối ưu cho giám sát ca đêm.

#### 2.2.3. Sơ đồ Use Case tổng quát
Hệ thống bao gồm **4 vai trò chính** (`users.role`: `admin`, `staff`, `fleet`, `customer`) tương tác trên cả Web Portal và Ứng dụng di động (điều hướng động theo `AuthCapabilities`):

![](docs/figures/fig_2_2_use_cases.png)

*Hình 2.2: Sơ đồ Use Case tổng quát của Hệ thống Bến xe Thông minh và Quản trị Kiosk.*

| Nhóm tác nhân (Role DB) | Vai trò trong hệ thống | Quyền hạn và nghiệp vụ chính |
| :--- | :--- | :--- |
| **Quản trị viên (`admin`)** | Ban Lãnh đạo & IT Bến xe | Cấu hình biểu phí (`service-fees`), hợp đồng vận tải (P2), xử lý ngoại lệ thanh toán (P1), cấp tài khoản/thẻ RFID, xem chỉ-đọc ví nhà xe (`AdminFleetWalletsScreen`), dùng đủ **5 tab** trên Mobile |
| **Nhân viên vận hành (`staff`)** | Nhân viên trực chốt & hiện trường | Giám sát cổng (`gate-monitor`), mở barie khẩn cấp 2 bước, xác nhận thu tiền mặt/sửa biển, ghi chỉ số điện nước (có offline AES-GCM), lập biên bản vi phạm có chữ ký số, điều phối 99 ô đỗ xe (**4 tab** Mobile) |
| **Nhà xe / Doanh nghiệp (`fleet`)** | Đơn vị vận tải (Phương Trang,...) | Quản lý đội xe, xem Thẻ ảo VETC 3D, tạo đơn nạp VietQR `TOPUP_<ULID>`, xem lịch sử qua cổng kèm ảnh chụp & báo lỗi phiên (**3 tab** Mobile) |
| **Tiểu thương Kiosk (`customer`)** | Chủ quầy ki-ốt thương mại | Xem hợp đồng thuê, đề nghị gia hạn, xem hóa đơn điện nước/tiền thuê/VAT PDF, thanh toán VietQR, gửi giải trình vi phạm kèm ảnh (**4 tab** Mobile) |

*Bảng 2.2: Ma trận phân quyền và phạm vi chức năng của 4 vai trò hệ thống.*

Để cụ thể hóa phạm vi tác nghiệp cho ứng dụng di động đa vai trò (Flutter), sơ đồ Use Case được phân rã chi tiết theo các nhóm nghiệp vụ cốt lõi (Staff Ops, Fleet VETC, Merchant Hub; vai trò `admin` kế thừa toàn bộ quyền quản trị tương ứng qua `AuthCapabilities`):

![](docs/figures/fig_2_12_usecase_roles.png)

*Hình 2.3: Sơ đồ phân rã Use Case theo các phân hệ vai trò ứng dụng di động (Admin, Staff Ops, Fleet VETC, Merchant Hub).*

#### 2.2.4. Sơ đồ hoạt động (Activity Diagrams) cho 2 luồng Check-in và Check-out

##### Luồng 1: Phương tiện qua Cổng vào (Check-in Activity)

![](docs/figures/fig_2_3_checkin_activity.png)

*Hình 2.4: Sơ đồ hoạt động quy trình phương tiện qua Cổng Vào (Check-in Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe lăn bánh vào vùng phủ sóng | Camera **Imou 3K (`2880×1620`)** & Đầu đọc **Hopeland S130L** (`:9090`) | Ghi nhận khung hình video RTSP và tín hiệu thẻ EPC 96-bit + RSSI |
| **Bước 2** | Khử đọc trùng lặp bản tin | Thuật toán Sliding Window Cache (`10s`, lọc `RSSI < -80 dBm`) | Loại bỏ bão đọc dội sóng, cập nhật đỉnh `peak_rssi` |
| **Bước 3** | Nhận diện biển số và đọc EPC | `YOLOv8n ONNX` + `FastPlateOCR` (`LPRNet` dự phòng) + `VehicleTracker` | Xuất chuỗi biển số chuẩn TT24, ảnh `snapshot_path`/`plate_crop_path` và mã EPC |
| **Bước 4** | Dung hợp dữ liệu đa cảm biến | `CameraEventProcessor` & `RfidEventProcessor` (cửa sổ `±5s`, đồng bộ) | Xác thực tương quan thẻ ↔ biển số (`verified` / `mismatch` / `camera_only` / `rfid_only`) |
| **Bước 5** | Khởi tạo phiên ra vào | Backend Laravel API & MySQL 8.0 (`vehicle_entries_exits`) | Tạo bản ghi phiên (`exit_time = NULL`, `payment_status = 'pending'`) |
| **Bước 6** | Ra quyết định điều khiển Barie | `GateBarrierService` (HTTP `:8787` → USB Relay CH340 LCUS-2) | Mở tự động với xe hợp lệ đã đăng ký; xe vãng lai (`GUEST_ENTRY_PENDING_APPROVAL`) & `MISMATCH` không cấp lệnh mở *(lưu ý phần cứng hiện chỉ đấu relay làn RA)* |
| **Bước 7** | Cập nhật màn hình giám sát | **SSE (`/admin/gate-monitor/stream`)** + fallback polling `1000/1500 ms` | Hiển thị biển số, ảnh cắt biển, trạng thái dung hợp và barie tức thời |

*Bảng 2.3: Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Vào (In-Gate).*

##### Luồng 2: Phương tiện qua Cổng ra (Check-out Activity)

![](docs/figures/fig_2_4_checkout_activity.png)

*Hình 2.5: Sơ đồ hoạt động quy trình phương tiện qua Cổng Ra (Check-out Workflow).*

| Bước | Hành động nghiệp vụ | Thành phần xử lý | Kết quả đạt được |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Xe tiến vào vùng kiểm soát Cổng Ra | Camera Imou 3K Cổng Ra & Đầu đọc RFID Cổng Ra | Thu nhận hình ảnh biển số và mã thẻ RFID |
| **Bước 2** | Truy vấn phiên ra vào | `CameraEventProcessor` / `RfidEventProcessor` | Khớp phiên xe vào chưa đóng tương ứng trên `vehicle_entries_exits` |
| **Bước 3** | Tính phí dịch vụ hoặc đối soát hợp đồng | `ServiceFeeCalculator` + `TransportContractService` (P2) | Áp dụng biểu giá 15 nhóm (đã gồm VAT), vé tháng hoặc kỳ hợp đồng `contract_covered`; ghi đầy đủ snapshot phí |
| **Bước 4** | Xử lý thanh toán cước | Phân luồng: Miễn hợp đồng / Ví VETC (`Cache::lock` + `lockForUpdate`) / VietQR động | Tự miễn (`exempted`), trừ ví VETC, hoặc sinh VietQR `BXH <BIEN_SO> S<SESSION_ID>` *(phiên `mismatch`/`contract_manual` chờ trực ban)* |
| **Bước 5** | Xác nhận giao dịch thành công | Banking IPN Webhook (`POST /api/v1/payment/webhook`) / Trực ban thu tiền mặt | Cập nhật `payment_status = 'paid'` (hoặc `'exempted'`); ghi `GatePaymentException` nếu trả thừa/thu trùng |
| **Bước 6** | Kích hoạt mở Barie Cổng Ra | `GateBarrierService` → HTTP `:8787` → **USB Relay CH340 LCUS-2 (`COM13`, `CH1`, xung `0.5s`)** | Mở cần barie cho xe xuất bến an toàn *(chặn cứng lệnh `close`/`lock` khi chưa có cảm biến an toàn)* |
| **Bước 7** | Hoàn tất lưu vết kiểm toán | `audit_logs`, `bank_ipn_events`, `wallet_transactions` | Lưu vết đầy đủ giao dịch tài chính, ngoại lệ và lịch sử thao tác |

*Bảng 2.4: Quy trình nghiệp vụ 7 bước kiểm soát xe qua Cổng Ra (Out-Gate).*

Bên cạnh hai luồng kiểm soát cổng, phân hệ ứng dụng di động còn số hóa hai quy trình tác nghiệp hiện trường trọng yếu của nhân viên bến xe là ghi chỉ số điện/nước tự động và lập biên bản vi phạm Kiosk kèm ảnh chụp hiện trường (`StaffMobileController`):

![](docs/figures/fig_2_14_activity_kiosk_ops.png)

*Hình 2.6: Sơ đồ hoạt động tác nghiệp hiện trường trên Mobile App (Ghi chỉ số điện/nước & Lập biên bản vi phạm Kiosk).*

### 2.3. THIẾT KẾ KIẾN TRÚC TỔNG THỂ VÀ BỐ TRÍ HÌNH HỌC THIẾT BỊ HIỆN TRƯỜNG

#### 2.3.1. Kiến trúc phân tầng hệ thống
Hệ thống được thiết kế theo mô hình kiến trúc phân tầng rời rạc 4 lớp (Decoupled Multi-Tier Architecture), phân định rõ ràng trách nhiệm giữa từng lớp:

![](docs/figures/fig_2_5_tiered_architecture.png)

*Hình 2.7: Kiến trúc phần mềm 4 tầng phân rã của Hệ thống Bến xe Thông minh.*

| Phân tầng kiến trúc | Module phần mềm / Phần cứng | Nhiệm vụ chính và công nghệ áp dụng |
| :--- | :--- | :--- |
| **Tầng 4: Trình diễn & Người dùng cuối** | Web Portal (Blade + Tailwind CSS 4 + Alpine.js + Panzoom) & Mobile App **Flutter 3.44 / Dart 3.12 / Riverpod 3.5** [17] | Gate Monitor SSE + MJPEG `:8554`, Sitemap 99 ô đỗ xe, Mobile 4 vai trò (Admin 5 tab, Staff, Fleet, Merchant), AES-GCM offline, FCM, QR Scanner |
| **Tầng 3: Ứng dụng Backend & CSDL Trung tâm** | **Laravel 13.20 / PHP 8.5.8**, **MySQL 8.0.46** (44 bảng, 99 migrations), Redis 7 / Cache | Quản lý phiên ra vào, `ServiceFeeCalculator`, hợp đồng P2 (`TransportContractService`), ví VETC, `wallet_topup_orders`, `GatePaymentException`, 236 routes (Sanctum RBAC + HMAC-SHA256) |
| **Tầng 2: Xử lý Biên IoT & AI Thị giác** | Edge Engine Python (`ONNX Runtime DirectML/CPU`, `YOLOv8n ONNX`, `FastPlateOCR`, `LPRNet`), `stream_server.py` (`:8554`), `rfid_hardware_bridge.py`, `http_relay_server.py` (`:8787`), 8 NSSM Services | Nhận diện biển số 2 tầng + Two-Zone ROI + `VehicleTracker`, cầu nối Hopeland S130L TCP, đệm ngoại tuyến SQLite (TTL `300s`/`24h`), điều khiển relay LCUS-2 |
| **Tầng 1: Thiết bị Ngoại vi Hiện trường** | **02 Camera Imou 3K (`2880×1620`, 20 FPS)**, **Đầu đọc Hopeland S130L** (1 ăng-ten `9 dBi`, TCP `:9090`, `920,75 MHz / 20 dBm`), **USB Relay CH340 LCUS-2 (`COM13`)** | Thu luồng RTSP 3K, quét thẻ EPC 96-bit + RSSI hợp quy VN, xuất xung 0,5s mở barie làn RA qua remote không dây |

*Bảng 2.5: Kiến trúc phần mềm 4 tầng phân rã của hệ thống Bến xe Thông minh.*

#### 2.3.2. Tính toán quang học và bố trí hình học Camera
Vị trí lắp đặt camera được tính toán tối ưu dựa trên định lý hình học tam giác nhằm triệt tiêu hiện tượng méo phối cảnh và đảm bảo mật độ điểm ảnh của tấm biển số:
* **Độ cao lắp đặt ($H$)**: 2.0 m so với mặt đường, đặt trên trụ thép chắc chắn, chống rung lắc khi có xe tải nặng chạy qua.
* **Góc chúi xuống ($\alpha$)**: $18^\circ \pm 2^\circ$. Góc này triệt tiêu hiện tượng phản xạ gương từ đèn pha ô tô vào ban đêm, đồng thời thu trọn vẹn cả biển số và nắp calăng xe.
* **Độ lệch góc ngang ($\beta$)**: Lắp đặt lệch tâm làn xe một khoảng 1.2 m về phía cột cabin để không cản trở chiều cao lưu thông của xe khách 2 tầng (3.8 - 4.2 m).
* **Tiêu cự thấu kính ($f$)**: Sử dụng ống kính tiêu cự 3.6 mm cho cảm biến CMOS 1/2.8". Tại khoảng cách chụp nét 4.5 m, chiều rộng vùng quan sát là $W \approx 4.0\text{ m}$, tấm biển số có chiều rộng xấp xỉ 180 - 240 pixels trên khung hình 2K (vượt xa ngưỡng tối thiểu 120 pixels cần thiết cho mô hình OCR).

#### 2.3.3. Tính toán bức xạ ăng-ten RFID UHF
* **Vị trí gắn ăng-ten**: Gắn trên giàn khung trên cao ở độ cao 2.5 m, góc nghiêng hướng xuống $30^\circ$ vào giữa làn đường.
* **Đặc tính ăng-ten**: Ăng-ten dạng tấm phẳng phân cực tròn (Circular Polarization) với hệ số tăng ích 9.0 dBi, góc mở búp sóng (3dB Beamwidth) là $70^\circ \times 70^\circ$.
* **Vùng bao phủ hiệu dụng**: Tạo thành một elip quét sóng điện từ có kích thước $3.5\text{ m} \times 5.0\text{ m}$ trên mặt đường, đặt cách cần barie từ 3.0 m đến 7.0 m. Vùng đọc này trùng khớp tuyệt đối với tiêu điểm lấy nét của camera AI, đảm bảo cả 2 cảm biến cùng bắt được dữ liệu xe ở cùng một thời điểm.

![](docs/figures/fig_2_6_sensor_geometry.png)

*Hình 2.8: Sơ đồ tính toán quang học Camera và vùng phủ bức xạ Ăng-ten RFID UHF tại cổng.*

### 2.4. THIẾT KẾ CƠ SỞ DỮ LIỆU QUAN HỆ (DATABASE DESIGN & ERD)

#### 2.4.1. Sơ đồ thực thể liên kết (ERD hệ thống chuẩn hóa 3NF)
Cơ sở dữ liệu hệ thống trong MySQL 8.0 (`kiosk_rental_system`) được xây dựng qua **99 tệp migration**, hình thành tổng cộng **44 bảng chuẩn hóa 3NF** (tương ứng **39 Eloquent Models** và **16 CHECK nghiệp vụ được đặt tên** trong migration hardening ngày `20/12/2026`; số bảng đo trên schema SQLite sau khi chạy đủ 99 migration ngày 22/12/2026: **44 bảng** nghiệp vụ/hệ thống không kể bảng `migrations` (45 nếu kể cả `migrations`) — log `logs/checkpoint/p3/thesis_measured_extra.txt`). Kiến trúc CSDL phân tách thành 3 nhóm miền nghiệp vụ rõ ràng: (1) Kiểm soát cổng thông minh, AI/RFID & Điều phối bãi đỗ; (2) Tài chính VETC, Biểu giá dịch vụ, Ngoại lệ thanh toán (P1) & Hợp đồng vận tải định kỳ (P2); và (3) Quản trị mặt bằng Kiosk, Hợp đồng thương mại, Điện/Nước, Vi phạm & RBAC. Sơ đồ và Bảng 2.6 dưới đây tập trung vào các thực thể cốt lõi nhất:

![](docs/figures/fig_2_7_database_erd.png)

*Hình 2.9: Sơ đồ thực thể liên kết (ERD) các bảng cốt lõi trong CSDL 44 bảng Hệ thống Bến xe Thông minh & Quản trị Kiosk.*

| Bảng CSDL | Khóa chính (PK) | Khóa ngoại (FK) | Mục đích lưu trữ và ràng buộc quan hệ |
| :--- | :--- | :--- | :--- |
| `users` | `id` | `created_by → users` | Tài khoản xác thực Sanctum (`email`, `phone` unique), `must_change_password` & phân quyền RBAC `ENUM('admin','staff','customer','fleet')` |
| `fleet_wallets` | `id` | `user_id → users` | Số dư ví VETC trả trước (`prepaid`) và hạn mức công nợ trả sau B2B (`postpaid`), `wallet_code` unique |
| `wallet_transactions`, `wallet_topup_orders`, `bank_ipn_events` | `id` | `fleet_wallet_id`, `passage_id`, `user_id` | Sổ cái ví (khóa unique `(fleet_wallet_id, reference_code)`), đơn nạp VietQR `TOPUP_<ULID>` (TTL `300s`) và hộp thư IPN chống cộng trùng (`external_transaction_id` unique toàn cục) |
| `vehicles` & `rfid_tags` | `id` | `fleet_wallet_id`, `vehicle_id` | Danh mục phương tiện (`plate_normalized` unique, 6 loại `vehicle_type`, `service_fee_mode`, `tariff_class`) và thẻ RFID UHF (`epc_code` unique, `tid_code`, tối đa 1 thẻ active/xe) |
| `gate_cameras`, `gate_readers`, `vehicle_events` | `id` | *(device_code)* | Cấu hình camera/đầu đọc cổng và sự kiện thô (`event_uuid` unique, `source_type`, `gate_type`, `rssi_value`, `tailgating`, `snapshot_path`, `plate_crop_path`) |
| `vehicle_entries_exits` | `id` | `vehicle_id`, `entry/exit_event_id`, `parking_slot_id`, `service_fee_rate_id`, `transport_contract*_id` | Phiên ra vào: thời điểm vào/ra, `fusion_status`, `payment_status` (`pending|paid|exempted`), snapshot biểu giá `service_fee_*` và snapshot hợp đồng vận tải P2 |
| `service_fee_rates`, `vehicle_monthly_passes`, `gate_payment_exceptions` | `id` | `vehicle_id`, `vehicle_entry_exit_id`, `resolved_by` | Biểu giá 15 nhóm có hiệu lực theo ngày (gồm VAT), vé tháng xe trung chuyển, và nhật ký ngoại lệ `overpayment`/`duplicate_payment` (P1) |
| `transport_contracts`, `*_vehicles`, `*_periods`, `*_payments` | `id` | `contract_id`, `vehicle_id`, `period_id` | Miền nghiệp vụ **hợp đồng vận tải định kỳ (P2 — 4 bảng)** tách biệt khỏi hợp đồng thuê Kiosk, hỗ trợ đối soát kỳ `paid` fail-closed |
| `parking_slots` & `parking_slot_schedules` | `id` | `current_session_id → vehicle_entries_exits` | Quản lý sơ đồ 99 ô đỗ xe trên Sitemap và lịch gán lốt xe |
| `kiosks`, `booking_requests`, `contracts`, `contract_payment_schedules` | `id` | `rental_type_id`, `kiosk_id`, `customer_id` | Quản lý mặt bằng Kiosk, nguồn màu loại hình (`rental_types.color`), yêu cầu đặt thuê, hợp đồng thương mại và lịch thu tiền |
| `utility_bills`, `kiosk_violations`, `payment_transactions`, `audit_logs`, `user_device_tokens` | `id` | `contract_id`, `kiosk_id`, `customer_id`, `user_id` | Hóa đơn điện nước & biên bản vi phạm (có `idempotency_key` unique chống gửi trùng từ Mobile offline), biên lai thanh toán, nhật ký kiểm toán và token FCM |

*Bảng 2.6: Cấu trúc các bảng cốt lõi trong tổng số 44 bảng CSDL của hệ thống.*

#### 2.4.2. Từ điển dữ liệu và Chiến lược thiết lập chỉ mục
Để đảm bảo truy vấn nhanh cho các tác vụ đối soát xe qua cổng, sổ cái ví và báo cáo hiện trường, các chỉ mục thực tế được thiết lập trực tiếp trong các Laravel Migrations (`2026_10_28_*`, `2026_12_06_*`, `2026_12_15_*`, `2026_12_20_*`):
* Trên bảng `vehicles`: chỉ mục `idx_vehicles_plate_normalized (plate_normalized)` và ràng buộc duy nhất `vehicles_plate_normalized_unique` hỗ trợ tra cứu tức thời biển số chuẩn hóa.
* Trên bảng `vehicle_events`: chỉ mục phức hợp `idx_events_gate_time (gate_type, event_time)` và chỉ mục trạng thái `processed_status` tối ưu truy vấn quét cửa sổ dung hợp $\pm 5.0\text{ s}$.
* Trên bảng `vehicle_entries_exits`: các chỉ mục `idx_session_times (entry_time, exit_time)`, `idx_entries_plate_normalized`, `idx_entries_exit_time` và `idx_entries_fusion_created` phục vụ tìm phiên vào chưa đóng và tổng hợp màn hình `gate-monitor`.
* Trên nhóm tài chính: khóa duy nhất `wallet_txns_wallet_ref_unique (fleet_wallet_id, reference_code)` trên `wallet_transactions`, `external_transaction_id` unique toàn cục trên `bank_ipn_events`, và `UNIQUE(type, transaction_id)` trên `gate_payment_exceptions`.

Trên nền tảng lược đồ CSDL chuẩn hóa 3NF, tầng nghiệp vụ Laravel Backend được tổ chức hướng đối tượng rõ ràng giữa các lớp Thực thể (Eloquent Models) và các lớp Dịch vụ nghiệp vụ (Services) như minh họa trong Biểu đồ lớp dưới đây:

![](docs/figures/fig_2_17_class_diagram.png)

*Hình 2.10: Biểu đồ lớp (Class Diagram) các Models và Services cốt lõi trong Laravel Backend.*

### 2.5. THUẬT TOÁN LỌC KHỬ ĐỌC TRÙNG RFID (SLIDING WINDOW DE-DUPLICATION)

#### 2.5.1. Phân tích hiện tượng "Bão đọc dội sóng" (Tag Chatter)
Đặc tính kỹ thuật của đầu đọc RFID UHF công nghiệp là quét sóng liên tục với chu kỳ 30 - 50 lần/giây. Khi một xe khách chạy qua với tốc độ 15 km/h, thẻ dán trên xe nằm trong búp sóng ăng-ten khoảng 1.5 - 2.5 giây, khiến đầu đọc phát sinh từ 40 đến hơn 100 bản tin đọc hợp lệ. Nếu ghi trực tiếp toàn bộ các bản tin này vào cơ sở dữ liệu sẽ gây nghẽn kết nối I/O, tạo hàng loạt bản ghi rác và làm sai lệch thuật toán tính thời gian đỗ.

#### 2.5.2. Thuật toán Cửa sổ trượt động với độ phức tạp O(1)
Thuật toán được xây dựng trên tầng bộ nhớ đệm tốc độ cao (Memory Cache TTL) với độ phức tạp tìm kiếm cố định $\mathcal{O}(1)$:

![](docs/figures/fig_2_8_sliding_window_flow.png)

*Hình 2.11: Sơ đồ thuật toán Cửa sổ trượt động khử đọc trùng RFID O(1).*

| Bước thực thi | Thao tác giải thuật | Cơ chế kỹ thuật | Độ phức tạp thời gian |
| :--- | :--- | :--- | :--- |
| **Bước 1** | Tiếp nhận bản tin thô | Đọc gói tin `{epc, gate_type, rssi, timestamp}` | $\mathcal{O}(1)$ |
| **Bước 2** | Sinh khóa định danh Cache | Tạo chuỗi định danh `rfid_dedup:{gate_type}:{reader_code}:{epc}` (lọc nhiễu `RSSI < -80 dBm` nếu có) | $\mathcal{O}(1)$ |
| **Bước 3** | Khóa nguyên tử trong Cache | Gọi `Cache::add(key, data, TTL=10s)` (tách biệt theo làn & đầu đọc) | $\mathcal{O}(1)$ |
| **Bước 4A** | Nếu khóa đã tồn tại (Đọc trùng) | Bỏ qua bản tin (DROP), gia hạn TTL và cập nhật đỉnh `peak_rssi` vào `vehicle_events.rssi_value` | $\mathcal{O}(1)$ |
| **Bước 4B** | Nếu khóa chưa tồn tại (Mới) | Ghi bản ghi `VehicleEvent` vào MySQL và gọi đồng bộ `RfidEventProcessor` xử lý dung hợp | $\mathcal{O}(1)$ |

*Bảng 2.7: Các bước thực thi giải thuật khử trùng lặp sóng vô tuyến RFID.*

**Mã giả thuật toán Khử đọc trùng (cài đặt trong `RfidEventProcessor.php`):**
```python
def process_rfid_event(epc_code, gate_type, reader_code, rssi, timestamp):
    if rssi is not None and rssi < -80.0:
        return Response(status=200, action="ignored_weak_rssi")

    cache_key = f"rfid_dedup:{gate_type}:{reader_code}:{epc_code}"
    event_uuid = generate_uuid()
    # Cache.add thao tác nguyên tử (atomic) tránh race condition khi đọc liên tiếp
    is_new = Cache.add(cache_key, {'event_uuid': event_uuid, 'peak_rssi': rssi}, ttl=10)

    if not is_new:
        cached = Cache.get(cache_key)
        if rssi is not None and rssi > cached['peak_rssi']:
            cached['peak_rssi'] = rssi
            VehicleEvent.update_rssi(cached['event_uuid'], rssi)
        Cache.put(cache_key, cached, ttl=10)  # Gia hạn idle timeout
        return Response(status=200, action="ignored_duplicate")

    event = VehicleEvent.create(
        event_uuid=event_uuid,
        source_type='rfid',
        gate_type=gate_type,
        device_code=reader_code,
        epc_code=epc_code,
        rssi_value=rssi,
        event_time=timestamp,
        processed_status='pending'
    )

    result = RfidEventProcessor.fuse_and_decide(event)  # Xử lý đồng bộ ±5s
    return Response(status=201, action="recorded", data=result)
```

#### 2.5.3. Thuật toán phân định chiều chuyển động của xe (Antenna Pair Direction Logic)
Tại các làn có bố trí cặp ăng-ten trước - sau (Antenna 1 và Antenna 2), chiều di chuyển của phương tiện được xác định chính xác dựa trên mốc thời gian phát hiện đỉnh sóng RSSI:
$$\Delta t_{dir} = t_{\text{peak}}(\text{Antenna 2}) - t_{\text{peak}}(\text{Antenna 1})$$
* Nếu $\Delta t_{dir} > 0$: Phương tiện đang di chuyển từ ngoài vào trong bến (`direction = 'IN'`).
* Nếu $\Delta t_{dir} < 0$: Phương tiện đang di chuyển từ trong bến ra ngoài (`direction = 'OUT'`).

#### 2.5.4. Cơ chế lưu đệm ngoại tuyến Fail-Safe tại biên (Edge Offline Buffering)
Khi xảy ra gián đoạn mạng LAN hoặc máy chủ Backend tạm bận, cả hai nhánh biên đều kích hoạt chế độ chịu lỗi fail-closed trên SQLite cục bộ:
* **Phân hệ RFID (`scripts/edge_offline_resolver.py`, tệp `gate_offline_cache.db`)**: Đồng bộ toàn bộ snapshot whitelist mỗi `15 phút` (`GET /api/v1/gate/offline-whitelist`) trong một giao dịch nguyên tử; áp dụng hạn sử dụng **`OFFLINE_WHITELIST_MAX_AGE_SEC = 86400` giây (24 giờ)** — quá hạn hoặc thiếu mốc đồng bộ trả `DENY_STALE_WHITELIST` (fail-closed, không mở barie). Khi offline, chỉ cho phép mở làn VÀO theo whitelist còn hạn và **giữ đóng làn RA (`RFID_OFFLINE_ALLOW_EXIT=0`)** để chống thất thoát cước; bộ đệm `buffered_events` tự đồng bộ FIFO mỗi `30 giây` (50 bản ghi/lần) lên `POST /api/v1/gate/sync-offline-events` kèm chữ ký HMAC-SHA256.
* **Phân hệ AI ALPR (`ai_service/alpr_pipeline.py`)**: Lưu hàng đợi SQLite chế độ WAL đặt **ngoài web root** (`ai_service/data/offline_queue/edge_offline_alpr_<cam>.db`), tự động flush mỗi `15 giây`. Các sự kiện quá hạn **`ALPR_OFFLINE_MAX_EVENT_AGE_SEC = 300` giây** hoặc nhận lỗi `4xx` không phục hồi được chuyển sang bảng `offline_camera_events_dead_letter` (không tự động phát lại tránh mở barie muộn) để quản trị viên đối soát qua công cụ chỉ đọc `scripts/review_alpr_dead_letters.py`.

### 2.6. PIPELINE THỊ GIÁC MÁY TÍNH NHẬN DẠNG PHƯƠNG TIỆN (3-STAGE ALPR PIPELINE)

Quy trình xử lý luồng video từ camera Imou 3K được tổ chức thành 3 giai đoạn liên hoàn kết hợp theo dõi đa khung hình (`ai_service/detector.py`, `ocr_engine.py`, `tracker.py`, `alpr_pipeline.py`):

![](docs/figures/fig_2_9_alpr_pipeline.png)

*Hình 2.12: Pipeline Thị giác máy tính 3 giai đoạn nhận dạng biển số (YOLOv8n ONNX + Glare/CLAHE + FastPlateOCR/LPRNet).*

| Giai đoạn | Thuật toán / Kỹ thuật thực tế | Đầu vào → Đầu ra | Vai trò trong chuỗi xử lý |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1: Dò tìm 2 tầng & ROI 2 vùng** | `yolov8n.onnx` (`640`) + `best_hue_gate.onnx` (`416`, `v3_nightboost`), Cross-class NMS, `detection_roi` vs `trigger_zone` | Khung hình RTSP 3K → BBox xe, BBox biển số (+`padded_crop +6%`), loại dương tính giả kính lái (`plate_cy_rel ≥ 0.30`) | Đọc sớm (Pre-Read) ở `detection_roi`, chỉ kích hoạt khi xe tiến vào `trigger_zone`, chặn xe đi lùi (`reject_retreating`) |
| **Giai đoạn 2: Tiền xử lý đa lượt & Khử chói** | Clean-first → `reduce_headlight_glare` (HSV `V≥235`, `γ=1.4/1.8`, Top/Black-Hat `3×3`) + `CLAHE(2.8)` + Gaussian `5×5` + Warp Perspective + tách 2 dòng Sobel-X (`32%–68%`) | Ảnh crop biển số tối/nghiêng/lóa đèn → Ảnh chuẩn hóa tương phản cao | Giữ nguyên ảnh nét ở Pass 1; chỉ tăng cường hình học & khử lóa ở Pass 2/2b khi biển mờ hoặc độ tin cậy `< 0.75` |
| **Giai đoạn 3: OCR ONNX, Chuẩn hóa & Bỏ phiếu** | **`FastPlateOCR` (`cct-s-v2-global-model`, ONNX)** + dự phòng **`LPRNet` ONNX (`lprnet_vn.onnx`)** + `PlateParser` TT24 + `VehicleTracker` (15 phiếu theo độ nét Laplacian `160×64`) | Ảnh biển chuẩn hóa → Biển số chốt (`emitted_plate`) hoặc fallback `UNVERIFIED` sau 6 hit chờ barie + cờ `tailgating` | Chống nhiễu từng khung hình bằng bỏ phiếu đa khung; tránh kẹt cổng im lặng bằng `UNVERIFIED` và bỏ qua OCR sau khi đã chốt biển |

*Bảng 2.8: Phân tích 3 giai đoạn trong chuỗi xử lý thị giác máy tính ALPR thực tế.*

#### 2.6.1. Ma trận Sửa lỗi Quang học Biển số Việt Nam (`ai_service/plate_parser.py`)
Do đặc trưng phông chữ dập nổi của biển số xe cơ giới Việt Nam, các mô hình OCR vẫn có thể nhầm lẫn giữa các ký tự có hình thái tương đồng. Lớp `PlateParser` áp dụng ma trận sửa lỗi phụ thuộc vị trí cú pháp theo Thông tư `24/2023/TT-BCA` [8]:

$$\text{Char}_{corrected} = \mathcal{M}_{pos}(\text{Char}_{raw}) \tag{2.1}$$

*Quy tắc ánh xạ thực tế trong `plate_parser.py` (`DIGIT_TO_LETTER_MAP`, `LETTER_TO_DIGIT_MAP`, `VALID_SERIES_LETTERS`, `VALID_PROVINCE_CODES`):*
* **Vị trí chỉ số 0 và 1 (Mã tỉnh/thành phố)**: Ép kiểu về chữ số (`{'O','D','Q'} → '0'`, `{'I','L'} → '1'`, `{'Z'} → '2'`, `{'A'} → '4'`, `{'S'} → '5'`, `{'G'} → '6'`, `{'B'} → '8'`) và **đối chiếu chặt tập 65 mã tỉnh hợp lệ `VALID_PROVINCE_CODES`** (chặn các mã không tồn tại như `13, 39–42, 44–46, 87, 91, 96`).
* **Vị trí chỉ số 2 (Ký tự sê-ri đăng ký)**: Ánh xạ chữ số sang chữ cái hợp lệ bằng `DIGIT_TO_LETTER_MAP` (**`'1' → 'H'`**, `'0' → 'D'`, `'2' → 'Z'`, `'3' → 'E'`, `'4' → 'A'`, `'5' → 'S'`, `'6' → 'G'`, `'7' → 'T'`, `'8' → 'B'`, `'9' → 'P'`). Đồng thời sửa các chữ cái bị cấm theo Thông tư 24 (`'O' → 'D'`, `'Q' → 'G'`, `'I' → 'L'`) và **từ chối tuyệt đối 5 chữ cái cấm `I, O, Q, J, W`** (`VALID_SERIES_LETTERS = ABCDEFGHKLMNPSTUVXYZ`).
* **Phần số thứ tự (4 hoặc 5 chữ số cuối)**: Ép kiểu toàn bộ về chữ số (`0–9`), đồng thời chặn biển 5 số bị cắt cụt sau dấu chấm (`_has_truncated_dot_number`).

Sau khi loại bỏ ký tự phân cách và chuẩn hóa, chuỗi được kiểm định bằng 2 biểu thức chính quy trong `plate_parser.py`:
```regex
^([1-9][0-9])([A-Z])([0-9]{4,5})$        # Biển ô tô/xe khách/xe tải tiêu chuẩn
^([1-9][0-9])([A-Z]{2})([0-9]{4,5})$     # 12 sê-ri 2 chữ đặc biệt (LD, DA, MK, NG, QT, NN, CV, CD, MD, KT, HC, RM)
```
Chuỗi hợp lệ được chuẩn hóa thành `normalized_plate` (vd `75B01234`) để đối soát CSDL và `display_plate` (vd `75B-012.34`) để hiển thị. *(Giới hạn phạm vi hiện tại: `PlateParser` tối ưu cho biển ô tô/xe khách/xe tải 1–2 dòng, chưa mở rộng cho định dạng biển xe máy có chữ số ở vị trí thứ 4 như `75F1-123.45`.)*

#### 2.6.2. Thiết kế module Phân loại loại xe và Nhận dạng màu sơn xe
* **Phân loại loại xe (`detector.py`)**: Ánh xạ trực tiếp lớp phương tiện từ `yolov8n.onnx` (`car`, `truck`, `bus_45`, kèm heuristic $h/w > 1.1 \rightarrow \text{coach\_29}$) và gửi trường `vehicle_type` về Backend.
* **Nhận dạng màu sơn thân xe & màu biển (`color_classifier.py`, `plate_parser.py`)**: Module `VehicleColorClassifier` cắt ROI thân xe (`y: 30%–80%`, `x: 15%–85%`), chuyển sang không gian màu HSV để phân loại **9 màu cơ bản + phối 2 tông màu** (`detected_color`); song song, `PlateParser.determine_plate_color()` nhận diện 4 màu biển `yellow / white / blue / red` (`plate_color`) phục vụ đối chiếu chéo nghiệp vụ vận tải.

### 2.7. THUẬT TOÁN HỢP NHẤT CẢM BIẾN ĐA NGUỒN (MULTI-SENSOR FUSION ENGINE)

#### 2.7.1. Định nghĩa bài toán dung hợp đa cảm biến bất đối xứng độ trễ
Kênh RFID có thời gian phản hồi vật lý cực nhanh ($T_{rfid} \approx 15 - 30\text{ ms}$), trong khi kênh Camera AI cần thời gian truyền stream và suy diễn mạng Deep Learning ($T_{vision} \approx 65 - 80\text{ ms}$). Để kết hợp chính xác hai nguồn dữ liệu không đồng bộ, hệ thống thiết lập **Cửa sổ thời gian dung hợp (Temporal Fusion Window)** $\Delta t_{window} = 5.0\text{ giây}$:

$$|t_{rfid} - t_{vision}| \le \Delta t_{window} = 5.0\text{ s} \tag{2.4}$$

Mọi sự kiện đến cổng được lưu tạm vào hàng đợi sự kiện. Khi một sự kiện xuất hiện tại thời điểm $t_1$, động cơ dung hợp sẽ quét toàn bộ các sự kiện của kênh còn lại có thời điểm $t_2$ thỏa mãn bất đẳng thức trên.

![](docs/figures/fig_2_10_fusion_fsm.png)

*Hình 2.13: Mô hình Máy trạng thái hữu hạn Động cơ Dung hợp Cảm biến Đa nguồn (Multi-Sensor Fusion FSM).*

| Trạng thái hiện tại | Sự kiện kích hoạt | Điều kiện kiểm tra logic | Trạng thái tiếp theo và Hành động |
| :--- | :--- | :--- | :--- |
| `IDLE` (Chờ sự kiện) | Nhận sự kiện từ cổng | Kênh RFID hoặc Kênh Camera phát hiện xe | Chuyển sang `EVENT_CAPTURED` |
| `EVENT_CAPTURED` | Kiểm tra bộ đệm trượt | Có sự kiện kênh đối ứng trong $\Delta t \le 5\text{s}$ | Chuyển sang `EVALUATE_MATCH` |
| `EVALUATE_MATCH` | So khớp EPC và Biển số | Biển số tra cứu từ EPC trùng với Biển số OCR | `VALID_MATCH` → Mở Barie (Hợp lệ) |
| `EVALUATE_MATCH` | So khớp EPC và Biển số | Biển số tra cứu từ EPC khác Biển số OCR | `FRAUD_ALERT` → Khóa Barie (Báo động gian lận) |
| `EVENT_CAPTURED` | Hết thời gian chờ ($\Delta t > 5\text{s}$) | Chỉ có Camera đọc được biển số (Không có RFID) | `GUEST_VEHICLE` → Phát sinh phiên xe vãng lai |
| `EVENT_CAPTURED` | Hết thời gian chờ ($\Delta t > 5\text{s}$) | Chỉ có RFID đọc được thẻ (Camera bị mờ/che) | `FALLBACK_RFID` → Mở dự phòng + Lưu cờ cảnh báo |

*Bảng 2.9: Bảng chuyển đổi trạng thái (FSM) của Động cơ Dung hợp Cảm biến Đa nguồn.*

#### 2.7.2. Ma trận quyết định và Điểm tin cậy Dung hợp (S_fusion)
Điểm tin cậy dung hợp tổng hợp được xác định theo mô hình tính điểm trọng số:

$$S_{fusion} = w_{rfid} \cdot C_{rfid} + w_{plate} \cdot C_{plate} + w_{match} \cdot \mathbb{I}(\text{Plate}_{rfid} == \text{Plate}_{ocr}) \tag{2.5}$$

Trong đó các trọng số được tối ưu hóa: $w_{rfid} = 0.35$, $w_{plate} = 0.35$, $w_{match} = 0.30$.

| Trạng thái Dung hợp | Kênh RFID | Kênh Camera AI | Mức độ tin cậy thiết kế | Quyết định điều khiển Barie | Hành vi Nghiệp vụ tương ứng |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`VERIFIED` (Khớp hoàn toàn)** | Thẻ hợp lệ | Biển số trùng khớp với thẻ | **Rất cao (Đồng thuận 2 nguồn)** | **Mở tự động (`open_auto`)** | Cho xe qua không dừng, tự động khấu trừ ví Fleet VETC / ghi nợ công nợ B2B. |
| **`MISMATCH` (Lệch thẻ - Nghi vấn gian lận)** | Thẻ Xe A | Biển số nhận dạng là Xe B | **Cảnh báo tức thời (Lệch chéo)** | **KHÔNG CẤP LỆNH MỞ (`HOLD_SECURITY_ALERT`)** | Giữ nguyên barie đóng (không gửi xung đóng vật lý vì `allow_close_actions=false`), không sinh VietQR, webhook trả `409`, báo động đỏ và đẩy FCM cho trực ban đối chiếu tay. |
| **`CAMERA_ONLY` (Đơn nguồn Camera)** | Không có thẻ | Biển số hợp lệ | **Trung bình (Đơn nguồn Camera)** | **Mở có điều kiện** | Cổng vào: xe đã đăng ký `is_active=true` mở tự động (`APPROVE_ENTER`), **xe vãng lai chờ duyệt (`GUEST_ENTRY_PENDING_APPROVAL`)**; cổng ra không tự trừ ví mà giữ `PENDING_PAYMENT` chờ VietQR/tiền mặt hoặc RFID đọc muộn. |
| **`RFID_ONLY` (Suy giảm linh hoạt)** | Thẻ hợp lệ | Không đọc được biển (bùn che) | **Trung bình (Đơn nguồn RFID)** | **Xử lý dự phòng** | Kiểm tra trạng thái hoạt động của xe trong DB; nếu hợp lệ xử lý dự phòng và lưu cờ cảnh báo. |

Trình tự trao đổi thông điệp thời gian thực giữa các cảm biến hiện trường (Camera Imou, Đầu đọc RFID UHF), lớp xử lý biên (Edge AI & Hardware Bridge), Động cơ Dung hợp Laravel, CSDL Ví VETC và mạch USB Relay điều khiển Barie được mô hình hóa chi tiết trong Biểu đồ tuần tự sau:

![](docs/figures/fig_2_15_sequence_gate_fusion.png)

*Hình 2.14: Biểu đồ tuần tự (Sequence Diagram) luồng định danh phương tiện không dừng và dung hợp cảm biến đa nguồn.*

### 2.8. THIẾT KẾ PHÂN HỆ GIÁM SÁT THỜI GIAN THỰC VÀ THANH TOÁN ĐỘNG

#### 2.8.1. Thiết kế Giao diện Giám sát Cổng Trực tiếp (`gate-monitor`) & Sơ đồ Bãi đỗ
Giao diện điều hành trực tiếp (`resources/views/admin/gate/monitor.blade.php`) được xây dựng bằng Laravel Blade, Tailwind CSS 4 (hệ thống token **Emerald Pine `#006C53` light-only**, riêng cockpit cổng dùng nền tối tương phản `slate-900/950`) và Alpine.js:
* **Đồng bộ thời gian thực qua SSE & Đồng hồ máy chủ**: Nhận cập nhật tức thời qua **Server-Sent Events (`EventSource` tới `/admin/gate-monitor/stream`)**, tự động chuyển sang JSON polling `/admin/gate-monitor/live-data` chu kỳ `1000 ms` (production) hoặc `1500 ms` (dev CLI) khi mất luồng SSE. Đồng hồ `tickClock()` bước nhảy 1 giây tự hiệu chỉnh theo `server_iso` mỗi khi độ lệch vượt `> 2000 ms`.
* **Chế độ Live MJPEG `:8554` & Ảnh sự kiện kèm Ảnh cắt biển số**: Hỗ trợ chuyển linh hoạt giữa luồng live MJPEG (`stream_server.py:8554`, nơi OpenCV `draw_live_ai_overlay()` vẽ trực tiếp khung nhận diện, trạng thái tracking `locked/pre_read/retreating/voting` và 2 vùng đa giác ROI `detection_roi`/`trigger_zone`) với ảnh chụp sự kiện (`snapshot_path`) kèm **ảnh cắt biển số `plate_crop_path`** (có guard kiểm tra file tồn tại và fallback khi lỗi).
* **Bảng giám sát song song 2 làn & Công cụ can thiệp trực ban**: Hiển thị song song Làn Vào và Làn Ra với viền màu/nhãn trạng thái (`emerald`/`blue`/`amber`/`red`), gợi ý `candidate_plate` cho ca `UNVERIFIED`, nút sửa biển nhanh (`correct-plate`), xác nhận thu tiền mặt/biên lai và điều khiển mở barie khẩn cấp có ghi `audit_logs`.
* **Sơ đồ Bãi đỗ & Kiosk Panzoom (`/admin/parking-map` & `sitemap.blade.php`)**: Quản lý trực quan **99 ô đỗ xe** (`PARK-*`/`DRIVER-*`/`WAIT-*`) và hệ thống Kiosk thương mại sử dụng bảng màu chuẩn hóa từ CSDL (`rental_types.color`, đối chiếu bản đồ gốc `benxehue.vn/so-do-ben-xe`) kèm 4 nhóm chấm màu chờ/đứng tài.

![](docs/figures/fig_2_11_gate_monitor_osd.png)

*Hình 2.15: Thiết kế Giao diện Giám sát Cổng (Gate Monitor) và lớp phủ OSD minh họa kịch bản mô phỏng.*

#### 2.8.2. Động cơ tính phí dịch vụ xe ra vào bến & Hợp đồng vận tải định kỳ (P0/P2)
Từ baseline 19/12/2026, việc tính phí được thực hiện thống nhất bởi **`ServiceFeeCalculator`** kết hợp **`TransportContractService` (P2)** theo biểu giá **“Giá dịch vụ xe ra vào bến” (đã gồm VAT)**, thay cho mô hình 4 block giờ cũ:
* *Đơn vị thu*: mỗi **lần xe ra bến** phát sinh đúng một lượt thu theo `tariff_class` (15 nhóm giá trong `service_fee_rates`); cổng vào không thu.
* *Điều kiện áp dụng (Fail-Closed)*: `service_fee_mode=tariff` → tra `service_fee_rates` hiệu lực theo ngày ra và ghi `service_fee_status=chargeable`; `exempt` → miễn theo quy trình (`payment_method=exempt`); `contract` (mặc định) → gọi `TransportContractService::resolveCoverage()` kiểm tra 4 bảng `transport_contracts*` theo ngày dương lịch của `exit_time`/`event_time`: chỉ hợp đồng `active` + xe thuộc kỳ + kỳ `paid` đủ mới trả **`contract_covered`** (`parking_fee=0`, `payment_status=exempted`, `payment_method=contract`, tự mở barie); thiếu/chưa trả/`per_trip`/chồng lấn → **`contract_manual`** chờ trực ban (trả `422` nếu cố xác nhận thu sai trạng thái); thiếu rate/`tariff_class` → `error`, **không fallback im lặng**.
* *Vé tháng xe trung chuyển* (`vehicle_monthly_passes`): còn hạn → miễn lượt; hết hạn → thu theo giá vãng lai cùng `seat_count`; thiếu `seat_count` → chờ trực ban.
* *Snapshot*: Lưu đầy đủ `service_fee_status`, `service_fee_reason`, `service_fee_rate_id`, `tariff_class`, `service_fee_vat_included`, `service_fee_quoted_at`, `transport_contract_id`, `transport_contract_period_id` trên `vehicle_entries_exits`.

#### 2.8.3. Tích hợp Cổng thanh toán VietQR Napas 247, Đơn nạp Ví & Xử lý Ngoại lệ (P1)
Tại cổng ra, đối với phương tiện trả phí chuyển khoản, `GateMonitorService` gọi `VietQrGenerator` sinh mã QR chuẩn EMVCo (CRC-16/CCITT-FALSE, cấu hình ngân hàng động qua `config/bank.php`, mặc định Vietcombank `VCB` `9911167799`) với cú pháp chuẩn **`BXH <CLEAN_PLATE> S<SESSION_ID>`**:
```
https://img.vietqr.io/image/{BANK_ID}-{ACCOUNT_NO}-compact2.png?amount={FEE}&addInfo=BXH%20{CLEAN_PLATE}%20S{SESSION_ID}
```
Đối với luồng nạp tiền ví VETC trên Mobile App, `WalletTopupService::createTopupOrder()` khởi tạo một bản ghi **`wallet_topup_orders`** riêng (`topup_code = TOPUP_<ULID>`, TTL `300 giây`) với cú pháp **`NAP TOPUP_<ULID>`** (Mobile chỉ poll trạng thái cuối `paid/expired/review` từ máy chủ qua `GET /api/v1/fleet/topup-orders/{topupCode}`, bỏ hoàn toàn heuristic tự suy đoán số dư). Nhánh tương thích ngược `NAP <MA_VI|BIEN_SO>` vẫn giữ nhưng chỉ khớp chính xác.

Webhook tiếp nhận biến động số dư (`POST /api/v1/payment/webhook` và alias `/api/v1/webhook/banking-ipn`) thực hiện xác thực fail-closed theo `BANK_WEBHOOK_AUTH_MODE` (`hmac` / `secret` / `either`), lưu bền bản tin vào bảng **`bank_ipn_events`** (`external_transaction_id` duy nhất toàn cục) trước khi chạm ví (`Cache::lock` + `lockForUpdate()`). Các ca trả thừa (`amount - expectedFee > 0.009`), IPN khác mã vào phiên đã `paid`, hoặc tiền chuyển nhầm vào phiên hợp đồng (`409`) đều được ghi nhận vào bảng **`gate_payment_exceptions`** (`overpayment` / `duplicate_payment`) để quản trị viên xử lý tay có Audit Log (`gate_payment_exception_resolved`), không tự hoàn tiền và không mở barie lần hai.

![](docs/figures/fig_2_13_activity_vietqr_webhook.png)

*Hình 2.16: Sơ đồ hoạt động thanh toán VietQR Napas 247 và đối soát Banking IPN Webhook (Idempotency & Pessimistic Locking).*

![](docs/figures/fig_2_16_sequence_payment_ipn.png)

*Hình 2.17: Biểu đồ tuần tự (Sequence Diagram) sinh mã VietQR động và đối soát giao dịch ngân hàng tự động (IPN).*

### 2.9. TRIỂN KHAI KỸ THUẬT VÀ ĐẢM BẢO CHẤT LƯỢNG (TECHNICAL IMPLEMENTATION & QA)

#### 2.9.1. Thiết kế Bộ công cụ Giả lập Kiểm thử (Simulation Engine)
Để phục vụ phát triển và kiểm thử liên thông trước khi lắp cố định phần cứng ngoài trụ cổng, hệ thống cung cấp `GateSimulationService` tích hợp trên trang điều hành (`simulateEvent`, khóa bởi `role:admin` và cờ `GATE_SIMULATION_ENABLED=false` ở production) với **6 kịch bản vận hành**:
1. **Xe FUTA hợp lệ (`futa_verified`)**: Giả lập xe khách Phương Trang mang thẻ RFID hợp lệ vào cổng → dung hợp `VERIFIED`, kích mở barie vào.
2. **Lệch thẻ gian lận (`mismatch_alert`)**: Giả lập xe khác gắn thẻ RFID xe FUTA → kích hoạt cảnh báo đỏ `MISMATCH`, trả `HOLD_SECURITY_ALERT` không cấp lệnh mở.
3. **Xe vãng lai cổng vào (`guest_camera_only`)**: Giả lập xe không thẻ RFID → ghi nhận `CAMERA_ONLY`, giữ `GUEST_ENTRY_PENDING_APPROVAL` chờ trực ban duyệt.
4. **Xe ra bến thanh toán VETC (`futa_exit_vetc` / `bus_exit_billing`)**: Tính phí dịch vụ `ServiceFeeCalculator` và khấu trừ tự động ví VETC (hoặc đối soát hợp đồng P2).
5. **Vượt hạn mức công nợ (`futa_over_credit`)**: Kiểm chứng từ chối trừ ví an toàn (`WalletDeductionRejectedException`), giữ phiên `pending` không sinh lỗi 500.
6. **Xe vãng lai ra bến VietQR (`guest_exit_vietqr`)**: Sinh mã VietQR động `BXH <BIEN_SO> S<SESSION_ID>` chờ IPN ngân hàng mở barie ra.

#### 2.9.2. Kết quả Kiểm thử Tự động hóa (Automated Testing Battery)
Hệ thống được kiểm soát chất lượng thông qua Unified Harness (`scripts/harness_check.ps1`) và bộ sinh báo cáo đo tự động (`scripts/generate_report.ps1 -RunTests`) trên đủ **4 phân hệ**. **Số liệu chốt baseline: tổng 1.278/1.278 test cases PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** — đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0); nguồn máy sinh `docs/reports/PROJECT_FACTS.md`.

| Phân hệ Kiểm thử | File mã nguồn Test tiêu biểu | Phạm vi kiểm tra & Ràng buộc logic |
| :--- | :--- | :--- |
| **Sliding Window & RFID API** | `SlidingWindowDeduplicationTest.php` (5), `RfidEventApiTest.php` (15) | Khử trùng lặp nguyên tử `Cache::add`, cập nhật đỉnh RSSI, lọc `< -80 dBm`, cô lập 2 làn |
| **Camera API & Gate Monitor** | `CameraEventApiTest.php` (22), `GateMonitorTest.php` (28) | Chuẩn hóa biển số, dung hợp 4 chế độ, SSE/live-data, sửa biển, mở barie khẩn & giả lập |
| **VietQR, Top-up Order & Banking IPN** | `VietQrPaymentTest.php` (7), `VetcWalletTopupFlowTest.php`, `VetcWalletRaceTest.php`, `PaymentApiHardeningTest.php` | EMVCo CRC-16, `wallet_topup_orders` (`TOPUP_<ULID>`), `bank_ipn_events`, `Cache::lock` + `lockForUpdate` |
| **Biểu giá dịch vụ & Nhất quán cổng (P0)** | `ServiceFeeCalculatorTest.php`, `ServiceFeeGateIntegrationTest.php`, `ServiceFeeStateConsistencyTest.php` | 15 nhóm giá gồm VAT, vé tháng, snapshot; chặn `contract_manual`/`error` tự mở; `mismatch` không sinh VietQR |
| **Ngoại lệ thanh toán & Offline (P1)** | `GatePaymentExceptionTest.php`, `OfflineGateResilienceTest.php` | Trả thừa/thu trùng ghi `gate_payment_exceptions`, không tự hoàn; offline whitelist TTL `24h` fail-closed |
| **Hợp đồng vận tải định kỳ (P2 — API-only)** | `tests/Feature/TransportContract/*Test.php` (4 tệp, **22 test / 335 assertions**) | 4 bảng miền hợp đồng vận tải + snapshot 2 cột; coverage fail-closed; 11 route `/api/v1/admin/transport-contracts`; chưa có UI Blade |
| **Mobile Flutter (24 tệp)** | `flutter test` + `dart analyze` (`p0_*`, `p1_*`, `p2_*`, `vetc_topup_order_sheet_test`, `dynamic_navigation_rbac_test`...) | **151 tests passed** (`0` lỗi analyze): 4 vai trò RBAC, AES-256-GCM offline drafts, FCM deep link, QR Scanner, TLS pinning |
| **AI Vision Service (27 lớp)** | `ai_service/test_alpr.py` | **178 tests OK**: `PlateParser`, khử lóa đèn pha, `VehicleTracker`, Two-Zone ROI, fail-fast OCR, SQLite WAL dead-letter, `MANIFEST.json` SHA-256 |
| **Edge IoT Bridges (6 bộ)** | `test_rfid_driver_transport.py` (27), `test_rfid_bridge_characterization.py` (31), `test_rfid_acceptance.py` (9), `test_http_relay_server.py` (30), `test_review_alpr_dead_letters.py` (13), `test_edge_preflight_check.py` (38) | **148 tests OK**: khung `0xAA` Hopeland S130L, kiểm tra hợp quy `20 dBm`, LCUS-2 `COM13` chặn lệnh đóng, dead-letter CLI chỉ đọc |
| **Toàn bộ Hệ thống (4 phân hệ)** | **`powershell ./scripts/harness_check.ps1`** | **1.278/1.278 test cases PASS (Backend 801/6.980 + Mobile 151 + AI 178 + Edge 148)** — nguồn `PROJECT_FACTS.md` (`2026-12-22 17:37:01`, HEAD `5b5f104`) |

*Bảng 2.10: Các nhóm kiểm thử tự động hóa chính trên 4 phân hệ; số liệu chốt từ `docs/reports/PROJECT_FACTS.md`.*

#### 2.9.3. Kiến trúc triển khai Phương án A (All-in-One) và 8 dịch vụ nền NSSM
Thay vì chia cắt nhiều máy chủ phân tán làm tăng điểm lỗi mạng, hệ thống chốt **Phương án A (All-in-One tại PC bốt Cổng chính số 01)** phục vụ 01 cặp làn Vào/Ra, vận hành liên tục bằng bộ cài **8 Windows Services qua NSSM** (`scripts/install_edge_services_nssm.ps1`: `BXH_QueueWorker`, `BXH_Scheduler`, `BXH_StreamServer`, `BXH_AlprIn`, `BXH_AlprOut`, `BXH_RfidBridgeIn`, `BXH_RfidBridgeOut`, `BXH_HttpRelay`, tự khởi động lại sau 5 giây, xoay log 10 MB) kết hợp Docker Compose 6 container (Nginx SSE + PHP-FPM + MySQL 8.0 + Redis + Queue + Scheduler — đã gỡ bỏ hoàn toàn Reverb). Mọi mở rộng sang 4 làn/2 bến và cảm biến an toàn phần cứng được tách thành thiết kế mục tiêu **P3 (`TARGET ONLY – NOT IMPLEMENTED`)**.

### 2.10. TÓM TẮT CHƯƠNG 2

Chương 2 đã hoàn thành công tác phân tích, thiết kế và triển khai kiến trúc kỹ thuật cho Hệ thống Bến xe Thông minh tại Bến xe Huế:
1. **Phân tích hiện trạng và nghiệp vụ Cổng số 01**: Xây dựng sơ đồ mặt bằng, Use Case 4 vai trò (`admin`, `staff`, `fleet`, `customer`) và quy trình Check-in/Check-out, phản ánh trung thực cơ chế kiểm soát xe vãng lai (`GUEST_ENTRY_PENDING_APPROVAL`) và an toàn barie (`GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false`).
2. **Thiết kế hình học và phần cứng hợp quy**: Bố trí 02 camera Imou 3K (`2880×1620`), đầu đọc Hopeland S130L khóa kênh 36 (`920,75 MHz / 20 dBm` tuân thủ Thông tư `08/2021/TT-BTTTT`) và mạch USB Relay CH340 LCUS-2 (`COM13`).
3. **Thiết kế CSDL 44 bảng chuẩn hóa 3NF (99 migrations, 39 Models)**: Đặc tả 11 nhóm thực thể cốt lõi kèm chiến lược chỉ mục B-Tree và ràng buộc toàn vẹn `UNIQUE`/`CHECK`.
4. **Cài đặt 2 giải thuật cốt lõi & đệm ngoại tuyến fail-closed**: Sliding Window khử đọc trùng RFID $\mathcal{O}(1)$ (`RfidEventProcessor`), Dung hợp đa cảm biến ($\Delta t \le 5.0\text{ s}$) và hàng đợi SQLite biên (TTL `24h` cho whitelist RFID; TTL `300s` + dead-letter cho ALPR).
5. **Hoàn thiện Pipeline ALPR 3 giai đoạn trên ONNX Runtime**: Kết hợp 2 tầng `YOLOv8n ONNX` (`best_hue_gate.onnx`), Two-Zone ROI, `reduce_headlight_glare` + `CLAHE(2.8)` + Sobel-X `32%–68%`, **`FastPlateOCR` (`CCT-S v2`)** + dự phòng **`LPRNet` ONNX**, `PlateParser` TT24 (65 mã tỉnh, 5 chữ cấm) và `VehicleTracker` bỏ phiếu 15 khung hình.
6. **Tích hợp đầy đủ nghiệp vụ tài chính & Mobile hardening**: Giao diện `gate-monitor` SSE + MJPEG `:8554`, Sitemap 99 ô đỗ xe, biểu giá `ServiceFeeCalculator` 15 nhóm + P2 `TransportContractService` (API-only), đơn nạp VietQR `wallet_topup_orders` (`TOPUP_<ULID>`) + P1 `GatePaymentException`, cùng Mobile Flutter 4 vai trò mã hóa AES-256-GCM offline và TLS Pinning.
7. **Kiểm chứng tự động 4 phân hệ**: Tổng **1.278/1.278 ca kiểm thử PASS** (**Backend 801/801 / 6.980 assertions; Mobile 151; AI 178; Edge 148** — nguồn `PROJECT_FACTS.md`, `2026-12-22 17:37:01`, HEAD `5b5f104`). Kết quả kiểm thử phần mềm không thay thế nghiệm thu thực địa.

# CHƯƠNG 3: THỰC NGHIỆM, ĐÁNH GIÁ KẾT QUẢ VÀ LỘ TRÌNH TRIỂN KHAI
## (EXPERIMENTS, EVALUATION AND DEPLOYMENT ROADMAP)

> *Ghi chú hiện trạng triển khai và phương pháp luận thực nghiệm (cập nhật 22/12/2026):*
> Đề tài được thực hiện bám sát hiện trạng thực tế tại **Bến xe khách phía Nam TP. Huế** (thuộc Công ty Cổ phần Bến xe Huế). Tại thời điểm hoàn thiện luận văn, nhóm đã thu thập video thực địa từ **02 Camera IP Imou 3K (`2880×1620 @ 20 FPS`)**, chạy benchmark tải 2 làn song song trong phòng thí nghiệm và **nghiệm thu trên bàn đầu đọc RFID thật Hopeland S130L đạt 6/6** (`192.168.1.116:9090`); tuy nhiên công tác lắp đặt cố định 24/7 lên trụ cổng (barie, RFID làn vào/ra, cảm biến an toàn) chưa hoàn tất. Vì vậy, **toàn bộ số liệu trong chương này là kết quả kiểm thử tự động, thực nghiệm trên video thực địa và nghiệm thu thiết bị trên bàn**, **không phải số liệu vận hành thương mại dài ngày**. Đồ án là **nguyên mẫu nghiên cứu**: chưa nghiệm thu vận hành 24/7 tại bến xe, chưa có cảm biến an toàn (`P3: NO-GO`), chưa có tập ảnh mưa gán nhãn, chưa tuyên bố đạt ≥ 98% đọc đúng hay 1.000 lượt/bến ngoài thực địa.  
> Mốc số liệu AI: mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 93.50% / Recall 93.62% / Precision 100.00%** trên **holdout đêm độc lập 47 ảnh/17 xe**; trung bình 3 seed **87.80% ± 6.65** (`docs/AI_SERVICE_EVAL.md`, `2026-12-13`). Số liệu kiểm thử phần mềm chốt baseline: **tổng 1.278/1.278 PASS — Backend 801/801 passed / 6.980 assertions (105 tệp); Mobile 151 tests passed (24 tệp, `dart analyze` 0 lỗi); AI Service 178 tests OK; Edge IoT 148 tests OK (6 bộ)** — đo lúc **2026-12-22 17:37:01**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0); nguồn máy sinh `docs/reports/PROJECT_FACTS.md`.
> Phương án triển khai đã chốt: **Phương án A (All-in-One tại PC bốt Cổng chính số 01)** phục vụ 01 cặp làn Vào/Ra; mở rộng đa làn/đa bến và cảm biến an toàn thuộc pha thiết kế tương lai **P3**.

### 3.1. THIẾT KẾ THÍ NGHIỆM VÀ MÔI TRƯỜNG THỬ NGHIỆM

#### 3.1.1. Cấu hình môi trường phần cứng và hạ tầng mạng thử nghiệm
Để đảm bảo các kết quả kiểm thử phần mềm, đo đạc độ trễ thuật toán, nghiệm thu phần cứng trên bàn và đánh giá mô hình AI có khả năng tái lập cao (reproducibility), toàn bộ môi trường thực nghiệm được thiết lập và ghi nhận trung thực trong Bảng 3.1.

*Bảng 3.1: Thông số kỹ thuật môi trường phần cứng, thiết bị và phần mềm thử nghiệm*

| Thành phần hệ thống | Thiết bị / Môi trường | Thông số kỹ thuật chi tiết | Vai trò trong hệ thống |
| :--- | :--- | :--- | :--- |
| **Máy thực nghiệm & Benchmark AI/Edge** | Laptop thực nghiệm (Windows 11 `26H2`) | CPU AMD Ryzen 5, AMD Radeon iGPU (DirectML) + GPU NVIDIA GeForce RTX 3050 Laptop (DirectML), chạy benchmark 3 cấu hình `gpu`/`igpu`/`cpu` *(Lưu ý: cấu hình PC chính thức đặt tại bốt Cổng 1 hiện chưa chốt)* | Huấn luyện tinh chỉnh YOLOv8n (`best_hue_gate.onnx`), đo benchmark tải F2 2 làn song song 10 phút, chạy kiểm thử toàn hệ thống |
| **Máy chủ Dịch vụ Web & API (Phương án A)** | All-in-One cục bộ (Localhost `:8000` / Docker Nginx `:80` → PHP-FPM) | PHP `8.5.8`, Laravel `13.20.0`, MySQL `8.0.46` (44 bảng, 99 migrations), Redis 7, 236 routes (Sanctum RBAC + HMAC-SHA256) *(Tên miền `benxehue.cloud` đang trỏ DNS Cloudflare bản chạy thử, chưa go-live Cloudflare Tunnel)* | Điều hành Web Portal (`gate-monitor` SSE, Sitemap 99 ô đỗ xe), tiếp nhận sự kiện cổng, IPN VietQR và phục vụ API Mobile |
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
| **Tổng Mobile (`flutter test` + `dart analyze`)** | **151 passed** (`24` tệp, `00:34`) | **`dart analyze`: 0 lỗi, 0 cảnh báo** |
| **AI Vision Service (`ai_service/test_alpr.py`)** | **178 OK** (`24` lớp, `58,0s`) | `PlateParser` TT24, `VehicleColorClassifier`, khử lóa đèn pha, `VehicleTracker`, Two-Zone ROI, fail-fast OCR/model, SQLite WAL dead-letter/TTL `300s`, chặn `exit_remnant`, directional tailgating, xác thực SHA-256 `MANIFEST.json`, holdout leakage guard |
| **Edge IoT Bridges (`scripts/test_*.py`)** | **148 OK** (`5` tệp, `17,1s`) | `test_rfid_driver_transport` (27), `test_rfid_bridge_characterization` (7), `test_rfid_acceptance` (9), `test_http_relay_server` (13), `test_review_alpr_dead_letters` (13) — khung `0xAA` S130L, kiểm tra trần `20 dBm`, LCUS-2 `COM13` chặn lệnh đóng, dead-letter CLI chỉ đọc |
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

**Thuyết minh doanh nghiệp là hướng đi/tiêu chuẩn nghiệm thu tương lai; đồ án chưa tuyên bố đạt, đây là khoảng cách và lộ trình.** Toàn bộ số liệu kiểm thử chốt theo `docs/reports/PROJECT_FACTS.md` (đo lúc **`2026-12-22 17:37:01`**, HEAD `5b5f104`, working tree DIRTY 60 mục (root 60, submodule 0)): **140.417 LOC thô** (production 81.733; test 51.630; benchmark/eval 7.054), **1.278/1.278 ca kiểm thử tự động PASS** (**Backend `801/801` passed / `6.980` assertions; Mobile `151` tests passed; AI `178` tests OK; Edge IoT `148` tests OK**).

### TÓM TẮT CHƯƠNG 3

Chương 3 đã trình bày công tác thực nghiệm, đo đạc đánh giá hiệu năng định lượng và lộ trình triển khai thực tế cho Đề tài Luận văn:
1. **Tính trung thực khoa học tuyệt đối**: Toàn bộ số liệu được đo từ nguồn gốc có log trong repo (`PROJECT_FACTS.md`, `AI_SERVICE_EVAL.md`, `AI_SERVICE_PERF.md`, `BENCHMARK_F2_REPORT.md`, `docs/nghiem_thu_rfid/s130l.md`), tách bạch rõ thực nghiệm phòng thí nghiệm/trên bàn với vận hành thực địa 24/7.
2. **Hiệu năng AI & Benchmark tải F2**: Mô hình production `best_hue_gate.onnx` (`v3_nightboost/seed_42`) đạt **mAP@0.5 `93,50%` / Recall `93,62%`** trên holdout đêm độc lập (47 ảnh/17 xe; 3-seed `87,80% ± 6,65`), chạy E2E 3 clip Imou 3K đạt `10,68–17,60 FPS`, benchmark tải 2 làn 10 phút trên `igpu` đạt `25/26` lượt (độ trễ quyết định `429,3 / 635,2 ms`).
3. **Nghiệm thu thiết bị RFID thật trên bàn**: Đầu đọc **Hopeland S130L** (`192.168.1.116:9090`, khóa kênh `36 = 920,75 MHz / 20 dBm`) đạt **6/6 hạng mục** với 42 lượt đọc thẻ thật @ `-62,0 dBm`.
4. **Chất lượng phần mềm toàn diện trên 4 phân hệ**: Tổng **1.278/1.278 ca kiểm thử PASS** (**Backend `801/801` / `6.980` assertions; Mobile `151` tests; AI `178` tests; Edge `148` tests** — mốc `2026-12-22 17:37:01`, HEAD `5b5f104`), đã chạy thử thủ công trên thiết bị thật Xiaomi Redmi Note 12 / Note 12 Pro 5G.
5. **Tích hợp dữ liệu vận tải thật & Phương án A**: Nạp **340 phương tiện, 113 nhà xe, 80 tuyến** từ `benxehue.vn`; thống nhất triển khai **Phương án A (All-in-One)** tại Cổng chính số 01 và lập lộ trình rõ ràng lên **P3** (mục 3.7).

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết luận
Sau thời gian nghiên cứu, thiết kế và xây dựng dưới sự hướng dẫn khoa học của ThS. Phạm Tuấn Anh và sự đồng hướng dẫn doanh nghiệp của TS. Phạm Trung Đức (Công ty Cổ phần Bến xe Huế), đề tài **"Thiết kế và xây dựng hệ thống bến xe thông minh kết hợp RFID và thị giác máy tính nhận diện phương tiện không dừng tại Bến xe Huế"** đã đạt được các kết quả chính sau:

1. **Về mặt Khoa học & Giải thuật**:
   - Thiết kế và cài đặt thuật toán khử đọc trùng sóng vô tuyến RFID nguyên tử $\mathcal{O}(1)$ (`Cache::add` + `peak_rssi` + lọc `< -80 dBm`) và Động cơ Dung hợp Cảm biến Đa nguồn ($\Delta t \le 5,0\text{ s}$) hỗ trợ đối soát chéo chống tráo thẻ (`MISMATCH`) và suy giảm linh hoạt (`CAMERA_ONLY`, `RFID_ONLY`, `UNVERIFIED`).
   - Xây dựng pipeline thị giác máy tính 3 giai đoạn chạy hoàn toàn trên **ONNX Runtime** (`yolov8n.onnx` + `best_hue_gate.onnx` + `reduce_headlight_glare`/`CLAHE 2.8`/Sobel-X + **`FastPlateOCR CCT-S v2`** + dự phòng **`LPRNet` ONNX** + `PlateParser` TT24 65 mã tỉnh/5 chữ cấm + `VehicleTracker` bỏ phiếu 15 khung hình). Mô hình production `v3_nightboost/seed_42` đạt **`mAP@0.5 = 93,50%` / `Recall = 93,62%`** trên holdout đêm độc lập 47 ảnh/17 xe (3-seed `87,80% ± 6,65`), chạy benchmark 2 làn 10 phút F2 đạt `25/26` lượt trên `igpu` DirectML (`decision p50 = 429,3 ms`).
2. **Về mặt Kỹ thuật & Ứng dụng Phần mềm (140.417 LOC thô — production 81.733; test 51.630; benchmark/eval 7.054)**:
   - Xây dựng nền tảng Backend **Laravel 13.20 / PHP 8.5.8 / MySQL 8.0.46** gồm **44 bảng CSDL (99 migrations, 39 Models, 46 Controllers, 35 Services, 236 routes)** với đầy đủ nghiệp vụ biểu giá `ServiceFeeCalculator` 15 nhóm (gồm VAT), hợp đồng vận tải định kỳ P2 (`TransportContractService`, API-only), ví VETC chống tranh chấp (`Cache::lock` + `lockForUpdate`), đơn nạp VietQR `wallet_topup_orders` (`NAP TOPUP_<ULID>`) + `bank_ipn_events`, ngoại lệ thanh toán P1 (`GatePaymentException`), xác thực thiết bị **HMAC-SHA256** (`±300s`), giám sát **SSE** + live MJPEG `:8554` và Sitemap Panzoom 99 ô đỗ xe.
   - Phát triển Ứng dụng di động đa nền tảng **Flutter 3.44 / Dart 3.12 / Riverpod 3.5** phục vụ **4 vai trò** (`admin` 5 tab, `staff` 4 tab, `customer` 4 tab, `fleet` 3 tab) kèm mã hóa **AES-256-GCM** bản nháp offline (`BXHENC1`) + auto-sync, FCM deep link có RBAC gate, QR Scanner, chữ ký điện tử 2 bên và HTTPS + TLS Certificate Pinning.
   - Kiểm chứng chất lượng toàn diện với **1.278/1.278 ca kiểm thử tự động PASS** (**Backend `801/801` / `6.980` assertions; Mobile `151`; AI `178`; Edge `148`** — nguồn `PROJECT_FACTS.md` ngày `22/12/2026`, HEAD `5b5f104`) và tích hợp dữ liệu thật từ `benxehue.vn` (**340 phương tiện, 113 nhà xe, 80 tuyến**).
3. **Về mặt Phần cứng Biên & Triển khai Doanh nghiệp**:
   - Nghiệm thu thành công trên bàn đầu đọc thật **Hopeland S130L** đạt **6/6** tuân thủ Thông tư `08/2021/TT-BTTTT` (`920,75 MHz / 20 dBm`), hoàn thiện cầu nối **USB Relay CH340 LCUS-2 (`COM13`)** có khóa an toàn chặn lệnh đóng, bộ cài **8 NSSM Windows Services** và chốt **Phương án A (All-in-One)** triển khai trực tiếp tại Cổng chính số 01.

## 2. Hạn chế của hệ thống
Bên cạnh những kết quả đạt được, hệ thống vẫn còn một số giới hạn kỹ thuật cần được nhìn nhận trung thực:
* Chưa hoàn tất lắp đặt cố định phần cứng lên trụ cổng (barie, RFID làn vào/ra, PC bốt cổng, Cloudflare Tunnel cho `benxehue.cloud`), do đó chưa có số liệu nghiệm thu thực địa 200–1.000 lượt liên tục nhiều ngày.
* Chất lượng AI mới đo trên holdout đêm 47 ảnh/17 xe (chỉ 5 nhóm biển đọc được, 3-seed `87,80% ± 6,65`), **chưa có tập ảnh mưa gán nhãn**, trời tối còn khó nếu thiếu đèn LED trắng chiếu xiên; `PlateParser` chưa hỗ trợ định dạng biển xe máy có số ở ký tự thứ 4.
* **Chưa có cảm biến an toàn vật lý** (radar chống hạ cần, vòng từ/photocell, nút dừng khẩn E-stop, UPS) nên auto-close mặc định tắt và chưa đạt tiêu chí an toàn doanh nghiệp (**P3: NO-GO**).
* Phân hệ P2 hợp đồng vận tải định kỳ và P1 xử lý ngoại lệ thanh toán mới ở mức **API-only** (chưa có giao diện quản trị Blade); chưa mở rộng 4 làn/2 bến và chưa tích hợp HikCentral.

## 3. Hướng phát triển trong tương lai
1. **Triển khai thực địa Phương án A tại Cổng chính số 01**: Gắn trụ Hopeland S130L, bổ sung đầu đọc làn ra, đấu cố định LCUS-2, lắp đèn LED trắng ban đêm, kích hoạt Cloudflare Tunnel và đo kiểm 200–1.000 lượt thực địa (ngày/đêm/mưa).
2. **Hoàn thiện giao diện quản trị P1/P2 & An toàn P3**: Xây dựng giao diện Blade cho hợp đồng vận tải định kỳ và đối soát ngoại lệ thanh toán; đầu tư cảm biến an toàn phần cứng (radar/loop/photocell/E-stop/UPS) để mở rộng lên **4 làn / 2 bến** và tích hợp HikCentral.
3. **Tích hợp Trạm Cân Tải trọng Tự động (WIM) & Dự báo Lưu lượng**: Kết hợp cân trục động kiểm soát tải trọng xe xuất bến và ứng dụng mô hình chuỗi thời gian (LSTM / Transformer) dự báo lưu lượng theo 80 tuyến vận tải.
4. **Liên thông Dữ liệu Giao thông Quốc gia**: Kết nối API Cục Đường bộ Việt Nam để đối chiếu tự động lệnh vận chuyển điện tử, giấy phép kinh doanh vận tải và đăng kiểm phương tiện.

# TÀI LIỆU THAM KHẢO

[1] EPCglobal, *"EPC™ Radio-Frequency Identity Protocols Generation-2 UHF RFID Standard: Specification for RFID Air Interface,"* GS1 Standard, Version 2.0.1, 2015.

[2] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, *"You Only Look Once: Unified, Real-Time Object Detection,"* in *IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, Las Vegas, NV, USA, 2016, pp. 779-788.

[3] G. Jocher, A. Chaurasia, and J. Qiu, *"Ultralytics YOLOv8 Architecture and Training Framework,"* GitHub Repository, 2023. [Online]. Available: https://github.com/ultralytics/ultralytics.

[4] ONNX Runtime Developers, *"ONNX Runtime: Cross-Platform, High Performance Machine Learning Inferencing Accelerator,"* Microsoft / Linux Foundation AI & Data, 2024. [Online]. Available: https://onnxruntime.ai.

[5] S. M. Rezaee, J. Haddadnia, and M. A. Moradi, *"A Robust and Fast License Plate Recognition System Based on Convolutional Neural Networks and Image Processing Techniques,"* in *IEEE Transactions on Intelligent Transportation Systems*, vol. 22, no. 10, pp. 6250-6261, Oct. 2021.

[6] K. Zuiderveld, *"Contrast Limited Adaptive Histogram Equalization,"* in *Graphics Gems IV*, P. S. Heckbert, Ed. San Diego: Academic Press, 1994, pp. 474-485.

[7] Bộ Giao thông Vận tải, *"Quy chuẩn kỹ thuật quốc gia về Bến xe khách (QCVN 45:2012/BGTVT),"* Ban hành kèm theo Thông tư số 49/2012/TT-BGTVT, Hà Nội, 2012.

[8] Bộ Công an, *"Thông tư số 24/2023/TT-BCA quy định về cấp, thu hồi đăng ký, biển số xe cơ giới,"* ban hành ngày 01 tháng 07 năm 2023.

[9] Chính phủ nước CHXHCN Việt Nam, *"Nghị định số 13/2023/NĐ-CP về Bảo vệ dữ liệu cá nhân,"* ban hành ngày 17 tháng 04 năm 2023.

[10] Công ty Cổ phần Bến xe Huế, *"Quy chế quản lý, vận hành và khai thác dịch vụ hỗ trợ vận tải đường bộ tại Bến xe khách phía Nam TP. Huế (2024) và Bản thuyết minh hệ thống kiểm soát ra vào và thu tiền dịch vụ điện tử (06/PA-BXH, ngày 24/10/2026),"* Lưu hành nội bộ.

[11] K. Finkenzeller, *"RFID Handbook: Fundamentals and Applications in Contactless Smart Cards, Radio Frequency Identification and Near-Field Communication,"* 3rd ed. Chichester: John Wiley & Sons, 2010.

[12] R. C. Gonzalez and R. E. Woods, *"Digital Image Processing,"* 4th ed. New York: Pearson, 2018.

[13] National Payment Corporation of Vietnam (NAPAS), *"Bộ tiêu chuẩn kỹ thuật thanh toán qua mã phản hồi nhanh (VietQR Standard v1.2),"* Hà Nội, 2021.

[14] S. Zherzdev and A. Gruzdev, *"LPRNet: License Plate Recognition via Deep Neural Networks,"* *arXiv preprint arXiv:1806.10447*, 2018.

[15] Bộ Thông tin và Truyền thông, *"Thông tư số 08/2021/TT-BTTTT quy định Danh mục thiết bị vô tuyến điện được miễn giấy phép sử dụng tần số vô tuyến điện, điều kiện kỹ thuật và khai thác kèm theo,"* ban hành ngày 14 tháng 10 năm 2021.

[16] Laravel LLC, *"Laravel 13.x & Laravel Sanctum Documentation: The PHP Framework for Web Artisans,"* 2026. [Online]. Available: https://laravel.com/docs.

[17] Google LLC, *"Flutter Framework, Dart SDK & Riverpod State Management Documentation,"* 2026. [Online]. Available: https://docs.flutter.dev.

[18] R. P. Soni and K. Sharma, *"Comparative Analysis of Anti-Collision Protocols in Passive RFID Systems,"* in *International Journal of Computer Applications*, vol. 112, no. 14, pp. 22-28, 2015.

[19] Y. Du et al., *"PP-OCR: A Practical Ultra Lightweight OCR System,"* *arXiv preprint arXiv:2009.09941*, 2020.

[20] ankandrew, *"fast-plate-ocr (v1.1.0): Lightweight & Fast ONNX OCR Models for License Plates (CCT-S v2),"* GitHub Repository, 2025. [Online]. Available: https://github.com/ankandrew/fast-plate-ocr.

# PHỤ LỤC

## PHỤ LỤC A: DANH MỤC CÁC ENDPOINT API THỰC TẾ (ĐỐI CHIẾU `php artisan route:list`)

Hệ thống Backend Laravel `13.20.0` hiện cung cấp tổng cộng **236 route** (đối chiếu `php artisan route:list --json` ngày 22/12/2026: **90 route API** — 64 thuộc `/api/v1` + 26 `/api` legacy — và 146 route web). Dưới đây là bảng đặc tả **44 nhóm endpoint API cốt lõi** trích xuất trực tiếp từ `kiosk_rental/routes/api.php` và `bootstrap/app.php` (mọi route `auth:sanctum` đều đi kèm middleware `check.status` và `check.password`; nguồn: `logs/checkpoint/p3/ops_api_routes.txt`):

| STT | Phương thức | Đường dẫn API Endpoint (Thật) | Xác thực & Phân quyền (Middleware) | Mô tả chức năng nghiệp vụ |
| :---: | :---: | :--- | :--- | :--- |
| 1 | `POST` | `/api/v1/auth/login` | Public (`throttle:20,1`) | Đăng nhập email/SĐT, trả Sanctum Token, Role và `AuthCapabilities` |
| 2 | `GET` | `/api/v1/auth/me` | `auth:sanctum` | Lấy thông tin người dùng hiện tại, vai trò và quyền khả dụng |
| 3 | `POST` | `/api/v1/auth/logout` | `auth:sanctum` | Đăng xuất, hủy Sanctum Token hiện tại trên thiết bị |
| 4 | `POST` | `/api/v1/auth/change-password` | `auth:sanctum` | Đổi mật khẩu (hỗ trợ luồng bắt buộc `must_change_password`) |
| 5 | `POST` | `/api/v1/devices/register-token` | `auth:sanctum` | Đăng ký FCM device token nhận thông báo đẩy trên Mobile |
| 6 | `POST` | `/api/v1/devices/detach-token` | Public (`throttle:30,1`) | Gỡ FCM token khi đăng xuất / 401 (idempotent, không lộ token) |
| 7 | `GET` | `/api/v1/notifications` | `auth:sanctum` | Danh sách thông báo in-app và số lượng chưa đọc (badge) |
| 8 | `POST` | `/api/v1/notifications/read-all` | `auth:sanctum` | Đánh dấu đã đọc toàn bộ thông báo của tài khoản hiện tại |
| 9 | `POST` | `/api/v1/notifications/{id}/read` | `auth:sanctum` | Đánh dấu đã đọc một thông báo cụ thể |
| 10 | `GET` | `/api/v1/fleet/wallets` | `auth:sanctum`, `role:admin,staff,fleet` | Danh sách ví VETC (Admin xem chỉ-đọc, Fleet xem ví sở hữu) |
| 11 | `GET` | `/api/v1/fleet/wallets/{id}` | `auth:sanctum`, `role:admin,staff,fleet` | Chi tiết thẻ VETC 3D, số dư và hạn mức công nợ (`can_topup`) |
| 12 | `GET` | `/api/v1/fleet/wallets/{id}/transactions` | `auth:sanctum`, `role:admin,staff,fleet` | Lịch sử sổ cái biến động số dư ví `wallet_transactions` |
| 13 | `POST` | `/api/v1/fleet/wallets/{id}/topup-qr` | `auth:sanctum`, `role:admin,staff,fleet` (chỉ Fleet chủ ví) | Tạo đơn nạp `wallet_topup_orders` (`TOPUP_<ULID>`, TTL `300s`) + QR |
| 14 | `GET` | `/api/v1/fleet/topup-orders/{topupCode}` | `auth:sanctum`, `role:admin,staff,fleet` | Poll trạng thái đơn nạp do server quyết định (`paid/expired/review`) |
| 15 | `GET` | `/api/v1/fleet/vehicles` | `auth:sanctum`, `role:admin,staff,fleet` | Danh sách phương tiện thuộc nhà xe và trạng thái thẻ RFID |
| 16 | `GET` | `/api/v1/fleet/sessions` | `auth:sanctum`, `role:admin,staff,fleet` | Lịch sử các phiên xe ra/vào bến kèm `snapshot_url` |
| 17 | `GET` | `/api/v1/fleet/sessions/{id}` | `auth:sanctum`, `role:admin,staff,fleet` | Chi tiết phiên ra vào, trạng thái phí và ảnh bằng chứng |
| 18 | `POST` | `/api/v1/fleet/sessions/{id}/issue` | `auth:sanctum`, `role:admin,staff,fleet` | Gửi phản ánh/khiếu nại về một phiên xe qua cổng |
| 19 | `GET` | `/api/v1/public/vetc/lookup` | `auth:sanctum`, `role:admin,staff,fleet`, `throttle:60,1` | Tra cứu nhanh ví VETC đã đăng nhập (ẩn SĐT, chỉ đọc) |
| 20 | `GET` | `/api/v1/staff/gate-monitor/live` | `auth:sanctum`, `role:admin,staff` | Trạng thái thời gian thực 2 làn Vào/Ra cho ứng dụng Staff Ops |
| 21 | `POST` | `/api/v1/staff/gate-monitor/barrier-override` | `auth:sanctum`, `role:admin,staff` | Mở cưỡng chế barie khẩn cấp 2 bước, ghi `audit_logs` |
| 22 | `GET` | `/api/v1/staff/recent-records` | `auth:sanctum`, `role:admin,staff` | Lịch sử các bản ghi tác nghiệp điện/nước & vi phạm gần nhất |
| 23 | `GET` | `/api/v1/staff/kiosks` | `auth:sanctum`, `role:admin,staff` | Danh bạ Kiosk thương mại cho nhân viên đi hiện trường |
| 24 | `GET` | `/api/v1/staff/kiosks/{code}/utility-preview` | `auth:sanctum`, `role:admin,staff` | Lấy chỉ số công tơ cũ, ngưỡng quay vòng và đơn giá điện/nước |
| 25 | `POST` | `/api/v1/staff/utility-bills` | `auth:sanctum`, `role:admin,staff` | Ghi chỉ số điện nước (hỗ trợ `idempotency_key` chống trùng offline) |
| 26 | `GET` | `/api/v1/staff/violations/meta` | `auth:sanctum`, `role:admin,staff` | Tải danh mục loại vi phạm và mức phạt quy chuẩn bến xe |
| 27 | `POST` | `/api/v1/staff/violations` | `auth:sanctum`, `role:admin,staff` | Lập biên bản vi phạm kèm ảnh hiện trường, chữ ký số & `idempotency_key` |
| 28 | `GET` | `/api/v1/merchant/overview` | `auth:sanctum`, `role:customer,admin` | Tổng quan Kiosk đang thuê, hợp đồng và công nợ của tiểu thương |
| 29 | `GET` | `/api/v1/merchant/utility-bills` | `auth:sanctum`, `role:customer,admin` | Danh sách hóa đơn điện nước theo trạng thái thanh toán |
| 30 | `POST` | `/api/v1/merchant/utility-bills/{id}/qr` | `auth:sanctum`, `role:customer,admin` | Sinh mã VietQR động thanh toán hóa đơn điện nước Kiosk |
| 31 | `GET` | `/api/v1/merchant/rent-schedules` | `auth:sanctum`, `role:customer,admin` | Danh sách kỳ thanh toán tiền thuê mặt bằng theo hợp đồng |
| 32 | `POST` | `/api/v1/merchant/rent-schedules/{id}/qr` | `auth:sanctum`, `role:customer,admin` | Sinh mã VietQR động thanh toán kỳ tiền thuê mặt bằng |
| 33 | `GET` | `/api/v1/merchant/invoices/{type}/{id}` (+ `/pdf`) | `auth:sanctum`, `role:customer,admin` | Xem chi tiết hóa đơn GTGT và xuất biên lai/hóa đơn PDF |
| 34 | `GET` | `/api/v1/merchant/violations` | `auth:sanctum`, `role:customer,admin` | Danh sách biên bản vi phạm nội quy của tiểu thương |
| 35 | `POST` | `/api/v1/merchant/violations/{id}/feedback` | `auth:sanctum`, `role:customer,admin` | Gửi giải trình khắc phục vi phạm kèm ảnh minh chứng |
| 36 | `POST` | `/api/v1/merchant/contracts/{id}/renewal-request` | `auth:sanctum`, `role:customer,admin` | Gửi đề nghị gia hạn hợp đồng thuê Kiosk trực tuyến |
| 37 | `POST` | `/api/v1/rfid/event` (+ `/heartbeat`) | `gate.device` (HMAC-SHA256), `throttle:180,1` | Tiếp nhận sự kiện đọc thẻ Hopeland S130L & heartbeat 30s |
| 38 | `POST` | `/api/v1/camera/event` (+ `/lane-state`) | `gate.device` (HMAC-SHA256), `throttle:180,1` | Tiếp nhận sự kiện ALPR (biển số, ảnh cắt, tailgating) & trạng thái làn |
| 39 | `GET/POST` | `/api/v1/gate/offline-whitelist` & `/sync-offline-events` | `gate.device` (HMAC-SHA256), `throttle:180,1` | Đồng bộ snapshot whitelist TTL 24h & đẩy sự kiện offline FIFO |
| 40 | `POST` | `/api/v1/payment/webhook` (alias `/api/v1/webhook/banking-ipn`) | `BANK_WEBHOOK_AUTH_MODE` (HMAC/Secret), `throttle:120,1` | Tiếp nhận IPN ngân hàng, lưu `bank_ipn_events`, gạch nợ/nạp ví & ngoại lệ P1 |
| 41 | `GET/PUT/POST` | `/api/v1/admin/service-fees/vehicles*` & `/monthly-passes*` | `auth:sanctum`, `role:admin` | Quản trị hồ sơ biểu giá 15 nhóm & vé tháng xe trung chuyển (4 routes) |
| 42 | `GET/POST/PUT/DELETE` | `/api/v1/admin/transport-contracts*` | `auth:sanctum`, `role:admin` (`GET`: `admin,staff`) | Quản trị hợp đồng vận tải định kỳ P2: tạo/kích hoạt/gắn xe/sinh kỳ/thu (11 routes, API-only) |
| 43 | `GET` | `/api/audit-logs`, `/api/reports/{revenue,occupancy}` | `auth:sanctum`, `role:admin` | Nhật ký kiểm toán hệ thống & báo cáo doanh thu/tỷ lệ lấp đầy |
| 44 | `GET` | `/up` | Public | Kiểm tra sức khỏe ứng dụng Laravel (Health Check) |

*(Ghi chú: Đối soát công nợ đội xe `/admin/fleet/reconciliation`, `/admin/fleet/export`, xử lý ngoại lệ thanh toán P1 `/admin/gate-monitor/payment-exceptions*` và luồng SSE `/admin/gate-monitor/stream` được phục vụ trên nhóm Web Session Admin tại `kiosk_rental/routes/web.php`.)*

<br/>

## PHỤ LỤC B: QUY TẮC CHUẨN HÓA KÝ TỰ OCR BIỂN SỐ VIỆT NAM (`ai_service/plate_parser.py`)

Ma trận sửa lỗi quang học (Optical Confusion Matrix) và luật kiểm định theo Thông tư `24/2023/TT-BCA` [8] được cài đặt trong `ai_service/plate_parser.py` (`DIGIT_TO_LETTER_MAP`, `LETTER_TO_DIGIT_MAP`, `VALID_SERIES_LETTERS`, `VALID_PROVINCE_CODES`):

| Vị trí ký tự / Thành phần | Quy tắc sửa lỗi & Kiểm định thực tế trong `plate_parser.py` | Ví dụ / Ràng buộc |
| :--- | :--- | :--- |
| **Ký tự 1 & 2 (Mã tỉnh/thành)** | Ánh xạ chữ sang số: `O/D/Q → 0`, `I/L → 1`, `Z → 2`, `A → 4`, `S → 5`, `G → 6`, `B → 8`; đối chiếu tập **65 mã tỉnh hợp lệ `VALID_PROVINCE_CODES`** | Chấp nhận `75` (Huế), `43` (Đà Nẵng), `29` (Hà Nội)...; từ chối mã không tồn tại (`13, 39–42, 44–46, 87, 91, 96`) |
| **Ký tự 3 (Sê-ri đăng ký)** | Ánh xạ số sang chữ bằng `DIGIT_TO_LETTER_MAP`: **`1 → H`**, `0 → D`, `2 → Z`, `3 → E`, `4 → A`, `5 → S`, `6 → G`, `7 → T`, `8 → B`, `9 → P`; sửa chữ cấm `O → D`, `Q → G`, `I → L` | Chỉ chấp nhận 21 chữ cái hợp lệ `VALID_SERIES_LETTERS`; **cấm tuyệt đối 5 chữ `I, O, Q, J, W`** |
| **Sê-ri 2 chữ đặc biệt** | Khớp regex phụ `^([1-9][0-9])([A-Z]{2})([0-9]{4,5})$` với 12 nhóm `SPECIAL_TWO_LETTER_SERIES` | `LD, DA, MK, NG, QT, NN, CV, CD, MD, KT, HC, RM` |
| **Cụm 4–5 chữ số cuối** | Ép kiểu chặt toàn bộ về chữ số (`0–9`); hàm `_has_truncated_dot_number` chặn biển 5 số bị cắt cụt sau dấu chấm | Chuẩn hóa `normalized_plate` (`75B01234`) và `display_plate` (`75B-012.34`) |
| **Biển số 2 dòng & Màu biển** | Hàm `split_two_line_plate` (khi $w/h < 2.2$) dùng đường chiếu ngang **biên Sobel-X (`ksize=3`)** tìm điểm năng lượng thấp nhất trong dải **`32% – 68%`** chiều cao (overlap `±2 px`); phân loại 4 màu biển `yellow / white / blue / red` qua HSV | Hỗ trợ biển ô tô/xe khách/xe tải 1–2 dòng; chưa mở rộng cho biển xe máy có chữ số ở vị trí thứ 4 (`75F1-123.45`) |

<br/>

## PHỤ LỤC C: KẾ HOẠCH TRIỂN KHAI PHƯƠNG ÁN A TẠI CỔNG CHÍNH SỐ 01 VÀ ĐỊNH HƯỚNG P3

Căn cứ tài liệu kiến trúc triển khai `docs/DEPLOYMENT_PLAN.md`, biên bản nghiệm thu trên bàn đầu đọc RFID `docs/nghiem_thu_rfid/s130l.md` và hồ sơ quyết định kiến trúc `docs/ADR/ADR-2026-12-19-multisite-safety.md`, lộ trình triển khai thực tế tại **Công ty Cổ phần Bến xe Huế** gồm:

* **Pha 1 — Triển khai Phương án A (All-in-One) tại Cổng chính số 01 (Bến xe phía Nam Huế, 01 cặp làn Vào/Ra)**:
  - *Hạ tầng tại bốt cổng*: 01 PC All-in-One (tản nhiệt tốt cho vận hành 24/7) chạy đồng thời Laravel `13.20` + MySQL `8.0` + Nginx SSE + dịch vụ AI ONNX (`:8554`) + cầu nối RFID + HTTP Relay (`:8787`), quản lý tự phục hồi bằng **8 Windows Services NSSM** (`scripts/install_edge_services_nssm.ps1`).
  - *Thiết bị hiện trường*: Đấu nối chính thức 02 Camera **Imou 3K (`2880×1620 @ 20 FPS`)** (`.12:554`, `.13:554`), gắn trụ đầu đọc **Hopeland S130L** làn vào (`.116:9090`, đã nghiệm thu trên bàn 6/6 ĐẠT @ `920,75 MHz / 20 dBm`), bổ sung đầu đọc làn ra (`RFID_OUT_01`), đấu cố định mạch **USB Relay CH340 LCUS-2 (`COM13`)** vào remote barie và bổ sung đèn LED trắng chiếu xiên ban đêm.
  - *Nghiệm thu thí điểm*: Chạy đo kiểm thực địa **200 lượt xe liên tục** (đủ ngày/đêm/mưa), bổ sung nhãn tập mưa, bật Cloudflare Tunnel cho `benxehue.cloud` và hoàn thiện giao diện Blade cho P1 ngoại lệ thanh toán & P2 hợp đồng vận tải.
* **Pha 2 (P3 — Thiết kế Mục tiêu, chưa triển khai) — An toàn Phần cứng & Mở rộng Đa bến**:
  - *An toàn vật lý bắt buộc trước khi bật tự đóng barie*: Trang bị cảm biến radar chống hạ cần, vòng từ/photocell, nút dừng khẩn E-stop nối cứng, đèn/còi cảnh báo và bộ lưu điện UPS; chuyển trạng thái từ `NO-GO` sang đạt chuẩn an toàn doanh nghiệp.
  - *Mở rộng quy mô*: Bổ sung tầng `sites`/`lanes`/`site_id` hỗ trợ **4 làn / 2 bến**, tích hợp thiết bị thương mại/HikCentral và nghiệm thu đạt ngưỡng thuyết minh `06/PA-BXH` (**≥ 98% đọc đúng trên 1.000 lượt/bến**, sai số hạch toán `0%`).
