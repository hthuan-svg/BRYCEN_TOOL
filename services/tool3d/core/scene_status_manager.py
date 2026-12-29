"""Read-only aggregation helpers for the local scene status dashboard."""
from datetime import date, datetime
import hashlib
from pathlib import Path
import re

from core.scene_status import TAG_COUNTS_FILENAME, read_scene_tag_counts, read_status_file


STATUS_FILENAME = 'bpo3d_scene_status.txt'
_SCENE_KEY = re.compile(r'^(?P<name>.+)_(?P<key>[0-9a-fA-F]{64})$')
_COUNT_FIELDS = ('total_ids', 'a_done', 'c_done', 'sc_done', 'pass')


def _counts(statuses):
    return {
        'total_ids': len(statuses),
        'a_done': sum(row['A'] == 'A_Done' for row in statuses.values()),
        'c_done': sum(row['C'] == 'C_Done' for row in statuses.values()),
        'sc_done': sum(row['SC'] == 'SC_Done' for row in statuses.values()),
        'pass': sum(row['status'] == 'PASS' for row in statuses.values()),
    }


def _scene_identity(folder_name):
    match = _SCENE_KEY.fullmatch(folder_name)
    if match:
        return match.group('name'), match.group('key')
    return folder_name, ''


def _scene_groups(workspace):
    root = Path(workspace) / 'scene_status'
    entries = []
    if root.is_dir():
        for folder in sorted(root.iterdir(), key=lambda item: item.name.casefold()):
            if folder.is_symlink() or not folder.is_dir():
                continue
            path = folder / STATUS_FILENAME
            if not path.is_file():
                continue
            name, review_key = _scene_identity(folder.name)
            entry = {
                'folder_key': folder.name,
                'name': name,
                'review_key': review_key,
                'modified_at': '',
                'modified_ns': 0,
                'statuses': {},
                'error': '',
                'tag_counts': None,
                'tag_counts_modified_ns': 0,
                'tag_counts_error': '',
            }
            try:
                stat = path.stat()
                entry['modified_ns'] = stat.st_mtime_ns
                entry['modified_at'] = datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec='minutes')
                entry['statuses'] = read_status_file(path)
            except (OSError, ValueError) as error:
                entry['error'] = str(error)
            tag_counts_path = folder / TAG_COUNTS_FILENAME
            try:
                entry['tag_counts'] = read_scene_tag_counts(tag_counts_path)
                if entry['tag_counts'] is not None:
                    entry['tag_counts_modified_ns'] = tag_counts_path.stat().st_mtime_ns
            except (OSError, ValueError) as error:
                entry['tag_counts_error'] = str(error)
            entries.append(entry)

    grouped = {}
    for entry in entries:
        grouped.setdefault(entry['name'].casefold(), []).append(entry)

    groups = []
    for copies in grouped.values():
        copies.sort(key=lambda item: (item['modified_ns'], item['folder_key'].casefold()))
        latest = copies[-1]
        statuses = {}
        for copy in copies:
            for ident, row in copy['statuses'].items():
                statuses[ident] = {
                    **row,
                    'source_review_key': copy['review_key'] or copy['folder_key'],
                }
        tag_counts = {}
        tag_counts_available = set()
        tag_classes = set()
        for copy in sorted(
            copies,
            key=lambda item: (item['tag_counts_modified_ns'], item['folder_key'].casefold()),
        ):
            snapshot = copy['tag_counts']
            if snapshot is None:
                continue
            tag_classes.update(snapshot['classes'])
            for ident in copy['statuses']:
                tag_counts[ident] = snapshot['counts'].get(ident, {})
                tag_counts_available.add(ident)
        errors = [
            f"{copy['folder_key']}: {copy['error']}"
            for copy in copies if copy['error']
        ]
        tag_errors = [
            f"{copy['folder_key']}: {copy['tag_counts_error']}"
            for copy in copies if copy['tag_counts_error']
        ]
        scene_key = hashlib.sha256(latest['name'].casefold().encode('utf-8')).hexdigest()
        groups.append({
            'key': scene_key,
            'name': latest['name'],
            'review_key': latest['review_key'],
            'modified_at': latest['modified_at'],
            'copies': len(copies),
            'statuses': statuses,
            'tag_counts': tag_counts,
            'tag_counts_available': tag_counts_available,
            'tag_classes': sorted(tag_classes, key=str.casefold),
            'error': '; '.join(errors) if errors and not statuses else '',
            'warning': '; '.join([
                *(errors if statuses else []),
                *tag_errors,
            ]),
        })
    return sorted(groups, key=lambda item: item['name'].casefold())


def scene_status_overview(workspace):
    scenes = []
    for group in _scene_groups(workspace):
        scenes.append({
            **{field: group[field] for field in (
                'key', 'name', 'review_key', 'modified_at', 'copies', 'error', 'warning',
            )},
            **_counts(group['statuses']),
        })
    totals = {'scene_count': len(scenes), **{field: 0 for field in _COUNT_FIELDS}}
    for scene in scenes:
        for field in _COUNT_FIELDS:
            totals[field] += scene[field]
    return {'totals': totals, 'scenes': scenes}


def scene_status_detail(workspace, key):
    if not isinstance(key, str) or not re.fullmatch(r'[0-9a-f]{64}', key):
        raise ValueError('Mã cảnh không hợp lệ')
    group = next(
        (scene for scene in _scene_groups(workspace) if scene['key'] == key),
        None,
    )
    if group is None:
        raise ValueError('Không tìm thấy cảnh')
    return {
        **{field: group[field] for field in (
            'key', 'name', 'review_key', 'copies', 'error', 'warning',
        )},
        'tag_classes': group['tag_classes'],
        'statuses': [
            {
                'id': ident,
                **group['statuses'][ident],
                'class_name': ', '.join(sorted(
                    (
                        class_name for class_name, count
                        in group['tag_counts'].get(ident, {}).items()
                        if count > 0
                    ),
                    key=str.casefold,
                )),
                'tag_counts_available': ident in group['tag_counts_available'],
                'tag_counts': group['tag_counts'].get(ident, {}),
                'tag_total': sum(group['tag_counts'].get(ident, {}).values()),
            }
            for ident in sorted(
                group['statuses'],
                key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value),
            )
        ],
    }


def scene_status_account_stats(workspace, selected_date):
    if not isinstance(selected_date, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', selected_date):
        raise ValueError('Ngày thống kê không hợp lệ')
    try:
        if date.fromisoformat(selected_date).isoformat() != selected_date:
            raise ValueError('Ngày thống kê không hợp lệ')
    except ValueError as error:
        raise ValueError('Ngày thống kê không hợp lệ') from error

    account_rows = {}
    details = []
    completed_ids = set()
    active_scenes = set()
    for scene in _scene_groups(workspace):
        for ident, row in scene['statuses'].items():
            for stage, status in (('A', 'A_Done'), ('C', 'C_Done'), ('SC', 'SC_Done')):
                if row[stage] != status or row[f'{stage}_date'] != selected_date:
                    continue
                account = row[f'{stage}_account'].strip() or 'Không rõ account'
                account_row = account_rows.setdefault(account, {
                    'account': account,
                    'a_done': 0,
                    'c_done': 0,
                    'sc_done': 0,
                    'confirmations': 0,
                    'ids': set(),
                    'scenes': set(),
                })
                account_row[f'{stage.lower()}_done'] += 1
                account_row['confirmations'] += 1
                account_row['ids'].add((scene['key'], ident))
                account_row['scenes'].add(scene['key'])
                completed_ids.add((scene['key'], ident))
                active_scenes.add(scene['key'])
                details.append({
                    'account': account,
                    'scene': scene['name'],
                    'scene_key': scene['key'],
                    'id': ident,
                    'stage': stage,
                    'date': selected_date,
                })

    accounts = [
        {
            'account': row['account'],
            'a_done': row['a_done'],
            'c_done': row['c_done'],
            'sc_done': row['sc_done'],
            'confirmations': row['confirmations'],
            'unique_ids': len(row['ids']),
            'scene_count': len(row['scenes']),
        }
        for row in sorted(
            account_rows.values(),
            key=lambda item: (item['account'] == 'Không rõ account', item['account'].casefold()),
        )
    ]
    details.sort(key=lambda item: (
        item['account'] == 'Không rõ account',
        item['account'].casefold(),
        item['scene'].casefold(),
        not item['id'].isdigit(),
        int(item['id']) if item['id'].isdigit() else item['id'],
        ('A', 'C', 'SC').index(item['stage']),
    ))
    return {
        'date': selected_date,
        'totals': {
            'account_count': len(accounts),
            'scene_count': len(active_scenes),
            'unique_ids': len(completed_ids),
            'a_done': sum(row['a_done'] for row in accounts),
            'c_done': sum(row['c_done'] for row in accounts),
            'sc_done': sum(row['sc_done'] for row in accounts),
            'confirmations': sum(row['confirmations'] for row in accounts),
        },
        'accounts': accounts,
        'details': details,
    }
