#!/usr/bin/env bash
# Step 8.4 production run (coordinator).  Usage: run84.sh <commit> <OUT>   (OUT outside every worktree, e.g. /home/digimonk/m8_out)
# Needs: the commit that contains src/fenc/angles.py, src/fenc/compress/rerank.py, scripts/m8_angles.py; cores 9-11,13-17 free.
set -euo pipefail
COMMIT=$1; OUT=$2
REPO=/home/digimonk/Projects/su2qc-skqd
WT=${WT:-/home/digimonk/m8_wt}
export PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset FENC_SRC FENC_RESULTS
mkdir -p "$OUT/logs"
git -C "$REPO" worktree add --detach "$WT" "$COMMIT"
cd "$WT/five_encodings_skqd_v1"
RUN="taskset -c 9-11,13-17 python scripts/m8_angles.py"
# 1. 27 angles jobs, 8 at a time (one (encoding, lattice, variant) = one job; m7 jobs are the longest: 6-14 min)
for L in 4 3 2; do for e in spinnet lsh twelve; do for v in m7 compressed general; do echo "--what angles --only $e,$L --variant $v"; done; done; done > "$OUT/jobs_angles.txt"
# 2. 48 rerank entry jobs, 8 at a time (spinnet-hop first: longest; lsh-diag entries build 2 fresh workers at a time)
{ for t in spinnet-hop twelve-hop lsh-diag lsh-transcoder; do
    for f in compress/archive/$t/entries/*.json; do
      j=""; [ "$t" = lsh-diag ] && j=" --jobs 2"
      echo "--what rerank --task $t --entry $(basename "$f" .json)$j"
    done; done; } > "$OUT/jobs_rerank.txt"
wc -l "$OUT/jobs_angles.txt" "$OUT/jobs_rerank.txt"      # 27 and 48
cat "$OUT/jobs_angles.txt" "$OUT/jobs_rerank.txt" | xargs -P 8 -I{} bash -c 'a="{}"; $0 $a --out "$1" > "$1/logs/$(echo "$a" | tr " ,/" "___" | sed "s/^--*//").log" 2>&1 || echo "FAILED: $a" >> "$1/failed.txt"' "$RUN" "$OUT"
[ ! -f "$OUT/failed.txt" ] || { echo "some jobs failed:"; cat "$OUT/failed.txt"; exit 1; }
# 3. the 4 merges (read the parts; fast)
for t in twelve-hop spinnet-hop lsh-transcoder lsh-diag; do $RUN --what rerank --task $t --out "$OUT" 2>&1 | tee "$OUT/logs/merge_$t.log"; done
echo "git status of the worktree (must be empty):"; git status --porcelain
echo "then: cp -r $OUT/angles $OUT/rerank <study>/results/ ; git worktree remove $WT"
