# GHI NHỚ — TỰ ĐỘNG ĐÓNG BARIE LÀN RA (DEV, 19/12/2026)

> **Trạng thái:** đã viết code + unit/feature tests; **CHƯA test phần cứng thật**, **CHƯA bật mặc định**, chưa release.
> **Người đọc trước khi sửa:** bất kỳ ai đụng tới `http_relay_server.py`, `GateBarrierService`, `GateAutoCloseService`, `GateMonitorService`, `alpr_pipeline.py`, `roi_zone.py`, `roi_config.json` hoặc nút điều khiển barie trên Gate Monitor.

---

## 1. Quyết định đã chốt với chủ dự án (19/12/2026)

- Chỉ dùng **LCUS-2 cho làn RA**: **CH1 = nút MỞ**, **CH2 = nút ĐÓNG** của cùng remote làn RA (công ty sẽ thực hiện đấu dây).
  - CH1/CH2 là 2 kênh relay trên board; **không phải** kênh camera/RFID, cũng không phải cổng COM.
  - `COM1/NO1` = CH1, `COM2/NO2` = CH2; NC để trống. COM1/COM2 ở đây là vít common, không phải cổng serial.
- Làn VÀO vẫn xử lý nghiệp vụ bình thường nhưng **không đi tới relay hiện tại** (không dùng CH1/CH2).
- Nguồn xác nhận **làn trống = CAMERA**, không dùng RFID (không đọc thấy tem không có nghĩa là không có xe).
- **Không có nút xác nhận làn trống** — hoàn toàn tự động bởi hệ thống nhận diện.
- Sau mỗi **lệnh MỞ TỰ ĐỘNG** của làn RA: chờ camera thực sự thấy xe trong vùng clearance, rồi khi vùng đó **trống liên tục 3 giây** → gửi xung ĐÓNG (CH2).
- **Mở thủ công KHÔNG tự đóng** (dành cho xe đặc biệt); nhưng mọi lệnh MỞ mới (tự động hay thủ công) đều huỷ hẹn/ưu tiên mở.
- Mất tín hiệu camera / không rõ trạng thái → **không đóng**, giữ mở.
- Có nút **Tạm dừng tự động đóng** trên Gate Monitor (có audit).
- Bối cảnh: thí điểm/dev 24/7 trên xe test; **chưa có cảm biến an toàn phần cứng** — đã được cảnh báo rủi ro; không coi là đạt chuẩn production.

---

## 2. Luồng kỹ thuật

```
triggerAutoOpen('out')  → GateBarrierService::dispatchHardware(autoClose: true)
    → POST /barrier {gate_type:'out', action:'open', auto_close:true}
    → relay: xung CH1 (~0.5s) → armed_at = thời điểm nhận lệnh mở → trả auto_close_armed=true

AI CAM_OUT_01 (AlprPipeline._process_frame_impl) sau tracker.update():
    _update_lane_state(detection['vehicles'], frame_w, frame_h, frame_ts)
      occupied        : có xe trong clearance_zone → gửi lane-state 'occupied'
      clearing        : không còn xe → bắt đầu đếm
      clear_confirmed : trống liên tục >= lane_clear_seconds (mặc định 3s) → gửi lane-state

    → POST /api/v1/camera/lane-state (HMAC như camera/event)
    → GateAutoCloseService::handleLaneState() → POST relay /lane-state
    → relay kiểm tra: enabled, không suspended, đang armed, empty_since >= armed_at,
      clear_seconds >= ngưỡng → xung CH2 (~0.5s) → ACK closed:true
    → GateAutoCloseService::markAutoClosed() → GateMonitor hiện 'BARIE ĐÓNG (TỰ ĐỘNG)'
```

### Các trạng thái AI (`AlprPipeline._lane_state`)

| Trạng thái | Ý nghĩa |
|---|---|
| `unknown` | Chưa thấy xe kể từ khi bật / vừa có khoảng hở frame > ngưỡng → **không bao giờ tự kết luận trống** |
| `occupied` | Có ít nhất 1 bbox xe (ground anchor) trong `clearance_zone` |
| `clearing` | Vừa hết xe, đang đếm thời gian trống liên tục |
| `clear_confirmed` | Đã trống liên tục ≥ `lane_clear_seconds` và đã gửi tín hiệu |

- `clearance_zone` khai báo trong `ai_service/roi_config.json`. Hiện với `CAM_OUT_01` **đang đặt bằng `detection_roi`** (toàn bộ lòng đường camera thấy) để an toàn; có thể thu hẹp polygon khi đã có toạ độ vùng dưới cần barie.
- Nếu `clearance_zone` vắng mặt → fallback `detection_roi`. `GateZoneConfig.is_vehicle_in_clearance_zone()` xử lý.
- Camera bỏ frame quá `max(1.0, lane_clear_seconds)` giây → reset về `unknown`, không cộng dồn thành 3 giây.
- Không offline-queue tín hiệu lane-state (gửi trực tiếp; rớt là bỏ, không phát lại muộn).

### Chống race ở relay

- `armed_at` lấy **trước** khi phát xung mở. CHỈ chấp nhận `clear_confirmed` nếu **`empty_since >= armed_at`** (dung sai 2ms do làm tròn ms).
- Mới mở mới (auto hoặc manual) → tăng `generation`, xoá armed cũ / đặt `armed_at` mới → clear của chu kỳ trước bị loại (`stale_clear_before_open`).
- Mở thủ công (`auto_close` không gửi / false) → **không arm**, còn armed cũ bị huỷ.
- Chưa từng thấy xe (empty_since cũ) → bị loại vì `empty_since < armed_at`; không đóng khi chỉ mới mở mà làn vốn đã trống.
- `clear_seconds` < ngưỡng → ignore (`clear_too_short`); `ack=true` nhưng `closed=false`.
- Chỉ đóng **một lần** cho một chu kỳ; sau khi gửi xung đóng (thành công hay lỗi) set `armed=False`. Lỗi serial → gate giữ mở, không auto retry mù.
- Pause: `auto_close_suspended=true`, xoá armed. Resume: chỉ áp dụng cho lần mở tự động tiếp theo (không arm lại chu kỳ đã bị huỷ).
- Mất camera/không gửi được clear → không đóng (fail-safe).
- `_state_lock` (RLock) tuần tự hoá kiểm tra trạng thái + phát xung; vẫn giữ `_get_port_lock` per COM cũ.

---

## 3. File đã sửa / thêm

| File | Thay đổi chính |
|---|---|
| `scripts/http_relay_server.py` | Thêm `out_close_channel`, `auto_close_enabled`, `auto_close_clear_sec`, `allowed_gate_types`; state machine armed/clear; endpoint `POST /lane-state`, `POST /auto-close`; extended `/health` với `auto_close`; mặc định mọi kênh như cũ nếu không truyền tham số mới. `close/lock` vẫn chặn bởi `allow_close_actions` (mặc định false). |
| `scripts/test_http_relay_server.py` | 7 test mới cho arm, CH2, stale-clear, mở mới, pause, allowlist, clear quá ngắn. |
| `scripts/install_edge_services_nssm.ps1` | Defaults cho môi trường chỉ làn RA: `RELAY_OUT_CHANNEL=1`, `RELAY_OUT_CLOSE_CHANNEL=2`, `RELAY_ALLOWED_GATE_TYPES=out`; thêm `-EnableRelayAutoClose` (mặc định TẮT) → `RELAY_AUTO_CLOSE_ENABLED`. |
| `ai_service/roi_zone.py` | `GateZoneConfig.clearance_zone` + `is_vehicle_in_clearance_zone()`; load field mới; overlay dict có clearance_zone. |
| `ai_service/roi_config.json` | `CAM_OUT_01.clearance_zone` = detection_roi (toàn bộ lòng đường). |
| `ai_service/alpr_pipeline.py` | `lane_state_url`, `lane_clear_seconds`, state machine hiện diện; gọi trong `_process_frame_impl()` sau `tracker.update`; `_send_lane_state()` ký HMAC; CLI `--lane-state-url`; chỉ bật cho gate `out` khi `GATE_AUTO_CLOSE_ENABLED=1` và `send_api=True`. |
| `ai_service/test_alpr.py` | 8 test mới cho state machine/lane-state/zone. |
| `kiosk_rental/config/gate.php` | `gate.auto_close.{enabled,clear_seconds}`; `gate.barrier.enabled_gate_types` (env `GATE_BARRIER_HARDWARE_GATE_TYPES`, mặc định in,out cho test; .env đặt out). |
| `kiosk_rental/.env` | Chỉ làn RA: `RELAY_OUT_CHANNEL=1`, `RELAY_OUT_CLOSE_CHANNEL=2`, `RELAY_ALLOWED_GATE_TYPES=out`, `GATE_BARRIER_HARDWARE_GATE_TYPES=out`; flags auto-close đang **false/0**. |
| `kiosk_rental/.env.example` | Bổ sung các biến mới. |
| `kiosk_rental/routes/api.php` | `POST /api/v1/camera/lane-state` (trong group `gate.device`). |
| `kiosk_rental/app/Http/Controllers/Api/CameraGateController.php` | `handleLaneState()` validate + gọi service. |
| `kiosk_rental/app/Services/GateAutoCloseService.php` | Service mới: state, lane-state → relay, pause/resume (Cache::forever), markAutoClosed/markOpened, state(). |
| `kiosk_rental/app/Services/GateBarrierService.php` | `dispatchHardware(..., bool $autoClose=false)` gửi `auto_close`; `triggerAutoOpen` truyền true; guard `enabled_gate_types`; markOpened khi mở out. |
| `kiosk_rental/app/Services/GateMonitorService.php` | Inject `GateAutoCloseService`; payload có `auto_close`; state override `auto_closed` khi `recentlyAutoClosed()`. |
| `kiosk_rental/routes/web.php` + `GateMonitorController.php` | `POST /admin/gate-monitor/auto-close` (paused bool) → `GateAutoCloseService::setPaused` + AuditLog. |
| `kiosk_rental/resources/views/admin/gate/monitor.blade.php` | Nút 'Tạm dừng tự đóng' / 'Bật lại tự đóng' cạnh nút điều khiển barie RA; bind `auto_close`; label `auto_closed`. |
| `kiosk_rental/tests/Feature/GateAutoCloseTest.php` | 9 feature tests mới. |

---

## 4. Cấu hình — cách bật thí điểm

Hiện trong `.env` đang TẮT (an toàn):

```dotenv
GATE_AUTO_CLOSE_ENABLED=false
RELAY_AUTO_CLOSE_ENABLED=0
GATE_AUTO_CLOSE_CLEAR_SECONDS=3.0
RELAY_AUTO_CLOSE_CLEAR_SEC=3.0
RELAY_OUT_CHANNEL=1
RELAY_OUT_CLOSE_CHANNEL=2
RELAY_ALLOWED_GATE_TYPES=out
GATE_BARRIER_HARDWARE_GATE_TYPES=out
```

**Chỉ bật sau khi:**
1. Công ty đã đấu lại đúng: CH1 (COM1+NO1) → nút MỞ làn RA, CH2 (COM2+NO2) → nút ĐÓNG cùng remote làn RA; đã tháo CH1 khỏi traffic làn VÀO.
2. Test riêng CH1/CH2 thấy đúng nút; thử barie thật khi khu vực trống; có người giữ nút dừng khẩn cấp.
3. Bật đồng thời **cả hai** `GATE_AUTO_CLOSE_ENABLED=true` và `RELAY_AUTO_CLOSE_ENABLED=1` (hoặc chạy installer với `-EnableRelayAutoClose`).
4. `php artisan config:clear` (Laravel) + **restart `BXH_HttpRelay`** (NSSM) + restart tiến trình AI CAM_OUT_01 (nạp lại env).
5. Nếu đổi thời gian: đổi **cả** `GATE_AUTO_CLOSE_CLEAR_SECONDS` (Laravel + AI đọc) **và** `RELAY_AUTO_CLOSE_CLEAR_SEC` (relay). Mặc định 3.0 cả hai.

> Bật `GATE_AUTO_CLOSE_ENABLED` một mình mà relay chưa bật → relay trả `closed:false, reason:auto_close_disabled`; không có xung CH2. Ngược lại relay bật mà Laravel/AI tắt → không có lane-state → không đóng.

**Tạm dừng:** bấm nút 'Tạm dừng tự đóng' trên Gate Monitor (ghi AuditLog `barrier_auto_close_paused`). Trạng thái pause lưu `Cache::forever('gate_auto_close:paused:out')`; sau resume phải có lần mở tự động mới mới tự đóng lại. (Cache file ở local hiện tại; nếu cache bị xoá, pause cũng mất → khi đó mọi auto-open mới lại bị arm -> coi chừng.)

---

## 5. Kiểm chứng đã chạy (19/12/2026)

- `python -m unittest scripts.test_http_relay_server -q` → **13 tests OK**.
- `python -m unittest test_alpr -q` (trong `ai_service/`) → **142 tests OK** (gồm 8 test mới `TestLanePresenceStateMachine`).
- `php artisan test tests/Feature/GateAutoCloseTest.php` → **9 passed (36 assertions)**.
- `php artisan test` toàn bộ → **555 passed (3869 assertions)**, ~66s.
- `php artisan config:clear`, `route:clear`, `view:clear` đã chạy sau khi sửa `.env`/route; route `admin.gate.toggle_auto_close` và `api/v1/camera/lane-state` đã được đăng ký.
- HTTP smoke test relay (server thật + `RELAY_DRY_RUN=1`): `/health` có `auto_close`, mở auto → armed → `/lane-state` clear → `closed=true channel=2`; `/auto-close` pause OK; `gate_type=in` bị 403/422. Kết quả: `HTTP_SMOKE_OK`.
- **CHƯA chạm phần cứng thật / CHƯA demo xe test.** Cần làm sau khi công ty đấu dây.

---

## 6. Điều kiện an toàn / rủi ro còn lại (KHÔNG ĐƯỢC QUÊN)

- **Chưa có cảm biến chống kẹt nào** (loop/photocell/radar/công tắc hành trình/cảm biến lực). Camera + RFID **không phải** cảm biến an toàn. Đây chỉ là demo/dev, không phải production.
- Với `CAM_OUT_01`, `clearance_zone` hiện = `detection_roi` (cả lòng đường camera thấy), chưa vẽ riêng chính xác “dưới cần barie → hết cổng”. Cần tinh chỉnh polygon sau khi xem lại ảnh ROI.
- `GATE_BARRIER_ALLOW_CLOSE_ACTIONS=false` và `RELAY_ALLOW_CLOSE_ACTIONS=0` vẫn giữ — lệnh `close/lock` (Khóa khẩn cấp) vẫn không tác dụng. Auto-close dùng đường riêng `lane-state` → CH2, không phải action `close`.
- Nếu camera bỏ sót xe → có thể gửi clear_confirmed sớm → đóng khi xe còn dưới cần. Phải thử vật cản/các ca biên và cân nhắc bổ sung sensor trước khi mở rộng.
- `_process_frame_impl` có thể bỏ qua cập nhật lane-state nếu exception bên ngoài (đã try/except riêng); mất message = không đóng (fail-safe).
- `GateBarrierService` chặn cứng cổng VÀO qua `gate.barrier.enabled_gate_types` (`.env`: out) và relay chặn `RELAY_ALLOWED_GATE_TYPES=out` — cả đường HTTP lẫn offline bridge gọi gate_type=in đều bị 403.
- Gate Monitor: state `auto_closed` là **suy ra từ ACK của relay**, không phải cảm biến xác nhận cần đã hạ. Không được dùng nó làm bằng chứng an toàn.

---

## 7. Việc tiếp theo (checklist)

- [ ] Công ty đấu dây lại CH1/CH2 → test riêng từng xung; xác nhận CH1=Mở RA, CH2=Đóng RA.
- [ ] Bật cờ dev; chạy kịch bản không có xe (không đóng), xe qua rồi 3s (đóng), mở thủ công (không đóng), mở mới trước hạn cũ (không đóng oan), pause/resume, rút camera.
- [ ] Ghi log bằng chứng; chỉnh `clearance_zone` nếu cần.
- [ ] Trước production: lắp tối thiểu một cảm biến chống kẹt phần cứng (loop/photocell/cảm biến lực) đấu đúng đầu vào safety của bo điều khiển.
- [ ] Cập nhật Archify/sơ đồ luồng nếu có thời gian; file này là nguồn nhắc nhở tạm thời.

## 8. Rollback nhanh

1. Đặt `GATE_AUTO_CLOSE_ENABLED=false` và `RELAY_AUTO_CLOSE_ENABLED=0` (hoặc chỉ cần tắt cả hai).
2. `php artisan config:clear`; restart `BXH_HttpRelay` và tiến trình AI.
3. Muốn trở lại mapping cũ: `RELAY_OUT_CHANNEL=2`, `RELAY_OUT_CLOSE_CHANNEL` bỏ; nhưng hiện đã đổi dây CH1=RA nên KHÔNG khuyến nghị quay lại nếu chưa đấu lại dây.
