# PLAN-H-vqe -- workstream H: a VQE test at 2x3 and 2x4, without and with device noise

Date 2026-12-02.  Written by the planner (plan only, no production code).  Git commit at writing: b720efca.
Plan in force for the study: `notes/PLAN.md`; running log: `notes/HANDOFF-2026-12-02.md`.  This file adds workstream H
and changes nothing in workstreams A-G.

Owner request (verbatim): "include a test of solving 2x3 and 2x4 with vqe with and without noise".

Words used below, defined once:
- **VQE** (variational quantum eigensolver): prepare a state with a circuit that has free angles, measure its energy,
  let a classical optimiser change the angles until the energy stops going down.
- **Ansatz**: the family of states the circuit can prepare.
- **HVA** (Hamiltonian variational ansatz, arXiv:1507.08969): the circuit is a product of exponentials
  $e^{-i\theta H_\gamma}$ of the pieces $H_\gamma$ of the Hamiltonian itself, with the angles $\theta$ free.
- **Sector**: the gauge-invariant states with a fixed baryon number $B$ (the space SKQD diagonalises in).
- **Fidelity**: $F_0 = |\langle\psi_0|\psi\rangle|^2$, the overlap of the VQE state with the exact ground state $\psi_0$.
- **Trajectory**: one noisy run of a circuit in the existing simulators (one random draw of the faults).
- Energies are in the package's units (hopping coefficient 1; $H = m\,\mathrm{mass} + (g^2/2)\,\mathrm{electric} +
  \sum_l \mathrm{hop}_l - \sum_P W_P/(2g^2)$, `src/skqd/hamiltonian.py Terms.H`), at $g^2 = 4$, $m = 0.75$.
- Labels that are the planner's own (not standard physics terms): "tied", "HPD", "HD", "fixed-symmetry start",
  "partner weight", "clean share".  Each is defined where it first appears.

---------------------------------------------------------------------------------------------------------------------

## 0. What was measured for this plan (planner probes, 6 min 53 s of core 17 in total, limit 10 min)

Everything is under `results/h/probe/` (scripts and their JSON output; seed 20261202; `OMP_NUM_THREADS=1 taskset -c 17`;
core 17 was shared with a running lsh D-queue worker, so the timings are pessimistic, not optimistic).

| probe | command | output |
|---|---|---|
| P0 term structure | `python results/h/probe/p0_structure.py 3` | `p0_structure_2x3.json` |
| P1 noiseless HVA, package layer order | `python results/h/probe/p1_hva_noiseless.py 3 120 1,2,3,4,6 300` | `p1_hva_noiseless_2x3.json` |
| P2 layer order, no-plaquette layers, B=1 start | `python results/h/probe/p2_hva_orders.py <3 or 4> ...` (env `H_PAIRS`, `H_SIGNS`, `H_ONLY`, `H_TAG`) | `p2_hva_orders_2x3.json`, `p2_hva_orders_2x4.json`, `..._B1fixed.json`, `p2_hva_orders_2x4_B1signs.json` |
| P3 noisy trajectory cost | `python results/h/probe/p3_noisy_timing.py <cell> <cid> <L list> <s>` | `p3_noisy_timing_dupflux_classA_2x3.json`, `p3_noisy_timing_dupflux_classA_v2_2x4_run1_L1_L2.json` |

These are feasibility probes (2 to 3 optimiser starts, 150 to 300 iterations).  They fix the design; they are **not** the
H result.  Findings that shape the plan:

1. **Exact numbers** (dense or Lanczos diagonalisation of the sector Hamiltonian, `p2_*.json`):

   | lattice | sector | dimension | $E_0$ | $E_1 - E_0$ |
   |---|---|---|---|---|
   | 2x3 | B=0 | 677 | -5.602600457882 | 2.713998 |
   | 2x3 | B=1 | 426 | -3.826084443124 | 0.024356 |
   | 2x4 | B=0 | 12843 | -7.565214073937 | 2.721616 |
   | 2x4 | B=1 | 8934 | -5.780162900896 | 0.006035 |

   Baryon mass $M_B = E_0(B{=}1) - E_0(B{=}0)$: 1.776516 (2x3, equal to `results/f/physics_E.json`), 1.785051 (2x4).
   **The B=1 ground state has a nearly degenerate partner** (the baryon sits at the left or at the right end of the
   ladder; the two combinations differ by 0.024 at 2x3 and by only 0.006 at 2x4).  This drives section 2.
2. **Every term keeps the state in its sector**: each of the term matrices of `Terms.groups(4, 0.75)` has zero matrix
   elements out of the B=0 and B=1 sectors (`leak_out_of_sector_abs_sum` = 0.0, `p0_structure_2x3.json`).
3. **Term spectra are small sets**: every hop has the eigenvalues {0, ±0.5, ±1}; every plaquette generator
   $-W_P/(2g^2)$ has {0, ±0.0625, ±0.125, ±0.25}; the diagonal group has eigenvalues spaced by 3.  So
   $e^{-i\theta H_\gamma} = \sum_\lambda e^{-i\theta\lambda} P_\lambda$ exactly, with sparse projectors $P_\lambda$
   (residual 4e-14 at 2x3 and 2x4).  Angle periods: $4\pi$ (hop), $32\pi$ (plaquette), $2\pi/3$ (diagonal, up to a
   global phase).
4. **The package's layer order is the wrong order for a VQE.**  With a layer = (diagonal, hops, plaquettes), which is the
   order of the coarse-step circuits, one layer from a basis state gains nothing: $E - E_0$ = 1.1026 and
   $F_0$ = 0.71708, which is exactly the vacuum's own weight (`p1_hva_noiseless_2x3.json`).  Reason: the first
   diagonal exponential is only a phase on a basis state, and a hop exponential alone gives the admixture the wrong
   phase to lower the energy; a diagonal exponential *after* the hops is needed.
5. **Order (hops, plaquettes, diagonal) works** ("HPD", planner's label).  Noiseless $E - E_0$ and $F_0$, one angle per
   kind of term per layer ("tied", planner's label), best of 2 to 3 starts:

   | layers L | 2x3 B=0 | 2x3 B=1 | 2x4 B=0 | 2x4 B=1 |
   |---|---|---|---|---|
   | 1 | 6.93e-2, 0.98171 | 8.58e-2, 0.93637 | 9.84e-2, 0.97463 | not run |
   | 2 | 1.04e-2, 0.99799 | 5.45e-2, 0.96398 | 1.58e-2, 0.99691 | 2.40e-2, 0.99219 |
   | 3 | 1.37e-3, 0.99968 | 3.63e-3, 0.99886 | 2.47e-3, 0.99945 | 5.85e-3, 0.99812 |
   | 4 | 9.23e-4, 0.99978 | 2.86e-3, 0.99907 | not run | 4.69e-3, 0.99845 |
   | 5 | 6.93e-4, 0.99982 | not run | not run | not run |

   (B=1 columns: fixed-symmetry start of section 2, files `*_B1fixed.json`.)  One free angle per term instead of per
   kind helps little: 2x3 B=0 gives 9.79e-3, 9.15e-4, 7.43e-4 at L = 2, 3, 4.
6. **Layers without the plaquette exponentials** ("HD", planner's label: hops, then diagonal) stop improving near
   2e-2: 2x3 B=0 gives 2.35e-2, 1.93e-2, 1.77e-2, 1.68e-2 at L = 2, 3, 4, 5.  They are much cheaper in gates (item 9),
   so they are a candidate under noise, not for the noiseless test.
7. **Different optimiser starts end at different energies** (example 2x3 B=0, L=2: 4.1e-2, 1.04e-2, 4.1e-2).  Several
   starts are required.
8. **B=1 from a single diquark reference fails**: started from reference 57 (2x3, diquark on site 0) the state reaches
   the two lowest states together (weight 0.9876 at L=6) but $F_0 \le 0.492$ and $E - E_0 \ge$ 1.43e-2: it stays a
   baryon localised at one end.  Letting the optimiser choose the mix of the references also fails at 2x4
   ($F_0$ = 0.909 at L=4, `p2_hva_orders_2x4_B1signs.json`): the energy is too flat in that direction.  A start with the
   symmetry built in works (table above; weight on the partner state below 2e-5).
9. **Gates per layer** (two-qubit gates): duplicated-flux class A 871 (2x3) and 1492 (2x4) (`p3_*.json`,
   `results/phase0/inventory.json`); spin-network m7 511 = 20 diagonal + 281 hops + 210 plaquettes (2x3) and
   883 = 32 + 466 + 385 (2x4) (`five_encodings_skqd_v1/results/counts/m7_spinnet_2x3.json`, `..._2x4.json`).
   An HD layer in the spin-network encoding is therefore 301 (2x3) and 498 (2x4).
10. **Noise cost of depth** (stand-in circuit: vacuum preparation + the frozen class A coarse step repeated L times;
    it has the gate count and the sector-wide support of an L-layer HVA, not optimised angles).  $P_0$ is the
    probability that a shot has no fault at all in the device model:

    | lattice | L | two-qubit gates | $P_0$ H2-2 | $P_0$ Helios-1 | s per faulty trajectory (H2-2) | trajectories timed |
    |---|---|---|---|---|---|---|
    | 2x3 | 1 | 871 | 0.3154 | 0.1500 | 0.029 | 171 |
    | 2x3 | 2 | 1742 | 0.0995 | 0.0225 | 0.137 | 37 |
    | 2x3 | 3 | 2613 | 0.0314 | 0.0034 | 0.352 | 17 |
    | 2x3 | 4 | 3484 | 0.0099 | 0.0005 | 0.642 | 8 |
    | 2x4 | 1 | 1492 | 0.1390 | 0.0392 | 0.390 | 24 |
    | 2x4 | 2 | 2984 | 0.0193 | 0.0015 | 9.3 (one trajectory; a second one was still running after 27 s) | 1 |

    A faulty trajectory still leaves part of its weight on valid states of the sector: mean 0.352 (2x3 L=1),
    0.210 (L=2), 0.181 (L=3), 0.364 (2x4 L=1).  So a decoder that keeps only valid sector states does not remove
    most of the damage: at 2x3, L=2, H2-2 the fault-free part is $0.0995/(0.0995 + 0.9005\times 0.210)$ = 0.345 of
    what is kept ("clean share", planner's label; stand-in circuit, 37 trajectories).

Not established by the probes (do not quote as results): the 2x4 noisy cost at $L \ge 2$ (one data point), any timing in
the spin-network encoding for more than one layer, any noisy energy, and whether the per-term circuit builders accept
arbitrary angles exactly (section 6, step H3 checks it).

---------------------------------------------------------------------------------------------------------------------

## 1. Ansatz

**Choice: a Hamiltonian variational ansatz built from the term exponentials the compressed circuits already
implement.**  One layer is

$$U_{\mathrm{layer}}(\alpha,\beta,\gamma) = e^{-i\alpha H_{\mathrm{diag}}}\;\prod_{P} e^{-i\gamma_P H_{\mathrm{plaq},P}}\;\prod_{l} e^{-i\beta_l H_{\mathrm{hop},l}}$$

(rightmost acts first: hops in the package order hop0, hop1, ..., then plaquettes plaq0, ..., then the diagonal group),
with the generators exactly those of `Terms.groups(g2=4, m=0.75)`: $H_{\mathrm{diag}} = m\,\mathrm{mass} +
(g^2/2)\,\mathrm{electric}$, $H_{\mathrm{hop},l} = \mathrm{hop}_l$, $H_{\mathrm{plaq},P} = -W_P/(2g^2)$.  The state is
$|\psi(\theta)\rangle = U_{\mathrm{layer}}(\theta_L)\cdots U_{\mathrm{layer}}(\theta_1)|\mathrm{start}\rangle$.

Why this one:
- **Gauge invariance and baryon number are exact for any angles** (finding 2), so without noise the state never leaves
  the sector, the decoder accepts every shot, and the energy is a true upper bound of $E_0$.  A hardware-efficient
  ansatz (generic rotations and entanglers) would leave the valid states at once in every one of these encodings.
- **No new circuit synthesis for the layers.**  Each factor is one term circuit at a free angle:
  `fenc.terms.build_term(enc, Lx, kind, index, theta, g2, m, variant="m7")` for the m7 encodings, and the per-term
  builders `(P, name, theta, ctx)` of `2x4_compression_using_ai_v1/src/c2x4/family.py` for the duplicated-flux class A
  families.  An HPD layer is the coarse step with the diagonal group moved to the end, so its gate count is that of
  one SKQD circuit (finding 9).
- **It is the standard choice for lattice models and gauge theories** (section 7).
- **The layer order is changed on evidence** (finding 4).  This changes no convention of `su2.py`, `lattice.py`,
  `codec.py`, `reference_sim.py`; the term circuits and their order *inside* the hop and plaquette groups are untouched.

Parameter modes (both run without noise, the first is the default everywhere):
- **tied**: one $\beta$ for all hops, one $\gamma$ for all plaquettes, one $\alpha$ per layer: 3 angles per layer.
- **per term**: 7 hops + 2 plaquettes + 1 diagonal = 10 angles per layer at 2x3; 10 + 3 + 1 = 14 at 2x4.

Layer variants: **HPD** (above) for the noiseless test; **HD** (the same layer without the plaquette factors; 2 angles
per layer when tied) additionally under noise, because it removes 41 % (2x3) to 44 % (2x4) of the two-qubit gates of a
spin-network layer at an energy cost of about 2e-2 (finding 6).

Encodings:
- The noiseless optimisation is **encoding independent**: all exact encodings implement the same sector operators, so
  it is done once in the sector basis (dimension 677 to 12843) and then checked at circuit level.
- Circuits are built and simulated in **duplicated flux** (the package default, class A = operator-exact; the only
  encoding with a fast noisy simulator at 2x4) and in **spin network m7** (the fewest two-qubit gates per layer, so
  the encoding in which a noisy VQE has its best chance; 13 and 18 data qubits + 7 ancillas).
- lsh and twelve are left out: more two-qubit gates per layer than spin network (617 and 786 at 2x3, 1047 and 1141 at
  2x4, `results/phase0/inventory.json`) and a far more expensive noisy simulation, so they add cost without a chance
  of a better VQE result.  They use the same `build_term` interface and can be added later without a redesign.
- Class B circuits (exact on one reference input only) cannot be used: after the first layer the input is not a
  basis state.

---------------------------------------------------------------------------------------------------------------------

## 2. Start state, layers, parameters, optimiser, stopping rule

**Start state, B=0**: the Dirac-sea vacuum `skqd.krylov.dirac_sea(basis)` (reference 25 at 2x3, 102 at 2x4; a single
basis state prepared with X gates, as in the SKQD circuits).  It is the ground state of $H_{\mathrm{diag}}$ and holds
0.717 (2x3) and 0.627 (2x4) of the exact ground state.

**Start state, B=1**: a superposition of the plan's B=1 references, the diquark references
`skqd.krylov.references(basis, 2)` = [57, 29, 27] at 2x3 (diquark on sites 0, 3, 4) and [230, 118, 110, 103] at 2x4
(sites 0, 3, 4, 7), with the lattice symmetry built in ("fixed-symmetry start", planner's label):

$$|\mathrm{start}(a)\rangle = \cos a\,\frac{|r_1\rangle + s\,|r_2\rangle}{\sqrt 2} + \sin a\,|u\rangle ,\qquad
|u\rangle = |r_{\mathrm{mid}}\rangle \ \ (2\mathrm{x}3),\qquad |u\rangle = \frac{|r_3\rangle + s'\,|r_4\rangle}{\sqrt 2}\ \ (2\mathrm{x}4)$$

where $(r_1, r_2)$ is the pair of diquark sites exchanged by the symmetry of the ladder (2x3: mirror $x \to 2-x$,
references 57 and 27; 2x4: rotation by 180 degrees, $(x,y)\to(3-x,1-y)$, references 230 and 103; inner pair 118 and
110), $a$ is one extra variational angle, and the signs $s, s' = \pm 1$ are **not** taken from the exact solution:
every sign pattern is run as its own VQE (2 runs at 2x3, 4 at 2x4) and the lowest energy is the ground-state estimate.
The best run of the opposite $s$ is the estimate of the partner state $E_1$ and is reported with it.  (The probe's
exact amplitudes say the winner must be $s=+1$ at 2x3 and $s=-1, s'=-1$ at 2x4 in the package's basis signs; step H2
checks that the VQE finds this by itself.)  Why not a single reference: finding 8.  The preparation circuit for this
state is new but small (a superposition of 3 or 4 basis states that differ on a few qubits); step H3 builds and
verifies it.  A single-reference run (reference 57, and 230) is kept as a labelled contrast, not as the result.

**Layers**: L = 1, 2, 3, 4, 5, 6 without noise; L = 1, 2, 3 under noise (finding 10: beyond L = 3 fewer than 1 % of
shots are fault-free on either device already at 2x3).

**Parameter counts**: tied HPD $3L$ (B=0) and $3L+1$ (B=1): 3 to 19.  Per-term HPD $10L$ (+1) at 2x3 and $14L$ (+1)
at 2x4: up to 85.  Tied HD $2L$ (+1).

**Optimiser without noise**: scipy `minimize(method="L-BFGS-B", jac=True)` on the exact energy
$E(\theta) = \langle\psi(\theta)|H|\psi(\theta)\rangle$ in the sector basis, with the exact gradient from one forward
and one backward pass (adjoint method; probe check against central differences: 4e-10 to 6e-10).  float64/complex128.
- Starts per (lattice, sector or sign pattern, variant, mode, L): 8 random starts, angles uniform in [-0.5, 0.5],
  $a$ = 0.2, plus for L > 1 one warm start = the best angles of L-1 with the new layer uniform in [-0.05, 0.05].
- Seeds: `numpy.random.default_rng(20261202 + 100000*Lx + 10000*twoB + 1000*variant + 100*L + start)`; every seed is
  written into the result JSON.
- Stopping rule per start: L-BFGS-B convergence (`ftol` = 1e-14, `gtol` = 1e-9) or 1000 iterations (`maxfun` 1300),
  whichever comes first; the flag is recorded.
- Stopping rule per case: accept when the two lowest energies among the starts agree within 1e-5; otherwise run 8
  more random starts once and record `"multistart_agreement": false` if they still disagree.  No further tuning by
  the executor.

**Optimiser under noise** (2x3 only, section 4): SPSA (simultaneous-perturbation stochastic approximation: two energy
evaluations per iteration whatever the number of angles), started from the noiseless optimum.

---------------------------------------------------------------------------------------------------------------------

## 3. Noiseless test (2x3 and 2x4, B=0 and B=1)

Run in the sector basis (`scripts/h_noiseless.py`), then confirm at circuit level in both encodings
(`scripts/h_verify_circuits.py`).  Exact references: `skqd.exact.Model(Lx)` with `tests_justification_verify.eig`
(dense) at 2x3, and `scipy.sparse.linalg.eigsh(k=3, which="SA", tol=1e-11)` at 2x4, as in the probes.

Acceptance tests (each is a field in `results/h/noiseless/summary.json` that a script checks; the tolerances are fixed
here and may only be changed by the planner in writing):

| id | check | tolerance | why this number |
|---|---|---|---|
| V1 | gradient: adjoint against central differences (step 1e-5) on 5 random angle vectors per lattice and sector | max abs difference ≤ 1e-7 | probe 6e-10; 1e-7 is the truncation error scale of the difference formula |
| V2 | term exponentials: projector form against `scipy.sparse.linalg.expm_multiply` on 3 random vectors and 3 angles per term; a layer in package order with all angles = dt against `skqd.krylov.apply_groups` | ≤ 1e-10 | probe residual 4e-14; ties the ansatz to the same operators the SKQD circuits are verified against |
| V3 | variational bound: every optimised energy | $E \ge E_0 - 10^{-9}$ | must hold exactly; a violation is a bug |
| V4 | energy: for each of the 4 (lattice, sector) there is an $L \le 6$ (tied HPD) with $E_{\mathrm{VQE}} - E_0 \le 0.005\,M_B^{\mathrm{exact}}$ | 0.00888 (2x3), 0.00893 (2x4) | half a percent of the baryon mass per sector, so $M_B$ from VQE is within 0.5 % of exact (both errors are positive); the probe reaches 1.4e-3 to 5.8e-3 at L = 3 and fails at L = 2 everywhere, so the check is neither empty nor marginal |
| V5 | fidelity at that L | $F_0 \ge 0.99$; for B=1 also weight on the exact partner state $|\langle\psi_1|\psi\rangle|^2 \le 10^{-3}$ ("partner weight", planner's label) | "solved" must mean the ground state and not its near-degenerate partner; probe: $F_0 \ge$ 0.9981, partner weight ≤ 2e-5 |
| V6 | B=1 sign pattern: the lowest-energy pattern is the one the exact amplitudes have ($s=+1$ at 2x3; $s=-1, s'=-1$ at 2x4) | exact match | shows the VQE finds the right symmetry without being told |
| V7 | reproducibility: a second run with the same seeds | energies identical to 1e-12 | fixed seeds |
| V8 | circuit level (dupflux and spin network; both lattices; both sectors; the V4 angles): the encoded L-layer circuit, run noiselessly on the sparse simulator, has weight ≥ 1 - 1e-10 on the valid states of the sector with ancillas zero, fidelity ≥ 1 - 1e-9 with the sector-basis state, and the same energy to 1e-9 | as stated | the same level the SKQD circuits are held to (`results/phase0/inventory.json` noiseless checks: 1 - 2e-14) |

Reported, not pass/fail (the report must print them):
- the smallest L at which VQE matches the noiseless SKQD error on the same sector, 1.171e-3 (B=0) and 1.522e-3 (B=1)
  at 2x3 (`results/f/physics_E.json`, datasets `noiseless|B=0`, `noiseless|B=1`); probe expectation L = 3 for B=0;
- $E - E_0$ and $F_0$ against L for tied and per-term HPD, tied HD, and the package order (the last shows finding 4);
- $M_B^{\mathrm{VQE}}$ and the partner-state estimate $E_1^{\mathrm{VQE}} - E_1$;
- the single-reference B=1 contrast run;
- two-qubit gates of the circuit at each L in both encodings.

If V4 or V5 fails at L ≤ 6 after the second batch of starts: stop and return to the planner.  Do not loosen V4/V5,
do not raise L, do not add starts beyond the rule.

---------------------------------------------------------------------------------------------------------------------

## 4. Noisy test

**What is fixed**: devices `quantinuum_h2_2` and `quantinuum_helios_1` (the two devices of `results/f/physics_E.json`;
noise specification `data/device_specs_2026-11-28.json` through
`2x4_compression_using_ai_v1/noise/src/noise_models.py`, its sha256 written into every result as `src/a_chunk.py`
does); IR-level device noise; engines unchanged: `src/a_engine.FastEngine` for duplicated flux, and for spin network
whichever of `FastEngine` and `src/d_block.BlockEngine` step H4 measures as faster.

**How the noisy energy is evaluated (recommended: exact expectation per trajectory).**  `FastEngine.trajectory(faults)`
returns the final state $|\psi_t\rangle$ of a faulty run as a sparse vector.  Let $\Pi$ be the projector on the valid
states of the sector (codewords of sector B, ancillas zero) -- the set the SKQD decoder accepts.  Per trajectory
compute $w_t = \langle\psi_t|\Pi|\psi_t\rangle$ and $e_t = \langle\psi_t|\Pi H \Pi|\psi_t\rangle$.  Fault-free shots
need no simulation: they have $w = 1$ and $e = E_{\mathrm{clean}}$ (the noiseless energy at these angles) and occur
with the exactly known probability $P_0$ (`FastEngine.P0`).  With $N_f$ faulty trajectories drawn from the model
conditioned on at least one fault (`sample_faults_given_one`, the campaign's own rule):

$$Y = P_0 + (1-P_0)\,\overline{w},\qquad
E_{\mathrm{PS}} = \frac{P_0\,E_{\mathrm{clean}} + (1-P_0)\,\overline{e}}{Y}$$

$Y$ is the fraction of shots a decoder keeps (yield) and $E_{\mathrm{PS}}$ the energy of the kept shots (post-selected
energy: the VQE counterpart of SKQD's "reject what does not decode").  Standard error of $E_{\mathrm{PS}}$: bootstrap
over the trajectories (200 resamples, seed recorded).  Splitting the average into a fault-free part known exactly
and a sampled faulty part is ordinary stratified sampling.

What this estimator **leaves out, in VQE's favour**: (i) the circuits that would rotate each hop and plaquette term
into a measurable basis on hardware -- no such circuit exists in this repository -- and the noise they would add;
(ii) readout errors; (iii) shot noise.  It is therefore an optimistic bound for a hardware VQE and must be labelled
so in every table.  Shot noise is added back by computation, not by guess: group the terms into sets that commute
(diagonal group; hops on links that share no site; plaquettes that share no link; step H4 checks every commutator
to 1e-12), compute for each set $s$ the variance $\sigma_s^2 = \langle H_s^2\rangle - \langle H_s\rangle^2$ in the
post-selected state from the same trajectories, and report

$$\sigma_{\mathrm{shot}}(N) = \sqrt{\sum_s \frac{\sigma_s^2}{(N/n_{\mathrm{sets}})\,Y}}$$

for $N$ = the total shots of the SKQD plan of the same sector and device (2x3: 28800 and 32400 on H2-2, 57600 and
66600 on Helios-1; `plan_total_shots` in `results/f/physics_E.json`), so the comparison is at equal shots for **one**
energy evaluation.

**Shot-based cross-check (2x3 only, one cell)**: duplicated flux, H2-2, B=0, HPD, L=2, 28800 shots: every shot is one
trajectory; the diagonal set is read from the engine's sampled bit string with the device readout flips and the
campaign decoder (fully hardware-like); the other sets are sampled from $\Pi|\psi_t\rangle$ in the exact eigenbasis of
the set (dense 677 x 677, ideal rotation).  It must agree with $E_{\mathrm{PS}}$ within 3 $\sigma_{\mathrm{shot}}$
(check N6).  A literal shot-based run of every cell is not planned: at 2x3 in duplicated flux it would cost about
41 core-hours against 7.4 for the stratified estimator (same arithmetic as section 5) and adds no information once
N6 holds.

**Which parameters under noise (recommendation: both, but the second at 2x3 only)**:
1. *Re-evaluate the noiseless optimum under noise* -- every cell: lattice in (2x3, 2x4), sector in (B=0, B=1), device
   in (H2-2, Helios-1), variant in (HPD, HD), L in (1, 2, 3), tied angles, encodings as in the table below.  The
   quantity of interest is the best L: more layers lower the noiseless energy and raise the noise damage.
2. *Optimise under noise* -- 2x3, duplicated flux, tied, both sectors, both devices, at the L that item 1 finds best:
   SPSA, 100 iterations, gains $a_k = 0.05/(k+1)^{0.602}$, $c_k = 0.05/(k+1)^{0.101}$, 500 faulty trajectories per
   evaluation with the same trajectory seed in both evaluations of an iteration, seed 20261202 + cell index, start =
   noiseless optimum; the final angles are re-evaluated with fresh trajectories (the $N_f$ of the table) and that
   number is the one reported.  Gate lists are never pruned according to the angles, so the optimiser cannot make the
   circuit shorter; depth is changed only through L and the HD variant.
   Not at 2x4: one energy evaluation there already costs hours (section 5).

| encoding | lattice | L | $N_f$ (faulty trajectories per cell) | where |
|---|---|---|---|---|
| duplicated flux class A | 2x3 | 1, 2, 3 | 8000 | desktop |
| spin network m7 | 2x3 | 1, 2, 3 | 2000 | desktop |
| duplicated flux class A v2 | 2x4 | 1 | 2000 | desktop |
| duplicated flux class A v2 | 2x4 | 2 | 400 | Perlmutter |
| duplicated flux class A v2 | 2x4 | 3 | 400 | Perlmutter, only if owner decision D5 allows |
| spin network m7 | 2x4 | 1, 2 | 400 | Perlmutter, optional (owner decision D3) |

Validity checks of the noisy machinery (pass/fail; the physics outcome itself is a result, not a pass/fail):

| id | check | tolerance |
|---|---|---|
| N1 | with every fault probability set to zero the estimator returns the noiseless energy and $Y = 1$ | 1e-9 |
| N2 | stratified estimator against plain sampling of all shots with the unmodified base engine (`traj_sparse.Engine`), 2x3 dupflux, H2-2, B=0, HPD L=1, 20000 shots | within 3 combined standard errors, for $Y$ and for $E_{\mathrm{PS}}$ |
| N3 | fault-free fraction observed in N2 against `FastEngine.P0` | within 3 binomial standard errors |
| N4 | standard error of $E_{\mathrm{PS}}$ | ≤ 0.05 at 2x3, ≤ 0.2 at 2x4; if not met, double $N_f$ once and flag the cell |
| N5 | $E_{\mathrm{PS}} \ge E_0 - 3$ standard errors (a state inside the sector cannot lie below $E_0$) | as stated |
| N6 | shot-based cross-check cell against $E_{\mathrm{PS}}$ | within 3 $\sigma_{\mathrm{shot}}$ |
| N7 | noise specification sha256 equal to the one in the SKQD sample metadata of the same device | identical |

**Comparison with noisy SKQD** (`scripts/h_compare.py`, all SKQD numbers read from `results/f/physics_E.json`, none
typed): one row per (sector, device) at 2x3 with: SKQD $E_R - E_0$ (point value and bootstrap mean ± sd; point values
today: H2-2 3.05e-4 (B=0) and 5.25e-4 (B=1); Helios-1 9.05e-5 and 2.24e-4; noiseless 1.17e-3 and 1.52e-3), SKQD shots
and accepted shots, two-qubit gates of one SKQD circuit (871); and for VQE in each encoding: best (variant, L),
noiseless $E - E_0$ there, $E_{\mathrm{PS}} - E_0$ ± standard error, $Y$, $P_0$, two-qubit gates,
$\sigma_{\mathrm{shot}}$ at the SKQD shot count, and the result of the noise-aware optimisation.  At 2x4 the same VQE
columns against the exact $E_0$ only: **there is no 2x4 SKQD energy file in `results/f/`** (owner decision D7).

Stated in advance as a prediction to be tested, not as a result: on both devices and both sectors at 2x3 the
post-selected VQE energy error will be more than 10 times the SKQD error, because SKQD needs one layer per circuit
($P_0$ = 0.315 on H2-2) and uses noise-damaged shots only as candidate basis states, while a VQE needs L ≥ 3 for 1e-3
($P_0$ = 0.031) and every kept faulty shot shifts its energy directly.

---------------------------------------------------------------------------------------------------------------------

## 5. Cost

Measured inputs: energy + gradient at L=2 with one angle per term takes 2.1 ms (2x3 B=0), 1.6 ms (2x3 B=1), 41 ms
(2x4 B=0), 29 ms (2x4 B=1) (`p2_*.json`); model build 0.9 s (2x3), 6.0 s (2x4); noisy trajectory times in finding 10.
Everything else in the table is arithmetic on these, or is marked "assumed".

| item | basis of the figure | desktop core-hours |
|---|---|---|
| noiseless, 2x3 (3 cases x 3 combinations of variant and mode, L = 1..6, 9 starts, at most 1300 evaluations each; a second batch of starts at most doubles it) | upper bound 9 x 1300 x 1.05 ms per layer x 21 layers (1 + 2 + ... + 6) per case and combination | ≤ 0.8 |
| noiseless, 2x4 (B=0 and 4 B=1 sign patterns, same) | upper bound 1.4 h (B=0) and 1.0 h (B=1) per combination | ≤ 16; about 4 if the iteration counts are those of the probe (11 to 170) |
| circuits and V8, term checks | assumed (not measured) | 1 to 3 |
| noisy 2x3 dupflux, 8000 faulty trajectories, L = 1..3, HPD + HD (HD taken as 0.6 of HPD), 2 sectors, 2 devices | 8000 x (0.029 + 0.137 + 0.352) s x 4 x 1.6; Helios-1 per-trajectory time assumed equal to H2-2 | 7.4 |
| checks N2 and N6 | 20000 x 0.029 s; 28800 x 0.90 x 0.137 s | 1.2 |
| noisy 2x3 spin network, 2000 faulty trajectories | assumed 6.7 x the dupflux time per trajectory (ratio of the one-step times 0.0852 / 0.0127 s per shot in `results/phase0/timing.json`); step H4 measures it | about 12 |
| noise-aware optimisation, 2x3 dupflux, 4 cells | 100 x 2 x 500 x 0.137 s per cell if L = 2 (0.8 h per cell if L = 1) | about 15 |
| noisy 2x4 dupflux L = 1, 2000 faulty trajectories, 8 cells | 2000 x 0.39 s x 4 x 1.6 | 1.4 |
| **desktop total** | | **about 44 expected, about 57 at the upper bounds** |

Wall time: about 11 to 14 h on 4 cores, 5 to 6 h on 9 cores.  Memory was **not** measured by the probes.  For scale:
the one-step class A campaign job at 2x4 peaked at 187 MiB (`peak_rss_MiB`, `results/phase0/timing.json`), and the
largest trajectory support seen in the probes was 114124 strings (2x4, L=2, one trajectory); step H4 records the peak
memory of every cell.

Desktop rules for every H job (from the handoff of 2026-12-02):
- cores 9-17 only while an su2qc-encoding session runs, never 18-19; those nine cores are **busy with the lsh D queue
  today**, so H starts when the coordinator frees cores (lower the D worker count in
  `results/d/queue/logs/queue.ctl`) or when that queue ends.  The noiseless stage needs 2 cores; the noisy stage 4.
- one thread per process (`OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1`), parallel over cells;
- every multi-process run inside its own user scope with a memory cap that kills only the job:
  `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue -- taskset -c <cores> ...`
  (31 GiB RAM, other programs use about 12 GiB);
- chunked output written atomically (tmp + `os.replace`), a rerun skips finished chunks, stop flag as in `d_queue.py`.

**Must go to Perlmutter** (through the skqd-auto autopilot only; agents never log in): every noisy cell at 2x4 with
L ≥ 2.  The only timing is one trajectory of 9.3 s and one that had not finished after 27 s; at an *assumed* 20 to
40 s per trajectory the L=2 cells need 400 x (20 to 40) s x 4 x 1.6 = 14 to 28 desktop core-hours, and L=3 is
unmeasured.  Procedure: step H6 builds a parts file and a proposed request entry; a canary chunk run on the desktop
and on Perlmutter must be bit-for-bit identical (as `perlmutter/bitcheck/` does for D); the canary's measured rate
replaces the assumption before the main request is enabled; the owner enables it.  Node-hours are quoted only after
the canary (the last prediction made without one was off by a factor 2.1: 1.9 predicted, 3.98 used).

---------------------------------------------------------------------------------------------------------------------

## 6. Builder steps

Rules for every agent on H:
- Orient with graphify first (`graphify query "<question>"`, `graphify explain "<symbol>"`,
  `graphify affected "<symbol>"` at the repository root) before grepping or reading many files; run
  `graphify update .` after changing code.  The graph is navigation, never evidence.
- H writes only: `src/h_*.py`, `scripts/h_*.py`, `tests_h/`, `results/h/`, `perlmutter/parts/h_*`, and the report.
  Everything else is read-only, including `src/skqd/`, `five_encodings_skqd_v1/`, `2x4_compression_using_ai_v1/`,
  the A-G files, `perlmutter/auto/requests.json` (the coordinator applies H's proposed entry) and
  `~/Projects/su2qc-encoding`.
- No number typed into a report: the report is generated from `results/h/**/*.json`.  Every JSON carries git commit,
  command, seeds, machine, cores, wall time.  No expected value hard-coded in source.  No exception swallowed in
  numerical code.  No tolerance of sections 3 and 4 changed by anyone but the planner.
- Agents: implementation steps = executor (Opus, high); queue and timing runs = runner (Sonnet); report formatting =
  scribe (Haiku); independent check H9 = tester.  The planner is called back only by the escalation rules below.

| step | what | files | done-check (script-checkable) | budget |
|---|---|---|---|---|
| H1 | Sector-basis HVA engine: term projectors, layer orders HPD / HD / package, tied and per-term maps, start states of section 2, energy and adjoint gradient | `src/h_ansatz.py`, `tests_h/test_h_ansatz.py`, `tests_h/run_tests.sh` | V1, V2 pass at 2x3 and 2x4; for the cases the probe ran (tied HPD, L ≤ 3) the engine's best energy is not above the probe's by more than 1e-6 (probe values read from `results/h/probe/*.json`, not typed); tests under 2 min on one core | 0.5 day |
| H2 | Noiseless optimisation of every case of sections 2 and 3 | `scripts/h_noiseless.py` -> `results/h/noiseless/<lattice>_<case>_<variant>_<mode>.json`, `results/h/noiseless/summary.json` | `summary.json` has `"status": "PASS"` with V3-V7 each PASS; exit code 0 only then | ≤ 17 core-hours |
| H3 | Encoded circuits: per-term circuits at a free angle for dupflux class A (2x3, 2x4 v2) and spin network m7; B=1 start preparation; L-layer assembly; IR for the engines (`scripts/p0_common.qiskit_to_ir`, in-order IR for m7 as `a_common.ir_inorder`; note `m3_counts.assemble` changes its input in place, `reports/011-lsh-cache-mismatch.md`) | `src/h_circuits.py`, `scripts/h_verify_circuits.py` -> `results/h/circuits/verify.json`, `results/h/circuits/gate_counts.json` | each term circuit equals $e^{-i\theta H_\gamma}$ on the valid states at 5 seeded random angles: all valid states at 2x3, 500 seeded random valid states per sector at 2x4, max deviation ≤ 1e-9; start-state circuit exact to 1e-12; V8 PASS; per-term two-qubit counts recorded for both encodings | 1 day, ≤ 3 core-hours |
| H4 | Noisy estimator and its validity: stratified $E_{\mathrm{PS}}$, $Y$, bootstrap, commuting sets and $\sigma_{\mathrm{shot}}$; then a timing pass, 60 s on one core for every (encoding, lattice, variant, L) cell of the section 4 table, both engines for spin network | `src/h_noisy.py`, `scripts/h_noisy_eval.py`, `tests_h/test_h_noisy.py` -> `results/h/noisy/validity.json`, `results/h/noisy/timing.json` | N1, N2, N3 PASS; `timing.json` holds measured s per trajectory (with the number of trajectories timed) and peak memory for every cell, and a field `where` = desktop if the cell's predicted cost is ≤ 6 core-hours, else perlmutter | 1 day, ≤ 4 core-hours |
| H5 | Desktop noisy runs (cells with `where` = desktop), chunked and resumable, inside the capped scope of section 5 | `scripts/h_queue.py` -> `results/h/noisy/cells/<encoding>/<lattice>/<device>/<sector>_<variant>_L<L>.json` | every desktop cell present with N4, N5, N7 PASS or flagged; N6 PASS | about 22 core-hours |
| H6 | Perlmutter package for the remaining cells: parts file, desktop canary, proposed request entry (`enabled: false`) | `perlmutter/parts/h_vqe_*.json`, `results/h/perlmutter/request_entry.json`, `results/h/perlmutter/canary.json` | canary chunk reproducible bit for bit on the desktop twice; entry validates against the schema of `perlmutter/auto/requests.json`; nothing submitted by an agent | 0.5 day |
| H7 | Noise-aware optimisation, 2x3 dupflux (section 4, item 2) | `scripts/h_noisy_opt.py` -> `results/h/opt/<device>_<sector>.json` | 100 iterations logged with both evaluations per iteration; final re-evaluation present with N4, N5 PASS | about 15 core-hours |
| H8 | Comparison and report | `scripts/h_compare.py` -> `results/h/compare/vqe_vs_skqd.json`; report path from `~/.claude/bin/next-num noisy_encodings_skqd_v1/reports vqe` (expected `reports/012-vqe.md`), generated by `scripts/h_report.py` | every number in the report is found in a JSON under `results/h/` or in `results/f/physics_E.json` (the generator fails otherwise); the report states "optimistic for VQE" next to every noisy VQE number; title, date, git commit, plan in force, links | 0.5 day |
| H9 | Independent check | tester, own scratch under `results/h/tester/` | the V4 energies recomputed from the stored angles with `scipy.sparse.linalg.expm_multiply` (no projector code) agree to 1e-9; one noisy cell rerun with another seed agrees within 3 combined standard errors; JSON provenance complete | 0.5 day |

Order: H1 -> H2 -> H3 -> H4 -> (H5, H6 in parallel) -> H7 -> H8 -> H9.  H1 and H2 need no circuit and can start as soon
as 2 cores are free.

Escalation (stop, write the failure into `results/h/BLOCKED.json`, return to the planner; do not work around):
- V4, V5 or V6 fails after the second batch of starts;
- a per-term circuit is not exact at a free angle (the frozen dupflux families were verified at $\theta = k\,dt$ only;
  if a builder does not generalise, the fallback -- the package's own exact structured circuits, more gates -- changes
  the noisy result and is the planner's and owner's choice, not the executor's);
- N1, N2, N3 or N6 fails;
- V8 fails (the ansatz circuit leaves the sector without noise: a bug by construction);
- a desktop cell exceeds 6 core-hours or any job exceeds its memory cap twice.

---------------------------------------------------------------------------------------------------------------------

## 7. Literature

The arXiv identifiers below are from the planner's memory; this session had no web access.  **Verify each identifier
against arXiv before it is cited in a report** (step H8).

- VQE on SU(2) lattice gauge theory and close relatives: arXiv:2102.08920 (Atas et al., SU(2) hadrons on a quantum
  computer via a variational approach: baryon and meson masses in one dimension, gauge fields eliminated -- the
  nearest published analogue of this test); arXiv:1908.06935 (Klco, Stryker, Savage, SU(2) gauge theory in one
  dimension on digital hardware); arXiv:2207.03473 (Atas et al., one-dimensional SU(3) with tetraquarks and
  pentaquarks); arXiv:2103.08661 and arXiv:2205.09247 (Rahman, Lewis, Mendicelli, Powell, SU(2) plaquettes on hardware).
- VQE on other lattice gauge theories: arXiv:1810.03421 (Kokail et al., Schwinger model on 20 ions);
  arXiv:1803.03326 (Klco et al.); arXiv:2008.09252 (Paulson et al., two-dimensional U(1), VQE protocol);
  arXiv:2308.04481 (Farrell et al., scalable variational vacuum preparation, 100 qubits); arXiv:2112.11787 (Lumia et
  al., two-dimensional Z2).
- Gauge-invariant and symmetry-preserving circuits: arXiv:2102.05044 (Mazzola et al., gauge-invariant circuits for
  U(1) and Yang-Mills).
- Hamiltonian variational ansatz: arXiv:1507.08969 (Wecker, Hastings, Troyer, the origin); arXiv:1803.00026 (Ho, Hsieh);
  arXiv:2008.02941 (Wiersema et al., optimisation landscape of the HVA); arXiv:1411.4028 (Farhi, Goldstone, Gutmann,
  the alternating-operator form).
- VQE in general: arXiv:1304.3061 (Peruzzo et al.); arXiv:1704.05018 (Kandala et al., SPSA on hardware); reviews
  arXiv:2012.09265 and arXiv:2111.05176.
- Noise: arXiv:1807.10050 (Bonet-Monroig et al.) and arXiv:1807.02467 (McArdle, Yuan, Benjamin) for keeping only shots
  that satisfy the symmetries (what $E_{\mathrm{PS}}$ does); arXiv:2007.14384 (Wang et al., noise flattens the
  landscape as depth grows); arXiv:1803.11173 (McClean et al., barren plateaus).
- The method VQE is compared with: arXiv:2501.09702 (sample-based Krylov diagonalisation); arXiv:2405.05068
  (sample-based diagonalisation).

---------------------------------------------------------------------------------------------------------------------

## 8. Decisions that need the owner

| id | decision | planner's recommendation |
|---|---|---|
| D1 | Layer order (hops, plaquettes, diagonal) instead of the coarse-step order (diagonal, hops, plaquettes) | yes; the coarse-step order gains nothing in its first layer (finding 4); same term circuits, no convention change |
| D2 | B=1 starts from a superposition of the diquark references (new small preparation circuit) instead of one reference | yes; one reference stops at fidelity 0.49 (finding 8) |
| D3 | Encodings: duplicated flux + spin network at 2x3; duplicated flux at 2x4; spin network at 2x4 optional on Perlmutter | as stated; lsh and twelve not included |
| D4 | Noisy energy = post-selected exact expectation with ideal measurement, shot noise added by formula; no hardware measurement circuits for hop and plaquette terms are built | yes; say so on every table.  Building real measurement circuits is a separate workstream |
| D5 | Perlmutter: 2x4 noisy at L = 2 after a canary; L = 3 only if the canary projects at most 6 node-hours | owner sets the cap |
| D6 | Desktop cores for H while the lsh D queue holds 9-17 | 2 cores now for H1-H2, 4 after the queue ends |
| D7 | No 2x4 SKQD energy exists in `results/f/`; 2x4 VQE is compared with exact $E_0$ only | accept, or ask workstream F for a 2x4 physics run first |
| D8 | Noise-aware optimisation at 2x3 (up to 15 core-hours) | yes, 2x3 only |
