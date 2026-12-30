# CVAT base map — H0

> Bản đồ này mô tả source hiện có trong checkout, không xác nhận stack đang chạy trên VM. Version trong source là `2.87.0` (`cvat/__init__.py:7-9`). Những điều suy ra từ tên image, command hoặc mount được đánh dấu **suy luận**; nơi chưa đọc sâu được nêu rõ.

## 1. Docker Compose, service, cổng, phụ thuộc, dữ liệu và image

### Service

| Service | Vai trò (fact/suy luận) | Image / build | Cổng được khai báo | Phụ thuộc và dữ liệu được mount |
|---|---|---|---|---|
| `cvat_db` | **Suy luận:** PostgreSQL chính; Compose dùng DB `cvat`. | `postgres:15-alpine` (`docker-compose.yml:47-54`) | Base không publish; overlay dev bind `127.0.0.1:5432:5432` (`docker-compose.dev.yml:9-11`). | Không có `depends_on`; `cvat_db:/var/lib/postgresql/data` (`docker-compose.yml:55-58`). |
| `cvat_redis_inmem` | **Suy luận:** Redis cho backend; bật snapshot và AOF. | `redis:7.2.17-alpine` (`docker-compose.yml:60-68`) | Base không publish; dev bind `127.0.0.1:6379:6379` (`docker-compose.dev.yml:111-113`). | Không có `depends_on`; `cvat_inmem_db:/data` (`docker-compose.yml:69-72`). |
| `cvat_redis_ondisk` | **Suy luận:** kho Redis-compatible trên đĩa cho backend. | `apache/kvrocks:2.17.0` (`docker-compose.yml:74-90`) | Base không publish; dev bind `127.0.0.1:6666:6666` (`docker-compose.dev.yml:115-117`). | Không có `depends_on`; `cvat_cache_db:/var/lib/kvrocks` (`docker-compose.yml:84-86`). |
| `cvat_server` | **Fact:** chạy `init run server nginx`; phục vụ API/admin/static qua Traefik. | `cvat/server:${CVAT_VERSION:-v2.87.0}` (`docker-compose.yml:92-110`) | Container target `8080`; đi qua Traefik, không có host publish riêng (`docker-compose.yml:111-118`). | Phụ thuộc Redis in-memory, Kvrocks, DB, ClickHouse và OPA; mount `cvat_data`, `cvat_keys`, `cvat_logs` (`docker-compose.yml:23-31`, `96-100`, `119-127`). |
| `cvat_worker_utils` | **Fact:** worker `notifications cleaning`. | Dùng image server (`docker-compose.yml:128-137`) | Không khai báo port service/debug trong các overlay đã khảo sát. | Backend dependency anchor; mount `cvat_data`, `cvat_keys`, `cvat_logs` (`docker-compose.yml:128-143`). |
| `cvat_worker_import` | **Fact:** worker `import --with-scheduler`. | Dùng image server (`docker-compose.yml:145-153`) | Không có port trong base; dev debug bind `127.0.0.1:9093:9093` (`docker-compose.dev.yml:45-55`). | Backend dependency anchor; mount chung (`docker-compose.yml:145-159`). |
| `cvat_worker_export` | **Fact:** worker `export --with-scheduler`. | Dùng image server (`docker-compose.yml:161-169`) | Không có port trong base; dev debug bind `127.0.0.1:9092:9092` (`docker-compose.dev.yml:33-43`). | Backend dependency anchor; mount chung (`docker-compose.yml:161-175`). |
| `cvat_worker_annotation` | **Fact:** worker `annotation`. | Dùng image server (`docker-compose.yml:177-185`) | Không có port trong base; dev debug bind `127.0.0.1:9091:9091` (`docker-compose.dev.yml:81-91`). | Backend dependency anchor; mount chung (`docker-compose.yml:177-191`). |
| `cvat_worker_webhooks` | **Fact:** worker `webhooks --with-scheduler`. | Dùng image server (`docker-compose.yml:193-201`) | Không khai báo port service/debug trong các overlay đã khảo sát. | Backend dependency anchor; mount chung (`docker-compose.yml:193-207`). |
| `cvat_worker_quality_reports` | **Fact:** worker `quality_reports`. | Dùng image server (`docker-compose.yml:209-217`) | Không có port trong base; dev debug bind `127.0.0.1:9094:9094` (`docker-compose.dev.yml:57-67`). | Backend dependency anchor; mount chung (`docker-compose.yml:209-223`). |
| `cvat_worker_chunks` | **Fact:** worker `chunks`. | Dùng image server (`docker-compose.yml:225-233`) | Không khai báo port service/debug trong các overlay đã khảo sát. | Backend dependency anchor; mount chung (`docker-compose.yml:225-239`). |
| `cvat_worker_consensus` | **Fact:** worker `consensus`. | Dùng image server (`docker-compose.yml:241-249`) | Không có port trong base; dev debug bind `127.0.0.1:9096:9096` (`docker-compose.dev.yml:69-79`). | Backend dependency anchor; mount chung (`docker-compose.yml:241-255`). |
| `cvat_ui` | **Fact:** web UI; Traefik chuyển request host tới container port 8000. | `cvat/ui:${CVAT_VERSION:-v2.87.0}` (`docker-compose.yml:257-267`) | Container target `8000`; không có host publish riêng (`docker-compose.yml:263-267`). | `depends_on: cvat_server` (`docker-compose.yml:261-262`); không khai báo volume dữ liệu. |
| `traefik` | **Suy luận:** reverse proxy/ingress; labels của UI/server khai báo router đích. | `traefik:v3.8` (`docker-compose.yml:271-274`) | Host publish `8080:8080`, `8090:8090`; dashboard config đang comment (`docker-compose.yml:275-309`). | Mount Docker socket read-only và rule file; network `cvat` (`docker-compose.yml:310-314`). |
| `cvat_opa` | **Fact:** OPA chạy server ở `:8181`, lấy bundle rules từ API CVAT. | `openpolicyagent/opa:1.23.3` (`docker-compose.yml:321-339`) | Internal `8181`; dev bind loopback `127.0.0.1:8181:8181` (`docker-compose.yml:329-338`, `docker-compose.dev.yml:107-109`). | Không có `depends_on`/volume dữ liệu; bundle URL cấu hình trong command. |
| `cvat_clickhouse` | **Suy luận:** ClickHouse cho analytics/events; DB tên `cvat`. | `clickhouse/clickhouse-server:23.11-alpine` (`docker-compose.yml:33-38`, `340-349`) | `8123`; dev bind `127.0.0.1:8123:8123` (`docker-compose.yml:33-38`, `docker-compose.dev.yml:103-105`). | Không có `depends_on`; dữ liệu `cvat_events_db:/var/lib/clickhouse/` (`docker-compose.yml:350-352`). |
| `cvat_vector` | **Suy luận:** thu thập/chuyển tiếp log hoặc analytics theo cấu hình được mount. | `timberio/vector:0.64.0-alpine` (`docker-compose.yml:353-366`) | Log server cấu hình destination port `8282`; dev bind `127.0.0.1:8282:8282` (`docker-compose.yml:18-20`, `docker-compose.dev.yml:119-121`). | Phụ thuộc ClickHouse; mount `vector.yaml` read-only và `tmpfs` (`docker-compose.yml:358-374`). Nội dung pipeline Vector chưa được rà sâu. |
| `cvat_grafana` | **Suy luận:** dashboard analytics/log viewer; datasource ClickHouse được provision trong entrypoint. | `grafana/grafana:13.4.0` (`docker-compose.yml:375-388`) | Không publish; server log-viewer config trỏ Grafana port `3000` (`docker-compose.yml:278-282`). | Không có `depends_on`; mount dashboards read-only (`docker-compose.yml:389-390`); không thấy named volume Grafana trong file này. |
| `cvat_ci` *(CI overlay)* | **Fact:** service CI phụ thuộc `cvat_server`. | Build `Dockerfile.ci`, image/tag `cvat_ci`; Dockerfile kế thừa `cvat/server:local` (`docker-compose.ci.yml:7-22`, `Dockerfile.ci:1-23`) | Không khai báo service ports; `network_mode: host` (`docker-compose.ci.yml:7-15`). | Phụ thuộc server; không phải service của Compose mặc định (`docker-compose.ci.yml:7-15`). |
| `nuclio` *(serverless overlay)* | **Fact:** dashboard service Nuclio; overlay đặt `CVAT_SERVERLESS=1` cho server. | `quay.io/nuclio/dashboard:1.16.3-amd64` (`components/serverless/docker-compose.serverless.yml:1-15`, `22-26`) | Không khai báo service port/publish trong phần overlay đã khảo sát. | Không có `depends_on`; mount Docker socket; overlay bổ sung `extra_hosts` cho server/worker (`components/serverless/docker-compose.serverless.yml:8-9`, `25-30`). Không nằm trong Compose base. |

### Cổng và phụ thuộc

- Compose base publish ra host `8080:8080` và `8090:8090` ở Traefik. Dashboard port/labels `8090` đang comment, vì vậy không kết luận dashboard được bật (`docker-compose.yml:271-309`). Router chuyển tới server port `8080` và UI port `8000` (`docker-compose.yml:111-118`, `263-267`).
- Các cổng nội bộ được cấu hình rõ gồm OPA `8181` (`docker-compose.yml:329-338`), ClickHouse `8123` (`docker-compose.yml:33-38`), Vector `8282` cho logging (`docker-compose.yml:18-20`). Cổng Postgres `5432`, Redis `6379`, Kvrocks `6666` và một số cổng debug worker được bind vào loopback trong overlay dev (`docker-compose.dev.yml:8-91`, `103-121`); không publish chúng ở Compose base.
- Backend dependency anchor gồm Redis in-memory, Kvrocks, DB và ClickHouse với condition `service_started`; server thêm OPA. Đây là điều kiện trạng thái service, không phải khai báo health-readiness (`docker-compose.yml:23-31`, `96-100`). Các worker dùng anchor này; UI phụ thuộc server, Vector phụ thuộc ClickHouse (`docker-compose.yml:128-132`, `261-262`, `358-360`).
- Overlay HTTPS dùng entrypoint HTTP/HTTPS và volume Let’s Encrypt (`docker-compose.https.yml:16-32`). Overlay external DB điều chỉnh cấu hình DB (`docker-compose.external_db.yml:17-30`). Compose files đã khảo sát không có `include`, `extends` hoặc `profiles` (`docker-compose.dev.yml:8-13`, `docker-compose.https.yml:5-16`, `docker-compose.external_db.yml:17-30`, `docker-compose.ci.yml:7-15`).

### Thể tích dữ liệu và build

- Named volumes base: `cvat_db`, `cvat_data`, `cvat_keys`, `cvat_logs`, `cvat_inmem_db`, `cvat_events_db`, `cvat_cache_db` (`docker-compose.yml:430-437`). DB/Redis/Kvrocks/ClickHouse ánh xạ volume lần lượt như trong bảng (`docker-compose.yml:55-56`, `69-70`, `84-86`, `350-352`). Server và workers chia sẻ data, keys, logs (`docker-compose.yml:119-123`, `138-141`, `250-253`). Compose khai báo vị trí lưu nhưng không khai báo quota/kích thước tối đa; dung lượng cần được cấp/giám sát ở tầng host/storage.
- Compose base chỉ tham chiếu image server/UI; overlay dev bổ sung build server từ root Dockerfile và UI từ `Dockerfile.ui` (`docker-compose.yml:92-95`, `257-260`; `docker-compose.dev.yml:13-22`, `93-102`). `Dockerfile` có stage build FFmpeg/OpenH264 và expose 8080 (`Dockerfile:3-5`, `30-57`, `95-96`, `218-219`); `Dockerfile.ui` build Node rồi đóng gói với nginx unprivileged (`Dockerfile.ui:1-2`, `35-40`). Các image hạ tầng ở bảng được tham chiếu bằng `image`, không có `build` trong Compose base (`docker-compose.yml:47-50`, `271-273`, `321-323`, `340-342`, `353-356`, `375-378`).

## 2. Django apps, model chính và OPA

`INSTALLED_APPS` liệt kê 14 app nội bộ cố định; `log_viewer` được thêm khi `CVAT_ANALYTICS` bật (`cvat/settings/base.py:137-150`, `239-242`). Bảng dưới nêu vai trò và model ORM chính được thấy; dấu “—” nghĩa là không thấy model ORM chính trong file app đã dẫn, không khẳng định app không dùng dữ liệu ở nơi khác.

| App | Vai trò | Model chính / ghi chú |
|---|---|---|
| `iam` | User, xác thực và IAM (`cvat/apps/iam/urls.py:24-39`) | `User` (`cvat/apps/iam/models.py:20-24`). |
| `engine` | Project/Task/Job, labels, cloud storage, issues/comments và data (`cvat/apps/engine/urls.py:14-25`) | `CloudStorage`, `Project`, `Task`, `Job`, `Label`, `Issue`, `Comment` (`cvat/apps/engine/models.py:293-334`, `817-818`, `932-971`, `1330-1335`, `1463-1467`, `1753-1758`, `1782-1787`). |
| `dataset_manager` | Import/export và xử lý data/annotation (`cvat/apps/dataset_manager/apps.py:8-9`; `cvat/apps/dataset_manager/formats/registry.py:69-114`) | Không thấy model ORM chính trong phần khảo sát. |
| `organizations` | Tổ chức, membership, role, invitation (`cvat/apps/organizations/urls.py:10-12`) | `Organization`, `Membership`, `Invitation` (`cvat/apps/organizations/models.py:20-28`, `37-61`, `65-70`). |
| `access_tokens` | Personal API token (`cvat/apps/access_tokens/README.md:1-3`) | `AccessToken` (`cvat/apps/access_tokens/models.py:44-50`). |
| `consensus` | Consensus settings và merge (`cvat/apps/consensus/urls.py:10-16`) | `ConsensusSettings` (`cvat/apps/consensus/models.py:13-16`). |
| `dataset_repo` | App giữ migration tương thích; Git integration cũ đã bị bỏ theo README (`cvat/apps/dataset_repo/README.md:5-10`) | Không thấy model đang dùng trong phần khảo sát. |
| `events` | API event (`cvat/apps/events/urls.py:9-10`; mount `/api/` ở `cvat/urls.py:35-36`) | Không thấy model ORM chính trong phần khảo sát. |
| `growth` | Release/news state của từng user (`cvat/apps/growth/urls.py:10-11`) | `UserGrowthData` (`cvat/apps/growth/models.py:13-23`). |
| `health` | Health endpoint (`cvat/urls.py:50-51`) | Không thấy model ORM chính. |
| `lambda_manager` | Serverless function/request API (`cvat/apps/lambda_manager/urls.py:16-27`) | `FunctionKind` enum; không thấy model ORM chính (`cvat/apps/lambda_manager/models.py:9-13`). |
| `log_viewer` *(conditional)* | Analytics/log-viewer endpoints; chỉ cài khi `CVAT_ANALYTICS` bật (`cvat/settings/base.py:239-242`; `cvat/apps/log_viewer/urls.py:10`) | Không thấy model ORM chính. |
| `quality_control` | Quality reports, conflicts, settings, requirements (`cvat/apps/quality_control/urls.py:10-20`) | Các model liên quan reports/settings/requirements/conflicts (`cvat/apps/quality_control/models.py:167-168`, `298-299`, `460-461`, `522-523`). |
| `redis_handler` | Request/job handling qua Redis (`cvat/apps/redis_handler/urls.py:11-14`; `cvat/apps/redis_handler/apps.py:89-92`) | Không thấy model ORM chính. |
| `webhooks` | Webhook endpoints và deliveries (`cvat/apps/webhooks/urls.py:10`) | `Webhook`, `WebhookDelivery` (`cvat/apps/webhooks/models.py:60-84`, `115-129`). |

- REST API mặc định cần authenticated user và `PolicyEnforcer`; IAM dùng `CVAT_OPA_URL`, mặc định `http://opa:8181` (`cvat/settings/base.py:186-195`, `293-294`). OPA bundle lấy từ `/api/auth/rules`; Compose cấu hình service/polling (`cvat/apps/iam/urls.py:32-33`, `docker-compose.yml:329-338`).
- Rego nằm dưới `cvat/apps/<app>/rules/*.rego`. Các nhóm hiện có: `access_tokens` (access_tokens và plugin rules), `consensus`, `engine`, `events`, `growth`, `iam`, `lambda_manager`, `log_viewer`, `organizations`, `quality_control`, `redis_handler`, `webhooks` (`cvat/apps/access_tokens/rules/access_tokens.rego:1`, `cvat/apps/consensus/rules/consensus_settings.rego:1`, `cvat/apps/engine/rules/tasks.rego:1`, `cvat/apps/events/rules/events.rego:1`, `cvat/apps/growth/rules/growth.rego:1`, `cvat/apps/iam/rules/utils.rego:1`, `cvat/apps/lambda_manager/rules/lambda.rego:1`, `cvat/apps/log_viewer/rules/analytics.rego:1`, `cvat/apps/organizations/rules/organizations.rego:1`, `cvat/apps/quality_control/rules/quality_reports.rego:1`, `cvat/apps/redis_handler/rules/requests.rego:1`, `cvat/apps/webhooks/rules/webhooks.rego:1`).

## 3. UI packages và build

Các workspace root là `cvat-data`, `cvat-core`, `cvat-canvas`, `cvat-canvas3d`, `cvat-ui` (`package.json:10-16`).

| Package | Vai trò hiện tại | Build |
|---|---|---|
| `cvat-ui` | SPA giao diện web; liên kết với các package core/canvas (`cvat-ui/package.json:4-8`, `41-43`). | `yarn workspace cvat-ui run build` → webpack (`package.json:110`, `cvat-ui/package.json:6-8`). |
| `cvat-core` | API/client integration layer (`cvat-core/package.json:5-9`). | `yarn workspace cvat-core run build` → webpack (`package.json:113`, `cvat-core/package.json:7-9`). |
| `cvat-canvas` | Canvas 2D (`cvat-canvas/package.json:5-8`). | `yarn workspace cvat-canvas run build` → tsc + webpack (`package.json:111`, `cvat-canvas/package.json:7-9`). |
| `cvat-canvas3d` | Canvas 3D gốc; dùng `cvat-core` và `three` (`cvat-canvas3d/package.json:5-8`, `18-23`). | `yarn workspace cvat-canvas3d run build` → tsc + webpack (`package.json:112`, `cvat-canvas3d/package.json:7-9`). |
| `cvat-data` | Workspace data package được khai báo ở root (`package.json:10-15`). | `yarn workspace cvat-data run build` (`package.json:114`). |

Root khai báo Yarn `4.9.2`; root scripts có các build workspace và `type-check` UI (`package.json:110-116`, `139`). Không chạy build trong bước H0.

## 4. Luồng 3D, dữ liệu, job, import/export và kiểm tra task

### Dimension và file đầu vào

- Backend có `DimensionType` `1d`, `2d`, `3d`; `Task` lưu `dimension` và `media_type` riêng (`cvat/apps/engine/models.py:53-63`, `926-929`, `967-971`). `DataSerializer` nhận file/storage/options nhưng không khai báo dimension input (`cvat/apps/engine/serializers.py:2807-2894`).
- Dataset manifest nhận diện point-cloud `.pcd` và `.bin`; PCD header/version và BIN header được kiểm tra (`utils/dataset_manifest/utils.py:98-110`, `835-897`). `ValidateDimension` duyệt thư mục, kiểm tra PCD, chuyển BIN sang PCD và đánh dấu 3D khi có point cloud (`cvat/apps/engine/media_extractors.py:1603-1653`).
- TaskCreator gọi phát hiện media/dimension khi xử lý upload; ghi dimension vào task và chuẩn hóa path `.bin` thành `.pcd` cho dimension 3D (`cvat/apps/engine/task.py:1493-1524`, `2266-2292`). Với mixed paths, ảnh đi kèm point cloud được phân biệt khỏi media 2D độc lập; không suy ra rằng có thể trộn tùy ý (`cvat/apps/engine/media_extractors.py:1655-1683`, `cvat/apps/engine/task.py:738-750`, `utils/dataset_manifest/utils.py:730-755`).
- Cloud data được dò dimension rồi chọn downloader phù hợp (`cvat/apps/engine/task.py:732-795`, `cvat/apps/engine/cloud_provider.py:527-565`). Tạo task là hai giai đoạn: tạo task trước, sau đó `POST /tasks/{id}/data`; `TaskCreator` xử lý media nền (`cvat/apps/engine/views.py:1389-1465`, `1640-1661`). Task trong cùng project phải cùng dimension (`cvat/apps/engine/serializers.py:3461-3475`).

### Route job và canvas 3D hiện tại

- UI route job dùng chung `/tasks/:tid/jobs/:jid`; không có route URL riêng theo dimension (`cvat-ui/src/components/cvat-app.tsx:573-582`). Annotation page tải job; reducer chọn workspace/canvas dựa trên dimension (`cvat-ui/src/containers/annotation-page/annotation-page.tsx:38-40`, `65-69`, `103-117`; `cvat-ui/src/reducers/annotation-reducer.ts:249-271`).
- Trong base hiện tại, job 3D chọn `STANDARD3D`, shape mặc định là cuboid và khởi tạo `Canvas3d` (`cvat-ui/src/reducers/annotation-reducer.ts:257-270`). Frame 3D được core bọc thành `PointCloud`; Canvas3D dùng `PCDLoader` để tạo geometry (`cvat-core/src/frames.ts:742-750`, `cvat-core/src/point-cloud.ts:13-23`, `cvat-canvas3d/src/typescript/canvas3dModel.ts:249-299`, `cvat-canvas3d/src/typescript/canvas3dView.ts:1747-1763`, `1800-1826`).
- Đây là hành vi baseline, không phải đích tích hợp: yêu cầu nền nói bỏ canvas/tool 3D gốc và job 3D mở tool công ty qua token (`docs/PLATFORM_REQUIREMENTS.md:11-12`). H0 không sửa hành vi này.

### Import/export và task validator

- Registry gắn dimension cho mỗi importer/exporter; mặc định format dimension 2D nếu không chỉ rõ (`cvat/apps/dataset_manager/formats/registry.py:32-64`, `69-114`). Import/export 3D hiện có: Datumaro 3D (`cvat/apps/dataset_manager/formats/datumaro.py:56-87`), Sly Point Cloud (`cvat/apps/dataset_manager/formats/pointcloud.py:21-48`), KITTI Raw (`cvat/apps/dataset_manager/formats/velodynepoint.py:24-63`).
- API liệt kê format cùng dimension (`cvat/apps/engine/views.py:309-319`, `cvat/apps/dataset_manager/serializers.py:8-18`). UI lọc importer/exporter theo dimension (`cvat-ui/src/components/import-dataset/import-dataset-modal.tsx:611-629`, `cvat-ui/src/components/export-dataset/export-dataset-modal.tsx:326-343`). Export đi qua `TaskAnnotation`/registry; binding 3D dùng `MediaProvider3D` và `dm.PointCloud` (`cvat/apps/dataset_manager/task.py:1373-1390`, `cvat/apps/dataset_manager/bindings.py:1934-1937`, `2028-2069`).
- **Điểm chưa xác minh hoàn toàn:** khảo sát thấy UI lọc format và backend tạo `AnnotationIR` theo dimension task, nhưng chưa kết luận toàn bộ đường import API trực tiếp có đối chiếu `importer.DIMENSION` với dimension task (`cvat/apps/dataset_manager/task.py:1229-1265`).
- Test gốc có coverage upload PCD/KITTI BIN, annotation 3D và format export (`cvat/apps/engine/tests/test_rest_api.py:5747-5807`, `cvat/apps/engine/tests/test_rest_api_3D.py:261-279`, `340-379`, `395-419`, `cvat/apps/dataset_manager/tests/test_formats.py:263-343`, `cvat/apps/dataset_manager/tests/test_rest_api_formats.py:2408-2412`, `2480-2501`).

## 5. Tên, logo, URL ngoài, telemetry, update và email

### Chỗ hiển thị trong UI/API

- `cvat-ui/src/index.html` đặt title "BRYCEN ANNOTATION", description nhắc BRYCEN ANNOTATION và không tải font từ Google Fonts (`cvat-ui/src/index.html:14-22`). Logo component lấy ảnh từ `about.server.logoURL` nhưng alt text là "BRYCEN ANNOTATION" (`cvat-ui/src/components/common/cvat-logo.tsx:9-15`). About modal lấy tên/mô tả server, nhưng các link Changelog, Discord được gỡ ra; license hiển thị text bản quyền nội bộ "© BRYCEN ANNOTATION. Nền tảng dựa trên CVAT (MIT)".
- About modal lấy tên/mô tả server, nhưng các link Changelog, License, Discord được đưa vào modal (`cvat-ui/src/components/header/header.tsx:210-255`). UI header còn link GitHub và guide (`cvat-ui/src/components/header/header.tsx:504-527`). Nút GitHub header bị gỡ; nút Guide giờ mở `/api/swagger/` (API docs nội bộ Spectacular, `cvat/apps/engine/urls.py:38-45`).
- Các URL tập trung một phần trong `cvat-ui/src/config.tsx`: pricing placeholder `https://www.cvat.ai/pricing/cloud` (`cvat-ui/src/config.tsx:127-139`). GitHub star prompt có lời mời và link GitHub (`cvat-ui/src/components/github-star-prompt/github-star-modal.tsx:56-79`, `cvat-ui/src/components/cvat-app.tsx:509-513`) — policy `GITHUB_STAR_PROMPT_POLICY` → Disabled; nguồn What's News `CVAT_NEWS_SOURCE_URL` mặc định → "". Các link hỗ trợ AWS/GCP cho cloud storage và docs model native (`cvat-ui/src/components/create-cloud-storage-page/s3-region.tsx:30`, `cvat-ui/src/components/create-cloud-storage-page/gcs-locatiion.tsx:30`, `cvat-ui/src/components/create-cloud-storage-page/cloud-storage-form.tsx:459`, `cvat-ui/src/components/model-runner-modal/model-selector-dropdown-content.tsx:17`). Các comment URL tới upstream/library trong source không phải link UI runtime.
- API/OpenAPI title "BRYCEN ANNOTATION REST API", description "REST API for BRYCEN ANNOTATION, a web-based data annotation platform based on CVAT (MIT)"; contact email `bpovn_leader@brycen.com.vn`; LICENSE URL `https://opensource.org/licenses/MIT`; TOS None; EXTERNAL_DOCS removed; REDOC_DIST local path `/static/redoc/redoc.standalone.js` (`cvat/settings/base.py:694-710`, `722-725`, `774`). Package metadata cũng có repository/bugs/homepage GitHub nhưng đó là metadata chứ không mặc định hiển thị trong UI (`package.json:118-131`).
- Email account/invitation được gửi qua allauth adapter; base đặt `EMAIL_BACKEND = None`, còn `cvat/settings/email_settings.py` dùng console backend trong cấu hình riêng (`cvat/apps/iam/forms.py:51`, `cvat/apps/organizations/models.py:96-113`, `cvat/settings/base.py:844-848`, `cvat/settings/email_settings.py:11-16`). Contact email cụ thể thấy trong OpenAPI là `bpovn_leader@brycen.com.vn` (`cvat/settings/base.py:703-706`). Template email sạch Google fonts, logo img → text header "BRYCEN ANNOTATION" #458018, font Source Sans Pro → Helvetica/Arial, màu nút confirm #FF7200 → #458018.

### Telemetry và kiểm tra cập nhật

- EventRecorder ghi event mở tool gồm pathname, platform, kích thước màn hình, ngôn ngữ, hardware concurrency, device memory và JS heap limit; event click có text/class/location của control (`cvat-ui/src/utils/event-recorder.ts:31-40`, `43-59`). Core gửi events tới `${backendAPI}/events`, tức backend cấu hình của ứng dụng chứ không phải URL telemetry bên thứ ba cố định trong code đó (`cvat-core/src/server-proxy.ts:1960-1975`).
- "What's New" tắt mặc định; nguồn mặc định là `https://docs.cvat.ai/`, cấu hình bằng `CVAT_NEWS_*` (`cvat/apps/growth/default_settings.py:13-21`). Khi bật, backend tải nội dung từ source URL (`cvat/apps/growth/updates.py:85-110`); UI gọi API nội bộ `/api/whats-new/summary` và `/api/whats-new/acknowledge` (`cvat-ui/src/components/whats-new/server.ts:77-103`). Nội dung feed có thể mang link/media URL ngoài; không suy luận tất cả URL runtime từ default source (`cvat/apps/growth/updates.py:102-110`, `cvat-ui/src/components/whats-new/release-summary.tsx:17-24`, `cvat-ui/src/components/whats-new/announcement-carousel.tsx:131-141`).

### Email templates

- `cvat/apps/iam/templates/account/email/email_confirmation_message.html`: Sạch hoàn toàn—xóa Google @font-face, Source Sans Pro → Helvetica/Arial, logo img → text header "BRYCEN ANNOTATION" #458018, màu nút confirm #FF7200 → #458018.
- `cvat/apps/organizations/templates/invitation/invitation_message.html`: Giỏi mẫu—Google webfonts xóa, logo thay bằng text header "BRYCEN ANNOTATION" #458018, Source Sans Pro → Helvetica, Arial, sans-serif, "organization in CVAT at" → "organization in BRYCEN ANNOTATION at", nút confirm bg #FF7200 → #458018.

## 6. Tính năng có sẵn và cấu hình quan sát được

| Tính năng | Có sẵn trong base | Cấu hình/điều kiện thấy trong source |
|---|---|---|
| Organizations + roles/permissions | Organization, Membership, Invitation và API có sẵn (`cvat/apps/organizations/models.py:20-70`, `cvat/apps/organizations/urls.py:10-12`). | OPA chạy trong base Compose và IAM lấy rules từ bundle; REST permission mặc định có `PolicyEnforcer` (`docker-compose.yml:321-338`, `cvat/settings/base.py:186-195`). Không thấy cờ riêng bật organizations. |
| Cloud storage | `CloudStorage` model/API và route `cloudstorages` (`cvat/apps/engine/models.py:293-334`, `cvat/apps/engine/urls.py:23`). | Storage root là `CLOUD_STORAGE_ROOT`; app data nằm trong `cvat_data` (`cvat/settings/base.py:553-554`, `docker-compose.yml:119-122`). Mỗi provider cần thông tin kết nối phù hợp; chưa xác minh provider nào được cấu hình ở VM. |
| File share | `ServerFile` mô tả file trong mounted share; settings tạo `SHARE_ROOT` (`cvat/apps/engine/models.py:1121-1134`, `cvat/settings/base.py:544-545`). | Compose base không mount share vào server; file Compose test có mount `/home/django/share` cho server/workers (`docker-compose.yml:119-123`, `tests/docker-compose.file_share.yml:2-6`). Muốn dùng phải có mount cấu hình ở deployment. |
| Models/serverless agents | Lambda manager có API function/request và function kinds (`cvat/apps/lambda_manager/urls.py:16-27`, `cvat/apps/lambda_manager/models.py:9-13`). | Base Compose không khai báo Nuclio; overlay serverless thêm service `nuclio` và `CVAT_SERVERLESS=1` (`components/serverless/docker-compose.serverless.yml:1-15`, `22-30`). Không thấy model/function được cài sẵn trong khảo sát; cần admin triển khai cấu hình serverless tương ứng (`docs/PLATFORM_REQUIREMENTS.md:18`). |
| Analytics | `log_viewer` được cài khi `CVAT_ANALYTICS` bật (`cvat/settings/base.py:239-242`). | Base Compose đặt `CVAT_ANALYTICS: 1` và có ClickHouse, Vector, Grafana (`docker-compose.yml:101-108`, `340-390`). Cấu hình/runtime/retention chưa chạy kiểm chứng. |
| Webhooks | Model/API hỗ trợ webhooks (`cvat/apps/webhooks/models.py:36-39`, `60-84`, `cvat/apps/webhooks/urls.py:10`). | Base có worker webhook (`docker-compose.yml:193-207`); người quản trị cần tạo webhook và receiver phù hợp. |
| Quality | Quality reports, conflicts, settings/requirements và API (`cvat/apps/quality_control/models.py:167-168`, `298-299`, `460-461`, `522-523`, `cvat/apps/quality_control/urls.py:10-20`). | App có trong installed apps; base có worker quality reports (`cvat/settings/base.py:143-149`, `docker-compose.yml:209-223`). Không thấy env bật riêng trong phần khảo sát. |
| Events | Events API được mount dưới `/api/` (`cvat/apps/events/urls.py:9-10`, `cvat/urls.py:35-36`). | Local event DB path được tạo trong settings; Compose cũng có ClickHouse/Vector (`cvat/settings/base.py:524-530`, `docker-compose.yml:340-374`). Luồng/retention thực tế giữa các sink chưa xác minh runtime. |

## 7. Theme và build UI

- SCSS base khai báo palette/biến như header, text, border, background, slider và progress (`cvat-ui/src/base.scss:11-35`). Đây là điểm vào để rà theme SCSS; file còn lại có thể override theo component.
- `ConfigProvider`/Ant Design theme tìm thấy ở What's New component, với theme riêng `WHATS_NEW_THEME` (`cvat-ui/src/components/whats-new/whats-new.tsx:14`, `227`, `300`; `cvat-ui/src/components/whats-new/theme.ts:8-59`). Không thấy ConfigProvider toàn cục trong `cvat-ui/src` ở lượt tìm symbol; do đó không kết luận theme này áp dụng cho toàn UI.
- Build UI hiện tại: `yarn workspace cvat-ui run build`; root alias `yarn run build:cvat-ui`. Build core/canvas/canvas3d có alias ở root (`cvat-ui/package.json:6-10`, `package.json:110-116`). Root khóa Yarn `4.9.2` (`package.json:139`). Không chạy build ở H0.

## 8. Câu hỏi còn mở

1. `branding/BRAND.md` chưa điền URL tài liệu/support, email gửi đi, domain hệ thống và dòng bản quyền; cần chủ hệ thống cung cấp các giá trị này (`branding/BRAND.md:37-41`).
2. Production sẽ mount file share từ host/path nào? Compose base chưa có share mount (`docker-compose.yml:119-123`); storage credentials/provider cụ thể do admin cấu hình nào?
3. Có bật "What's New" trong production không? Nếu bật, nguồn feed/announcement chính thức sẽ là URL nào thay cho default hiện tại (`cvat/apps/growth/default_settings.py:13-21`)?
4. Có bật Nuclio/serverless ngay trong deployment đầu không, và ai chịu trách nhiệm publish model/functions? Base Compose không có Nuclio (`components/serverless/docker-compose.serverless.yml:1-15`; `docs/PLATFORM_REQUIREMENTS.md:18`).
5. Email gửi đi dùng địa chỉ/tên hiển thị nào, và môi trường production sẽ cấu hình backend gửi mail nào (`cvat/settings/base.py:844-848`, `branding/BRAND.md:37-41`)?
6. Analytics cần giữ dữ liệu ở local events DB, ClickHouse hay cả hai, và retention/backup sẽ cấu hình ra sao? Source cấu hình các thành phần nhưng H0 chưa kiểm chứng runtime (`cvat/settings/base.py:524-530`, `docker-compose.yml:340-390`).