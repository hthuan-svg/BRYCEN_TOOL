# Copyright (C) 2018-2022 Intel Corporation
#
# SPDX-License-Identifier: MIT

# Production security settings. Secrets must come from environment variables
# or from Docker secret files referenced by <NAME>_FILE variables.

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def _load_file_backed_env(name: str) -> None:
    file_var = f"{name}_FILE"
    if name in os.environ:
        if file_var in os.environ:
            raise ImproperlyConfigured(
                f"{name} and {file_var} must not be set at the same time"
            )
        return

    path = os.environ.get(file_var)
    if not path:
        return

    try:
        value = Path(path).read_text(encoding="UTF-8").strip()
    except OSError as exc:
        raise ImproperlyConfigured(f"Cannot read {file_var}: {path}") from exc
    if not value:
        raise ImproperlyConfigured(f"{file_var} is empty: {path}")

    os.environ[name] = value
    os.environ.pop(file_var, None)


for _secret_env in (
    "DJANGO_SECRET_KEY",
    "CVAT_REDIS_INMEM_PASSWORD",
    "CVAT_REDIS_ONDISK_PASSWORD",
    "CLICKHOUSE_PASSWORD",
):
    _load_file_backed_env(_secret_env)


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"{name} must be set in production")
    return value


def _require_secret(name: str, min_length: int = 16, forbidden: tuple[str, ...] = ()) -> str:
    value = _required_env(name)
    if len(value) < min_length:
        raise ImproperlyConfigured(f"{name} must be at least {min_length} characters")
    if value in forbidden:
        raise ImproperlyConfigured(f"{name} uses a known default value")
    return value


# Test settings import this module for their test harness (HTTP requests without
# TLS, open registration for fixtures). Keep production enforcement limited to
# real production deployments.
_is_test_settings = os.environ.get("DJANGO_SETTINGS_MODULE", "") in {
    "cvat.settings.testing_rest",
    "cvat.settings.email_settings",
}

if not _is_test_settings:
    if len(_require_secret("DJANGO_SECRET_KEY", min_length=32)) < 32:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be at least 32 characters")

    for _redis_secret in ("CVAT_REDIS_INMEM_PASSWORD", "CVAT_REDIS_ONDISK_PASSWORD"):
        _require_secret(_redis_secret, min_length=16)
    _require_secret("CLICKHOUSE_PASSWORD", min_length=16, forbidden=("user",))

    if not (os.environ.get("CVAT_POSTGRES_PASSWORD") or os.environ.get("CVAT_POSTGRES_PASSWORD_FILE")):
        raise ImproperlyConfigured(
            "CVAT_POSTGRES_PASSWORD or CVAT_POSTGRES_PASSWORD_FILE must be set in production"
        )

    _cvat_host = _required_env("CVAT_HOST")

    _allowed_hosts = [
        host.strip() for host in _required_env("ALLOWED_HOSTS").split(",") if host.strip()
    ]
    if not _allowed_hosts or "*" in _allowed_hosts:
        raise ImproperlyConfigured("ALLOWED_HOSTS must list explicit hosts in production")

    _csrf_trusted_origins = [
        origin.strip()
        for origin in _required_env("CSRF_TRUSTED_ORIGINS").split(",")
        if origin.strip()
    ]
    if not _csrf_trusted_origins or any(
        not origin.startswith("https://") for origin in _csrf_trusted_origins
    ):
        raise ImproperlyConfigured(
            "CSRF_TRUSTED_ORIGINS must contain only https:// origins in production"
        )

    _cvat_base_url = _required_env("CVAT_BASE_URL").rstrip("/")
    if not _cvat_base_url.startswith("https://"):
        raise ImproperlyConfigured("CVAT_BASE_URL must use https:// in production")

# Inherit parent config
from .base import *  # pylint: disable=wildcard-import


class InternalServiceTLSMiddleware:
    """Treat container-internal HTTP service calls as HTTPS (internal network only)."""

    _INTERNAL_HOSTS = {"cvat-server", "cvat_server", "localhost", "127.0.0.1"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(":", 1)[0].lower()
        if host in self._INTERNAL_HOSTS and "HTTP_X_FORWARDED_PROTO" not in request.META:
            request.META["HTTP_X_FORWARDED_PROTO"] = "https"
        return self.get_response(request)


if not _is_test_settings:
    MIDDLEWARE = [m for m in MIDDLEWARE if m != "cvat.settings.production.InternalServiceTLSMiddleware"]
    MIDDLEWARE.insert(0, "cvat.settings.production.InternalServiceTLSMiddleware")

DEBUG = False

if not _is_test_settings:
    CVAT_HOST = _cvat_host
    CVAT_BASE_URL = _cvat_base_url
    ALLOWED_HOSTS = _allowed_hosts
    CSRF_TRUSTED_ORIGINS = _csrf_trusted_origins

    if not DATABASES["default"]["PASSWORD"]:
        raise ImproperlyConfigured(
            "CVAT_POSTGRES_PASSWORD or CVAT_POSTGRES_PASSWORD_FILE must not be empty in production"
        )

    # Open registration is disabled; administrators create users/invitations.
    ALLOW_REGISTRATION = False

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"

    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

NUCLIO["HOST"] = os.getenv("CVAT_NUCLIO_HOST", "nuclio")

# Django-sendfile:
# https://github.com/moggers87/django-sendfile2
SENDFILE_BACKEND = "django_sendfile.backends.nginx"
SENDFILE_URL = "/"

LOGGING["formatters"]["verbose_uvicorn_access"] = {
    "()": "uvicorn.logging.AccessFormatter",
    "format": '[{asctime}] {levelprefix} {client_addr} - "{request_line}" {status_code}',
    "style": "{",
}
LOGGING["handlers"]["verbose_uvicorn_access"] = {
    "formatter": "verbose_uvicorn_access",
    "class": "logging.StreamHandler",
    "stream": "ext://sys.stdout",
}
LOGGING["loggers"]["uvicorn.access"] = {
    "handlers": ["verbose_uvicorn_access"],
    "level": "INFO",
    "propagate": False,
}
