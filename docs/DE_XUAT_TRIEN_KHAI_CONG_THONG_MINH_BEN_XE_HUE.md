# PHƯƠNG ÁN THỰC THI: NÂNG CẤP TỰ ĐỘNG HÓA CỔNG CHÍNH BẾN XE HUẾ

> ⚠️ **TÀI LIỆU ĐÃ LỖI THỜI (SUPERSEDED) — CHỈ GIỮ ĐỂ THAM KHẢO LỊCH SỬ.**
> Phương án này chọn **ZKTeco UHF1-5E** (865–868 / 902–928 MHz) — **không còn dùng**. Thiết bị đã chốt và mua là **Hopeland S130L bản TCP/IP (RJ45)**, dải **918,4–923 MHz theo Thông tư 08/2021/TT-BTTTT**.
> Tài liệu hiện hành: [`DE_XUAT_RFID_THUAT_TOAN_VA_LO_TRINH_31_12.md`](./DE_XUAT_RFID_THUAT_TOAN_VA_LO_TRINH_31_12.md) và [`../ARCHITECTURE.md`](../ARCHITECTURE.md).

**Dự án:** Hệ thống Bến xe Thông minh Nhận diện Phương tiện Không Dừng (PoC)  
**Địa điểm:** Cổng chính Bến xe khách phía Nam – 57 An Dương Vương, TP. Huế  
**Đơn vị phối hợp:** Công ty Cổ phần Bến xe Huế & Nhóm phát triển hệ thống  

---

### 1. MỤC TIÊU CỐT LÕI
* **Tận dụng 100% Barie hiện hữu:** Không cần đầu tư 22 triệu đồng mua trụ barie mới; thông minh hóa hệ thống cơ điện sẵn có tại cổng chính.
* **Tự động hóa không dừng:** Xe khách đến cổng $\rightarrow$ Camera AI đọc biển số + Ăng-ten UHF quét tem dán kính $\rightarrow$ Cần barie tự động nâng trong $\le 1.5\text{ giây}$.
* **An toàn tuyệt đối (Fail-Safe):** Nút bấm tay và remote của nhân viên bảo vệ vẫn giữ nguyên tác dụng song song, can thiệp thủ công bất cứ lúc nào.

---

### 2. SƠ ĐỒ VẬN HÀNH TỰ ĐỘNG TỐI THIỂU

```
             [Xe Khách Tiến Vào Làn Cổng (3 - 5m)]
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
 [ĐẦU ĐỌC RFID UHF]                              [CAMERA IP HIỆN HỮU]
 Quét tem dán kính lái                          Nhận diện biển số trước
        │                                               │
        └───────────────────────┬───────────────────────┘
                                │ (Đẩy dữ liệu mạng LAN)
                                ▼
                  [MÁY TÍNH BỐT BẢO VỆ]
        Đối soát dữ liệu: Xe hợp lệ / Đã trừ ví điện tử
                                │
                                ▼ (Lệnh đóng mạch 0.5s qua USB)
                 [MODULE RELAY TỰ ĐỘNG (~80k)]
                                │
                                ▼ (Tiếp điểm khô song song nút bấm)
               [BARIE CỔNG CHÍNH TỰ ĐỘNG NÂNG 90°]
```

---

### 3. BẢNG DỰ TOÁN THIẾT BỊ MUA SẮM (TỐI THIỂU CHO ĐỢT THỬ NGHIỆM)

| STT | Thiết bị & Quy cách kỹ thuật | SL | Đơn giá ước tính | Thành tiền | Ghi chú kỹ thuật |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **1** | **Đầu đọc thẻ RFID UHF ZKTeco UHF1-5E**<br>• Tầm quét: $3\text{ m} - 5\text{ m}$<br>• Tần số: 865–868MHz / 902–928MHz (EPC Gen 2)<br>• Chuẩn kháng nước ngoài trời: IP66<br>• Cổng giao tiếp: **TCP/IP (mạng LAN RJ45)** hoặc **USB** | 01 bộ | 4.200.000 đ | 4.200.000 đ | **Quan trọng:** Lấy bản có cổng TCP/IP hoặc USB (không lấy bản chỉ có cổng Wiegand). |
| **2** | **Tem nhãn RFID UHF dán kính lái (Alien H3)**<br>• Dạng decal trong dán mặt trong kính chắn gió<br>• Tần số đồng bộ chuẩn 860–960MHz | 30 tem | 5.000 đ | 150.000 đ | Dán thử nghiệm trên các xe khách và xe nội bộ bến xe. |
| **3** | **Module USB Relay 1 kênh kích mở Barie**<br>• Giao tiếp USB máy tính, đóng tiếp điểm khô nút bấm | 01 cái | 80.000 đ | 80.000 đ | Nhóm kỹ thuật tự chuẩn bị và đem đến đấu nối. |
| **4** | **Vật tư phụ:** Dây mạng CAT6 ngoài trời (15m), nguồn 12V-2A | Trọn gói | 150.000 đ | 150.000 đ | Mua sẵn tại TP. Huế. |
| **TỔNG** | **TOÀN BỘ CHI PHÍ THIẾT BỊ THỬ NGHIỆM** | | | **~4.580.000 đ** | *(Tiết kiệm hơn 17 triệu so với mua barie mới)* |

---

### 4. PHƯƠNG ÁN CUNG ỨNG & THỜI GIAN NHẬN HÀNG HỎA TỐC

* **Đơn vị cung ứng có sẵn hàng tại Miền Trung:**  
  * **Công ty SmartID – Chi nhánh Đà Nẵng**  
  * *Địa chỉ:* Số 24 Trần Văn Giáp, Q. Hải Châu, TP. Đà Nẵng  
  * *Hotline đặt hàng:* **0904.190.900** hoặc **0925.822.888** (Website: `smartid.com.vn`)  
* **Phương thức nhận hàng:**  
  * Đặt hàng buổi sáng $\rightarrow$ Gửi theo xe khách Phương Trang hoặc xe buýt Đà Nẵng – Huế.  
  * **Sau 2 – 3 tiếng**, hàng về thẳng Bến xe khách phía Nam Huế để bàn giao lắp đặt ngay trong ngày.

---

### 5. KẾ HOẠCH PHỐI HỢP THI CÔNG TẠI BỐT BẢO VỆ (1 BUỔI LÀM VIỆC)

1. **Phía Bến xe:**  
   * Cung cấp vị trí gá ăng-ten trên cột cổng (độ cao $2.0\text{ m} - 2.2\text{ m}$, hướng đón xe).  
   * Hỗ trợ kéo 01 đường dây mạng CAT6 từ cột ăng-ten vào máy tính bốt bảo vệ.
2. **Phía Nhóm Kỹ thuật Phần mềm:**  
   * Cài đặt phần mềm điều khiển, cấu hình nhận dạng Camera và Đầu đọc RFID.  
   * Đấu nối 2 sợi dây tín hiệu từ Module Relay vào nút bấm mở barie bàn của bảo vệ.  
   * Dán tem chip lên 3 – 5 xe ô tô và tiến hành test-drive chạy qua cổng thực tế.
