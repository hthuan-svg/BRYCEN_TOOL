---
description: Chốt mốc công cụ 3D - cập nhật bộ test chuẩn
agent: build
---
Không sửa mã nguồn của công cụ. Dựa trên docs/FEATURES.md đã cập nhật:
1. Chạy bộ test hiện có, ghi số đạt/hỏng vào docs/NOTES.md, phân nhóm nguyên nhân các test hỏng (chưa sửa).
2. Viết thêm test đặc trưng cho các tính năng mới (F31+) và các tính năng bị đổi, theo hành vi thực tế hiện tại.
3. Cập nhật UI gate (nếu có) cho màn hình mới; tính năng không test tự động được thì thêm vào docs/MANUAL_TESTS.md.
4. Tạo docs/BASELINE.md: lệnh chạy test, kết quả hiện tại, dữ liệu mẫu giả dùng để kiểm thử (không dùng dữ liệu thật, không secret).
Chạy lại toàn bộ và ghi kết quả. Không commit.
Ghi chú thêm từ người dùng: $ARGUMENTS
