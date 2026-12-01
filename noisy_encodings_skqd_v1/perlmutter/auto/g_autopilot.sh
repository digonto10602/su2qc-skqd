#!/bin/bash
# skqd-auto: the command the scrontab block runs (every 30 min).  Installed as ~/skqd-auto/g_autopilot.sh by
# install_autopilot.sh; the repo copy is never run by scrontab.  Its own prefix everywhere (skqd-auto), so it shares
# no job name, lock, log or directory with the skqd-ci poller (~/skqd-ci, $SCRATCH/skqd-ci-runs).
set -uo pipefail
AUTO="${SKQD_AUTO_HOME:-$HOME/skqd-auto}"
# scrontab jobs carry SLURM_* variables (SLURM_MEM_PER_CPU above all) that break sbatch when inherited
# (NERSC docs, https://docs.nersc.gov/jobs/workflow/scrontab/); the driver also strips them for every Slurm call.
unset SLURM_MEM_PER_CPU
for v in ${!SLURM_@}; do unset "$v"; done
PY=$(sed -n 's/^PYTHON="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$AUTO/config" | tail -1)
[ -x "${PY:-}" ] || PY=$(command -v python3)
mkdir -p "$AUTO/log"
exec "$PY" "$AUTO/g_autopilot.py" --home "$AUTO" cycle
