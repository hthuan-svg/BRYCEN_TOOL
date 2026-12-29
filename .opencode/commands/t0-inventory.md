---
description: Chốt mốc công cụ 3D - kiểm kê tính năng, route, giao diện (chỉ ghi tài liệu)
agent: analyst
---
Đây là repo của công cụ 3D, vừa được thêm tính năng mới. Không sửa mã nguồn, chỉ ghi vào docs/.
Đọc AGENTS.md và docs/FEATURES.md, docs/UI_SPEC.md cũ (nếu có), rồi so với code hiện tại và git log kể từ tag trước (nếu có).
1. Cập nhật docs/FEATURES.md: giữ F1-F30 còn đúng, sửa dòng đã đổi, thêm tính năng mới với ID tiếp theo (F31...), mỗi dòng có file:dòng, cách kiểm chứng, và cột "Mới/Đổi/Giữ". Đánh dấu tính năng nào phụ thuộc server/đường dẫn local.
2. Tạo docs/ROUTES.md: bảng mọi route/API của server (method, đường dẫn, cần đăng nhập không, dữ liệu vào/ra, đọc/ghi file nào, thuộc Feature ID nào). Đánh dấu route công khai, route duyệt thư mục/ghi file, route mới. Đây là đầu vào cho allowlist ở bước tích hợp.
3. Cập nhật docs/UI_SPEC.md cho các màn hình/điều khiển mới hoặc đổi: bố cục, nhãn, phím tắt.
4. Tạo docs/DEPENDENCIES.md: thư viện, phiên bản, định dạng file nhận vào (PCD, BIN, ...), biến môi trường, cổng, thư mục dữ liệu.
5. Tạo docs/SECURITY_NOTES.md: chỗ nào mới phát sinh rủi ro (đường dẫn file, upload, secret, thông tin đăng nhập mặc định). Không ghi giá trị secret.
Cuối cùng liệt kê điểm chưa chắc để tôi xác nhận.
Ghi chú thêm từ người dùng: $ARGUMENTS
