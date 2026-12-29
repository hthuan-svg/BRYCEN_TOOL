import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

import server


class ImportJobTests(unittest.TestCase):
    class ScanStopped(Exception):
        pass

    def wait_for_state(self, job_id, expected):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            with server.IMPORT_JOBS_LOCK:
                state = server.IMPORT_JOBS[job_id]['state']
            if state in expected:
                return state
            time.sleep(0.01)
        self.fail(f'Import job did not reach a terminal state: {job_id}')

    def remove_job(self, job_id):
        with server.IMPORT_JOBS_LOCK:
            server.IMPORT_JOBS.pop(job_id, None)

    def test_local_discovery_checks_cancellation_between_directories(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'nested').mkdir()
            checks = 0

            def stop_after_root():
                nonlocal checks
                checks += 1
                if checks == 2:
                    raise self.ScanStopped()

            with self.assertRaises(self.ScanStopped):
                server.layout.discover_local(root, check_cancel=stop_after_root)
            self.assertEqual(checks, 2)

    def test_import_scan_completes_in_background_and_returns_scenes(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(server.layout, 'discover', return_value=[]), \
                 patch.object(server, 'register', return_value=[{'id': 'scene-1'}]):
                job_id = server.start_import_job(root, read_only=False)
                self.addCleanup(self.remove_job, job_id)
                self.assertEqual(self.wait_for_state(job_id, {'done', 'failed'}), 'done')
                with server.IMPORT_JOBS_LOCK:
                    job = server.import_job_snapshot(server.IMPORT_JOBS[job_id])
                self.assertEqual(job['scenes'], [{'id': 'scene-1'}])

    def test_import_scan_can_be_cancelled_during_config_discovery(self):
        started = threading.Event()

        def wait_until_cancelled(path, check_cancel, progress):
            started.set()
            while True:
                check_cancel()
                time.sleep(0.005)

        with tempfile.TemporaryDirectory() as root:
            with patch.object(server.layout, 'discover', return_value=None), \
                 patch.object(server.input_layout, 'create_missing_configs',
                              side_effect=wait_until_cancelled):
                job_id = server.start_import_job(root, read_only=False)
                self.addCleanup(self.remove_job, job_id)
                self.assertTrue(started.wait(2), 'Config discovery did not start')
                self.assertEqual(server.cancel_import_job(job_id), {'ok': True})
                self.assertEqual(self.wait_for_state(job_id, {'cancelled', 'failed'}), 'cancelled')


if __name__ == '__main__':
    unittest.main()
