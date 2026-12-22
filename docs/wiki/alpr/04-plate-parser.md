# ALPR 04 — Chuẩn hoá & sửa lỗi biển số Việt Nam (Plate Parser)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Chuyển chuỗi thô từ OCR (có thể lẫn logo, dấu chấm, ký tự nhầm) thành **biển số chuẩn Việt Nam** kèm metadata: mã tỉnh, series, số thứ tự, màu biển, layout 1 dòng / 2 dòng.

Thiếu nó: `75C155.9` và `75C-155.90` là hai chuỗi khác nhau, không so khớp được với CSDL.

---

## 2. Cơ chế

### 2.1 Danh mục hợp lệ

`ai_service/plate_parser.py`:

| Hằng | Nội dung | Dòng |
| :--- | :--- | :--- |
| `VALID_PROVINCE_CODES` | **78** mã (đo trực tiếp `len(PlateParser.VALID_PROVINCE_CODES)` = 78) | `:22-30` |
| `VALID_SERIES_LETTERS` | `ABCDEFGHKLMNPSTUVXYZ` (bỏ `I`, `O`, `Q`, `J`, `W`) | `:33` |
| `SPECIAL_TWO_LETTER_SERIES` | 12 series: `LD, DA, MK, NG, QT, NN, CV, CD, MD, KT, HC, RM` | `:34` |
| `LETTER_TO_DIGIT_MAP` | 20 ánh xạ chữ→số | `:37-48` |
| `DIGIT_TO_LETTER_MAP` | 10 ánh xạ số→chữ | `:51-62` |

### 2.2 Regex

`plate_parser.py:67-68`:

- `plate_regex_1`: `^([1-9][0-9])([A-Z])([0-9]{4,5})$` — 1 chữ series.
- `plate_regex_2`: `^([1-9][0-9])([A-Z]{2})([0-9]{4,5})$` — 2 chữ series.

### 2.3 `correct_optical_errors()` — sửa theo vị trí

`plate_parser.py:138-174`:

| Vị trí | Bắt buộc | Ánh xạ | Dòng |
| :--- | :--- | :--- | :--- |
| `0, 1` | Số (mã tỉnh) | `LETTER_TO_DIGIT_MAP` | `:152-154` |
| `2` | Chữ (series) | `DIGIT_TO_LETTER_MAP`, đặc biệt `O→D`, `Q→G`, `I→L` | `:157-161` |
| `3..` | Số (số thứ tự) | `LETTER_TO_DIGIT_MAP` | `:170-172` |

Nếu `chars[2:4]` thuộc `SPECIAL_TWO_LETTER_SERIES` và độ dài `>= 8` → `start_digits_idx = 4` (`:164-167`).

### 2.4 `determine_plate_color()` — HSV

`plate_parser.py:92-136`:

| Màu | Ý nghĩa | Dòng |
| :--- | :--- | :--- |
| `yellow` | Xe kinh doanh vận tải (khách, buýt, taxi) | `:95` |
| `white` | Xe cá nhân, cơ quan | `:96` |
| `blue` | Xe công vụ | `:97` |
| `red` | Quân sự | `:97` |

Mặc định `yellow` khi crop rỗng (`:99-100`) — "theo đối tượng xe khách tại Bến xe Huế".

### 2.5 `_has_truncated_dot_number()` — phát hiện biển bị cắt

`plate_parser.py:80-83`: regex `[0-9A-Za-z]{3}\.[0-9A-Za-z](?![0-9A-Za-z])` — phát hiện `75C-155.9` (mất số cuối).

### 2.6 `parse()` — 3 nhánh

`plate_parser.py:258-…`:

1. **Token đơn độc** (`:272-291`): nếu một token đã là biển hoàn chỉnh → trả ngay, tránh ghép với logo (`mobihome`, `LD`, `THACO`).
2. **Ghép 2 dòng** (`:294-…`): sắp xếp lại dòng series/số kể cả khi OCR đọc lộn thứ tự.
3. **Fallback**: ghép toàn bộ rồi parse.

Trả về dict 10 trường: `raw_text`, `cleaned_text`, `normalized_plate`, `display_plate`, `layout`, `is_valid`, `province_code`, `series`, `order_number`, `plate_color` (`:280-291`).

### 2.7 `display_plate` — định dạng hiển thị

`plate_parser.py:250-253`: nếu số thứ tự 5 chữ số → `{3 số}.{2 số}`; nếu 4 số → giữ nguyên. Ví dụ `75C15590` → `75C-155.90`.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Tuân Thông tư 24/2023/TT-BCA | Docstring: "Kiểm tra và định dạng lại chuỗi chuẩn theo quy chuẩn Cục CSGT (Thông tư 24/2023/TT-BCA)" | `plate_parser.py:18` |
| Bỏ `I, O, Q, J, W` khỏi series | Comment: "Ký tự series hợp lệ theo Thông tư 24/2023/TT-BCA (loại bỏ I, O, Q, J, W)" | `plate_parser.py:32` |
| Mặc định `yellow` | Comment: "Mặc định theo đối tượng xe khách tại Bến xe Huế" | `plate_parser.py:100` |
| Ưu tiên token đơn độc | Comment: "Nếu 1 token đã chứa trọn vẹn biển số, không cần ghép với các chữ logo như 'LD', 'THACO'" | `plate_parser.py:270-271` |
| `LETTER_TO_DIGIT_MAP` 20 mục | `[CẦN XÁC NHẬN]` — không có comment cho từng cặp | `plate_parser.py:37-48` |
| `SPECIAL_TWO_LETTER_SERIES` 12 mục | `[CẦN XÁC NHẬN]` — không có nguồn pháp lý kèm theo | `plate_parser.py:34` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `VALID_PROVINCE_CODES` thiếu mã | Tập hợp có **78** mã (đo trực tiếp) nhưng **không** có `13`, `39`, `40`, `41`, `42`, `44`, `45`, `46`, `87`, `91`, `96` — nếu các mã này hợp lệ thì biển sẽ bị loại | `plate_parser.py:22-30`; đo trực tiếp 2026-12-11; `[CẦN XÁC NHẬN]` |
| `ISS-09` biển trắng 1 dòng cũ | `75C-102.89` dễ nhầm 1–2 nét | `PROJECT_STATUS.md:52` |
| `determine_plate_color` mặc định `yellow` | Nếu crop rỗng hoặc lỗi HSV → luôn `yellow`, kể cả biển trắng | `plate_parser.py:99-100,135-136` |
| `_has_truncated_dot_number` chỉ phát hiện | Hàm **được dùng** ở 2 nơi: `clean_raw_text` trả `None` (`:187-188`) và `parse()` trả kết quả `is_valid=False` (`:355-362`) | `plate_parser.py:81,187,355` |
| `correct_optical_errors` sửa mù | Nếu OCR đọc đúng `75C` nhưng `C` bị coi là vị trí số → sửa thành `0`; guard là `start_digits_idx` nhưng chỉ áp cho series đặc biệt | `plate_parser.py:164-172` |
| Hai bảng ánh xạ không đối xứng | `LETTER_TO_DIGIT_MAP` có 20 mục, `DIGIT_TO_LETTER_MAP` có 10 — sửa vòng tròn có thể không quay lại giá trị gốc | `plate_parser.py:37-62` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test parser | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Số mã tỉnh | **78** (đo trực tiếp) | `plate_parser.py:22-30` |
| Số series 1 chữ | 21 | `plate_parser.py:33` |
| Số series 2 chữ đặc biệt | 12 | `plate_parser.py:34` |
| Số ánh xạ chữ→số | 20 | `plate_parser.py:37-48` |
| Số ánh xạ số→chữ | 10 | `plate_parser.py:51-62` |
| Số trường trả về | 10 | `plate_parser.py:280-291` |

---

## 6. Giới hạn

1. **Chưa xác nhận** danh mục **78** mã tỉnh có đầy đủ theo Thông tư 24/2023 hay không (thiếu `13, 39–42, 44–46, 87, 91, 96`). `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** 12 series 2 chữ có nguồn pháp lý. `[CẦN XÁC NHẬN]`
3. **Chưa có test** cho biển 2 dòng đọc lộn thứ tự. `[CẦN XÁC NHẬN]`
4. **Đã xác nhận** `_has_truncated_dot_number` được dùng ở `:187` và `:355`.
5. **Chưa đo** tỷ lệ parser sửa đúng trên dữ liệu thực địa. `[CẦN XÁC NHẬN]`
