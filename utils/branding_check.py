# Copyright (C) CVAT.ai Corporation
#
# SPDX-License-Identifier: MIT

"""Branding acceptance check for the BRYCEN ANNOTATION build (H1).

Fails (exit 1) when visible CVAT branding or requests to external
CVAT.ai services remain in the scanned files. Copyright header comments
are excluded from the scan. Stdlib only, no project imports.
"""

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Domains that must not appear outside copyright/comment lines.
EXTERNAL_DOMAINS = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "raw.githubusercontent.com",
    "cdn.jsdelivr.net",
    "discord.gg",
    "github.com/cvat-ai",
    "docs.cvat.ai",
    "cvat.ai/pricing",
    "www.google.com/policies/terms",
]

SCAN_PATHS = [
    "cvat-ui/src",
    "cvat-ui/plugins",
    "cvat-ui/webpack.config.js",
    "cvat-ui/react_nginx.conf",
    "cvat-core/src",
    "cvat/settings",
    "cvat/urls.py",
    "cvat/apps/engine/views.py",
    "cvat/apps/engine/task.py",
    "cvat/apps/engine/serializers.py",
    "cvat/schema.yml",
    "cvat/apps/dataset_manager/bindings.py",
    "cvat/apps/growth/default_settings.py",
    "cvat/apps/iam/templates",
    "cvat/apps/organizations/templates",
]

COMMENT_PREFIXES = ("//", "#", "/*", "*", "<!--", " *")

# Visible CVAT strings that must be replaced (checked outside comments).
CVAT_DISPLAY_PATTERN = re.compile(r"\bCVAT\b|Computer Vision Annotation Tool")

# Files where any non-comment "CVAT" occurrence must be gone.
CVAT_STRING_FILES = [
    "cvat-ui/src/index.html",
    "cvat-ui/src/config.tsx",
    "cvat-ui/src/components/cvat-app.tsx",
    "cvat-ui/src/actions/tasks-actions.ts",
    "cvat-ui/src/containers/annotation-page/standard-workspace/objects-side-bar/objects-list.tsx",
    "cvat-ui/src/components/annotation-page/top-bar/left-group.tsx",
    "cvat-ui/src/components/header/settings-modal/shortcut-settings.tsx",
    "cvat-ui/src/components/whats-new/whats-new.tsx",
    "cvat-ui/src/components/whats-new/release-summary.tsx",
    "cvat-ui/src/components/whats-new/announcement-carousel.tsx",
    "cvat-ui/src/components/github-star-prompt/github-star-modal.tsx",
    "cvat-core/src/server-proxy.ts",
    "cvat/apps/iam/templates/account/email/email_confirmation_message.html",
    "cvat/apps/organizations/templates/invitation/invitation_message.html",
    "cvat/schema.yml",
    "cvat/apps/engine/task.py",
    "cvat/apps/engine/serializers.py",
    "cvat-ui/plugins/cache/src/ts/components/settings-component.tsx",
]

# Visible CVAT strings that must be replaced (checked outside comments),
# except lines crediting the upstream MIT source which are required by the
# MIT license attribution ("Nền tảng dựa trên CVAT (MIT)").
SOURCE_CREDIT_RE = re.compile(r"based on CVAT|MIT license|MIT License")


def line_allowed(line: str) -> bool:
    return bool(SOURCE_CREDIT_RE.search(line))

MUST_EXIST = [
    "cvat-ui/dist/favicon.ico",
    "cvat/apps/engine/static/logo.png",
    "THIRD_PARTY_NOTICES.md",
]


COPYRIGHT_LINES = (
    "Copyright (C) CVAT.ai Corporation",
    "Copyright (C) 2020-2022 Intel Corporation",
)


def is_comment(line: str) -> bool:
    stripped = line.lstrip()
    if stripped.startswith(COMMENT_PREFIXES) or stripped in COPYRIGHT_LINES:
        return True
    # Copyright headers may carry the year range in file-specific ways
    return stripped.startswith("Copyright (C)")


def iter_code_lines(file_path: Path, lines: list[str]):
    """Yields (number, line) skipping Python docstrings (developer-only docs)."""
    if file_path.suffix != ".py":
        yield from enumerate(lines, 1)
        return
    in_docstring = False
    for number, line in enumerate(lines, 1):
        # Heuristic: triple-quote count toggles docstring state; boundary
        # lines themselves are skipped from the scan.
        quotes = line.count('"""') + line.count("'''")
        if quotes:
            in_docstring = quotes % 2 == 1 if not in_docstring else quotes % 2 == 0
            continue
        if in_docstring:
            continue
        yield number, line


def iter_files(rel_path: str):
    path = REPO / rel_path
    if path.is_file():
        yield path
    elif path.is_dir():
        for suffix in (".py", ".ts", ".tsx", ".html", ".scss", ".js", ".cjs", ".yml", ".conf"):
            yield from path.rglob(f"*{suffix}")


def main() -> int:
    failures = []

    for rel_path in SCAN_PATHS:
        for file_path in iter_files(rel_path):
            try:
                lines = file_path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            rel = file_path.relative_to(REPO).as_posix()
            for number, line in iter_code_lines(file_path, lines):
                if is_comment(line):
                    continue
                for domain in EXTERNAL_DOMAINS:
                    if domain in line:
                        failures.append(f"{rel}:{number}: external domain '{domain}'")

    for rel_path in CVAT_STRING_FILES:
        file_path = REPO / rel_path
        if not file_path.exists():
            failures.append(f"{rel_path}: expected file is missing")
            continue
        lines = file_path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            if is_comment(line):
                continue
            if CVAT_DISPLAY_PATTERN.search(line) and not line_allowed(line):
                failures.append(f"{rel_path}:{number}: visible CVAT string: {line.strip()[:80]}")

    for rel_path in MUST_EXIST:
        if not (REPO / rel_path).exists():
            failures.append(f"{rel_path}: required branding asset is missing")

    if failures:
        print(f"BRANDING CHECK FAILED: {len(failures)} issue(s)")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print("BRANDING CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
