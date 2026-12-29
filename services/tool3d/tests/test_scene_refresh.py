import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

import server


class SceneRefreshTests(unittest.TestCase):
    def test_shutdown_helper_calls_http_server_shutdown_on_background_thread(self):
        class Stub:
            def __init__(self):
                self.called = False
            def shutdown(self):
                self.called = True

        stub = Stub()
        thread = server.schedule_server_shutdown(stub, delay=0)
        thread.join(1)

        self.assertTrue(stub.called)

    def test_shutdown_ui_falls_back_to_lifetime_disconnect_for_old_server(self):
        app_source = (PROJECT_ROOT / 'static' / 'app.js').read_text(encoding='utf8')
        lifetime_source = (PROJECT_ROOT / 'static' / 'app-lifetime.js').read_text(encoding='utf8')

        self.assertIn("if(error.message !== 'Không tìm thấy')throw error;", app_source)
        self.assertIn("window.AppLifetime?.disconnect?.();", app_source)
        self.assertIn("root.AppLifetime={disconnect};", lifetime_source)

    def test_browser_scene_and_frame_selection_are_saved_locally(self):
        app_source = (PROJECT_ROOT / 'static' / 'app.js').read_text(encoding='utf8')
        self.assertIn("const CLIENT_SESSION_KEY='brycen-bpo3d-tab-session';", app_source)
        self.assertIn("const raw=sessionStorage.getItem(CLIENT_SESSION_KEY)", app_source)
        self.assertIn("'X-BPO3D-Client-Session':browserClientSessionId()", app_source)
        self.assertIn(
            "startupSession={...saved,...(readClientSession()||{})};",
            app_source,
        )
        self.assertIn("sessionStorage.setItem(CLIENT_SESSION_KEY,JSON.stringify(data))", app_source)
        self.assertNotIn("api('/api/session',data)", app_source)
        self.assertNotIn("navigator.sendBeacon('/api/session'", app_source)

    def test_post_commit_audit_error_is_returned_as_warning(self):
        with patch.object(server, 'record_annotation_tag_changes',
                          side_effect=PermissionError('work-info file is locked')):
            warning = server.record_annotation_tag_changes_after_commit(
                {}, {'edit': 1},
            )

        result = server.with_annotation_audit_warning({'ok': True}, warning)
        self.assertTrue(result['ok'])
        self.assertEqual(result['annotation_audit_warning'], 'work-info file is locked')

    def test_explicit_refresh_rescans_directly_registered_scene(self):
        root = str(Path(tempfile.gettempdir()) / 'direct-scene')
        cached = {
            'root': root,
            'frames': {},
            '_save_annotations_in_source': False,
            '_read_only': False,
        }

        with patch.dict(server.SCENES, {'direct-scene': cached}, clear=True), \
                patch.dict(server.SCENE_PATHS, {}, clear=True), \
                patch.object(server, 'source_write_enabled', return_value=False), \
                patch.object(server, 'register') as register:
            server.refresh_registered_scene('direct-scene', refresh_requested=True)

        register.assert_called_once_with(
            root,
            remember=False,
            index_only=False,
            save_annotations_in_source=False,
            read_only=False,
        )

    def test_frame_lookup_reloads_scene_when_cache_was_evicted(self):
        scene_data = {'id': 'scene', 'frames': {'1': {}}}

        def restore(scene_id, refresh_requested=False):
            server.SCENES[scene_id] = scene_data

        with patch.dict(server.SCENES, {}, clear=True), \
                patch.dict(server.SCENE_PATHS, {'scene': {'root': 'output/scene'}}, clear=True), \
                patch.object(server, 'refresh_registered_scene', side_effect=restore):
            self.assertIs(server.loaded_scene('scene'), scene_data)

    def test_frame_endpoint_recovers_an_evicted_scene(self):
        scene_data = {'id': 'scene', 'frames': {'1': {'frame': 1, 'errors': []}}}

        def restore(scene_id, refresh_requested=False):
            server.SCENES[scene_id] = scene_data

        with patch.dict(server.SCENES, {}, clear=True), \
                patch.dict(server.SCENE_PATHS, {'scene': {'root': 'output/scene'}}, clear=True), \
                patch.object(server, 'refresh_registered_scene', side_effect=restore):
            http_server = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
            thread = threading.Thread(target=http_server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f'http://127.0.0.1:{http_server.server_address[1]}/api/frame?id=scene&frame=1'
                with urllib.request.urlopen(url) as response:
                    self.assertEqual(json.load(response), scene_data['frames']['1'])
            finally:
                http_server.shutdown()
                thread.join()
                http_server.server_close()

    def test_work_time_can_use_registered_scene_without_loaded_cache(self):
        indexed = {'root': 'output/scene'}

        with patch.dict(server.SCENES, {}, clear=True), \
                patch.dict(server.SCENE_PATHS, {'scene': indexed}, clear=True):
            self.assertIs(server.registered_scene('scene'), indexed)

    def test_registered_scene_rebuilds_missing_registry_from_saved_roots(self):
        indexed = {'root': 'output/scene'}

        def restore(input_root, output_root, remember=False):
            server.SCENE_PATHS['scene'] = indexed

        with patch.dict(server.SCENES, {}, clear=True), \
                patch.dict(server.SCENE_PATHS, {}, clear=True), \
                patch.object(server, 'session_state', return_value={
                    'input_root': 'input',
                    'output_root': 'output',
                }), \
                patch.object(server, '_register_separated', side_effect=restore) as register:
            self.assertIs(server.registered_scene('scene'), indexed)

        register.assert_called_once_with('input', 'output', remember=False)

    def test_import_invalidates_existing_indexed_scene_cache(self):
        root = Path(tempfile.gettempdir()) / 'indexed-scene'
        scene_data = {'id': 'indexed-scene', 'root': str(root), 'frames': {}}
        cached = {'root': str(root), 'frames': {'1': {}}}

        with patch.dict(server.SCENES, {'indexed-scene': cached}, clear=True), \
                patch.dict(server.SCENE_PATHS, {}, clear=True), \
                patch.object(server.layout, 'discover', return_value=[scene_data]), \
                patch.object(server.layout, 'data_root', return_value=root), \
                patch.object(server, 'session_state', return_value={'source_write_roots': []}), \
                patch.object(server, 'source_write_enabled', return_value=False):
            server.register(root, remember=False, invalidate_cached=True)

            self.assertNotIn('indexed-scene', server.SCENES)
            self.assertIn('indexed-scene', server.SCENE_PATHS)


if __name__ == '__main__':
    unittest.main()
