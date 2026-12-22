# Workspace Redundancy Cleanup — Delivery

**Ngày:** 2026-12-20  
**Goal:** `goal-87600433-bd37-447c-bee0-1ea93f47df45`  
**Spec:** [`2026-12-20-workspace-redundancy-cleanup-design.md`](../specs/2026-12-20-workspace-redundancy-cleanup-design.md)  
**Plan:** [`2026-12-20-workspace-redundancy-cleanup.md`](../plans/archive/2026-12-20-workspace-redundancy-cleanup.md)  
**Phạm vi:** đợt 1 — dọn artifact sinh lại được, rác dev, file trùng đã xác minh, ignore rule; **không đổi logic nghiệp vụ/schema/API và không commit thay người dùng**.

## 1. Kết quả định lượng

| Chỉ số | Trước | Sau | Thay đổi |
| :--- | ---: | ---: | ---: |
| Tổng workspace | 14.721.014.513 B (13,71 GiB) | 10.632.436.937 B (9,90 GiB) | **−4.088.577.576 B = −3,81 GiB (−4,09 GB thập phân; −27,77%)** |
| Số file | 36.465 | 22.325 | −14.140 file |
| `mobile_app/` | 4.098.934.666 B (3.909,0 MiB) | 12.900.331 B (12,3 MiB) | −3.896,7 MiB |
| `mobile_app/build` | 3.528.914.857 B / 13.902 file | không tồn tại | −3.365,4 MiB |
| `mobile_app/.dart_tool` | 530.406.299 B / 162 file | 10,28 MiB / 15 file | còn package/config tối thiểu sau `flutter pub get` |
| `android/.gradle` | 37.494.903 B / 18 file | không tồn tại | −35,8 MiB |
| `docs/` | 8.033.946.709 B | 8.032.397.475 B | −1,5 MiB (2 ảnh trùng + lock file, đã tính spec/plan/report mới) |
| `datasets/` | 723.192.741 B / 2.029 file | 723.192.741 B / 2.029 file | **không đổi** |
| `runs/` | 872.989.773 B / 2.495 file | 872.987.527 B / 2.494 file | −2,2 KB (chỉ bỏ 1 pyc) |
| `logs/` | 18.852.180 B / 157 file | 20.631.217 B / 172 file | +1,7 MiB (quarantine + manifest + log; đã ignore) |
| `git status --porcelain -uall` | 318 dòng: 234 untracked + 84 khác | 264 dòng: 176 untracked + 88 khác | logs untracked −59; tổng untracked −58 (thêm 1 báo cáo); +4 thay đổi cleanup có chủ đích |

Ghi chú đơn vị: GiB = 1024³, GB = 10⁹; Windows Explorer thường hiển thị GiB. Trước/sau nằm trong [`before.json`](../../../logs/cleanup-20261220/before.json) và [`after.json`](../../../logs/cleanup-20261220/after.json).

## 2. Đã thực hiện

### 2.1. Dọn build/cache mobile (phần lớn dung lượng thu hồi)
- Chạy `flutter clean` trong `mobile_app`: xóa `build/`, `.dart_tool/`, `.flutter-plugins-dependencies`, ephemeral; `FLUTTER_CLEAN_EXIT=0`.
- Xóa `mobile_app/android/.gradle` (37.494.903 B) và thư mục rỗng `android/.kotlin`; xác nhận đường dẫn tuyệt đối trước khi xóa.
- `flutter pub get` khôi phục `package_config.json`; sau đó `dart analyze` PASS (exit 0, “No issues found!”).
- Chạy full harness hậu dọn: PASS 5/5; `flutter test` tái sinh `build/` 100,5 MiB. Đã dọn lại `build/` lần cuối (105.428.555 B / 16 file), giữ `.dart_tool` tối thiểu 10,28 MiB và chạy lại `dart analyze` PASS.
- Kết quả cuối: `mobile_app/build` **không tồn tại**; `mobile_app` còn 209 file / 12,3 MiB.

### 2.2. Rác dev, temp và bytecode
- Chuyển vào quarantine: `kiosk_rental/public/hot` (17 B, trỏ `http://[::1]:5173`, không có listener 5173), `kiosk_rental/public/fonts-manifest.dev.json` (8.539 B). `public/build/manifest.json` vẫn tồn tại; harness backend/mobile PASS sau khi xóa ⇒ không còn phụ thuộc Vite dev server chết.
- Xóa `docs/~$i_Lieu_Toan_Dien_Kiosk_Rental_System.docx` (162 B, lock file Word).
- Xóa toàn bộ `__pycache__` / `.pyc` (đã xác nhận 0 còn lại sau bước cuối), 3 thư mục rỗng `pip-*`, `ai_service/tmp55gvw17a`, `ai_service/tmp83jxez2h` (2 SQLite test cũ được giữ trong quarantine).
- Không đụng `scripts/gate_offline_cache.db`, `ai_service/data/offline_queue/*`, `datasets/`, `ai_service/weights/`, `docs/demo_videos/`.

### 2.3. Quarantine 8 file / 1.761.354 B (có thể hoàn tác)
Manifest: [`quarantine-manifest.json`](../../../logs/cleanup-20261220/quarantine-manifest.json) — 8 mục `quarantined` có `path`, `bytes`, `sha256`, `sha256_after_move`, `verified=true`, lý do; kèm 2 bản ghi `removed_empty_dir`. Bản gốc nằm dưới `logs/cleanup-20261220/quarantine/`.

| File/đường dẫn bị loại khỏi vị trí cũ | Bytes | Lý do |
| :--- | ---: | :--- |
| `docs/figures/fig_3_5_deployment_roadmap.png` | 409.929 | Trùng SHA-256 với `fig_3_6_deployment_roadmap.png`; 0 tham chiếu; bản đúng vẫn còn. |
| `docs/figures/fig_3_6_mobile_app_showcase.png` | 1.148.549 | Trùng SHA-256 với `fig_3_5_mobile_app_showcase.png`; 0 tham chiếu; bản đúng vẫn còn. |
| `scripts/ch341_pilinux.zip` | 145.006 | Trùng 10/10 file SHA-256 với thư mục giải nén `scripts/ch341_pilinux/`; 0 tham chiếu; thư mục vẫn còn. |
| `kiosk_rental/public/hot` | 17 | Rác Vite dev trỏ cổng 5173 không listener. |
| `kiosk_rental/public/fonts-manifest.dev.json` | 8.539 | Manifest dev đi kèm `hot`. |
| `docs/~$i_Lieu_Toan_Dien_Kiosk_Rental_System.docx` | 162 | Lock file Word. |
| `ai_service/tmp55gvw17a/rfid_offline.db` | 24.576 | SQLite test tạm. |
| `ai_service/tmp83jxez2h/rfid_offline.db` | 24.576 | SQLite test tạm. |

Kiểm chứng: 2 ảnh bị xóa cùng hash với 2 ảnh giữ lại; zip khớp 10/10 file; grep ngoài hồ sơ cleanup = **0** tham chiếu cho 3 tên bị xóa; bản đúng `fig_3_5_mobile_app_showcase.png` và `fig_3_6_deployment_roadmap.png` còn nguyên (2 tham chiếu luận văn mỗi ảnh).

### 2.4. Ignore rule phòng tái phát
Thêm vào [`.gitignore`](../../../.gitignore) (chỉ thêm, không xóa dòng cũ):
```gitignore
# Local verification logs & evidence snapshots: keep on disk, never commit
/logs/
# Failed/aborted pip build temp dirs at repo root
/pip-*/
```
Kiểm chứng: `logs` untracked từ **59 → 0**; `git ls-files -i -c --exclude-standard` = **0** (không tracked file nào bị ignore nhầm); `git diff --check -- .gitignore` = 0; untracked tổng **234 → 176** (giảm 58 vì thêm báo cáo mới; riêng logs giảm 59).

## 3. Bằng chứng kiểm chứng

- **Unified harness hậu dọn:** chạy 10:32:28–10:36:19 (20/12/2026), exit code **0**; log [`harness-after.log`](../../../logs/cleanup-20261220/harness-after.log), [`harness-after.exit`](../../../logs/cleanup-20261220/harness-after.exit).
  - Backend: **PASS** — Laravel Framework 13.20.0, `php artisan test`.
  - Mobile Analyze: **PASS** — `dart analyze` no issues.
  - Mobile Tests: **PASS** — `flutter test`.
  - AI Service: **PASS** — `python -m unittest test_alpr.py`.
  - Edge RFID: **PASS** — RFID driver/transport/acceptance tests.
  - Summary: `[RESULT] HARNESS PASSED - All checked components are healthy!`
- **Dart analyze sau lần dọn cuối:** 10:38:39, exit code **0**, “Analyzing mobile_app… No issues found!” — log [`verify-final.txt`](../../../logs/cleanup-20261220/verify-final.txt).
- **Trạng thái cuối:** `mobile_app/build` absent; `public/hot` absent; 0 `__pycache__`; 0 `.pyc`; `datasets` và `runs` không giảm dữ liệu (runs chỉ mất 1 pyc); submodule vẫn đúng HEAD `90fc02e` / gitlink `55adf59` (100 dòng trạng thái như trước, không bị dọn nhầm).
- Không tạo commit/push; các thay đổi cleanup nằm trong working tree: sửa `.gitignore`, xóa 2 ảnh trùng + zip (đã quarantine), thêm spec/plan/report. Các thay đổi đang dở khác của người dùng không bị đụng.

## 4. Hoàn tác
- File bị quarantine: dùng `logs/cleanup-20261220/quarantine-manifest.json` để chuyển lại từ `quarantine/<path>` về `<path>` (8 file, hash đã lưu).
- Cache mobile: `flutter pub get`; build lại khi cần; không mất source.
- `.gitignore`: bỏ 4 dòng vừa thêm nếu muốn theo dõi `logs/` như trước.

## 5. Backlog — chưa làm trong đợt này (có chủ đích)
| Ưu tiên | Hạng mục | Lý do hoãn |
| :---: | :--- | :--- |
| P1 | Chuyển `docs/demo_videos` 7.580,4 MiB ra kho ngoài + manifest | Bằng chứng thực địa; cần chủ dự án chọn đích lưu/OneDrive policy. |
| P1 | `runs` trùng 475 MiB / 353 nhóm hash | Cần manifest tham chiếu snapshot; 14 script chỉ tồn tại trong `runs/` phải chuyển sang `scripts/ai_experiments/` trước. |
| P2 | `kiosk_rental/public/snapshots` 405,2 MiB / 1.583 ảnh | Cần đối chiếu DB/retention; mặc định 45 ngày chưa chạm dữ liệu 12–18/12. |
| P2 | Hợp nhất `docs/` ↔ `kiosk_rental/docs/` (11 file trùng), archive `docs/01–07`, re-export luận văn/slide cũ, finalize lại receipt Archify master | Cần quyết định nguồn chuẩn; tránh sửa nội dung luận văn trong đợt dọn artifact. |
| P2 | `.agents` generic vendor 96,8% (4,8 MB) | Cần chốt cài global/version pin + rà license. |
| P2 | Refactor code mobile: 7 fake TokenStore, ErrorStateView, `OfflineDraftStore<T>`; dead controller/view/command/seeder backend; requirements AI; supervisor vs Docker | Cần test/PR riêng, không trộn với đợt vệ sinh artifact. |

## 6. Kết luận

Đợt 1 đạt mục tiêu: giảm **3,81 GiB** (vượt ngưỡng ≥3,7 GiB), loại bỏ rủi ro `public/hot`, đóng lỗ hổng `logs/` untracked, có quarantine + manifest hoàn tác, và toàn bộ harness 5 nhánh PASS sau dọn. Dư thừa lớn còn lại là video/dữ liệu đo (bằng chứng) và refactor code — được đưa vào backlog có chủ đích thay vì xóa mù.
