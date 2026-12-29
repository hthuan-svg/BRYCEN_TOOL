# Dependencies, formats và cấu hình

## Đã xác minh

### Runtime và thư viện

| Thành phần | Phiên bản/nguồn | Ghi chú |
|---|---|---|
| CPython bundled | 3.12.10 Windows embeddable | Version được nêu trong third-party license; startup code yêu cầu Python từ 3.10 nếu chạy runtime khác. |
| Python packages | Không có manifest dependency riêng dưới `services/tool3d` | `services/tool3d/app/server.py` mô tả Python standard library; code import package nội bộ của tool và standard library. |
| three.js | 0.170.0 | Bundle viewer có Three.js, OrbitControls và PCDLoader; license MIT nằm trong third-party notices. |
| JavaScript/Python support files | Vendored trong `services/tool3d/static/`, `services/tool3d/core/`, `services/tool3d/app/` | Không thấy `package.json`, lockfile hay Python requirements/pyproject riêng dưới `services/tool3d`. |

**Nguồn:** `services/tool3d/THIRD_PARTY_LICENSES.txt:1-4,24-25`; `services/tool3d/app/server.py:1-3`; `services/tool3d/app/portable_start.py:16-55`; `services/tool3d/runtime/python312._pth:1-3`.

### Định dạng input

| Dữ liệu | Định dạng/điều kiện hiện tại | Nguồn |
|---|---|---|
| LiDAR | `.pcd`, `.bin`; BIN được đọc dạng XYZI float32 little-endian, mỗi point 16 bytes. | `services/tool3d/core/input_layout.py:8-17`; `services/tool3d/static/point-codec.js:29-45` |
| Camera | `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`; tối đa hai mapping camera trong `brycen-input.json`. | `services/tool3d/core/input_layout.py:8-17,109-118`; `services/tool3d/app/scene.py:14-16` |
| Annotation input | JSON dưới `result/`; custom path có key `result`. Parser scene đọc result JSON của tool. | `services/tool3d/core/input_layout.py:8-17`; `services/tool3d/app/layout.py:160-165`; `services/tool3d/app/scene.py:211-227` |
| Custom layout | `brycen-input.json`, `schemaVersion: 1`; `paths.lidar` bắt buộc. Mỗi pattern phải có đúng một `{frame}`, là path tương đối nằm trong scene, không wildcard/`..`. | `services/tool3d/core/input_layout.py:8-17,160-189,192-230`; `services/tool3d/docs/INPUT_LAYOUT.md:18-27,87-103` |
| QA progress import | JSON theo schema/version của QA store; UI chọn `.json` và đọc file tại browser. | `services/tool3d/static/index.html:84`; `services/tool3d/static/qa-ui.js:121-122`; `services/tool3d/app/qa_store.py:89-107` |
| Error import | Tool XML theo scene/frame order và version; parser từ chối DOCTYPE/ENTITY và XML trên 16 MiB. | `services/tool3d/static/review-errors.js:596,621`; `services/tool3d/app/review_errors.py:383-409` |
| Ontology import/export | JSON. | `services/tool3d/static/editor.js:1900-1935,2048-2051` |

### Output và dữ liệu sinh ra

- Annotation sửa của dataset tải về ở `workspace/edits/<review_key>/result/<frame>.json`; scene local có thể lưu result trực tiếp vào source/output theo mode đã đăng ký. First-write backup của local source nằm trong workspace (`services/tool3d/app/annotation_store.py:1-8,85-117`).
- Annotation export là ZIP ghi dưới `workspace/exports/` (`services/tool3d/app/server.py:1792-1794`; `services/tool3d/app/annotation_store.py:2542-2565`).
- QA state được lưu `workspace/qa_review.json`, export/import dưới dạng JSON (`services/tool3d/app/server.py:104`; `services/tool3d/app/qa_store.py:53-72,89-108`).
- Error state là JSON trong workspace; XML Error, comments CSV và work-info JSON/TXT ở `00.Data` của scene; backup Error XML theo `Backup/YYYYMMDD` (`services/tool3d/app/review_errors.py:100-112,436-519`; `services/tool3d/core/work_info.py:20-35`; `services/tool3d/README.md:22-36`).
- Scene status được lưu trong scene `00.Data` và workspace `scene_status/` theo chế độ/store (`services/tool3d/core/scene_status.py:119-130`; `services/tool3d/core/scene_status_manager.py:32-40`).
- Download tạo `Data_Result/<date>/...`, raw assets ở `PCD_Image/`, marker/report/history và cache trong destination/workspace (`services/tool3d/app/server.py:1202-1229,1276-1281`).

### Biến môi trường

| Biến | Tác dụng | Mặc định/ghi chú | Nguồn |
|---|---|---|---|
| `BRYCEN_BPO3D_HOME` | Workspace root | `services/tool3d/workspace` cạnh launcher | `services/tool3d/app/server.py:55-62`; `services/tool3d/app/portable_start.py:56-62` |
| `BRYCEN_BPO3D_USER_ID` | User ID ghi vào annotation metadata | Mặc định `0` | `services/tool3d/app/server.py:62` |
| `BRYCEN_BPO3D_PORT` | Main HTTP server port | Packaged launcher đặt mặc định `0` để lấy port động; gọi `server.main()` trực tiếp mặc định `8770` | `services/tool3d/app/portable_start.py:80-81`; `services/tool3d/app/server.py:1997-1999` |
| `BRYCEN_BPO3D_STATUS_PORT` | Status Manager port | Mặc định `55195` | `services/tool3d/app/server.py:2000-2007` |
| `BRYCEN_BPO3D_MANAGED_LIFETIME` | Bật managed lifetime | Packaged launcher đặt `1` trong chế độ `--hidden` | `services/tool3d/app/portable_start.py:66-73`; `services/tool3d/app/server.py:64` |

Legacy aliases được đọc cho ba biến HOME, USER_ID, PORT: `BASICAI_REVIEW_HOME`, `BASICAI_USER_ID`, `BASICAI_REVIEW_PORT`. Không thấy alias cho `BRYCEN_BPO3D_STATUS_PORT` trong mapping (`services/tool3d/core/branding.py:9-21`). Hai server bind `127.0.0.1`, dùng HTTP (`services/tool3d/app/server.py:1994-2007`).

### Thư mục dữ liệu chính

| Thư mục/file | Nội dung | Nguồn |
|---|---|---|
| `services/tool3d/runtime/` | Python embeddable runtime và DLLs đi kèm | `services/tool3d/THIRD_PARTY_LICENSES.txt:24-25`; `services/tool3d/runtime/python312._pth:1-3` |
| `services/tool3d/static/` | UI, worker và vendored viewer bundle | `services/tool3d/app/server.py:1444-1448`; `services/tool3d/static/index.html:119` |
| `workspace/` hoặc `BRYCEN_BPO3D_HOME` | settings, session, preferences, account, QA, edits, export, backup, logs | `services/tool3d/app/server.py:55-64,98-111` |
| Chọn bởi người dùng: Input root | Dataset local/NAS; được scan, không mặc định là workspace | `services/tool3d/app/server.py:1911-1918`; `services/tool3d/docs/INPUT_LAYOUT.md:92-103` |
| Chọn bởi người dùng: Output root | Result và dữ liệu làm việc khi tách Input/Output | `services/tool3d/app/server.py:785-824`; `services/tool3d/docs/INPUT_LAYOUT.md:92-103` |
| Chọn bởi người dùng: download destination | Task data tải từ server ngoài, gồm Data_Result/ và PCD_Image/ | `services/tool3d/app/server.py:1202-1209` |

## Giả định/chưa xác minh

- Không có ma trận browser/OS chính thức trong repo. Launcher tìm Edge trên Windows, còn server code có fallback runtime checks; điều này không xác lập danh sách browser được hỗ trợ (`services/tool3d/app/portable_start.py:82-90`).
- Version Python/Three.js dựa trên license/metadata trong repo; chưa kiểm tra version nhúng bằng cách chạy binary hoặc quét toàn bộ binary.
- Không thấy dependency manifest riêng trong `services/tool3d`; inventory này không đại diện cho dependencies của CVAT root repository.
