#!/usr/bin/env bash
# Stage the launch build of the website into ./site for `npx wrangler deploy`.
#
#   tools/members-worker/stage.sh [path/to/private/member-documents]
#
# Copies the built public pages from the repo root (not tools/, docs, git or
# photo candidates); rsync --delete keeps ./site an exact copy. Member documents
# (forms, calendar, menus) are copied in from a private folder OUTSIDE this
# public repo into site/members/docs/; they are never committed. ./site is git
# ignored.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
OUT="$HERE/site"
mkdir -p "$OUT"
rsync -a --delete \
  --exclude '/tools/' --exclude '/.git' --exclude '/.github/' --exclude '/.claude/' \
  --exclude '/photo-candidates/' --exclude '*.md' --exclude '.DS_Store' \
  "$REPO/" "$OUT/"
if [ "${1:-}" != "" ]; then
  mkdir -p "$OUT/members/docs"
  rsync -a "$1/" "$OUT/members/docs/"
  echo "Member documents copied from $1"
fi
echo "Staged $(find "$OUT" -type f | wc -l | tr -d ' ') files in $OUT"
