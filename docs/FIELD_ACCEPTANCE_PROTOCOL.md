# PROTOCOL NGHIỆM THU THỰC ĐỊA 200 LƯỢT XE — AI SERVICE (KẾ HOẠCH, CHƯA CHẠY)

> Mục tiêu: có bằng chứng thực địa cho độ chính xác ALPR trước khi tuyên bố vận hành production.
> Tài liệu này là **kế hoạch**; chưa có số liệu thực địa nào trong repo. Không dùng số val/holdout
> để thay cho nghiệm thu thực địa.

## 1. Phân tầng mẫu (tối thiểu 200 lượt xe qua cổng)

| Tầng | Tối thiểu | Ghi chú |
| --- | ---: | --- |
| Ban ngày (07:00–17:00) | 80 | đủ loại xe: xe khách, tải, con |
| Ban đêm (18:00–22:00, có đèn pha) | 80 | bắt buộc có clip/ảnh |
| Mưa / thời tiết xấu | 40 | nếu mùa khô không có mưa: ghi rõ **không đạt tầng mưa**, không thay bằng tầng khác |

Mỗi lượt = một xe thực tế đi qua vùng kích hoạt barie (có thể chọn ngẫu nhiên theo khung giờ).
Không chọn lọc xe dễ đọc biển.

## 2. Ground truth (nhãn thật)

1. Tại bốt, 2 người độc lập ghi biển thật vào phiếu (hoặc nhập Google Sheet) + chụp ảnh điện thoại
   toàn xe và biển; đối chiếu với phiếu xe/RFID nếu có.
2. Bất đồng ký tự → xem lại ảnh + clip, chốt bởi trực ban; ghi rõ ai chốt.
3. Mỗi lượt lưu: `session_id`, thời gian, camera/gate, biển ground-truth, loại xe, điều kiện (ngày/đêm/mưa),
   `detected_plate` của hệ thống, `confidence`, `votes`, `tailgating`, `snapshot_path`, `plate_crop_path`,
   `event_id` Laravel, hành động barie thực tế.
4. Ảnh hệ thống (snapshot + crop) phải giữ nguyên, không chỉnh sửa; lưu theo ngày.

## 3. Tiêu chí ĐẠT / TRƯỢT

### 3.1. Chỉ số chính (auto-confirm, không tính UNVERIFIED)

- **Precision auto** = số event auto-confirm đúng biển / tổng event auto-confirm.
- **Recall thực địa** = số lượt có biển đọc đúng / tổng lượt ground-truth có biển đọc được.
- **False-open** = số lần barie mở tự động khi ground-truth không khớp biển/xe (đặc biệt nguy hiểm).

| Kết quả | Điều kiện |
| --- | --- |
| **ĐẠT** | Precision auto ≥ 98.0%; false-open = 0; ≥ 200 lượt đủ tầng (hoặc ghi rõ thiếu mưa) |
| **ĐẠT CÓ ĐIỀU KIỆN** | Precision auto 95.0–97.9%; false-open = 0; có kế hoạch cải thiện + chạy lại |
| **TRƯỢT** | Precision auto < 95.0% **hoặc** false-open > 0 **hoặc** < 150 lượt hợp lệ |

### 3.2. UNVERIFIED (bắt buộc báo cáo riêng)

- UNVERIFIED **không** tính vào precision auto và không tính là false-open.
- **UNVERIFIED precision** = số UNVERIFIED tương ứng xe thật / tổng UNVERIFIED (đã đo sơ bộ = 4/4 trên 3 clip,
  xem `docs/P0_UNVERIFIED_AUDIT.md`).
- **Thời gian xử lý trung bình** một UNVERIFIED (từ lúc phát đến khi trực ban chốt).
- Ngưỡng vận hành đề xuất: tỷ lệ UNVERIFIED ≤ 10% tổng lượt; nếu cao hơn, phải phân loại nguyên nhân
  (biển bẩn/lóa/khuất/không có biển) trước khi tăng ngưỡng.

## 4. Công thức & cách thu thập

- Xuất CSV từ Laravel `vehicle_events` theo khoảng thời gian nghiệm thu, join với phiếu ground-truth theo
  `event_id`/thời gian/plate; kiểm tra thủ công các ca lệch.
- Đếm false-open từ log `GateBarrierService` + camera/barie thực tế (không chỉ từ event AI).
- FPS/latency: lấy từ log pipeline (`processing_fps`, p50/p95) trong suốt buổi đo; không dùng số trên laptop.
- Kết quả lưu: `docs/field_acceptance_YYYYMMDD.csv` + biên bản ký + ảnh mẫu.

## 5. Xử lý ảnh chưa gán nhãn `datasets/hue_gate_weather/` (201 ảnh)

Đã triage tự động bằng production detector (script `runs/eval_audit/triage_weather_unlabeled.py`):

| Split | Đề xuất gán nhãn | Cần người xem | Đề xuất loại |
| --- | ---: | ---: | ---: |
| train (159 ảnh) | 100 | 59 | 0 |
| val (42 ảnh) | 25 | 17 | 0 |
| **Tổng** | **125** | **76** | **0** |

Chi tiết từng file: `docs/hue_gate_weather_unlabeled_triage.csv`.
Quy trình: (1) gán nhãn 125 ảnh “label” trước, kiểm tra chéo 10%; (2) người xem 76 ảnh “review” để quyết
gán nhãn hay loại; (3) **chỉ** đưa vào train sau khi nhãn được duyệt; (4) không đụng holdout.

## 6. Preflight trước buổi đo

1. `python scripts/verify_weights.py` → exit 0 (SHA production v3 seed_42).
2. `harness_check.ps1 -Service AI` PASS; kết nối Laravel `/api/v1/health` OK.
3. `ai_service/data/offline_queue/` sạch (0 row) và `kiosk_rental/public/snapshots/` đủ dung lượng.
4. Đồng hồ NTP hai máy khớp (HMAC timestamp); API key/relay token đúng.
5. Ghi lại commit/ngày, phiên bản weights (SHA), cấu hình ROI tại thời điểm đo.

## 7. Mẫu báo cáo cuối buổi

- Số lượt theo tầng, số auto-confirm, số UNVERIFIED, số false-open.
- Precision auto, recall, UNVERIFIED precision, thời gian xử lý UNVERIFIED, FPS p50/p95.
- Danh sách ca sai (ảnh + biển thật + dự đoán + nguyên nhân).
- Kết luận ĐẠT/ĐẠT CÓ ĐIỀU KIỆN/TRƯỢT theo mục 3.
- Chữ ký: trực ban + kỹ thuật + đại diện bến xe.