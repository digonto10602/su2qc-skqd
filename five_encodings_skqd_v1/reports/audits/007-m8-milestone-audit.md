# Audit 007 — milestone M8 (T at several angles, the uncompressed-circuit table, the archive integrity fix, the final report)

- Date: 2026-11-19
- Git commit: `d96954fd` (HEAD; the code and results under review are those of `df5cfe99`, which tester 068 ran; `df5cfe99..d96954fd` adds only `notes/STATUS.md` and `reports/tests/068`)
- Commit range: `fenc-milestone-7..d96954fd` (study folder `five_encodings_skqd_v1/`)
- Plan in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md` (locked `fenc-acceptance-v4`), on top of 003 as amended by 004
- Related reports: previous audit `reports/audits/006-m7-milestone-audit.md` (notes N1–N10); tester reports `reports/tests/065`, `066` (FAIL, D1), `067` (recheck PASS), `068` (gate, full PASS, 1527 tests)
- Path note: `~/.claude/bin/next-num reports/audits m8 milestone audit` resolved to the repository root (`001-…`); the study numbers its own folder, so 007 is used.
- Auditor helpers and their outputs: `scratch/auditor/007/` (`a1_rerank.py`, `a2_dt.py`, `a3_sources.py`, `a4_prod.py`, `a5_tshare.py`, `*.out`). Environment: conda env `coding`, one BLAS thread, `taskset -c 9-11,13-17`, `PYTHONHASHSEED=0`, `FENC_SRC`/`FENC_RESULTS` unset. Nothing outside `scratch/auditor/007/` and this file was written.

## Verdict: PASS WITH NOTES

No blocking issue. The angle points are the angles the study uses (I recomputed $\Delta t$ from two Hamiltonian constructions, agreement $\le 3\times10^{-15}$). The "uncompressed" label behaves as intended on the 4 steps I rebuilt by other means. The multi-angle ranking and the dominance test reproduce from the raw rows. The baseline-call record is confirmed by a check that does not depend on the call counter. The N9 test is not weaker than before. The notes below concern wording and completeness of the report, plus one limit of the instrumentation that the report already states.

## 1. What was asked

Review the M8 diff for silent physics and numerical errors, and for wrong claims in `results/report/five_encodings_report.md`: the new sections T9 (T at 21 angle points), T10 (where each circuit comes from), T11 (archive under the multi-angle key, baseline record), the "Owner decisions and open notes" section, and the changed §3/§4/T8 prose. Seven focus items were given by the coordinator (angle points; the label "uncompressed" (N5); the baseline-call record; the multi-angle key and re-ranking; the N9 fix; report claims; hard rules).

Terms used here, once:
- *T count* $T(\varepsilon)$: the number of T gates after each rotation is replaced by a Clifford+T sequence of accuracy $\varepsilon=10^{-6}$. *Clifford+T* is the standard fault-tolerant gate set. The replacement is done by *gridsynth*, the Ross–Selinger synthesis algorithm (arXiv:1403.2975).
- *Angle point* (the plan's label): one triple $(\theta, g^2, m)$ at which a circuit is built and counted.
- *Production angle*: $\theta=k\,\Delta t$, $k=1..4$, the angle of the circuit $S(k\Delta t)$ whose output the study samples. Here $\Delta t=\pi/(E_{\max}-E_0)$ of the sector, and $S$ is the *coarse step* (each term group exponentiated once with the same angle).
- *Uncompressed* (the plan's label): a circuit that equals the circuit of variant `general` gate for gate.
- *Fallback*: a loop program returning `ctx.baseline()`, the production circuit.
- *key′*: the ranking tuple (CX, $\Sigma_T$, depth, wires), where $\Sigma_T$ is the sum of $T$ over the angle points.
- *Dominance*: entry B dominates entry A if it is no worse in CX, depth, wires and in $T$ at every point, and strictly better in at least one of them.
- *Worker*: a fresh Python interpreter that builds a program.
- *Audit guard*: the evaluator's in-process block on file writes, process spawns and sockets.

## 2. What I did

1. Oriented with graphify (`graphify query "angle points classify uncompressed rerank baseline"`). Then I read `src/fenc/angles.py`, `src/fenc/compress/rerank.py`, the `archive.py` and unit-test diffs, `scripts/m8_angles.py`, the adoption code in `src/fenc/terms/m7.py`, `Case.context` in `src/fenc/compress/tasks.py`, the vendored scanner, the new METHODS text, the locked tests S1/S4/G2/H2/H3, and the report lines 556–875.
2. **$\Delta t$ recomputed without `fenc`** (`a2_dt.py`). Route (i): the redundant full-space Hamiltonian of the package (`skqd.fullspace`, built from $U$, $L$, $R$, $\psi$ with explicit Jordan–Wigner strings, projected on the Gauss-law kernel) at 2x2. Route (ii): the dressed-site builder (`skqd.hamiltonian`) with dense `numpy.linalg.eigvalsh` at 2x2 and 2x3. Both routes, both couplings $(g^2,m)=(4,0.75),(2,0.375)$ and both sectors $2B=0,2$ were compared with every stored production $\theta$.
3. **T10 recomputed by other means** (`a3_sources.py`, fresh interpreter, counting point) for `spinnet` 2x3 `compressed` and `m7`, `lsh` 2x2 `m7` and `twelve` 2x2 `compressed`. Equality used qiskit's own circuit (DAG) equality instead of `fenc.angles.same_circuit`. CX came from `qiskit.transpile(basis_gates=["cx","u"], optimization_level=0)` instead of the vendored lowering.
4. **key′, ranks, dominance and the baseline record recomputed from the raw rows** of `results/rerank/*.json` (`a1_rerank.py`). I also checked each non-seed (entry, case) CX against the seed's, which is the baseline's.
5. **T9 comparisons restricted to the 16 production points** (`a4_prod.py`). **Share of $T$ in uncompressed circuits** (`a5_tshare.py`).
6. Consistency checks between files: the `lsh-diag` diagonal $T$ in the `m7` step, in the `m7` term and in the rerank rows, and the `spinnet-hop` rerank $T$ against the `m7` angle files. Also `python -m fenc.compress.archive --task T --check` for the 4 tasks, a static grep of all 48 archived programs for every way they reach the baseline, and a grep of the renderer diff for typed numbers.

## 3. Results

### 3.1 Checklist

| Item | Verdict | Where / evidence |
|---|---|---|
| Equations match METHODS (§9 points and statistic, §14 key′, dominance) | OK | `src/fenc/angles.py:38-52`, `src/fenc/compress/rerank.py:193-240`; METHODS §9, §14 |
| $\Delta t=\pi/(E_{\max}-E_0)$ per sector, production $\theta=k\Delta t$ | OK | `a2_dt.py`: max $\lvert\theta_{\rm stored}-k\Delta t\rvert\le3.1\times10^{-15}$ over 48 production angles at 2x2 and 2x3, both routes; e.g. 2x2, $g^2=4$, $2B=0$: $\Delta t=0.245011947224759$ |
| Angles are the ones the study samples ($S(k\Delta t)$, METHODS §11) | OK | `docs/METHODS.md` §11 "States"; `fenc/angles.py:46-51` |
| `lsh-diag` built at the coupling of each point | OK | `fenc/terms/m7.py:113-117` (m7), `rerank.py:45-52` (rerank); diagonal $T$ equal in step, term and rerank rows at 63 of 63 (lattice, point) pairs |
| T at a point = T of the circuit built at that point under the m7 protocol | OK (convention) | fresh interpreter per point (`angles.py:172-181`). `_built` is cached per (case, $\theta$, coupling) (`m7.py:101`), so term and step share one build. See note N-B for the remaining history effect |
| Time-evolution sign / ordering | N/A | not changed in M8 |
| Basis, qubit ordering, wire mapping | N/A | not changed in M8 (labels compare data qubits and wires: `angles.py:85`) |
| "Uncompressed" label (N5) | OK | 4 rebuilt steps (40 circuits): my DAG equality and my CX agree with the committed label and CX in 40 of 40; shares 87.7 %, 3.9 %, 0.0 %, 95.2 % reproduced. No mislabel is possible in either direction for the present variants (§3.3) |
| Baseline-call record (T11) | OK, with a stated limit | `a1_rerank.out`: seeds 673 of 673 builds called and returned the baseline; non-seed 0 of 11 268. Independent check: every non-seed (entry, case) has strictly fewer CX than the baseline (0 exceptions), so none can have delivered the baseline by any path. Bypass of the counter possible in principle: note N-F |
| key′, ranks, dominance | OK | `a1_rerank.out`: key′ and `T_by_point` of all 48 entries equal the stored ones; `ranking_multi`, `ranking_single`, adopted ranks and `adopted_dominated_by = []` reproduced; no entry is $\le$ the adopted one at every point even when depth is ignored |
| Truncation, cut-offs | N/A | $j_{\max}=\tfrac12$ unchanged; $\varepsilon=10^{-6}$ per rotation as METHODS §9 |
| Normalisation / real expectation values | N/A | no state or observable in M8 |
| Precision | OK | float64 angles; $\theta$ passed between processes by `repr` (`angles.py:177`); integers exact |
| Randomness, seeds | OK | no random draw in M8; `PYTHONHASHSEED=0` fixed and recorded in `protocol`; gridsynth is deterministic |
| Tests exercise the production path | OK | S1 rebuilds with `fenc.terms` and compares in the test; S4 has a lying-label control; G2 pins the counting point to the M3/M4/M7 counts; H2 recomputes rankings and dominance; H3 compares rerank rows with the `m7` angle files from a different code path |
| No silently caught exceptions | OK | `rerank.py:136` catches `BaseException` inside the worker and sends it to the parent as `failure`, which raises `RerankError` (`:100-101`). `:155` re-raises. `angles.py:179-180` raises. `m8_angles.py:276-281` exits 2/3. (The archived `spinnet-hop` program's own broad `except` is audit 006 N3, unchanged and recorded by T11) |
| No hard-coded expected numbers in source | OK with note N-C | `fenc.angles` holds only plan constants (the 5 generic angles). The renderer types a few counts and one quoted percentage |
| N9 fix not weaker | OK | `tests/unit/test_compress_archive.py:62-81`: sha256 of every archived program against entry and index, plus seed identity; `archive --check` ×4 consistent, 0 writable programs in this tree |
| Provenance | OK | 27 + 4 result files: `git_commit` `087e3155`, `git_dirty_study` false (tester 068 row 18; rerank files re-read here) |

### 3.2 Angle points (focus item 1)

The 21 points per lattice are the 5 generic angles of the evaluator and testers 055/056, plus the 16 production angles $k\Delta t$ ($k=1..4$, $g^2\in\{4,2\}$, $2B\in\{0,2\}$), all on $m=\tfrac3{16}g^2$. The production angles are exactly those of the sampled states $|\psi_{r,k}\rangle=S(k\Delta t)|b_r\rangle$ (METHODS §11). The study samples one coarse step at angle $k\Delta t$, not $k$ steps at $\Delta t$, so $k\Delta t$ is the right angle to count.

My recomputation (command `python scratch/auditor/007/a2_dt.py`, 160 s on one core) gives, for example:

| lattice | $g^2$ | $2B$ | dim | $\Delta t$ (full space) | $\Delta t$ (dressed) | $4\Delta t$ |
|---|---|---|---|---|---|---|
| 2x2 | 4 | 0 | 38 | 0.245011947224759 | 0.245011947224759 | 0.980048 |
| 2x2 | 2 | 2 | 20 | 0.559003392056926 | 0.559003392056925 | 2.236014 |
| 2x3 | 4 | 0 | 677 | — | 0.156443317449925 | 0.625773 |
| 2x3 | 2 | 2 | 426 | — | 0.305225990472984 | 1.220904 |

The stored $\theta$ agree to $\le3.1\times10^{-15}$ (tolerance T24: $4\times10^{-8}$). The production ranges quoted in T9 (2x2: 0.2450–2.2360; 2x3: 0.1564–1.2209) follow. The smallest distance from a multiple of $\pi/2$ is at $4\Delta t=1.650342$: $(1.650342-\pi/2)/(\pi/2)=0.051$, as reported. 2x4 was not recomputed (it needs ARPACK; the stored values are the seeded ones of METHODS §11).

Does the T count at a point belong to the circuit that would run there?
- For `general` and `compressed`: yes, they are deterministic constructions.
- For `m7`, `lsh-diag` is built at the point's $(g^2,m)$ in production (`m7.py:113-117`) and in the rerank (`rerank.py:49-51`). The baseline closure reads `ctx.g2`, `ctx.m` (`tasks.py:79-80`), so the seed's $T$ at $g^2=2$ is also correct.
- The fresh-interpreter protocol builds the step first, then the terms. `_built` is `lru_cache`d on (case, $\theta$, coupling), so the term reuses the step's circuit. I confirmed equal diagonal $T$ in the step, in the term and in the rerank at 63 of 63 (lattice, point) pairs, and equal per-link $T$ for the adopted `spinnet-hop` at 441 of 441.

Restricted to the 16 production points, no conclusion of T9 or §3 changes (`a4_prod.out`):
- `general`→`compressed` for `twelve` is fewer at 16/16, 15/16 and 15/16 points (2x2, 2x3, 2x4).
- Every `compressed`→`m7` row is fewer at 16/16.
- The fewest-$T$ encoding is the same at every production point except 2x3 `m7` (`twelve` 15, `lsh` 1), consistent with the reported "20 of 21".

### 3.3 The "uncompressed" label (focus item 2)

The definition, "gate-for-gate equal to the `general` circuit of the same term", is the right operational definition of "the step falls back to the uncompressed circuit" in this code, for two reasons.

- `m7` adopts a loop circuit only if it has strictly fewer CX than the circuit it replaces and did not fall back (`fenc/terms/m7.py:156`, and `:274` for LSH terms). Otherwise it returns the `compressed` circuit unchanged (`_tag`, `:145-148`). For diagonal and hop terms that circuit is the `general` one.
- The archive plaquettes are strictly cheaper than the general ones (twelve 111 vs 294, spinnet/lsh 35 vs 58 and 105 vs 128 CX; `a3_sources` output).

So a circuit labelled `loop`/`archive` is always strictly cheaper in CX than the general one, and a circuit labelled `uncompressed` is literally the general circuit. Neither mislabel (effectively uncompressed but labelled otherwise, or the reverse) can occur with the present variants. The locked control S4 shows that a label claimed in `meta` cannot override the circuit comparison.

Own check (other equality, other CX lowering; `a3_sources.py`):

| step | uncompressed circuits (mine = committed) | CX of step | CX in uncompressed | share |
|---|---|---|---|---|
| spinnet 2x3 compressed | diag, hop0–hop6 (8 of 10) | 1710 | 1500 | 87.7 % |
| spinnet 2x3 m7 | diag (1 of 10) | 511 | 20 | 3.9 % |
| lsh 2x2 m7 | none (0 of 8) | 189 | 0 | 0.0 % |
| twelve 2x2 compressed | diag, hop0–hop3 (5 of 6) | 2303 | 2192 | 95.2 % |

All four agree with T10 (report lines 722–739).

Is the owner's question answered clearly? Mostly. T10 says which terms are uncompressed per variant and encoding, gives the reason ("no compressed circuit for this term") and counts fallbacks (0). Two weaknesses are in notes N-A and N-E: the share is given in CX only, and the per-variant bullets use double negatives.

### 3.4 Baseline-call record (focus item 3)

Mechanism (`rerank.py:121-129`): the `ctx` objects are made before the program is imported. `ctx.baseline` (a `SimpleNamespace` attribute, `tasks.py:79-82`) is replaced by a counting wrapper, then the guard is installed, then the program is loaded.

- **Aliases and stored references.** Seen. Any reference the program can take (`b = ctx.baseline`, `getattr(ctx, "baseline")`, a module-level cache of the function) is the wrapper. A stored reference to a baseline *circuit* from an earlier build would give `baseline_calls = 0` but `same_as_baseline = True`, which the parent computes.
- **Subprocess.** Cannot happen: the audit guard denies spawns, the build fails and `RerankError` is raised (never a row).
- **Introspection.** Not seen. A program could reach the unwrapped function through `ctx.baseline.__defaults__[1]` (`rerank.py:126` stores `orig` as a default argument) or through `ctx.new_builder.__closure__` → `Case._baseline`. The vendored scanner forbids only the names `open, exec, eval, compile, __import__, input, breakpoint` (`vendor/su2qc-encoding-0eb4b72/src/su2plaq/compress/evaluate.py:57`), not dunder attributes. The report states the counter is "an audit aid, not a security boundary" (line 813), which is correct.
- **What the 48 programs actually do.** Static grep: every baseline access is a direct `ctx.baseline()` call (in the seeds, in fallback branches of 15 non-seed programs, and in the `_baseline(ctx)` helpers of `spinnet-hop/F4/005`, `lsh-diag/F1/001`, `/002`). None of `__defaults__`, `__closure__`, `__globals__`, `__dict__`, `inspect`, `cell_contents`, `vars(ctx)` occurs.
- **A check that does not use the counter.** For all 44 non-seed entries and all their cases, the CX of the delivered circuit is strictly below the seed's CX for that case (`a1_rerank.out`: 0 exceptions). The baseline's CX does not depend on how it was obtained, so no non-seed build delivered the baseline circuit by any path. The T11 statement "0 of 44 non-seed entries … 0 delivered it" therefore holds independently of the counter.

### 3.5 Multi-angle key and re-ranking (focus item 4)

From the raw rows (`a1_rerank.out`):
- key′, `T_by_point`, both rankings, best entries and adopted ranks equal the stored ones in all four tasks.
- The dominance test (`rerank.py:234-240`, recomputed independently) gives no dominator of any adopted entry. No entry has CX $\le$ and $T_p\le$ at every point even if depth is ignored.
- `spinnet-hop`: best under key′ is `r05-F1-005` ($\Sigma_T=445\,020$) against adopted `r05-F4-005` (445 024; depth 118 vs 92; fewer $T$ at 11, equal at 1, more at 9 points). Reproduced.

The decision to report only, keeping the adopted entry, is stated honestly in T11 ("the adopted entries are not changed … `M7_PIN` stays empty; a dominating entry would be a case for the owner") and in rows Q10 and Q11. One sentence of T8 now reads oddly next to T11 (note N-D).

### 3.6 N9 fix (focus item 5)

The new test (`tests/unit/test_compress_archive.py:62-81`):
- checks that the index lists exactly the entry files;
- for **every** entry of the four tasks, checks the program sha256 against both the entry and the index;
- checks the identity of the four seeds.

The dropped assertion (`not st_mode & S_IWUSR` on 4 seeds) could not detect a changed file and failed on every clone. The new one detects a change of any of the 48 programs. The local read-only barrier is still tested where a test controls the mode: `test_add_writes_entry_and_index_and_locks_the_program` and the locked `m8/test_m8_archive_lock.py` K2–K4 (K3: `lock` refuses an edited program). `--lock` refuses unless `check` is clean (`archive.py:201-212`). Not weakened. In this tree, `archive --check` reports all 4 archives consistent with 0 writable programs.

### 3.7 Report claims (focus item 6)

Checked against files:
- T9 statistics and pairs (recomputed for all 27 files in `a4_prod.py`; tester 068 recounted one file at all 21 points by another lowering).
- T10 (4 rows above).
- T11 table, ranks, per-point picture and baseline lines (`a1_rerank.out`).
- Q6: 49 runs = 18+21+7+3 in `loop.json`. 48 left a file: 44 non-seed archive entries plus 4 ideation files (`compress/ideation/*.md`). The 49th is the counted but not run `spinnet-hop` round-5 F2 slot (`notes/STATUS.md` 2026-11-18 "COORDINATOR DECISION round 5").
- Q8 (27 verification files), Q10 (best under key′ in 3 of 4, dominated in none), Q11, Q12.
- N1 (on-line points), N3 (0 of 441), N4 (0.051, CX constant in 27 + 4 files), N5, N6 (48 of 48 `reproduces_archive`), N8, N9 (48).
- The "about 15 %" figure is quoted correctly: tester 057 gives "+15 %", tester 060 "+14 % to +16 %".

All correct except the wording points in the notes. N2 is discussed in note N-B.

### 3.8 Hard rules (focus item 7)

Met; see the checklist. No float32, no unseeded randomness, and no exception swallowed in study code.

## 4. Notes (all NON-BLOCKING)

**N-A. T10 gives the uncompressed share in CX only. In `m7` the uncompressed diagonal carries 11–20 % of the step's $T$.**
- Where: `results/report/five_encodings_report.md:720-744`, `scripts/m6_report.py:2283`.
- What: the `m7` share of CX in uncompressed circuits is 0.0–5.8 % (CX share) for `twelve` and `spinnet`, but the same circuits carry a mean of 13.3 / 12.0 / 11.5 % (`twelve` 2x2/2x3/2x4) and 19.4 / 14.2 / 12.9 % (`spinnet`) of the step $T$ over the 21 points. Source: `scratch/auditor/007/a5_tshare.out`.
- Why it matters: the report treats $T$ as a main cost. A reader of "0.0 %" for `twelve` `m7` would conclude that nothing costly is left uncompressed. In fact the `twelve` diagonal (0 CX) has no compressed version, and its rotations cost about an eighth of the step's $T$. The `lsh-diag` loop shows that such a diagonal can be cut: minimal rotation support, $T$ 5220 → 2294 at the scoring point.
- Fix: add a column "share of $T$ in uncompressed circuits (mean over the points)" to `T10_step_sources`. Add one sentence saying that the remaining uncompressed term in `m7` is the diagonal of `twelve` and `spinnet` (no loop task covered it), carrying 11–20 % of the step $T$.

**N-B. N2 is answered by a convention, not removed. The row says "Resolved by Q10".**
- Where: report line 866, `scripts/m6_report.py:2604-2605`; T8 paragraph line 644.
- What: the angle part of N2 is answered by T9/T11. The build-history part is not removed. The adopted `lsh-diag` program still returns different circuits at 3 of 63 (lattice, point) builds depending on the process history, all at 2x4 *production* points (`prod:g2=4:2B=0:k=3`, `k=4`, `prod:g2=2:2B=2:k=1`), by 26, 15 and 17 T (`scratch/planner/p005/history_summary.txt`). Tester 060 saw up to 72 T under other histories. The fresh-interpreter protocol picks one well-defined number, a convention that METHODS §9 states. The report states the protocol but gives neither the size of the effect nor the word "convention".
- Fix: reword the N2 row to "Angle part: answered by Q10 (T9, T11). Build-history part: not removed; the committed numbers are those of one fresh interpreter per point (a convention); other build orders change the `lsh-diag` $T$ at 3 of 63 builds by up to 26 T (plan 005 P4; up to 72 T in tester 060)." Compute the 3/63 and 26 from a committed file, or quote them as quoted numbers.

**N-C. A few numbers are typed into the renderer.**
- Where: `scripts/m6_report.py:1982`, `:2435`, `:2639` ("48 archived programs"); `:2599`, `:2602` ("about 15 %"); `:2572-2574` (the Q6 explanation for a residual of exactly one run is fixed text).
- What: all are correct today. The 48 is available as `len(entries)` over `D.rerank`. The 15 % is a quoted figure (plan 005 Q12 asks for it) with its sources named.
- Fix: compute the 48. Keep the 15 % as quoted but write the range and sources ("+14 % to +16 %, testers 057, 060").

**N-D. One T8 sentence now conflicts with T11.**
- Where: report line 644 (`scripts/m6_report.py:2053`), "its choice over the other round-5 entries is also fixed by depth, which does not depend on the angle".
- What: under the key at 0.37 the round-5 order was decided by $T$ (21 344 < 21 360 < 21 384), not by depth. Under key′, `r05-F4-005` is second. Depth is an angle-independent point in its favour, but it did not "fix" the choice.
- Fix: replace with "it also has the lowest depth of the round-5 entries (92 against 104 and 118); under the multi-angle key of T11 it ranks second to `r05-F1-005` by 4 T of 445 024, without dominance."

**N-E. Wording for a non-specialist.**
- (i) T10 bullets (lines 741–742) use "not uncompressed …". A plain direct answer to the owner's question would help at the top of T10: "No step falls back to an uncompressed circuit because a loop program gave up (0 fallbacks). Uncompressed by design: in `compressed`, the diagonal and every hopping circuit (87–95 % of the CX); in `m7`, only the diagonal of `twelve` and `spinnet`; in LSH `m7`, nothing."
- (ii) T9 line 652 lists the generic couplings as "at ($g^2=2$, $m=0.375$) and ($g^2=4$, $m=0.75$)" without saying that only $\theta=-0.91$ uses the first.
- (iii) `PYTHONHASHSEED` (line 652) is undefined. "Fresh interpreter" is used at line 644 before its definition at line 748. "Seed program" is not defined in T8/T11.
- (iv) Line 751, "8 other entries change rank", lists `r05-F1-005` again. The count is right (9 with the adopted entry) but reads as double counting.

**N-F. The baseline counter can be bypassed by introspection; state it for a future evaluator.**
- Where: `src/fenc/compress/rerank.py:126` (the unwrapped function sits in the wrapper's `__defaults__`), `src/fenc/terms/m7.py:119-125` (in its closure), `tasks.py:79-82` (`new_builder` closes over the `Case`); vendored scanner `evaluate.py:57`.
- What: not exercised by any of the 48 programs (grep), and the T11 conclusion is confirmed independently by CX (§3.4). The report's limit sentence (line 813) is accurate.
- Fix (for the METHODS §14 rule for a future loop only): make the evaluator decide "fallback" in the parent by comparing each delivered circuit with the baseline, gate for gate and in CX. That cannot be bypassed. Keep the call counter as an aid only, or forbid dunder attribute access in the scanner.

**N-G. Max-over-$\eta$ aggregation of `twelve-hop`: two different "means".**
- Where: `src/fenc/compress/rerank.py:220-223`.
- What: for the aggregation `max`, $\Sigma_T=\max_\eta\sum_pT_{\eta,p}$, while `T_by_point` (used for $T_{\min}$, $T_{\max}$ and dominance) is $\max_\eta T_{\eta,p}$ per point. In general $\Sigma_T/n\le\frac1n\sum_p\max_\eta T_{\eta,p}$, and dominance on per-point maxima is not "cheaper for every $\eta$ at every point". In this archive the two means coincide for all 18 entries (`a1_rerank.out`), so no number in the report is affected. This follows the plan (D27).
- Fix: one sentence in METHODS §14.

## 5. What the result means

- The T-at-several-angles analysis counts the circuits the study actually uses, at the right angles.
- The "uncompressed" table is computed by comparing circuits, not by trusting labels, and its numbers reproduce.
- The re-ranking and dominance statements are correct.
- The claim that no archived non-seed program falls back to the production circuit holds even without trusting the call counter.
- The N9 test change strengthens the integrity check.
- The report is factually right. Its main gap is that the remaining uncompressed part of `m7` is described by CX only, which hides that it carries 11–20 % of the step's $T$ (N-A).

## 6. Problems and assumptions

- $\Delta t$ was recomputed at 2x2 (two routes) and 2x3 (one route, the dressed-site builder with dense diagonalisation). It was not recomputed at 2x4: that needs ARPACK and the package's seeded start vector.
- My T10 check covers 4 of 18 (encoding, lattice, variant) steps, at the counting point only. The locked tests S1, G4 cover all of them at three points or more.
- My CX counter (qiskit transpile to {cx, u}) agreed with the vendored lowering on all 40 circuits checked. It is a second implementation of the same lowering rules, not a proof that those rules are right (they were audited at M2/M3).
- I did not rerun the rerank workers. The baseline record is judged from the committed rows, the program sources and the CX argument of §3.4.
