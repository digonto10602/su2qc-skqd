# Tester report 061: M7 step 7.6, variant `m7` (mode `step`)

- Date: 2026-11-18
- Commit: `872d2e5b` (HEAD when the checks ran; it only adds report 060 on top of `99cb1f3a`, the HEAD at hand-over). The code under test is **uncommitted** in the working tree (new: `src/fenc/terms/m7.py`, `scripts/m7_counts.py`, `tests/unit/test_terms_m7.py`, `tests/unit/test_m7_counts_script.py`; modified: `params.py`, `terms/{twelve,spinnet,lsh}.py`, `scripts/m6_report.py`, the default re-render of `results/report/five_encodings_report.md`, five unit-test files).
- Plan in force: `prompts/003` row 7.6 as amended by `prompts/004` row 7.6 (the five `--with-m7` points).
- Related reports: 056 (r05 spinnet final check), 059 (r02 transcoder check), 060 (r02 lsh-diag final check).
- Raw outputs and scripts: `scratch/tester/061/` (counts, verify and compress files in `m7A/`, `m7B/`, `m7C/`, `m7/`; scripts `check2_counts_identity.py`, `check3_sim.py`, `check3_neg.py`, `check4_integrity.py`, `check6_step.py`, `repro_stress.py`; logs in `logs/`; summary `summary.json`). Nothing was written to the real `results/`, to `src/`, to the tests or to STATUS. Cores 10, 11, 13, 14 only; no process is left running.

## 1. What was asked

Verify step 7.6 of the M7 loop, the variant `m7`. In plain words: `m7` is the circuit family "compressed" in which the hopping circuits, the LSH transcoder (the circuit that converts between the LSH register and the spin-network register) and the LSH diagonal are replaced by the frozen programs of the compression loop (twelve-hop `r05-F1-005`, spinnet-hop `r05-F4-005`, lsh-transcoder `r02-F1-002`, lsh-diag `r02-F1-002`) wherever the program has strictly fewer CX gates (CX = controlled-NOT, the two-qubit gate that is the cost measure). The coordinator listed seven checks and, mid-run, one extra: does the history dependence of the T selection of `lsh-diag` r02-F1-002 (found by tester 060) make the `m7` numbers irreproducible?

## 2. What was done

Environment for every command: `env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src`, `ulimit -v 6000000` (12000000 only for the twelve 2x4 verify), `taskset -c 10,11,13,14`.

Commands (from `five_encodings_skqd_v1/`; `P="python -m pytest -c pytest.ini --rootdir . -n 4 -q"`):

1. `$P tests/acceptance/m7/test_m7_variant.py`; `$P tests/acceptance/m7/test_m7_variant_patterns.py`; `$P tests/acceptance/m7`; `$P tests/unit`.
2. From `scratch/tester/061/`: `python ../../../scripts/m7_counts.py --what counts --out m7A` (all nine pairs in one process); the same with `--only enc,L` one fresh process per pair into `m7B/`; `--only lsh,2 --only lsh,3 --only lsh,4 --what all --out m7C` (LSH counts of a lattice run after the verification of the previous lattice, in one process); `--only enc,L --what verify --out m7` for the other eight pairs; `--what compress --out m7`; `python compare_counts.py`; `python check2_counts_identity.py`.
3. `python check3_sim.py` (my own simulator, 8 terms at 2x3); `python check3_neg.py` (negative controls).
4. `python check4_integrity.py`.
5. `python ../../../scripts/m6_report.py --with-m7 --results res_m7 --out out_m7` then `--with-m7 --check ...`; default render of the real `results/`; `--check`; diffs.
6. Reading of `m7.py`; `python check6_step.py` (LSH step against the exact product).
7. `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repository root); `sha256sum -c SHA256SUMS --quiet` in the vendor folder.
8. Reproducibility (the coordinator's added check): `repro_stress.py cold|warm|warm_rev` and `repro_stress2.py` (details in section 3, check 8).

### Checks table

| # | Check | Expected | Got | Tolerance | Result |
|---|---|---|---|---|---|
| 1a | `m7/test_m7_variant.py` (W1-W4), slow rows included | all pass | 114 passed, 78.3 s | none failing | PASS |
| 1b | `m7/test_m7_variant_patterns.py` (W5-W7), slow rows included | all pass | 90 passed, 81.8 s (81 W5 rows, 6 W6, 3 W7) | none failing | PASS |
| 1c | all of `tests/acceptance/m7` | 243 pass | 243 passed, 210.6 s | none failing | PASS |
| 1d | `tests/unit` | all pass | 591 passed, 78.9 s | none failing | PASS |
| 2a | `m7_counts.py` counts, 9 pairs, status | PASS | 9 of 9 PASS, 0 fallbacks recorded | - | PASS |
| 2b | step CX compressed -> m7, all nine pairs, against the builder | equal to the builder | twelve 2303->431, 4062->786, 5821->1141; spinnet 275->139, 1710->511, 4301->883; lsh 347->189, 1872->617, 4553->1047; 585 fields compared (CX, T, CX of compressed, entry, adopted, CZ median, wires, ancillas): 0 differences | exact integers | PASS |
| 2c | per term and per step, 99 rows (6 + 10 + 14 terms for each of the three encodings = 90, plus 9 steps): m7 CX $\le$ compressed CX; not adopted: equal; adopted: equal to the program's own circuit CX (twelve: plus only the embedding CZ layers; spinnet hop, LSH diagonal: equal) | W4 | 99 rows, 0 violations, 72 terms adopted, all 99 rows $\mathrm{CX}_{m7}\le\mathrm{CX}_{\rm compressed}$ | exact | PASS |
| 2d | verify, 9 pairs, every term (both points, pattern cover) and step (k = 1..4 at 2x2 and 2x3, k = 1 at 2x4) | max error $\le 10^{-10}$, status PASS | all 9 PASS; max errors: lsh 4.1e-14 / 1.0e-13 / 8.2e-14, spinnet 1.2e-14 / 7.7e-14 / 6.5e-14, twelve 9.9e-14 / 7.0e-13 / 3.8e-13 (2x2 / 2x3 / 2x4); columns and CX of every row equal the builder's | $10^{-10}$ | PASS |
| 3a | own simulator, 2x3, 8 terms (twelve hop0, hop1; spinnet hop4, hop1; LSH hop4, hop1, plaq0, diag0), $\theta=0.41$, $g^2=2$, $m=0.375$, all 1103 columns of the sectors $2B=0,2$, one global phase, ancilla leak counted | $\le10^{-10}$ | max column error 5.5e-15, 5.7e-15, 4.1e-15, 1.6e-15, 8.1e-15, 6.3e-15, 9.7e-15, 7.8e-15; leak 0 in all | $10^{-10}$ | PASS |
| 3b | negative controls of the same simulator (extra $R_z(10^{-4})$, $R_z(10^{-8})$, reference at $\theta(1+10^{-6})$) on four terms | error clearly above $10^{-10}$ | 5.7e-5 / 5.7e-9 / 4.1e-7 (twelve hop1), 5.5e-5 / 5.5e-9 / 4.1e-7 (spinnet hop4), 6.4e-5 / 6.4e-9 / 2.1e-6 (LSH diag), 6.4e-5 / 6.4e-9 / 2.1e-7 (LSH plaq0); all detected | $10^{-10}$ | PASS |
| 4a | one byte changed in a scratch copy of each of the 4 programs, `m7.STUDY` monkeypatched; `entry()`, `program_circuit()`, `build_term`, `build_step` | `ValueError` on sha mismatch | refused 11 of 11 times (`archive program ... has sha256 ..., the entry records ...` and `changed while loading`) | - | PASS |
| 4a' | `M7_PIN` to a missing entry / to the seed | `ValueError` / production circuit | `ValueError` / `None` (production circuit). Pin to an invalid entry could not be exercised: the four archives contain 0 invalid entries | - | PASS (one sub-case not testable) |
| 4b | scratch programs that call `ctx.baseline()` (one returns the baseline, one returns an empty circuit that looks 0-CX "cheaper") through `twelve_hop` with a faked entry | fallback detected, recorded, not adopted | both: `adopted False`, `m7_fallback {"reason": "the program called ctx.baseline()"}`, circuit gate-for-gate the compressed one; control with the real program: adopted, no fallback record. The seed transcoder program: both site maps recorded `fallback_to_baseline True`, `adopted []` | - | PASS |
| 4c | unknown variant `m8` for `build_term`/`build_step` of the three encodings; `site_maps=` with `m7` | `ValueError` | `ValueError` in all 7 cases | - | PASS |
| 5a | `m6_report.py --with-m7` on a scratch copy of `results/` plus my m7 files (22 files rendered), then `--with-m7 --check` | PASS | `CHECK PASS: 22 files identical to a fresh render` | byte-identical | PASS |
| 5b | default render of the real `results/` then `--check` | PASS | `CHECK PASS: 19 files`; `results/` has 0 `m7_*.json`, no `compress/` | - | PASS |
| 5c | default render of the scratch copy that contains the m7 files, compared with the default render of the real `results/` | identical | `diff -r`: identical (m7 files and `compress/` are ignored) | byte-identical | PASS |
| 5d | default render against HEAD's `results/report` | only the sha line | exactly one line differs (line 3); after substituting the old sha for the new one the files are identical; `sha256sum scripts/m6_report.py` = the sha in the line; all tables and figures identical to HEAD (`git diff --stat HEAD -- results/report`: 1 file, 1 line) | - | PASS |
| 5e | renderer refusals (scratch): a missing `verify/m7_lsh_2x3.json`; a term naming an entry with the wrong program sha256; a changed number in a counts file (check) | refused / `CHECK FAIL` | `REPORT ERROR ... is missing`; `REPORT ERROR ... not a valid entry with that program sha256`; `CHECK FAIL` (md and T3 csv differ) | - | PASS |
| 5f | T8 traceability: `T8_loop_tasks/rounds/entries.csv` against `compress/archive/<task>/loop.json` and `entries/*.json` (entries, valid, rounds, proposer runs, stop reason, best entry and key, per entry round, family, CX, T, program sha256) | equal | 320 comparisons, 0 mismatches; stop reason `b: round maximum reached` for all four tasks; best/adopted `r05-F1-005`, `r05-F4-005`, `r02-F1-002`, `r02-F1-002`; entries 18 / 20 / 7 / 3 | exact | PASS |
| 6a | LSH step: `m7` step (diagonal program first, then $T$, spin-network terms, $T^\dagger$) against the exact product of the package's term groups (own simulator, all 58 columns at 2x2 and 1103 at 2x3, $\theta=0.41$, $g^2=2$) | $\le10^{-10}$ | m7 1.9e-14 (2x2), 3.6e-14 (2x3); compressed 2.6e-15, 2.2e-14; negative control (diagonal placed last) 0.414 and 0.590 | $10^{-10}$ | PASS |
| 6b | review of `m7.py` | no silent catch, no hard-coded numbers, evaluator embed and gate checks | see section 3 | - | PASS WITH NOTES |
| 7a | `git diff --name-only fenc-acceptance-v3 -- tests/acceptance pytest.ini` | empty | empty; `git status` for those paths also empty | - | PASS |
| 7b | vendor `sha256sum -c SHA256SUMS --quiet` | OK | exit 0, no output | - | PASS |
| 8 | reproducibility of the `m7` counts against the history dependence of `lsh-diag` r02-F1-002 | same T and CX | see section 3, check 8: 0 differences in 6 build histories | exact | PASS (note) |

## 3. What the results mean

**Check 1.** The locked ids pass, slow rows included. Timings are for 4 workers on cores 10, 11, 13, 14.

**Check 2.** The step CX falls by a factor of 5.1 to 5.3 (twelve, three lattices), 2.0 / 3.3 / 4.9 (spinnet 2x2 / 2x3 / 2x4) and 1.8 / 3.0 / 4.3 (LSH). My counts are bit-for-bit the builder's. The independent identity: every adopted term's CX equals the CX of the program's own circuit, built by loading the archived file with `importlib` (not `m7._module`) on the case context at the term's angle, with CX counted by `fenc.counts.logical`. For twelve hops the m7 term is the program core plus exactly the CZ layers that the evaluator's `embed` adds (the program core has 76 CX, the term 76 or 84), and nothing else differs in the gate histogram. For the LSH hops and plaquettes (transcoder wrapped around a spin-network term) I only checked that the count is $\le$ compressed; their exact composition is verified through W5/W6 and check 3. The m7 step CX equals the sum of its circuits' CX (`logical_sum_of_circuits`), and m7 is never worse than compressed per term or per step (99 rows).

**Check 3.** An independent simulator (sparse bit-string state, qiskit gate matrices, no code from `fenc.verify`, the locked helpers or `su2plaq`'s sparse simulator) gives errors of at most $9.7\times10^{-15}$ against a dense `scipy.linalg.expm` of the package's label-basis term operator, on all 1103 columns of the two sectors (not a sample), with one global phase for all columns and the ancillas verified to return to $|0\rangle$ (leak 0). The same code flags every deliberately wrong version, down to a $10^{-8}$ rotation, so it can see errors below the tolerance by a margin of about $10^{2}$. Gates pruned below $10^{-14}$ amplitude: at most $3\times10^{-15}$ in norm.

**Check 4.** The loader refuses a program whose bytes do not match the recorded sha256, on every path (selection, load, term builders, step builder). A program that calls `ctx.baseline()` is detected through the wrapped baseline; its circuit is never adopted and the event is recorded in `meta["m7_fallback"]`. Unknown variants raise `ValueError`.

**Check 5.** The renderer is correct with and without the flag. Note that the renderer **refuses result files whose provenance says `git_dirty_study = True`**; my files were produced from the dirty tree, so for the render I set that single field to `False` in my scratch copies (and only there), after observing the refusal. The coordinator must therefore regenerate the real files on a clean worktree of the committed code, as in steps 7.0c/7.0d.

**Check 6 (review).** No `except` that swallows errors: the one `except BaseException` in `_module` removes the half-built module from `sys.modules` and re-raises. No expected number is hard-coded (CX, T, keys, shas all come from the archive or are computed). The evaluator's own checks are used: `E._scan` (contract header and import whitelist), `E._gate_violations`, wire count against `Case.n_data` and `T.MAX_WIRES`, and `E.embed` for the hops. The `lsh-diag` context overrides are complete: `Case.context` builds `states`/`outputs` independent of $(g^2,m)$ and `amps` from `diag_point(theta)`; `m7._built` replaces `g2`, `m` and `amps` at the term's own point (the baseline closure reads `ctx.g2`, `ctx.m` at call time), so nothing is stale.

The claim "running the LSH diagonal before the transcoder in the step is the same operator": yes, for the reason that the group order has `diag` first, so the product is $\cdots H_{\rm hop}\,e^{-i\theta H_{\rm diag}}$ with the diagonal acting first, and $T^\dagger S_{\rm diag}T=D_{\rm LSH}$ on the code space, so $D_{\rm LSH}$ may stand before $T$. It is not that the diagonal commutes with the hops (it does not). Numerically: the m7 step equals the exact product to 1.9e-14 (2x2) and 3.6e-14 (2x3), the compressed step to 2.6e-15 and 2.2e-14, and the same circuits with the diagonal moved to the end are wrong by 0.41 and 0.59.

**Check 7.** Locks intact.

**Check 8 (coordinator's addition): is `m7` reproducible with respect to the T selection of r02-F1-002?** The history dependence is real in the `m7` path: a sweep of 160 `lsh-diag` builds at 40 random angles and two $(g^2,m)$ points, in two opposite build orders (seed 20261118, `repro_stress2.py`), gave a different $T(10^{-6})$ in 4 of 160 points, by up to 9 T (for example $L_x=3$, $\theta=0.415170$, $(4,0.75)$: 776 against 771). But the angles that the counts files use (the $B=0$ time step $dt$ of each lattice, $g^2=4$, $m=0.75$) are not affected in any history I tried. I compared the following runs, for every term and step circuit (CX, T, CX of compressed, entry, adopted, CZ median, ancillas, wires; 585 fields for A/B/builder, 69 for C):

| Run | Process layout | Result against run A |
|---|---|---|
| A | all nine pairs in one process, counts only | reference |
| B | nine fresh processes, one per pair (lsh 2x4 first) | 0 differences |
| C | LSH only: counts of 2x3 after the verification of 2x2, counts of 2x4 after 2x3 (many other angles built before) | 0 differences |
| builder | `scratch/builder7/m7final/counts` (separate session) | 0 differences |
| warm | 160 `lsh-diag` builds at other angles first, then the counts angles | diag T 444 / 776 / 1118, step T 3570 / 10320 / 17544: identical to cold |
| warm reversed | the same in reverse order | identical |

LSH step T (the number the report prints): 3570 (2x2), 10320 (2x3), 17544 (2x4) in all six histories. So the committed numbers are reproducible under every order of the script that I tried (`--what counts`, `--what all`, `--only`, one process or many). The remaining risk is only that a different angle or build order in the future changes the T at an angle that is not in the counts files.

**Would `m6_report.py --check` fail on a rerun because of it?** No. `--check` re-renders from the committed JSON files; it never rebuilds circuits, so it cannot see the history dependence. Only a regeneration of the counts files could differ, and my six histories reproduced them exactly, so a regeneration on a clean worktree should give the same file bytes except provenance fields.

Verdict on the notes of tester 060: not a failure, a latent property of `r02-F1-002` (and of anything else that caches a gridsynth score keyed on a rounded float). I did not diagnose the mechanism further.

## 4. Problems, notes for the M7 auditor

No failures. Notes (none blocking):

1. **Dirty-tree provenance.** All my `m7` files carry `git_dirty_study = True` (code not yet committed), and `m6_report.py` refuses such files (shown). The coordinator's order is therefore: commit the code, regenerate on a clean worktree (`--what counts`, `--what verify`, `--what compress`, one job per pair, `--out` outside the worktree; the twelve 2x4 verify needs a 12 GB virtual-memory cap and about 4.6 GB resident, 201 s), copy to `results/`, render `--with-m7`, `--check`.
2. **`m7` runs the archived programs in the build process, without the evaluator's subprocess and timeout.** The programs are trusted only through the sha256 plus the archived valid entry; a hanging program would hang the build. Acceptable for four frozen programs; worth stating in METHODS.
3. **`_site_maps_cached()` (no arguments) and `_built` cache across changes of `M7_PIN` or of the entry in the same process.** My integrity script had to clear them. Harmless in production because `M7_PIN` is empty and static; a unit test that changes the pin must clear them.
4. **If an archive has no valid entry for a task, `entry()` returns `None` and `m7` silently becomes `compressed` for that task** (the files then show `m7_entries: None` in their parameters, and W4/W-tests would flag the missing adoption). Not a numerical risk today; an explicit error might be safer.
5. **Pin to an invalid archive entry is unreachable with the real archive** (0 invalid entries in the four archives), so that refusal branch (`entry()`, first `raise ValueError`) was only reviewed, not run.
6. **History dependence of `lsh-diag` r02-F1-002's T selection** (tester 060; confirmed above, 4 of 160 points, up to 9 T, none at the counts angles). If the report ever uses T of the diagonal at other angles, or the angles of the counts change, this must be re-checked. I did not use the evaluator's 24-point set of 060.
7. In this run the HEAD had moved from `99cb1f3a` to `872d2e5b` (report 060 only); the m7 code was identical to that handed over.
8. Raw numbers are in `scratch/tester/061/` (JSON with the numbers listed above), not in `results/` because the rules forbid writing there in this run.

VERDICT: PASS
