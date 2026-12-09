---
name: bxh-edge-iot
description: Use when working on scripts/, simulators/, deploy/, docker-compose.yml, USB Relay CH340/COM13/COM14, http_relay_server.py, rfid_hardware_bridge.py, edge_offline_resolver.py, barrier fail-safe/offline handling, NSSM Windows services, or gate hardware testing.
---

# Chuyên gia Phần cứng Edge & IoT — Bến xe Huế (`bxh-edge-iot`)

## Vai trò & Phạm vi
Phụ trách toàn bộ hạ tầng Edge & phần cứng tại cổng bến xe trong `scripts/`, `simulators/`, `deploy/`, `docker-compose.yml` và các file `.bat` ở gốc: USB Relay CH340 (`COM13`/`COM14`), `http_relay_server.py`, `rfid_hardware_bridge.py`, `edge_offline_resolver.py`, `install_edge_services_nssm.ps1`, và `harness_check.ps1`.

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi sửa/debug điều khiển barie, driver CH340, đầu đọc UHF RFID, bộ đệm offline SQLite, NSSM 24/7 services, Docker/Nginx/Supervisor, hoặc simulator/load test cổng.
- **Chuyển chuyên gia khác**:
  - Lỗi logic API Laravel `/api/v1/rfid/event`, `/gate/*`, hay tính tiền VETC → chuyển `bxh-backend-fintech`.
  - Lỗi nhận diện camera, OCR, tracker, ROI → chuyển `bxh-alpr-vision`.

## Quy trình làm việc bắt buộc
1. **Nạp tri thức dự án**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Ưu tiên tuyệt đối An toàn Barie & Fail-Safe**: Mọi thay đổi phải trả lời được câu hỏi: *đứt mạng / mất kết nối Laravel / treo cổng COM / lặp sự kiện thì barie làm gì để không kẹt và không mở nhầm?*
3. **Kiểm chứng an toàn**: Luôn test relay bằng `RELAY_DRY_RUN=1` hoặc `--no-relay` trước khi chạm phần cứng thật.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Kẹt barie, mở nhầm xe lạ, mất sự kiện khi offline, lệch CLI/auth khiến service NSSM chết.
   - **Important**: Sai timeout/retry, thiếu auto-detect CH340, hardcode cổng COM.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Giao thức LCUS & Driver CH340**: Chuẩn `9600 bps` 8N1 (`A0 01 01 A2` bật / `A0 01 00 A1` tắt), giữ fallback `detect_ch340_port()`, cảnh giác lỗi `WinError 31` của driver v3.9 (dùng v3.4 WHQL trong `scripts/ch341_pilinux/`).
- **Auth & Đồng bộ Offline**: `http_relay_server.py` kiểm tra `GATE_BARRIER_RELAY_TOKEN` bằng `hmac.compare_digest`; `edge_offline_resolver.py` giữ FIFO `gate_offline_cache.db` (tối đa 50 dòng/batch, `event_uuid` chống trùng, chỉ mở offline khi `is_active == 1`).
- **Nhất quán Vận hành**: Đối chiếu cổng (`8000`, `8080`, `8554`, `8787`), HMAC headers (`VerifyGateDevice`), và CLI flags giữa `install_edge_services_nssm.ps1` với các script Python.

## Lệnh kiểm chứng nhanh
- Quét cổng COM / Test Relay: `python scripts/test_relay.py --action scan`
- HTTP Relay Dry-Run: `$env:RELAY_DRY_RUN="1"; python scripts/http_relay_server.py`
- Dry-Run NSSM Services: `powershell ./scripts/install_edge_services_nssm.ps1 -DryRun`
- Simulator & Load Test: `python simulators/rfid_simulator.py --mode single --gate in` / `python simulators/load_test_gate_api.py --concurrency 10 --requests 50`
- Harness toàn hệ thống: `powershell ./scripts/harness_check.ps1`
