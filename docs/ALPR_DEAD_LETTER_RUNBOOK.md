# Runbook — Đối soát ALPR dead-letter (không auto replay)

**Phạm vi:** P1 / D6 trong `docs/superpowers/specs/2026-12-19-hardening-program-design.md`.
**Công cụ:** `scripts/review_alpr_dead_letters.py` (Python 3.14, chỉ dùng thư viện chuẩn).
**Đối tượng:** trực ban bốt barie, vận hành Edge, ban quản lý bến.

## 1. Mục đích

Hàng đợi offline của ALPR (`edge_offline_alpr_<camera>.db`) chỉ được gửi lại khi
sự kiện còn trong **TTL 300 giây** (`ALPR_OFFLINE_MAX_EVENT_AGE_SEC=300`). Sự kiện
quá TTL **không được POST lại** (tránh mở barie muộn cho xe đã đi qua), mà được
pipeline chuyển sang bảng `offline_camera_events_dead_letter` với lý do
`expired_ttl`. Các lỗi HTTP 4xx khác (không thử lại được) cũng được chuyển vào
dead-letter.

Script `scripts/review_alpr_dead_letters.py` xuất các bản ghi dead-letter ra
JSON/CSV để **trực ban đối soát thủ công** (đối chiếu biển số, ảnh chụp, giờ xe
qua cổng, hồ sơ ca). Đây là công cụ **chỉ đọc**:

- **KHÔNG tự động POST/replay** sự kiện lên backend; script không import thư viện
  HTTP và không mở kết nối mạng.
- **KHÔNG sửa, xoá hoặc di chuyển** bản ghi trong DB (SQLite mở ở `mode=ro`).
- **KHÔNG gọi ngân hàng, thiết bị hay barie thật.**
- Không thay thế quy trình xử lý sự cố của trực ban. Mọi quyết định mở barie/ghi
  nhận sự kiện sau đối soát phải do người có thẩm quyền thực hiện qua quy trình
  vận hành hiện hành, không thông qua script này.

> **Giới hạn TTL 300 giây là cố ý.** Không nới TTL hoặc POST lại dead-letter để
> "cứu" sự kiện cũ; sự kiện quá 300 giây đã mất tính thời sự để tự động mở barie.

## 2. Vị trí dữ liệu

| Thành phần | Mặc định | Ghi chú |
|---|---|---|
| Thư mục DB | `ai_service/data/offline_queue` | Đường dẫn đầy đủ: `<repo>/ai_service/data/offline_queue`; đổi bằng `ALPR_OFFLINE_DB_DIR` (hoặc `--dir`). DB nằm ngoài web root. |
| Tệp DB | `edge_offline_alpr_<camera>.db` | VD `edge_offline_alpr_cam_in_01.db` (tên camera được chuẩn hoá chữ thường). |
| Bảng | `offline_camera_events_dead_letter` | Cột: `payload_json`, `created_at`, `http_status`, `error_preview`, `reason`, `failed_at`. |
| TTL sự kiện | `ALPR_OFFLINE_MAX_EVENT_AGE_SEC=300` | Sự kiện quá TTL → dead-letter `expired_ttl`, không POST. |

Chạy các lệnh dưới đây từ **thư mục gốc repo** (nơi có `scripts/` và `ai_service/`).

## 3. Lệnh chạy

```powershell
# Mặc định: đọc mọi edge_offline_alpr_*.db trong ai_service/data/offline_queue, xuất JSON ra stdout
python scripts/review_alpr_dead_letters.py

# Xuất CSV lưu hồ sơ ca/đối soát (khuyến nghị)
python scripts/review_alpr_dead_letters.py --format csv --out logs/dead-letter/2026-12-19.csv

# Chỉ một camera
python scripts/review_alpr_dead_letters.py --camera CAM_IN_01 --format json

# Chỉ các bản ghi dead-letter từ mốc thời gian trở đi
python scripts/review_alpr_dead_letters.py --since 2026-12-19T00:00:00 --format csv --out logs/dead-letter/ca-sang.csv

# Thư mục DB khác (nếu ALPR_OFFLINE_DB_DIR đã đổi)
python scripts/review_alpr_dead_letters.py --dir D:\edge\offline_queue --format json

# Xem trợ giúp
python scripts/review_alpr_dead_letters.py --help
```

Tham số:

| Tham số | Ý nghĩa |
|---|---|
| `--dir PATH` | Thư mục chứa `edge_offline_alpr_*.db`. Mặc định `<repo>/ai_service/data/offline_queue`. Không đệ quy. |
| `--camera CODE` | Lọc theo `camera_code`, không phân biệt hoa/thường (vd `CAM_IN_01`). |
| `--since ISO` | Chỉ lấy bản ghi có `failed_at >= mốc` (ISO-8601). Mốc không có timezone được hiểu là giờ địa phương (cùng cách pipeline ghi `failed_at`); mốc có timezone được quy đổi về giờ địa phương trước khi so sánh. Mốc sai định dạng → thoát mã 2. |
| `--format json\|csv` | Mặc định `json`. CSV luôn có dòng tiêu đề, UTF-8, xuống dòng `\n`. |
| `--out PATH` | Ghi kết quả ra tệp UTF-8 thay vì stdout (thư mục cha được tạo nếu chưa có). Khi có `--out`, stdout để trống. |

Mã thoát: `0` khi chạy xong (kể cả thư mục rỗng/không có bản ghi); `2` khi tham số không hợp lệ.

## 4. Cách đọc kết quả

Mỗi bản ghi có 9 cột, đúng thứ tự sau (cả JSON và CSV):

| Cột | Ý nghĩa |
|---|---|
| `camera_code` | Mã camera. Lấy từ `camera_code` trong payload; nếu payload không có thì suy ra từ tên tệp `edge_offline_alpr_<camera>.db`. |
| `failed_at` | Thời điểm bản ghi bị chuyển sang dead-letter (giờ địa phương, do pipeline ghi). Dùng làm mốc thời gian chính khi đối soát. |
| `reason` | Lý do dead-letter: `expired_ttl` (quá TTL 300s — **không được POST lại**) hoặc lỗi 4xx khác. |
| `http_status` | Mã HTTP của lần gửi thất bại (có thể trống với `expired_ttl` nếu chưa từng gửi). |
| `event_uuid` | UUID sự kiện lấy từ payload. Lưu ý: các payload ALPR hiện tại chưa ghi trường này nên cột có thể trống; khi đó dùng `camera_code` + `failed_at` + `detected_plate` + `snapshot_path` để đối chiếu. |
| `detected_plate` | Biển số nhận diện được (có thể là `UNVERIFIED` với sự kiện chưa xác thực). |
| `event_time` | Thời điểm sự kiện xảy ra tại camera (giờ địa phương). |
| `gate_type` | Làn: `in` / `out`. |
| `snapshot_path` | Đường dẫn ảnh chụp bằng chứng do ALPR lưu; dùng để mở ảnh đối chiếu. |

Kết quả được sắp xếp theo `failed_at` tăng dần (bản ghi thiếu/sai `failed_at` xếp cuối), sau đó theo `camera_code`, `event_uuid`, `reason`.

- `--format json`: mảng JSON; thư mục không có bản ghi → `[]`.
- `--format csv`: dòng tiêu đề 9 cột; thư mục không có bản ghi → chỉ có dòng tiêu đề.
- Cảnh báo (thiếu thư mục, không có tệp DB, DB thiếu bảng dead-letter, DB hỏng/không mở được) được in ra **stderr** với tiền tố `[CẢNH BÁO]`; stdout vẫn là JSON/CSV hợp lệ. DB lỗi/thiếu bảng bị **bỏ qua**, không làm dừng việc đọc các DB còn lại.

## 5. Quy trình đối soát thủ công (gợi ý)

1. Chạy CLI với `--format csv --out <đường dẫn hồ sơ>`; **lưu tệp CSV vào hồ sơ ca/đối soát** (kèm ngày giờ chạy, người chạy, camera, khoảng thời gian). Không chỉnh sửa tệp CSV gốc.
2. Với từng dòng, mở `snapshot_path` (nếu cần) và đối chiếu `detected_plate`, `event_time`, `gate_type`, `reason`, `http_status` với nhật ký camera/barie và hồ sơ ca.
3. Xác định hướng xử lý theo quy trình vận hành: ghi nhận thủ công vào hồ sơ hoặc chuyển người có thẩm quyền xử lý. **Không POST lại dead-letter**, không sửa/xoá bảng dead-letter bằng tay.
4. Ghi kết quả đối soát vào hồ sơ ca (ai xử lý, thời điểm, kết luận) cùng tệp CSV.

> Ví dụ lưu trữ: `logs/dead-letter/<YYYY-MM-DD>/<ca>-<camera>.csv` (tệp CSV là **bản chụp báo cáo** tại thời điểm chạy; DB dead-letter vẫn được giữ nguyên).

## 6. Giới hạn & lưu ý vận hành

- **Không auto-post / không replay.** Script không có chức năng gửi lại sự kiện; đây là quyết định thiết kế D6, không phải thiếu sót.
- **TTL 300s** áp dụng cho hàng đợi ALPR; sự kiện quá TTL chỉ nằm ở dead-letter để đối soát, không tự mở barie. Không đổi `ALPR_OFFLINE_MAX_EVENT_AGE_SEC` để "cứu" bản ghi cũ.
- **Không tạo sidecar mới:** pipeline dùng SQLite WAL. Nếu camera service đang mở DB (`-wal`/`-shm` đã tồn tại), CLI đọc qua hai file sẵn có để thấy cả bản ghi chưa checkpoint; nếu DB đã đóng (không còn sidecar), CLI đọc ở chế độ `immutable` để không sinh `-wal`/`-shm` mới.
- Báo cáo **không** gồm `error_preview`/`created_at`; khi cần xem chi tiết lỗi HTTP, mở DB read-only bằng công cụ SQLite và chỉ truy vấn `SELECT`.
- Báo cáo chỉ phản ánh các bản ghi **đang có** trong dead-letter; bản ghi đã bị xoá/DB bị xoá không thể khôi phục từ công cụ này.
- `event_uuid` có thể trống với payload hiện tại (xem mục 4). Không tự bịa UUID khi đối soát.
- Công cụ chỉ đọc dead-letter; **không** đọc/đối soát hàng đợi chính `offline_camera_events`.

## 7. Kiểm chứng công cụ

```powershell
# Từ thư mục gốc repo
python -m unittest scripts.test_review_alpr_dead_letters -q

# Thử thư mục trống: JSON [] và CSV chỉ có dòng tiêu đề, mã thoát 0
python scripts/review_alpr_dead_letters.py --dir <thư-mục-trống> --format json
python scripts/review_alpr_dead_letters.py --dir <thư-mục-trống> --format csv
```

Liên quan: `scripts/edge_offline_resolver.py` (whitelist RFID offline + TTL 24h) và
`docs/superpowers/plans/archive/2026-12-19-p1-offline-payment-resilience.md`.
