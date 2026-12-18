"""The CLI delegates filesystem operations to services."""
import argparse
from pathlib import Path
import subprocess
import sys

from . import __version__
from .backup import execute_backup, list_snapshots, plan_backup, preview_lines
from .errors import BackupPilotError, user_error
from .retention import plan_retention, apply_retention
from .integrity import verify_snapshot
from .restore import default_target, preview_restore, restore_snapshot
from .profiles import list_profiles, load_named_profile, load_profile
from .scheduler import Scheduler, validate_calendar


DEFAULT_PROFILES_DIR = Path('/etc/backup-pilot/profiles.d')


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog='backup-pilot', description='Менеджер локальных резервных копий')
    result.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    result.add_argument('--profiles-dir', type=Path, default=DEFAULT_PROFILES_DIR,
                        help='каталог именных TOML-профилей')
    commands = result.add_subparsers(dest='command', required=True)
    profiles = commands.add_parser('profiles', help='список и проверка профилей')
    operations = profiles.add_subparsers(dest='operation', required=True)
    operations.add_parser('list', help='показать профили')
    validate = operations.add_parser('validate', help='проверить TOML без записи')
    validate.add_argument('--config', required=True, type=Path)
    for name, help_text in (('run', 'создать отдельную копию'), ('snapshots', 'перечислить завершённые копии'), ('verify', 'проверить SHA-256'), ('prune', 'удалить старые версии'), ('restore', 'восстановить snapshot в новый каталог')):
        command = commands.add_parser(name, help=help_text, allow_abbrev=(name != 'prune'))
        command.add_argument('profile', help='имя TOML-профиля без расширения')
        if name == 'prune':
            mode = command.add_mutually_exclusive_group()
            mode.add_argument('--apply', action='store_true')
            mode.add_argument('--dry-run', action='store_true')
        if name == 'verify':
            command.add_argument('snapshot')
        if name == 'restore':
            command.add_argument('snapshot')
            command.add_argument('--to', type=Path)
            command.add_argument('--dry-run', action='store_true')
        if name == 'run':
            command.add_argument('--dry-run', action='store_true', help='показать план без записи')
    schedule = commands.add_parser('schedule', help='управлять системным расписанием профиля')
    schedule.add_argument('profile', help='имя системного TOML-профиля')
    schedule.add_argument('operation', choices=('status', 'enable', 'disable'))
    schedule.add_argument('--dry-run', action='store_true', help='показать план без изменений')
    return result


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == 'profiles':
            if args.operation == 'list':
                for profile in list_profiles(args.profiles_dir):
                    print(profile.name)
            else:
                profile = load_profile(args.config)
                print(f'Профиль {profile.name}: OK')
        elif args.command == 'schedule':
            if args.profiles_dir.absolute() != DEFAULT_PROFILES_DIR:
                raise BackupPilotError(f'Расписание использует системные профили в {DEFAULT_PROFILES_DIR}.')
            scheduler = Scheduler(args.profile)
            if args.operation == 'status':
                print(scheduler.status())
            else:
                calendar = (load_named_profile(args.profiles_dir, args.profile).schedule
                            if args.operation == 'enable' else None)
                if args.dry_run:
                    if calendar is not None:
                        calendar = validate_calendar(calendar)
                    print(scheduler.preview(calendar))
                else:
                    scheduler.apply(calendar)
                    print(f'{scheduler.timer}: расписание '
                          f'{"включено" if calendar is not None else "отключено"}.')
        else:
            profile = load_named_profile(
                args.profiles_dir, args.profile,
                allow_missing=args.command in ('restore', 'snapshots', 'verify'),
            )
            if args.command == 'run':
                plan = plan_backup(profile)
                if args.dry_run:
                    print('\n'.join(preview_lines(plan)))
                else:
                    snapshot = execute_backup(plan)
                    print(f'Копирование завершено: {snapshot}')
                    print('SHA-256 записан в manifest.json.')
            elif args.command == 'prune':
                plan = apply_retention(profile) if args.apply else plan_retention(profile)
                import json
                for item in plan.remove:
                    print(('Удалено: ' if args.apply else 'Удалить: ') + json.dumps(item.name))
            elif args.command == 'verify':
                verify_snapshot(profile, args.snapshot)
                print('Snapshot: OK')
            elif args.command == 'restore':
                target = args.to or default_target(profile, args.snapshot)
                target = (preview_restore(profile, args.snapshot, target) if args.dry_run
                          else restore_snapshot(profile, args.snapshot, target))
                print(('Would restore to: ' if args.dry_run else 'Restored to: ') + str(target))
            else:
                for snapshot in list_snapshots(profile):
                    print(snapshot.name)
        return 0
    except RecursionError:
        print('Ошибка: слишком глубокая вложенность. Сократите путь или исключите вложенный каталог.', file=sys.stderr)
        return 2
    except (BackupPilotError, OSError, subprocess.SubprocessError) as exc:
        error = user_error(exc)
        print(f'Ошибка: {error}', file=sys.stderr)
        return error.code
