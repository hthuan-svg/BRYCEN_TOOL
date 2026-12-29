# Thiết kế: baseline kiểm thử Tool3D

## Ý định
Ghi lại trạng thái kiểm thử có thể tái lập cho Tool3D, để phân biệt lỗi hiện có với các vấn đề về môi trường và nêu rõ các luồng cần kiểm tra thủ công. Dựa trên `docs/FEATURES.md` hiện tại, chỉ có F1–F30; chưa có F31+ hoặc mục “Đổi” để đặc tả test mới mà không suy đoán.

## Mục tiêu
- Chạy toàn bộ test hiện có trong `services/tool3d/tests` hai lượt: ghi nhận baseline ban đầu, cập nhật tài liệu, rồi xác nhận lại.
- Ghi số đạt/hỏng và phân nhóm nguyên nhân lỗi vào `docs/NOTES.md`, không sửa lỗi test hoặc mã công cụ.
- Tạo `docs/BASELINE.md` với lệnh chạy, kết quả và dữ liệu kiểm thử giả; tạo/cập nhật `docs/MANUAL_TESTS.md` cho các luồng F1–F30 chưa được test tự động.
- Kiểm tra có UI gate nào liên quan không; chỉ cập nhật nếu tồn tại gate phù hợp với màn hình/luồng đã nêu.
- Cập nhật ngắn `docs/PROGRESS.md` và `docs/CHANGES_TO_BASE.md`; không commit.

## Ngoài phạm vi
- Không sửa mã nguồn, hành vi, giao diện hoặc thuật toán của Tool3D.
- Không thêm test cho F31+ hay tính năng “Đổi” khi chưa có mục tương ứng trong inventory; không tự gán ID hoặc hành vi.
- Không chạy bộ test CVAT tổng thể vì yêu cầu và feature inventory này giới hạn ở Tool3D.
- Không đọc, dùng hoặc sửa dữ liệu workspace thật; không dùng secret.

## Các hướng đã cân nhắc
1. Dừng cho đến khi `docs/FEATURES.md` có F31+ và các mục “Đổi”: độ chính xác cao nhất cho test tính năng mới, nhưng không đáp ứng yêu cầu lập baseline hiện tại.
2. **Đã chọn:** dùng inventory hiện tại; chạy test Tool3D, lập tài liệu baseline và checklist thủ công F1–F30, bỏ qua test F31+/“Đổi” chưa được xác minh. Cách này hoàn tất phần có thể kiểm chứng mà không đoán.
3. Tự suy diễn F31+ từ mã hoặc UI: không chọn vì trái với inventory hiện tại và có thể khóa nhầm hành vi vào test.

## Cách thực hiện
- Xem xét phạm vi và tác động file của test trước khi chạy; ưu tiên fixture tạm hiện hữu, không tác động workspace ứng dụng.
- Chạy Python và Node test suites trong `services/tool3d/tests`; lưu lại lệnh, số test, lỗi và mã thoát thực tế.
- Phân nhóm lỗi dựa trên thông báo/log quan sát được, không sửa test hỏng.
- Đối chiếu test tự động với F1–F30 để ghi các bước manual còn thiếu; không thay đổi UI gate trừ khi có gate hiện hữu và màn hình mới liên quan.
- Không sửa file ngoài `docs/` và test files nếu kiểm tra cho thấy có một UI gate liên quan. Không thay đổi mã công cụ.
