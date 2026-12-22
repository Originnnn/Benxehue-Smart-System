# Workspace Redundancy Cleanup — Yêu cầu & Thiết kế

**Ngày:** 2026-12-20  
**Phạm vi:** cây workspace `Kiosk_Rental_System` (artifact, cache, rác dev, file trùng đã xác minh, ignore rules).  
**Điều kiện:** Người dùng yêu cầu dùng `/goal`, tự mô tả yêu cầu và hoàn thành; không chờ phê duyệt từng bước.  
**Căn cứ:** audit cấu trúc read-only ngày 2026-12-19 (4 nhánh: tài liệu/agent, backend, mobile, AI–edge) + đo lại baseline 2026-12-20.

## 1. Vấn đề

Workspace ~14,04 GB nhưng mã nguồn/test chính chỉ vài MB. Dư thừa và rủi ro tập trung ở:
- `mobile_app/build` 3.365,4 MB + `.dart_tool` 505,8 MB + `android/.gradle` 35,8 MB (sinh lại được).
- `docs/demo_videos` 7.578,4 MB / 13 file; `runs` 832,5 MB, trong đó 475 MB trùng hash; `public/snapshots` 405,2 MB runtime.
- Tài liệu nhiều bản: 11 file trùng byte giữa `docs/` và `kiosk_rental/docs/`, 2 ảnh figure trùng hash, bản xuất luận văn cũ hơn nguồn md.
- Rác vận hành: `kiosk_rental/public/hot` trỏ `http://[::1]:5173` nhưng không có listener; `fonts-manifest.dev.json`; 59 file `logs/` untracked do `.gitignore` chỉ chặn `*.log`.
- Rủi ro nền: root có 232 untracked + 84 modified/khác; submodule `kiosk_rental` lệch pin `55adf59` so với HEAD `90fc02e` (ahead 3 commit; 56 modified + 44 untracked) — **không được làm mất trạng thái này**.

## 2. Mục tiêu

- **M1 — Giảm dư thừa an toàn:** giải phóng ≥3,7 GB từ cache/build/rác sinh lại được, không đụng dữ liệu thực địa/bằng chứng/weights.
- **M2 — Loại rủi ro vận hành:** không còn `public/hot` trỏ server chết; `logs/` và `pip-*/` không còn làm bẩn `git status`.
- **M3 — Có thể kiểm chứng và hoàn tác:** baseline, manifest xóa/quarantine, báo cáo trước–sau, test/harness sau dọn.
- **M4 — Phòng tái phát:** ignore rule rõ ràng; backlog các hạng mục cần chủ dự án quyết định (video, runs, docs, refactor) thay vì xóa mù.

## 3. Yêu cầu chức năng & phi chức năng

### R1 — An toàn dữ liệu và khả năng hoàn tác
- R1.1 `logs/cleanup-20261220/before.json` ghi: thời điểm, tổng dung lượng/file, kích thước theo top-level, git status counts, pin/HEAD submodule.
- R1.2 Mọi file **không tái sinh được** bị xóa khỏi vị trí cũ phải được chuyển vào `logs/cleanup-20261220/quarantine/` hoặc ghi `path`, `bytes`, `sha256` trong manifest. Cache/build sinh lại được chỉ cần ghi aggregate + đường dẫn.
- R1.3 **Không xóa**: `datasets/`, `ai_service/weights/`, `runs/` JSON/metrics, video/ảnh bằng chứng, `docs/superpowers`, ADR, báo cáo nghiệm thu, test, source code, `.git`, `vendor/node_modules` (chỉ tái tạo khi cần), `scripts/gate_offline_cache.db`.
- R1.4 Không đổi logic nghiệp vụ, schema, API; không commit/push thay người dùng; không dọn trạng thái git đang dở.

### R2 — Mobile cache/build
- R2.1 Xóa `mobile_app/build`, `mobile_app/.dart_tool`, `mobile_app/android/.gradle` theo đường dẫn tuyệt đối đã xác minh; sau đó `flutter pub get` để khôi phục `package_config.json` tối thiểu.
- R2.2 Sau dọn: không còn `mobile_app/build`; tổng `mobile_app` giảm ≥3,7 GB; `dart analyze` 0 issue; `flutter test` pass. Nếu test tái sinh build/cache thì dọn lại lần cuối và xác nhận lại `dart analyze`.

### R3 — Rác dev và rác vận hành
- R3.1 Xóa `kiosk_rental/public/hot` và `kiosk_rental/public/fonts-manifest.dev.json` sau khi xác nhận không listener 5173 và build manifest tồn tại; ghi lại nội dung file trước khi xóa.
- R3.2 Xóa: 3 thư mục rỗng `pip-*` ở root; `ai_service/tmp55gvw17a`, `ai_service/tmp83jxez2h`; các `__pycache__`/`.pyc` ignore; `docs/~$i_Lieu_Toan_Dien_Kiosk_Rental_System.docx`.
- R3.3 Không xóa `scripts/gate_offline_cache.db` (738 dòng cache vận hành) hay `ai_service/data/offline_queue/*` nếu chưa xác minh là rỗng; không xóa `scratch/` ngoài phạm vi.

### R4 — File trùng đã xác minh
- R4.1 Xóa khỏi `docs/figures/`: `fig_3_5_deployment_roadmap.png` và `fig_3_6_mobile_app_showcase.png` (mỗi file trùng SHA-256 với bản đúng; grep ngoài hồ sơ cleanup = 0 tham chiếu sử dụng; bản đúng `fig_3_6_deployment_roadmap.png` và `fig_3_5_mobile_app_showcase.png` vẫn được luận văn trích). Chuyển bản sao vào quarantine, không xóa vĩnh viễn.
- R4.2 Xóa `scripts/ch341_pilinux.zip` sau khi so khớp từng file với thư mục đã giải nén `scripts/ch341_pilinux/` (10/10 SHA-256 khớp, 0 tham chiếu); giữ nguyên thư mục giải nén.
- R4.3 Không xóa ảnh/đồ thị còn được tham chiếu hoặc chưa xác minh (các ảnh `docs/figures` khác, ERD cũ, logo).

### R5 — Phòng tái phát bằng ignore
- R5.1 Thêm `logs/` và `pip-*/` vào `.gitignore` gốc (không xóa log evidence bên trong).
- R5.2 Kiểm chứng: `git status` không còn liệt kê 59 file logs untracked (logs untracked 59→0; tổng untracked giảm 58 vì thêm báo cáo mới); không file tracked nào bị ignore; diff `.gitignore` chỉ có thêm dòng ignore.

### R6 — Bằng chứng và bàn giao
- R6.1 Chạy tối thiểu: `dart analyze`, `flutter test`, `php artisan test` hoặc `scripts/harness_check.ps1`; ghi rõ exit code/kết quả thật và thời điểm.
- R6.2 Viết `docs/superpowers/reports/2026-12-20-workspace-cleanup-delivery.md`: trước/sau, hành động, kết quả test, danh sách quarantine, file giữ lại, backlog.
- R6.3 Cập nhật checklist plan; liệt kê hạng mục hoãn có ưu tiên: `docs/demo_videos`, `runs` trùng, `public/snapshots` retention, hợp nhất tài liệu, `.agents` generic, refactor mobile, dead code backend, requirements/deploy.

## 4. Ngoài phạm vi đợt này (backlog có chủ đích)

- Di chuyển `docs/demo_videos` (7,58 GB) ra kho ngoài hoặc nén: cần chủ dự án chọn đích lưu; đây là bằng chứng thực địa.
- Xóa/khử trùng `runs` 475 MB: cần manifest tham chiếu snapshot; một số script chỉ tồn tại trong `runs/` phải cứu sang `scripts/ai_experiments/` trước.
- Giảm `public/snapshots` 405 MB: cần đối chiếu DB/retention; mặc định 45 ngày chưa chạm dữ liệu 12–18/12.
- Archive `docs/01–07`, hợp nhất `docs/` ↔ `kiosk_rental/docs/`, re-export luận văn/slide, finalize lại receipt Archify master.
- Refactor trùng lặp code mobile (fake token store, ErrorStateView, `OfflineDraftStore<T>`), dọn dead controller/view/command/seeder backend, thống nhất requirements AI, chọn Docker vs supervisor.

## 5. Tiêu chí chấp nhận (Definition of Done)

- [x] Có spec, plan, baseline và manifest trước khi xóa.
- [x] Giải phóng ≥3,7 GB; workspace còn ≤10,5 GB (không di chuyển video/runs).
- [x] `mobile_app/build` và `public/hot` không còn; `flutter pub get` khôi phục package config.
- [x] 2 figure trùng + `ch341_pilinux.zip` ở quarantine; bản đúng còn nguyên; grep tham chiếu sử dụng = 0 cho tên bị xóa (ngoài hồ sơ cleanup).
- [x] `.gitignore` có `logs/`, `pip-*/`; logs untracked 59→0 (tổng untracked −58 vì +1 báo cáo); tracked files không bị bỏ sót.
- [x] Test/analyze sau dọn PASS; báo cáo trước–sau và backlog hoàn tất.
- [x] Không thay đổi business logic/schema/API; datasets/weights/bằng chứng còn nguyên.
