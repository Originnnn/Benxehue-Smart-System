# QUY CHUẨN CỤC BỘ — AI VISION & ALPR (`ai_service/`)

> Kế thừa toàn bộ quy chuẩn từ [AGENTS.md](../AGENTS.md) ở thư mục gốc.
>
> Số liệu đo hiện hành: [docs/reports/PROJECT_FACTS.md](../docs/reports/PROJECT_FACTS.md) (máy sinh) · số AI: [docs/AI_SERVICE_EVAL.md](../docs/AI_SERVICE_EVAL.md) — không chép số cứng vào quy định.

## Chuyên gia Bắt buộc
- Trước khi thiết kế, tinh chỉnh hoặc sửa code trong `ai_service/` (YOLO, LPRNet, `fast-plate-ocr`, `PlateParser`, `VehicleTracker`, `roi_zone`, `stream_server`), **BẮT BUỘC kích hoạt skill `bxh-alpr-vision`** (tại `../.agents/skills/bxh-alpr-vision/SKILL.md`).

## 5 Quy tắc Bất biến tại `ai_service/`
1. **Chuẩn Thương mại Production-Grade**: Nghiêm cấm dùng thư viện generic "đồ chơi" hoặc mock fallback để qua mặt test; hướng tới **mục tiêu** ≥98%–99.5% cho biển số Việt Nam — đây là **MỤC TIÊU, chưa phải kết quả đã đạt**; kết quả đo hiện hành: holdout 93.50% mAP / 93.62% recall (47 ảnh / 17 xe), 3-seed 87.80% ± 6.65 ([docs/AI_SERVICE_EVAL.md](../docs/AI_SERVICE_EVAL.md), [docs/reports/PROJECT_FACTS.md](../docs/reports/PROJECT_FACTS.md)).
2. **Tuân thủ Thông tư 24/2023/TT-BCA**: `PlateParser` cấm chữ cái `I, O, Q, J, W`, kiểm tra `VALID_PROVINCE_CODES`; dedup không được tráo chữ cái↔chữ cái (`75C` ≠ `75D`).
3. **Bảo toàn Two-Zone ROI & Anti-Tailgating**: Giữ nguyên phân tách `detection_roi` vs `trigger_zone`, `reject_retreating`, `require_forward_motion`, và theo dõi cả `all_vehicles` không thấy biển để bắt bám đuôi.
4. **An toàn Thiết bị GPU/CPU**: Mọi nạp model ONNX/PyTorch phải đi qua `device_utils.py` để đảm bảo tự fallback về CPU nếu CUDA/DirectML gặp sự cố.
5. **Chống mất sự kiện Edge**: Giữ nguyên cơ chế ký HMAC `X-Gate-Signature` và hàng đợi offline SQLite. DB mặc định nằm NGOÀI web root tại `ai_service/data/offline_queue/edge_offline_alpr_<camera_code>.db`, đường dẫn ghi đè bằng env `ALPR_OFFLINE_DB_DIR` (hoặc key cùng tên trong `kiosk_rental/.env`); tuyệt đối không ghi vào `kiosk_rental/public/snapshots/` (Nginx đã chặn `.db/.db-wal/.db-shm/.sqlite/.sqlite3`).

## Lệnh kiểm chứng nhanh (chạy trong `ai_service/`)
- `python -m unittest test_alpr.py`
- `powershell ../scripts/harness_check.ps1 -Service AI`

## 6. Biến môi trường & Chính sách vận hành (cập nhật Gói A/B)
- `ALPR_ALLOW_MOCK` (mặc định 0): chỉ 1 mới cho phép mock fallback + WARNING; production phải fail-fast.
- `ALPR_OFFLINE_DB_DIR` (mặc định `ai_service/data/offline_queue`): DB offline ngoài web root.
- `ALPR_OFFLINE_MAX_EVENT_AGE_SEC` (mặc định 300): TTL chống replay event cũ; quá TTL -> dead-letter `expired_ttl`, KHÔNG POST.
- `ALPR_ENABLE_EASYOCR_FALLBACK` (mặc định 0): tránh F2-BUG-01 freeze 11-14s; chỉ 1 mới preload EasyOCR trong `__init__`.
- `ALPR_STATIONARY_FALLBACK_HITS` (mặc định 6): số lần xe đứng chờ trong trigger_zone trước khi phát UNVERIFIED.
- `ALPR_FRAME_MAX_AGE_SEC` (mặc định 5): bỏ frame HTTP snapshot trùng ETag/già hơn ngưỡng; camera offline (503) → không xử lý frame, không coi là làn trống.
- `GATE_DEVICE_KEYS_JSON` (client): map `{camera_code: key}`; ký HMAC `sha256=HMAC(key, "{ts}.{nonce}.{raw_body}")` + `X-Gate-Timestamp` + `X-Gate-Nonce` + `X-Gate-Device-Code`; KHÔNG gửi `X-Gate-Api-Key` (tolerance backend ≤30s).
- Consensus: `min_avg_conf=0.78` + `min_weighted_score` + frame_key dedupe; `high_conf_fast_trigger` đã xoá (không emit 1 phiếu). `is_retreating` dùng `max_anchor_y`; remnant chỉ khi overlap/quỹ đạo với track đã chốt.

## 7. Bất biến Hàng đợi Offline & Gating
- `offline_camera_events`: chỉ DELETE khi HTTP 2xx; 408/429/5xx/RequestException giữ row; 4xx khác -> `offline_camera_events_dead_letter` (không chặn row sau). WAL + busy_timeout=5000; không flush đồng bộ trong luồng frame.
- Tailgating: y tăng về phía barie => xe TRƯỚC có `bbox[3]` lớn hơn. Mặc định chỉ xe SAU bị gắn cờ; xe trước chỉ bị gắn khi xe sau KHÔNG có biển AND dính sát/chồng mép (`has_occluded_tailgater`).
- Xe đứng chờ trong trigger_zone (không lùi) quá `ALPR_STATIONARY_FALLBACK_HITS` -> UNVERIFIED (MANUAL_REVIEW_REQUIRED).
- Đánh giá: `evaluate.py`/`train_yolo.py` fail-fast khi thiếu weights/ultralytics/metric key; KHÔNG sinh số liệu giả.

