# QUY CHUẨN CỤC BỘ — AI VISION & ALPR (`ai_service/`)

> Kế thừa toàn bộ quy chuẩn từ [AGENTS.md](../AGENTS.md) ở thư mục gốc.

## Chuyên gia Bắt buộc
- Trước khi thiết kế, tinh chỉnh hoặc sửa code trong `ai_service/` (YOLO, LPRNet, `fast-plate-ocr`, `PlateParser`, `VehicleTracker`, `roi_zone`, `stream_server`), **BẮT BUỘC kích hoạt skill `bxh-alpr-vision`** (tại `../.agents/skills/bxh-alpr-vision/SKILL.md`).

## 5 Quy tắc Bất biến tại `ai_service/`
1. **Chuẩn Thương mại Production-Grade**: Nghiêm cấm dùng thư viện generic "đồ chơi" hoặc mock fallback để qua mặt test; giữ tiêu chuẩn độ chính xác ≥98%–99.5% cho biển số Việt Nam.
2. **Tuân thủ Thông tư 24/2023/TT-BCA**: `PlateParser` cấm chữ cái `I, O, Q, J, W`, kiểm tra `VALID_PROVINCE_CODES`; dedup không được tráo chữ cái↔chữ cái (`75C` ≠ `75D`).
3. **Bảo toàn Two-Zone ROI & Anti-Tailgating**: Giữ nguyên phân tách `detection_roi` vs `trigger_zone`, `reject_retreating`, `require_forward_motion`, và theo dõi cả `all_vehicles` không thấy biển để bắt bám đuôi.
4. **An toàn Thiết bị GPU/CPU**: Mọi nạp model ONNX/PyTorch phải đi qua `device_utils.py` để đảm bảo tự fallback về CPU nếu CUDA/DirectML gặp sự cố.
5. **Chống mất sự kiện Edge**: Giữ nguyên cơ chế ký HMAC `X-Gate-Signature` và hàng đợi offline SQLite (`snapshots/edge_offline_alpr.db`).

## Lệnh kiểm chứng nhanh (chạy trong `ai_service/`)
- `python -m unittest test_alpr.py`
- `powershell ../scripts/harness_check.ps1 -Service AI`
