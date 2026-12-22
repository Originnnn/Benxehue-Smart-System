# P3 — Thiết kế đa làn/đa bến & an toàn phần cứng (design plan)

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Trạng thái:** KẾ HOẠCH THIẾT KẾ — không triển khai mã nguồn/không chạm phần cứng trong đợt này.
**Goal:** Tài liệu hoá lộ trình mở rộng từ 1 cặp làn / 1 bến hiện tại lên 4 làn / 2 bến và bổ sung yêu cầu an toàn (radar chống hạ cần, đèn tín hiệu, nút khẩn, UPS) theo hướng doanh nghiệp, có ADR và tiêu chí sẵn sàng.
**Địa điểm hiện tại:** **Bến xe phía Nam – Bến xe Huế**; đợt này **chưa cần quan tâm bến khác**. Mục tiêu 4 làn/2 bến chỉ là thiết kế tương lai (`TARGET ONLY – NOT IMPLEMENTED`), không nằm trong triển khai hiện tại.
**Architecture:** Không sửa schema thật; chỉ viết thiết kế mục tiêu. Mọi khác biệt so với mã hiện tại phải được đánh dấu `TARGET ONLY – NOT IMPLEMENTED`.
**Spec:** `docs/superpowers/specs/2026-12-19-hardening-program-design.md` (D8)

## Task P3-1 — Kiểm kê giả định một bến/2 làn đang hard-code
- [x] Lập danh sách chính xác bằng grep + đọc code: `ai_service/roi_config.json` (chỉ `CAM_IN_01`, `CAM_OUT_01`), `GateMonitorService::buildHardwareSnapshot()` (`whereIn` 4 mã cố định), seeder thiết bị, view Gate Monitor, báo cáo, `install_edge_services_nssm.ps1`, `.env` endpoints/COM.
- [x] Ghi bảng: vị trí — đang giả định gì — ảnh hưởng khi có bến thứ 2/làn thứ 3–4 — đề xuất.

## Task P3-2 — Thiết kế mô hình địa điểm & làn (chỉ tài liệu)
- [x] Đề xuất bảng `sites` (`id, code, name, address, is_active`) và các cột `site_id` cho `gate_cameras`, `gate_readers` (hoặc `lanes`); xác định `gate_type` vẫn in/out; mã camera/tag unique theo site.
- [x] Xác định ảnh hưởng: `VehicleEvent`, `VehicleEntryExit`, báo cáo doanh thu theo bến, phân quyền admin/staff theo bến; API payload thêm `site_code`; backward compatibility (default site cho dữ liệu cũ).
- [x] Viết sơ đồ ERD mục tiêu + data-flow 2 bến (Archify nếu sẵn sàng; chưa đổi schema).

## Task P3-3 — Thiết kế an toàn barie
- [x] Liệt kê tín hiệu an toàn cần: radar chống hạ cần, loop/photocell, nút dừng khẩn, tín hiệu đèn; mô tả đầu vào/đầu ra, trạng thái `sensor_fault`, `safety_blocked`, `manual_override`.
- [x] Nguyên tắc: chỉ hạ cần khi mọi cảm biến an toàn xác nhận; lỗi cảm biến → không hạ tự động; không dùng camera làm cảm biến an toàn; nút khẩn là hardware interlock.
- [x] Ghi rõ hiện trạng: camera-only auto-close mặc định tắt, chưa có cảm biến → **không đạt** tiêu chí an toàn doanh nghiệp (ghi hạn chế luận văn).

## Task P3-4 — Lộ trình & ADR
- [x] Viết `docs/ADR/...` hoặc một mục ADR trong `ARCHITECTURE.md`: quyết định thiết kế đa bến, lý do, phương án loại, hệ quả; đánh dấu trạng thái Proposed.
- [x] Viết roadmap triển khai: giai đoạn pilot 1 cặp làn → 1 bến đủ 2 làn → nhân bản site; điều kiện go-live: test 1.000 lượt/bến, ngưỡng 98% đọc đúng, lỗi cảm biến; checklist biên bản nghiệm thu.
- [x] Ghi rõ `TARGET ONLY`; không đưa vào bảng kết quả hiện tại như đã đạt.
