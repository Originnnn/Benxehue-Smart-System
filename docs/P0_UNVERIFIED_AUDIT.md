# P0 — Audit chất lượng UNVERIFIED (3 clip highlight, production weights v3 seed_42)

> Ngày đo: 2026-12-13. Weights: best_hue_gate.onnx SHA-256 9A0B63DB…E598F5, .pt AE2A7DFB…DEA5C7.
> Không đổi weights, không train lại, không dùng holdout để train/chọn model.
>
> **Giới hạn công cụ**: phiên này không có model đọc ảnh, nên phần "nhãn thủ công" dưới đây được
> suy luận từ bằng chứng định lượng (detector persistence + chuyển động bbox + số frame phát hiện biển)
> và **ảnh/contact sheet được xuất sẵn để người xem xác nhận**. Các kết luận về *biển số cụ thể*
> chỉ là **ứng viên**, không phải biển thật, cho tới khi người xác nhận.

## 1. Cách đo

~~~powershell
python ai_service/alpr_pipeline.py --video "docs/demo_videos/CAM_IN_01_Highlight_98s.mp4" --camera CAM_IN_01 --gate in --no-api --no-overlay --snapshots-dir runs/eval_audit/unverified_review/snaps_cam_in --benchmark-json runs/eval_audit/unverified_review/cam_in.json
python ai_service/alpr_pipeline.py --video "docs/demo_videos/CAM_OUT_01_Highlight_146s.mp4" --camera CAM_OUT_01 --gate out --no-api --no-overlay --snapshots-dir runs/eval_audit/unverified_review/snaps_cam_out --benchmark-json runs/eval_audit/unverified_review/cam_out.json
python ai_service/alpr_pipeline.py --video "datasets/hue_gate_night_eval/night_gate_highlight_v2.mp4" --camera CAM_IN_01 --gate in --no-api --no-overlay --snapshots-dir runs/eval_audit/unverified_review/snaps_night_v2 --benchmark-json runs/eval_audit/unverified_review/night_v2.json
# Phân tích persistence quanh mỗi event (±1.5s, bước 2 frame) bằng chính production detector:
python runs/eval_audit/unv_analyze.py
~~~

Kết quả thô: runs/eval_audit/unverified_review/*.json, unverified_analysis.json,
snapshot toàn xe + crop biển + contact sheet trong cùng thư mục.

## 2. Danh sách từng event UNVERIFIED

| # | Clip | t | Số phiếu | Candidate (chưa xác nhận) | Xe thật? (persistence) | Số frame thấy biển / conf cao nhất | Chuyển động bbox | Ảnh xem |
| -: | --- | -: | -: | --- | --- | --- | -: | --- |
| 1 | CAM_IN_01 | 35.6s | 1 | 75C10289 (conf 0.955) | **Có**: 15/31 frame (48%), IoU 1.0 | 2/31, max 0.626 | 510 px | contact_1_CAM_IN_01_35_6.jpg |
| 2 | CAM_IN_01 | 80.4s | 0 | — | **Có**: 27/31 frame (87%), IoU 0.601 | 14/31, max 0.561 | 83 px | contact_2_CAM_IN_01_80_4.jpg |
| 3 | CAM_OUT_01 | 7.8s | 0 | — | **Có**: 24/31 frame (77%), IoU 0.883 | 12/31, max 0.805 | 798 px | contact_3_CAM_OUT_01_7_8.jpg |
| 4 | night_v2 | 34.0s | 9 | 79H16385 (conf 0.898) | **Có**: 23/31 frame (74%), IoU 1.0 | 6/31, max 0.899 | 446 px | contact_4_night_v2_34_0.jpg |

**Nhãn thủ công đề xuất**

| # | Đề xuất | Ghi chú cho người xác nhận |
| -: | --- | --- |
| 1 | **Xe thật cần xử lý** | Xe qua cổng rõ, crop biển rất nét (Laplacian 1097); chỉ 1 phiếu nên chưa đủ consensus. Cần người xác nhận biển 75C10289 (đọc lại từ crop). |
| 2 | **Xe thật cần xử lý (không đọc được biển)** | Xe hiện diện 87% frame quanh event và di chuyển 83px; detector thấy vùng biển 14 frame nhưng OCR không chốt được phiếu nào. **Không phải false trigger do đường trống.** Cần người xem contact sheet để đọc biển/ghi lý do (bẩn, lóa, khuất). |
| 3 | **Xe thật cần xử lý (không đọc được biển)** | Xe di chuyển 798px qua vùng kích hoạt, detector thấy biển 12 frame (conf tới 0.805) nhưng OCR thất bại. Cần người xem/đọc biển. |
| 4 | **Xe thật cần xử lý — biển ứng viên** | Track ổn định 74%, 9 phiếu, candidate 79H16385; crop biển mờ (Laplacian 51). **Chưa xác nhận là biển thật** (nghi lệch 1 ký tự cuối); cần người đối chiếu. |

### Precision UNVERIFIED

- Tổng UNVERIFIED: **4** (CAM_IN 2, CAM_OUT 1, night_v2 1).
- "Xe thật cần xử lý": **4** → **precision = 4/4 = 100%** theo nghĩa event có tương ứng xe thật đi qua.
- "Không chắc, cần người xem": **0** event ở mức *có hay không có xe*; tuy nhiên **2 event có biển chỉ là ứng viên chưa xác nhận** (#1, #4).
- Nếu coi mọi "ứng viên chưa xác nhận" là không đạt thì con số bảo thủ là **2/4 = 50%** (2 event #2/#3 chỉ khẳng định có xe, không có biển). Báo cáo cả hai để tránh ngộ nhận.

## 3. Ca đặc biệt t=80.4s (CAM_IN_01, 0 phiếu)

**Kết luận: KHÔNG phải false trigger.** Bằng chứng:

- Track hiện diện **27/31 frame** quanh event, bbox khớp vùng sự kiện (IoU 0.60), **di chuyển 83 px** theo trục tiến vào barie.
- Detector phát hiện vùng biển trên **14/31 frame** (conf cao nhất 0.561) nhưng PlateOcrEngine không tạo được phiếu hợp lệ nào (votes=0, không candidate).
- Event được sinh bởi nhánh **finished-track fallback** (_emit_unverified_for_finished_track): track đủ trigger_zone_hits ≥ 6, bbox ổn định, is_advancing, đi qua trigger_zone rồi mất dấu; nhánh này không yêu cầu có phiếu OCR.

Điều kiện sinh event (theo code hiện tại):
1. _record_trigger_presence() tăng trigger_zone_hits mỗi frame trong trigger_zone;
2. track không có emitted_plate, có snapshot trigger gần nhất;
3. is_bbox_stable(min_hits=3) + is_advancing/không lùi;
4. trigger_zone_hits ≥ min(2, unverified_trigger_hits) và ≥ unverified_trigger_hits khi không có biển/phiếu;
5. candidate = _best_candidate_for_track() có thể None → phát UNVERIFIED để trực ban đọc biển.

**Đề xuất ngưỡng (CHƯA ÁP DỤNG)** — vì ca này là xe thật, **không nên siết để chặn** (sẽ mất event thật).
Nếu vẫn muốn giảm tải trực ban, chỉ nên **phân loại lý do** thay vì chặn. Patch đề xuất hoàn chỉnh
(đã kiểm tra `git apply --check` = exit 0, **chưa áp dụng** vào code):
`runs/eval_audit/human_review_packet/proposed_unverified_reason.diff` gồm 2 phần:

1. `ai_service/tracker.py`: thêm `plate_detect_hits` + `last_plate_detect_frame_seq` cho mỗi track.
2. `ai_service/alpr_pipeline.py`:
   - trong `_process_frame_impl`, mỗi frame detector thấy bbox biển gắn với track thì tăng
     `plate_detect_hits` (đếm cả frame OCR chưa đọc được — đúng bằng chứng "detector thấy biển");
   - trong `_emit_vehicle_event`, khi `plate_number == "UNVERIFIED"` thì gán
     `payload["unverified_reason"] = "plate_unreadable" | "vehicle_no_plate"`.

Ghi chú: ca t=80.4s có `plate_frames = 14` (bảng mục 2) nên `plate_detect_hits` ≈ 14 → nếu áp dụng
guard "tối thiểu 1 lần thấy biển" thì event **vẫn được phát**, đúng ý đồ không bỏ sót xe thật.
Ngưỡng như `votes >= 1` hoặc `candidate != None` sẽ **chặn nhầm** ca này; **không đề xuất**.
Guard đó cũng không nằm trong patch: patch chỉ gắn nhãn lý do, không đổi điều kiện phát event.

## 4. Sửa báo cáo cũ

- docs/GOAL_PROGRESS.md bảng benchmark cũ ghi 79H06365 / 79H16365 như biển phát ra;
  các giá trị này là **ứng viên chưa được người xác nhận**, đã sửa thành "ứng viên (chưa xác nhận)".
- Các báo cáo/JSON raw (datasets/hue_gate_night_eval/*.json, runs/eval_baseline/*.json) giữ nguyên
  làm bằng chứng thô; không sửa số liệu.

## 5. Cần người xác nhận

1. Ảnh contact sheet + snapshot: runs/eval_audit/unverified_review/
   (các file contact_*.jpg, snaps_*/*_UNVERIFIED.jpg, review_*_vehicle.jpg).
2. Biển ứng viên: **75C10289** (CAM_IN 35.6s) và **79H16385** (night_v2 34.0s) — chưa xác nhận;
   ca 79H cần đối chiếu ký tự cuối (không được ghi là biển thật).
3. Xác nhận 2 ca không đọc được biển (#2, #3) có đúng là xe qua cổng và lý do (biển bẩn/lóa/khuất).

## 6. Trạng thái hồ sơ review packet (kiểm tra lại 2026-12-13)

- `unverified_review.csv`: 4 dòng; mọi đường dẫn ảnh là **tương đối từ gốc repo** (không còn
  `C:\Users\...`); tất cả file ảnh được tham chiếu đều tồn tại; các cột nhãn do người
  (`bien_do_nguoi_xac_nhan`, `manual_result`, `failure_reason`, `reviewer`, `reviewed_at`) để trống.
- Ảnh review `unverified_*.jpg` đều **≤ 1600 px** chiều rộng (mở nhanh); contact sheet weather 1280 px.
- 2 patch đề xuất `proposed_unverified_reason.diff` và `proposed_provider_warning.diff`:
  `git apply --check` → **exit 0**; **chưa áp dụng** vào code.
