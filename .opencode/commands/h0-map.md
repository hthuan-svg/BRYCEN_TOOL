---
description: Khảo sát cấu trúc CVAT 2.87.0 (chỉ ghi tài liệu)
agent: analyst
---
Bước H0 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Không sửa code. Tạo docs/CVAT_MAP.md gồm:
1. Các service trong compose (vai trò, cổng, phụ thuộc, thể tích dữ liệu) và image build.
2. Các Django app trong cvat/apps: vai trò, model chính, nơi đặt OPA rules (.rego).
3. Các package UI (cvat-ui, cvat-core, cvat-canvas, cvat-canvas3d...): vai trò, build.
4. Mọi chỗ liên quan 3D: dimension, định dạng, canvas3d, route mở job 3D, exporter/importer 3D, chỗ validate loại file khi tạo task.
5. Mọi chỗ ghi tên/logo/liên kết/URL ngoài (cvat.ai, docs, GitHub, telemetry, kiểm tra cập nhật, email).
6. Các tính năng sẵn có đáng dùng: tổ chức, phân quyền, cloud storage, file share, models/agents, analytics, webhook, quality, events; nói rõ phần nào cần cấu hình.
7. Vị trí cấu hình theme (SCSS/antd) và cách build UI.
Tạo docs/SMOKE.md: danh sách thao tác kiểm tra nhanh nền hoạt động (đăng nhập, tạo project, tạo task upload ảnh, vẽ, lưu, export, admin).
Mỗi nhận định kèm file:dòng. Cuối cùng liệt kê câu hỏi còn mở.

Ghi chú thêm từ người dùng: $ARGUMENTS
