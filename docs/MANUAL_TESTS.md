# Manual Tests — Tool3D F1–F30

> Checklist này được lập từ `docs/FEATURES.md` và `docs/UI_SPEC.md`. Trong lượt H3, chỉ login-gate browser smoke (local + VM) và security/persistence smoke trong container được chạy; full F1–F30 chưa chạy. Không có F31+ hoặc mục “Đổi” được xác minh trong inventory hiện tại.

## Chuẩn bị an toàn

- Dùng một thư mục test duy nhất dưới `%LOCALAPPDATA%\Temp\opencode`; đặt `BRYCEN_BPO3D_HOME` vào thư mục `workspace` con trước khi khởi chạy Tool3D. Chọn Input, Output và đích download riêng trong cùng khu vực test.
- Chỉ dùng scene, account, annotation, ontology, XML/JSON và ảnh giả. Tạo scene test nhiều frame với point cloud PCD/BIN hợp lệ và tối đa hai ảnh camera giả khi bước cần chúng; dùng ID test như `1`, `2`, class `Car`/`Pedestrian`, không chép dữ liệu thật.
- Không dùng workspace mặc định, dữ liệu production, tài khoản thật, secret hoặc endpoint production. F25–F26 chỉ chạy khi có endpoint test cô lập với task giả; nếu không có thì ghi `BLOCKED — không có endpoint test`, không thay bằng endpoint thật.
- Mỗi mục bắt đầu từ scene/workspace giả sạch tương ứng; sau khi kiểm tra, xác nhận thay đổi chỉ nằm trong thư mục test.

## Checklist

| F-ID | Kiểm tra thủ công | Tự động hiện có (logic/đơn vị; không phải E2E UI) |
|---|---|---|
| F1 | Mở tool lần lượt ở Tham khảo, Annotation và Review; xác nhận chỉ Tham khảo không cho sửa/không tính work time, hai chế độ còn lại mở luồng tương ứng. | Chưa thấy test UI mode. |
| F2 | Quét thư mục scene giả; theo dõi tiến độ, hủy một lượt test riêng, rồi quét lại và mở scene được tìm thấy. | `test_import_jobs.py`; `test_auto_lwh_lidar_heading.cjs` kiểm tra helper poll scan. |
| F3 | Dùng layout giả có mapping camera/LiDAR duy nhất rồi layout mơ hồ; xác nhận chỉ mapping duy nhất được nhận diện/tạo config. | Chưa thấy test trực tiếp cho nhận diện layout trong suite hiện có. |
| F4 | Đặt Input và Output tách biệt; sửa/lưu annotation rồi xác nhận Input không đổi, result ở Output; mở Tham khảo và xác nhận không ghi Output. | `test_input_output_separation.py`. |
| F5 | Mở scene giả PCD và BIN hợp lệ; xác nhận point cloud hiện. Thử BIN giả sai độ dài trong bản test riêng và xác nhận parser báo lỗi. | Có test xử lý điểm hình học (`test_tracking_lidar_fix.cjs`, `test_auto_lwh_lidar_heading.cjs`), chưa thay cho kiểm tra nạp file PCD/BIN qua UI. |
| F6 | Mở scene hai frame có hai camera giả, đổi frame và đối chiếu Camera 0/1; thử scene thiếu một camera. | Chưa thấy test đồng bộ camera qua UI. |
| F7 | Chọn Top/Left/Right/Rear/Front/Driver; đổi ID được chọn, kéo divider và reset ba view phụ. | `test_subview_context.cjs`, `test_rotation_preview_sync.cjs` kiểm tra một phần logic view. |
| F8 | Dùng timeline, nút phát/tạm dừng, nhập frame, `←/→`, `Home/End`, `Space`; xác nhận frame hiện tại đúng. | Chưa thấy test tương tác timeline end-to-end. |
| F9 | Ở Annotation tạo box giả, chỉnh class/attribute/geometry, chuyển frame, lưu và mở lại; xác nhận box còn đúng frame/ID. | Có test một số phép biến đổi geometry; không có test UI tạo/lưu box đầy đủ. |
| F10 | Trên ID giả nhiều frame, thử tracking/copy/interpolation, merge, split, rename và bulk-delete riêng từng thao tác; xác nhận phạm vi frame/ID sau lưu. | `test_delete_whole_track_scope.cjs`, `test_bulk_tracking_performance.py` và `test_auto_lwh_lidar_heading.cjs` bao phủ một phần. |
| F11 | Import ontology JSON giả, thêm/sửa class và attribute, export rồi reload; xác nhận ontology dùng chung được giữ. | Chưa thấy test UI/round-trip ontology. |
| F12 | Trên ID/frame giả, bật/tắt Key và Fixed, rotation lock, class/ID lock; thử thao tác bị khóa và xác nhận không làm đổi dữ liệu. | Chưa thấy test UI cho các trạng thái khóa annotation này. |
| F13 | Dùng Output giả; lưu lần đầu để kiểm tra backup nguồn, sửa/lưu tiếp, rồi kiểm tra snapshot ở nhịp backup cấu hình. Không thử trên Input thật. | `test_bulk_tracking_performance.py` kiểm tra một số luồng backup/sync; chưa thay cho backup theo lịch qua UI. |
| F14 | Mở cùng scene giả trong hai tab/session riêng; xác nhận session state không trộn và chỉ session có lock chỉnh sửa được. | `test_scene_lock.py`, `test_client_session_isolation.py`. |
| F15 | Check/Skip một ID và thay % Tag trên scene giả nhỏ; reload và xác nhận trạng thái được giữ. | Chưa thấy test UI Check/Skip hoặc % Tag. |
| F16 | Tạo Error giả cho object và vùng point; thêm comment; đổi trạng thái Reject/Fixed/Approve, reload và đối chiếu. | `test_review_errors_export.py` kiểm tra export liên quan, không bao phủ toàn bộ vòng đời UI. |
| F17 | Export Error XML và comments CSV, import XML vào đúng scene giả; thử XML sai scene/schema trên fixture riêng và xác nhận bị từ chối. | `test_review_errors_export.py` kiểm tra XML/CSV export. |
| F18 | Chạy QA trên annotation giả, lọc rule, mark một cảnh báo đã kiểm tra, reload report và đối chiếu trạng thái. | Chưa thấy test QA workflow end-to-end. |
| F19 | Chạy QA spatial với PCD giả rồi với scene test không có PCD; đối chiếu xác minh/cảnh báo spatial theo nội dung UI. | `test_tracking_lidar_fix.cjs` và `test_occ_xe_point_counts.cjs` kiểm tra logic hình học liên quan, không phải QA workflow. |
| F20 | Export tiến trình QA JSON giả, import vào workspace test khác và xác nhận gộp dấu đã kiểm tra; import schema sai trên fixture riêng và xác nhận bị từ chối. | Chưa thấy test round-trip UI QA progress. |
| F21 | Đặt trạng thái một ID rồi bulk trên scene giả; mở audit và xác nhận giá trị/lịch sử. | `test_scene_status.py`, `test_scene_status_manager.py`, `test_status_statistics.cjs`. |
| F22 | Chạy work timer trên scene giả; pause/resume, kết thúc và đối chiếu work-info JSON/TXT chỉ trong thư mục giả. | `test_work_info_scene_filename.py`, `test_bulk_tracking_performance.py` kiểm tra một phần dữ liệu/báo cáo. |
| F23 | Dùng ledger giả trong môi trường test; preview, lưu và chuyển attribution test; đối chiếu audit/tổng trước và sau. Không nhập ledger thật. | Chưa thấy test UI admin preview/save/transfer. |
| F24 | Chọn profile giả (location/name), lưu, reload tool và xác nhận profile được nạp; dùng hai profile giả để kiểm tra tách account. Persistence profile qua restart đã xác minh ở mức API/file trên VM (2026-12-31); UI reload + 2 profile tách account chưa chạy. | `test_operator_account.py`, `test_operator_account_scope.cjs`. |
| F25 | `BLOCKED — không có endpoint test cô lập/task giả` trong lượt H3; không dùng endpoint live. | Chưa thấy test kết nối/tải task. |
| F26 | `BLOCKED — không có endpoint test cô lập/task giả` trong lượt H3; phụ thuộc endpoint F25. | Chưa thấy test download job end-to-end. |
| F27 | Đổi từng nhóm preference cần kiểm tra (ngôn ngữ, màu/point, range/QA, layout), reload và xác nhận giá trị được giữ trong workspace giả. | Chưa thấy test round-trip preference UI. |
| F28 | Mở Status Manager trên fixture giả; lọc ngày/account/scene/ID, đối chiếu số liệu, xác nhận trang chỉ xem không sửa status. | `test_scene_status_manager.py`, `test_status_statistics.cjs` kiểm tra API/statistics, không browser E2E. |
| F29 | Chuyển Vietnamese/Japanese/English/Myanmar rồi reload; xác nhận menu và nhãn được cập nhật, không mất trạng thái test cần giữ. | Chưa thấy test chuyển ngôn ngữ UI end-to-end. |
| F30 | Export annotation scene giả thành ZIP; mở ZIP và xác nhận có `result/<frame>.json` cho frame có dữ liệu, không có file ngoài fixture. | Chưa thấy test annotation ZIP export trong suite hiện có. |

## Kết quả lượt H3 — cập nhật cuối

- **Browser smoke duy nhất:** login modal xuất hiện trước startup API bootstrap; Escape hai lần không đóng modal (`services/tool3d/static/index.html:63-71`; `services/tool3d/static/app.js:175-200,1832`). Không kiểm chứng end-to-end cho annotation/review.
- **Tự động:** Tool3D Python 99/99, Node 56/56, deploy H2+H3 15/15, security HTTP suite 18/18; `bash -n`, `py_compile`, Compose config với env giả temp, clean Docker build sau fix và local container HTTP smoke (health/login/session/API/CSRF/uploads) đều pass. Raw socket test yêu cầu 400 cho Content-Length âm (`services/tool3d/tests/test_security.py:226-243`); code hiện đóng connection trước khi reject length sai/âm/quá giới hạn (`services/tool3d/app/server.py:1518-1535,1998-2001`). TDD ghi nhận RED timeout/không response trước fix, GREEN sau fix.
- **VM smoke (2026-12-31):** chạy trên VM `brycen-annotation` với project Compose cô lập `h3smoke-20261231` (không publish port, không chạm stack live `cvat`). Security HTTP smoke trong container 36/36 PASS (mirror `services/tool3d/tests/test_security.py:143-395`); persistence profile qua restart OK (`/data/operator_accounts.json`; `services/tool3d/app/server.py:351-378,1388`); login gate qua SSH direct-tcpip tunnel: dialog "Đăng nhập BRYCEN BPO 3D" (`services/tool3d/static/index.html:63-71`) hiển thị, Escape 2 lần không đóng; console 401/403 đúng kỳ vọng của đường http-tunnel (Origin `http://127.0.0.1:18771` không khớp `TOOL3D_ALLOWED_ORIGIN` — `deploy/docker-compose.prod.yml:285`; cookie `Secure` chặn login http theo thiết kế). Chi tiết: `docs/NOTES.md` mục "H3 — VM smoke hoàn tất — 2026-12-31".
- **Chưa chạy:** F1–F24 và F27–F30 chưa thực hiện thủ công (cần ingress HTTPS/Traefik của H4 + dữ liệu scene giả); VM smoke đã chạy nhưng chỉ phủ security/persistence/login-gate, không phải các luồng UI trên.
- **Blocked:** F25–F26 không chạy vì không có endpoint test cô lập với task giả; không dùng endpoint production.

## UI gate

Không tìm thấy UI E2E gate đặc thù Tool3D trong `tests/cypress`; các test Tool3D hiện có là Python/Node logic và kiểm tra source. Inventory hiện tại không nêu màn hình mới ngoài F1–F30, nên không thay đổi cấu hình UI gate. Checklist trên là kế hoạch kiểm thử; ngoài login-gate smoke đã nêu, các mục F1–F30 chưa được xác nhận thủ công trong lượt H3 (kể cả sau VM smoke 2026-12-31 — VM smoke chỉ phủ security/persistence/login-gate, không phải luồng UI đã đăng nhập).
