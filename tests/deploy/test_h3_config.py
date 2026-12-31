"""Static checks for the Tool3D H3 container and production Compose service."""

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / 'deploy' / 'docker-compose.prod.yml'
DOCKERFILE = ROOT / 'services' / 'tool3d' / 'Dockerfile'
SECRET_NAMES = {
    'tool3d_auth_username',
    'tool3d_auth_password',
    'tool3d_jwt_secret',
}


class _ComposeLoader(yaml.SafeLoader):
    pass


def _construct_override(loader, node):
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    return loader.construct_mapping(node, deep=True)


def _construct_reset(loader, node):
    return None


_ComposeLoader.add_constructor('!override', _construct_override)
_ComposeLoader.add_constructor('!reset', _construct_reset)


def load_compose():
    return yaml.load(COMPOSE.read_text(encoding='utf-8'), Loader=_ComposeLoader)


class H3ConfigTest(unittest.TestCase):
    def test_tool3d_is_declared_after_traefik_without_published_port(self):
        services = load_compose()['services']

        if 'tool3d' not in services:
            self.fail('H3 Tool3D service is not configured')
        service_order = list(services)
        self.assertEqual(service_order.index('tool3d'), service_order.index('traefik') + 1)
        self.assertNotIn('ports', services['tool3d'])
        self.assertIn('cvat', services['tool3d'].get('networks', []))
        self.assertEqual(services['tool3d']['restart'], 'unless-stopped')
        document = load_compose()
        service = services['tool3d']
        self.assertIn('healthcheck', service)
        self.assertIn('tool3d_data', document['volumes'])
        self.assertTrue(any('tool3d_data' in str(volume) for volume in service['volumes']))
        self.assertFalse(any(str(volume).startswith('.') or str(volume).startswith('/') for volume in service['volumes']))
        self.assertIn('json-file', service['logging']['driver'])
        self.assertEqual(service['logging']['options']['max-file'], '5')
        self.assertIn('limits', service['deploy']['resources'])
        self.assertIn('TOOL3D_ALLOWED_ORIGIN', service['environment'])
        self.assertIn('TOOL3D_AUTH_REQUIRED', service['environment'])

    def test_tool3d_mounts_authentication_secrets_and_requires_signing_key(self):
        document = load_compose()
        service = document['services'].get('tool3d')
        self.assertIsNotNone(service)
        self.assertEqual(set(service['secrets']), SECRET_NAMES)
        self.assertEqual(set(document['secrets']), SECRET_NAMES)
        self.assertEqual(service['environment']['TOOL3D_AUTH_REQUIRED'], '1')
        self.assertIn('JWT_SECRET_FILE', service['environment'])
        self.assertIn('/run/secrets/tool3d_jwt_secret', service['environment']['JWT_SECRET_FILE'])
        self.assertIn('/run/secrets/tool3d_auth_username', service['environment']['TOOL3D_AUTH_USERNAME_FILE'])
        self.assertIn('/run/secrets/tool3d_auth_password', service['environment']['TOOL3D_AUTH_PASSWORD_FILE'])

    def test_tool3d_image_runs_non_root_with_healthcheck(self):
        self.assertTrue(DOCKERFILE.is_file(), 'Tool3D Dockerfile is missing')
        text = DOCKERFILE.read_text(encoding='utf-8')
        users = re.findall(r'^USER\s+(\S+)', text, flags=re.MULTILINE)
        self.assertTrue(users)
        self.assertNotEqual(users[-1].split(':', 1)[0], 'root')
        self.assertRegex(text, r'(?m)^HEALTHCHECK\s+')
        self.assertRegex(text, r'(?m)^FROM\s+python:[^\s]+@sha256:[0-9a-f]{64}')
        self.assertRegex(text, r'(?m)^COPY\s+')
        self.assertIn('PYTHONPATH=', text)

    def test_build_context_excludes_the_populated_tool3d_workspace(self):
        ignore = ROOT / 'services' / 'tool3d' / '.dockerignore'
        self.assertTrue(ignore.is_file(), 'Tool3D Docker ignore file is missing')
        self.assertIn('workspace/', ignore.read_text(encoding='utf-8'))

    def test_secret_initializer_does_not_overwrite_existing_secrets_or_env(self):
        script = ROOT / 'deploy' / 'init-tool3d-secrets.sh'
        self.assertTrue(script.is_file(), 'Tool3D secret initializer is missing')
        text = script.read_text(encoding='utf-8')

        self.assertIn('tool3d_auth_username', text)
        self.assertIn('tool3d_auth_password', text)
        self.assertIn('tool3d_jwt_secret', text)
        self.assertIn('umask 077', text)
        self.assertIn('read -r -s', text)
        self.assertRegex(text, r'(?i)refus.{0,40}overwrit')
        self.assertNotIn('deploy/.env', text)


if __name__ == '__main__':
    unittest.main()
