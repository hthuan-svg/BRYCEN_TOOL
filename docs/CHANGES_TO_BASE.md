# Changes to CVAT base

## Tác vụ tài liệu Tool 3D — 2026-12-29

- **File source của CVAT base được sửa:** Không có.
- **Thay đổi:** Chỉ tạo/cập nhật Markdown dưới `docs/` để mô tả baseline hiện tại của `services/tool3d`.
- **Lý do/bước:** Inventory tài liệu cho tích hợp Tool 3D; không đổi hành vi hay code của base.

## Baseline kiểm thử Tool3D — 2026-12-29

- **File source của CVAT base hoặc Tool3D được sửa:** Không có. Test source hiện có cũng không bị sửa.
- **Thay đổi tài liệu:** Tạo `docs/BASELINE.md`, `docs/NOTES.md`, `docs/MANUAL_TESTS.md` và thiết kế/kế hoạch trong `docs/superpowers/`; cập nhật `docs/PROGRESS.md` và mục này.
- **Lý do/bước:** Chạy suite Python/Node hiện có, ghi baseline và các luồng F1–F30 cần kiểm tra thủ công. `docs/FEATURES.md` không liệt kê F31+ hoặc tính năng “Đổi”; không suy diễn test mới. Không commit theo yêu cầu.
