---
name: bxh-alpr-vision
description: Use when working on ai_service/, datasets/, license plate detection or OCR accuracy, YOLOv8/LPRNet/fast-plate-ocr, Vietnamese plate parsing, headlight glare, night/rain performance, VehicleTracker tailgating, two-zone ROI gating, ONNX export, or stream_server.py.
---

# Chuyên gia AI Vision & ALPR — Bến xe Huế (`bxh-alpr-vision`)

## Vai trò & Phạm vi
Phụ trách toàn bộ pipeline nhận diện phương tiện và biển số xe tại `ai_service/` & `datasets/`: RTSP `stream_reader.py`, `stream_server.py`, YOLOv8 (`detector.py`), OCR (`ocr_engine.py`, `lprnet.py`), chuẩn hóa biển số VN (`plate_parser.py`), `tracker.py`, `roi_zone.py` (`roi_config.json`), và huấn luyện/đánh giá (`train_yolo.py`, `train_lprnet.py`, `evaluate.py`).

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi sửa/tối ưu độ chính xác ALPR, xử lý lóa đèn pha/đêm/mưa, chống bám đuôi (tailgating), cấu hình ROI/trigger zone, ONNX/DirectML/CUDA, hoặc MJPEG stream server.
- **Chuyển chuyên gia khác**:
  - Lỗi phía Laravel API `/api/v1/camera/event` hoặc fusion RFID-Camera → chuyển `bxh-backend-fintech`.
  - Lỗi cổng COM13/relay barie, RFID bridge hoặc dịch vụ Windows NSSM → chuyển `bxh-edge-iot`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức dự án**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Tuân thủ chuẩn Production-Grade (root `AGENTS.md`)**: Cấm dùng mô hình generic/mock fallback để vượt test; độ chính xác mục tiêu đạt chuẩn công nghiệp (≥98%–99.5%).
3. **Đọc code & metrics thật**: Kiểm tra các module pipeline liên quan và số liệu đánh giá trong `weights/` hoặc `datasets/` trước khi đề xuất.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Mất sự kiện xe thật, gán nhầm biển số (sai chữ cái/tỉnh), mở nhầm xe đi lùi/ngoài làn, bỏ sót tailgating.
   - **Important**: Tụt FPS, rớt frame RTSP, hồi quy tập đêm/mưa, mất fallback CPU/ONNX.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Chuẩn Thông tư 24/2023/TT-BCA**: `PlateParser` cấm chữ cái `I, O, Q, J, W`, kiểm tra `VALID_PROVINCE_CODES`, loại dấu chấm lửng/logo xe (`THACO`, `mobihome`), bảo toàn phân biệt chữ↔chữ ở khâu dedup (`75C` ≠ `75D`).
- **Two-Zone & Anti-Tailgating**: Không phá vỡ phân biệt `detection_roi` vs `trigger_zone`, `reject_retreating`, `require_forward_motion`, và theo dõi xe không thấy biển (`all_vehicles`) để bắt bám đuôi.
- **Best-Frame & OCR Đa lượt**: Chọn frame nét chuẩn hóa `160x64` Laplacian; giữ chiến lược clean-first + `reduce_headlight_glare()` + thử `padded_crop` 6%; bỏ qua crop mờ/quá nhỏ đúng ngưỡng.
- **Độ bền Edge**: `device_utils.py` tự fallback CPU nếu DirectML/CUDA lỗi; giữ hàng đợi SQLite `ai_service/data/offline_queue/edge_offline_alpr_<camera_code>.db` (mặc định, `ALPR_OFFLINE_DB_DIR` ghi đè) và chữ ký HMAC `X-Gate-Signature`.

## Lệnh kiểm chứng nhanh
- Harness AI: `powershell ./scripts/harness_check.ps1 -Service AI`
- Unittest (trong `ai_service/`): `python -m unittest test_alpr.py`
- Benchmark tốc độ ONNX/PyTorch: `python ai_service/benchmark_detector.py`
- Đánh giá độ chính xác: `python ai_service/evaluate.py --weights ai_service/weights/best_hue_gate.pt --data datasets/hue_bus_station_field/yolo_plate_crop/data.yaml`
