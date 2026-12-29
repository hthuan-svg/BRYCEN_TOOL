---
description: Cấu hình production, bảo mật, build image riêng
agent: build
---
Bước H2 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Làm: build image từ mã nguồn (không dùng image dựng sẵn của bên ngoài cho thành phần của ứng dụng), đặt tên image theo công ty, ghim phiên bản mọi image phụ thuộc; HTTPS ở Traefik (chứng chỉ do tôi cung cấp hoặc tự ký nội bộ); secret qua Docker secret/biến môi trường, bắt buộc đặt ở production; đổi mọi mật khẩu mặc định; tắt đăng ký mở nếu có; ALLOWED_HOSTS, CSRF, cookie an toàn; giới hạn CPU/RAM, restart policy, xoay vòng log cho từng container; script backup và restore (PostgreSQL, volume dữ liệu, khoá); chạy pip-audit, npm audit, quét image, ghi docs/SECURITY_AUDIT.md với danh sách lỗ hổng và đề xuất. Chưa sửa phụ thuộc, chỉ báo cáo và chờ duyệt.

Ghi chú thêm từ người dùng: $ARGUMENTS
