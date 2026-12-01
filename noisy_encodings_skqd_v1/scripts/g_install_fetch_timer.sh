#!/bin/bash
# skqd-auto, desktop side: install a systemd USER timer that runs scripts/g_fetch.py every 30 min.
# Run by the OWNER (an agent never installs it):
#   bash noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh --dry-run     # print the two unit files only
#   bash noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh               # install + enable + start
#   bash noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh --uninstall   # stop, disable, remove the 2 files
# It writes only ~/.config/systemd/user/skqd-auto-fetch.{service,timer}.  Cores 15-17 at nice 10 (desktop rule:
# 0-14 run the main queue, 18-19 are the owner's).  Logs: journalctl --user -u skqd-auto-fetch and
# noisy_encodings_skqd_v1/results/g/{fetch_log.jsonl,notify.log}.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDY="$(dirname "$HERE")"
REPO="$(dirname "$STUDY")"
PY="${PYTHON:-/home/digimonk/miniforge3/envs/coding/bin/python}"   # c_merge needs numpy + A's modules
UNIT_DIR="$HOME/.config/systemd/user"
MODE=install
for a in "$@"; do case "$a" in --dry-run) MODE=dry ;; --uninstall) MODE=uninstall ;; *) echo "unknown $a"; exit 1 ;; esac; done

SERVICE="[Unit]
Description=skqd-auto: fetch perlmutter-results and merge finished exports (noisy_encodings_skqd_v1 workstream G)

[Service]
Type=oneshot
WorkingDirectory=$REPO
ExecStart=$PY $STUDY/scripts/g_fetch.py --repo $REPO --python $PY
Nice=10
CPUAffinity=15-17
TimeoutStartSec=6h"

TIMER="[Unit]
Description=skqd-auto fetch every 30 min

[Timer]
OnCalendar=*-*-* *:05,35:00
Persistent=true
Unit=skqd-auto-fetch.service

[Install]
WantedBy=timers.target"

case "$MODE" in
  dry)
    echo "== $UNIT_DIR/skqd-auto-fetch.service"; printf '%s\n' "$SERVICE"
    echo "== $UNIT_DIR/skqd-auto-fetch.timer";   printf '%s\n' "$TIMER"
    "$PY" -c "import numpy; print('python for c_merge:', '$PY', 'numpy', numpy.__version__)" ;;
  install)
    mkdir -p "$UNIT_DIR"
    printf '%s\n' "$SERVICE" > "$UNIT_DIR/skqd-auto-fetch.service"
    printf '%s\n' "$TIMER"   > "$UNIT_DIR/skqd-auto-fetch.timer"
    systemctl --user daemon-reload
    systemctl --user enable --now skqd-auto-fetch.timer
    systemctl --user list-timers skqd-auto-fetch.timer --no-pager
    echo "Run once now: systemctl --user start skqd-auto-fetch.service; journalctl --user -u skqd-auto-fetch -n 50" ;;
  uninstall)
    systemctl --user disable --now skqd-auto-fetch.timer 2>/dev/null || true
    rm -f "$UNIT_DIR/skqd-auto-fetch.service" "$UNIT_DIR/skqd-auto-fetch.timer"
    systemctl --user daemon-reload
    echo "removed; results/g/ is kept" ;;
esac
