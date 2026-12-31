# Progress

- Đã lập baseline tài liệu Tool 3D theo code ở `tool3d-v2` / commit `426a00b83`: Features, Routes, UI, Dependencies và Security Notes.
- F-ID được reset theo baseline hiện tại vì tài liệu cũ không có trong repo/lịch sử.
- Đã chạy hai lượt suite Tool3D: Python 81/81 và Node 55/55 đạt ở cả hai lượt; 0 hỏng. Python test dùng workspace/temp giả riêng; không sửa mã Tool3D/test.
- Rà soát độc lập đã làm rõ giới hạn body: 2 MiB áp dụng cho route server chính, Status Manager có giới hạn riêng.
- Đã thêm `docs/BASELINE.md`, `docs/NOTES.md`, `docs/MANUAL_TESTS.md`; checklist F1–F30 chưa chạy thủ công.
- H0 hoàn tất tài liệu `docs/CVAT_MAP.md` và `docs/SMOKE.md`; xác minh citation/coverage bằng kiểm tra tài liệu inline. Chưa chạy Compose hoặc smoke thủ công; không sửa code.
- H1 hoàn tất branding: đổi thương hiệu CVAT sang BRYCEN ANNOTATION xong toàn bộ. Branding check (`utils/branding_check.py`) chuyển thành GREEN (0 issue). Đã sửa nhiều file: `cvat/settings/base.py`, `cvat/schema.yml`, `cvat/ui/src/*`, `cvat-core/src/server-proxy.ts`, template email (`invitation_message.html`, `email_confirmation_message.html`), `THIRD_PARTY_NOTICES.md`, `utils/branding_check.py`. Màu brand: primary #458018, highlight #7BBE35, error #D32F23, text #1A1A1A, bg #FFFFFF, bg phụ #F4F7F0, border #D9DFD2. Font Inter Variable tải vào; `ConfigProvider` antd wrap root. Logo/text header thay thế tất cả img/logo ngoài. Email template sạch Google fonts/fonts. Nút GitHub header xóa; Guide → `/api/swagger/`. Policy GitHub star → Disabled; News source URL → "". MIT license attribution giữ lại "based on CVAT (MIT)" nơi cần thiết.
- H1 audit mở rộng (toàn repo + Django admin + Swagger): sửa thêm 6 file gốc (`engine/task.py`, `engine/serializers.py`, `engine/views.py`, `cvat-ui/plugins/cache/settings-component.tsx`, `cvat/schema.yml` 9 chỗ, mở rộng `branding_check.py`). Các chuỗi "CVAT" còn lại đều là internal/format-data/copyright/dev-docs — không hiển thị trên trang; chi tiết trong `docs/NOTES.md` và `docs/CHANGES_TO_BASE.md`. Branding check mở rộng vẫn GREEN.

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

## H3 — Tool3D container và security gate (2026-12-30)

- Đã triển khai H3 theo plan: Tool3D chạy service/container riêng với signed session JWT 8 giờ, local shared credentials, CSRF và exact Origin; không phải H4 job/user token hoặc authorization theo user/job (`services/tool3d/app/auth.py:17-23,57-64,192-223`; plan `docs/superpowers/plans/2026-12-30-h3-tool3d.md:5-7`). API/assets/Status Manager data cần session; login shell/static resources và GET `/health` public (`services/tool3d/app/server.py:135-137,1360-1378,1499-1504`; `services/tool3d/app/status_manager_server.py:29-32,63-85`). Gỡ `/api/browse` và hai nút “Chọn…”; nhập path thủ công vẫn giữ (`services/tool3d/tests/test_security.py:174-178,374-393`; `services/tool3d/static/index.html:126`). Geometry/algorithms/formats/coordinates/shortcuts không đổi theo phạm vi plan (`docs/superpowers/plans/2026-12-30-h3-tool3d.md:13-19).
- Deployment hiện có service `tool3d`, image `brycen/tool3d:20261230`, non-root UID/GID 10001, named volume `tool3d_data`, file-backed secrets, private `cvat` network, không publish port, healthcheck, log rotation và resource limits (`deploy/docker-compose.prod.yml:273-307,382-391`; `services/tool3d/Dockerfile:1-27`). Secret initializer không sửa `deploy/.env`, từ chối overwrite thư mục secrets và không in giá trị (`deploy/init-tool3d-secrets.sh:4-32`).
- Harness issue đã được sửa ở test: `server.WORK` được khởi tạo từ env lúc import (`services/tool3d/app/server.py:56-63`), nên test setup ép global workspace sang fake temp path khi suite discovery đã import module trước; assertion mới xác nhận workspace handler trỏ về fake test workspace (`services/tool3d/tests/test_security.py:63-70,143-145`). Sau đó reviewer phát hiện negative Content-Length có thể làm `self.rfile.read(-1)` chờ dữ liệu; raw-socket TDD trước fix là RED (timeout/không response), sau khi validate length và đóng connection trước lỗi là GREEN (`services/tool3d/app/server.py:1518-1535,1998-2001`; test `services/tool3d/tests/test_security.py:226-243`). Kết quả lần chạy mới: Tool3D Python 99/99; Node 56/56; deploy H2+H3 15/15; security HTTP suite 18/18; `bash -n`, `py_compile`, Compose config bằng env giả temp, clean Docker build sau fix và local container smoke đều pass.
- Browser smoke duy nhất: login modal hiển thị trước bootstrap API và Escape không đóng dialog (`services/tool3d/static/app.js:175-200,1832`); không chạy browser E2E khác.
### H3 — VM smoke hoàn tất (2026-12-31)

- Đã chạy smoke trên VM `brycen-annotation` (192.168.249.75, Ubuntu 22.04, Docker server 29.10.2) bằng SSH itadmin + sudo; mật khẩu qua stdin, không bao giờ in ra output/log; script tạm ở `/tmp` đã tự xoá. Tái sử dụng project Compose cô lập `h3smoke-20261231` tại `/home/itadmin/h3-smoke-20261231` (compose files `docker-compose.yml` + `deploy/docker-compose.prod.yml`, network `h3smoke-20261231_cvat`, volume fresh `h3smoke-20261231_tool3d_data`, container `h3smoke-20261231-tool3d-1`, không publish port — service `tool3d` không có `ports` trong overlay, `deploy/docker-compose.prod.yml:273-307`). Stack live `cvat` (18 container, uptime 16–23h) và network `cvat_cvat` không đổi trước/sau, tách biệt hoàn toàn.
- Source trên VM khớp md5 105/105 file với working tree local (ngoại trừ `workspace/`); image `brycen/tool3d:20261230` build 2026-12-31T01:02Z chứa guard `if n < 0` (`services/tool3d/app/server.py:1529` trên VM, đã xác minh cùng dòng ở local). Container chạy uid/gid 10001, healthy, healthcheck exit 0.
- HTTP security smoke chạy BÊN TRONG container (mirror `services/tool3d/tests/test_security.py:143-395`): 36/36 PASS — health public không wildcard CORS; login gate, không còn browse buttons; /app.js và /auth-config.js public không lộ secret; /api/ontology và /asset/* 401 khi chưa login; sai mật khẩu 401; cross-origin 403; origin thừa slash 403; login đúng 200 với cookie `Secure`/`HttpOnly`/`SameSite=Lax` (`services/tool3d/app/auth.py:138-141`); mutation session+CSRF 200, thiếu CSRF 403, sai Origin 403; session expired/tampered/malformed 401 cho cả đọc và ghi; /api/browse và các biến thể /uploads (kể cả %2e%2e, %5c, double-encode) 404 (fallback 404 tại `services/tool3d/app/server.py:1504`); raw socket Content-Length âm trả 400 ngay, không treo (`services/tool3d/app/server.py:1518-1531,1999`); Status Manager cùng ranh giới session (401/200, lifetime 403/200).
- Persistence: profile test được ghi vào volume (`/data/operator_accounts.json`; code ghi/đọc tại `services/tool3d/app/server.py:351-378`); restart container (RestartCount 0, healthy lại); file và `/api/operator-accounts` (`services/tool3d/app/server.py:1388`) đều trả lại profile sau restart. Volume chỉ chứa dữ liệu giả (activity.log, tool_instance.json, 1 profile test).
- Browser qua SSH direct-tcpip tunnel tới IP container (KHÔNG publish port): login dialog "Đăng nhập BRYCEN BPO 3D" (`services/tool3d/static/index.html:63-71`) hiển thị, Escape 2 lần không đóng gate (open=true cả hai lần); console đúng kỳ vọng 401 `/api/auth/session` và 403 `/api/app-lifetime` — Origin `http://127.0.0.1:18771` không khớp `TOOL3D_ALLOWED_ORIGIN` (`deploy/docker-compose.prod.yml:285`), đặc tính của đường test http-tunnel; cookie `Secure` nên login đầy đủ qua http bị chặn bởi thiết kế.
- **Kết luận:** H3 hoàn tất implementation + local + VM smoke (security container, persistence, login gate). **Chưa phải acceptance end-to-end đầy đủ.**
- **Còn pending:** luồng UI đã đăng nhập F1–F24/F27–F30 với scene giả chưa chạy (cần ingress HTTPS/Traefik của H4 + dữ liệu scene giả); F25–F26 vẫn `BLOCKED — không có endpoint test cô lập/task giả` (`docs/MANUAL_TESTS.md`).
- Đã chốt H3 (2026-12-31); các thay đổi H3 đã được commit theo nhóm logic (code/deploy/tests, rồi docs); không push; working tree giữ nguyên; không có thay đổi mới nào lên file base CVAT. Chi tiết: `docs/NOTES.md` mục "H3 — VM smoke hoàn tất — 2026-12-31".
- **Dữ liệu cần chủ sở hữu xem xét:** một file dữ liệu workspace vẫn modified do suite trước đó thêm profile test. Theo báo cáo, chủ dữ liệu chỉ xem diff; không khôi phục/ghi/xóa. Không truy cập workspace trong lượt cập nhật này; chờ chủ dữ liệu quyết định, không ghi tên profile/content.
- **Gap vận hành:** `deploy/backup.sh` chỉ archive `cvat_data` và `cvat_keys`, còn `deploy/restore.sh` chỉ yêu cầu/khôi phục database cùng hai volume đó; không có backup tooling cho `tool3d_data` (`deploy/backup.sh:24-38`; `deploy/restore.sh:30-35,57-68`).