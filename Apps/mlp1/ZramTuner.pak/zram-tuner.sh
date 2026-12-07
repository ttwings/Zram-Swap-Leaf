#!/bin/sh
# Compatibility entry for existing manual commands; no-argument means status.
PAK_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -eq 0 ]; then set -- status; fi
exec "$PAK_DIR/launch.sh" "$@"
