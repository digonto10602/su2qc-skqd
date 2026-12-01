#!/bin/bash
# skqd-auto installer.  Run by the OWNER on a Perlmutter login node, never by an agent.
#
#   bash install_autopilot.sh --dry-run     # shows what would change: files, config, the scrontab diff; writes nothing
#   bash install_autopilot.sh               # installs (backup + verify of the scrontab, see g_scron.py)
#   bash install_autopilot.sh --uninstall [--dry-run]   # removes ONLY the skqd-auto scrontab block
#
# What it touches:
#   * ~/skqd-auto/            driver copies (g_autopilot.py, g_autopilot.sh, g_scron.py), config (created once, never
#                             overwritten), state.json, status.json, log/, backup/ (scrontab backups), STOP (kill switch)
#   * $SCRATCH/skqd-auto/     the autopilot's own clone (repo/), one worktree per pinned commit (wt/<sha12>/), the
#                             results-branch clone (results/), job logs (joblogs/), export staging (export/)
#   * scrontab                ONE block between '# >>> skqd-auto >>>' and '# <<< skqd-auto <<<'; every other line is
#                             kept byte for byte (verified after writing; the backup is restored on any difference).
#   * crontab                 never.
# The driver is COPIED out of the repo, so a later push cannot change what it does (same trust model as ci/
# install_skqd_ci.sh).  The limits are in ~/skqd-auto/config only.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
AUTO="${SKQD_AUTO_HOME:-$HOME/skqd-auto}"
DRY=0; UNINSTALL=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --uninstall) UNINSTALL=1 ;;
    *) echo "unknown option $a"; exit 1 ;;
  esac
done
: "${SCRATCH:?SCRATCH is not set (run this on a Perlmutter login node)}"
PY="${PYTHON:-$(command -v python3)}"
"$PY" -c 'import sys; assert sys.version_info >= (3, 6), sys.version' || { echo "python3 >= 3.6 needed (module load python)"; exit 1; }
PY="$("$PY" -c 'import sys; print(sys.executable)')"

if [ "$UNINSTALL" = 1 ]; then
  ARGS=(uninstall --home "$AUTO"); [ "$DRY" = 1 ] && ARGS+=(--dry-run)
  mkdir -p "$AUTO"
  "$PY" "$HERE/g_scron.py" "${ARGS[@]}"
  echo "Files under $AUTO and $SCRATCH/skqd-auto are kept (delete them by hand if wanted); queued jobs are not touched."
  exit 0
fi

ACCOUNT="${ACCOUNT:-m4135}"        # CPU jobs and the cron poller (ci/install_skqd_ci.sh ACCOUNT_CRON)
WORK="$SCRATCH/skqd-auto"
SB1="$REPO/noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch"
SB2="$REPO/noisy_encodings_skqd_v1/perlmutter/sbatch/dupflux_cpu.sbatch"
SHAS="$(sha256sum "$SB1" | cut -d' ' -f1) $(sha256sum "$SB2" | cut -d' ' -f1)"

CONF="REPO_URL=\"git@github-skqd:digonto10602/su2qc-skqd.git\"
WORK=\"$WORK\"
SCRATCH=\"$SCRATCH\"
OUT_PREFIX=\"$SCRATCH\"
RUNS_DIR=\"$SCRATCH/noisy_cpu_runs\"
PYTHON=\"$PY\"
REQUEST_BRANCH=\"master\"
REQUEST_PATH=\"noisy_encodings_skqd_v1/perlmutter/auto/requests.json\"
RESULTS_BRANCH=\"perlmutter-results\"
ACCOUNT=\"$ACCOUNT\"
QOS=\"regular\"
# Safety limits (only here; the repo cannot change them):
MAX_NODE_HOURS_24H=30
MAX_QUEUED_JOBS=6
MAX_WALLTIME=\"06:00:00\"
MAX_FOLLOWUPS=4
# sha256 of the sbatch files the autopilot may submit (noisy_cpu.sbatch, dupflux_cpu.sbatch as of this install):
ALLOWED_SBATCH_SHA256=\"$SHAS\"
# new jobs wait (afterany) for every queued/running job of yours with one of these names (no two jobs on one OUT):
SERIALIZE_JOB_NAMES=\"noisy-cpu dupflux-cpu\"
CANCEL_DEAD_FOLLOWUPS=1
CANCEL_ADOPTED_ON_STOP=0
MAX_TAR_BYTES=90000000
PUSH=1"

BLOCK="# >>> skqd-auto >>>
# skqd-auto autopilot (noisy_encodings_skqd_v1/perlmutter/auto/README.md); managed by install_autopilot.sh
#SCRON -q cron
#SCRON -C cron
#SCRON -A $ACCOUNT
#SCRON -t 00:20:00
#SCRON -J skqd-auto-poll
#SCRON -o $AUTO/log/scron-skqd-auto.out
#SCRON --open-mode=append
13,43 * * * * $AUTO/g_autopilot.sh
# <<< skqd-auto <<<"

MODE=install; [ "$DRY" = 1 ] && MODE="dry run"
echo "== skqd-auto $MODE (repo $REPO at $(git -C "$REPO" rev-parse --short HEAD))"
echo "driver files -> $AUTO: g_autopilot.py g_autopilot.sh g_scron.py"
echo "work dir     -> $WORK"
echo "allowed sbatch sha256: $SHAS"
TMPB="$(mktemp)"; trap 'rm -f "$TMPB"' EXIT
printf '%s\n' "$BLOCK" > "$TMPB"
if [ "$DRY" = 1 ]; then
  if [ -e "$AUTO/config" ]; then echo "config: $AUTO/config exists and would be kept"; else
    echo "config: $AUTO/config would be created with:"; printf '%s\n' "$CONF" | sed 's/^/    /'; fi
  "$PY" "$HERE/g_scron.py" install --home "$AUTO" --block "$TMPB" --dry-run
  exit $?
fi

mkdir -p "$AUTO/log" "$AUTO/backup" "$WORK"
for f in g_autopilot.py g_autopilot.sh g_scron.py; do
  [ -e "$AUTO/$f" ] && cp "$AUTO/$f" "$AUTO/$f.bak.$(date -u +%Y%m%dT%H%M%SZ)"
  cp "$HERE/$f" "$AUTO/$f"
done
chmod 700 "$AUTO/g_autopilot.sh" "$AUTO/g_autopilot.py" "$AUTO/g_scron.py"
if [ ! -e "$AUTO/config" ]; then
  printf '%s\n' "$CONF" > "$AUTO/config"; chmod 600 "$AUTO/config"; echo "created $AUTO/config"
else
  echo "kept the existing $AUTO/config (compare with the defaults above by hand if needed)"
fi
"$PY" "$HERE/g_scron.py" install --home "$AUTO" --block "$TMPB"
echo
echo "Installed.  Next: run one cycle by hand and read its output:"
echo "    $AUTO/g_autopilot.sh; tail -30 $AUTO/log/autopilot.log; cat $AUTO/status.json | head -60"
echo "Stop it any time:  touch $AUTO/STOP      (resume: rm $AUTO/STOP)"
