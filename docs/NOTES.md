# Notes

## Tool3D test baseline — 2026-12-29

### Lượt đầu

| Lượt | Suite | Đạt | Hỏng | Lỗi runner/test | Bỏ qua | Exit |
|---|---|---:|---:|---:|---:|---:|
| Đầu | Python `unittest` (12 file) | 81 | 0 | 0 | 0 | 0 |
| Đầu | Node `node:test` (9 file) | 55 | 0 | 0 | 0 | 0 |
| Đầu | **Tổng** | **136** | **0** | **0** | **0** | — |
| Cuối | Python `unittest` (12 file) | 81 | 0 | 0 | 0 | 0 |
| Cuối | Node `node:test` (9 file) | 55 | 0 | 0 | 0 | 0 |
| Cuối | **Tổng** | **136** | **0** | **0** | **0** | — |

### Nhóm nguyên nhân test hỏng

Không có test hỏng ở hai lượt, nên không có nguyên nhân hỏng để phân loại. Các nhóm assertion/behavior, setup/dependency, timing/concurrency và runner/environment đều có 0 failure. Không sửa test hoặc mã công cụ.

Một warning được in trong output của cả hai lượt không phải test failure: `test_post_commit_audit_error_is_returned_as_warning` (`services/tool3d/tests/test_scene_refresh.py:53-62`) cố ý inject `PermissionError('work-info file is locked')`, rồi xác nhận lỗi audit được trả dưới dạng warning. Suite Python kết thúc `OK` ở cả hai lượt với exit code 0.

### Lượt chạy lại

Đã chạy lại cùng hai lệnh, cùng scope sau khi cập nhật tài liệu. Kết quả giữ nguyên: 136 đạt, 0 hỏng/lỗi/bỏ qua; exit code của Python và Node đều 0. Không có lỗi cần sửa.

## H1 Branding — 2026-12-29

- Full rebranding from CVAT to BRYCEN ANNOTATION: visual identity, URLs, email templates, theme colors, fonts, and asset replacements.
- All user-visible CVAT references replaced with BRYCEN ANNOTATION branding; external links/requests removed or replaced with internal equivalents.
- MIT license attribution ("based on CVAT (MIT)") preserved where required by license terms; whitelisted in `utils/branding_check.py`.
- No remote to upstream CVAT; no upstream code merged.
- Package/internal names (`cvat_ui`, `CVAT_*` env vars, Docker image) kept unchanged per rule.
- Security-sensitive changes (auth, Origin/CSRF, file paths, OPA rules) documented; no checks loosened to test.
- Email templates cleaned of Google webfonts, remote logos, and external fonts; system fonts (Helvetica/Arial) used instead.
- Brand colors applied consistently: primary #458018, highlight #7BBE35, error #D32F23, text #1A1A1A, bg #FFFFFF, border #D9DFD2.
- `ConfigProvider` (antd) wrapped root in `cvat-ui/src/index.tsx` with brand tokens.
- `PAID_PLACEHOLDER_CONFIG.url = null`; pricing button only renders when `url` truthy.
- `CVAT_DOCS_URL=""`; `CVAT_NEWS_SOURCE_URL` default → ""; Guide button → `/api/swagger/` (internal Spectacular docs).
- Growth: `GITHUB_STAR_PROMPT_POLICY` → Disabled; about page name/description updated.
- Third-party notices created: `THIRD_PARTY_NOTICES.md` with CVAT MIT, Inter OFL, Redoc MIT attributions.

## H2 Production hardening — 2026-12-30

- Production overlay `deploy/docker-compose.prod.yml` (không sửa `docker-compose.yml`)
  dùng project `cvat`; build `brycen/cvat-server:2.87.0` và `brycen/cvat-ui:2.87.0` từ source,
  worker dùng lại server image. Toàn bộ ảnh phụ thuộc pin tag + digest; base build args trong
  `Dockerfile`/`Dockerfile.ui` cũng được pin digest.
- `deploy/init-secrets.sh` tạo `deploy/.env` mode 600, từ chối ghi đè, sinh secret ngẫu nhiên
  cho Django, PostgreSQL, Redis in-memory/on-disk, ClickHouse, Grafana. Không ghi secret vào docs
  hay commit; `.env`, `certs/`, `backups/` đã được `.gitignore`.
- Production settings từ chối thiếu secret, `ALLOWED_HOSTS=*`, `CSRF_TRUSTED_ORIGINS` hoặc
  `CVAT_BASE_URL` không phải HTTPS. `ALLOW_REGISTRATION=False` và route `/api/auth/register`
  bị bỏ khỏi URL patterns nếu tắt. Cookie session/CSRF có `Secure`; session có `HttpOnly`;
  CSRF được xác minh (logout thiếu token trả 403, có token + Origin trả 200).
- Miễn trừ validation/security flags chỉ áp dụng khi `DJANGO_SETTINGS_MODULE` là
  `cvat.settings.testing_rest` hoặc `cvat.settings.email_settings` — phục vụ test harness/email
  compose của base. Mọi cấu hình production thường (mặc định `cvat.settings.production`) đều
  thực thi đầy đủ. Không nới điều kiện này cho module khác.
- `InternalServiceTLSMiddleware` đánh dấu các request HTTP nội bộ (`cvat-server`, `cvat_server`,
  `localhost`, `127.0.0.1`) là HTTPS để `SECURE_SSL_REDIRECT` không chặn OPA bundle polling và
  Traefik forward-auth; request ngoài vẫn đi qua Traefik HTTPS. Các host này chỉ được thêm vào
  `ALLOWED_HOSTS` qua `init-secrets.sh`, và port backend không publish ra ngoài.
- HTTPS: Traefik chỉ publish 80/443; HTTP 80 redirect 301 sang HTTPS 443. Rule TLS mới
  `deploy/traefik/rules/{tls,middlewares,grafana}.yml`; Grafana router chỉ `websecure` và vẫn
  sau forward-auth CVAT; anonym access tắt, basic login bật, mật khẩu admin sinh ngẫu nhiên.
- Lỗi build UI do `@font-face` trong SCSS lồng nhau bị resolve URL theo thư mục component đã
  được sửa bằng cách chuyển sang `cvat-ui/src/assets/fonts/fonts.css` (file tĩnh CopyPlugin đã
  sao chép) và link trong `cvat-ui/src/index.html`. Không thay đổi font hay giao diện.
- Lỗi Traefik router `cvat@docker`: rule multiline của base bị YAML giữ newline nên Traefik
  không parse được, làm `/api/*` rơi về UI fallback. Overlay ghi rule `cvat` thành một dòng;
  test bổ sung kiểm tra rule không chứa newline.
- Backup/restore: `deploy/backup.sh` dùng `pg_dump -Fc`; archive `cvat_data`/`cvat_keys` được
  stream qua stdout (`docker run --entrypoint tar ... > file`) để tránh lệch UID container/host.
  `deploy/restore.sh` kiểm tra `SHA256SUMS`, tạo safety backup vào `backups/pre-restore/`,
  stop app services, `pg_restore --clean --if-exists --single-transaction`, rồi restore volume
  bằng stdin (`docker run --rm -i ...`) và bật lại stack; bắt buộc `--yes`. Đã diễn tập thật:
  marker DB/volume tạo sau backup biến mất sau restore, dữ liệu trước backup trở lại, stack khỏe.
- `deploy/README.md` ghi chú trường hợp volume PostgreSQL cũ có `pg_hba` trust: cần xoay mật
  khẩu role trước khi chuyển sang H2 (không xoá volume). VM mới không gặp trường hợp này.
- Audit phụ thuộc/image chỉ báo cáo trong `docs/SECURITY_AUDIT.md`; **không nâng dependency hay
  đổi digest ảnh nào** khi chưa được duyệt.
- Runtime đã kiểm tra trên VM: chỉ Traefik có port publish; HTTP→HTTPS; API `/api/auth/rules`
  và `/api/server/about` trả 200; `/api/auth/register` 404; `/api/server/about` trả thông tin
  BRYCEN; login tạo cookie `Secure`/`HttpOnly`; PostgreSQL TCP từ chối mật khẩu sai/rỗng, redis
  và kvrocks trả `NOAUTH`, ClickHouse từ chối mật khẩu sai, Grafana từ chối `admin/admin`;
  `ALLOWED_HOSTS=*` và thiếu secret bị production settings từ chối.
- Admin test `itadmin` được tạo bằng Django `createsuperuser`; password sinh ngẫu nhiên không
  ghi vào repo/docs, lưu ngoài repo tại `/root/.cvat-itadmin-password` mode 600. Đây là tài
  khoản vận hành VM, không phát hành credential qua kênh chat.
- Backup cron chạy 02:30 hàng ngày bằng `/etc/crontab` root để truy cập Docker socket. Test
  backup thật tạo `backup-20261230T040651Z`, checksum PostgreSQL/data/keys đều OK. Backup
  dở trước đó không được xoá theo luật giữ dữ liệu.
- Cert hiện tại là self-signed CN=192.168.249.75, cert/key khớp public key. Chưa có cert công
  ty; không tự tạo thay thế mới vì SAN/issuer/private key do tổ chức cấp.
- Theo quyết định H2-A: giữ dữ liệu test và không nâng dependency major/CVE ngoài phạm vi đã duyệt;
  dọn tài khoản test `h2probe` và backup dở `backup-20261230T024900Z` nếu còn, giữ tất cả backup
  hợp lệ, không xóa thư mục `pre-restore/`.

### Grafana Chunk 403 - giải pháp

Sau khi deploy, trình duyệt nhận lỗi Grafana `ChunkLoadError/403` sau khi login gần đây. Phân tích:

- Grafana 13.x áp dụng kiểm tra CSRF Origin đối với request có session cookie.
- Traefik `forwardauth` gửi request tới Grafana với `passHostHeader: false`, khiến Host gốc
  (`192.168.249.75`) bị thay bằng `grafana:3000`.
- Grafana so sánh `Origin: https://192.168.249.75` với Host nhận được `grafana:3000` → không khớp → 403
  với body "origin not allowed" → static chunk và API củaỷ bị chặn.

**Fix**: 
1. `deploy/traefik/rules/grafana.yml`: đổi `passHostHeader: false` → `passHostHeader: true`
   (xóa middleware `strip-prefix` vì Grafana 13 có `serve_from_sub_path=true`)
2. `deploy/docker-compose.prod.yml`: thêm `GF_SERVER_SERVE_FROM_SUB_PATH: "true"` và
   `GF_SECURITY_CSRF_TRUSTED_ORIGINS` như biện pháp dự phòng.

**Bảo mật**: Thay đổi giữ nguyên hoạt động forward-auth và authentication flow; chỉ thay đổi
cách Traefik truyền Host header để Grafana validate đúng Origin.

### Quyền truy cập Analytics/Grafana — 2026-12-30 (đã duyệt)

Yêu cầu: account được vào Analytics/Grafana là account **superuser** hoặc có tick
**"Has access to analytics"** trong Profile khi tạo user. Thực hiện 2 thay đổi:

1. **Cứng hoá cổng OPA** (`cvat/apps/log_viewer/rules/analytics.rego`): trước đây rego chỉ đọc
   flag `has_analytics_access`; superuser chỉ vào được nhờ signal tự động gán flag
   (`cvat/apps/engine/signals.py:66-81`, bỏ qua khi import fixture `raw=True`). Thêm nhánh
   `allow if input.auth.user.privilege == "admin"` để cổng itself đúng literal spec; thêm dòng
   `Privilege=admin` tương ứng vào `cvat/apps/log_viewer/rules/tests/configs/analytics.csv`.
   OPA test PASS 48/48 (`compose run cvat_opa test cvat/apps/*/rules`).
2. **Đổi mô hình đăng nhập Grafana** (`deploy/docker-compose.prod.yml`): từ "login form + basic
   auth + 1 mật khẩu admin chung" (H2) về mô hình upstream — `GF_AUTH_ANONYMOUS_ENABLED=true`,
   `GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer`, `GF_AUTH_DISABLE_LOGIN_FORM=true`,
   `GF_AUTH_BASIC_ENABLED=false`. Lý do: với login riêng, user thường có tick vẫn không thể vào
   vì không có mật khẩu Grafana; quyền quyết định phải nằm ở cổng CVAT (forward-auth OPA), đúng
   thiết kế upstream (`docker-compose.yml:382-385` — upstream dùng `ANONYMOUS_ORG_ROLE=Admin`,
   ta hạ xuống `Viewer` an toàn hơn).

**Đánh giá an ninh**: Grafana không publish port ra ngoài (chỉ traefik expose); mọi request
`/analytics/*` bắt buộc qua forward-auth CVAT với session/Authorization CVAT. Ai không superuser
và không có tick → 403 tại cổng, không chạm được Grafana. Người hợp lệ vào dashboard với role
Viewer (chỉ xem; sửa dashboard cần admin sửa provisioning). Giữ nguyên
`GF_SECURITY_ADMIN_PASSWORD` (không dùng cho UI vì tắt basic/login form) và các thiết lập
CSRF/sub-path đã duyệt. Verified E2E: itadmin (superuser) → 200 dashboard; user thường có tick →
200; không tick → 403; Playwright vào thẳng `/analytics/d/...` không login Grafana, 0 lỗi
request `/analytics`.