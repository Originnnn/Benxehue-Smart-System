# Edge 03 — Giao thức Hopeland S130L & cấu hình tần số hợp quy (RF Profile)

> **Trạng thái:** nháp · **Ngày:** 2026-12-11 · **Commit:** `d312bf7`
> **Phân hệ:** `bxh-edge-iot` · **Nguồn:** code + `known-pitfalls.md` (edge)

---

## 1. Tác dụng

Mã hoá/giải mã khung nhị phân của đầu đọc Hopeland S130L, và **kiểm soát công suất phát** để không vượt giới hạn pháp lý Việt Nam (918–923 MHz, ERP ≤ 500 mW).

Thiếu nó: không đọc được thẻ; hoặc phát sóng vượt công suất cho phép → vi phạm quy định tần số.

---

## 2. Cơ chế

### 2.1 Hằng số khung

`scripts/rfid_hardware_bridge.py:93-108`:

| Hằng | Giá trị | Ý nghĩa |
| :--- | :--- | :--- |
| `HOPELAND_FRAME_HEAD` | `0xAA` | Byte mở đầu |
| `HOPELAND_MT_CONFIG` | `0x01` | Message type: cấu hình |
| `HOPELAND_MT_TAG_UPLOAD` | `0x12` | Message type: đầu đọc tự đẩy tag |
| `HOPELAND_MT_OPERATION` | `0x02` | Message type: thao tác |
| `HOPELAND_MID_QUERY_READER_INFO` | `0x00` | Hỏi thông tin máy |
| `HOPELAND_MID_CONFIGURE_POWER` | `0x01` | Đặt công suất |
| `HOPELAND_MID_QUERY_POWER` | `0x02` | Hỏi công suất |
| `HOPELAND_MID_CONFIGURE_RF_BAND` | `0x03` | Đặt vùng tần |
| `HOPELAND_MID_QUERY_RF_BAND` | `0x04` | Hỏi vùng tần |
| `HOPELAND_MID_READ_EPC` | `0x10` | Đọc EPC |
| `HOPELAND_MID_STOP` | `0xFF` | Dừng |
| `HOPELAND_TLV_RSSI` | `1` | TLV id cho RSSI |
| `HOPELAND_TLV_TID` | `3` | TLV id cho TID |
| `HOPELAND_TLV_ANTENNA` | `6` | TLV id cho anten |
| `HOPELAND_MAX_FRAME_PAYLOAD` | `4096` | Giới hạn payload |

### 2.2 Bảng vùng tần Hopeland

`rfid_hardware_bridge.py:114-124`:

| Mã | Tên | Dải (MHz) |
| :--- | :--- | :--- |
| 0 | GB1 | 920.0 – 925.0 |
| 1 | GB2 | 840.0 – 845.0 |
| 2 | GB3 | 840.0 – 845.0 |
| 3 | FCC | 902.0 – 928.0 |
| 4 | ETSI | 866.0 – 868.0 |
| 5 | JP | 916.8 – 920.4 |
| 6 | TW | 922.25 – 927.75 |
| 7 | INA | 923.125 – 925.125 |
| 8 | RUS | 866.6 – 867.4 |

**Comment quan trọng** (`:110-113`): "KHÔNG có vùng nào trong bảng công khai phủ đúng dải hợp quy Việt Nam 918–923 MHz. Nhà cung cấp khẳng định máy giao VN chạy 918,4–923 MHz → mã vùng thực tế phải đọc từ máy (`RFID_S130L_RF_REGION`) chứ không được đoán."

### 2.3 Dải hợp quy Việt Nam

`rfid_hardware_bridge.py:126-132`:

| Hằng | Giá trị | Nguồn pháp lý (theo comment) |
| :--- | :--- | :--- |
| `VN_RF_BAND_MHZ` | `(918.0, 923.0)` | Thông tư 46/2016/TT-BTTTT, sửa bởi 18/2018/TT-BTTTT, hợp nhất tại 08/2021/TT-BTTTT |
| `VN_MAX_ERP_MW` | `500.0` | Cùng nguồn |
| `DEFAULT_ANTENNA_GAIN_DBI` | `9.0` | `[CẦN XÁC NHẬN]` — không rõ anten thực tế |
| `S130L_HARDWARE_POWER_RANGE_DBM` | `(7, 30)` | `[CẦN XÁC NHẬN]` — không rõ nguồn |

### 2.4 `max_conducted_power_dbm()` — tính công suất tối đa

`rfid_hardware_bridge.py:135-146`:

```
erp_dbm = 10 * log10(500) = 26.99 dBm
gain_dbd = 9.0 - 2.15 = 6.85 dBd
max_conducted = floor(26.99 - 6.85) = 20 dBm
```

Docstring xác nhận: "Với 500 mW ERP (26.99 dBm ERP) và ăng-ten 9 dBi (6.85 dBd) → 20 dBm conducted."

### 2.5 `region_covers_vn_band()`

`rfid_hardware_bridge.py:149-155`: `True` nếu `low <= 918.0` **và** `high >= 923.0`.

**Kết quả đo trực tiếp** (`python -c "import rfid_hardware_bridge as b; ..."`, 2026-12-11):

| Mã | Tên | Dải (MHz) | Phủ 918–923? |
| ---: | :--- | :--- | :--- |
| 0 | GB1 | 920.0 – 925.0 | ❌ (không phủ 918) |
| 1 | GB2 | 840.0 – 845.0 | ❌ |
| 2 | GB3 | 840.0 – 845.0 | ❌ |
| **3** | **FCC** | **902.0 – 928.0** | ✅ **duy nhất phủ trọn** |
| 4 | ETSI | 866.0 – 868.0 | ❌ |
| 5 | JP | 916.8 – 920.4 | ❌ |
| 6 | TW | 922.25 – 927.75 | ❌ |
| 7 | INA | 923.125 – 925.125 | ❌ |
| 8 | RUS | 866.6 – 867.4 | ❌ |

→ **1/9 mã vùng phủ dải VN** (mã `3` = FCC). Nhưng FCC là dải Bắc Mỹ, **không** phải dải Việt Nam — phủ về mặt toán học nhưng không có nghĩa là hợp quy. Đây chính là lý do comment `:111-113` nói "phải đọc từ máy chứ không được đoán".

### 2.6 `RfProfile.validate()` — 3 kiểm tra

`rfid_hardware_bridge.py:171-193`:

| # | Kiểm tra | Hành vi | Dòng |
| :--- | :--- | :--- | :--- |
| 1 | `power_dbm` trong `[7, 30]` | Ném `ValueError` | `:174-178` |
| 2 | `power_dbm <= legal_power_cap_dbm` | Ném `ValueError` | `:179-184` |
| 3 | `region_covers_vn_band(region)` | **Cảnh báo** (không ném) | `:185-192` |

Điểm quan trọng: kiểm tra 3 chỉ **cảnh báo**, không chặn — vì không có mã vùng nào hợp lệ.

### 2.7 CRC-16/BUYPASS

`rfid_hardware_bridge.py:269-278`: poly `0x8005`, init `0x0000`, không reflect.

### 2.8 `build_hopeland_frame()`

`rfid_hardware_bridge.py:281-284`: `[0xAA] + [mtype:1B] + [mid:1B] + [len:2B BE] + payload + [crc:2B BE]`.

### 2.9 `_decode_hopeland_tag_payload()`

`rfid_hardware_bridge.py:287-318`:

- `epc_len` 2 byte BE, phải `> 0` và chẵn (`:291-293`).
- EPC = `payload[2:2+epc_len].hex().upper()` (`:294`).
- Bỏ `tag_pc` (2B) + `antenna` (1B) (`:295`).
- Duyệt TLV: `RSSI` (1 byte, có xử lý số âm `raw - 256` nếu `> 127`) (`:301-306`), `TID` (2B size + data) (`:307-311`), `ANTENNA` (1B) (`:312-313`).
- TLV lạ → **dừng an toàn** thay vì đọc rác (`:314-316`).

---

## 3. Lý do chọn

| Quyết định | Lý do có nguồn | Nguồn |
| :--- | :--- | :--- |
| Không đoán mã vùng | Comment: "mã vùng thực tế phải đọc từ máy (RFID_S130L_RF_REGION) chứ không được đoán" | `rfid_hardware_bridge.py:112-113` |
| `RFID_S130L_CONFIGURE_RF` mặc định TẮT | Comment: "bật sau khi đã xác nhận mã vùng thực tế của máy với nhà cung cấp" | `rfid_hardware_bridge.py:599-601` |
| Cảnh báo thay vì chặn khi vùng sai | `[CẦN XÁC NHẬN]` — không có comment; hợp lý vì không mã nào hợp lệ nên chặn sẽ vô hiệu hoá toàn bộ | `rfid_hardware_bridge.py:185-192` |
| CRC-16/BUYPASS | Comment: "CRC-16/BUYPASS (poly 0x8005, init 0x0000, không reflect) dùng cho khung Hopeland" | `rfid_hardware_bridge.py:270` |
| Dừng an toàn khi TLV lạ | Comment: "pid lạ: không biết kích thước -> dừng an toàn thay vì đọc rác" | `rfid_hardware_bridge.py:315` |
| `DEFAULT_ANTENNA_GAIN_DBI = 9.0` | `[CẦN XÁC NHẬN]` — không rõ anten thực tế của bến | `rfid_hardware_bridge.py:131` |
| `S130L_HARDWARE_POWER_RANGE_DBM = (7, 30)` | `[CẦN XÁC NHẬN]` — không rõ nguồn | `rfid_hardware_bridge.py:132` |

---

## 4. Ràng buộc và bẫy

| Bẫy | Nội dung | Nguồn |
| :--- | :--- | :--- |
| `PITFALL-EDGE-02` | Vendor S130L **không cung cấp protocol docs**, không nhận trả hàng → mọi hằng số khung là suy đoán từ thư viện `hrp` | `known-pitfalls.md` (edge) |
| Không mã vùng nào đúng dải VN | Chỉ mã `3` (FCC 902–928) phủ trọn 918–923 về mặt toán học, nhưng FCC là dải Bắc Mỹ — **không** phải hợp quy VN. 8/9 mã còn lại không phủ | `rfid_hardware_bridge.py:114-124,149-155`; đo trực tiếp 2026-12-11 |
| `RFID_S130L_CONFIGURE_RF=0` | Mặc định TẮT → máy chạy cấu hình xuất xưởng, có thể không đúng dải VN | `rfid_hardware_bridge.py:601` |
| `power_dbm = 20` mặc định | Đúng bằng giới hạn pháp lý với anten 9 dBi; nếu anten thực tế > 9 dBi thì **vượt** | `rfid_hardware_bridge.py:603,135-146` |
| `antenna_gain_dbi` không đo | Nếu anten thực tế 12 dBi, công suất hợp lệ chỉ ~17 dBm nhưng code vẫn cho 20 | `rfid_hardware_bridge.py:131`; `[CẦN XÁC NHẬN]` |
| RSSI 1 byte | `raw_rssi - 256` nếu `> 127` — chỉ đúng nếu firmware dùng signed 8-bit | `rfid_hardware_bridge.py:306`; `[CẦN XÁC NHẬN]` |
| TLV lạ dừng | Nếu firmware mới thêm TLV, RSSI có thể bị mất | `rfid_hardware_bridge.py:314-316` |
| `HOPELAND_MAX_FRAME_PAYLOAD = 4096` | Chưa thấy nơi kiểm tra giới hạn này khi build frame | `rfid_hardware_bridge.py:108`; `[CẦN XÁC NHẬN]` |

---

## 5. Dẫn chứng

| Hạng mục | Giá trị | Nguồn |
| :--- | :--- | :--- |
| Test RF profile | `test_rfid_driver_transport.py` (một phần) | `scripts/test_rfid_driver_transport.py` |
| Số mã vùng | 9 | `rfid_hardware_bridge.py:114-124` |
| Số mã vùng phủ dải VN (toán học) | **1** (mã `3` = FCC 902–928) | đo trực tiếp `region_covers_vn_band()` 2026-12-11 |
| Số mã vùng hợp quy VN | **0** — FCC không phải dải VN | `rfid_hardware_bridge.py:111-113` |
| Dải VN | 918.0 – 923.0 MHz | `rfid_hardware_bridge.py:129` |
| ERP tối đa | 500 mW | `rfid_hardware_bridge.py:130` |
| Công suất conducted tối đa (9 dBi) | 20 dBm | `rfid_hardware_bridge.py:142` |
| Dải công suất phần cứng | 7 – 30 dBm | `rfid_hardware_bridge.py:132` |
| CRC | CRC-16/BUYPASS, poly `0x8005` | `rfid_hardware_bridge.py:270` |
| Số TLV hỗ trợ | 3 (RSSI, TID, antenna) | `rfid_hardware_bridge.py:105-107` |

---

## 6. Giới hạn

1. **Chưa đọc được mã vùng thực tế từ máy** — `PITFALL-EDGE-02` ghi vendor không cung cấp tài liệu. `[CẦN XÁC NHẬN]`
2. **Chưa xác nhận** anten thực tế là 9 dBi. `[CẦN XÁC NHẬN]`
3. **Chưa xác nhận** `S130L_HARDWARE_POWER_RANGE_DBM = (7, 30)` có đúng datasheet. `[CẦN XÁC NHẬN]`
4. **Chưa kiểm chứng** CRC-16/BUYPASS đúng với firmware S130L thật. `[CẦN XÁC NHẬN]`
5. **Chưa xác nhận** RSSI là signed 8-bit. `[CẦN XÁC NHẬN]`
6. **Chưa có test** cho `build_hopeland_frame` + `_decode_hopeland_tag_payload` round-trip với dữ liệu thật. `[CẦN XÁC NHẬN]`
