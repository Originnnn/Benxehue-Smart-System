# DANH MỤC HẠNG MỤC CÒN THIẾU & CẦN CẢI THIỆN ĐỂ VẬN HÀNH THỰC TẾ 24/7

**Ngày cập nhật:** 2026-12-03  
**Hệ thống:** Smart Bus Station ALPR & Gate Control (`Kiosk_Rental_System` — Bến xe Huế)

---

## 1. Tóm tắt Hiện trạng Đã Đạt (Baseline Hiện tại)

- **Độ sẵn sàng ước tính:** ~80–85% cho thử nghiệm ban ngày tại cổng (Pilot); ~65–70% cho vận hành doanh nghiệp chính thức 24/7.
- **Thành phần AI & Stream đã kiểm chứng:**
  - Detector biển số chuyên biệt: `ai_service/weights/best_hue_gate.onnx` (`imgsz=416`, `mAP@0.5 = 0.9301`, `Precision = 0.9138`, `Recall = 0.7778`).
  - OCR & Hậu kiểm: `FastPlateOCR` (`cct-s-v2-global-model`) + `PlateParser` chuẩn Thông tư 24/2023/TT-BCA + Temporal Majority Voting (`min_votes=2`) + khóa 1 sự kiện mỗi track.
  - Kết quả thực địa ban ngày trên 3 video Imou 3K (`2880×1620`, `20 FPS`): Video 1 đạt `96.4%`, Video 2 đạt `86.0%`, Video 3 độc lập ngoài tập train đạt `82/84` (`97.6%`).
  - Độ bền luồng live: Kiểm tra chạy liên tục > 3.5 giờ (`16:57–20:33`, 03/12/2026) qua `ai_service/stream_server.py` + `ai_service/alpr_pipeline.py` + Laravel/MySQL: `is_alive=True, is_healthy=True, reconnect_count=0`, tự động chụp ảnh vào `kiosk_rental/public/snapshots/live/` và ghi bảng `vehicle_events` / `vehicle_entries_exits`.

---

## 2. Danh sách Việc Cần Làm & Cải thiện Theo Mức Ưu tiên

### Nhóm P0 — Bắt buộc trước khi nghiệm thu vận hành 24/7

- [ ] **P0.1 — Kiểm thử & tinh chỉnh điều kiện Ban đêm, Đèn pha chói và Trời mưa**
  - **Vấn đề:** Cả 3 video đã kiểm chứng đều quay ban ngày (`Mean V ≈ 150–161`). Ban đêm xe bật pha ngược chiều có thể gây cháy sáng làm detector trượt box hoặc OCR nhầm ký tự (`B/8`, `D/0`, `H/4`); mưa lớn làm nhòe kính camera.
  - **Hành động:** Lấy 2–3 đoạn video thật khung `18h–22h` và trời mưa lưu vào `datasets/hue_bus_station_field/raw_videos/night/` & `rain/`, chạy benchmark kiểm tra ngưỡng `reduce_headlight_glare()` trong `ai_service/ocr_engine.py`, bổ sung mẫu đêm vào tập fine-tune `best_hue_gate` nếu cần.

- [x] **P0.2 — Lọc vùng quét theo làn cổng (Polygon ROI) & Padding viền Box Biển số**
  - **Vấn đề 1:** Hiện `ai_service/detector.py` quét toàn bộ khung hình nên có thể bắt nhầm xe đỗ lâu ngoài lề hoặc chữ biển số sơn trên hông xe buýt đi ngang (ví dụ `75B-009.27` ở Video 1).
  - **Vấn đề 2:** Khi xe bán tải cận cảnh nằm sát góc phải khung hình (`75C-155.99` ở Video 2), box detector cắt hơi sát khiến mất chữ số cuối (`75C1559`).
  - **Đã triển khai (04/12/2026):**
    - Tạo `ai_service/roi_config.json` và `ai_service/roi_zone.py` với 2 vùng cho cả `CAM_IN_01` & `CAM_OUT_01`: **Pre-Read ROI (`detection_roi`)** loại bỏ xe đậu nền/đường ngoài cổng, và **Vùng Kích Mở Barie (`trigger_zone`)** + chặn xe đi lùi (`is_retreating()`).
    - `ai_service/detector.py` lọc trước theo `detection_roi`, giữ mặc định crop sát viền (`plate_pad_ratio=0.0`) và tạo sẵn `padded_crop` (+6%) để `ai_service/alpr_pipeline.py` tự động thử lại khi crop sát đọc lỗi/chữ bị cắt mép.
    - `ai_service/stream_server.py` vẽ live `PRE-READ ROI` và `TRIGGER ZONE` lên luồng `/stream/...` (giữ nguyên `/snapshot/...` sạch).

- [ ] **P0.3 — Đấu nối Phần cứng Thật tại Bốt Cổng (Barie Relay + Đầu đọc RFID UHF)**
  - **Vấn đề:** Cần chắn barie trên `/admin/gate-monitor` hiện mới mô phỏng trên giao diện Web (`open_auto` / `deny_unregistered`), chưa gửi lệnh đóng/mở tới bộ điều khiển vật lý và chưa đồng bộ tín hiệu từ đầu đọc thẻ RFID UHF thực tế.
  - **Hành động:** Tích hợp driver/bridge điều khiển Relay TCP hoặc RS-485 cho Barie Vào/Ra, nối đầu đọc RFID UHF cổng thật để kiểm thử độ trễ mở cần và tình huống bám đuôi (`tailgating`).

- [ ] **P0.4 — Hạ tầng Web Server Production & Bảo mật API Cổng Camera**
  - **Vấn đề:** Môi trường hiện tại đang chạy `php artisan serve` (đơn luồng PHP CLI, phải fallback sang polling 1s thay vì SSE `< 100ms`), và endpoint `POST /api/v1/camera/event` chưa có cơ chế xác thực thiết bị.
  - **Hành động:**
    - Triển khai qua Nginx + PHP-FPM (hoặc Laravel Octane) và build tài nguyên frontend (`npm run build`).
    - Bổ sung xác thực API Key / HMAC Signature / IP Whitelist nội bộ LAN cho `CameraEventRequest.php`.

---

### Nhóm P1 — Quan trọng cho vận hành ổn định dài ngày (không IT trực)

- [ ] **P1.1 — Tự động khởi chạy & phục hồi sau sự cố (Watchdog / Windows Service)**
  - **Vấn đề:** Bến xe không có nhân viên IT trực; nếu mất điện hoặc khởi động lại PC cổng, các dịch vụ (`MySQL`, `Web`, `stream_server.py`, `alpr_pipeline.py` cho `CAM_IN_01`/`CAM_OUT_01`) cần tự chạy lại hoàn toàn tự động.
  - **Hành động:** Đóng gói các tiến trình thành Windows Service (qua NSSM / Task Scheduler / Supervisor) có cơ chế tự restart khi crash.

- [ ] **P1.2 — Tự động dọn dẹp Ảnh Snapshot & Xoay vòng Log**
  - **Vấn đề:** Mỗi lượt xe lưu ~1 ảnh `~300–500 KB` vào `kiosk_rental/public/snapshots/live/` và `laravel.log` phình nhanh nếu chạy dài ngày -> nguy cơ đầy ổ cứng IPC.
  - **Hành động:** Thêm Laravel Scheduled Command tự động xóa/lưu trữ nén các ảnh snapshot và log cũ quá 30–90 ngày (theo chính sách lưu trữ của Bến xe Huế).

- [ ] **P1.3 — Tối ưu CPU & Hàng đợi Ngoại tuyến (Offline Queue)**
  - **Vấn đề:** Trong `ai_service/alpr_pipeline.py`, sau khi `matching_track.emitted_plate` đã chốt biển, hệ thống vẫn gọi `ocr_engine.recognize()` ở các frame tiếp theo của cùng track đó. Ngoài ra, nếu mạng LAN giữa PC cổng và server gián đoạn tạm thời, sự kiện gửi `POST /api/v1/camera/event` có thể bị rơi.
  - **Hành động:**
    - [x] *(Một phần)* Đã bỏ qua bước OCR khi `matching_track.emitted_plate` đã khóa trong `ai_service/alpr_pipeline.py` (vẫn giữ `detector.detect()` để vẽ khung theo xe).
    - [ ] Thêm SQLite/file queue cục bộ trong `alpr_pipeline.py` để lưu và tự gửi bù khi kết nối API phục hồi.

- [ ] **P1.4 — Lưu thêm Ảnh Cắt Cận cảnh Biển số (`plate_crop`) & Giao diện Trực ban 1 chạm**
  - **Vấn đề:** Hiện chỉ lưu ảnh toàn cảnh khung hình lúc chốt biển; khi biển mờ bùn đất hoặc lóa nặng, nhân viên trực bốt cần nhìn nhanh ô biển số phóng to và sửa tay trong 1 thao tác.
  - **Hành động:** Lưu thêm ảnh crop biển số cạnh ảnh toàn cảnh (hoặc render từ `raw_bbox`) và bổ sung modal 1 chạm sửa biển/mở barie có bắt buộc ghi `audit_log` + lý do.

---

### Nhóm P2 — Mở rộng & Chuẩn hóa Đa Camera

- [x] **P2.1 — Kiểm chứng & Hiệu chỉnh riêng cho Camera Cổng Vào mới (`CAM_IN_01` — `A2D1FCEPFB20999`) & Cổng Ra góc mới (`CAM_OUT_01` — `A2D1FCEPFB072C1`)**
  - **Đã kiểm chứng (05/12/2026):** Đính chính chuẩn mapping 2 làn: `A2D1FCEPFB20999` là **Cổng Vào (`CAM_IN_01`)** trên video `20261205081433344_A2D1FCEPFB20999_L_0_L0121205081433.mp4` (`2880×1620`, `20 FPS`, `468.75s`, bản rút gọn demo `docs/demo_videos/CAM_IN_01_Highlight_98s.mp4`), còn `A2D1FCEPFB072C1` (góc quay mới `04/12`: `20261204153155785_A2D1FCEPFB072C1_L_0_L0121204153155.mp4`, `202.5s`) là **Cổng Ra (`CAM_OUT_01`)**.
  - **Khắc phục tận gốc đã áp dụng:**
    - `ai_service/detector.py`: Khử trùng lặp box phương tiện liên lớp (`_suppress_overlapping_vehicles`), hạ `plate_conf_thresh=0.25` và lọc box giả cỡ lớn/trên cao thành thùng xe (`plate_cy_rel >= 0.30`).
    - `ai_service/ocr_engine.py`: Gọi `FastPlateOCR` trực tiếp trên ảnh gốc không thêm viền giả (`BORDER_REPLICATE`) và chặn gọi EasyOCR khi không thấy ký tự (`< 3` ký tự).
    - `ai_service/roi_zone.py` & `ai_service/roi_config.json`: Hỗ trợ biển 1 dòng dài (`aspect >= 2.2`, giảm ngưỡng chiều cao `0.70x`), dùng đa giác **5 đỉnh nghiêng theo phối cảnh 2 điểm tụ** cho cả `CAM_IN_01` (`top=[0.15,0.18]..[0.46,0.15]`, `trigger=[0.23,0.58]..[0.76,0.41]`, `right=0.995@0.62..0.995`, `bottom=0.995`, `min_plate_width_ratio=0.034`) và `CAM_OUT_01` (`left=0.18..0.21` tách khỏi dải cọc barie sát tường, `top=[0.18,0.22]..[0.44,0.19]`, `trigger=[0.19,0.58]..[0.72,0.43]`, `right=0.995@0.66..0.995`, `bottom=0.995`, `min_plate_width_ratio=0.028`), bật `require_forward_motion=true` (`min_forward_ratio=0.025`).
    - `ai_service/tracker.py` & `ai_service/alpr_pipeline.py`: Tinh chỉnh liên tục `pre_read_plate` khi xe lại gần (`>= 1.35x` diện tích), ép điều kiện xe tiến tới (`is_advancing`) bên cạnh `is_retreating`, giữ sống track đã chốt biển qua quãng rớt detect biển khi xe dừng tại barie, tăng `dedup_seconds=20.0` (dùng `frame_ts` ở chế độ `--video`), và bypass system proxy cho `127.0.0.1`/`localhost`.
  - **Kết quả đạt được (`CAM_IN_01` `A2D1FCEPFB20999`):** Chốt chuẩn **1 lần duy nhất** cả 3 xe đọc được (`75C06314` `conf=1.000`, `75A26747` `conf=0.999`, `75A38201` `conf=0.965`, `votes=11`), **0 nhận diện giả** (xe máy, người đi bộ, xe làn ngoài, chữ thùng xe).
  - **Kết quả đạt được (`CAM_OUT_01` `A2D1FCEPFB072C1`, video `05/12` `610.50s` & bản rút gọn `docs/demo_videos/CAM_OUT_01_Highlight_146s.mp4`):** Chốt chuẩn **9/9 lượt xe xuất bến (100%)** (`29E56471`, `43H29790`, `51H15268`, `75H05705`, `75H00832`, `75A36245`, `51B31685`, `75B02051`, `75H05510`, toàn bộ `conf >= 0.972`), đúng màu biển (`7` vàng, `2` trắng), **0 trùng lặp**, **0 nhận diện giả** từ xe đậu phía sau/xe lùi/người đi bộ/xe rẽ làn phải.
  - **Giới hạn trung thực còn lưu ý:** Xe tải biển trắng 1 dòng cũ trầy xước chạy nhanh `75C-102.89` (`46.4s–46.8s`) vẫn là ca biên dễ nhầm 1–2 nét (`75C90289` / `25C80289` / `25C10289`) do trầy sơn vật lý -> cần giữ đối soát RFID / trực ban hoặc bổ sung mẫu fine-tune OCR cho biển trắng 1 dòng.
