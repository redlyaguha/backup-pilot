#!/bin/sh
# Run from a clone with origin (GitHub) and gitflic configured.
set -eu
case ${1:---dry-run} in
    --dry-run|--apply|--check) mode=${1:---dry-run} ;;
    *) echo "Usage: sh scripts/sync-gitflic.sh [--dry-run|--apply|--check]" >&2; exit 2 ;;
esac
[ "$#" -le 1 ] || exit 2

source_url=$(git remote get-url origin)
target_url=$(git remote get-url --push --all gitflic)
case "$target_url" in
    ''|"$source_url"|*'
'*) echo "Expected a single, separate gitflic push URL" >&2; exit 2 ;;
esac

# A fresh bare repo excludes local commits, private branches and unpublished tags.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git init -q --bare "$tmp/repo"
repo() { git --git-dir="$tmp/repo" "$@"; }
refs() {
    git ls-remote --refs "$1" refs/heads/dev refs/heads/prod 'refs/tags/*' > "$tmp/refs"
    LC_ALL=C sort "$tmp/refs"
}

if [ "$mode" != --check ]; then
    repo fetch --quiet --no-tags "$source_url" \
        refs/heads/dev:refs/heads/dev refs/heads/prod:refs/heads/prod \
        'refs/tags/*:refs/tags/*'
    set -- --atomic --no-follow-tags
    if [ "$mode" = --dry-run ]; then set -- "$@" --dry-run; fi
    repo push "$@" "$target_url" refs/heads/dev:refs/heads/dev \
        refs/heads/prod:refs/heads/prod 'refs/tags/*:refs/tags/*'
    if [ "$mode" = --dry-run ]; then exit 0; fi
fi

refs "$source_url" > "$tmp/origin"
refs "$target_url" > "$tmp/gitflic"
for branch in dev prod; do
    grep -q "[[:space:]]refs/heads/$branch$" "$tmp/origin" || exit 1
done
diff -u "$tmp/origin" "$tmp/gitflic"
cat "$tmp/origin"
echo "GitFlic refs OK"
