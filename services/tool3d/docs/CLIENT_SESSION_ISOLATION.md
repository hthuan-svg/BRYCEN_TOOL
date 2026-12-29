# Input/Output riêng theo từng tab trình duyệt

Ứng dụng tiếp tục chạy một backend và một URL. Mỗi tab tạo một client-session ID trong `sessionStorage` và gửi ID đó kèm các API request. Server dùng ID để tách:

- Input/Output và các root đã đăng ký, lưu tại `workspace/client_sessions/<id>/session.json`
- Scene catalog và cache đang hoạt động trong bộ nhớ
- Lượt quét thư mục; một tab không đọc hoặc hủy job của tab khác

Để dữ liệu không ghi đè nhau, mỗi người cần chọn Output riêng. Scene locks vẫn được chia sẻ theo đường dẫn Output, nên nếu hai người vô tình chọn trùng Output, khóa chỉnh sửa sẽ tiếp tục ngăn ghi đồng thời lên cùng cảnh.

Các trình duyệt hiện có có thể kế thừa cấu hình session cũ làm giá trị khởi đầu. Khi từng người đăng ký Input/Output mới, cấu hình được lưu riêng theo tab. Sau khi cập nhật server và `static/app.js`, tải lại trang ở từng tab rồi kiểm tra mỗi bên đang dùng đúng đường dẫn trước khi làm việc.

Client-session ID chỉ phân tách trạng thái ứng dụng; nó không phải tài khoản đăng nhập hay cơ chế phân quyền. Tiếp tục bảo vệ truy cập bằng allowlist/firewall như hiện tại.
