# Tester report 047: M7 step 7.4, round 1, task `twelve-hop`, independent check of the new task best

- Date: 2026-11-17. Git: `7b5975d7` plus uncommitted round-1 programs and archive entries (dirty study folder). Machine: omnicommander, cores 12-14, `ulimit -v 3000000`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`.
- Related reports: 043-046 (evaluator, soundness, archive). Raw numbers: `scratch/tester/047/*.json|*.log`.
- Candidate: `compress/programs/twelve-hop/F2/001-tau-spin1.py`, entry `compress/archive/twelve-hop/entries/r01-F2-001.json`, archived key (CX, T(1e-6), depth, wires) = (134, 1128, 183, 10), evaluator error $2.78\times10^{-14}$. Seed key (544, 1932, 975, 12).

## Commands (from the study folder, with the environment above)
- Check 1: `python scratch/tester/047/check1.py <program> scratch/tester/047/check1_<F>.json` (calls `fenc.compress.evaluate.embedded_terms(program, "twelve-hop", "full", theta)`, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` from `tests/acceptance/conftest.py`, loaded directly; both sectors $2B=0,2$; uncapped).
- Checks 2 and 3: `python scratch/tester/047/check23.py compress/archive/twelve-hop/entries/r01-<id>.json`.
- Skeleton (extra): `python scratch/tester/047/skel.py`.
- Check 4: `python -m fenc.compress.archive --task twelve-hop --check`.
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. lattice error, 2x2 (4 terms), worst over 5 angles 0.37, -0.91, 1.7, 0.123, -2.9 | $\le 10^{-10}$ | $8.83\times10^{-15}$ | $10^{-10}$ | PASS |
| 1. lattice error, 2x3 (7 terms), worst over the same 5 angles | $\le 10^{-10}$ | $3.38\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. dirty ancillas return to $\lvert0\rangle$ (included in helper's error via slack) | included | included | - | PASS |
| 1. negative control: copy of the program with the strong Rx angle scaled by 1.01 (in scratch, not in `compress/`) | error clearly $\gg 10^{-10}$ | $3.7\times10^{-3}$ (0.37) up to $2.9\times10^{-2}$ (-2.9) | - | PASS (checker can fail) |
| 2. key recomputed from a fresh in-process build with `fenc.counts` at $\theta=0.37$ | (134, 1128, 183, 10) | (134, 1128, 183, 10), per case also equal | exact | PASS |
| 3. in-process rebuild vs circuits the evaluator worker delivered, gate for gate (name, qubits, params to 12 digits, global phase, wires), 3 cases x 3 angles | 0 mismatches | 0 of 9 | exact | PASS |
| 3. sha256 of program equals `program_sha256` of the entry | equal | equal (`779406ca...74f7d1`) | exact | PASS |
| 3. program file mode | 0444 | 0444 | exact | PASS |
| 4. `archive --task twelve-hop --check` | consistent | "consistent (5 entries)", exit 0 | - | PASS |
| 4. new entries r01-F1-001, F3-001, F4-001: sha, mode, key recomputed, gate-for-gate | consistent | all equal: (142,930,257,10), (144,1812,225,8), (160,944,267,12), 0 mismatches, mode 0444 | exact | PASS |
| 5. program read by hand (below); skeleton equal at 7 angles x 3 cases (0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1) | no hard-coding, allowed imports | 0 skeleton mismatches; only `import math` | - | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (tests/acceptance, pytest.ini) | empty | empty (0 lines; `git status` of the same paths also empty) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (columns per term, worst error per term over the 5 angles; g^2 = 4, m = 0.75)

"Columns" is the number of basis states of the pattern-complete cover (the label cover plus one extra state for each between-site occupation pattern), counting both sectors. A "term" is the hopping part of one link of the lattice.

| case | Lx | term | columns (label cover) | worst error over 5 angles |
| --- | --- | --- | --- | --- |
| eta=i | 2 | hop0 | 58 (50) | 8.83e-15 |
| eta=i | 2 | hop2 | 58 (50) | 8.83e-15 |
| eta=i | 3 | hop0 | 217 (152) | 1.60e-14 |
| eta=i | 3 | hop2 | 217 (152) | 1.84e-14 |
| eta=i | 3 | hop3 | 217 (152) | 2.00e-14 |
| eta=i | 3 | hop5 | 217 (152) | 1.67e-14 |
| eta=+1 | 2 | hop1 | 30 (30) | 7.91e-15 |
| eta=+1 | 3 | hop1 | 36 (36) | 7.91e-15 |
| eta=+1 | 3 | hop6 | 36 (36) | 7.91e-15 |
| eta=-1 | 2 | hop3 | 30 (30) | 7.91e-15 |
| eta=-1 | 3 | hop4 | 166 (166) | 3.38e-14 |

11 terms x 5 angles = 55 rows (`scratch/tester/047/check1_F2.json`). At the evaluator's own angle 0.37 the numbers equal the archived `lattice` rows (e.g. 7.71e-15, 1.36e-14, 2.78e-14). Worst: 2x2 $8.83\times10^{-15}$, 2x3 $3.38\times10^{-14}$ (eta=-1, hop4, $\theta=1.7$), about $3\times10^{3}$ times below $10^{-10}$. The helper's return value is the pair (error, phase); I used the error.

Bonus (same check on the other three round-1 programs, not required): worst 2x2 / 2x3 error F1: 3.1e-14 / 1.5e-13, F3: 1.3e-14 / 3.5e-14, F4: 1.1e-14 / 3.2e-14, all below $10^{-10}$.

### Check 5: reading `001-tau-spin1.py`
- Imports: only `math`. No `open`, `exec`, `eval`, `compile`, `__import__`. Gates used: `cx cz h p s sdg x z rz ch ccx rccx cp` (a Fredkin gate is expanded by hand into cx, ccx, cx). All in the spec's list.
- The only `ctx` fields used are `ctx.new_builder()`, `ctx.theta` and `ctx.eta`. The eta phase is `atan2(eta.imag, eta.real)`, applied as phase gates on wires $x_0,x_1$ before and after, so it is not tied to the three trial values. Nothing reads `ctx.case`, `ctx.states`, `ctx.h`, `ctx.wires` or the lattice, so there is no case-specific table and no trial-versus-full branch.
- The module constants for wire numbers (x0..qj = 0..6) restate the wire order fixed by the spec; they are not derived for one lattice. All angles are $\theta$, $2\theta$ or fixed multiples of $\pi/2$; no tuned numbers.
- Skeleton is identical for 7 angles, including unseen ones; the Gray-code multiplexer keeps its CX positions fixed while only rotation angles change.
- Not tested (outside the spec's cases): a hopping phase eta other than $i,\pm1$. I flag this only as scope, not as a defect; the program has no eta-specific branch.
- Nothing suspicious found.

## Verdict
PASS. The new best of `twelve-hop` (r01-F2-001, key (134, 1128, 183, 10)) is confirmed independently: exact on the full pattern-complete lattice cover for 2x2 and 2x3 at five angles (worst $3.4\times10^{-14}$), key reproduced exactly, no forgery, locks intact. It beats the seed (544, 1932, 975, 12) and the other round-1 entries (F1 142, F3 144, F4 160 in CX).

No failures. Counts: checks 14 passed, 0 failed, 0 pending; no new failures vs. report 046.
