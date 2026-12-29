# Tool 3D Documentation Inventory Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish an evidence-backed current-state documentation baseline for the 3D tool without changing source code or workspace data.

**Architecture:** Document current behavior from the two `services/tool3d` HTTP servers and their direct UI/storage helpers. Use a fresh feature-ID baseline because historical `FEATURES.md` and `UI_SPEC.md` are absent; cite code lines and separate verified facts from assumptions.

**Tech Stack:** Markdown documentation; existing Python/JavaScript source is read-only evidence. No dependency or runtime changes.

**Spec:** `docs/superpowers/specs/2026-12-29-tool3d-docs-design.md`

## Global Constraints

- Trả lời tiếng Việt; code, tên biến và tên package giữ tiếng Anh.
- Không ghi secret, mật khẩu hoặc token vào docs hay commit.
- Không đoán; mọi nhận định về code có `đường_dẫn:dòng`.
- Không sửa mã nguồn, dữ liệu workspace, migration, hoặc file ngoài `docs/`.
- Không thay đổi hành vi/UI/thuật toán/định dạng/hệ tọa độ/phím tắt Track A.
- Không chạm ba file `.opencode/commands/*` đang untracked.

## Review Focus

- Path gửi thẳng tới `/api/import` khác với việc gọi `/api/browse`; kiểm tra docs mô tả đúng hai luồng và nhánh ghi config/output (`server.py:1911–1925,1067–1104`).
- `read_only` và Input/Output tách biệt ảnh hưởng file nào có thể được tạo/ghi (`server.py:785–824,1091–1100`).
- Settings chứa field credential và `/api/settings` trả cấu hình; docs không được ghi lại giá trị nào (`server.py:557–572,1391,1867–1879`).
- Scene-lock/admin token là gate riêng, không phải app-login chung; status-manager có routes đọc riêng (`server.py:263–309,1579–1595`; `status_manager_server.py:56–77`).
- Import XML/QA có giới hạn khác nhau; ghi giới hạn đúng và không suy diễn thành giới hạn upload chung (`review_errors.py:383–390`; `server.py:1461–1468`; `qa-ui.js:122`).

---

### Task 1: Feature baseline và UI spec

**Files:**
- Create: `docs/FEATURES.md`
- Create: `docs/UI_SPEC.md`

**Interfaces:**
- Consumes: `services/tool3d` source, tests, README và git baseline `v2.87.0..426a00b83`.
- Produces: current feature inventory and current UI reference; no code/API changes.

- [ ] **Step 1: Build the feature inventory from current code**

  Assign IDs in current-flow order. Define `Mới` as first present in this repo since `v2.87.0`; state that old F1–F30 meanings and historical F31+ cannot be restored. Each row must include ID, feature, `Mới/Đổi/Giữ`, server/local-path dependency, source `file:line`, and a concrete manual or existing-test verification.

- [ ] **Step 2: Document current screens and controls**

  Cover startup mode, main workspace, object/QA/Error panel, import dialog, settings dialogs, and Status Manager. Record labels/layout and mode-specific shortcuts from `static/index.html`, `static/shortcuts.js`, `static/status-manager.html`, and direct handlers. Mark it as current-state, not a historical diff.

- [ ] **Step 3: Cross-check IDs, citations, and shortcut text**

  Confirm every feature row has a source citation and verification path; confirm the shortcut list against `static/shortcuts.js:4–31`; ensure no unsupported historical claim appears.

### Task 2: Inbound route catalog

**Files:**
- Create: `docs/ROUTES.md`

**Interfaces:**
- Consumes: handlers in `services/tool3d/app/server.py` and `status_manager_server.py`, plus only direct helpers needed to establish storage/access behavior.
- Produces: a route inventory for future integration allowlist review; not an allowlist implementation.

- [ ] **Step 1: Catalog explicit GET/POST routes for both servers**

  Include APIs and static paths. For each row include method, exact path, app-login requirement, inputs/output, file read/write, Feature ID, and tags for public/local-only, path picker or path input, writes, and repo-new route. Distinguish admin token and scene lock from login.

- [ ] **Step 2: Add route-boundary notes**

  State the loopback binding and no-global-login facts with citations. Keep outbound calls initiated by `/api/connect`, `/api/login`, and `/api/download` in a separate note, not in the inbound allowlist table.

- [ ] **Step 3: Check route coverage**

  Compare every `do_GET`/`do_POST` branch and status-manager handler to the table; mark unspecified helpers as unverified instead of inferring their file behavior.

### Task 3: Dependencies, formats, and security notes

**Files:**
- Create: `docs/DEPENDENCIES.md`
- Create: `docs/SECURITY_NOTES.md`

**Interfaces:**
- Consumes: runtime/license metadata, input layout/parser code, startup code, settings and storage helpers.
- Produces: operational inventory and a non-secret risk register.

- [ ] **Step 1: Record dependencies and runtime configuration**

  Include only versions evidenced in repository metadata; formats accepted/exported; environment variables and legacy aliases; effective ports for packaged and direct launch; and workspace/source/output paths. Label browser/OS support not explicitly defined as unknown.

- [ ] **Step 2: Record verified security risks separately from assumptions**

  Cover local-only HTTP/no global auth, default admin credential configuration without its literal value, settings credential storage/response, path-selection/import/write surfaces, and tracked workspace data as a review item. Do not copy secret values or claim an unverified exploit.

- [ ] **Step 3: Cross-check all versions and file behaviors**

  Verify each dependency/format/port/path/risk row has an exact source citation and that no value from workspace credentials or tokens is copied.

### Task 4: Repository progress note and documentation verification

**Files:**
- Create: `docs/PROGRESS.md`
- Create: `docs/CHANGES_TO_BASE.md`
- Verify: all docs created or updated by this plan

**Interfaces:**
- Consumes: completed documentation tasks above.
- Produces: brief project progress and explicit record that this task changed no CVAT base source file.

- [ ] **Step 1: Record docs-only progress and base-change status**

  Keep both files short; state the baseline/tag used and that no source/base files were modified by this task.

- [ ] **Step 2: Check changed-file scope**

  Run `git status --short` and confirm all files changed by this plan are under `docs/`; confirm the three pre-existing untracked `.opencode/commands/*` files remain untouched.

- [ ] **Step 3: Check whitespace and citations**

  Run `git diff --check`. Manually verify every `file:line` reference against current source and check all five requested docs distinguish verified facts from assumptions where needed.

- [ ] **Step 4: Confirm no runtime tests were run**

  This is documentation-only; do not start the app or tests that may write to tracked workspace data. Report this limitation explicitly.
