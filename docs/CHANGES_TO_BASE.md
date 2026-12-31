# Changes to CVAT base

## Tác vụ tài liệu Tool 3D — 2026-12-29

- **File source của CVAT base được sửa:** Không có.
- **Thay đổi:** Chỉ tạo/cập nhật Markdown dưới `docs/` để mô tả baseline hiện tại của `services/tool3d`.
- **Lý do/bước:** Inventory tài liệu cho tích hợp Tool 3D; không đổi hành vi hay code của base.

## Baseline kiểm thử Tool3D — 2026-12-29

- **File source của CVAT base hoặc Tool3D được sửa:** Không có. Test source hiện có cũng không bị sửa.
- **Thay đổi tài liệu:** Tạo `docs/BASELINE.md`, `docs/NOTES.md`, `docs/MANUAL_TESTS.md` và thiết kế/kế hoạch trong `docs/superpowers/`; cập nhật `docs/PROGRESS.md` và mục này.
- **Lý do/bước:** Chạy suite Python/Node hiện có, ghi baseline và các luồng F1–F30 cần kiểm tra thủ công. `docs/FEATURES.md` không liệt kê F31+ hoặc tính năng "Đổi"; không suy diễn test mới. Không commit theo yêu cầu.

## H1 — Branding — 2026-12-29

- **File source của CVAT base được sửa:** Nhiều file qua `cvat/`, `cvat-ui/`, `cvat-core/` và thư mục template email.
- **Thay đổi:** Đổi toàn bộ thương hiệu từ CVAT sang BRYCEN ANNOTATION: nhận diện trực quan, URL, template email, màu sắc theme, font và thay thế tài nguyên. Tất cả các chuỗi hiển thị CVAT do người dùng thấy được thay bằng thương hiệu BRYCEN ANNOTATION; các liên kết/request ngoài được xóa hoặc thay bằng tương đương nội bộ; ghi nhận phép MIT giữ nguyên nơi cần thiết.
- **Lý do/bước:** Thực hiện H1 branding theo `docs/ROADMAP.md`; thay thế tất cả chuỗi CVAT nhìn thấy bởi người dùng bằng BRYCEN ANNOTATION, xóa các liên kết/request ngoài, áp dụng màu và font công ty (Inter Variable), và đảm bảo ghi nhận phép MIT ("© BRYCEN ANNOTATION. Nền tảng dựa trên CVAT (MIT).") được giữ nguyên nơi yêu cầu.

### Các tệp đã sửa (file changes):

- `cvat/settings/base.py`: Đặt `CVAT_DOCS_URL=""`, `LOGO_FILENAME="logo.png"`, `ABOUT_INFO` subtitle là "BRYCEN ANNOTATION", `DEFAULT_FROM_EMAIL` env mặc định `bpovn_leader@brycen.com.vn`; Cài đặt SPECTACULAR: TITLE → "BRYCEN ANNOTATION REST API", DESCRIPTION → "REST API for BRYCEN ANNOTATION, a web-based data annotation platform based on CVAT (MIT).", CONTACT name → "BRYCEN ANNOTATION team", email → `bpovn_leader@brycen.com.vn`, URL LICENSE → `https://opensource.org/licenses/MIT`, TOS → None, EXTERNAL_DOCSremoved; REDOC_DIST đường dẫn cục bộ `/static/redoc/redoc.standalone.js`.
- `cvat/apps/engine/views.py`: Tên/Mô tả trang About cập nhật; dòng credit MIT "based on CVAT (MIT)" giữ nguyên như yêu cầu phép.
- `cvat/schema.yml`: Tiêu đề/miêu tả/contact/license/URL OpenAPI thay bằng giá trị BRYCEN ANNOTATION; termsOfServiceremoved; URL LICENSE → `https://opensource.org/licenses/MIT`.
- `cvat/apps/engine/urls.py`: Nút Guide giờ định tuyến đến `/api/swagger/` (SpectacularSwaggerView nội bộ, permission_classes=[]).
- `cvat/apps/growth/default_settings.py`: `GITHUB_STAR_PROMPT_POLICY` → Disabled; `CVAT_NEWS_SOURCE_URL` mặc định → "".
- `cvat/ui/src/config.tsx`: Xóa URL CHANGELOG/LICENSE/DISCORD/GITHUB/GUIDE/GITHUB_IMAGE_URL/UPGRADE_GUIDE_URL/OUTSIDE_PIC_URL; `PAID_PLACEHOLDER_CONFIG.url = null`; nút pricing chỉ render khi `url` truthy.
- `cvat/ui/src/components/header/header.tsx`: Văn bản/license modal About cập nhật; nút GitHub header xóa; nút Guide → `/api/swagger/`.
- `cvat-ui/src/assets/fonts/InterVariable.woff2`: Font Inter Variable mới tải (344KB từ rsms.me); `signing-common` chuyển sang 'Inter'; CopyPlugin pattern copies `src/assets/fonts/*` → `assets/fonts/`. (Cập nhật H2: `@font-face` không còn đặt trong SCSS mà chuyển sang `cvat-ui/src/assets/fonts/fonts.css`, xem mục H2 bên dưới.)
- `cvat-ui/src/index.html`: Tiêu đề/meta/favicon/apple-touch-icon cập nhật; Google Fonts xóa; màu thương hiệu áp dụng.
- `cvat-ui/src/base.scss`: Thay thế toàn bộ biến màu brand ($text-color, $hover-menu-color, $completed-progress-color, $validation-progress-color, $border-color-1/2, $notification-*, $danger/ok/info-icon-color, $active-label-background-color, $slider-color).
- `cvat-ui/src/index.tsx`: `ConfigProvider` (antd) bao bọc root root với token thương hiệu (colorPrimary #458018, colorLink #458018, colorError #D32F23, colorTextBase #1A1A1A, borderRadius 8).
- `cvat-core/src/server-proxy.ts`: Thay thế tất cả 7 chuỗi CVAT→"the platform".
- `cvat/ui/src/components/whats-new/announcement-carousel.tsx`: Cập nhật cho branding.
- `cvat-ui/src/components/github-star-prompt/github-star-modal.tsx`: Cập nhật text; policy Disabled.
- `cvat-ui/src/components/whats-new/release-summary.tsx`: 3 chỗ cập nhật.
- `cvat-ui/src/components/paid-feature-placeholder.tsx`: Render nút pricing có điều kiện (kiểm tra `url` truthy).
- `cvat/ui/src/components/left-group.tsx:97`, `cvat/ui/src/components/objects-list.tsx:194`, `cvat/ui/src/components/shortcut-settings.tsx:150`, `cvat/ui/src/components/tasks-actions.ts:307`: Cập nhật cho branding.
- `cvat/apps/organizations/templates/invitation/invitation_message.html`: Google webfonts xóa; logo img → text header "BRYCEN ANNOTATION" #458018; Source Sans Pro → Helvetica, Arial, sans-serif; nút confirm bg #FF7200 → #458018; "organization in CVAT at" → "organization in BRYCEN ANNOTATION at".

### H1 rà soát mở rộng (audit toàn repo, 2026-12-29) — các file gốc sửa thêm:

- `cvat/apps/engine/task.py`: `status_message` "CVAT is preparing data chunks" → "The platform is preparing data chunks" (hiển thị trong UI khi tạo task); 2 error message FileNotFoundError bỏ URL `docs.cvat.ai/dataset_manifest` (hiển thị cho người dùng khi lỗi manifest).
- `cvat/apps/engine/serializers.py`: `help_text` "The main reason the user uses CVAT." → "uses the platform."; docstring `DataSerializer` và `use_cache`/`copy_data` help_text bỏ URL `docs.cvat.ai` (vào Swagger qua drf-spectacular); "16-value CVAT cuboid format" → "16-value standard cuboid format".
- `cvat/apps/engine/views.py`: docstring mô tả data upload bỏ URL `docs.cvat.ai/dataset_manifest` (vào schema Swagger).
- `cvat-ui/plugins/cache/src/ts/components/settings-component.tsx`: alert "Open CVAT over HTTPS" → "Open the platform over HTTPS" (hiển thị trong UI khi không phải HTTPS).
- `cvat/schema.yml` (sửa tay, khớp source): summary "Get basic CVAT information" → "Get basic platform information"; bỏ khối `externalDocs` (description "CVAT documentation", url docs.cvat.ai); đồng bộ 5 description/help_text với source đã sửa (cuboid format, uses the platform, copy_data, use_cache, dataset manifest).
- `utils/branding_check.py`: thêm `task.py`, `serializers.py`, `schema.yml` vào `SCAN_PATHS`; thêm `schema.yml`, `task.py`, `serializers.py`, plugin cache settings-component vào `CVAT_STRING_FILES` — kiểm tra vĩnh viễn các điểm vừa phát hiện.
- `THIRD_PARTY_NOTICES.md`: Tạo mới với CVAT MIT, Inter OFL, Redoc MIT attribution.
- `utils/branding_check.py`: Cập nhật để whitelist các dòng credit "based on CVAT (MIT)" được yêu cầu bởi luật MIT; thêm pattern `SOURCE_CREDIT_RE`.

### Giá trị thương hiệu trực quan:

- Primary: #458018, Highlight: #7BBE35, Error: #D32F23, Text: #1A1A1A, BG: #FFFFFF, Subsidiary bg: #F4F7F0, Border: #D9DFD2

### Template email đã sửa:

- `cvat/apps/iam/templates/account/email/email_confirmation_message.html`: Tổng sạch - xóa Google @font-face, Source Sans Pro → Helvetica/Arial, logo img → text header "BRYCEN ANNOTATION" #458018, màu nút confirm #FF7200 → #458018.
- `cvat/apps/organizations/templates/invitation/invitation_message.html`: Cùng mẫu - xóa Google webfonts, logo thay bằng text header, thay đổi font/màu.

### Lưu ý:

- Kiểm tra branding (`utils/branding_check.py`): Đã chuyển thành GREEN (0 issue).
- Ghi nhận phép MIT ("based on CVAT (MIT)") giữ nguyên trong `cvat/apps/engine/views.py` và `THIRD_PARTY_NOTICES.md`; whitelist trong script kiểm tra.
- Không có remote về upstream CVAT; không code upstream merge; tất cả chuỗi hiển thị bởi người dùng được đổi thương hiệu.
- Tên package/internal (`cvat_ui`, biến môi trường `CVAT_*`, Docker image) giữ nguyên theo quy tắc.
- Tất cả các thay đổi liên quan đến bảo mật (auth, Origin/CSRF, đường dẫn file, quyền, quy tắc OPA) được ghi chú trong `docs/NOTES.md`.

## H2 — Production hardening — 2026-12-30

- **File base của CVAT được sửa:** `.gitignore`, `Dockerfile`, `Dockerfile.ui`,
  `cvat/settings/production.py`, `cvat/apps/iam/urls.py`,
  `cvat-ui/src/index.html`, `cvat-ui/src/base.scss` (bổ sung font-family), và
  thêm mới `cvat-ui/src/assets/fonts/fonts.css`. Không sửa `docker-compose.yml`.
- **Thay đổi:**
  - `.gitignore`: bỏ qua runtime secret/cert/backup của H2: `/deploy/.env`,
    `/deploy/certs/`, `/deploy/backups/`.
  - `Dockerfile`: `BASE_IMAGE` pin `ubuntu:24.04@sha256:541f4bc6...` (cùng biến
    build-arg để prod compose truyền lại).
  - `Dockerfile.ui`: thêm build-arg `NODE_IMAGE` và `NGINX_IMAGE`, pin
    `node:26.15.1-slim@sha256:a74d6378...` và
    `nginx/nginx-unprivileged:1.31.11-alpine3.24-slim@sha256:cc3bcf44...`.
  - `cvat/settings/production.py`: bắt buộc secret production (hỗ trợ file qua
    `<NAME>_FILE`), từ chối `ALLOWED_HOSTS=*`, yêu cầu `CSRF_TRUSTED_ORIGINS`
    và `CVAT_BASE_URL` dùng HTTPS, tắt đăng ký mở (`ALLOW_REGISTRATION=False`),
    bật cookie `Secure`/`HttpOnly`/`SameSite=Lax`, HTTPS redirect, HSTS,
    `X-Frame-Options=DENY`, `SECURE_CONTENT_TYPE_NOSNIFF`; thêm
    `InternalServiceTLSMiddleware` cho các call nội bộ OPA/Traefik;
    giữ miễn trừ kiểm tra cho `cvat.settings.testing_rest` và
    `cvat.settings.email_settings`.
  - `cvat/apps/iam/urls.py`: chỉ mount route `register` khi
    `settings.ALLOW_REGISTRATION` true; production trả 404.
  - `cvat-ui/src/index.html`: bỏ Google Fonts, thêm
    `/assets/fonts/fonts.css`, favicon/apple-touch-icon, title/meta BRYCEN.
  - `cvat-ui/src/assets/fonts/fonts.css` (mới): `@font-face` Inter trỏ tới
    `/assets/fonts/InterVariable.woff2`; đặt ngoài SCSS vì SCSS lồng nhau resolve
    URL tương đối theo thư mục component và làm build fail. File tĩnh này được
    CopyPlugin sao chép sẵn nên không bị css-loader xử lý lại.
  - `cvat-ui/src/base.scss`: font-family Inter cho `html, body` (các biến màu
    brand đã ghi ở mục H1).
- **Lý do/bước:** H2 trong `docs/ROADMAP.md` — cấu hình production, HTTPS,
  secret bắt buộc, tắt đăng ký, giới hạn tài nguyên, backup/restore, build ảnh
  riêng và kiểm tra phụ thuộc. Không sửa base compose; toàn bộ override nằm ở
  `deploy/docker-compose.prod.yml`, script và rule Traefik dưới `deploy/`.
- **Kiểm thử:** `tests/deploy/test_h2_config.py` (10 test tĩnh); runtime kiểm
  tra trên VM bằng ảnh `brycen/*` và backup/restore thật. Tài liệu:
  `deploy/README.md`, `docs/SECURITY_AUDIT.md`.
- **Cập nhật dependency/audit:** 2026-12-30 nâng `fonttools 4.60.2`, `idna 3.15`,
  `sqlparse 0.6.1`, `pyarrow 26.0.1`; thêm lock resolution Yarn để vá nhóm advisory
  tương thích, build lại `brycen/cvat-server:2.87.0` và `brycen/cvat-ui:2.87.0`.
  Grafana nâng `13.4.0` → `13.4.1` cùng digest. Re-audit: pip còn `pillow` không có
  bản vá; Yarn còn 13 advisory / 3 gói; Trivy server 138 finding và UI 19 finding.
- **Sửa runtime UI branding:** phát hiện bundle crash do export undeclared
  `DATASET_MANIFEST_GUIDE_URL` và `GITHUB_URL` trong `cvat-ui/src/config.tsx:129-140`;
  đặt 2 URL ngoài là `null` và guard `GITHUB_URL` khi mở cửa sổ trong
  `cvat-ui/src/components/cvat-app.tsx:509-513`. Build UI/type-check pass; Playwright xác nhận
  `/auth/login` mount, login admin redirect `/tasks`, không còn page error.

## H2 — Quyền Analytics/Grafana — 2026-12-30

- **File base của CVAT được sửa:** `cvat/apps/log_viewer/rules/analytics.rego`,
  `cvat/apps/log_viewer/rules/tests/configs/analytics.csv` (không đổi file khác; compose và
  rule Traefik dưới `deploy/` là file của ta).
- **Thay đổi:**
  - `analytics.rego`: thêm nhánh `allow if input.auth.user.privilege == "admin"` cạnh nhánh
    `has_analytics_access` có sẵn; cổng OPA giờ đúng literal "superuser HOẶC có tick".
  - `analytics.csv`: thêm dòng `Privilege=admin, HasAnalyticsAccess=N/A` để bộ sinh test
    (`cvat/apps/iam/rules/tests/generate_tests.py`) khớp rego; đã chạy sinh lại test.
- **Lý do/bước:** yêu cầu phân quyền Analytics; trước đây superuser chỉ vào được nhờ signal tự
  gán flag (`cvat/apps/engine/signals.py:66-81`) — lệch flag (vd import fixture `raw=True`) sẽ
  bị chặn oan. Chi tiết đánh giá an ninh ở `docs/NOTES.md`.
- **Kiểm thử:** OPA test PASS 48/48 trên VM; E2E curl + Playwright (superuser 200, có tick 200,
  không tick 403, dashboard tải thẳng không login Grafana).

## H3 — Tool3D container và security gate — 2026-12-30

- **File thuộc CVAT base được sửa:** `.gitignore` — thêm `deploy/tool3d-secrets/` vào nhóm runtime secrets bị ignore (`.gitignore:53-57`). Không sửa bất kỳ file nào trong `cvat/` hoặc CVAT source; thay đổi base duy nhất trong H3 là `.gitignore`.
- **Tool3D/deploy/test files được tạo:** `services/tool3d/app/auth.py`, `services/tool3d/tests/test_security.py`, `services/tool3d/tests/test_auth_client.cjs`, `services/tool3d/Dockerfile`, `services/tool3d/.dockerignore`, `deploy/init-tool3d-secrets.sh`, `tests/deploy/test_h3_config.py`.
- **Tool3D/deploy/test files được sửa:** `services/tool3d/app/server.py`, `services/tool3d/app/status_manager_server.py`, `services/tool3d/app/portable_start.py`, `services/tool3d/static/app.js`, `services/tool3d/static/app-lifetime.js`, `services/tool3d/static/index.html`, `deploy/docker-compose.prod.yml`, `deploy/.env.example`, `tests/deploy/test_h2_config.py`.
- **Thay đổi bảo mật đã triển khai:** signed session JWT hết hạn sau 8 giờ; credentials và signing key đọc từ file secret; signing key tối thiểu 32 byte; cookie session `Secure`/`HttpOnly`/`SameSite=Lax`; mutation yêu cầu session, CSRF cookie/header khớp và `Origin` khớp chính xác origin cấu hình (`services/tool3d/app/auth.py:17-23,57-64,79-91,123-143,192-223`). Login và `/health` là các đường public cần thiết; shell/static bootstrap được allowlist, còn handler API/asset đi qua auth decorator (`services/tool3d/app/server.py:135-137,1360-1363,1365-1378,1499-1504`; `services/tool3d/app/auth.py:192-223`). Status Manager áp dụng cùng auth guard cho GET/POST, với HTML/CSS/JS public nhưng data API được bảo vệ (`services/tool3d/app/status_manager_server.py:29-32,63-85,91-107`). Test `/health` xác nhận response không có wildcard CORS header (`services/tool3d/tests/test_security.py:161-165`). POST từ chối Content-Length không parse được, âm hoặc vượt giới hạn; đóng connection trước khi trả lỗi 400 (`services/tool3d/app/server.py:1518-1535,1998-2001`).
- **Thay đổi đường dẫn file:** `/api/browse` và hai nút duyệt server đã bị gỡ; người dùng vẫn nhập path thủ công qua ô Input/Output (`services/tool3d/static/index.html:126`; test xác nhận nút browse không còn và browse/direct uploads trả 404: `services/tool3d/tests/test_security.py:174-178,323-339`).
- **Container:** service `tool3d` dùng image `brycen/tool3d:20261230`, volume named `tool3d_data`, secrets file-backed, network `cvat`, không publish port, healthcheck `/health`, log rotation và resource limits (`deploy/docker-compose.prod.yml:273-307,382-391`). Image pin Python 3.12 base digest, chạy UID/GID 10001, đặt `/data` làm workspace và khai báo healthcheck (`services/tool3d/Dockerfile:1-27`).
- **Secret provisioning:** `deploy/init-tool3d-secrets.sh` từ chối secret directory đã tồn tại, nhập password không echo, không sửa `deploy/.env`, tạo signing secret ngẫu nhiên và không in giá trị secret (`deploy/init-tool3d-secrets.sh:4-32`).
- **Phạm vi Track A:** H3 chỉ thay authentication/data access và bỏ chọn thư mục trên server; không đổi annotation geometry/algorithms, định dạng file, hệ tọa độ hoặc shortcuts (phạm vi cho phép được ghi trong `docs/superpowers/plans/2026-12-30-h3-tool3d.md:13-19`; các thay đổi code nằm trong danh sách trên). Shared local credentials **không** phải H4 job/user token hoặc authorization theo user/job.
- **Kiểm thử và trạng thái (cập nhật cuối):** Python Tool3D 99/99, Node 56/56, deploy H2+H3 15/15; security HTTP suite 18/18; `bash -n`, `py_compile`, Compose config với env giả ngoài repo, clean Docker build sau code fix và local container smoke đều pass. Raw-socket TDD cho negative Content-Length từng RED (timeout/không response) trước fix, GREEN sau fix; test hiện xác nhận 400 (`services/tool3d/tests/test_security.py:226-243`). Login modal + Escape browser check đã chạy; VM smoke 2026-12-31 đã chạy trên project Compose cô lập (security smoke trong container 36/36, persistence qua restart, login gate qua SSH tunnel; stack live không đổi) — chi tiết `docs/NOTES.md`. Full F1–F30 chưa chạy; F25–F26 BLOCKED do thiếu endpoint test task cô lập. Đã chốt H3 (2026-12-31); các thay đổi H3 đã được commit theo nhóm logic (code/deploy/tests, rồi docs); không push.
