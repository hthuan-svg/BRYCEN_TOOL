# Thiết kế tích hợp Auth/Authorization Tool 3D với CVAT Job

## Ý định

Mở Tool 3D từ một CVAT 3D Job và chỉ cho người dùng truy cập data/annotation thuộc Job đó, theo role và stage của CVAT. Thiết kế này thay route local không auth bằng bridge có kiểm soát quyền; không đổi hành vi, UI, shortcut, algorithm, coordinate hoặc file format của Track A.

## Quyết định đã duyệt

- Backend bridge là trust boundary xác thực token, ánh xạ Job sang Scene/data root và kiểm tra quyền.
- Tool 3D nhận token job ngắn hạn do nền tảng cấp; không nhận user tự gửi `path`, `output_root`, `scene_id` hoặc folder server.
- Scene lock chỉ chống ghi đồng thời; không thay auth hoặc authorization.
- `X-Operator-Account` chỉ dùng attribution/workflow; không phải identity đã xác thực.
- Job `annotation` mở chế độ annotation; `validation`/`acceptance` mở chế độ review khi quyền tương ứng được duyệt.

## Phương án đã xét

1. Dùng Personal Access Token hiện có trực tiếp cho Tool 3D: loại. `read_only` và expiry hữu ích nhưng token không gắn Job và không chứa claim stage/action.
2. Truyền CVAT session/cookie vào Tool 3D: loại. Mở rộng trust boundary, Origin/CSRF phức tạp và không thể giới hạn theo Job ngắn hạn.
3. Token lease/job-scoped do Django app phát hành, ký server-side: chọn. Ngắn hạn, gắn `user_id`, `job_id`, `task_id`, `stage`, `mode`, `allowed_actions` và nonce; Bridge kiểm tra token và re-check quyền CVAT/OPA mỗi request.

## Phạm vi

- Thêm `cvat/apps/tool3d_bridge/`: models/migrations mới, API token/lease, Job→Scene mapping, export/labels versioning và audit. Không sửa migration cũ.
- Thêm route bridge để:
  - phát hành lease ngắn hạn sau khi kiểm tra Job 3D và OPA;
  - trả dữ liệu/asset signed URL hoặc proxy scoped;
  - nhận save/export từ Tool 3D theo token và Job.
- Giới hạn route Tool 3D bằng allowlist; loại bỏ `/api/browse`, `/api/import` nhận path local, `/api/download`/settings upstream và `/api/shutdown` trên deployment bridged.
- Chỉ expose asset/annotation/work-info/QA/Error thuộc đúng Job. Không dùng secret upstream trong workspace hoặc response.
- Ghi audit: user, Job/Task/Scene, action, result, timestamp và correlation ID.
- Thu hồi lease khi user bị khóa, role/assignee/stage thay đổi, Job bị khoá/xoá hoặc token hết hạn.

## Cấu trúc token lease

Token lease phải chứa hoặc tra được server-side:

- `sub`/`user_id`
- `job_id`, `task_id`, `project_id`
- `stage`, `state`
- `mode`: `annotation` hoặc `review`
- `allowed_actions`
- `expires_at`, `issued_at`, `jti`
- `scene_key` hoặc mapping nội bộ (không leak path local)

Token không được chứa secret hoặc filesystem path. Secret ký được lấy từ environment/Docker secret, không ghi docs/workspace/log.

## Kiểm tra quyền

Mỗi request đều thực hiện:

1. Xác thực chữ ký/expiry/revoke lease.
2. Load Job từ CVAT DB bằng ID trong lease.
3. Kiểm tra Job/user/project/organization còn tồn tại và user còn active.
4. Gọi OPA/CVAT permission tương ứng: `view`, `view:data`, `view:annotations`, `update:annotations`, `update:stage/state` khi mutation tương ứng.
5. Kiểm tra stage/state/action: completed/lock không cho mutation ngoài quyền;
   `annotation` cho edit; `validation/acceptance` cho review khi OPA cho phép.
6. Resolve Scene root từ mapping server-side, không từ request.

`X-Operator-Account` không thay bước 1–5.

## Bài toán dữ liệu

- Mapping Job→Scene/data root lưu trong app mới hoặc storage mapping đáng tin cậy.
- Data point cloud/asset đến từ nền tảng, không browse server hoặc cloud storage local do browser chọn.
- Save nhãn 3D lưu JSON tool có version trong Django app mới; không biến thành shape CVAT.
- Export dùng exporter 3D riêng khi thao tác xuất.
- Chạy I/O/gateway qua service account server-side; không cấp path local cho browser/client.

## Security failure modes

- Token Job A được đưa sang Job B: từ chối vì `job_id` và mapping/OPA mismatch.
- Path traversal hoặc absolute path: từ chối; không resolve path do request cung cấp.
- User mất quyền/role thay đổi: lease không còn hợp lệ sau re-check/revoke.
- Token hết hạn đang mở tool: mutation trả 401/403; nhãn đã lưu được giữ nguyên, client chỉ xin lease mới.
- Scene lock hết hạn hoặc owner khác: reject mutating operation.
- Origin/CSRF không hợp lệ: reject write; không dùng CORS `*`.
- Route status không thuộc Job: loại khỏi bridge hoặc gắn dashboard authorization riêng; không dùng loopback route raw.

## Không thuộc phạm vi

- Không đổi Track A F1–F30, shortcut, UI, thuật toán, hệ toạ độ hoặc định dạng JSON.
- Không sửa migration cũ hoặc source CVAT ngoài app mới và các file đã ghi trong CHANGES_TO_BASE.
- Không expose `/api/browse` hoặc route ghi local do client chọn.
- Không đọc/ghi secret workspace, không commit token/credential.
- Không chạy app/test/runtime khi chưa có kế hoạch và test trước.

## Chưa xác định

- TTL chính xác của lease; đề xuất 15 phút, refresh 5 phút, chờ phê duyệt.
- Persistence format của annotation: JSON Tool + version schema trong app mới; cần schema migration riêng.
- Cơ chế signed asset URL: HTTP signed URL vs proxy bridge; bridge-based proxy là lựa chọn nhỏ, ít trust boundary hơn nhưng cần benchmark tải asset.
- Origin/browser matrix chính thức và deployment reverse proxy.

## Xác minh dự kiến

- Unit/API test: token Job A không đọc Job B; token hết hạn; revoked; user/role/assignee thay đổi; wrong stage/action; no path input; cross-origin write; revoked job/locked job.
- Regression: 2D job không mở Tool 3D; 3D 2D/3D selection không thay đổi 2D behavior.
- Browser: mở Job 3D bằng token, save annotation, refresh/mới lease, export; Playwright có fixture giả và không chạy trên workspace thật.
- Diff/security review trước merge; no secrets; scan dependency; `git diff --check`.
