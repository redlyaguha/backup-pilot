#!/bin/sh
# Runs against the installed package only, never against a real profile.
set -eu
[ "$(id -u)" != 0 ] || { echo "Run as a regular user" >&2; exit 1; }
umask 077
work=$(mktemp -d /tmp/bp-demo.XXXXXXXX)
echo "Учебный каталог: $work"
cd "$work"
mkdir profiles source source/empty
printf 'payload\000\001\377' > source/data.bin
echo skip > source/ignored.tmp
cat > profiles/demo.toml <<EOF
name = "demo"
source = "$work/source"
destination = "$work/backups"
exclude = ["*.tmp"]
keep_last = 2
schedule = "daily"
EOF
bp() { backup-pilot --profiles-dir "$work/profiles" "$@"; }
backup-pilot --version
backup-pilot --help >/dev/null
bp profiles validate --config profiles/demo.toml
bp profiles list
# Compare the whole private fixture, including locks, metadata and dotfiles.
fingerprint() {
    python3 -I -B - <<'PY'
from hashlib import sha256
from pathlib import Path
for p in [Path('.'), *sorted(Path('.').rglob('*'))]:
    s = p.lstat()
    print(repr(str(p)), s.st_mode, s.st_uid, s.st_gid, s.st_mtime_ns,
          sha256(p.read_bytes()).hexdigest() if p.is_file() else '-')
PY
}
before=$(fingerprint)
bp run demo --dry-run
after=$(fingerprint)
test "$before" = "$after"
test ! -e backups
for i in 1 2 3; do
    echo "$i" >> source/data.bin
    bp run demo
done
bp snapshots demo > ids
test "$(wc -l < ids)" -eq 3
first=$(head -1 ids)
id=$(tail -1 ids)
test ! -e "backups/demo/$id/data/ignored.tmp"
echo 'A1 PASS'
bp verify demo "$id"
mkdir backups/demo/foreign backups/demo/.partial-interrupted
echo keep > backups/demo/foreign/sentinel
echo partial > backups/demo/.partial-interrupted/sentinel
before=$(fingerprint)
bp run demo --dry-run
bp restore demo "$id" --dry-run
test ! -e restored
bp prune demo --dry-run
bp prune demo
after=$(fingerprint)
test "$before" = "$after"
test -d "backups/demo/$first"
echo 'A3 PASS'
bp prune demo --apply
test ! -e "backups/demo/$first"
bp snapshots demo > remaining
tail -n 2 ids > expected
cmp expected remaining
test "$(cat backups/demo/foreign/sentinel)" = keep
test "$(cat backups/demo/.partial-interrupted/sentinel)" = partial
echo 'A2 PASS'
mv source offline
bp restore demo "$id"
cmp offline/data.bin "restored/demo-$id/data.bin"
test -d "restored/demo-$id/empty"
test ! -e "restored/demo-$id/ignored.tmp"
if bp restore demo "$id"; then exit 1; else test "$?" -eq 2; fi
echo 'A4 PASS'
printf X | dd of="backups/demo/$id/data/data.bin" bs=1 count=1 conv=notrunc status=none
if bp verify demo "$id"; then exit 1; else test "$?" -eq 5; fi
if bp restore demo "$id" --to refused; then exit 1; else test "$?" -eq 5; fi
test ! -e refused
cmp offline/data.bin "restored/demo-$id/data.bin"
echo 'A5 PASS'
