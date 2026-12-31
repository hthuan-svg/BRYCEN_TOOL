# UI Spec — baseline hiện tại sau H3

> **Phạm vi:** mô tả UI đang có trong `services/tool3d`. Bản `UI_SPEC.md` cũ không có trong repo hay lịch sử Git, nên đây không phải diff lịch sử và không khẳng định điều khiển nào là mới/đổi so với bản ngoài repo. Nhãn, bố cục và phím dưới đây được đối chiếu trực tiếp với source. H3 thêm login gate cho Tool3D; nội dung này không phải đăng nhập CVAT hoặc phân quyền theo user/job.

## H3 access gate

- Khi auth được bật, login dialog BRYCEN BPO 3D hiển thị trước startup data/API calls; nhập username/password qua form (`services/tool3d/static/index.html:63-71`; `services/tool3d/static/app.js:175-200,1832`). Dialog chặn đóng khi login chưa được giải quyết (`services/tool3d/static/app.js:176-180`); browser smoke xác nhận Escape hai lần không đóng gate.
- `/health` GET và app shell/static bootstrap public; API/assets yêu cầu session. Unsafe requests cần CSRF proof và exact configured Origin (`services/tool3d/app/auth.py:192-223`; `services/tool3d/app/server.py:135-137,1360-1378,1499-1504`). Status Manager page/static public, data API được bảo vệ bởi cùng guard (`services/tool3d/app/status_manager_server.py:29-32,63-85`).
- Đây là local shared-credentials gate, không phải CVAT login, per-user/job authorization hoặc H4 platform-to-tool bridge (`services/tool3d/app/auth.py:123-143`; `docs/superpowers/plans/2026-12-30-h3-tool3d.md:5-7`).

## 1. Luồng khởi động và mở dữ liệu

- Dialog **“Chọn cách sử dụng”** có ba lựa chọn: **Tham khảo** (chỉ xem, không chỉnh sửa/không tính thời gian), **Annotation** và **Review** (`services/tool3d/static/index.html:52-62`).
- Header có **“Mở thư mục”** và menu ngôn ngữ (`services/tool3d/static/index.html:72`).
- Dialog mở dữ liệu có **Thư mục Input**, **Thư mục Output**, **Quét danh sách cảnh** và **Hủy quét**; không còn nút **“Chọn…”**. Input chỉ đọc; output lưu annotation/dữ liệu làm việc. Reference ẩn luồng Output (`services/tool3d/static/index.html:126`; `services/tool3d/static/app.js:1357-1386,1832`). Path được nhập thủ công; `/api/browse` và direct `/uploads/` không còn cung cấp truy cập (`services/tool3d/tests/test_security.py:174-178,374-393`).
- Scene picker hiển thị cây ngày tải và Task/since, chọn Scene để mở (`services/tool3d/static/index.html:72`; `services/tool3d/static/app.js:1400-1436`).

## 2. Màn hình Annotation/Review

### Thanh công cụ và viewer

- Thanh trên có Settings, logo BRYCEN, Scene picker, Work info và trạng thái khóa (`services/tool3d/static/index.html:63-69`).
- Điều khiển viewer: Fit, Top/Left/Right/Rear/Front/Driver, Focus ID; Point size; Color Single/RGB/Height, brightness, Single color, height threshold, màu point ở view phụ; EdgeExtension, attributes, interpolation, trajectory, range và intensity (`services/tool3d/static/index.html:65-70`).
- Vùng làm việc gồm canvas 3D chính, hai camera, ba view phụ **Overhead / Side / Rear** và divider có thể kéo/reset. Nút cạnh panel ẩn/hiện camera và ba view (`services/tool3d/static/index.html:70-76`; `services/tool3d/static/subview-layout.js:8-12`).
- Footer có frame trước/phát/tạm dừng/frame sau, frame nhập, FPS, work timer, công cụ tracking/merge/split và timeline (`services/tool3d/static/index.html:90-92`).

### Panel bên phải

- Tab **Đối tượng**, **QA-Check**, **Error**; danh sách đối tượng có search, filter class/ID/status, Check/Skip, % Tag, trạng thái Scene bulk và các thao tác theo ID (`services/tool3d/static/index.html:77`).
- QA có Quét/Hủy, settings, filter rule, export/import tiến trình, undo bulk, counters, next/previous, search và pagination (`services/tool3d/static/index.html:78-89`).
- Error có view/filter/search/settings, Error object/region, trạng thái, comment, import/export XML (`services/tool3d/static/review-errors.js:596,601,621-622`).

## 3. Dialog và trang phụ

- **Tài khoản người làm:** chọn location và name (`services/tool3d/static/index.html:93-99`).
- **Tắt tool:** xác nhận trước khi shutdown (`services/tool3d/static/index.html:101-106`).
- **Cài đặt:** tab Phím tắt, Thiết lập Account, Cài đặt cảnh báo; phần cảnh báo có phạm vi 70/100 m và pointN=0 (`services/tool3d/static/index.html:107-115`).
- **Cài đặt vòng phạm vi:** thêm/lưu vòng và khóa class; **Lọc danh sách ID**; **Đổi trạng thái hàng loạt** (`services/tool3d/static/index.html:117`).
- **Quản lý Ontology:** sửa class/attribute, nhập/xuất JSON, lưu dùng chung (`services/tool3d/static/editor.js:1900-1935`).
- **Status Manager** là trang riêng, read-only: tab **Thống kê Scene** / **Thống kê Account**, nút **Làm mới**, tìm Scene/ID/Account, chọn ngày, bảng tổng hợp và chi tiết (`services/tool3d/static/status-manager.html:10-29,45-65,93-129,170`).

## 4. Phím tắt công bố trong UI

Danh sách được sinh từ `services/tool3d/static/shortcuts.js:4-31`; view preset số được bind trong `services/tool3d/static/view-presets.js:4,17-48`.

### Dùng chung

| Phím/thao tác | Chức năng |
|---|---|
| `1 / 2 / 3 / 4 / 5 / 6` | Top / Left / Right / Rear / Front / Driver; ngoài chế độ đánh dấu Error |
| `Space`; `← / →`; `Home / End` | Phát/tạm dừng; frame trước/sau; frame đầu/cuối cảnh |
| `Page Up / Page Down`; `Enter` | Frame có nhãn đầu/cuối của ID chọn; đến frame tool đã nhập |
| `I / U`; `H`; `Alt + H`; `Shift + H` | QA chưa kiểm tra tới/lùi; ẩn/hiện cảnh báo QA; interpolation; Error |
| `Shift + I / U` | Reject Error tới/lùi |
| `Ctrl + Z`; `Ctrl + Y / Ctrl + Shift + Z` | Undo; Redo |
| `Y`; `,`; `M`; `B`; `V`; `P`; `J`; `L`; `Esc` | Focus ID; cycle attributes; cycle tên class/ID; ẩn ID khác; ẩn ID chọn; trajectory; EdgeExtension; comment Error; bỏ chọn/đóng bảng tùy chọn |
| Chuột trái / phải; cuộn; kéo camera | Xoay 3D; di chuyển góc nhìn; zoom 3D/ảnh; di chuyển ảnh camera |

### Annotation

| Phím/thao tác | Chức năng |
|---|---|
| `F`; `R`; `T`; `G` | Vẽ box; Object Tracking; bảng Class/thuộc tính; trục kéo XYZ |
| `Ctrl + C / V`; `Ctrl + ← / →`; `Ctrl + S`; `Delete` | Copy/paste; copy sang frame kề nếu ID chưa có; lưu Annotation và XML Error; xóa object |
| `Q / E`; `A / D`; `W / S` | Dịch box 1 cm theo Overhead, Side hoặc Rear |
| `X / Z`; `C`; `Shift + C` | Yaw −/+1°; +90°; +180° |
| `Alt + X / Z`; `Shift + Z / X` | Pitch −/+1°; Roll −/+1° |
| Ctrl + kéo box; kéo cạnh; kéo thanh xoay ở view phụ | Di chuyển theo trục; đổi kích thước; xoay liên tục |

### Review

| Phím | Chức năng |
|---|---|
| `F` | Bật/tắt đánh dấu lỗi |
| `1 / 2` | Khi đánh dấu lỗi: chọn object / vùng point |
| `G` | Hiện/ẩn khung nội suy |

## 5. Resize và keyboard access

- Divider ngang của ba view: kéo để đổi chiều rộng; double-click reset; `←/→` đổi kích thước, `Home` reset. Divider dọc giữa view: kéo đổi chiều cao; double-click reset; `↑/↓` đổi kích thước, `Home` reset (`services/tool3d/static/subview-layout.js:8-11`).
- Preset view khai báo `aria-label`, `aria-keyshortcuts`, `aria-pressed` (`services/tool3d/static/view-presets.js:20,38-47`).

## Chưa xác minh

- Không có UI spec cũ để lập danh sách diff `Mới/Đổi/Giữ` theo lịch sử.
- Lượt kiểm tra cuối chỉ chạy browser smoke cho login modal và Escape-block behavior; đây không phải UI E2E. Các thao tác annotation/review và checklist F1–F30 chưa được kiểm tra thủ công (`services/tool3d/static/app.js:175-200`; trạng thái tại `docs/MANUAL_TESTS.md`).
- Bảng phím tắt phản ánh inventory UI; ma trận browser/OS được hỗ trợ chính thức chưa được xác định từ repo.
