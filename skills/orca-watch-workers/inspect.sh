#!/bin/sh
# Read-only inspection; preserves the skill's existing shell entrypoint.
set -eu
# Python 3 is `python3` on most systems and plain `python` on some: take the first that is Python 3.
py=
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
    py=$candidate
    break
  fi
done
[ -n "$py" ] || { echo "Python 3 is needed (python3, or python when it is Python 3) and was not found." >&2; exit 127; }
exec "$py" "$(dirname "$0")/inspect.py" "$@"
