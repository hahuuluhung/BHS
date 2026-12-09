# Frontend BHS – bản đã chỉnh sửa

## 1. Chạy frontend

```bash
npm install
npm run dev
```

Các workspace bác sĩ, điều dưỡng và tiếp tân dùng API Backend BHS để đọc/cập nhật dữ liệu chung; không dùng `localStorage` làm nguồn dữ liệu nghiệp vụ. Cổng người bệnh web và mobile cũng dùng cùng backend. Có thể sao chép `.env.example` thành `.env` để cấu hình máy chạy dự án.

## 2. Tài khoản nhân sự demo

Mật khẩu demo chung: `Pass@123`

| Vai trò | Tên đăng nhập | Mã vai trò | Workspace sau đăng nhập |
|---|---|---|---|
| Bác sĩ | `bs_nguyenminhtuan` | `BS` | `/staff/clinical` |
| Điều dưỡng | `dd_nguyenthihoa` | `DD` | `/staff/care` |
| Tiếp tân | `tt_dinhvankhoa` | `TT` | `/staff/reception` |

Các tài khoản khác được tạo bởi `backend/seed_data.py`.

## 3. Cách điều hướng theo backend

Frontend giữ nguyên cấu trúc phản hồi đăng nhập nhân sự mà Django đang trả về:

```json
{
  "item": {
    "MaTaiKhoan": "NS001",
    "TenDangNhap": "bs_nguyenminhtuan",
    "MaVaiTro": "BS",
    "bacsi": {}
  }
}
```

Điều hướng lấy trực tiếp `item.MaVaiTro`:

- `BS` → workspace bác sĩ, thông tin hồ sơ lấy từ `item.bacsi`.
- `DD` → workspace điều dưỡng, thông tin hồ sơ lấy từ `item.dieuduong`.
- `TT` → workspace tiếp tân, thông tin hồ sơ lấy từ `item.tieptan`.

Cấu hình để gọi API đăng nhập Django:

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

API đăng nhập nhân sự hiện được gọi bằng `POST /TaiKhoanNhanSu/login/` với `TenDangNhap` và `MatKhau`. Danh sách tài khoản nhân sự có kiểm soát quyền ở `GET /TaiKhoanNhanSu/`; chỉ nhân sự đã đăng nhập được xem hồ sơ an toàn, không trả về `MatKhau`.

## 4. Dữ liệu dùng chung và giới hạn tích hợp hiện tại

Tài khoản và dữ liệu bệnh viện mẫu được nạp từ `backend/seed_data.py`. Dữ liệu tạo trong các workspace tiếp tân, điều dưỡng, bác sĩ và cổng người bệnh được lưu vào backend; không cần đồng bộ qua khóa `localStorage`.

`PhienKham.MaLichHen` có thể để trống cho lượt khám trực tiếp. Lịch hẹn tạo một phiên khám khi đặt; check-in sử dụng lại phiên đó. Phiếu tự khai của bệnh nhân là bản nháp cho đến khi điều dưỡng kiểm tra và xác nhận. Điều dưỡng phải xác nhận phiếu trước khi lưu sinh hiệu; bác sĩ chỉ hoàn tất kết luận sau khi có phiếu đã xác nhận và sinh hiệu.

Các trường phiếu tự khai và hồ sơ lâm sàng được giới hạn theo model hiện tại. Những thông tin chi tiết chưa có cột trong model không được suy diễn hoặc lưu tạm bằng các trường giả.

## 5. Luồng làm việc theo từng phiên khám

### Tiếp tân
- Check-in lịch hẹn: sử dụng lại `PhienKham` đã được tạo khi đặt lịch và gắn nhân viên tiếp tân; không tạo phiên trùng.
- Khám trực tiếp: tạo `PhienKham` với `MaLichHen = NULL`, không tạo sẵn phiếu tự khai, sinh hiệu hoặc kết quả khám. Nhân viên tiếp tân tạo tài khoản bệnh nhân mới theo số điện thoại nếu cần.

### Điều dưỡng
- Bàn làm việc có hai danh sách riêng: bệnh nhân còn chờ xử lý; và hồ sơ đã xác nhận phiếu tự khai + đã có sinh hiệu.
- Danh sách rà soát sắp xếp thời điểm cập nhật mới nhất lên đầu.
- Chỉ sau khi nhấn **Mở hồ sơ**, frontend mới hiển thị dữ liệu của đúng một `MaPhienKham`. Các mục **Thông tin bệnh nhân**, **Phiếu tự khai**, **Đo sinh hiệu** nằm riêng trên sidebar.
- Phiếu tự khai được lưu bản nháp; điều dưỡng cần kiểm tra và xác nhận đủ triệu chứng, cân nặng, chiều cao, dị ứng và thuốc đang dùng trước khi lưu sinh hiệu. BMI được tính từ chiều cao và cân nặng; hệ thống không tự đánh giá ngưỡng y khoa.

### Bác sĩ
- Bàn làm việc đưa phiên khám được phân công và đã có sinh hiệu vào danh sách bác sĩ; hồ sơ đã hoàn tất có thể tra cứu.
- **Mở hồ sơ** hiển thị thông tin bệnh nhân, tiền sử, phiếu đã xác nhận, sinh hiệu và các lần khám trước trong phạm vi được phân quyền.
- Bác sĩ có thể lưu nháp kết luận minh họa. Hoàn tất phiên yêu cầu đủ bốn trường kết luận, phiếu tự khai đã xác nhận và sinh hiệu; nội dung kết luận không được hệ thống xác thực chuyên môn.

API chuyển các model thành dữ liệu camelCase cho giao diện, nhưng mọi thao tác đọc/ghi lâm sàng đều được thực hiện trên các model Django tương ứng: `PhienKham`, `PhieuTuKhai`, `SinhHieu` và `KetQuaKham`.

## 6. Phạm vi không thay đổi

Các trang patient portal vẫn tách biệt với workspace nhân sự. Bố cục hiện có của bác sĩ, điều dưỡng và tiếp tân được giữ nguyên; các thay đổi tập trung vào đọc/ghi backend và trạng thái nghiệp vụ.
