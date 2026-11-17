# Plan 002 — SKQD on the 2×2, 2×3, 2×4 ladders in the three Kogut–Susskind encodings (detailed plan)

**Date:** 2026-11-16  **Git commit at writing:** `f96408f0` (su2qc-skqd, master)  **Author:** planner
**Plan in force until this file is locked:** `prompts/001-five-encodings-ladder-skqd-plan.md`. **This file replaces it** (plan 001 stays as the record of the approval).
**Trigger:** kickoff of the study, steps 0.2–0.3 of plan 001, after the owner's approval of 2026-11-16 with the scope cut to the three Kogut–Susskind (KS) encodings — 12-qubit (Paulo), spin network, loop–string–hadron (LSH); rishon and fuzzy are dropped (`notes/STATUS.md`, Decisions).
**Read with it:** `reports/research/001-ks-encodings-ladder.md` (R001: every derivation and prototype number), `docs/METHODS.md` (every convention), `tests/acceptance/m1..m3` (the locked definition of correct for milestones 1–3).

All paths are relative to `five_encodings_skqd_v1/` (the *study folder*) unless they start with `../` (the package) or `vendor/` (su2qc-encoding at `0eb4b72`). Jargon is defined once in `docs/METHODS.md`; new words here: *stub* = a function that only raises `NotImplementedError`; *gate* (of a milestone) = the checks that close it; *wrapper* = the gates that adapt a vendored circuit to a ladder plaquette.

---

## 1. Goal

For each encoding $E\in\{$`twelve`, `spinnet`, `lsh`$\}$, lattice $2\times L_x$, $L_x\in\{2,3,4\}$, sector $2B\in\{0,2\}$ and parameter point $(g^2,m)\in\{(4,0.75),(2,0.375)\}$ (package Hamiltonian, $j_{\max}=\tfrac12$, $\Delta t=\pi/W$, term order of `skqd.krylov.term_groups`):

1. the codec (labels ↔ bit strings), its qubit count and decoder strength;
2. exact circuits for every term and for the coarse step, in two variants — *general* (su2qc-encoding's general plaquette circuit) and *compressed* (its archive circuit) — verified against the package's operators and counted (CX, rotations, $T(10^{-6})$, CZ all-to-all at Qiskit level 3 with seeds 7/8/9, depth, qubits);
3. noiseless SKQD energies versus the exact ones as a function of shots;
4. one cross-encoding report generated from JSON.

All three encodings carry the same theory, so every exact energy equals `../data/references.json` to $10^{-10}$.

Out of scope: device noise, QPU runs, new compression loops (optional M7), static charges, rishon and fuzzy.

## 2. What the research settled (R001 §0; nothing here is new)

| | `twelve` | `spinnet` | `lsh` |
|---|---|---|---|
| register | 3 qubits per link (Paulo Eq. 31) + 2 mode qubits per site | 1 bit per link + 1 per vertex = `skqd.codec_dedup.DedupCodec` | Raychowdhury–Stryker sites: corner $(n_l,n_i,n_o)$; interior $(\ell_{12},\ell_{2v},\ell_{v1})+(n_l,n_i,n_o)$ |
| qubits 2×2 / 2×3 / 2×4 | 20 / 33 / 46 | 8 / 13 / 18 | 12 / 24 / 36 |
| one bit string per physical state | no (product of vertex singlets) | yes | yes |
| basis states | the package's labels | the package's labels | the package's labels |
| decoder | `code`, `sector`, `gauss`; **overlap rule** | `flag`, `sector`, `unknown` | `site`, `agl_virtual`, `agl_link`, `sector`, `unknown` |
| plaquette, general | vendored `twelve.build_UB(β)` unchanged (294 CX) | vendored `spinnet.build_UB(−β)` (54 CX) in a wrapper | transcoder + spin network |
| plaquette, compressed | archive `r05-F4-005` at $\alpha=0$ (111 CX, outer-blind) | archive `r02-F1-002` at $\alpha=0$ (31 CX) in the same wrapper | none in the archive (derived row) |
| hopping | new: $e^{-i\theta K}$ on 7 qubits + sign string | package block synthesis | transcoder + spin network |
| diagonal | single-qubit phases | package circuit | transcoder + spin network |

Angle map: group angle $\theta$ ⇒ $\beta=\theta/(2g^2)$ (Paulo's normalisation would give $\theta/g^2$); the electric angle $\tfrac{g^2}{2}\theta$ is part of the package's diagonal group; archive step programs are called with $\alpha=0$.

**Differences from plan 001** (R001 §h): LSH has 12/24/36 qubits (not 12/22/32); the 12-qubit compressed circuit needs no fallback search; the spin-network compressed circuit *does* carry over verbatim inside a wrapper; hopping, not the plaquette, dominates the step count; the lock tools need a substitute (§9).

## 3. Method (equations; conventions in `docs/METHODS.md`)

### 3.1 `twelve`
- $|{\rm enc}(b)\rangle=\bigotimes_{\ell:j_\ell=\frac12}|1\rangle_{q_j(\ell)}\otimes\bigotimes_x|T_x^{(\iota_x)}\rangle$; package index $m_{L/R}=-\tfrac12$ ↦ bit 1, sign $+1$; $+\tfrac12$ ↦ bit 0, sign $-1$; Fock index $c=2n_0+n_1$; JW order $\mu=2x+i$ (METHODS §4).
- **Rule D-overlap** (decoding): a measured string $s$ returns $\{b:\langle s|{\rm enc}(b)\rangle\ne0\}$ with the overlaps; rejected if empty.
- Diagonal: `p(-θ m (-1)^{x_1+x_2})` on both mode qubits, `p(-3 g² θ/8)` on each $q_j$.
- Plaquette: `su2plaq.circuits.twelve.build_UB(θ/(2g²))` on the link qubits $3\ell+i$ of links $(b,r,t,l)$ → vendored data wires 0–11, its 22 ancillas after.
- Hopping: $e^{-i\theta P_{\rm between}K_\ell}=C\,e^{-i\theta K_\ell}\,C$, $C=\prod_{q}{\rm CZ}(q,x_0){\rm CZ}(q,x_1)$ over the mode qubits $q$ of the sites strictly between $x$ and $y$; $K_\ell=-\tfrac{\eta_\ell}{2}\sum_{ab}\psi^{\rm loc\dagger}_{x,a}P_x\,\tilde U_{ab}\,\psi^{\rm loc}_{y,b}+{\rm h.c.}$ on (2 modes of $x$, 2 modes of $y$, 3 link qubits), exact on the 80 valid local codes.

### 3.2 `spinnet`
- Codec = `DedupCodec`. Diagonal and hopping = `skqd.circuits_ir.CircuitFactory(model, g2, m, codec=DedupCodec(...))` (`diag_gates`, `hop_gates`), translated to Qiskit with one-qubit `unitary` gates rewritten as $R_zR_yR_z$.
- Plaquette: $e^{-i\theta H_{{\rm plaq}_P}}=V_P^\dagger\,U_B^{\rm su2qc}(-\theta/2g^2)\,V_P$, $V_P=D_P\,B_P\prod_sR_s$ (recoupling $R_s$, corner bits $B_P$, sign gauge $D_P$; METHODS §5), all three solved from the ladder's own table by `fenc.terms.spinnet_wrap.solve(Lx, P)`; the vendored circuit is inserted gate for gate, unmodified.

### 3.3 `lsh`
- Codec of METHODS §6. Circuits $T^\dagger CT$ with a phase-free transcoder $T$ (valid LSH code ↦ spin-network code on $N_\ell+N_s$ wires, 0 elsewhere).

### 3.4 Verification and counts
- METHODS §8 (local simulation with the vendored sparse simulator, local cover, error measure) and §9 (vendored lowering, pygridsynth, Qiskit level 3).

### 3.5 SKQD
- METHODS §11.

## 4. Interface (the builder creates these as stubs first)

Code layout (all new, under the study folder):

```
src/fenc/__init__.py            puts ../src and vendor/su2qc-encoding-0eb4b72/src on sys.path (fenc.paths.ensure())
src/fenc/paths.py  params.py    roots; LATTICES=(2,3,4); POINTS={4.0:0.75, 2.0:0.375}; SECTORS=(0,2); KMAX=4; SEED=20261116; SHOTS; SEEDS
src/fenc/ks.py                  M1
src/fenc/codecs/{__init__,base,twelve,spinnet,lsh}.py     M2   (fenc.codecs.get_codec, Reject, Decoded)
src/fenc/decoder_stats.py       M2
src/fenc/sim.py                 M3   production twin of tests/acceptance/conftest.py::apply_term_circuit
src/fenc/counts.py              M3
src/fenc/terms/{__init__,twelve,spinnet,spinnet_wrap,lsh,ir_qiskit}.py    M3 (variant "general"), M4 (variant "compressed")
src/fenc/skqd_run.py            M5
scripts/m1_references.py  m2_decoder.py  m3_counts.py  m4_counts.py  m5_skqd.py  m6_report.py
tests/unit/                     builder's unit tests;  tests/acceptance/mN/  locked (planner only)
results/{models,decoder,verify,counts,skqd}/*.json ;  reports/{tests,fixes,audits,benchmarks,research}/NNN-*.md
```

### 4.1 `fenc.ks` (M1)
```python
model(Lx) -> skqd.exact.Model                                   # cached
reference(Lx, g2, twoB, m=None) -> dict                          # keys dim, energies (6 floats), E0, emax, W, dt ; m=None -> POINTS[g2]
group_names(Lx) -> list[str]                                     # ["diag", "hop0", ..., "plaq0", ...]
groups(Lx, g2, m=None) -> list[scipy.sparse matrix]              # = skqd.krylov.term_groups
step(Lx, g2, psi, theta, m=None) -> np.ndarray                   # prod_gamma exp(-i theta H_gamma) psi, first group first
coarse_states(Lx, g2, twoB, m=None, kmax=4) -> (list[int], dict[(ref, k) -> np.ndarray])
full_space_check(Lx=2) -> dict                                   # dim_kernel, sector_dims {2B: n}, max_gauss, max_term_deviation
```
### 4.2 `fenc.codecs`, `fenc.decoder_stats` (M2)
```python
get_codec(name, Lx) -> codec            # name in ("twelve", "spinnet", "lsh"); cached
class Reject(Exception)                 # str(e) is the reason
Decoded(indices: tuple[int, ...], overlaps: tuple[float, ...])      # ascending indices
codec.name, codec.Lx, codec.n_qubits, codec.unit (bool), codec.basis (skqd Basis), codec.reasons (tuple[str])
codec.layout() -> dict
    twelve : {"links": {l: {"qmp": 3l, "qm": 3l+1, "qj": 3l+2}}, "sites": {s: {"modes": [3Nl+2s, 3Nl+2s+1]}}}
    spinnet: {"links": {l: l}, "sites": {s: Nl + s}}
    lsh    : {"sites": {s: {"kind": "corner",   "qubits": {"n_l": o, "n_i": o+1, "n_o": o+2}}  |
                            {"kind": "interior", "qubits": {"l12": o, "l2v": o+1, "lv1": o+2, "n_l": o+3, "n_i": o+4, "n_o": o+5}}}}
codec.encode(k) -> (keys: np.ndarray[int64], amps: np.ndarray[complex128])      # distinct keys; unit codecs: one key, amp 1
codec.decode(key, target_twoB=None) -> Decoded        # raises Reject(reason)
codec.accepts(keys, target_twoB=None) -> np.ndarray[bool]      # vectorised; must handle 2^24 keys in chunks of 2^20
codec.support_count(twoB) -> int
decoder_stats.single_flip(name, Lx, twoB, sample=None, seed=20261116) -> dict
    # keys: n_qubits, dim, n_strings, flips, detected, detected_by {reason: n}, detected_fraction, random_acceptance, sample, seed
```
### 4.3 `fenc.terms`, `fenc.counts`, `fenc.sim` (M3; `variant="compressed"` in M4)
```python
TermCircuit(circuit: qiskit.QuantumCircuit, qubits: list[int], n_anc: int, meta: dict)
    # wires 0..len(qubits)-1 carry the data qubits `qubits` of the codec register; ancilla wires after; ancillas |0> in and out
terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="general") -> TermCircuit     # kind in ("diag","hop","plaq")
terms.build_prepare(name, Lx, basis_index) -> TermCircuit
terms.build_step(name, Lx, theta, g2, m=None, variant="general") -> list[TermCircuit]   # applied in list order
terms.spinnet_wrap.solve(Lx, P) -> dict       # r {site: 2x2}, const, links (Lambda_P), corners, interior; raises if no affine gauge
counts.logical(circuit) -> dict               # cx, n_rot, t_fixed, depth, qubits   (su2plaq.metrics.logical.logical_metrics)
counts.t_count(circuit, eps=1e-6) -> int      # pygridsynth, su2plaq.metrics.cliffordt
counts.cz_all_to_all(circuit, seed) -> dict   # cz, depth, depth_2q
sim.apply(tc, keys, cols, amps, n_cols) -> (keys, cols, amps, slack)
```
Allowed gates: METHODS §3 (the vendored logical basis and macros; no `unitary`, no native `mcx` with ≥ 3 controls). Every local circuit has at most 62 wires.

### 4.4 `fenc.skqd_run` (M5; signatures fixed when `tests/acceptance/m5` is written, §5 M5)
```python
sample(name, Lx, psi, shots, rng) -> dict[int key -> int count]
subspace(name, Lx, counts, twoB, refs) -> (np.ndarray indices, dict rejections)
run_cell(name, Lx, g2, twoB, shots, seed) -> dict     # ER, E0, error, size, recall, rH, weinstein, variational_ok
```

## 5. Milestones and steps

Loop per step: builder → tester (mode `step`) → commit (`git add five_encodings_skqd_v1`, never `git add -A`). Every command: `source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding`, `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1` (importing vendored modules and archive programs otherwise leaves git-ignored `__pycache__` folders inside `vendor/`; the planner's prototype runs left some — `sha256sum -c SHA256SUMS` still passes), `taskset -c 9-17`; anything that may use more than 1 GB through `vendor/su2qc-encoding-0eb4b72/tools/run-capped`; pytest through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 4` **with absolute test paths** (the tool changes directory), e.g.
`taskset -c 9-17 vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 4 -m "not slow" "$PWD/tests/acceptance/m1"`.
Test ids below are relative to `tests/acceptance/`. "slow" tests (marker `slow`) run at the milestone gate and whenever the step names them.

### M1 — KS references through the package (read-only)

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 1.1 | Package skeleton: every function of §4.1–4.3 as a stub raising `NotImplementedError`; `fenc.paths`, `fenc.params` | `pytest --collect-only tests/acceptance` clean (191 tests); `pytest -m "not slow" tests/acceptance` fails only with `NotImplementedError` (`test_M1_R0_stored_cells_present` reads only the package's data and passes at once) | none |
| 1.2 | `fenc.ks`: `model`, `reference`, `group_names`, `groups`, `step`, `coarse_states` (thin wrappers of `skqd.exact`, `skqd.krylov`) | ids green | `m1/test_ks_reference.py::test_M1_R0_stored_cells_present`, `::test_M1_R1_dims_and_energies_equal_references` (8 cells), `::test_M1_R2_second_coupling_point`, `::test_M1_G1_groups_are_the_package_term_groups` (3), `::test_M1_S1_step_equals_dense_product_formula` (2), `::test_M1_K1_coarse_states_are_the_package_family` (3) |
| 1.3 | `fenc.ks.full_space_check` with `skqd.fullspace.FullSpace` | id green (slow: ≈ 7 min, 160 000-dimensional space; run in the background) | slow `m1/test_ks_reference.py::test_M1_F1_full_space_route_at_2x2` |
| 1.4 | `scripts/m1_references.py` → `results/models/ks_references.json`: 12 cells (3 lattices × 2 sectors × 2 points): dim, $E_0..E_5$, $W$, $\Delta t$, difference to the stored value where one exists | file exists with provenance; max difference to `../data/references.json` $\le10^{-10}$ | (results only) |
| gate | tester `full` on m1 → auditor → benchmark → tag `fenc-milestone-1` | | all of `m1/` |

### M2 — codecs and decoder strength

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 2.1 | `spinnet` codec (wraps `DedupCodec`) | ids green | `m2/test_codecs.py::test_M2_C1_qubit_counts[*-spinnet]`, `::test_M2_S1_spinnet_is_the_package_dedup_codec`, `::test_M2_U1_unit_round_trip_and_injective[*-spinnet]` |
| 2.2 | `lsh` codec (METHODS §6) | ids green | `::test_M2_C1_qubit_counts[*-lsh]`, `::test_M2_U1_unit_round_trip_and_injective[*-lsh]`, `::test_M2_L1_lsh_quantum_numbers`, `::test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x2`, slow `::test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x3` |
| 2.3 | `twelve` codec: `layout`, `encode` (METHODS §4) | ids green | `::test_M2_C1_qubit_counts[*-twelve]`, `::test_M2_C2_layouts`, `::test_M2_T1_twelve_vectors_carry_the_hamiltonian` (2×2, 2×3; slow 2×4), `::test_M2_T2_twelve_gram_matrix` |
| 2.4 | `twelve` decoder: `decode` (rule D-overlap), `accepts`, `support_count` | ids green | `::test_M2_T3_twelve_decode_is_the_overlap_rule`, `::test_M2_T4_twelve_support_count`, `::test_M2_T5_twelve_single_flips_are_rejected` |
| 2.5 | `fenc.decoder_stats.single_flip`; `scripts/m2_decoder.py` → `results/decoder/<enc>_2x<L>.json` (exhaustive at 2×2, 2×3; sample 2000 per sector at 2×4) | ids green; JSON per (encoding, lattice) | `::test_M2_D1_spinnet_statistics_equal_gate_ENC_compare`, `::test_M2_D2_exhaustive_single_flip_detection` (2×2; slow 2×3), `::test_M2_D3_sampled_statistics_at_2x4` |
| gate | as M1, tag `fenc-milestone-2` | | all of `m1/`, `m2/` |

### M3 — general circuits per term, step, counts

| Step | Work | Done-check | Acceptance ids turned green |
|---|---|---|---|
| 3.1 | `fenc.sim.apply` and `fenc.counts` | unit tests: `sim.apply` equals `qiskit.quantum_info.Statevector` on random ≤10-qubit circuits with spectators ($\le10^{-12}$); `counts.logical` equals `logical_metrics` | (unit tests; `N1`, `N3` close in 3.8) |
| 3.2 | Diagonal term and reference preparation for `twelve` and `spinnet` | ids green | `m3/test_circuits.py::test_M3_T1_term_exact_on_the_local_cover[2x*-diag0-twelve]`, `[2x*-diag0-spinnet]` (2×2, 2×3; the 2×4 rows are slow and close in 3.8), `::test_M3_P1_reference_preparation[*-twelve]`, `[*-spinnet]` |
| 3.3 | `twelve` plaquette = vendored `build_UB` | ids green | `::test_M3_T1_...[2x*-plaq*-twelve]`, `::test_M3_N2_twelve_plaquette_is_the_vendored_general_circuit` |
| 3.4 | `spinnet` hopping = package block synthesis | ids green | `::test_M3_T1_...[2x*-hop*-spinnet]`, `::test_M3_N3_cz_all_to_all_matches_gate_S2_settings[spinnet]` |
| 3.5 | `spinnet` plaquette wrapper: `spinnet_wrap.solve` + circuit (reference implementation of the idea: `scratch/planner/proto_spinnet_wrap.py`) | ids green; CX per plaquette not above the prototype (58 / 128 / 198 for 0 / 2 / 4 three-valent corners) — a done-check, not a locked test | `::test_M3_T1_...[2x*-plaq*-spinnet]`, `::test_M3_T2_terms_at_a_second_angle_and_coupling[*-spinnet]`, `::test_M3_T3_negative_controls[spinnet]` |
| 3.6a | `twelve` hopping by block synthesis of the 80-code local problem + CZ sign string (prototype: 1158 CX per link, exact to $2\cdot10^{-14}$) | ids green | `::test_M3_T1_...[2x*-hop*-twelve]`, `::test_M3_T2_...[*-twelve]`, `::test_M3_T3_negative_controls[twelve]`, `::test_M3_N3_...[twelve]` |
| 3.6b | `twelve` hopping, structured circuit (R001 §a.6: singlet frame at each end, then pair rotations); adopted only if it passes the same ids with fewer CX; **budget: 2 builder attempts + 1 fixer run, then keep 3.6a and record the outcome** | same ids stay green; CX per link recorded in `results/counts` with the construction name | same as 3.6a |
| 3.7 | `lsh`: transcoder (phase-free on valid codes), all terms as $T^\dagger CT$, reference preparation | unit test: $T\vert {\rm code}\rangle\vert 0\rangle=+\vert {\rm spinnet\ code}\rangle\vert 0\rangle$ for all labels (2×2, 2×3), 4000 sampled at 2×4; ids green | `::test_M3_T1_...[2x*-*-lsh]`, `::test_M3_T2_...[*-lsh]`, `::test_M3_T3_negative_controls[lsh]`, `::test_M3_P1_reference_preparation[*-lsh]`, `::test_M3_N3_...[lsh]` |
| 3.8 | `build_step` for the three encodings (LSH: transcoder once at each end) | ids green, including the slow 2×4 rows | `::test_M3_S1_coarse_step_equals_the_package_coarse_state` (9 rows), `::test_M3_N1_logical_counts_are_the_vendored_lowering` (3), every slow `::test_M3_T1_...[2x4-*]` (42 rows) |
| 3.9 | `scripts/m3_counts.py` → `results/counts/general_<enc>_2x<L>.json` (per term and per step: logical counts, $T(10^{-6})$, CZ all-to-all seeds 7/8/9, depth, qubits, ancillas, construction names) and `results/verify/general_<enc>_2x<L>.json` (**full** local cover of every term, both sectors, both parameter points; step error for every reference, $k=1..4$ at 2×2 and 2×3, $k=1$ at 2×4) | every error $\le10^{-10}$; the spin-network baseline row (package diagonal + hopping + package-synthesised plaquette, `CircuitFactory.coarse_step`) reproduces `ir_gate_counts["2x<L>|dedup|circuit|…"]["cx"]` of `../data/enc_compare/dedup_ir_counts.json` (254 at 2×2); whole-step transpile > 30 min ⇒ per-term sum with the flag `"cz_mode": "sum_of_terms"` | (results only) |
| gate | tester `full` on m1–m3 incl. slow → auditor → benchmark → tag `fenc-milestone-3` → **planner run** (prompts/003: lock `tests/acceptance/m4`, `m5`) | | all of `m1/`, `m2/`, `m3/` |

### M4 — compressed circuits of su2qc-encoding on the ladder (tests locked by prompts/003)

| Step | Work | Done-check (to become locked ids `m4/…`) |
|---|---|---|
| 4.1 | `twelve`, `variant="compressed"`: archive program `compress/programs/twelve/F4/005-sched-heads-under-electric.py` (`r05-F4-005`; sha256 checked against the archive entry), built with `default_spec("twelve","step").with_angles(0, θ/2g²)`, outer wires unconnected | term error $\le10^{-10}$ on the local cover, all plaquettes; 111 CX; no gate on an outer wire |
| 4.2 | `twelve`: verdict on the archive best `r05-F2-005` — (a) outer wires at $\vert 0\rangle$: must **fail** (prototype error 1.15); (b) its reads rewired to the Gauss-law parity $j_{\rm third}\oplus n_{x,0}\oplus n_{x,1}$ at $c_{00}$, $c_{11}$: must pass | both verdicts in `results/verify/compressed_twelve_*.json` |
| 4.3 | `spinnet`, `variant="compressed"`: `compress/programs/spinnet/F1/002-dimer-linear-corner-walk.py` (`r02-F1-002`) at $(0,-θ/2g²)$ inside the wrapper of 3.5 | term error $\le10^{-10}$; inner circuit gate-for-gate the archive program; CX not above 35 / 105 / 175 (prototype) |
| 4.4 | `lsh`, derived row: transcoder ∘ 4.3, labelled "derived, not an archive entry" | term error $\le10^{-10}$ |
| 4.5 | Steps and `scripts/m4_counts.py` → `results/counts/compressed_*.json`, table general vs compressed vs package synthesis | step error $\le10^{-10}$; JSON + table |
| gate | tag `fenc-milestone-4` | |

### M5 — noiseless SKQD comparison (tests locked by prompts/003)

| Step | Work | Done-check (to become locked ids `m5/…`) |
|---|---|---|
| 5.1 | `fenc.skqd_run.sample`: unit codecs (multinomial over labels → `encode`); `twelve` (two-stage exact string sampling, METHODS §11) | 2×2: empirical string frequencies of $10^6$ shots agree with $\vert \langle s\vert \psi\rangle\vert ^2$ from `encode` within $5\sigma$ per string; class marginals exact identity $\sum_{s\in C}p(s)=\sum_{b\in C}\vert \psi_b\vert ^2$ to $10^{-12}$ |
| 5.2 | `subspace` (decode, rule D-overlap, ∪ references) and `run_cell` (`skqd.skqd.ritz`, `certify`, `support_metrics`) | `spinnet` and `lsh` give identical index sets for identical seeds; every decoded shot is accepted (noiseless); $E_R\ge E_0-10^{-10}$; $E_R=E_0$ to $10^{-10}$ when the subspace is the whole sector |
| 5.3 | `scripts/m5_skqd.py`: grid of METHODS §11 for 3 encodings × 3 lattices × 2 sectors × 2 points → `results/skqd/*.json` | JSON complete (7 shot values × 5 seeds per cell); prototype trend reproduced (R001 §a.5) within seed scatter |
| gate | tag `fenc-milestone-5` | |

### M6 — cross-encoding report
`scripts/m6_report.py` renders `reports/` tables and figures from the JSON only: qubits; gates per term and per step (general / compressed / package synthesis); decoder strength; SKQD error versus shots; which compressed circuits survived and why. Report order: asked / done / meaning / problems. Tag `fenc-milestone-6`.

### M7 (optional, owner's approval needed) — compression of the hopping circuits with the `proposer` agent.

## 6. Acceptance tests added (all new; `tests/acceptance/`)

`conftest.py` (paths, independent helpers: `apply_term_circuit`, `column_errors`, `local_cover`, `term_error`), `qubit_ops.py` (independent 12-qubit operators), `m1/test_ks_reference.py` (19 test cases), `m2/test_codecs.py` (47), `m3/test_circuits.py` (125); 191 collected, 50 of them `slow`. `pytest.ini` makes the study folder its own pytest root (the package's `pytest -q tests` at the repository root never sees these, and these never collect `../tests`).

Checked by the planner against a throw-away implementation of §4 (`scratch/planner/fenc_proto/`, run with `FENC_SRC=…`): all M1 and M2 non-slow tests pass (61 passed in 17.6 s with `-n 4`) and so does the slow full-space test (406 s); the M3 tests of `twelve` and `spinnet` pass (54 passed, 21 s), including the negative controls; the LSH circuit tests have no prototype. `FENC_SRC` must be **unset** in every tester and gate run (the pytest header prints the source folder).

## 7. Tolerances and their justification

| # | Check | Tolerance | Justification |
|---|---|---|---|
| T1 | energies vs `../data/references.json` (6 levels), $E_0$ identities | $10^{-10}$ (differences of two energies: $2\cdot10^{-10}$) | the owner's bar. Dense `eigh` (dim ≤ 4000): rounding $\sim10^{-14}$; ARPACK at 2×4 (`tol=1e-10`): residual $r\le7.6\cdot10^{-10}$, eigenvalue error $\le r^2/{\rm gap}\le10^{-16}$ (Kato–Temple, gaps $\ge6\cdot10^{-3}$), so rounding dominates. Measured: $\le5\cdot10^{-14}$ in all cells, same over 4 random start vectors (`scratch/planner/proto_m1_refs.json`) |
| T2 | $W$, $\Delta t$ vs stored | $10^{-6}$, $10^{-8}$ | $E_{\max}$ comes from ARPACK with `tol=1e-8` (relative): bound $2\cdot10^{-7}$ on $W\le27.4$; $\delta\Delta t=\pi\,\delta W/W^2\le10^{-8}$ for $W\ge9.4$. A wrong sector or mass changes $W$ by $O(1)$. Measured $4\cdot10^{-14}$ |
| T3 | `ks.step` vs dense product formula; norm | $10^{-11}$; $10^{-12}$ | `expm_multiply` and dense `expm` are both accurate to a few $10^{-14}$ per factor; ≤ 10 factors at 2×3. A wrong order of two non-commuting groups changes the state by $O(\theta^2)\sim10^{-2}$ |
| T4 | codec bit strings, counts, round trips, golden decoder statistics | exact (integers); fractions $10^{-15}$ | integer arithmetic; golden values of gate ENC_compare (`../data/enc_compare/detect.json`, commit `3e7251e`) |
| T5 | 12-qubit vectors: norm, Gram, overlaps, term intertwining | $10^{-12}$; $G^z$ exactly 0 | amplitudes are products of ≤ 8 vertex-tensor entries, each exact to $\sim10^{-16}$ (`eigh` of ≤ 16×16 blocks); measured $\le1.8\cdot10^{-15}$. $G^z$ is a sum of half-integers (exact in float64). A wrong sign or bit gives $O(1)$ |
| T6 | single-flip detection of `twelve` and `lsh` | exactly 1 | proved for `twelve` (a flip changes $G^z$, the link code, or $2B$); measured exhaustively for both at 2×2 and 2×3 (R001 §a.4, §c.2) |
| T7 | every exact-angle circuit (term, preparation, step) | $10^{-10}$ on the error measure of METHODS §8 | float64 accumulates $\lesssim10^{-13}$–$10^{-12}$ over $\le10^4$ gates (V-METHODS §6: same bar); measured prototypes $10^{-15}$–$10^{-14}$. The smallest effect of a wrong coupling: $\theta\vert k\vert /(2g^2)\ge0.11\cdot\tfrac12/8=7\cdot10^{-3}$ (2×4, $g^2=4$). Negative controls must exceed $10^{-3}$ (expected $\ge10^{-2}$) |
| T8 | 2×4 term tests use a seeded subset of 400 states of the local cover (the full cover has up to 1831) | — | run time of the locked suite. An error that affects a fraction $f$ of the local labels is missed with probability $(1-f)^{400}$: $<10^{-23}$ for a wrong recoupling at one corner ($f\ge\tfrac18$). An error confined to single labels is caught by the full-cover run of step 3.9, which the tester repeats at the gate |
| T9 | gate counts vs the vendored lowering; 12-qubit plaquette 294 CX / 6 rotations / 312 fixed T / 22 ancillas | exact | same function on the same circuit; vendored `results/twelve/UB.json` and `scratch/planner/proto_twelve_plaq.py` |

No tolerance may be loosened later without a planner run.

## 8. Do-not-retry list (tried in the prototypes or known to fail)

1. **Vendored spin-network circuits on a ladder plaquette without the recoupling** — in the package's basis the plaquette is not a matching beyond 2×2 (up to 8 partners at 2×4; `proto_spinnet_structure.py`).
2. **Changing the codec's intertwiner convention** to make plaquettes cheaper — breaks "spin network = `DedupCodec`" and project rule 2; the recoupling lives in the circuit, not in the codec.
3. **Splitting the 12-qubit hopping generator by colour index** — the pieces do not commute in the truncated space ($0.12$; `proto_twelve_hop_split.py`).
4. **`r05-F2-005` with its outer wires unconnected** — error 1.15 (`proto_twelve_plaq.py`); use `r05-F4-005`.
5. **Decoding a 12-qubit string to one label, or diagonalising in the span of raw strings** — R001 §a.5.
6. **CX counts from `QuantumCircuit.count_ops()`** on circuits with macro gates (STATUS, known issue) — use the vendored lowering.
7. **A full state vector** for `twelve` at 2×3 / 2×4 or any circuit with more than 62 wires in one `run_batch` call — simulate locally (METHODS §8).
8. **The Fock index of the `fermions.py` docstring** ($c=n_1+2n_2$) — the matrices give $c=2n_0+n_1$.
9. **A CX-only LSH transcoder** — the corner map is not linear over $\mathbb F_2$ (R001 §c.4).
10. **`fixed` angle mode of `structured_term_gates`** — it is not the exponential.
11. **Calling `~/.claude/bin/acceptance-lock` / `acceptance-check` for this study** — they look for `tests/acceptance` at the top of the git repository (§9).
12. **Relative test paths with `tools/pytest-safe`** — it changes directory into the vendor folder.

## 9. Lock procedure for this study (the standard tools do not fit)

`acceptance-lock` and `acceptance-check` do `cd "$(git rev-parse --show-toplevel)"` and require `tests/acceptance/` there; the repository has none, so both stop with "tests/acceptance/ does not exist". Equivalent, to be run by the coordinator from the repository root (stages only study paths; no push):

```
P=five_encodings_skqd_v1
git add -- $P/tests/acceptance $P/pytest.ini $P/prompts $P/reports/research $P/docs/METHODS.md $P/scratch/planner
git commit -m "fenc acceptance: lock fenc-acceptance-v1 - prompts/002 KS encodings on the ladder" -- $P/tests/acceptance $P/pytest.ini $P/prompts $P/reports/research $P/docs/METHODS.md $P/scratch/planner
git tag -a fenc-acceptance-v1 -m "prompts/002-ks-encodings-ladder-detailed-plan.md"
```
Check (replaces `acceptance-check`; PASS = both commands print nothing):
```
git diff --name-only fenc-acceptance-v1 -- $P/tests/acceptance $P/pytest.ini
git ls-files --others --exclude-standard -- $P/tests/acceptance
```
(`scratch/planner/.gitignore` keeps the 15 MB model cache out.) If the owner prefers a tool, a study-local copy of the two scripts with the paths changed is a coordinator task, not a planner one.

## 10. Risks and stop conditions

Risks.
- **Hopping dominates the gate count** (R001 §h.4): prototype sums of hopping CX per step — spin network 232 / 1480 / 3884; 12-qubit with block synthesis 1158 per link (4632 / 8106 / 11 580) — against plaquette totals of 58–454. With these circuits the general-versus-compressed difference is 1–3 % of a step, and the 12-qubit encoding looks expensive only because its hopping circuit is the generic synthesis. Step 3.6b addresses the 12-qubit case; M7 would address the others. The M6 report must show hopping and plaquette rows separately.
- The wrapper solver assumes that some sign choice makes the table affine. True for all six plaquettes of the three lattices at both parameter points' operators (the table does not depend on $g^2$, $m$); if it fails, that is a stop condition, not a reason for a different gauge search.
- Whole-step Qiskit level-3 transpilation of 12-qubit steps (≈ 12 000 CX) may be slow; step 3.9 has the per-term fallback with a flag.
- The package (`../src/skqd`) is imported live; results record its commit. If `skqd` or `data/references.json` changes during the study, M1 detects a physics change.
- LSH circuit tests were not prototyped (the harness is the validated one).

Stop and ask the owner when: a number of `data/references.json` is not reproduced; `spinnet_wrap.solve` finds no affine gauge or a coupling with $|k|\ne2^{1-n_w/2}$; a compressed archive program is invalid on the ladder with no stated alternative; any agent believes a locked test or tolerance is wrong; step 3.6b's budget is spent (report, keep 3.6a, ask whether to run M7); anything outside the study folder or in the vendor folder would have to be edited; a job needs more than 30 minutes or more than the 24 GB slice after re-parametrisation.

Open questions for the owner (the plan runs with the defaults):
- **Q1.** Second point: default $(g^2,m)=(2,0.375)$ (package line, stored references). The request says $m=0.75$; say so if $(2,0.75)$ is wanted in addition or instead (no stored reference exists there).
- **Q2.** LSH register: default 12/24/36 qubits (Abelian Gauss law of the virtual link kept as a check). The 12/22/32 variant solves it; say so if that is the one to build.
- **Q3.** Hopping circuits are this study's constructions; is an M7 loop on them wanted after M6?

## 11. Expected cost (prototype measurements, one core unless stated)

| Item | Time | Memory |
|---|---|---|
| `skqd.exact.Model` 2×2 / 2×3 / 2×4 | 0.05 s / 0.4 s / 3 s | 0.1 GB |
| M1 + M2 non-slow tests, `-n 4` | 17.6 s | < 2 GB per worker |
| `test_M1_F1_full_space_route_at_2x2` (slow) | 406 s | < 4 GB |
| M3 non-slow tests, `twelve` + `spinnet`, `-n 4` | 21 s | < 1 GB |
| slow M2 + M3 tests of `twelve` and `spinnet` (2×4 terms and step, 2×3 exhaustive scans), `-n 4` | 76 s (33 tests; slowest 28 s) | < 4 GB |
| LSH exhaustive scan of $2^{24}$ codes (vectorised) | ≈ 1 min | < 1 GB |
| spin-network block synthesis of all 2×4 hopping terms | ≈ 2 min | < 1 GB |
| wrapped plaquette, 1500 columns at 2×4 | 6–10 s | < 1 GB |
| SKQD grid, 2×4, both sectors, 3 shot values × 3 seeds × 3 rules | 60 s | < 1 GB |
| full M5 grid (3 × 3 × 2 × 2 cells, 7 × 5 runs) | ≈ 1 h in total, split per lattice | < 2 GB |
| Qiskit level-3 transpile of a 12-qubit 2×4 step | unknown (risk above) | — |

Nothing needs the cluster or the desktop.
