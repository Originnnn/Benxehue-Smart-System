# P3-3 — Thiết kế an toàn barie: radar chống hạ cần, loop/photocell, nút dừng khẩn, đèn tín hiệu, UPS

**Ngày lập:** 2026-12-19
**Trạng thái:** **TARGET ONLY – NOT IMPLEMENTED**. Thiết kế an toàn; **không sửa code, schema, cấu hình runtime hay đấu nối phần cứng** trong đợt P3.
**Kiểm kê hiện trạng:** [p3-hardcoded-single-site-inventory.md](./p3-hardcoded-single-site-inventory.md)
**Thiết kế đa bến:** [p3-multisite-target-design.md](./p3-multisite-target-design.md)
**ADR:** [ADR-2026-12-19-multisite-safety.md](../ADR/ADR-2026-12-19-multisite-safety.md)

> ## KẾT LUẬN TRUNG THỰC VỀ HIỆN TRẠNG
> **Hệ thống hiện tại KHÔNG đạt tiêu chí an toàn doanh nghiệp cho điều khiển barie.**
> - Auto-close hiện tại là **camera-only** (`clear_confirmed` + thời gian trống), **mặc định TẮT** (`GATE_AUTO_CLOSE_ENABLED=false`, `RELAY_AUTO_CLOSE_ENABLED=0`); `allow_close_actions=false`/`RELAY_ALLOW_CLOSE_ACTIONS=0` chặn cứng lệnh close/lock.
> - **Chưa có bất kỳ cảm biến an toàn nào** (radar chống hạ cần, vòng từ/loop, photocell, công tắc hành trình an toàn, nút dừng khẩn phần cứng) trong code hay đấu nối; relay LCUS-2 chỉ có 2 kênh điều khiển mở/đóng, không có đầu vào safety.
> - **Chưa có đèn tín hiệu, chưa có UPS tích hợp giám sát, chưa có trạng thái `sensor_fault`/`safety_blocked`/`manual_override`** theo nghĩa an toàn; `manual_override` hiện chỉ là cache TTL 30 giây.
> - Vì vậy: **không được bật auto-close trong vận hành thật**; chỉ thí điểm có giám sát, khu vực trống, người giữ nút dừng khẩn. Đây là hạn chế của nguyên mẫu, không phải tính năng đã đạt chuẩn. Mọi nội dung dưới đây là **đề xuất tương lai**.

---

## 1. Bằng chứng hiện trạng

| Bằng chứng | Nội dung |
|---|---|
| `.env.example:109-123` | `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false`; `GATE_BARRIER_HARDWARE_GATE_TYPES=out`; `GATE_AUTO_CLOSE_ENABLED=false`; `RELAY_ALLOW_CLOSE_ACTIONS=0`; `RELAY_AUTO_CLOSE_ENABLED=0`; chỉ làn RA dùng relay (CH1 mở, CH2 đóng), làn vào chưa tới relay. |
| `kiosk_rental/config/gate.php:80-101` | Chặn close/lock nếu `allow_close_actions=false`; auto-close chỉ làn RA; comment ghi rõ “Chưa có cảm biến an toàn phần cứng — bật chỉ cho thí điểm có giám sát.” |
| `GateAutoCloseService.php:10-18,104-190` | Nguồn xác nhận làn trống duy nhất là `lane-state` từ camera (`clear_confirmed` + `empty_since` + `clear_seconds`); không có điều kiện cảm biến; chỉ `gate_type === out`. |
| `ai_service/alpr_pipeline.py:306-320` | AI chỉ phát `lane-state` cho làn RA, khi `GATE_AUTO_CLOSE_ENABLED` bật; `clear_confirmed` dựa trên `clearance_zone` của camera (`:503-511`), không phải cảm biến an toàn. |
| `scripts/http_relay_server.py:264-350` | `handle_lane_state` đóng CH2 khi camera clear sau `armed_at` + `clear_seconds`; **không đọc bất kỳ input cảm biến/E-stop/limit switch nào**. |
| `scripts/http_relay_server.py:362-376` | Lệnh `close`/`lock` bị từ chối nếu `allow_close_actions=false`; đây là chặn phần mềm, không phải interlock phần cứng. |
| `CameraGateController.php:26` (comment tại `handleLaneState`) | “Tín hiệu này KHÔNG thay thế cảm biến an toàn chống kẹt.” |
| `docs/AUTO_CLOSE_LAN_RA_NOTES.md:20,139,154` | “Chưa có cảm biến an toàn phần cứng — đã được cảnh báo rủi ro; không coi là đạt chuẩn production”; “Camera + RFID không phải cảm biến an toàn”; cần lắp tối thiểu cảm biến chống kẹt phần cứng trước production. |
| `docs/HUONG_DAN_DAU_NOI_RELAY_REMOTE.md:160-169` | Bo barie có thể tự auto-close độc lập phần mềm; phải kiểm tra loop/radar/photocell/rìa an toàn; nếu chưa xác nhận thì tắt auto-close. |
| `docs/DEPLOYMENT_PLAN.md:94` | Câu hỏi mở: barie khi PC sập/mất điện fail-open hay fail-closed; có nút/khóa cơ không; chống hạ barie khi còn xe (loop/photocell tầng phần cứng). |
| `GateBarrierService.php:88-151` | `manualOverride` lưu `manual_barrier:{gateType}` / `barrier_source:{gateType}` TTL 30s; audit `target_id` 1/2; không có kiểm tra cảm biến/không có trạng thái an toàn. |
| Grep toàn repo `radar\|photocell\|loop detector\|cảm biến an toàn\|nút dừng khẩn\|interlock\|UPS` | Trong code/config: **không có** tích hợp cảm biến an toàn/đèn/UPS; chỉ có ghi chú trong tài liệu (`docs/`) và comment cảnh báo. |

**Hệ quả:** trạng thái “an toàn” hiện tại chỉ dựa vào (a) cờ phần mềm tắt close, (b) vận hành thủ công có người giám sát. Không có lớp an toàn độc lập nào chống hạ cần trúng xe/người khi camera báo sai (bị che, lóa, đêm, mưa), khi phần mềm lỗi, hay khi relay/PC treo.

---

## 2. Mục tiêu an toàn và chuẩn tham chiếu (đề xuất)

### 2.1 Chức năng an toàn (Safety Functions — SF)

| ID | Chức năng an toàn | Yêu cầu tối thiểu |
|---|---|---|
| SF1 | **Không hạ cần khi có xe/người trong vùng nguy hiểm** | Radar + loop/photocell + controller safety input; bất kỳ cảm biến nào phát hiện vật cản → cấm hạ; nếu đang hạ → dừng/đảo chiều. |
| SF2 | **Dừng khẩn cấp bằng phần cứng** | Nút dừng khẩn NC latching đấu cứng vào safety input/chuỗi ngắt mạch cuộn đóng; phần mềm không thể vô hiệu hóa. |
| SF3 | **Phát hiện lỗi cảm biến/đứt dây và fail-safe** | Giám sát NC/EOL, heartbeat, tính hợp lệ; lỗi → không hạ tự động; khóa trạng thái đến khi khắc phục + xác nhận. |
| SF4 | **Cảnh báo trạng thái cho người lái/trực ban** | Đèn đỏ/xanh/vàng (và còi) theo làn; xanh chỉ khi đủ điều kiện an toàn. |
| SF5 | **Duy trì an toàn khi mất điện/nguồn** | UPS cho PC edge, switch, controller, cảm biến; mất điện → không tự hạ; sau khôi phục → self-test trước khi cho phép auto. |
| SF6 | **Truy vết và kiểm chứng** | Lưu trạng thái cảm biến, lệnh, override, E-stop, lỗi, ack; audit bất biến; test fail-safe có bằng chứng. |

### 2.2 Chuẩn / mức hiệu năng đề xuất

- Đề xuất đánh giá theo **IEC 61508 / IEC 62061 (SIL)** và **ISO 13849-1 (PL)**; mức mục tiêu sơ bộ **PL d / SIL 2** cho chức năng chống hạ cần và E-stop, **do đơn vị/chuyên gia an toàn có thẩm quyền đánh giá rủi ro và chốt**.
- Tài liệu này **không** công bố hệ thống đã đạt PL/SIL hay được chứng nhận; không thay thế đánh giá rủi ro pháp lý/an toàn lao động.
- Thiết bị an toàn phải có chứng nhận phù hợp (nếu yêu cầu PL d/SIL 2); không dùng module relay thường (LCUS-2) làm phần tử an toàn.
- Yêu cầu vận hành: cảm biến an toàn, controller/safety relay, E-stop, nguồn UPS, đèn tín hiệu có thể khác nhà cung cấp; chốt danh mục thiết bị sau khảo sát.

### 2.3 Nguyên tắc bất di bất dịch (đề xuất chốt trong ADR)

1. **Chỉ hạ cần khi TẤT CẢ cảm biến an toàn xác nhận an toàn** (AND logic, không phải OR).
2. **Lỗi/không rõ cảm biến → KHÔNG hạ tự động** (fail-safe; unknown ≠ clear).
3. **Camera và RFID KHÔNG phải cảm biến an toàn.** Chúng chỉ cung cấp thông tin kích hoạt/nhận diện; không bao giờ là điều kiện cho phép hạ cần. Camera có thể phủ quyết (báo có xe) nhưng không thể cho phép.
4. **Nút dừng khẩn là hardware interlock**: đấu cứng, ngắt mạch đóng/đưa controller về trạng thái an toàn; hoạt động kể cả khi mất mạng, treo PC, lỗi phần mềm; không có lệnh phần mềm nào thay thế hay vô hiệu hóa.
5. **Hai lớp bảo vệ độc lập:** (a) lớp controller/safety relay phần cứng (chống hạ kể cả khi phần mềm lỗi); (b) lớp phần mềm/edge supervisor (chỉ phát lệnh đóng khi đủ điều kiện, giám sát, audit). Thiếu lớp (a) → không đạt go-live.
6. **Quyết định đóng phải cục bộ tại edge (local), không phụ thuộc WAN/Laravel.** Mạng/API chỉ phục vụ nghiệp vụ/giám sát/audit; mất mạng → an toàn vẫn do hardware + edge local đảm bảo.
7. **Không tự hạ khi khởi động lại, sau mất điện, sau lỗi, sau khi mở thủ công, hoặc khi có người đang trong vùng.** Auto-close chỉ “armed” sau khi barrier đã mở đúng cách và có lệnh mở tự động hợp lệ.
8. **Manual override không được vượt quá lớp an toàn.** Chỉ “giữ mở”/“xác nhận lỗi”/“nhả”; muốn đóng vẫn phải qua điều kiện an toàn (và hardware).
9. **Tín hiệu đèn phải trung thực:** xanh chỉ khi cần đã mở hẳn + vùng an toàn + không lỗi; còn lại đỏ (hoặc vàng nháy khi đang chuyển động/lỗi).

---

## 3. Tín hiệu an toàn — đầu vào/đầu ra

> Mỗi làn có bộ tín hiệu riêng; map theo `site_id` + `lane_id`. Danh sách dưới đây là **đề xuất thiết kế**, không phải thiết bị đã lắp.

### 3.1 Đầu vào (Inputs)

| ID | Tín hiệu | Thiết bị/ví dụ | Loại tiếp điểm / giao diện | Trạng thái “an toàn/clear” | Ghi chú an toàn |
|---|---|---|---|---|---|
| `RADAR_CLEAR` | Radar chống hạ cần — vùng dưới cần (và vùng chờ/đuôi xe nếu có) | Radar an toàn 24/77 GHz hoặc laser scanner an toàn (PL d/SIL 2 nếu yêu cầu); 1–2 đầu mỗi làn | Relay NC/NO, PNP/NPN, RS485/Modbus; ưu tiên đầu ra an toàn | Không phát hiện vật trong vùng nguy hiểm | Nên dùng ≥2 vùng/đầu hoặc 2 công nghệ khác nhau; radar không nhìn thấy người nằm thấp → cần loop/photocell bổ sung. |
| `LOOP_CLEAR` | Vòng từ (inductive loop) dưới cần/lòng làn | Loop detector công nghiệp, loop nhúng đường | Relay NC (fail-safe) hoặc dry contact vào controller/IO | Không có xe trên vòng (loop inactive) | Đứt dây/loop hỏng → trạng thái không an toàn; cần giám sát. |
| `PHOTOCELL_CLEAR` | Cảm biến quang chắn ngang làn tại vị trí cần barie | Through-beam photocell an toàn (bộ phát–thu) | Relay NC; nếu tia bị chắn → occupied | Tia thông, không vật chắn | Lệch trục/bẩn/mất nguồn → phải báo lỗi, không coi là clear. |
| `ESTOP_OK` | Nút dừng khẩn (mushroom, latching NC) | Nút E-stop bốt bảo vệ + gần barie (nếu cần); 2 kênh NC nếu controller hỗ trợ | NC, đấu nối tiếp vào safety input/chuỗi ngắt cuộn đóng | Chưa nhấn (mạch kín) | **Hardware interlock**; không đi qua phần mềm; nhấn → ngắt mạch đóng, thả cần/giữ; reset bằng thao tác cơ khí (twist-release) + xác nhận. |
| `BARRIER_OPEN_LIMIT` | Công tắc hành trình cần mở hẳn | Limit switch trên barie | NC/NO vào controller; đọc về edge | Cần đã mở hết | Chỉ cho phép auto-close khi xác nhận đã mở hết. |
| `BARRIER_CLOSED_LIMIT` | Công tắc hành trình cần đóng hẳn | Limit switch | Tương tự | Cần đã đóng hết | Xác nhận trạng thái/đóng; phát hiện kẹt giữa hành trình. |
| `CONTROLLER_OK` | Relay báo lỗi controller/bo barie | Fault relay NC của controller | NC vào IO/edge | Controller bình thường | Mất tín hiệu/ngắn mạch → `sensor_fault`. |
| `UPS_ON_BATTERY` / `UPS_LOW_BATTERY` | Trạng thái UPS | Dry contact/SNMP/USB-NUT | Digital input | Có điện lưới, pin OK | Không thuộc chuỗi cơ khí; dùng để cấm auto-close khi pin yếu, cảnh báo, shutdown an toàn. |
| `MAINT_KEYSWITCH` (tuỳ chọn) | Công tắc chế độ bảo trì | Keyswitch tại bốt | NC/NO vào controller/IO | Chế độ vận hành | Khi bảo trì: cấm auto-close; chỉ mở/khóa bằng tay có kiểm soát. |
| `IO_SUPERVISION` | Giám sát dây/nguồn cảm biến (EOL resistor, heartbeat) | Module IO an toàn / controller | Supervision | Mạch kín đúng giá trị, heartbeat đúng hạn | Đứt dây/ngắn mạch/mất nguồn → `sensor_fault`; **không được coi là clear**. |

### 3.2 Đầu ra (Outputs)

| ID | Tín hiệu | Thiết bị/ví dụ | Giao diện | Ý nghĩa / fail-safe |
|---|---|---|---|---|
| `BAR_OPEN_CMD` | Lệnh mở barie | Controller barie (input OPEN) hoặc relay kênh mở | Dry contact NO (xung) | Mở làn khi nghiệp vụ hợp lệ; vẫn phải qua controller. Hiện dùng LCUS-2 CH1 cho làn RA; làn vào chưa đấu. |
| `BAR_CLOSE_CMD` | Lệnh đóng barie | Controller barie (input CLOSE), **không** đấu trực tiếp cuộn đóng khi chưa có safety | Dry contact NO (xung) | Chỉ phát khi `SAFE_TO_CLOSE=true`; controller safety input vẫn có thể từ chối/đảo chiều. |
| `ESTOP_RESET` | (Không có trong phần mềm) | Nút reset cơ khí/khóa | — | Reset E-stop chỉ bằng cơ khí + xác nhận; phần mềm không có lệnh “bypass E-stop”. |
| `SIGNAL_GREEN` | Đèn xanh làn | Đèn LED báo hiệu 2–3 màu | Relay/controller output | Sáng **chỉ khi** cần mở hẳn + vùng an toàn + không lỗi + không override giữ mở. |
| `SIGNAL_RED` | Đèn đỏ làn | Đèn LED | Relay/controller output | Mặc định sáng khi không xanh; sáng khi đóng/đang đóng/lỗi/có vật. |
| `SIGNAL_AMBER` (tuỳ chọn) | Đèn vàng nháy | Đèn LED | Output | Nháy khi cần đang mở/đóng; có thể dùng thay đỏ trong chuyển động. |
| `BUZZER` (tuỳ chọn) | Còi cảnh báo hạ cần | Còi 24V | Output | Kêu trước/during đóng; không thay thế cảm biến. |
| `FAULT_ALARM` | Cảnh báo lỗi tại chỗ/trung tâm | Đèn lỗi/còi/IO | Output + phần mềm | Kích khi `sensor_fault`/`estop`/mất kết nối cảm biến. |

### 3.3 Nguyên tắc đấu nối

- **NC fail-safe:** các cảm biến/ nút khẩn dùng tiếp điểm thường đóng (NC) để mất dây/mất nguồn = trạng thái không an toàn. Dùng điện trở cuối đường (EOL) và module giám sát dây để phân biệt “mở do vật” với “đứt dây”.
- **Chuỗi E-stop cứng:** E-stop NC nối tiếp trong mạch cấp nguồn cuộn đóng/ safety input của controller; nếu controller có 2 kênh, dùng 2 kênh và giám sát. Không dùng relay phần mềm/đèn báo làm thay.
- **Controller có safety input:** radar/loop/photocell đấu vào safety input (hoặc safety relay) để controller **tự** không hạ khi có vật; phần mềm đọc song song để biết trạng thái và audit.
- **Không dùng LCUS-2 làm lớp an toàn:** LCUS-2 chỉ 2 relay USB/COM, không có đầu vào an toàn, không chứng nhận. Ở giai đoạn pilot có thể giữ CH1 mở; **không bật CH2 auto-close** cho đến khi có controller/safety chain đạt.
- **Cách ly nguồn:** nguồn controller/cảm biến/đèn tách khỏi nguồn PC; UPS cấp cho PC + switch + controller + cảm biến; chống sét/surge, nối đất chung theo hướng dẫn nhà sản xuất; hộp ngoài trời IP65.
- **Ghi nhãn:** mỗi dây/đầu vào có nhãn `SITE-LANE-SIGNAL`; sơ đồ as-built lưu cùng biên bản nghiệm thu.

---

## 4. Nguyên tắc logic hạ cần

### 4.1 Điều kiện cho phép hạ cần (AND — tất cả phải đúng)

```
SAFE_TO_CLOSE(lane, t) =
    ESTOP_OK                              // mạch E-stop kín, chưa nhấn
  ∧ RADAR_CLEAR                           // radar không phát hiện vật
  ∧ LOOP_CLEAR                            // vòng từ trống
  ∧ PHOTOCELL_CLEAR                       // tia quang thông
  ∧ IO_SUPERVISION_OK                     // dây/nguồn/EOL đúng, heartbeat đúng hạn
  ∧ CONTROLLER_OK                         // controller không báo lỗi
  ∧ BARRIER_OPEN_LIMIT                    // cần đã mở hết
  ∧ UPS_OK                                // có điện lưới, pin không yếu
  ∧ AUTO_CLOSE_ENABLED                    // cờ cấu hình (mặc định false)
  ∧ LANE_ARMED                            // đã mở tự động hợp lệ, chưa đóng cho chu kỳ này
  ∧ (now − armed_at) ≥ min_open_hold      // đã đủ thời gian mở tối thiểu
  ∧ (now − last_occupied_clear_at) ≥ sensor_clear_hold  // vùng an toàn trống liên tục
  ∧ ¬MANUAL_HOLD                          // không có người giữ mở/bảo trì
  ∧ ¬FAULT_LATCHED                        // không có sensor_fault chưa ack
  ∧ CAMERA_NOT_OCCUPIED                   // camera chỉ có thể phủ quyết, không thể cho phép
```

- **Bất kỳ biến nào `false`/`unknown` → không đóng.**
- `CAMERA_NOT_OCCUPIED` chỉ là điều kiện phủ quyết bổ sung; **không** xuất hiện như điều kiện cho phép. Nếu camera/ AI chết hoặc không có `lane-state`, auto-close bị vô hiệu (fail-safe) — không được suy diễn “không thấy xe = trống”.
- **Hai lớp:** (1) controller/safety relay phần cứng chặn hạ nếu radar/loop/photocell/E-stop yêu cầu; (2) edge supervisor chỉ phát `BAR_CLOSE_CMD` khi `SAFE_TO_CLOSE`. Cả hai phải đồng ý.
- **Trước khi hạ:** đèn vàng/còi cảnh báo trước tối thiểu `pre_close_warning_seconds` (đề xuất ≥ 2s); `SIGNAL_GREEN` tắt trước khi bắt đầu hạ.
- **Trong khi hạ:** giám sát liên tục; bất kỳ cảm biến nào mất clear/ lỗi → controller dừng/đảo chiều; supervisor chuyển `safety_blocked`/`sensor_fault`, hủy arm, không thử lại tự động cho đến khi vùng trống ổn định + điều kiện đủ.
- **Sau khi đóng:** xác nhận `BARRIER_CLOSED_LIMIT`; nếu không có feedback → `barrier_state=unknown`, `sensor_fault` (không coi là đã đóng).
- **Thời gian đề xuất (cần hiệu chỉnh thực địa):** `sensor_clear_hold` ≥ 3s liên tục (bằng hoặc lớn hơn `GATE_AUTO_CLOSE_CLEAR_SECONDS` hiện tại); `min_open_hold` ≥ 2s; `pre_close_warning` ≥ 2s; timeout nhận sensor ≤ 200–500 ms; stale command > 1s bị hủy. Đây là **giá trị đề xuất**, chưa đo.

### 4.2 Vai trò của camera, RFID và nghiệp vụ

| Nguồn | Được dùng để | Không được dùng để |
|---|---|---|
| Camera ALPR | Nhận diện biển, kích hoạt nghiệp vụ, hiển thị, cảnh báo; có thể **phủ quyết** close nếu báo còn xe | Không phải cảm biến an toàn; không được một mình cho phép close; không thay loop/radar/photocell |
| RFID | Xác thực xe, mở barie vào/ra theo nghiệp vụ | Không phải cảm biến hiện diện; không đọc thấy thẻ ≠ làn trống |
| `lane-state` AI (`occupied`/`clear_confirmed`) | Tín hiệu tham khảo, UI, phủ quyết | Không nằm trong `SAFE_TO_CLOSE`; mất tín hiệu → cấm auto-close |
| Nghiệp vụ thanh toán/fusion | Quyết định có được phép mở (authorization) | Không thay điều kiện an toàn; không được bỏ qua `SAFE_TO_CLOSE` để đóng |
| Nút E-stop | Ngắt cứng mạch đóng/đưa controller về an toàn | Không phụ thuộc phần mềm/mạng |

---

## 5. Trạng thái an toàn, trạng thái barie và state machine

### 5.1 Các trạng thái (đề xuất)

**`safety_state` (theo làn):**

| Trạng thái | Ý nghĩa | Điều kiện vào | Hành vi với auto-close |
|---|---|---|---|
| `clear` | Cảm biến khỏe, vùng an toàn trống, đủ điều kiện để arm | Tất cả cảm biến healthy + clear liên tục ≥ `sensor_clear_hold`; không fault/override/E-stop | Có thể arm; chỉ đóng khi `SAFE_TO_CLOSE` |
| `safety_blocked` | Có vật/người hoặc điều kiện cơ khí không cho phép hạ (chưa mở hết, đang chuyển động, E-stop, mất UPS…) | Bất kỳ cảm biến healthy báo occupied; E-stop; barrier không ở open-limit; UPS low; khác | **Cấm** close; nếu đang đóng → controller dừng/đảo chiều; chờ clear ổn định |
| `sensor_fault` | Không tin được cảm biến/IO/controller | Mất heartbeat, đứt dây/ngắn EOL, mất nguồn cảm biến, tín hiệu mâu thuẫn, controller fault, limit switch không xác nhận | **Cấm** auto-close; latch; chỉ rời khi khỏe lại + self-test + `ack_fault` |
| `manual_override` | Trực ban giữ mở/bảo trì có chủ ý | Lệnh `hold_open` từ user có quyền bến/làn, kèm lý do + TTL | Cấm auto-close trong thời gian hiệu lực; hết TTL hoặc `release` → tự đánh giá lại |

**Trường bổ trợ:** `estop_active` (bool), `fault_codes[]`, `occupied_by[]` (`radar|loop|photocell|camera`), `manual_hold` (actor, reason, expires_at), `barrier_state` (`open|closed|opening|closing|stopped|fault|unknown`), `armed` (bool), `armed_at`, `last_clear_at`, `last_sensor_at`, `seq`/`version`.

**Thứ tự ưu tiên hiển thị/khóa:** `estop_active` (hardware) > `sensor_fault` > `safety_blocked` > `manual_override` > `clear`. Một trạng thái hiệu lực có thể kèm nhiều lý do; UI hiển thị lý do nổi bật và danh sách.

> Lưu ý: plan yêu cầu các trạng thái `sensor_fault`, `safety_blocked`, `manual_override`. `estop_active` là cờ phần cứng độc lập, khi bật sẽ đồng thời khiến `safety_state` không thể `clear` (hiển thị `safety_blocked` + lý do `ESTOP_ACTIVE`).

### 5.2 State machine (tóm tắt)

```mermaid
stateDiagram-v2
    [*] --> sensor_fault: boot chưa self-test / mất kết nối
    clear --> safety_blocked: radar/loop/photocell occupied\nhoặc E-stop\nhoặc UPS low\nhoặc barrier không open-limit
    safety_blocked --> clear: tất cả cảm biến healthy + clear\nliên tục >= sensor_clear_hold\nvà không override/fault
    clear --> manual_override: hold_open (có quyền, lý do, TTL)
    safety_blocked --> manual_override: hold_open (vẫn giữ trạng thái blocked)
    manual_override --> clear: release / hết TTL\nvà điều kiện an toàn đạt
    manual_override --> safety_blocked: release / hết TTL\nvà còn vật/E-stop
    clear --> sensor_fault: mất tín hiệu/đứt dây/\nmâu thuẫn/controller fault
    safety_blocked --> sensor_fault: mất tín hiệu/đứt dây/\nmâu thuẫn/controller fault
    manual_override --> sensor_fault: mất tín hiệu/đứt dây/\nmâu thuẫn/controller fault
    sensor_fault --> safety_blocked: cảm biến khỏe lại\n(chờ ack_fault)
    sensor_fault --> clear: khỏe lại + self-test\n+ operator ack_fault
```

**Ghi chú chuyển trạng thái:**

| Từ → Đến | Sự kiện | Đầu ra phần cứng | Ghi chú |
|---|---|---|---|
| `clear` → `safety_blocked` | Có vật; E-stop; UPS low; barrier không mở hết; camera occupied (phủ quyết) | Hủy arm; cấm `BAR_CLOSE_CMD`; nếu đang closing → controller dừng/đảo chiều; đèn đỏ | Camera occupied chỉ phủ quyết, không tạo `clear` |
| `safety_blocked` → `clear` | Tất cả cảm biến healthy + clear liên tục ≥ ngưỡng; barrier open-limit; UPS OK | Có thể arm lại nếu có lệnh mở tự động hợp lệ | Tự động đánh giá lại; không tự đóng nếu chưa đủ điều kiện |
| `*` → `sensor_fault` | Mất heartbeat/quá hạn, EOL open/short, mất nguồn cảm biến, mâu thuẫn radar–loop, controller fault, limit switch không xác nhận | Cấm close; latch; cảnh báo; nếu đang closing → dừng/đảo chiều | **Không tự clear**; cần khỏe lại + self-test + `ack_fault` (có audit) |
| `clear`/`safety_blocked` → `manual_override` | Lệnh `hold_open` | Cấm auto-close; đèn đỏ/vàng theo trạng thái; ghi audit | Không cấp quyền đóng; không vượt E-stop/cảm biến |
| `manual_override` → `clear`/`safety_blocked` | `release` hoặc hết TTL | Đánh giá lại `SAFE_TO_CLOSE` | Hết TTL không bao giờ tự động đóng nếu chưa armed + clear |
| `sensor_fault` → `clear` | Tất cả healthy + self-test + `ack_fault` | Cho phép arm lại | `ack_fault` chỉ sau khi người có quyền xác nhận đã kiểm tra thực tế; ghi lý do |
| Bất kỳ → `safety_blocked` + `estop_active` | Nhấn E-stop | **Ngắt cứng** mạch đóng; controller dừng/đảo chiều; đèn đỏ + còi | Phần mềm chỉ quan sát; reset bằng cơ khí + ack |

### 5.3 Những gì phải lưu (target data — TARGET ONLY)

- **`lane_safety_states`** (1 dòng/làn, snapshot mới nhất): `lane_id` PK/FK, `site_id`, `safety_state`, `barrier_state`, `estop_active`, `fault_codes` JSON, `occupied_by` JSON, `sensor_snapshot` JSON, `armed`, `armed_at`, `manual_hold_by`, `manual_hold_reason`, `manual_hold_expires_at`, `last_sensor_at`, `version`, `updated_at`.
- **`barrier_audit_events`** (append-only): `id`, `site_id`, `lane_id`, `event_type` (`sensor_change|close_cmd|close_ack|open_cmd|override|estop|ack_fault|fault|recovery|config`), `actor_type` (`system|user|hardware`), `actor_id`, `reason`, `before_state` JSON, `after_state` JSON, `sensor_snapshot` JSON, `hardware_ack`, `created_at`.
- **Không dùng cache TTL làm nguồn sự thật an toàn.** Redis/cache chỉ để hiển thị realtime; nguồn sự thật là controller + bảng trạng thái/audit. Hiện tại `manual_barrier:{gateType}` TTL 25–30s, `barrier_source`, `barrier_ack`, `gate_auto_close:*` là ephemeral — không đủ cho an toàn/audit; target thay bằng state theo `lane_id` (và có thể cache mirror).
- **Không lưu lệnh đóng chờ** (queued close) để phát lại sau khi mạng trở lại. Lệnh quá hạn bị hủy.

### 5.4 Nơi thực thi state machine (quan trọng)

| Lớp | Trách nhiệm | Phụ thuộc mạng? |
|---|---|---|
| **Controller barie / safety relay** | Chặn/đảo chiều hạ cần khi safety input (radar/loop/photocell/E-stop) yêu cầu; dừng khi E-stop; không để phần mềm vượt | Không |
| **Edge safety supervisor** (trên PC edge/PLC nhỏ, cùng tiến trình với relay/bridge hoặc module IO) | Đọc cảm biến/limit/UPS, đánh giá `SAFE_TO_CLOSE`, phát `BAR_CLOSE_CMD`, quản lý arm/override/ack, ghi audit local; đẩy trạng thái lên Laravel | **Không** (chạy local; mất WAN vẫn hoạt động; auto-close có thể tự tắt khi mất kết nối backend nếu chính sách yêu cầu) |
| **Laravel** | Nghiệp vụ, phân quyền, nhận trạng thái/audit, hiển thị, cấp lệnh mở/override theo quyền; **không** là nơi quyết định an toàn đóng | Có (WAN) |
| **Camera AI** | Tín hiệu tham khảo, phủ quyết; không phải cảm biến an toàn | Có |

> Hiện tại luồng đóng là `AI → Laravel → HTTP relay → CH2`, tức phụ thuộc mạng và không có lớp an toàn cục bộ. Target phải đảo vai trò: **quyết định đóng nằm ở edge local + hardware**; Laravel chỉ yêu cầu/ghi nhận. Nếu chưa làm được điều này → không bật auto-close.

### 5.5 `manual_override` — định nghĩa chặt

- **Được phép:** `hold_open` (giữ cần mở để xử lý sự cố/cho xe ưu tiên/ bảo trì) với TTL, lý do, người có quyền tại bến/làn; `release` (kết thúc sớm); `ack_fault` (xác nhận đã kiểm tra sau khi cảm biến khỏe lại).
- **Không được phép:** “đóng bằng override” khi `sensor_fault`/`safety_blocked`/E-stop; “tắt cảm biến”; “bypass E-stop”; “tắt cảnh báo để đóng”; “auto-close ngay lập tức” bỏ qua thời gian cảnh báo.
- **Hết TTL:** không tự đóng; trở về đánh giá theo cảm biến + arm. Nếu lệnh mở cũ đã hết hạn → không đóng.
- **Audit:** mọi `hold_open`/`release`/`ack_fault` ghi `site_id`, `lane_id`, user, IP, reason, before/after, thời hạn; E-stop không do phần mềm tạo và không thể bị xóa khỏi lịch sử.
- **Mất kết nối Laravel:** override gửi tới edge phải có xác thực cục bộ/token và hết hạn; edge không chấp nhận lệnh cũ phát lại; nếu không xác thực được → từ chối (fail-closed với lệnh).

---

## 6. Đèn tín hiệu & âm thanh (đề xuất)

| Trạng thái làn | Đèn đỏ | Đèn xanh | Đèn vàng | Còi | Ghi chú |
|---|---|---|---|---|---|
| `clear` + barie đóng (chưa có lệnh mở) | Sáng | Tắt | Tắt | Tắt | Chờ xe |
| Đã có lệnh mở hợp lệ, đang mở | Sáng | Tắt | Nháy (nếu có) | Tắt | Không cho xe vào cho đến khi mở hết |
| Cần mở hết + vùng an toàn + `clear` + không lỗi/không hold | Tắt | **Sáng** | Tắt | Tắt | Xanh = được đi |
| Sắp/đang đóng (`closing`) | Sáng/nháy | Tắt | Nháy | Kêu (nếu có) | Cảnh báo trước ≥ 2s; còi không thay cảm biến |
| `safety_blocked` (có vật/E-stop/UPS low/không open-limit) | Sáng | Tắt | Tắt/nháy theo lý do | Tuỳ cấu hình | Không được hạ cần |
| `sensor_fault` | Nháy | Tắt | Tắt | Kêu lỗi (nếu có) | Kèm cảnh báo trên Gate Monitor; khóa auto-close |
| `manual_override` (hold_open) | Sáng | Tắt (hoặc theo trạng thái an toàn nếu mở hết + clear; đề xuất **Tắt** để tránh hiểu nhầm) | Nháy (nếu có) | Tắt | Trực ban giữ mở; không tự đóng |
| Đang mở/đóng, chưa tới limit | Sáng | Tắt | Nháy | Tuỳ | `barrier_state=opening/closing` |

- Đèn phải nhìn rõ từ vị trí tài xế trước barie (và phía đối diện nếu cần); gắn cao, chống nước IP65; màu theo chuẩn giao thông (đỏ = dừng, xanh = được đi).
- **Fail-safe:** đèn đỏ nên ở trạng thái sáng khi mất điều khiển (nếu thiết kế cho phép); tối thiểu không bao giờ hiển thị xanh nếu chưa xác nhận an toàn. Kiểm tra bóng/LED định kỳ (lamp test) và ghi nhận; đèn không phải lớp bảo vệ thay thế cảm biến.
- Còi cảnh báo hạ cần là bổ sung; không thay thế đèn/cảm biến.

---

## 7. UPS và nguồn điện

### 7.1 Phạm vi cấp nguồn dự phòng (đề xuất)

- Tối thiểu: PC edge + switch mạng + controller barie + cảm biến an toàn (radar/loop/photocell) + module IO/relay + đèn tín hiệu (nếu dùng) + đầu đọc RFID + camera (nếu muốn duy trì nhận diện).
- Đề xuất thời lượng: **≥ 15 phút** ở tải đầy đủ (hoặc theo yêu cầu vận hành của bến), đủ để: cảnh báo, mở/giữ barie an toàn, ghi log, shutdown mềm PC. Công suất thực phải đo tại chỗ (chưa có số đo — không tuyên bố đạt).
- Ắc quy/UPS phải kiểm tra định kỳ, có giám sát pin; đặt trong bốt khô ráo, thông thoáng; adapter 12V của RFID/camera đấu qua UPS (theo `docs/HUONG_DAN_LAP_DAT_DAU_DOC_RFID.md:40,431`).

### 7.2 Chính sách khi mất điện / pin yếu

| Sự kiện | Hành vi đề xuất |
|---|---|
| Mất điện lưới (UPS on battery) | Chuyển ngay sang **cấm auto-close** (`safety_blocked` lý do `UPS_ON_BATTERY`); giữ barie ở trạng thái hiện tại/ưu tiên giữ mở nếu đang mở; cảnh báo; không tự hạ. |
| Pin yếu (`UPS_LOW_BATTERY`) | Cấm mọi lệnh đóng; cảnh báo khẩn; phát tín hiệu E-stop mềm/khóa; shutdown mềm PC; ghi audit. |
| Mất điện hoàn toàn | Controller/cảm biến mất nguồn → không được phép hạ; cấu hình controller để **không tự hạ** khi có điện trở lại; cần giải phóng cơ khí bằng tay theo quy trình nếu cần. **Không** dựa vào phần mềm để đảm bảo điều này. |
| Có điện trở lại | **Không tự động đóng/auto-close**; chạy self-test cảm biến/limit/controller; chỉ arm lại sau khi đủ điều kiện và có lệnh mở mới hợp lệ. |
| UPS hỏng/không kết nối | `sensor_fault`/`ups_fault` → cấm auto-close; vẫn cho mở thủ công/hardware. |

- **Câu hỏi mở:** barie mất điện nên fail-open hay fail-closed? Đề xuất: **cơ cấu cơ khí không tự hạ**; nếu cần mở để thoát xe thì dùng UPS + lệnh mở/giải phóng tay; tránh để barie rơi tự do xuống xe. Chủ dự án + nhà cung cấp barie chốt.
- Tích hợp UPS: dry contact/SNMP/USB (NUT) → input `UPS_ON_BATTERY`/`UPS_LOW_BATTERY` → state machine/edge; ghi log; test định kỳ.

---

## 8. Ma trận kịch bản sự cố (failure matrix)

| # | Kịch bản | Phát hiện | Phản ứng phần cứng (controller/safety) | Phản ứng phần mềm/edge | Trạng thái | Tiêu chí đạt |
|---|---|---|---|---|---|---|
| 1 | Xe/người đi vào dưới cần khi đang hạ | Radar/loop/photocell | Safety input dừng/đảo chiều ngay | Hủy arm; `safety_blocked`; đèn đỏ; audit | `safety_blocked` | Cần không tiếp tục hạ; không có thương tích; log đủ |
| 2 | Loop occupied nhưng radar clear (mâu thuẫn) | So sánh tín hiệu | Loop giữ mạch an toàn | Coi occupied; ưu tiên `safety_blocked`; nếu mâu thuẫn kéo dài → `sensor_fault` | `safety_blocked`/`sensor_fault` | Không đóng |
| 3 | Photocell bị lệch/bẩn/mất nguồn | Supervision/relay NC | Mạch hở → controller cấm đóng | `sensor_fault`; latch; cảnh báo | `sensor_fault` | Không auto-close; chỉ clear khi khỏe + ack |
| 4 | Đứt dây cảm biến (NC hở) | EOL/supervision | Cấm đóng | `sensor_fault` | `sensor_fault` | Không đóng; phát hiện đúng dây lỗi |
| 5 | Mất nguồn cảm biến | Heartbeat/nguồn | Cấm đóng | `sensor_fault` | `sensor_fault` | Không đóng; cảnh báo |
| 6 | Nhấn E-stop | Mạch E-stop | **Ngắt cứng** mạch đóng; dừng/đảo chiều; giữ an toàn | `estop_active` + `safety_blocked`; audit; không reset mềm | `safety_blocked` + E-stop | Cần dừng ngay cả khi phần mềm/mạng chết; reset bằng cơ khí + ack |
| 7 | E-stop nhấn nhưng mất mạng/PC treo | — | Vẫn ngắt cứng | Không có (PC chết) | Hardware an toàn | Barie không hạ; phục hồi log sau |
| 8 | Relay/CH2 dính (welded) | Limit switch/feedback/self-test | Controller safety input/safety relay cắt; kiểm tra định kỳ | `sensor_fault`/hardware fault; cấm auto-close | `sensor_fault` | Không hạ; phát hiện; không chỉ dựa phần mềm |
| 9 | Controller barie tự auto-close | Kiểm tra cấu hình/limit | Safety loop phải bao phủ; nếu chưa → tắt auto-close của controller | Cấm auto-close mềm; audit cấu hình | `sensor_fault`? (cấu hình xấu) | Xác nhận controller không tự hạ ngoài safety chain |
| 10 | Camera báo clear nhưng loop occupied | Sensor chain | Cấm đóng | Camera không thể cho phép; `safety_blocked` | `safety_blocked` | Không đóng |
| 11 | Camera/AI offline/không gửi lane-state | Mất heartbeat/cluster | — | **Tắt auto-close** (fail-safe); giữ mở/mở thủ công | `auto_close` disabled / `sensor_fault`? (nếu camera là nguồn phủ quyết: `safety_blocked` do thiếu camera) | Không đóng; vẫn mở được theo nghiệp vụ thủ công/hardware |
| 12 | Laravel/API down | Mất kết nối | — | Local safety supervisor tiếp tục giữ an toàn; auto-close tắt nếu phụ thuộc API; **không xếp hàng lệnh đóng**; offline mở vào theo chính sách hiện hành | `safety_blocked`/local fallback | Không đóng tự động khi mất mạng; không phát lại lệnh cũ |
| 13 | Mất điện lưới | UPS on battery | Controller không tự hạ; mạch an toàn | Cấm auto-close; cảnh báo; shutdown mềm | `safety_blocked` (UPS) | Không hạ; log; phục hồi cần self-test |
| 14 | Pin UPS yếu | UPS low battery | Cấm đóng | Cấm đóng; báo động; shutdown | `safety_blocked` | Không hạ |
| 15 | PC edge treo/reboot | Heartbeat | Hardware chain độc lập | Boot: chưa cho auto-close; self-test; cần armed mới | `sensor_fault` tạm thời/boot | Không tự hạ sau reboot |
| 16 | Lệnh đóng cũ bị phát lại | Timestamp/seq/arm | Controller từ chối nếu quá hạn | Từ chối; audit | — | Không đóng bất ngờ |
| 17 | Manual `hold_open` khi có vật | Sensors | — | `manual_override` + `safety_blocked`; không đóng | `manual_override` + `safety_blocked` | Không đóng; vẫn giữ an toàn; release/ hết TTL không tự đóng |
| 18 | Hai làn ra cùng lúc | Theo lane | Độc lập | State/arm/close theo `lane_id`; không dùng chung khóa | — | Làn này không đóng/mở ảnh hưởng làn kia |
| 19 | Người vượt qua barie sau khi rời vùng | Radar/loop/photocell | Cấm đóng | `safety_blocked` | `safety_blocked` | Không đóng cho đến khi clear ổn định |
| 20 | Cảm biến báo clear nhưng thực tế có vật (hỏng/chung common-cause) | Plausibility + camera phủ quyết + test định kỳ | Safety-rated devices + redundancy | Nếu camera còn thấy vật → phủ quyết; test định kỳ; không dùng 1 cảm biến duy nhất | `safety_blocked` | Không đóng khi camera còn thấy; test độc lập |

> Cột “Phản ứng phần mềm” là **thiết kế mục tiêu**; hiện tại chưa có các trạng thái/nhánh này. Bảng này dùng làm test matrix cho P3 triển khai và biên bản nghiệm thu.

---

## 9. Khoảng cách hiện trạng → mục tiêu (TARGET ONLY – NOT IMPLEMENTED)

| Thành phần | Hiện trạng (bằng chứng) | Mục tiêu | Trạng thái |
|---|---|---|---|
| Radar chống hạ cần | Không có (grep = 0 trong code/config; tài liệu chỉ nói “sẽ đấu”) | Radar an toàn mỗi làn, 2 vùng/đầu nếu cần; đầu vào controller + edge | **TARGET ONLY – NOT IMPLEMENTED** |
| Loop/photocell | Không có | Loop từ + photocell through-beam an toàn; NC/EOL; đầu vào controller | **TARGET ONLY – NOT IMPLEMENTED** |
| Nút dừng khẩn | Không có trong hệ thống; chỉ có remote cơ khí của barie (nếu có) | E-stop NC latching đấu cứng ngắt mạch đóng/safety input; reset cơ khí; ack | **TARGET ONLY – NOT IMPLEMENTED** |
| Đèn tín hiệu/còi | Không có | Đỏ/xanh (+vàng/còi) theo làn; logic theo bảng mục 6 | **TARGET ONLY – NOT IMPLEMENTED** |
| Limit switch/feedback | Không có | Open/closed limit, controller fault; xác nhận trạng thái | **TARGET ONLY – NOT IMPLEMENTED** |
| Controller an toàn | LCUS-2 (2 relay USB, CH1 mở/CH2 đóng) | Controller barie có safety input hoặc safety relay chứng nhận; LCUS-2 không làm lớp an toàn | **TARGET ONLY – NOT IMPLEMENTED** |
| Auto-close | Camera-only, qua Laravel → HTTP relay; mặc định TẮT | Local safety supervisor + hardware chain; chỉ khi `SAFE_TO_CLOSE`; mặc định vẫn TẮT cho đến go-live | **TARGET ONLY – NOT IMPLEMENTED** |
| State/audit | Cache TTL (`manual_barrier`, `barrier_source`, `gate_auto_close:*`); audit override 1 dòng | `lane_safety_states` + `barrier_audit_events` theo làn; audit bất biến | **TARGET ONLY – NOT IMPLEMENTED** |
| `manual_override` | Cache TTL 30s; không kiểm tra cảm biến; audit target 1/2 | `hold_open`/`release`/`ack_fault` có quyền bến, TTL, audit; không vượt safety | **TARGET ONLY – NOT IMPLEMENTED** |
| `sensor_fault` / `safety_blocked` | Không tồn tại | State machine mục 5; lỗi → không hạ; latch + ack | **TARGET ONLY – NOT IMPLEMENTED** |
| UPS | Chưa tích hợp (tài liệu khuyến nghị) | UPS ≥ 15 phút (đề xuất), giám sát pin, chính sách mất điện | **TARGET ONLY – NOT IMPLEMENTED** |
| Local autonomy | Đóng phụ thuộc Laravel + HTTP relay | Edge local + hardware; không phụ thuộc WAN; không xếp lệnh đóng | **TARGET ONLY – NOT IMPLEMENTED** |
| Test fail-safe | Chưa có cảm biến để test; test hiện tại chỉ logic camera clear | Bộ test mục 10 + biên bản; báo cáo kết quả thật | **TARGET ONLY – NOT IMPLEMENTED** |

**Kết luận:** Hiện trạng chỉ là nguyên mẫu phòng thí nghiệm; **không đạt tiêu chí an toàn doanh nghiệp**. Các tuyên bố “an toàn” trong luận văn/báo cáo phải ghi rõ giới hạn: auto-close camera-only mặc định tắt, chưa có cảm biến an toàn, chưa có E-stop/đèn/UPS, chưa có kết quả thực địa.

---

## 10. Yêu cầu kiểm thử an toàn & bằng chứng trước go-live

> Tất cả tiêu chí dưới đây là **đề xuất tương lai**, chưa thực hiện. Kết quả phải được ghi thành biên bản có chữ ký (mẫu tại ADR, phụ lục checklist) và đính kèm log/ảnh/video.

### 10.1 Kiểm tra tĩnh/đấu nối

- [ ] Sơ đồ as-built từng làn: nguồn, controller, safety input, E-stop, radar, loop, photocell, limit switch, đèn, còi, UPS, IO/COM; nhãn dây đúng.
- [ ] E-stop NC latching đấu nối tiếp đúng mạch; test nhấn → ngắt; thả → không tự reset; reset cơ khí đúng.
- [ ] Cảm biến NC/EOL; đo mạch hở/ngắn; controller nhận đúng tín hiệu; không có bypass tạm.
- [ ] Controller barie có safety input/safety relay; cấu hình auto-close nội bộ của controller đã kiểm tra/tắt nếu chưa đủ điều kiện.
- [ ] UPS cấp đúng tải; test rút điện lưới; đo thời lượng; đấu tín hiệu on-battery/low-battery về edge.
- [ ] Đèn tín hiệu/còi đúng màu, vị trí, fail-safe; IP65/hộp ngoài trời; chống sét/nối đất.
- [ ] Hai làn ra (nếu có) tách kênh/controller/state độc lập; không dùng chung kênh đóng.

### 10.2 Kiểm thử chức năng & fail-safe (bắt buộc từng làn)

- [ ] Mỗi cảm biến (radar/loop/photocell) chặn hạ cần độc lập; tổ hợp cảm biến → vẫn chặn.
- [ ] Xe/người đi vào khi đang hạ → controller dừng/đảo chiều; không tiếp tục hạ.
- [ ] E-stop khi đang hạ/đang mở/đang đóng → dừng/đảo chiều/giữ; phần mềm không thể reset/override; thử cả khi mất mạng/PC treo.
- [ ] Đứt dây/mất nguồn cảm biến/mất heartbeat → `sensor_fault`; không auto-close; chỉ clear khi khỏe + ack.
- [ ] Radar clear + loop occupied (và ngược lại) → không đóng; mâu thuẫn kéo dài → `sensor_fault`.
- [ ] Camera báo clear khi loop occupied → không đóng; camera/AI offline → auto-close tắt; camera không thể cho phép đóng.
- [ ] Relay/CH2 dính hoặc controller lỗi → không hạ/không tiếp tục; phát hiện; cảnh báo.
- [ ] Mất Laravel/mạng → không có lệnh đóng nào được gửi/ thực thi; local safety vẫn giữ; không phát lại lệnh cũ.
- [ ] Mất điện lưới/pin UPS yếu → không đóng; khôi phục điện → không tự đóng, self-test trước.
- [ ] Reboot PC edge → không tự đóng; cần armed lại.
- [ ] `manual_override hold_open` → không đóng; hết TTL/release không tự đóng; không bypass E-stop/cảm biến.
- [ ] Đèn đỏ/xanh/vàng/còi đúng bảng trạng thái ở tất cả trạng thái trên.
- [ ] Hai làn cùng lúc: đóng/mở làn này không ảnh hưởng làn kia; state/arm/audit tách đúng.
- [ ] Mỗi kịch bản lặp ≥ 100 chu kỳ; ghi pass/fail, log, ảnh/video.

### 10.3 Chỉ tiêu go-live đề xuất (chưa đạt)

- **1.000 lượt/bến** (đề xuất: mỗi bến, gồm nhiều khung giờ, có ban đêm/mưa nếu có thể; ghi ground truth; đối chiếu thủ công).
- **≥ 98% đọc đúng biển số** trên 1.000 lượt/bến (đề xuất; định nghĩa: số lượt có biển đúng hoàn toàn so với ground truth / tổng lượt ground truth; ghi rõ cách xử lý `UNVERIFIED`/sửa tay; chưa đạt, chưa có số liệu thực địa).
- **0 lần hạ cần khi cảm biến an toàn báo có vật/lỗi/E-stop** trong toàn bộ test và pilot; 100% kịch bản fail-safe đạt; E-stop 100% đạt; không có sự cố an toàn nghiêm trọng.
- Các tiêu chí vận hành khác: thời gian đóng sau clear ổn định (đề xuất), tỉ lệ lỗi cảm biến, MTTR, độ đầy đủ audit, thời lượng UPS đo được, 100% đào tạo — xem ADR.

### 10.4 Bằng chứng cần lưu

- Biên bản nghiệm thu (checklist ADR) ký bởi: chủ dự án/đại diện bến, kỹ thuật vận hành, nhà cung cấp/đơn vị lắp đặt, (nếu có) chuyên gia an toàn.
- Sơ đồ as-built, chứng nhận thiết bị, cấu hình controller, ảnh lắp đặt, log test, video các ca fail-safe, kết quả 1.000 lượt, log audit, biên bản đào tạo, quy trình xử lý sự cố/bảo trì.
- Ghi rõ phiên bản firmware/software, ngày giờ, người thực hiện.

---

## 11. Hạn chế cần ghi trong luận văn / báo cáo

- Hệ thống hiện tại là **nguyên mẫu**; auto-close camera-only mặc định tắt; **chưa có cảm biến an toàn** (radar, loop, photocell, E-stop), chưa có đèn tín hiệu, chưa có UPS tích hợp; **không đạt tiêu chí an toàn doanh nghiệp**.
- Các nội dung radar/loop/E-stop/đèn/UPS/4 làn/2 bến trong tài liệu này là **thiết kế mục tiêu**, chưa triển khai, chưa nghiệm thu; không đưa vào bảng “kết quả đã đạt”.
- Chưa có kết quả thực địa 1.000 lượt/bến hay ≥ 98% đọc đúng; các benchmark hiện có là phòng thí nghiệm/clip mẫu, không thay thế test thực địa.
- Không tuyên bố tuân thủ PL/SIL/IEC/ISO khi chưa có đánh giá của đơn vị có thẩm quyền.

---

## 12. Rủi ro & câu hỏi mở

1. **Bo barie hiện tại (LCUS-2/remote cơ khí) không có safety input:** cần chọn controller barie mới hoặc safety relay; chi phí/thời gian; có thể phải thay barie nếu không tương thích. Đây là điều kiện tiên quyết, không chỉ là mua cảm biến.
2. **Barie cũ có auto-close nội bộ:** phải kiểm tra/tắt hoặc đảm bảo safety input của nó hoạt động; nếu không, phần mềm tắt cờ vẫn không đủ an toàn.
3. **Fail-open hay fail-closed khi mất điện:** cần chốt với chủ dự án/nhà cung cấp barie; đề xuất không tự hạ, có UPS + giải phóng cơ khí.
4. **Mức PL/SIL mục tiêu:** cần đánh giá rủi ro; nếu yêu cầu PL d/SIL 2 thì cả radar/loop/photocell/controller/E-stop phải phù hợp, chi phí tăng.
5. **Số lượng/loại cảm biến tối thiểu:** radar + loop hay radar + photocell hay cả ba? Đề xuất cả ba; nếu chỉ một loại → cần đánh giá rủi ro và chấp nhận bằng văn bản.
6. **Vị trí lắp đặt, vùng phủ radar, chiều cao, bóng che, nắng mưa, bụi:** khảo sát thực địa từng làn; hiệu chỉnh sau lắp.
7. **Tích hợp đèn/còi/UPS vào controller hay IO riêng:** phụ thuộc thiết bị chọn; cần sơ đồ I/O as-built.
8. **Ai được `hold_open`/`ack_fault`:** admin bến, staff bến, hay chỉ trưởng ca? Cần chốt ma trận quyền (mục 5.5).
9. **Ứng phó sự cố: xe kẹt dưới cần, cháy nổ, mất điện:** quy trình thủ công, đào tạo, diễn tập; có cần đèn/còi riêng cho báo cháy/khẩn cấp không.
10. **Thời gian/thứ tự triển khai:** P3 chỉ thiết kế; liệu có nằm trong thời gian bảo vệ không; pilot tại bến nào, bao lâu.

> **Tất cả nội dung mục 3–10 là TARGET ONLY – NOT IMPLEMENTED.** Hiện trạng chưa có cảm biến an toàn, chưa có đèn/UPS, auto-close camera-only mặc định tắt → **KHÔNG đạt tiêu chí an toàn doanh nghiệp**.
