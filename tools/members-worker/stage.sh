#!/usr/bin/env bash
# Stage the launch build of the website into ./site for `npx wrangler deploy`.
#
#   tools/members-worker/stage.sh path/to/private/member-documents
#   tools/members-worker/stage.sh --no-docs     (a test deploy with no member documents)
#
# Copies the same allow-list GitHub Pages publishes (tools/publish.py: the home
# page, robots.txt, assets/ and each page folder; never tools/, dot files or
# notes), minus the staff photo picker thumbnails. Member documents (forms,
# calendar, menus) are copied in from a private folder OUTSIDE this public repo
# into site/members/docs/; they are never committed. ./site is git ignored and
# rebuilt from scratch each run.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
OUT="$HERE/site"
DOCS="${1:-}"
if [ -z "$DOCS" ]; then
  echo "Give the private member documents folder, or --no-docs for a test deploy." >&2
  exit 1
fi
if [ "$DOCS" != "--no-docs" ]; then
  [ -d "$DOCS" ] || { echo "Not a folder: $DOCS" >&2; exit 1; }
  DOCS="$(cd "$DOCS" && pwd)"
  case "$DOCS/" in
    "$REPO"/*) echo "The member documents folder is inside the public repo. Keep it outside." >&2; exit 1 ;;
  esac
fi
python3 "$REPO/tools/publish.py" "$OUT" >/dev/null
rm -rf "$OUT/photo-candidates" "$OUT/.nojekyll"
if [ "$DOCS" != "--no-docs" ]; then
  mkdir -p "$OUT/members/docs"
  rsync -a --exclude '.*' "$DOCS/" "$OUT/members/docs/"
  echo "Member documents copied from $DOCS"
fi
if find "$OUT" -name '.*' -o -path "$OUT/tools*" | grep -q .; then
  echo "Staging picked up a dot file or tools/; stopping." >&2; exit 1
fi
echo "Staged $(find "$OUT" -type f | wc -l | tr -d ' ') files in $OUT"
