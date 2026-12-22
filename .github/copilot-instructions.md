# GitHub Copilot — Quy chuẩn Dự án Kiosk Rental System

Toàn bộ quy chuẩn làm việc, nguyên tắc cốt lõi, quy trình tự kiểm thử (Test-Drive) và
loại bỏ thủ tục thừa đã được ban hành tại [`AGENTS.md`](../AGENTS.md).
**Bắt buộc đọc và tuân thủ 100%** trước khi thay đổi bất kỳ mã nguồn nào.

## 🔎 CodeGraph First (Bắt buộc)

Index CodeGraph đã dựng sẵn tại `.codegraph/` (local, không commit). **Trước khi `Read`/`Grep`
để tìm hiểu code, gọi CodeGraph một lần** — một call trả về source kèm số dòng + call path +
blast radius, thay cho hàng chục lượt đọc file.

- **MCP tool**: `codegraph_explore` — luôn truyền `projectPath` là đường dẫn tuyệt đối của workspace.
- **CLI (khi không có MCP)**:
  `codegraph explore "<query>" --path "C:\Users\vohun\OneDrive\Máy tính\BenxeHue\Kiosk_Rental_System"`
- **Chỉ đọc file trực tiếp** cho: `AGENTS.md`, `docs/`, `PROJECT_*.md`, `ARCHITECTURE.md`,
  file cấu hình (`.env`, `docker-compose.yml`, `*.json`), và file bị banner cảnh báo stale.
- **Không thay thế kiểm thử**: vẫn phải chạy `php artisan test` / `flutter analyze` / `python -m unittest`.
- Nếu tool báo chưa có `.codegraph/`: dừng gọi CodeGraph trong phiên đó, quay về `Read`/`Grep`;
  chỉ gợi ý người dùng chạy `codegraph init`, **không tự chạy**.

## Lệnh kiểm chứng nhanh

| Phạm vi | Lệnh |
| :--- | :--- |
| Toàn hệ thống | `powershell ./scripts/harness_check.ps1` |
| Backend | `php artisan test` (trong `kiosk_rental/`) |
| Mobile | `flutter analyze` + `flutter test` (trong `mobile_app/`) |
| AI Service | `python -m unittest test_alpr.py` (trong `ai_service/`) |
| Edge IoT | `powershell ./scripts/harness_check.ps1 -Service Edge` |
| Governance (quy định/quy trình) | `powershell ./scripts/verify_governance.ps1` |
