# Smoke test nhanh — nền CVAT

> Checklist này dành cho một instance test/local có sẵn tài khoản admin và ảnh giả nhỏ. Không dùng production data/credentials. Đây là quy trình thủ công: chưa chạy trong bước lập tài liệu H0.

## Trước khi bắt đầu

- Khởi chạy stack local theo cấu hình Compose; mặc định Traefik publish cổng 8080 và `CVAT_HOST` mặc định là `localhost` (`docker-compose.yml:271-280`).
- Chuẩn bị một ảnh giả nhỏ và tài khoản test đã cấp sẵn; không ghi password/token vào tài liệu. UI login ở `/auth/login` (`tests/cypress/e2e/setup/setup.js:14-16`; `tests/cypress/support/commands.js:101-116`).

## Checklist

1. **Đăng nhập:** mở `http://localhost:8080/auth/login`, nhập tài khoản test và xác nhận vào được trang Tasks (`docker-compose.yml:275-280`; `tests/cypress/support/commands.js:101-116`).
2. **Tạo project:** từ giao diện tạo một project 2D test với ít nhất một label; xác nhận project xuất hiện trong danh sách. Luồng UI test tạo project và cấu hình label tại `tests/cypress/support/commands_projects.js:16-49`.
3. **Tạo task và upload ảnh:** trong project test tạo task, chọn ảnh giả từ máy và submit; đợi thông báo tạo thành công/task xuất hiện. Luồng tạo task, đính file upload và submit có trong `tests/cypress/support/commands.js:218-293`.
4. **Mở job và vẽ:** mở job của task, chọn công cụ rectangle, chọn label, vẽ một hình chữ nhật trên ảnh và xác nhận shape xuất hiện. Base có route job chung `/tasks/:tid/jobs/:jid`; test UI rectangle dùng canvas hiện có (`cvat-ui/src/components/cvat-app.tsx:573-582`; `tests/cypress/support/commands.js:626-646`).
5. **Lưu và kiểm tra lại:** bấm Save trong annotation UI, đợi request save thành công; reload/mở lại job và xác nhận annotation còn đó. Test helper chờ response save HTTP 200 (`tests/cypress/support/commands.js:540-545`); Cypress cũng có luồng lưu rồi reload annotations và kiểm tra geometry (`tests/cypress/e2e/actions_objects2/rotated_shapes_by_points.js:202-219`).
6. **Export:** từ project chọn `Export dataset`, chọn format 2D, xác nhận thao tác và kiểm tra file export đã tải xuống. UI export project được thao tác trong helper (`tests/cypress/support/commands_projects.js:132-148`); test export kiểm tra file download (`tests/cypress/e2e/actions_projects_models/case_103_project_export.js:40-48`).
7. **Admin:** mở `/admin/` bằng tài khoản test có quyền admin và xác nhận trang Django Admin phản hồi. Route được đăng ký ở URL tree (`cvat/urls.py:25-27`); Traefik route của server bao gồm `PathPrefix(/admin)` (`docker-compose.yml:111-118`).

## Kết quả ghi nhận

- Đánh dấu PASS/FAIL cho từng bước; khi FAIL ghi URL/path, thời điểm và thông báo lỗi không chứa secret.
- Không xóa volumes/dữ liệu Compose để dọn test. Dùng project/task giả riêng hoặc giữ lại cho đến khi người vận hành quyết định dọn theo quy trình an toàn.
