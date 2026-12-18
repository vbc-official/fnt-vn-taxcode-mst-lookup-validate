---
name: fnt-vn-taxcode-mst-lookup-validate
description: >-
  Kích hoạt khi: Xây dựng form đăng ký khách hàng B2B, yêu cầu xuất hóa đơn đỏ hoặc hồ sơ đối tác nhà cung cấp. Xây dựng bộ kiểm tra tính hợp lệ Mã số thuế (MST) doanh nghiệp Việt Nam theo thuật toán chữ số kiểm tra (Check Digit) và tích hợp tra cứu thông tin tên công ty, địa chỉ, trạng thái hoạt động có cache. Đầu ra: Hàm validateVietnameseTaxCode(mst) kiểm tra cả Regex 10/13 số và thuật toán Check Digit N10.
---

# Kiểm tra định dạng và tra cứu thông tin Mã số thuế doanh nghiệp tự động

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-vn-taxcode-mst-lookup-validate`

## 1. Khi nào kích hoạt
- Xây dựng form đăng ký khách hàng B2B, yêu cầu xuất hóa đơn đỏ hoặc hồ sơ đối tác nhà cung cấp.
- Cần kiểm tra nhanh MST người dùng nhập có đúng cấu trúc hợp lệ trước khi gọi API tra cứu bên ngoài hoặc gửi sang hệ thống Hóa đơn điện tử.
- Muốn tự động điền (autofill) Tên công ty và Địa chỉ trụ sở khi khách hàng nhập đúng Mã số thuế.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Thông tư 86/2024/TT-BTC (và các văn bản hướng dẫn về đăng ký thuế) quy định cấu trúc Mã số thuế 10 chữ số (doanh nghiệp độc lập) và 13 chữ số (chi nhánh/đơn vị phụ thuộc).
- Thuật toán tính chữ số kiểm tra N10 của Tổng cục Thuế dựa trên bộ trọng số [31, 29, 23, 19, 17, 13, 7, 5, 3] chia lấy dư cho 11.
- Dữ liệu công khai từ Cổng thông tin Quốc gia về đăng ký doanh nghiệp / Tổng cục Thuế hoặc API đối tác (VietQR Tax API, MISA, v.v.).

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Chuỗi Mã số thuế đầu vào** | Chuỗi MST người dùng nhập (có thể chứa khoảng trắng hoặc dấu gạch ngang ở định dạng 10-3). |
| **Nguồn API tra cứu thông tin** | Endpoint tra cứu MST uy tín (ví dụ api.vietqr.io/v2/business/{taxCode} hoặc API nội bộ/nhà cung cấp HĐĐT). |
| **Chính sách Cache & Rate Limit** | Thời gian lưu cache kết quả tra cứu (thường 7-30 ngày cho thông tin tên/địa chỉ) và giới hạn gọi API. |
| **Chính sách xử lý MST chi nhánh** | Cách xử lý khi người dùng nhập MST 13 số dạng 0101234567-001 hoặc 0101234567001. |

## 4. Quy trình thực hiện từng bước
### Bước 1: Làm sạch và chuẩn hóa chuỗi MST đầu vào
  - Loại bỏ khoảng trắng đầu cuối; chuẩn hóa MST 13 số về dạng có dấu gạch ngang chuẩn XXXXXXXXXX-YYY nếu hệ thống yêu cầu.
  - Kiểm tra độ dài: chỉ chấp nhận đúng 10 chữ số hoặc 13 chữ số (10 chữ số + '-' + 3 chữ số từ 001 đến 999).

### Bước 2: Kiểm tra thuật toán chữ số kiểm tra (Check Digit N10)
  - Lấy 9 chữ số đầu tiên nhân lần lượt với bộ trọng số [31, 29, 23, 19, 17, 13, 7, 5, 3] và tính tổng S.
  - Tính chữ số kiểm tra kỳ vọng: checkDigit = 10 - (S % 11); nếu checkDigit === 10 thì MST không hợp lệ (hoặc xử lý theo quy tắc riêng), đối chiếu với chữ số thứ 10.

### Bước 3: Tra cứu thông tin doanh nghiệp có Cache & Circuit Breaker
  - Kiểm tra trong Redis/DB cache theo khóa mst:{taxCode}; nếu có và còn hạn thì trả về ngay để tránh bị rate limit.
  - Nếu cache miss, gọi API tra cứu với timeout <= 3 giây; nếu API ngoài lỗi hoặc quá tải, cho phép người dùng nhập tay tên/địa chỉ công ty chứ không chặn cứng luồng checkout.

### Bước 4: Kiểm tra trạng thái hoạt động của doanh nghiệp
  - Kiểm tra trường trạng thái trả về từ API (ví dụ: Đang hoạt động vs Ngừng hoạt động / Đã đóng mã số thuế).
  - Hiển thị cảnh báo rõ ràng nếu doanh nghiệp đang ngừng hoạt động hoặc tạm nghỉ kinh doanh có thời hạn để kế toán tránh xuất hóa đơn rủi ro.

### Bước 5: Đồng bộ và chuẩn hóa dữ liệu lưu trữ
  - Lưu thông tin tên công ty viết hoa chuẩn xác theo giấy phép đăng ký kinh doanh để dùng cho xuất Hóa đơn điện tử.
  - Cung cấp nút 'Cập nhật lại thông tin từ Thuế' để làm mới cache khi doanh nghiệp mới đổi tên hoặc đổi địa chỉ trụ sở.

## 5. Công thức & Quy tắc kiểm soát
- Regex MST chuẩn: /^\d{10}(-\d{3})?$/ (sau khi trim khoảng trắng).
- Công thức Check Digit N10: weights = [31, 29, 23, 19, 17, 13, 7, 5, 3]; sum = sum(d[i] * weights[i] for i=0..8); expected_d9 = 10 - (sum % 11). Hợp lệ khi expected_d9 === d[9] (và d[9] thuộc 0..9).
- Chi nhánh/đơn vị phụ thuộc (13 số) kế thừa 10 chữ số đầu của doanh nghiệp mẹ, nên phải pass kiểm tra N10 trên 10 số đầu.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Chỉ kiểm tra độ dài 10 hoặc 13 số bằng Regex mà không kiểm tra Check Digit N10, cho phép nhập số bừa bãi như '0000000000' hoặc '1234567890'.
- [!] Chặn cứng người dùng không cho đặt hàng hoặc lưu thông tin khi API tra cứu MST bên thứ ba bị timeout/rate-limit.
- [!] Cache vĩnh viễn thông tin MST mà không có TTL hoặc nút làm mới, dẫn đến xuất hóa đơn theo địa chỉ cũ khi khách hàng vừa chuyển trụ sở.

### Checklist đầu ra bắt buộc
- [ ] Hàm validateVietnameseTaxCode(mst) kiểm tra cả Regex 10/13 số và thuật toán Check Digit N10.
- [ ] Service tra cứu MST có Redis cache (TTL hợp lý) và fallback nhập tay khi API ngoài gián đoạn.
- [ ] Bộ unit test với các MST thật hợp lệ (10 số, 13 số) và các MST sai chữ số kiểm tra.
- [ ] Giao diện hiển thị cảnh báo nếu MST đang ở trạng thái ngừng hoạt động.
