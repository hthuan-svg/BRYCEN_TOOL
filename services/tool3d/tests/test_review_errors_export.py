import csv
import datetime
import io
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

from review_errors import SessionErrorStore, identity


class ReviewErrorsExportTests(unittest.TestCase):
    def test_export_includes_xml_and_csv_with_comments_in_time_order(self):
        scene = {
            'name': 'scene-name',
            'since': '20250513_123456_123456_1234567890',
            'task': 'task-1',
            'frame_order': [1, 2],
        }
        data = {
            'version': 1,
            'identity': identity(scene),
            'revision': 1,
            'issues': [
                {
                    'id': '00000000-0000-4000-8000-000000000001',
                    'type': 'Repair',
                    'scope': 'all',
                    'target': {
                        'kind': 'object',
                        'id': '3',
                        'label': 'Car',
                        'center': [0, 0, 0],
                        'size': [1, 1, 1],
                        'rotation': [0, 0, 0],
                    },
                    'frames': [1, 2],
                    'fixed': [1, 2],
                    'approved': [],
                    'created_at': '2026-10-23T10:21:00+00:00',
                    'comments': [
                        {
                            'id': '00000000-0000-4000-8000-000000000011',
                            'at': '2026-10-23T10:21:00+00:00',
                            'actor': 'VN_C_MY_TRINH',
                            'text': 'lỗi, "cần sửa" & kiểm tra',
                        },
                        {
                            'id': '00000000-0000-4000-8000-000000000012',
                            'at': '2026-10-24T10:21:00+00:00',
                            'actor': 'Reviewer',
                            'text': 'đã cập nhật',
                        },
                        {
                            'id': '00000000-0000-4000-8000-000000000014',
                            'at': '2026-10-25T10:21:00+00:00',
                            'actor': 'VN_C_MY_TRINH',
                            'text': 'bổ sung',
                        },
                    ],
                    'history': [
                        {
                            'id': '00000000-0000-4000-8000-000000000021',
                            'actor': 'Reviewer',
                            'action': 'status',
                            'state': 'fixed',
                            'frames': [1, 2],
                            'fixed': True,
                            'at': '2026-10-26T05:54:00+00:00',
                        },
                    ],
                },
                {
                    'id': '00000000-0000-4000-8000-000000000002',
                    'type': 'Repair',
                    'scope': 'single',
                    'target': {
                        'kind': 'region',
                        'center': [0, 0, 0],
                        'size': [1, 1, 1],
                        'rotation': [0, 0, 0],
                    },
                    'frames': [1],
                    'fixed': [],
                    'approved': [],
                    'created_at': '2026-10-23T10:21:00+00:00',
                    'comments': [],
                    'history': [
                        {
                            'id': '00000000-0000-4000-8000-000000000023',
                            'actor': 'Reviewer',
                            'action': 'create',
                            'state': 'open',
                            'frames': [1],
                            'fixed': False,
                            'at': '2026-10-23T10:21:00+00:00',
                        },
                    ],
                },
                {
                    'id': '00000000-0000-4000-8000-000000000003',
                    'type': 'Repair',
                    'scope': 'single',
                    'target': {
                        'kind': 'object',
                        'id': '7',
                        'label': 'Car',
                        'center': [0, 0, 0],
                        'size': [1, 1, 1],
                        'rotation': [0, 0, 0],
                    },
                    'frames': [2],
                    'fixed': [],
                    'approved': [2],
                    'created_at': '2026-10-24T10:21:00+00:00',
                    'comments': [
                        {
                            'id': '00000000-0000-4000-8000-000000000013',
                            'at': '2026-10-25T10:26:00+00:00',
                            'actor': 'Approver',
                            'text': 'đã resolve',
                        },
                    ],
                    'history': [
                        {
                            'id': '00000000-0000-4000-8000-000000000022',
                            'actor': 'Approver',
                            'action': 'status',
                            'state': 'approved',
                            'frames': [2],
                            'fixed': False,
                            'at': '2026-10-26T06:00:00+00:00',
                        },
                    ],
                },
            ],
        }

        with tempfile.TemporaryDirectory() as temporary:
            store = SessionErrorStore(
                temporary, str(uuid.uuid4()), source_root=temporary)
            store.save(scene, data)
            csv_path = store._source_path(scene).with_suffix('.csv')
            self.assertTrue(csv_path.is_file())
            csv_bytes = csv_path.read_bytes()
            self.assertTrue(csv_bytes.startswith(b'\xef\xbb\xbf'))
            self.assertTrue(store._source_path(scene).is_file())
            result = store.export(scene)
            csv_path.unlink()
            store.get(scene)
            self.assertEqual(csv_path.read_bytes(), csv_bytes)
            self.assertEqual(store.flush_backups(), [])

        self.assertIn('<brycen-review-errors', result['xml'])
        self.assertTrue(result['filename'].endswith('_errors.xml'))

        csv_text = csv_bytes.decode('utf-8-sig')
        rows = list(csv.reader(io.StringIO(csv_text, newline='')))
        headers = [
            'Task Name', 'Status', 'Types', 'Content', 'Track Name',
            'Start Frame', 'End Frame', 'creatorName', 'Ngày Open',
            'Ngày Fixed', 'Ngày Resolved',
        ]
        self.assertEqual(rows[0], headers)
        self.assertEqual(len(rows), 5)
        self.assertEqual([row[3] for row in rows[1:]], [
            'lỗi, "cần sửa" & kiểm tra', 'đã cập nhật', 'bổ sung', 'đã resolve',
        ])
        row = rows[1]
        self.assertEqual(row[0], identity(scene)['since'])
        self.assertEqual(row[1:8], [
            'Fixed', 'Repair', 'lỗi, "cần sửa" & kiểm tra',
            'Car', '1', '2', 'VN_C_MY_TRINH',
        ])
        self.assertEqual(row[8], datetime.datetime.fromisoformat(
            '2026-10-23T10:21:00+00:00').astimezone().strftime('%d/%m/%Y %H:%M'))
        self.assertEqual(row[9], datetime.datetime.fromisoformat(
            '2026-10-26T05:54:00+00:00').astimezone().strftime('%d/%m/%Y %H:%M'))
        self.assertEqual(row[10], '')
        self.assertEqual(rows[4][1], 'Resolved')
        self.assertEqual(rows[4][5:7], ['2', '2'])
        self.assertEqual(rows[4][10], datetime.datetime.fromisoformat(
            '2026-10-26T06:00:00+00:00').astimezone().strftime('%d/%m/%Y %H:%M'))


if __name__ == '__main__':
    unittest.main()
