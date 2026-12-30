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
  `tests/deploy/test_h2_config.py` 10/10.
- Re-audit sau nâng: `pillow 13.0.0` còn 1 CVE chưa có bản vá; Yarn còn 13 advisory / 3 gói;
  Trivy server 138 finding (0 critical/8 high), Trivy UI 19 (0 critical/9 high).
- Redeploy VM với `fonttools 4.60.2`, `idna 3.15`, `sqlparse 0.6.1`, `pyarrow 26.0.1`,
  UI Yarn mới và Grafana 13.4.1: API 200, đăng ký 404, HTTP→HTTPS 301, stack chạy khỏe.
- Cấu hình backup cron hàng ngày lúc 02:30 qua `/etc/crontab`, chạy root để truy cập Docker.
  Đã tạo và xác minh backup thật `backup-20261230T040651Z`; PostgreSQL và hai volume đều có
  checksum SHA256 hợp lệ. Tạo superuser `itadmin`, password chỉ lưu root mode 600 ngoài repo.
- Cert công ty chưa được cung cấp: VM hiện giữ cert self-signed CN=192.168.249.75 đã khớp key.
- UI runtime đã sửa 2 undeclared branding config; build và deploy thành công; Playwright xác nhận
  `/auth/login` không còn page error, login `itadmin` thành công và redirect `/tasks`.
  **Grafana chunk 403 đã được khắc phục**: nguyên nhân là `passHostHeader: false` trong service grafana
  gây Traefik gửi Host=`grafana:3000` tới container; Grafana 13.x áp dụng CSRF Origin check cho request
  có session cookie, so sánh Origin (`192.168.249.75`) với Host; không khớp → 403. Thay đổi
  `passHostHeader: true`, Grafana nhận đúng Host = 192.168.249.75 → khớp Origin → trang tải hoàn tất.
  (Cũng đã thêm `GF_SECURITY_CSRF_TRUSTED_ORIGINS` như biện pháp dự phòng). Playwright flow CVAT login → 
  Grafana login → dashboard thành công, không còn `?chunkNotFound=true` hay 403 static chunk.

## H2 Hoàn tất ✓

Ngày: 2026-12-30 — Tất cả hạng mục H2 đã xong, khả năng dùng sản phẩm được xác nhận bằng Playwright.
- CVAT login → Tasks: ✓
- CVAT login → Analytics → Grafana dashboard: ✓
- Webhook Live 404 không ảnh hưởng (thiếu ClickHouse gRPC).

### Phân quyền Analytics/Grafana (đã duyệt) — 2026-12-30

- Cổng OPA (`analytics.rego` + CSV) cho phép **superuser HOẶC user có tick
  "Has access to analytics"**; OPA test PASS 48/48.
- Grafana chuyển sang anonymous **Viewer** sau forward-auth (theo thiết kế upstream): user hợp lệ
  vào thẳng dashboard, không cần mật khẩu Grafana thứ hai; user không đủ điều kiện bị 403 tại
  cổng CVAT. Chi tiết an ninh: `docs/NOTES.md`; sửa base: `docs/CHANGES_TO_BASE.md`.
- Verified E2E: itadmin (superuser) → dashboard; probe user có tick → 200; không tick → 403;
  Playwright vào thẳng `/analytics/d/...` không login Grafana, 0 lỗi request `/analytics`.
  Probe users đã xoá, còn lại `cvat`, `itadmin`.