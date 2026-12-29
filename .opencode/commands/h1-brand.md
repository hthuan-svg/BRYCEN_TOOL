---
description: Đổi thương hiệu giao diện
agent: build
---
Bước H1 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Đọc branding/BRAND.md và tài nguyên trong branding/. Đổi toàn bộ thương hiệu hiển thị cho người dùng: logo, favicon, tên, tiêu đề trang, theme (màu, font), email, trang lỗi, Swagger/OpenAPI, About, liên kết docs/hỗ trợ. Gỡ mọi liên kết hoặc request ra dịch vụ bên ngoài của dự án gốc (liệt kê trong CVAT_MAP.md mục 5). Giữ nguyên LICENSE, bản quyền trong header, thêm THIRD_PARTY_NOTICES.md (trang "Giấy phép" trong About nếu cần). KHÔNG đổi tên package nội bộ. Dùng Playwright chụp màn hình các trang chính ở 1366px và 390px. Kết thúc bằng grep các chuỗi hiển thị còn sót, liệt kê.

Ghi chú thêm từ người dùng: $ARGUMENTS
