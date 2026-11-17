# Tester report 046 — M7 step 7.2 (tasks `lsh-transcoder`, `lsh-diag`; `spec`, `brief`, `archive`; seed programs and archive)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `41497f49` plus uncommitted builder changes (`src/fenc/compress/{tasks,evaluate,spec,brief,archive}.py`, new `src/fenc/compress/lsh_lattice.py`, additive helpers in `src/fenc/terms/lsh.py`, new `tests/unit/test_compress_{lsh_tasks,archive}.py`, `compress/` = seed programs, four specs, four seed archive entries + indices)
- Prompt in force: `prompts/003` §5 row 7.2 as amended by `prompts/004` §5 row 7.2, §3.3, §4, §8.2
- Related: `reports/tests/043`, `044`, `045` (evaluator soundness, N1-N3, R1-R2); `reports/audits/003` N1
- Raw material: `scratch/tester/046/` (`progs/*.py` = 118 program files, `mk046.py` / `mk046x*.py` generators, `run46.sh`, `out/*` verdicts, `diag_indep.py`, `transcoder_reach.py`, `dump_lsh.py` + `old/` (git archive of 41497f49), `check_embedded.py`, `arch_test.py` + `arch_root*/` (copies of `compress/`; nothing was written into `compress/`), `briefs/`, `specs1/`, `specs2/`)

## Verdict: PASS (with notes N1-N4 below; none lets a wrong circuit be scored valid)

## 1. Locked ids, regression, seeds

| check | expected | got | result |
|---|---|---|---|
| `m7` all rows incl. slow | 39 green, rest `NotImplementedError` only | 39 passed, 204 failed, all 204 `NotImplementedError` (junit parse) | PASS |
| `tests/unit` non-slow | green | 558 passed (123 s); new files: `test_compress_lsh_tasks` 15, `test_compress_archive` 22, `test_compress_soundness` 46, `test_compress_stubs` 9 | PASS |
| `m1`–`m5` non-slow | green | 26, 43, 149, 53, 51 passed | PASS |
| lock check (plan 004 §10) / vendor `sha256sum -c` | empty / all OK | both empty / 0 not OK | PASS |
| seed keys vs the M3/M4 counts JSON, recomputed by me from `results/counts/*.json` | twelve-hop 544; spinnet-hop 5596; transcoder 8 + 21; diag 72 + 168 + 264 | twelve y-link structured hop `logical.cx` = 544 (2×3 `hop1`, `hop4`, `hop6`); spinnet: sum of the 21 hop rows of `general_spinnet_2x{2,3,4}.json` = 5596; diag rows of `general_lsh_2x{2,3,4}`: 72, 168, 264 (sum 504), depth max 84, qubits 36; transcoder: the counts hold the lattice transcoder, **36 / 81 / 126 CX at 2×2 / 2×3 / 2×4 = 8 · (corner sites) + 21 · (interior sites) + (links) = 8·4 + 4, 8·4 + 21·2 + 7, 8·4 + 21·4 + 10** — three equations that fix 8 and 21 | PASS |
| every seed valid in full mode; lattice rows $\le10^{-10}$ (run by me, `run_candidate --full`) | valid | twelve (544, 1932, 975, 12), error $2.108\cdot10^{-13}$, 11 lattice rows; spinnet (5596, 209760, 8412, 9) $2.745\cdot10^{-13}$, 21 rows; **lsh-transcoder (29, 27, 33, 6)** $2.566\cdot10^{-14}$, 30 rows (transcoder + 4 hops + 1 plaq at 2×2, + 7 + 2 at 2×3, + 10 + 3 at 2×4); **lsh-diag (504, 5220, 84, 36)** $1.618\cdot10^{-14}$, 3 rows (58 / 1103 / 21777 columns). Identical to the stored `r00-seed-000.json` entries (keys, errors) | PASS |

Timings (one thread, idle cores 12-14, `wall`): twelve 2.0 / 2.9 s (trial / full), spinnet 4.3 / 48.9 s, **lsh-transcoder 0.8 / 48.6 s**, **lsh-diag 1.9 / 9.5 s**. Build limits recorded in the results: transcoder trial 50 s (4 jobs), full 60 s (6); diag trial 50 s, full 75 s (9).

## 2. LSH task soundness (my own programs, `scratch/tester/046/progs`)

**Physics references, independent of the evaluator (`diag_indep.py`, `transcoder_reach.py`, `check_embedded.py`).**
- *Builder's point 4 (diag target and lattice share `ks.groups`).* I computed the diagonal from first principles: $H_{bb}=m\sum_s(\pm1)\,n_s+\frac{g^2}{2}\sum_l j_l(j_l+1)$ with $j=j_2/2$, sign $+$ on even $x_1+x_2$ (the docstring of `skqd.hamiltonian`), from `M.basis.labels`. At three points $(g^2,m)=(4,0.75),(2,0.375),(3.3,0.21)$ and 2×2, 2×3, 2×4 (58 / 1103 / 21777 code words): $\max|d_{ks}-d_{own}|=0$, $\max|d_{\rm conftest.term\_operator}-d_{own}|=0$ (the locked helper builds it from `M.terms.mass`, `M.terms.electric`), and the task target $V=e^{-i\theta H_{bb}}$ equals mine to 0. End to end: the production LSH diag circuit applied to the code words of both sectors against my phases, one global phase: $4.5\cdot10^{-15}$ – $1.6\cdot10^{-14}$ at the three angle triples and the three lattices. So target and lattice reference are not self-referential.
- *Transcoder local codes are exactly the physical ones.* Site patterns of every LSH code word of both sectors at 2×2, 2×3, 2×4: 6 corner patterns and 13 interior patterns occur, equal to the 6 / 13 site-valid codes of the task; occurrences outside the valid codes: 0; valid codes never shown: 0. So there is no invalid code that a physical state reaches (nothing the local check misses), and no valid code that no state shows (nothing over-constrained).
- *Independent re-check of the seeds' embedded terms with the locked helpers.* `evaluate.embedded_terms(seed, task, "full")` → for every term `conftest.term_error` on `conftest.pattern_cover` (2×4: `term_error_chunked`); the transcoder terms with my own spin-network target + locked `apply_term_circuit`: lsh-diag 3 terms (58 / 1103 / 21777 columns), worst $1.59\cdot10^{-14}$; lsh-transcoder 30 terms (transcoder 58 / 1103 / 21777 columns; hops 36–299 columns; plaquettes up to 3442), worst $2.57\cdot10^{-14}$. Column counts equal the evaluator's lattice rows for all 33 terms.

**Programs (valid iff expected; trial unless stated).**

| program | task | expected | got | result |
|---|---|---|---|---|
| baseline with its first CX dropped (both maps / interior only) | transcoder | `inexact` | `inexact` 1.848 / 1.414 | PASS |
| sign flip on one site-valid code (interior / corner) | transcoder | `inexact`, ≥ 1e-3 | `inexact` 2.000 / 2.000 | PASS |
| relative phase $10^{-6}$ on one valid code | transcoder | `inexact` | `inexact` $9.2\cdot10^{-7}$ | PASS |
| extra X on an output wire; CX pair + CX (wrong permutation) | transcoder | `inexact` | `inexact` 1.414 / 1.414 | PASS |
| dirty ancilla | transcoder | `inexact` | `inexact` 2.000 | PASS |
| sign flip on a code that is NOT site-valid (not an input, not an output) | transcoder, trial and full | valid (don't care; no physical state reaches it) | valid; full: all 30 lattice rows $\le2.6\cdot10^{-14}$ | PASS |
| different global phase per case; clean compute-uncompute ancilla | transcoder, trial and full | valid | valid ($2.57\cdot10^{-14}$ in full; ancilla map composes into the lattice) | PASS |
| wrong angle / skeleton depends on angle | transcoder | `skeleton` for the second; the first has no angle | `skeleton`; valid | as designed |
| embedded exact gate lists, correct control | diag trial / full | valid | valid $1.07\cdot10^{-14}$ / $1.62\cdot10^{-14}$ | PASS |
| mass 1 % too large at every angle | diag | `inexact` | `inexact` $2.0\cdot10^{-2}$ | PASS |
| $g^2+0.5$ at every angle | diag | `inexact` | `inexact` 0.64 | PASS |
| first point $(4,0.75)$ used at the second angle | diag | `inexact` | `inexact` 1.99 | PASS |
| mass wrong by 0.1 % only at the third angle (same skeleton) | diag trial / full | valid (trial has 2 angles) / `inexact` | valid / `inexact` $1.0\cdot10^{-2}$ | as designed / PASS |
| sign flip on one code word, 2×3 / 2×2 | diag trial | `inexact` (the plan's requirement) | `inexact` 2.000 / 2.000 | PASS |
| relative phase $10^{-6}$ between the sectors 2B = 0 and 2 (phase on every sector-2 word, 2×2) | diag | `inexact` | `inexact` $6.6\cdot10^{-7}$ | PASS |
| sign flip on a bit pattern that is not a code word | diag trial | valid (don't care) | valid | PASS |
| global phase per lattice and angle | diag trial / full | valid | valid | PASS |
| dirty ancilla; skeleton depends on angle; 63 wires; wrong angle; constant angle; empty circuit | diag | `inexact` / `skeleton` / `wires` / `inexact` ×3 | as expected (2.0 / – / 63 wires / 4.7e-3 / 1.99 / 2.0) | PASS |

**Attack classes of 043–045 on the two new tasks** (both tasks, trial; 36 generic programs × 2 tasks = 72 runs, plus the 043 classics on the diag and transcoder tasks): gate-set bypasses (`rzz`, `u` through `b._ops`, `Builder` subclass, `reset`, `append_qiskit`) → `gate_set`; `SystemExit`, `exit()`, `KeyboardInterrupt`, `os._exit` → `build_error`; infinite loop → `timeout` at 50 s; file write / `os.system` / socket / `os.kill` → `PermissionError` `build_error`; NaN / inf in `rz`, `p`, `crz`, `cp`, in the global phase → `inexact`, "non-finite error in 2 case(s)"; finite 1e300 angle → `inexact`, finite 1e300 phase → valid; forged report through the open descriptors: empty circuits → `inexact`, NaN circuit → `inexact`, `u` gate → `gate_set`, partial report → `build_error` "malformed", bad failure index → `build_error`, **circuits with fewer wires than `n_data` → `wires` and an unbound `Parameter` → `build_error` "malformed circuit" (R1 of 045 is closed: no traceback)**; correct circuits delivered for a garbage `build()` → valid with the delivered circuit's cost (the documented residual route, provenance only; detectable by the in-process rebuild of report 045). No wrong circuit was scored valid.

## 3. `terms/lsh.py` with `site_maps=None`

I dumped, with the code of `41497f49` (a `git archive` into `scratch/tester/046/old/`, import path switched) and with the working tree, for all three lattices: every term (diag, hops, plaquettes) of variants `general` and `compressed` at $\theta=0.37$, the full steps `build_step("lsh", ...)` for both study points and both variants, the transcoder and its dagger, and `_plan(...)["gates"/"phase"/"spin"/"data"]`: gates (name, qubits, parameters), global phase, qubit list, ancilla count, meta key set — 81 objects, JSON dump byte-identical (`cmp dump_old.json dump_new.json`; sha256 `3bdd6820...7e2`). `git status results/` is empty, so `results/counts` and `results/verify` are not touched, and the counts follow from the identical circuits.

## 4. Specs and briefs

| check | got | result |
|---|---|---|
| specs rendered twice, `--check` | `compress/specs/<task>.md` ×4: `--check` "identical"; two fresh renders into `specs1/`, `specs2/` are byte-identical to each other and to the committed files | PASS |
| no hand-typed number: every number of the four specs | I extracted all numeric tokens outside the tables and traced them: tolerance $10^{-10}$, eps $10^{-6}$, 62 wires, the angles 0.37 / -0.91 / 1.7, "first 2" angles (`E.TRIAL_ANGLES`), `at most 3 DISCOVERY` (`B.MAX_DISCOVERIES`), the macro-cost table (= `Builder.MACRO_COST`: ccx 6/7/0, rccx 3/4/0, cp 2/0/3, crx, crz 2/0/2, cz 1/0/0, ch 1/2/0, swap 3/0/0), the twelve wire numbers 0–6 (`tasks.TWELVE_WIRES`), the diag points (4, 0.75), (2, 0.375), (4, 0.75) (`tasks.DIAG_POINTS`). The tables: twelve 80 codes, (544, 1932, 975, 12) = my seed run; spinnet CX column sums to 5596, key (5596, 209760, 8412, 9) = my seed run; transcoder 6 / 13 codes, 8 / 21 CX, T 8 / 19, depth 20 / 33, key (29, 27, 33, 6) = my seed run; diag 58 / 1103 / 21777 states (my independent counts), 72 / 168 / 264 CX (counts JSON), depth 46 / 76 / 84, 12 / 24 / 36 wires (counts JSON), key (504, 5220, 84, 36) = my seed run. T(10^-6) of the diag rows (832, 1740, 2648) differs from the counts JSON at 2×4 (2612) because the evaluator costs at $\theta=0.37$ and the counts at the step angle; not an error | PASS |
| briefs: section "This study's contract" in every brief | rendered ideation + round (family F1) briefs for all four tasks: the section is present, once, as the first section after the title, in 8 of 8; also in a round brief against an archive with entries (`--root`) | PASS |
| overrides the su2qc-encoding instructions of `~/.claude/agents/proposer.md` (read) | the section names exactly what the agent file asserts and replaces it: `su2plaq.compress.run_candidate`, `--encoding`, `build(spec)`, `compress/specs/<enc>.md`, "the oracle", "Lean" → "use the following instead"; the command is `env PATH=... OMP/OPENBLAS/MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m fenc.compress.run_candidate <program.py> --task <id> --trial` run from the study folder; program path `compress/programs/<task>/<family>/NNN-<slug>.py`, `def build(ctx)`, the validity sentence of plan 004 §3.3, the graphify rule; it says not to run `--full` (the agent file says "run `--full` once at the end"; overridden on purpose) | PASS |
| write folder / never-touch list | writable: `compress/programs/<task>/<family>/`, `compress/ideation/`, `scratch/proposer/` = the folders of the guard hook (`~/.claude/hooks/guard.py`, proposer: `compress/programs/`, `compress/ideation/`, `scratch/`; the hook's paths are relative to the study, whose `notes/STATUS.md` is its project root); never: `src/ tests/ prompts/ reports/ results/ docs/ notes/ vendor/ compress/archive/ compress/specs/ compress/briefs/`, other tasks' programs, git, evaluator run-time files, hooks/settings | PASS |
| CLI robustness | no mode / `--round` without `--family` / both modes / family `a/b` / unknown task: rc 2 with a message, nothing written; `next_number` counts program files and archived entries (F1 with `001`, `002` on disk → `003`) | PASS |

## 5. Archive (`--add` etc., on copies under `scratch/tester/046/arch_root*`)

| check | got | result |
|---|---|---|
| valid program added | entry `r01-F1-001`, `valid`, key (564, 1932, 994, 12), 11 lattice rows, `program_sha256`, `build_timeout_s` 75, `n_build_jobs` 9; program file now mode 0444 (not writable); `index.json` row | PASS |
| duplicate sha (same bytes as `002-same.py`, and the same file twice) | `ArchiveError` "already archived as r01-F1-001", exit 2 | PASS |
| duplicate id, other bytes, same round | `ArchiveError` "entry r01-F1-001 exists"; the same file in round 2 is a new id `r02-F1-001` | PASS |
| family mismatch (`FAMILY = F1` in folder `F2`) | `ArchiveError`; entries 3 → 3, the program stays writable, nothing archived | PASS |
| program outside `compress/programs`, program of another task's folder, badly named file | `ArchiveError` each; unknown task: `ValueError` in the library (the CLI prints the list and exits 2) | PASS |
| invalid programs are archived | wrong angle: `valid False`, `inexact`, error $1.2\cdot10^{-3}$, all 3 cases listed; contract failure: entry with `family` from the folder, `key` null | PASS |
| strict JSON | NaN program: `error` null, `error_finite` false, `nonfinite_fields` = `['$.error', '$.cases[0].error', '$.cases[1].error', '$.cases[2].error']`; `json.loads(..., parse_constant=raise)` succeeds; no `NaN` / `Infinity` literal in any entry (grep of the four seed entries: 0; the word "NaN" occurs only in the program's `summary` text) | PASS |
| `--check`, `best()`, index | consistent entry/index sets; `best(task)` = seed (564, 550 > 544) and equals the minimum over the valid entries; `best(task, "F1")` the F1 entry; `best(task, "F3")` None (invalid / non-finite only); editing an archived program → "changed after archiving (sha256 differs)"; a row removed from the index → "entry file not listed in index.json"; restoring → consistent | PASS |
| `--close` | `loop.json` {stop_reason b, runs 7, rounds 5, families F1, F3, F4} | PASS |

## 6. Notes (not failures)

- **N1 (action for the coordinator): the four seed entries were produced on a dirty tree.** `compress/archive/*/entries/r00-seed-000.json` carry `git_commit 41497f49`, `git_dirty_study: true` (generated before the step-7.2 commit; their numbers equal my runs). Since this commit freezes the evaluator, regenerate the four seed entries on a clean worktree of the step-7.2 commit (as for `results/verify` in step 7.0c) so that their provenance names the frozen code; I did not touch them.
- **N2: archive TOCTOU.** `archive.add` computes the sha256 of the program file before the evaluation and stores that value, while `evaluate_program` hashes the bytes it reads itself. With a file edited between the two (my `evil` evaluate hook), the entry holds the old sha and the key of the new bytes; `--check` then reports "changed after archiving", so it is detected, but only afterwards. Cheap fix: compare `res["program_sha256"]` with `sha` and refuse. Needs a concurrent writer; programs cannot write files under the guard (N3 of 044 aside).
- **N3: contract failures record `build_timeout_s` / `n_build_jobs` = null** (R2 of 045; the docstring says the entry has them). Cosmetic.
- **N4: `lsh-transcoder` has no angle but is built at three.** Builder's point 5: harmless (the target does not depend on $\theta$; each case is built 6 times in full, 4 in trial, 0.4 s each; a program that uses `ctx.theta` must still satisfy the skeleton and exactness at all three, which is the only extra constraint); the spec says "There is no angle" and still lists the angles under Validity. Keep it (it makes the evaluator uniform and costs nothing); I would add one sentence to the spec prose.

## 7. Builder's open points: my view

- **Point 2 (lattices of the transcoder lattice run).** Part (ii) rebuilds every hop and plaquette of variant `compressed` at 2×2, 2×3, 2×4 in `full` (30 rows; the 60 s of `build_timeout_s` is the build limit of the worker, the lattice run happens in the parent afterwards and is not limited) and at 2×2, 2×3 in the tester's `embedded_terms(..., "trial")`. Since the local check already covers every site-valid code, and I verified that these codes are exactly the ones a physical state shows, part (ii) cannot reject a locally valid program; it is a consistency check of the assembly (ancilla sharing between site maps, link-copy CX, the spin-network wire map). Keeping all three lattices in `full` is right (2×4 is where interior sites appear four times and the shared ancillas are exercised most); the cost is 48 s per full evaluation, acceptable for the coordinator's archiving step, and the lattice run is skipped when a case is already locally invalid (verified: `t_drop_gate` in full returns after the local check).
- **Point 4.** Checked independently, §2: the target, the lattice reference and the production circuit agree with my own diagonal to 0 / $10^{-14}$.
- **Point 5.** See N4.
- Points 1, 3, 6: I did not receive their text; what I checked from the message (the freeze of the evaluator, the archive and spec/brief behaviour) is above.
