# ALPR 03 — Nhận dạng ký tự (OCR Engine)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Tầng 2: từ ảnh crop biển số (có thể nghiêng, lóa, tối, mờ) → **chuỗi ký tự + độ tin cậy**.

Thiếu nó: chỉ có ảnh, không có dữ liệu để so khớp với CSDL xe.

---

## 2. Cơ chế

### 2.1 Chuỗi ưu tiên backend — 5 tầng

`ai_service/ocr_engine.py:74-153`:

| # | Backend | Điều kiện | Ghi chú | Dòng |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `fast_plate_ocr` | `backend ∈ {auto, fast_plate_ocr}` | ONNX CCT-S v2, comment ghi "~7-18ms/biển" | `:77-108` |
| 2 | `lprnet` | `backend ∈ {auto, lprnet}` | `LPRNetRecognizer`, cần `is_ready` | `:111-123` |
| 3 | `paddle` | `backend ∈ {auto, paddle}` | `PaddleOCR(use_angle_cls=True)` | `:125-134` |
| 4 | `easyocr` | `backend ∈ {auto, easyocr}` | `easyocr.Reader(['en'])` | `:136-150` |
| 5 | `heuristic_mock` | không cái nào khởi tạo được | Chế độ kiểm thử | `:152-153` |

Nếu chỉ định backend cụ thể mà khởi tạo lỗi → **ném exception** (không fallback im lặng) (`:107-108,122-123,133-134,149-150`).

### 2.2 Allowlist ký tự

`ocr_engine.py:67`: `"0123456789ABCDEFGHKLMNPQRSTUVWXYZ.- "` — bỏ `I`, `J`, `O`, `W`, `Y` (dễ nhầm với `1`, `0`, ...). `[CẦN XÁC NHẬN]` lý do chính xác từng ký tự bị loại.

### 2.3 `_run_fast_plate_ocr()` — xử lý màu

`ocr_engine.py:169-189`:

- Đọc `config.image_color_mode` (`:175`).
- Nếu `gray` → `BGR2GRAY`; ngược lại `BGR2RGB` (`:176-179`).
- `run_one(inp, return_confidence=True, remove_pad_char=True)` (`:181`).
- Bỏ `_`, upper (`:182`).
- `avg_conf = mean(char_probs[:len(plate_str)])` (`:183-188`).

### 2.4 Khử lóa đèn pha — `reduce_headlight_glare()`

`ocr_engine.py:206-242`:

| Bước | Chi tiết | Dòng |
| :--- | :--- | :--- |
| Phát hiện | HSV, `V >= 235` | `:217-219` |
| Tỷ lệ lóa | `glare_ratio = sum(mask) / size` | `:220` |
| Ngưỡng kích hoạt | `glare_ratio > 0.05` (5%) | `:223` |
| Gamma | `1.8` nếu `> 0.20`, ngược lại `1.4` | `:225` |
| LUT | `((i/255)^(1/gamma)) * 255` | `:226-228` |
| Tophat/Blackhat | kernel `3×3` | `:232-236` |
| Trả về | ảnh xám 3 kênh | `:238` |

### 2.5 CLAHE — `enhance_contrast_clahe()`

`ocr_engine.py:244-274`:

1. Gọi `reduce_headlight_glare()` trước (`:255`).
2. Chuyển LAB, tách kênh L (`:257-258`).
3. Nếu `mean_l < 65` → gamma `0.65` (nếu `< 40`) hoặc `0.80` (`:261-265`).
4. `createCLAHE(clipLimit=2.8, tileGridSize=(8,8))` (`:267`).
5. Merge lại, chuyển về BGR (`:270-272`).

### 2.6 Nắn phối cảnh — `rectify_perspective()`

`ocr_engine.py:276-…`: Canny `50/200`, lấy 5 contour lớn nhất, `approxPolyDP(0.02*peri)`, nếu 4 điểm → `_order_points` + warp. Docstring: "Triệt tiêu góc nghiêng lắp đặt 15°-20°".

### 2.7 Fallback EasyOCR lazy

`ocr_engine.py:155-167`: chỉ khởi tạo khi cần, `gpu=False`, tôn trọng `enable_fallback`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| FastPlateOCR ưu tiên số 1 | Comment: "Ưu tiên cao nhất: fast-plate-ocr (ONNX Runtime CCT-S v2, ~7-18ms/biển)" | `ocr_engine.py:76` |
| LPRNet thứ 2 | Comment: "Mạng LPRNet chuyên dụng Biển số Việt Nam" | `ocr_engine.py:110` |
| PaddleOCR thứ 3 | Comment: "use_angle_cls=True tự động xoay hướng văn bản" | `ocr_engine.py:128` |
| EasyOCR thứ 4 | `[CẦN XÁC NHẬN]` — không có comment; `AGENTS.md` mục 0 cảnh báo không dùng EasyOCR tiếng Anh tổng quát | `ocr_engine.py:136-150`; `AGENTS.md` mục 0 |
| Ngưỡng lóa `V >= 235` | `[CẦN XÁC NHẬN]` — không có comment cho con số | `ocr_engine.py:219` |
| Gamma `1.8` / `1.4` | `[CẦN XÁC NHẬN]` — không có comment | `ocr_engine.py:225` |
| `clipLimit=2.8` | `[CẦN XÁC NHẬN]` — không có comment | `ocr_engine.py:267` |
| Allowlist bỏ `I/J/O/W/Y` | `[CẦN XÁC NHẬN]` — comment chỉ ghi "Loại bỏ chữ thường, dấu ngoặc, ký tự lạ" | `ocr_engine.py:66-67` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| EasyOCR là backend cuối | `AGENTS.md` mục 0 nói rõ **không** dùng EasyOCR tiếng Anh tổng quát cho biển VN — nhưng code vẫn để nó ở tầng 4 | `ocr_engine.py:136-150`; `AGENTS.md` mục 0 |
| `heuristic_mock` im lặng | Nếu cả 4 backend lỗi, `backend_name = 'heuristic_mock'` — pipeline vẫn chạy nhưng kết quả vô nghĩa | `ocr_engine.py:152-153` |
| `reduce_headlight_glare` trả ảnh xám | Khi có lóa, trả `GRAY2BGR` (`:238`) — mất thông tin màu, ảnh hưởng `determine_plate_color()` | `ocr_engine.py:238` |
| `except Exception: return image` | Cả 3 hàm xử lý ảnh đều nuốt lỗi và trả ảnh gốc — lỗi OpenCV không bao giờ nổi lên | `ocr_engine.py:241-242,273-274` |
| `avg_conf = 0.0` khi không có `char_probs` | Nếu model không trả `char_probs`, confidence = 0 → bị coi là đọc kém dù chuỗi đúng | `ocr_engine.py:187-188` |
| `pass3_invoked` / `pass3_rescued` | Được tăng ở `:549` / `:567` và **in ra log** ở `:571` (`[OCR PASS3] invoked=… rescued=…`); có test khoá giá trị (`test_alpr.py:186-218`) | `ocr_engine.py:63-64,549,567,571` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test OCR | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Số backend | 5 | `ocr_engine.py:74-153` |
| Model FastPlateOCR | `cct-s-v2-global-model` | `ocr_engine.py:49` |
| Allowlist | 33 ký tự | `ocr_engine.py:67` |
| Ngưỡng lóa | `V >= 235`, kích hoạt khi `> 5%` | `ocr_engine.py:219,223` |
| CLAHE | `clipLimit=2.8`, `tile 8×8` | `ocr_engine.py:267` |
| Gamma tối | `0.65` (<40) / `0.80` (<65) | `ocr_engine.py:263` |

---

## 6. Giới hạn

1. **Chưa đo** độ chính xác từng backend trên dữ liệu thực địa. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** comment "~7-18ms/biển" có đo thực tế hay chỉ là ước lượng. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** vì sao vẫn giữ EasyOCR ở tầng 4 khi `AGENTS.md` cấm. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho `reduce_headlight_glare` với ảnh lóa thật. `[CẦN XÁC NHẬN]`
5. **Đã xác nhận** `pass3_invoked` / `pass3_rescued` được in log ở `ocr_engine.py:571` và có test khoá (`test_alpr.py:186-218`).
