"""Plan retention conservatively; apply re-plans under the profile lock."""
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
from .backup import MAX_DIRECTORY_DEPTH, list_snapshots
from .errors import BackupPilotError
from .integrity import verify_snapshot
from .locking import profile_lock
from .profiles import check_plain_path

@dataclass(frozen=True)
class RetentionPlan:
    keep: tuple[Path, ...]
    remove: tuple[Path, ...]

def _check_snapshot(profile, snapshot):
    _, _, folders = verify_snapshot(profile, snapshot.name)
    if any(len(Path(folder).parts) > MAX_DIRECTORY_DEPTH for folder in folders):
        raise BackupPilotError('Слишком глубокая копия для безопасной очистки.', 5)
    if {p.name for p in snapshot.iterdir()} != {'snapshot.json', 'manifest.json', 'data'}:
        raise BackupPilotError('Посторонние данные в каталоге копии.', 5)


def plan_retention(profile):
    eligible = []
    for snapshot in list_snapshots(profile):
        try:
            _check_snapshot(profile, snapshot)
        except BackupPilotError as error:
            if error.code == 3:
                raise
            continue
        eligible.append(snapshot)
    eligible.sort(key=lambda p: p.name)
    count = max(1, profile.keep_last)
    return RetentionPlan(tuple(eligible[-count:]), tuple(eligible[:-count]))

def apply_retention(profile):
    if not shutil.rmtree.avoids_symlink_attacks:
        raise BackupPilotError('Безопасное удаление требует Linux с поддержкой dir_fd.', 4)
    with profile_lock(profile):
        plan = plan_retention(profile)
        root = profile.destination / profile.name
        if not plan.remove:
            return plan
        check_plain_path(root)
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for snapshot in plan.remove:
                _check_snapshot(profile, snapshot)
                _check_snapshot(profile, plan.keep[-1])
                if not os.path.samestat(os.fstat(fd), root.lstat()):
                    raise BackupPilotError('Каталог резервных копий изменился.', 4)
                shutil.rmtree(snapshot.name, dir_fd=fd)
        finally:
            os.close(fd)
        return plan
