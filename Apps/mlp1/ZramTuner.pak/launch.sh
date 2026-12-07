#!/bin/sh
set -eu
PAK_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
CARD_ROOT="$(CDPATH= cd -- "$PAK_DIR/../../.." && pwd)"
PLATFORM="${PLATFORM:-mlp1}"
ENV_FILE="$CARD_ROOT/.system/leaf/platforms/$PLATFORM/launcher/env.sh"
if [ -f "$ENV_FILE" ]; then . "$ENV_FILE"; fi
export PLATFORM
export USERDATA_PATH="${USERDATA_PATH:-$CARD_ROOT/.userdata/$PLATFORM}"
export SYSTEM_PATH="${SYSTEM_PATH:-$CARD_ROOT/.system/leaf/platforms/$PLATFORM}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/var/run}"
export PYTHONUNBUFFERED=1
ACTION="${1:-ui}"
if [ "$ACTION" = "ui" ]; then
    export SDL_VIDEODRIVER=wayland
    export SDL_VIDEO_DRIVER=wayland
    LOG_DIR="${LOGS_PATH:-$USERDATA_PATH/logs}"
    mkdir -p "$LOG_DIR"
    if [ -f "$LOG_DIR/zram-ui.log" ] && [ "$(wc -c < "$LOG_DIR/zram-ui.log")" -gt 524288 ]; then
        mv "$LOG_DIR/zram-ui.log" "$LOG_DIR/zram-ui.log.1"
    fi
    exec python3 "$PAK_DIR/tools/main.py" ui >>"$LOG_DIR/zram-ui.log" 2>&1
fi
exec python3 "$PAK_DIR/tools/main.py" "$@"
