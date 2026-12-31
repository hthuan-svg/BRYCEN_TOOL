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
- Rà soát toàn repo (audit): các chuỗi "CVAT" còn lại đều KHÔNG hiển thị trên trang: (1) tên package/internal `cvat.apps.*`, redis key `cvat:*`, env `CVAT_*`, image names — giữ theo Luật 4; (2) tên định dạng dữ liệu "CVAT 1.1", "CVAT for images/video 1.1" và format datumaro "cvat" — giữ để tương thích import/export/API contract (đổi sẽ phá dữ liệu người dùng); (3) copyright header — bắt buộc theo MIT; (4) comment/docstring chỉ dành cho dev; (5) User-Agent outbound `CVAT/{version}` trong `cvat/utils/http.py:13` — identifier HTTP nội bộ, giữ theo Luật 4; (6) `cvat-ui/dist` là build artifact cũ, sẽ được regenerate khi build image (Dockerfile.ui chạy yarn build), source đã sạch.
- Trang Django admin: `admin.site.site_header`/`site_title` = "BRYCEN ANNOTATION administration"/"BRYCEN ANNOTATION" (`cvat/urls.py:26-28`); app `verbose_name` không chứa CVAT.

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

## H3 Tool3D — authentication, deployment, verification — 2026-12-30

### Đã xác minh trong source

- Tool3D auth dùng signed session JWT với TTL 8 giờ. Credentials/signing key được đọc qua các biến `*_FILE`; auth-enabled startup yêu cầu đủ file secret và signing key có ít nhất 32 bytes (`services/tool3d/app/auth.py:17-23,30-40,57-64,79-91`).
- Login đặt session cookie `Secure`, `HttpOnly`, `SameSite=Lax` và CSRF cookie; các mutation yêu cầu session cùng CSRF cookie/header phù hợp và exact `Origin` so với `TOOL3D_ALLOWED_ORIGIN` (`services/tool3d/app/auth.py:123-143,162-165,192-223`). Login POST cũng đòi exact configured Origin; `/health` GET là public (`services/tool3d/app/auth.py:192-207`). Test `/health` xác nhận response không có wildcard CORS header (`services/tool3d/tests/test_security.py:161-165`).
- Login shell/static resources được mở trước xác thực, nhưng data/API/assets bị auth guard; Status Manager có cùng guard cho API dữ liệu, trong khi trang và static bootstrap được allowlist (`services/tool3d/app/server.py:135-137,1360-1378,1499-1504`; `services/tool3d/app/status_manager_server.py:29-32,63-85`). Direct `/uploads/` và `/api/browse` trả 404, đồng thời hai nút “Chọn…” đã gỡ; path nhập thủ công vẫn có trong dialog (`services/tool3d/tests/test_security.py:174-178,323-339`; `services/tool3d/static/index.html:126`).
- `do_POST` parse Content-Length trong `try`, reject giá trị không parse được, âm hoặc lớn hơn giới hạn và đặt `close_connection=True` trước khi raise; exception handler trả HTTP 400 (`services/tool3d/app/server.py:1518-1535,1998-2001`). Điều này tránh gọi `self.rfile.read(-1)` cho request có length âm.
- H3 là local shared credentials gate: không tạo CVAT user/job token, OPA authorization, hay H4 browser bridge. Đây không phải phân quyền theo người dùng/task. Luồng Annotation/Review hiện có chỉ nằm sau authentication; H3 không thay đổi annotation geometry/algorithms, file formats, coordinate system hoặc shortcuts (phạm vi H3 trong `docs/superpowers/plans/2026-12-30-h3-tool3d.md:13-19`).
- Compose tạo riêng service `tool3d`, image `brycen/tool3d:20261230`, private `cvat` network, không publish host port, volume `tool3d_data`, healthcheck, log rotation/resource limits và file-backed secrets (`deploy/docker-compose.prod.yml:273-307,382-391`). Dockerfile pin Python 3.12 image digest và chạy non-root UID/GID 10001 (`services/tool3d/Dockerfile:1-27`). Initializer từ chối secret directory có sẵn, không ghi vào `deploy/.env`, password nhập ẩn và secret values không được in ra (`deploy/init-tool3d-secrets.sh:4-32`).
- Script backup hiện có dump database và chỉ archive `cvat_data`/`cvat_keys`; restore cũng chỉ yêu cầu/khôi phục các artifact/volume đó, không có tooling cho `tool3d_data` (`deploy/backup.sh:20-38`; `deploy/restore.sh:30-35,57-68`). Đây là gap vận hành trước khi coi dữ liệu Tool3D production được backup đầy đủ.

### Giả định & điểm mờ

- (Đã giải quyết 2026-12-31) Credentials VM được cấp (SSH itadmin + sudo, mật khẩu chỉ qua stdin, không ghi log); VM smoke đã chạy với project cô lập, không chạm stack live — xem mục "H3 — VM smoke hoàn tất — 2026-12-31" bên dưới.
- Backup policy cho `tool3d_data` chưa được quyết định/triển khai; `deploy/backup.sh:24-38` và `deploy/restore.sh:30-35,57-68` chỉ xử lý database cùng hai volume CVAT nêu trên. Không giả định volume Tool3D đã nằm trong backup H2.
- Shared credential gate không xác định danh tính CVAT user hay quyền theo job; thiết kế xác thực/token và browser bridge thuộc H4, không nằm trong H3 (`docs/superpowers/plans/2026-12-30-h3-tool3d.md:5-7`).

### Kết quả kiểm thử H3 (lượt mới)

- Harness issue đã được xác định: `server.WORK` được resolve thành absolute path khi module import (`services/tool3d/app/server.py:56-63`). Khi discovery import `server` trước `test_security.py`, chỉ đặt lại `BRYCEN_BPO3D_HOME` trong module test không thay đổi global đã khởi tạo. Bản sửa test được mô tả là thêm kiểm tra workspace giả và ép `server.WORK` trong setup; lần chạy mới dùng workspace temp riêng. Test fixture cũ cũng cho thấy module được import sau khi gán env khi chạy độc lập (`services/tool3d/tests/test_security.py:26-45`).
- Xác minh mới nhất: Tool3D Python 99/99; Node 56/56; deploy H2+H3 15/15; security HTTP suite 18/18; `bash -n` init script, `py_compile`, Compose config với env giả temp, clean `docker build --no-cache` sau code fix và local container smoke đều pass. Smoke bao phủ health/login/session/API/CSRF/uploads; không phải production/VM E2E. Security test có raw-socket negative Content-Length case, kiểm tra response 400 (`services/tool3d/tests/test_security.py:226-243`). TDD RED là timeout/không có response trước fix; sau khi đóng connection trước lỗi, test GREEN.
- Playwright/in-app browser chỉ xác minh login modal hiển thị trước startup API calls và Escape hai lần không đóng được dialog (`services/tool3d/static/app.js:175-200`; startup gate trước API bootstrap tại `services/tool3d/static/app.js:1832`). Không có browser E2E khác được chạy.
- (Đã cập nhật 2026-12-31) VM smoke đã chạy trên project Compose cô lập, không kết nối stack live — chi tiết mục "H3 — VM smoke hoàn tất — 2026-12-31" bên dưới. Chưa chạy đầy đủ F1–F30: F25–F26 vẫn `BLOCKED — không có endpoint test cô lập/task giả`; F1–F24 và F27–F30 cần ingress HTTPS H4 + scene giả. Vì thế vẫn chưa tuyên bố H3 end-to-end acceptance hoàn tất.

### Tình trạng dữ liệu workspace được phát hiện

Một file dữ liệu workspace vẫn modified do suite trước đó thêm profile test. Theo trạng thái được báo cáo, chủ dữ liệu chỉ xem diff; không khôi phục, ghi đè hoặc xóa file, đang chờ chủ dữ liệu quyết định. Không truy cập workspace trong lượt cập nhật này và không ghi tên profile hay nội dung dữ liệu vào tài liệu.

## H3 — VM smoke hoàn tất — 2026-12-31

### Đã xác minh (output lệnh chạy trên VM trong phiên này)

- VM `brycen-annotation` (192.168.249.75, Ubuntu 22.04, Docker server 29.10.2). Truy cập SSH bằng itadmin + sudo; mật khẩu qua stdin, không bao giờ in ra output/log; script tạm ở `/tmp` đã tự xoá. Không ghi secret/credential vào tài liệu.
- Tái sử dụng project Compose cô lập có sẵn `h3smoke-20261231` tại `/home/itadmin/h3-smoke-20261231`: compose files = `docker-compose.yml` + `deploy/docker-compose.prod.yml` (label `com.docker.compose.project.config_files`), network `h3smoke-20261231_cvat`, volume fresh `h3smoke-20261231_tool3d_data`, container `h3smoke-20261231-tool3d-1`, không publish port nào — khớp cấu hình service `tool3d` không có `ports` (`deploy/docker-compose.prod.yml:273-307`). Stack live `cvat` (18 container) uptime 16–23h không đổi trước/sau; network live là `cvat_cvat` — tách biệt hoàn toàn.
- Source trên VM khớp md5 105/105 file so với working tree local (ngoại trừ `workspace/`). Image `brycen/tool3d:20261230` build 2026-12-31T01:02Z chứa guard `if n < 0` (`services/tool3d/app/server.py:1529` trên VM; đã xác minh guard cùng dòng ở local). Container chạy uid/gid 10001, healthy, healthcheck exit 0.
- HTTP security smoke chạy BÊN TRONG container (mirror `services/tool3d/tests/test_security.py:143-395`): 36/36 PASS. Phạm vi: health public không wildcard CORS; login gate không còn browse buttons; /app.js và /auth-config.js public không lộ secret; /api/ontology và /asset/* 401 khi chưa login; sai mật khẩu 401; cross-origin 403; origin thừa slash 403; login đúng 200 với cookie `Secure`/`HttpOnly`/`SameSite=Lax` (`services/tool3d/app/auth.py:138-141`); mutation session+CSRF 200, thiếu CSRF 403, sai Origin 403; session expired/tampered/malformed 401 cho cả đọc và ghi; /api/browse và các biến thể /uploads (kể cả %2e%2e, %5c, double-encode) 404 (route không còn, rơi về fallback 404 tại `services/tool3d/app/server.py:1504`); raw socket Content-Length âm trả 400 ngay, không treo (`services/tool3d/app/server.py:1518-1531,1999`); Status Manager cùng ranh giới session (401/200, lifetime 403/200).
- Persistence: profile test được ghi vào volume (`/data/operator_accounts.json`; code ghi/đọc tại `services/tool3d/app/server.py:351-378`). Restart container (RestartCount 0, healthy lại); file và `/api/operator-accounts` (`services/tool3d/app/server.py:1388`) đều trả lại profile sau restart. Volume chỉ chứa dữ liệu giả: activity.log, tool_instance.json, operator_accounts.json với 1 profile test.
- Browser qua SSH direct-tcpip tunnel tới IP container (KHÔNG publish port): login dialog "Đăng nhập BRYCEN BPO 3D" (`services/tool3d/static/index.html:63-71`) hiển thị; Escape 2 lần không đóng gate (open=true cả hai lần); console đúng kỳ vọng 401 `/api/auth/session` và 403 `/api/app-lifetime` — Origin `http://127.0.0.1:18771` không khớp `TOOL3D_ALLOWED_ORIGIN` (`deploy/docker-compose.prod.yml:285`), là đặc tính của đường test http-tunnel; cookie `Secure` nên login đầy đủ qua http bị chặn bởi thiết kế.

### Giả định & điểm mờ (cập nhật 2026-12-31)

- VM smoke là kiểm tra cô lập trên container mới, chưa phải acceptance end-to-end: các luồng UI đã đăng nhập F1–F24/F27–F30 với scene giả cần ingress HTTPS/Traefik của H4 và dữ liệu scene giả, chưa chạy.
- F25–F26 vẫn `BLOCKED — không có endpoint test cô lập/task giả`; không dùng endpoint thật thay thế.
- 401/403 trong console qua http-tunnel là hành vi đúng thiết kế (Origin không khớp + cookie `Secure`), không phải lỗi cần sửa; khi có HTTPS ingress của H4 cần chạy lại để xác nhận luồng login đầy đủ.
- Đã chốt H3 (2026-12-31); các thay đổi H3 đã được commit theo nhóm logic (code/deploy/tests, rồi docs); không push; working tree giữ nguyên; không có thay đổi mới nào lên file base CVAT.