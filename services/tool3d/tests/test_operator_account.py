import json
import sys
import threading
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

import server


class OperatorAccountTests(unittest.TestCase):
    def test_request_accounts_are_independent_and_restore_legacy_fallback(self):
        first = {'location': 'VN_A', 'name': 'Lan'}
        second = {'location': 'VN_C', 'name': 'Mai'}

        class Handler:
            def __init__(self, value):
                self.headers = {'X-Operator-Account': quote(json.dumps(value, ensure_ascii=False))}

            @server.operator_account_request
            def get_account(self, barrier):
                barrier.wait(timeout=2)
                return server.operator_account()

            def json(self, data, code=200):
                return code, data

        with tempfile.TemporaryDirectory() as temporary:
            legacy_path = Path(temporary) / 'operator_account.json'
            legacy_path.write_text(json.dumps(first), encoding='utf8')
            with patch.object(server, 'WORK', Path(temporary)):
                barrier = threading.Barrier(2)
                with ThreadPoolExecutor(max_workers=2) as executor:
                    first_result = executor.submit(Handler(first).get_account, barrier)
                    second_result = executor.submit(Handler(second).get_account, barrier)
                    self.assertEqual(first_result.result(timeout=3), first)
                    self.assertEqual(second_result.result(timeout=3), second)
                self.assertEqual(server.operator_account(), first)

    def test_empty_browser_account_does_not_inherit_legacy_global_account(self):
        legacy = {'location': 'VN_A', 'name': 'Shared'}

        class Handler:
            headers = {'X-Operator-Account': ''}

            @server.operator_account_request
            def get_account(self):
                return server.operator_account()

            def json(self, data, code=200):
                return code, data

        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / 'operator_account.json').write_text(
                json.dumps(legacy), encoding='utf8',
            )
            with patch.object(server, 'WORK', Path(temporary)):
                self.assertIsNone(Handler().get_account())

    def test_saving_profile_remembers_it_without_changing_shared_active_account(self):
        profile = {'location': 'VN_SC', 'name': 'Ngọc'}
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            with patch.object(server, 'WORK', workspace):
                self.assertEqual(server.save_operator_account(profile), profile)
                self.assertEqual(
                    json.loads((workspace / 'operator_accounts.json').read_text('utf8')),
                    [profile],
                )
                self.assertFalse((workspace / 'operator_account.json').exists())

    def test_invalid_request_account_is_rejected(self):
        class Handler:
            headers = {'X-Operator-Account': quote('{"location":"bad","name":"User"}')}

            @server.operator_account_request
            def get_account(self):
                return server.operator_account()

            def json(self, data, code=200):
                return code, data

        status, response = Handler().get_account()

        self.assertEqual(status, 400)
        self.assertIn('tài khoản', response['error'].lower())
