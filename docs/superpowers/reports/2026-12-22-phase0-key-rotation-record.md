# Biên bản rotate khoá — Phase 0 (2026-12-22)

> **Không chứa giá trị khoá.** Chỉ ghi fingerprint SHA-256 (16 hex đầu) để đối chiếu.
> Bằng chứng gốc: `logs/checkpoint/p0/rotation_verification.log`, `logs/checkpoint/p0/rotation_facts.json` (gitignored).

## 1. Lý do

Audit 2026-12-22 ghi nhận `GATE_DEVICE_API_KEY` và `GATE_BARRIER_RELAY_TOKEN` đã bị in ra trong tool output
của phiên audit (không nằm trong repo). Theo nguyên tắc bảo mật, hai khoá này coi như **đã bị lộ vĩnh viễn**;
biện pháp duy nhất là rotate và vô hiệu hoá giá trị cũ.

## 2. Phạm vi & cách làm

- Thời điểm rotate: **2026-12-22 14:25:29 +07:00** (07:25:29Z).
- Khoá mới: sinh bằng CSPRNG (`crypto.randomBytes(32)` → 64 ký tự hex = 256-bit entropy) cho cả hai.
- Nơi ghi: chỉ `kiosk_rental/.env` (gitignored, `git check-ignore` xác nhận). Không ghi vào file tracked, log, commit hay tài liệu.
- Sau khi ghi: `php artisan config:clear` + `php artisan optimize:clear` (exit 0).
- Consumer: Laravel `config/gate.php`; edge scripts nạp cùng file qua `scripts/edge_env.py:load_dotenv()`.
  `install_edge_services_nssm.ps1` không nhúng 2 khoá này vào AppEnvironmentExtra (không hard-code).
- Nếu triển khai máy edge khác: cập nhật `kiosk_rental/.env` trên máy đó và restart các service `BXH_*`.

## 3. Fingerprint (SHA-256, 16 hex đầu)

| Khoá | Cũ (đã vô hiệu) | Mới (đang dùng) | Độ dài mới |
|---|---|---|---:|
| `GATE_DEVICE_API_KEY` | `62ef8a2c15646d19` | `84fb983ba4e25592` | 64 hex (256-bit) |
| `GATE_BARRIER_RELAY_TOKEN` | `c07819d04381f30f` | `6fe5a14057f01c2e` | 64 hex (256-bit) |

## 4. Kiểm chứng (trước khi kết thúc Phase 0)

| Phép thử | Kết quả |
|---|---|
| Laravel gate API, không auth | HTTP 401 |
| Laravel gate API, khoá **cũ** (static key) | HTTP 401 — bị từ chối |
| Laravel gate API, khoá **mới** (static key) | HTTP 422 validation (đã vượt auth middleware) |
| Laravel gate API, HMAC ký bằng khoá **cũ** | HTTP 401 — bị từ chối |
| Laravel gate API, HMAC ký bằng khoá **mới** | HTTP 422 validation (đã vượt auth) |
| Relay `/barrier` (RELAY_DRY_RUN=1), không auth | HTTP 401 |
| Relay `/barrier`, token **cũ** | HTTP 401 — bị từ chối |
| Relay `/barrier`, token **mới** | HTTP 200, `ack=true`, `gate_type=out`, `port=DRY_RUN:COM13:CH1:open` |
| `edge_env.load_dotenv()` đọc `.env` | cả 2 giá trị khớp khoá mới = True |
| Laravel config sau `config:clear` | `device_auth.shared_secret` len=64; `barrier.relay_token` len=64; auth enabled=true |

## 5. Rủi ro tồn dư

- Giá trị cũ phải được coi là **đã lộ**; không bao giờ tái sử dụng. Không thể 'thu hồi' khỏi tool output/transcript.
- Máy production/edge khác (nếu có) phải rotate lại cùng giá trị mới hoặc cấp khoá riêng; ghi việc này vào checklist triển khai.
- Chưa rewrite git history (không có bằng chứng khoá nằm trong lịch sử; quét tracked tree không thấy literal). Rà soát lịch sử đầy đủ là việc khuyến nghị khi có thời gian.
- Các secret khác (`BANK_WEBHOOK_SECRET`, `APP_KEY`, …) không nằm trong phạm vi rotate Phase 0; vẫn cần kế hoạch rotate định kỳ trước go-live.

## 6. Người thực hiện

Phase 0 — root agent (Tech Lead), theo yêu cầu trực tiếp của chủ dự án; ngày 2026-12-22.
