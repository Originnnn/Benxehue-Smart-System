# Edge 07 — Nghiệm thu đầu đọc RFID tại chỗ (RFID Acceptance Check)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Sinh **biên bản nghiệm thu** khi nhận thiết bị S130L từ nhà cung cấp: kiểm tra 6 bước từ ping đến đọc thẻ thật, ghi lại khung thô để làm bằng chứng.

Thiếu nó: nhận máy mà không có bằng chứng — đúng tình huống `PITFALL-EDGE-02` (vendor không nhận trả hàng).

---

## 2. Cơ chế

### 2.1 Sáu bước

`scripts/rfid_acceptance_check.py:415-430`:

| # | Bước | Hàm | Kiểm gì | Dòng |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Ping | `step_ping()` | ICMP reachability lớp 3 | `:143-162` |
| 2 | TCP connect | `step_tcp_connect()` | Mở socket tới `host:port` | `:165-176` |
| 3 | Reader info | `step_reader_info()` | Hỏi `HOPELAND_MID_QUERY_READER_INFO` | `:427` |
| 4 | RF band | `step_rf_band()` | Hỏi `HOPELAND_MID_QUERY_RF_BAND` | `:428` |
| 5 | Power | `step_power()` | Hỏi `HOPELAND_MID_QUERY_POWER` + so trần hợp pháp | `:429` |
| 6 | Read tags | `step_read_tags()` | Đọc thẻ trong `--seconds` giây | `:430` |

Bước 1 có thể bỏ qua bằng `--skip-ping` (`:402,415-416`).

### 2.2 `_query()` — gom phản hồi theo deadline tuyệt đối

`rfid_acceptance_check.py:179-197`:

- Ghi frame (`:185`).
- `deadline = monotonic() + wait` (`:186`).
- Vòng lặp đọc `read_available()` cho đến deadline (`:188-196`).
- Docstring: "Đầu đọc có thể stream khung tag upload liên tục, nên không được gia hạn vô hạn theo từng chunk nhận được."

### 2.3 CLI

`rfid_acceptance_check.py:386-403`:

| Tham số | Mặc định | Dòng |
| :--- | :--- | :--- |
| `--host` | `RFID_TCP_HOST` hoặc `192.168.1.190` | `:391` |
| `--port` | `RFID_TCP_PORT` hoặc `9090` | `:392` |
| `--seconds` | `20.0` | `:393` |
| `--timeout` | `3.0` | `:394` |
| `--antenna-gain` | `RFID_S130L_ANTENNA_GAIN_DBI` hoặc `9` | `:395-400` |
| `--out` | `rfid_acceptance_<timestamp>` | `:401` |
| `--skip-ping` | `False` | `:402` |

### 2.4 Header in ra

`rfid_acceptance_check.py:407-413`: in thiết bị, gain anten, **trần công suất hợp pháp** (`max_conducted_power_dbm`), dải hợp quy VN.

### 2.5 Dọn dẹp

`rfid_acceptance_check.py:433-440`: `finally` gửi lệnh `stop_command()` nếu driver hỗ trợ, rồi `transport.close()`.

### 2.6 Biên bản

`rfid_acceptance_check.py:445-450`: ghi file với prefix `rfid_acceptance_<timestamp>` vào `--out` hoặc thư mục hiện tại.

### 2.7 Kết quả bước 6

`rfid_acceptance_check.py:380-383`: báo số thẻ đọc được, số thẻ có RSSI, giá trị RSSI, số khung thô đã lưu.

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| 6 bước | `[CẦN XÁC NHẬN]` — không có tài liệu liệt kê lý do | `rfid_acceptance_check.py:415-430` |
| Deadline tuyệt đối trong `_query` | Docstring: "không được gia hạn vô hạn theo từng chunk nhận được" | `rfid_acceptance_check.py:182-183` |
| Lưu khung thô | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì `PITFALL-EDGE-02` cần bằng chứng | `rfid_acceptance_check.py:382` |
| `--skip-ping` | Comment: "Bỏ qua bước ping (máy chặn ICMP)" | `rfid_acceptance_check.py:402` |
| In trần công suất | `[CẦN XÁC NHẬN]` — không có comment; để đối chiếu hợp quy | `rfid_acceptance_check.py:411` |
| `--seconds 20.0` | `[CẦN XÁC NHẬN]` — không có comment | `rfid_acceptance_check.py:393` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-02` | Vendor S130L không cung cấp protocol docs → bước 3/4/5 có thể không nhận phản hồi đúng | `known-pitfalls.md` (edge) |
| Ping bị chặn | Nhiều mạng doanh nghiệp chặn ICMP → bước 1 fail dù thiết bị OK. Phải dùng `--skip-ping` | `rfid_acceptance_check.py:158-162,402` |
| Không kiểm tra hợp quy tự động | Bước 5 chỉ **in** trần công suất, không so sánh với công suất thực tế đọc được | `rfid_acceptance_check.py:429`; `[CẦN XÁC NHẬN]` |
| `--seconds 20` có thể không đủ | Nếu thẻ ở xa, 20s có thể không đọc được → kết luận sai là máy lỗi | `rfid_acceptance_check.py:393` |
| Không kiểm tra `region_covers_vn_band` | Bước 4 đọc mã vùng nhưng không gọi `region_covers_vn_band()` để cảnh báo | `rfid_acceptance_check.py:428`; `[CẦN XÁC NHẬN]` |
| Không kiểm tra CRC | Không xác nhận CRC của khung phản hồi có đúng | `[CẦN XÁC NHẬN]` |
| `stop_command` có thể lỗi | `try/except` nuốt lỗi (`:438-439`) — nếu không dừng được, đầu đọc tiếp tục phát sóng | `rfid_acceptance_check.py:434-439` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test acceptance | `test_rfid_acceptance.py` | `scripts/test_rfid_acceptance.py` |
| Tổng test edge | `38/38 passed`, `0.5s` | `PROJECT_STATUS.md:24` |
| Số bước | 6 | `rfid_acceptance_check.py:415-430` |
| Host mặc định | `192.168.1.190` | `rfid_acceptance_check.py:391` |
| Port mặc định | `9090` | `rfid_acceptance_check.py:392` |
| Thời gian đọc thẻ | 20.0s | `rfid_acceptance_check.py:393` |
| Timeout TCP | 3.0s | `rfid_acceptance_check.py:394` |
| Gain anten mặc định | 9 dBi | `rfid_acceptance_check.py:398` |

---

## 6. Giới hạn

1. **Chưa chạy với S130L thật** — `PITFALL-EDGE-02` ghi vendor không cung cấp tài liệu.
2. **Chưa xác nhận** 6 bước đủ để nghiệm thu. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** bước 5 có so sánh công suất thực tế với trần hợp pháp. `[CẦN XÁC NHẬN]`
4. **Chưa xác nhận** bước 4 có cảnh báo khi mã vùng không phủ dải VN. `[CẦN XÁC NHẬN]`
5. **Chưa có mẫu biên bản** đã ký với nhà cung cấp. `[CẦN XÁC NHẬN]`
