#!/bin/sh
# Local-only smoke test. Both remotes are disposable repositories.
set -eu
sync=$(cd "$(dirname "$0")" && pwd)/sync-gitflic.sh
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
cd "$root"
root=$(pwd)
export GIT_ALLOW_PROTOCOL=file GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
git init -q -b prod source
git init -q --bare mirror
cd source
git config user.name test
git config user.email test@example.invalid
git commit -qm initial --allow-empty
git branch dev
git branch private
git clone -q . ../client
cd ../client
git remote add gitflic "$root/mirror"
git tag local-only
sh "$sync"
test -z "$(git --git-dir=../mirror for-each-ref)"
sh "$sync" --apply
test "$(git --git-dir=../mirror for-each-ref | wc -l)" -eq 2

git -C ../source tag -a v1 -m release
git -C ../source tag light
git -C ../source switch -q dev
git -C ../source commit -qm next --allow-empty
if sh "$sync" --check; then exit 1; fi
sh "$sync" --apply
sh "$sync" --check

# A divergent dev must also prevent the new tag from being published.
git -c user.name=test -c user.email=test@example.invalid commit -qm divergent --allow-empty
git push -q gitflic HEAD:refs/heads/other
git --git-dir=../mirror update-ref refs/heads/dev "$(git rev-parse HEAD)"
git -C ../source tag blocked
if sh "$sync" --apply; then exit 1; fi
test -z "$(git --git-dir=../mirror for-each-ref refs/tags/blocked)"
test "$(git --git-dir=../mirror rev-parse dev)" = "$(git rev-parse HEAD)"
echo 'Mirror smoke test OK'
