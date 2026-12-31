"""Local-only HTTP server for the read-only scene status dashboard."""
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import urllib.parse

import auth
from core.scene_status_manager import (
    scene_status_account_stats,
    scene_status_detail,
    scene_status_overview,
)


ROOT = Path(__file__).resolve().parent.parent


class StatusManagerHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, workspace, app_lifetime=None):
        self.workspace = Path(workspace).resolve()
        self.app_lifetime = app_lifetime
        super().__init__(address, partial(StatusManagerHandler, workspace=self.workspace))


class StatusManagerHandler(BaseHTTPRequestHandler):
    AUTH_PUBLIC_PATHS = frozenset((
        '/', '/status-manager.css', '/status-manager.js', '/app-lifetime.js',
    ))

    def __init__(self, *args, workspace, **kwargs):
        self.workspace = workspace
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        pass

    def _json(self, data, code=200, headers=()):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, content_type):
        if not path.is_file():
            return self._json({'error': 'Không tìm thấy'}, 404)
        body = path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(body)

    @auth.protect
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        try:
            if url.path == '/':
                return self._file(ROOT / 'static' / 'status-manager.html', 'text/html; charset=utf-8')
            if url.path == '/status-manager.css':
                return self._file(ROOT / 'static' / 'status-manager.css', 'text/css; charset=utf-8')
            if url.path == '/status-manager.js':
                return self._file(ROOT / 'static' / 'status-manager.js', 'text/javascript; charset=utf-8')
            if url.path == '/app-lifetime.js':
                return self._file(ROOT / 'static' / 'app-lifetime.js', 'text/javascript; charset=utf-8')
            if url.path == '/api/status-manager':
                return self._json(scene_status_overview(self.workspace))
            if url.path == '/api/status-manager/accounts':
                query = urllib.parse.parse_qs(url.query)
                selected_date = query.get('date', [''])[0]
                return self._json(scene_status_account_stats(self.workspace, selected_date))
            if url.path == '/api/status-manager/scene':
                query = urllib.parse.parse_qs(url.query)
                key = query.get('key', [''])[0]
                return self._json(scene_status_detail(self.workspace, key))
            return self._json({'error': 'Không tìm thấy'}, 404)
        except ValueError as error:
            return self._json({'error': str(error)}, 400)
        except OSError as error:
            return self._json({'error': str(error)}, 500)

    @auth.protect
    def do_POST(self):
        if urllib.parse.urlsplit(self.path).path != '/api/app-lifetime':
            return self._json({'error': 'Không tìm thấy'}, 404)
        origin = self.headers.get('Origin')
        if not auth.auth_required() and origin and urllib.parse.urlsplit(origin).netloc != self.headers.get('Host'):
            return self._json({'error': 'Origin không hợp lệ'}, 403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 1 or length > 4096:
                raise ValueError('Yêu cầu phiên trình duyệt không hợp lệ')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('Yêu cầu phiên trình duyệt không hợp lệ')
            if self.server.app_lifetime is None:
                return self._json({'ok': True, 'managed': False})
            return self._json(self.server.app_lifetime.event(data.get('page'), data.get('action')))
        except ValueError as error:
            return self._json({'error': str(error)}, 400)
