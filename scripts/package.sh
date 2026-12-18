#!/bin/sh
set -eu

# Build backup-pilot_<version>_amd64.deb from the current tree.
# No debhelper: source tree -> staging -> dpkg-deb --build.

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

VERSION=$(python3 - <<'PY'
import sys
sys.path.insert(0, 'src')
from backup_pilot import __version__
print(__version__)
PY
)

CONTROL_VERSION=$(sed -n 's/^Version: *//p' "$ROOT/debian/control")
if [ "$VERSION" != "$CONTROL_VERSION" ]; then
    echo "package: version mismatch: code=$VERSION control=$CONTROL_VERSION" >&2
    exit 1
fi

PACKAGE="backup-pilot"
DEB="${PACKAGE}_${VERSION}_amd64.deb"
STAGE=$(mktemp -d)
chmod 755 "$STAGE"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT INT TERM

# application code -> /usr/lib/backup-pilot
install -d -m 755 "$STAGE/usr/lib/backup-pilot"
install -d -m 755 "$STAGE/usr/lib/backup-pilot/backup_pilot"
for module in "$ROOT"/src/backup_pilot/*.py; do
    test -f "$module" && test ! -L "$module" || exit 1
    install -m 644 "$module" "$STAGE/usr/lib/backup-pilot/backup_pilot/"
done

# launcher -> /usr/bin
install -d -m 755 "$STAGE/usr/bin"
install -m 755 "$ROOT/debian/backup-pilot" "$STAGE/usr/bin/backup-pilot"

# systemd unit templates -> /lib/systemd/system
install -d -m 755 "$STAGE/lib/systemd/system"
for unit in "$ROOT/systemd/backup-pilot@.service" "$ROOT/systemd/backup-pilot@.timer"; do
    test -f "$unit" && test ! -L "$unit" || exit 1
    install -m 644 "$unit" "$STAGE/lib/systemd/system/"
done

# configuration and data directories
install -d -m 755 "$STAGE/etc/backup-pilot/profiles.d"
install -d -m 755 "$STAGE/var/lib/backup-pilot"

# Debian metadata
install -d -m 755 "$STAGE/DEBIAN"
install -m 644 "$ROOT/debian/control" "$STAGE/DEBIAN/control"
install -m 755 "$ROOT/debian/postinst" "$STAGE/DEBIAN/postinst"
install -m 755 "$ROOT/debian/prerm" "$STAGE/DEBIAN/prerm"
install -m 755 "$ROOT/debian/postrm" "$STAGE/DEBIAN/postrm"

# changelog -> /usr/share/doc/backup-pilot
install -d -m 755 "$STAGE/usr/share/doc/backup-pilot"
install -m 644 "$ROOT/debian/changelog" "$STAGE/usr/share/doc/backup-pilot/changelog.Debian"

install -m 644 "$ROOT/scripts/accept-installed.sh" "$STAGE/usr/share/doc/backup-pilot/accept-installed.sh"

# build
install -d -m 755 "$ROOT/dist"
dpkg-deb --build --root-owner-group "$STAGE" "$ROOT/dist/$DEB"
echo "built $ROOT/dist/$DEB"
(cd "$ROOT/dist" && sha256sum "$DEB" > SHA256SUMS)
