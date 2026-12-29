import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

from core.work_info import WorkInfo


class WorkInfoSceneFilenameTests(unittest.TestCase):
    def test_text_export_uses_sanitized_scene_name(self):
        with tempfile.TemporaryDirectory() as temporary:
            info = WorkInfo(temporary, 'Scene: 20261225/Task 1')
            self.assertEqual(
                info.text_path,
                Path(temporary) / '00.Data' / 'bpo3d_work_info_Scene_ 20261225_Task 1.txt',
            )
            config = {'day_boundary': '15:00', 'boundary_minutes': 900}
            with patch('core.work_info.load_config', return_value=config):
                info._save({'sessions': {}, 'tags': {}, 'review': {}, 'legacy': []})
            self.assertTrue(info.text_path.is_file())

    def test_generic_output_text_is_migrated_to_scene_named_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary) / '00.Data'
            data_root.mkdir()
            (data_root / 'bpo3d_work_info.json').write_text('{}', encoding='utf8')
            old_path = data_root / 'bpo3d_work_info.txt'
            old_path.write_text('existing report', encoding='utf8')
            info = WorkInfo(temporary, 'scene-42')

            info._migrate_legacy()

            self.assertEqual(info.text_path.read_text('utf8'), 'existing report')
            self.assertFalse(old_path.exists())

    def test_text_without_work_info_json_is_left_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary) / '00.Data'
            data_root.mkdir()
            old_path = data_root / 'bpo3d_work_info.txt'
            old_path.write_text('existing report', encoding='utf8')
            info = WorkInfo(temporary, 'scene-42')

            info._migrate_legacy()

            self.assertEqual(old_path.read_text('utf8'), 'existing report')
            self.assertFalse(info.text_path.exists())

    def test_text_export_formats_legacy_totals_as_tabular_rows(self):
        with tempfile.TemporaryDirectory() as temporary:
            info = WorkInfo(temporary, 'scene-42')
            info.data_root.mkdir()
            data = {
                'sessions': {},
                'tags': {},
                'review': {},
                'legacy': [
                    {'date': '2026-12-25', 'account': 'VN_C · Test', 'mode': 'Annotation', 'seconds': 100},
                    {'date': '2026-12-25', 'account': 'VN_C · Test', 'mode': 'Annotation',
                     'add': 2, 'edit': 1, 'delete': 1},
                ],
            }
            with patch('core.work_info.load_config', return_value={'day_boundary': '15:00'}):
                info._text(data)

            content = info.text_path.read_text('utf8')
            self.assertIn('Date\tLocation\tName\tMode\tSeconds\tAdd\tEdit\tDelete', content)
            self.assertIn('2026-12-25\tVN_C\tVNC_Test\tAnnotation\t100\t2\t1\t1', content)
            self.assertNotIn('session_id', content)

    def test_opening_writable_report_regenerates_text_from_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            info = WorkInfo(temporary, 'scene-42')
            info.data_root.mkdir()
            info.path.write_text(
                '{"schema":"brycen-bpo3d-work-info","version":2,"objects":{},'
                '"sessions":{},"tags":{},"review":{},"legacy":['
                '{"date":"2026-12-25","account":"VN_C · Test","mode":"Annotation","seconds":90}]}',
                encoding='utf8',
            )
            info.text_path.write_text('broken old export', encoding='utf8')
            config = {'day_boundary': '15:00', 'boundary_minutes': 900}

            with patch('core.work_info.load_config', return_value=config):
                info.report({'_read_only': False})

            content = info.text_path.read_text('utf8')
            self.assertNotIn('broken old export', content)
            self.assertNotIn('session_id', content)
            self.assertIn('VN_C\tVNC_Test\tAnnotation\t90\t0\t0\t0', content)


if __name__ == '__main__':
    unittest.main()
