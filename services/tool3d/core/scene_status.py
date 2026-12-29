"""Per-scene review workflow status stored in a tab-separated text file."""
from datetime import datetime
import json
import re
from pathlib import Path

from review_error_storage import atomic_json, file_lock


LEGACY_HEADER = 'ID\tA\tC\tSC\tstatus'
TAG_COUNTS_FILENAME = 'bpo3d_scene_tag_counts.json'
STATUS_FIELDS = ('A', 'C', 'SC', 'status')
PREVIOUS_FIELDS = (
    'A', 'C', 'SC', 'status', 'A_date', 'C_date', 'SC_date', 'status_date',
    'A_account', 'C_account', 'SC_account',
)
PREVIOUS_HEADER = 'ID\t' + '\t'.join(PREVIOUS_FIELDS)
CURRENT_FIELDS = (
    'A', 'A_account', 'A_date', 'C', 'C_account', 'C_date',
    'SC', 'SC_account', 'SC_date', 'status', 'status_date',
)
CURRENT_HEADER = 'ID\t' + '\t'.join(CURRENT_FIELDS)
FIELDS = (
    'A', 'A_account', 'A_date_1', 'A_date_2',
    'C', 'C_account', 'C_date_1', 'C_date_2',
    'SC', 'SC_account', 'SC_date_1', 'SC_date_2',
    'status', 'status_date',
)
HEADER = 'ID\t' + '\t'.join(FIELDS)
LOCATIONS = {'A': 'A', 'C': 'C', 'SC': 'SC'}
TARGET_STATUSES = {
    'VN_A': {'A', 'A_Done'},
    'VN_C': {'A', 'C', 'C_Done'},
    'VN_SC': {'A', 'C', 'SC', 'PASS'},
}
TARGET_STATUS_ROWS = {
    'A': {'A': '', 'C': '', 'SC': '', 'status': 'A'},
    'A_Done': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done'},
    'C': {'A': 'A_Done', 'C': '', 'SC': '', 'status': 'A_Done'},
    'C_Done': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
    'SC': {'A': 'A_Done', 'C': 'C_Done', 'SC': '', 'status': 'C_Done'},
    'PASS': {'A': 'A_Done', 'C': 'C_Done', 'SC': 'SC_Done', 'status': 'PASS'},
}


def _read_status_file_unlocked(path):
    path = Path(path)
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    if not lines or lines[0] not in (
        LEGACY_HEADER, PREVIOUS_HEADER, CURRENT_HEADER, HEADER,
    ):
        raise ValueError('File trạng thái Scene không hợp lệ')
    fields = (
        FIELDS if lines[0] == HEADER else
        CURRENT_FIELDS if lines[0] == CURRENT_HEADER else
        PREVIOUS_FIELDS if lines[0] == PREVIOUS_HEADER else
        STATUS_FIELDS
    )
    statuses = {}
    for line in lines[1:]:
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) != len(fields) + 1 or not parts[0]:
            raise ValueError('File trạng thái Scene không hợp lệ')
        statuses[parts[0]] = SceneStatusStore._row(dict(zip(fields, parts[1:])))
    return statuses


def read_status_file(path):
    path = Path(path)
    with file_lock(path):
        if not path.is_file():
            return {}
        return _read_status_file_unlocked(path)


def _normalize_tag_counts(value):
    if not isinstance(value, dict) or value.get('version') != 1:
        raise ValueError('File thống kê tag Scene không hợp lệ')
    classes = value.get('classes')
    counts = value.get('counts')
    if (
        not isinstance(classes, list)
        or any(not isinstance(name, str) or not name.strip() for name in classes)
        or len(set(classes)) != len(classes)
        or not isinstance(counts, dict)
    ):
        raise ValueError('File thống kê tag Scene không hợp lệ')
    normalized = {}
    for ident, class_counts in counts.items():
        if not isinstance(ident, str) or not ident or not isinstance(class_counts, dict):
            raise ValueError('File thống kê tag Scene không hợp lệ')
        normalized[ident] = {}
        for class_name, count in class_counts.items():
            if (
                not isinstance(class_name, str) or not class_name.strip()
                or class_name not in classes
                or isinstance(count, bool) or not isinstance(count, int) or count < 0
            ):
                raise ValueError('File thống kê tag Scene không hợp lệ')
            normalized[ident][class_name] = count
    return {'version': 1, 'classes': sorted(classes, key=str.casefold), 'counts': normalized}


def read_scene_tag_counts(path):
    path = Path(path)
    with file_lock(path):
        if not path.is_file():
            return None
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError('File thống kê tag Scene không hợp lệ') from error
    return _normalize_tag_counts(value)


class SceneStatusStore:
    def __init__(self, root, scene_name=None, workspace=None, review_key=None):
        self.root = Path(root)
        safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(scene_name or self.root.name)).strip(' .')
        safe_name = safe_name[:120].rstrip(' .') or self.root.name
        self.scene_path = self.root / '00.Data' / f'bpo3d_scene_status_{safe_name}.txt'
        key = re.sub(r'[^A-Za-z0-9_-]', '', str(review_key or 'scene')) or 'scene'
        self.workspace_path = (
            Path(workspace) / 'scene_status' / f'{safe_name}_{key}' / 'bpo3d_scene_status.txt'
            if workspace else None
        )
        self.path = self.workspace_path or self.scene_path
        self.tag_counts_path = self.path.with_name(TAG_COUNTS_FILENAME)

    @staticmethod
    def _row(value):
        if not isinstance(value, dict):
            raise ValueError('Trạng thái Scene không hợp lệ')
        row = {field: value.get(field, '') for field in FIELDS}
        for stage in ('A', 'C', 'SC'):
            first_date = f'{stage}_date_1'
            if first_date not in value:
                row[first_date] = value.get(f'{stage}_date', '')
        if any(not isinstance(item, str) for item in row.values()):
            raise ValueError('Trạng thái Scene không hợp lệ')
        for stage in ('A', 'C', 'SC'):
            first_date = f'{stage}_date_1'
            latest_date = f'{stage}_date_2' if row[f'{stage}_date_2'] else first_date
            row[f'{stage}_date'] = row[latest_date]
        return row

    def _read_unlocked(self):
        if not self.path.is_file():
            if self.workspace_path is not None and self.scene_path.is_file():
                self._copy_scene_to_workspace()
            else:
                return {}
        if not self.path.is_file():
            return {}
        return _read_status_file_unlocked(self.path)

    def _write_unlocked(self, statuses, target=None):
        rows = [HEADER]
        for ident in sorted(statuses, key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value)):
            if any(character in ident for character in '\t\r\n'):
                raise ValueError('ID trạng thái Scene không hợp lệ')
            row = self._row(statuses[ident])
            rows.append('\t'.join([ident, *(row[field] for field in FIELDS)]))
        target = target or self.path
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix('.txt.tmp')
        temporary.write_text('\n'.join(rows) + '\n', encoding='utf8')
        temporary.replace(target)

    def migrate_identifiers(self, identifier_map):
        mapping = {
            str(old).strip(): str(new).strip()
            for old, new in identifier_map.items()
            if str(old).strip() and str(new).strip() and str(old).strip() != str(new).strip()
        }
        if any(any(character in ident for character in '\t\r\n') for ident in mapping.values()):
            raise ValueError('trackName không hợp lệ cho file trạng thái Scene')
        changed = False
        migrated = {}
        with file_lock(self.path):
            statuses = self._read_unlocked()
            legacy = (
                self.path.is_file()
                and self.path.read_text(encoding='utf-8-sig').splitlines()[0] != HEADER
            )
            for ident, row in statuses.items():
                new_ident = mapping.get(ident, ident)
                if new_ident in migrated and migrated[new_ident] != row:
                    raise ValueError(f'Không thể đổi ID {ident} vì trackName {new_ident} đã có trạng thái khác')
                migrated[new_ident] = row
            changed = migrated != statuses or legacy
            if changed:
                self._write_unlocked(migrated)
        if changed and self.workspace_path is not None:
            self._write_scene_copy(migrated)
        return changed

    def sync_identifiers(self, identifiers):
        normalized = {str(ident).strip() for ident in identifiers if str(ident).strip()}
        if any(any(character in ident for character in '\t\r\n') for ident in normalized):
            raise ValueError('ID trạng thái Scene không hợp lệ')
        with file_lock(self.path):
            statuses = self._read_unlocked()
            missing = normalized.difference(statuses)
            if not missing:
                return False
            for ident in missing:
                statuses[ident] = self._row({})
            self._write_unlocked(statuses)
            if self.workspace_path is not None:
                self._write_scene_copy(statuses)
        return True

    def sync_tag_counts(self, counts):
        if not isinstance(counts, dict):
            raise ValueError('Thống kê tag Scene không hợp lệ')
        classes = set()
        normalized = {}
        for ident, class_counts in counts.items():
            ident = str(ident).strip()
            if not ident or any(character in ident for character in '\t\r\n') or not isinstance(class_counts, dict):
                raise ValueError('Thống kê tag Scene không hợp lệ')
            normalized[ident] = {}
            for class_name, count in class_counts.items():
                if (
                    not isinstance(class_name, str) or not class_name.strip()
                    or isinstance(count, bool) or not isinstance(count, int) or count < 0
                ):
                    raise ValueError('Thống kê tag Scene không hợp lệ')
                normalized[ident][class_name] = count
                classes.add(class_name)
        value = _normalize_tag_counts({
            'version': 1,
            'classes': sorted(classes, key=str.casefold),
            'counts': normalized,
        })
        with file_lock(self.tag_counts_path):
            if self.tag_counts_path.is_file():
                try:
                    existing = _normalize_tag_counts(
                        json.loads(self.tag_counts_path.read_text(encoding='utf-8'))
                    )
                except (OSError, json.JSONDecodeError, ValueError):
                    existing = None
                if existing == value:
                    return False
            atomic_json(self.tag_counts_path, value)
        return True

    def _copy_scene_to_workspace(self):
        with file_lock(self.scene_path):
            if self.path.is_file() or not self.scene_path.is_file():
                return
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.txt.tmp')
            temporary.write_bytes(self.scene_path.read_bytes())
            temporary.replace(self.path)

    def state(self):
        with file_lock(self.path):
            statuses = self._read_unlocked()
        return {'statuses': self._public_statuses(statuses), 'file': str(self.path)}

    def audit_state(self):
        with file_lock(self.path):
            statuses = self._read_unlocked()
        return {'statuses': statuses, 'file': str(self.path)}

    def sync_scene_copy(self):
        if self.workspace_path is None:
            return
        with file_lock(self.path):
            statuses = self._read_unlocked()
            self._write_unlocked(statuses)
        self._write_scene_copy(statuses)

    def mark(self, ident, location, mode='review', account_location=None, read_only=False, actor=None):
        ident = str(ident or '').strip()
        location = LOCATIONS.get(location)
        if not ident or location is None:
            raise ValueError('ID hoặc vị trí trạng thái không hợp lệ')
        return self.mark_many(
            [ident], location, 'toggle', mode=mode, account_location=account_location,
            read_only=read_only, actor=actor,
        )

    def mark_many(
        self, identifiers, location, action='done', mode='review', account_location=None,
        read_only=False, target_status=None, actor=None,
    ):
        location = LOCATIONS.get(location)
        if location is None:
            raise ValueError('Vị trí trạng thái không hợp lệ')
        if mode not in ('annotation', 'review'):
            raise ValueError('Chế độ trạng thái không hợp lệ')
        if account_location is not None and account_location not in ('VN_A', 'VN_C', 'VN_SC'):
            raise ValueError('Account trạng thái không hợp lệ')
        if not isinstance(read_only, bool):
            raise ValueError('Chế độ chỉ xem không hợp lệ')
        if action not in ('done', 'undo', 'toggle', 'set'):
            raise ValueError('Hành động trạng thái hàng loạt không hợp lệ')
        if action == 'set':
            if target_status not in TARGET_STATUSES.get(account_location, set()):
                raise ValueError('Trạng thái mục tiêu không thuộc quyền của Account')
            if read_only and (mode != 'review' or account_location not in ('VN_C', 'VN_SC')):
                raise ValueError('Account không được đổi trạng thái khi chỉ xem')
        if not isinstance(identifiers, list) or len(identifiers) > 10000:
            raise ValueError('Danh sách ID trạng thái không hợp lệ')
        identifiers = [str(ident).strip() for ident in identifiers]
        if any(not ident for ident in identifiers):
            raise ValueError('Danh sách ID trạng thái không hợp lệ')
        with file_lock(self.path):
            statuses = self._read_unlocked()
            changed = []
            skipped = []
            changed_on = datetime.now().astimezone().date().isoformat()
            actor = ' '.join(str(actor or '').replace('\t', ' ').split())
            for ident in identifiers:
                row = statuses.get(ident, self._row({}))
                previous = dict(row)
                self._apply_action(
                    row, location, action, mode, account_location, read_only, target_status,
                )
                if row == previous:
                    skipped.append(ident)
                    continue
                self._stamp_changes(previous, row, actor, changed_on)
                statuses[ident] = row
                changed.append(ident)
            if changed:
                self._write_unlocked(statuses)
                if self.workspace_path is not None:
                    self._write_scene_copy(statuses)
        return {
            'changed': bool(changed), 'changed_ids': changed, 'skipped_ids': skipped,
            'statuses': self._public_statuses(statuses), 'file': str(self.path),
            **({
                'status': self._public_statuses({identifiers[0]: statuses.get(identifiers[0], {})})[identifiers[0]]
            } if len(identifiers) == 1 else {}),
        }

    @staticmethod
    def _public_statuses(statuses):
        return {
            ident: {field: row.get(field, '') for field in ('A', 'C', 'SC', 'status')}
            for ident, row in statuses.items()
        }

    @staticmethod
    def _stamp_changes(previous, row, actor, changed_on):
        for stage in ('A', 'C', 'SC'):
            if previous[stage] != row[stage] and row[stage] == f'{stage}_Done':
                first_date = f'{stage}_date_1'
                latest_date = f'{stage}_date_2'
                if row[first_date]:
                    row[latest_date] = changed_on
                else:
                    row[first_date] = changed_on
                row[f'{stage}_account'] = actor
            row[f'{stage}_date'] = row[f'{stage}_date_2'] or row[f'{stage}_date_1']
        if previous['status'] != row['status']:
            row['status_date'] = changed_on

    @staticmethod
    def _apply_action(
        row, location, action, mode='review', account_location=None, read_only=False,
        target_status=None,
    ):
        if action == 'set':
            if account_location == 'VN_A' and (
                row['C'] == 'C_Done' or row['SC'] == 'SC_Done'
                or row['status'] in ('C_Done', 'PASS')
            ):
                return
            if account_location == 'VN_C' and (
                row['SC'] == 'SC_Done' or row['status'] == 'PASS'
            ):
                return
            row.update(TARGET_STATUS_ROWS[target_status])
            return
        if action == 'toggle' and account_location == 'VN_SC':
            if read_only:
                if mode != 'review' or location != 'SC':
                    return
                if row['SC'] == 'SC_Done' or row['status'] == 'PASS':
                    row.update(SC='', status='C_Done')
                elif row['C'] == 'C_Done' or row['status'] == 'C_Done':
                    row.update(SC='SC_Done', status='PASS')
                return
            if row['SC'] == 'SC_Done' or row['status'] == 'PASS':
                row.update(A='', C='', SC='', status='A')
            elif row['C'] == 'C_Done' or row['status'] == 'C_Done':
                row.update(SC='SC_Done', status='PASS')
            elif row['A'] == 'A_Done' or row['status'] == 'A_Done':
                row.update(C='C_Done', status='C_Done')
            else:
                row.update(A='A_Done', C='', SC='', status='A_Done')
            return
        if action == 'toggle' and mode == 'annotation' and account_location == 'VN_C':
            if row['SC'] == 'SC_Done' or row['status'] == 'PASS':
                return
            if row['C'] == 'C_Done' or row['status'] == 'C_Done':
                row.update(A='', C='', status='A')
            elif row['A'] == 'A_Done' or row['status'] == 'A_Done':
                row.update(A='A_Done', C='C_Done', status='C_Done')
            else:
                row.update(A='A_Done', C='', status='A_Done')
            return
        if action == 'toggle' and mode == 'review' and account_location == 'VN_C' and location == 'C':
            if row['SC'] == 'SC_Done' or row['status'] == 'PASS':
                return
            if read_only:
                if row['C'] == 'C_Done' or row['status'] == 'C_Done':
                    row.update(A='A_Done', C='', status='C')
                elif row['A'] == 'A_Done' or row['status'] == 'A_Done':
                    row.update(C='C_Done', status='C_Done')
                return
            if row['C'] == 'C_Done' or row['status'] == 'C_Done':
                row.update(A='', C='', status='A')
            elif row['A'] == 'A_Done' or row['status'] == 'A_Done':
                row.update(C='C_Done', status='C_Done')
            else:
                row.update(A='A_Done', C='', status='A_Done')
            return
        if location == 'A':
            if action == 'done' and row['A'] != 'A_Done' and row['C'] != 'C_Done' and row['SC'] != 'SC_Done' and row['status'] not in ('C_Done', 'PASS'):
                row.update(A='A_Done', status='A_Done')
            elif action == 'undo' and row['A'] == 'A_Done' and not row['C'] and not row['SC'] and row['status'] not in ('C_Done', 'PASS'):
                row.update(A='', status='A')
            elif action == 'toggle':
                if row['A'] == 'A_Done':
                    if not row['C'] and not row['SC'] and row['status'] not in ('C_Done', 'PASS'):
                        row.update(A='', status='A')
                elif row['C'] != 'C_Done' and row['SC'] != 'SC_Done' and row['status'] not in ('C_Done', 'PASS'):
                    row.update(A='A_Done', status='A_Done')
        elif location == 'C':
            if action == 'done' and row['A'] == 'A_Done' and row['C'] != 'C_Done':
                row.update(C='C_Done', status='C_Done')
            elif action == 'undo' and row['C'] == 'C_Done' and not row['SC']:
                row.update(C='', status='C')
            elif action == 'toggle':
                if row['C'] == 'C_Done' or row['status'] == 'C_Done':
                    if not row['SC']:
                        row.update(C='', status='C')
                elif row['A'] == 'A_Done' and row['C'] in ('', 'C'):
                    row.update(C='C_Done', status='C_Done')
        elif location == 'SC':
            if action == 'done' and row['C'] == 'C_Done' and row['SC'] != 'SC_Done':
                row.update(SC='SC_Done', status='PASS')
            elif action == 'undo' and row['SC'] == 'SC_Done':
                row.update(SC='', status='C_Done')
            elif action == 'toggle' and row['C'] == 'C_Done':
                if row['SC'] == 'SC_Done':
                    row.update(SC='', status='C_Done')
                elif row['SC'] == '':
                    row.update(SC='SC_Done', status='PASS')

    def _write_scene_copy(self, statuses):
        with file_lock(self.scene_path):
            self._write_unlocked(statuses, target=self.scene_path)
