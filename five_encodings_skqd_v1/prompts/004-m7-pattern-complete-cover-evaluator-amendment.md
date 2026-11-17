# Plan 004 — amendment of plan 003 before M7: pattern-complete covers for the verification and for the M7 evaluator

**Date:** 2026-11-17  **Git commit at writing:** `5cc3b73b` (su2qc-skqd, master; M1–M6 closed, tag `fenc-milestone-6` at `7aded1b4`)  **Author:** planner
**Plan it amends:** `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (locked `fenc-acceptance-v2`, commit `83402a04`). Plan 003 stays in force for everything this file does not name; for M7 this file **adds steps 7.0a–7.0d before step 7.1** and changes the rows 7.1, 7.2, 7.4, 7.5, 7.6 and the gate of plan 003 §5 as written in §5 below. Budgets, priorities, stop rules of the loop and the owner defaults of plan 003 are unchanged (§9).
**Trigger:** audit `reports/audits/003-m3-m4-gate.md`, note **N1** with its evidence A2–A4 ("planner decision before M7's evaluator relies on it"); `notes/STATUS.md` next action "planner on audit 003 N1 before M7 step 7.1". Folded in: the note of `reports/tests/021-m4-step-4-0-stubs.md` (`tasks.get` must raise `ValueError`), the proposer's write folder, the `--with-m7` path of the report (audit `reports/audits/005-m6-report-gate.md` N6: the report now prints the renderer's sha256).
**Read with it:** `reports/research/003-pattern-complete-covers.md` (R003: every number below), `reports/research/002-skqd-protocol-and-hopping-compression.md` (R002 §c.3, the evaluator design amended here), `docs/METHODS.md` §8 "Columns" and §14 "Validity" (rewritten with this plan), `tests/acceptance/m3/test_pattern_cover.py`, `tests/acceptance/m7/test_verify_patterns.py`, `test_evaluator_patterns.py`, `test_m7_variant_patterns.py` (the locked definition of correct added here).

All paths are relative to `five_encodings_skqd_v1/` unless they start with `../` or `~`. Words used (also in METHODS): *label* = the package's name of a physical basis state; *sector* = fixed $2B$, here always $2B\in\{0,2\}$; *unit codec* = one bit string (code word) per label (`spinnet`, `lsh`); *term circuit* `tc` = circuit for $e^{-i\theta H_\gamma}$ of one term $\gamma$ (diagonal part, hop over one link, plaquette), acting on the data qubits `tc.qubits` = $Q$ and on ancillas; *data pattern* (our label) = the bits a bit string shows on $Q$; *label cover* = the study's "local cover", one basis state per distinct local label of the term; *pattern-complete cover* (our label) = a set of basis states that shows every data pattern occurring in the sectors; *column* = one basis state used as input of a check; *negative control* = a deliberately wrong circuit that a sound check must reject; *evaluator* = the deterministic program of the M7 loop that decides whether a proposed circuit is valid; *proposer* = the agent that writes candidate circuit programs; *stub* = a function that only raises `NotImplementedError`; *overlay* = the planner's throw-away implementation `scratch/planner/fenc_proto4/`.

**Rule for every agent that works on this plan:** `graphify-out/graph.json` exists at the repository root. Orient with `graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify affected "<symbol>"` before reading many files; run `graphify update .` after changing code. Put this rule into every brief.

---

## 1. Diagnosis (what audit 003 N1 found, confirmed and measured)

`src/fenc/verify.py` checks a term circuit on the label cover and says "a term acts on its local label only, so exactness on the cover is exactness on the whole sector" (docstring l.6–8; METHODS §8 l.74; METHODS §14 l.116 repeats it for the evaluator). That is true of the **operator**. The **circuit** reads every qubit of $Q$, and for a hop that jumps over a site (every $x$-link: sites $x$ and $x+2$) some of them are not fixed by the label:

- `spinnet`: the individual link bits of the site in between (only their parity enters $H_\gamma$);
- `lsh`: every matter and gluonic wire of the transcoded sites $x..y$;
- `twelve`: the two mode qubits of the site in between (occupations 0 and 2 have the same parity but show 00 and 11).

Measured on the committed code (R003 §2): the label cover misses data patterns for **18 of the 42 hopping terms of the unit codecs and 12 of the 21 of `twelve`** — worst case `lsh` 2×4 `hop6`, 78 of 255 patterns shown. Plaquettes and $y$-link hops are complete. Today's circuits are nevertheless exact on every pattern (largest hop error $1.7\cdot10^{-14}$ unit codecs, $2.4\cdot10^{-13}$ `twelve`, both parameter points). A circuit that is wrong on one missed pattern passes the label cover with error $\le1.7\cdot10^{-13}$ and is wrong by 0.7–2.0 on the sector (R003 §3, §5). The M7 loop will produce exactly such candidates (circuits not built from the local label), so the gap must be closed by construction before step 7.1.

Nothing is wrong with a locked test or tolerance: the tests of `fenc-acceptance-v2` test what they say (label covers; 2×4 rows capped at 400 columns, plan 002 T8). They are kept; stronger tests are added next to them.

## 2. Decisions (continuing the numbering of R002)

- **D19 — pattern-complete cover.** New production function `fenc.verify.pattern_cover` (§3.1, §4). It contains the label cover, so no column verified so far is dropped. Every production verification (scripts, evaluator) uses it from step 7.0c on; `local_cover` stays as its first part and for the locked tests that name it.
- **D20 — `twelve`.** Not "label key + argument about the CZ layers" (the audit's suggestion) but a label key with the **occupations $n_z$ of the sites between** in place of their parity. It needs no assumption about the circuit, costs at most 1.5 times the columns (2×4: 1716 → 2368 over the ten hops) and makes every basis state's error column *equal* to that of a cover state (§3.1). The structural argument is kept only as the reason why the M7 `twelve-hop` candidate cannot reach those qubits (§3.3).
- **D21 — results.** All 21 files `results/verify/*.json` are regenerated with the pattern-complete cover (step 7.0c); `results/counts/*` is not touched. The M6 report is re-rendered in the same commit (step 7.0d). Expected changes are listed in §3.4; no number of any table is expected to change. (Owner question Q8; the plan runs with this default.)
- **D22 — evaluator.** Mode `trial` and mode `full`: the local problem must be pattern complete (it is, if built as plan 003 says; now locked). Mode `full`: the lattice run uses `verify.pattern_cover` and is recorded in the result (§3.3).
- **D23 — locked tests.** Added, none edited: `m3/test_pattern_cover.py` (green today), three files in `m7/` (red until built). One locked docstring corrected and helpers added in `conftest.py` (§6). New tag `fenc-acceptance-v3` (§10).
- **D24 — wording.** `verify.py` docstring, METHODS §8 and §14 say: *exact on every data-qubit pattern of the term circuit that occurs in the sector* (§3.5).

## 3. Method

### 3.1 The pattern-complete cover (METHODS §8; R003 §3)

Columns are basis states of the sectors `twoBs` (default $2B=0,2$). For a term with circuit `tc`, $Q$ = `tc.qubits`:

| codec, kind | `pattern_cover` |
|---|---|
| any, `diag` | every basis state of the sectors (ascending) |
| unit, `hop` / `plaq` | `local_cover(Lx, kind, index, twoBs)` ∪ { first basis state showing $p$ : $p$ a data pattern shown by a code word of the sectors and by none of the states taken so far }, scanning the sectors in the order of `twoBs`, ascending index inside a sector |
| `twelve`, `hop` $x\to y$ | first basis state (same scan order) of every key $(2B;\ \lambda_x;\ \lambda_y;\ n_z\ \text{for}\ x<z<y)$, $\lambda_s$ = (flux of every link end, $n$, $\iota$) of vertex $s$ — the key of `local_cover` with $n_z$ in place of $\sum_zn_z \bmod 2$ |
| `twelve`, `plaq` | `local_cover(Lx, kind, index, twoBs)` |

Returned ascending, without duplicates. Size: unit codecs — label cover + number of missed patterns; `twelve` hop — number of keys. Both rows contain the label cover (for `twelve`: the first state of a parity key is the first state of one of its occupation keys).

Why it suffices. Error measure of METHODS §8, column distance for one phase $\varphi$:
$$d_\varphi(b)=\Big\|U_{\rm circ}|{\rm enc}(b)\rangle-e^{i\varphi}\sum_{b'}[e^{-i\theta H_\gamma}]_{b'b}|{\rm enc}(b')\rangle\Big\|_2+\text{removed norm},\qquad \varepsilon=\min_\varphi\max_b d_\varphi(b)\ \text{(fitted }\varphi=\arg\textstyle\sum_b\langle{\rm ref}_b|{\rm out}_b\rangle).$$

*Unit codecs.* Code word of $b$ = (pattern $p(b)$ on $Q$, other bits $e(b)$). Locality on $Q$:

- (L1) $[H_\gamma]_{b'b}\neq0\Rightarrow e(b')=e(b)$ and $b'$ in the sectors;
- (L2) $[H_\gamma]_{b'b}=h_{p(b')p(b)}$, one matrix $h$ on the patterns;
- (L3) $h_{p'p(b)}\neq0\Rightarrow(p',e(b))$ is a code word of the sectors.

Then $e^{-i\theta H_\gamma}|{\rm enc}(b)\rangle=(e^{-i\theta h}|p(b)\rangle)\otimes|e(b)\rangle$, the circuit acts on $Q$ and ancillas only, so $d_\varphi(b)$ is a function of $p(b)$: $\max_{\rm cover}d_\varphi=\max_{\rm sectors}d_\varphi$ for every $\varphi$. L1–L3 are tested, not assumed (`m3/test_pattern_cover.py::test_M3_P1_*`).

*`twelve`, hop.* $|{\rm enc}(b)\rangle=|j\rangle\otimes\bigotimes_v|T_v\rangle$; the qubit-level hopping operator acts on $Q$ (modes of $x$, $y$, $z$; the three link qubits; METHODS §4). With $|T_v\rangle=\sum_\sigma|\phi^v_\sigma\rangle_Q|\sigma\rangle$:
$$d_\varphi(b)^2=\sum_{\sigma_x,\sigma_y}\sum_wP_z(w)\,\Big\|D\,\phi^x_{\sigma_x}\otimes\phi^y_{\sigma_y}\otimes|j_\ell\rangle\otimes|w\rangle\Big\|^2,\quad D=U_{\rm circ}-e^{i\varphi}e^{-i\theta K_Q},$$
$P_z(w)=\delta_{w,00}$ ($n_z=0$), $\delta_{w,11}$ ($n_z=2$), $\tfrac12$ on 01 and on 10 ($n_z=1$) — measured 0.5 to $3\cdot10^{-16}$ for every vertex label of the three lattices. So $d_\varphi(b)$ depends on $b$ only through the key of the table. Measured on wrong circuits: spread of $d_\varphi$ inside a group 0 (unit codecs), $\le1.2\cdot10^{-13}$ (`twelve`); the pattern cover's maximum equals the sector's maximum (R003 §3).

Cost (R003 §2, one core): building a cover $\le0.1$ s (unit codecs; `twelve` is label-only); `term_error` on it 0.01–0.09 s per hop at 2×2 / 2×3 and 0.3–6.7 s at 2×4 (label cover, `wall_s` of the committed verify files: 0.2–5.1 s); all hop terms of the three encodings and lattices at both points 138 s. This agrees with the audit's "0.1–4.8 s per term".

Source for "exhaustive, not sampled": Burgholzer, Wille, DAC 2020, Sec. IV-A (a defect with $c$ controls changes $2^{n-c}$ columns of the unitary; a fully controlled one changes one or two) — read in full, R003 §7.

### 3.2 Negative control (R003 §5)

`conftest.corrupt_on_pattern(tc, p)` = the circuit `tc` preceded by a sign flip of exactly one data pattern $p$ (X gates, a Toffoli ladder into $k-2$ fresh ancillas, one CZ, uncomputation; $k=|Q|$). It equals `tc` on every input that does not show $p$. Locked requirements: $p$ missed by the label cover ⇒ error $\le10^{-10}$ on the label cover **and** $\ge10^{-3}$ on the pattern cover; $p$ shown by the label cover ⇒ $\ge10^{-3}$ on the label cover. Measured over all 681 missed patterns of 2×2 and 2×3: label cover $\le1.7\cdot10^{-13}$; pattern cover 2.0 (unit codecs), 0.707–2.0 (`twelve`).

### 3.3 The M7 evaluator (replaces the last two sentences of plan 003 §3.3 first bullet and the "mode `full`" clause of its second bullet)

Validity of a program = for every case and angle of the mode, error $\le10^{-10}$ on the case's local basis states (plan 003 §3.3, unchanged), **where the local basis states are pattern complete**:

| task | local basis states (`case.local()` / `case.target()`) | why complete |
|---|---|---|
| `spinnet-hop` | `skqd.circuits_ir.localize(model, terms.hop[l], support, codec=DedupCodec)`: every pattern of `support` shown by a code word of the **whole** basis | superset of the patterns of the sectors; `localize` asserts L1, L2 |
| `twelve-hop` | the 80 valid local codes | every pattern a physical bit string shows on the 7 local qubits (locked E10); the mode qubits of the sites between are not wires of the program — the evaluator adds $C=\prod_q{\rm CZ}(q,x_0){\rm CZ}(q,x_1)$ before and after, and $C=(Z_{x_0}Z_{x_1})^{N_{\rm between}}$ |
| `lsh-transcoder` | every site-valid code of the case | by definition |
| `lsh-diag` | every LSH code word of the sectors $2B=0,2$ of the case's lattice | the cover of a diagonal term is the whole sector |

So a program that is wrong on a pattern which the label cover of the lattice term misses is `inexact` **in mode `trial` already** (locked E11).

Mode `full`, in addition, at the first angle of the task: every *embedded lattice term* of the task is run through `fenc.verify.term_error` on **`fenc.verify.pattern_cover(codec, tc, Lx, kind, index, (0, 2))`** — never on `local_cover` — and recorded under the result key `lattice`. Embedded lattice terms (`fenc.compress.evaluate.embedded_terms`):

- `twelve-hop`: for each case ($\eta$), the hop term of every link of 2×2 and 2×3 with that $\eta$ ($x$-links: $\eta=i$): $C\cdot{\rm core}\cdot C$ on (7 local qubits, mode qubits of the sites between, ancillas);
- `spinnet-hop`: the program's circuit of the case on `support`, as the hop term of that link (21 terms);
- `lsh-transcoder`: (i) the lattice transcoder assembled from the program's site maps on **every** code word of both sectors at 2×2, 2×3, 2×4 (spin-network code word on the first $N_\ell+N_s$ target wires, 0 elsewhere, one global phase); (ii) every LSH hopping and plaquette term of variant `compressed` rebuilt with that transcoder, at $\theta$ = first angle, $g^2=4$, on `pattern_cover`;
- `lsh-diag`: the program's circuit of each lattice as the diagonal term on every code word of both sectors (the three parameter triples of plan 003).

The program is valid in mode `full` iff the local errors and all lattice errors are $\le10^{-10}$. The LSH rows (i), (ii) were not prototyped (as in plan 003).

For `twelve` a physical state shows the local wires in superpositions of up to 80 valid codes; basis-state errors $\le\varepsilon$ bound the lattice error by $\sqrt{80}\,\varepsilon$ only. The lattice run measures it directly; a program with local error $\le10^{-10}$ and lattice error $>10^{-10}$ is `inexact` (message names the lattice term).

Evaluator verdicts stay *necessary, not sufficient*: adoption requires the locked tests of `m7/test_m7_variant.py` **and** `m7/test_m7_variant_patterns.py`.

### 3.4 Regenerating `results/verify` and re-rendering the M6 report (D21)

What is regenerated: the 21 files `results/verify/{general,compressed}_<enc>_2x<L>.json`, `twelve_r05_F2_005_2x<L>.json`, by the existing scripts with `--what verify` (and `--what f2005`), on a clean worktree with `--out` outside the worktree (the lesson of audit 003 N2). `results/counts/*`, `results/skqd/*`, `results/decoder/*`, `results/models/*` are not touched.

Expected, to be confirmed by the tester (R003 §2 and the committed files):

1. every file `status: PASS`, `git_dirty_study: false`, one git commit for all 21;
2. the same rows as before (same `g2`, `term`, `hop_construction`; same step rows);
3. every term row (general, compressed and `r05` files) has the new field `n_label_cover` = the old `n_columns`, and `n_columns` $\ge$ `n_label_cover`; `provenance.parameters.cover` starts with `pattern-complete`; `n_columns` > `n_label_cover` in exactly the rows of the 30 hop terms of R003 §2 (unit codecs: 18 terms × 2 points = 36 rows; `twelve`: 12 terms × 2 constructions × 2 points = 48 rows), with `n_label_cover` and `n_columns` equal to `label_cover` and `pattern_cover` of `scratch/planner/p004/proto_patterns_2x2_2x3.json`, `proto_patterns_2x4.json` for that (encoding, lattice, term); added columns in total 4256 (unit codecs) + 3712 (`twelve`) = 7968;
4. every error $\le10^{-10}$; expected sizes: hop terms $\le1.7\cdot10^{-14}$ (unit codecs), $\le2.4\cdot10^{-13}$ (`twelve`, structured construction; the block construction is at $\le8.1\cdot10^{-14}$ in the committed files and was not re-run on the pattern cover by the planner); `summary.max_error` of each of the 18 general and compressed files is a **step** error today (largest $1.67\cdot10^{-12}$, general `twelve` 2×3) and steps are not touched, so it is expected unchanged; the three `r05` files have plaquette rows only (covers unchanged);
5. plaquette and compressed-file rows: `n_columns` = `n_label_cover`, errors unchanged.

The report (`results/report/`) is re-rendered by step 7.0d and committed together with the 21 files. Expected changes, and nothing else: (a) the renderer's sha256 in the first paragraph; (b) the 21 `verify/` rows of the provenance table and `tables/provenance.csv` (sha256, commit); (c) three sentences (§3.5). Every other table (`T1`–`T7` CSV files), every figure and "the largest verification error … $1.67\cdot10^{-12}$ (general twelve 2x3)" are expected byte-identical. A changed number in a table is a stop condition (§11).

### 3.5 Corrected wording (D24)

- `src/fenc/verify.py`, module docstring, the sentences from "The columns of a term are a LOCAL COVER" to "exactness on the whole sector" become (builder, step 7.0b; wording may be re-flowed, the content may not change):
  > The columns of a term are a PATTERN-COMPLETE COVER (`pattern_cover`; docs/METHODS.md section 8): the label cover (`local_cover`: one basis state per distinct local label — flux, n, iota of the touched vertices and, for a hopping term, the occupation parity of the sites strictly between its ends — in each requested sector) plus, for unit codecs, one basis state for every bit pattern of `tc.qubits` that occurs in those sectors and that the label cover does not show, and for `twelve` hopping terms one basis state for every occupation of the sites between the ends.  The operator depends on the local label only, but the circuit reads all of `tc.qubits`: a label cover proves exactness on the patterns it shows, not on the sector (audit 003 N1).  Exactness on the pattern-complete cover is exactness on every data-qubit pattern of the term circuit that occurs in the sector.
- `docs/METHODS.md` §8 "Columns" (was l.74) and §14 "Validity" (was l.116): rewritten with this plan (done; the builder does not edit METHODS).
- `scripts/m6_report.py` (builder, step 7.0d), three places: the bullet "What the verification proves" (l.1659–1662), the clause "(up to the local-cover caveat of section 4)" (l.1092), the T6 caption "full local cover of every plaquette" (l.1413). Required content: the verification columns are pattern-complete covers (pointer to METHODS §8 and to the locked tests, no number from them); computed from the verify files: the number of term rows with `n_columns` > `n_label_cover` and the total of added columns, per encoding; for every plaquette row `n_columns` = `n_label_cover` (the renderer checks it and stops otherwise); the statement proved is "exact on every data-qubit pattern of the term circuit that occurs in the sectors $2B=0,2$" for terms, and "exact on the reference states" for steps. The renderer stops (`ReportError`) if a term row of a verify file has no `n_label_cover` or the file's `provenance.parameters.cover` does not start with `pattern-complete` — a mixed set of old and new files must not render.

## 4. Interface (the builder creates the new names as stubs first — step 7.0a)

```python
# src/fenc/verify.py                                                                                   steps 7.0a, 7.0b
verify.pattern_cover(codec, tc, Lx, kind, index, twoBs=(0, 2), limit=None) -> list[int]
    # section 3.1; tc: anything with .qubits (not used for twelve and for kind "diag"); ascending python ints, no duplicates;
    # limit: the first `limit` of them (dry runs only); ValueError for kind not in ("diag", "hop", "plaq")
verify.data_patterns(codec, qubits, indices) -> set[int]
    # bit patterns shown on `qubits` by the encoded basis states `indices` (bit i = qubit qubits[i]; twelve: of every bit
    # string of every state)
verify.local_cover(...)         # unchanged
verify.term_error(...)          # unchanged

# src/fenc/compress/tasks.py                                                                            steps 7.0a, 7.1, 7.2
tasks.get(task_id) -> task      # ValueError (message names tasks.TASKS) for any id not in TASKS -- from step 7.0a on, while the
                                # known ids still raise NotImplementedError until their step
    # case.local() of spinnet-hop / twelve-hop: section 3.3 (pattern complete); ctx.case is not specified -- programs and
    # tests use ctx.Lx, ctx.link (spinnet-hop) and ctx.eta (twelve-hop); spinnet-hop: ctx.support == the production term's
    # tc.qubits, in the same (ascending) order -- the lattice term of a program is its circuit on exactly those qubits

# src/fenc/compress/evaluate.py                                                                         steps 7.0a, 7.1, 7.2
evaluate.evaluate_program(path, task_id, mode="trial") -> dict
    # as plan 003 section 4.3, and:
    #   ValueError for an unknown task id (tasks.get) and for mode not in ("trial", "full") -- not a result dict;
    #   "cases" lists EVERY case of the mode also when the program is inexact (no early exit on "inexact");
    #   new key "lattice": [] in mode "trial"; in mode "full" one dict per embedded lattice term
    #       {"case", "encoding", "Lx", "term" ("hop3", "plaq1", "diag", "transcoder"), "theta", "cover": "pattern",
    #        "n_columns", "n_label_cover", "error"}
    #     (lsh-transcoder row (i): term "transcoder", n_columns = n_label_cover = number of code words of both sectors);
    #   "error" = max over the local errors and the lattice errors; an archive entry is this dict of the full-mode run
evaluate.embedded_terms(path, task_id, mode="full", theta=None) -> list[dict]
    # the lattice term circuits built from the program for the cases of `mode` (twelve-hop "trial": the x-links of 2x2, 2x3):
    # {"case", "encoding", "Lx", "kind", "index", "theta", "g2", "m", "tc"}; theta None = task.thetas[0]; tc.qubits = the data
    # qubits of the production term (same set); what mode "full" runs, and what the tester re-checks with the locked helpers
python -m fenc.compress.run_candidate ...        # exit 0 iff valid; exit 2 with the message for an unknown task id / mode
python -m fenc.compress.archive --task <id> --close --reason a|b|c --runs N     # step 7.5: writes compress/archive/<id>/loop.json
                                                                                 # {stop_reason, proposer_runs, rounds, families}

# scripts                                                                                               steps 7.0c, 7.0d, 7.6
scripts/m3_counts.py, m4_counts.py     # every verify.local_cover(...) call -> verify.pattern_cover(codec, tc, ...); term rows gain
                                       # "n_label_cover" (len of verify.local_cover(Lx, kind, index, (0, 2))); provenance parameters
                                       # "cover": "pattern-complete cover (METHODS section 8), sectors 2B = 0 and 2" (dry run: as today);
                                       # --dry-run: limit=4 as today
scripts/m7_counts.py                   # step 7.6, as plan 003, verify rows on verify.pattern_cover (diag: whole sectors); also
                                       # results/compress/<task>.json: digest of compress/archive/<task>/ (entries: id, round,
                                       # family, parent, valid, reason, error, key, metrics, program path and sha256, summary,
                                       # discoveries; loop.json) with provenance
scripts/m6_report.py                   # step 7.0d: wording of section 3.5.   step 7.6: flag --with-m7, valid with and without
                                       # --check (section 5, step 7.6)
```
`conftest.py` helpers added for the locked tests (planner only): `data_patterns`, `sector_indices`, `between_occupation_key`, `pattern_cover(codec, qubits, Lx, kind, index, twoBs)`, `term_locality`, `corrupt_on_pattern`, `term_error_chunked`. The production functions must have the same *properties* as the helpers, not the same code (and need not return the same states).

## 5. M7 — steps (this table replaces the step table of plan 003 §5 "M7"; its priority/budget table and "Rules of the loop" stay)

Loop per step: builder → tester (mode `step`) → commit (`git add five_encodings_skqd_v1/...`, never `git add -A`). Environment: conda env `coding` (`PATH=~/miniforge3/envs/coding/bin:$PATH`), `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, cores as assigned to the session (`taskset -c …`), pytest only through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -c $P/pytest.ini --rootdir $P` with absolute test paths, **one call per acceptance folder**. Test ids are relative to `tests/acceptance/`; `[*]` = every parameter row.

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| **7.0a** | builder: stubs `verify.pattern_cover`, `verify.data_patterns` (raise `NotImplementedError`); `tasks.get` and `evaluate_program` raise `ValueError` for an unknown task id before anything else (known ids: `NotImplementedError` as today); `evaluate.embedded_terms` stub; unit tests that pin the old stub behaviour (`NotImplementedError` for every id) are updated — the locked E0 / E0b define the behaviour | `pytest --collect-only tests/acceptance` clean: 686 tests, 219 slow; `m1`–`m5` green as before (§6); every failing test of `m7` fails with `NotImplementedError` only (today 18 of them fail with `AttributeError: module 'fenc.verify' has no attribute 'pattern_cover'`) | `m7/test_evaluator_patterns.py::test_M7_E0b_unknown_task_id_is_a_value_error` |
| **7.0b** | builder: `verify.pattern_cover`, `verify.data_patterns` (§3.1, §4); docstring of `verify.py` (§3.5); unit tests `tests/unit/test_verify_pattern_cover.py` (cover sizes at 2×2 and 2×3 against golden values with provenance — `label_cover` / `pattern_cover` of `scratch/planner/p004/proto_patterns_2x2_2x3.json`, e.g. `lsh` 2×2 `hop0` 50 → 52, `spinnet` 2×3 `hop2` 152 → 223, `twelve` 2×3 `hop5` 152 → 217; `limit`; `twoBs`; a circuit with a sign flip on a missed pattern is caught) | ids green, slow rows included; `verify.local_cover` unchanged (`git diff` shows no change to the function) | `m7/test_verify_patterns.py::test_M7_V1_production_pattern_cover_is_pattern_complete[*]` (9 rows, 3 slow), `::test_M7_V2_arguments`, `::test_M7_V3_production_verification_sees_a_sign_error_on_an_unreached_pattern[*]` (8 rows, 3 slow) |
| **7.0c** | builder: `scripts/m3_counts.py`, `scripts/m4_counts.py` use `verify.pattern_cover` (§4); their unit tests updated. Coordinator: commit the script change, then regenerate the 21 verify files on a clean worktree of that commit (`m3_counts.py --what verify`, `m4_counts.py --what verify`, `m4_counts.py --what f2005`; one job per (encoding, lattice); `--out` outside the worktree) and copy them into `results/verify/` — **not committed before step 7.0d** (the committed report must always equal a fresh render of the committed results) | §3.4 items 1–5, checked by the tester against the committed files (`git show HEAD:…`) and the prototype JSON; a term row whose error grew by more than a factor 10 is reported (not a failure if $\le10^{-10}$) | (results only) |
| **7.0d** | builder: `scripts/m6_report.py` wording and the two renderer checks (§3.5); `tests/unit/test_m6_report_script.py` updated. Coordinator: render into `results/report` in the working tree (the render depends on the script's bytes and the result files only), commit script + `results/verify` + `results/report` in **one** commit, then run `--check` in a clean worktree of that commit | `python scripts/m6_report.py --check` PASS in the clean worktree and in the repository; diff of the report against `fenc-milestone-6` = §3.4 (a)–(c) only; all `T*.csv` and figures byte-identical (tester: `git diff --stat fenc-milestone-6 -- results/report`); the tester traces the two new numbers of the bullet to the verify files | (results only) |
| 7.1 | builder: `fenc.compress.tasks` and `evaluate` for `twelve-hop`, `spinnet-hop` as plan 003 step 7.1, with §3.3 and §4 of this plan (`lattice` record on `verify.pattern_cover`; `embedded_terms`; every case listed when inexact); `run_candidate` CLI | ids green | plan 003: `m7/test_evaluator.py::test_M7_E0_tasks`, `::test_M7_E1_*[*]`, `::test_M7_E2_*`, `::test_M7_E3_*`, `::test_M7_E4_*`, `::test_M7_E5_*`, `::test_M7_E6_*`, `::test_M7_E7_*`, `::test_M7_E8_*`, slow `::test_M7_E9_full_mode_on_the_seed[*]`; **new:** `m7/test_evaluator_patterns.py::test_M7_E10_spinnet_local_problems_are_pattern_complete`, slow `::test_M7_E10_spinnet_local_problems_are_pattern_complete_2x4`, `::test_M7_E10_twelve_local_problem_contains_every_local_string`, `::test_M7_E11_wrong_on_a_pattern_the_label_cover_misses_is_inexact_in_trial_mode`, `::test_M7_E13_embedded_terms_pass_the_locked_lattice_check_on_the_pattern_cover[*]` (2), slow `::test_M7_E12_full_mode_runs_the_lattice_terms_on_the_pattern_cover[*]` (2) |
| 7.2 | as plan 003 step 7.2; the LSH tasks with the full-mode lattice runs of §3.3. Unit tests in addition to those of plan 003: a transcoder site map with a sign flip on one site-valid code is invalid; an `lsh-diag` circuit with a sign flip on one code word of a sector at 2×3 is invalid in mode `trial`; `lattice` rows of the two LSH seeds present with error $\le10^{-10}$. `fenc.compress.brief` renders, in every brief, the section "This study's contract" (§8.2) | as plan 003 (seed keys 544; 5596; 8 + 21; 72 + 168 + 264; seeds valid in mode `full`; specs rendered twice identical) | (unit tests) |
| 7.3 | as plan 003 step 7.3 (ideation, one proposer run per task) | as plan 003; after each proposer run the coordinator's folder check of §8.1 | |
| 7.4 | as plan 003 step 7.4, with this change of the tester's independent check of every **new task best**: `evaluate.embedded_terms(program, task)` → for every returned term `conftest.term_error` (2×4: `conftest.term_error_chunked`, one phase) on **`conftest.pattern_cover`**, uncapped: 2×2 and 2×3 (and 2×4 for `spinnet-hop` and the LSH tasks); key recomputed with `fenc.counts`. After each proposer run: §8.1 | as plan 003; the tester report names the number of columns per term | |
| 7.5 | as plan 003 step 7.5; when a task stops the coordinator runs `python -m fenc.compress.archive --task T --close --reason … --runs N` | STATUS and `compress/archive/<task>/loop.json` record the stop reason | |
| 7.6 | as plan 003 step 7.6, and: `scripts/m7_counts.py` verifies on `verify.pattern_cover` and writes `results/compress/<task>.json`; `scripts/m6_report.py --with-m7` (below) | ids green, slow rows included; every verify error $\le10^{-10}$; `python scripts/m6_report.py --with-m7 --check` PASS | plan 003: `m7/test_m7_variant.py::test_M7_W1_*[*]`, `::test_M7_W2_*[*]`, `::test_M7_W3_*[*]`, `::test_M7_W4_*[*]`; **new:** `m7/test_m7_variant_patterns.py::test_M7_W5_m7_term_exact_on_every_pattern[*]` (81 rows, 39 slow), `::test_M7_W6_m7_hops_on_every_pattern_at_a_second_angle_and_coupling[*]` (6), slow `::test_M7_W7_m7_diagonal_term_on_every_basis_state_at_2x4[*]` (3) |
| gate | tester `full` on `m1`–`m7` at `fenc-acceptance-v3` → auditor (as plan 003, plus: can a program that is wrong on a data pattern of the sectors be scored valid in either mode?; are all archive entries' `lattice` records on the pattern cover?) → benchmark → tag `fenc-milestone-7` → report to the owner | | all of `tests/acceptance/` |

`m3/test_pattern_cover.py` (119 tests, 50 slow) is green on the committed code and belongs to every gate from `fenc-acceptance-v3` on.

**Step 7.6, `--with-m7` against the renderer as it is now** (`scripts/m6_report.py` at `32a9e16e`; plan 003's sentence still fits, with these five points, because the script's interface changed after plan 003 was written):

1. Flag `--with-m7`, accepted with and without `--check`; the check re-renders in the same mode. The committed `results/report/` after step 7.6 is the `--with-m7` render; the gate command is `python scripts/m6_report.py --with-m7 --check`.
2. Without the flag the renderer **ignores** `results/counts/m7_*.json`, `results/verify/m7_*.json` and `results/compress/` (today it loads every JSON of the source folders, so the M7 files would silently change the file count, the provenance table and the "Exactness" sentence of a default render).
3. With the flag: `VARIANTS` gains `m7` (tables T3, T4, T6 and the stacked-CX figure get the rows), `results/compress/*.json` is a source folder (the section on the loop is rendered from it — rounds, families, keys, what the improvements consist of (`summary` / `DISCOVERY:` lines), what failed (invalid entries by `reason`), stop reasons), the sentence "Not in this report: hopping-compression loop (M7) results" goes.
4. The first paragraph prints the command actually used (today the string `python scripts/m6_report.py --out results/report` is fixed in the source).
5. The report prints the script's sha256, so **every edit of `scripts/m6_report.py` changes the report**: the script edit, the re-render and `--check` belong in one commit (steps 7.0d and 7.6), and a builder who touches the script must say so in the step report.

## 6. Acceptance tests added and changed

**Changed:**

| # | File | Change | Why | Effect on currently green tests |
|---|---|---|---|---|
| C4 | `tests/acceptance/conftest.py::local_cover` (docstring only) and the first line of the module docstring | the sentence "… so exactness on a cover is exactness on the whole sector" is replaced by the correct statement (label cover: exact on the patterns it shows; pointer to `pattern_cover`) | audit 003 N1: the locked helper carried the same over-claim as `verify.py`. The function body, its arguments and its results are unchanged | none (no code changed): `m1`–`m5` 443 passed with the new file, slow included (below) |
| C5 | `tests/acceptance/conftest.py` | new helpers after the plan-003 helpers: `_restrict`, `data_patterns`, `sector_indices`, `between_occupation_key`, `pattern_cover`, `term_locality`, `corrupt_on_pattern`, `term_error_chunked` | used by the new tests | none (additions) |

No existing test function, parameter list, tolerance or cap was edited; `pytest.ini` is unchanged. The label-cover tests (`m3` T1–T3, `m4` C1–C3, F1, `m7` W1, W2) stay as they are: they are correct statements about label covers and keep their run time; the pattern-complete statements are new tests next to them. (Not chosen: switching those tests to `pattern_cover` — it would change 2×4 column samples of locked rows for no gain.)

**Added:**

| File | Tests (slow) | Green today? | What they lock |
|---|---|---|---|
| `m3/test_pattern_cover.py` | 119 (50) | **yes**, on the committed code | P1 locality L1–L3 of every hop and plaquette term, unit codecs (6); P2 the pattern cover contains the label cover and shows every data pattern; plaquettes and $y$-link hops: label cover already complete; from 2×3 on at least one hop per encoding is not (9); P3 every general hop and plaquette circuit exact on its whole pattern cover, 2×4 uncapped (81); P4 second point and angle (6); P5 negative control of §3.2 (8); P6 hops over a site on all basis states at 2×2, 2×3 (6); P7 2×4, 300 seeded states outside the cover (3) |
| `m7/test_verify_patterns.py` | 18 (6) | no — step 7.0b | V1 production cover: ascending, in the sectors, ⊇ production label cover, shows every pattern, size = the rule's size (unit: label cover + missed patterns; `twelve`: number of occupation keys); V2 `limit`, `twoBs`, `ValueError`; V3 production `term_error` on the production cover rejects the sign-flip control ($\ge10^{-3}$, equal to the helper's value to $10^{-9}$), accepts the circuit, and the label cover accepts the control |
| `m7/test_evaluator_patterns.py` | 9 (3) | no — steps 7.0a (E0b), 7.1 | E0b unknown ids → `ValueError`; E10 local problems pattern complete (spin network: 11 trial links, 2×4 slow; `twelve`: the 80 codes contain every local string of 2×2, 2×3); E11 a seed with a sign flip on one missed pattern of 2×3 `hop2` is `inexact` in mode `trial`, only that case is wrong, the same circuit passes the label cover; a sign flip on a non-code pattern stays valid; E12 full mode records every lattice term with the pattern cover's size; E13 `embedded_terms` circuits pass the locked helpers on the pattern cover, the flipped program's does not |
| `m7/test_m7_variant_patterns.py` | 90 (42) | no — step 7.6 | W5 every `m7` hop and plaquette term on its whole pattern cover (2×4 uncapped, one phase); W6 second point and angle; W7 the `m7` diagonal term on all 21 777 basis states at 2×4 |

Totals: **686 collected (was 450), 219 slow (was 118)**: `m1` 27, `m2` 47, `m3` 244, `m4` 68, `m5` 57, `m7` 243.

Checked by the planner (logs in `scratch/planner/p004/logs/`, cores 15–17, `-n 3`, one call per folder, `FENC_SRC` unset unless stated, HEAD `5cc3b73b`):

| Run | Result | Log |
|---|---|---|
| `m1`, all incl. slow | 27 passed, 150 s | `final_prod_m1_full.log` |
| `m2`, all incl. slow | 47 passed, 13 s | `final_prod_m2_full.log` |
| `m3`, all incl. slow (125 old + 119 new) | 244 passed, 238 s | `final_prod_m3_full.log` |
| `m4`, all incl. slow | 68 passed, 49 s | `final_prod_m4_full.log` |
| `m5`, all incl. slow | 57 passed, 30 s | `final_prod_m5_full.log` |
| `m7` on production, all | 243 failed: 225 with `NotImplementedError`, 18 with the missing name `fenc.verify.pattern_cover` (→ `NotImplementedError` after step 7.0a); no other error kind | `final2_prod_m7_full.log` |
| `m7` on the overlay (`FENC_SRC=scratch/planner/fenc_proto4`), all incl. slow | 243 passed | `final2_proto4_m7_full.log` |
| collection | 686 tests, 219 slow, no error | `final2_collect_all.log`, `final2_collect_slow.log` |

`m6` has no acceptance folder (plan 003). So every test that was green at `fenc-milestone-6` is green with the new `conftest.py`, and the 119 new `m3` tests are green without any production change. Not prototyped: the two LSH tasks (as in plan 003), a non-trivial variant `m7` (the overlay's `m7` equals `compressed`), the script changes of steps 7.0c, 7.0d, 7.6.

## 7. Tolerances and their justification (T1–T19 of plans 002 / 003 unchanged)

| # | Check | Tolerance | Justification |
|---|---|---|---|
| T20 | circuits on pattern-complete covers and on whole sectors (`m3` P3, P4, P6, P7; `m7` W5–W7, E13, first assertion of V3) | $10^{-10}$ on the measure of METHODS §8 (= T7, T10). Chunked runs (2×4): (largest chunk error) + (largest phase difference between chunks) $\le10^{-10}$ | same bar and argument as T7; measured $\le6.1\cdot10^{-13}$ on every cover (R003 §2). Chunks: each chunk is within its error of the reference at its own fitted phase $\varphi_i$; moving a unit vector from $\varphi_i$ to $\varphi_0$ costs $\le|\varphi_i-\varphi_0|$ (triangle inequality), so the sum bounds the one-phase error from above — the test is never weaker than the one-phase test; measured phases $\le10^{-15}$ |
| T21 | negative controls (`m3` P5; `m7` V3, E11, E13) | detected $\ge10^{-3}$; undetected on the label cover $\le10^{-10}$ | control threshold of the study (T7, T10, T17). Measured over all 681 missed patterns of 2×2, 2×3: detected 0.707–2.0 (700 times the threshold), undetected $\le1.7\cdot10^{-13}$ (590 times below $10^{-10}$); the undetected value is the error of the unmodified circuit, because the control differs from it only on inputs the label cover does not contain |
| T22 | pattern sets, cover sizes, record counts (`m3` P1, P2; `m7` V1, V2, E10, E12) | exact (sets and integers). Inside P1: a matrix element counts as non-zero above $10^{-14}$; equal elements must agree to $10^{-12}$ | bit patterns and counts. The non-zero matrix elements have moduli 0.177–0.707 (hop) and $\ge0.031$ (plaquette, $g^2=4$) on the three lattices, and no stored entry lies at or below $10^{-14}$ (`scratch/planner/p004/proto_matrix_elements.json`); they are computed in float64, so equal elements differ by rounding ($\sim10^{-16}$) and a real dependence on outside bits is $\ge10^{-2}$ |
| T23 | production against helper on the control (`m7` V3) | $10^{-9}$ | two independent float64 evaluations of the same $O(1)$ number, each with rounding $\lesssim10^{-13}$; four orders of margin, and $10^{6}$ times below the effect tested |

No tolerance of plans 002 / 003 is changed. No tolerance may be loosened later without a planner run.

## 8. Small items

### 8.1 The proposer's write folder and the hooks (checked read-only; nothing in `~/.claude` or `.claude/` was edited)

- Hooks registered in `~/.claude/settings.json`: `~/.claude/hooks/guard.py` (Edit / Write / Bash) and two `graphify hook-guard` hooks (they add a reminder; they do not block). The repository's `.claude/settings.json` and `settings.local.json` register no hook.
- `guard.py` is active only if `notes/STATUS.md` exists in the **session's project root** (`CLAUDE_PROJECT_DIR`, else the working directory). Dry run of the hook with a made-up `Write` call of agent `proposer` (R003 §8):
  - project root = repository root (no `notes/STATUS.md` there; this is the working directory of the session that started this planner — the hook's own `CLAUDE_PROJECT_DIR` is not visible to an agent, so which case applies is decided by where the coordinator's session was started): the guard decides nothing. `compress/programs/<task>/<family>/NNN-slug.py` is writable — and so is everything else. **No hook blocks the proposer; no hook confines it either.**
  - project root = the study folder: `compress/programs/`, `compress/ideation/`, `scratch/` allowed, the rest denied.
  - In both cases shell redirections are not inspected (the guard checks shell commands only for `tests/acceptance`).
- What the coordinator must do: (1) give every proposer the absolute paths of its three folders (`<study>/compress/programs/<task>/<family>/`, `<study>/compress/ideation/`, `<study>/scratch/proposer/`) in the brief; (2) **after every proposer run**, before archiving: take `git status --porcelain -- five_encodings_skqd_v1` before and after the run — the only new or changed entries may be files under those three folders — and the two lock commands of §10 must print nothing; anything else is the stop condition "a proposer wrote outside its folders" (§11); (3) not change any hook or setting (owner's; Q9).
- The builder writes `compress/specs/`, `compress/programs/<task>/seed/`, the coordinator `compress/archive/` (via `fenc.compress.archive`): allowed in both configurations.
- `~/.claude/bin/next-num` resolves folders against the git top level (the repository root), not the study folder: inside the study it returns wrong numbers and creates the folder at the repository root. Take the next number from the study's folder by hand (`ls prompts`, `ls reports/<kind>`).

### 8.2 The proposer's standing instructions against this study (for `fenc.compress.brief`, step 7.2)

`~/.claude/agents/proposer.md` was written for su2qc-encoding: it names `python -m su2plaq.compress.run_candidate <program> --encoding <enc>`, `def build(spec)`, `compress/specs/<enc>.md`, an oracle and Lean files. None of these exist here. Every brief must therefore contain a section "This study's contract" that overrides them: program path `compress/programs/<task>/<family>/NNN-slug.py`; `def build(ctx)` returning the vendored `Builder` (plan 003 §4.3); the exact command line, with environment, `python -m fenc.compress.run_candidate <program.py> --task <id> --trial` (run from the study folder with `PYTHONPATH=src`, the conda env and one thread); no oracle, no Lean; everything about the problem comes through `ctx`; the validity statement of §3.3 in one sentence ("exact on every local basis state; they include every bit pattern a physical state can show on your wires"); the graphify rule.

### 8.3 `tasks.get` (note of `reports/tests/021`)

`tasks.get(task_id)` raises `ValueError` for every id not in `tasks.TASKS` (message lists the known ids); `evaluate_program` lets it through. Step 7.0a; locked by E0b (and by plan 003's E0).

## 9. Unchanged from plan 003 (restated so that nobody re-derives them)

Priorities P1 `twelve-hop` (4 families × 5 rounds, 1 + 20 runs), P2 `spinnet-hop` (4 × 5, 1 + 20), P3 `lsh-transcoder` (2 × 3, 1 + 6), P4 `lsh-diag` (1 × 2, 1 + 2); **at most 52 proposer runs**; P3 and P4 start only when P1 and P2 have stopped; LSH tasks kept (Q6). Cost key (CX, $T(10^{-6})$, depth, wires), CX first, $T(10^{-6})$ reported alongside every CX number (Q4). Stop rules of step 7.5 (two rounds without improvement in CX or, at equal CX, in $T$; round maximum; run maximum; a family stops after two invalid programs in a row). The evaluator and the tasks are frozen at the commit of step 7.2; a defect found later stops the loop and every archived program is re-evaluated. Adoption only as `variant="m7"`, only if cheaper in CX, only after the locked tests. M5 is not re-run for `m7`.

Do-not-retry, additions to plan 003 §8:

22. **A label cover as the column set of a circuit that is not built from the local label** (hops over a site; anything from the proposer) — it shows as little as 31 % of the data patterns (`lsh` 2×4 `hop6`, 78 of 255).
23. **Completeness for `twelve` by an argument about the circuit's gates** ("only CZ touch the qubits between") — true of today's circuit, unprovable for the next one; use the occupation key.
24. **A capped or random column subset as evidence for a proposer-written circuit** — a defect on one pattern is seen only if a column shows it (Burgholzer–Wille, Sec. IV-A).
25. **Whole-sector runs inside the evaluator** — 21 777 columns per 2×4 term, minutes each; the pattern cover has the same guarantee with $\le704$.
26. **The generic reference (`expm_multiply` on a dense block) for the diagonal term over a whole 2×4 sector** — 214–411 s per encoding measured; the operator is diagonal, use $e^{-i\theta H_{bb}}$ (`conftest.term_error_chunked`: 16 s).
27. **The same test-module basename in two milestone folders** — pytest refuses to collect (`import file mismatch`); happened with `m3/` and `m7/test_pattern_cover.py`.
28. **`~/.claude/bin/next-num` inside the study** (§8.1).

## 10. Lock procedure (`fenc-acceptance-v3`; plan 002 §9 commands, `acceptance-lock` does not fit this subfolder)

To be run by the coordinator from the repository root (stages only these paths; no push):
```
P=five_encodings_skqd_v1
FILES="$P/tests/acceptance/conftest.py $P/tests/acceptance/m3/test_pattern_cover.py \
       $P/tests/acceptance/m7/test_verify_patterns.py $P/tests/acceptance/m7/test_evaluator_patterns.py \
       $P/tests/acceptance/m7/test_m7_variant_patterns.py \
       $P/prompts/004-m7-pattern-complete-cover-evaluator-amendment.md \
       $P/reports/research/003-pattern-complete-covers.md $P/docs/METHODS.md \
       $P/scratch/planner/p004 $P/scratch/planner/fenc_proto4"
git add -- $FILES
git commit -m "fenc acceptance: lock fenc-acceptance-v3 - prompts/004 pattern-complete covers, M7 evaluator amendment" -- $FILES
git tag -a fenc-acceptance-v3 -m "prompts/004-m7-pattern-complete-cover-evaluator-amendment.md"
```
Check (replaces `acceptance-check`; PASS = both commands print nothing):
```
git diff --name-only fenc-acceptance-v3 -- $P/tests/acceptance $P/pytest.ini
git ls-files --others --exclude-standard -- $P/tests/acceptance
```
From the lock on, testers and gates use `fenc-acceptance-v3` in these two commands. Then: reset the counters in STATUS, set the plan in force to "003 as amended by 004", start step 7.0a.

## 11. Risks, stop conditions, open questions

Risks.
- **The regenerated files replace committed results of closed milestones** (M3, M4) and the M6 report is re-rendered. Expected: no table number changes (§3.4). The old files stay in git (`fenc-milestone-6`). If the owner prefers the old files untouched, the alternative is new files `results/verify/pattern_*.json` and a report section — more code for the same information (Q8).
- **LSH tasks unprototyped** (as plan 003): the lattice rows (i), (ii) of §3.3 for `lsh-transcoder` are specified here for the first time; their correctness rests on the builder's unit tests, the tester and — for anything adopted — W5–W7.
- **`twelve` rests on the product form of the encoding** ($|{\rm enc}(b)\rangle=|j\rangle\otimes\bigotimes_v|T_v\rangle$, METHODS §4, locked in `m2`) and on the mode-pattern weights (measured for every vertex label). A different 12-qubit codec would need the argument redone.
- **Run time of the locked suite** grows: `m3` +195 s of slow tests on three cores; `m7` 231 s in all on the overlay (§12).
- **Proposer confinement** is by instruction and by the coordinator's check when the guard is inactive (§8.1).
- The 2×4 rows of the old label-cover tests keep their 400-column cap (T8). T8's fallback ("the full-cover run of step 3.9") is now the pattern-complete production run plus the uncapped new tests.

Stop and ask the owner when (additions to plan 003 §10): a regenerated verify row exceeds $10^{-10}$ (it would contradict R003 and the audit's A3); a table number or a figure of the re-rendered report differs from `fenc-milestone-6` at step 7.0d; `test_M3_P1_*` (locality) or `test_M3_P2_*` fails on any future code (the premise of the cover would be gone); a program is valid for the evaluator in mode `full` but fails the tester's pattern-cover check (evaluator unsound); a proposer wrote outside its three folders; any agent believes a locked test or tolerance is wrong.

Open questions for the owner (the plan runs with the defaults):
- **Q8.** Regenerate the 21 `results/verify` files and re-render the M6 report now (default, D21), or keep the committed files and add separate pattern-cover files?
- **Q9.** Proposer confinement: default = the coordinator's check after every proposer run (§8.1). The alternative — making the guard hook active for this study — needs a change of your hook or of how sessions are started, which no agent may make.

## 12. Expected cost (measured on the committed code or the overlay, cores 15–17)

| Item | Time | Memory |
|---|---|---|
| `verify.pattern_cover`, one term | $\le0.1$ s (unit codecs, 2×4); label-only for `twelve` | negligible |
| `verify.term_error` on the pattern cover, one hop term | 0.01–0.09 s (2×2, 2×3); 0.3–6.7 s (2×4) | < 2 GB |
| step 7.0c: 21 verify files | committed `wall_s` of the general files: 0.7–18.5 s (2×2, 2×3), 162–199 s (2×4), mostly the step rows; the larger hop covers add little (the time of a term is dominated by the reference exponential: `spinnet` 2×4 `hop3` 5.1 s with 340 columns in the committed file, 5.0 s with 510 in the prototype); compressed and `r05` files as at M4 (10–230 s per job); estimate for all jobs: about 25 core-minutes, < 15 min on three cores | twelve 2×4 peak 4.4 GiB (benchmark 003) |
| step 7.0d: render + check | 3.7 s + 3.5 s (benchmark 005) | 0.12 GiB |
| `m3/test_pattern_cover.py` | 69 non-slow tests 17 s; 50 slow tests 195 s (`-n 3`; slowest 78 s) | < 4 GB |
| `m7`, all 243 tests on the overlay | 231 s (`-n 3`; slowest: full-mode seed of `spinnet-hop` 77 s, V3 2×4 controls 22–61 s, V1 2×4 `twelve` 51 s, W7 $\le16$ s) | < 4 GB |
| `evaluate_program`, `spinnet-hop` seed | mode `trial` unchanged ($\approx9$ s, plan 003); mode `full` 26–47 s inside test E12 and 77–94 s inside test E9 (which also recomputes the production counts), three test workers on three cores (plan 003: 52 s with the label cover) | < 2 GB |
| `m1`–`m5` at v3, all incl. slow | 150 + 13 + 238 + 49 + 30 s (`-n 3`) | < 4 GB |

Nothing needs the cluster or the desktop.
