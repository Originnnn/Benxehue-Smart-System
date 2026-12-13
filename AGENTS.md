# CONTEXT & QUY CHUẨN LÀM VIỆC DỰ ÁN KIOSK RENTAL SYSTEM

> **DÀNH CHO TẤT CẢ AI AGENTS (Antigravity, Claude Code, Cursor, Copilot...)**:  
> Thư mục này là hệ sinh thái **Bến xe Thông minh & Quản trị Kiosk Thương mại** (`Kiosk_Rental_System`). Toàn bộ Agent khi làm việc trong dự án này **BẮT BUỘC ĐỌC VÀ TUÂN THỦ 100%** các quy chuẩn dưới đây trước khi thực hiện bất kỳ thay đổi nào.

---

## 0. TÔN CHỈ DỰ ÁN: MỤC TIÊU ỨNG DỤNG DOANH NGHIỆP THỰC TẾ (Enterprise-Grade Mission)

> ⚠️ **TUYỆT ĐỐI GHI NHỚ**:  
> Dự án **KHÔNG PHẢI LÀ BÀI TẬP LỚN HAY ĐỀ TÀI LÀM CHO XONG ĐỂ BÁO CÁO**.  
> Mục tiêu tối thượng của dự án là **ĐƯA SẢN PHẨM VÀO ỨNG DỤNG VÀ VẬN HÀNH THỰC TẾ TẠI DOANH NGHIỆP BẾN XE HUẾ**.  
> Toàn bộ AI Agent khi tham gia dự án bắt buộc phải tuân thủ:
> 1. **Chắc chắn, tin cậy tuyệt đối (Production-Grade Architecture)**: Nghiêm cấm sử dụng các giải pháp chắp vá, mô hình generic "đồ chơi" (như thư viện EasyOCR tiếng Anh tổng quát chưa qua huấn luyện trên biển số Việt Nam), hay chèn dữ liệu giả lập (mock fallback) để qua mặt test suite.
> 2. **Chuẩn mực Thương mại cho AI ALPR**: Độ chính xác nhận diện biển số phải hướng đến tiêu chuẩn công nghiệp (**≥ 98% – 99.5%**). Phải áp dụng mô hình chuyên biệt được huấn luyện trên biển số xe Việt Nam (LPRNet/CRNN/YOLO-LPR), có cơ chế chọn frame nét nhất, chống bám đuôi (Tailgating), xử lý đa khung hình (Temporal Majority Voting).
> 3. **Cơ chế Dự phòng Đa tầng (Multi-modal Fail-Safe)**: Thiết kế hệ thống luôn tính đến các tình huống ngoại lệ tại bến bãi (biển số mờ bùn đất, lóa đèn pha ban đêm) thông qua đối soát chéo thẻ RFID, tra cứu CSDL lốt xe hợp đồng và giao diện can thiệp nhanh cho trực ban bốt barie.
> 4. **Trách nhiệm kiểm thử thực địa**: Mọi tính năng phải được test-drive trong điều kiện thực tế khắt khe, có bằng chứng log/output trước khi bàn giao.

---

## 1. Bản chất Dự án & Kiến trúc Hệ thống (System Overview)

Dự án là hệ thống kết nối đa nền tảng phục vụ quản lý bến xe hiện đại:
1. **Backend & Web Portal (`kiosk_rental/`)**:
   - Framework: **Laravel 11/13**, PHP 8.3+.
   - Frontend: Tailwind CSS 4, Alpine.js, Panzoom.js, Blade Templates.
   - Core Features: Quản lý mặt bằng Kiosk, Hợp đồng điện tử, Tính cước/Công nợ tự động, Cổng thanh toán VietQR & VETC, RESTful API Sanctum.
2. **Mobile Application (`mobile_app/`)**:
   - Framework: **Flutter 3.44+**, Dart 3, Riverpod State Management.
   - Multi-Role: Phục vụ 03 đối tượng người dùng (Fleet - Nhà xe, Staff Ops - Ban quản lý, Merchant Hub - Chủ kiosk).
3. **AI Vision & Camera Service (`ai_service/`)**:
   - Computer Vision: YOLOv8n nhận diện phương tiện và biển số xe không dừng qua RTSP.
4. **Hồ sơ Luận văn & Triển khai Thực địa (`docs/`)**:
   - Toàn văn Luận văn tốt nghiệp VKU, kịch bản bảo vệ, kế hoạch triển khai thực tế tại Bến xe Huế.

---

## 2. GIẢN LƯỢC & LOẠI BỎ TRIỆT ĐỂ CÁC THỦ TỤC THỪA (Legacy Pruning)

So với quy trình website cũ (`benxehue.vn`), dự án này **LOẠI BỎ HOÀN TOÀN** các thủ tục không phù hợp sau:
* ❌ **KHÔNG dùng quy trình deploy WinSCP / `deploy.php` tự hủy / `deploy_history`**: Dự án này không chạy trên hosting cPanel truyền thống của website cũ.
* ❌ **KHÔNG đồng bộ sang Laragon `C:\laragon\www\benxehue` hay dọn cache Blade thủ công**: Toàn bộ quy trình chạy trực tiếp qua môi trường hiện đại (`php artisan serve`, SQLite/MySQL test suite).
* ❌ **KHÔNG gò bó trong template cũ 2019 hay Voyager CMS**: Được tự do áp dụng kiến trúc hiện đại (Clean Architecture, Service-Repository, Tailwind CSS, Flutter Riverpod).
* ❌ **KHÔNG sửa lỗi lắt nhắt, chắp vá (Anti-Patchwork)**: Chấm dứt triệt để kiểu "sửa thử một dòng rồi nhờ người dùng F5 kiểm tra". Agent phải tự chịu trách nhiệm về tính đúng đắn trước khi bàn giao.

---

## 3. NGUYÊN TẮC CỐT LÕI BẮT BUỘC CHO AGENT

### ① Nguyên tắc "Sửa tận gốc - Chấm dứt sửa lỗi lắt nhắt" (Root-Cause First & Zero Band-Aid)
Mọi can thiệp mã nguồn khi sửa lỗi hoặc phát triển tính năng phải tuân thủ:
* **Cấm vá ngọn (No Symptom Patching)**: Tuyệt đối không thêm các điều kiện chắp vá như `if ($val != null)` hoặc bọc `try-catch` nuốt exception để che giấu lỗi mà không truy tìm nguyên nhân vì sao dữ liệu bị sai.
* **Quy trình truy vết 4 tầng bắt buộc**:
  1. **Tầng CSDL (Schema & DB State)**: Ràng buộc khóa ngoại, kiểu dữ liệu, quan hệ (relationships), migration.
  2. **Tầng Nghiệp vụ (Business / Service Logic)**: Xử lý logic tại Service Class / Action, không nhồi nhét vào Controller.
  3. **Tầng Giao tiếp (API Contract & Validation)**: Kiểm tra FormRequest, định dạng JSON Response, Sanctum auth header.
  4. **Tầng Trạng thái Giao diện (Presentation & State)**: Quản lý State tại Flutter (Riverpod) hoặc Alpine.js, xử lý trọn vẹn Loading / Success / Empty / Error state.

### ② Nguyên tắc "Lên Kịch bản & Tự mình Trải nghiệm Thực tế" (Autonomous Test-Drive)
**Tôn chỉ**: Agent không được coi nhiệm vụ hoàn tất chỉ vì "đã viết code xong". Agent phải trực tiếp đóng vai người dùng cuối để test-drive tính năng:
* **Xây dựng Ma trận Kịch bản (Scenario Matrix) trước khi viết code**:
  - **Happy Path**: Luồng hoạt động hoàn hảo khi dữ liệu chuẩn xác.
  - **Edge Cases & Failure Modes**:
    - Nhập thiếu / sai dữ liệu (Validation error).
    - Dữ liệu bị trùng lặp / xung đột trạng thái (Concurrency / Race condition).
    - Lỗi mạng, mất token xác thực (Auth 401/403).
    - Dữ liệu rỗng (Empty state hiển thị thế nào).
* **Trải nghiệm phía Web & API (`kiosk_rental/`)**:
  - Tự động chạy Unit/Feature Tests bằng lệnh: `php artisan test --filter=<TênTest>`.
  - Hoặc giả lập request bằng cURL / Tinker / Script kiểm thử để xác nhận HTTP status (200/201 vs 422/403/401) và cấu trúc JSON trả về.
  - Kiểm tra trạng thái Database trước và sau thao tác (State Mutation).
* **Trải nghiệm phía Mobile (`mobile_app/`)**:
  - Kiểm tra toàn vẹn mã nguồn: Chạy `flutter analyze` để đảm bảo **0 compile errors, 0 warnings**.
  - Kiểm tra logic State & Repository: Chạy `flutter test` đối với các logic Provider / UseCase / Model serialization.
  - Đảm bảo tính tương thích màn hình và không phát sinh lỗi RenderFlex overflow.
* **Trải nghiệm Kịch bản Luồng Liên thông E2E (Cross-Platform Flow)**:
  - Nếu tính năng liên quan cả Web và Mobile (Ví dụ: Khách gửi yêu cầu trên Mobile -> Admin duyệt trên Web -> Mobile cập nhật trạng thái hợp đồng và sinh mã VietQR), Agent phải kiểm tra logic ở cả hai đầu và kiểm tra đồng bộ dữ liệu.

### ③ Nguyên tắc "Bằng chứng trước khi nghiệm thu" (Evidence-Before-Assertion)
* Agent **TUYỆT ĐỐI KHÔNG** tuyên bố "Tính năng đã hoạt động tốt" hoặc "Đã sửa xong lỗi" nếu không cung cấp bằng chứng thực tế.
* Bằng chứng hợp lệ bao gồm ít nhất một trong các nội dung sau:
  1. Output log từ Unified Harness Check: `powershell ./scripts/harness_check.ps1`.
  2. Output log thực tế từ lệnh test (`PASS tests/Feature/...`).
  3. Payload JSON thực tế trả về từ API kèm HTTP Status code.
  4. Dữ liệu thực tế sau khi truy vấn CSDL (`select * from ...`).
  5. Output log sạch từ `flutter analyze` / `flutter test`.

### ④ Nguyên tắc "Trực quan hóa Kiến trúc & Dữ liệu bằng Archify" (Archify Visual Protocol)
* **Kích hoạt bắt buộc**: Mỗi khi Agent thực hiện:
  - Thêm mới hoặc tái cấu trúc API endpoints / Sanctum authentication flows.
  - Sửa đổi Schema CSDL (thêm/sửa bảng, quan hệ Foreign Key).
  - Thay đổi luồng nghiệp vụ liên thông (Cross-platform workflow giữa Web, Mobile và AI Vision).
* **Yêu cầu thực hiện**:
  - Tự động tạo hoặc cập nhật sơ đồ trực quan (HTML/SVG độc lập) vào thư mục `.archify/` hoặc `docs/architecture/`.
  - Hỗ trợ các loại sơ đồ Archify tương ứng:
    - `architecture`: Kiến trúc tổng thể các service và hạ tầng.
    - `workflow` / `sequence`: Luồng thanh toán VietQR / VETC, luồng duyệt hợp đồng.
    - `erd`: Sơ đồ quan hệ thực thể cơ sở dữ liệu.
  - Sử dụng lệnh Archify đã được cài đặt Global:
    ```bash
    node C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs finalize <type> <candidate.json> <output.html> --quality showcase
    ```

### ⑤ Nguyên tắc "Pop-up Xác nhận & Gợi ý Model / Thinking Effort Trước Khi Thực Thi" (Pre-Execution Model & Effort Advisory)
* **Giới hạn kỹ thuật & Vai trò của Pop-up**: Agent **không thể tự đổi** Model hay Thinking Effort trên giao diện IDE của người dùng. Do đó, trước khi thực hiện bất kỳ yêu cầu thay đổi mã nguồn, chỉnh sửa cấu hình/CSDL hoặc can thiệp hệ thống nào, Agent **BẮT BUỘC** phải dừng lại ở bước chuẩn bị và bật pop-up xác nhận (sử dụng công cụ `ask_question` hoặc bước hỏi làm rõ tương tác nếu môi trường không có `ask_question`).
* **Nội dung bắt buộc trong Pop-up / Gợi ý đi kèm**:
  1. **Tóm tắt phạm vi thực thi**: Dự kiến tác động vào tầng/service nào (`kiosk_rental/`, `mobile_app/`, `ai_service/`, hay `docs/`) và các bước chính.
  2. **Đề xuất Model tier & Thinking Effort hợp lý** dựa trên bảng chuẩn sau để người dùng chủ động chỉnh lại thanh chọn (selector) trên UI trước khi bấm xác nhận:

  | Độ phức tạp nhiệm vụ | Model tier đề xuất | Thinking Effort | Ví dụ điển hình trong dự án |
  | :--- | :--- | :--- | :--- |
  | **Nhẹ / Đơn giản** | **Flash** | `Low` – `Medium` | Sửa UI/CSS/text nhỏ, cập nhật docs/Markdown, chạy lại `harness_check.ps1`, kiểm tra log đơn giản. |
  | **Trung bình / Đa tệp** | **Standard / Pro** | `Medium` – `High` | Xây dựng CRUD Blade/API mới, nối API cho màn hình Flutter, viết Feature/Widget test, sửa bug 1-2 tầng. |
  | **Nặng / Chuyên sâu** | **Pro / Flagship** | `High` – `XHigh` | Bảo mật & Auth/RBAC, hạch toán VietQR/VETC & concurrency/locking, kiến trúc đa luồng AI Edge RTSP, audit toàn hệ thống. |

* **Ngoại lệ (Không cần bật Pop-up)**:
  - Các câu hỏi thuần túy chỉ đọc/giải thích (không sửa file, không can thiệp hệ thống).
  - Người dùng đã trả lời xác nhận rõ ràng ở pop-up ngay trước đó cho cùng một gói công việc.

### ⑥ Nguyên tắc "CodeGraph First" (Ưu tiên Đồ thị Tri thức trước khi Đọc/Grep)
* **Bắt buộc**: Trước khi `Read`/`Grep` để tìm hiểu code, Agent **PHẢI** gọi `codegraph_explore` (MCP) hoặc `codegraph explore` (CLI) **một lần** với câu hỏi tự nhiên hoặc tên symbol/file cần tìm. Một call trả về source kèm số dòng + call path + blast radius, thay cho hàng chục lượt đọc file.
* **Luôn truyền đường dẫn dự án** (nếu không server sẽ tìm `.codegraph/` từ thư mục cài đặt IDE và báo không có index):
  - MCP: `projectPath: "C:\\Users\\vohun\\OneDrive\\Máy tính\\BenxeHue\\Kiosk_Rental_System"`
  - CLI: `codegraph explore "<query>" --path "C:\\Users\\vohun\\OneDrive\\Máy tính\\BenxeHue\\Kiosk_Rental_System"`
* **Vẫn đọc file trực tiếp** cho những gì CodeGraph không index: `AGENTS.md`, `docs/`, `PROJECT_*.md`, `ARCHITECTURE.md`, file cấu hình (`.env`, `docker-compose.yml`, `*.json`), và các file có banner cảnh báo stale.
* **Không dùng CodeGraph thay cho kiểm thử**: đồ thị chỉ là cấu trúc tĩnh, không xác nhận logic đúng/sai — vẫn phải chạy `php artisan test` / `flutter analyze` / `python -m unittest`.
* **Nếu tool báo chưa có `.codegraph/`**: dừng gọi CodeGraph trong phiên đó, quay về `Read`/`Grep`; chỉ gợi ý người dùng chạy `codegraph init`, **không tự chạy**.

### ⑦ Nguyên tắc "Số liệu Báo cáo phải Đo được" (Measured-Facts-Only)
* **Cấm viết tay số liệu** vào báo cáo/luận văn: số LOC, số test, số bảng CSDL, metrics mô hình, số ảnh dataset, phiên bản toolchain — tất cả phải lấy từ `docs/reports/PROJECT_FACTS.md` do `scripts/generate_report.ps1` sinh ra.
* **Quy trình**: chạy `powershell ./scripts/generate_report.ps1 -RunTests` → trích số từ tệp sinh ra → ghi kèm mốc thời gian và commit HEAD.
* **Không sửa tay** tệp trong `docs/reports/` — mọi chỉnh sửa sẽ bị ghi đè ở lần sinh kế tiếp. Nếu cần thêm chỉ số, sửa script.
* **Phân biệt rõ hai loại tài liệu**: `docs/reports/` là **số đo máy sinh** (tự cập nhật); `PROJECT_STATUS.md` / `ARCHITECTURE.md` là **phân tích do người/agent viết** (có chủ kiến, cần cập nhật thủ công). Không trộn lẫn.

---

## 4. CHU TRÌNH THỰC THI 4 BƯỚC CHUẨN MỰC (Standard Execution Lifecycle)

Mỗi khi nhận một yêu cầu kỹ thuật từ người dùng, Agent phải thực hiện tuần tự:

```
┌─────────────────────────────────┐
│ Bước 1: Làm rõ, Gợi ý Model &   │  -> Xác định phạm vi, Data Flow, Edge cases;
│          Pop-up Xác nhận        │     gợi ý Model/Thinking Effort & đợi xác nhận.
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ Bước 2: Triển khai Tận gốc      │  -> Viết code theo Coding Conventions, kiến trúc
│          (Clean Implementation) │     sạch, không chắp vá, không phá vỡ API contract.
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ Bước 3: Tự động Test-Drive      │  -> Agent tự chạy test trên Web (artisan test) &
│          (Autonomous Testing)   │     Mobile (flutter analyze/test), kiểm tra DB state.
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ Bước 4: Bàn giao kèm Bằng chứng │  -> Báo cáo kết quả kèm bằng chứng log/output,
│          (Proof of Delivery)    │     diff ngắn gọn và hướng dẫn kiểm thử nhanh.
└─────────────────────────────────┘
```

---

## 5. BẢNG TRA CỨU NHANH LỆNH KIỂM THỬ THƯỜNG DÙNG

| Thao tác kiểm thử | Vị trí thư mục | Lệnh thực thi |
| :--- | :--- | :--- |
| **Kiểm tra toàn diện hệ thống (Unified Harness)** | `.` (Gốc) | `powershell ./scripts/harness_check.ps1` |
| **Kiểm tra riêng Backend (Laravel)** | `.` (Gốc) | `powershell ./scripts/harness_check.ps1 -Service Backend` |
| **Kiểm tra riêng Mobile (Flutter)** | `.` (Gốc) | `powershell ./scripts/harness_check.ps1 -Service Mobile` |
| **Kiểm tra riêng AI Vision Service** | `.` (Gốc) | `powershell ./scripts/harness_check.ps1 -Service AI` |
| **Kiểm tra tính sẵn sàng Archify** | `.` (Gốc) | `powershell ./scripts/harness_check.ps1 -Service Archify` |
| **Tra cứu code bằng CodeGraph (ưu tiên trước Read/Grep)** | `.` (Gốc) | `codegraph explore "<query>" --path "C:\Users\vohun\OneDrive\Máy tính\BenxeHue\Kiosk_Rental_System"` |
| **Xem trạng thái index CodeGraph** | `.` (Gốc) | `codegraph status` |
| **Sinh báo cáo số liệu đo được (cho luận văn/báo cáo)** | `.` (Gốc) | `powershell ./scripts/generate_report.ps1` |
| **Sinh báo cáo kèm chạy test thật (~3 phút)** | `.` (Gốc) | `powershell ./scripts/generate_report.ps1 -RunTests` |
| **Chạy toàn bộ test Backend** | `kiosk_rental/` | `php artisan test` |
| **Chạy test 1 file cụ thể** | `kiosk_rental/` | `php artisan test tests/Feature/ContractTest.php` |
| **Kiểm tra cú pháp code PHP** | `kiosk_rental/` | `./vendor/bin/pint --test` |
| **Kiểm tra trạng thái CSDL** | `kiosk_rental/` | `php artisan migrate:status` |
| **Kiểm tra tĩnh Mobile App** | `mobile_app/` | `flutter analyze` |
| **Chạy unit/widget test Mobile**| `mobile_app/` | `flutter test` |
| **Chạy test AI Service**| `ai_service/` | `python -m unittest test_alpr.py` |
| **Build thử bản Mobile Release**| `mobile_app/` | `flutter build apk --debug` (hoặc `--release`) |
