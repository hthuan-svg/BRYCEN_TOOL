import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'app'))

from core.scene_status import SceneStatusStore, read_scene_tag_counts
import server


class SceneStatusStoreTests(unittest.TestCase):
    def test_workflow_advances_only_at_the_active_location(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            self.assertFalse(store.mark('12', 'C')['changed'])

            self.assertTrue(store.mark('12', 'A')['changed'])
            self.assertTrue(store.mark('12', 'A')['changed'])
            self.assertTrue(store.mark('12', 'A')['changed'])
            self.assertTrue(store.mark('12', 'C')['changed'])
            self.assertTrue(store.mark('12', 'C')['changed'])
            self.assertTrue(store.mark('12', 'C')['changed'])
            self.assertTrue(store.mark('12', 'SC')['changed'])
            self.assertTrue(store.mark('12', 'SC')['changed'])
            self.assertTrue(store.mark('12', 'SC')['changed'])

            result = store.state()['statuses']['12']
            self.assertEqual(result, {
                'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS',
            })
            content = store.path.read_text(encoding='utf8')
            self.assertEqual(
                content.splitlines()[0],
                'ID\tA\tA_account\tA_date_1\tA_date_2\tC\tC_account\tC_date_1\tC_date_2\t'
                'SC\tSC_account\tSC_date_1\tSC_date_2\tstatus\tstatus_date',
            )
            columns = content.splitlines()[1].split('\t')
            self.assertEqual((columns[0], columns[1], columns[5], columns[9], columns[13]), (
                '12', 'A_Done', 'C_Done', 'SC_Done', 'PASS',
            ))

    def test_status_file_records_confirmation_dates_and_accounts(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')

            store.mark_many(
                ['1'], 'SC', 'set', mode='review', account_location='VN_SC',
                target_status='PASS', actor='VN_SC · Văn_Anh',
            )

            row = store._read_unlocked()['1']
            for stage in ('A', 'C', 'SC'):
                self.assertRegex(row[f'{stage}_date'], r'^\d{4}-\d{2}-\d{2}$')
                self.assertEqual(row[f'{stage}_account'], 'VN_SC · Văn_Anh')
            self.assertRegex(row['status_date'], r'^\d{4}-\d{2}-\d{2}$')
            audit_row = store.audit_state()['statuses']['1']
            self.assertEqual(audit_row['SC_account'], 'VN_SC · Văn_Anh')
            self.assertEqual(audit_row['SC_date'], row['SC_date'])

    def test_stage_dates_keep_first_and_latest_done_dates(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            dates = iter((
                '2026-12-12', '2026-12-13', '2026-12-15', '2026-12-16', '2026-12-17',
                '2026-12-18', '2026-12-19', '2026-12-20',
                '2026-12-21', '2026-12-22', '2026-12-23',
            ))
            with patch('core.scene_status.datetime') as clock:
                clock.now.return_value.astimezone.return_value.date.return_value.isoformat.side_effect = (
                    lambda: next(dates)
                )
                for stage in ('A', 'A', 'A', 'A', 'A', 'C', 'C', 'C', 'SC', 'SC', 'SC'):
                    store.mark('1', stage)

            row = store.audit_state()['statuses']['1']
            for stage, first, latest in (
                ('A', '2026-12-12', '2026-12-17'),
                ('C', '2026-12-18', '2026-12-20'),
                ('SC', '2026-12-21', '2026-12-23'),
            ):
                self.assertEqual(row[f'{stage}_date_1'], first)
                self.assertEqual(row[f'{stage}_date_2'], latest)
                self.assertEqual(row[f'{stage}_date'], latest)
            columns = store.path.read_text(encoding='utf8').splitlines()[1].split('\t')
            self.assertEqual(
                (columns[3], columns[4], columns[7], columns[8], columns[11], columns[12]),
                ('2026-12-12', '2026-12-17', '2026-12-18', '2026-12-20',
                 '2026-12-21', '2026-12-23'),
            )
            self.assertEqual(columns[13], 'PASS')
            self.assertRegex(columns[14], r'^\d{4}-\d{2}-\d{2}$')

    def test_legacy_track_ids_migrate_to_track_names_and_extended_columns(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            workspace = Path(temporary) / 'workspace'
            scene_path = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            scene_path.parent.mkdir(parents=True)
            scene_path.write_text(
                'ID\tA\tC\tSC\tstatus\n'
                '40cb7c03-f403-4b28-9253-59f6c24c134c\tA_Done\tC_Done\tSC_Done\tPASS\n',
                encoding='utf8',
            )
            store = SceneStatusStore(root, 'Scene 01', workspace=workspace, review_key='review')

            migrated = store.migrate_identifiers({'40cb7c03-f403-4b28-9253-59f6c24c134c': '1'})

            self.assertTrue(migrated)
            self.assertEqual(list(store.state()['statuses']), ['1'])
            self.assertEqual(store.state()['statuses']['1']['status'], 'PASS')
            self.assertEqual(
                store.path.read_text('utf8').splitlines()[0],
                'ID\tA\tA_account\tA_date_1\tA_date_2\tC\tC_account\tC_date_1\tC_date_2\t'
                'SC\tSC_account\tSC_date_1\tSC_date_2\tstatus\tstatus_date',
            )
            self.assertTrue(scene_path.read_text('utf8').startswith(
                'ID\tA\tA_account\tA_date_1\tA_date_2\tC\tC_account\tC_date_1\tC_date_2',
            ))

    def test_previous_extended_column_order_migrates_to_stage_grouped_columns(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            scene_path = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            scene_path.parent.mkdir(parents=True)
            scene_path.write_text(
                'ID\tA\tC\tSC\tstatus\tA_date\tC_date\tSC_date\tstatus_date\tA_account\tC_account\tSC_account\n'
                'old-id\tA_Done\tC_Done\tSC_Done\tPASS\t2026-12-28\t2026-12-27\t2026-12-26\t2026-12-25\t'
                'VN_A · Lan\tVN_C · Mai\tVN_SC · An\n',
                encoding='utf8',
            )
            store = SceneStatusStore(root, 'Scene 01')

            self.assertTrue(store.migrate_identifiers({'old-id': '1'}))

            lines = store.path.read_text('utf8').splitlines()
            self.assertEqual(
                lines[0],
                'ID\tA\tA_account\tA_date_1\tA_date_2\tC\tC_account\tC_date_1\tC_date_2\t'
                'SC\tSC_account\tSC_date_1\tSC_date_2\tstatus\tstatus_date',
            )
            columns = lines[1].split('\t')
            self.assertEqual(
                tuple(columns[index] for index in range(1, 15)),
                ('A_Done', 'VN_A · Lan', '2026-12-28', '', 'C_Done', 'VN_C · Mai',
                 '2026-12-27', '', 'SC_Done', 'VN_SC · An', '2026-12-26', '',
                 'PASS', '2026-12-25'),
            )

    def test_existing_stage_grouped_columns_migrate_to_two_dates(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            scene_path = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            scene_path.parent.mkdir(parents=True)
            scene_path.write_text(
                'ID\tA\tA_account\tA_date\tC\tC_account\tC_date\tSC\tSC_account\tSC_date\tstatus\tstatus_date\n'
                'old-id\tA_Done\tVN_A · Lan\t2026-12-12\t\t\t\t\t\t\tA_Done\t2026-12-12\n',
                encoding='utf8',
            )
            store = SceneStatusStore(root, 'Scene 01')

            self.assertTrue(store.migrate_identifiers({'old-id': '1'}))

            row = store.audit_state()['statuses']['1']
            self.assertEqual(row['A_date_1'], '2026-12-12')
            self.assertEqual(row['A_date_2'], '')
            self.assertEqual(row['A_date'], '2026-12-12')
            self.assertTrue(store.path.read_text('utf8').startswith(
                'ID\tA\tA_account\tA_date_1\tA_date_2',
            ))

    def test_a_and_c_done_can_be_toggled_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'A')
            store.mark('12', 'A')
            self.assertEqual(store.state()['statuses']['12']['status'], 'A')

            store.mark('12', 'A')
            store.mark('12', 'C')
            store.mark('12', 'C')
            self.assertEqual(store.state()['statuses']['12'], {
                'A': 'A_Done', 'C': '', 'SC': '', 'status': 'C',
            })

    def test_existing_c_done_can_be_toggled_back_when_a_column_is_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '12': {'A': '', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
            })

            result = store.mark('12', 'C')

            self.assertTrue(result['changed'])
            self.assertEqual(store.state()['statuses']['12'], {
                'A': '', 'C': '', 'SC': '', 'status': 'C',
            })

    def test_vn_c_review_cycles_a_c_c_done_a_but_not_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'C', mode='review', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12']['status'], 'A_Done')
            store.mark('12', 'C', mode='review', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12']['status'], 'C_Done')
            store.mark('12', 'C', mode='review', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12'], {
                'A': '', 'C': '', 'SC': '', 'status': 'A',
            })

            store.mark('12', 'C', mode='review', account_location='VN_C')
            store.mark('12', 'C', mode='review', account_location='VN_C')
            store.mark('12', 'SC')
            before = store.state()['statuses']['12']
            result = store.mark('12', 'C', mode='review', account_location='VN_C')
            self.assertFalse(result['changed'])
            self.assertEqual(store.state()['statuses']['12'], before)

    def test_vn_c_read_only_review_toggles_only_c_and_c_done(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'A')

            store.mark('12', 'C', mode='review', account_location='VN_C', read_only=True)
            self.assertEqual(store.state()['statuses']['12']['status'], 'C_Done')
            store.mark('12', 'C', mode='review', account_location='VN_C', read_only=True)
            self.assertEqual(store.state()['statuses']['12'], {
                'A': 'A_Done', 'C': '', 'SC': '', 'status': 'C',
            })

            store.mark('13', 'C', mode='review', account_location='VN_C', read_only=True)
            self.assertFalse(store.state()['statuses'].get('13'))

    def test_vn_c_annotation_cycles_a_a_done_c_done_a_and_cannot_change_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'A', mode='annotation', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12']['status'], 'A_Done')
            store.mark('12', 'A', mode='annotation', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12']['status'], 'C_Done')
            store.mark('12', 'A', mode='annotation', account_location='VN_C')
            self.assertEqual(store.state()['statuses']['12'], {
                'A': '', 'C': '', 'SC': '', 'status': 'A',
            })

            store.mark('12', 'A', mode='annotation', account_location='VN_C')
            store.mark('12', 'A', mode='annotation', account_location='VN_C')
            store.mark('12', 'SC')
            before = store.state()['statuses']['12']
            result = store.mark('12', 'A', mode='annotation', account_location='VN_C')
            self.assertFalse(result['changed'])
            self.assertEqual(store.state()['statuses']['12'], before)

    def test_vn_sc_cycles_a_c_sc_pass_a_in_annotation_and_review(self):
        for mode, stage in (('annotation', 'A'), ('review', 'SC')):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                store = SceneStatusStore(temporary, 'Scene 01')
                store.mark('12', stage, mode=mode, account_location='VN_SC')
                self.assertEqual(store.state()['statuses']['12'], {
                    'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done',
                })
                store.mark('12', stage, mode=mode, account_location='VN_SC')
                self.assertEqual(store.state()['statuses']['12'], {
                    'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done',
                })
                store.mark('12', stage, mode=mode, account_location='VN_SC')
                self.assertEqual(store.state()['statuses']['12'], {
                    'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS',
                })
                store.mark('12', stage, mode=mode, account_location='VN_SC')
                self.assertEqual(store.state()['statuses']['12'], {
                    'A': '', 'C': '', 'SC': '', 'status': 'A',
                })

    def test_vn_sc_read_only_review_toggles_sc_and_pass_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '12': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
            })

            store.mark('12', 'SC', mode='review', account_location='VN_SC', read_only=True)
            self.assertEqual(store.state()['statuses']['12'], {
                'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS',
            })
            store.mark('12', 'SC', mode='review', account_location='VN_SC', read_only=True)
            self.assertEqual(store.state()['statuses']['12'], {
                'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done',
            })

            store._write_unlocked({
                '13': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done'},
            })
            result = store.mark('13', 'SC', mode='review', account_location='VN_SC', read_only=True)
            self.assertFalse(result['changed'])

    def test_read_only_bulk_can_set_only_the_statuses_available_to_each_account(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '1': {'A': '', 'C': '', 'SC': '', 'status': 'A'},
                '2': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
                '3': {'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS'},
            })

            result = store.mark_many(
                ['1', '2', '3'], 'C', 'set', mode='review', account_location='VN_C',
                read_only=True, target_status='C',
            )

            self.assertEqual(result['changed_ids'], ['1', '2'])
            self.assertEqual(result['skipped_ids'], ['3'])
            self.assertEqual(store.state()['statuses']['1'], {
                'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done',
            })
            self.assertEqual(store.state()['statuses']['2']['status'], 'A_Done')
            with self.assertRaises(ValueError):
                store.mark_many(
                    ['1'], 'C', 'set', mode='review', account_location='VN_C',
                    read_only=True, target_status='A_Done',
                )

            result = store.mark_many(
                ['3'], 'SC', 'set', mode='review', account_location='VN_SC',
                read_only=True, target_status='SC',
            )
            self.assertEqual(result['changed_ids'], ['3'])
            self.assertEqual(store.state()['statuses']['3'], {
                'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done',
            })

    def test_vn_c_read_only_bulk_toggle_matches_individual_c_status_clicks(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '1': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done'},
                '2': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
                '3': {'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS'},
                '4': {'A': '', 'C': '', 'SC': '', 'status': 'A'},
            })

            result = store.mark_many(
                ['1', '2', '3', '4'], 'C', 'toggle', mode='review',
                account_location='VN_C', read_only=True,
            )

            self.assertEqual(result['changed_ids'], ['1', '2'])
            self.assertEqual(result['skipped_ids'], ['3', '4'])
            self.assertEqual(store.state()['statuses']['1']['status'], 'C_Done')
            self.assertEqual(store.state()['statuses']['2']['status'], 'C')

    def test_vn_sc_read_only_bulk_toggle_matches_individual_sc_status_clicks(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '1': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
                '2': {'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS'},
                '3': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done'},
            })

            result = store.mark_many(
                ['1', '2', '3'], 'SC', 'toggle', mode='review',
                account_location='VN_SC', read_only=True,
            )

            self.assertEqual(result['changed_ids'], ['1', '2'])
            self.assertEqual(result['skipped_ids'], ['3'])
            self.assertEqual(store.state()['statuses']['1']['status'], 'PASS')
            self.assertEqual(store.state()['statuses']['2']['status'], 'C_Done')

    def test_vn_a_cannot_toggle_a_after_c_done_or_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'A')
            store.mark('12', 'C')
            before = store.state()['statuses']['12']

            result = store.mark('12', 'A', mode='annotation', account_location='VN_A')

            self.assertFalse(result['changed'])
            self.assertEqual(store.state()['statuses']['12'], before)

    def test_vn_a_can_toggle_a_with_nonstandard_a_value_before_later_stages(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store._write_unlocked({
                '12': {'A': 'C', 'C': '', 'SC': '', 'status': 'A'},
            })

            result = store.mark('12', 'A', mode='annotation', account_location='VN_A')

            self.assertTrue(result['changed'])
            self.assertEqual(store.state()['statuses']['12'], {
                'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done',
            })

    def test_stage_column_controls_toggle_when_status_is_another_stage(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('12', 'A')
            store.mark('12', 'C')
            store._write_unlocked({
                '12': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'C'},
            })

            store.mark('12', 'A')

            self.assertEqual(store.state()['statuses']['12'], {
                'A': '', 'C': '', 'SC': '', 'status': 'A',
            })

    def test_mark_many_sets_done_and_undo_without_changing_ineligible_ids(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene 01')
            store.mark('1', 'A')
            store.mark('2', 'A')
            store.mark('2', 'C')

            result = store.mark_many(['1', '2', '3'], 'C', 'done')

            self.assertEqual(result['changed_ids'], ['1'])
            self.assertEqual(result['skipped_ids'], ['2', '3'])
            self.assertEqual(store.state()['statuses']['2']['status'], 'C_Done')

            undo = store.mark_many(['1', '2'], 'C', 'undo')
            self.assertEqual(undo['changed_ids'], ['1', '2'])
            self.assertEqual(store.state()['statuses']['2']['status'], 'C')

    def test_status_file_name_uses_sanitized_scene_name(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = SceneStatusStore(temporary, 'Scene: 01/Task')
            self.assertEqual(
                store.path,
                Path(temporary) / '00.Data' / 'bpo3d_scene_status_Scene_ 01_Task.txt',
            )

    def test_workspace_copy_is_created_and_scene_copy_is_updated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            workspace = Path(temporary) / 'workspace'
            store = SceneStatusStore(root, 'Scene 01', workspace=workspace, review_key='review')

            store.mark('12', 'A')
            store.mark('12', 'C')

            workspace_path = workspace / 'scene_status' / 'Scene 01_review' / 'bpo3d_scene_status.txt'
            scene_path = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            self.assertTrue(workspace_path.is_file())
            self.assertTrue(scene_path.is_file())
            row = workspace_path.read_text('utf8').splitlines()[1].split('\t')
            self.assertEqual((row[0], row[1], row[5], row[9], row[13]), (
                '12', 'A_Done', 'C_Done', '', 'C_Done',
            ))
            self.assertEqual(scene_path.read_text('utf8'), workspace_path.read_text('utf8'))

    def test_sync_identifiers_adds_blank_rows_and_preserves_existing_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            workspace = Path(temporary) / 'workspace'
            store = SceneStatusStore(root, 'Scene 01', workspace=workspace, review_key='review')
            store.mark_many(
                ['1'], 'A', 'set', account_location='VN_A',
                target_status='A_Done', actor='VN_A · Lan',
            )
            previous = store.audit_state()['statuses']['1']

            self.assertTrue(store.sync_identifiers(['1', '2']))
            self.assertFalse(store.sync_identifiers(['1', '2']))

            statuses = store.audit_state()['statuses']
            self.assertEqual(statuses['1'], previous)
            self.assertEqual(statuses['2'], store._row({}))
            scene_copy = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            self.assertEqual(scene_copy.read_text('utf8'), store.path.read_text('utf8'))

    def test_scene_status_store_backfills_tracks_without_changing_existing_rows(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            workspace = Path(temporary) / 'workspace'
            key = 'a' * 64
            existing = SceneStatusStore(root, 'Scene 01', workspace=workspace, review_key=key)
            existing.mark_many(
                ['12'], 'A', 'set', account_location='VN_A',
                target_status='A_Done', actor='VN_A · Lan',
            )
            previous = existing.audit_state()['statuses']['12']

            with patch.object(server, 'WORK', workspace):
                store = server.scene_status_store({
                    'root': root,
                    'name': 'Scene 01',
                    'review_key': key,
                    'frame_order': [1, 2],
                    'tracks': [
                        {'id': 'track-12', 'label': '12', 'class': 'Car', 'frames': [1, 2]},
                        {'id': 'track-13', 'label': '13', 'class': 'Pedestrian', 'frames': [1]},
                    ],
                })

            statuses = store.audit_state()['statuses']
            self.assertEqual(statuses['12'], previous)
            self.assertEqual(statuses['13'], store._row({}))
            self.assertEqual(read_scene_tag_counts(store.tag_counts_path), {
                'version': 1,
                'classes': ['Car', 'Pedestrian'],
                'counts': {'12': {'Car': 2}, '13': {'Pedestrian': 1}},
            })
            with patch.object(server, 'WORK', workspace):
                server.scene_status_store({
                    'root': root, 'name': 'Scene 01', 'review_key': key,
                    'frame_order': [], 'tracks': [],
                })
            self.assertEqual(read_scene_tag_counts(store.tag_counts_path)['counts'], {
                '12': {'Car': 2}, '13': {'Pedestrian': 1},
            })

    def test_existing_scene_status_is_copied_to_workspace_on_first_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'scene'
            workspace = Path(temporary) / 'workspace'
            scene_path = root / '00.Data' / 'bpo3d_scene_status_Scene 01.txt'
            scene_path.parent.mkdir(parents=True)
            scene_path.write_text(
                'ID\tA\tC\tSC\tstatus\n12\tA_Done\t\t\tA_Done\n',
                encoding='utf8',
            )
            store = SceneStatusStore(root, 'Scene 01', workspace=workspace, review_key='review')

            store.sync_scene_copy()

            workspace_path = workspace / 'scene_status' / 'Scene 01_review' / 'bpo3d_scene_status.txt'
            self.assertTrue(workspace_path.is_file())
            self.assertTrue(workspace_path.read_text('utf8').startswith(
                'ID\tA\tA_account\tA_date_1\tA_date_2\tC\tC_account\tC_date_1\tC_date_2\t'
                'SC\tSC_account\tSC_date_1\tSC_date_2\tstatus\tstatus_date\n',
            ))
            self.assertEqual(workspace_path.read_text('utf8'), scene_path.read_text('utf8'))

    def test_ui_uses_the_scene_status_mark_endpoint_and_location_buttons(self):
        source = (PROJECT_ROOT / 'static' / 'app.js').read_text(encoding='utf8')
        self.assertIn("'/api/scene-status/mark'", source)
        self.assertIn("sceneStatusByTrackName[sceneStatusTrackName(t)]", source)
        self.assertIn("function sceneStatusTrackName(track)", source)
        self.assertIn("id:trackName", source)
        self.assertIn("store.migrate_identifiers(identifiers)", (PROJECT_ROOT / 'app' / 'server.py').read_text(encoding='utf8'))
        self.assertIn("function sceneStatusDisplayValue(state={},location,annotation=false)", source)
        self.assertIn("const stageValue=sceneStatusDisplayValue(sceneStatus,location,annotation)", source)
        self.assertIn("if(location==='VN_A')return scDone?'PASS':cDone?'C_Done':aDone?'A_Done':'A';", source)
        self.assertIn("if(location==='VN_C'&&annotation)return scDone?'PASS':cDone?'C_Done':aDone?'C':'A';", source)
        self.assertIn("if(location==='VN_C')return scDone?'PASS':cDone?'C_Done':aDone?'C':'A';", source)
        self.assertIn("if(location==='VN_SC')return !aDone?'A':!cDone?'C':scDone?'PASS':'SC';", source)
        self.assertIn("function sceneStatusHighest(state={})", source)
        self.assertIn("(location==='VN_A'&&['C_Done','PASS'].includes(highestStatus))", source)
        self.assertIn("(location==='VN_C'&&stageValue==='PASS')", source)
        self.assertIn("done.textContent=stageValue;", source)
        self.assertIn("sceneStatusFilter", source)
        self.assertIn("function sceneStatusFilterValue()", source)
        self.assertIn("function sceneStatusSearchValue(query)", source)
        self.assertIn("async function refreshSceneStatusFilter()", source)
        self.assertIn("api('/api/scene-status?scene_id='+encodeURIComponent(manifest.id))", source)
        self.assertIn("function sceneStatusHighest(state={})", source)
        self.assertIn("const status=sceneStatusHighest(state);", source)
        self.assertIn('/app.js?v=202612291306', (PROJECT_ROOT / 'static' / 'index.html').read_text(encoding='utf8'))
        self.assertIn('/editor.js?v=202612291305', (PROJECT_ROOT / 'static' / 'index.html').read_text(encoding='utf8'))
        html = (PROJECT_ROOT / 'static' / 'index.html').read_text(encoding='utf8')
        self.assertIn('id="accountLoginButton"', html)
        self.assertIn(
            "'X-Operator-Account':profile?encodeURIComponent(JSON.stringify(profile)):''",
            source,
        )
        saved_change_handler = source.split("saved.onchange=()=>{", 1)[1].split("};", 1)[0]
        self.assertNotIn("activate(", saved_change_handler)
        self.assertIn("login.onclick=()=>{if(!login.disabled&&selectedAccount)void activate(selectedAccount,true);};", source)
        self.assertIn("async function activate(value,closeSettingsOnSuccess=false)", source)
        self.assertIn("if(closeSettingsOnSuccess&&$('settingsDialog').open)$('settingsDialog').close();", source)
        self.assertIn("selectedAccount=profile;settingsStatus.textContent='';await fetchSaved();", source)
        editor_source = (PROJECT_ROOT / 'static' / 'editor.js').read_text(encoding='utf8')
        self.assertIn("annotationFilterButton.id='annotationObjectFilterButton'", editor_source)
        self.assertIn("content.append(document.getElementById('objectFilterPanel'))", editor_source)
        self.assertNotIn('annotationSceneStatusFilter', editor_source)
        self.assertIn(
            "return window.annotationReadOnly===true?mode==='review':operatorModeAvailable(mode);",
            source,
        )
        self.assertIn("window.operatorModeTabAvailable=operatorModeTabAvailable;", source)
        self.assertIn("window.operatorModeTabAvailable || window.operatorModeAvailable", editor_source)
        self.assertIn(
            "if (mode === 'annotation' && window.annotationReadOnly === true) mode = 'review';",
            editor_source,
        )
        self.assertIn("window.annotationReadOnly === true ? 'review' : (window.annotationRequestedMode || 'review')", editor_source)
        self.assertIn("if(workTimerPaused)return;", source)
        self.assertIn("return $('sceneStatusFilter').value;", source)
        self.assertIn("for(const id of ['objectFilterButton','annotationObjectFilterButton'])", source)
        self.assertIn("(['VN_A','VN_C','VN_SC'].includes(location)?'A':null)", source)
        self.assertIn("'VN_A':'A','VN_C':'C','VN_SC':'SC'", source)
        self.assertIn("||(location==='VN_A'&&!annotation)", source)
        self.assertIn("const actor=window.OperatorAccount?.actor?.()||'',identity=actor?' · '+actor:'';", source)
        self.assertIn("badge.title=[sceneLock.reason,!sceneLock.editable&&sceneLock.owner?'Khóa bởi '+sceneLock.owner:''].filter(Boolean).join(' · ')||text;", source)
        self.assertIn("const readOnly=window.annotationReadOnly===true||!sceneLock.editable;", source)
        self.assertIn("const readOnlyStatusAllowed=!sceneLock.editable&&!annotation&&!referenceMode&&(", source)
        self.assertIn("(location==='VN_C'&&['C','C_Done'].includes(stageValue))", source)
        self.assertIn("(location==='VN_SC'&&['SC','PASS'].includes(stageValue))", source)
        self.assertIn("||(readOnly&&!readOnlyStatusAllowed)", source)
        self.assertIn("const readOnlyBulkAllowed=!sceneLock.editable&&!referenceMode&&", source)
        self.assertIn("((window.annotationReadOnly===true||!sceneLock.editable)&&!readOnlyBulkAllowed)", source)
        self.assertIn("action:'set',target_status:targetStatus,location,mode,", source)
        for status in ('A', 'A_Done', 'C', 'C_Done', 'SC', 'PASS'):
            self.assertIn(f'value="{status}"', html)
        self.assertIn("setupSceneStatusBulk()", source)
        self.assertIn("'/api/scene-status/batch'", source)
        server_source = (PROJECT_ROOT / 'app' / 'server.py').read_text(encoding='utf8')
        self.assertIn("q.get('include_audit',['0'])[0]=='1'", server_source)
        mark_route = server_source.split("if self.path == '/api/scene-status/mark'", 1)[1].split(
            "if self.path == '/api/scene-status/batch'", 1,
        )[0]
        batch_route = server_source.split("if self.path == '/api/scene-status/batch'", 1)[1].split(
            "if self.path == '/api/shutdown'", 1,
        )[0]
        self.assertIn("SCENE_LOCKS.require(item['root'],d.get('_scene_lock_token'))", mark_route)
        self.assertIn("if mode!='review' or location not in ('VN_C','VN_SC'):", mark_route)
        self.assertIn("read_only=read_only", mark_route)
        self.assertIn("SCENE_LOCKS.require(item['root'],d.get('_scene_lock_token'))", batch_route)
        self.assertIn("if d.get('mode')!='review' or location not in ('VN_C','VN_SC') or action!='set':", batch_route)
        self.assertIn("target_status=d.get('target_status')", batch_route)
        self.assertIn("read_only=read_only,", batch_route)
        self.assertIn("const locationCode=annotation", source)
        self.assertIn("mode:$('instances').dataset.panelMode", source)
        self.assertIn("location:window.OperatorAccount?.read()?.location", source)
        self.assertIn("done.title=status?`Trạng thái Scene: ${stageValue}`:", source)
        self.assertIn(
            "async function setSceneStatusDone(trackName){\n if(!manifest||tagPercentBusy)return;",
            source,
        )
        self.assertIn("if(location==='VN_A')return mode==='annotation';", source)
        identity_sync = source.split("async function syncOperatorIdentity()", 1)[1].split(
            "function updateSceneCaption", 1,
        )[0]
        self.assertIn(
            "if(!referenceMode&&!window.annotationReadOnly&&!operatorModeAvailable(requestedMode))",
            identity_sync,
        )


if __name__ == '__main__':
    unittest.main()
