# Yêu cầu Phase 0 — Khoá an toàn & tái lập baseline (G0)

> **Nguồn:** [remediation master plan](../plans/2026-12-22-remediation-master-plan.md) · [audit checkpoint](../reports/2026-12-22-full-project-audit-checkpoint.md)
> **Lập:** 2026-12-22 · **Vai trò:** Tech Lead + góc nhìn Security / Release Engineering / QA (expert review)
> **Trạng thái:** APPROVED để thực thi Phase 0 (yêu cầu trực tiếp của chủ dự án: hoàn thành Phase 0).

## 0. Vì sao Phase 0 phải xong trước mọi việc khác

Audit 12-22 kết luận **go-live ĐỎ** vì các lỗi đường tiền/an toàn cổng, nhưng mọi việc sửa chữa
đều đứng trên một nền không đáng tin: working tree bẩn (hàng trăm mục), gitlink `kiosk_rental`
lệch HEAD submodule, CI chưa từng chạy, và 2 khoá xác thực thiết bị đã lộ trong tool output.
Do đó Phase 0 không phải 'dọn dẹp hành chính' — nó là **cổng tin cậy**: không có baseline
tái lập được thì mọi tuyên bố 'đã sửa / test xanh' ở Phase 1–7 đều không kiểm chứng được.

**Câu hỏi Phase 0 phải trả lời được:** (1) Khoá cũ còn dùng được không? (2) Một người khác
clone repo từ GitHub về có chạy lại được đúng bộ test đã công bố không? (3) Trạng thái an toàn
mặc định của hệ thống hiện có đúng là trạng thái 'đang tắt các hành vi nguy hiểm' không?

### Baseline tại thời điểm lập yêu cầu

| Hạng mục | Giá trị |
|---|---|
| Root HEAD (trước Phase 0) | `5d5fda9` |
| Submodule HEAD | `90fc02e` |
| Gitlink root đang trỏ | `55adf59` (**lệch 3 commit**) |
| Working tree | root 276 mục (49 staged, 98 unstaged, 177 untracked); submodule 150 mục (83 modified, 67 untracked) |
| Số đo 12-22 12:04:58 | Backend 675 passed / 5.930 assertions · Mobile 151 · AI 150 · Edge 69 = 1.045 case |
| Remote | `origin/main` = `ff513e5` (local main ahead 49); submodule `origin/main` = `90fc02e` |
| CI | `.github/workflows/governance.yml` mới chỉ ở index; chưa có Actions run nào |
| Khoá bị lộ | `GATE_DEVICE_API_KEY`, `GATE_BARRIER_RELAY_TOKEN` (giá trị KHÔNG được ghi lại ở đây) |

## 1. Phạm vi

**Trong phạm vi:** đúng 5 hạng mục P0-0.1 → P0-0.5 của master plan và Gate G0.
1. P0-0.1 — rotate 2 khoá đã lộ.
2. P0-0.2 — chốt baseline Git (submodule + gitlink + commit nhóm, không gom một cục).
3. P0-0.3 — clean clone tái lập được; tài nguyên AI có nguồn/SHA hoặc skip có marker + ghi hạn chế; CI checkout submodule và có job harness.
4. P0-0.4 — xác nhận cờ an toàn mặc định và `.env.example` khớp.
5. P0-0.5 — evidence log `logs/checkpoint/p0/` + nhật ký tiến độ trong master plan.

**Ngoài phạm vi (không làm trong Phase 0):** sửa lỗi C-01 → C-23 (Phase 1–6), đổi hành vi
nghiệp vụ, bật auto-close, đổi schema, thay đổi dataset/huấn luyện (Phase 3), nghiệm thu thực địa (Phase 7).
Không thêm tính năng mới. Không refactor ngoài phạm vi cần thiết.

## 2. Định nghĩa & nguyên tắc bằng chứng

- **Secret đã lộ** = giá trị từng xuất hiện trong tool output/log chia sẻ → coi như đã bị lộ vĩnh viễn; chỉ rotate mới vô hiệu hoá, không 'xoá log là xong'.
- **Baseline sạch** = `git status --porcelain` rỗng ở root và submodule; `git ls-tree HEAD kiosk_rental` == `git -C kiosk_rental rev-parse HEAD`; remote chứa đúng commit đó; CI xanh trên đúng commit đó.
- **Clean clone** = clone mới từ remote (không copy working tree, không copy `.env`, vendor, build cache) vào thư mục tạm; cài dependency theo tài liệu; chạy harness không cần sửa tay gì thêm.
- **Skip có marker** = test chủ động `skipTest(reason)`/`unittest.skip` với lý do nêu rõ và được ghi trong báo cáo; TUYỆT ĐỐI không giả PASS, không xoá test, không dùng `skip` để che lỗi logic.
- **Bằng chứng hợp lệ**: lệnh + exit code + timestamp + HEAD + trạng thái working tree + log path. Lưu dưới `logs/checkpoint/p0/` (gitignored). Không in giá trị khoá.
- **Không tuyên bố quá bằng chứng**: nếu G0 chưa đủ, ghi rõ blocker và không tick.

## 3. Yêu cầu chức năng (FR)

### FR-P0-01 — Rotate khoá đã lộ (P0-0.1)

- **FR-01.1:** Sinh khoá mới ngẫu nhiên bằng CSPRNG, ≥ 256-bit entropy, cho cả `GATE_DEVICE_API_KEY` và `GATE_BARRIER_RELAY_TOKEN`; không tái sử dụng/generic đoán được.
- **FR-01.2:** Ghi khoá mới chỉ vào nơi lưu secret (gitignored): `kiosk_rental/.env`. Không ghi vào file tracked, log, biên bản, commit message hay chat.
- **FR-01.3:** Mọi consumer trên máy đọc cùng nguồn: Laravel (`config/gate.php`), AI pipeline, RFID bridge, offline resolver, HTTP relay đều lấy qua `.env`/`edge_env.load_dotenv()`; NSSM không nhúng 2 khoá này (không hard-code). Ghi rõ trong biên bản rằng triển khai thật phải cập nhật `.env` trên máy edge và restart service tương ứng.
- **FR-01.4:** Chạy `php artisan config:clear`; xác nhận config Laravel đã nạp khoá mới (so khớp bằng hash, không in giá trị).
- **FR-01.5:** Chứng minh khoá cũ bị từ chối: request gate API kèm khoá cũ → HTTP 401; request kèm khoá mới → không còn 401. Chứng minh tương tự với relay token cũ/mới (dry-run relay).
- **FR-01.6:** Ghi **biên bản rotate** (không có giá trị khoá): thời điểm, phạm vi, người/agent thực hiện, fingerprint SHA-256 (rút gọn) của khoá cũ/mới, kết quả kiểm chứng, điều kiện còn treo (ví dụ máy production phải rotate lại khi triển khai). Nếu phát hiện khoá cũ còn trong git history → ghi nhận là rủi ro tồn dư và nêu khuyến nghị (không rewrite history trong Phase 0).
- **FR-01.7:** Rà soát tracked files sau rotate: `git grep` cho các mẫu gán khoá không được chứa giá trị thật (giá trị rỗng/test fixture như `phpunit.xml` là chấp nhận được, phải ghi rõ là test-only).

### FR-P0-02 — Chốt baseline Git (P0-0.2)

- **FR-02.1:** Chia commit theo nhóm logic nhỏ, ít nhất tách: (a) governance/audit/skills/plan; (b) thay đổi nghiệp vụ root; (c) submodule `kiosk_rental` + bump gitlink; (d) hạ tầng Phase 0 (requirements/CI/rotation record). Không gộp toàn bộ 400+ mục vào 1 commit.
- **FR-02.2:** Submodule: rà các thay đổi, commit trong repo `kiosk_rental`, push `origin/main`; root commit bump gitlink để `git ls-tree HEAD kiosk_rental` == `git -C kiosk_rental rev-parse HEAD`.
- **FR-02.3:** Không commit: `.env`, `*.log`, DB (`*.sqlite`, `*.db`), weights binary thô (nếu không chọn LFS), `datasets/`, `runs/`, `scratch/`, secrets. Xác nhận `.gitignore` bao phủ; `git ls-files` không có file cấm.
- **FR-02.4:** Trước khi commit: `git diff --check` sạch; rà secret pattern; rà danh sách file mới (không có rác/temp).
- **FR-02.5:** Push lên `origin` cả submodule và root; sau push: `git status --porcelain` rỗng (root + submodule), HEAD == remote branch, gitlink khớp.
- **FR-02.6:** Không dùng `--force`, không rewrite lịch sử đã push; không đẩy file ngoài phạm vi. Ghi commit hash từng nhóm trong báo cáo.

### FR-P0-03 — Clean clone tái lập + CI (P0-0.3)

- **FR-03.1:** Clone mới từ remote (sau push) vào thư mục tạm ngoài workspace; `git submodule update --init --recursive` (hoặc clone `--recurse-submodules`) đưa `kiosk_rental` đúng gitlink.
- **FR-03.2:** Tài nguyên AI: ưu tiên đưa weights bắt buộc (7 file production, ~57,5 MB) + metadata SHA vào Git LFS (hoặc release nội bộ) để `verify_weights` chạy được trong clean clone. Nếu không khả thi: test phụ thuộc weights/dataset phải **skip có marker** và ghi rõ hạn chế (số test skip, lý do, cách provision). Không giả PASS.
- **FR-03.3:** Dataset lớn (690 MB, bị gitignore): không bắt buộc đưa vào git trong Phase 0; test đọc dataset phải skip có marker khi thiếu, hoặc tài liệu hoá cách provision + SHA; ghi rõ limitation trong báo cáo G0.
- **FR-03.4:** `.github/workflows/governance.yml`: `actions/checkout@v4` phải có `submodules: recursive` (và `lfs: true` nếu dùng LFS) để job governance thấy `kiosk_rental/`; thêm job chạy harness cho tối thiểu Backend + Mobile + AI + Edge (riêng hoặc một job có bước setup), ghi log artifact. Archify không có trên runner → ghi rõ ngoài phạm vi CI, không tính PASS giả.
- **FR-03.5:** Sau khi push: GitHub Actions run trên đúng commit baseline phải `success`; tải log/artifact về `logs/checkpoint/p0/`. Nếu job harness không khả thi vì runner thiếu điều kiện → ghi blocker cụ thể + bằng chứng, không tuyên bố đạt.
- **FR-03.6:** Trong clean clone chạy `powershell ./scripts/harness_check.ps1 -Service All` → exit 0, 5/5 PASS (Backend, Mobile, AI, Edge, Archify — Archify có thể chỉ chạy được trên máy dev có binary toàn cục; ghi rõ môi trường). Số case báo cáo phải khớp facts hoặc chênh do skip có marker đã ghi rõ.
- **FR-03.7:** Không dùng `.env` local để 'cứu' clean clone; mọi biến test dùng từ `phpunit.xml`/mặc định an toàn. Nếu cần `.env`, phải tạo từ `.env.example` theo tài liệu và không chứa secret thật.

### FR-P0-04 — Xác nhận cờ an toàn mặc định (P0-0.4)

Giá trị phải đo trên `kiosk_rental/.env` hiện hành và khớp `.env.example` (không có secret trong example):

| Cờ | Giá trị bắt buộc | Ý nghĩa an toàn |
|---|---|---|
| `GATE_AUTO_CLOSE_ENABLED` | `false` | không tự đóng barie |
| `RELAY_ALLOW_AUTODETECT` | `0` | không tự dò cổng/relay khác |
| `RELAY_ALLOW_UNAUTHENTICATED` | `0` | relay từ chối lệnh không xác thực |
| `RELAY_ALLOWED_GATE_TYPES` | `out` | chỉ làn RA được dùng relay |
| `ALPR_ALLOW_MOCK` | `0` | không cho phép mock fallback |
| `GATE_BARRIER_HARDWARE_GATE_TYPES` | `out` | Laravel chỉ gọi relay làn RA |
| `GATE_BARRIER_ALLOW_CLOSE_ACTIONS` | `false` | chặn lệnh close/lock |
| `RELAY_ALLOW_CLOSE_ACTIONS` | `0` | relay chặn close |
| `RELAY_AUTO_CLOSE_ENABLED` | `0` | relay không tự đóng |

- **FR-04.1:** Kiểm bằng script đọc `.env` (chỉ in khoá + giá trị cờ, không in secret) và ghi snapshot `logs/checkpoint/p0/safety_flags.txt`.
- **FR-04.2:** `.env.example` phải có đủ các cờ trên với đúng giá trị mặc định (bổ sung các biến còn thiếu như `RELAY_ALLOW_AUTODETECT`, `RELAY_ALLOW_UNAUTHENTICATED`, `ALPR_ALLOW_MOCK` nếu chưa có); không chứa secret thật (các khoá bí mật để trống/placeholder).
- **FR-04.3:** Xác nhận Laravel config nạp đúng (ví dụ `config('gate.auto_close.enabled') === false`, `config('gate.barrier.enabled_gate_types') === ['out']`); ghi output đã lọc secret. Ghi chú: không bật lại cờ nguy hiểm; nếu phát hiện lệch → sửa `.env`/example rồi kiểm lại.

### FR-P0-05 — Evidence log & nhật ký tiến độ (P0-0.5)

- **FR-05.1:** Tạo `logs/checkpoint/p0/` (gitignored) chứa tối thiểu: `safety_flags.txt`, `rotation_verification.log`, `clean_clone_harness.log`, `git_baseline.txt`, `ci_run.log`, `ci_run.json`, `gate0_summary.md`; mọi log ghi timestamp + HEAD + working tree.
- **FR-05.2:** Cập nhật bảng 'Nhật ký tiến độ' cuối master plan: mỗi dòng ngày/ID/HEAD/lệnh/exit/tóm tắt/log path.
- **FR-05.3:** Tick `- [x]` P0-0.1 → P0-0.5 CHỈ khi hội đủ 3 điều kiện (code/config đã sửa; test/kiểm chứng; bằng chứng lưu). Nếu gate trượt → ghi blocker ngay dưới G0 và không tick phần chưa đạt.
- **FR-05.4:** Viết báo cáo Phase 0 (`docs/superpowers/reports/2026-12-22-phase0-delivery.md`) gồm: kết quả từng FR, bằng chứng (lệnh/exit/log), commit hash, phần chưa đạt (nếu có), quyết định & rủi ro tồn dư, xác nhận G0 ĐẠT/TRƯỢT.

## 4. Tiêu chí nghiệm thu G0 (đo được)

| AC | Tiêu chí | Bằng chứng bắt buộc |
|---|---|---|
| AC-01 | Khoá cũ không còn dùng được; khoá mới hoạt động | HTTP 401 với khoá cũ; non-401 với khoá mới (gate API + relay dry-run); biên bản rotate có timestamp; `git grep` không có giá trị khoá thật |
| AC-02 | Baseline Git sạch & gitlink đúng | `git ls-tree HEAD kiosk_rental` == `git -C kiosk_rental rev-parse HEAD`; `git status --porcelain` rỗng sau push; commit list theo nhóm |
| AC-03 | Clean clone tái lập được | Clean clone từ remote; `harness_check.ps1 -Service All` exit 0, 5/5 PASS; case count khớp facts 675/151/150/69 hoặc chênh do skip có marker đã ghi |
| AC-04 | CI thực sự chạy | GitHub Actions run trên commit baseline `success`; log/artifact tải về `logs/checkpoint/p0/` |
| AC-05 | Cờ an toàn | Snapshot `.env` + `.env.example` đúng bảng FR-P0-04; không lộ secret; config Laravel xác nhận |
| AC-06 | Bằng chứng & nhật ký | `logs/checkpoint/p0/` đầy đủ; Nhật ký tiến độ đã điền; plan tick đúng; báo cáo delivery |

**G0 ĐẠT** khi AC-01 → AC-06 đều đạt. Nếu một AC trượt: ghi `BLOCKER G0-...`, mức độ ảnh hưởng, KHÔNG chuyển Phase 1; được phép đánh dấu 'đạt có hạn chế' nhưng phải nêu rõ và không tuyên bố đạt tuyệt đối.

## 5. Thứ tự thực thi & phụ thuộc

1. FR-P0-01 (rotate) — độc lập, làm ngay vì rủi ro bảo mật.
2. FR-P0-04 (cờ an toàn) — đọc/đối chiếu; sửa `.env.example` nếu thiếu (thuộc submodule commit).
3. FR-P0-03 một phần (workflow CI + LFS/skip) — chuẩn bị trước khi commit để CI chạy đúng commit.
4. FR-P0-02 (commit nhóm + submodule + gitlink + push).
5. FR-P0-03 (clean clone + harness + CI run + tải log).
6. FR-P0-05 + báo cáo G0 + goal hoàn tất.

## 6. Rủi ro & đối sách

| Rủi ro | Đối sách |
|---|---|
| Vô tình in secret khi kiểm chứng | Không ghi literal khoá vào script/chat; so sánh trong tiến trình; log chỉ fingerprint |
| Commit lẫn file cấm (.env, DB, weight thô) | Rà `git status`/`git ls-files`; `.gitignore` chặn; quét trước commit |
| Push hỏng làm bẩn lịch sử remote | Không force; commit local trước, kiểm `git log`; push thường; nếu hook từ chối → xử lý, không `--force` |
| CI runner thiếu PHP/Flutter/weights → đỏ | Setup actions tường minh; nếu vẫn không đủ điều kiện → ghi blocker + tách job phù hợp, không giả PASS |
| LFS quá hạn mức | Ưu tiên weights; fallback skip marker + ghi hạn chế; ghi rõ trong báo cáo |
| Lệch số case do skip | Báo cáo đúng 'passed + skipped' và lý do; không ghi '150 passed' nếu có skip |
| Khoá cũ còn trong git history | Ghi nhận rủi ro tồn dư; đề xuất rotate lại khi triển khai; không rewrite history |

## 7. Truy vết master plan ↔ yêu cầu ↔ AC

| Master plan | Yêu cầu | AC |
|---|---|---|
| P0-0.1 | FR-P0-01 | AC-01 |
| P0-0.2 | FR-P0-02 | AC-02 |
| P0-0.3 | FR-P0-03 | AC-03, AC-04 |
| P0-0.4 | FR-P0-04 | AC-05 |
| P0-0.5 | FR-P0-05 | AC-06 |

## 8. Checklist ký nghiệm thu

> **Kết quả 2026-12-22: AC-01 → AC-06 ĐẠT (có hạn chế đã ghi rõ).** Xem [báo cáo delivery](../reports/2026-12-22-phase0-delivery.md).

- [x] AC-01 Khoá đã rotate, khoá cũ 401, biên bản không lộ secret
- [x] AC-02 Baseline Git sạch, gitlink khớp, remote khớp
- [x] AC-03 Clean clone harness exit 0, 5/5 PASS (ghi rõ skip nếu có)
- [x] AC-04 GitHub Actions success trên commit baseline + log về máy
- [x] AC-05 Cờ an toàn đúng mặc định, `.env.example` parity
- [x] AC-06 Evidence + nhật ký + báo cáo G0

*Tài liệu này là yêu cầu thi hành Phase 0; kết quả thực tế được ghi trong báo cáo delivery cùng ngày.*
