# Progress

- Đã lập baseline tài liệu Tool 3D theo code ở `tool3d-v2` / commit `426a00b83`: Features, Routes, UI, Dependencies và Security Notes.
- F-ID được reset theo baseline hiện tại vì tài liệu cũ không có trong repo/lịch sử.
- Đã chạy hai lượt suite Tool3D: Python 81/81 và Node 55/55 đạt ở cả hai lượt; 0 hỏng. Python test dùng workspace/temp giả riêng; không sửa mã Tool3D/test.
- Rà soát độc lập đã làm rõ giới hạn body: 2 MiB áp dụng cho route server chính, Status Manager có giới hạn riêng.
- Đã thêm `docs/BASELINE.md`, `docs/NOTES.md`, `docs/MANUAL_TESTS.md`; checklist F1–F30 chưa chạy thủ công.
- H0 hoàn tất tài liệu `docs/CVAT_MAP.md` và `docs/SMOKE.md`; xác minh citation/coverage bằng kiểm tra tài liệu inline. Chưa chạy Compose hoặc smoke thủ công; không sửa code.
- H1 hoàn tất branding: đổi thương hiệu CVAT sang BRYCEN ANNOTATION xong toàn bộ. Branding check (`utils/branding_check.py`) chuyển thành GREEN (0 issue). Đã sửa nhiều file: `cvat/settings/base.py`, `cvat/schema.yml`, `cvat/ui/src/*`, `cvat-core/src/server-proxy.ts`, template email (`invitation_message.html`, `email_confirmation_message.html`), `THIRD_PARTY_NOTICES.md`, `utils/branding_check.py`. Màu brand: primary #458018, highlight #7BBE35, error #D32F23, text #1A1A1A, bg #FFFFFF, bg phụ #F4F7F0, border #D9DFD2. Font Inter Variable tải vào; `ConfigProvider` antd wrap root. Logo/text header thay thế tất cả img/logo ngoài. Email template sạch Google fonts/fonts. Nút GitHub header xóa; Guide → `/api/swagger/`. Policy GitHub star → Disabled; News source URL → "". MIT license attribution giữ lại "based on CVAT (MIT)" nơi cần thiết.

## H2 — Production hardening (2026-12-30)

- Hoàn tất H2 theo `docs/ROADMAP.md`: thêm `deploy/docker-compose.prod.yml`, rule Traefik
  HTTPS (`deploy/traefik/rules/{tls,middlewares,grafana}.yml`), script
  `init-secrets.sh`, `gen-self-signed-cert.sh`, `compose.sh`, `backup.sh`, `restore.sh`,
  `deploy/.env.example`, `deploy/README.md`, và test `tests/deploy/test_h2_config.py`
  (10/10 pass).
- Build thành công ảnh công ty `brycen/cvat-server:2.87.0` và `brycen/cvat-ui:2.87.0` từ source;
  toàn bộ ảnh phụ thuộc pin digest; chỉ Traefik publish 80/443; HTTP→HTTPS 301; self-signed cert
  cho `192.168.249.75`; security headers, HSTS, cookie `Secure`/`HttpOnly`/`SameSite=Lax`,
  CSRF được kiểm tra; `/api/auth/register` trả 404; UI là BRYCEN ANNOTATION.
- Production settings bắt buộc secret, từ chối `ALLOWED_HOSTS=*` và URL HTTPS sai; đã kiểm tra
  PostgreSQL `scram-sha-256` từ chối mật khẩu sai/rỗng, Redis/Kvrocks `NOAUTH`, ClickHouse từ
  chối mật khẩu sai, Grafana từ chối `admin/admin`. Không ghi secret vào repo/docs.
- Backup/restore thực tế trên VM: backup có `SHA256SUMS`; restore `--yes` tạo safety backup,
  khôi phục DB + `cvat_data` + `cvat_keys`; marker tạo sau backup biến mất, dữ liệu backup trở
  lại, stack khởi động lại và API hoạt động. Phát hiện và sửa lỗi thiếu `-i` khi stream stdin
  trong restore, lỗi quyền ghi backup do container user 1000.
- Audit: `pip-audit` 134 gói/5 cảnh báo/4 gói; Yarn 130 security advisory/37 gói (2 critical,
  67 high, 54 moderate, 7 low); Trivy ảnh app (server 142 finding: 1 critical/8 high; UI 19:
  0 critical/9 high) và 8 ảnh phụ thuộc. Báo cáo tại `docs/SECURITY_AUDIT.md`; **chưa nâng
  dependency hay đổi digest ảnh**, chờ duyệt.
- Cập nhật `docs/CHANGES_TO_BASE.md`, `docs/NOTES.md`; `utils/branding_check.py` PASSED;
  `tests/deploy/test_h2_config.py` 10/10; chưa commit theo yêu cầu.