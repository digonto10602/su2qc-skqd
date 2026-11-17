# Plan 003 — compressed circuits on the ladder (M4), noiseless SKQD comparison (M5), report (M6), compression loop for the hopping circuits (M7)

**Date:** 2026-11-17  **Git commit at writing:** `1d6c2cbe` (su2qc-skqd, master; M3 steps 3.1–3.8 committed, step 3.9 in progress)  **Author:** planner
**Plan in force until this file is locked:** `prompts/002-ks-encodings-ladder-detailed-plan.md`. **This file continues it**: plan 002 stays in force for M0–M3 (its §3, §4.1–4.3, §7 T1–T9, §8 and step 3.9 are unchanged and are not repeated here); this file replaces its §4.4 and the M4–M7 rows of its §5, and adds to its §6–§11.
**Trigger:** the scheduled planner run at the M3 gate (plan 002 §5, M3 row "gate → planner run"), started when the M3 interfaces were stable (all 125 `m3` tests green at `1d6c2cbe`, `reports/tests/018`). Owner decisions of 2026-11-17 (`notes/STATUS.md`): second point $(g^2,m)=(2,0.375)$, LSH register 12/24/36, **M7 approved**. Open items handed to this run: audit 001 note N4 (`reports/audits/001-m1-gate.md`), report 009 item 3 (`reports/tests/009-m3-step-3-1-sim-counts.md`), audit 002 note N2 (`reports/audits/002-m2-gate.md`).
**Read with it:** `reports/research/002-skqd-protocol-and-hopping-compression.md` (R002: every prototype number below), `reports/research/001-ks-encodings-ladder.md` (R001), `docs/METHODS.md` (§4–6, 8–11, 14 updated with this plan), `tests/acceptance/m4`, `m5`, `m7` (the locked definition of correct for M4, M5, M7).

All paths are relative to `five_encodings_skqd_v1/` (the study folder) unless they start with `../` (the package) or `vendor/` (su2qc-encoding at `0eb4b72`). Jargon is defined once in `docs/METHODS.md`; words used here: *variant* = which circuits a step is built from (`general`, `compressed`, `m7`); *archive entry* = one evaluated circuit program of a compression loop with its cost; *class* = all labels with the same fluxes and occupations; *shot* = one measured bit string; *proposer* = the agent that writes candidate circuit programs; *evaluator* = the deterministic program that decides whether a candidate is exact and what it costs; *entangling skeleton* = the sequence of multi-qubit gates (names and qubits) of a circuit; *stub* = a function that only raises `NotImplementedError`; *overlay* = the planner's throw-away implementation `scratch/planner/fenc_proto3/` (production package + prototype code).

---

## 1. Goal

1. **M4.** Variant `compressed`: the su2qc-encoding archive plaquette circuits on every ladder plaquette — 12-qubit `r05-F4-005`, spin network `r02-F1-002` inside the M3 wrapper, LSH as a derived row — verified against the package's operators and counted; the verdict on the archive's best 12-qubit entry `r05-F2-005`.
2. **M5.** Noiseless SKQD energies against the exact ones as a function of shots, for 3 encodings × 3 lattices × 2 sectors × 2 parameter points, with the three encodings coupled through common random numbers; decoder strength with and without knowledge of the sector.
3. **M6.** One cross-encoding report rendered from JSON only.
4. **M7.** A compression loop (proposer agent + deterministic evaluator) for the study's own hopping circuits, which carry 63–89 % of a step's CX (86–88 % `twelve`, 78–89 % `spinnet`, 63–84 % `lsh`); results enter as variant `m7` only after locked lattice-level tests pass.

Out of scope: device noise, QPU runs, static charges, new plaquette compression, any change to variants `general` and `compressed` after their milestones close.

## 2. What the research settled (R002; prototype numbers, to be re-measured)

| | `twelve` | `spinnet` | `lsh` |
|---|---|---|---|
| compressed plaquette | `r05-F4-005` at $(0,\theta/2g^2)$, outer wires removed: 111 CX, 9 rotations, 104 fixed T, 4 ancillas (general 294 / 6 / 312 / 22) | `r02-F1-002` at $(0,-\theta/2g^2)$ in the wrapper: 35 / 105 / 175 CX for 0 / 2 / 4 three-valent corners (general 58 / 128 / 198) | transcoder around the spin-network one (derived): 107 / 229 / 351 (general 130 / 252 / 374) |
| error on the local cover | $\le3.5\cdot10^{-13}$ | $\le1.7\cdot10^{-14}$ | $\le2.4\cdot10^{-14}$ |
| $T(10^{-6})$ of the plaquette, general → compressed | 684–700 → 672–682 | 306–1206 → 830–1758 (**higher**) | 370–1358 → 894–1910 (higher) |
| CX per step, general → compressed (2×2 / 2×3 / 2×4) | 2486 → 2303, 4428 → 4062, 6370 → 5821 | 298 → 275, 1756 → 1710, 4370 → 4301 | 370 → 347, 1918 → 1872, 4622 → 4553 |
| hopping today | core 544 CX, 22 rotations, $T(10^{-6})=1932$, 5 ancillas; term 544 / 552 CX | 48–1492 CX per link; sums 232 / 1480 / 3884; $T(10^{-6})$ up to 68 368 per link | spin network + transcoder (36 / 81 / 126 CX per application) |
| SKQD, $g^2=4$, error at $10^4$ shots per circuit (2×3 $B=0$; 2×4 $B=0$) | $4.9\cdot10^{-5}$; $6.7\cdot10^{-4}$ | $5.2\cdot10^{-5}$; $7.1\cdot10^{-4}$ | identical to `spinnet` |

`r05-F2-005`: wrong with outer wires at $|0\rangle$ (error 0.029–0.061 at $\theta=\Delta t$), exact after rewiring its outer reads to the Gauss-law parity (111 / 113 / 115 CX). At 2×2 the three encodings give identical SKQD subspaces for identical seeds.

## 3. Method (equations; conventions in `docs/METHODS.md`)

### 3.1 M4 — archive circuits on the ladder (METHODS §4, §5, §6, §7)
- Group angle $\theta$ ⇒ $\beta=\theta/(2g^2)$; archive *step* programs are called with $\alpha=0$ through the vendored API `module.build(default_spec(enc, "step").with_angles(alpha, beta)).circuit()`; wires (data, outer, ancillas) = 12 + 16 + 4 (`r05-F4-005`), 12 + 16 + 3 (`r05-F2-005`), 8 + 8 + 1 (`r02-F1-002`).
- `twelve`: $e^{-i\theta H_{{\rm plaq}_P}}=U^{\rm r05\text{-}F4\text{-}005}(0,\beta)$ on the link qubits $3\ell+i$ of links $(b,r,t,l)$ → program data wires 0–11; outer wires (no gate) removed; program ancillas follow.
- `spinnet`: $e^{-i\theta H_{{\rm plaq}_P}}=V_P^\dagger\,U^{\rm r02\text{-}F1\text{-}002}(0,-\beta)\,V_P$ with the wrapper $V_P$ of plan 002 step 3.5 unchanged (`spinnet_wrap.build_wrapped(..., inner=...)`).
- `lsh`: $T^\dagger\,C^{\rm compressed}_{\rm spinnet}\,T$; in a step the transcoder once at each end.
- `r05-F2-005`, rewired: each `cx(outer wire, target)` of the program is replaced as follows — wire 13 → first mode qubit of the site at corner $c_{00}$; wire 15 → its second mode qubit and, if the site is 3-valent, $q_j$ of its third link; wires 21, 23 → the same at corner $c_{11}$. Valid because the program reads the outer bits only through $j(o_0)\oplus j(o_1)$ and $j(o_4)\oplus j(o_5)$, and the Gauss law at vertex $x$ gives $j_a\oplus j_b=n_{x,0}\oplus n_{x,1}\oplus j_{\rm third}$.

### 3.2 M5 — SKQD (METHODS §11; source arXiv:2501.09702 Eq. 1, Sec. II, Theorem 1; manual Steps 4.2–4.4, 5)
- States $|\psi_c\rangle=S(k\Delta t)|b_{r_i}\rangle$, circuit $c=4i+(k-1)$, $k=1..4$, references $r_i$ in the order of `skqd.krylov.references`, $\Delta t=\pi/W$ of the sector.
- Generator of circuit $c$: `numpy.random.default_rng([seed, shots, c])`.
- Sampling: first use of the generator `draws = rng.multinomial(shots, p)`, $p_b=|\psi_b|^2/\sum_{b'}|\psi_{b'}|^2$ (labels in index order). Unit codecs: codeword of each drawn label. `twelve`: $n_C=\sum_{b\in C}$`draws[b]`; then, classes in ascending order of their smallest label index, `rng.multinomial(n_C, q)` over the strings of the class in ascending key order,
$$q_s=\frac{|A(s)|^2}{\sum_{s'\in C}|A(s')|^2},\qquad A(s)=\sum_{b\in C}\psi_b\,\langle s|{\rm enc}(b)\rangle .$$
- Subspace $B$ = labels decoded with the target sector (`twelve`: overlap rule) ∪ references. Ritz value $E_R$, residual $r_H=\|(H-E_R)\psi_R\|$ with the exact $H$; $E_R\ge E_0$; an exact eigenvalue within $r_H$ of $E_R$; $E_0\in[E_R-r_H,E_R]$ if $r_H<E_1-E_R$. Numerics: $|B|\le4000$ → `skqd.skqd.ritz` (dense); larger → ARPACK `eigsh(k=2, which="SA", tol=1e-10)` on the sparse block, certificates computed the same way (the package's own rule for exact references).
- Grid: shots per circuit $\{10,30,100,300,10^3,3\cdot10^3,10^4,3\cdot10^4,10^5\}$, seeds 20261116..20261120.

### 3.3 M7 — evaluator of the hopping-compression loop (METHODS §14)
- A program builds, for a *case* of a *task* and an angle $\theta$, a circuit on `n_data` data wires plus clean ancillas. Target: $e^{-i\theta h}$ on the local basis states `states` ($h$ Hermitian, given to the program). Error of a circuit, with one global phase $\varphi$:
$$\varepsilon=\max_{s\in{\rm states}}\Big(\big\|U_{\rm circ}|s\rangle|0\rangle-e^{i\varphi}\sum_{s'}[e^{-i\theta h}]_{s's}|s'\rangle|0\rangle\big\|_2+\|\text{part with a dirty ancilla}\|_2+\text{pruning bound}\Big)\le10^{-10}.$$
- Angles $\theta\in(0.37,-0.91,1.7)$; the entangling skeleton must be identical at all of them. Mode `trial`: the first two angles and a subset of cases; mode `full`: all cases, three angles, and for the first angle the embedded lattice term through `fenc.verify.term_error` on the full local cover (both sectors).
- Cost key (CX, $T(10^{-6})$, depth, wires) of the level-0 lowering at $\theta=0.37$, lexicographic.

## 4. Interface (the builder creates everything new here as stubs first — step 4.0)

New or changed code (all under the study folder):
```
src/fenc/params.py              SHOTS -> 9 values (section 3.2); VARIANTS = ("general", "compressed", "m7"); ARCHIVE = {"twelve": "r05-F4-005", "spinnet": "r02-F1-002"}
src/fenc/terms/archive.py       M4   vendored archive entries and programs
src/fenc/terms/{twelve,spinnet,lsh}.py   M4: variant "compressed";  M7: variant "m7"
src/fenc/decoder_stats.py       M5   keyword sector_known
src/fenc/skqd_run.py            M5
src/fenc/compress/{__init__,tasks,evaluate,archive,brief,spec,run_candidate}.py     M7
scripts/m4_counts.py  m5_skqd.py  m6_report.py  m7_counts.py
compress/{specs,programs,ideation,briefs,archive}/      M7 (proposer writes only programs/ and ideation/)
results/{counts,verify,skqd,report}/
```

### 4.1 M4 — `fenc.terms`
```python
terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="compressed") -> TermCircuit
    # kind "plaq": the archive circuit (section 3.1); kind "diag", "hop": the circuit of variant "general", gate for gate
    # meta["variant"] == "compressed"
    # twelve : qubits = [3*pl[k] + i for k in "brtl" for i in range(3)]; wires 0..11 = program data wires, wires 12.. = program
    #          ancillas in order (n_anc = 4, 16 wires); meta["archive_id"] = "r05-F4-005", meta["program_sha256"]
    # spinnet: build_wrapped(Lx, P, theta, g2, inner=(program circuit without outer wires, data 0..7, ancillas));
    #          meta["archive_id"] = "r02-F1-002", meta["program_sha256"], meta["inner_span"] = [start, stop) (instruction
    #          indices of the inner circuit in tc.circuit.data), meta["inner_wires"] = [wire of inner data 0..7, then of the
    #          program's ancillas]  (inner data 0..3 = links b, r, t, l; 4..7 = corner qubits)
    # lsh    : T^dag (spinnet compressed) T; meta["derived"] = True, meta["archive_id"] = None
terms.build_step(name, Lx, theta, g2, m=None, variant="compressed") -> list[TermCircuit]     # lsh: T, spin-network terms, T^dag
terms.twelve.plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r05-F4-005", outer="none") -> TermCircuit
    # outer "none": outer wires removed, ValueError if the program has a gate on one;  "zero": program unchanged, outer wires
    # kept as ancilla wires;  "gauss": outer reads rewired (section 3.1), the read qubits appended to tc.qubits after the 12
terms.archive.entry(encoding, entry_id) -> dict           # the vendored archive JSON + "path"; ValueError on a sha256 mismatch
terms.archive.program_circuit(encoding, entry_id, alpha, beta) -> (QuantumCircuit, n_data, n_outer)
```
Zero-angle `p` / `rz` gates of the archive programs (the four electric phases at $\alpha=0$) may be kept or dropped.

### 4.2 M5 — `fenc.skqd_run`, `fenc.decoder_stats` (replaces plan 002 §4.4)
```python
skqd_run.circuit_rng(seed, shots, c) -> numpy.random.Generator          # default_rng([seed, shots, c])
skqd_run.sample(name, Lx, psi, shots, rng) -> dict[int, int]            # {bit string: count}; ValueError if |sum|psi|^2 - 1| > 1e-9
skqd_run.subspace(name, Lx, counts, twoB, refs) -> (np.ndarray[int64] ascending, info)
    # info = {"shots", "accepted", "rejected": {reason: shots for reason in codec.reasons}, "strings"}
skqd_run.solve(Lx, g2, twoB, indices, m=None) -> dict
    # ER, E0, E1, error, size, dim, recall, captured_weight, false_positives, exact_support_size, rH, weinstein [ER-rH, ER],
    # kato_temple, variational_ok (ER >= E0 - 1e-10), weinstein_contains_E0 (ER - rH <= E0 + 1e-10),
    # gap_assumption_holds (rH < E1 - ER), indices_sha256 (sha256 of the ascending indices as "<i8" bytes);
    # ValueError for an index outside the sector
skqd_run.run_cell(name, Lx, g2, twoB, shots, seed, m=None, keep=False) -> dict
    # solve(...) of the merged sample + name, Lx, g2, m, twoB, shots, seed, n_circuits, shots_total, accepted, rejected, strings;
    # keep=True adds "indices" (np.ndarray); without keep the dict is JSON-serialisable
decoder_stats.single_flip(name, Lx, twoB, sample=None, seed=20261116, sector_known=True) -> dict
    # adds key "sector_known"; False: flips decoded with target_twoB=None, random_acceptance over all sectors
```

### 4.3 M7 — `fenc.compress` and variant `m7`
```python
compress.tasks.TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
compress.tasks.get(task_id) -> task                      # ValueError for an unknown id
    task.id, .encoding, .tol = 1e-10, .eps = 1e-6, .max_wires = 62, .thetas = (0.37, -0.91, 1.7), .aggregate ("max" | "sum")
    task.cases(mode) -> list[case]                       # mode "trial" | "full"
    case.key, case.n_data, case.local() -> (states int64[n], h complex[n, n]), case.context(theta) -> ctx
ctx: .task, .case, .n_data, .theta, .states, .h, .new_builder() -> su2plaq.compress.builder.Builder(n_qubits=n_data),
     .baseline(theta=None) -> the production circuit of the case, lowered to {cx,h,s,sdg,t,tdg,x,z,rz}  (data wires first)
     twelve-hop : .eta (1j | 1 | -1), .wires = {"x0":0,"x1":1,"y0":2,"y1":3,"qmp":4,"qm":5,"qj":6}
     spinnet-hop: .Lx, .link, .support (global qubits; local wire i = support[i]), .roles = {"link": w, "direction": "x"|"y",
                  "x": {"vertex": w, "links": [w..]}, "y": {...}, "between": [[w..] per site strictly between]}
     lsh-transcoder: .kind ("corner" | "interior"), .codes = [(valid site code, flux-form code)]   (conventions of fenc.terms.lsh)
     lsh-diag   : .Lx, .g2, .m, .layout (codec.layout())
compress.evaluate.evaluate_program(path, task_id, mode="trial") -> dict
    # task, mode, program, program_sha256, valid, reason, message, error, cases [{key, error, cx, n_rot, t_fixed, t_eps, depth,
    # qubits}], metrics {cx, t_eps, t_fixed, n_rot, depth, qubits}, key [cx, t_eps, depth, qubits], summary, family, parent,
    # discoveries, wall_s
    # (an archive entry JSON is this dict of the full-mode run plus id, round, provenance)
    # reason: "ok" | "contract" (header, imports, build does not return a Builder) | "build_error" (build raised) |
    #         "gate_set" (BuilderError) | "wires" (data wires != n_data or > 62 wires) | "skeleton" | "inexact"
python -m fenc.compress.run_candidate <program.py> --task <id> [--trial | --full] [--json out.json]     # exit 0 iff valid
python -m fenc.compress.spec --task <id>                 # renders compress/specs/<id>.md from the task object (nothing typed)
python -m fenc.compress.brief --task <id> --round N --family F | --ideation      # writes compress/briefs/<id>/rNN-<F>.md
python -m fenc.compress.archive --task <id> --add <program.py> --round N         # full evaluation -> compress/archive/<id>/entries/rNN-<family>-NNN.json, index.json
terms.build_term(..., variant="m7"), terms.build_step(..., variant="m7")
    # plaquette as "compressed"; hopping / transcoder / lsh diagonal: the best VALID full-mode archive entry of the task if it
    # has fewer CX than the circuit of "compressed", else that circuit; meta["m7"] = None | {"task", "entry", "program"
    # (path relative to the study folder), "program_sha256"}
```
Cases. `twelve-hop`: `eta=i` (trial); `eta=i`, `eta=+1`, `eta=-1` (full); `n_data` 7; `aggregate` max; lattice check on the 2×2 and 2×3 links of that $\eta$ with the CZ layers of METHODS §4 added by the evaluator. `spinnet-hop`: `2x<L>-hop<l>` for the 11 links of 2×2, 2×3 (trial) and the 21 links of the three lattices (full); `aggregate` sum; local problem from `skqd.circuits_ir.localize(model, terms.hop[l], support, codec=DedupCodec)`. `lsh-transcoder`: cases `corner`, `interior`; target = the permutation valid code ↦ flux form (one global phase per case allowed, as `fenc.terms.lsh._profile` checks today); no angle; `aggregate` sum. `lsh-diag`: cases `2x2`, `2x3`, `2x4`; the three "angles" are the triples $(\theta,g^2,m)=(0.37,4,0.75),(-0.91,2,0.375),(1.7,4,0.75)$; target = the diagonal $e^{-i\theta(mM+\frac{g^2}{2}E)}$ on the LSH codewords of the sectors $2B=0,2$; `aggregate` sum. For the two LSH tasks `case.local()` is replaced by `case.target(theta) -> (inputs, outputs, V)` (the same error measure with $V$ in place of $e^{-i\theta h}$).
Program contract (enforced by the vendored `su2plaq.compress.evaluate.load_program`, reused): docstring `SUMMARY: …` + at most 3 `DISCOVERY:` lines; `FAMILY`, `PARENT`; `def build(ctx)`; imports limited to numpy, qiskit, the standard maths modules and `su2plaq.compress.builder`; everything a program needs about the problem comes through `ctx`.

## 5. Milestones and steps

Loop per step: builder → tester (mode `step`) → commit (`git add five_encodings_skqd_v1`, never `git add -A`). Environment as plan 002 §5 (conda `coding`, one thread, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `tools/run-capped`, `tools/pytest-safe` with absolute paths). Test ids are relative to `tests/acceptance/`; `[*]` = every parameter row; "slow" rows run at the milestone gate and whenever the step names them.

### M3 — remainder (plan 002)
Step 3.9 as plan 002. **Gate:** tester `full` on `m1`–`m3` at `fenc-acceptance-v2` (199 tests, 50 slow: the 191 of v1 plus the 8 of `m1/test_ks_reference_v2.py`, which are green on the committed code) → auditor → benchmark → tag `fenc-milestone-3`.

### M4 — compressed circuits of su2qc-encoding on the ladder

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 4.0 | Stubs for everything in §4 that does not exist: `terms.archive`, `terms.twelve.plaquette_archive`, variant `m7` (raises `NotImplementedError`), `skqd_run.circuit_rng`, `solve`, the new signatures of `subspace` / `run_cell`, `single_flip(..., sector_known=False)`, package `fenc.compress` (`tasks.TASKS`, `tasks.get`, `evaluate.evaluate_program`); `fenc.params` (SHOTS, VARIANTS, ARCHIVE) | `pytest --collect-only tests/acceptance` clean (450 tests, 118 slow); every failing test of `m4`, `m5`, `m7` fails with `NotImplementedError` only (today five kinds of missing-name errors occur as well: §6) | none new (`m4/test_helper_selfcheck.py::test_M4_H1_*`, `::test_M4_H2_*[*]`, `::test_M4_H3_*` are green already) |
| 4.1 | `terms.archive` (`entry`, `program_circuit`; sha256 checked) and `twelve` compressed plaquette | ids green | `m4/test_compressed.py::test_M4_C1_compressed_plaquette_exact_on_the_local_cover[2x*-plaq*-twelve]` (2×4 rows slow), `::test_M4_C2_second_angle_and_coupling[*-twelve]`, `::test_M4_C3_negative_controls[twelve]`, `::test_M4_A1_twelve_compressed_is_archive_r05_F4_005[*]`, `::test_M4_F2_plaquette_archive_default_is_the_compressed_variant` |
| 4.2 | `terms.twelve.plaquette_archive` with `outer` = `zero`, `gauss` for `r05-F2-005` | ids green (2×4 rows slow) | `::test_M4_F1_archive_best_r05_F2_005_needs_the_gauss_law_rewiring[*]` |
| 4.3 | `spinnet` compressed plaquette (`build_wrapped(..., inner=...)`, `meta["inner_span"]`, `meta["inner_wires"]`) | ids green; CX 35 / 105 / 175 | `::test_M4_C1_...[2x*-plaq*-spinnet]`, `::test_M4_C2_...[*-spinnet]`, `::test_M4_C3_...[spinnet]`, `::test_M4_A2_spinnet_compressed_is_wrapped_archive_r02_F1_002[*]` |
| 4.4 | `lsh` compressed (derived) | ids green | `::test_M4_C1_...[2x*-plaq*-lsh]`, `::test_M4_C2_...[*-lsh]`, `::test_M4_C3_...[lsh]`, `::test_M4_A3_lsh_compressed_is_a_derived_row[*]` |
| 4.5 | `build_term(kind in diag, hop, variant="compressed")` and `build_step(variant="compressed")` for the three encodings | ids green, slow rows included | `::test_M4_N1_other_terms_are_the_general_circuits[*]`, `::test_M4_N2_step_counts[*]`, `::test_M4_S1_compressed_step_equals_the_package_coarse_state[*]` (9 rows, 3 slow) |
| 4.6 | `scripts/m4_counts.py` → `results/counts/compressed_<enc>_2x<L>.json` (same row format as step 3.9: per term and per step, logical counts, $T(10^{-6})$, CZ all-to-all seeds 7/8/9, depth, wires, ancillas, construction and archive id), `results/verify/compressed_<enc>_2x<L>.json` (**full** local cover of every plaquette, both sectors, both points; step error for every reference, $k=1..4$ at 2×2, 2×3, $k=1$ at 2×4), `results/verify/twelve_r05_F2_005_2x<L>.json` (the three verdicts of step 4.2 with errors and CX), `results/counts/table_variants.json` (general / compressed / package synthesis per encoding and lattice, with the hopping, plaquette, diagonal and transcoder shares of each step) | every error $\le10^{-10}$; `r05-F2-005` `zero` error $\ge10^{-3}$, `gauss` $\le10^{-10}$; CX per step equal to §2 or the difference explained in the tester report | (results only) |
| gate | tester `full` on `m1`–`m4` → auditor → benchmark → tag `fenc-milestone-4` | | all of `m1/`–`m4/` |

### M5 — noiseless SKQD comparison

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 5.1 | `decoder_stats.single_flip(..., sector_known=False)`; `scripts/m2_decoder.py` writes both statistics (new files `results/decoder/<enc>_2x<L>_nosector.json`; the existing files are not rewritten) | ids green; the detected fraction of `twelve` and `lsh` without the sector is reported for all three lattices (expected 1; 2×4 `twelve`: sampled) | `m5/test_decoder_sector.py::test_M5_D1_unit_codecs_without_sector_knowledge[*]`, `::test_M5_D2_twelve_detects_every_flip_without_sector_knowledge[*]` (2×3 slow), `::test_M5_D3_default_is_unchanged[*]` |
| 5.2 | `skqd_run.circuit_rng`, `sample` (unit codecs; `twelve` two-stage, §3.2) | ids green | `m5/test_skqd.py::test_M5_U1_unit_sampler_is_the_package_sampler[*]`, `::test_M5_U2_sampler_input_checks[*]`, `::test_M5_T1_twelve_class_counts_are_the_label_draw[*]` (2×4 slow), `::test_M5_T2_twelve_string_distribution[*]` |
| 5.3 | `subspace`, `solve` (dense route) | ids green | `::test_M5_S1_subspace_is_decoded_labels_and_references[*]`, `::test_M5_S2_rejected_shots_are_counted_not_used[*]`, `::test_M5_V1_whole_sector_gives_the_exact_ground_energy[*]`, `::test_M5_V2_solve_against_an_independent_diagonalisation[*]`, `::test_M5_V3_solve_refuses_indices_outside_the_sector` |
| 5.4 | `run_cell`; sparse route of `solve` for $\vert B\vert>4000$ | ids green, slow rows included; unit test: on one 2×4 subspace with $4000<\vert B\vert<6000$ the sparse and dense routes agree to $10^{-10}$ in $E_R$ and $10^{-8}$ in $r_H$ | `::test_M5_R1_run_cell_spinnet_against_the_package_pipeline[*]` (2 slow), `::test_M5_R2_lsh_and_spinnet_give_the_same_subspace[*]` (1 slow), `::test_M5_R3_twelve_is_coupled_to_the_unit_codecs_at_class_level[*]` (1 slow), `::test_M5_R4_energy_improves_with_shots_at_2x3[*]`, `::test_M5_R5_run_cell_record[*]` |
| 5.5 | `scripts/m5_skqd.py --enc E --lattice L --g2 G [--sector B] [--shots …]` → `results/skqd/<enc>_2x<L>_g<g2>.json`: one record per (sector, shots, seed) from `run_cell`, wall time per record, provenance; a job is one (encoding, lattice, point) and stays below 30 minutes (2×4 at $3\cdot10^4$, $10^5$ shots: split by sector or shots if needed, never drop a grid value silently); `results/skqd/summary.json` (per cell and shots: mean, min, max of error, size, recall over seeds; first grid value with max error $\le10^{-2}$, $10^{-3}$) | 36 cells × 9 shot values × 5 seeds present (1620 records) or the missing ones listed with the measured reason; every record `variational_ok`, zero rejected shots; `spinnet` and `lsh` `indices_sha256` equal record by record; at 2×2 all three equal; numbers of §2 / R002 §b.3 reproduced (unit codecs: exactly, same streams; `twelve`: within the seed range) | (results only) |
| gate | tester `full` on `m1`–`m5` → auditor → benchmark → tag `fenc-milestone-5` | | all of `m1/`–`m5/` |

### M6 — cross-encoding report (no new locked tests)

| Step | Work | Done-check |
|---|---|---|
| 6.1 | `scripts/m6_report.py --out results/report` renders `results/report/five_encodings_report.md`, `tables/*.csv`, `figures/*.pdf` from `results/{models,decoder,counts,verify,skqd}/*.json` only. Order: asked / done / meaning / problems. Tables: (T1) qubits; (T2) decoder strength with and without sector knowledge, the LSH register named next to every LSH number (audit 002 N3), the note that reason splits are not comparable between exhaustive and sampled rows; (T3) gates per term type — diagonal, hopping by link type, plaquette — per encoding and variant: CX, rotations, $T(10^{-6})$, CZ all-to-all (mean and spread over seeds 7/8/9), depth, wires; (T4) per step: totals and the hopping / plaquette / diagonal / transcoder shares; (T5) spin-network package synthesis baseline; (T6) which archive circuits carried over and why (`r05-F4-005`, `r05-F2-005` verdicts, `r02-F1-002`, LSH derived); (T7) SKQD error, subspace size and recall against shots per cell and encoding (mean, min, max over 5 seeds), shots needed for $10^{-2}$ and $10^{-3}$, `twelve` against unit codecs. Figures: error against shots (one panel per lattice and sector, both points), stacked CX per step, subspace size against shots. Every statement about CX is accompanied by the $T(10^{-6})$ number of the same row | `python scripts/m6_report.py --check` re-renders into a temporary folder and finds the committed files identical; a provenance table lists every source JSON with its sha256 and git commit (all `git_dirty_study: false`); the tester greps the report for five numbers chosen by the tester and finds each in a source JSON; no number from a prototype or from this plan appears |
| 6.2 | gate: tester `full` on `m1`–`m5`; auditor reviews the report's claims against the JSON and METHODS; tag `fenc-milestone-6`; coordinator's short report to the owner | |

### M7 — compression loop for the hopping circuits (owner-approved; after M6)

Priorities and budget (proposer runs = one `proposer` agent call; a call writes one program or one ideation file):

| Priority | Task | Baseline key (CX, $T(10^{-6})$, depth, wires), prototype | Share of the step CX | Families × rounds (maximum) | Proposer runs (maximum) |
|---|---|---|---|---|---|
| P1 | `twelve-hop` | (544, 1932, 975, 12) | 86–88 % of the `twelve` step | 4 × 5 | 1 + 20 |
| P2 | `spinnet-hop` | (5596, ≈ 209 760, —, —) summed over 21 links; 2×4 `hop3` alone 1492 CX, 68 368 T | 78–89 % of the `spinnet` step, 63–84 % of the `lsh` step | 4 × 5 | 1 + 20 |
| P3 | `lsh-transcoder` | corner 8 CX + interior 21 CX | 5–19 % of the `lsh` step | 2 × 3 | 1 + 6 |
| P4 | `lsh-diag` | 72 + 168 + 264 CX (through the transcoder) | per-term table only (0 % of a step) | 1 × 2 | 1 + 2 |

Total at most 52 proposer runs; P3 and P4 start only when P1 and P2 have stopped.

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 7.1 | builder: `fenc.compress.tasks` and `evaluate` for `twelve-hop`, `spinnet-hop` (reuse the vendored `Builder`, `load_program`, `skeleton`, lowering; `fenc.sim.apply`, `fenc.verify`, `fenc.counts`); `run_candidate` CLI | ids green | `m7/test_evaluator.py::test_M7_E0_tasks`, `::test_M7_E1_seed_program_is_valid_and_costs_what_production_costs[*]`, `::test_M7_E2_wrong_angle_is_inexact`, `::test_M7_E3_dirty_ancilla_is_inexact`, `::test_M7_E4_gate_outside_the_set_is_refused`, `::test_M7_E5_contract_violations`, `::test_M7_E6_entangling_skeleton_must_not_depend_on_the_angle`, `::test_M7_E7_dont_care_on_invalid_codes_and_identity_padding`, `::test_M7_E8_wrong_number_of_data_wires`, slow `::test_M7_E9_full_mode_on_the_seed[*]` |
| 7.2 | builder: tasks `lsh-transcoder`, `lsh-diag` (unit tests: seed valid; a site map with one gate dropped invalid; a diagonal at the wrong mass invalid); `spec`, `brief`, `archive` modules; seed programs `compress/programs/<task>/seed/000-general.py` (= `ctx.baseline()`); `compress/specs/<task>.md` rendered; seeds evaluated in full mode → `compress/archive/<task>/entries/r00-seed-000.json` | seed keys equal the M3 / M4 counts JSON (544; 5596; 8 + 21; 72 + 168 + 264); every seed valid; spec files contain no hand-typed number (rendered twice, identical) | (unit tests) |
| 7.3 | coordinator: ideation — one proposer run per task with `compress/briefs/<task>/ideation.md` → `compress/ideation/<task>.md` (at most 5 families); coordinator keeps at most the number of families in the table and records the choice in STATUS. The brief links the spec, R002 §c.2 and §c.4, the seed program and its evaluation | ideation files exist; families named `F1`..`F4` | |
| 7.4 | rounds $r=1..$: for each kept family one proposer run (brief: spec, parent = the family's best valid program or the seed, its evaluation JSON, 2–3 other archive entries with keys, the last 5 attempt summaries of the family, all `DISCOVERY:` lines so far). The proposer iterates with `run_candidate --trial` and submits one program; the coordinator runs `python -m fenc.compress.archive --task T --add <program> --round r` (full mode) — valid or not, the entry is archived and the program file is never edited again. Up to 3 proposers in parallel (cores). After each round the tester (mode `step`) checks every **new task best** independently of the evaluator: the locked helpers `conftest.term_error` on the full local cover of the embedded lattice term, 2×2 and 2×3 (and 2×4 for `spinnet-hop`), and recomputes the key with `fenc.counts` | `compress/archive/<task>/index.json` lists every entry with key, validity, family, round, parent; tester report per round names the best key and confirms it | |
| 7.5 | stop a task when (a) two consecutive rounds bring no improvement of its best key in CX or, at equal CX, in $T(10^{-6})$; or (b) its round maximum is reached; or (c) its proposer-run maximum is reached. Stop a family earlier when it has produced two invalid programs in a row | STATUS records the stop reason per task | |
| 7.6 | builder: variant `m7` — for each task whose best valid entry has fewer CX than the present circuit, wire it into `fenc.terms` (the program is loaded from `compress/programs/…` by path and sha256; `twelve-hop`: all three $\eta$ from the same program; `spinnet-hop`: per link, the program's circuit if cheaper than the general one for that link); otherwise `m7` = `compressed` for those terms. `scripts/m7_counts.py` → `results/counts/m7_<enc>_2x<L>.json`, `results/verify/m7_<enc>_2x<L>.json` (as step 4.6); `scripts/m6_report.py --with-m7` adds the `m7` rows and a section on the loop (rounds, families, keys, what the improvements consist of, what failed) | ids green, slow rows included; every verify error $\le10^{-10}$; report re-rendered (`--check` passes) | `m7/test_m7_variant.py::test_M7_W1_m7_term_exact_on_the_local_cover[*]` (90 rows, 42 slow), `::test_M7_W2_m7_terms_at_a_second_angle_and_coupling[*]`, `::test_M7_W3_m7_step_equals_the_package_coarse_state[*]` (3 slow), `::test_M7_W4_m7_is_never_worse_and_names_its_archive_entries[*]` |
| gate | tester `full` on `m1`–`m7` → auditor (evaluator soundness: can an invalid circuit be scored valid?; the adopted circuits; the archive's integrity) → benchmark → tag `fenc-milestone-7` → report to the owner | | all of `tests/acceptance/` |

Rules of the loop. The evaluator and the tasks are frozen at the commit of step 7.2: if a defect is found later, stop the loop, fix through builder + tester, re-evaluate **every** archived program, and say so in the report. The proposer never sees or edits `src/`, `tests/`, `prompts/`, `reports/`. A program that the evaluator calls valid but the tester's locked-helper check rejects is a stop condition (§10). SKQD energies do not depend on the variant (all variants implement the same step exactly), so M5 is not re-run for `m7`.

## 6. Acceptance tests added and changed

**Changed (existing `m1`–`m3` scope):**

| # | File | Change | Why | Effect on currently green tests |
|---|---|---|---|---|
| C1 | `tests/acceptance/conftest.py::apply_term_circuit` (+ new private helper `_dirty_norms`) | the norm of the output with a dirty ancilla is computed after merging entries with equal (column, spectator bits, local output), instead of entry by entry | report 009 item 3: the old value under-reported a coherent leak by up to $\sqrt N$ ($N\le576$ keys) and reported a leak that cancels in the encoded superposition as an error; the new value is the exact norm of what is removed, so "distance + slack" stays a rigorous upper bound (triangle inequality). No tolerance changed | all 199 tests of `m1`–`m3` (50 slow included) pass on the committed code with the change (`scratch/planner/logs/final_m123_full_production.log`: 203 passed in 288 s, the 199 plus the 4 helper self-checks; `m3` alone: `logs/c1_m3_full.log`, 125 passed). For circuits whose ancillas are clean key by key (all M3 circuits, tester 016–018) old and new slack are both the pruning bound |
| C2 | `tests/acceptance/conftest.py` | new helpers after the existing ones: `hamiltonian`, `sector_spectrum`, `string_probabilities`, `circuit_ops`, `same_ops`, `archive_entry`, `archive_circuit`, `step_error`; docstring line | used by `m4`, `m5`, `m7` | none (additions) |
| C3 | new file `tests/acceptance/m1/test_ks_reference_v2.py` | 8 new tests; no existing test edited | audit 001 N4: `K1` and part of `G1` compare `fenc.ks` with the same package call it makes. `R3`: stored first gaps $\Delta_0$ (`derived[...]["D0"]`) at 2×3 and 2×4, both couplings — the only stored check of the second level at 2×4, $g^2=2$; `G2`: groups against operators assembled in the test from the raw term matrices ($mM+\tfrac{g^2}{2}E$, hop$_\ell$, $-W_P/2g^2$); `K2`: coarse states at 2×2 against dense exponentials of those | green on the committed code (8 passed in 8 s) |

No existing test function, parameter list or tolerance of `m1`–`m3` was edited; `pytest.ini` is unchanged. The statement of audit 002 N2 (decoder statistics assume the sector) is handled by METHODS §10 and the new `m5/test_decoder_sector.py`, not by changing `m2`.

**Added:** `m1/test_ks_reference_v2.py` (8), `m4/test_compressed.py` (64, 15 slow), `m4/test_helper_selfcheck.py` (4), `m5/test_skqd.py` (48, 5 slow), `m5/test_decoder_sector.py` (9, 1 slow), `m7/test_evaluator.py` (12, 2 slow), `m7/test_m7_variant.py` (114, 45 slow). Totals: 450 collected (was 191), 118 slow (was 50).

Checked by the planner: (i) on the committed production code, `FENC_SRC` unset: `m1`–`m3` all green including slow; the 8 + 4 tests named above green; of the other 247 new tests the 179 non-slow ones were run and all fail, with `NotImplementedError` or one of five missing-name errors (`fenc.compress`, `run_cell(keep=)`, `single_flip(sector_known=)`, `skqd_run.solve`, `twelve.plaquette_archive`) that step 4.0 turns into `NotImplementedError` (`logs/prod_new_tests_notslow.log`: 179 failed, 4 passed); (ii) on the overlay (`FENC_SRC=scratch/planner/fenc_proto3`): all 251 tests of `m4`, `m5`, `m7` pass, slow included (156 s with `-n 3`; `logs/proto_m4_m5_m7_full.log`). Not prototyped: the tasks `lsh-transcoder` and `lsh-diag`, the archive / brief / spec modules, a non-trivial variant `m7` (the overlay's `m7` equals `compressed`), the sparse route of `solve`, the scripts.

## 7. Tolerances and their justification (T1–T9 of plan 002 unchanged)

| # | Check | Tolerance | Justification |
|---|---|---|---|
| T10 | compressed and `m7` circuits, terms and steps (`m4` C1, C2, S1, F1 rewired; `m7` W1–W3) | $10^{-10}$ on the measure of METHODS §8 (= T7) | same bar and same argument as T7; prototype $\le5\cdot10^{-13}$ (R002 §a). Negative controls $\ge10^{-3}$: prototype 0.014–0.122 (wrong angle, sign), 0.029–0.061 (`r05-F2-005` unrewired); the smallest of them is 14 times the threshold |
| T11 | archive provenance and counts (`m4` A1–A3, N1, N2, F1 CX) | exact (gate lists; integers); gate parameters $10^{-12}$ | the same program built twice with the same floats; counts from the same lowering. Golden values: archive `metrics_raw` (111 CX, 104 fixed T; 31 CX), vendored `UB.json` (294, 54), prototype (9 rotations at $\alpha=0$; 35 / 105 / 175; $111+2n_3$) |
| T12 | helper self-check (`m4` H1–H3) | $10^{-12}$ | amplitudes of modulus $\le1$ through $\le40$ gates, rounding $\sim10^{-16}$ per gate |
| T13 | sampler identities (`m5` U1, T1, R1 index sets, R2, R3 class sets) | exact | the same generator makes the same draw; no floating-point comparison is involved in which labels are drawn except through $p_b$, which both sides compute by the same formula from the same vector |
| T14 | 12-qubit string distribution (`m5` T2) | Pearson chi-square (bins with expected count $<20$ pooled) below the $1-10^{-9}$ quantile of $\chi^2_{\rm dof}$; the incoherent distribution must give at least twice that quantile at 2×3 | a correct sampler exceeds the quantile with probability $\approx10^{-9}$ per test (the $\chi^2$ approximation is good for expected counts $\ge20$); prototype statistics 296–374 for 357 degrees of freedom (quantile 541) at 2×2 and 11 767–12 098 for 11 864 (quantile 12 811) at 2×3 over 4 seeds, i.e. within $\pm2.3$ standard deviations. The incoherent distribution gives 51 090–52 369, 3.8–3.9 times its quantile (13 426); the statistic of a wrong distribution grows linearly with the $10^6$ shots, so the factor 2 leaves a margin of 1.9 |
| T15 | `solve` (`m5` V1, V2, R1) | $E_R$, $E_0$: $10^{-10}$ (differences $2\cdot10^{-10}$); $r_H$ on the whole sector $\le10^{-10}$; $r_H$ against the independent value: $10^{-8}$; captured weight $10^{-9}$; recall: within the range allowed by equal weights at the cut | dense `eigh` of blocks $\le677$: eigenvalues to $\sim10^{-14}$ (T1). Residual of an exact eigenvector: $\|H\|\cdot10^{-16}\cdot\sqrt{\rm dim}\approx10^{-13}$. $r_H$ of a degenerate or near-degenerate lowest Ritz pair depends on the eigenvector chosen; in the tested subspaces $r_H\ge10^{-3}$ or the subspace is the whole sector, and two `eigh` calls differ by $\le10^{-12}$ in the vector (gap $\ge6\cdot10^{-3}$), hence $10^{-8}$ is loose by four orders and still $10^5$ times below any $r_H$ of a wrong subspace. Ground-state weights: eigenvector error $\le\|H\|\cdot10^{-16}/{\rm gap}\approx5\cdot10^{-13}$. Equal weights at the 99.9 % cut (lattice symmetry) make the support set non-unique; the test computes the admissible range instead of a single value |
| T16 | energy against shots at 2×3, $B=0$, $g^2=4$ (`m5` R4) | error in $[0,2\cdot10^{-2}]$ at 100 shots, $[0,2\cdot10^{-4}]$ at $10^4$, ratio $\ge10$, recall $\ge0.99$ at $10^4$, for each of the 5 seeds | golden values with provenance `scratch/planner/proto_m5_grid_2x3_g4.json` (overlay): $3.6$–$4.8\cdot10^{-3}$ and $2.9$–$6.7\cdot10^{-5}$ over the same seeds (per-seed ratios $\ge60$), recall 1.000. For `spinnet` and `lsh` the streams are fully specified, so the production values equal the prototype's; for `twelve` the draw inside a class may differ in the last floating-point digit of $q_s$, so its values are a new sample of the same distribution: the bounds are 4 and 3 times the largest of 5 seeds. A wrong $\Delta t$, a wrong state family or sampling from $|\psi|$ instead of $|\psi|^2$ moves the error by an order of magnitude |
| T17 | evaluator (`m7` E1–E9) | validity threshold $10^{-10}$ (= T7); invalid controls $\ge10^{-3}$; keys exact | the evaluator's measure is that of METHODS §8 on the local problem; seed errors $\le10^{-10}$ (prototype); controls: wrong angle $1.3\theta$ and a CX onto an ancilla change the state at $O(0.1)$–$O(1)$ |
| T18 | decoder statistics without the sector (`m5` D1–D3) | exact integers; fractions exact | counts of bit strings |
| T19 | sparse against dense `solve` (step 5.4, unit test) | $10^{-10}$ in $E_R$, $10^{-8}$ in $r_H$ | ARPACK with `tol=1e-10` stops at residual $\lesssim10^{-10}|E|$; the eigenvalue error is second order in it (Kato–Temple, as T1), so rounding dominates; the residual changes at the level of the stopping residual |

No tolerance may be loosened later without a planner run.

## 8. Do-not-retry list (additions to plan 002 §8)

13. **`r05-F2-005` on the ladder without the rewiring** — error 0.029–0.061 at the study's angles (R002 §a); it is documented, not used.
14. **Ranking the compressed circuits by CX alone** — the spin-network archive circuit has more T gates than the general one (R002 §a.3); every table shows both.
15. **su2qc-encoding's identical-skeleton rule in the M7 evaluator** — the study's own production circuits violate it (16 / 22 / 18 `rz` gates at the three angles, same 544-CX sequence; R002 §c.3); use the entangling-skeleton rule.
16. **The vendored evaluator, oracle or round driver for the hopping tasks** — tied to the single-plaquette encodings; only `Builder`, `load_program`, `skeleton`, lowering and T count are reused.
17. **One shared random generator across the circuits of a cell** — the 12-qubit sampler consumes more draws than the unit codecs, which destroys the class-level coupling after the first circuit; use `default_rng([seed, shots, c])`.
18. **Summing squares before merging equal outputs** when measuring a dirty ancilla (the old locked helper; report 009 item 3).
19. **Dense diagonalisation of subspaces above 4000 states in the grid** — minutes per run at 2×4, $g^2=2$ (R002 §b.3); sparse route.
20. **`pkill -f` with a pattern that matches the calling shell** — kills the caller; stop background jobs by task id.
21. **Testing the interference of the 12-qubit sampler at 2×2** — every class has one label there; use 2×3.

## 9. Lock procedure (`fenc-acceptance-v2`; the standard tools do not fit, plan 002 §9)

To be run by the coordinator from the repository root (stages only study paths; no push). Step 3.9's uncommitted files are not touched.
```
P=five_encodings_skqd_v1
git add -- $P/tests/acceptance $P/prompts/003-compressed-skqd-report-hopping-compression-plan.md \
           $P/reports/research/002-skqd-protocol-and-hopping-compression.md $P/docs/METHODS.md $P/scratch/planner
git commit -m "fenc acceptance: lock fenc-acceptance-v2 - prompts/003 compressed circuits, SKQD, report, hopping compression" \
           -- $P/tests/acceptance $P/prompts/003-compressed-skqd-report-hopping-compression-plan.md \
              $P/reports/research/002-skqd-protocol-and-hopping-compression.md $P/docs/METHODS.md $P/scratch/planner
git tag -a fenc-acceptance-v2 -m "prompts/003-compressed-skqd-report-hopping-compression-plan.md"
```
Check (replaces `acceptance-check`; PASS = both commands print nothing):
```
git diff --name-only fenc-acceptance-v2 -- $P/tests/acceptance $P/pytest.ini
git ls-files --others --exclude-standard -- $P/tests/acceptance
```
From the lock on, testers and gates use `fenc-acceptance-v2` in these two commands. Then: reset the counters in STATUS, set the plan in force to this file, finish step 3.9 and the M3 gate, start step 4.0.

## 10. Risks, stop conditions, open questions

Risks.
- **The loop may find nothing.** The 12-qubit core was already restructured once (1158 → 544 CX) and the spin-network hopping is the package's general synthesis; the planner's ideas (R002 §c.4) are untested. The budget is capped (52 proposer runs) and variant `m7` is defined so that "no improvement" is a valid, reportable outcome.
- **T count against CX.** The cost key is CX first, as the owner specified. A CX-optimal hopping circuit may have many more rotations; the report shows both and the key's second entry penalises it only at equal CX. If the owner prefers another weighting, say so before step 7.3 (Q4).
- **`lsh-transcoder`, `lsh-diag`, the archive / brief / spec modules and the sparse `solve` route were not prototyped.** Their correctness rests on builder unit tests, the tester, and — for anything adopted — the locked `m7/test_m7_variant.py`.
- **Proposer's write folders.** The guard hook allows the proposer `compress/programs/`, `compress/ideation/`, `scratch/` relative to the project root; the loop needs these to resolve inside the study folder. If a proposer write is refused, stop (settings are the owner's).
- **`twelve` R4 bound is statistical** (T16): a correct implementation could in principle land outside 3–4 times the prototype's seed range; if it does, that is a "tolerance believed wrong" stop, not a reason to tune the sampler.
- **2×4, $g^2=2$, large shot values**: subspaces of several thousand states; run time per record measured in step 5.5 before the full grid is launched; the 30-minute rule is per job.
- **The vendored gridsynth cache** (`su2plaq.compress.synth`) writes under `vendor/…/compress/cache/`; the evaluator must use `fenc.counts.t_count` (no vendored disk cache) so that the vendor folder stays untouched (`sha256sum -c SHA256SUMS` in every tester run).
- The package (`../src/skqd`) is imported live; results record its commit (as plan 002).

Stop and ask the owner when: an archive program's sha256 differs from its entry; `r05-F4-005` or `r02-F1-002` fails the local-cover test on any plaquette; `spinnet` and `lsh` subspaces differ for the same seed, or the three encodings differ at 2×2; any record has $E_R<E_0-10^{-10}$ or a rejected noiseless shot; a program is valid for the evaluator but fails the tester's locked-helper check (evaluator unsound); the M7 budget is spent or all tasks have stopped (report, then ask whether to continue); a proposer needs to write outside its folders; any agent believes a locked test or tolerance is wrong; anything outside the study folder or in the vendor folder would have to be edited; a job needs more than 30 minutes or more than the 24 GB slice after re-parametrisation.

Open questions for the owner (the plan runs with the defaults):
- **Q4.** M7 cost key: default (CX, $T(10^{-6})$, depth, wires), CX first, as in the brief. The data show that CX and T rank the circuits differently (spin-network hopping at 2×4: 1492 CX but 68 368 T per term). Say so if T should lead, or if both orderings should be archived (the archive stores all metrics, so a second ranking costs nothing to report).
- **Q5.** Shot grid: default extended by $3\cdot10^4$ and $10^5$ shots per circuit (≈ 1 h more CPU in total). Say so if the 7-value grid of plan 002 should stay.
- **Q6.** M7 budget: default at most 52 proposer runs (21 + 21 + 7 + 3) in the priority order P1–P4. Say so if LSH (P3, P4) should be dropped or the cap changed.
- **Q7.** The M6 report is rendered to `results/report/five_encodings_report.md` (the builder may not write under `reports/`, and `reports/` accepts only numbered files of the five agent kinds). Say so if another location is wanted.

## 11. Expected cost (prototype measurements, one core unless stated)

| Item | Time | Memory |
|---|---|---|
| `m4` tests, all (68, 15 slow), `-n 2` | 79 s (slowest 30 s) | < 4 GB |
| `m5` tests, all (57, 6 slow), `-n 2` | 34 s | < 2 GB |
| `m7` tests, all (126, 47 slow), `-n 3`, with `m4` and `m5` | 156 s for the three folders together (slowest: full-mode seed of `spinnet-hop`, 52 s) | < 4 GB |
| `m1`–`m3` at v2, all (199, 50 slow) | as before (`m3` 76 s; `F1` ≈ 7 min) | < 4 GB |
| `scripts/m4_counts.py` | as step 3.9 for the plaquette rows; whole-step CZ as step 3.9 (same fallback flag) | < 4 GB |
| SKQD record, 2×2 / 2×3 | < 0.5 s | < 1 GB |
| SKQD record, 2×4, $g^2=4$, $B=0$: $10^4$ / $3\cdot10^4$ / $10^5$ shots | 7 s / 34 s / 58 s (`twelve`); 5–8 s / 20 s / 34 s (unit codecs) | < 2 GB |
| SKQD record, 2×4, $g^2=2$, $B=0$, $10^3$ shots (dense route, $\vert B\vert\approx2500$) | 21 s (`twelve`), 12 s (unit); larger shot values: sparse route, to be measured in step 5.5 | < 4 GB |
| full M5 grid (1620 records) | ≈ 2 h in total (estimate: 25 min measured for 2×4 at $g^2=4$; 2×4 at $g^2=2$ not measured beyond $10^3$ shots), in 18 jobs of (encoding, lattice, point), the 2×4 ones split further to stay below 30 min | < 4 GB |
| `run_candidate --trial` (`twelve-hop` / `spinnet-hop`) | 1.4 s / 9 s | < 1 GB |
| `run_candidate --full` (`twelve-hop` / `spinnet-hop`) | < 10 s / 52 s | < 2 GB |
| one proposer run | not measured (su2qc-encoding: minutes to tens of minutes); at most 52 | — |

Nothing needs the cluster or the desktop.
