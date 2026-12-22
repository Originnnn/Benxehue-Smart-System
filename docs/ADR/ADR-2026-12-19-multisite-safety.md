# ADR-2026-12-19 — Đa bến/đa làn (`sites`, `lanes`) và an toàn barie theo hướng doanh nghiệp

| Trường | Giá trị |
|---|---|
| **Mã ADR** | ADR-2026-12-19-multisite-safety |
| **Ngày** | 2026-12-19 |
| **Trạng thái** | **Proposed** — chỉ thiết kế; **chưa triển khai**; chờ chủ dự án duyệt trước khi lập kế hoạch thực thi |
| **Người đề xuất** | Nhóm kiến trúc & an toàn (P3 design) |
| **Người quyết định** | Chủ dự án / Ban quản lý Bến xe Huế (chưa ký) |
| **Liên quan** | D8 trong [spec hardening](../superpowers/specs/2026-12-19-hardening-program-design.md); [plan P3](../superpowers/plans/archive/2026-12-19-p3-multisite-safety-design.md) |
| **Tài liệu thiết kế** | [Kiểm kê hiện trạng](../architecture/p3-hardcoded-single-site-inventory.md) · [Thiết kế đa bến](../architecture/p3-multisite-target-design.md) · [Thiết kế an toàn barie](../architecture/p3-hardware-safety-design.md) |
| **Sơ đồ** | [ERD mục tiêu](../architecture/p3-multisite-target-erd.html) · [Data-flow 2 bến](../architecture/p3-two-site-dataflow.html) |

> **TẤT CẢ nội dung quyết định dưới đây là TARGET ONLY – NOT IMPLEMENTED.** Không có schema, migration, code, route hay cấu hình runtime nào được thay đổi trong đợt P3. ADR này **không** cập nhật `ARCHITECTURE.md` hay checkbox plan (Lead hợp nhất sau khi duyệt).

> **Địa điểm triển khai hiện tại:** **Bến xe phía Nam – Bến xe Huế** (Cổng chính số 01, 1 cặp làn vào/ra). Chưa cần hỗ trợ bến khác/đa bến trong đợt này; toàn bộ nội dung đa bến dưới đây là **đích đến tương lai**, không phải phạm vi triển khai hiện tại.

---

## 1. Tóm tắt quyết định

1. **Đa bến/đa làn:** bổ sung `sites` và `lanes`; thêm `site_id`/`lane_id` xuyên suốt `gate_cameras`, `gate_readers`, `vehicle_events`, `vehicle_entries_exits`; thêm `site_id` cho `kiosks`/`parking_slots` để báo cáo doanh thu theo bến. **`gate_type` vẫn chỉ `in|out`**; **lane là đơn vị điều khiển**, không dùng `gate_type` làm khóa trạng thái. Mã camera/reader unique **theo bến**; EPC tag giữ unique toàn cục (gắn với xe, dùng được nhiều bến).
2. **API & tương thích ngược:** payload thiết bị thêm `site_code`; server resolve bến từ device key + `site_code` + thiết bị, **fail-closed** khi nhập nhằng; dữ liệu cũ và mã thiết bị cũ thuộc bến mặc định `BXH-HUE-01` (đề xuất). Không tự gán bến 2 khi client cũ không gửi site_code.
3. **RBAC theo bến:** thêm `user_site_roles` (nhiều-nhiều user–bến–vai trò); quyền hiệu lực = quyền tài khoản **và** membership active tại bến; không có admin/staff “toàn hệ” mặc định; cross-site bị từ chối (403/404); audit gắn bến/làn.
4. **An toàn barie:** chỉ hạ cần khi **tất cả cảm biến an toàn xác nhận** (radar chống hạ cần + loop/photocell + giám sát dây/nguồn + E-stop + limit switch/controller OK + UPS OK); **lỗi/không rõ cảm biến → không hạ tự động**; **camera/RFID không phải cảm biến an toàn**; **nút dừng khẩn là hardware interlock** đấu cứng; hai lớp bảo vệ (controller/safety relay phần cứng + edge safety supervisor cục bộ); không phụ thuộc WAN/Laravel để đóng an toàn; thêm trạng thái `sensor_fault`, `safety_blocked`, `manual_override` và audit bất biến theo `lane_id`; đèn tín hiệu đỏ/xanh/vàng + còi; UPS ≥ 15 phút (đề xuất).
5. **Hiện trạng không đạt an toàn doanh nghiệp:** auto-close hiện tại là **camera-only**, mặc định **TẮT**; **chưa có cảm biến an toàn**, chưa có E-stop/đèn/UPS tích hợp; **không được bật auto-close trong vận hành thật** cho đến khi đạt điều kiện go-live.
6. **Lộ trình:** pilot 1 cặp làn tại bến 1 → bến 1 đủ 2 làn vận hành → nhân bản sang bến 2 (tổng 4 làn/2 bến) → (tuỳ chọn) mở rộng. Điều kiện go-live: **1.000 lượt/bến**, **≥ 98% đọc đúng** (đề xuất tương lai, **chưa đạt**), **0 lần hạ cần khi cảm biến báo có vật/lỗi/E-stop**, 100% kịch bản fail-safe đạt, cùng các điều kiện dữ liệu/RBAC/đào tạo khác (mục 8–9).

---

## 2. Bối cảnh (Context)

### 2.1 Hiện trạng đã kiểm kê

- Hệ thống đang là **1 bến / 2 làn cố định** (`CAM_IN_01`, `CAM_OUT_01`, `RFID_IN_01`, `RFID_OUT_01`); không có bảng/cột `sites`/`lanes`/`site_id`/`site_code` trong `kiosk_rental/**/*.php` (grep = 0). Bằng chứng chi tiết: [p3-hardcoded-single-site-inventory.md](../architecture/p3-hardcoded-single-site-inventory.md).
- Mã camera/reader **unique toàn cục**; `vehicle_events`/`vehicle_entries_exits` **không có site/lane**; fusion ALPR–RFID chỉ lọc theo `gate_type` (nguy cơ ghép chéo làn khi có làn 3–4); state barie/auto-close **khóa theo `gate_type`**; Gate Monitor chỉ 2 làn; báo cáo chỉ lọc theo `zone` (khu vực kiosk); RBAC chỉ theo `users.role` toàn cục; offline dùng 1 SQLite whitelist toàn cục; NSSM cài đúng 1 bộ 2 ALPR + 2 RFID + 1 relay.
- **An toàn:** auto-close hiện tại là camera-only (`clear_confirmed` + thời gian trống), mặc định TẮT (`GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_AUTO_CLOSE_ENABLED=0`); `allow_close_actions=false`; relay LCUS-2 chỉ có 2 kênh mở/đóng, **không có đầu vào safety**, chưa có radar/loop/photocell/E-stop/đèn/UPS. Tài liệu nội bộ đã cảnh báo “Camera + RFID không phải cảm biến an toàn” và “chưa có cảm biến an toàn phần cứng — không coi là đạt chuẩn production” (`docs/AUTO_CLOSE_LAN_RA_NOTES.md:20,139,154`; `CameraGateController.php:26`).
- **Chưa có thực địa:** chưa lắp đặt vận hành thật; các benchmark hiện có là phòng thí nghiệm/clip mẫu, không phải 1.000 lượt/bến ngoài thực địa. Không có tuyên bố nào về ≥98% đọc đúng thực địa được xác nhận.

### 2.2 Vì sao cần quyết định

- Mục tiêu doanh nghiệp: mở rộng lên **4 làn/2 bến**, có báo cáo doanh thu theo bến, phân quyền theo bến, và đáp ứng yêu cầu an toàn (radar chống hạ cần, đèn tín hiệu, nút khẩn, UPS).
- Nếu chỉ thêm làn/bến bằng cấu hình hoặc sửa rời rạc: trùng mã thiết bị, fusion chéo làn, state barie ghi đè, báo cáo gộp sai bến, staff bến này thao tác bến khác, offline whitelist bến này mở barie bến kia, và auto-close vẫn dựa vào camera → rủi ro an toàn.
- Cần một ADR chốt hướng kiến trúc **trước khi** viết migration/code, để tránh sửa nhiều lần và để phân biệt rõ “đã làm” với “đề xuất tương lai”.

### 2.3 Ràng buộc

- Đợt P3 là **design-only**, không sửa schema/code/route/cấu hình runtime; theo D8.
- Không đổi mặc định an toàn: `enabled_gate_types=out`, `allow_close_actions=false`, `auto_close.enabled=false` cho đến khi có quyết định riêng bằng văn bản.
- Không commit gộp thay đổi đang dở; tài liệu này không sửa `ARCHITECTURE.md`, plan checkbox hay `docs/reports/`.
- Chưa có đánh giá rủi ro an toàn của chuyên gia/đơn vị có thẩm quyền; mọi mức PL/SIL chỉ là đề xuất.

---

## 3. Quyết định (Decision)

### 3.1 D8.1 — Mô hình đa bến/đa làn

**Quyết định:** Thêm `sites` (`code` unique, `name`, `address`, `is_active`; đề xuất thêm `timezone`) và `lanes` (`site_id`, `code`, `name`, `gate_type in|out`, `sort_order`, `is_active`, unique `(site_id, code)`). Thêm `site_id` + `lane_id` cho `gate_cameras`/`gate_readers` (unique `(site_id, camera_code)`/`(site_id, reader_code)`); thêm `site_id` + `lane_id` cho `vehicle_events`; thêm `site_id`, `entry_lane_id`, `exit_lane_id` cho `vehicle_entries_exits`; thêm `site_id` cho `kiosks`/`parking_slots` để báo cáo đủ 4 nguồn doanh thu theo bến. Giữ `gate_type in|out`; lane là đơn vị điều khiển; `rfid_tags` giữ toàn cục.

**Lý do:** site là ranh giới dữ liệu/quyền; lane là đơn vị vận hành/barie; `site_id` trực tiếp cho phép lọc/index/audit và chống IDOR; `lane_id` xuyên suốt giải quyết xung đột state theo `gate_type`; giữ `gate_type` bảo toàn tương thích nghiệp vụ và thiết bị.

**Chi tiết:** [p3-multisite-target-design.md](../architecture/p3-multisite-target-design.md) mục 3–4; ERD [p3-multisite-target-erd.html](../architecture/p3-multisite-target-erd.html).

### 3.2 D8.2 — `site_code` trong API và tương thích ngược

**Quyết định:** Thêm `site_code` vào payload sự kiện/lane-state/offline/sync và query báo cáo; server resolve bến theo thứ tự **device key gắn bến → `site_code` → thiết bị (chỉ khi duy nhất)**; nhiều khả năng → 422 `SITE_CONTEXT_REQUIRED` (fail-closed). Dữ liệu cũ và mã cũ thuộc bến mặc định `BXH-HUE-01`; khi chỉ có 1 bến active, client cũ không gửi `site_code` vẫn chạy; khi bến 2 bật, yêu cầu `site_code`/device key, không tự mặc định bến 1. `site_code` không được thay thế xác thực HMAC; HMAC/device key phải gắn bến.

**Lý do:** tránh trùng mã thiết bị giữa 2 bến; tránh giả mạo chéo bến; bảo vệ client/thiết bị cũ trong giai đoạn chuyển tiếp; không đoán bến khi nhập nhằng.

**Chi tiết:** mục 3.3, 5, 6 của [thiết kế đa bến](../architecture/p3-multisite-target-design.md).

### 3.3 D8.3 — RBAC admin/staff theo bến

**Quyết định:** Thêm `user_site_roles(user_id, site_id, role in admin|staff, is_active, granted_by, granted_at, unique(user_id, site_id))`. Quyền hiệu lực = quyền tài khoản (`users.role`) **AND** membership active tại bến mục tiêu **AND** quyền an toàn P3-3. Không có quyền toàn hệ mặc định cho admin/staff; quyền tổng hợp (`site_code=all`) chỉ khi được cấp tường minh (đề xuất `users.site_access_all` hoặc membership mọi bến) và có audit. Mọi query/route/audit gắn `site_id`; cross-site trả 403/404. Không đổi enum `users.role` trong P3.

**Lý do:** yêu cầu “phân quyền admin/staff theo bến”; tránh staff bến A xem/override barie bến B; `users.role` là loại tài khoản toàn cục, không phù hợp để vừa là role vừa là phạm vi bến (một người có thể quản lý nhiều bến).

**Chi tiết:** mục 4.8, 5.5, 6.2 của [thiết kế đa bến](../architecture/p3-multisite-target-design.md).

### 3.4 D8.4 — An toàn barie: hardware interlock + local safety supervisor

**Quyết định:** Thiết kế an toàn theo 2 lớp độc lập:

- **Lớp phần cứng:** radar chống hạ cần + loop/photocell + giám sát dây/nguồn (NC/EOL) + nút dừng khẩn NC latching đấu cứng + limit switch/controller OK → đấu vào safety input của controller barie/safety relay; E-stop ngắt cứng mạch đóng; lỗi/không rõ → controller không hạ. Bổ sung đèn đỏ/xanh/vàng + còi theo làn; UPS cho PC/switch/controller/cảm biến (đề xuất ≥15 phút, có giám sát).
- **Lớp phần mềm/edge:** safety supervisor **cục bộ tại edge** đánh giá `SAFE_TO_CLOSE` (AND tất cả cảm biến healthy + clear + E-stop OK + limit open + UPS OK + auto-close enabled + armed + không manual hold + không fault + camera không phủ quyết), phát lệnh đóng qua controller; lưu state/audit theo `lane_id`; **không phụ thuộc WAN/Laravel** để quyết định đóng an toàn; không xếp lệnh đóng.
- **Trạng thái:** `safety_state` theo làn `clear` / `safety_blocked` / `sensor_fault` / `manual_override` (+ cờ `estop_active`, `barrier_state`, `fault_codes`, `occupied_by`); priority E-stop > sensor_fault > safety_blocked > manual_override > clear.
- **Nguyên tắc:** chỉ hạ cần khi **mọi** cảm biến an toàn xác nhận; lỗi cảm biến → **không hạ tự động**; **không dùng camera/RFID làm cảm biến an toàn** (camera chỉ có thể phủ quyết, không thể cho phép); nút khẩn là hardware interlock, phần mềm không thể bypass; `manual_override` chỉ `hold_open`/`release`/`ack_fault`, không vượt safety; mất mạng/mất điện/reboot → không tự hạ.
- **Thiết bị:** LCUS-2 hiện tại **không** phải lớp an toàn; cần controller barie có safety input hoặc safety relay phù hợp (mức PL d/SIL 2 là đề xuất, cần đánh giá rủi ro). Giữ `GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_AUTO_CLOSE_ENABLED=0`, `allow_close_actions=false`, `RELAY_ALLOW_CLOSE_ACTIONS=0` cho đến khi nghiệm thu.

**Hiện trạng:** camera-only auto-close mặc định tắt, chưa có cảm biến → **KHÔNG đạt tiêu chí an toàn doanh nghiệp**; chỉ thí điểm có giám sát. Chi tiết: [p3-hardware-safety-design.md](../architecture/p3-hardware-safety-design.md).

### 3.5 D8.5 — Lộ trình & điều kiện go-live

**Quyết định:** Triển khai theo 3 giai đoạn chính (chi tiết mục 7–9):

1. **Pilot 1 cặp làn** (bến 1, 1 vào + 1 ra): lắp safety hardware + local supervisor + lane model; auto-close mặc định tắt, chỉ bật thử có giám sát sau khi test fail-safe đạt; thu 1.000 lượt/bến.
2. **Bến 1 đủ 2 làn** (vào + ra) vận hành 24/7: go-live theo điều kiện mục 8; auto-close chỉ được bật khi tất cả điều kiện an toàn đạt; giám sát 2–4 tuần.
3. **Nhân bản bến 2** (2 làn): tổng 4 làn/2 bến; edge node riêng, RBAC/báo cáo theo bến, migration/backfill hoàn tất; không tự cấp quyền bến 2 cho user cũ.

**Lý do:** giảm rủi ro; học từ pilot; không “big-bang” 4 làn/2 bến khi chưa có bằng chứng vận hành/an toàn; đáp ứng đúng mục tiêu 4 làn/2 bến.

---

## 4. Phương án đã xem xét và loại

### 4.1 Mô hình đa bến

| Phương án | Mô tả | Ưu | Nhược / rủi ro | Kết luận |
|---|---|---|---|---|
| A. Không đổi schema; mã thiết bị tiền tố theo bến + lọc ở ứng dụng | Dùng `CAM_A_IN_01`, `CAM_B_IN_01`; thêm cột `site_code` ảo/không có `site_id` | Ít migration | Không có nguồn sự thật bến; mọi query phải suy diễn bằng chuỗi; dễ quên lọc; fusion/state/báo cáo vẫn trộn; RBAC không có bảng membership; không index được theo bến | **Loại** — không đáp ứng yêu cầu D8 “`site_id` xuyên suốt” |
| B. Chỉ thêm `site_id` cho `gate_cameras`/`gate_readers`; sự kiện/phiên suy ra bến qua join thiết bị | Ít cột hơn | Đơn giản bước đầu | Sự kiện/phiên không có bến trực tiếp → query báo cáo/RBAC phải join nhiều tầng, dễ rò rỉ; thiết bị bị xóa/đổi bến làm sai lịch sử; không có `lane_id` để tách làn 3–4; state barie vẫn theo `gate_type` | **Loại** — không an toàn dữ liệu, không đủ cho 4 làn |
| C. `sites` + `lanes` + `site_id`/`lane_id` xuyên suốt + `user_site_roles` (đề xuất) | Như mục 3.1, 3.3 | Site isolation rõ; lane là đơn vị điều khiển; báo cáo/RBAC trực tiếp; hỗ trợ nhiều làn cùng hướng; mở rộng được | Migration phức tạp hơn; phải sửa nhiều service/cache; cần backfill/đối soát; chi phí code/test | **CHỌN** |
| D. Mỗi bến một CSDL/ứng dụng Laravel riêng (DB-per-site) | Tách hoàn toàn hạ tầng theo bến | Cách ly mạnh; lỗi bến này không ảnh hưởng bến kia | Nhân đôi hạ tầng/vận hành; báo cáo tổng hợp khó; đồng bộ user/giá/vehicle/wallet phức tạp; chi phí cao; chưa cần cho 2 bến | **Loại cho giai đoạn này** — có thể xem lại nếu quy mô lớn/nhiều bến |
| E. Thêm tầng `gates` (site → gate → lane) | Chuẩn hóa hơn nữa | Mô hình vật lý đầy đủ nếu một bến có nhiều “cổng” | Hiện chỉ có `gate_type in/out`; thêm `gates` làm phức tạp API/UI/RBAC mà chưa có nhu cầu; có thể thêm `gate_id` sau | **Trì hoãn** — không loại vĩnh viễn |
| F. Gộp bến theo `zone` hiện có | Dùng `kiosk_positions.zone`/`parking_slots.zone` làm bến | Không migration | `zone` là khu vực kiosk, không phải bến; phiên không gán slot bị mất khi lọc; 2 bến cùng zone gộp; không có RBAC theo zone | **Loại** — sai ngữ nghĩa |

### 4.2 RBAC theo bến

| Phương án | Mô tả | Kết luận |
|---|---|---|
| A. Giữ `role:admin,staff` toàn cục; thêm `site_id` vào `users` | Mỗi user thuộc 1 bến | **Loại** — một admin/staff không thể quản lý nhiều bến; đổi bến phải sửa user; không có lịch sử cấp quyền |
| B. `user_site_roles` nhiều-nhiều + middleware site (đề xuất) | Vai trò theo từng bến; quyền tổng hợp tường minh | **CHỌN** |
| C. Không đổi RBAC; chỉ ẩn dữ liệu ở UI | Lọc client-side | **Loại** — không phải kiểm soát truy cập; IDOR; không audit |
| D. DB/instance riêng theo bến | Xem 4.1D | **Loại giai đoạn này** |
| E. Chỉ admin bến được xem/override; staff không được override | Đơn giản hơn | Không đáp ứng vận hành (staff trực ca cần xử lý); **có thể cấu hình** qua ma trận quyền, không cần loại |

### 4.3 An toàn barie

| Phương án | Mô tả | Ưu | Nhược / rủi ro | Kết luận |
|---|---|---|---|---|
| A. Camera-only auto-close (hiện tại, mặc định tắt) | Dựa `lane-state` + thời gian trống | Không cần phần cứng; đã có code | Camera bị che/lóa/đêm/mưa → báo trống sai; không có lớp an toàn độc lập; vi phạm nguyên tắc “camera không phải cảm biến an toàn” | **Loại cho production**; chỉ thí điểm có giám sát, mặc định tắt |
| B. Chỉ kiểm tra cảm biến ở phần mềm (Laravel/relay đọc sensor) | Thêm input cảm biến nhưng close vẫn do phần mềm quyết định | Rẻ hơn; dễ sửa | Phần mềm/PC/relay lỗi → có thể hạ cần; không phải hardware interlock; không đạt an toàn doanh nghiệp; E-stop vẫn phụ thuộc phần mềm | **Loại làm lớp duy nhất** — chỉ dùng như lớp bổ sung |
| C. Hardware safety chain + edge supervisor cục bộ (đề xuất) | Radar + loop/photocell + E-stop + limit + controller safety input/safety relay; edge local FSM; audit | Hai lớp độc lập; E-stop cứng; fail-safe; không phụ thuộc mạng; bằng chứng được | Chi phí thiết bị/đấu nối/lắp đặt; cần controller barie phù hợp; cần test/nghiệm thu; phức tạp vận hành | **CHỌN** |
| D. Không bao giờ auto-close; chỉ mở/đóng thủ công | Bỏ auto-close hoàn toàn | An toàn tối đa; đơn giản | Không đáp ứng vận hành 4 làn/2 bến không dừng; hiệu suất thấp; vẫn cần E-stop/đèn/loop theo quy chuẩn an toàn cơ bản | **Loại làm mục tiêu**; là chế độ fallback hợp lệ (mặc định tắt) |
| E. Dùng hệ thống thương mại khép kín (HikCentral/DS-TCG…, barrier thông minh) | Mua giải pháp tích hợp | Có thể có chứng nhận | Ngoài phạm vi luận văn/ngân sách; khóa nhà cung cấp; cần tích hợp dữ liệu; chưa có yêu cầu | **Loại/trì hoãn** — ghi là hướng phát triển |
| F. Cảm biến lực/safety edge thay radar | Dùng safety edge/công tắc lực | Phát hiện va chạm trực tiếp | Không phát hiện xe/người trước khi cần chạm; cần radar/loop bổ sung; không thay thế | **Không chọn làm chính**; có thể bổ sung |

### 4.4 Báo cáo doanh thu theo bến

| Phương án | Kết luận |
|---|---|
| A. Dùng `zone` hiện có làm bến | **Loại** — `zone` là khu vực kiosk, không phải bến; mất phiên không gán slot; gộp sai |
| B. Thêm `site_id` cho `kiosks`/`parking_slots` + `vehicle_entries_exits`; lọc 4 nguồn theo site; `zone` là bộ lọc con (đề xuất) | **CHỌN** — đủ 4 nguồn, đối soát được, giữ `zone` |
| C. Chỉ báo cáo doanh thu cổng theo bến; 3 nguồn kiosk giữ toàn cục | **Loại** — không đáp ứng “báo cáo doanh thu theo bến” đầy đủ; có thể giảm phạm vi nếu chủ dự án chốt (câu hỏi mở) |
| D. Snapshot `site_id` trên từng bản ghi doanh thu (contracts, bills, violations) | Có thể bổ sung nếu kiosk chuyển bến; **chưa chọn** vì kiosk cố định; giữ làm dự phòng |

### 4.5 Chiến lược migration & offline

| Phương án | Kết luận |
|---|---|
| A. Big-bang: thêm cột NOT NULL + đổi unique + đổi code cùng lúc | **Loại** — rủi ro downtime/lỗi dữ liệu |
| B. Expand → backfill → migrate code → contract (đề xuất) | **CHỌN** — thêm cột nullable, backfill, chuyển code, siết ràng buộc sau; giữ cột cũ để rollback |
| C. Offline dùng chung 1 SQLite cho mọi bến | **Loại** — whitelist/queue trộn bến; mở nhầm cửa; khóa SQLite |
| D. Mỗi bến 1 edge node/DB SQLite riêng, whitelist/queue theo `site_id` (đề xuất) | **CHỌN** — cách ly; phù hợp mô hình PC edge mỗi bến |
| E. Không làm offline cho bến 2 | **Loại** — mất tính năng fail-safe hiện có; cần thiết kế tương đương |

---

## 5. Hệ quả (Consequences)

### 5.1 Tích cực

- Có nguồn sự thật rõ cho bến/làn; báo cáo doanh thu theo bến đầy đủ 4 nguồn; RBAC theo bến chống truy cập chéo; audit theo bến/làn.
- Lane là đơn vị điều khiển: 4 làn/2 bến vận hành độc lập; fusion không chéo làn; state barie không ghi đè.
- An toàn hai lớp: giảm rủi ro hạ cần trúng xe/người; E-stop hoạt động cả khi phần mềm/mạng lỗi; có lộ trình test/ bằng chứng rõ.
- Tương thích ngược: dữ liệu cũ và client cũ chạy trong giai đoạn chuyển tiếp; có rollback.
- Phân biệt rõ “đã đạt” và “đề xuất tương lai” trong luận văn/báo cáo.

### 5.2 Tiêu cực / chi phí

- Migration đa bến phức tạp: nhiều cột/index/FK, backfill, đối soát, test hồi quy; cần cửa sổ bảo trì/backup.
- Phải sửa nhiều service/cache/UI/API (danh sách ở inventory mục 4); rủi ro sót khóa cache theo `gate_type`, lookup theo mã đơn, báo cáo quên site.
- Tăng khối lượng vận hành: nhiều làn/2 bến → nhiều edge node, relay/controller, DB offline, backup, giám sát.
- Chi phí an toàn: radar an toàn, loop/photocell, E-stop, controller/safety relay, đèn/còi, UPS, đấu nối, bảo trì, đào tạo; cần đơn vị chuyên môn đánh giá an toàn.
- Auto-close có thể bị trì hoãn lâu hơn (mặc định tắt) → hiệu suất vận hành không dừng chưa đạt cho đến khi go-live; chấp nhận để đổi lấy an toàn.
- RBAC theo bến: phải backfill membership; người dùng có thể mất quyền nếu không được cấp; cần quy trình cấp/thu hồi.
- `site_id` trên kiosks/parking_slots mở rộng phạm vi sửa so với D8 tối thiểu (nhưng cần cho báo cáo đủ 4 nguồn).

### 5.3 Hệ quả kỹ thuật cần nhớ

- **Không** dùng `gate_type` làm khóa cache/state/idempotent nữa; mọi khóa theo `(site_id, lane_id)`.
- **Không** lookup thiết bị theo `camera_code`/`reader_code` đơn lẻ nữa; dùng `(site_id, code)`.
- **Fusion/dedup** phải thêm `site_id`/`lane_id`; nếu không sẽ ghép chéo làn.
- **Báo cáo** không suy ra bến từ `zone`; lọc trực tiếp `site_id`.
- **Offline** phải theo bến; không dùng chung whitelist/queue.
- **An toàn:** mọi điều kiện đóng phải là AND; camera không nằm trong điều kiện cho phép; E-stop là cứng; quyết định đóng ở edge, không ở Laravel; không xếp lệnh đóng.
- **Không** xóa cột unique cũ/không siết NOT NULL trước khi backfill + code scoped xong.

---

## 6. Trạng thái bằng chứng hiện tại (không tuyên bố đã đạt)

| Chỉ tiêu / hạng mục | Trạng thái hiện tại | Bằng chứng |
|---|---|---|
| 4 làn / 2 bến | **Chưa triển khai** — 1 bến, 2 làn cố định | Inventory mục 1–2; grep `sites`/`site_id` = 0 |
| `site_id` xuyên suốt | **Chưa có** | Migration gate/vehicle events/sessions |
| RBAC theo bến | **Chưa có** — `CheckRole` toàn cục | `CheckRole.php:16-23`; routes |
| Báo cáo theo bến | **Chưa có** — chỉ `zone` | `RevenueReportingService.php:30-38,419-441` |
| Cảm biến an toàn (radar/loop/photocell) | **Chưa có** | grep code = 0; `AUTO_CLOSE_LAN_RA_NOTES.md:139` |
| Nút dừng khẩn hardware interlock | **Chưa có** | không có trong code/đấu nối; tài liệu chỉ nhắc kiểm tra nút khẩn |
| Đèn tín hiệu/còi | **Chưa có** | không có output đèn trong relay/config |
| UPS tích hợp | **Chưa có** | tài liệu khuyến nghị (`DEPLOYMENT_PLAN.md:21,40,99`); chưa có code/giám sát |
| Auto-close an toàn | **Chưa đạt** — camera-only, mặc định tắt | `.env.example:109-123`; `config/gate.php:80-101`; `GateAutoCloseService.php:104-190`; `http_relay_server.py:264-350` |
| 1.000 lượt/bến | **Chưa thực hiện** — chưa lắp đặt thực địa; benchmark là clip phòng thí nghiệm | [spec hardening](../superpowers/specs/2026-12-19-hardening-program-design.md) mục 2, 3; `docs/AI_SERVICE_EVAL.md:79-80` |
| ≥ 98% đọc đúng thực địa | **Chưa có số liệu thực địa xác nhận** — không tuyên bố đạt | `PROJECT_STATUS.md`/`AI_SERVICE_EVAL.md` là benchmark clip; spec hardening mục 3 |
| Test 0 lần hạ cần khi cảm biến báo có vật/lỗi | **Chưa thực hiện** — chưa có cảm biến | — |
| Biên bản nghiệm thu an toàn | **Chưa có** — mẫu đề xuất ở mục 9 | — |

> Không có chỉ tiêu nào ở bảng trên được tuyên bố “đã đạt” trong đợt P3. Các số liệu benchmark phòng thí nghiệm (ví dụ `CAM_IN_01` 98s, `CAM_OUT_01` 146s) **không** thay thế 1.000 lượt/bến thực địa và không phải cam kết ≥98%.

---

## 7. Lộ trình triển khai (Roadmap — TARGET ONLY)

> Diễn giải phạm vi: **1 cặp làn = 2 làn (1 vào + 1 ra)**; “1 bến đủ 2 làn” = bến 1 vận hành đủ cặp vào + ra; nhân bản sang bến 2 → tổng **4 làn/2 bến**. Nếu chủ dự án muốn 2 cặp làn (4 làn) mỗi bến, khối lượng nhân 2, kiến trúc không đổi.

### Giai đoạn 0 — Hiện trạng (baseline, KHÔNG go-live)

- 1 bến, 2 làn cấu hình (`CAM_IN_01`/`CAM_OUT_01`); relay chỉ làn RA; auto-close camera-only mặc định TẮT; chưa có cảm biến an toàn/đèn/UPS.
- **Không** go-live thương mại; chỉ thí điểm phòng thí nghiệm có giám sát.
- Việc cần làm trước GĐ1: chốt phạm vi/ngân sách; khảo sát barie/controller; chọn thiết bị an toàn; đánh giá rủi ro; chốt câu hỏi mở.

### Giai đoạn 1 — Pilot 1 cặp làn tại bến 1

**Mục tiêu:** chứng minh an toàn + tích hợp lane model + thu bằng chứng; chưa nhân bản.

- **Phần cứng:** lắp radar + loop/photocell + E-stop + limit + đèn/còi + UPS cho 1 cặp làn; controller/safety relay có safety input; đấu nối theo thiết kế P3-3.
- **Phần mềm (khi được duyệt triển khai):** `sites`/`lanes`, `site_id`/`lane_id` cho thiết bị/sự kiện/phiên; edge safety supervisor cục bộ; state/audit theo làn; API `site_code`; Gate Monitor 2 làn theo bến; RBAC nền (bến mặc định); báo cáo theo bến (bến 1).
- **Vận hành:** auto-close **mặc định TẮT**; chỉ thử có giám sát sau khi test fail-safe đạt; ghi log/audit đầy đủ; xử lý sự cố thủ công.
- **Điều kiện ra GĐ2 (exit criteria):**
  - Test fail-safe mục 10 P3-3 đạt 100% (mỗi cảm biến, E-stop, đứt dây, mất nguồn, mất mạng, camera offline/sai, relay/controller fault, UPS, reboot, manual override, 2 làn).
  - 1.000 lượt/bến (pilot) đã đo và đối soát ground truth; báo cáo ≥98% (đề xuất) hoặc quyết định bằng văn bản nếu chưa đạt; **chưa đạt thì chưa go-live**.
  - 0 lần hạ cần khi cảm biến báo có vật/lỗi/E-stop; 100% sự cố cảm biến được chặn; audit đầy đủ.
  - Biên bản nghiệm thu an toàn + đào tạo + quy trình vận hành/sự cố.
  - Đối soát dữ liệu migration (nếu đã chạy): counts/doanh thu khớp; RBAC test chéo bến.

### Giai đoạn 2 — Bến 1 đủ 2 làn (vào + ra) vận hành

**Mục tiêu:** bến 1 vận hành ổn định 24/7 với 2 làn (1 vào + 1 ra), safety đầy đủ; auto-close chỉ bật khi đủ điều kiện và có giám sát.

- Hoàn thiện safety cho cả 2 làn; RBAC/báo cáo bến 1; UI 2 làn; đối soát doanh thu.
- Chạy **2–4 tuần** có giám sát (đề xuất); theo dõi: lỗi cảm biến, lần hạ cần khi có vật (phải = 0), tỉ lệ đọc đúng, thời gian đóng, sự cố, phản hồi vận hành.
- **Điều kiện ra GĐ3:** vận hành ổn định theo tiêu chí đã chốt; 1.000 lượt/bến đạt; không sự cố an toàn nghiêm trọng; auto-close (nếu bật) chạy ổn định; dữ liệu/RBAC sẵn sàng cho bến 2.

### Giai đoạn 3 — Nhân bản bến 2 (tổng 4 làn / 2 bến)

**Mục tiêu:** bến 2 với 2 làn (1 vào + 1 ra), edge node riêng; RBAC/báo cáo 2 bến; migration/backfill hoàn tất.

- Seed bến 2 + làn; cấu hình edge node riêng (PC, relay/controller, camera/RFID, safety, UPS, DB offline riêng); device key gắn bến; `site_code` bắt buộc cho bến 2.
- RBAC: cấp `user_site_roles` cho người vận hành bến 2; không tự cấp quyền bến 2 cho admin/staff cũ; test cross-site.
- Báo cáo 2 bến + tổng hợp (nếu có quyền); đối soát; Gate Monitor chọn bến.
- **Exit:** go-live checklist mục 8–9 cho bến 2; 1.000 lượt/bến 2; safety test bến 2; audit; đào tạo; vận hành ổn định.
- **Kết quả:** 4 làn / 2 bến đúng mục tiêu; sẵn sàng nhân bản tiếp.

### Giai đoạn 4 (tuỳ chọn, ngoài P3)

- Mở rộng 2 cặp làn/bến; báo cáo tổng hợp nâng cao; tích hợp HikCentral/thiết bị thương mại; tự động hoá vận hành; nâng cấp báo cáo đo lường. Không tuyên bố trong phạm vi hiện tại.

---

## 8. Điều kiện go-live (Go/No-Go) — đề xuất, chưa đạt

> **Tất cả tiêu chí dưới đây là đề xuất tương lai.** Cột “Hiện tại” cho thấy chưa đạt; không được ghi vào bảng “đã đạt” của luận văn/báo cáo.

### 8.1 Nhóm A — An toàn phần cứng & phần mềm

| # | Tiêu chí đề xuất | Ngưỡng / cách đo | Hiện tại |
|---|---|---|---|
| A1 | Radar chống hạ cần + loop/photocell + E-stop + limit/controller OK + supervision + UPS đã lắp, đấu đúng as-built, có chứng nhận thiết bị (nếu yêu cầu PL/SIL) | 100% làn go-live; sơ đồ as-built; kiểm tra tĩnh đạt | **Chưa có** |
| A2 | Test fail-safe từng kịch bản P3-3 mục 8 | 100% kịch bản đạt; lặp ≥100 chu kỳ; log/ảnh/video | **Chưa thực hiện** |
| A3 | Không có lần hạ cần nào khi cảm biến an toàn báo có vật/lỗi/E-stop | **0 lần** trong toàn bộ test + pilot + go-live | **Chưa đo** |
| A4 | E-stop hardware interlock | 100% test khi đang mở/đang đóng/đang hạ; cả khi mất mạng/PC treo; reset cơ khí + ack | **Chưa có E-stop** |
| A5 | Lỗi cảm biến (đứt dây/mất nguồn/heartbeat/mâu thuẫn/controller fault) → không hạ tự động | 100% ca → `sensor_fault`; không auto-close; chỉ clear sau ack | **Chưa có cảm biến** |
| A6 | Camera/RFID không thể cho phép hạ cần; camera offline → auto-close tắt | Camera báo clear khi loop occupied → không đóng; camera/AI offline → không đóng | **Chưa có logic an toàn** |
| A7 | Mất Laravel/mạng → không có lệnh đóng; local safety vẫn giữ; không phát lại lệnh cũ | 100% test; log chứng minh | **Chưa có local supervisor** |
| A8 | Mất điện/pin UPS yếu/reboot → không tự hạ; khôi phục → self-test trước | 100% test; thời lượng UPS đo được ≥ mục tiêu (đề xuất ≥15 phút) | **Chưa có UPS tích hợp** |
| A9 | Đèn/còi đúng bảng trạng thái; xanh chỉ khi đủ điều kiện | 100% trạng thái; lamp test | **Chưa có đèn/còi** |
| A10 | Auto-close chỉ bật sau khi A1–A9 đạt; mặc định vẫn TẮT trong kho | Cờ cấu hình + biên bản duyệt bằng văn bản | **Chưa bật** |
| A11 | Hai làn cùng chiều/làn ra độc lập; không đóng/mở chéo; state/audit theo làn | Test 2 làn đồng thời; 0 ghi đè | **Chưa có lane** |
| A12 | Đánh giá rủi ro an toàn (PL/SIL nếu yêu cầu) bởi đơn vị/chuyên gia có thẩm quyền | Báo cáo đánh giá + chấp thuận của chủ dự án | **Chưa có** |

### 8.2 Nhóm B — 1.000 lượt/bến & độ chính xác ALPR (đề xuất)

| # | Tiêu chí đề xuất | Định nghĩa / cách đo | Hiện tại |
|---|---|---|---|
| B1 | **1.000 lượt/bến** | Mỗi bến go-live có ≥1.000 lượt xe qua cổng được ghi nhận và đối chiếu ground truth; phân bổ hợp lý theo làn/khung giờ; ghi rõ thời gian, điều kiện (ngày/đêm/mưa nếu có), cách đếm; lưu raw log + ground truth | **Chưa thực hiện** — chưa lắp đặt thực địa; benchmark clip phòng thí nghiệm không thay thế |
| B2 | **≥ 98% đọc đúng biển số** | Tử số = số lượt biển đọc đúng hoàn toàn so với ground truth (đúng từng ký tự, theo chuẩn TT 24/2023/TT-BCA); mẫu số = tổng lượt ground truth; báo cáo riêng tỷ lệ `UNVERIFIED`/sửa tay; không “làm đẹp” bằng cách loại lượt khó | **Chưa có số liệu thực địa xác nhận**; không tuyên bố đạt |
| B3 | Đo ban đêm/mưa (nếu có) | Báo cáo riêng; không gộp để che yếu kém | **Chưa có** |
| B4 | Đối soát doanh thu & phiên | 1.000 lượt khớp phiên/doanh thu; 0 thất thoát/thu trùng; audit | **Chưa có** |
| B5 | Lỗi cảm biến trong 1.000 lượt | Ghi nhận đầy đủ fault/ack; 0 lần hạ cần khi cảm biến báo có vật/lỗi | **Chưa có cảm biến** |
| B6 | Quy trình xử lý ngoại lệ | Thủ công (mở/đóng/sửa biển/thanh toán) được test; đào tạo; biên bản | **Chưa có** |

> **Quan trọng:** 1.000 lượt/bến và ≥98% là **chỉ tiêu đề xuất tương lai**, không phải kết quả hiện có. Nếu chưa đạt, chưa go-live; ghi trung thực vào luận văn (hiện trạng: nguyên mẫu, benchmark phòng thí nghiệm).

### 8.3 Nhóm C — Dữ liệu, RBAC, báo cáo, vận hành

| # | Tiêu chí đề xuất | Cách đo | Hiện tại |
|---|---|---|---|
| C1 | Migration/backfill hoàn tất, 0 orphan, 100% event/session active có site/lane hợp lệ; counts/doanh thu trước–sau khớp | Script đối soát + báo cáo | **Chưa triển khai** |
| C2 | `site_id`/`lane_id` xuyên suốt; không còn lookup theo mã đơn/khóa state theo `gate_type`; fusion không chéo làn | Rà code + test 2 làn/2 bến | **Chưa** |
| C3 | RBAC theo bến: staff bến A không truy cập/override bến B (403/404); admin chỉ bến được cấp; audit | Test cross-site + log | **Chưa** |
| C4 | Báo cáo doanh thu 4 nguồn theo bến khớp số liệu; `zone` là bộ lọc con; tổng bến 1 khớp trước/sau | Đối soát kế toán + test | **Chưa** |
| C5 | API `site_code` hoạt động; client/thiết bị cũ tương thích; nhập nhằng → 422 fail-closed | Test contract + thiết bị cũ | **Chưa** |
| C6 | Offline theo bến: whitelist/queue/DB riêng; không mở nhầm bến; sync đúng bến | Test 2 bến offline; log | **Chưa** |
| C7 | Gate Monitor/UI 4 làn/2 bến đúng; đèn trạng thái an toàn; không hiển thị sai trạng thái | Kiểm thử UI + người dùng | **Chưa** |
| C8 | Backup/rollback, giám sát, cảnh báo, log đầy đủ; quy trình sự cố; đào tạo | Diễn tập + biên bản | **Chưa** |
| C9 | Biên bản nghiệm thu đầy đủ chữ ký (mục 9); hồ sơ as-built; chứng nhận thiết bị | Hồ sơ | **Chưa** |

**Go/No-Go:** chỉ go-live khi **tất cả** A1–A12, B1–B6, C1–C9 đạt (hoặc có miễn trừ bằng văn bản của chủ dự án đối với tiêu chí không an toàn, ghi rõ rủi ro). Bất kỳ tiêu chí an toàn nào (A1–A12) không đạt → **NO-GO**. Hiện tại: **NO-GO** (chưa có cảm biến an toàn, chưa có 1.000 lượt/98%, chưa có 4 làn/2 bến).

---

## 9. Checklist biên bản nghiệm thu (mẫu đề xuất — chưa thực hiện)

> Mẫu này dùng cho từng làn/bến khi triển khai; **tất cả ô đang trống**, không phải biên bản đã ký. Đính kèm bằng chứng: ảnh, sơ đồ as-built, log, video, kết quả đo, chứng nhận thiết bị.

### A. Hồ sơ & thiết bị
- [ ] Danh mục thiết bị: radar, loop, photocell, E-stop, limit switch, controller/safety relay, đèn/còi, UPS, IO module, relay; model/serial/firmware/chứng nhận.
- [ ] Sơ đồ as-built từng làn (nguồn, tín hiệu, COM/kênh, địa chỉ IP, vị trí lắp); nhãn dây.
- [ ] Cấu hình controller barie/safety relay (safety input, chế độ auto-close nội bộ, thời gian, ngưỡng).
- [ ] Cấu hình UPS (tải, thời lượng, tín hiệu giám sát); biên bản đo.
- [ ] Hồ sơ đấu nối E-stop NC latching, EOL/supervision, nối đất/chống sét/IP65.

### B. An toàn & kiểm thử fail-safe
- [ ] Kiểm tra tĩnh: E-stop, NC/EOL, limit, controller fault, đèn/còi.
- [ ] Test từng cảm biến chặn hạ cần độc lập; tổ hợp; mâu thuẫn tín hiệu.
- [ ] Test vật/người xuất hiện khi đang hạ → dừng/đảo chiều; 0 lần tiếp tục hạ.
- [ ] Test E-stop khi đang mở/đang đóng/đang hạ; cả khi mất mạng/PC treo; reset cơ khí + ack.
- [ ] Test đứt dây/mất nguồn/heartbeat/controller fault → `sensor_fault`, không auto-close, ack đúng.
- [ ] Test camera báo clear khi loop occupied → không đóng; camera/AI offline → auto-close tắt.
- [ ] Test mất Laravel/mạng → không lệnh đóng; local safety giữ; không phát lại lệnh cũ.
- [ ] Test mất điện/pin UPS yếu/reboot → không tự hạ; khôi phục → self-test.
- [ ] Test relay/CH2 dính/controller lỗi → không hạ; phát hiện/cảnh báo.
- [ ] Test `manual_override` hold/release/ack; không bypass; hết TTL không tự đóng.
- [ ] Test đèn đỏ/xanh/vàng/còi theo bảng trạng thái.
- [ ] Test 2 làn độc lập; lặp ≥100 chu kỳ; ghi log/ảnh/video.
- [ ] Kết luận: 0 lần hạ cần khi cảm biến báo có vật/lỗi/E-stop; 100% kịch bản fail-safe đạt.
- [ ] Đánh giá rủi ro an toàn (PL/SIL nếu yêu cầu) và chấp thuận của chủ dự án.

### C. 1.000 lượt/bến & độ chính xác
- [ ] Kế hoạch đo: thời gian, làn, khung giờ, điều kiện (ngày/đêm/mưa), phương pháp ground truth, người đối chiếu.
- [ ] ≥1.000 lượt/bến đã ghi nhận; raw log + ground truth lưu trữ.
- [ ] Báo cáo tỷ lệ đọc đúng (định nghĩa rõ); đạt ≥98% (đề xuất) hoặc kết luận chưa đạt + hành động khắc phục.
- [ ] Báo cáo riêng đêm/mưa (nếu có) và `UNVERIFIED`/sửa tay.
- [ ] Đối soát phiên/doanh thu 1.000 lượt; 0 thất thoát/thu trùng; audit.
- [ ] Ghi nhận lỗi cảm biến trong 1.000 lượt; 0 lần hạ cần khi cảm biến báo có vật/lỗi.

### D. Dữ liệu, RBAC, báo cáo
- [ ] Migration/backfill: counts, 0 orphan, 100% site/lane hợp lệ; đối soát doanh thu trước/sau.
- [ ] Test 2 làn cùng chiều: fusion/dedup không chéo; state/key/audit theo `lane_id`.
- [ ] Test 2 bến trùng mã thiết bị: lookup đúng bến; `site_code`/device key; 422 khi nhập nhằng.
- [ ] RBAC: staff/admin bến A không truy cập/override bến B; `site_code=all` đúng quyền; audit.
- [ ] Báo cáo 4 nguồn theo bến khớp; `zone` con; tổng hợp đúng.
- [ ] Offline theo bến: whitelist/queue/DB riêng; test mất mạng 2 bến; không mở nhầm.
- [ ] Gate Monitor/UI 4 làn/2 bến; trạng thái an toàn hiển thị đúng.

### E. Vận hành, đào tạo, pháp lý
- [ ] Quy trình xử lý sự cố (kẹt xe, E-stop, mất điện, cảm biến lỗi, mất mạng, xe ra bến khác); diễn tập.
- [ ] Đào tạo trực ban (web + mobile + thủ công); danh sách ký nhận.
- [ ] Bảo trì định kỳ (cảm biến, E-stop test, UPS test, limit, đèn); lịch/lịch sử.
- [ ] Backup/rollback; giám sát/cảnh báo; log lưu trữ; thời hạn.
- [ ] Hồ sơ pháp lý/an toàn (nếu có); bảo hiểm; đánh giá rủi ro; chấp thuận của chủ dự án.
- [ ] Biên bản nghiệm thu có chữ ký: chủ dự án/đại diện bến, kỹ thuật vận hành, đơn vị lắp đặt/nhà cung cấp, (nếu có) chuyên gia an toàn.

### F. Kết luận
- [ ] **GO** (chỉ khi tất cả nhóm A–E đạt) / [ ] **NO-GO** (ghi rõ lý do, điều kiện khắc phục, thời hạn).
- Chữ ký / ngày / phiên bản firmware–software / mã commit triển khai: ______________________

---

## 10. Rủi ro & câu hỏi mở

### Rủi ro

1. **Không có controller barie phù hợp safety input:** LCUS-2/remote hiện tại không đạt; cần nâng cấp barie/controller → chi phí/thời gian, có thể phải thay barie. Không có phương án này thì không go-live an toàn.
2. **Camera-only auto-close bị bật nhầm:** cờ đang TẮT; bất kỳ thay đổi nào bật `GATE_AUTO_CLOSE_ENABLED`/`RELAY_AUTO_CLOSE_ENABLED`/`allow_close_actions` trước khi an toàn đạt là rủi ro nghiêm trọng; phải có kiểm soát cấu hình/audit.
3. **Fusion chéo làn / state ghi đè:** nếu triển khai thiếu sửa `CameraEventProcessor`/cache keys → gán sai phiên/đóng nhầm làn; test 2 làn cùng chiều là bắt buộc.
4. **Báo cáo sai bến:** nếu chỉ thêm cột mà không sửa `RevenueReportingService`/controllers → gộp/sót doanh thu; đối soát bắt buộc.
5. **RBAC hở:** nếu quên `EnsureSiteAccess`/scope query → staff bến A xem/override bến B; test cross-site bắt buộc; 404/403 đúng.
6. **Migration lỗi:** mất/sai dữ liệu lịch sử; cần backup/rollback + đối soát; không xóa cột cũ ngay.
7. **Offline mở nhầm bến:** dùng chung whitelist → xe bến A mở barie bến B offline; phải tách DB/whitelist theo bến.
8. **Chi phí/vận hành vượt kỳ vọng:** 2 bến × thiết bị an toàn + edge node + bảo trì; cần dự toán trước khi chốt.
9. **Chưa có đánh giá rủi ro/pháp lý an toàn:** không được tuyên bố đạt chuẩn khi chưa có; cần đơn vị có thẩm quyền.
10. **Phạm vi thời gian bảo vệ:** P3 chỉ là thiết kế; nếu không đủ thời gian, ghi rõ là hướng phát triển, không tuyên bố đã làm.

### Câu hỏi mở (cần chủ dự án chốt)

1. Mã/tên bến 2; số làn mỗi bến (2 làn hay 2 cặp làn); mã thiết bị bến 2.
2. Chính sách xe vào bến A – ra bến B; xử lý phí/phiên.
3. Thẻ RFID dùng chung toàn hệ hay giới hạn theo bến cấp.
4. Quyền admin tổng hợp (`site_access_all`): có cần, ai được cấp, audit thế nào.
5. Báo cáo bến gồm 3 nguồn kiosk hay chỉ doanh thu cổng; có cần snapshot `site_id` trên `contracts`.
6. Giá/biểu phí theo bến có khác nhau không.
7. Mức PL/SIL mục tiêu, chủng loại thiết bị an toàn, ngân sách; ai đánh giá rủi ro; fail-open/fail-closed khi mất điện.
8. Ai được `hold_open`/`ack_fault`; quy trình xử lý sự cố; đào tạo.
9. Thời gian/thứ tự pilot; có nằm trong thời gian bảo vệ không; bến nào pilot; thời lượng giám sát.
10. Có cần tích hợp báo cháy/khẩn cấp khác (mở barie khi cháy) không.

---

## 11. Tài liệu tham chiếu

- [Kiểm kê giả định 1 bến/2 làn](../architecture/p3-hardcoded-single-site-inventory.md)
- [Thiết kế mục tiêu đa bến/đa làn](../architecture/p3-multisite-target-design.md)
- [Thiết kế an toàn barie](../architecture/p3-hardware-safety-design.md)
- [ERD mục tiêu (Archify)](../architecture/p3-multisite-target-erd.html)
- [Data-flow 2 bến (Archify)](../architecture/p3-two-site-dataflow.html)
- [Spec hardening — D8](../superpowers/specs/2026-12-19-hardening-program-design.md)
- [Plan P3](../superpowers/plans/archive/2026-12-19-p3-multisite-safety-design.md)
- Bằng chứng hiện trạng: `ai_service/roi_config.json:2,30`; `ai_service/stream_server.py:47-58,98-101`; `GateMonitorService.php:37-43,66-67,290-294,484-506`; `GateAutoCloseService.php:21-27,104-190`; `GateBarrierService.php:26-28,88-151,180-198`; `CameraEventProcessor.php:123,348-349,700`; `RfidEventProcessor.php:66,542`; `RevenueReportingService.php:30-38,419-441`; `CheckRole.php:16-23`; `routes/web.php:70-78`; `2026_10_28_000003_create_gate_hardware_tables.php:17,32`; `scripts/http_relay_server.py:264-350,362-376`; `scripts/install_edge_services_nssm.ps1:66-75`; `.env.example:109-123`; `docs/AUTO_CLOSE_LAN_RA_NOTES.md:20,139,154`; `CameraGateController.php:26`.

---

## 12. Trạng thái ADR & bước tiếp theo

- **Trạng thái:** Proposed — **chưa được duyệt**, **chưa triển khai**. Cần chủ dự án xác nhận các câu hỏi mở (mục 10) và phê duyệt thiết kế trước khi lập kế hoạch thực thi.
- **Không** sửa `ARCHITECTURE.md`, plan checkbox, `docs/reports/` trong đợt này; Lead sẽ hợp nhất ADR/quyết định vào tài liệu kiến trúc sau khi duyệt.
- **Khuyến nghị bước tiếp theo (nếu được duyệt):** (1) chốt câu hỏi mở + đánh giá rủi ro an toàn; (2) khảo sát/đấu thầu thiết bị an toàn; (3) lập kế hoạch triển khai P3 chi tiết (migration + code + test) với thứ tự expand→backfill→contract; (4) pilot theo lộ trình mục 7; (5) chỉ go-live khi đạt mục 8–9.
- **Ghi chú trung thực:** ADR này mô tả **đích đến** và **các phương án bị loại**; nó không phải bằng chứng hệ thống đã an toàn hay đã đa bến. Hiện trạng: 1 bến/2 làn, camera-only auto-close mặc định tắt, chưa có cảm biến an toàn → **chưa đạt tiêu chí an toàn doanh nghiệp**.
