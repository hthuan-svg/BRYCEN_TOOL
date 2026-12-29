---
description: Nhập dữ liệu 3D, quét thư mục mẹ, kết nối LAN/Drive/Box
agent: build
---
Bước H5 trong docs/ROADMAP.md.
Đọc AGENTS.md, docs/PLATFORM_REQUIREMENTS.md, docs/ROADMAP.md, docs/CVAT_MAP.md (nếu có), docs/CHANGES_TO_BASE.md (nếu có). Đọc theo thư mục liên quan, không đọc cả repo.
Chỉ làm đúng bước này. Bước đầu: nêu kế hoạch ngắn (file sẽ sửa, kiểm tra bản gốc đã có tính năng chưa, test, rủi ro) rồi DỪNG chờ tôi trả lời "đồng ý".
Sau khi được đồng ý: viết test trước, làm, chạy test liên quan, ghi docs/CHANGES_TO_BASE.md, docs/NOTES.md, docs/PROGRESS.md, in git diff --stat. KHÔNG commit. Không ghi secret.

Nội dung bước:
1. Cho phép tạo task 3D với PCD, BIN và ảnh 2D đi kèm (ghép theo số frame): tìm chỗ validate và xử lý loại file trong bản gốc (CVAT_MAP.md mục 4), thêm tối thiểu. Chừa interface để thêm PLY, LAS, BINPIT sau.
2. Kiểm tra cơ chế upload zip gốc: bổ sung chống zip-slip, zip bomb (giới hạn dung lượng sau giải nén, số file, độ sâu), chỉ nhận đuôi cho phép.
3. Quét thư mục mẹ (từ file share/cloud storage): phát hiện các thư mục con đúng định dạng, xem trước, rồi tạo task hàng loạt; báo lỗi từng thư mục.
4. LAN: dùng file share của bản gốc (mount chỉ đọc, thư mục do admin cho phép). Drive/Box: admin cấu hình, đề xuất rclone (chỉ đọc) sidecar gắn vào file share; thông tin kết nối mã hoá, không ghi log; chặn SSRF.
Test bằng zip và thư mục độc hại.

Ghi chú thêm từ người dùng: $ARGUMENTS
