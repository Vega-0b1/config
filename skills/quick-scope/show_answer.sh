#!/usr/bin/env bash
# Show TEXT as the first virtual desktop's name in the panel pager for a few
# seconds, then restore that desktop's configured name. Returns immediately;
# the restore runs in a detached process. A newer call cancels a pending
# restore and takes over the display.
set -euo pipefail

readonly restore_name="1·Main"
readonly display_seconds=1
readonly pidfile="${XDG_RUNTIME_DIR:-/tmp}/quick-scope-panel.pid"

if [[ $# -ne 1 || -z $1 ]]; then
    echo "usage: show_answer.sh TEXT" >&2
    exit 2
fi
readonly text="$1"

desktops=$(busctl --user get-property org.kde.KWin /VirtualDesktopManager \
    org.kde.KWin.VirtualDesktopManager desktops)
desktop_id=$(grep -o -m1 '"[0-9a-f-]\{36\}"' <<<"$desktops" | head -n1 | tr -d '"')
if [[ -z $desktop_id ]]; then
    echo "show_answer.sh: no virtual desktop id in KWin reply: $desktops" >&2
    exit 1
fi
readonly desktop_id

set_desktop_name() {
    local -r name="$1"
    qdbus org.kde.KWin /VirtualDesktopManager \
        org.kde.KWin.VirtualDesktopManager.setDesktopName "$desktop_id" "$name"
}

# Cancel a pending restore from an earlier call without letting it restore.
if [[ -r $pidfile ]]; then
    previous_pid=$(<"$pidfile")
    if [[ $previous_pid =~ ^[0-9]+$ ]]; then
        kill -TERM -- "-$previous_pid" 2>/dev/null || true
    fi
fi

set_desktop_name "$text"

# setsid runs the restorer as its own process-group leader, so its pid is
# also its group id and a later call can kill the whole group (bash + sleep).
setsid bash -c '
    sleep "$1"
    qdbus org.kde.KWin /VirtualDesktopManager \
        org.kde.KWin.VirtualDesktopManager.setDesktopName "$2" "$3"
    if [[ $(cat "$4" 2>/dev/null) == "$$" ]]; then rm -f -- "$4"; fi
' _ "$display_seconds" "$desktop_id" "$restore_name" "$pidfile" \
    </dev/null >/dev/null 2>&1 &
echo "$!" >"$pidfile"
