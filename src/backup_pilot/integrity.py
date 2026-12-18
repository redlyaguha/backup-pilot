"""Validate completed snapshots and their SHA-256 manifests."""
import hashlib
import json
from pathlib import Path
import os
import re
import stat

from .errors import BackupPilotError
from .profiles import check_plain_path

ID = re.compile(r'\d{8}T\d{12}Z-[0-9a-f]{8}', re.ASCII)
HASH = re.compile(r'[0-9a-f]{64}', re.ASCII)


def _safe_relative(name):
    if not isinstance(name, str) or not name or '\x00' in name:
        return False
    if os.name == 'nt' and (':' in name or '\\' in name):
        return False
    try:
        if os.fsdecode(os.fsencode(name)) != name:
            return False
    except UnicodeError:
        return False
    return all(part not in ('', '.', '..') for part in name.split('/'))


def _manifest(profile, snapshot_id):
    if not isinstance(snapshot_id, str) or not ID.fullmatch(snapshot_id):
        raise BackupPilotError('Неверный ID завершённого snapshot.', 2)
    snapshot = profile.destination / profile.name / snapshot_id
    check_plain_path(snapshot)
    try:
        for path in (snapshot, snapshot / 'data'):
            if not stat.S_ISDIR(path.lstat().st_mode):
                raise BackupPilotError('Snapshot/data должен быть обычным каталогом.', 5)
        for name in ('snapshot.json', 'manifest.json'):
            path = snapshot / name
            check_plain_path(path)
            if not stat.S_ISREG(path.lstat().st_mode):
                raise BackupPilotError('Метаданные должны быть обычным файлом.', 5)
        metadata = json.loads((snapshot / 'snapshot.json').read_text(encoding='utf-8'))
        manifest = json.loads((snapshot / 'manifest.json').read_text(encoding='utf-8'))
        from datetime import datetime, timedelta
        for record in (metadata, manifest):
            if (not isinstance(record, dict) or type(record.get('schema_version')) is not int
                    or record['schema_version'] != 1 or record.get('profile') != profile.name
                    or record.get('snapshot_id') != snapshot_id):
                raise ValueError('metadata identity')
        stamp = datetime.fromisoformat(metadata['completed_at'])
        if stamp.utcoffset() != timedelta(0):
            raise ValueError('completion timestamp')
        files = manifest['files']
        if not isinstance(files, list):
            raise ValueError('files')
        seen = set()
        for item in files:
            if not isinstance(item, dict):
                raise ValueError('file entry')
            name, digest = item.get('path'), item.get('sha256')
            if (not _safe_relative(name) or name in seen
                    or not isinstance(digest, str) or not HASH.fullmatch(digest)):
                raise ValueError('file path/hash')
            seen.add(name)
        dirs = manifest.get('directories', [])
        if (not isinstance(dirs, list) or not all(map(_safe_relative, dirs))
                or len(set(dirs)) != len(dirs) or seen.intersection(dirs)):
            raise ValueError('directory list')
        return snapshot, files, manifest.get('directories')
    except (FileNotFoundError, KeyError, ValueError, TypeError, RecursionError) as exc:
        raise BackupPilotError('Некорректные или отсутствующие метаданные snapshot/manifest.', 5) from exc


def read_manifest(profile, snapshot_id):
    return _manifest(profile, snapshot_id)[:2]


def verify_snapshot(profile, snapshot_id):
    snapshot, files, directories = _manifest(profile, snapshot_id)
    expected = {item['path'] for item in files}
    actual, folders = set(), set()
    root = snapshot / 'data'
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            mode = path.lstat().st_mode
            name = path.relative_to(root).as_posix()
            if stat.S_ISREG(mode):
                actual.add(name)
            elif stat.S_ISDIR(mode):
                folders.add(name)
                pending.append(path)
            else:
                raise BackupPilotError('Integrity violation: специальный файл.', 5)
    missing = expected - actual
    if missing:
        raise BackupPilotError('Integrity violation: файл отсутствует ' + min(missing), 5)
    if actual != expected or (directories is not None and set(directories) != folders):
        raise BackupPilotError('Integrity violation: состав копии не совпадает с manifest.', 5)
    for item in files:
        path = snapshot / 'data' / item['path']
        try:
            check_plain_path(path)
            if not stat.S_ISREG(path.lstat().st_mode):
                raise BackupPilotError('Integrity violation: не обычный файл.', 5)
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            if digest.hexdigest() != item['sha256']:
                raise BackupPilotError('Integrity violation: hash mismatch for ' + item['path'], 5)
        except FileNotFoundError as exc:
            raise BackupPilotError('Integrity violation: файл отсутствует ' + item['path'], 5) from exc
        except BackupPilotError as exc:
            raise BackupPilotError(str(exc), 5) from exc
    return snapshot, files, sorted(folders)
