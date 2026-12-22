# P3-2 — Thiết kế mục tiêu: đa bến / đa làn (`sites`, `lanes`, `site_id`)

**Ngày lập:** 2026-12-19
**Trạng thái:** **TARGET ONLY – NOT IMPLEMENTED**. Đây là thiết kế; **không có schema, migration, code, route hay cấu hình runtime nào được thay đổi** trong đợt P3. Mọi bảng/cột/API dưới đây là đề xuất cho đợt triển khai sau khi chủ dự án duyệt.
**Quyết định liên quan:** D8 trong [spec hardening](../superpowers/specs/2026-12-19-hardening-program-design.md) — “bổ sung `site_id` xuyên suốt; chỉ lập thiết kế + ADR, không sửa schema trong chương trình này nếu chưa có yêu cầu”.
**Kiểm kê hiện trạng:** [p3-hardcoded-single-site-inventory.md](./p3-hardcoded-single-site-inventory.md)
**An toàn barie:** [p3-hardware-safety-design.md](./p3-hardware-safety-design.md)
**ADR:** [ADR-2026-12-19-multisite-safety.md](../ADR/ADR-2026-12-19-multisite-safety.md)
**Sơ đồ Archify:** [ERD mục tiêu](./p3-multisite-target-erd.html) · [Data-flow 2 bến](./p3-two-site-dataflow.html)

> **Đọc kèm:** ERD HTML chỉ vẽ các bảng/cột trọng yếu của mô hình mục tiêu (không phải DDL đầy đủ); các cột cũ không đổi được lược bỏ để giữ sơ đồ đọc được. Đặc tả cột đầy đủ nằm trong mục 4 của tài liệu này. Không có bảng/cột nào dưới đây tồn tại trong CSDL hiện tại.

> **Địa điểm hiện tại:** duy nhất **Bến xe phía Nam – Bến xe Huế** (mã đề xuất `BXH-HUE-01`). Chưa cần quan tâm bến khác; “bến 2”/`BXH-HUE-02` chỉ là ví dụ minh họa cho thiết kế tương lai, không triển khai trong đợt này.

---

## 1. Mục tiêu và phạm vi

### 1.1 Mục tiêu

Mở rộng từ **1 bến / 1 cặp làn (2 làn: 1 vào + 1 ra)** hiện tại lên **4 làn / 2 bến** (mỗi bến 2 làn: 1 vào + 1 ra; nếu chủ dự án chọn 2 cặp làn/bến thì thiết kế nhân theo cùng mô hình), bằng cách:

1. Đưa **bến (`sites`)** và **làn (`lanes`)** thành thực thể hạng nhất; `site_id`/`lane_id` có mặt xuyên suốt thiết bị, sự kiện, phiên, báo cáo, RBAC.
2. Giữ `gate_type` chỉ còn là **hướng di chuyển** `in|out`; **không dùng `gate_type` làm định danh làn**.
3. Bảo đảm **cách ly dữ liệu theo bến** (site isolation) và **phân quyền admin/staff theo bến**.
4. Bảo đảm **tương thích ngược** cho dữ liệu cũ và client/thiết bị cũ trong giai đoạn chuyển tiếp.
5. Là nền cho an toàn barie theo làn (P3-3) và cho việc nhân bản bến một cách có kiểm soát.

### 1.2 Phi phạm vi

- Không triển khai migration/code trong đợt này; không sửa `ARCHITECTURE.md`, plan checkbox hay `docs/reports/`.
- Không thiết kế lại toàn bộ miền kiosk/hợp đồng/thanh toán; chỉ bổ sung **điểm gán bến** cần thiết cho báo cáo doanh thu theo bến.
- Không thiết kế an toàn phần cứng chi tiết ở đây (xem P3-3).
- Không quyết định thương mại: giá vé theo bến, tên bến thứ 2, ai là “super admin” — ghi ở mục “Câu hỏi mở”.

### 1.3 Nguyên tắc thiết kế

- **Site là ranh giới dữ liệu và quyền.** Mọi bảng nghiệp vụ quan trọng có `site_id` trực tiếp (không chỉ suy ra qua join) để lọc, index, audit và chống IDOR chéo bến.
- **Lane là đơn vị điều khiển.** Barie, auto-close, cảm biến, đèn, override, khóa idempotent đều theo `lane_id`.
- **`gate_type` vẫn `in|out`.** Làn 3–4 có thể cùng `gate_type=out`; `lanes` cho phép nhiều làn mỗi hướng.
- **Không tin `site_code` từ client.** `site_code` là khóa tra cứu; bến thực sự được xác thực từ **device key/HMAC** và phân quyền người dùng. Payload có `site_code` khác bến của device key → từ chối.
- **Fail-closed khi nhập nhằng.** Không đoán bến khi có ≥2 khả năng; trả lỗi rõ ràng (`422 SITE_CONTEXT_REQUIRED`).
- **Tương thích ngược có kiểm soát.** Bến mặc định + backfill dữ liệu cũ; API cũ vẫn chạy trong giai đoạn chuyển tiếp; không tự động gán quyền bến mới cho staff/admin hiện hữu.
- **Không dùng camera/RFID làm cảm biến an toàn.** P3-2 chỉ mở đường cho P3-3; `lane-state` của AI vẫn chỉ là tín hiệu tham khảo.

---

## 2. Thuật ngữ

| Thuật ngữ | Định nghĩa | Ví dụ |
|---|---|---|
| **Site / Bến** | Một địa điểm vật lý vận hành (cổng, làn, kiosk, bãi). Có mã ổn định, không đổi khi đổi tên. | `BXH-HUE-01` (bến hiện tại), `BXH-HUE-02` (bến 2, minh họa) |
| **Lane / Làn** | Một làn xe qua cổng thuộc đúng một bến, có hướng `in` hoặc `out`. Một bến có thể có nhiều làn mỗi hướng. | `L-IN-01` (vào), `L-OUT-01` (ra) của bến 1; `B-IN-01`, `B-OUT-01` của bến 2 |
| **`gate_type`** | Hướng di chuyển: `in` (vào) hoặc `out` (ra). **Không** phải định danh làn. | `in`, `out` |
| **`site_code`** | Mã bến ổn định, dùng trong API payload/path/query và cấu hình thiết bị. | `BXH-HUE-01` |
| **`lane_code`** | Mã làn ổn định trong phạm vi một bến; duy nhất theo `(site_id, lane_code)`. | `L-OUT-01` |
| **`device_code`** | `camera_code` hoặc `reader_code`; duy nhất theo `(site_id, device_code)`; địa chỉ toàn hệ là `(site_code, device_code)`. | `CAM_OUT_01`, `RFID_OUT_01` |
| **Bến mặc định** | Bến được seed đầu tiên cho dữ liệu cũ; đề xuất `BXH-HUE-01`; cấu hình `gate.default_site_code`, không hard-code ID. | `BXH-HUE-01` |
| **`user_site_roles`** | Bảng membership nhiều-nhiều giữa người dùng và bến, kèm vai trò trong bến (`admin`/`staff`). | user 5 là staff của `BXH-HUE-01` |

> **Diễn giải phạm vi “4 làn / 2 bến”:** 4 làn = 2 bến × 2 làn/bến (1 vào + 1 ra mỗi bến). “Pilot 1 cặp làn” = triển khai thử 1 cặp (vào + ra) tại bến 1; “1 bến đủ 2 làn” = bến 1 vận hành đủ cặp vào/ra; “nhân bản site” = bến 2 với 2 làn tương tự (tổng 4 làn). Nếu mỗi bến cần 2 cặp làn (4 làn/bến), mô hình `lanes` nhân lên trực tiếp, không đổi thiết kế.

---

## 3. Mô hình khái niệm và bất biến

### 3.1 Sơ đồ quan hệ mục tiêu

```mermaid
erDiagram
    SITES ||--o{ LANES : "có"
    SITES ||--o{ USER_SITE_ROLES : "phân quyền"
    USERS ||--o{ USER_SITE_ROLES : "được phân"
    SITES ||--o{ GATE_CAMERAS : "sở hữu"
    SITES ||--o{ GATE_READERS : "sở hữu"
    LANES ||--o{ GATE_CAMERAS : "gắn camera"
    LANES ||--o{ GATE_READERS : "gắn đầu đọc"
    SITES ||--o{ VEHICLE_EVENTS : "ghi nhận"
    LANES ||--o{ VEHICLE_EVENTS : "phát sinh"
    SITES ||--o{ VEHICLE_ENTRIES_EXITS : "phiên tại bến"
    LANES ||--o{ VEHICLE_ENTRIES_EXITS : "làn vào/ra"
    VEHICLE_EVENTS ||--o| VEHICLE_ENTRIES_EXITS : "entry/exit event"
    SITES ||--o{ KIOSKS : "có kiosk"
    SITES ||--o{ PARKING_SLOTS : "có ô đỗ"
    PARKING_SLOTS ||--o{ VEHICLE_ENTRIES_EXITS : "gán ô (tuỳ chọn)"
```

> Đây là Mermaid tóm tắt để đọc nhanh; bản đầy đủ (cột, khóa, cardinality) là [ERD Archify](./p3-multisite-target-erd.html).

### 3.2 Bất biến (target invariants)

| ID | Bất biến | Cách cưỡng chế (đề xuất) | Ghi chú |
|---|---|---|---|
| I1 | `camera_code` duy nhất trong một bến; `reader_code` duy nhất trong một bến. Địa chỉ toàn hệ = `(site_code, device_code)`. | `UNIQUE(site_id, camera_code)` / `UNIQUE(site_id, reader_code)` | Bỏ unique toàn cục hiện tại sau khi mọi lookup đã scoped. |
| I2 | `gate_cameras.site_id = lanes.site_id` và `gate_readers.site_id = lanes.site_id` với thiết bị có `lane_id`. | FK composite `(lane_id, site_id) → lanes(id, site_id)`; `UNIQUE(id, site_id)` trên `lanes` | Chống gán chéo bến. Thiết bị chưa gán làn: `lane_id NULL` tạm thời trong migrate, target bắt buộc với thiết bị active. |
| I3 | `vehicle_events.site_id/lane_id` phải khớp thiết bị phát sự kiện và `gate_type` phải khớp `lanes.gate_type`. | Server resolve từ `(site_code, camera_code/reader_code)`; validate; FK composite | Không nhận `site_id`/`lane_id` do client tự khai. |
| I4 | Fusion ALPR–RFID chỉ trong **cùng site + cùng lane** và cửa sổ ±5s. | Sửa `evaluateSensorFusion()` lọc thêm `site_id`, `lane_id`; test 2 làn cùng chiều | Hiện tại chỉ lọc `gate_type` — lỗi tiềm ẩn khi có làn 3–4. |
| I5 | Một phiên vào–ra thuộc đúng một bến; phiên không tự đóng khi xe ra bến khác. | `vehicle_entries_exits.site_id`; khi exit: tìm phiên mở theo `(site_id, plate_normalized)`; nếu chỉ có phiên mở ở bến khác → `mismatch`/`manual_review` (`CROSS_SITE_EXIT`), không tự trừ tiền/không tự mở | Chính sách nghiệp vụ cần chủ dự án xác nhận (mục 10). |
| I6 | Tối đa một phiên mở cho mỗi `(site_id, plate_normalized)`. | Unique index có điều kiện (MySQL: generated column `open_plate_key` = `site_id:plate_normalized` khi `exit_time IS NULL`, UNIQUE) hoặc `lockForUpdate` + kiểm tra trong transaction | Hiện chỉ kiểm tra trong service; target nên có ràng buộc DB. |
| I7 | Mọi báo cáo doanh thu/công nợ theo bến lọc bằng `site_id`; `zone` chỉ là bộ lọc con. | `site_id` trên `vehicle_entries_exits`, `kiosks`, `parking_slots`; service nhận `siteId`; test đối chiếu tổng bến = tổng cũ khi chỉ có bến 1 | Không suy ra bến từ `parking_slots.zone`. |
| I8 | Người dùng chỉ thấy/thao tác bến trong `user_site_roles` đang active. Không có quyền mặc định toàn hệ cho `admin`/`staff`. | Middleware `EnsureSiteAccess`; mọi query có `where('site_id', $context->siteId)`; cross-site → 403/404 | Quyền tổng hợp `site_code=all` chỉ khi có cờ/role rõ ràng và audit. |
| I9 | `gate_type` vẫn chỉ `in|out`; mọi logic điều khiển dùng `lane_id`, không dùng `gate_type` làm khóa trạng thái. | `lanes.gate_type ENUM('in','out')`; cache key `...:{site_id}:{lane_id}` | Thay `manual_barrier:{gateType}` v.v. |
| I10 | Dữ liệu cũ thuộc bến mặc định; không mất/sửa số liệu khi backfill. | Migration backfill + đối soát counts/doanh thu trước–sau; backup trước khi chạy | Xem mục 6. |
| I11 | Mã EPC RFID vẫn unique toàn cục (gắn với phương tiện, có thể vào nhiều bến). | Giữ unique `rfid_tags.epc_code`; event lưu `site_id` | Nếu nghiệp vụ muốn thẻ chỉ hợp lệ tại bến cấp, thêm bảng/ cột riêng — câu hỏi mở. |
| I12 | Auto-close chỉ được kích hoạt khi toàn bộ điều kiện an toàn P3-3 đạt; camera không phải cảm biến an toàn. | Xem P3-3; mặc định `GATE_AUTO_CLOSE_ENABLED=false`, `allow_close_actions=false` | P3-2 chỉ chuẩn bị state/schema theo làn; không bật cờ. |

### 3.3 Quy tắc phân giải bến (`site_code`) — fail-closed

Thứ tự xác định bến cho một request thiết bị (ALPR/RFID/lane-state/offline sync):

1. **Device key đã gắn bến (target):** `GATE_DEVICE_KEYS_JSON`/bảng device key map `device_key_id → site_id` (và lane). Bến = bến của key. Nếu payload có `site_code` khác → **422 `SITE_MISMATCH`** (hoặc 403). Đây là nguồn tin cậy chính; `site_code` chỉ để đối chiếu/audit.
2. **Client gửi `site_code`:** tra `sites.code` đang active; xác thực thiết bị `(site_id, camera_code|reader_code)` tồn tại và khớp `gate_type`. Không khớp → 422 `UNKNOWN_DEVICE` / `LANE_MISMATCH`.
3. **Client cũ không gửi `site_code` (giai đoạn chuyển tiếp):**
   - Nếu hệ thống chỉ có đúng **một** site active → dùng site đó (tương thích ngược).
   - Nếu nhiều site active: tìm thiết bị theo `(camera_code|reader_code, gate_type)` trên toàn hệ. Nếu **đúng một** kết quả active → dùng bến của thiết bị. Nếu **≥2** → **422 `SITE_CONTEXT_REQUIRED`**; nếu 0 → **422 `UNKNOWN_DEVICE`**. Không bao giờ mặc định về bến 1 khi đã có ≥2 bến.
4. **Người dùng web/mobile:** bến lấy từ route/query `site_code` (hoặc `site` trong session) + `user_site_roles`; nếu không truyền và user chỉ có 1 bến active → bến đó; nếu nhiều bến → yêu cầu chọn bến (422/redirect); `site_code=all` chỉ dành cho quyền tổng hợp được cấp tường minh.

Mã lỗi đề xuất: `SITE_CONTEXT_REQUIRED`, `SITE_MISMATCH`, `UNKNOWN_DEVICE`, `LANE_MISMATCH`, `SITE_FORBIDDEN`; HTTP 422 cho dữ liệu thiếu/không khớp, 403 cho quyền, 404 cho tài nguyên thuộc bến khác (tránh lộ tồn tại).

---

## 4. Đặc tả bảng/cột mục tiêu

> **TARGET ONLY – NOT IMPLEMENTED.** Cột “Đổi so với hiện tại” chỉ rõ phần mới. Không có migration nào được tạo trong đợt này.
> Quy ước: `id` = `BIGINT UNSIGNED AUTO_INCREMENT`; timestamps = `created_at/updated_at`; tên bảng/cột theo snake_case hiện hành.

### 4.1 `sites` (mới)

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | BIGINT UNSIGNED | PK | |
| `code` | VARCHAR(32) | NOT NULL, UNIQUE | Mã ổn định, uppercase, không đổi; dùng trong `site_code` |
| `name` | VARCHAR(160) | NOT NULL | Tên hiển thị |
| `address` | VARCHAR(255) | NULL | Địa chỉ |
| `is_active` | BOOLEAN | NOT NULL DEFAULT 1 | Bến ngừng hoạt động không nhận event mới; dữ liệu lịch sử vẫn đọc được |
| `timezone` | VARCHAR(64) | NOT NULL DEFAULT 'Asia/Ho_Chi_Minh' | Đề xuất; để tính “ngày” báo cáo theo bến nếu cần |
| `created_at`,`updated_at` | TIMESTAMP | NULL | |

Seed: `BXH-HUE-01` — “Bến xe phía Nam – Huế”; `id` không được hard-code trong code, chỉ dùng `config('gate.default_site_code')`.

### 4.2 `lanes` (mới)

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | BIGINT UNSIGNED | PK | |
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` (restrict) | |
| `code` | VARCHAR(32) | NOT NULL | Mã làn trong bến; `UNIQUE(site_id, code)` |
| `name` | VARCHAR(120) | NOT NULL | Tên hiển thị (“Làn vào 01”) |
| `gate_type` | ENUM('in','out') | NOT NULL | Giữ nguyên `in/out` |
| `sort_order` | SMALLINT UNSIGNED | NOT NULL DEFAULT 0 | Thứ tự hiển thị trên Gate Monitor |
| `is_active` | BOOLEAN | NOT NULL DEFAULT 1 | Không xóa cứng làn đã có dữ liệu |
| `created_at`,`updated_at` | TIMESTAMP | NULL | |

Index: `UNIQUE(site_id, code)`, `UNIQUE(id, site_id)` (phục vụ FK composite), `INDEX(site_id, gate_type, sort_order)`.

Seed bến 1: `L-IN-01` (`in`, sort 1), `L-OUT-01` (`out`, sort 2). Mỗi làn có 1 camera và 1 reader (có thể mở rộng nhiều camera/lane sau; `gate_cameras.lane_id` cho phép N camera/lane).

### 4.3 `gate_cameras` — thay đổi

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` | **MỚI**; backfill default site |
| `lane_id` | BIGINT UNSIGNED | NULL→NOT NULL sau backfill, FK composite `(lane_id, site_id)` → `lanes(id, site_id)` | **MỚI**; thiết bị active bắt buộc có làn |
| `camera_code` | VARCHAR(50) | NOT NULL | Bỏ UNIQUE toàn cục; thay `UNIQUE(site_id, camera_code)` |
| `gate_type` | ENUM('in','out') | NOT NULL | Giữ; phải khớp `lanes.gate_type` (validate + trigger/service) |
| còn lại | — | — | `ip_address`, `rtsp_url`, `model_name`, `resolution`, `lens_type`, `is_online`, `last_ping_at`, timestamps giữ nguyên |

### 4.4 `gate_readers` — thay đổi

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` | **MỚI** |
| `lane_id` | BIGINT UNSIGNED | NULL→NOT NULL sau backfill, FK composite `(lane_id, site_id)` → `lanes(id, site_id)` | **MỚI** |
| `reader_code` | VARCHAR(50) | NOT NULL | Bỏ UNIQUE toàn cục; thay `UNIQUE(site_id, reader_code)` |
| `gate_type` | ENUM('in','out') | NOT NULL | Giữ; khớp làn |
| còn lại | — | — | `ip_address`, `port`, `antenna_count`, `is_online`, `last_ping_at`, timestamps giữ nguyên |

### 4.5 `vehicle_events` — thay đổi

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` | **MỚI** |
| `lane_id` | BIGINT UNSIGNED | NULL→NOT NULL sau backfill, FK composite `(lane_id, site_id)` → `lanes(id, site_id)` | **MỚI** |
| `device_code` | VARCHAR(50) | NOT NULL | Giữ để audit nguồn; không dùng làm khóa toàn cục |
| `gate_type` | ENUM('in','out') | NOT NULL | Giữ |
| `event_uuid` | UUID | NOT NULL, UNIQUE toàn cục | Giữ; đã hỗ trợ idempotency/offline |
| còn lại | — | — | `source_type`, `detected_plate`, `detected_color`, `detected_type`, `epc_code`, `rssi_value`, `confidence`, `snapshot_path`, `raw_payload`, `event_time`, `processed_status`, các cột bổ sung hiện có (plate_normalized, …), timestamps giữ nguyên |

Index đề xuất: `INDEX(site_id, gate_type, event_time)`, `INDEX(site_id, lane_id, event_time)`, `INDEX(site_id, detected_plate, event_time)`, `INDEX(site_id, epc_code, event_time)`. Giữ `event_uuid` UNIQUE.

### 4.6 `vehicle_entries_exits` — thay đổi

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` | **MỚI**; lấy từ entry event; exit phải cùng site |
| `entry_lane_id` | BIGINT UNSIGNED | NULL, FK → `lanes.id` | **MỚI**; lấy từ `entry_event_id`; NULL cho dữ liệu cũ chưa map được |
| `exit_lane_id` | BIGINT UNSIGNED | NULL, FK → `lanes.id` | **MỚI**; lấy từ `exit_event_id` |
| `entry_event_id`,`exit_event_id` | BIGINT UNSIGNED | NULL, FK → `vehicle_events.id` | Giữ |
| `parking_slot_id` | BIGINT UNSIGNED | NULL, FK → `parking_slots.id` | Giữ; nếu dùng, phải cùng `site_id` (validate/service) |
| còn lại | — | — | `session_uuid` unique toàn cục, `plate_number`, `plate_normalized`, times, fee, payment, fusion, snapshot… giữ nguyên |

Index đề xuất: `INDEX(site_id, plate_normalized, exit_time)`, `INDEX(site_id, paid_at)`, `INDEX(site_id, entry_time)`, `INDEX(site_id, entry_lane_id)`, `INDEX(site_id, exit_lane_id)`. Ràng buộc mở phiên duy nhất theo `(site_id, plate_normalized)` khi `exit_time IS NULL` (xem I6).
Ràng buộc nghiệp vụ: `entry_lane_id.site_id = site_id`; `exit_lane_id.site_id = site_id`; nếu `exit_event` khác bến → không dùng để đóng phiên, tạo `mismatch`/`manual_review` (target policy; cần chốt).

### 4.7 `kiosks` và `parking_slots` — thay đổi (phục vụ báo cáo bến)

| Bảng | Cột mới | Ràng buộc | Lý do |
|---|---|---|---|
| `kiosks` | `site_id` BIGINT UNSIGNED NOT NULL, FK → `sites.id` | backfill default site; index `(site_id, status)` | Thuê/điện nước/phạt gắn kiosk → lọc doanh thu theo bến qua `kiosks.site_id` |
| `parking_slots` | `site_id` BIGINT UNSIGNED NOT NULL, FK → `sites.id` | backfill default site; index `(site_id, zone_name)` | Ô đỗ thuộc bến; giữ `zone` làm khu vực con trong bến |

> Vì `contract_payment_schedules`, `utility_bills`, `kiosk_violations` đều neo vào `kiosk_id`/`contract_id` (contract → kiosk), chỉ cần `kiosks.site_id` để gán bến cho 3 nguồn doanh thu còn lại. Nếu kiosk có thể chuyển bến trong đời sống dữ liệu, cân nhắc snapshot `site_id` trên `contracts`; mặc định kiosk là tài sản cố định tại bến.

### 4.8 `user_site_roles` (mới) — RBAC theo bến

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | BIGINT UNSIGNED | PK | |
| `user_id` | BIGINT UNSIGNED | NOT NULL, FK → `users.id` (cascade) | |
| `site_id` | BIGINT UNSIGNED | NOT NULL, FK → `sites.id` (cascade) | |
| `role` | ENUM('admin','staff') | NOT NULL | Vai trò trong bến |
| `is_active` | BOOLEAN | NOT NULL DEFAULT 1 | Thu hồi quyền không xóa lịch sử |
| `granted_by` | BIGINT UNSIGNED | NULL, FK → `users.id` (nullOnDelete) | Người cấp quyền |
| `granted_at` | TIMESTAMP | NULL | |
| `created_at`,`updated_at` | TIMESTAMP | NULL | |

Ràng buộc: `UNIQUE(user_id, site_id)`, `INDEX(site_id, role, is_active)`, `INDEX(user_id, is_active)`.
Quy tắc: `users.role` vẫn là loại tài khoản toàn cục (`admin|staff|customer|fleet`); chỉ user có `users.role IN ('admin','staff')` mới được cấp `user_site_roles`. Quyền hiệu lực = quyền route (admin/staff) **AND** membership active tại bến mục tiêu. Không có membership → 403. Quyền tổng hợp toàn hệ (nếu cần): đề xuất cờ `users.site_access_all BOOLEAN DEFAULT 0` (chỉ admin, audit) hoặc cấp membership cho tất cả bến; mặc định **không** có. Không đổi enum `users.role` trong P3.

### 4.9 `rfid_tags` — giữ nguyên (quyết định có chủ ý)

`rfid_tags` gắn với phương tiện (`vehicle_id`), không gắn bến. Một xe của nhà xe có thể vào cả 2 bến; nếu gắn `site_id` cứng cho thẻ, xe sẽ bị từ chối ở bến còn lại. Vì vậy:

- **Giữ** `epc_code` unique toàn cục; event/sự kiện mang `site_id` của lần đọc.
- Nếu nghiệp vụ muốn “thẻ chỉ hợp lệ tại bến cấp” (ví dụ thẻ bến B không mở bến A), thêm bảng `vehicle_site_tags(vehicle_id, site_id, epc_code?, is_active)` hoặc `rfid_tags.site_id` ở thiết kế sau; ghi ở câu hỏi mở. Đây là khác biệt có chủ ý so với câu chữ “mã camera/tag unique theo site”; nếu chủ dự án muốn tag theo bến ngay, cần chốt trước khi migration.

### 4.10 `lane_safety_states` / `barrier_audit_events` (P3-3)

Xem [p3-hardware-safety-design.md](./p3-hardware-safety-design.md) mục 5–7. Tóm tắt: trạng thái an toàn/barie theo `lane_id`, không lưu chỉ trong cache TTL; audit bất biến cho mọi lệnh/override/sensor fault/E-stop. **TARGET ONLY.**

---

## 5. Luồng dữ liệu mục tiêu

### 5.1 Hai bến, bốn làn — đường đi của một sự kiện

1. **Thiết bị:** Camera/RFID của từng làn gửi sự kiện kèm `site_code` (và `lane_code` nếu có) + chữ ký HMAC. Device key gắn bến/làn (target).
2. **API:** middleware xác thực HMAC → resolve `site_id` (mục 3.3) → tìm `lane_id` từ `(site_id, camera_code/reader_code)` → kiểm tra `gate_type` khớp làn → (nếu lane-state) chuyển `GateAutoCloseService` theo `lane_id` (chỉ tham khảo; P3-3 mới quyết định đóng).
3. **Dedup/fusion:** khóa dedup và fusion gắn `site_id` + `lane_id`; chỉ ghép camera–RFID cùng làn.
4. **Ghi dữ liệu:** `vehicle_events` lưu `site_id`, `lane_id`, `device_code`, `gate_type`; tạo/cập nhật `vehicle_entries_exits` với `site_id`, `entry_lane_id`/`exit_lane_id`. Mọi kiểm tra phiên mở dùng `(site_id, plate_normalized)`.
5. **Điều khiển barie (P3-3):** lệnh theo `lane_id`; chỉ gửi lệnh đóng khi safety chain của làn xác nhận; state/key/audit theo làn.
6. **Đọc/báo cáo:** Gate Monitor/API lọc `site_id` theo membership; báo cáo doanh thu gom 4 nguồn theo `site_id`; Mobile staff cùng phạm vi.
7. **Offline:** mỗi bến có edge node/DB SQLite riêng; whitelist/queue theo bến; sync payload mang `site_code`; server từ chối sự kiện khác bến của device key.

Sơ đồ trực quan: [p3-two-site-dataflow.html](./p3-two-site-dataflow.html) (Archify). Bản Mermaid tóm tắt:

```mermaid
flowchart LR
    subgraph A["Bến A — BXH-HUE-01"]
      A_IN["Làn A-IN (CAM/RFID/safety I/O)"]
      A_OUT["Làn A-OUT (CAM/RFID/safety I/O)"]
      EDGE_A["Edge node A: ALPR · RFID · relay · safety"]
      A_IN --> EDGE_A
      A_OUT --> EDGE_A
    end
    subgraph B["Bến B — BXH-HUE-02"]
      B_IN["Làn B-IN (CAM/RFID/safety I/O)"]
      B_OUT["Làn B-OUT (CAM/RFID/safety I/O)"]
      EDGE_B["Edge node B: ALPR · RFID · relay · safety"]
      B_IN --> EDGE_B
      B_OUT --> EDGE_B
    end
    EDGE_A -->|"HMAC + site_code=A"| API["Laravel API<br/>site_code → site_id<br/>RBAC user_site_roles"]
    EDGE_B -->|"HMAC + site_code=B"| API
    API -->|"ghi site_id + lane_id"| DB[("MySQL<br/>sites · lanes · events · entries_exits")]
    DB --> MON["Gate Monitor + Mobile<br/>chỉ bến được phân quyền"]
    DB --> REP["Báo cáo doanh thu theo bến<br/>4 nguồn lọc site_id"]
    API --> SAFE["Lane Safety FSM<br/>(P3-3 — chỉ đóng khi cảm biến OK)"]
    SAFE --> AUD[("barrier_audit_events")]
```

### 5.2 Phân giải làn cho sự kiện

- Camera/reader được gán `lane_id` khi cấu hình. Với `(site_code, camera_code)` → đúng một camera → `lane_id` xác định; payload `lane_code` nếu có phải khớp.
- `gate_type` trong payload phải khớp `lanes.gate_type`; nếu lệch → 422 `LANE_MISMATCH` (không tự sửa).
- Với thiết bị chưa gán làn (dữ liệu cũ): backfill theo `gate_type` + bến mặc định; sau chuyển tiếp, thiết bị active phải có làn.

### 5.3 Phiên vào–ra và chính sách khác bến

- **Vào:** tạo phiên `site_id` = bến của entry event; `entry_lane_id` = làn vào; `plate_number`/`plate_normalized`.
- **Ra cùng bến:** tìm phiên mở `(site_id, plate_normalized)`; áp dụng fusion/payment như hiện tại; `exit_lane_id` = làn ra; nếu không có phiên vào → mismatch/manual review (giữ logic hiện tại, thêm site).
- **Ra ở bến khác (xe vào bến A, ra bến B):** không tự ghép/đóng phiên bến A; không tự trừ ví/không tự mở barie; ghi nhận `manual_review` lý do `CROSS_SITE_EXIT`/`NO_ENTRY_AT_SITE`; trực ban đối chiếu. Đây là chính sách đề xuất; câu hỏi mở.
- **Xe đang trong bến A nhưng quay lại vào bến A:** kiểm tra phiên mở theo `(site_id, plate)` như hiện tại; không tạo trùng.

### 5.4 Báo cáo doanh thu theo bến

- `RevenueReportingService` (target): `report($from, $to, ?$zone = null, ?int $siteId = null)`, `revenueByBucket(...)`, `receivables(...)` tương tự. Nếu `siteId` null:
  - user thường: bắt buộc lấy từ context bến (không tự “all”);
  - super-admin/`site_code=all`: gộp toàn hệ, trả breakdown theo bến (đề xuất thêm `by_site[]`).
- **Cổng:** lọc trực tiếp `vehicle_entries_exits.site_id = $siteId` (thay vì `parking_slot_id → parking_slots.zone`); `zone` vẫn có thể lọc con nếu muốn.
- **Thuê:** `payment_transactions`/`contracts` → `kiosks.site_id`.
- **Điện nước:** `utility_bills` → `kiosks.site_id` (hoặc `contracts.kiosk_id`).
- **Phạt:** `kiosk_violations` → `kiosks.site_id`.
- **Công nợ:** các query receivables thêm site filter tương tự.
- API trả thêm `site_code`, `site_name`, `site_scope` (một bến hay tổng hợp) để tránh hiểu nhầm số liệu.
- Tổng kiểm tra: khi chỉ bật bến 1, tổng 4 nguồn theo site phải **bằng** tổng hiện tại (đối soát trước/sau migration).

### 5.5 RBAC theo bến — ma trận quyền đề xuất

| Hành động | Site admin | Site staff | Admin tổng hợp (`site_access_all`) | Customer/Fleet |
|---|---|---|---|---|
| Xem Gate Monitor/live/SSE của bến | ✓ bến được phân | ✓ bến được phân | ✓ (mọi bến, audit) | ✗ |
| Mở/hold-open barie (`open`, `hold_open`) | ✓ bến được phân | ✓ bến được phân | ✓ | ✗ |
| Đóng barie / auto-close / `ack_fault` | ✓ bến được phân **và** safety chain OK | ✓ bến được phân **và** safety chain OK (nếu được giao vận hành) | ✓ **và** safety chain OK | ✗ |
| Sửa biển số / xác nhận thanh toán tại bến | ✓ | ✓ (theo phân công hiện hành) | ✓ | ✗ |
| Xem báo cáo doanh thu bến | ✓ bến được phân | ✗ (hoặc chỉ báo cáo vận hành, không doanh thu) | ✓ (`site_code=all`) | ✗ |
| Quản lý user/role trong bến | ✓ (chỉ admin/staff bến mình; không cấp admin tổng hợp) | ✗ | ✓ | ✗ |
| Quản lý thiết bị/làn của bến | ✓ | ✗ (đề xuất) | ✓ | ✗ |
| Cấu hình giá/biểu phí bến | ✓ (nếu chủ dự án cho) | ✗ | ✓ | ✗ |

- Quyền hiệu lực: `users.role` (loại tài khoản) **AND** `user_site_roles` (bến + vai trò) **AND** quyền an toàn của P3-3.
- Không có “staff toàn hệ” mặc định. Admin hiện hữu khi migrate: cấp membership bến mặc định; nếu cần quản trị toàn hệ, dùng `site_access_all`/membership từng bến do chủ dự án quyết định.
- Middleware `EnsureSiteAccess` (đề xuất): resolve `site_code` từ route/query/body → active site → kiểm tra membership; gắn `SiteContext` vào request; controller/service bắt buộc dùng context; query luôn `where('site_id', ...)`; cross-site record → 404/403.
- Audit: mọi thao tác ghi/override/báo cáo tổng hợp ghi `site_id`, `site_code`, user, IP, reason; `barrier_*` audit lưu thêm `lane_id` và sensor snapshot.

---

## 6. Hợp đồng API mục tiêu và tương thích ngược

### 6.1 Endpoint thiết bị

| Endpoint | Hiện tại | Mục tiêu (TARGET ONLY) |
|---|---|---|
| `POST /api/v1/camera/event` | `camera_code`, `gate_type in:in,out`, biển số, … (`CameraEventRequest.php:22-41`) | Thêm `site_code` (khuyến nghị bắt buộc khi đa bến; optional khi chưa phân giải được theo mục 3.3), `lane_code` (optional; nếu gửi phải khớp). Validate thiết bị thuộc bến/làn. Response thêm `site_code`, `site_id`, `lane_code`, `lane_id`. |
| `POST /api/v1/rfid/event` | `reader_code`, `gate_type`, `epc_code`, … (`RfidEventRequest.php:22-29`) | Thêm `site_code`, `lane_code`; kiểm tra `(site, reader)` + `gate_type`; trả về site/lane. |
| `POST /api/v1/rfid/heartbeat` | `reader_code` (mã toàn cục) | Thêm `site_code`; hoặc resolve từ device key; `updateOrCreate` theo `(site_id, reader_code)`; không ghi nhầm reader bến khác. |
| `POST /api/v1/camera/lane-state` | `camera_code`, `gate_type in:out`, `state`, `observed_at` (`CameraGateController.php:30-37`) | Thêm `site_code`, `lane_code`; lane-state theo làn; giữ `state` là tín hiệu tham khảo, **không phải cảm biến an toàn**; P3-3 mới quyết định điều kiện đóng. |
| `GET /api/v1/gate/offline-whitelist` | Trả toàn bộ whitelist (`GateOfflineSyncController.php:23-31`) | Thêm `site_code` (bắt buộc hoặc suy từ device key); lọc whitelist theo bến; trả `site_code`, phạm vi. |
| `POST /api/v1/gate/sync-offline-events` | Chỉ validate `gate_type`, `event_uuid`, … (`GateOfflineSyncController.php:38-52`) | Thêm `events[].site_code`, `events[].lane_code`; xác thực device key thuộc bến; từ chối sự kiện khác bến; lưu site/lane. |

### 6.2 Endpoint người dùng/UI

| Endpoint | Hiện tại | Mục tiêu (TARGET ONLY) |
|---|---|---|
| `GET /admin/gate-monitor`, `/live-data`, `/stream` | Không tham số bến; payload `lane_in`/`lane_out` + `hardware` 4 khóa (`GateMonitorService.php:66-67,99-110`) | Nhận `site_code` (hoặc bến mặc định nếu user chỉ có 1 bến). Payload thêm `site`, `lanes[]` (lane_code, gate_type, barrier_state, safety_state, devices, last_event), `safety`; giữ alias `lane_in`/`lane_out` cho bến mặc định trong giai đoạn chuyển tiếp. 403 nếu không có quyền bến. |
| `POST /admin/gate-monitor/barrier-override` | `gate_type in:in,out`; `action in:open,close,auto` (`GateMonitorController.php:144-158`) | Nhận `site_code` + `lane_code` (hoặc `gate_type` khi bến chỉ có 1 làn/chiều). Target action: `open`, `hold_open`, `release`, `ack_fault`; `close` chỉ qua đường an toàn (nếu còn) và bị từ chối khi `safety_blocked`/`sensor_fault`/E-stop. Từ chối cross-site. |
| `/api/v1/staff/gate-monitor/live`, `/barrier-override` | Không site (`StaffMobileController.php:579-610`) | Cùng quy tắc trên; staff chỉ bến trong membership; response thêm site/lane. |
| `POST /admin/gate-monitor/sessions/{sessionId}/correct-plate`, `payment/confirm` | Không kiểm tra bến | Kiểm tra session thuộc bến trong context; cross-site → 404; audit site. |
| `GET /reports/revenue`, `/reports/export`, `/api/v1/reports/revenue`, `/api/v1/reports/occupancy` | `zone`, `year`, `from_date`, `to_date`; API admin toàn cục (`ReportController.php:21-33`, `Api/ReportController.php:44-50`) | Thêm `site_code`; `zone` giữ làm lọc con. Trả `site_code`, `site_name`; `site_code=all` chỉ với quyền tổng hợp. RBAC theo membership. |
| `/admin/parking-map/*` | Không bến | Lọc slot theo `site_id`; map thuộc bến context. |
| `/admin/users*` | Admin toàn cục; không bến | Quản lý user + gán `user_site_roles`; admin bến chỉ quản lý user trong bến mình (trừ admin tổng hợp); audit. |

### 6.3 Quy tắc tương thích ngược

- **Dữ liệu cũ:** tất cả thuộc bến mặc định `BXH-HUE-01`; `gate_type` được dùng để gán làn mặc định `L-IN-01`/`L-OUT-01` nếu không suy được từ thiết bị.
- **Mã thiết bị cũ:** `CAM_IN_01`, `CAM_OUT_01`, `RFID_IN_01`, `RFID_OUT_01` giữ nguyên ở bến mặc định. Bến 2 có thể dùng mã khác (`B_CAM_IN_01`…) để vận hành dễ phân biệt; DB chỉ ràng buộc unique theo bến.
- **Client/script cũ:** khi chỉ có bến mặc định active, payload không có `site_code` vẫn được nhận (mục 3.3 bước 3). Khi bến 2 được kích hoạt, mọi thiết bị phải gửi `site_code` hoặc dùng device key gắn bến; nếu không sẽ bị 422 (fail-closed) chứ không đoán.
- **UI cũ:** giữ alias `lane_in`/`lane_out` cho bến mặc định; UI mới dùng `lanes[]`. Không bật UI đa làn cho đến khi P3 UI được nghiệm thu.
- **Báo cáo cũ:** khi chỉ bến 1, `report(from,to,zone,null)` (không site) trả kết quả tương đương trước đây; API mặc định bến của user (nếu 1 bến) để client cũ không gãy.
- **Feature flag (đề xuất):** `config('gate.multisite_enabled', false)` để bật dần API đa bến/RBAC sau migration; mặc định giữ hành vi 1 bến cho đến khi đạt điều kiện go-live.

---

## 7. Lộ trình dữ liệu (migration plan — TARGET ONLY, chưa chạy)

> Không có migration nào được tạo/sửa trong đợt P3. Đây là trình tự đề xuất cho đợt triển khai sau; mọi bước phải có backup + đối soát.

1. **B0 — Chuẩn bị:** backup MySQL (và SQLite offline các edge node); chốt `default_site_code`, danh sách làn bến 1; chốt chính sách cross-site exit, quyền admin tổng hợp; đóng băng ghi schema trong cửa sổ migrate.
2. **B1 — Tạo bảng mới:** `sites`, `lanes`, `user_site_roles`; seed `BXH-HUE-01` + `L-IN-01`/`L-OUT-01`; map 4 thiết bị cũ (theo mã) vào làn tương ứng; map readers/cameras.
3. **B2 — Thêm cột nullable + backfill:** `site_id`/`lane_id` cho `gate_cameras`, `gate_readers`; `site_id`/`lane_id` cho `vehicle_events`; `site_id`/`entry_lane_id`/`exit_lane_id` cho `vehicle_entries_exits`; `site_id` cho `kiosks`, `parking_slots`. Backfill theo lô, có bảng đối soát số dòng:
   - event: site default; lane từ `(device_code, gate_type)` → camera/reader; nếu không tìm thấy → làn mặc định theo `gate_type` (ghi log các dòng fallback).
   - session: site default; `entry_lane_id` từ `entry_event_id`; `exit_lane_id` từ `exit_event_id`; nếu event thiếu → NULL (chấp nhận cho dữ liệu cũ) hoặc làn mặc định theo hướng (chốt).
   - kiosk/slot: site default.
4. **B3 — Chuyển code sang ghi/đọc theo site/lane (sau khi có code):** lookups, dedup, fusion, cache keys, Gate Monitor, report, RBAC middleware; song song chạy test cũ + test mới; API nhận `site_code`; device key binding bến.
5. **B4 — Siết ràng buộc:** đổi cột sang NOT NULL (sau khi xác nhận 0 null ngoài dự kiến); thêm composite FK, unique `(site_id, code)`; bỏ unique toàn cục cũ sau khi code không còn lookup theo mã đơn; thêm unique index mở phiên (I6) sau khi dọn dữ liệu trùng; giữ `event_uuid` unique.
6. **B5 — RBAC backfill:** cấp `user_site_roles` bến mặc định cho admin/staff hiện hữu; admin tổng hợp (nếu chủ dự án duyệt) nhận cờ `site_access_all` hoặc membership các bến; không tự cấp quyền bến 2 cho ai khi bến 2 mới bật.
7. **B6 — Kích hoạt bến 2:** seed bến 2 + làn; cấu hình edge node riêng; bật `multisite_enabled`; yêu cầu `site_code`/device key; theo dõi lỗi.
8. **Đối soát bắt buộc trước khi chốt:**
   - `COUNT(*)` theo site của events/sessions/kiosks/slots = tổng cũ;
   - tổng doanh thu 4 nguồn của bến mặc định (trước/sau) khớp tuyệt đối trên cùng kỳ;
   - 100% event/session active có site/lane hợp lệ; không có orphan FK;
   - 0 thiết bị active thiếu làn; 0 cặp `(site_id, code)` trùng;
   - test 2 làn cùng chiều: không fusion chéo; test 2 bến trùng mã: lookup đúng bến; test RBAC chéo bến: 403/404.
9. **Rollback:** giữ cột cũ và backup; nếu lỗi, tắt `multisite_enabled`, dừng ghi site mới, khôi phục từ backup; không xóa cột ngay trong cùng release.

---

## 8. ERD & data-flow mục tiêu (Archify)

- **ERD mục tiêu:** [docs/architecture/p3-multisite-target-erd.html](./p3-multisite-target-erd.html) — candidate tại `.archify/p3-multisite-target-erd/candidate.json`; receipt/finalize summary/browser-check cùng thư mục `docs/architecture/`.
- **Data-flow 2 bến:** [docs/architecture/p3-two-site-dataflow.html](./p3-two-site-dataflow.html) — candidate tại `.archify/p3-two-site-dataflow/candidate.json`.

ERD gồm 10 bảng: `users`, `user_site_roles`, `sites`, `lanes`, `gate_cameras`, `gate_readers`, `vehicle_events`, `vehicle_entries_exits`, `kiosks`, `parking_slots` — chia 4 miền: tenancy/RBAC, gate hardware, gate ledger, revenue attribution. Các cột chỉ là cột khóa/trọng yếu; cột cũ không đổi lược bỏ. Data-flow mô tả 2 bến (4 làn) với edge node riêng, API site context, DB site-scoped, tiêu thụ theo quyền bến, và nhánh safety FSM (P3-3).

> Lưu ý trạng thái: ERD/data-flow là **thiết kế mục tiêu**, không phản ánh schema hiện tại. Ảnh chụp/HTML không chứng minh đã triển khai.

---

## 9. Đối chiếu mục tiêu với hiện trạng (TARGET ONLY – NOT IMPLEMENTED)

| Hạng mục | Hiện trạng (bằng chứng) | Mục tiêu | Trạng thái |
|---|---|---|---|
| Bảng `sites`/`lanes` | Không có (`grep site_id/site_code/sites` = 0) | Có; seed bến mặc định + 2 làn | TARGET ONLY – NOT IMPLEMENTED |
| `site_id` thiết bị/sự kiện/phiên | Không có; mã unique toàn cục; fusion theo `gate_type` | `site_id`/`lane_id` xuyên suốt; unique theo bến | TARGET ONLY – NOT IMPLEMENTED |
| Báo cáo theo bến | Chỉ `zone`; cổng gán theo slot zone | `site_id` + `zone` con; 4 nguồn lọc site | TARGET ONLY – NOT IMPLEMENTED |
| RBAC theo bến | `CheckRole` toàn cục; staff thấy mọi cổng | `user_site_roles` + middleware site | TARGET ONLY – NOT IMPLEMENTED |
| API `site_code` | Không có field | Có; fail-closed khi nhập nhằng; BC 1 bến | TARGET ONLY – NOT IMPLEMENTED |
| Gate Monitor 4 làn/2 bến | Payload 2 làn; hardware 4 mã cố định; UI 2 thẻ | `lanes[]` theo site; UI động | TARGET ONLY – NOT IMPLEMENTED |
| Offline theo bến | 1 SQLite, whitelist toàn cục | DB/whitelist/queue theo site | TARGET ONLY – NOT IMPLEMENTED |
| An toàn barie | Camera-only, mặc định tắt, chưa cảm biến | P3-3 hardware interlock | TARGET ONLY – NOT IMPLEMENTED |

---

## 10. Rủi ro, giả định và câu hỏi mở

### Rủi ro chính

1. **Trùng mã thiết bị giữa 2 bến khi chưa có `site_code`:** nếu API cũ không gửi site và bến 2 dùng cùng mã → lookup nhầm bến. Giảm thiểu: device key gắn bến; fail-closed khi ≥2 khớp; bắt buộc `site_code` khi bật bến 2; test hồi quy.
2. **Fusion chéo làn nếu chỉ thêm cột mà quên sửa query:** phải sửa `CameraEventProcessor.php:348-349` và dedup keys; test 2 làn cùng chiều là điều kiện bắt buộc.
3. **Cache/state barie theo `gate_type`:** dễ bỏ sót `GateBarrierService`, `GateAutoCloseService`, `GateMonitorController`; phải rà toàn bộ cache key và test 2 làn ra.
4. **Báo cáo thiếu phiên không gán slot:** chuyển sang lọc `site_id` trực tiếp; đối soát tổng trước/sau.
5. **RBAC backfill sai:** admin/staff cũ mất quyền hoặc bị cấp quá quyền; cần kịch bản backfill + kiểm thử vai trò.
6. **Migration đa bến trên dữ liệu đang chạy:** cần backup/rollback, cửa sổ bảo trì; không xóa cột cũ ngay.
7. **Offline 2 bến dùng chung SQLite:** phải tách DB/edge node theo bến; nếu không, whitelist bến A mở được bến B.
8. **An toàn:** thiết kế P3-2 không thay thế P3-3; mọi auto-close vẫn TẮT cho đến khi P3-3 đạt.

### Giả định

- Bến thứ 2 là một địa điểm vật lý độc lập, có edge node riêng (PC + relay + camera/RFID riêng) và kết nối về cùng Laravel/MySQL; không phải chỉ là “làn thứ 3–4 gắn thêm vào PC hiện tại”.
- Một xe có thể vào nhiều bến; phiên tính theo bến; `rfid_tags` toàn cục.
- Báo cáo doanh thu cần tách đủ 4 nguồn (thuê, điện nước, phạt, cổng) theo bến; nếu chỉ cần doanh thu cổng theo bến, có thể giảm `site_id` trên `kiosks`/`parking_slots` ở giai đoạn đầu.
- Chưa có yêu cầu đồng bộ thời gian thực xuyên bến; mỗi bến vận hành độc lập khi mất mạng.

### Câu hỏi mở (cần chủ dự án chốt trước khi triển khai)

1. Tên/mã bến thứ 2 và số làn mỗi bến (2 làn/bến hay 2 cặp làn/bến)? Bến 2 có dùng mã thiết bị riêng (`B_CAM_IN_01`) hay tái sử dụng `CAM_IN_01`?
2. Chính sách xe vào bến A – ra bến B: từ chối/manual review hay cho phép chuyển bến? Có tính phí thế nào?
3. Thẻ RFID có cần giới hạn theo bến cấp không, hay dùng chung toàn hệ?
4. Quyền “admin tổng hợp” (`site_access_all`): có cần không; ai được cấp; có cần audit riêng không?
5. Báo cáo doanh thu theo bến có gồm 3 nguồn kiosk (thuê/điện nước/phạt) hay chỉ doanh thu cổng? Có cần `site_id` snapshot trên `contracts` không?
6. Giá/biểu phí theo bến: hiện `parking_rates`/`service_fee_tariffs` toàn cục; có cần khác giá theo bến không? Nếu có → thiết kế `site_id` cho bảng giá ở đợt sau.
7. Có cần báo cáo tổng hợp toàn hệ (`site_code=all`) và người dùng nào được xem?
8. Thứ tự triển khai: P3 chỉ thiết kế; có nằm trong thời gian bảo vệ không, hay chỉ để làm hướng phát triển?

---

## 11. Tài liệu tham chiếu

- [Kiểm kê giả định 1 bến/2 làn](./p3-hardcoded-single-site-inventory.md)
- [Thiết kế an toàn barie](./p3-hardware-safety-design.md)
- [ADR-2026-12-19 — Đa bến & an toàn barie](../ADR/ADR-2026-12-19-multisite-safety.md)
- [Spec hardening — D8](../superpowers/specs/2026-12-19-hardening-program-design.md)
- [Plan P3](../superpowers/plans/archive/2026-12-19-p3-multisite-safety-design.md)
- Archify: [ERD mục tiêu](./p3-multisite-target-erd.html) · [Data-flow 2 bến](./p3-two-site-dataflow.html)
- Mã hiện trạng: `kiosk_rental/app/Services/GateMonitorService.php`, `GateBarrierService.php`, `GateAutoCloseService.php`, `CameraEventProcessor.php`, `RfidEventProcessor.php`, `RevenueReportingService.php`; `ai_service/roi_config.json`, `stream_server.py`, `alpr_pipeline.py`; `scripts/http_relay_server.py`, `rfid_hardware_bridge.py`, `edge_offline_resolver.py`, `install_edge_services_nssm.ps1`.

> **TẤT CẢ nội dung mục 3–7 là TARGET ONLY – NOT IMPLEMENTED.** Không có bảng, cột, API, route, code hay cấu hình nào được thay đổi trong đợt P3.
