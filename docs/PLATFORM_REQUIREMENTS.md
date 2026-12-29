# Yêu cầu hệ thống v3 (nền CVAT 2.87.0, khóa phiên bản)

## 1. Nguyên tắc
- Nền: CVAT 2.87.0 (MIT), repo riêng tư, không upstream, không liên kết với CVAT. Giữ giấy phép và thông báo bản quyền.
- Dùng sẵn tất cả stack của bản gốc (Django, PostgreSQL, Redis, Kvrocks, OPA, Traefik, workers, Vector/ClickHouse/Grafana, serverless/agents...). Chỉ cắt bớt thành phần nào đã chứng minh không cần.
- Chỉ phát triển: thương hiệu; thay 3D; nhập/xuất cho 3D; chọn 2D/3D khi tạo project; kết nối Drive/Box do admin cấu hình.

## 2. Yêu cầu
1. **Thương hiệu:** logo, theme, tên, favicon, email, trang lỗi, Swagger, About, liên kết docs. Không còn tên/logo/liên kết CVAT ở nơi người dùng nhìn thấy. Không gọi ra dịch vụ bên ngoài của CVAT.
2. **2D:** dùng nguyên chức năng gốc.
3. **3D:** bỏ canvas và công cụ chú thích 3D của bản gốc. Job có dimension 3D mở tab mới của công cụ công ty (Track A) qua token ký, ngắn hạn, gắn job. Vai trò, giai đoạn và người được giao lấy từ CVAT (annotation -> chế độ annotation, validation/acceptance -> chế độ review). Nhãn 3D lưu nguyên JSON của công cụ, có số phiên bản, trong Django app mới; không chuyển thành shape của CVAT.
4. **Project:** khi tạo chọn 2D hoặc 3D; 3D chọn loại chú thích 3D BB (có) hoặc 3D SS (chừa chỗ). Huy hiệu 2D/3D ở danh sách. Export theo loại project (3D dùng exporter riêng của công cụ).
5. **Nhập dữ liệu:**
   - a) Từ máy: dùng upload của bản gốc, mở rộng cho 3D.
   - b) Zip: dùng cơ chế gốc, kiểm tra thêm chống zip-slip, zip bomb, giới hạn dung lượng, số file, độ sâu.
   - c) Thư mục mẹ trên LAN hoặc kho đám mây: dùng file share và cloud storage sẵn có; Drive/Box do admin cấu hình (đề xuất qua rclone ở chế độ chỉ đọc, gắn vào file share); thêm chức năng quét thư mục mẹ và tự tạo task từ các thư mục con đúng định dạng.
   - 3D hỗ trợ PCD, BIN và ảnh 2D đi kèm. PLY, LAS, BINPIT làm sau (chừa interface).
6. **Models, Analytics:** dùng tính năng gốc. Không cho tải code lên chạy trên server web; model chạy qua cơ chế serverless/agents do admin vận hành. Chưa cài model nào. Hoạt động trên công cụ 3D phải được ghi vào hệ thống sự kiện của Analytics.
7. **Hệ thống:** Docker Compose trên một VM (Ubuntu 24.04, 40 vCPU, 256 GB RAM, không GPU). Mục tiêu 1000 tài khoản, 100 người cùng lúc. Image tự build, ghim phiên bản.

## 3. Cấu trúc code mới (chỉ thêm, không rải vào code gốc)
    branding/            tài nguyên thương hiệu
    services/tool3d/     công cụ 3D (Track A) chạy dịch vụ riêng
    cvat/apps/tool3d_bridge/   Django app: token, phiên, nhãn 3D có version, export 3D, quét thư mục
    deploy/              compose override, rclone, backup, giám sát
    docs/                CVAT_MAP.md, CHANGES_TO_BASE.md, ...
    (3D SS và công cụ khác sẽ thêm vào services/ hoặc apps/ riêng)

## 4. Bảo mật (bắt buộc)
- Công cụ 3D: bắt buộc token hợp lệ, route chỉ theo allowlist, kiểm tra quyền đúng job ở mọi route (kể cả asset), thu hồi khi khoá user/đổi vai trò, token và refresh token theo job, xoay vòng. Bỏ `/api/browse` kiểu duyệt thư mục server; dữ liệu đến từ nền tảng.
- Origin/CSRF, không CORS `*`, secret từ biến môi trường/Docker secret, bắt buộc đặt ở production.
- Không còn upstream: kiểm tra phụ thuộc Python/JS/image định kỳ (pip-audit, npm audit, quét image), ghi docs/SECURITY_AUDIT.md.
- Mã hoá thông tin kết nối Drive/Box, không ghi log.
