---
description: Tích hợp công cụ 3D vào nền tảng
agent: build
---
Bước H4 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
Tạo Django app cvat/apps/tool3d_bridge (app mới, migration mới):
1. Bỏ chú thích 3D của bản gốc: job dimension 3D không mở canvas 3D nữa mà mở trang khởi chạy (tab mới) của công cụ. Vô hiệu hoá trước (route, nút, cờ), chưa xoá code; ghi CHANGES_TO_BASE.md.
2. Cấp token ký ngắn hạn gắn job và người dùng và vai trò; refresh token theo job, xoay vòng, thu hồi khi đóng job, khoá user hoặc đổi vai trò. Dùng hệ thống phân quyền OPA/rego của bản gốc cho quyền mở job 3D (thêm rule mới, không nới rule cũ).
3. Chế độ công cụ lấy từ giai đoạn job và người được giao: annotation do người được giao, review do người kiểm duyệt (không duyệt job do chính mình làm); phần còn lại chỉ đọc hoặc bị chặn; server quyết định, không để người dùng tự chọn.
4. Dịch vụ tool3d xác thực token ký, chỉ cho route trong allowlist, chỉ job được cấp; ảnh/PCD/BIN lấy qua nền tảng, kiểm tra quyền mỗi lần.
5. Lưu nhãn 3D: lưu nguyên JSON của công cụ, có số phiên bản, advisory lock, kiểm tra phiên bản đã đọc của phiên làm việc (không sửa JS của công cụ nếu chưa được duyệt), ghi file tạm rồi rename, giữ 20 bản gần nhất mỗi frame và bản tại mốc giai đoạn.
6. Test: token job A không đọc job B; 2D không bị ảnh hưởng; hết hạn khi đang có nhãn chưa lưu không mất; hai người sửa cùng frame.

Ghi chú thêm từ người dùng: $ARGUMENTS
