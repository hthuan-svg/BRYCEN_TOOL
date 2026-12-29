import sys
import tempfile
import time
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'core'))

from scene_lock import SceneLockManager


class SceneLockTests(unittest.TestCase):
    def test_default_lease_tolerates_long_pause_without_losing_edit_permission(self):
        now = [1000.0]
        manager = SceneLockManager(clock=lambda: now[0])
        with tempfile.TemporaryDirectory() as root:
            acquired = manager.acquire(root, 'tab-token', 'VN_A · Test')
            self.assertTrue(acquired['editable'])

            now[0] += 3 * 60
            manager.heartbeat(root, 'tab-token')
            self.assertTrue(manager.require(root, 'tab-token') is None)

    def test_expired_lease_is_still_recoverable_after_thirty_minutes(self):
        manager = SceneLockManager()
        with tempfile.TemporaryDirectory() as root:
            manager.acquire(root, 'old-token', 'VN_A · Old')
            lock_path = manager.lock_path(root)
            stale_time = time.time() - 30 * 60 - 1
            lock_path.touch()
            import os
            os.utime(lock_path, (stale_time, stale_time))

            acquired = manager.acquire(root, 'new-token', 'VN_C · New')

            self.assertTrue(acquired['editable'])


if __name__ == '__main__':
    unittest.main()
