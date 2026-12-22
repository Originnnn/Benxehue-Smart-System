# Workspace Redundancy Cleanup — Plan

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


**Mục tiêu:** thực thi đợt dọn dư thừa an toàn theo `docs/superpowers/specs/2026-12-20-workspace-redundancy-cleanup-design.md`; không đổi logic nghiệp vụ.

**Kiến trúc:** baseline/manifest → dọn cache sinh lại được → quarantine file trùng nhỏ → ignore rule → verification → báo cáo. Mọi thao tác xóa dùng đường dẫn tuyệt đối đã xác minh.

**Stack:** PowerShell 7/Python 3.14 cho inventory; Flutter/Dart; Laravel/PHPUnit; harness dự án.

## Task 1 — Baseline, manifest, phạm vi
- [x] Tạo `logs/cleanup-20261220/` (sẽ ignore) và `before.json`: tổng bytes/file, top-level, git status, submodule HEAD/pin.
- [x] Lưu `quarantine-manifest.json` (path, bytes, sha256, lý do, thời điểm) trước mọi thao tác xóa file không tái sinh.

## Task 2 — Dọn cache/build mobile
- [x] `flutter clean` trong `mobile_app`; `flutter pub get`; xác nhận `package_config.json` tồn tại.
- [x] Xóa `mobile_app/android/.gradle`; ghi nhận dung lượng trước/sau.

## Task 3 — Dọn rác dev + quarantine file trùng
- [x] Xác nhận 0 listener 5173 + manifest build tồn tại; quarantine `public/hot`, `public/fonts-manifest.dev.json` rồi xóa khỏi vị trí cũ.
- [x] Dọn `pip-*` rỗng, `ai_service/tmp*`, `__pycache__`/`.pyc`, lock file Word.
- [x] So khớp zip CH341 với thư mục giải nén; quarantine 2 figure trùng + zip; xác nhận file đúng còn.

## Task 4 — Ignore rule
- [x] Thêm `logs/`, `pip-*/` vào `.gitignore`; kiểm tra untracked logs biến mất, không tracked file bị ignore.

## Task 5 — Verification, báo cáo, đóng goal
- [x] Chạy `dart analyze`, `flutter test`, backend tests/harness; ghi output thật, exit code.
- [x] Nếu test tái sinh build/cache: dọn lại lần cuối; xác nhận `dart analyze` sau cùng.
- [x] Viết báo cáo `docs/superpowers/reports/2026-12-20-workspace-cleanup-delivery.md`; tick checklist; cập nhật goal complete.
