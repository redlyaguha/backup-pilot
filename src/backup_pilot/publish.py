"""Publish a directory without clobbering a concurrent creator."""
import ctypes
import os
import sys

from .errors import BackupPilotError


def publish_new(partial, target):
    if os.name == 'nt':
        partial.rename(target)  # Windows refuses existing targets.
        return
    if not sys.platform.startswith('linux'):
        raise BackupPilotError('Для безопасной публикации требуется Linux либо Windows.', 4)
    rename = getattr(ctypes.CDLL(None, use_errno=True), 'renameat2', None)
    if rename is None:
        raise BackupPilotError('Атомарная публикация без замены недоступна.', 4)
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    # AT_FDCWD, RENAME_NOREPLACE. Never fall back to overwriting rename.
    if rename(-100, os.fsencode(partial), -100, os.fsencode(target), 1):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), target)
