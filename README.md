# HỆ THỐNG QUẢN LÝ BÁN HÀNG - PYTHON TKINTER

## 🧾 Giới thiệu

Đây là một hệ thống quản lý bán hàng được xây dựng bằng Python, sử dụng thư viện `tkinter` cho giao diện đồ họa. Ứng dụng hỗ trợ nhiều vai trò người dùng với các chức năng quản lý sản phẩm, đơn hàng, khách hàng, thống kê, người dùng, và thùng rác.

## 🔑 Vai trò người dùng

- **Root**: toàn quyền quản lý hệ thống, bao gồm cả user.
- **Admin**: quản lý sản phẩm, đơn hàng, khách hàng và người dùng.
- **Staff**: quản lý sản phẩm, đơn hàng và khách hàng.
- **Customer**: giao diện riêng để xem tài khoản, đặt hàng, và theo dõi đơn hàng.

## 🗂️ Cấu trúc thư mục
QL_DonHang
├── main.py # Giao diện chính, điều phối theo vai trò
├── auth.py # Đăng nhập/đăng ký/quản lý phiên
├── product_manager.py # Quản lý sản phẩm
├── order_manager.py # Quản lý đơn hàng
├── customer_manager.py # Quản lý khách hàng
├── customer_ui.py # Giao diện người dùng khách hàng
├── stats.py # Giao diện thống kê
├── user_manager.py # Quản lý tài khoản người dùng
├── utils.py # Hàm tiện ích (load/save dữ liệu, ảnh, mã hóa...)
├── data/
│ ├── users.json
│ ├── products.json
│ ├── orders.json
│ ├── customers.json
│ └── trash/ # Thùng rác
├── images/
│ ├── products/ # Hình ảnh sản phẩm
│ └── customers/ # Hình ảnh khách hàng
## 💡 Tính năng nổi bật

### 🧑‍💼 Đăng nhập / Đăng ký
- Hệ thống tạo sẵn tài khoản `root/root123` nếu chưa có.
- Khách hàng có thể tự đăng ký.
- Xác thực bằng SHA256.

### 📦 Quản lý sản phẩm
- CRUD sản phẩm với hình ảnh.
- Mỗi sản phẩm có mô tả, giá, tồn kho.

### 👥 Quản lý khách hàng
- Xem, sửa, thêm, xóa khách hàng.
- Liên kết với tài khoản khách hàng đăng ký.

### 🛒 Quản lý đơn hàng
- Tạo đơn, duyệt đơn, xem chi tiết.
- Kiểm tra kho và cập nhật tồn kho khi tạo đơn.

### 📊 Thống kê
- Doanh thu theo ngày/tháng.
- Top khách hàng theo chi tiêu / số lượng đơn.

### 🧺 Giỏ hàng & Giao diện Khách hàng
- Giao diện riêng trong `CustomerUI`.
- Khách hàng xem tài khoản, đổi mật khẩu, cập nhật thông tin.

### 🗑️ Thùng rác
- Dữ liệu bị xóa được lưu vào thư mục `data/trash`.
- Có thể khôi phục lại.

## ▶️ Chạy ứng dụng

```bash
python main.py

Yêu cầu Python 3.x và thư viện Pillow, tkcalendar.

pip install pillow tkcalendar

📌 Lưu ý
Dữ liệu lưu ở thư mục data/, định dạng JSON.

Ảnh lưu ở images/.

Lịch sử xóa được lưu để có thể khôi phục.

Log lỗi ghi trong app.log.

📷 Giao diện
Giao diện sử dụng ttk với clam theme, hỗ trợ tốt font tiếng Việt và cấu trúc rõ ràng.
✍️ Tác giả
\\\\\Dự án còn chư hoàn thiện các chưc năng còn đang phát triển/////
tài khoản root hiện tại có mật khẩu là 123`