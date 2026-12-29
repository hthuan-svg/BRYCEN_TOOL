import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

import scene
from annotation_store import AnnotationStore
from core.work_info import WorkInfo
from review_error_storage import atomic_json


class CountedFrames(list):
    iterations = 0

    def __iter__(self):
        self.iterations += 1
        return super().__iter__()


class BulkTrackingPerformanceTests(unittest.TestCase):
    def test_atomic_json_retries_a_transient_windows_replace_lock(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'state.json'
            replace = os.replace
            attempts = 0

            def replace_after_transient_lock(source, destination):
                nonlocal attempts
                attempts += 1
                if attempts == 1:
                    raise PermissionError('file is temporarily locked')
                return replace(source, destination)

            with patch('review_error_storage.os.replace', side_effect=replace_after_transient_lock):
                atomic_json(path, {'saved': True})

            self.assertEqual(attempts, 2)
            self.assertEqual(json.loads(path.read_text(encoding='utf8')), {'saved': True})

    def test_matching_overlay_persists_a_changed_source_signature(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'Data_Result' / 'result' / '0000000001.json'
            source.parent.mkdir(parents=True)
            source_data = json.dumps({'instances': [{'id': 'same'}]})
            source.write_text(source_data, encoding='utf8')
            scene_data = {
                'review_key': 'test-scene',
                'frame_order': [1],
                'frames': {'1': {'result': str(source), 'objects': []}},
            }
            store = AnnotationStore(root / 'workspace', {'classes': []})
            overlay = store.edit_path(scene_data, 1)
            overlay.parent.mkdir(parents=True)
            overlay.write_text(source_data, encoding='utf8')
            old_signature = scene.result_signature(source)
            scene_data['frames']['1']['_source_signature'] = old_signature
            store._write_source_signature(scene_data, 1, old_signature)
            time.sleep(0.02)
            source.write_text(source_data, encoding='utf8')
            new_signature = scene.result_signature(source)
            self.assertNotEqual(old_signature, new_signature)

            def parse(path, frame, ontology):
                return json.loads(path.read_text(encoding='utf8'))['instances']

            first = store.sync_external_source_frame(scene_data, 1, parse)
            second = store.sync_external_source_frame(scene_data, 1, parse)

            self.assertFalse(first['changed'])
            self.assertFalse(second['changed'])
            self.assertEqual(store._read_source_signature(scene_data, 1), new_signature)

    def test_first_overlay_save_records_source_signature_for_later_refresh(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'Data_Result' / 'result' / '0000000001.json'
            source.parent.mkdir(parents=True)
            source.write_text(json.dumps({'instances': [{'id': 'old-source'}]}), encoding='utf8')
            scene_data = {
                'review_key': 'test-scene',
                'frame_order': [1],
                'frames': {'1': {'result': str(source), 'objects': []}},
            }
            store = AnnotationStore(root / 'workspace', {'classes': []})
            overlay = store.edit_path(scene_data, 1)
            edited = {'instances': [{'id': 'tool-edit'}]}

            store._write_docs(scene_data, 1, overlay, edited)

            self.assertEqual(
                store._read_source_signature(scene_data, 1),
                scene.result_signature(source),
            )
            time.sleep(0.02)
            source.write_text(json.dumps({'instances': [{'id': 'new-source'}]}), encoding='utf8')

            with patch.object(store, '_source_is_newer', return_value=False):
                loaded = store.override(
                    'test-scene',
                    source.name,
                    source,
                    1,
                    lambda path: json.loads(path.read_text(encoding='utf8')),
                )

            self.assertEqual(loaded, overlay)
            self.assertEqual(json.loads(overlay.read_text(encoding='utf8')), {
                'instances': [{'id': 'new-source'}],
            })

    def test_changed_source_json_automatically_replaces_overlay_and_keeps_backup(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'Data_Result' / 'result' / '0000000001.json'
            source.parent.mkdir(parents=True)
            source.write_text(json.dumps({'instances': [{'id': 'old-source'}]}), encoding='utf8')
            scene_data = {
                'review_key': 'test-scene',
                'frame_order': [1],
                'frames': {'1': {'result': str(source), 'objects': []}},
            }
            store = AnnotationStore(root / 'workspace', {'classes': []})
            overlay = store.edit_path(scene_data, 1)
            overlay.parent.mkdir(parents=True)
            overlay.write_text(json.dumps({'instances': [{'id': 'old-tool'}]}), encoding='utf8')
            scene_data['frames']['1']['_source_signature'] = scene.result_signature(source)
            time.sleep(0.02)
            source.write_text(json.dumps({'instances': [{'id': 'new'}]}), encoding='utf8')

            def parse(path, frame, ontology):
                return json.loads(path.read_text(encoding='utf8'))['instances']

            result = store.sync_external_source_frame(scene_data, 1, parse)

            self.assertTrue(result['changed'])
            self.assertEqual(result['objects'], [{'id': 'new'}])
            self.assertEqual(json.loads(overlay.read_text(encoding='utf8')), {'instances': [{'id': 'new'}]})
            self.assertEqual(json.loads(source.read_text(encoding='utf8')), {'instances': [{'id': 'new'}]})
            self.assertEqual(
                json.loads(Path(result['backup_path']).read_text(encoding='utf8')),
                {'instances': [{'id': 'old-tool'}]},
            )

    def test_scene_scan_imports_newer_source_and_preserves_overlay_backup(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'Data_Result' / 'result' / '0000000001.json'
            source.parent.mkdir(parents=True)
            source.write_text(json.dumps({'instances': [{'id': 'old-source'}]}), encoding='utf8')
            scene_data = {
                'review_key': 'test-scene',
                'frame_order': [1],
                'frames': {'1': {'result': str(source), 'objects': []}},
            }
            store = AnnotationStore(root / 'workspace', {'classes': []})
            overlay = store.edit_path(scene_data, 1)
            overlay.parent.mkdir(parents=True)
            overlay.write_text(json.dumps({'instances': [{'id': 'old-tool'}]}), encoding='utf8')
            time.sleep(0.02)
            source.write_text(json.dumps({'instances': [{'id': 'new'}]}), encoding='utf8')

            def validate(path):
                json.loads(path.read_text(encoding='utf8'))

            loaded = store.override('test-scene', source.name, source, 1, validate)

            self.assertEqual(loaded, overlay)
            self.assertEqual(json.loads(overlay.read_text(encoding='utf8')), {'instances': [{'id': 'new'}]})
            backups = list((root / 'workspace' / 'edits' / 'test-scene' / 'external-sync-backups').glob('*.json'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(backups[0].read_text(encoding='utf8')), {'instances': [{'id': 'old-tool'}]})

    def test_batch_warning_refresh_scans_frame_order_once(self):
        frame_order = CountedFrames(range(1, 4001))
        scene_data = {
            'frame_order': frame_order,
            'frames': {
                str(frame): {'errors': ['result: thiếu'] if frame == 1 else []}
                for frame in frame_order
            },
        }
        frame_order.iterations = 0

        scene.refresh_result_warnings(scene_data, range(1, 4001))

        self.assertEqual(frame_order.iterations, 1)
        self.assertEqual(scene_data['frames']['1']['errors'], [])
        self.assertEqual(scene_data['warnings'], [])

    def test_editing_existing_tags_does_not_scan_history_for_deletions(self):
        class NoScanTags(dict):
            def values(self):
                raise AssertionError('Edit-only batches should not scan tag history')

        data = {'objects': {}, 'tags': NoScanTags()}
        info = WorkInfo(PROJECT_ROOT)
        before = {1: {'id-1': json.dumps({'id': 'id-1', 'center': [0, 0, 0]})}}
        after = {1: {'id-1': json.dumps({'id': 'id-1', 'center': [1, 0, 0]})}}

        with patch.object(info, '_load', return_value=data), \
                patch.object(info, '_save'), \
                patch('core.work_info.file_lock', return_value=nullcontext()), \
                patch('core.work_info.work_day', return_value='2026-12-08'):
            info.annotations(before, after, 'VN_A · Tester')

        self.assertTrue(next(iter(data['tags'].items()))[1]['edited'])

    def test_work_time_summary_skips_tag_report_and_scene_baseline(self):
        data = {
            'sessions': {
                's1': {'account': 'VN_A · Tester', 'mode': 'Annotation',
                       'days': {'2026-12-08': 3200, '2026-12-09': 1800}},
            },
            'legacy': [{'date': '2026-12-07', 'seconds': 10}],
            'admin_time_adjustments': {
                json.dumps(['VN_C · Other', '2026-12-06']): 5000,
            },
            'admin_deleted_rows': [],
            'tags': {},
            'review': {},
        }
        info = WorkInfo(PROJECT_ROOT)

        with patch.object(info, '_load', return_value=data), \
                patch.object(info, 'rows', side_effect=AssertionError('Time summary must not build tag report')):
            summary = info.time_summary()

        self.assertEqual(summary, {'total_seconds': 20, 'first_date': '2026-12-06'})

    def test_restoring_a_tag_still_clears_its_same_day_deletion(self):
        day = '2026-12-08'
        ident = 'id-1'
        account = 'VN_A · Tester'
        data = {
            'objects': {
                json.dumps([1, ident]): {
                    'id': ident, 'frame': 1, 'label': 'Car', 'class': 'Car',
                    'creator': 'VN_C · Other', 'initial': True, 'present': False,
                },
            },
            'tags': {
                json.dumps([day, 'VN_C · Other', 1, ident]): {
                    'date': day, 'account': 'VN_C · Other', 'frame': 1,
                    'id': ident, 'deleted': True, 'action': 'delete',
                },
            },
        }
        info = WorkInfo(PROJECT_ROOT)
        after = {1: {ident: json.dumps({'id': ident, 'label': 'Car', 'class': 'Car'})}}

        with patch.object(info, '_load', return_value=data), \
                patch.object(info, '_save'), \
                patch('core.work_info.file_lock', return_value=nullcontext()), \
                patch('core.work_info.work_day', return_value=day):
            info.annotations({1: {}}, after, account)

        self.assertFalse(next(iter(data['tags'].values()))['deleted'])

    def test_multi_frame_geometry_restore_snapshots_files_once(self):
        store = AnnotationStore(PROJECT_ROOT, {'classes': []})
        scene_data = {
            'review_key': 'test-scene',
            'frame_order': [1, 2],
            'frames': {
                '1': {'objects': [{'id': 'track-1'}]},
                '2': {'objects': [{'id': 'track-1'}]},
            },
            'tracks': [{'id': 'track-1'}],
        }
        geometries = [
            {'frame': frame, 'center': [0, 0, 0], 'size': [1, 1, 1], 'rotation': [0, 0, 0]}
            for frame in (1, 2)
        ]

        with patch.object(store, '_snapshot_paths_for_frames', return_value=set()) as paths, \
                patch.object(store, '_snapshot_files', return_value={}) as snapshots, \
                patch.object(store, '_docs', return_value=[{'instances': [{'trackId': 'track-1'}]}]), \
                patch.object(store, '_commit_geometry_plans'):
            result = store.restore_track_geometries(scene_data, 'track-1', geometries, lambda *args: [])

        self.assertEqual(paths.call_count, 1)
        self.assertEqual(snapshots.call_count, 1)
        self.assertEqual(result['frames'], [1, 2])

    def test_batch_annotation_can_omit_frame_objects_from_response(self):
        store = AnnotationStore(PROJECT_ROOT, {'classes': []})

        def save_batch(include_objects=True):
            scene_data = {
                'root': PROJECT_ROOT,
                'review_key': 'test-scene',
                'frame_order': [1],
                'frames': {'1': {'objects': []}},
                'tracks': [],
            }
            with patch.object(store, '_snapshot_paths_for_frames', return_value=set()), \
                    patch.object(store, '_snapshot_files', return_value={}), \
                    patch.object(store, '_source_file_snapshots', return_value={}), \
                    patch.object(store, 'save'), \
                    patch.object(store, 'set_annotation_key_states', return_value={'keys': {}}), \
                    patch.object(store, 'annotation_fixed_tracks', return_value={'tracks': [], 'ranges': {}}), \
                    patch.object(store, 'edit_path', return_value=Path('missing-annotation.json')), \
                    patch.object(store, '_read_path', return_value=None), \
                    patch.object(store, 'update_tracks_for_frames', return_value=set()):
                return store.apply_annotation_batch(
                    scene_data, [{'frame': 1, 'instances': []}], [], lambda *args: [],
                    include_tracks=False, include_objects=include_objects,
                )

        self.assertIn('objects', save_batch()['frames'][0])
        self.assertEqual(save_batch(False)['frames'], [{'frame': 1}])


if __name__ == '__main__':
    unittest.main()
