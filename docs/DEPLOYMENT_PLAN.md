# Kế hoạch triển khai Production — Cổng số 1, Bến xe Huế (bản 3.5)

> **Ngày viết:** 10/12/2026 · **Cập nhật Phase 6:** 22/12/2026 (thêm mục 9 — Docker DEV-ONLY, NSSM `BXH_Web`, preflight `--gate out`). · **Căn cứ:** repo `ff513e5`, `kiosk_rental@65eb62b`, `PROJECT_CHARTER.md` / `PROJECT_STATUS.md` / `ARCHITECTURE.md` (09/12/2026).
> **Phạm vi:** từ nay đến **31/12/2026** (còn 21 ngày). Phương án B (Cloud VPS) nằm ở mục 8, không làm lúc này.
> Quy ước: **[Chốt]** đã quyết định · **[Hoàn thành]** đã thực hiện và xác minh · **[Giả định]** chưa kiểm chứng · **[Mở]** chưa có câu trả lời (tham chiếu câu hỏi ở `PROJECT_STATUS.md` mục 10).

## 1. Mục tiêu và tiêu chuẩn đạt (theo Charter)

Hai làn `CAM_IN_01` / `CAM_OUT_01` chạy end-to-end: ALPR + RFID → VETC/VietQR → mở barie **< 1.5s**; chạy 24/7 (đêm/mưa, NSSM tự khởi chạy, dọn snapshot/log, ngắt mạng vẫn xử lý được); đo **≥ 200 lượt thực tế, ≥ 98%**, lưu log gốc.

## 2. Quyết định

| Quyết định | Trạng thái |
|---|---|
| SSE (không Reverb), Sanctum, FastPlateOCR, 4 role | **[Chốt]** theo Charter mục 1 |
| **Phương án A:** Backend đặt tại bến (không dùng Cloud VPS) cho giai đoạn này | **[Chốt]** — vì relay `:8787` và ảnh snapshot đang ghi cùng ổ đĩa, ít phải sửa code nhất |
| Backend chạy **cùng 1 PC bốt bảo vệ** (All-in-One, Windows) | **[Chốt]** theo hồ sơ thiết bị: `DE_XUAT_TRIEN_KHAI...` và `DE_XUAT_DAU_TU...` chỉ dự kiến 1 máy, `install_edge_services_nssm.ps1` gom Laravel + AI/RFID/Relay lên một máy, `alpr_pipeline.py` ghi ảnh vào `../kiosk_rental/public/snapshots` và gọi `127.0.0.1:8000`. Đổi sang server riêng chỉ nếu Bến xe có sẵn máy chủ ở phòng điều hành |
| Hiện trạng `benxehue.cloud`: `A 103.77.162.29`, `Server: LiteSpeed` (shared hosting P.A. Việt Nam), Laravel đang chạy thử, chưa vận hành thật | **[Chốt]** dữ kiện — không có dữ liệu/người dùng thật cần di chuyển từ hosting |
| Chuyển DNS `benxehue.cloud` từ P.A. Việt Nam sang **Cloudflare** để chuẩn bị Cloudflare Tunnel (mục 4b) | **[Hoàn thành 10/12/2026]** — đã xác thực email chủ thể tại P.A. Việt Nam, đổi Nameserver sang `cass.ns.cloudflare.com` & `lynn.ns.cloudflare.com`; zone `bb5cc8cef0b850957b25e7a7ae060ef8` đã **`active`** trên Cloudflare (gói Free, giữ 2 bản ghi `A 103.77.162.29` cho `benxehue.cloud` & `www.benxehue.cloud` ở chế độ DNS-only `proxied: false`, web cũ vẫn `200 OK` không gián đoạn). Đóng hoàn toàn mục `[Mở]` quyền tài khoản P.A. Việt Nam |

Hệ quả của All-in-One: `http_relay_server.py` giữ `127.0.0.1:8787` (nếu Nginx/PHP chạy native trên Windows), hoặc nếu Backend chạy Docker trên cùng máy (**compose DEV-ONLY** — mục 9.1) thì gọi qua `host.docker.internal:8787` và chặn inbound từ LAN/Internet. MySQL/Redis chỉ bind loopback hoặc mạng nội bộ Docker. PC phải chạy cùng lúc 2 luồng ALPR + MySQL + Nginx/PHP + trình duyệt Gate Monitor: **khuyến nghị ≥ 16 GB RAM và bắt buộc UPS** (cấu hình thật của PC bốt vẫn ⚠️ CHƯA XÁC MINH).

## 3. Nguyên tắc (khớp code hiện tại)

- **Không mở port ra Internet:** chỉ 80/443 (hoặc chỉ Tunnel). Bỏ publish MySQL `:3306`, Redis `:6379`; relay `:8787` chỉ nội bộ + token. Docker bỏ qua ufw, nên chỉnh ngay trong `docker-compose.yml`.
- **Offline: cổng VÀO mở theo whitelist SQLite, cổng RA khóa giữ** (`RFID_OFFLINE_ALLOW_EXIT=0`, tránh thất thoát cước). Giữ nguyên quyết định này; hệ quả là mất mạng thì xe ra cần nhân viên mở tay (`barrier-override`). **[Mở]** Bến có chấp nhận và có quy trình trực ban chưa?
- **Một công thức phí, mã giao dịch ổn định:** `OfflineGateSyncService` dùng chung logic `block_type` với `CameraEventProcessor`; `reference_code` không sinh ngẫu nhiên (ISS-05).
- **NTP** cho PC Edge và server, vì phí tính theo thời gian.

## 4. Việc phải xong trước 31/12

| # | Việc | Tham chiếu | Ghi chú |
|---|---|---|---|
| 1 | Đồng bộ công thức phí và `reference_code` Offline Sync | ISS-05 (CAO) | Tách hàm tính cước dùng chung + test đối chiếu online/offline |
| 2 | Dọn snapshot đúng đường dẫn, xoay log | ISS-03 (CAO), P1.2 | `CleanupSnapshotsCommand` chưa quét `kiosk_rental/public/snapshots`; chưa xoay `laravel.log`; cần chốt số ngày giữ (câu hỏi 8) |
| 3 | Gỡ Reverb | ISS-06 | 4 chỗ: `docker-compose.yml:44`, `nginx/default.conf:10`, `supervisor/kiosk-workers.conf:21`, `install_edge_services_nssm.ps1:24`; kiểm tra bằng `grep -ri reverb .` |
| 4 | Cấu hình Nginx cho SSE | P0.4 | `fastcgi_buffering off` cho `/admin/gate-monitor/stream`; tách pool PHP-FPM riêng (mỗi tab giữ 1 worker) |
| 5 | HTTPS, đóng port, `APP_ENV=production`, khóa mạnh cho `GATE_DEVICE_*`, `BANK_WEBHOOK_SECRET`; không seed tài khoản demo | P0.4 | Cập nhật URL webhook ngân hàng sang HTTPS |
| 6 | Đấu nối thật: Relay LCUS-2 CH340 — **chỉ làn RA**: `COM13`, **CH1 = mở barie làn RA**, **CH2 = đóng barie làn RA** (làn VÀO chưa nối relay), RFID UHF **Hopeland S130L — biến thể TCP/IP (RJ45)** (`RFID_TCP_HOST:9090`) | P0.3 | **Đã chốt thiết bị S130L bản TCP/IP** (Impinj E310, **918,4–923 MHz theo TCVN**, 6–12 m, có RSSI). Cấu hình `RFID_TRANSPORT=tcp` + `RFID_TCP_HOST`/`RFID_TCP_PORT=9090` (mặc định trong `rfid_hardware_bridge.py`). Lưu ý khi nhận hàng: **không dùng bản chỉ có Wiegand** (Wiegand không truyền RSSI và cắt ngắn EPC), bật **Active Mode** và đồng bộ tần số tem EPC Gen 2 (**918,4–923 MHz**) để khớp `rfid_hardware_bridge.py`. ⚠️ **Giới hạn pháp lý:** ERP ≤ 500 mW (mục 39 Phụ lục 2 Thông tư 46/2016/TT-BTTTT, sửa đổi bởi Thông tư 18/2018) → với ăng-ten 9 dBi phải **cấu hình ≤ 20 dBm conducted**, không chạy 30 dBm. ⚠️ **Nhà cung cấp không cung cấp tài liệu giao thức thô và không đổi trả** → bắt buộc nghiệm thu tại chỗ bằng `python scripts/rfid_acceptance_check.py --host <IP> --port 9090 --out docs/nghiem_thu_rfid` (xem `PITFALL-EDGE-02`). Bản RS232/RS485 vẫn chạy được bằng `RFID_TRANSPORT=serial` |
| 7 | NSSM trên PC cổng, UPS, tắt auto-reboot Windows Update, health-check thật (đọc được khung hình, relay phản hồi) | P1.1 | Chạy `-DryRun` trước. Nếu chạy Backend bằng Docker Desktop trên Windows cần bật Auto-Logon + Docker auto-start sau mất điện, hoặc chạy Nginx/PHP/MySQL native qua NSSM |
| 8 | Video đêm (18h–22h) và trời mưa vào `raw_videos/{night,rain}/` | P0.1, ISS-08 | Hiện 0 file; `night_eval_v2` còn 2 FP |
| 9 | Backup MySQL hằng ngày ra ngoài, **thử restore** | — | `--single-transaction`, mã hóa bản sao |
| 10 | Mobile Release: keystore (không commit Git), Firebase Production, endpoint `https://benxehue.cloud/api`, ẩn tài khoản demo | `HUONG_DAN_TRIEN_KHAI_MOBILE_APP.md` | Lưu bản sao ngoại tuyến của keystore, `APP_KEY`, các secret. Kiểm tra kỹ cấu hình Dio `baseUrl` (`/api` theo tài liệu vs `/api/v1`) để tránh lặp `/api/v1/v1` |

**Đã xác minh trong repo** (dùng để sửa):
- **ĐÃ SỬA (Phase 6 — p6-ops):** 3 call site `Log::channel('single')` hardcode (trước sửa ở `VerifyGateDevice.php` + `GateMonitorController.php`) đã chuyển về default channel → `grep "Log::channel(" kiosk_rental/app` = **0**; `config/logging.php` default `daily` (giữ `LOG_DAILY_DAYS`, mặc định 30 ngày); `.env.example` đặt `LOG_CHANNEL=daily`/`LOG_STACK=daily`/`LOG_DAILY_DAYS=30`. **Lưu ý:** `.env` local (dev) vẫn `LOG_CHANNEL=stack`/`LOG_STACK=single` → production phải đặt `LOG_CHANNEL=daily` (xem [OPERATIONS_24_7.md](OPERATIONS_24_7.md)).
- SSE: `GateMonitorController.php` (`:60-62`, `:119`) đã có `session_write_close()` và `X-Accel-Buffering: no`; chỉ còn thiếu `fastcgi_buffering off` ở Nginx và sizing worker PHP-FPM.
- `trustProxies(at: '*')` ở `bootstrap/app.php:16`: thu hẹp về dải proxy thật (loopback/`cloudflared`/Docker bridge).
- Fallback `TXN_{time}_{rand4}` ở `PaymentWebhookController.php:89-93` phá idempotency khi ngân hàng retry: thiếu `transaction_id` thì trả 422.

## 4b. Đưa `benxehue.cloud` về PC bốt

Hosting hiện chỉ là bản thử nên **không cần di chuyển dữ liệu, không có cửa sổ downtime hay rollback đáng lo**. Shared hosting vẫn không chạy được Smart Gate (không giữ Redis/Queue/SSE, không gọi được relay), nên domain phải trỏ về PC bốt để App, VietQR và Cổng 1 dùng chung một database.

- [x] **Đối chiếu DNS & chuyển NS sang Cloudflare (10/12/2026):** Đã kiểm tra DNS cũ (không có MX/TXT, chỉ có `A 103.77.162.29`), đổi Nameserver tại P.A. Việt Nam sang `cass.ns.cloudflare.com` & `lynn.ns.cloudflare.com`, zone `bb5cc8cef0b850957b25e7a7ae060ef8` đã kích hoạt **`active`** (vẫn giữ `A 103.77.162.29` DNS-only nên web thử cũ không gián đoạn).
- [ ] **Tạo Cloudflare Tunnel & cài `cloudflared` trên PC bốt:** Tạo Tunnel, trỏ Public Hostname `benxehue.cloud` về Nginx nội bộ. Test SSE, upload, đăng nhập app.
- [ ] **Seed sạch trên MySQL PC bốt:** Biểu giá, danh mục, xe thật, admin mạnh; `APP_KEY` mới, không mang từ hosting.
- [ ] **Tắt app trên hosting cũ (`103.77.162.29`):** Để không có hai nơi cùng nhận request; không cần xóa.
- [ ] **Đăng ký webhook VietQR/ngân hàng:** Cập nhật URL chính thức sau khi Tunnel đã ổn định (hỏi ngân hàng có whitelist IP không), rồi chạy 1 giao dịch 10.000đ thật.

Các bước còn lại của mục 4b có thể làm sớm (16–20/12) vì không có ràng buộc dữ liệu và phần DNS/NS đã xong trước.

**Vận hành 24/7 sau khi dựng:** [OPERATIONS_24_7.md](OPERATIONS_24_7.md) — 9 service NSSM (thêm `BXH_Web`), log rotation, snapshot cleanup, offline cache, health check, kịch bản restart sau mất điện (xem thêm mục 9).

## 5. Lịch gợi ý (cần chỉnh theo ngày lắp đặt thật)

| Giai đoạn | Việc | Điều kiện |
|---|---|---|
| 10–15/12 | Việc 1, 2, 3 (+ ISS-04 theo Charter); benchmark xuất log JSON gốc; dựng compose/Nginx | Làm trên máy dev |
| 16–20/12 | Việc 4, 5, 7, 9 trên staging; test tải `simulators/load_test_gate_api.py`; thử rút mạng; thu video đêm/mưa | Mục 4b phần còn lại (tạo Tunnel, seed sạch, tắt hosting cũ; NS Cloudflare đã xong) |
| 21–27/12 | Lắp đặt thực địa (việc 6), chạy song song có nhân viên giám sát | **Phụ thuộc ngày chốt đơn & giao RFID/relay về bốt** |
| 28–31/12 | Đo ≥ 200 lượt, bàn giao, thay số giữ chỗ trong luận văn | |

**[Giả định]** Nếu RFID chưa về trước khoảng 20/12: code chỉ hỗ trợ `camera_only` (xe vào đã đăng ký thì cho qua; cổng ra giữ `PENDING_PAYMENT`, không tự trừ ví). Khi đó không thể nghiệm thu "tự trừ VETC < 1.5s", phải báo trước với Bến xe.

## 6. Nghiệm thu và đo kiểm

- Đạt: **≥ 98%** và **< 1.5s** trên ≥ 200 lượt, có log gốc. Đề xuất thêm: **mở nhầm barie = 0** (chưa có trong Charter, cần chủ dự án xác nhận).
- **Báo cáo riêng ngày / đêm / mưa kèm số mẫu n từng nhóm**, không chỉ tổng. 200 lượt với 98% nghĩa là cho phép tối đa 4 lỗi, khoảng tin cậy còn rộng; nếu nhóm đêm/mưa ít mẫu thì ghi rõ trong luận văn.
- Các số liệu baseline đang ⚠️ CHƯA XÁC MINH (96.4%, 86.0%, 97.6%, `CAM_OUT_01` 9/9, chạy bền 3.5h) chưa có log gốc: đo lại và lưu raw log (câu hỏi 5).
- Pass trước khi cắm cổng: `harness_check.ps1`, `php artisan test` (382), `dart analyze` + `flutter test` (57), `test_alpr.py` (65).
- **Cổng go-live bắt buộc (mới)**: `python scripts/edge_preflight_check.py --gate in` và `--gate out` phải in `KẾT LUẬN: ĐẠT` (exit `0`). Script kiểm 12 mắt xích của chuỗi ingest → barie và chỉ đúng biến `.env` còn thiếu. **Không cắm cổng nếu còn `KHÔNG ĐẠT`** — xem `PITFALL-EDGE-03`.
- **Kiểm tra 3 biến quyết định barie có mở hay không** (thiếu 1 biến là barie đứng im dù mọi test xanh):
  - `GATE_BARRIER_DRIVER=http_relay` (mặc định `cache` chỉ để test, **không gọi HTTP**)
  - `GATE_BARRIER_IN_URL` / `GATE_BARRIER_OUT_URL` = `http://127.0.0.1:8787/barrier`
  - `GATE_BARRIER_RELAY_TOKEN` trùng khớp giữa `kiosk_rental/.env` và env của `http_relay_server.py`
  - Đổi xong phải `php artisan config:clear`.
- **Kiểm tra `reader_code` khớp bảng `gate_readers`**: seed chuẩn là `RFID_IN_01` / `RFID_OUT_01`; `SELECT reader_code FROM gate_readers;` phải khớp `RFID_READER_CODE` của bridge.
- **Đăng ký EPC 20 tem thật** trước khi nghiệm thu: Admin → Quản lý đội xe → gán tem (`assign-tag`). Tem chưa đăng ký sẽ bị `tag_state = unregistered` và **không mở barie**.
- 1 giao dịch VietQR thật (10.000đ) → IPN → ví/hóa đơn → thông báo app.
- Restore backup thành công trên máy sạch.

## 7. Rủi ro mở

- **[Mở]** Cấu hình PC Edge chính thức (Ryzen 5 hay RTX 3050) quyết định FPS và provider ONNX (câu hỏi 2).
- **[Mở]** Barie khi PC sập/mất điện: fail-open hay fail-closed; có nút/khóa cơ không; chống hạ barie khi còn xe (loop/photocell ở tầng phần cứng).
- **[Mở]** Webhook ngân hàng chỉ thử lại giới hạn: cần job đối soát khi bến mất mạng.
- **[Mở]** SSE qua Cloudflare Tunnel có bị ngắt/buffer không: test thực tế. Ở Phương án A, truy cập 4G xem được Gate Monitor và ảnh tĩnh, **không xem được live `:8554`**: thống nhất với Bến xe.
- **[Mở]** Quy tắc miễn phí < 15/30 phút và tài khoản VietQR chính thức chưa chốt (câu hỏi 7).
- **[Mở]** Dữ liệu cá nhân (biển số, ảnh, danh sách xe): chính sách lưu/xóa, đối chiếu Nghị định 13/2023/NĐ-CP.
- All-in-One một máy là điểm lỗi đơn (và đặt trong bốt bảo vệ, dễ bụi/nhiệt/va chạm): cần UPS, backup MySQL ra ngoài site, và bản sao cấu hình/secret để dựng lại máy nhanh.
- **[Mở]** Sau khi chạy thật, App, web và webhook phụ thuộc điện và Internet của bến (trước đây nằm trên hosting ổn định hơn). Giảm rủi ro: UPS, đường 4G dự phòng, trang lỗi tùy biến trên Cloudflare khi Tunnel mất, job đối soát sao kê. Nếu đường truyền bến không đủ tin cậy, đây là tiêu chí để cân nhắc VPS (mục 8) thay vì Tunnel.

## 8. Ngoài phạm vi (ghi cho báo cáo, mục "hướng phát triển")

Phương án B: Cloud VPS + VPN, upload ảnh qua API/Object Storage, chuyển DNS có rollback; điều kiện kích hoạt (≥ 2 bến, gián đoạn Tunnel vượt ngưỡng, có đường Internet dự phòng). Ngoài ra: Edge tự quyết cổng RA, kiến trúc thuần outbound, giám sát tập trung (Uptime Kuma/Sentry/Telegram), runbook cho nhân viên cổng.

---

## 9. Cập nhật Phase 6 — Deploy (22/12/2026)

> Bổ sung sau audit C-16/C-17 và FR-P6-04. **HEAD lúc làm:** root `9aa94ac`, submodule `kiosk_rental@f30e55c` + working tree DIRTY (nhiều agent Phase 6 sửa song song). Môi trường Phase 6 **không có Docker CLI**; không reboot thật; không có RFID/relay thật. Chi tiết + log: `logs/checkpoint/p6/p6-c_*`.

### 9.1 Docker Compose là **DEV-ONLY** — không dùng cho go-live

`docker-compose.yml` (root) chỉ là stack dev tham chiếu (Laravel + MySQL + Redis + Nginx), **KHÔNG dùng cho production**; production tại PC bốt dùng NSSM (mục 9.2). Compose chưa có TLS/Cloudflare Tunnel, chưa hardening, và **chưa từng smoke-test bằng Docker** (môi trường không có `docker` lẫn `nginx`) — chỉ validate YAML + bất biến tĩnh bằng `logs/checkpoint/p6/p6-c_validate_deploy.py` → `logs/checkpoint/p6/p6-c_deploy_validation.log`.

Các lỗi C-16 đã sửa trong compose/Dockerfile/nginx:

| Lỗi C-16 | Cách sửa sau Phase 6 |
|---|---|
| `COPY . .` có thể đóng `.env`, `vendor`, `node_modules` vào image | Thêm `kiosk_rental/.dockerignore`: loại `.env*` (giữ `.env.example`), `vendor/`, `node_modules/`, `storage/logs`, framework cache, `tests/`, `public/snapshots/`, `.git`, docs…; `Dockerfile` tạo lại thư mục storage rỗng + `php artisan package:discover` + `storage:link --relative` |
| DB tạo `kiosk_rental`/`bxh_user` nhưng `.env` dùng `kiosk_rental_system`/`root` | `MYSQL_DATABASE` + `DB_DATABASE` mặc định **`kiosk_rental_system`**; app + mysql dùng chung `${DB_DATABASE:-…}`, `${DB_USERNAME:-bxh_user}`, `${DB_PASSWORD:-…}`, `${DB_ROOT_PASSWORD:-…}`; MySQL/Redis **không publish** ra host. Nếu `.env` local dùng user `root`, export `DB_USERNAME=bxh_user DB_PASSWORD=…` khi chạy compose (MYSQL_USER không được là root) |
| relay `127.0.0.1:8787` trong container trỏ chính nó | `GATE_BARRIER_IN_URL`/`GATE_BARRIER_OUT_URL` = `http://host.docker.internal:8787/barrier` (ghi đè env_file) + `extra_hosts: host.docker.internal:host-gateway` cho app/queue/scheduler. Relay vẫn chạy trên host. Docker Desktop Windows chạm được loopback host; Linux dev cần `RELAY_HTTP_HOST=0.0.0.0` (chỉ mạng dev, có firewall) |
| nginx mount `public:ro` khiến app ghi snapshot không thấy | named volume `snapshots_data` mount **RW** ở `/var/www/html/public/snapshots` cho `app`, `queue`, `scheduler`, `nginx`; `public/uploads` bind RW cho app + nginx; public code còn lại vẫn `:ro`; `storage` dùng chung volume |
| nginx `:80` vs app `:8000` | host `127.0.0.1:8000` → nginx `:80` → php-fpm `app:9000`. Khớp `APP_URL=http://127.0.0.1:8000` và bridge/ALPR gọi `127.0.0.1:8000`. Nginx container vẫn `listen 80` (thêm `try_files $uri =404` cho location PHP) |

Lệnh (CHƯA chạy thật vì không có Docker CLI — chỉ để tái lập trên máy có Docker):

```powershell
cd <repo-root>
docker compose config            # validate chuẩn compose (chưa chạy được ở Phase 6)
docker compose up --build -d
# kiểm tra: http://127.0.0.1:8000  (nginx → php-fpm app:9000)
```

**Giới hạn:** không có `docker`/`nginx` trong môi trường Phase 6 → không có `docker compose config`, không build/up container, không `nginx -t`. Chỉ xác nhận tĩnh: YAML parse được (PyYAML), bất biến khoá/port/volume/relay/env, `.dockerignore` khớp mẫu, cú pháp ngoặc nginx. Phải smoke thật trên máy có Docker trước khi tin compose.

### 9.2 NSSM — thêm `BXH_Web` (9 service)

`scripts/install_edge_services_nssm.ps1` thêm `BXH_Web` = `php artisan serve --host=127.0.0.1 --port=8000 --no-reload` (cwd `kiosk_rental`, `SERVICE_AUTO_START`, log rotate 10 MB, restart delay 5000 ms), đứng **đầu** danh sách để API lên trước khi bridge/ALPR gọi `127.0.0.1:8000`.

`-DryRun` (22/12/2026): exit 0, **9 `[INSTALL]`** (`logs/checkpoint/p6/p6-c_nssm_dryrun.log`):
`BXH_Web`, `BXH_QueueWorker`, `BXH_Scheduler`, `BXH_StreamServer`, `BXH_AlprIn`, `BXH_AlprOut`, `BXH_RfidBridgeIn`, `BXH_RfidBridgeOut`, `BXH_HttpRelay`.

- Kèm sửa: thêm UTF-8 BOM cho script — Windows PowerShell 5.1 (môi trường này) đọc UTF-8 không BOM bị lỗi parse chuỗi tiếng Việt, nên trước đó `-DryRun` không chạy được.
- Giữ an toàn: `RELAY_AUTO_CLOSE_ENABLED=0` mặc định (`-EnableRelayAutoClose` mới bật), `RELAY_ALLOWED_GATE_TYPES=out` (không bật làn VÀO), không đổi cờ/ngưỡng relay.
- **Giới hạn quan trọng:** `php artisan serve` trên Windows là PHP built-in server **đơn tiến trình**; SSE Gate Monitor (`streamLiveData`, tối đa ~50 s/phiên) giữ worker → khi có tab Gate Monitor mở, request gate API có thể bị xếp hàng. `BXH_Web` bảo đảm “reboot → API sống”, nhưng **trước go-live phải đưa Nginx + PHP-FPM (hoặc IIS FastCGI) chịu tải đồng thời**; chưa có bằng chứng chịu tải SSE + gate API đồng thời trên `artisan serve` → chưa thể kết luận 24/7 thực địa.
- Phụ thuộc: API (`BXH_Web` :8000) → relay (`BXH_HttpRelay` :8787) → bridge/ALPR; script start tuần tự theo thứ tự mảng, không đặt Windows service dependency cứng (NSSM restart 5 s bù lại).

### 9.3 Preflight `--gate out` chạy lại (P6-0.4, FR-04.4)

Khởi động tạm `php artisan serve --host=127.0.0.1 --port=8000` + `RELAY_DRY_RUN=1 python scripts/http_relay_server.py` (127.0.0.1:8787, `allowed_gate_types=['out']`), chạy preflight rồi **dừng cả hai** (đã xác nhận port 8000/8787 đóng). Relay dry-run nên không kích xung COM13 thật.

| Lệnh | Exit | Kết quả | Log |
|---|---:|---|---|
| `python scripts/edge_preflight_check.py --gate out --skip-reader --json logs/checkpoint/p6/p6-c_preflight_out_skip_reader.json` | **0** | 14/14 ĐẠT — `KẾT LUẬN: ĐẠT` (HMAC 200, `/health` allowed out, `RFID_OUT_01` khớp `gate_readers`, 3 tem active, vùng tần số region=3/power=20 dBm) | `logs/checkpoint/p6/p6-c_preflight_out_skip_reader.log` |
| `python scripts/edge_preflight_check.py --gate out --json logs/checkpoint/p6/p6-c_preflight_out_live_full.json` | **1** | 14 ĐẠT + **1 KHÔNG ĐẠT**: `Đầu đọc S130L: 192.168.1.191:9090 — timed out` (không có hardware làn OUT) — không che giấu; không chạm reader làn IN | `logs/checkpoint/p6/p6-c_preflight_out_live_full.log` |

**Giới hạn:** chưa có RFID S130L/relay thật (Phase 7) → live không `--skip-reader` **FAIL đúng** do thiếu thiết bị; `--gate out --skip-reader` ĐẠT là chuỗi cấu hình + backend + relay dry-run, chưa phải bằng chứng quẹt thẻ mở barie thật. Chưa chạy `--gate in` (theo thiết kế làn VÀO chưa nối relay, `allowed=out`).

**Vận hành 24/7:** log rotation, snapshot cleanup, offline cache, health check, kịch bản restart sau mất điện — xem [OPERATIONS_24_7.md](OPERATIONS_24_7.md) (p6-ops).
