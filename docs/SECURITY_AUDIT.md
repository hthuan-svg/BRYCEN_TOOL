# Security audit (H2) — 2026-12-30

Phạm vi: ảnh ứng dụng dựng từ source (`brycen/cvat-server:2.87.0`, `brycen/cvat-ui:2.87.0`),
8 ảnh phụ thuộc đã pin theo digest trong `deploy/docker-compose.prod.yml`, thư viện Python
trong `cvat/requirements/production.txt` và workspace JavaScript/Yarn.

**Đã duyệt và áp dụng mức nâng an toàn cho Python/Yarn; đang hoàn tất re-audit.**

## Re-audit sau nâng — 2026-12-30

- Python: re-audit `cvat/requirements/production.txt` còn **1 cảnh báo / 1 gói**,
  `pillow 13.0.0` (CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9), chưa có bản vá.
  `fonttools 4.60.2`, `idna 3.15`, `sqlparse 0.6.1`, `pyarrow 26.0.1` đã được dựng
  thành công trong `brycen/cvat-server:2.87.0` và chạy runtime bình thường.
- Yarn: re-audit còn **13 advisory / 3 gói** (`fabric 5.3.0`,
  `html-minifier-terser 6.1.0`, `svgo 1.3.2`), gồm 5 high và 8 moderate; các nhóm khác đã
  giảm khỏi báo cáo. Fabric và SVGO còn cần quyết định nâng major; SVGO 2.x không tương
  thích trực tiếp với `react-svg-loader` đã kiểm tra build và buộc giữ nguyên SVGO 1.x.
- Trivy app sau rebuild: server còn **138 finding** (0 critical, 8 high, 117 medium,
  13 low), UI còn **19 finding** (0 critical, 9 high, 7 medium, 3 low). Server giảm
  4 finding sau nâng PyArrow; UI không đổi do base Alpine busybox/ssl_client.
- Runtime sau redeploy: `cvat_ui`, `cvat_server`, `cvat_grafana:13.4.1` chạy khỏe;
  `/api/server/about` 200, `/api/auth/rules` 200, đăng ký POST 404, HTTP→HTTPS 301.

## 1. Python — pip-audit

- Nguồn: `cvat/requirements/production.txt`, chạy `pip-audit` trong `python:3.12-slim` ngày 2026-12-30.
- Kết quả: **134 gói được kiểm tra**, `datumaro 0.3.0.1` bị bỏ qua vì không có trên PyPI
  (`Dependency not found on PyPI`). **5 cảnh báo / 4 gói** (`idna` báo trùng một mã).

| Gói | Phiên bản | Mã | Bản vá | Ghi chú |
|---|---|---|---|---|
| `pillow` | 13.0.0 | CVE-2026-137940 | Chưa có | Lỗi `ImageMath` chia/mod `INT32_MIN / -1` từ ảnh TIFF mode `I` |
| `fonttools` | 4.58.4 | CVE-2025-66034 | 4.60.2 | Ghi file tùy ý/RCE qua `fontTools.varLib` với `.designspace` độc hại |
| `idna` | 3.10 | PYSEC-2026-215 / CVE-2026-45409 | 3.15 | DoS khi `idna.encode()` nhận input rất lớn |
| `sqlparse` | 0.6.0 | CVE-2026-112307 | 0.6.1 | Chỉ ảnh hưởng output format `php` của `sqlparse.format` |

Đề xuất: nâng `fonttools`, `idna`, `sqlparse` sau khi duyệt (cập nhật requirements và pin lại
lock/wheel, chạy lại test backend). `pillow` chưa có bản vá: theo dõi advisory, hạn chế xử lý
ảnh không tin cậy nếu có thể; không tự hạ/nâng version khi chưa duyệt.

## 2. JavaScript/Yarn — yarn npm audit

- Nguồn: workspace Yarn 4.9.2 (trong `node:26.15.1-slim`), lệnh
  `corepack yarn npm audit --all --recursive --json` ngày 2026-12-30.
- Kết quả: **130 security advisory trên 37 gói** — **2 critical, 67 high, 54 moderate, 7 low**.
  Audit gồm cả dependency runtime lẫn dev/build (webpack, eslint, babel, tar...).
- Ảnh `brycen/cvat-ui:2.87.0` chỉ chứa static build + nginx, **không có `node_modules` hay
  toolchain Node**; rủi ro của nhóm build/dev chủ yếu nằm ở pipeline build/CI, không phải runtime
  trình duyệt.

Nhóm đáng ưu tiên (có thể ảnh hưởng bundle trình duyệt hoặc tooling chạy khi build):

| Gói | Phiên bản | Mức | Ghi chú |
|---|---|---|---|
| `tar` | 6.2.1, 7.4.3 | 1 critical, 22 high | Ghi/đọc file tùy ý khi giải nén; build tooling |
| `websocket-driver` | 0.7.5 | 1 critical, 7 high | DoS/corruption WebSocket; kiểm tra dependency runtime |
| `axios` | 1.20.0 | 1 high, 1 moderate | Prototype pollution / redirect |
| `fabric` | 5.3.0 | 1 high, 1 moderate | Stored XSS qua SVG export/serialization |
| `lodash` | 4.17.21 | 1 high, 1 moderate | Code injection qua `_.template`; prototype pollution |
| `serialize-javascript` | 6.0.2 | 1 high | RCE/DoS khi serialize dữ liệu không tin cậy |
| `svgo` | 1.3.2 | 2 high | Bỏ sót script/executable link trong SVG |
| `domutils`, `parse5`, `follow-redirects`, `form-data` | nhiều bản | high | XSS/CRLF/credentials qua redirect |

Các gói high khác chủ yếu trong build/dev: `@babel/plugin-transform-modules-systemjs`,
`body-parser`, `brace-expansion`, `glob`, `html-minifier-terser`, `http-cache-semantics`,
`ip-address`, `js-yaml`, `minimatch`, `nanoid`, `nth-check`, `path-to-regexp`, `picomatch`.

Đề xuất: sau khi duyệt, tạo nhánh nâng dependency từng nhóm (ưu tiên gói runtime trình duyệt
và tool build), cập nhật `yarn.lock`, build lại ảnh UI, chạy test/build và audit lại. Không
nâng ép buộc ngoài phạm vi CVAT 2.87.0 khi chưa có xác nhận tương thích.

## 3. Quét ảnh container — Trivy

- Công cụ: `aquasec/trivy:latest` (Trivy 0.77.0), DB tải ngày 2026-12-30, quét từng ảnh local.
- Bảng dưới đây là tổng số finding theo mức (gồm OS package và binary/library inside image):

| Ảnh | Critical | High | Medium | Low | Tổng |
|---|---:|---:|---:|---:|---:|
| `brycen/cvat-server:2.87.0` (app) | 1 | 8 | 120 | 13 | 142 |
| `brycen/cvat-ui:2.87.0` (app) | 0 | 9 | 7 | 3 | 19 |
| `postgres:15.20-alpine` | 1 | 32 | 38 | 7 | 79 |
| `redis:7.2.17-alpine` | 0 | 13 | 17 | 13 | 43 |
| `apache/kvrocks:2.17.0` | 3 | 85 | 187 | 666 | 977 |
| `traefik:v3.8` | 0 | 3 | 25 | 3 | 31 |
| `openpolicyagent/opa:1.23.3` | 0 | 0 | 13 | 0 | 13 |
| `clickhouse/clickhouse-server:23.11.5.29-alpine` | 2 | 44 | 77 | 23 | 146 |
| `timberio/vector:0.64.0-alpine` | 0 | 3 | 6 | 3 | 12 |
| `grafana/grafana:13.4.0` | 0 | 111 | 159 | 13 | 284 |

(Các ảnh phụ thuộc có thêm một số mục `UNKNOWN`/low không nêu riêng; tổng trên là toàn bộ
finding Trivy báo cáo.)

Điểm đáng chú ý ở ảnh ứng dụng:

- `brycen/cvat-server`: critical `pyarrow 24.0.0` (CVE-2026-111497, bản vá 26.0.1);
  high `login`/`passwd` shadow-utils trong Ubuntu 24.04 (CVE-2026-150246);
  high trong Go stdlib/`golang.org/x/net` của binary `smokescreen`.
- `brycen/cvat-ui`: 9 high đều là `busybox`/`ssl_client` của Alpine base (busybox CVE-2026-140044,
  CVE-2026-38754, CVE-2026-124747); không có lỗi trong mã nguồn UI đã build.
- Ảnh phụ thuộc: phần lớn high/critical nằm trong base OS (Alpine/Debian) và Go binary đóng gói
  sẵn (`gosu`, `clickhouse-diagnostics`, plugin datasource của Grafana). Chúng không publish port
  ra ngoài (chỉ Traefik publish 80/443); Grafana còn sau forward-auth của CVAT.

Đề xuất:

1. Rebuild app images với base digest mới hơn và nâng các thư viện Python/JS đã nêu, sau khi duyệt.
2. Refresh digest cho các ảnh phụ thuộc (đặc biệt ClickHouse, KVrocks, Grafana, Postgres) khi có
   bản vá tương thích CVAT 2.87.0; giữ nguyên tag + digest pin trong compose.
3. Tiếp tục chỉ publish port qua Traefik; không mở port nội bộ. Không nới lỏng auth/OPA để test.
4. Chạy lại pip-audit, yarn audit và Trivy định kỳ; lưu kết quả theo ngày.

## 4. Việc đã kiểm tra runtime (không phải finding dependency)

- HTTPS Traefik self-signed cho `192.168.249.75`, HTTP 80 → HTTPS 301; chỉ Traefik publish 80/443.
- `/api/auth/register` trả 404; `ALLOW_REGISTRATION=False`; UI không hiện lối đăng ký.
- Cookie `sessionid`/`sessionfresh` có `HttpOnly; Secure; SameSite=Lax`; CSRF được kiểm tra
  (logout không có token trả 403, có token + Origin trả 200).
- Password PostgreSQL bắt buộc qua TCP (`scram-sha-256`): sai/rỗng bị từ chối; Redis/Kvrocks
  `NOAUTH` nếu không có mật khẩu; ClickHouse từ chối mật khẩu sai; Grafana từ chối `admin/admin`.
- Backup/restore đã diễn tập thật: tạo backup, ghi marker sau backup, restore `--yes`, xác nhận
  DB và volume trở về trạng thái backup; checksum hợp lệ; stack khởi động lại khỏe.
