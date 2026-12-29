import json
import sys
import threading
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

from core.app_lifetime import AppLifetime
from core.scene_status import SceneStatusStore
from core.scene_status_manager import (
    scene_status_account_stats,
    scene_status_detail,
    scene_status_overview,
)
from status_manager_server import StatusManagerHTTPServer
from review_error_storage import file_lock


class SceneStatusManagerTests(unittest.TestCase):
    def test_overview_merges_review_copies_and_prefers_latest_status_per_id(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            scene_root = Path(temporary) / 'scene'
            store = SceneStatusStore(
                scene_root, 'Scene A', workspace=workspace, review_key='a' * 64,
            )
            store.mark_many(['1'], 'A', 'set', account_location='VN_A', target_status='A_Done')
            store.mark_many(['2'], 'C', 'set', account_location='VN_C', target_status='C_Done')
            store.mark_many(['3'], 'SC', 'set', account_location='VN_SC', target_status='PASS')
            store.mark_many(['4'], 'A', 'set', account_location='VN_A', target_status='A')

            other_copy = SceneStatusStore(
                scene_root, 'Scene A', workspace=workspace, review_key='b' * 64,
            )
            other_copy.mark_many(['1'], 'A', 'set', account_location='VN_A', target_status='A')
            other_copy.mark_many(['5'], 'A', 'set', account_location='VN_A', target_status='A_Done')

            overview = scene_status_overview(workspace)

            self.assertEqual(overview['totals'], {
                'scene_count': 1, 'total_ids': 5, 'a_done': 3,
                'c_done': 2, 'sc_done': 1, 'pass': 1,
            })
            self.assertEqual(overview['scenes'][0]['name'], 'Scene A')
            self.assertEqual(overview['scenes'][0]['copies'], 2)

            detail = scene_status_detail(workspace, overview['scenes'][0]['key'])
            self.assertEqual(detail['name'], 'Scene A')
            self.assertEqual([row['id'] for row in detail['statuses']], ['1', '2', '3', '4', '5'])
            self.assertEqual(detail['statuses'][0]['status'], 'A')
            self.assertEqual(detail['statuses'][0]['source_review_key'], 'b' * 64)
            self.assertEqual(detail['statuses'][2]['status'], 'PASS')
            self.assertTrue(detail['statuses'][2]['SC_date'])
            self.assertEqual(detail['statuses'][2]['SC_account'], '')

    def test_blank_synced_ids_are_visible_in_status_dashboard(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            store = SceneStatusStore(
                Path(temporary) / 'scene', 'Scene A',
                workspace=workspace, review_key='a' * 64,
            )
            store.sync_identifiers(['12'])
            store.sync_tag_counts({'12': {'Car': 2, 'Pedestrian': 1}})

            overview = scene_status_overview(workspace)

            self.assertEqual(overview['totals']['total_ids'], 1)
            self.assertEqual(overview['totals']['a_done'], 0)
            detail = scene_status_detail(workspace, overview['scenes'][0]['key'])
            self.assertEqual(detail['statuses'][0]['id'], '12')
            self.assertEqual(detail['statuses'][0]['status'], '')
            self.assertEqual(detail['tag_classes'], ['Car', 'Pedestrian'])
            self.assertTrue(detail['statuses'][0]['tag_counts_available'])
            self.assertEqual(detail['statuses'][0]['tag_counts'], {'Car': 2, 'Pedestrian': 1})
            self.assertEqual(detail['statuses'][0]['tag_total'], 3)
            self.assertEqual(detail['statuses'][0]['class_name'], 'Car, Pedestrian')

    def test_invalid_files_are_reported_and_scene_keys_cannot_escape_status_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            bad_file = workspace / 'scene_status' / 'Broken_01' / 'bpo3d_scene_status.txt'
            bad_file.parent.mkdir(parents=True)
            bad_file.write_text('not a status header\n', encoding='utf8')

            overview = scene_status_overview(workspace)

            self.assertEqual(overview['totals']['scene_count'], 1)
            self.assertEqual(overview['scenes'][0]['total_ids'], 0)
            self.assertIn('không hợp lệ', overview['scenes'][0]['error'])
            with self.assertRaises(ValueError):
                scene_status_detail(workspace, '..')
            with self.assertRaises(ValueError):
                scene_status_detail(workspace, '../outside')

    def test_account_stats_count_stage_confirmations_by_date_and_actor(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            store = SceneStatusStore(
                Path(temporary) / 'scene', 'Scene A',
                workspace=workspace, review_key='a' * 64,
            )
            statuses = {
                '1': store._row({
                    'A': 'A_Done', 'A_account': 'VN_A · Lan',
                    'A_date_1': '2026-12-20', 'A_date_2': '2026-12-28',
                    'C': 'C_Done', 'C_account': 'VN_C · Linh', 'C_date': '2026-12-28',
                    'status': 'C_Done',
                }),
                '2': store._row({'A': 'A_Done', 'A_date': '2026-12-28', 'status': 'A_Done'}),
                '3': store._row({
                    'SC': 'SC_Done', 'SC_account': 'VN_SC · An',
                    'SC_date': '2026-12-27', 'status': 'PASS',
                }),
                '4': store._row({'A': 'A_Done', 'A_account': 'VN_A · Lan', 'status': 'A_Done'}),
            }
            with file_lock(store.path):
                store._write_unlocked(statuses)

            daily = scene_status_account_stats(workspace, '2026-12-28')

            self.assertEqual(daily['totals'], {
                'account_count': 3, 'scene_count': 1, 'unique_ids': 2,
                'a_done': 2, 'c_done': 1, 'sc_done': 0, 'confirmations': 3,
            })
            account_counts = {row['account']: row for row in daily['accounts']}
            self.assertEqual(account_counts['VN_A · Lan']['a_done'], 1)
            self.assertEqual(account_counts['VN_C · Linh']['c_done'], 1)
            self.assertEqual(account_counts['Không rõ account']['a_done'], 1)
            self.assertEqual(len(daily['details']), 3)

            earlier = scene_status_account_stats(workspace, '2026-12-27')
            self.assertEqual(earlier['totals']['sc_done'], 1)
            self.assertEqual(earlier['accounts'][0]['account'], 'VN_SC · An')
            first_completion = scene_status_account_stats(workspace, '2026-12-20')
            self.assertEqual(first_completion['totals']['a_done'], 0)
            with self.assertRaises(ValueError):
                scene_status_account_stats(workspace, '2026-02-30')

    def test_local_http_server_serves_dashboard_and_aggregated_api(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            store = SceneStatusStore(
                Path(temporary) / 'scene', 'Scene A',
                workspace=workspace, review_key='a' * 64,
            )
            store.mark_many(['10'], 'A', 'set', account_location='VN_A', target_status='A_Done')
            store.sync_tag_counts({'10': {'Car': 2}})
            lifetime = AppLifetime(enabled=True)
            server = StatusManagerHTTPServer(('127.0.0.1', 0), workspace, lifetime)
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                base_url = f'http://127.0.0.1:{server.server_port}'
                with urlopen(base_url + '/') as response:
                    self.assertIn('Quản lý trạng thái Scene', response.read().decode('utf-8'))
                with urlopen(base_url + '/app-lifetime.js') as response:
                    self.assertIn('AppLifetime', response.read().decode('utf-8'))
                request = Request(
                    base_url + '/api/app-lifetime',
                    data=json.dumps({'page': 'status-dashboard', 'action': 'connect'}).encode('utf-8'),
                    headers={'Content-Type': 'application/json'},
                    method='POST',
                )
                with urlopen(request) as response:
                    self.assertTrue(json.load(response)['managed'])
                with urlopen(base_url + '/api/status-manager') as response:
                    overview = json.load(response)
                self.assertEqual(overview['totals']['scene_count'], 1)
                self.assertEqual(overview['totals']['a_done'], 1)
                scene_key = overview['scenes'][0]['key']
                with urlopen(base_url + f'/api/status-manager/scene?key={scene_key}') as response:
                    detail = json.load(response)
                self.assertEqual(detail['tag_classes'], ['Car'])
                self.assertEqual(detail['statuses'][0]['tag_total'], 2)
                selected_date = store.audit_state()['statuses']['10']['A_date']
                with urlopen(base_url + f'/api/status-manager/accounts?date={selected_date}') as response:
                    daily = json.load(response)
                self.assertEqual(daily['totals']['a_done'], 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()
