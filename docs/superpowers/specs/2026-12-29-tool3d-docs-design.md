# Tài liệu hóa baseline hiện tại của Tool 3D

## Ý định

Tạo bộ tài liệu đáng tin để dùng khi chuẩn bị tích hợp Tool 3D: danh mục tính năng, route allowlist đầu vào, mô tả UI, phụ thuộc/cấu hình và ghi chú bảo mật. Chỉ mô tả hành vi được kiểm tra trong code hiện tại; không sửa code hay dữ liệu.

## Mục tiêu

- Tạo/cập nhật `docs/FEATURES.md`, `docs/ROUTES.md`, `docs/UI_SPEC.md`, `docs/DEPENDENCIES.md`, `docs/SECURITY_NOTES.md`.
- Mỗi nhận định về code có `file:dòng`; nêu cách kiểm chứng tính năng.
- Phân biệt route không có app-login, route quản trị, route có scene lock, route dùng path local, route có ghi file và route/static mới trong repo.
- Ghi rõ trường hợp đã xác minh và trường hợp còn là giả định/chờ chủ dự án xác nhận.
- Theo quy trình repo, ghi tiến độ ngắn vào `docs/PROGRESS.md` và phạm vi base vào `docs/CHANGES_TO_BASE.md`.

## Không thuộc phạm vi

- Không sửa mã nguồn, cấu hình runtime, dữ liệu workspace, secret, credential hay file ngoài `docs/`.
- Không đổi hành vi/thuật toán/UI/định dạng/tọa độ/phím tắt của Track A.
- Không coi mapping F1–F30 cũ là đã khôi phục: các tài liệu cũ không có trong repo hay lịch sử Git.
- Không gọi API bên ngoài hoặc chạy app/test có thể ghi vào workspace.

## Phương án

1. Giữ mapping F1–F30 cũ: không thể xác minh vì file cũ và lịch sử theo đường dẫn không tồn tại.
2. **Lập baseline mới từ code hiện tại (được chọn):** cấp ID theo inventory hiện tại; `Mới` nghĩa là được đưa vào repo kể từ tag nền `v2.87.0`, không khẳng định mới về lịch sử sản phẩm. Không gán lịch sử F31+ nếu không có commit sau baseline.
3. Hoãn inventory tính năng: tránh suy diễn nhưng không hoàn thành yêu cầu.

## Cách làm

- `FEATURES.md`: baseline mới, bảng có ID, trạng thái `Mới/Đổi/Giữ`, phụ thuộc server/path local, nguồn code và cách kiểm chứng.
- `ROUTES.md`: lập bảng inbound cho hai HTTP server trong `services/tool3d` (server chính và status manager), bao gồm API và static routes. Các API outbound được ghi chú riêng, không trộn với allowlist inbound.
- `UI_SPEC.md`: mô tả màn hình/điều khiển đang có và shortcut từ code; do không có bản cũ, đây là mô tả hiện trạng, không phải diff lịch sử.
- `DEPENDENCIES.md`: thư viện/version có bằng chứng trong repo, file formats, biến môi trường, port và thư mục dữ liệu.
- `SECURITY_NOTES.md`: ghi rủi ro đã xác minh và giả định riêng; không đưa giá trị secret/credential vào tài liệu.
- Cuối cùng kiểm tra các citation, bảo đảm chỉ có thay đổi trong `docs/`, và chạy `git diff --check`.

## Ràng buộc

- Trả lời tiếng Việt; tên code giữ nguyên tiếng Anh.
- Không ghi secret, mật khẩu hoặc token vào docs.
- Không đoán; nhận định về code phải kèm `file:dòng`.
- Không chạm ba file `.opencode/commands/*` đang untracked.
- Kiểm tra tài liệu, không cần test runtime vì không đổi hành vi.

## Còn mở

- Ma trận browser/OS được hỗ trợ chính thức chưa được xác định từ repo.
- Chưa có baseline lịch sử bên ngoài repo để khôi phục ý nghĩa cũ của F1–F30 hoặc phân biệt feature F31+ theo lịch sử sản phẩm.
- Chưa kiểm tra nội dung nhạy cảm trong các file workspace được commit; không đọc/chép giá trị của chúng vào docs.
