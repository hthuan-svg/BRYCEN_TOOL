import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from core.app_lifetime import AppLifetime


class AppLifetimeTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.lifetime = AppLifetime(
            enabled=True,
            clock=lambda: self.now,
            close_grace=12,
            stale_after=180,
            startup_grace=0,
        )

    def test_explicit_disconnect_stops_after_close_grace(self):
        self.lifetime.event('page-1', 'connect')
        self.now = 1
        self.lifetime.event('page-1', 'disconnect')
        self.now = 12
        self.assertFalse(self.lifetime.should_stop())
        self.now = 13
        self.assertTrue(self.lifetime.should_stop())

    def test_stale_page_is_reaped_then_server_stops_after_grace(self):
        self.lifetime.event('page-1', 'connect')
        self.now = 179
        self.assertFalse(self.lifetime.should_stop())
        self.now = 180
        self.assertFalse(self.lifetime.should_stop())
        self.assertEqual(self.lifetime.pages, {})
        self.now = 192
        self.assertTrue(self.lifetime.should_stop())

    def test_heartbeat_reconnects_page_during_close_grace(self):
        self.lifetime.event('page-1', 'connect')
        self.now = 180
        self.assertFalse(self.lifetime.should_stop())
        self.now = 185
        self.lifetime.event('page-1', 'ping')
        self.now = 197
        self.assertFalse(self.lifetime.should_stop())
        self.assertIn('page-1', self.lifetime.pages)

    def test_default_close_grace_is_short_for_browser_exit(self):
        lifetime = AppLifetime(enabled=True, clock=lambda: 0, startup_grace=0)
        self.assertEqual(lifetime.close_grace, 2)

    def test_pagehide_disconnect_does_not_wait_for_initial_connect_response(self):
        source = (PROJECT_ROOT / 'static' / 'app-lifetime.js').read_text(encoding='utf8')
        pagehide = source.split("root.addEventListener('pagehide'", 1)[1].split(
            "root.addEventListener('pageshow'", 1,
        )[0]
        self.assertNotIn('if(!connected)return', pagehide)


if __name__ == '__main__':
    unittest.main()
