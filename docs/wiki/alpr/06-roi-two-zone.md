# ALPR 06 — Hai vùng ROI: đọc sớm & kích mở barie (Two-Zone ROI)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-alpr-vision` · **Nguồn:** code + `codebase-map.md` (alpr)

---

## 1. Tác dụng

Tách **"nhìn thấy xe"** khỏi **"được phép mở barie"**:

- `detection_roi` — vùng **đọc sớm**: xe vào đây thì bắt đầu detect + OCR + bỏ phiếu.
- `trigger_zone` — vùng **kích hoạt**: xe chạm đây mới được gửi sự kiện mở barie.

Thiếu nó: barie mở khi xe còn cách 20 m (nguy hiểm) hoặc chỉ đọc được khi xe đã sát barie (không kịp bỏ phiếu).

---

## 2. Cơ chế

### 2.1 `GateZoneConfig` — 9 tham số

`ai_service/roi_zone.py:15-29`:

| Tham số | Mặc định | Ý nghĩa | Dòng |
| :--- | :--- | :--- | :--- |
| `camera_code` | — | Mã camera | `:19` |
| `enabled` | — | Bật/tắt ROI | `:20` |
| `detection_roi` | — | Polygon đọc sớm (chuẩn hoá 0..1) | `:21` |
| `trigger_zone` | — | Polygon kích hoạt | `:22` |
| `min_plate_width_ratio` | `0.028` | Tỷ lệ rộng biển tối thiểu | `:23` |
| `min_plate_height_ratio` | `0.025` | Tỷ lệ cao biển tối thiểu | `:24` |
| `high_conf_fast_trigger` | `0.90` | Ngưỡng conf để bỏ qua chờ | `:25` |
| `reject_retreating` | `True` | Từ chối xe đang lùi | `:26` |
| `retreat_margin_ratio` | `0.06` | Ngưỡng phát hiện lùi | `:27` |
| `require_forward_motion` | `False` | Yêu cầu xe tiến | `:28` |
| `min_forward_ratio` | `0.025` | Ngưỡng phát hiện tiến | `:29` |

### 2.2 `point_in_polygon()` — 2 nhánh

`roi_zone.py:42-78`:

- Có OpenCV → `cv2.pointPolygonTest(poly, (px, py), False) >= 0` (`:63`).
- Không có OpenCV → ray-casting thuần Python (`:66-78`).
- Polygon rỗng hoặc `< 3` điểm → trả `True` (không lọc) (`:51-52`).

### 2.3 `vehicle_ground_anchor()` — điểm neo mặt đất

`roi_zone.py:80-84`: `((x1+x2)/2, y2)` — **giữa cạnh dưới** bbox, không phải tâm. Lý do: xe ở xa vẫn được tính nếu bánh trước đã vào vùng.

### 2.4 `is_vehicle_in_detection_roi()` / `is_vehicle_in_trigger_zone()`

`roi_zone.py:86-98`: cùng dùng `vehicle_ground_anchor`, chỉ khác polygon.

### 2.5 `is_plate_large_enough()` — hỗ trợ biển 1 dòng dẹt

`roi_zone.py:100-110`:

```
pw < frame_w * min_plate_width_ratio  → False        // :106-107
aspect = pw / max(1, ph)                              // :108
min_h_ratio = min_plate_height_ratio * 0.70 nếu aspect >= 2.2
              ngược lại min_plate_height_ratio        // :109
ph >= frame_h * min_h_ratio                           // :110
```

Biển 1 dòng dẹt (`aspect >= 2.2`) được hạ ngưỡng cao xuống 70% — để không bị loại oan.

### 2.6 Cấu hình thực tế — `roi_config.json`

`ai_service/roi_config.json`:

| Tham số | `CAM_IN_01` | `CAM_OUT_01` | Dòng |
| :--- | :--- | :--- | :--- |
| `detection_roi` | 7 đỉnh | 7 đỉnh | `:4-12` / `:32-40` |
| `trigger_zone` | 7 đỉnh | 7 đỉnh | `:13-21` / `:41-49` |
| `min_plate_width_ratio` | `0.034` | `0.028` | `:22` / `:50` |
| `min_plate_height_ratio` | `0.024` | `0.022` | `:23` / `:51` |
| `high_conf_fast_trigger` | `0.90` | `0.90` | `:24` / `:52` |
| `reject_retreating` | `true` | `true` | `:25` / `:53` |
| `retreat_margin_ratio` | `0.06` | `0.06` | `:26` / `:54` |
| `require_forward_motion` | `true` | `true` | `:27` / `:55` |
| `min_forward_ratio` | `0.025` | `0.025` | `:28` / `:56` |

Làn VÀO có ngưỡng rộng biển cao hơn (`0.034` vs `0.028`) — camera vào đặt xa hơn hoặc cần biển to hơn mới tin.

### 2.7 Áp dụng trong pipeline

| Nơi dùng | Dòng |
| :--- | :--- |
| `det_conf = 0.35` nếu có ROI, ngược lại `0.45` | `alpr_pipeline.py:491` |
| Lọc xe theo `detection_roi` | `detector.py:431-440` |
| Lọc biển theo `detection_roi` | `detector.py:492-501` |
| `is_plate_large_enough()` | `alpr_pipeline.py:594-605` |
| `is_vehicle_in_trigger_zone()` | `alpr_pipeline.py:540-544,612-616,750-754` |
| `_gate_block_reason()` | `alpr_pipeline.py:189-207` |

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Tách 2 vùng | Docstring: "tach biet Vung Doc Som (detection_roi) va Vung Kich Mo Barie (trigger_zone)" | `roi_zone.py:4-5` |
| Dùng `vehicle_ground_anchor` | Comment: "Lay diem neo mat dat phia duoi xe ((x1 + x2)/2, y2)" | `roi_zone.py:82` |
| Hạ ngưỡng cao 70% cho biển dẹt | Comment: "ho tro bien 1 dong det ngang" | `roi_zone.py:101,109` |
| `det_conf` hạ xuống 0.35 khi có ROI | `[CẦN XÁC NHẬN]` — không có comment | `alpr_pipeline.py:491` |
| Toạ độ chuẩn hoá 0..1 | `[CẦN XÁC NHẬN]` — không có comment, nhưng cho phép đổi độ phân giải camera | `roi_zone.py:32-40` |
| 7 đỉnh polygon | `[CẦN XÁC NHẬN]` — không có tài liệu giải thích hình dạng | `roi_config.json:4-21` |
| `CAM_IN_01` ngưỡng `0.034` vs `0.028` | `[CẦN XÁC NHẬN]` — không có comment | `roi_config.json:22,50` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| Polygon rỗng → không lọc | `point_in_polygon` trả `True` khi polygon `< 3` điểm → ROI vô hiệu **im lặng** | `roi_zone.py:51-52` |
| Toạ độ gắn cứng theo khung hình | `roi_config.json` viết cho một độ phân giải cụ thể; đổi camera/độ phân giải phải vẽ lại | `roi_config.json:4-21`; `[CẦN XÁC NHẬN]` |
| `require_forward_motion = true` | Xe buýt dừng chờ lâu tại trigger zone sẽ bị `stationary` → **không mở barie** | `roi_config.json:27,55`; `alpr_pipeline.py:201-206` |
| `reject_retreating = true` | Xe lùi nhẹ để lấy lái có thể bị từ chối | `roi_config.json:25,53` |
| `high_conf_fast_trigger` chưa dùng | Tham số có trong config (`roi_config.json:24,52`) và được nạp vào `GateZoneConfig` (`roi_zone.py:25,145`) nhưng **grep toàn `ai_service/` chỉ thấy 3 nơi**: định nghĩa, nạp, và test — **không** có nơi tiêu thụ trong `alpr_pipeline.py` | `roi_zone.py:25,145`; `roi_config.json:24,52`; grep 2026-12-11 |
| `min_plate_width_ratio` làn VÀO cao hơn | Nếu camera vào đặt gần, biển nhỏ vẫn đủ; nhưng nếu đặt xa, biển nhỏ bị loại oan | `roi_config.json:22` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test ROI | `test_alpr.py` (một phần) | `ai_service/test_alpr.py` |
| Số tham số | 11 | `roi_zone.py:19-29` |
| Số đỉnh polygon | 7 mỗi vùng | `roi_config.json:4-21` |
| Số camera cấu hình | 2 | `roi_config.json:2,30` |
| Ngưỡng biển dẹt | `aspect >= 2.2` → 70% | `roi_zone.py:109` |
| `det_conf` có ROI | 0.35 | `alpr_pipeline.py:491` |
| `det_conf` không ROI | 0.45 | `alpr_pipeline.py:491` |

---

## 6. Giới hạn

1. **Chưa xác nhận** polygon hiện tại có đúng với góc đặt camera thực tế tại bến hay không — cần ảnh chụp thực địa để đối chiếu. `[CẦN XÁC NHẬN]`
2. **Đã xác nhận** `high_conf_fast_trigger` **không** được tiêu thụ trong `alpr_pipeline.py` (grep 2026-12-11) — tham số chết. `[CẦN XÁC NHẬN]` có chủ ý giữ lại hay bỏ.
3. **Chưa kiểm chứng** `require_forward_motion = true` có chặn nhầm xe buýt dừng lâu. `[CẦN XÁC NHẬN]`
4. **Chưa có test** cho `point_in_polygon` fallback thuần Python. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** độ phân giải khung hình mà `roi_config.json` được vẽ trên. `[CẦN XÁC NHẬN]`
