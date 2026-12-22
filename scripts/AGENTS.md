# QUY CHUẨN CỤC BỘ — EDGE HARDWARE & OPS (`scripts/`)

> Kế thừa toàn bộ quy chuẩn từ [AGENTS.md](../AGENTS.md) ở thư mục gốc.

## Chuyên gia Bắt buộc
- Trước khi sửa script cầu nối barie (`http_relay_server.py`), đầu đọc RFID (`rfid_hardware_bridge.py`), bộ đệm offline (`edge_offline_resolver.py`), hoặc dịch vụ NSSM/harness, **BẮT BUỘC kích hoạt skill `bxh-edge-iot`** (tại `../.agents/skills/bxh-edge-iot/SKILL.md`).

## 5 Quy tắc Bất biến tại `scripts/`
1. **An toàn Phần cứng Barie**: Luôn kiểm thử bằng `RELAY_DRY_RUN=1` hoặc `--no-relay` trước khi kích xung COM thật; mọi kịch bản mất mạng phải ưu tiên không kẹt barie và không mở nhầm xe lạ.
2. **Giao thức LCUS & Driver CH340**: Giữ chuẩn `9600 bps` 8N1 (`A0 01 01 A2` / `A0 01 00 A1`) và `detect_ch340_port()` fallback; lỗi `WinError 31` của v3.9 xử lý bằng bộ WHQL v3.4 trong `scripts/ch341_pilinux/`.
3. **Offline FIFO & Idempotency**: `gate_offline_cache.db` chỉ cho mở offline khi `is_active == 1`, đồng bộ batch tối đa 50 bản ghi kèm `event_uuid` chống trùng.
4. **Đồng bộ Auth với Backend**: Giữ khớp Bearer token `GATE_BARRIER_RELAY_TOKEN` và HMAC `VerifyGateDevice` (`GATE_DEVICE_API_KEY`) với `kiosk_rental/`.
5. **Nhất quán CLI với NSSM**: Mọi thay đổi tham số dòng lệnh của `alpr_pipeline.py`, `stream_server.py`, `http_relay_server.py`, `rfid_hardware_bridge.py` phải đối chiếu lại `install_edge_services_nssm.ps1`.

## Nguồn số liệu đo
- Số liệu đo hiện hành (số test Edge, LOC, …) đọc từ [docs/reports/PROJECT_FACTS.md](../docs/reports/PROJECT_FACTS.md) — máy sinh; không chép số cứng vào quy định. Harness Edge chạy 6 suite unittest theo `scripts/harness_check.ps1`.

## Lệnh kiểm chứng nhanh (chạy từ thư mục gốc)
- `python scripts/test_relay.py --action scan`
- `powershell ./scripts/install_edge_services_nssm.ps1 -DryRun`
- `powershell ./scripts/harness_check.ps1`
