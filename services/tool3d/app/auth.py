"""HTTP session authentication for the containerized Tool3D service."""

import base64
from collections.abc import Callable
from functools import wraps
import hashlib
import hmac
import http.cookies
import json
import os
from pathlib import Path
import secrets
import time
from typing import Any
from urllib.parse import urlsplit

SESSION_COOKIE = 'tool3d_session'
CSRF_COOKIE = 'tool3d_csrf'
LOGIN_PATH = '/api/auth/login'
HEALTH_PATH = '/health'
SESSION_TTL = 8 * 60 * 60
MAX_DISCARD_BODY = 128 * 1024 * 1024
UNSAFE_METHODS = frozenset(('POST', 'PUT', 'PATCH', 'DELETE'))


def auth_required() -> bool:
    return os.environ.get('TOOL3D_AUTH_REQUIRED') == '1'


def _read_secret(variable: str) -> str:
    secret_path = os.environ.get(variable)
    if not secret_path:
        raise RuntimeError(f'{variable} is required')
    try:
        value = Path(secret_path).read_text(encoding='utf-8').strip()
    except OSError as error:
        raise RuntimeError(f'{variable} cannot be read') from error
    if not value:
        raise RuntimeError(f'{variable} is empty')
    return value


def _origin() -> str:
    origin = os.environ.get('TOOL3D_ALLOWED_ORIGIN', '')
    parsed = urlsplit(origin)
    if (
        parsed.scheme != 'https'
        or not parsed.netloc
        or parsed.path not in ('', '/')
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError('TOOL3D_ALLOWED_ORIGIN must be an HTTPS origin')
    return origin.rstrip('/')


def validate_configuration() -> None:
    if not auth_required():
        return
    _read_secret('TOOL3D_AUTH_USERNAME_FILE')
    _read_secret('TOOL3D_AUTH_PASSWORD_FILE')
    if len(_read_secret('JWT_SECRET_FILE').encode('utf-8')) < 32:
        raise RuntimeError('JWT_SECRET_FILE must contain at least 32 bytes')
    _origin()


def _urlsafe_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode('ascii').rstrip('=')


def _urlsafe_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + '=' * (-len(value) % 4))


def _signing_key() -> bytes:
    return _read_secret('JWT_SECRET_FILE').encode('utf-8')


def issue_session(username: str, now: int | None = None) -> tuple[str, str]:
    issued_at = int(time.time()) if now is None else now
    csrf_token = secrets.token_urlsafe(32)
    header = _urlsafe_encode(b'{"alg":"HS256","typ":"JWT"}')
    claims = _urlsafe_encode(json.dumps(
        {'sub': username, 'iat': issued_at, 'exp': issued_at + SESSION_TTL, 'csrf': csrf_token},
        separators=(',', ':'),
    ).encode('utf-8'))
    signing_input = f'{header}.{claims}'
    signature = _urlsafe_encode(
        hmac.new(_signing_key(), signing_input.encode('ascii'), hashlib.sha256).digest()
    )
    return f'{signing_input}.{signature}', csrf_token


def verify_session(token: str, now: int | None = None) -> dict[str, Any] | None:
    try:
        header, claims, signature = token.split('.')
        header_data = json.loads(_urlsafe_decode(header))
        claims_data = json.loads(_urlsafe_decode(claims))
        signing_input = f'{header}.{claims}'
        expected = _urlsafe_encode(
            hmac.new(_signing_key(), signing_input.encode('ascii'), hashlib.sha256).digest()
        )
        current_time = int(time.time()) if now is None else now
        if (
            not isinstance(header_data, dict)
            or header_data != {'alg': 'HS256', 'typ': 'JWT'}
            or not isinstance(claims_data, dict)
            or not isinstance(claims_data.get('sub'), str)
            or not claims_data['sub']
            or type(claims_data.get('iat')) is not int
            or type(claims_data.get('exp')) is not int
            or claims_data['iat'] > current_time
            or claims_data['exp'] <= current_time
            or not isinstance(claims_data.get('csrf'), str)
            or not hmac.compare_digest(signature, expected)
        ):
            return None
        return claims_data
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError, RuntimeError):
        return None


def login(username: Any, password: Any) -> tuple[dict[str, Any], list[tuple[str, str]]] | None:
    expected_username = _read_secret('TOOL3D_AUTH_USERNAME_FILE')
    expected_password = _read_secret('TOOL3D_AUTH_PASSWORD_FILE')
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    valid_username = hmac.compare_digest(
        username.encode('utf-8'), expected_username.encode('utf-8')
    )
    valid_password = hmac.compare_digest(
        password.encode('utf-8'), expected_password.encode('utf-8')
    )
    if not (valid_username & valid_password):
        return None

    token, csrf_token = issue_session(username)
    cookie_options = f'Path=/; Max-Age={SESSION_TTL}; SameSite=Lax; Secure'
    cookies = [
        ('Set-Cookie', f'{SESSION_COOKIE}={token}; HttpOnly; {cookie_options}'),
        ('Set-Cookie', f'{CSRF_COOKIE}={csrf_token}; {cookie_options}'),
    ]
    return {'ok': True, 'csrf_token': csrf_token}, cookies


def _request_cookies(handler: Any) -> http.cookies.SimpleCookie[str]:
    cookies: http.cookies.SimpleCookie[str] = http.cookies.SimpleCookie()
    try:
        cookies.load(handler.headers.get('Cookie', ''))
    except http.cookies.CookieError:
        return http.cookies.SimpleCookie()
    return cookies


def _session(handler: Any) -> dict[str, Any] | None:
    token = _request_cookies(handler).get(SESSION_COOKIE)
    if token is None:
        return None
    return verify_session(token.value)


def _same_origin(handler: Any) -> bool:
    expected = _origin()
    origin = handler.headers.get('Origin')
    return isinstance(origin, str) and hmac.compare_digest(origin, expected)


def _drain_request_body(handler: Any) -> None:
    if handler.command not in UNSAFE_METHODS:
        return
    try:
        remaining = int(handler.headers.get('Content-Length', '0'))
    except ValueError:
        handler.close_connection = True
        return
    if remaining < 0 or remaining > MAX_DISCARD_BODY:
        handler.close_connection = True
        return
    while remaining:
        chunk = handler.rfile.read(min(65536, remaining))
        if not chunk:
            break
        remaining -= len(chunk)


def _reject(handler: Any, status: int, message: str) -> Any:
    _drain_request_body(handler)
    respond: Callable[..., Any] = getattr(handler, 'json', None) or handler._json
    return respond({'error': message}, status)


def authorization_error(handler: Any) -> tuple[int, str] | None:
    if not auth_required():
        return None

    path = urlsplit(handler.path).path
    method = handler.command
    public_paths = getattr(handler, 'AUTH_PUBLIC_PATHS', frozenset())
    origin = handler.headers.get('Origin')
    if origin is not None and not _same_origin(handler):
        return 403, 'Origin không hợp lệ'
    if path == HEALTH_PATH and method == 'GET':
        return None
    if method == 'GET' and path in public_paths:
        return None
    if path == LOGIN_PATH and method == 'POST':
        return None if _same_origin(handler) else (403, 'Origin không hợp lệ')

    session = _session(handler)
    if session is None:
        return 401, 'Cần đăng nhập'
    if method in UNSAFE_METHODS:
        cookies = _request_cookies(handler)
        csrf_cookie = cookies.get(CSRF_COOKIE)
        csrf_header = handler.headers.get('X-CSRF-Token', '')
        if (
            csrf_cookie is None
            or not hmac.compare_digest(csrf_cookie.value, session['csrf'])
            or not hmac.compare_digest(csrf_header, session['csrf'])
            or not _same_origin(handler)
        ):
            return 403, 'Yêu cầu CSRF không hợp lệ'
    return None


def protect(method: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(method)
    def wrapped(self: Any, *args: Any, **kwargs: Any) -> Any:
        error = authorization_error(self)
        if error is not None:
            return _reject(self, *error)
        return method(self, *args, **kwargs)

    return wrapped
