# Audit 006: M7 gate. The compression loop, its evaluator, the archive and variant `m7`

- Date: 2026-11-18
- Git commit: `258faa7d` (HEAD). Milestone range: tag `fenc-milestone-6` to `258faa7d`, restricted to `five_encodings_skqd_v1/` (`git diff fenc-milestone-6..HEAD -- five_encodings_skqd_v1`; 8669 files, mostly archive entries, programs and scratch).
- Plan in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (M7, §3.3, §4.3, §5), as amended by `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md` (§3.3, §5 gate row). Lock tag `fenc-acceptance-v3`.
- Objects audited:
  - the evaluator `src/fenc/compress/{evaluate,tasks,lsh_lattice,archive}.py` (frozen at `8e9e9dd3`);
  - variant `m7`: `src/fenc/terms/m7.py` and the `m7` dispatch lines in `terms/{twelve,spinnet,lsh}.py`;
  - `scripts/m7_counts.py`;
  - the 48 archive entries in `compress/archive/*/entries/`;
  - the four adopted programs;
  - `results/{counts,verify}/m7_*.json`, `results/compress/*.json`, and section T8 of `results/report/five_encodings_report.md`.
- Related reports: tester `reports/tests/047`–`062` (062 = gate full run, 1277 passed); audit `reports/audits/005-m6-report-gate.md`.
- Auditor scratch (my own scripts and their outputs): `scratch/auditor/006/a1_*.py` … `a5_*.json`.
- Environment:
  - commands: `taskset -c 10,11,13-16`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `ulimit -v 12000000`, Python from `~/miniforge3/envs/coding`;
  - files: read-only apart from this file and `scratch/auditor/006/`; nothing committed; no processes left running.

## Verdict: PASS WITH NOTES

**There is no blocking issue.** I checked the physics independently of the study's simulator and of the evaluator (check A1, §2):
- the `m7` coarse step equals the package's product formula for all three encodings at 2x2 and 2x3 (and spin network / LSH at 2x4);
- this holds at five angles, three of which the evaluator never uses, and at a parameter point off the study's line;
- 252 runs, largest error $2.2\cdot10^{-13}$, against the study tolerance $10^{-10}$.

The four adopted programs re-evaluate in full mode on the committed tree with exactly the archived keys and errors (check A5).

The two gate questions of plan 004:

- **(Q-a) Can a program that is wrong on a data pattern of the sectors be scored valid in either evaluator mode?** **No**, for the cases and angles that the mode evaluates.
  - A *data pattern* is the set of bit values that a state shows on the wires a circuit reads.
  - Every case's local basis states contain every data pattern that occurs. Spin network: every pattern of the whole basis. 12-qubit: the 80 valid local codes. LSH transcoder: every site-valid code, and my check A3 shows that these contain every site pattern of every sector. LSH diagonal: every code word of both sectors.
  - This holds in **both** modes (locked E10/E11 green in tester 062). Full mode adds the lattice terms on the pattern-complete cover.
  - Two limits exist. Neither is a pattern hole:
    - *trial* mode evaluates only a subset of the cases (one $\eta$; no 2x4 cases);
    - both modes evaluate only finitely many angles and couplings, so a program that branched on $\theta$ or on $(g^2,m)$ could be wrong elsewhere and still scored valid.
  - For the adopted programs the second limit is closed by the locked tests W1–W7, by the `m7` verify files and by my check A1 at angles and couplings the evaluator never used.
- **(Q-b) Are all archive entries' `lattice` records on the pattern cover?** **Yes.** My check A2 covers all 48 entries (twelve-hop 18, spinnet-hop 20, lsh-transcoder 7, lsh-diag 3):
  - every entry is in full mode and has the complete number of lattice rows (11 / 21 / 30 / 3);
  - every row has `cover = "pattern"` and `n_columns` $\ge$ `n_label_cover`;
  - every lattice error is $\le 2.6\cdot10^{-13}$;
  - every program's sha256 matches.

Notes N1–N4 concern what the report tells the owner about the $T$ numbers. I recommend fixing them in the renderer prose before the owner report. The other notes are code hygiene and process.

## 1. Checklist

| Item | State | Where / evidence |
|---|---|---|
| Equations in code match METHODS ($H$, factors $\tfrac12$, Casimir, signs) | OK | `tasks.py:98` twelve local generator $K=-\tfrac12\eta T$, $h=K+K^\dagger$, which is METHODS §1 $-\tfrac12[\eta\psi^\dagger U\psi+{\rm h.c.}]$. `tasks.py:191-197` LSH diagonal target $e^{-i\theta(mM+\frac{g^2}{2}E)}$ read from the package groups. Package `hamiltonian.py:63,227`: $E=\sum_\ell j_\ell(j_\ell+1)$. End to end: A1, worst $2.2\cdot10^{-13}$ |
| LSH diagonal $E=\tfrac38\sum$ end fluxes | OK | With $j_{\max}=\tfrac12$, $j(j+1)=\tfrac34 n_\ell$ and each link has two ends with equal flux, so $\sum_\ell j_\ell(j_\ell+1)=\tfrac38\sum_{\rm ends}n$. Tester 057 checked it on every sector state. A1 checks the adopted LSH diagonal in the step at $(g^2,m)=(4,0.75),(2,0.375),(4,0.3)$ |
| Hop sign conventions: $\eta=i$ on $x$-links, $(-1)^{x_1+x_2}$ on $y$-links | OK | twelve-hop cases take $\eta$ from the package `lat.eta(l)` (`tasks.py:111`, `m7.py:175`). The JW CZ layers are added outside the program (`evaluate.py:108-125`). A1 matches the package at 3 points × 5 angles |
| Time-evolution sign and ordering | OK | Target $e^{-i\theta h}$ (`evaluate.py:85`). Step order: diag first (`terms/__init__.py:41-68`). The `m7` LSH step moves the diagonal before $T$ (`m7.py:311-316`; valid because $T^\dagger D_{\rm spin}T=D_{\rm lsh}$ on code words); A1 and W3 confirm |
| Basis / index conventions (little-endian, wire maps) | OK | data wire $i\to$ register qubit `qubits[i]`; my own simulator in A1 uses this map independently of `fenc.sim` |
| Truncation / scope | OK | $j_{\max}=\tfrac12$; both study points lie on the package line $m=3g^2/16$ (see N1) |
| Normalisation; error measure | OK | one global phase per case, exact dirty-ancilla norm (`evaluate.py:78-101`); NaN propagates (`_fmax`) |
| Precision | OK | float64/complex128 throughout; no lower-precision path |
| Randomness | OK | the spin-network program uses fixed seeds (`default_rng(seed)`, l.1864, 2156, 2210); testers' random points use seed 20261118 (060). One reproducibility caveat: lsh-diag $T$ depends on build history (N2) |
| Tests test the claim | OK | W1–W7 call the production `build_term` / `build_step(..., "m7")`, and the helpers of `tests/acceptance/conftest.py` are independent of the evaluator. Lock: `git diff fenc-acceptance-v3..HEAD -- tests/acceptance pytest.ini` is empty. Vendor, package `src/` and `data/` unchanged since `fenc-milestone-6` |
| No hard-coded expected numbers in `src/` | OK | `grep -rnwE` for every key and step count of this milestone (2294, 2310, 21344, 843, 1048, 431, 786, 1141, 139, 511, 883, 189, 617, 1047, 5596, 544, 209760, 3570, 10320, 17544) in `src/`, `scripts/m7_counts.py`, `scripts/m6_report.py`: no match. The only float literals in the adopted programs are two generic test angles in the twelve program's commutation check (l.274-275) |
| Provenance of results | OK | all 22 `m7` result files: commit `17869f75`, `git_dirty_study` false; verify `status` PASS, `n_fallbacks` 0. Archive entries: see N6 |
| Evaluator frozen | OK | `git diff 8e9e9dd3..HEAD -- src` touches only `terms/m7.py` (new), the `m7` dispatch lines of `terms/{twelve,spinnet,lsh}.py` and `params.M7_PIN`. Nothing the evaluator imports changed during the loop |

## 2. Independent checks (my scripts, `scratch/auditor/006/`)

| Id | What | Result |
|---|---|---|
| A1 `a1_step_vs_package.py` | The `m7` coarse step (`build_step(name, Lx, θ, g2, m, "m7")`) applied to $|{\rm enc}(r)\rangle$ for the first two references of $2B=0$ and $2B=2$, against $\sum_b\psi_b|{\rm enc}(b)\rangle$ with $\psi$ from the **package** `skqd.krylov.apply_groups(term_groups(...), e_r, θ)`. The simulator is my own sparse one (qiskit `transpile` to {cx, h, rz, x} and numpy), not `fenc.sim`. One fitted global phase; ancilla norm added. Grid: three encodings × 2x2, 2x3; $\theta\in\{0.245, 0.53, -1.3, 0, \pi/2\}$ at $(4,0.75)$ and $(2,0.375)$; $\theta=0.53$ at the off-line point $(4,0.3)$. Also spin network and LSH at 2x4. Not run: twelve 2x3 at $\theta=0,\pi/2$ | **252 runs, worst error $2.2\cdot10^{-13}$, ancilla leak 0, 0 fallbacks.** 0.53, −1.3, 0 and $\pi/2$ are angles the evaluator never uses. Adoption is 4/7/10 hops (twelve), 4/7/10 (spin network), 7/10/13 terms (LSH) at generic $\theta$. At $\theta=0$ fewer terms are adopted, because the production circuits collapse there, so this is expected |
| A2 `a2_archive_lattice.py` | All 48 archive entries: mode, lattice rows, cover, sizes, errors, sha256, provenance | Q-b: all on `pattern`, complete row counts, $n_{\rm columns}\ge n_{\rm label}$, worst lattice error $2.6\cdot10^{-13}$ (spinnet seed), sha 48/48. `git_dirty_study` is true on 44 of 48 entries (N6) |
| A3 `a3_site_patterns.py` | Every local pattern that an LSH code word shows on a site's wires lies in the transcoder's care set (site-valid codes) | 0 sites with a pattern outside the care set, at 2x2/2x3/2x4. This holds for sectors 0, 2 (58 / 1103 / 21 777 states) **and for all sectors** (82 / 1727 / 37 165) |
| A4 `a4_skeleton_angles.py` | Entangling skeleton (multi-qubit gates in order) of the four adopted programs at 9 angles against $\theta=0.37$ | twelve, lsh-diag, lsh-transcoder: identical everywhere. spin network: order differs (same multiset of gates) only at $\theta=0$ (21 cases) and $\theta=\pi/2,\pi$ (5 cases each). Identical at 0.115, 0.245, 0.53, 0.98, −1.3, 2.9 (N4) |
| A5 `run_candidate --full` | The four adopted programs re-evaluated on the committed tree (HEAD, `src/` clean) | keys, per-case CX / $T$ / depth and errors **identical** to the archive: (76,1048,116,8) $3.48\cdot10^{-14}$; (843,21344,92,11) $1.10\cdot10^{-14}$; (22,16,22,6) $2.47\cdot10^{-14}$; (2,2294,3,36) $1.83\cdot10^{-13}$. Lattice rows all `pattern` |
| — | Production-angle counts against archive keys | The spin-network hop CX and rotation counts in `results/counts/m7_spinnet_2x*.json` equal the archive's per-case values for all 21 links (0 mismatches). For twelve, the $x$-link terms have 84 = 76 + 8 CX: the 8 are the Jordan–Wigner CZ layers added outside the program (§14), consistent with the 2x2 step $4\cdot$hop $+111$ plaquette $=431$ |

## 3. Adjudication of the collected notes

Severity scale: **BLOCKING** means it changes a physics result or lets a wrong circuit through. **NON-BLOCKING** covers everything else.

### N1 (collected 1). The coupling-ratio blind spot of the lsh-diag $T$. Physics scope note. NON-BLOCKING.
- All evaluator points, W2/W6 and both study points have $g^2/m=16/3$, i.e. the package line $m=3g^2/16$ (`skqd.exact.mass_default`, METHODS §1).
- On that line the electric coefficient of one end flux is
$$\tfrac{g^2}{2}\cdot\tfrac38=\tfrac{3g^2}{16}=m,$$
equal in size to the mass coefficient. That is why two rotation angles cancel and the minimal rotation support shrinks.
- So 2294 is the **true** $T(10^{-6})$ count for every coupling this study uses. It is not a fitting artefact: the program recomputes the support from `ctx.g2`, `ctx.m`, and testers 057/060 found it exact at 16 + 160 couplings, including $m=0$ and $g^2=0$. A1 confirms exactness at the off-line point $(4,0.3)$.
- It understates the cost at a generic coupling by about 15 %: r01 2644–2692 vs 2310 (057); r02 1240–1272 vs 1108 at 2x4 (060). CX (= 2) does not depend on the coupling.
- **The key is not misleading for the study, but T8 must say so.** Suggested sentence: "the lsh-diag $T$ holds on the line $m=3g^2/16$, where $\tfrac{g^2}{2}\tfrac38=m$ cancels two rotations; at generic couplings about 15 % more."

### N2 (collected 2). Angle-tuned $T$ and build-history dependence. Reporting note. NON-BLOCKING; owner question Q10 stays open.
- The key's $T$ is counted at $\theta=0.37$ only, as the spec defines.
- Spin network:
  - Round 4's $T$ gains reversed at other angles (055: at −0.91, 0.123, −2.9 `r03-F3-003` is lowest by 12–24 $T$; the spread of the 5-angle means is $\le0.03\%$).
  - The adopted r05-F4-005 is −288 $T$ against r04-F4-004 at **every** angle (056). Its choice over r05-F3/F1 is also fixed by depth (92 vs 104/118), and A4 shows depth does not depend on the angle.
  - So the adopted circuit is not an artefact of the scoring angle. Only the *order of the r04 entries* in T8 is.
- lsh-diag:
  - At $\theta\neq0.37$ its $T$ depends on in-process build history: up to 72 $T$ in tester 060; up to 9 $T$ in `m7` builds (061, about 0.25 % of the LSH step $T$ 3570 at 2x2).
  - The committed counts were identical over six histories, and `m7_counts.py` builds in a fixed order. So the committed numbers are reproducible with that script, but they are not a property of the circuit alone.
- None of this touches exactness or CX.
- T8 states the key without its angle. Suggested sentence: "$T$ in the keys is at $\theta=0.37$; the `m7` rows are at $\theta=\Delta t$; round-4 spin-network $T$ gains were tuned to 0.37 (tester 055); lsh-diag $T$ at other angles varies by up to 9 with build order (061)."

### N3 (collected 3). The spin-network program's `except … return ctx.baseline()` (`compress/programs/spinnet-hop/F4/005-*.py:2608-2614`). Code hygiene. NON-BLOCKING.
- It catches a *listed* set of exception types, not a bare `except`, and returns the production circuit.
- The production circuit is exact, so the clause can only make the circuit more expensive. It can never make it wrong.
- It is not silent where it matters:
  - `m7.py:118-125` wraps `ctx.baseline`, and `_decide` (l.156) refuses to adopt a fallback circuit and records `m7_fallback`;
  - the fallback is never taken: 0 of 105 builds (056), `n_fallbacks` 0 in all `m7` verify files, 0 in A1 and A4.
- It still breaks the letter of the global rule ("never silently catch exceptions in numerical code"), because the evaluator records no trace of it. That is N5.

### N4 (collected 4). Skeleton reorder at special angles. Real but harmless. NON-BLOCKING.
- A4 reproduces tester 056: the spin-network program emits the same multiset of two-qubit gates in a different order:
  - at $\theta=0$ (21 cases);
  - at $\theta=\pi/2$ and $\pi$ (5 cases each).
- At these angles the rotations become Clifford gates or the identity, and the scheduler then commutes gates differently.
- The skeleton is identical at every generic angle tested, including all production angles $k\Delta t\in[0.115,0.98]$.
- The purpose of the rule is that the CX structure must not be tuned to the evaluator's angles. That purpose is met: CX count and gates are unchanged, and the circuit is exact at these angles (A1 at $0$ and $\pi/2$).
- Suggested METHODS §14 wording: "identical at generic $\theta$; at $\theta\in\frac{\pi}{2}\mathbb Z$ commuting two-qubit gates may be reordered."

### N5 (collected 5). Silent fallback at evaluator level. Evaluator design gap. NON-BLOCKING.
- A program whose hints are stale falls back to a hint-free search or to `ctx.baseline()`. The evaluator scores it valid at a higher key and does not flag it.
- Validity is unaffected, because the circuit is exact. The *attribution* is what is at risk: a `SUMMARY` may describe a design that the scored circuit does not use.
- For the four adopted entries the testers confirmed that the fallback is never taken (056, 058, 059, 060), and `m7` records fallbacks.
- Fix for any future loop (the evaluator is frozen for this one): record per case whether `ctx.baseline` was called, as `m7.py` already does.

### N6 (collected 9, extended). Provenance flag on archive entries. Process. NON-BLOCKING.
- STATUS records `git_dirty_study: true` only for lsh-diag r01. In fact it is true on **44 of 48 entries**: every non-seed entry (A2).
- Cause: the program is untracked when it is archived, and scratch is untracked.
- The flag therefore carries no information about the code. It is mitigated by:
  - `git_dirty_package_src` false on all entries;
  - no change since the freeze `8e9e9dd3` to any module the evaluator imports (§1);
  - A5 reproducing the four adopted entries bit-for-bit on the committed tree.
- Suggested fix for the next loop: record a dirty flag scoped to `src/` + `vendor/`, separate from the program file.
- lsh-diag r02 was archived with the builder's uncommitted edits in the tree. Those edits were only the `m7` dispatch lines, and its clean-worktree re-run was identical (STATUS; A5 again). Harmless.

### N7 (collected 6). LSH-transcoder corner don't-care map. Harmless. NON-BLOCKING.
- The 2 corner inputs that production treats differently occur in **no** code word of **any** sector at 2x2/2x3/2x4 (A3).
- $T$ is applied only to code words, and $T^\dagger$ only to the image of $C$, which lies in the span of spin-network code words.
- The missing re-verify after re-layering in F1's corner path is covered three times:
  - the evaluator's transcoder rows (every code word of both sectors, 3 lattices);
  - the `m7` verify files;
  - A1.

### N8 (collected 7). `m7` caches and missing-entry behaviour. Code hygiene. NON-BLOCKING.
- `m7._site_maps_cached()` (`m7.py:231-233`) takes no argument, so a change of `M7_PIN["lsh-transcoder"]` inside one process would use stale site maps. `_built` is keyed by program path + sha256 and is therefore safe.
- A task with no non-seed valid entry gives `entry() = None` and becomes `compressed` with no warning (`m7.py:56-57`).
- Neither affects the committed results: all four tasks are adopted, and the verify files list `m7_entries`.
- Fix: key the site-map cache on the entry id; have `m7_counts.py` record or refuse a task without an entry.

### N9 (collected 8). Fresh-checkout unit-test failure (mode 0444). Test design. NON-BLOCKING.
- Git stores only the executable bit, so `test_committed_seed_programs_are_read_only_and_identical` fails on a clone (062 item a).
- The real integrity guard is the sha256 check (`archive --check`, consistent ×4 in 062; A2 48/48).
- Any change to a test goes through the planner/owner. The test must not be weakened unilaterally.
- Options: have `archive --check` restore read-only modes, or have the test assert the sha256 only.

### N10 (collected 9 and 10). Process deviations. Process only. NON-BLOCKING.
All of these are logged in STATUS. None changes a number or a validity verdict:
- the relays of discoveries between families affect only the independence of the search, not correctness;
- the skipped family runs (twelve r05 F2–F4, spinnet r05 F2) and the lsh-diag round-2 reversal are budget decisions, each with a written reason;
- the close records were written late;
- tester helper files landed in the study root (moved);
- one proposer offline search ran about 33 min, against the 30-min rule; it was not part of any build;
- there were proposer pkill slips, with no stray processes found afterwards;
- the `acceptance-check` tool does not fit this subfolder. I ran the plan 002 §9 lock check myself: empty diff.

For the owner report, these deviations should be listed as such. In particular, twelve-hop and spin-network round 5 did not run every kept family. T8 gives proposer runs and rounds per task, but not which families ran in each round.

## 4. Answers to the plan-004 gate questions, with evidence

**Q-a.** No program that is wrong on a data pattern of the sectors can be scored valid, for any case and angle the mode evaluates:
- `tasks.py:117-126`: spinnet local states come from `localize`, which covers the patterns of the whole basis, a superset of the sectors;
- `tasks.py:93-99`: the 80 valid twelve codes (locked E10);
- `tasks.py:151-156` with A3: the LSH care set contains every site pattern of every sector;
- `tasks.py:177-197`: the lsh-diag target is every code word of both sectors;
- `evaluate.py:143`: full-mode lattice terms are checked on `verify.pattern_cover`, never on the label cover;
- locked E11 (a sign flip on a missed pattern is `inexact` already in trial) is green in 062.

What the evaluator does **not** prove, by design ("necessary, not sufficient", METHODS §14):
- correctness on cases outside trial mode;
- correctness at angles or couplings other than the three triples.

For the adopted programs these gaps are closed by W1–W7 (production `build_term` / `build_step`, conftest helpers), by the `m7` verify files (pattern-complete covers, steps $k=1..4$, both points, worst $7.0\cdot10^{-13}$) and by A1 (non-evaluator angles and an off-line coupling, worst $2.2\cdot10^{-13}$).

**Q-b.** Yes: 48/48 entries, every lattice row `cover = "pattern"` (A2). T8 of the rendered report states the same, computed by the renderer.

## 5. Recommended follow-ups (none blocks the gate)

1. Renderer prose in T8 (N1, N2): state the angle of the key's $T$, the line $m=3g^2/16$ for lsh-diag $T$, the angle-tuned round-4 spin-network ranking, and the build-history spread of lsh-diag $T$. Then re-render and run `--check`.
2. Owner: answer Q10 (count $T$ at several angles?) before any future loop.
3. Next loop, evaluator (unfrozen): record baseline calls per case (N3, N5); use a scoped dirty flag (N6).
4. `m7.py`: key the site-map cache on the entry id; flag a task without an entry (N8).
5. Planner/owner: the 0444 unit test on fresh clones (N9).
6. METHODS §14: the skeleton rule at $\theta\in\frac{\pi}{2}\mathbb Z$ (N4).
