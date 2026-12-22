# BÁO CÁO SỐ LIỆU ĐO ĐƯỢC — Kiosk Rental System

> ⚠️ **TỆP NÀY ĐƯỢC SINH TỰ ĐỘNG — KHÔNG SỬA TAY.**
> Mọi con số đều đo tại thời điểm chạy. Sinh lại bằng:
> `powershell ./scripts/generate_report.ps1`

| Thuộc tính | Giá trị |
| :--- | :--- |
| Thời điểm sinh | 2026-12-22 12:04:58 |
| HEAD lúc đo | `5d5fda9` |
| Nhánh | `main` |
| Tổng commit | 50 |
| Tệp được git theo dõi | 668 |
| Working tree | DIRTY — 259 mục (133 tracked, 126 untracked) |

> ⚠️ **Working tree DIRTY (259 mục)** — số liệu dưới đây đo trên trạng thái working tree tại thời điểm sinh, **KHÔNG** phải riêng commit `5d5fda9`. Sinh lại sau khi commit/stash nếu cần số liệu tương ứng một commit sạch.

## 1. Quy mô mã nguồn (đo bằng LOC thực tế)

| Phân hệ | Ngôn ngữ | LOC |
| :--- | :--- | ---: |
| Backend — ứng dụng | PHP | 33986 |
| Backend — test | PHP | 28546 |
| Backend — migrations | PHP | 5323 |
| AI Vision Service | Python | 14493 |
| Edge / Scripts | Python | 12355 |
| Mobile App | Dart | 25352 |
| **Tổng** | | **120055** |

## 2. Số lượng thành phần (đếm tệp thật)

| Thành phần | Số lượng |
| :--- | ---: |
| Controllers (Laravel) | 47 |
| Models (Eloquent) | 38 |
| Services | 34 |
| Migrations | 97 |
| Test files (Backend) | 93 |
| Module Python (AI Service) | 25 |
| Tệp Dart (Mobile) | 63 |

## 3. Chỉ mục CodeGraph

| Chỉ số | Giá trị |
| :--- | ---: |
| Tệp được index | 718 |
| Nodes (symbol) | 11,023 |
| Edges (quan hệ) | 25,836 |
| Kích thước DB | 104.79 MB |
| Trạng thái | Cập nhật |

Phân bổ theo ngôn ngữ:

| Ngôn ngữ | Tệp |
| :--- | ---: |
| php | 500 |
| python | 95 |
| dart | 87 |
| javascript | 13 |
| yaml | 7 |
| kotlin | 4 |
| xml | 4 |
| swift | 3 |
| properties | 2 |
| c | 1 |
| liquid | 1 |
| typescript | 1 |

## 4. Metrics mô hình AI (đọc từ JSON gốc)

**YOLOv8n — biển số (base)** — `ai_service\weights\training_metrics.json`

| Chỉ số | Giá trị |
| :--- | ---: |
| epochs | 20 |
| batch_size | 16 |
| img_size | 640 |
| device | cpu |
| training_time_seconds | 4256.42 |
| precision | 0.9863 |
| recall | 0.9969 |
| map50 | 0.9943 |
| map50_95 | 0.6543 |
| inference_time_ms | 56.44 |
| created_at | 2026-10-28 12:07:08 |

**YOLOv8n — cổng Huế (fine-tune)** — `ai_service\weights\hue_gate_training_metrics.json`

| Chỉ số | Giá trị |
| :--- | ---: |
| epochs | 12 |
| batch_size | 16 |
| img_size | 416 |
| device | cpu |
| training_time_seconds | 1745.92 |
| precision | 0.9703 |
| recall | 0.9773 |
| map50 | 0.992 |
| map50_95 | 0.8009 |
| inference_time_ms | 23.68 |
| created_at | 2026-12-13 13:20:02 |


## 5. Kiểm kê dataset

| Dataset | Số ảnh |
| :--- | ---: |
| `datasets\vietnam_plates\images` | 514 |
| `datasets\hue_gate_weather` | 258 |
| `datasets\hue_bus_station_field` | 330 |
| `datasets\hue_gate_night_eval` | 0 |

## 6. Phiên bản toolchain (đo tại máy chạy)

| Thành phần | Phiên bản |
| :--- | :--- |
| PHP | PHP 8.5.8 (cli) (built: Jul  1 2026 04:02:00) (ZTS Visual C++ 2022 x64) |
| Laravel | Laravel Framework 13.20.0 |
| Dart | Dart SDK version: 3.12.0 (stable) (Fri May 8 01:51:14 2026 -0700) on "windows_x64" |
| Python | Python 3.14.2 |
| Node.js | v25.8.0 |
| CodeGraph | 1.5.0 |

## 7. Kết quả kiểm thử (chạy thật tại thời điểm sinh báo cáo)

| Bộ test | Lệnh | Kết quả |
| :--- | :--- | :--- |
| Backend (PHPUnit) | `php artisan test` | **PASS** — 675 passed, 5930 assertions |
| Mobile (Flutter) | `flutter test` | **PASS** — 151 tests passed (00:17) |
| AI Service (unittest) | `python -m unittest test_alpr` | **PASS** — Ran 150 tests in 52.323s — OK |
| Edge IoT (unittest) | `python -m unittest scripts.test_rfid_* scripts.test_http_relay_server scripts.test_review_alpr_dead_letters` | **PASS** — Ran 69 tests in 17.017s — OK |

## 8. Kiểm kê tài liệu & độ tươi

| Tài liệu | KB | Cập nhật | Tuổi (ngày) | Trạng thái |
| :--- | ---: | :--- | ---: | :--- |
| `AGENTS.md` | 23.7 | 2026-12-22 | 0 | OK |
| `ARCHITECTURE.md` | 49.2 | 2026-12-20 | 2 | OK |
| `PROJECT_STATUS.md` | 27.5 | 2026-12-20 | 2 | OK |
| `PROJECT_CHARTER.md` | 13.9 | 2026-12-11 | 11 | OK |
| `GLOSSARY.md` | 7.2 | 2026-12-11 | 11 | OK |
| `README.md` | 15.7 | 2026-12-22 | 0 | OK |
| `docs\01_PRD_Kiosk_Rental_System.md` | 3.1 | 2026-07-17 | 158 | ⚠️ CŨ |
| `docs\02_Architecture_and_Stack.md` | 2.9 | 2026-07-17 | 158 | ⚠️ CŨ |
| `docs\03_Database_Schema.md` | 3.6 | 2026-07-17 | 158 | ⚠️ CŨ |
| `docs\04_API_Contract.md` | 6.1 | 2026-12-18 | 4 | OK |
| `docs\05_UI_Design_Guidelines.md` | 3.2 | 2026-12-22 | 0 | OK |
| `docs\06_Coding_Conventions.md` | 2.4 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-alpr-vision\SKILL.md` | 3.6 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-alpr-vision\references\codebase-map.md` | 10.7 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-alpr-vision\references\known-pitfalls.md` | 2.5 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-architect-domain\SKILL.md` | 4.7 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-architect-domain\references\codebase-map.md` | 8.1 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-architect-domain\references\known-pitfalls.md` | 2.5 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-backend-fintech\SKILL.md` | 3.2 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-backend-fintech\references\codebase-map.md` | 17.6 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-backend-fintech\references\known-pitfalls.md` | 2.2 | 2026-12-08 | 14 | OK |
| `.agents\skills\bxh-edge-iot\SKILL.md` | 8.7 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-edge-iot\references\codebase-map.md` | 11.5 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-edge-iot\references\known-pitfalls.md` | 12.9 | 2026-12-14 | 8 | OK |
| `.agents\skills\bxh-expert-council\SKILL.md` | 5.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-mobile-flutter\SKILL.md` | 4.2 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-mobile-flutter\references\codebase-map.md` | 11.7 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-mobile-flutter\references\known-pitfalls.md` | 2.6 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-qa-auditor\SKILL.md` | 4.6 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-qa-auditor\references\codebase-map.md` | 6.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-qa-auditor\references\known-pitfalls.md` | 2.3 | 2026-12-12 | 10 | OK |
| `.agents\skills\bxh-ui-ux\SKILL.md` | 5.2 | 2026-12-22 | 0 | OK |
| `.agents\skills\bxh-ui-ux\references\codebase-map.md` | 9.7 | 2026-12-15 | 7 | OK |
| `.agents\skills\bxh-ui-ux\references\known-pitfalls.md` | 4.7 | 2026-12-12 | 10 | OK |

## 9. Cảnh báo tự động phát hiện

Tài liệu vượt ngưỡng 30 ngày (có thể đã lệch so với code):

- docs\01_PRD_Kiosk_Rental_System.md (158 ngày)
- docs\02_Architecture_and_Stack.md (158 ngày)
- docs\03_Database_Schema.md (158 ngày)

---

_Sinh bởi `scripts/generate_report.ps1` lúc 2026-12-22 12:04:58._
