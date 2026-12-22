# Kế hoạch dự án — mục lục và quy ước

> Cập nhật: 2026-12-22 · Chỉ có **1 kế hoạch đang hiệu lực**. Các kế hoạch đã hoàn tất hoặc đã bị thay thế được chuyển vào [`archive/`](./archive/) để giữ lịch sử, không dùng để theo dõi tiến độ hay trích trạng thái hiện tại.

## 1. Kế hoạch đang hiệu lực

| Kế hoạch | Ngày | Phạm vi | Nguồn phát hiện |
|---|---|---|---|
| [2026-12-22-remediation-master-plan.md](./2026-12-22-remediation-master-plan.md) | 2026-12-22 | Khắc phục 23 nhóm Critical + Important từ audit; 8 phase, gate G0–G7 | [Audit checkpoint 2026-12-22](../reports/2026-12-22-full-project-audit-checkpoint.md) |

**Bắt đầu từ đây.** Mỗi checkbox chỉ được tick khi có code/test/evidence theo quy tắc ở đầu kế hoạch. Không mở kế hoạch song song cho cùng phạm vi — nếu cần kế hoạch mới, phải ghi rõ nó thay thế kế hoạch nào.

## 2. Lưu trữ (đã hoàn tất / đã bị thay thế)

Các file trong [`archive/`](./archive/) là bằng chứng lịch sử, **không phải trạng thái hiện tại**. Đọc [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md) trước khi trích bất kỳ số liệu nào từ chúng.

| Ngày | Kế hoạch | Kết quả / báo cáo |
|---|---|---|
| 2026-12-18 | [VETC Wallet Top-up Hardening](./archive/2026-12-18-vetc-wallet-topup-hardening.md) | Đã triển khai; spec [2026-12-18](../specs/2026-12-18-vetc-wallet-topup-hardening-design.md). Lưu ý audit 22/12: còn lỗi topup `review` (C-03) — người kế nhiệm xử lý. |
| 2026-12-18 | [Admin User Provisioning → Mobile Login](./archive/2026-12-18-admin-user-provisioning.md) | Không có delivery riêng; checkbox chưa từng được cập nhật → chỉ là bản nháp lịch sử. Xem audit 22/12 (RBAC-I1/I2) cho các khoảng hở còn lại. |
| 2026-12-19 | [Master roadmap hardening](./archive/2026-12-19-master-roadmap.md) | Hoàn tất trong phạm vi hardening 19/12. **Không phải verdict go-live**: audit 22/12 kết luận GO-LIVE ĐỎ. |
| 2026-12-19 | [P0 — Chốt luồng phí & trạng thái cổng](./archive/2026-12-19-p0-fee-state-consistency.md) | Đã triển khai; [delivery 19/12](../reports/2026-12-19-hardening-delivery.md) |
| 2026-12-19 | [P1 — Gia cố offline & đối soát thanh toán](./archive/2026-12-19-p1-offline-payment-resilience.md) | Đã triển khai; [delivery 19/12](../reports/2026-12-19-hardening-delivery.md) |
| 2026-12-19 | [P2 — Hợp đồng vận tải định kỳ & công nợ](./archive/2026-12-19-p2-transport-contract-billing.md) | API-only, chưa thực địa; [spec](../specs/2026-12-19-p2-transport-contract-billing-design.md) |
| 2026-12-19 | [P3 — Thiết kế đa làn/đa bến & an toàn phần cứng](./archive/2026-12-19-p3-multisite-safety-design.md) | **TARGET ONLY — NOT IMPLEMENTED**; [ADR](../../ADR/ADR-2026-12-19-multisite-safety.md) |
| 2026-12-19 | [Báo cáo — chốt baseline & luận văn](./archive/2026-12-19-report-hardening.md) | Đã xong phần code/docs; **1 việc chủ dự án còn mở** (in ấn/ẩn file/PDF/demo trực tiếp) → đã chuyển thành `P7-0.6` của kế hoạch đang hiệu lực. |
| 2026-12-19 | [Service fee tariff](./archive/2026-12-19-service-fee-tariff.md) | Đã triển khai; spec [biểu giá](../specs/2026-12-19-gia-dich-vu-xe-ra-vao-ben.md) |
| 2026-12-20 | [Workspace redundancy cleanup](./archive/2026-12-20-workspace-redundancy-cleanup.md) | Đã xong; [delivery 20/12](../reports/2026-12-20-workspace-cleanup-delivery.md) |
| 2026-12-22 | [Public parking availability](./archive/2026-12-22-public-parking-availability.md) | Đã triển khai; [delivery 22/12](../reports/2026-12-22-public-parking-availability-delivery.md) |

### Ghi chú đọc archive

- Banner đầu mỗi file archive xác nhận trạng thái lưu trữ; nội dung bên dưới là bản gốc (có thể còn số liệu lịch sử như 609/148/119.692 LOC — **không dùng làm số hiện hành**).
- `2026-12-19-master-roadmap.md` kết luận “ĐÃ HOÀN THÀNH” chỉ trong phạm vi chương trình hardening 19/12; nó không thay thế [audit 22/12](../reports/2026-12-22-full-project-audit-checkpoint.md) vốn kết luận chưa đủ go-live.
- `2026-12-18-admin-user-provisioning.md` là bản nháp chưa từng được tick checkbox; không dùng nó để khẳng định hạng mục đã đạt — kiểm chứng bằng test/audit 22/12.

## 3. Quy ước vận hành

1. Kế hoạch mới đặt tên `YYYY-MM-DD-mo-ta-ngan.md` trong thư mục này, kèm **Goal / phạm vi / acceptance gate / evidence**.
2. Khi xong: cập nhật delivery report liên quan, tick đủ checkbox, chuyển file vào `archive/`, thêm một dòng vào bảng lưu trữ trên.
3. Kế hoạch bị thay thế bởi kế hoạch mới phải ghi “SUPERSEDED bởi …” và cũng vào archive.
4. Không chép số liệu đo tay vào plan; dẫn chiếu `docs/reports/PROJECT_FACTS.md` (theo mục ⑦ AGENTS.md).
5. Chỉ tick khi có bằng chứng; plan chủ đích không tick là **NO-GO** — xem gate tương ứng.
