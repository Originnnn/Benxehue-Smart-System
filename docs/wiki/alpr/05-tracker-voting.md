# ALPR 05 — Bám vết, bỏ phiếu & chống bám đuôi (Tracker & Voting)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Ba việc gắn với nhau:

1. **Bám vết (tracking):** gán `track_id` ổn định cho mỗi xe qua nhiều frame.
2. **Bỏ phiếu (voting):** gộp nhiều lần đọc biển của cùng track thành một kết quả đồng thuận.
3. **Chống bám đuôi (tailgating):** phát hiện 2 xe đi sát nhau để không mở barie cho xe thứ hai.

Thiếu nó: mỗi frame là một sự kiện riêng → gửi trùng, đọc sai không được sửa, xe bám đuôi qua cổng miễn phí.

---

## 2. Cơ chế

### 2.1 `record_plate_vote()` — trọng số theo độ nét

`ai_service/tracker.py:48-64`:

```
sharp_bonus = 1.0 + min(max(sharpness, 0), 500) / 500     // :59
weight = confidence * sharp_bonus                          // :61
```

Giữ tối đa **15 phiếu** gần nhất (`:62-64`).

### 2.2 `get_consensus_plate()` — 2 chế độ

`tracker.py:66-175`:

**Chế độ 1 — đồng thuận nguyên chuỗi** (`:75-107`):

- Nhóm theo `plate_number`, cộng `weight` (`:76-88`).
- Chỉ nhóm có `count >= min_votes` (`:93`).
- Sắp xếp theo `(count, weighted_score, avg_conf)` giảm dần (`:100`).
- Trả `{plate_number, confidence, plate_color, votes}` (`:102-107`).

**Chế độ 2 — đồng thuận cấp ký tự** (`:109-175`), chỉ khi `allow_char_consensus=True`:

| Điều kiện | Giá trị | Dòng |
| :--- | :--- | :--- |
| `min_char_votes` | `max(3, min_votes + 1)` = 3 | `:113` |
| Phiếu đủ tin cậy | `conf >= 0.65` | `:116` |
| Nhóm theo độ dài | phải có `>= min_char_votes` phiếu | `:126-132` |
| Chọn nhóm | nhiều phiếu nhất, rồi tổng weight | `:134-136` |
| Mỗi vị trí | chọn ký tự có `score` cao nhất | `:139-155` |
| Guard vị trí | `count < 2` **và** `score/total < 0.55` → bỏ | `:153-154` |
| `avg_conf` | phải `>= 0.72` | `:158-160` |
| Validate | `PlateParser().parse([assembled])` phải `is_valid` **và** `normalized_plate == assembled` | `:162-164` |

### 2.3 `is_retreating()` / `is_advancing()`

`tracker.py:186-196`:

| Hàm | Điều kiện | Ngưỡng mặc định |
| :--- | :--- | :--- |
| `is_retreating` | `hits >= 3` **và** `(last_anchor_y - first_anchor_y) < -(frame_h * margin_ratio)` | `margin_ratio = 0.06` |
| `is_advancing` | `hits >= 2` **và** `(last_anchor_y - first_anchor_y) >= (frame_h * min_forward_ratio)` | `min_forward_ratio = 0.025` |

`anchor_y` = cạnh dưới bbox (`:42-43,184`) — tức bánh xe, không phải tâm.

### 2.4 `evaluate_and_update_plate()` — chọn frame nét nhất

`tracker.py:198-215`:

```
sharpness = calculate_sharpness(plate_crop)                // :206
combined_score = sharpness * 0.7 + (plate_conf * 100) * 0.3 // :209
if combined_score > best_sharpness: lưu crop                // :211-215
```

### 2.5 `calculate_sharpness()` — Laplacian bất biến kích thước

`tracker.py:217-237`: resize về `(160, 64)` (INTER_AREA nếu thu nhỏ, INTER_LINEAR nếu phóng), rồi `cv2.Laplacian(gray, CV_64F).var()`. Fallback: `np.var(np.diff(crop, axis=0))`.

### 2.6 Tailgating — 2 điều kiện

`tracker.py:383-407`:

| Điều kiện | Ngưỡng | Dòng |
| :--- | :--- | :--- |
| Lệch tâm X | `abs(cx1 - cx2) < avg_w * 0.40` | `:395` |
| Khoảng cách Y | `gap_y < avg_h * 1.35` | `:402` |

Nếu cả hai → đánh dấu **cả hai** track `is_tailgating = True` và trỏ `tailgating_target_id` lẫn nhau (`:404-407`).

### 2.7 `compute_iou()`

`tracker.py:409-…`: IoU chuẩn. Pipeline dùng `>= 0.25` để ghép track với detection (`alpr_pipeline.py:516`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Trọng số 70% nét + 30% conf | Comment: "Trọng số kết hợp: 70% độ nét quang học + 30% độ tự tin của YOLO" | `tracker.py:208` |
| Resize về `(160, 64)` trước Laplacian | Comment: "Đo độ sắc nét bất biến kích thước" | `tracker.py:219` |
| Giữ 15 phiếu | `[CẦN XÁC NHẬN]` — không có comment | `tracker.py:62` |
| `min_char_votes = max(3, min_votes+1)` | `[CẦN XÁC NHẬN]` — không có comment | `tracker.py:113` |
| `avg_conf >= 0.72` | `[CẦN XÁC NHẬN]` — không có comment | `tracker.py:159` |
| `0.40 * avg_w` cho cùng làn | Comment: "Xe cùng làn nếu tâm X lệch dưới 40% bề rộng xe" | `tracker.py:394` |
| `1.35 * avg_h` cho gap | `[CẦN XÁC NHẬN]` — không có comment | `tracker.py:402` |
| `anchor_y` = cạnh dưới | `[CẦN XÁC NHẬN]` — không có comment, nhưng hợp lý vì bánh xe là điểm chạm đất | `tracker.py:42-43` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Tailgating đánh dấu **cả hai** xe | Cả xe trước và xe sau đều `is_tailgating = True` → cả hai đều bị `HOLD_SECURITY_ALERT`, kể cả xe đúng | `tracker.py:404-407` |
| `is_retreating` cần `hits >= 3` | Xe mới xuất hiện 2 frame không bị coi là lùi → có thể mở barie sớm | `tracker.py:188` |
| Đồng thuận cấp ký tự có thể "bịa" biển | Nếu 3 phiếu đều sai giống nhau ở 1 vị trí, guard `count < 2` không chặn được (vì count = 3) | `tracker.py:153-154` |
| `avg_conf` tính trên phiếu gốc | `avg_conf` là trung bình conf của các phiếu, **không** phải conf của chuỗi ghép → có thể cao dù chuỗi sai | `tracker.py:158` |
| `PlateParser().parse()` khởi tạo mới mỗi lần | Tạo object mới trong vòng lặp nóng (`:162`) — lãng phí | `tracker.py:162` |
| `best_plate_crop` copy | `plate_crop.copy()` mỗi lần cải thiện (`:213`) — tốn RAM nếu crop lớn | `tracker.py:213` |
| `max_age = 15` | Track sống 15 frame sau khi mất dấu — với 10 FPS là 1.5s, có thể đủ để 2 xe khác nhau bị gộp | `alpr_pipeline.py:165` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test tracker | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Số phiếu tối đa | 15 | `tracker.py:62` |
| `min_char_votes` | 3 | `tracker.py:113` |
| Ngưỡng conf phiếu | 0.65 | `tracker.py:116` |
| Ngưỡng `avg_conf` | 0.72 | `tracker.py:159` |
| Kích thước chuẩn sharpness | `160×64` | `tracker.py:218` |
| Trọng số sharpness | 0.7 / 0.3 | `tracker.py:209` |
| Ngưỡng tailgating X | `0.40 * avg_w` | `tracker.py:395` |
| Ngưỡng tailgating Y | `1.35 * avg_h` | `tracker.py:402` |
| `iou_threshold` tracker | 0.35 | `alpr_pipeline.py:165` |
| `max_age` | 15 | `alpr_pipeline.py:165` |

---

## 6. Giới hạn

1. **Chưa kiểm chứng** ngưỡng tailgating trên video thực địa — 2 xe buýt đỗ song song có thể bị đánh dấu nhầm. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** việc đánh dấu cả hai xe là chủ ý (an toàn) hay thiếu sót (nên chỉ chặn xe sau). `[CẦN XÁC NHẬN]`
3. **Chưa đo** tỷ lệ đồng thuận cấp ký tự cứu được bao nhiêu ca. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho `is_retreating` / `is_advancing`. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** `max_age = 15` phù hợp với FPS thực tế. `[CẦN XÁC NHẬN]`
