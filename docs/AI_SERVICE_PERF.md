# AI SERVICE PERFORMANCE — điều tra FPS & ngân sách hiệu năng (2026-12-13)

> Mục tiêu: giải thích chênh lệch FPS giữa venv sạch (~5,1 FPS) và dev (14–18 FPS), xác định provider/phiên bản
> và ngân sách FPS tối thiểu cho tracker/voting. Không đổi weights, không train lại.

## 1. Provider & môi trường thực tế

| Môi trường | Python | onnxruntime module | `get_available_providers()` | Detector session | OCR session (`LicensePlateRecognizer.model`) | cv2 / threads |
| --- | --- | --- | --- | --- | --- | --- |
| Dev | 3.14.2 | 1.24.4 | Dml, CPU | Dml, CPU | Dml, CPU | 5.1.0 / 12 |
| venv sạch (TEMP) | 3.14.2 | 1.24.4 | Dml, CPU | Dml, CPU | Dml, CPU | 5.1.0 / 12 |
| venv Python 3.12.16 (TEMP) | 3.12.16 | 1.24.4 | Dml, CPU | Dml, CPU | Dml, CPU | 5.1.0 / 12 |

**Không hề rơi về CPU** ở bất kỳ môi trường nào: detector/plate/OCR đều nạp `DmlExecutionProvider`
trước `CPUExecutionProvider`; `onnxruntime-directml==1.24.4` là gói cung cấp provider.

## 2. Profiling từng giai đoạn (cùng clip `night_gate_highlight_v2.mp4`, stride=4, 160 frame xử lý)

| Giai đoạn (ms / frame xử lý) | Dev 3.14 | venv 3.14 |
| --- | ---: | ---: |
| Đọc/giải mã video (gồm cả frame bị skip) | 29.8 | 33.7 |
| **Tổng `process_frame()`** | **90.2** | **89.7** |
| ├─ `detector.detect()` (vehicle + plate YOLO) | 66.8 | 68.8 |
| ├─ `tracker.update()` | 0.3 | 0.3 |
| ├─ `ocr_engine.recognize()` (40 lần gọi) | 22.7 | 20.3 |
| └─ Phần overhead còn lại trong `process_frame()` (tổng − 3 mục con) | 0.4 | 0.3 |
| Tổng / frame xử lý (decode + `process_frame()`) | ~120 | ~123 |
| FPS đo được | 8.33 | 8.10 |

- Cách đọc bảng: `process_frame()` **tổng** là 90.2 (Dev) / 89.7 ms (venv); phần overhead còn lại
  (logic pipeline, overlay, color classifier, voting…) chỉ ~0.4 / 0.3 ms — tức **~99,6% thời gian
  `process_frame()` là 3 phép suy luận/tracking** (detector 74%, OCR 25%, tracker <1%).
- Tỷ lệ trên **tổng thời gian mỗi frame xử lý**: detector ~56%, OCR ~19%, tracker <1%,
  decode video ~25%, overhead pipeline ~0,3%.
- FPS end-to-end 8.33 / 8.10 đo trong phiên profiling bằng chính `profile_pipeline_actual.py`;
  các lần chạy `--benchmark-json` độc lập (khác điều kiện tải) nằm ở `runs/eval_audit/bench_*.json`
  (5,0–6,7 FPS khi có tải nền; 17,6 FPS khi máy rảnh).
- Không có giai đoạn nào lệch >10% giữa 2 môi trường → **không có lỗi môi trường venv**.

## 3. Vì sao trước đó dev 14–18 FPS còn venv ~5,1 FPS?

Đây là **nhiễu do tải ngoài**, không phải venv:

- 15:35–15:40 (trước tải): dev đạt **17.58 / 17.64 FPS** trên cùng clip.
- Từ **15:46**, tiến trình game `TFTClient-Win64-Shipping` (PID 18468) chạy nền:
  đo lúc điều tra cho thấy **~14,4 giây CPU / 3 giây thực** (~4,8 core) và **46,4% GPU 3D**;
  CPU tổng 74–82%. Brave cũng dùng 21,7% GPU decode video.
- Đo luân phiên cùng lúc sau đó: dev 3.14 = **5,36 / 6,24 FPS**, venv 3.14 = **5,73 / 5,89 FPS**,
  Python 3.12 = **6,38 / 5,03 FPS**; chênh lệch giữa các môi trường nằm trong nhiễu, không có môi trường nào
  nhanh/chậm hệ thống.
- Kết luận: chênh lệch 14–18 vs 5 FPS là do **tải CPU/GPU của game + ứng dụng nền**, không do Python/venv/
  provider. Muốn đo lại công bằng: đóng game/ứng dụng nền rồi chạy lại `--benchmark-json`.

## 4. Python 3.12 so với 3.14

| Kiểm tra | Python 3.14.2 (dev + venv) | Python 3.12.16 (venv TEMP) |
| --- | --- | --- |
| Cài `requirements-lock.txt` | pip phải build source một số gói (rất chậm); `uv pip` nhanh | Cài nhanh, đủ wheel |
| `python -m unittest test_alpr.py` | 127/127 PASS | **127/127 PASS** |
| Provider DirectML | Có | Có |
| Benchmark night_v2 | 5–6 FPS (đang có tải ngoài) | 6,7 FPS (cùng điều kiện) |

**Đề xuất version chuẩn cho lock/deploy: Python 3.12.x (đã kiểm 3.12.16)** — cùng lock, cùng provider,
nhiều wheel chính thức, tránh phải build source như 3.14. Dev có thể giữ 3.14.2, nhưng CI/Edge service nên 3.12.x.

## 5. Ngân sách hiệu năng (xe trong trigger_zone, stride=4)

Đo dwell thực tế bằng chính pipeline + `roi_config.json` (3 clip highlight):

| Clip | Số track qua trigger | Dwell min / median / max (s) | Frame @5 FPS (min–max) | Frame @15 FPS (min–max) | Track đủ 6 frame @5 FPS |
| --- | ---: | --- | --- | --- | ---: |
| CAM_IN_01 | 5 | 4.8 / 11.2 / 23.2 | 24–116 | 72–348 | 5/5 |
| CAM_OUT_01 | 11 | 3.2 / 6.4 / 10.8 | 16–54 | 48–162 | 11/11 |
| night_v2 | 2 | 5.4 / 5.4 / 5.4 | 27 | 81 | 2/2 |

Yêu cầu thuật toán: `min_votes=2` (auto-confirm) và `unverified_trigger_hits=6`. Ở 5 FPS, mọi track
quan sát được đều có **≥16 frame trong zone** → **đủ cho tracker/bỏ phiếu** trên 3 clip mẫu.

**Nhưng ngân sách vận hành**: live loop mặc định `--interval 0.10s` (≈10 frame/giây) và camera 20 FPS/stride=4
cần tối thiểu **5 FPS xử lý** chỉ để bắt kịp; đo dưới tải hiện tại 5–6 FPS → **không còn biên an toàn**, dễ
tích lũy độ trễ/backlog. Khuyến nghị: **mục tiêu ≥10 FPS xử lý (2× nominal)**, cảnh báo khi tụt <6 FPS;
ở 15 FPS thì dư biên (81–348 frame trong zone).

Kết luận: **5 FPS đủ về mặt thuật toán (votes/tracker) nhưng KHÔNG đủ cho vận hành realtime 24/7**;
cần 10–15 FPS hoặc tăng interval/stride có kiểm soát.

## 6. Cảnh báo provider khi khởi động (đề xuất, chưa áp dụng)

Hiện pipeline đã in `Device=... [provider]`; chưa có cảnh báo fail-loud nếu người dùng yêu cầu GPU nhưng
provider thực tế là CPU. Đề xuất diff (không áp dụng trong vòng này) nằm tại
`runs/eval_audit/human_review_packet/proposed_provider_warning.diff`.
Diff đã được kiểm tra `git apply --check` → **exit 0** (2026-12-13), **chưa áp dụng** vào code:
cảnh báo khi `device=auto/gpu` nhưng detector hoặc OCR thực tế chạy `CPUExecutionProvider`
(fail-loud để không âm thầm mất FPS trên edge).
