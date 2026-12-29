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


class ClientSessionIsolationTests(unittest.TestCase):
    def test_session_files_and_scene_registries_are_per_client(self):
        first='a'*32
        second='b'*32
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(server,'WORK',Path(temporary)), \
                patch.object(server,'SESSION',Path(temporary)/'session.json'):
            with server.client_session_context(first):
                server.save_session({'input_root':'/input/A','output_root':'/output/A'})
                server.SCENES['scene']={'root':'/output/A/scene'}
            with server.client_session_context(second):
                server.save_session({'input_root':'/input/B','output_root':'/output/B'})
                server.SCENES['scene']={'root':'/output/B/scene'}

            with server.client_session_context(first):
                self.assertEqual(server.session_state()['input_root'],'/input/A')
                self.assertEqual(server.SCENES['scene']['root'],'/output/A/scene')
            with server.client_session_context(second):
                self.assertEqual(server.session_state()['input_root'],'/input/B')
                self.assertEqual(server.SCENES['scene']['root'],'/output/B/scene')

            self.assertTrue((Path(temporary)/'client_sessions'/first/'session.json').is_file())
            self.assertTrue((Path(temporary)/'client_sessions'/second/'session.json').is_file())

    def test_session_header_selects_the_correct_http_session(self):
        first='c'*32
        second='d'*32
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(server,'WORK',Path(temporary)), \
                patch.object(server,'SESSION',Path(temporary)/'session.json'):
            with server.client_session_context(first):
                server.save_session({'input_root':'/input/A'})
                server.SCENES['same-id']={
                    'id':'same-id','name':'A','root':'/output/A/scene',
                    'frame_order':[],'tracks':[],'warnings':[],
                }
            with server.client_session_context(second):
                server.save_session({'input_root':'/input/B'})
                server.SCENES['same-id']={
                    'id':'same-id','name':'B','root':'/output/B/scene',
                    'frame_order':[],'tracks':[],'warnings':[],
                }

            http_server=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
            thread=threading.Thread(target=http_server.serve_forever,daemon=True)
            thread.start()
            try:
                results={}

                def fetch(name,session_id):
                    request=urllib.request.Request(
                        f'http://127.0.0.1:{http_server.server_address[1]}/api/scene?id=same-id',
                        headers={'X-BPO3D-Client-Session':session_id},
                    )
                    with urllib.request.urlopen(request) as response:
                        results[name]=json.load(response)['name']

                workers=[
                    threading.Thread(target=fetch,args=('A',first)),
                    threading.Thread(target=fetch,args=('B',second)),
                ]
                for worker in workers:worker.start()
                for worker in workers:worker.join()

                self.assertEqual(results,{'A':'A','B':'B'})
            finally:
                http_server.shutdown()
                thread.join()
                http_server.server_close()


if __name__ == '__main__':
    unittest.main()
