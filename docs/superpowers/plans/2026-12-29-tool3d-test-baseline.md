# Tool3D Test Baseline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record a repeatable Tool3D test baseline and manual coverage for the current F1–F30 inventory without changing Tool3D source or fixing existing test failures.

**Architecture:** Run the existing Python and Node test suites under `services/tool3d/tests`, compare their coverage with F1–F30, and record observed results in focused docs. No new automated feature tests are planned because the approved inventory contains no F31+ or “Đổi” entries.

**Tech Stack:** Python `unittest`, Node.js built-in `node:test`, Markdown documentation.

**Spec:** `docs/superpowers/specs/2026-12-29-tool3d-test-baseline-design.md`

## Global Constraints

- Do not modify Tool3D source code, behavior, UI, algorithms, or formats.
- Do not fix failing tests; record and group observed failures only.
- Do not infer F31+ or changed features beyond `docs/FEATURES.md` F1–F30.
- Do not use real workspace data, secrets, or production endpoints.
- Do not delete user data or commit.
- Preserve the existing contents of untracked docs; append/update narrowly.

## Review Focus

- Test execution must not touch the real `services/tool3d/workspace`; verify test fixtures use temporary/synthetic data before running.
- Node's explicit glob must include every `.cjs` test; verify discovered file count against `services/tool3d/tests`.
- Failure totals must distinguish assertion failures, errors, skips, and runner/environment failures rather than mislabeling them.
- Manual checks must reflect only current F1–F30 behavior and must not imply F31+ coverage.
- The final rerun must use the same commands and scope as the initial baseline.

---

### Task 1: Verify the safe Tool3D test scope and coverage

**Files:**
- Read: `services/tool3d/tests/*`
- Read: `docs/FEATURES.md`
- Read: existing UI gate/config files, if any
- Do not modify: Tool3D source or feature inventory

- [x] Inspect each test's setup and file access; confirm it uses temporary/synthetic fixtures and does not target the real application workspace or external production services.
- [x] Inventory Python and `.cjs` test files; verify the installed Node version supports the planned glob and that it selects every `.cjs` test. If not, use an explicit list of the discovered `.cjs` paths for both runs.
- [x] Map automated test coverage to F1–F30 and identify UI/manual-only flows; inspect for an existing UI gate relevant to any new screen.
- [x] If a test could touch real workspace data or a production service, stop and report the exact path/test instead of running it.

**Check:** Record the verified test counts, test commands, and coverage gaps before execution.

### Task 2: Run the initial existing Tool3D test baseline

**Files:**
- Run: `services/tool3d/tests/test_*.py`
- Run: `services/tool3d/tests/test_*.cjs`
- No source/test changes

- [x] Create a unique temp root under `%LOCALAPPDATA%\\Temp\\opencode`; set `TEMP` and `TMP` to it and `BRYCEN_BPO3D_HOME` to its `workspace` child before Python starts. Then run `python -m unittest discover -s services/tool3d/tests -p "test_*.py"` from the repository root.
- [x] Run `node --test "services/tool3d/tests/test_*.cjs"` from the repository root.
- [x] Record exact commands, runtime versions, totals, failures/errors/skips, exit codes, and failure output needed for classification.
- [x] Group each failure by observed cause (for example: assertion/behavior, setup or dependency, timing/concurrency, or test-runner/environment); do not change or rerun only failed tests as a fix attempt.

**Check:** Both suite outputs and exit codes are recorded; no failure has been silently omitted.

### Task 3: Write manual coverage for unautomated F1–F30 flows

**Files:**
- Create or update: `docs/MANUAL_TESTS.md`
- Read: `docs/FEATURES.md`, test files and relevant UI source for behavior evidence
- No UI gate changes unless Task 1 finds a matching existing gate and an inventory-listed new screen

- [x] Add concise, reproducible manual steps for each F1–F30 flow not covered by the automated suites.
- [x] Use only synthetic scene/account data and local test setup; state prerequisites and expected result for each check.
- [x] Do not add F31+, changed-feature, or unsupported behavior claims.
- [x] If no relevant UI gate/new screen exists, leave UI gate configuration untouched and note that in the docs.

**Check:** Every manual item traces to an F-ID in `docs/FEATURES.md`; automated-covered flows are not duplicated needlessly.

### Task 4: Record baseline and initial results

**Files:**
- Create: `docs/BASELINE.md`
- Create or update: `docs/NOTES.md`
- Update: `docs/PROGRESS.md`
- Update: `docs/CHANGES_TO_BASE.md`

- [x] Document the exact test commands, runtime versions, initial results and test scope in `docs/BASELINE.md`.
- [x] Document only synthetic fixtures/sample values confirmed in test source; explicitly state that no real dataset or secret was used.
- [x] Add initial pass/fail/error/skip counts and failure categories to `docs/NOTES.md`; do not propose/fix product or test changes.
- [x] Briefly update progress and state that no Tool3D/base source was changed; record this test/docs task in `docs/CHANGES_TO_BASE.md` without removing previous entries.

**Check:** Read each updated/created doc and confirm counts, paths, and claims match captured command output and fixture source.

### Task 5: Rerun the same suites and finalize results

**Files:**
- Run: same Python and Node commands as Task 2
- Update: `docs/NOTES.md`, `docs/BASELINE.md`, `docs/PROGRESS.md` only as needed

- [x] Rerun both complete suites with the exact same commands and scope.
- [x] Record final results separately from initial results and explain any count/result difference without changing failures.
- [x] Verify `git status --short` shows no Tool3D source changes and no commit was created.
- [x] Check the final notes include every failing test and its observed category; check baseline contains reproducible commands and synthetic-only data.

**Check:** Final counts match the rerun output; test source and Tool3D behavior remain untouched.
