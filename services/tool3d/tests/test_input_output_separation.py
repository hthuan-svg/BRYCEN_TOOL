import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

import scene
import server
from annotation_store import AnnotationStore


class InputOutputSeparationTests(unittest.TestCase):
    def write_frame(self, root, category, name, content=b''):
        path = Path(root) / category / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_scanner_prefers_output_and_marks_result_conflict(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_root = Path(temporary) / 'input'
            output_root = Path(temporary) / 'output'
            input_result = self.write_frame(input_root, 'result', '1.json', b'[{"instances":[]}]')
            output_result = self.write_frame(output_root, 'result', '1.json', b'[{"instances":[]}]')
            self.write_frame(input_root, 'lidar_point_cloud_0', '1.pcd')
            self.write_frame(input_root, 'camera_image_0', '1.jpg')
            self.write_frame(input_root, 'camera_image_1', '1.jpg')

            scanned = scene.scan(input_root, {'classes': []}, output_root=output_root)

            frame = scanned[0]['frames']['1']
            self.assertEqual(frame['result'], str(output_result))
            self.assertEqual(frame['input_result'], str(input_result))
            self.assertTrue(frame['result_conflict'])
            self.assertEqual(scanned[0]['result_conflicts'], [1])
            self.assertTrue(any('ưu tiên output' in warning for warning in scanned[0]['warnings']))

    def test_scanner_falls_back_to_input_and_discovers_output_only_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_root = Path(temporary) / 'input'
            output_root = Path(temporary) / 'output'
            input_result = self.write_frame(input_root, 'result', '1.json', b'[{"instances":[]}]')
            self.write_frame(input_root, 'lidar_point_cloud_0', '1.pcd')
            self.write_frame(input_root, 'camera_image_0', '1.jpg')
            self.write_frame(input_root, 'camera_image_1', '1.jpg')

            scanned = scene.scan(input_root, {'classes': []}, output_root=output_root)
            frame = scanned[0]['frames']['1']
            self.assertEqual(frame['input_result'], str(input_result))
            self.assertEqual(frame['result'], str(output_root / 'result' / '0000000001.json'))
            self.assertFalse(Path(frame['result']).exists())

            output_result = self.write_frame(output_root, 'result', '2.json', b'[{"instances":[]}]')
            self.write_frame(input_root, 'lidar_point_cloud_0', '2.pcd')
            self.write_frame(input_root, 'camera_image_0', '2.jpg')
            self.write_frame(input_root, 'camera_image_1', '2.jpg')
            rescanned = scene.scan(input_root, {'classes': []}, output_root=output_root)
            self.assertEqual(rescanned[0]['frames']['2']['result'], str(output_result))

    def test_annotation_reads_input_fallback_and_writes_only_to_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_result = Path(temporary) / 'input' / 'result' / '1.json'
            output_result = Path(temporary) / 'output' / 'result' / '1.json'
            input_result.parent.mkdir(parents=True)
            input_content = b'[{"instances":[{"source":"input"}]}]'
            input_result.write_bytes(input_content)
            item = {
                'result': str(output_result),
                'output_result': str(output_result),
                'input_result': str(input_result),
            }
            scene_data = {
                'id': 'scene', 'review_key': 'review', 'root': str(output_result.parents[1]),
                '_separated_storage': True, '_save_annotations_in_source': False,
                'frames': {'1': item}, 'frame_order': [1], 'name': 'scene',
            }
            store = AnnotationStore(Path(temporary) / 'workspace', {'classes': []})

            self.assertEqual(store._read_path(scene_data, 1), input_result)
            docs = [{'instances': [{'source': 'output'}]}]
            target = store.edit_path(scene_data, 1)
            store._write_docs(scene_data, 1, target, docs)

            self.assertEqual(json.loads(output_result.read_text('utf8')), docs)
            self.assertEqual(input_result.read_bytes(), input_content)
            self.assertEqual(store._read_path(scene_data, 1), output_result)
            store.set_annotation_key(scene_data, 'track-1', 1, True)
            key_state = Path(temporary) / 'workspace' / 'annotation_keys' / 'scene_review' / 'annotation_keys.json'
            self.assertTrue(key_state.is_file())

    def test_existing_output_keys_are_migrated_into_tool_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            output_root = Path(temporary) / 'output'
            old_key_path = output_root / '00.Data' / 'annotation' / 'review' / 'annotation_keys.json'
            old_key_path.parent.mkdir(parents=True)
            old_key_path.write_text(
                json.dumps({'schemaVersion': 1, 'keys': {'track-1': {'1': True}}}),
                encoding='utf8',
            )
            scene_data = {
                'review_key': 'review', 'root': str(output_root), '_separated_storage': True,
            }
            store = AnnotationStore(Path(temporary) / 'workspace', {'classes': []})

            self.assertEqual(
                store.annotation_keys(scene_data),
                {'keys': {'track-1': {'1': True}}},
            )
            workspace_key_path = Path(temporary) / 'workspace' / 'annotation_keys' / 'scene_review' / 'annotation_keys.json'
            self.assertTrue(workspace_key_path.is_file())
            self.assertEqual(json.loads(workspace_key_path.read_text('utf8'))['keys']['track-1']['1'], True)

    def test_existing_hashed_workspace_keys_are_migrated_to_named_scene_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / 'workspace'
            old_key_path = workspace / 'edits' / 'review' / 'annotation_keys.json'
            old_key_path.parent.mkdir(parents=True)
            old_key_path.write_text(
                json.dumps({'schemaVersion': 1, 'keys': {'track-1': {'4': True}}}),
                encoding='utf8',
            )
            scene_data = {
                'review_key': 'review', 'root': str(Path(temporary) / 'scene'),
                'name': 'Scene 04', '_separated_storage': False,
            }
            store = AnnotationStore(workspace, {'classes': []})

            self.assertEqual(
                store.annotation_keys(scene_data),
                {'keys': {'track-1': {'4': True}}},
            )
            self.assertTrue(
                (workspace / 'annotation_keys' / 'Scene 04_review' / 'annotation_keys.json').is_file(),
            )

    def test_registration_maps_scene_to_output_without_changing_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_root = Path(temporary) / 'input'
            output_root = Path(temporary) / 'output'
            self.write_frame(input_root, 'lidar_point_cloud_0', '1.pcd')
            self.write_frame(input_root, 'camera_image_0', '1.jpg')
            self.write_frame(input_root, 'camera_image_1', '1.jpg')

            with patch.dict(server.SCENE_PATHS, {}, clear=True), \
                    patch.dict(server.SCENES, {}, clear=True):
                indexed = server.register_separated(input_root, output_root, remember=False)

                self.assertEqual(indexed[0]['root'], str(output_root))
                self.assertTrue(server.SCENE_PATHS[indexed[0]['id']]['_separated_storage'])
                scene_id = indexed[0]['id']
                server.SCENES[scene_id] = {
                    **server.SCENE_PATHS[scene_id],
                    'frames': {'1': {}},
                    'frame_order': [1],
                }

                server.register_separated(input_root, output_root, remember=False)

                self.assertIn(scene_id, server.SCENES)
                self.assertIn(scene_id, server.SCENE_PATHS)

                replacement_output = Path(temporary) / 'replacement-output'
                server.register_separated(input_root, replacement_output, remember=False)

                self.assertNotIn(scene_id, server.SCENES)
                self.assertEqual(server.SCENE_PATHS[scene_id]['_output_root'], str(replacement_output))
            self.assertTrue(output_root.is_dir())
            self.assertFalse((input_root / '00.Data').exists())

    def test_partial_refresh_keeps_registered_scene_for_an_active_client(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_root = Path(temporary) / 'input'
            output_root = Path(temporary) / 'output'
            input_root.mkdir()

            def item(scene_id):
                root=input_root/scene_id
                root.mkdir(exist_ok=True)
                return {
                    'id':scene_id,'name':scene_id,'root':str(root),'nested':(),
                    'frame_order':[1],'tracks':[],'warnings':[],'result_conflicts':[],
                }

            full=[item('scene-a'),item('scene-b')]
            scans=iter((full,[item('scene-a')]))
            with patch.dict(server.SCENE_PATHS, {}, clear=True), \
                    patch.dict(server.SCENES, {}, clear=True), \
                    patch.object(server.layout, 'discover', side_effect=lambda *args: next(scans)), \
                    patch.object(server.layout, 'data_root', return_value=input_root):
                server.register_separated(input_root,output_root,remember=False)
                cached={**server.SCENE_PATHS['scene-b'],'frames':{'1':{}},'frame_order':[1]}
                server.SCENES['scene-b']=cached

                server.register_separated(input_root,output_root,remember=False)

                self.assertIn('scene-b',server.SCENE_PATHS)
                self.assertIs(server.SCENES['scene-b'],cached)

if __name__ == '__main__':
    unittest.main()
