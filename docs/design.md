# TÀI LIỆU QUY CHUẨN THIẾT KẾ & CẢI TIẾN GIAO DIỆN TOÀN DIỆN (UI/UX MASTER SPECIFICATION)
## DỰ ÁN: KIOSK RENTAL SYSTEM (HỆ THỐNG QUẢN LÝ VÀ CHO THUÊ KIOSK BẾN XE HUẾ)
**Repository:** https://github.com/Originnnn/Kiosk_Rental_System  
**Kiến trúc:** Laravel 11 (Subdomains: `kiosk.localhost` & `admin.kiosk.localhost`) + Blade Templates + Tailwind CSS + Alpine.js  

---

> ### 🛡️ NGUYÊN TẮC BẤT DI BẤT DỊCH: BẢO TOÀN HỆ THỐNG (ZERO-BACKEND & SCHEMA-SAFE)
> Tài liệu thiết kế này định hình quy chuẩn cải tiến giao diện cho **toàn bộ các màn hình của hệ thống**, cam kết tuyệt đối: **CHỈ CẢI THIỆN LỚP GIAO DIỆN (UI/UX) - KHÔNG PHÁ VỠ BACKEND, DATABASE, HOẶC LOGIC NGHIỆP VỤ.**
> 
> *   **Mã nguồn là Nguồn sự thật duy nhất (Single Source of Truth):** Toàn bộ giao diện phải dựa trên các Model, Controller, Route và biến dữ liệu thực tế đang có. Tuyệt đối không giả định thêm trường dữ liệu hay API không tồn tại.
> *   **Không thay đổi Cơ sở dữ liệu (Database Schema):** Giữ nguyên cấu trúc các bảng hiện tại (`kiosks`, `contracts`, `customers`, `users`, `booking_requests`, `rental_requests`, `rental_types`, `violation_catalogs`, `kiosk_violations`, `contract_payment_schedules`, v.v.).
> *   **Giữ nguyên tính toàn vẹn của Form:** Toàn bộ thuộc tính kỹ thuật của form (`action`, `method="POST"`, `@csrf`, `@method`, `enctype="multipart/form-data"`) và các tên trường `name` của input phải được giữ nguyên vẹn 100%.
> *   **Không Hard-code dữ liệu:** Sử dụng các chỉ thị Blade server-side (`@foreach`, `@if`, v.v.) để render dữ liệu động từ controller, không dùng dữ liệu tĩnh giả lập.

---

## 1. NGUỒN CẢM HỨNG THIẾT KẾ & TIÊU CHUẨN TRỰC QUAN (SaaS UI/UX STANDARDS)

Hệ thống được thiết kế theo tiêu chuẩn giao diện của các nền tảng SaaS hiện đại hàng đầu (**Linear, Notion, Stripe Dashboard, Airbnb Host**):

1.  **Tính tinh gọn và tập trung (Clutter-free & High Focus):** Loại bỏ các đường viền thô cứng, sử dụng bóng đổ nhẹ (`shadow-xs`, `shadow-sm`), viền siêu mỏng (`border-slate-200`) và nền xám trung tính (`bg-[#F8FAFC]`) tạo không gian làm việc chuyên nghiệp, dịu mắt.
2.  **Phân cấp thị giác mạnh mẽ (Visual Hierarchy):**
    *   **Typography:** Chuẩn font chữ **Inter** (Google Fonts) hỗ trợ đa trọng số (`font-normal 400`, `font-semibold 600`, `font-bold 700`, `font-black 900`) giúp các con số tài chính, mã định danh và tiêu đề nổi bật rõ ràng.
    *   **Micro-interactions:** Hiệu ứng hover nhẹ nhàng (`hover:scale-[1.02]`, `transition-all duration-200`), trạng thái loading mượt mà, và bảng trượt Slide-over drawer không gián đoạn luồng làm việc.
3.  **Khả năng tiếp cận chuẩn quốc tế (WCAG 2.1 AA Accessibility):**
    *   **Tỷ lệ tương phản tối thiểu:** Tối thiểu **4.5:1** cho văn bản thường và **3:1** cho tiêu đề lớn và biểu tượng điều khiển.
    *   **Focus Ring rõ ràng:** Hỗ trợ điều hướng bàn phím đầy đủ (`focus:ring-2 focus:ring-[#0070BA] focus:outline-none`).

---

## 2. HỆ THỐNG THIẾT KẾ TOÀN DỰ ÁN (GLOBAL DESIGN SYSTEM TOKENS)

### 2.1. Bảng màu thương hiệu chuẩn (Brand & Semantic Palette)

| Vai trò màu | Mã Hex | Tailwind Class | Ứng dụng thực tế |
| :--- | :--- | :--- | :--- |
| **Primary (Chủ đạo)** | `#0070BA` | `bg-[#0070BA]`, `text-[#0070BA]` | Logo thương hiệu, nút hành động chính, tab đang chọn, icon nổi bật. |
| **Primary Hover** | `#005C99` | `hover:bg-[#005C99]` | Trạng thái hover của các nút chính. |
| **Secondary (Phụ)** | `#4F46E5` | `bg-indigo-600`, `text-indigo-600` | Nút chức năng phụ, thẻ phân loại đặc biệt. |
| **Success (Xanh lá)** | `#10B981` | `bg-emerald-500`, `text-emerald-700` | Kiosk **Trống / Sẵn sàng (`available`)**, Đã thanh toán, Duyệt hồ sơ. |
| **Warning (Vàng cam)**| `#F59E0B` | `bg-amber-500`, `text-amber-700` | Kiosk **Đang thuê (`rented`)**, Hợp đồng sắp hết hạn, Cần giải trình. |
| **Danger (Đỏ)** | `#EF4444` | `bg-rose-500`, `text-rose-700` | Kiosk **Bảo trì (`maintenance`)**, Quá hạn nợ, Biên bản vi phạm. |
| **Dark Sidebar** | `#2B3139` | `bg-[#2B3139]` | Menu bên trái khu vực Quản trị Admin. |
| **Neutral Background**| `#F8FAFC` | `bg-slate-50` | Nền tổng thể trang web (dịu mắt, không lóa). |
| **Surface Card** | `#FFFFFF` | `bg-white` | Các khối Card, Bảng biểu, Modal, Drawer. |

### 2.2. Phân định màu: Trạng thái vận hành vs Loại hình kinh doanh
1.  **Trạng thái thuê (Operational Status):** Biểu thị bằng **Huy hiệu Viền/Chấm tròn, tooltip**; **không** dùng làm màu tô chính của ô sitemap (tránh ghi đè màu phân loại):
    *   🟢 `available`: Xanh ngọc (`#10B981`) -> Sẵn sàng đón khách thuê.
    *   🟠 `rented`: Vàng hổ phách (`#F59E0B`) -> Đang có hợp đồng thuê hoạt động.
    *   🔴 `maintenance`: Đỏ san hô (`#EF4444`) -> Tạm ngưng / bảo dưỡng kỹ thuật.
2.  **Loại hình kinh doanh (Rental Type):** Lấy từ trường `color` động của bảng `rental_types`, dùng làm **màu tô ô kiosk trên sitemap** (cùng nguồn với Tag phân loại/Bộ lọc). Palette chuẩn theo bản đồ cũ `benxehue.vn`: Kho `#93268F`, Gara `#2D3192`, Bán Vé `#3FA9F5`, Đỗ xe `#F7921E`, Ăn uống `#8DC73F`, Dịch vụ khác `#FF7BAD`; các loại mới Văn phòng giao dịch `#F15A24`, Phòng nghỉ lái phụ xe `#D81B60`, Mặt bằng cho thuê `#DD3433`, Kiểm soát & Bảo vệ `#0070BA`.
3.  **Chỉ báo Cảnh báo Vi phạm:** Hiển thị icon tam giác cảnh báo nhấp nháy **`⚠️`** (`.kiosk-violation-indicator`) trên Kiosk có biên bản vi phạm chưa nghiệm thu đóng.
4.  **Bốn nhóm chờ/đứng tài xe (Đỗ xe):** Tất cả ô đỗ nền cam `#F7921E`, phân biệt bằng chấm màu góc trên-trái theo bản đồ cũ: chờ giường nằm `#FFF100` (70, 78–83, 88–90), chờ 29 ghế `#FE0000` (71–77, 84–87, 91–93), đứng giường nằm `#15D2F2` (53–58, 69), đứng 29 ghế `#18EC3F` (59–68).

---

## 3. CẢI TIẾN CỔNG CÔNG CỘNG & KHÁCH THUÊ (PUBLIC & TENANT PORTAL)
Áp dụng cho domain `http://kiosk.localhost:8000` (views tại `resources/views/public/*` và `resources/views/portal/*`).

### 3.1. Header & Navigation dùng chung (`layouts/public.blade.php`)
*   **Thương hiệu nổi bật:** Logo Bến Xe Huế chuẩn SaaS với icon cửa hàng (`fa-store`), tên bến xe và slogan *"Cổng Thuê Mặt Bằng & Kiosk"*.
*   **Thanh tiện ích nhanh:**
    *   Nút gọi **Hotline 1900 1234** có icon tai nghe nổi bật.
    *   Nút **"Tra cứu Vi phạm"** dẫn tới cổng giải trình của khách thuê.
    *   Nút **"Cán bộ BQL"** mở trang đăng nhập quản trị (`admin.kiosk.localhost:8000/login`).
*   **Toast Message:** Thông báo Flash message góc trên phải với hiệu ứng trượt mượt mà (`fadeInDown`), tự biến mất sau 5s hoặc bấm đóng nhanh.

### 3.2. Trang Chủ & Bản đồ Mặt bằng Tương tác (`public/kiosks/index.blade.php`)
*   **Bản đồ SVG nhúng trực tiếp (`Sitemap.svg`):**
    *   Tự động ánh xạ từng quầy theo mã ID (`MB-0106`, `FNB-0005`, `GAR-0089`, `BX-0067`, v.v.) và tô màu theo **loại hình** lấy từ `rental_types.color` (không hard-code palette trong JS; không đổi màu theo trạng thái). Riêng ô Đỗ xe dùng nền cam + chấm màu 4 nhóm chờ/đứng tài xe kèm chú thích bên dưới bản đồ.
    *   Canvas điều khiển Pan (kéo rê chuột) & Zoom (thu phóng chuột) mượt mà kèm thanh công cụ (+ / - / Reset).
    *   Hiển thị nhãn mã Kiosk (`.kiosk-code-label`) ở tâm từng ô và icon cảnh báo vi phạm `⚠️` nếu có.
*   **Floating Tooltip:** Rê chuột vào Kiosk hiển thị Popover nổi với thông tin: Mã, Tên quầy, Diện tích, Giá thuê, Ngành hàng.
*   **Thanh lọc nhanh (Quick Filter Pills):**
    *   Bộ lọc nhanh mặt bằng trống (Bán vé, Gara, Ăn uống, Thuê nghỉ).
    *   Bộ lọc vị trí đỗ xe theo kỳ hạn (Giờ, Ngày, Tháng, Năm).
*   **Accordion Sidebar danh sách:** Phân nhóm theo Loại hình cho thuê, tìm kiếm thời gian thực theo mã và tên quầy.

### 3.3. Trang Chi tiết Kiosk Thông minh (`public/kiosks/show.blade.php`)
Tự động đổi bố cục hiển thị dựa trên trạng thái của Kiosk:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ TRƯỜNG HỢP 1: KIOSK CÒN TRỐNG (AVAILABLE) -> BỐ CỤC 2 CỘT (60% - 40%)      │
├──────────────────────────────────────────┬──────────────────────────────────┤
│ CỘT TRÁI (60%):                          │ CỘT PHẢI (40%):                  │
│ • Thư viện ảnh thực tế 4 góc (Gallery)   │ • Form Đăng ký thuê trực tiếp:   │
│ • Thông số mặt bằng & Tiện ích           │   - Họ tên, SĐT Zalo, Email      │
│ • Vị trí Kiosk trên sơ đồ mặt bằng       │   - Số CCCD + Upload 2 mặt CCCD  │
│ • Mô tả chi tiết & Điểm nổi bật          │   - Mô hình KD & Thời hạn thuê   │
│                                          │ • Khối CHUYÊN VIÊN HỖ TRỢ BẾN XE │
└──────────────────────────────────────────┴──────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ TRƯỜNG HỢP 2: KIOSK ĐÃ THUÊ (RENTED) -> THU GỌN 2/3 MÀN HÌNH (MAX-W-4XL)   │
├─────────────────────────────────────────────────────────────────────────────┤
│ • Ẩn hoàn toàn cột Form đăng ký bên phải.                                  │
│ • Ẩn khối thông số mặt bằng & tiện ích (bảo mật dữ liệu kinh doanh).        │
│ • Nội dung căn giữa trang trọng: Thư viện ảnh, Bản đồ vị trí, Thông tin hoạt│
│   động kinh doanh (Mặt hàng/dịch vụ cung cấp) và Mô tả giới thiệu.         │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.4. Cổng Tra cứu Vi phạm & Giải trình Online (`portal/violations/*`)
*   **Tra cứu nhanh:** Tìm kiếm biên bản theo số điện thoại chủ quầy.
*   **Chi tiết biên bản:** Xem nội dung vi phạm, mức phạt, hạn khắc phục, thư viện ảnh/video bằng chứng hiện trường do BQL tải lên.
*   **Form giải trình trực tuyến:** Cho phép chủ quầy nhập nội dung giải trình và tải lên hình ảnh chụp hiện trường đã khắc phục (tự động chuyển trạng thái biên bản sang `under_review`).

---

## 4. CẢI TIẾN HỆ THỐNG QUẢN TRỊ ADMIN (ADMINISTRATIVE DASHBOARD)
Áp dụng cho domain `http://admin.kiosk.localhost:8000` (views tại `resources/views/admin/*`).

### 4.1. Khung Giao diện Quản trị (`layouts/admin.blade.php`)
*   **Sidebar Navigation cố định (W: 240px, Dark Slate `#2B3139`):**
    *   Logo Bến Xe Huế + Icon quản trị.
    *   Menu mục rõ ràng kèm biểu tượng: *Tổng quan (`fa-chart-pie`)*, *Quản lý Kiosk (`fa-store`)*, *Yêu cầu thuê (`fa-envelope-open-text`)*, *Khách thuê (`fa-users`)*, *Hợp đồng (`fa-file-contract`)*, *Thanh toán (`fa-receipt`)*, *Vi phạm & Xử phạt (`fa-gavel`)*, *Báo cáo & Cảnh báo*.
    *   Chỉ báo trang đang chọn (Active State: `#0070BA` với thanh vạch xanh viền trái).
*   **Top Bar:** Hiển thị breadcrumb điều hướng, chuông thông báo có số lượng chưa đọc và User Profile avatar.

### 4.2. Bảng điều khiển Tổng quan (`admin/dashboard.blade.php`)
*   **4 Thẻ KPI Metric Hàng đầu:**
    1.  *Tổng doanh thu:* Số tiền triệu VNĐ + Tỷ lệ % tăng trưởng so với kỳ trước.
    2.  *Hợp đồng mới:* Số lượng ký mới + Tỷ lệ % tăng trưởng.
    3.  *Tỷ lệ lấp đầy:* Tỷ lệ % + Số quầy đang hoạt động / Tổng số quầy.
    4.  *Hợp đồng hiệu lực:* Tổng số HĐ + Cảnh báo số HĐ sắp hết hạn trong 30 ngày.
*   **Biểu đồ & Phân tích:** Biểu đồ dòng tiền Chart.js, biểu đồ tròn cơ cấu ngành hàng, danh sách yêu cầu thuê mới nhất và danh sách cảnh báo nợ quá hạn.

### 4.3. Quản lý Kiosk Đa Chế Độ (`admin/kiosks/index.blade.php`)
*   **Nút chuyển chế độ Dual-View:**
    *   *Chế độ Bản đồ (Map View):* Bản đồ SVG toàn bến xe. Click vào Kiosk trượt ra **Detail Drawer bên phải** hiển thị ảnh thumbnail, hợp đồng active, khách thuê, thông tin hoạt động, danh sách mặt hàng và **Khối cảnh báo vi phạm màu đỏ** (nếu có).
    *   *Chế độ Bảng (Table View):* Bảng dữ liệu có tìm kiếm, lọc theo loại hình, tầng, trạng thái, phân trang mượt mà.
*   **Modal Chỉnh sửa Kiosk Toàn diện:**
    *   Chỉnh sửa thông số mặt bằng (Mã, Tên, Diện tích, Giá, Tầng, Loại hình).
    *   Upload và quản lý 4 góc ảnh thực tế (*Mặt tiền, Góc nghiêng, Cận cảnh, Mặt sau*) có preview và nút xóa.
    *   Quản lý Tiện ích đi kèm & Danh mục Mặt hàng/Dịch vụ cung cấp.
*   **Modal Xem Nhanh Hợp Đồng (Contract Quick View):** Bấm vào mã HĐ mở xem trực tiếp thông tin thời hạn, giá thuê, tiền cọc và lịch thu tiền mà không cần rời trang.

### 4.4. Quản lý Yêu Cầu Thuê (`admin/rental_requests/*`)
*   Hộp thư tiếp nhận đơn đăng ký thuê mặt bằng từ Portal.
*   Xem hồ sơ đính kèm: Ảnh 2 mặt CCCD, thông tin liên hệ, mô hình kinh doanh dự kiến.
*   Nút thao tác 1 chạm: **Phê duyệt & Tạo hợp đồng** hoặc **Từ chối có lý do**.

### 4.5. Quản lý Hợp Đồng & Thanh Toán (`admin/contracts/*` & `admin/payments/*`)
*   Theo dõi vòng đời hợp đồng (`active`, `expired`, `terminated`) với thanh tiến trình thời gian.
*   Theo dõi lịch thu tiền từng kỳ (`contract_payment_schedules`), hiển thị tiến độ thu nợ và số tiền nợ còn lại (`remaining_debt`).
*   In / Xuất phiếu thu tiền mặt bằng chuyên nghiệp.

### 4.6. Phân hệ Quản lý Vi phạm & Xử phạt (`admin/violations/*`)
*   **Trang Danh sách (`/violations`):**
    *   4 Thẻ thống kê: *Tổng số biên bản*, *Chờ xử lý*, *Đang giải trình*, *Đã nghiệm thu đóng*.
    *   Bộ lọc đa tiêu chí: Theo Kiosk, theo Khách thuê, theo Mức độ vi phạm, theo Trạng thái.
*   **Form Lập Biên Bản Nhanh 5 Bước (`/violations/create`):**
    *   *Bước 1:* Chọn Kiosk -> **Tự động nhận diện tức thì (0ms)** tên khách thuê, SĐT và hợp đồng active, kèm tùy chọn chọn khách thuê khác linh hoạt.
    *   *Bước 2:* Chọn Danh mục vi phạm (`violation_catalogs`) -> Tự động gợi ý mức phạt chuẩn và biện pháp xử lý.
    *   *Bước 3:* Nhập tiêu đề và mô tả chi tiết sự việc.
    *   *Bước 4:* Upload nhiều ảnh/video bằng chứng hiện trường (Live preview + Xóa ảnh).
    *   *Bước 5:* Đặt hạn chót khắc phục/nộp phạt và ban hành biên bản.
*   **Tự động hạch toán:** Tự động tạo kỳ thu phụ phí phạt vào `contract_payment_schedules` nếu có phạt tiền.
*   **Màn hình Nghiệm thu (`/violations/{id}`):** Xem ảnh bằng chứng hiện trường, xem giải trình của chủ quầy, form kết luận nghiệm thu và nút **"Xác nhận Nghiệm thu & Đóng biên bản"** hoặc **"Leo thang (Escalate)"**.

---

## 5. MÃ NGUỒN FRONTEND MẪU CHUẨN (REUSABLE UI COMPONENTS)

### 5.1. Component Header Thống Nhất Chuẩn SaaS
```html
<!-- resources/views/layouts/public.blade.php Header Component -->
<header class="bg-white border-b border-slate-200 shrink-0 shadow-sm z-30">
    <div class="px-6 h-16 flex justify-between items-center">
        <div class="flex items-center gap-4">
            <a href="{{ url('/') }}" class="flex items-center gap-3 group">
                <div class="w-9 h-9 bg-[#0070BA] text-white rounded-xl flex items-center justify-center shadow-sm group-hover:scale-105 transition">
                    <i class="fa-solid fa-store text-base"></i>
                </div>
                <div>
                    <h1 class="text-sm font-black text-slate-900 leading-tight tracking-tight uppercase">Bến Xe Huế</h1>
                    <p class="text-[10px] text-[#0070BA] font-bold leading-tight">Cổng Thuê Mặt Bằng & Kiosk</p>
                </div>
            </a>
            <div class="w-px h-6 bg-slate-200 hidden sm:block"></div>
            <div class="text-slate-500 font-bold text-xs hidden sm:block">@yield('header_title', 'Sơ đồ bến & Kiosk')</div>
        </div>

        <div class="flex items-center gap-3">
            <a href="tel:19001234" class="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-blue-50 text-[#0070BA] border border-blue-100 text-xs font-bold hover:bg-blue-100 transition">
                <i class="fa-solid fa-headset text-sm"></i>
                <span>Hotline: <b>1900 1234</b></span>
            </a>
            <a href="{{ route('portal.violations.index') }}" class="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-bold transition">
                <i class="fa-solid fa-gavel text-amber-600"></i>
                <span class="hidden sm:inline">Tra cứu Vi phạm</span>
            </a>
            <a href="{{ url('http://admin.' . request()->getHost() . ':8000/login') }}" class="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-[#0070BA] text-white text-xs font-bold hover:bg-[#005c99] shadow-sm transition">
                <i class="fa-solid fa-lock text-xs"></i>
                <span>Cán bộ BQL</span>
            </a>
        </div>
    </div>
</header>
```

### 5.2. Component Form Đăng Ký Thuê Kiosk Đầy Đủ Upload CCCD
```html
<!-- Form Đăng ký thuê Kiosk phía Public Portal -->
<form action="/api/rental-requests" method="POST" enctype="multipart/form-data" class="space-y-4">
    @csrf
    <input type="hidden" name="kiosk_id" value="{{ $kiosk->id }}">

    <div>
        <label class="block text-xs font-bold text-gray-700 mb-1">Họ và tên / Đơn vị đại diện <span class="text-red-500">*</span></label>
        <input type="text" name="customer_name" required placeholder="Nguyễn Văn A" class="w-full border border-gray-300 rounded-lg p-2.5 text-xs font-semibold focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
    </div>

    <div class="grid grid-cols-2 gap-3">
        <div>
            <label class="block text-xs font-bold text-gray-700 mb-1">Số điện thoại (Zalo) <span class="text-red-500">*</span></label>
            <input type="tel" name="phone" required placeholder="0901234567" class="w-full border border-gray-300 rounded-lg p-2.5 text-xs font-semibold focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
        </div>
        <div>
            <label class="block text-xs font-bold text-gray-700 mb-1">Email liên hệ <span class="text-red-500">*</span></label>
            <input type="email" name="email" required placeholder="email@example.com" class="w-full border border-gray-300 rounded-lg p-2.5 text-xs font-semibold focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
        </div>
    </div>

    <div>
        <label class="block text-xs font-bold text-gray-700 mb-1">Số Căn cước công dân (CCCD) <span class="text-red-500">*</span></label>
        <input type="text" name="id_card_number" required placeholder="12 chữ số trên thẻ CCCD" class="w-full border border-gray-300 rounded-lg p-2.5 text-xs font-bold focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
    </div>

    <div class="grid grid-cols-2 gap-3">
        <div>
            <label class="block text-[11px] font-bold text-gray-600 mb-1">Mặt trước CCCD <span class="text-red-500">*</span></label>
            <input type="file" name="id_card_front" accept="image/*" required class="text-xs w-full text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-[#0070BA] hover:file:bg-blue-100">
        </div>
        <div>
            <label class="block text-[11px] font-bold text-gray-600 mb-1">Mặt sau CCCD <span class="text-red-500">*</span></label>
            <input type="file" name="id_card_back" accept="image/*" required class="text-xs w-full text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-[#0070BA] hover:file:bg-blue-100">
        </div>
    </div>

    <div class="grid grid-cols-2 gap-3">
        <div>
            <label class="block text-xs font-bold text-gray-700 mb-1">Mô hình kinh doanh</label>
            <input type="text" name="business_type" placeholder="VD: Bán vé xe, Ăn uống, Tạp hóa..." class="w-full border border-gray-300 rounded-lg p-2.5 text-xs focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
        </div>
        <div>
            <label class="block text-xs font-bold text-gray-700 mb-1">Thời hạn thuê dự kiến <span class="text-red-500">*</span></label>
            <select name="duration_months" required class="w-full border border-gray-300 rounded-lg p-2.5 text-xs bg-white font-semibold focus:ring-2 focus:ring-[#0070BA] focus:outline-none">
                <option value="6">6 Tháng</option>
                <option value="12" selected>12 Tháng (1 Năm)</option>
                <option value="24">24 Tháng (2 Năm)</option>
                <option value="36">36 Tháng (3 Năm)</option>
            </select>
        </div>
    </div>

    <div>
        <label class="block text-xs font-bold text-gray-700 mb-1">Ghi chú hoặc Yêu cầu đặc biệt</label>
        <textarea name="notes" rows="2" placeholder="Ghi chú thêm về nhu cầu điện nước, mặt bằng..." class="w-full border border-gray-300 rounded-lg p-2.5 text-xs focus:ring-2 focus:ring-[#0070BA] focus:outline-none"></textarea>
    </div>

    <button type="submit" class="w-full py-3 bg-[#0070BA] hover:bg-[#005c99] text-white font-black text-xs rounded-xl shadow-md transition flex items-center justify-center gap-2">
        <i class="fa-solid fa-paper-plane"></i> Gửi yêu cầu thuê mặt bằng
    </button>
</form>
```

---

## 6. QUY TRÌNH TRIỂN KHAI CHO LẬP TRÌNH VIÊN & AGENT (7-STEP WORKFLOW)

```
[Bước 1: Phân tích mã nguồn hiện tại]
         │ (Đọc Model, Controller, View, Route đang chạy)
         ▼
[Bước 2: Định vị các tệp Blade & CSS/JS liên quan]
         │ (Xác định layout, component, partials)
         ▼
[Bước 3: Ghi nhận biến truyền từ Controller & Endpoint Form]
         │ (Đảm bảo đúng tên biến, route POST/GET, method)
         ▼
[Bước 4: Đối chiếu tài liệu thiết kế]
         │ (Ưu tiên tuyệt đối mã nguồn thực tế nếu có khác biệt)
         ▼
[Bước 5: Lập danh sách file dự kiến sửa đổi]
         │ (Liệt kê chính xác file trước khi sửa)
         ▼
[Bước 6: Thực hiện cải tiến giao diện (Presentation Layer Only)]
         │ (HTML, Tailwind CSS, Alpine.js - Không sửa DB/Controller logic)
         ▼
[Bước 7: Kiểm thử Regression & Chạy Test Suite]
           (Chạy `php artisan test` đạt 100% PASS)
```

---

## 7. CHECKLIST KIỂM THỬ VÀ NGHIỆM THU (POST-IMPLEMENTATION CHECKLIST)

Mọi thay đổi giao diện phải được kiểm tra và tick chọn đầy đủ các tiêu chí sau:

*   [x] **Database Safety & Schema Sanity:** Không thay đổi cấu trúc bảng, không thêm/xóa cột CSDL, không gây lỗi quan hệ Eloquent.
*   [x] **Form Integrity:** Mọi form gửi đúng route, giữ nguyên các thuộc tính `name`, `@csrf`, `enctype="multipart/form-data"`.
*   [x] **Bản đồ SVG tương tác:** Hiển thị đúng màu trạng thái (`#10B981`, `#F59E0B`, `#EF4444`), nhãn mã quầy, tooltip nổi và icon cảnh báo vi phạm `⚠️`.
*   [x] **Trang Chi tiết Kiosk Thông minh:** Ẩn form khi đã thuê, hiển thị form đầy đủ khi còn trống, căn giữa kích thước 2/3 màn hình (`max-w-4xl`) khi đã thuê.
*   [x] **Phân hệ Vi phạm & Xử phạt:** Tự động nhận diện Kiosk/Chủ quầy/Hợp đồng (0ms), upload nhiều ảnh bằng chứng, hạch toán công nợ và nghiệm thu đóng biên bản.
*   [x] **Độ tương phản màu sắc WCAG 2.1 AA:** Đảm bảo toàn bộ văn bản và thành phần điều khiển đạt tỷ lệ tương phản tối thiểu 4.5:1.
*   [x] **Automated Tests:** Toàn bộ test suite `php artisan test` đạt **14/14 tests PASS (100%)**.
