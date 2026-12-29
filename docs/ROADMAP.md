# Lộ trình H0 -> H7 (nền CVAT 2.87.0)

## Khuôn chung mỗi bước
1. `git status` sạch.
2. `/new`, chọn model làm, gõ lệnh của bước.
3. Đọc kế hoạch, gõ "Đồng ý".
4. `/new`, chọn model khác, `/verify Bước <tên>`.
5. Tự thử tay, rồi commit.
Việc bảo mật (H2, H3, H4): dán `git diff` (đã xoá secret) cho người có kinh nghiệm xem trước khi commit. Repo lớn nên ưu tiên model có ngữ cảnh lớn hoặc mạnh hơn ở H0 và H4.

## Chuẩn bị (tự làm, không dùng AI)
```bash
git clone https://github.com/cvat-ai/cvat.git cvat-company
cd cvat-company
git checkout -b main v2.87.0
git tag base-2.87.0
git remote remove origin
git remote add origin <repo-riêng-tư-công-ty>
git push -u origin main --tags
```
Chép kit này vào repo (AGENTS.md, docs/, branding/, .opencode/), điền branding/BRAND.md và thêm logo. Chép công cụ 3D hiện có vào `services/tool3d/` (một commit riêng). Chạy thử CVAT nguyên bản bằng docker compose trên VM, tạo tài khoản admin, thử tạo project/task 2D để chắc nền hoạt động. Gắn tag `base-verified`.

| Bước | Lệnh | Việc | Cách tự kiểm tra |
|---|---|---|---|
| H0 | /h0-map | Khảo sát cấu trúc, ghi docs/CVAT_MAP.md và docs/SMOKE.md (chỉ ghi tài liệu) | Bản đồ có dịch vụ, app Django, package UI, chỗ liên quan 3D, chỗ ghi thương hiệu/liên kết ngoài |
| H1 | /h1-brand | Đổi thương hiệu giao diện, email, Swagger, trang lỗi; bỏ liên kết/gọi ra ngoài của CVAT | Mở từng trang, grep chuỗi hiển thị; không còn logo/tên cũ; không request ra ngoài không cần thiết |
| H2 | /h2-secure | Cấu hình production: HTTPS, secret, tắt đăng ký mở, giới hạn tài nguyên, backup, build image riêng; kiểm tra phụ thuộc | Backup và restore thử; quét phụ thuộc có báo cáo |
| H3 | /h3-tool3d | Đóng gói công cụ 3D thành dịch vụ; sửa bảo mật theo mục 4 | Không đăng nhập thì mọi route 401; thử `../`; truy cập trực tiếp file bị chặn |
| H4 | /h4-bridge | Tích hợp 3D: bỏ canvas 3D, token, phiên, nhãn có version, mở tool từ job | Token job A không đọc job B; hết hạn khi đang vẽ không mất nhãn; 2D vẫn chạy |
| H5 | /h5-import | Nhập PCD/BIN, quét thư mục mẹ, kết nối LAN/Drive/Box | Zip độc bị chặn; thư mục mẹ tạo đúng task |
| H6 | /h6-projects | Chọn 2D/3D khi tạo project, huy hiệu, export 3D, sự kiện Analytics | Export đúng định dạng; Analytics hiện hoạt động 3D |
| H7 | /h7-ops | Load test 100 người, restore, tài liệu vận hành | Số đo CPU/RAM/disk/mạng; restore đúng |

Sau H7: thiết kế 3D SS (một bước thiết kế riêng), đổi tên nội bộ (tuỳ chọn), thử với người dùng thật 1-2 tuần.
