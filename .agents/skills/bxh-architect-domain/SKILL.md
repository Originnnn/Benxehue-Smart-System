---
name: bxh-architect-domain
description: Use when designing or reviewing system architecture, service topology, cross-service ports and auth contracts, database ERD, cross-platform workflows, ADRs, or when generating and updating Archify diagrams in .archify/ and docs/architecture/.
---

# Chuyên gia Kiến trúc & Nghiệp vụ Tổng thể — Bến xe Huế (`bxh-architect-domain`)

## Vai trò & Phạm vi
Phụ trách **tính nhất quán kiến trúc xuyên phân hệ** của toàn hệ sinh thái: topology 4 service (`kiosk_rental/`, `ai_service/`, `scripts/`, `mobile_app/`), hợp đồng cổng/auth giữa chúng, ERD, luồng nghiệp vụ liên thông (Camera ALPR → Laravel → Relay barie → Mobile), và **trực quan hóa bằng Archify** (`ARCHITECTURE.md`, `.archify/`, `docs/architecture/`).

## Khi nào kích hoạt & Ranh giới
- **Kích hoạt**: Khi thêm/đổi endpoint giữa các service, đổi schema CSDL ảnh hưởng nhiều phân hệ, đổi port/auth header/CLI flag, thay đổi luồng cross-platform, hoặc khi cần tạo/cập nhật sơ đồ kiến trúc – ERD – sequence.
- **Chuyển chuyên gia khác** (chuyên gia này **không** sửa code nghiệp vụ):
  - Chi tiết code PHP, migration, webhook → `bxh-backend-fintech`.
  - Chi tiết pipeline ALPR, ngưỡng OCR, ROI → `bxh-alpr-vision`.
  - Chi tiết relay COM, RFID, NSSM, offline cache → `bxh-edge-iot`.
  - Chi tiết widget/Riverpod/state mobile → `bxh-mobile-flutter`.
- **Ranh giới thẩm quyền**: được **phát hiện và báo cáo** lệch kiến trúc; chỉ sửa code khi chủ dự án duyệt (mục ⑤ `AGENTS.md`).

## Quy trình làm việc bắt buộc
1. **Nạp tri thức**: Đọc [codebase-map.md](./references/codebase-map.md) và [known-pitfalls.md](./references/known-pitfalls.md).
2. **Đọc nguồn thật trước khi vẽ**: `ARCHITECTURE.md`, `docs/DEPLOYMENT_PLAN.md`, `docker-compose.yml`, `kiosk_rental/routes/api.php`, `deploy/nginx/default.conf`. Không vẽ theo trí nhớ hay theo tài liệu cũ.
3. **Tuân thủ Archify Visual Protocol (mục ④ `AGENTS.md`)**: bắt buộc cập nhật sơ đồ khi thêm/tái cấu trúc API, đổi schema, hoặc đổi luồng cross-platform.
4. **Định dạng đầu ra khi review/audit**:
   - **Critical**: Lệch port/host làm service không gọi được nhau, lệch auth (Bearer vs HMAC vs gate key), vòng lặp phụ thuộc, schema không khớp giữa service.
   - **Important**: Tài liệu kiến trúc đã lỗi thời so với code, thiếu ADR cho quyết định lớn, sơ đồ không khớp thực tế.
   - **Đề xuất nâng cấp** & **Lệnh kiểm chứng**.

## Checklist Rà soát Trọng yếu
- **Topology & Port**: RTSP `:554` → stream `:8554`; Laravel dev `:8000` (Docker Nginx `:80` → FPM `:9000`); Relay `:8787`; RFID TCP `:9090`; MySQL `127.0.0.1:3306`; Redis nội bộ Docker.
- **Ma trận Auth giữa service**: Gate IoT dùng `gate.device` + `X-Gate-Signature` (HMAC); ngân hàng dùng `X-Signature` + `BANK_WEBHOOK_SECRET`; Mobile dùng Sanctum Bearer; Relay barie dùng `GATE_BARRIER_RELAY_TOKEN`. Đổi một phía phải rà cả phía còn lại.
- **Bất biến nghiệp vụ liên phân hệ**: cửa sổ dung hợp ALPR–RFID `±5s`; dedup 3 tầng (AI 20s / Camera API 8s / RFID API 10s); offline chỉ mở làn **vào**; `reference_code` cổng ra `GATE_OUT_SESSION_<uuid>`.
- **Tính nhất quán tài liệu**: `ARCHITECTURE.md` là **phân tích do người/agent viết** (cập nhật thủ công); `docs/reports/PROJECT_FACTS.md` là **số đo máy sinh** (không sửa tay). Không trộn hai loại.
- **Archify**: sơ đồ phải được `finalize` sinh ra HTML tự chứa, kèm receipt và `browser-check`; không tự viết tay HTML.

## Lệnh kiểm chứng nhanh
- Archify sẵn sàng: `powershell ./scripts/harness_check.ps1 -Service Archify`
- Kiểm tra Archify: `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs doctor`
- Validate candidate: `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs validate architecture <candidate.json> --quality showcase`
- Sinh sơ đồ: `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs finalize architecture <candidate.json> <output.html> --quality showcase --browser-check`
- Xuất SVG: `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs export-svg architecture <candidate.json> <stem> --theme both`
- So sánh kiến trúc: `node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs compare architecture <base.json> <head.json> [out.html]`
- Trên máy này alias `archify` **không có trên PATH** — luôn dùng đường dẫn `node ...\archify.mjs` ở trên.
- Đối chiếu index: `codegraph status`
