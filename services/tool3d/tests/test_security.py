import atexit
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from http.cookies import SimpleCookie

PROJECT_ROOT = Path(__file__).resolve().parents[3]
TOOL_ROOT = PROJECT_ROOT / 'services' / 'tool3d'
TEST_PARENT = Path(os.environ.get('LOCALAPPDATA', tempfile.gettempdir())) / 'Temp' / 'opencode'
TEST_PARENT.mkdir(parents=True, exist_ok=True)
TEST_ROOT = Path(tempfile.mkdtemp(prefix='tool3d-h3-security-', dir=TEST_PARENT))
atexit.register(shutil.rmtree, TEST_ROOT, ignore_errors=True)

# Keep server import and all runtime files outside the populated project workspace.
PREVIOUS_WORKSPACE = os.environ.get('BRYCEN_BPO3D_HOME')
os.environ['BRYCEN_BPO3D_HOME'] = str(TEST_ROOT / 'workspace')
SECRET_DIR = TEST_ROOT / 'secrets'
SECRET_DIR.mkdir()
TEST_USERNAME = 'h3-test-user'
TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SIGNING_KEY = secrets.token_urlsafe(48)
for filename, value in (
    ('username', TEST_USERNAME),
    ('password', TEST_PASSWORD),
    ('jwt-secret', TEST_SIGNING_KEY),
):
    (SECRET_DIR / filename).write_text(value, encoding='utf-8')
sys.path.insert(0, str(TOOL_ROOT))
sys.path.insert(0, str(TOOL_ROOT / 'app'))

import auth
import server
from status_manager_server import StatusManagerHTTPServer

if PREVIOUS_WORKSPACE is None:
    os.environ.pop('BRYCEN_BPO3D_HOME', None)
else:
    os.environ['BRYCEN_BPO3D_HOME'] = PREVIOUS_WORKSPACE

AUTH_ENV = {
    'BRYCEN_BPO3D_HOME': str(TEST_ROOT / 'workspace'),
    'TOOL3D_AUTH_REQUIRED': '1',
    'TOOL3D_AUTH_USERNAME_FILE': str(SECRET_DIR / 'username'),
    'TOOL3D_AUTH_PASSWORD_FILE': str(SECRET_DIR / 'password'),
    'JWT_SECRET_FILE': str(SECRET_DIR / 'jwt-secret'),
    'TOOL3D_ALLOWED_ORIGIN': 'https://tool3d.test',
}


class Tool3dSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_auth_env = {name: os.environ.get(name) for name in AUTH_ENV}
        cls.previous_workspace = server.WORK
        server.WORK = TEST_ROOT / 'workspace'
        server.WORK.mkdir(parents=True, exist_ok=True)
        os.environ.update(AUTH_ENV)
        cls.main_server = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.status_server = StatusManagerHTTPServer(
            ('127.0.0.1', 0), TEST_ROOT / 'status-workspace'
        )
        cls.threads = [
            threading.Thread(target=item.serve_forever, daemon=True)
            for item in (cls.main_server, cls.status_server)
        ]
        for thread in cls.threads:
            thread.start()
        cls.main_url = f'http://127.0.0.1:{cls.main_server.server_port}'
        cls.status_url = f'http://127.0.0.1:{cls.status_server.server_port}'

    @classmethod
    def tearDownClass(cls):
        for item in (cls.main_server, cls.status_server):
            item.shutdown()
            item.server_close()
        for thread in cls.threads:
            thread.join()
        for name, value in cls.previous_auth_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        server.WORK = cls.previous_workspace

    def request(self, base_url, path, method='GET', payload=None, headers=None):
        request_headers = dict(headers or {})
        request_headers.setdefault('Host', 'tool3d.test')
        body = None
        if payload is not None:
            body = json.dumps(payload).encode('utf-8')
            request_headers['Content-Type'] = 'application/json'
        request = urllib.request.Request(
            base_url + path, data=body, headers=request_headers, method=method
        )
        try:
            with urllib.request.urlopen(request) as response:
                raw = response.read()
                return response.status, response.headers, raw
        except urllib.error.HTTPError as error:
            try:
                response_body = error.read()
            except ConnectionResetError:
                response_body = b'<connection reset before response body>'
            return error.code, error.headers, response_body

    def login(self, username=TEST_USERNAME, password=TEST_PASSWORD):
        status, headers, body = self.request(
            self.main_url,
            '/api/auth/login',
            method='POST',
            payload={'username': username, 'password': password},
            headers={'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN']},
        )
        self.assertEqual(status, 200, body.decode('utf-8', errors='replace'))
        cookies = SimpleCookie()
        for value in headers.get_all('Set-Cookie', []):
            cookies.load(value)
        self.assertIn('tool3d_session', cookies)
        self.assertTrue(cookies['tool3d_session']['httponly'])
        self.assertTrue(cookies['tool3d_session']['secure'])
        self.assertEqual(cookies['tool3d_session']['samesite'], 'Lax')
        self.assertTrue(cookies['tool3d_csrf']['secure'])
        data = json.loads(body)
        self.assertTrue(data.get('csrf_token'))
        cookie_header = '; '.join(
            f'{name}={cookie.value}' for name, cookie in cookies.items()
        )
        return cookie_header, data['csrf_token'], cookies['tool3d_session'].value

    def test_http_handlers_use_the_fake_test_workspace(self):
        self.assertEqual(server.WORK, TEST_ROOT / 'workspace')

    def test_auth_configuration_requires_each_production_secret(self):
        previous = {name: os.environ.get(name) for name in AUTH_ENV}
        try:
            for name in (
                'TOOL3D_AUTH_USERNAME_FILE', 'TOOL3D_AUTH_PASSWORD_FILE',
                'JWT_SECRET_FILE', 'TOOL3D_ALLOWED_ORIGIN',
            ):
                os.environ.update(AUTH_ENV)
                os.environ.pop(name)
                with self.subTest(variable=name), self.assertRaises(RuntimeError):
                    auth.validate_configuration()
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

    def test_health_is_public_without_wildcard_cors(self):
        status, headers, body = self.request(self.main_url, '/health')

        self.assertEqual(status, 200, body.decode('utf-8', errors='replace'))
        self.assertNotEqual(headers.get('Access-Control-Allow-Origin'), '*')

    def test_login_gate_is_available_before_protected_startup_calls(self):
        status, _, body = self.request(self.main_url, '/')

        self.assertEqual(status, 200)
        if b'id="tool3dLoginDialog"' not in body:
            self.fail('Tool3D login gate is missing from the app shell')

    def test_server_folder_browse_buttons_are_removed(self):
        _, _, body = self.request(self.main_url, '/')

        self.assertNotIn(b'id="browseInput"', body)
        self.assertNotIn(b'id="browseOutput"', body)

    def test_login_bootstrap_assets_are_public_without_exposing_credentials(self):
        for path in ('/', '/app.js', '/auth-config.js'):
            with self.subTest(path=path):
                status, _, body = self.request(self.main_url, path)
                self.assertEqual(status, 200)
                self.assertNotIn(TEST_PASSWORD.encode(), body)
                self.assertNotIn(TEST_SIGNING_KEY.encode(), body)

    def test_api_and_asset_data_require_a_session(self):
        for path in ('/api/ontology', '/asset/not-a-real-asset'):
            with self.subTest(path=path):
                status, _, _ = self.request(self.main_url, path)
                self.assertEqual(status, 401)

    def test_registered_asset_content_requires_a_session(self):
        asset = TEST_ROOT / 'known-asset.bin'
        asset.write_bytes(b'h3-fake-asset-content')
        key = 'h3-test-asset'
        server.FILES[key] = asset
        try:
            self.assertEqual(self.request(self.main_url, f'/asset/{key}')[0], 401)
            cookie, _, _ = self.login()
            status, _, body = self.request(
                self.main_url, f'/asset/{key}', headers={'Cookie': cookie}
            )
            self.assertEqual(status, 200)
            self.assertEqual(body, b'h3-fake-asset-content')
        finally:
            server.FILES.pop(key, None)
            asset.unlink(missing_ok=True)

    def test_unauthenticated_mutation_is_rejected_without_resetting_response(self):
        status, _, body = self.request(
            self.main_url,
            '/api/operator-account',
            method='POST',
            payload={'location': 'VN_A', 'name': 'Unauthenticated'},
            headers={'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN']},
        )

        self.assertEqual(status, 401)
        self.assertTrue(json.loads(body)['error'])

    def test_login_rejects_negative_content_length_without_waiting_for_eof(self):
        client = socket.create_connection(('127.0.0.1', self.main_server.server_port))
        client.settimeout(1)
        client.sendall(
            b'POST /api/auth/login HTTP/1.1\r\n'
            b'Host: tool3d.test\r\n'
            b'Origin: https://tool3d.test\r\n'
            b'Content-Length: -1\r\n'
            b'Connection: close\r\n\r\n'
        )
        try:
            response = client.recv(1024)
        except socket.timeout:
            response = b''
        finally:
            client.close()

        self.assertIn(b'400 Bad Request', response)

    def test_invalid_credentials_cannot_create_a_session(self):
        status, _, _ = self.request(
            self.main_url,
            '/api/auth/login',
            method='POST',
            payload={'username': TEST_USERNAME, 'password': 'wrong-password'},
            headers={'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN']},
        )

        self.assertEqual(status, 401)

    def test_cross_origin_login_is_rejected(self):
        status, _, body = self.request(
            self.main_url,
            '/api/auth/login',
            method='POST',
            payload={'username': TEST_USERNAME, 'password': TEST_PASSWORD},
            headers={'Origin': 'https://attacker.example'},
        )

        self.assertEqual(status, 403)
        self.assertNotEqual(body, b'<connection reset before response body>')

    def test_login_rejects_an_origin_that_is_not_an_exact_match(self):
        status, _, _ = self.request(
            self.main_url,
            '/api/auth/login',
            method='POST',
            payload={'username': TEST_USERNAME, 'password': TEST_PASSWORD},
            headers={'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'] + '/'},
        )

        self.assertEqual(status, 403)

    def test_mutations_require_csrf_and_valid_origin(self):
        cookie, csrf_token, _ = self.login()
        payload = {'location': 'VN_A', 'name': 'H3 Test'}
        status_without_csrf, _, _ = self.request(
            self.main_url,
            '/api/operator-account',
            method='POST',
            payload=payload,
            headers={
                'Cookie': cookie,
                'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
            },
        )
        status_with_wrong_origin, _, _ = self.request(
            self.main_url,
            '/api/operator-account',
            method='POST',
            payload=payload,
            headers={
                'Cookie': cookie,
                'Origin': 'https://attacker.example',
                'X-CSRF-Token': csrf_token,
            },
        )
        status_valid, _, _ = self.request(
            self.main_url,
            '/api/operator-account',
            method='POST',
            payload=payload,
            headers={
                'Cookie': cookie,
                'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
                'X-CSRF-Token': csrf_token,
            },
        )

        self.assertEqual(status_without_csrf, 403)
        self.assertEqual(status_with_wrong_origin, 403)
        self.assertEqual(status_valid, 200)

    def test_expired_and_tampered_sessions_cannot_read_or_write_api_data(self):
        _, csrf_token, token = self.login()
        header, payload, _ = token.split('.')
        claims = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
        claims['exp'] = 1
        encoded_claims = base64.urlsafe_b64encode(
            json.dumps(claims, separators=(',', ':')).encode('utf-8')
        ).decode('ascii').rstrip('=')
        unsigned = f'{header}.{encoded_claims}'
        signature = base64.urlsafe_b64encode(
            hmac.new(TEST_SIGNING_KEY.encode(), unsigned.encode(), hashlib.sha256).digest()
        ).decode('ascii').rstrip('=')
        expired_token = f'{unsigned}.{signature}'
        tampered_token = token[:-8] + ('a' if token[-8] != 'a' else 'b') + token[-7:]

        for candidate in (expired_token, tampered_token):
            with self.subTest(token=candidate[:16]):
                status, _, _ = self.request(
                    self.main_url,
                    '/api/ontology',
                    headers={'Cookie': f'tool3d_session={candidate}'},
                )
                self.assertEqual(status, 401)
                write_status, _, _ = self.request(
                    self.main_url,
                    '/api/operator-account',
                    method='POST',
                    payload={'location': 'VN_A', 'name': 'Expired Session'},
                    headers={
                        'Cookie': f'tool3d_session={candidate}; tool3d_csrf={csrf_token}',
                        'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
                        'X-CSRF-Token': csrf_token,
                    },
                )
                self.assertEqual(write_status, 401)

    def test_malformed_session_cannot_read_or_write_api_data(self):
        headers = {
            'Cookie': 'tool3d_session=malformed; tool3d_csrf=test-csrf',
            'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
            'X-CSRF-Token': 'test-csrf',
        }

        self.assertEqual(self.request(self.main_url, '/api/ontology', headers=headers)[0], 401)
        self.assertEqual(
            self.request(
                self.main_url,
                '/api/operator-account',
                method='POST',
                payload={'location': 'VN_A', 'name': 'Malformed Session'},
                headers=headers,
            )[0],
            401,
        )

    def test_server_browsing_and_direct_uploads_are_unavailable(self):
        cookie, csrf_token, _ = self.login()
        headers = {
            'Cookie': cookie,
            'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
            'X-CSRF-Token': csrf_token,
        }
        for path in (
            '/api/browse', '/uploads/private.json', '/uploads/%2e%2e/app/server.py',
            '/uploads/%2e%2e%5capp%5cserver.py', '/uploads/%252e%252e%252fapp%252fserver.py',
        ):
            with self.subTest(path=path):
                status, _, _ = self.request(
                    self.main_url,
                    path,
                    method='POST' if path == '/api/browse' else 'GET',
                    payload={} if path == '/api/browse' else None,
                    headers=headers,
                )
                self.assertEqual(status, 404)

    def test_status_manager_data_requires_the_same_session(self):
        status, _, _ = self.request(self.status_url, '/api/status-manager')
        self.assertEqual(status, 401)

        cookie, csrf_token, _ = self.login()
        status_with_session, _, _ = self.request(
            self.status_url,
            '/api/status-manager',
            headers={'Cookie': cookie},
        )
        status_without_csrf, _, _ = self.request(
            self.status_url,
            '/api/app-lifetime',
            method='POST',
            payload={'page': 'h3-test', 'action': 'connect'},
            headers={
                'Cookie': cookie,
                'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
            },
        )
        status_with_csrf, _, _ = self.request(
            self.status_url,
            '/api/app-lifetime',
            method='POST',
            payload={'page': 'h3-test', 'action': 'connect'},
            headers={
                'Cookie': cookie,
                'Origin': os.environ['TOOL3D_ALLOWED_ORIGIN'],
                'X-CSRF-Token': csrf_token,
            },
        )

        self.assertEqual(status_with_session, 200)
        self.assertEqual(status_without_csrf, 403)
        self.assertEqual(status_with_csrf, 200)


if __name__ == '__main__':
    unittest.main()
