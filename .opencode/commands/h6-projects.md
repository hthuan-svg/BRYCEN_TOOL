---
description: Chọn 2D/3D khi tạo project, export 3D, sự kiện Analytics
agent: build
---
Bước H6 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
1. Khi tạo project chọn 2D hoặc 3D (thêm trường mới bằng migration của app mới hoặc cơ chế an toàn nhất theo bản gốc); 3D chọn loại chú thích 3D BB hoặc 3D SS (SS chỉ chừa chỗ). Task trong project phải đúng loại. Huy hiệu 2D/3D trong danh sách Projects, Tasks, Jobs.
2. Export theo loại project: 3D dùng exporter riêng theo định dạng hiện có của công cụ; 2D giữ nguyên. Không để lộ định dạng 3D của bản gốc cho project 3D của công ty.
3. Ghi hoạt động công cụ 3D (mở job, lưu, đổi giai đoạn, thời gian làm việc) vào hệ thống sự kiện của Analytics sẵn có để hiện trên trang Analytics.
4. Kiểm tra trang Models chạy được khi chưa có model nào, liệt kê các bước admin thêm model theo cơ chế sẵn có.

Ghi chú thêm từ người dùng: $ARGUMENTS
