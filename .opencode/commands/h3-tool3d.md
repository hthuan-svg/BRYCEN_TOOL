---
description: Đóng gói công cụ 3D thành dịch vụ và sửa bảo mật
agent: build
---
Bước H3 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Công cụ 3D đã nằm ở services/tool3d/. Đóng gói thành container riêng (Dockerfile, user không phải root, healthcheck), thêm vào compose sau Traefik. Sửa bảo mật theo mục 4 của PLATFORM_REQUIREMENTS.md trong phạm vi dịch vụ này: bắt buộc JWT_SECRET/khoá ký ở production, không in secret, mọi route phải xác thực (chỉ health công khai), Origin/CSRF, bỏ CORS *, đóng /uploads/ trực tiếp (file đi qua kiểm tra quyền), loại bỏ chức năng duyệt thư mục trên server. Tạm thời giữ cơ chế đăng nhập hiện tại để chạy độc lập; H4 sẽ thay bằng token của nền tảng. Không đổi hành vi hay giao diện công cụ; liệt kê mọi thay đổi chạm Track A và chờ duyệt. Chạy lại bộ test và UI gate của công cụ.

Ghi chú thêm từ người dùng: $ARGUMENTS
