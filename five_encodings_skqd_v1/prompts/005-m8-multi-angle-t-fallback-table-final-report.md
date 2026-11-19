# Plan 005 — M8, the final milestone: T at several rotation angles, the table of uncompressed circuits, the file-mode test, the full report

**Date:** 2026-11-19  **Git commit at writing:** `f949efa9` (su2qc-skqd, master; M1–M7 closed, tag `fenc-milestone-7`)  **Author:** planner
**Plans it continues:** `prompts/003-compressed-skqd-report-hopping-compression-plan.md` as amended by `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md`. Both stay the record of M1–M7. Those milestones are closed and are **not** reopened: no result file, archive entry, adopted circuit or locked test of M1–M7 changes. This file adds one milestone, M8.
**Trigger:** the owner's decisions of 2026-11-19, verbatim: *"count at several rotation angles for q10"*; *"n5 write in the report which step has fallback to uncompressed circuit"*; *"n9, use planner"*; and, as relayed by the coordinator, "write the full report and be done" (the push to master and the report to the owner are the coordinator's). Sources of the three items: `notes/STATUS.md` (owner question Q10, log of 2026-11-18 "COORDINATOR DECISION round 5"; tester 055 item 6) and `reports/audits/006-m7-milestone-audit.md` notes N5, N9 (with N1, N2, N4, N6).
**Read with it:** `docs/METHODS.md` §9 and §14 (amended with this plan), `tests/acceptance/m8/` (the locked definition of correct for M8), `scratch/planner/p005/` (every prototype number below), `scratch/planner/fenc_proto5/` (the planner's throw-away implementation).

All paths are relative to `five_encodings_skqd_v1/` unless they start with `../` or `~`. Words used: *T count* $T(\varepsilon)$ = number of T gates after every rotation is replaced by a Clifford+T sequence of accuracy $\varepsilon$ (here always $\varepsilon=10^{-6}$ per rotation, METHODS §9); *angle point* (our label) = one triple $(\theta,g^2,m)$ at which a circuit is built and counted; *counting angle* (our label) = the one angle at which the counts files of M3/M4/M7 were made, $\theta=\Delta t(L_x,g^2=4,B=0)$; *key* = the cost tuple (CX, $T$, depth, wires) by which the compression loop of M7 ranked circuit programs; *archive entry* = one evaluated program of that loop (`compress/archive/<task>/entries/*.json`, 48 in all); *adopted entry* = the entry whose circuit variant `m7` uses; `ctx.baseline()` = the function through which a loop program can ask for the production circuit of its case; *fallback* = a program returning that production circuit instead of its own; *uncompressed* (our label) = a circuit that equals the circuit of variant `general` gate for gate; *fresh process* = a new Python interpreter that has built nothing before; *overlay* = `scratch/planner/fenc_proto5/`; *stub* = a function that only raises `NotImplementedError`.

**Rule for every agent that works on this plan:** `graphify-out/graph.json` exists. Orient with `graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify affected "<symbol>"` before reading many files; run `graphify update .` after changing code. Put this rule into every brief.

---

## 1. What is being fixed

1. **Q10 — the T element of the key was read at one angle.** The gridsynth T count of a rotation depends on its angle, and the hopping circuits repeat the same angles on every link, so the dependence does not average out. Measured (§2): the T count of a whole step moves by 2.6–17.0 % over 21 angle points (an archive entry's aggregated T: by 1.5–22 %), while neighbouring archive entries of equal CX differed by 0.07–1.2 % in T at the one scoring angle (`spinnet-hop` at 843 CX: 16–248 T of about 21 500; `twelve-hop` at 76 CX: 4 T of 1048). The report's T statements (which variant or encoding needs fewer T) also rest on the one counting angle.
2. **N5 — the report does not say which circuits are in fact uncompressed.** Variant `compressed` replaces the plaquette only; its diagonal and hopping circuits are the general ones (plan 003 step 4.5). Variant `m7` keeps the general diagonal for `twelve` and `spinnet`. The evaluator of the loop scores a program that returns `ctx.baseline()` as valid without a trace (audit 006 N5), so for 44 of the 48 archive entries nobody has recorded whether they fall back. Measured (§2 P7, P5): in `compressed` 87–95 % of a step's CX sits in uncompressed circuits; no archived program other than the seeds ever calls `ctx.baseline()`.
3. **N9 — a unit test asserts a file mode that git cannot store.** `tests/unit/test_compress_archive.py::test_committed_seed_programs_are_read_only_and_identical` fails on every fresh clone (tester 062 note i).
4. **The report is not final:** it lacks the three items above and a list of the owner's decisions and of the audit notes with what was done about each.

Nothing here is an escalation: no acceptance test, tolerance or method of M1–M7 is wrong.

## 2. What the prototype measured (planner, 2026-11-19; commands and raw files in `scratch/planner/p005/`; cores 9–11, 13–17, one BLAS thread; the machine carried a foreign load of 30–60 during the runs, so every time is an upper bound)

| # | Measurement | Result | Raw file |
|---|---|---|---|
| P1 | $T(10^{-6})$ and CX of the whole step, 3 encodings × 3 lattices × 3 variants × 21 angle points (`proto_step_t.py`) | CX and the number of rotations are the same at all 21 points in 27 of 27 rows. $T$ moves by 2.60 % (`spinnet` 2x4 `m7`) to 17.03 % (`twelve` 2x3 `m7`), (max − min)/mean. Mean T per rotation 58.5–69.8 (mean 62.6) against the leading term $3\log_2 10^6=59.8$ | `out/step_*.json`, `step_summary.json`, `logs/step_*.log` |
| P2 | the same at the counting angle against the committed `results/counts/*.json` | step $T$ and CX equal in 27 of 27 files | `analyse_steps.py` |
| P3 | does a T comparison between variants hold at every point? | `compressed` → `m7`: fewer T at 21 of 21 points in 9 of 9 rows. `general` → `compressed`: `spinnet`, `lsh` more T at 21 of 21 points; `twelve` fewer T at 20, 19, 19 of 21 points (2x2, 2x3, 2x4) — true on the mean, not at every angle. Fewest-T encoding of the `m7` step at 2x3: `twelve` at 20 points, `lsh` at 1 | `analyse_pairs.py`, `pairs_summary.txt` |
| P4 | build-history dependence (audit 006 N2): the `m7` steps with one fresh process per point (the overlay's files, P6) against 21 points in one process (P1); the two `lsh-diag` programs with one fresh process per build against one worker for all 63 builds | 564 of 567 step points are equal. The 3 that differ are `lsh` 2x4 (by +26, +15, −17 T of about 17 500), all in the diagonal circuit of the adopted `lsh-diag` program `r02-F1-002`; the rest of the step is identical. One process per build against one worker per entry: the same 3 of 63 builds differ for `r02-F1-002`, 0 of 63 for `r01-F1-001`. One process per build against the diagonal of the fresh-process-per-point files: 0 of 63 differ. So the effect is real, it is confined to that program, and "built in a fresh process" is one well-defined number | `analyse_history.py`, `history_summary.txt`, `rr_single/`, `out_fresh/` |
| P5 | every archive entry rebuilt at its angle points under the vendored audit guard with `ctx.baseline` counted (`proto_rerank.py`; 48 entries; 441 builds per `spinnet-hop` entry, 159 per `twelve-hop` entry, 63 per `lsh-diag` entry, 10 per `lsh-transcoder` entry) | **48 of 48** entries reproduce, at $\theta=0.37$, the per-case CX, T, depth and wires stored in the archive. CX and wires are the same at every point for every case of every entry (depth too, except the `twelve-hop` seed: 975 or 976). `ctx.baseline()` is called in **every** build of the 4 seeds (673 builds, each returning the baseline circuit) and in **0 of the 11 268 builds** of the 44 other entries. Scatter of an entry's aggregated T over its points: 1.5–3.1 % (`spinnet-hop`), 6.3–22.0 % (`twelve-hop`), 3.6–4.2 % (`lsh-diag`), 0 (`lsh-transcoder`, no rotation). Ranking under key′ (§3.2): identical to the ranking at 0.37 for `twelve-hop` (18 entries), `lsh-transcoder` (7), `lsh-diag` (3); for `spinnet-hop` 9 of 20 entries change rank and the best becomes `r05-F1-005` with $\Sigma_T=445\,020$ against $445\,024$ for the adopted `r05-F4-005`. **No entry dominates an adopted entry.** With one fresh worker per build (P4) the `lsh-diag` sums are 48 791 (`r02-F1-002`, adopted) and 48 964 (`r01-F1-001`); the order is the same | `rr/*.json`, `rr_iso/*.json`, `rerank_summary.json`, `logs/rr_*.log` |
| P6 | the overlay's result files (`proto_m8.py`: 27 angle files with terms and labels, `m7` one fresh process per point; 4 rerank files) and the locked tests of `tests/acceptance/m8` against them | 27 of 27 angle files and 4 of 4 rerank files have every check true. The counting point reproduces the committed counts of M3 / M4 / M7 for the step **and every term** in 27 of 27 files (locked test G2). Labels are the same at all 21 points in every file. Tests: §6 | `results/angles/`, `results/rerank/`, `logs/angles_*.log`, `logs/final_overlay_*.log` |
| P7 | where the circuits of a step come from (labels of §3.3, from the files of P6) | `compressed`: 5 of 6 to 11 of 14 circuits of the step (`lsh`: 7 of 8 to 13 of 16, transcoder pair included) are uncompressed, carrying **87.3–95.2 % of the step's CX** — the diagonal and every hop; reason in every case "no compressed circuit for this term". `m7`: `twelve` — only the diagonal (0 CX); `spinnet` — only the diagonal (8, 20, 32 CX = 5.8, 3.9, 3.6 % of the step); `lsh` — none. Fallbacks to `ctx.baseline()`: 0 in all 18 files | `analyse_sources.py`, `sources_summary.txt` |

## 3. Decisions and method (decision numbers continue plan 004)

### 3.1 The angle points and the counting protocol (D25, D26; METHODS §9 "T at several angles")

**D25 — angle points.** For a lattice $2\times L_x$ the set $\mathcal P(L_x)$ has 21 points, in this order (`fenc.angles.points`):

| group | points | $(g^2,m)$ | why |
|---|---|---|---|
| generic (5) | $\theta\in(0.37,\,-0.91,\,1.7,\,0.123,\,-2.9)$ | `fenc.compress.tasks.diag_point(θ)`: $(2,0.375)$ for $-0.91$, $(4,0.75)$ for the others | the first three are the evaluator's angles `tasks.THETAS` (the angles at which every archived program was proved exact); all five are the angles of tester 055 item 6 and tester 056, so the old measurements are reproduced, not replaced |
| production (16) | $\theta=k\,\Delta t(L_x,g^2,2B)$, $g^2\in(4,2)$, $2B\in(0,2)$, $k=1..4$, $\Delta t=\pi/W$ of the sector (`fenc.ks.reference`) | $(g^2,\,3g^2/16)$ | the angles of the circuits $S(k\Delta t)$ that the study samples (METHODS §11): the T cost of the circuits actually used. The counting angle of M3/M4/M7 is the point `prod:g2=4:2B=0:k=1` |

All points lie on the package line $m=3g^2/16$ (audit 006 N1: the `lsh-diag` T count is lower there than at a generic coupling; the report keeps saying so). No point lies within $0.01\cdot\frac{\pi}{2}$ of a multiple of $\pi/2$ (the nearest is $\theta=1.650=4\Delta t$ of 2x2, $g^2=2$, $B=0$, at $0.051\cdot\frac{\pi}{2}$ from $\pi/2$), where rotations become Clifford gates and counts collapse (audit 006 N4). Not chosen: random angles (not reproducible by a reader), a denser grid (the question is whether one angle is representative, and 21 points answer it: §2 P1).

A loop task has no lattice of its own, so its cases get (`fenc.angles.task_points`): `spinnet-hop` case `2x<L>-hop<l>` and `lsh-diag` case `2x<L>`: $\mathcal P(L)$; `twelve-hop` (one circuit per $\eta$, used on all three lattices): the 5 generic points and the production points of 2x2, 2x3, 2x4 (53 points); `lsh-transcoder` (no rotation): the 5 generic points.

**Statistic.** For a circuit or a step $c$: $T_p(c)$ at every $p\in\mathcal P$, and
$$T_{\min}=\min_pT_p,\qquad \bar T=\frac1{|\mathcal P|}\sum_{p}T_p,\qquad T_{\max}=\max_pT_p ,$$
also $\bar T$ over the 16 production points alone. A statement "A needs fewer T than B" is made with $\bar T_A$, $\bar T_B$ **and** the number of points with $T_p(A)<T_p(B)$. CX, the number of rotations and the wire count must be the same at every point; if they are not, the script stops (stop condition, §10).

**D26 — protocol.** `general` and `compressed` are plain constructions: all points in one process. `m7`: **one fresh interpreter per point** (`PYTHONHASHSEED=0`) that builds the step and then the terms — because the T count of the adopted `lsh-diag` program was observed to depend on what the process had built before (audit 006 N2; tester 060: up to 72 T at $\theta\neq0.37$; suspected cause, not confirmed: a cached synthesis estimate with which the program chooses among equivalent angle vectors). P4 measured it: 3 of 63 builds of that program, all at 2x4, and nothing else in 567 step points. Archive entries (§3.2): one fresh guarded worker per entry, cases in task order, points in order — except the task `lsh-diag` (`rerank.ISOLATE_BUILDS`), which gets **one fresh worker per build**, so that its numbers do not depend on the order of the builds and equal those of the `m7` files (P4: 0 of 63 differ). Not done for the other tasks: one process per build would cost about 11 700 interpreter starts (roughly 30 core-hours) for programs that show no such effect; instead the locked test H3 compares every build of the adopted `spinnet-hop` and `twelve-hop` entries (one worker per entry) with the `m7` files (one process per point). The committed numbers are the numbers of this protocol, and a rebuild must reproduce them exactly (locked: G5, H3, H4).

### 3.2 The key at several angles and the re-ranking of the archive (D27, D28; METHODS §14 "Key at several angles")

**D27 — multi-angle key.** For an archive entry $e$ of a task with cases $c$ and points $p$ (the same number $n$ of points for every case of a task):
$$\Sigma_T(e)=\operatorname*{agg}_{c}\ \sum_{p}T_{c,p},\qquad \text{key}'(e)=\big(\mathrm{CX},\ \Sigma_T,\ \text{depth},\ \text{wires}\big),\qquad \bar T(e)=\Sigma_T/n ,$$
agg = the task's own aggregation (sum over the cases for `spinnet-hop`, `lsh-transcoder`, `lsh-diag`; maximum over $\eta$ for `twelve-hop`), depth and wires = maximum over cases and points, ties by entry id — the key of plan 003 with the one-angle $T$ replaced by an integer sum (same order as the mean, no rounding). Reported with it: $T$ per point (aggregated the same way), its minimum and maximum. **CX stays the first element and must not depend on the point.**

*Dominance.* Entry $B$ dominates entry $A$ iff CX, depth and wires of $B$ are $\le$ those of $A$, $T_p(B)\le T_p(A)$ at every point, and at least one of these is strict. Only a dominance is an angle-independent statement "B is cheaper"; a smaller $\Sigma_T$ without dominance means the order depends on the angle.

**D28 — what the re-ranking changes: the report, not variant `m7`.** All 48 entries are re-scored under key′ (`results/rerank/<task>.json`: both rankings, the best entry under each key, the rank of the adopted entry under key′, the entries that dominate it). The adopted entries stay as they are — `fenc.params.M7_PIN` stays empty, no `m7` result is regenerated — because:

1. the selection rule (key at $\theta=0.37$) was fixed in plan 003 before the loop ran, and the adopted entries are the ones the final testers (053, 056, 059, 060), the locked tests W1–W7, the `m7` verify files, audit 006 (A1, A5) and benchmark 006 examined; another entry has been through the evaluator only;
2. CX — the first key element, the adoption criterion ("strictly fewer CX") and every CX number of the report — does not depend on the angle (P1, P5);
3. the re-ranking moves the best entry in one task only, and by less than any angle effect (prototype P5): for `spinnet-hop`, `r05-F1-005` has $\Sigma_T=445\,020$ against $445\,024$ for the adopted `r05-F4-005` — 4 T summed over 21 points and 21 links, $9\cdot10^{-6}$ of the sum, where one entry's own scatter over the points is 1.5 %. It has fewer T at 11 points, the same at 1, more at 9 (between $-20$ and $+40$ T per point, of about 21 190), the same CX on each of the 21 links, and depth 118 against 92. In `twelve-hop`, `lsh-transcoder` and `lsh-diag` the adopted entry is the best under both keys. No entry dominates an adopted entry. Step 8.4 recomputes all of this in production; the stop condition below applies to that result, not to the prototype.

If an entry **dominates** an adopted one, that is a stop condition (§10): the owner decides whether to pin it (`M7_PIN`, then steps 7.6 and the M7 gate tests again for that task). Without a dominance there is nothing to pin: no entry is cheaper at every angle.

### 3.3 Where a circuit comes from, and the baseline record (D29, D30; METHODS §9, §14)

**D29 — the label is decided by the circuit.** For every term and every circuit of the step of variants `compressed` and `m7` (`fenc.angles.classify`):

- `uncompressed` iff the circuit equals the circuit of variant `general` (same term; for a circuit of the LSH step, the circuit of the general step with the same name) gate for gate: same data qubits, same number of wires, same gate names and wires in order, parameters equal to $10^{-12}$. Decided by comparing the two circuits — never from `meta`. With it the reason `why`: `no compressed circuit for this term` (no archive circuit and no loop task covers it), `loop program not cheaper`, `loop program called ctx.baseline()`;
- otherwise `loop`, `archive` or `loop+archive`, with `parts` = what it is made of: `loop:<task>/<entry>` (from `meta["m7_all"]`), `archive:<encoding>/<entry>` (the su2qc-encoding archive circuit, `fenc.params.ARCHIVE`). A circuit that differs from the general one and names no part is an error (`ValueError`), never a guess;
- `fallback` = the `m7_fallback` record that `fenc.terms.m7` writes when a program called `ctx.baseline()`.

The labels must be the same at every angle point (stop condition otherwise). The report shows them per term and summed per step (how many circuits and how many CX of a step are uncompressed).

**D30 — the baseline record of the 48 archive entries: an instrumented re-run, not a change of the evaluator.** New module `fenc.compress.rerank`: the program is built in a fresh worker process under the vendored audit guard (the evaluator's isolation: no file writes, spawns or sockets; wall limit `evaluate.build_timeout_s`), every `ctx.baseline` wrapped by a call counter; the parent receives circuits (QPY) and the call counts, counts the circuits itself with `fenc.counts`, and sets `same_as_baseline` by comparing the delivered circuit with its own `ctx.baseline()` gate for gate. The same run delivers the T counts of §3.2. Why not the audit's "record it in the evaluator": (i) `evaluate.py` is the audited object of M7 (audit 006; benchmark 006 reproduced all 48 keys with it) and its result and report formats are pinned by tests (`tests/unit/test_compress_evaluator.py`, `test_compress_soundness.py`); changing it reopens that for no verdict; (ii) the 48 entries could not carry the new field anyway — entries and their sha256 must not change — so a side record is needed in either case; (iii) the wrapper is the mechanism `fenc.terms.m7` already uses. The rule for a **future** loop (the evaluator itself records `baseline_calls` and `same_as_baseline` per case and angle) is in METHODS §14. Limit, stated in the report: `baseline_calls` is counted inside the worker and is an audit aid, not a security boundary (a program written to hide a call could reach the unwrapped function); `same_as_baseline` is computed by the parent and cannot be forged; the 48 programs were written before this record existed.

Integrity identity that comes free: at the point `gen:0.37` the re-run must give, case by case, the CX, $T$, depth and wires stored in the archive entry by the frozen evaluator (locked H1). It also answers audit 006 N6 on a clean tree.

### 3.4 Archive integrity without file modes (D31; audit 006 N9; METHODS §14 "Archive integrity")

Git stores one mode bit (executable): `git ls-files -s compress/programs` shows `100644` for all 48 programs, whatever `chmod` did. The assertion `not st_mode & S_IWUSR` therefore tested the working copy the test ran in, not the committed files: it fails on every correct clone, and it would pass on an edited seed whose mode was reset. **The guarantee is the sha256** recorded in the entry and in the index (checked by `archive --check`, by `fenc.terms.m7.entry` before a program is run, and by the unit test); the read-only mode is a local barrier against an accidental edit.

- The unit test (changed by the planner with this plan, name kept): asserts the sha256 of **every** archived program of the four tasks (48 files; before: the mode of 4) against entry and index, and the identity of the four seeds. Not weaker: what it dropped could not detect a changed file; what it gained detects a change in any of the 48.
- New `archive.writable(task)` and `archive.lock(task)` / `--lock`: list, and remove, the write bits of the archived programs — the barrier restored after a clone. `lock` refuses (nothing changed) unless `archive.check` is empty, so a changed file is never sealed. `--check` keeps its meaning and exit code and only adds one line with the number of writable archived programs.
- Not chosen: `--check` restoring modes (a check that modifies the tree hides the state it checks, and fails on a read-only checkout); marking the test `xfail`/skip on clones (forbidden, and it would hide a real edit).

### 3.5 The final report (D32)

The report stays `python scripts/m6_report.py --with-m7 --out results/report`, rendered from result files only, and `--with-m7 --check` must reproduce the committed render byte for byte. With the flag the renderer gains two source folders, `results/angles/` (27 files) and `results/rerank/` (4 files); without the flag it ignores them (the default render stays the M6 report). It refuses (`ReportError`) if one of the 31 files is missing, dirty, has `summary.status != "PASS"`, or if the three variants of an (encoding, lattice) do not share one list of points.

New and changed content — every number computed from the JSON files, none typed:

| Where | Content |
|---|---|
| **T9. T count at several rotation angles** (new, after T8) | the angle points in words (METHODS §9; the five generic angles named, the production angles as $k\Delta t$ with their range per lattice, computed); table `T9_angles_steps` (27 rows: CX, $T_{\min}$, $\bar T$, $T_{\max}$, $\bar T$ over the production points, $T$ at the counting angle, (max − min)/mean); table `T9_angles_pairs` (18 rows: `general`→`compressed` and `compressed`→`m7` per encoding and lattice: the two means, the number of points with fewer / more / equal T); the sentence that CX is the same at every point (computed); the range of the scatter (computed); source of the T count (Ross–Selinger, arXiv:1403.2975). CSV only: `T9_angles_terms` (every term: CX, $T_{\min}$, $\bar T$, $T_{\max}$), `T9_angles_points` (every step at every point, 567 rows) |
| **T10. Where every circuit comes from** (new) | table `T10_step_sources` (18 rows, `compressed` and `m7`: circuits, uncompressed circuits, CX, CX in uncompressed circuits and its share, fallbacks to `ctx.baseline`); per variant and encoding, in words, which terms are uncompressed and why (computed from the labels, e.g. "`compressed`, `twelve`: diag, every hop — no compressed circuit for this term"); the number of fallbacks. CSV: `T10_sources` (every term and every step circuit: source, parts, why, fallback, CX) |
| **T11. The loop archive under the multi-angle key** (new) | key′ and dominance in one paragraph (METHODS §14); per task: best entry under the key at 0.37, best under key′, the adopted entry, its rank under key′, the entries that dominate it (or "none"), and for the entries that change rank the per-point picture (lower / equal / higher T at how many points); the baseline record: per task the entries with any build that called `ctx.baseline()` and with any build that returned the baseline circuit, the seed as the positive control, the limit of the record (§3.3). CSV: `T11_rerank` (48 rows), `T11_baseline` (one row per entry and case) |
| section 3 "What it means" | the bullets that compare T (cheapest step, what the compressed plaquette buys, what `m7` buys) use $\bar T$ and the number of points; a single-angle value may stay only when labelled "at the counting angle" |
| T8 | the paragraph "Angle and build-order dependence …" points to T9 and T11 (now computed) instead of quoting tester reports only; "Fallbacks" points to T10/T11 |
| **Owner decisions and open notes** (new section, before "Provenance") | one table row per owner question **Q4–Q10** (the question, the decision or "default kept" and what the default is, where it shows in the report) and per audit-006 note **N1–N10** (the note, what was done, where). Required content of the rows: §5 step 8.5. Cites `prompts/005` and `reports/audits/006` |
| section 5 "Provenance" | the 31 new files in the provenance table |

## 4. Interface (the builder creates everything here as stubs first — step 8.0)

```python
# src/fenc/angles.py  (new)                                                                              steps 8.0, 8.2
GENERIC_THETAS = (0.37, -0.91, 1.7, 0.123, -2.9)          # tasks.THETAS + (0.123, -2.9)
COUNTING_POINT = "prod:g2=4:2B=0:k=1"
points(Lx) -> list[dict]                                   # 21 points, section 3.1; keys "id", "origin" ("generic" | "production"), "theta", "g2", "m", "twoB", "k"
    # ids: f"gen:{theta:g}", f"prod:g2={g2:g}:2B={twoB}:k={k}"; generic: twoB = k = None; theta of production points: k * fenc.ks.reference(Lx, g2, twoB)["dt"]
task_points(task_id, case_key) -> list[dict]               # section 3.1; twelve-hop ids f"prod:2x{L}:g2=...": ValueError for an unknown task
classify(tc, general_tc) -> {"source", "parts", "why", "fallback"}       # section 3.3; general_tc None: never "uncompressed"
term_rows(encoding, Lx, variant, theta, g2, m=None) -> list[row]         # terms.build_term for every term of terms.term_sequence(Lx)
step_rows(encoding, Lx, variant, theta, g2, m=None) -> list[row]         # the circuits of terms.build_step, in order
count_point(encoding, Lx, variant, theta, g2, m=None, isolated=False) -> {"encoding", "Lx", "variant", "theta", "g2", "m",
        "step": {"cx", "n_rot", "t_fixed", "T", "n_circuits"}, "circuits": step_rows, "terms": term_rows}
    # isolated=True: the same dict computed by a fresh interpreter (python -m fenc.angles ..., PYTHONHASHSEED=0) that builds the step, then the terms
# row = {"term", "kind", "index", "cx", "n_rot", "t_fixed", "T", "source", "parts", "why", "fallback"}
#   term: "diag", "hop<l>", "plaq<p>", "transcoder", "transcoder_dagger";  cx, n_rot, t_fixed: fenc.counts.logical;  T: fenc.counts.t_count(circuit, 1e-6)
#   source in ("uncompressed", "archive", "loop", "loop+archive");  parts: ["loop:<task>/<entry>", ..., "archive:<twelve|spinnet>/<entry>"] ([] if uncompressed)
#   why: None, or "variant general" | "no compressed circuit for this term" | "loop program not cheaper" | "loop program called ctx.baseline()"

# src/fenc/compress/rerank.py  (new)                                                                     steps 8.0, 8.3
class RerankError(Exception)
ISOLATE_BUILDS = ("lsh-diag",)                              # tasks built one build per fresh worker (section 3.1); the others: one worker per program
program_rows(path, task_id, points=None, jobs=1) -> list[row]      # section 3.3; ValueError: unknown task; RerankError: contract violation (the evaluator's
                                                           # static scan), build failure, timeout, gate outside the set -- with the program's message
entry_rows(task_id, entry_id, points=None, root=None, jobs=1) -> list[row]   # ValueError: no such entry, or the program's sha256 is not the entry's
    # jobs: how many build workers of an ISOLATE_BUILDS task run at a time (the rows do not depend on it); ignored for the other tasks
statistic(rows, aggregate) -> dict                         # section 3.2: "cx", "depth", "qubits", "T_sum", "n_points", "T_mean", "T_min", "T_max",
                                                           # "T_by_point" {point id: aggregated T}, "key_multi", "baseline_builds",
                                                           # "baseline_same_builds", "n_builds", "cases" [{"case", "cx", "depth", "qubits", "T_sum",
                                                           # "T_min", "T_max", "n_points", "baseline_builds", "baseline_same_builds"}];
                                                           # RerankError if the CX of a case differs between points; ValueError for a bad aggregate
rank(stats: dict) -> list[str]                             # entry ids, ascending (key_multi, id)
# row = {"case", "point" (id), "theta", "g2", "m", "cx", "n_rot", "t_fixed", "T", "depth", "qubits", "baseline_calls", "same_as_baseline"}
#   order: cases of task.cases("full") in order, points in order; points None: angles.task_points(task_id, case.key); a list: the same for every case
#   lsh-diag: the context is built at the (g2, m) of the point (ctx.g2, ctx.m, ctx.amps), as fenc.terms.m7 does

# src/fenc/compress/archive.py  (additions; nothing else changes)                                        steps 8.0, 8.1
writable(task_id, root=None) -> list[str]                  # archived programs with a write bit, paths relative to the study folder, sorted
lock(task_id, root=None) -> list[str]                      # removes the write bits; returns the paths changed; ArchiveError unless check(...) == []
python -m fenc.compress.archive --task T --lock [--root DIR]     # exit 0; 2 for an inconsistent archive.  --check: unchanged, plus one line with len(writable)

# scripts/m8_angles.py  (new)                                                                            step 8.4
python scripts/m8_angles.py --what angles --only <enc>,<L> --variant <v> [--out DIR]     # -> <out>/angles/<v>_<enc>_2x<L>.json
python scripts/m8_angles.py --what rerank --task T --entry ID [--jobs N] [--out DIR]     # -> <out>/rerank_parts/<T>/<ID>.json   (one entry = one job)
python scripts/m8_angles.py --what rerank --task T [--out DIR]                           # -> <out>/rerank/<T>.json, merged from the parts (missing parts are
                                                                                         #    computed); refuses parts that are dirty or from another commit
python scripts/m8_angles.py --dry-run --out /tmp/x                                       # tiny structural run; never writes into results/
# File formats: the docstring of tests/acceptance/m8/test_m8_results.py is the contract (keys, order).  summary.checks of an angles file:
#   cx_constant_over_points, sources_constant_over_points, step_is_sum_of_circuits, provenance;  of a rerank file: every_entry_reproduces_its_archived_cases,
#   cx_is_the_same_at_every_point, archive_consistent, parts_from_one_clean_commit, provenance.  rerank file, also: "adopted_dominated_by": [entry ids].
# Provenance as every results file (fenc.provenance), captured once per run.  results/rerank_parts/ is not committed.

# scripts/m6_report.py                                                                                   step 8.5
#   --with-m7: source folders + ("angles", "rerank"); sections and tables of section 3.5.  CSV conventions as today (ints as ints, floats by repr,
#   None as "", booleans "true"/"false"); "parts" joined with "; ".  Column names: the docstrings and `need` tuples of tests/acceptance/m8/test_m8_report.py.
```
The overlay implements `fenc.angles`, `fenc.compress.rerank`, `archive.writable`, `archive.lock` (prototype quality: no script, no report). The production code must have the same behaviour, not the same code.

## 5. M8 — steps

Loop per step: builder → tester (mode `step`) → commit (`git add five_encodings_skqd_v1/...` with explicit paths, never `git add -A`). Environment as plan 004 §5: conda env `coding` (`PATH=~/miniforge3/envs/coding/bin:$PATH`), `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` and `FENC_RESULTS` **unset**, `taskset -c 9-11,13-17` (cores 0–8 belong to another session, 18–19 to the owner, 12 may hold the owner's Jupyter kernel), `/usr/bin/time` is not installed, pytest only through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P` with absolute test paths, one call per acceptance folder. Test ids are relative to `tests/acceptance/m8/`; `[*]` = every parameter row.

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| **8.0** | builder: stubs of §4 — `fenc/angles.py` (the two constants real, functions raise `NotImplementedError`), `fenc/compress/rerank.py` (`RerankError` and `ISOLATE_BUILDS` real), `archive.writable`, `archive.lock`, the `--lock` option | `pytest --collect-only tests/acceptance`: 881 tests, 264 slow, no error; `m1`–`m7` not touched (`git diff --stat` shows only the new files and `archive.py`); every failing `m8` test fails with `NotImplementedError`, or with "missing result file" / "missing table" / a missing report section (the tests that read results), never an import or syntax error | `test_m8_archive_lock.py::test_M8_K1_every_archived_program_has_the_recorded_sha256[*]` (4), `::test_M8_K1_the_four_seed_programs_are_one_file` (both green before the step) |
| **8.1** | builder: `archive.writable`, `archive.lock`, `--lock`, the extra line of `--check` (§3.4); unit tests (lock is idempotent; a group- or other-writable file is listed; the committed archive of each task passes `check` whatever its modes). Tester: the whole unit suite in a fresh `git worktree` **without any chmod** | ids green; `tests/unit` passes in the fresh worktree (the N9 failure of tester 062 is gone); `git diff fenc-milestone-7 -- compress/archive compress/programs` empty | `test_m8_archive_lock.py::test_M8_K2_*`, `::test_M8_K3_*`, `::test_M8_K4_command_line` |
| **8.2** | builder: `fenc.angles` (§3.1, §3.3, §4); unit tests (`points` against `ks.reference`; `classify` on every branch; `count_point(isolated=True)` equals the in-process dict for a `general` point) | ids green, slow rows included | `test_m8_angles.py::test_M8_A1_*[*]` (3, 1 slow), `::test_M8_A2_task_points`, slow `::test_M8_A2_task_points_of_the_lattice_free_task`, `::test_M8_A3_*[*]` (18, 9 slow), `::test_M8_S1_*[*]` (27, 18 slow), `::test_M8_S2_*[*]` (3), `::test_M8_S3_*[*]` (3), `::test_M8_S4_classification_controls` |
| **8.3** | builder: `fenc.compress.rerank` (§3.2, §3.3, §4); unit tests (worker report incomplete → `RerankError`; timeout → `RerankError`; `statistic` on one case; `jobs=1` and `jobs=4` give the same rows for `lsh-diag`) | ids green, slow rows included; `git diff fenc-milestone-7 -- src/fenc/compress/evaluate.py src/fenc/compress/tasks.py src/fenc/terms/m7.py` empty (the evaluator and `m7` are not touched) | `test_m8_rerank.py::test_M8_R1_*[*]` (4, 2 slow), `::test_M8_R2_*`, `::test_M8_R3_*`, `::test_M8_R4_*`, slow `::test_M8_R5_*`, `::test_M8_R6_statistic_and_rank`, `::test_M8_R7_one_worker_per_entry_*`, slow `::test_M8_R7_lsh_diag_is_built_one_build_per_fresh_worker` |
| **8.4** | builder: `scripts/m8_angles.py` (§4) with `tests/unit/test_m8_angles_script.py` (dry run; refusal to write a dry run into `results/`; merge refuses a dirty part). Coordinator: commit, then on a **clean worktree of that commit**, `--out` outside the worktree: 27 `angles` jobs and 48 `rerank` entry jobs (8 at a time), 4 merges; copy `angles/` and `rerank/` into `results/` and commit them (the renderer does not read them before step 8.5, so the committed report still equals a fresh render) | every file `summary.status: PASS`, `git_dirty_study: false`, one commit; ids green, slow rows included; the tester re-derives three numbers by hand from the raw rows (one $\bar T$, one rank, one CX share). **Stop conditions of §10 are checked here** | `test_m8_results.py::test_M8_G0_*`, `::test_M8_G1_*[*]` (9, 3 slow), `::test_M8_G2_*[*]` (27), `::test_M8_G3_*[*]` (27), `::test_M8_G4_*[*]` (27), slow `::test_M8_G5_*[*]` (5), `::test_M8_H1_*[*]` (4), `::test_M8_H2_*[*]` (4), `::test_M8_H3_*[*]` (4), slow `::test_M8_H4_*[*]` (4) |
| **8.5** | builder: `scripts/m6_report.py` (§3.5) and `tests/unit/test_m6_report_script.py` (fixtures for the two folders; default render unchanged by them; refusals of §3.5). Rows of the closing section, required content (computed where marked ⊙): **Q4** cost key CX first, T alongside — default kept; from 2026-11-19 T is reported at several angles (Q10). **Q5** shot grid extended by $3\cdot10^4$ and $10^5$ — default kept (⊙ the grid). **Q6** cap of 52 proposer runs, LSH tasks kept — default kept (⊙ runs used, from `loop.json`). **Q7** report at `results/report/five_encodings_report.md` — default kept. **Q8** the 21 verify files regenerated on pattern-complete covers and the report re-rendered — default kept (step 7.0c). **Q9** proposer confinement by the coordinator's check after every run, no hook changed — default kept. **Q10** owner decision of 2026-11-19, "count at several rotation angles": T9 and T11 (⊙ points per lattice; ⊙ adopted entries best under key′ or not, dominated or not); adoption unchanged (§3.2). **N1** T9: every angle point is on the line $m=3g^2/16$ (⊙ checked); the `lsh-diag` T is about 15 % higher at generic couplings (testers 057, 060; not recomputed). **N2** resolved by Q10: T9, T11, fresh-process protocol. **N3** T11: the adopted `spinnet-hop` entry called `ctx.baseline()` in ⊙ of ⊙ builds. **N4** METHODS §14 wording; no angle point within $0.01\cdot\frac{\pi}{2}$ of a multiple of $\pi/2$ (⊙ the smallest distance); CX identical at every point (⊙). **N5** T10 and T11 (owner decision of 2026-11-19); rule for a future evaluator in METHODS §14. **N6** every archive entry reproduces its archived cases in a clean tree (⊙ of ⊙); rule for a future loop in METHODS §14. **N7** no change: the two corner inputs occur in no code word of any sector (audit 006 A3). **N8** no code change: no pin is set (⊙ from the `m7` counts files) and every task has an adopted entry (⊙); the limitation is stated. **N9** fixed: the unit test asserts the sha256 of all ⊙ archived programs; `archive --lock`. **N10** the process deviations are in `notes/STATUS.md` (ledger and log); T8 lists the families run per round. Coordinator: render into `results/report`, commit script + render in **one** commit, then `--with-m7 --check` in a clean worktree of it | `python scripts/m6_report.py --with-m7 --check` PASS in the clean worktree and in the repository; a default render (no flag) differs from the default render at `fenc-milestone-7` only in the line with the script's sha256; the CSV files of T1–T8 of the `--with-m7` render are byte-identical to those of `fenc-milestone-7`; the tester traces five new numbers to the JSON files and checks that no T comparison of section 3 rests on one angle | `test_m8_report.py::test_M8_P1_*`, `::test_M8_P2_*` (3), `::test_M8_P3_*`, `::test_M8_P4_*`, `::test_M8_P5_*` |
| gate | tester `full`: unit tests and acceptance `m1`–`m8` (slow rows included) at `fenc-acceptance-v4`, the two lock commands of §9, `--with-m7 --check`, `archive --check` ×4 → auditor (the M8 diff; in particular: can a circuit be labelled other than `uncompressed` while being the general circuit, or the reverse? does any T statement of the report still rest on one angle?) → tester `benchmark` (against `reports/benchmarks/006`) → commit, tag `fenc-milestone-8`, push (owner decision of 2026-11-19), final report to the owner | | all of `tests/acceptance/` |

## 6. Acceptance tests added and changed

**Changed (one unit test, by the planner):** `tests/unit/test_compress_archive.py::test_committed_seed_programs_are_read_only_and_identical` — §3.4. Before: mode of the 4 seed programs + identity of the 4 seeds. Now: sha256 of all 48 archived programs against entry and index + identity of the 4 seeds. Effect on green tests: none (it passes in the study tree and in a clone). No locked test of `m1`–`m7`, no `conftest.py` line and no `pytest.ini` line was edited.

**Added:** `tests/acceptance/m8/` — 195 tests, 45 slow.

| File | Tests (slow) | What they lock |
|---|---|---|
| `test_m8_archive_lock.py` | 8 (0) | K1 sha256 of every archived program against entry and index, `archive.check` empty, the four seeds one file (green today); K2 a tree with clone modes (0644) passes `check`, `writable` lists the programs, `lock` makes them read-only, is idempotent and changes no byte; K3 `lock` refuses and changes nothing when a program was edited; K4 command line and exit codes |
| `test_m8_angles.py` | 57 (29) | A1 the 21 points: the evaluator's angles first, tester 055's five, the production angles against the **package's** $\Delta t$, the counting angle, no point near a multiple of $\pi/2$; A2 the points of the loop tasks; A3 every row of `step_rows` / `term_rows` is the count of the circuit `fenc.terms` builds (recounted with the vendored lowering and pygridsynth, without `fenc.counts`), the step is the sum of its circuits, CX / rotations / labels are the same at three points; S1 `uncompressed` ⇔ gate-for-gate equal to the general circuit (compared in the test), parts agree with the circuit's own record; S2 variant `compressed` compresses the plaquette only; S3 the circuits of the LSH step; S4 controls: a fallback record, a program that was not cheaper, a label that lies (meta claims a loop program, circuit is the general one → `uncompressed`), an unattributed circuit (→ `ValueError`) |
| `test_m8_rerank.py` | 11 (4) | R1 the seed is recorded as a baseline call that returned the baseline circuit, with the production counts (positive control); R2 own circuit / baseline called but own circuit returned / fallback are told apart; R3 a contract violation, a failing build and a file write are errors, never rows; R4 `entry_rows` runs the archived bytes or nothing; R5 `lsh-diag` is built at the coupling of the point, also off the line $m=3g^2/16$; R6 `statistic` and `rank` on hand-made rows (sum and max aggregation, CX that depends on the point is refused, ties by id); R7 the process protocol, shown by a program that counts its own builds: one worker per program for `twelve-hop` (1, 2, …, 6), one fresh worker per build for `lsh-diag` (1 every time) |
| `test_m8_results.py` | 112 (12) | G0 provenance clean, one commit, status PASS; G1 the files hold the points of the plan; **G2 the counting point reproduces the committed counts of M3/M4/M7** (step and every term: CX and T; golden values from an independent generation); G3 statistics recomputed from the rows, the step is the sum of its circuits at every point, CX the same at every point; G4 labels the same at every point, sums recomputed, and for `m7` equal to the adoption record of the M7 counts files; G5 a fresh process reproduces committed rows; **H1 every archive entry reproduces, at $\theta=0.37$, the per-case CX, T, depth, wires stored by the frozen evaluator**; H2 key′, both rankings, best entries, the adopted entry's rank recomputed from the rows by the test, CX equal under both keys; H3 the seed is all-baseline, and every build of the adopted `spinnet-hop`, `lsh-diag` and `twelve-hop` entries agrees with what `fenc.terms.m7` produced by another code path and in another process history (the `m7` angle files): fallback flag against baseline record, and T (also CX where the program's circuit is the whole term); H4 a fresh worker reproduces the rows of the adopted entries (`lsh-diag`: three generic points) |
| `test_m8_report.py` | 7 (0) | P1 `--with-m7 --check` passes, the four new sections exist, the new files are in the provenance table; P2 T9 tables equal the JSON files (steps, pairs with the number of points, points, terms); P3 T10 tables equal the labels and sums of the JSON files; P4 T11 tables equal the rerank files, the section names the best entry under each key; P5 the closing section has a row for each of Q4–Q10 and N1–N10 |

Totals: **881 collected (was 686), 264 slow (was 219)**: `m1` 27, `m2` 47, `m3` 244, `m4` 68, `m5` 57, `m7` 243, `m8` 195.

Checked by the planner (logs in `scratch/planner/p005/logs/`; cores 9–11, 13–17, `-n 4`, HEAD `f949efa9`):

| Run | Result | Log |
|---|---|---|
| collection of `tests/acceptance` | 881 tests, 264 slow, no error | `final_collect_all.log`, `final_collect_slow.log` |
| `m8` on production (`FENC_SRC`, `FENC_RESULTS` unset), all | 5 passed (K1); 190 failed: 99 "missing result file", 81 `ModuleNotFoundError` (`fenc.angles`, `fenc.compress.rerank`), 2 `AttributeError` (`archive.writable`, `archive.lock`) and 1 `SystemExit` of argparse (`--lock` unknown) — these 84 become `NotImplementedError` with the stubs of step 8.0 —, 5 "missing table", 2 missing report sections (P1 after its `--check` passed, P5). No other kind of failure | `final_prod_m8_all.log` |
| `m8` on the overlay with the prototype result files (`FENC_SRC=scratch/planner/fenc_proto5`, `FENC_RESULTS=scratch/planner/p005/results`), not slow | 148 passed in 29.5 s; 2 failed as they must: G0 (the prototype files come from an uncommitted tree, `git_dirty_study` is true) and P1 (needs the real renderer of step 8.5) | `final_overlay_m8_fast.log` |
| the same, slow | 45 passed in 328 s (longest: H4 `spinnet-hop` 214 s) | `final_overlay_m8_slow.log` |
| `tests/unit/test_compress_archive.py` with the changed test, on production | 24 passed | `final_prod_unit_compress_archive.log` |
| `m1`–`m7` | not re-run: `git diff --name-only fenc-acceptance-v3 -- tests/acceptance pytest.ini` prints nothing and no file under `src/`, `compress/`, `results/` was touched; tester 062 ran them at `fenc-milestone-7` | |

So 193 of the 195 new tests pass against a throw-away implementation and prototype files, and the two that do not are the two that cannot (clean provenance, the real renderer). Not prototyped: `scripts/m8_angles.py` (the result files were written by `proto_m8.py`), the report sections (P2–P5 ran against a stand-in of the new tables written by `proto_report.py`; P1 has never passed).

`FENC_RESULTS` (environment, read by `test_m8_results.py` and `test_m8_report.py`) replaces `results/` by another folder. Like `FENC_SRC` it exists only so that the planner could run the tests against prototype files; testers and gates run with both unset.

## 7. Tolerances and their justification (T1–T23 of plans 002–004 unchanged)

| # | Check | Tolerance | Justification |
|---|---|---|---|
| T24 | angle of a production point against the package's $k\,\Delta t$ (A1), and of a stored point against a recomputed one (G1, H4) | $4\cdot10^{-8}$ | $k\le4$ times the $\Delta t$ tolerance $10^{-8}$ of T2 (plan 002). Measured: 0 at 2x2 and 2x3 (same dense routine); $\le3\cdot10^{-15}$ relative at 2x4 (seeded ARPACK against the package's, audit 003 N3). A wrong sector or coupling moves $\Delta t$ by $\ge1.5\cdot10^{-2}$ (smallest difference between two of the 12 cells: 0.1303 − 0.1147). The counting angle against the M7 counts file (G2): $10^{-8}$, same argument with $k=1$ |
| T25 | every count (CX, rotations, fixed T, $T(10^{-6})$, depth, wires, builds, baseline calls), every sum, minimum, maximum and rank; labels and parts | exact (integers, strings) | the same deterministic counter on the same circuit; P2 and P5 reproduce the committed numbers of M3–M7 exactly. A rebuilt circuit (G5, H4) must be the same circuit: the protocol of §3.1 exists for that |
| T26 | means ($\bar T$) against a recomputation, in JSON and CSV | relative $10^{-12}$ | one float division of two integers $<2^{53}$ (correctly rounded, $\le1.1\cdot10^{-16}$), stored by `repr` (round trip exact); a sum that is wrong by one T changes the mean by a relative $1/\Sigma_T\ge1/(4.4\cdot10^{6})=2.3\cdot10^{-7}$ (largest sum: the `spinnet-hop` seed, 4 373 008) |
| T27 | gate-for-gate equality of two circuits (S1, S3, S4; `classify`; `same_as_baseline`) | names, wires, data qubits exact; parameters $10^{-12}$ | = T11 (plan 003): the same builder called twice with the same floats. The smallest parameter difference between a compressed and a general circuit is a different gate list, not a small number; two different couplings differ by $\ge10^{-2}$ in an angle (R5) |

No tolerance of plans 002–004 is changed. No tolerance may be loosened later without a planner run.

## 8. Do-not-retry (additions to plans 002–004)

29. **A T comparison at one angle** — the step T moves by 2.6–17 % with the angle; state the mean over the points and the number of points.
30. **Re-pinning `m7` because another entry has a smaller T sum** — without dominance the order depends on the angle; with dominance the owner decides (§3.2).
31. **Recording the fallback by changing `evaluate.py`** for this study — the frozen evaluator's formats are pinned and audited; the 48 entries cannot carry a new field (§3.3).
32. **Deciding "uncompressed" from `meta["construction"]`, `archive_id` or `m7`** — labels can lie (control S4); compare the circuits.
33. **Asserting a file mode of a committed file** — git stores only the executable bit (§3.4).
34. **`archive --check` that changes modes** — a check must not modify what it checks.
35. **Counting several points of variant `m7` in one process, several entries in one worker, or several `lsh-diag` builds in one worker** — the circuit of the adopted `lsh-diag` program depends on what its process built before (audit 006 N2; P4: 3 of 63 builds, up to 26 T).
36. **`/usr/bin/time` in a runner script** (not installed; a whole generation run failed on it at step 7.6), **`~/.claude/bin/next-num prompts …` from the study folder** (it resolves against the repository root: call `next-num five_encodings_skqd_v1/prompts <slug>`).

## 9. Lock procedure (`fenc-acceptance-v4`; plan 002 §9 commands — `acceptance-lock` does not fit this subfolder)

To be run by the coordinator from the repository root (stages only these paths; no push at this point):
```
P=five_encodings_skqd_v1
FILES="$P/tests/acceptance/m8 $P/tests/unit/test_compress_archive.py \
       $P/prompts/005-m8-multi-angle-t-fallback-table-final-report.md $P/docs/METHODS.md \
       $P/scratch/planner/p005 $P/scratch/planner/fenc_proto5"
git add -- $FILES
git commit -m "fenc acceptance: lock fenc-acceptance-v4 - prompts/005 M8 multi-angle T, uncompressed-circuit table, archive integrity, final report" -- $FILES
git tag -a fenc-acceptance-v4 -m "prompts/005-m8-multi-angle-t-fallback-table-final-report.md"
```
Check (replaces `acceptance-check`; PASS = both commands print nothing):
```
git diff --name-only fenc-acceptance-v4 -- $P/tests/acceptance $P/pytest.ini
git ls-files --others --exclude-standard -- $P/tests/acceptance
```
From the lock on, testers and gates use `fenc-acceptance-v4` in these two commands. Then: reset the counters in STATUS, set the plan in force to "003 as amended by 004, plus 005 (M8)", start step 8.0. The changed unit test is committed with the lock; it is outside `tests/acceptance`, so the check does not cover it — its sha256 assertion falls under the hard rule (no weakening without a planner run).

## 10. Risks, stop conditions, owner items

Risks.
- **A loop program whose build is not reproducible in a fresh process, or another program with a build-history effect,** would make G5 / H3 / H4 fail. Known and handled: the adopted `lsh-diag` program (P4; one worker per build). The prototype reproduced every number it rebuilt (§2 P6). If it happens for another program: stop condition below — its T is then a range, to be reported as such, not averaged away.
- **`results/angles` and `results/rerank` are generated on one machine**; the 2x4 production angles come from seeded ARPACK and are bit-identical only at one BLAS thread (METHODS §11). T25 holds on this machine with one thread; elsewhere a last-bit change of $\Delta t$ can move a gridsynth count. G1 and H4 allow the angle tolerance T24; G5 and H4 are meant to be run where the results were generated (as the `twelve` SKQD streams, audit 004 N3).
- **The report changes outside the new sections** (three bullets of section 3, two paragraphs of T8, provenance). Tables T1–T8 must not change: the tester compares their CSV files with `fenc-milestone-7`.
- **Run time of the locked suite** grows by `m8` (§11); the `m7` programs cost about 10 s of loading per fresh process.
- **`baseline_calls` is not a security boundary** (§3.3).

Stop and ask the owner when (additions to plans 003 / 004):
- a CX count differs between two angle points (step, term, or archive case) — it would contradict the skeleton rule and every CX table of the report;
- an archive entry does not reproduce its archived cases at $\theta=0.37$ (H1), or the counting point does not reproduce a committed count (G2);
- a circuit's label differs between angle points, or a fallback appears in an `m7` circuit (M7 reported none);
- **an archive entry dominates an adopted entry** (§3.2) — the owner decides on a pin;
- a fresh rebuild differs from a committed row (G5, H4), or `results/rerank` and `results/angles` disagree on a build of an adopted entry (H3);
- any table T1–T8 of the re-rendered report differs from `fenc-milestone-7`;
- any agent believes a locked test or tolerance is wrong.

Owner items (the plan runs with the defaults; none blocks a step):
- **Q11.** Under key′ the best `spinnet-hop` entry is `r05-F1-005`, by 4 T of 445 024 and without dominance (prototype P5; §3.2). Default: report it in T11 and keep the adopted `r05-F4-005` (lower depth, the entry every independent check examined). Alternative: pin `r05-F1-005` with `M7_PIN` — its CX is the same on every link, so no CX number of the report would change, T would move by at most 40 per point — at the price of step 7.6 (22 result files), the `m7` locked tests and a tester check of that entry again.
- **Q12.** Angle points off the line $m=3g^2/16$ (audit 006 N1) are not added: the study has no off-line point. Default: keep the sentence "about 15 % more T at generic couplings (testers 057, 060)" as a quoted, not recomputed, number.

## 11. Expected cost (prototype, one core unless stated; measured under a foreign load of 30–60, so upper bounds)

| Item | Time | Memory |
|---|---|---|
| one `angles` job, variants `general` / `compressed` (21 points, step and terms, one process) | 16–78 s at 2x2 and 2x3; 38–51 s `twelve` 2x4; 220–269 s `spinnet` / `lsh` 2x4 | not measured (the jobs build and count circuits, they simulate nothing) |
| one `angles` job, variant `m7` (fresh process per point) | `twelve`: 89, 106, 213 s (2x2, 2x3, 2x4); `spinnet`: 358, 555, 767 s; `lsh`: 414, 498, 819 s — 4 to 39 s per fresh process (interpreter start, the lattice model, about 10 s to load the loop programs, step and terms), with 8 jobs and test runs sharing 8 cores | not measured |
| all 27 `angles` jobs, 8 at a time | 819 s measured (13.7 min; the longest job is the bound) | |
| one `rerank` entry job | `spinnet-hop` (441 builds): 260–390 s at a load of about 25, 765–850 s at a load of about 58; `twelve-hop` (159 builds): 19–174 s; `lsh-diag` (63 builds, one worker each): 70–83 s with 8 workers at a time (`--jobs 8`), about 10 min with one; `lsh-transcoder` (10 builds): 1–12 s | workers 0.38–0.52 GB resident (`spinnet-hop`) |
| all 48 `rerank` entry jobs, 8 at a time | 24 min measured (1459 s), most of it under the foreign load | |
| render + check | 2.2 s + 2.2 s today (benchmark 006); the new sections add 31 files to read (the largest, `rerank/spinnet-hop.json`, 2.7 MB) | 0.12 GiB today |
| `tests/acceptance/m8` on the overlay, `-n 4` | not slow (150 tests): 29.5 s; slow (45 tests): 328 s, longest H4 `spinnet-hop` 214 s, R5 52 s, H4 `lsh-diag` 47 s | not measured |

The longest jobs measured are 13.7 min (`lsh` 2x4 `m7` angles) and 14.2 min (a `spinnet-hop` entry under a load of 58); every job is one (encoding, lattice, variant) or one archive entry, so the 30-minute rule holds. If the machine is loaded again, run fewer jobs at a time rather than let one pass 30 minutes. Nothing needs the cluster or the desktop.
