# Giới hạn Single-site — Phase 1 (P1-0.8 / FR-P1-08.4)

> **Ngày:** 2026-12-22 · **Trạng thái:** hiện trạng có chủ đích — Phase 1 **KHÔNG hỗ trợ đa bến**.
> Thiết kế đa bến (`sites`, `site_id`, `lanes`) chỉ là tài liệu Phase 3 (design-only): [p3-multisite-target-design.md](p3-multisite-target-design.md).

## Hiện trạng

- CSDL **không có** bảng `sites` hay cột `site_id` trên bảng nghiệp vụ. Toàn bộ dữ liệu (kiosk, hợp đồng, hóa đơn, vi phạm, ví, phiên cổng…) thuộc **một bến duy nhất**.
- Không có phân quyền theo bến: `admin`/`staff` có phạm vi toàn hệ thống. Phase 1 không hứa hẹn cô lập dữ liệu giữa nhiều bến.

## Guard đã cài (fail-closed)

- Middleware `App\Http\Middleware\EnsureSingleSite`, alias `single.site`, append vào global middleware stack (`bootstrap/app.php`) — áp dụng mọi request web + API.
- Site mặc định: `config('gate.default_site_code', 'BXH-HUE-01')`.
- Kiểm tra `X-Site-Code` header **và** tham số/body `site_code`.

| Request | Kết quả |
|---|---|
| Không khai báo site | Giữ nguyên hành vi |
| Đúng site mặc định | Cho qua |
| Site khác | `403` JSON `{success:false, code:"SITE_SCOPE_UNSUPPORTED", site_code, supported_site_code}` |
| Header và input mâu thuẫn (một cái khác) | `403 SITE_SCOPE_UNSUPPORTED` |

## Hệ quả & việc còn lại (Phase 3)

- Bất kỳ nhu cầu đa bến thật phải làm ở Phase 3: thêm `sites`/`site_id` xuyên suốt, RBAC theo site, lọc dữ liệu theo site; không thể chỉ dựa vào guard này.
- Test: `tests/Feature/Security/RbacCapabilitySiteTest.php` (cross-site 403, đúng site OK, không khai báo OK).
