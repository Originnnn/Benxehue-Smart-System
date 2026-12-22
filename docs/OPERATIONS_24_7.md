# Vận hành 24/7 — Kiosk Rental System (Bến xe Huế)

> **Trạng thái:** Phase 6 · P6-0.6 (FR-P6-06) · 2026-12-22 · HEAD `9aa94ac` · `kiosk_rental@f30e55c` · working tree **dirty** (thay đổi Phase 6)
> **Liên quan:** [DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md) (mục 9) · [ALPR_DEAD_LETTER_RUNBOOK.md](ALPR_DEAD_LETTER_RUNBOOK.md) · [WIRING.md](WIRING.md) · [wiki/edge/06-nssm-services.md](wiki/edge/06-nssm-services.md)
> **Bằng chứng đo:** `logs/checkpoint/p6/p6-d_*` (gitignored, chỉ có trên máy đo) — bảng tổng hợp ở mục 9.

## 0. Tuyên bố giới hạn — đọc trước khi go-live

**Đã kiểm chứng ngày 2026-12-22 (máy dev):**

- Prune `scripts/gate_offline_cache.db` sau khi backup: whitelist **738 → 0**, buffered `synced=1` **1 → 0**, integrity `ok`, 122.880 → 32.768 bytes (mục 4).
- `kiosk:cleanup-snapshots`: help + `schedule:list` (03:00 hằng ngày) + dry-run/actual trên file probe cũ (1 file bị xoá; 1583 ảnh thật không đổi) (mục 3).
- Log daily: còn **0** call site `Log::channel('single')`; `LOG_CHANNEL=daily` ghi vào `laravel-2026-12-22.log`, không ghi `laravel.log` (mục 2).
- `scripts/ops_health_check.py`: chạy thật trên workspace → **exit 1** (snapshot 102,8h, whitelist 0, log WARN — đúng kỳ vọng trên máy dev không có camera); fixture healthy → **exit 0** (8 OK) (mục 5).
- 17 test mới cho scripts ops PASS (`scripts/test_ops_runtime.py`); 62 test backend gate-related PASS sau khi sửa logging.
- NSSM `-DryRun`: **9 service** (BXH_Web đầu tiên), exit 0 (mục 1, 6).
- Mô phỏng restart tiến trình (KHÔNG reboot máy): web 2 chu kỳ HTTP 200; relay `RELAY_DRY_RUN=1` 2 chu kỳ `/health` 200 (mục 6).

**CHƯA kiểm chứng — không được tuyên bố:**

- Chưa cài NSSM thật, chưa reboot thật (máy dev không có `nssm`, 0 service `BXH_*`); chưa xác minh BIOS/UEFI auto power-on, auto-logon, MySQL auto-start, UPS.
- Chưa vận hành 24/7 thực địa; chưa đo 200 lượt thực địa; chưa mẫu mưa; chưa cảm biến an toàn; chưa nối relay làn VÀO; chưa xác minh SSE + gate API đồng thời trên `php artisan serve` (built-in server đơn tiến trình → cần Nginx + PHP-FPM trước go-live).
- Chưa đăng ký Task Scheduler thật cho `ops_cleanup.ps1` / health check (mới có lệnh mẫu ở mục 2.3 / 5.4).
- `.env` local vẫn `LOG_CHANNEL=stack` + `LOG_STACK=single` (dev); production phải theo `.env.example` (`LOG_CHANNEL=daily`).
- Chưa soak prune khi bridge đang chạy đồng thời (lần prune thực tế chạy lúc bridge tắt); script dùng transaction + `busy_timeout=5s` nhưng chưa có bằng chứng chịu tải.
- Health check trên workspace hiện **exit 1 là đúng kỳ vọng** (không có camera chạy → snapshot 102,8h; whitelist vừa prune → 0). Đây không phải kết luận "production lỗi".

---

## 1. Thành phần runtime & 9 service NSSM

Nguồn: [`scripts/install_edge_services_nssm.ps1`](../scripts/install_edge_services_nssm.ps1) (p6-deploy cập nhật, thêm `BXH_Web`).

| # | Service | Lệnh | WorkDir | Ghi chú |
|---|---|---|---|---|
| 1 | `BXH_Web` | `php artisan serve --host=127.0.0.1 --port=8000 --no-reload` | `kiosk_rental` | Đứng đầu; API cho ALPR/bridge/relay. Built-in server **đơn tiến trình** |
| 2 | `BXH_QueueWorker` | `php artisan queue:work --sleep=2 --tries=3 --max-time=3600` | `kiosk_rental` | Job nền (FCM, email, …) |
| 3 | `BXH_Scheduler` | `php artisan schedule:work` | `kiosk_rental` | Chạy `routes/console.php` (backup, snapshot cleanup, audit) |
| 4 | `BXH_StreamServer` | `python stream_server.py` | `ai_service` | Camera snapshot HTTP :8554 |
| 5 | `BXH_AlprIn` | `alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01 --snapshots-dir ../kiosk_rental/public/snapshots` | `ai_service` | Làn vào |
| 6 | `BXH_AlprOut` | tương tự với `CAM_OUT_01` / `out` | `ai_service` | Làn ra |
| 7 | `BXH_RfidBridgeIn` | `python rfid_hardware_bridge.py` + env `RFID_GATE_TYPE=in`, `RFID_READER_CODE=RFID_IN_01`, `RFID_TRANSPORT=tcp`, `RFID_TCP_HOST=192.168.1.116:9090` + RF profile | `scripts` | Đầu đọc S130L làn vào |
| 8 | `BXH_RfidBridgeOut` | tương tự `out` / `RFID_OUT_01` / `192.168.1.191:9090` | `scripts` | Đầu đọc S130L làn ra |
| 9 | `BXH_HttpRelay` | `python http_relay_server.py` | `scripts` | Relay LCUS-2 COM13, `RELAY_ALLOWED_GATE_TYPES=out`, `RELAY_AUTO_CLOSE_ENABLED=0` |

Cấu hình chung (mỗi service trong `$Services`):

| Thiết lập | Giá trị | Ý nghĩa |
|---|---|---|
| `Start` | `SERVICE_AUTO_START` | Tự start cùng Windows (sau reboot/mất điện) |
| `AppStdout` / `AppStderr` | `logs/services/<Tên>.out.log` / `.err.log` | Log tiến trình |
| `AppRotateFiles` / `AppRotateBytes` | `1` / `10485760` (10 MB) | NSSM tự xoay log; bản cũ đổi tên `*.out.log.<timestamp>` |
| `AppRestartDelay` | `5000` ms | NSSM tự start lại sau 5s nếu tiến trình chết |
| `AppEnvironmentExtra` | env RFID (10 biến + RF profile) / relay (9 biến) | Thắng `.env`; RF: region 3, channel 36 = 920,75 MHz, 20 dBm, gain 9 dBi |

Lệnh:

```powershell
# Kiểm tra không sửa hệ thống (bắt buộc chạy trước khi cài)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install_edge_services_nssm.ps1 -DryRun
# Cài thật (cần nssm trong PATH hoặc -NssmPath; khuyến nghị chạy khi cổng đang đóng)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install_edge_services_nssm.ps1
# Gỡ (kèm legacy BXH_RfidBridge, BXH_ReverbWS)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install_edge_services_nssm.ps1 -Uninstall
```

**Thứ tự khởi động / dependency (limitation):** script **không** đặt `DependOnService` (chưa có NSSM/máy thật để test cài đặt — p6-deploy quyết định giữ an toàn). Thứ tự chỉ dựa vào thứ tự cài (BXH_Web đứng đầu) + `AppRestartDelay 5000`; bridge tự retry (whitelist 900s/lần, heartbeat 30s, offline sync 30s) nên nếu lên trước web sẽ tự hồi. Chưa soak tình huống boot đồng thời.

**Bằng chứng:** `logs/checkpoint/p6/p6-d_nssm_dryrun.log` (9 `[INSTALL]`, `[DRYRUN] Tổng số service: 9`, exit 0); `p6-c_nssm_dryrun.log` (p6-deploy).

---

## 2. Log rotation & dọn log cũ

### 2.1 Cơ chế

| Loại log | Nơi ghi | Xoay vòng | Dọn cũ |
|---|---|---|---|
| Laravel (default channel) | `kiosk_rental/storage/logs/laravel-YYYY-MM-DD.log` | `daily`, giữ `LOG_DAILY_DAYS=30` ngày | `cleanup_edge_runtime.py logs` (30 ngày) |
| Laravel emergency | `kiosk_rental/storage/logs/laravel.log` | single (không xoay) | **KHÔNG** tự xoá (giữ audit / archive thủ công) |
| NSSM stdout/stderr | `logs/services/BXH_*.out.log` / `.err.log` | `AppRotateFiles=1`, 10 MB | `cleanup_edge_runtime.py logs` (30 ngày) |
| Chứng cứ harness/checkpoint | `logs/harness/`, `logs/checkpoint/` | không tự động | giữ theo nhu cầu |

**Sửa gốc đã làm (lead duyệt mở scope):**

- `kiosk_rental/config/logging.php`: `default` mặc định `daily`; `stack` mặc định `daily`; `LOG_DAILY_DAYS` mặc định **30**.
- Bỏ hardcode `Log::channel('single')` ở **3 call site** (grep sau sửa = **0**): `app/Http/Middleware/VerifyGateDevice.php:55,166` và `app/Http/Controllers/Admin/GateMonitorController.php:554` → dùng default channel.
- `kiosk_rental/.env.example`: `LOG_CHANNEL=daily`, `LOG_DAILY_DAYS=30`, `LOG_STACK=daily`.
- `.env` local (gitignored) vẫn `LOG_CHANNEL=stack`, `LOG_STACK=single` (dev). **Production phải đặt `LOG_CHANNEL=daily`** — kiểm bằng `php artisan about --only=drivers` → `Logs ... daily`.

**Bằng chứng** (`p6-d_logging_rotation_evidence.log`): `single_channel_callsites_in_app=0`; với `LOG_CHANNEL=daily`, dòng probe ghi vào `laravel-2026-12-22.log` (`probe_in_dated_log=True`) và **không** ghi `laravel.log` (`probe_in_single_log=False`); kích thước/mtime `laravel.log` không đổi (11.552.559 bytes, mtime 15:37:28Z), dated log tăng lên 114.722 bytes. Trước khi sửa, 4 file log gốc đã lên 11,5 MB do single channel.

### 2.2 Dọn log cũ an toàn — `scripts/cleanup_edge_runtime.py logs`

```powershell
python scripts/cleanup_edge_runtime.py logs --dry-run            # chỉ đếm
python scripts/cleanup_edge_runtime.py logs --log-retention-days 30
```

- **Chỉ xoá:** `laravel-YYYY-MM-DD.log` có ngày < hôm nay **và** mtime cũ hơn retention; bản NSSM rotate `*.out.log.*` / `*.err.log.*`; `*.log.1`, `*.log.gz`, `*.log.<timestamp>` cũ hơn retention.
- **KHÔNG BAO GIỜ xoá file đang ghi:** `laravel.log`, `laravel-<hôm nay>.log`, `*.out.log`, `*.err.log` (kể cả mtime cũ bất thường); file lạ không nhận diện được → giữ nguyên và chỉ báo.
- Idempotent; `--dry-run` chỉ đếm; exit 0 nếu thành công.
- `laravel.log` 11,02 MB còn từ giai đoạn trước khi bật daily → giữ nguyên (không xoá khi đang không ghi cũng không tự xoá); nếu muốn archive: dừng service/đổi tên thủ công rồi kiểm tra. Health check **WARN** khi 1 file >10 MB.

### 2.3 Lịch tự động

- **Laravel scheduler** (`BXH_Scheduler`, `routes/console.php`) — đã có sẵn và xác nhận bằng `php artisan schedule:list`: `kiosk:backup-db --keep-days=14` 02:00; `kiosk:cleanup-snapshots --days=45` **03:00**; `kiosk:daily-audit` 06:00; `kiosk:reconcile-data` 06:10; reconcile slots/topup 5 phút/lần.
- **`ops_cleanup.ps1`** (snapshot + cache prune + log cleanup) — chạy bằng **Windows Task Scheduler** 03:30 hằng ngày (sau snapshot 03:00 của Laravel; idempotent, an toàn chạy lại). Lệnh mẫu (chưa đăng ký trong môi trường này — limitation; cần admin):

```powershell
schtasks /Create /TN "BXH_OPS_Cleanup" /SC DAILY /ST 03:30 /RU SYSTEM /RL HIGHEST /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <repo>/scripts/ops_cleanup.ps1" /F
```

> **Lưu ý đường dẫn production:** repo hiện nằm trong `OneDrive/...`. Trên PC bốt nên clone/copy ra ổ cục bộ (vd `C:/bxh/Kiosk_Rental_System`) để tài khoản service/Task Scheduler truy cập ổn định, tránh đồng bộ OneDrive khoá file/log. Mọi lệnh trong tài liệu dùng `<repo>` = thư mục gốc repo.

- Health check định kỳ: xem mục 5.4.

---

## 3. Snapshot cleanup — `kiosk:cleanup-snapshots`

Command đã có sẵn (không cần sửa code): `php artisan kiosk:cleanup-snapshots [--days=45] [--dry-run]` — [`kiosk_rental/app/Console/Commands/CleanupSnapshotsCommand.php`](../kiosk_rental/app/Console/Commands/CleanupSnapshotsCommand.php).

- Quét **4 thư mục**: `storage/app/public/snapshots`, `public/uploads/snapshots`, `public/snapshots` (nơi `BXH_AlprIn/Out` ghi), `ai_service/snapshots`.
- Chỉ xoá ảnh `jpg/jpeg/png/webp` có mtime cũ hơn `--days` (mặc định 45); bỏ qua symlink, file ngoài thư mục, `cctv_lane_in_idle.jpg`, `cctv_lane_out_idle.jpg`, `demo_*`.
- **Lịch:** `routes/console.php` — `Schedule::command('kiosk:cleanup-snapshots --days=45')->dailyAt('03:00')->withoutOverlapping()` (đã xác nhận trong `schedule:list`: `0 3 * * * php artisan kiosk:cleanup-snapshots --days=45`).

**Đã chạy kiểm chứng 2026-12-22 22:43 (+07)** — `logs/checkpoint/p6/p6-d_snapshot_cleanup_evidence.log`:

| Bước | Kết quả |
|---|---|
| `php artisan kiosk:cleanup-snapshots --help` | có `--days`, `--dry-run`; mô tả đúng |
| `php artisan schedule:list` | có dòng `0 3 * * * php artisan kiosk:cleanup-snapshots --days=45` |
| Tạo probe `public/snapshots/__p6d_cleanup_probe_old.jpg` (mtime 60 ngày trước); `ops_cleanup.ps1 -DryRun` | `[DRY-RUN] Đã xử lý 1 ảnh snapshot cũ hơn 45 ngày`; probe **vẫn còn** |
| `ops_cleanup.ps1` (thực) | `Đã xử lý 1 ảnh snapshot cũ hơn 45 ngày`; probe **đã xoá** |
| Số ảnh thật trước/sau | **1583 → 1583** (không đụng ảnh thật; ảnh mới nhất 18/12, ~4 ngày < 45 ngày) |

Dung lượng hiện tại: **1583 ảnh / 405,18 MB**, ảnh mới nhất **102,8h** trước (máy dev không có camera chạy). Với retention 45 ngày, ước lượng ~4–5 GB ảnh — theo dõi `disk_free` + `snapshot_age` trong health check; giảm `--days` nếu đĩa mỏng.

Ghi chú riêng tư: tên file snapshot có biển số xe → không chia sẻ log/ảnh; `public/snapshots/` đã gitignore trong submodule, `storage/logs` gitignore.

Test hiện có: `kiosk_rental/tests/Feature/CleanupSnapshotsCommandTest.php` (4 test) + `P2InfraAndMaintenanceTest` — thuộc backend suite của p6-tests.

---

## 4. Gate offline cache — prune & đồng bộ lại trước go-live

### 4.1 Cơ chế

- File: `scripts/gate_offline_cache.db` (SQLite, gitignored `*.db`). Bảng:
  - `cached_whitelist(epc_code, plate_number, vehicle_type, is_active, last_synced_at)` — snapshot toàn bộ, ghi đè mỗi lần sync; TTL **`OFFLINE_WHITELIST_MAX_AGE_SEC=86400` (24h)**; quá hạn → `DENY_STALE_WHITELIST` (fail-closed).
  - `buffered_events(... synced, retry_count, next_retry_at, last_error)` — sự kiện offline; `synced=0` chờ đồng bộ FIFO 50/lần mỗi 30s; `synced=1` backend đã xác nhận.
  - `offline_open_log` — chống mở lặp trong `OFFLINE_OPEN_MIN_INTERVAL_SEC` (30s), bền qua restart.
- Làn RA offline luôn bị chặn (`RFID_OFFLINE_ALLOW_EXIT=0`). Bridge gọi `GET /api/v1/gate/offline-whitelist` (HMAC) lúc start + mỗi **900s** (`whitelist_interval`), sync event mỗi 30s.
- Chỉ prune khi **không** có row `synced=0` bị xoá; script giữ nguyên các row này và cảnh báo.

### 4.2 Kết quả prune 2026-12-22 22:40 (+07)

| Chỉ số | Trước | Sau |
|---|---|---|
| `cached_whitelist` | **738** (stale 738, fresh 0; `last_synced_at` 2026-12-14T13:16Z → 2026-12-18T08:50Z) | **0** |
| `buffered_events` synced=1 | **1** | **0** |
| `buffered_events` synced=0 | 0 | 0 |
| `offline_open_log` | 0 | 0 |
| `PRAGMA integrity_check` | ok | ok (sau prune + VACUUM) |
| Kích thước file | 122.880 B | 32.768 B |
| SHA-256 file | `BC31139F8D...` (đầy đủ trong log before) | `FB26485467...` (đầy đủ trong log after) |
| Backup | — | `logs/checkpoint/p6/p6-d_gate_offline_cache_backup_20261222-154009.db` — 122.880 B, integrity ok, whitelist 738, buffered_synced 1 |

Lệnh đã chạy:

```powershell
python scripts/cleanup_edge_runtime.py cache --dry-run
python scripts/cleanup_edge_runtime.py cache --backup-dir logs/checkpoint/p6 --backup-prefix p6-d_gate_offline_cache_backup
```

Bằng chứng: `p6-d_offline_cache_before.txt`, `p6-d_offline_cache_dryrun.log`, `p6-d_offline_cache_prune.log`, `p6-d_offline_cache_after.txt`, `p6-d_offline_cache_backup_verify.log`. Không in PII: log chỉ in counts + min/max `last_synced_at`, **không** in `epc_code`/`plate_number`.

### 4.3 Script `scripts/cleanup_edge_runtime.py`

```
python scripts/cleanup_edge_runtime.py cache [--dry-run] [--backup-dir DIR] [--backup-prefix PREFIX]
python scripts/cleanup_edge_runtime.py logs  [--dry-run] [--log-retention-days 30]
python scripts/cleanup_edge_runtime.py all   [--dry-run]
```

- `cache`: `integrity_check` → **backup sqlite3 backup API** + verify integrity backup → xoá whitelist stale (`last_synced_at` null/không parse hoặc > `--whitelist-max-age-hours`, mặc định 24h) → xoá `buffered_events` `synced=1` → dọn `offline_open_log` > `--open-log-retention-hours` (24h) → `VACUUM` → `integrity_check` lại → in counts trước/sau.
- **No-op:** không có gì cần xoá → không tạo backup rác, không sửa DB.
- `--dry-run`: chỉ đếm, không ghi DB, không backup. Exit 0 thành công; exit 1 nếu lỗi/backup fail/integrity fail (không sửa DB gốc khi backup lỗi).
- `--json` cho automation; `--root` cho fixture; `--backup-prefix`, `--log-dir` lặp lại được.
- An toàn khi chạy: khuyến nghị **dừng bridge** trước khi prune thủ công; nếu bridge đang chạy, script dùng transaction `BEGIN IMMEDIATE` + `busy_timeout=5000` (chưa soak đồng thời).

### 4.4 Đồng bộ lại whitelist trước go-live (BẮT BUỘC)

Sau prune, `cached_whitelist = 0` → offline mode **fail-closed** (DENY_UNKNOWN) cho tới khi bridge sync. Trước khi mở cổng:

1. Bật `BXH_Web` + `BXH_RfidBridgeIn/Out` (NSSM hoặc chạy tay khi test).
2. Chờ ≤ 900s (hoặc restart bridge để sync ngay lúc start); có mạng tới Laravel :8000.
3. Kiểm tra: `python scripts/ops_health_check.py` → `gate_offline_whitelist OK` (fresh), hoặc:

```
python -c "import sqlite3; c=sqlite3.connect('scripts/gate_offline_cache.db'); print(c.execute('select count(*), max(last_synced_at) from cached_whitelist').fetchone())"
```

4. Nếu vẫn 0/stale: xem `logs/services/BXH_RfidBridge*.out.log`, token/HMAC (`GATE_DEVICE_API_KEY`/`GATE_DEVICE_KEYS_JSON`), route `/api/v1/gate/offline-whitelist`, `BXH_Web` :8000.
5. **KHÔNG go-live** nếu health còn `gate_offline_whitelist` WARN/FAIL: mất mạng đồng nghĩa không mở được làn vào.

Khôi phục backup (chỉ khi bridge tắt; forensic — backup chứa 738 dòng đã stale nên vẫn bị từ chối, không dùng để go-live): `Copy-Item logs/checkpoint/p6/p6-d_gate_offline_cache_backup_20261222-154009.db scripts/gate_offline_cache.db`.

---

## 5. Health check — `scripts/ops_health_check.py`

### 5.1 Chạy

```powershell
python scripts/ops_health_check.py            # text, exit 0/1
python scripts/ops_health_check.py --json     # JSON 1 dòng cho monitoring
python scripts/ops_health_check.py --strict   # WARN cũng exit 1
```

- Exit **0** = không có FAIL (và không có WARN khi `--strict`); **1** = có FAIL (hoặc WARN khi `--strict`).
- Chỉ đọc (SQLite mở `mode=ro`); queue đọc qua `php scripts/ops_queue_probe.php` → JSON `jobs`, `jobs_reserved`, `failed_jobs`, `queue_connection`, `oldest_job_age_hours` (KHÔNG in payload).
- Mặc định `--root` = thư mục cha của `scripts/`; có thể trỏ fixture bằng `--root`, `--snapshot-dir`, `--offline-db`, `--offline-queue-dir`, `--queue-probe`, `--log-dir`.

### 5.2 Bảng kiểm tra & ngưỡng mặc định

| Check id | Đo gì | Ngưỡng (mặc định) |
|---|---|---|
| `queue` | `jobs` pending + `reserved` + tuổi job cũ nhất; `failed_jobs` | jobs > 100 → **FAIL**; 1..100 → WARN; `failed_jobs` > 0 → **FAIL**; lỗi probe → FAIL |
| `alpr_dead_letters` | tổng `offline_camera_events_dead_letter` trong `ai_service/data/offline_queue/*.db` | > 0 → **FAIL** |
| `alpr_offline_queue` | tổng `offline_camera_events` (chờ sync) | > 100 → **FAIL**; 1..100 → WARN |
| `gate_offline_whitelist` | whitelist total/fresh/stale + tuổi sync gần nhất (`scripts/gate_offline_cache.db`) | rỗng → **WARN**; có stale (>24h) → **FAIL**; thiếu DB → WARN |
| `gate_offline_unsynced` | `buffered_events` synced=0 | > 100 → **FAIL**; 1..100 → WARN |
| `snapshot_age` | tuổi ảnh mới nhất trong `kiosk_rental/public/snapshots` (jpg/jpeg/png/webp) | > 24h hoặc 0 ảnh → **FAIL** |
| `log_size` | `kiosk_rental/storage/logs` + `logs/services` | file > 100 MB hoặc tổng > 500 MB → **FAIL**; file > 10 MB hoặc tổng > 250 MB → WARN |
| `disk_free` | dung lượng trống ổ chứa repo | < 2 GB → **FAIL** |

Flags đổi ngưỡng: `--max-jobs`, `--max-failed-jobs`, `--max-dead-letters`, `--max-offline-pending`, `--max-gate-unsynced`, `--whitelist-max-age-hours`, `--max-snapshot-age-hours`, `--max-log-file-mb`, `--max-log-total-mb`, `--warn-log-file-mb`, `--min-free-gb`.

### 5.3 Kết quả chạy thật 2026-12-22 22:49 (+07) — `p6-d_health_final.log`

```
=== OPS HEALTH CHECK — 2026-12-22T15:49:55+00:00 — root=<repo> ===
[  OK] queue                    jobs=0 (reserved=0), failed_jobs=0, connection=database
[  OK] alpr_dead_letters        dead_letters=0 trên 3 DB offline
[  OK] alpr_offline_queue       pending=0 trên 3 DB offline
[WARN] gate_offline_whitelist   whitelist=0 dòng — offline mode fail-closed; cần đồng bộ whitelist trước go-live
[  OK] gate_offline_unsynced    buffered_events chờ đồng bộ=0
[FAIL] snapshot_age             ảnh mới nhất 102.79h trước (ngưỡng 24h), 1583 ảnh, 405.18 MB
[WARN] log_size                 tổng 11.37 MB / 3 file; lớn nhất laravel.log=11.02 MB
[  OK] disk_free                còn trống 28.52 GB / 475.87 GB (ngưỡng 2 GB)
--- Tổng: OK=5 WARN=2 FAIL=1 (strict=False) ---
KẾT LUẬN: KHÔNG ĐẠT (exit 1)
```

→ **exit 1**. Diễn giải: `snapshot_age` FAIL vì máy dev không có camera/ALPR chạy (ảnh mới nhất 18/12); `gate_offline_whitelist` WARN vì vừa prune còn 0 (cần đồng bộ trước go-live); `log_size` WARN vì `laravel.log` 11,02 MB cũ (nên archive); còn lại OK. Trên PC bốt đang chạy thật, cả 8 check phải OK (hoặc chỉ WARN có chủ ý) mới được go-live.

- **Fixture healthy** (snapshot mới, whitelist fresh, queue 0) → `OK=8 WARN=0 FAIL=0`, **exit 0**: `p6-d_health_fixture_ok.log`.
- **Test hồi quy:** `python -m unittest scripts.test_ops_runtime -v` → **17 test PASS** (`p6-d_ops_runtime_tests.log`), gồm: cache dry-run/no-op/backup/prune/giữ `synced=0`/corrupt DB exit 1; logs chỉ xoá bản xoay vòng cũ, bảo vệ file đang ghi; health exit 0/1, strict, stale whitelist, dead-letter, snapshot cũ, failed jobs, log lớn, unsynced, root không tồn tại.
- Module đã được p6-ci thêm vào Edge suite harness (7 module; Edge = 165 test).

### 5.4 Vận hành định kỳ

- Task Scheduler mỗi 15 phút: `python scripts/ops_health_check.py --json >> logs/ops/health.jsonl`; cảnh báo khi exit ≠ 0. (Chưa đăng ký thật — limitation.)
- Trước go-live: chạy với ngưỡng mặc định, phải **exit 0** khi camera + bridge + queue worker đang chạy.
- JSON: `{"summary": {"ok": bool, "counts": {"OK","WARN","FAIL"}, "checked_at", "root"}, "checks": [{"id","status","detail","metrics"}]}`.

---

## 6. Kịch bản restart sau mất điện

### 6.1 Đã kiểm chứng gì (2026-12-22) — **KHÔNG reboot thật**

| Hạng mục | Cách kiểm | Kết quả | Bằng chứng |
|---|---|---|---|
| NSSM cấu hình 9 service | `install_edge_services_nssm.ps1 -DryRun` | exit 0; 9 `[INSTALL]`; `[DRYRUN] Tổng số service: 9`; BXH_Web đầu tiên | `p6-d_nssm_dryrun.log` |
| NSSM thật trên máy dev | `Get-Command nssm`; `Get-Service BXH_*` | **không có nssm**, 0 service → không thể test cài/start thật | `p6-d_nssm_dryrun.log` |
| Restart web (lệnh của BXH_Web) | start → GET `/login` → kill → start → GET `/login` (2 chu kỳ) | HTTP **200** cả 2 chu kỳ; port 8000 đóng sau kill | `p6-d_restart_simulation.log`, `p6-d_sim_web_*` |
| Restart relay (`RELAY_DRY_RUN=1`, không đụng COM) | start → GET `/health` → kill → start → GET `/health` (2 chu kỳ) | HTTP **200** cả 2 chu kỳ, `status:ok`, `allowed_gate_types:["out"]`, `auto_close.enabled:false`; port 8787 đóng sau kill | `p6-d_restart_simulation.log`, `p6-d_sim_relay_*` |
| Reboot máy thật / BIOS auto-power-on / auto-logon / MySQL auto-start / UPS | — | **CHƯA TEST** | — |

### 6.2 Trình tự boot kỳ vọng (chưa xác minh on-site)

1. BIOS/UEFI đặt `Restore on AC Power Loss = Power On` (cần cấu hình trên PC bốt — chưa xác minh).
2. Windows boot → MySQL (service native, Startup Automatic) → NSSM services (`SERVICE_AUTO_START`).
3. Thứ tự cài NSSM: **BXH_Web** → BXH_QueueWorker → BXH_Scheduler → BXH_StreamServer → BXH_AlprIn → BXH_AlprOut → BXH_RfidBridgeIn → BXH_RfidBridgeOut → BXH_HttpRelay. **Không có `DependOnService` cứng** → nếu bridge/ALPR lên trước web: bridge tự retry (whitelist 900s, heartbeat 30s, offline sync 30s); ALPR reconnect; chưa soak boot đồng thời.
4. Nếu tiến trình chết: `AppRestartDelay 5000` → NSSM tự start lại sau 5s.

### 6.3 Checklist ngay sau khi có điện lại (chạy trên PC bốt)

1. Nguồn/UPS, modem/switch LAN, camera; đèn nguồn PC bốt.
2. `Get-Service BXH_*, MySQL* | Format-Table Name,Status,StartType` — tất cả `Running` / `Automatic`.
3. `Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 8000,8787,8554,9090 }` — phải thấy 8000 (web), 8787 (relay), 8554 (stream).
4. `python scripts/ops_health_check.py` — mục tiêu **exit 0**. Ngay sau boot: `snapshot_age` có thể FAIL vài phút tới khi camera có ảnh mới; `gate_offline_whitelist` có thể WARN tới ≤15 phút (chờ bridge sync 900s).
5. Web `http://127.0.0.1:8000/login` → 200; Gate Monitor mở được; relay `curl http://127.0.0.1:8787/health` → 200.
6. Xem lỗi: `logs/services/*.err.log`, `kiosk_rental/storage/logs/laravel-<ngày>.log`, `logs/services/BXH_RfidBridge*.out.log`, `BXH_Alpr*.out.log`.
7. Service không lên: `nssm status BXH_X` → `nssm start BXH_X` → đọc `logs/services/BXH_X.err.log`. Port 8000 bị chiếm: `Get-NetTCPConnection -LocalPort 8000` → PID → xử lý.
8. Mất điện dài > 24h: whitelist stale → offline mode fail-closed (đúng thiết kế). Chờ bridge sync (≤900s), kiểm health **trước khi mở cổng**; nếu chưa sync được → vận hành online + mở tay theo quy trình trực ban.
9. Ghi biên bản sự cố: giờ mất điện, service nào lên, output health, log path.

### 6.4 Giới hạn

- Không có NSSM thật trên máy dev → chưa kiểm chứng `nssm install/start/stop`, `AppRestartDelay`, auto-start sau reboot.
- Không reboot thật; chưa xác minh BIOS auto power-on, auto-logon, MySQL auto-start, UPS, thứ tự khởi động đồng thời.
- `php artisan serve` Windows là built-in server đơn tiến trình → SSE Gate Monitor (~50s/phiên) có thể chặn request gate API; phải chuyển Nginx + PHP-FPM (hoặc IIS FastCGI) trước khi tuyên bố 24/7.

---

## 7. Lịch vận hành đề xuất

| Tần suất | Việc | Lệnh / cơ chế | Trạng thái |
|---|---|---|---|
| 02:00 hằng ngày | Backup DB, giữ 14 bản | Laravel scheduler `kiosk:backup-db --keep-days=14` | đã có trong `routes/console.php` |
| 03:00 hằng ngày | Dọn snapshot > 45 ngày | Laravel scheduler `kiosk:cleanup-snapshots --days=45` | đã có, `withoutOverlapping` |
| 03:30 hằng ngày | Snapshot + prune cache + dọn log | `ops_cleanup.ps1` qua Windows Task Scheduler | **script xong; chưa đăng ký task** |
| Mỗi 15 phút | Health check + alert | `python scripts/ops_health_check.py --json` | script xong; chưa đăng ký task |
| 06:00 / 06:10 hằng ngày | Daily audit / reconcile-data | Laravel scheduler | đã có |
| Mỗi 5 phút | Reconcile slot, expire topup | Laravel scheduler | đã có |
| Hằng tuần | Rà dead-letter, đĩa, log; kiểm tra backup | `review_alpr_dead_letters.py`; `ops_health_check.py` | thủ công |

---

## 8. Xử lý sự cố nhanh

| Triệu chứng (health/khác) | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| `snapshot_age` FAIL | Stream/ALPR chết, camera mất, sai thư mục snapshot | kiểm `BXH_StreamServer`/`BXH_AlprIn`/`BXH_AlprOut`; `logs/services/*.err.log`; thử `http://127.0.0.1:8554/snapshot/CAM_IN_01`; `nssm start ...` |
| `gate_offline_whitelist` WARN (0 dòng) | vừa prune / bridge chưa sync | chờ ≤900s hoặc restart bridge; kiểm `BXH_Web` :8000 + HMAC; chạy lại health |
| `gate_offline_whitelist` FAIL (stale) | bridge không sync >24h | kiểm tra bridge, mạng, token; restart bridge; xác nhận `last_synced_at` mới |
| `gate_offline_unsynced` WARN/FAIL | mất mạng kéo dài, backend lỗi | kiểm `BXH_Web`/queue/log; chờ sync 30s/lần; **KHÔNG xoá tay** row `synced=0` |
| `alpr_dead_letters` > 0 | event quá TTL 300s khi offline | đọc [ALPR_DEAD_LETTER_RUNBOOK.md](ALPR_DEAD_LETTER_RUNBOOK.md); `python scripts/review_alpr_dead_letters.py` (chỉ đọc, không auto replay) |
| `queue` FAIL | `failed_jobs` > 0 hoặc `jobs` > 100 | `php artisan queue:failed`; `php artisan queue:retry <id>`; xem `logs/services/BXH_QueueWorker.err.log` |
| `log_size` WARN/FAIL | chưa xoay log / log phình | kiểm `LOG_CHANNEL=daily`; `python scripts/cleanup_edge_runtime.py logs`; archive `laravel.log` thủ công |
| `disk_free` FAIL | snapshot/log/DB phình | dọn snapshot (`kiosk:cleanup-snapshots --days=...`), dọn log, kiểm backup DB |
| Web 500 / không lên | thiếu BXH_Web (trước Phase 6), port chiếm, DB chết | `Get-Service BXH_Web,MySQL*`; `logs/services/BXH_Web.err.log`; `php artisan about` |

---

## 9. Bằng chứng & lệnh tái lập

Tất cả dưới `logs/checkpoint/p6/` (gitignored):

| File | Nội dung | Kết quả |
|---|---|---|
| `p6-d_offline_cache_before.txt` | hash/size + counts trước prune (whitelist 738, buffered synced=1) | — |
| `p6-d_offline_cache_dryrun.log` | dry-run cache | exit 0; dự kiến xoá 738 + 1 |
| `p6-d_offline_cache_prune.log` | prune thực + backup + VACUUM | exit 0; deleted 738/1; 122.880→32.768 B; integrity ok |
| `p6-d_offline_cache_after.txt` | hash/size + counts sau | whitelist 0; buffered 0; integrity (implicit) |
| `p6-d_offline_cache_backup_verify.log` | verify backup | integrity ok; 738 whitelist; 1 synced |
| `p6-d_gate_offline_cache_backup_20261222-154009.db` | backup trước prune | 122.880 B |
| `p6-d_health_final.log` | health chạy thật cuối | **exit 1** (OK 5 / WARN 2 / FAIL 1 — snapshot cũ) |
| `p6-d_health_fixture_ok.log` | health trên fixture healthy | **exit 0**, OK 8 |
| `p6-d_snapshot_cleanup_evidence.log` | help + schedule:list + dry-run/actual probe | 1 probe xoá; 1583→1583 |
| `p6-d_logging_rotation_evidence.log` | single=0; daily probe; mtime/size | probe vào dated log, không vào single |
| `p6-d_nssm_dryrun.log` | NSSM DryRun + hiện trạng nssm | 9 service, exit 0; nssm không có |
| `p6-d_restart_simulation.log` | mô phỏng restart web + relay | 2×200, 2×200; no reboot |
| `p6-d_ops_runtime_tests.log` | `python -m unittest scripts.test_ops_runtime -v` | **17 test OK** |
| `p6-d_logging_scope_tests.log` | 62 test backend gate-related sau sửa logging | PASS |
| `p6-d_git_diff_check.log` | `git diff --check` (root + submodule) | 0 lỗi |
| `p6-d_ops_summary.md` | tóm tắt nhiệm vụ / limitation | — |

Lệnh tái lập nhanh:

```powershell
python scripts/cleanup_edge_runtime.py all --dry-run      # xem trước, không sửa
python scripts/ops_health_check.py                        # exit 0/1
python -m unittest scripts.test_ops_runtime -v            # 17 test
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops_cleanup.ps1 -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install_edge_services_nssm.ps1 -DryRun
cd kiosk_rental; php artisan kiosk:cleanup-snapshots --days=45 --dry-run; php artisan schedule:list
```

---

## 10. Việc còn lại trước go-live (checklist)

1. Chạy `python scripts/ops_health_check.py` trên PC bốt thật khi camera + bridge + queue đang chạy → phải **exit 0** (snapshot mới ≤24h, whitelist fresh, log dưới ngưỡng).
2. Đồng bộ whitelist (mục 4.4) và xác nhận `cached_whitelist` fresh > 0 trước khi mở cổng.
3. Cài NSSM thật: `-DryRun` → install → `Get-Service BXH_*` thấy 9 `Running`; reboot thật (hoặc ngắt nguồn) 1 lần trong cửa sổ bảo trì, đi checklist 6.3. Cân nhắc `DependOnService` sau khi có máy thật; xác minh BIOS auto power-on, auto-logon, MySQL auto-start, UPS.
4. Đăng ký Task Scheduler cho `ops_cleanup.ps1` + health check; đặt repo ngoài OneDrive, đường dẫn cố định.
5. `.env` production: `LOG_CHANNEL=daily`; xác nhận `php artisan about --only=drivers` → daily; archive `laravel.log` 11 MB cũ.
6. Nginx + PHP-FPM (hoặc IIS FastCGI) thay `php artisan serve` cho tải đồng thời SSE + gate API.
7. Phase 7: đo 200 lượt thực địa + mẫu mưa + cảm biến an toàn + relay làn VÀO; soak 24h; backup MySQL ra ngoài + thử restore.

---

*Tài liệu thuộc Phase 6 / P6-0.6 (FR-P6-06). Số liệu đo ngày 2026-12-22 trên máy dev; mọi số liệu test/coverage/facts chính thức xem [reports/PROJECT_FACTS.md](reports/PROJECT_FACTS.md) sau khi p6-docs regenerate.*
