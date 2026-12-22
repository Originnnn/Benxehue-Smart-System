# ALPR 08 — Chọn thiết bị & Execution Provider (Device & Provider)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Cho phép cùng một bộ mã chạy trên nhiều cấu hình phần cứng khác nhau (máy có GPU NVIDIA, GPU Intel/AMD qua DirectML, hay chỉ CPU) mà **không cần sửa code**. Tự chọn Execution Provider tốt nhất có sẵn và fallback CPU khi lỗi.

Thiếu nó: phải build riêng cho từng máy trạm; hoặc tệ hơn — crash khi GPU không đủ VRAM.

---

## 2. Cơ chế

### 2.1 Giá trị hợp lệ

`ai_service/device_utils.py:18`: `{"auto", "gpu", "cuda", "dml", "cpu"}`.

`normalize_device_preference()` (`:36-40`): đọc `ALPR_DEVICE` env nếu tham số `None`; giá trị lạ → `auto`.

### 2.2 Thứ tự ưu tiên GPU

`device_utils.py:19-25`:

| # | Provider | Nhãn |
| :--- | :--- | :--- |
| 1 | `CUDAExecutionProvider` | GPU (CUDA) |
| 2 | `DmlExecutionProvider` | GPU (DirectML) |
| 3 | `ROCMExecutionProvider` | GPU (ROCm) |
| 4 | `CoreMLExecutionProvider` | GPU/ANE (CoreML) |
| 5 | `OpenVINOExecutionProvider` | GPU/NPU (OpenVINO) |
| 6 | `CPUExecutionProvider` | CPU |

### 2.3 `resolve_ort_providers()` — 4 nhánh

`device_utils.py:43-70`:

| Nhánh | Điều kiện | Kết quả | Dòng |
| :--- | :--- | :--- | :--- |
| `cpu` | `pref == 'cpu'` | `["CPUExecutionProvider"]` | `:49-50` |
| Không có onnxruntime | import lỗi | `["CPUExecutionProvider"]` | `:59-60` |
| `dml` | `pref == 'dml'` | `DML` → `CUDA` → phần còn lại | `:62-63` |
| Còn lại | `auto` / `gpu` / `cuda` | theo `_GPU_PROVIDER_PRIORITY` | `:64-65` |

Luôn append `CPUExecutionProvider` nếu có sẵn hoặc nếu danh sách rỗng (`:68-70`).

### 2.4 `_build_session_options()` — đặc thù DirectML

`device_utils.py:73-81`:

- `intra_op_num_threads` nếu được truyền (`:75-76`).
- Nếu `use_dml`: `enable_mem_pattern = False` **và** `execution_mode = ORT_SEQUENTIAL` (`:77-80`).

Comment: "Bắt buộc với DirectML khi chạy nhiều model/tiến trình song song để tránh lỗi cấp phát VRAM".

### 2.5 `create_ort_session()`

`device_utils.py:84-…`: tạo `InferenceSession` với providers đã resolve, fallback CPU nếu lỗi.

### 2.6 Áp dụng trong OCR

`ai_service/ocr_engine.py:81-99`: `resolve_ort_providers(self.device)` → thử khởi tạo `LicensePlateRecognizer` với providers đó; nếu lỗi và không phải CPU → thử lại với `["CPUExecutionProvider"]` (`:87-94`).

### 2.7 Áp dụng trong Detector

`ai_service/detector.py:291-306`: `_load_single_model()` ưu tiên `_OnnxYoloModel` (dùng `create_ort_session`), fallback Ultralytics YOLO với `resolve_torch_device()`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| GPU-first, CPU fallback | Docstring: "Hardware-Agnostic Device Selection & ONNX Runtime Helpers (GPU-First with CPU Fallback)" | `device_utils.py:2` |
| `enable_mem_pattern = False` cho DML | Comment: "Bắt buộc với DirectML khi chạy nhiều model/tiến trình song song để tránh lỗi cấp phát VRAM" | `device_utils.py:78` |
| `ORT_SEQUENTIAL` cho DML | Cùng comment trên | `device_utils.py:80` |
| Thứ tự CUDA trước DML | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì CUDA nhanh hơn nhưng không có tài liệu | `device_utils.py:19-25` |
| `dml` ưu tiên DML trước CUDA | `[CẦN XÁC NHẬN]` — không có comment | `device_utils.py:62-63` |
| Đọc `ALPR_DEVICE` env | `[CẦN XÁC NHẬN]` — không có comment | `device_utils.py:38` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Fallback im lặng | `resolve_ort_providers` trả CPU khi import onnxruntime lỗi — không log, không cảnh báo | `device_utils.py:59-60` |
| `gpu` không đảm bảo GPU | `pref = 'gpu'` vẫn có thể trả `["CPUExecutionProvider"]` nếu máy không có GPU — không báo lỗi | `device_utils.py:64-70` |
| DML cần tắt mem_pattern | Nếu ai đó tạo session DML mà không qua `_build_session_options`, có thể lỗi VRAM | `device_utils.py:77-80` |
| `intra_op_num_threads` mặc định | Không set → ONNX Runtime tự chọn, có thể chiếm hết core CPU | `device_utils.py:75-76` |
| `ALPR_DEVICE` không validate | Giá trị lạ → `auto` im lặng, người vận hành không biết mình gõ sai | `device_utils.py:39-40` |
| Không có test | Chưa thấy test riêng cho `device_utils` | `[CẦN XÁC NHẬN]` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Số provider hỗ trợ | 6 | `device_utils.py:19-33` |
| Số giá trị `device` hợp lệ | 5 | `device_utils.py:18` |
| Env var | `ALPR_DEVICE` | `device_utils.py:38` |
| Test AI tổng | `65/65 passed` | `PROJECT_STATUS.md:23` |
| Python | 3.14.2 | `PROJECT_FACTS.md:112-121` (mục 6) |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** trên máy có GPU thật — `PROJECT_FACTS.md` không ghi cấu hình GPU của máy dev. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** cấu hình PC trạm bến xe (CPU/GPU/RAM) — `PROJECT_STATUS.md:106-116` (mục 10) có câu hỏi mở. `[CẦN XÁC NHẬN]`
3. **Chưa có test** cho `resolve_ort_providers` với danh sách provider giả lập. `[CẦN XÁC NHẬN]`
4. **Chưa đo** chênh lệch tốc độ CPU vs GPU trên model thật. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** `ALPR_DEVICE` có được set trong `.env` production. `[CẦN XÁC NHẬN]`
