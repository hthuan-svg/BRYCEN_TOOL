---
description: Load test, restore, tài liệu vận hành
agent: build
---
Bước H7 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Viết load test mô phỏng 100 người dùng: một phần dùng 2D (mở job, lưu), một phần dùng 3D (tải frame 6-15 MB, lưu nhãn), dữ liệu giả. Ghi CPU, RAM, disk, mạng, số kết nối DB vào docs/LOADTEST.md; chưa tối ưu, chỉ đo và đề xuất. Thử backup và restore đầy đủ trên môi trường tạm. Viết docs/DEPLOY.md: cài mới, cập nhật, quay lại bản cũ, tạo admin, thêm Drive/Box, thêm model, xử lý sự cố; và docs/SECURITY_AUDIT.md cập nhật lịch kiểm tra phụ thuộc hàng tháng.

Ghi chú thêm từ người dùng: $ARGUMENTS
