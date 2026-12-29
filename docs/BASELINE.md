# Tool3D test baseline

## Phạm vi

- Chạy toàn bộ suite hiện có trong `services/tool3d/tests`: Python `unittest` và Node.js built-in `node:test`.
- Không chạy suite CVAT ở repo root; không sửa mã Tool3D/test, không sửa các test hỏng và không commit.
- Python import `services/tool3d/app/server.py`, nơi workspace được khởi tạo từ `BRYCEN_BPO3D_HOME` (`server.py:55-64`). Mỗi lượt Python phải dùng `TEMP`, `TMP` và `BRYCEN_BPO3D_HOME` trỏ tới thư mục giả riêng bên dưới `%LOCALAPPDATA%\Temp\opencode`; không dùng `services/tool3d/workspace`.
- Bộ test có 12 file Python và 9 file `.cjs`. HTTP integration tests chỉ bind `127.0.0.1` với port động. Không phát hiện gọi endpoint ngoài.

## Môi trường và lệnh

Môi trường lượt đầu: Windows; Python 3.10.11; Node.js v24.15.0. Chạy từ thư mục gốc repo. Dùng PowerShell để cô lập Python test data:

```powershell
$testRoot = Join-Path $env:LOCALAPPDATA ('Temp\opencode\tool3d-test-<run-id>')
New-Item -ItemType Directory -Path $testRoot | Out-Null
$env:TEMP = $testRoot
$env:TMP = $testRoot
$env:BRYCEN_BPO3D_HOME = Join-Path $testRoot 'workspace'
python -m unittest discover -s services/tool3d/tests -p 'test_*.py'
```

Mỗi lần chạy, thay `<run-id>` bằng chuỗi mới để không dùng lại thư mục của lượt trước. Lệnh Node đọc test/source và không dùng workspace:

```powershell
node --test 'services/tool3d/tests/test_*.cjs'
```

Python command thực tế của cả hai lượt gọi `%LOCALAPPDATA%\Programs\Python\Python310\python.exe` (Python 3.10.11); Node glob đã chạy với Node v24.15.0 và chọn suite thành công.

## Kết quả

| Lượt | Python | Node | Tổng |
|---|---:|---:|---:|
| Baseline ban đầu | 81 đạt, 0 hỏng/lỗi/bỏ qua; exit 0 | 55 đạt, 0 hỏng/cancelled/bỏ qua/todo; exit 0 | 136 đạt, 0 hỏng |
| Chạy lại sau cập nhật tài liệu | 81 đạt, 0 hỏng/lỗi/bỏ qua; exit 0 | 55 đạt, 0 hỏng/cancelled/bỏ qua/todo; exit 0 | 136 đạt, 0 hỏng |

Python chạy trong 2.530 giây ở lượt đầu và 3.214 giây ở lượt cuối; Node chạy trong 0.412 giây và 0.333 giây tương ứng. Python in một cảnh báo được tạo có chủ đích bởi `test_post_commit_audit_error_is_returned_as_warning` (`services/tool3d/tests/test_scene_refresh.py:53-62`) ở cả hai lượt: test inject `PermissionError` và xác nhận được trả như warning. Test vẫn pass, exit code là 0.

Cả hai lượt đều không có test hỏng; phân nhóm và kết quả cuối được ghi trong `docs/NOTES.md`.

## Dữ liệu kiểm thử giả

- Suite tự tạo thư mục tạm bằng `TemporaryDirectory`, JSON nhỏ với scene/frame/track test, cùng trạng thái giả như `A_Done`, `C_Done`, `SC_Done`, `PASS`.
- JavaScript dùng mảng tọa độ LiDAR `Float32Array` được tạo trong test; `test_auto_lwh_lidar_heading.cjs` tạo point cloud xác định bằng vòng lặp. Một số test dùng box giả như center `[0,0,0]`, size `[1,1,1]`, rotation `[0,0,0]`.
- Fixture dùng nhãn test như `Scene A`, `Scene 01`, `Car`, `Pedestrian`, ID `track-1` và account giả. Không có dữ liệu scene/customer thật, secret, token, endpoint production, ảnh thật hoặc file PCD/BIN thật được dùng trong hai lượt tự động.
- Các bước tạo PCD/BIN/ảnh giả cho kiểm thử thủ công là yêu cầu chuẩn bị tương lai trong `docs/MANUAL_TESTS.md`; chúng chưa được tạo hoặc chạy trong lượt baseline này.

## UI gate

Không tìm thấy Tool3D-specific Cypress/Playwright E2E spec; suite tự động hiện tại kiểm tra logic Python/JavaScript và một số nguồn UI, không chạy workflow trên browser. Không có F31+ screen trong `docs/FEATURES.md`; không thay đổi UI gate. Các thao tác chưa được xác minh bằng browser nằm trong `docs/MANUAL_TESTS.md`.
