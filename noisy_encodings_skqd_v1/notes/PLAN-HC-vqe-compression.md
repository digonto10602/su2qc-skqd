# PLAN-HC-vqe-compression -- workstream HC: a compression loop for the VQE ansatz circuits of workstream H

Date 2026-12-03 (UTC).  Written by the planner (plan only, no production code).  Git commit at writing: b720efca.
Plans in force: `notes/PLAN.md` (study), `notes/PLAN-H-vqe.md` (workstream H, owner decisions D1-D8 as recommended).
This file adds workstream HC and changes nothing in workstreams A-H; it edits no existing file.

Owner request (verbatim): "put them through a compression loop to compress the circuits to the optimum level, check physics
and math proved by lean, follow the compression path previously done to perform compression through, at each level print
out the reason the proposers proposal proved right and the circuit got compression."  "them" = the VQE ansatz circuits of
workstream H (`src/h_circuits.py`, step H3).

Words used below, defined once:
- **Two-qubit gate**: an entangling gate on two qubits.  In this study's circuit format ("IR": a list of
  `(name, qubits, parameter)`) these are `cx`, `cz`, `cp`, `rzz`; each becomes exactly one native gate (ZZPhase) of the
  Quantinuum devices (`2x4_compression_using_ai_v1/noise/src/traj_sparse.py`, header).  Their number is written $n_{2q}$.
- **Ansatz, layer, HPD, HD, tied, sector, start state**: as in `PLAN-H-vqe.md`.  One HPD layer is (all hops, all
  plaquettes, the diagonal group), each factor $e^{-i\theta_\gamma H_\gamma}$; HD is the same without the plaquettes.
- **Valid states**: the bit strings that encode a gauge-invariant basis state of a sector (B=0 or B=1), with every helper
  qubit ("ancilla") in $|0\rangle$.
- **Proposer**: the agent `proposer` (Opus 5.5, high) that writes one candidate circuit-building program per call.
  **Evaluator**: a deterministic script that decides whether a candidate is exact and what it costs.  **Archive**: the
  folder of all evaluated candidates.  This is the loop of Gu, Kemeny, Yelin, Lukin (arXiv:2610.22367, the identifier as
  verified in `2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md` section 7.1) already used twice here.
- **Lean**: the proof assistant Lean 4 with the library Mathlib; a statement that compiles there without `sorry` is
  machine-checked mathematics.  `lake build` is its build command.
- **Skeleton**: the sequence of gate names and qubits of a circuit with the parameters left out
  (`h_circuits.skeleton_sha256`).
- **Global phase**: a factor $e^{i\varphi}$ multiplying the whole state; it changes no energy and no probability.
- Labels that are the planner's own (not standard terms): "unit", "segment", "operator-exact", "start-exact", "level",
  "affine-angle rule", "coverage check", "certificate level T / N", "FIXED_POINT", "BUDGET_REACHED".  Each is defined
  where it first appears.

The two earlier compression paths that this plan follows, step by step:
1. **genie-opus technique** (duplicated flux): `2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md` -- section 3
   (procedure: harness first, structure tests, constructions, angle-linear synthesis, peephole), section 5 (verification
   protocol), section 6 (Lean workflow and acceptance), section 7 (loop, stopping rule, freeze), section 8 (dead ends).
   Code `2x4_compression_using_ai_v1/src/c2x4/`, Lean project `2x4_compression_using_ai_v1/lean/Compress2x4/`.
2. **proposer loop** (spin network, lsh, twelve): `five_encodings_skqd_v1/compress/` (specs, briefs, ideation, programs,
   archive) with the deterministic evaluator `five_encodings_skqd_v1/src/fenc/compress/`.
Both folders are read-only here: their code is imported, never edited.

---------------------------------------------------------------------------------------------------------------------

## 0. What was measured for this plan

Planner probe `results/hc/probe/p0_hc_structure.py` (sections `reach`, `qubits`, `finish`, `blocks`; seed 20261203;
`OMP_NUM_THREADS=1 taskset -c 16`; 225 s of wall time in total, between 01:09 and 01:14 UTC on 2026-12-03, on a core that
the H4 timing pass was also using).  Outputs: `results/hc/probe/p0_reach_2x3.json`, `p0_reach_2x4.json`,
`p0_qubits_2x3.json`, `p0_qubits_2x4.json`, `p0_finish_2x3.json`, `p0_blocks_2x3.json`.  Baseline counts are those of H3
(`results/h/circuits/gate_counts.json`).  These are feasibility probes; they shape the plan and are **not** HC results.

1. **Baseline (H3).**  Two-qubit gates per HPD layer and for the $L=3$, B=0 circuit; the B=1 start adds 4 (2x3) or 7 (2x4):

   | encoding | lattice | hops | plaquettes | diagonal | layer, as built | layer, after the family's finishing pass | HD layer | $L=3$, B=0 |
   |---|---|---|---|---|---|---|---|---|
   | duplicated flux class A | 2x3 | 712 | 184 | 18 | 914 | 859 | 687 | 2577 |
   | duplicated flux class A v2 | 2x4 | 1144 | 386 | 28 | 1558 | 1480 | 1107 | 4440 |
   | spin network m7 | 2x3 | 281 | 210 | 20 | 511 | 511 | 301 | 1533 |
   | spin network m7 | 2x4 | 466 | 385 | 32 | 883 | 883 | 498 | 2649 |

2. **What the existing finishing pass already takes** (2x3, `p0_finish_2x3.json`; "pp2" = the genie study's peephole
   pass, manual section 3j).  Duplicated flux: 914 -> 879 inside the single terms, 16 more at three term boundaries
   (hop2|hop3 4, hop3|hop4 4, plaq1|diag 8), 859 for the whole layer; two layers give 1718 = 2 x 859, so **nothing is
   gained at the layer boundary** (diagonal of layer $l$ | first hop of layer $l+1$).  Spin network: pp2 removes
   nothing (511 -> 511; two layers 1022).  So accidental cancellations are used up; further gains need constructions
   that are *designed* to share work across boundaries.
3. **Neighbouring terms overlap strongly** (`p0_qubits_*.json`, wires touched by both terms of a consecutive pair, HPD
   order, 2x3 duplicated flux): hop|hop 3 to 7, plaq0|plaq1 8, plaq1|diag 12, diag|hop0 9; the last hop and the first
   plaquette share 0 (2 in the 2x3 spin network).  In the spin network the two plaquettes share 14 of their 15 wires.
4. **Which terms commute** (`p0_reach_*.json`, largest matrix element of the commutator on both sectors, threshold
   1e-12): 17 of the 36 hop/plaquette pairs at 2x3 and 48 of 78 at 2x4.  Commuting terms may be reordered without
   changing the ansatz; the others may not.
5. **The first layer sees very few states** (`p0_reach_*.json`).  "Reachable set" = the basis states that can carry
   amplitude before a term, whatever the angles (manual section 3i).  States reachable before each term of layer 1,
   then before the first hop of layer 2, against the sector dimension:

   | lattice, sector (start) | hop0 | middle hop | last hop | first plaquette | diagonal | layer 2, hop0 | dimension |
   |---|---|---|---|---|---|---|---|
   | 2x3 B=0 (vacuum) | 1 | 14 (hop3) | 135 | 287 | 630 | 630 | 677 |
   | 2x3 B=1 (3 references) | 3 | 24 (hop3) | 140 | 267 | 426 | 426 | 426 |
   | 2x4 B=0 (vacuum) | 1 | 62 (hop5) | 1334 | 2841 | 10493 | 10493 | 12843 |
   | 2x4 B=1 (4 references) | 4 | 137 (hop5) | 1884 | 3682 | 8850 | 8850 | 8934 |

   During layer 2 the set fills the whole sector (2x3 B=0: complete before hop3 of layer 2; 2x4 B=0: complete before
   the diagonal of layer 2).  So a circuit that is exact
   only on the reachable set can be much smaller **in layer 1 only**.  Anchor from the frozen class B families of the
   genie study (one coarse step from one basis state, hops and plaquettes in the same order, diagonal group dropped):
   385 two-qubit gates from the 2x3 vacuum (reference 25) and 656 from the 2x4 vacuum (reference 102), against 859 and
   1480 (`2x3_compression_using_ai_v1/data/c2x3/eval_arch_L3_it1_input_pp2_all44_pruned.json`,
   `2x4_compression_using_ai_v1/data/eval_arch_it6_input_pp2_all75_pruned.json`, keys `B0_ref25_k1`, `B0_ref102_k1`).
   **ESTIMATE, not a result** (arithmetic on those numbers plus the full diagonal group; those circuits were verified
   at $\theta = k\,dt$ only, not at free angles): first layer about 403 (2x3) and 684 (2x4); $L=3$, B=0 about 2121
   instead of 2577 and about 3644 instead of 4440 (minus 18 %); $L=1$ minus 53 %.  B=1 starts from 3 or 4 basis states
   at once; no number exists for that case.
6. **The B=1 start circuit is not minimal.**  Its 3 (2x3) or 4 (2x4) basis strings differ on only 3 or 4 qubits in both
   encodings (`p0_qubits_*.json`), while the H3 circuit spends 4 and 7 two-qubit gates.
7. **Runs of two-qubit gates on one qubit pair** in the finished 2x3 layer (`p0_blocks_2x3.json`): 31 runs of two and 2
   runs of three in the spin network, 20 runs of two in duplicated flux.  If every such run became one gate the saving
   would be 35 of 511 and 20 of 859; this is an upper bound for that one pattern, not an expectation.
8. **Why the count matters twice under noise.**  Fault-free probability of the stand-in circuits of `PLAN-H-vqe.md`
   finding 10 on H2-2: 0.3154 at 871 gates, 0.0995 at 1742, 0.0314 at 2613.  H4 timing (`results/h/noisy/timing.json`,
   status DONE): one faulty trajectory of duplicated flux 2x4 HPD costs 0.59 s at $L=1$, 17.2 s at $L=2$, 46.2 s at
   $L=3$.  Fewer gates raise the fault-free share and shorten every simulated trajectory.
9. **The device model does not charge every two-qubit gate equally.**  In the Quantinuum models the error of a native
   gate with rotation angle $\theta$ is $p_2\,(1.518\,\theta/\pi + 0.241)$ (`data/device_specs_2026-11-28.json`,
   `suggested_model_inputs.*.rzz_angle_scaling`; a `cx` has $\theta = \pi/2$ and costs exactly $p_2$).  A count can
   therefore fall while the modelled error rises; section 1 guards against that.

Not established (do not quote as results): any compressed count; whether the class B constructions hold at free angles
and for a superposition start; any spin-network construction restricted to the reachable set; the 2x4 values of
items 2 and 7; the cost of one full evaluation.

---------------------------------------------------------------------------------------------------------------------

## 1. Objective, and what "optimum level" means operationally

**Objective** (cost key, compared lexicographically, per case): ($n_{2q}$, two-qubit depth, number of one-qubit gates),
counted on the IR exactly as H3 does (`h_circuits.n2q`, gate set `cx cz cp rzz` plus one-qubit gates `x h s sdg p rz ry
rx`, constant one-qubit `unitary`, `gphase`; any gate on more than two qubits is refused), all-to-all connectivity,
Quantinuum native set.  The number of wires may not exceed that of the H3 circuit of the case (20 and 28 for duplicated
flux; 20 and 25 for the spin network).

**Guard** (because of finding 9): the evaluator also computes $-\ln P_0$ of every candidate on `quantinuum_h2_2` and
`quantinuum_helios_1` with the function H4 uses (`h_noisy.make_engine`, `h_noisy.engine_P0`).  A candidate that lowers
$n_{2q}$ but raises $-\ln P_0$ on either device is archived and reported, and **not adopted**.

**"Optimum level" cannot mean a proven global minimum.**  No method here can prove that; the planner's review of the
genie study found only trivial rigorous lower bounds for a coarse step (14 and 3, `2x4_compression_using_ai_v1/notes/007`).
Operationally it means all three of:

1. **Loop fixed point.**  A family (a line of ideas, section 3) is *retired* after two consecutive rounds without an
   adopted candidate.  A task is closed with the verdict `FIXED_POINT` when every family is retired.  It is closed with
   the verdict `BUDGET_REACHED` at 5 rounds, or when the 60 proposer runs allowed for all tasks together are used.  The
   owner's wording "a round with no accepted improvement for every family" is this rule with one confirming round.
2. **Certificates inside the construction class.**  For every multiplexed rotation of the final circuits, the
   minimum-support certificate of the genie study (`c2x4.certify.min_walsh_support`, manual section 3f: a mixed-integer
   program whose bound says no table with fewer terms exists for this target, control set and frame).  It is numerical
   (solver trusted), not Lean.  State today for duplicated flux class A: 43 of 43 at 2x3 and 64 of 65 at 2x4 are support-optimal (manual
   section 3f); the spin-network circuits have no such certificate yet (step HC2 reports what can be certified).
3. **Rigorous bounds where one exists, printed with the gap.**  (i) Start circuit: if the start state is not a product
   state across any split of the $d$ qubits on which its basis strings differ, any circuit needs at least $d-1$
   two-qubit gates (the gates must connect those qubits).  With $d = 3$ at 2x3 the bound is 2 against 4 today; for 2x4
   ($d = 4$, bound 3 or 2 against 7) step HC2 checks the splits.  (ii) Layers: only trivial bounds are known; they are
   printed, never called a proof of optimality.  (iii) Error budgets as in the genie study: every full-circuit check
   carries the certified bound "pruning + rounding" (Lean `telescoping_bound_mirror`, `pair_round_bound`), and every
   circuit restricted to a reachable set rests on the induction `agree_on_reachable_n` / `circuit_exact_on_reachable`.

The final report must use the words "loop fixed point" or "budget reached", give the best count next to the best
proven lower bound, and never write "optimal" without that qualifier.

---------------------------------------------------------------------------------------------------------------------

## 2. What is compressed: units, tasks, exactness

**Unit** (planner's label): a piece of an ansatz circuit whose count is tracked from round to round.

| unit | what | exactness class | cases |
|---|---|---|---|
| U1 layer | one HPD layer; one HD layer | operator-exact | lattice in (2x3, 2x4) x variant in (HPD, HD) |
| U2 layer boundary | two consecutive layers with independent angles; reported: $n_{2q}$ of the pair and the saving $2\,n_{2q}(\mathrm{U1}) - n_{2q}(\mathrm{U2})$ | operator-exact | same |
| U3 start + layer 1 | state preparation followed by the first layer | start-exact | lattice x sector (B=0 vacuum; B=1 fixed-symmetry start, all sign patterns, free angle $a$) x variant |
| U4 full circuit | start + $L$ layers, $L$ = 1, 2, 3 | start-exact | same x $L$ |

All for duplicated flux and for the spin network: 4 + 4 + 8 + 24 = 40 cases per encoding.  Angle mode: **tied** (the
mode of every noisy cell).  Whether a candidate is also exact with one free angle per term is evaluated and reported
(`valid_perterm`), not required.  Not compressed: the single-reference contrast start, the package layer order, $L > 3$.

**Operator-exact** (planner's label; the genie study's class A): the circuit equals the ansatz unitary of the unit on
**every valid state of both sectors**, for all angles, up to one global phase, and returns every ancilla to
$|0\rangle$.  It may be placed anywhere in any circuit.

**Start-exact** (planner's label; the genie study's class B, widened): the circuit applied to $|0\ldots0\rangle$ equals
the ansatz state, for all angles, all sign patterns and all $a$, up to one global phase.  It is allowed to act
arbitrarily on states outside the reachable set.  It is valid **only at the start of this ansatz**.  Under noise it is
simply the circuit that is run; its noisy numbers are its own (manual section 9).

**Segment** (planner's label): a contiguous run of ansatz factors that one program builds.  Operator-exact segments:
any run of the cyclic term sequence up to two layers long (`term:<name>`, `pair:<a>,<b>` including the boundary pair
`diag,hop0`, `group:hops`, `group:plaqs`, `layer`, `layer2`).  Start-exact segments: `start`, and `start+run:<n>` = the
start followed by the first $n$ terms of layer 1 (`start+layer` = U3).  Units are assembled from archived segments
(section 3); U4 is never proposed directly.

**Tasks** (one specification each, rendered from code, no number typed): `dupflux-bulk`, `spinnet-bulk`
(operator-exact segments), `dupflux-start`, `spinnet-start` (start-exact segments).  Trial mode = the 2x3 cases (target:
under 2 minutes on one core); full mode = all cases.

**Exactness criteria** (fixed here; only the planner may change them, in writing):

| id | check | tolerance |
|---|---|---|
| X1 | error = distance to the target + norm left on non-zero ancillas + certified pruning bound + rounding bound (manual section 5.2), after removing ONE global phase per (case, angle set), common to all checked states of both sectors.  Operator-exact: all valid states of both sectors at 2x3; at 2x4, 500 seeded valid states per sector plus 2 seeded random superpositions of all valid states per sector (manual section 5.4).  Start-exact: the one output state, for every sign pattern | at most 1e-10 |
| X2 | skeleton identical at every angle set (`skeleton_sha256`) | exact |
| X3 | **affine-angle rule** (planner's label; the manual's angle-linear synthesis, section 3h): every rotation parameter is an affine function of the angle vector, tested on the sets $0$, $x$, $y$, $x+y$ modulo the period of the gate; every `unitary` gate is the same matrix at all sets | 1e-9 |
| X4 | **coverage check** (planner's label), start-exact only: every state of the reachable set carries amplitude at least 1e-6 before each term in at least one angle set; if not, angle sets are added up to 10, then the case is flagged | as stated |
| X5 | weight outside the valid states, summed directly over the strings (never as 1 minus a sum, manual section 8.5) | reported; bounded by X1 |

Angle sets: 3 seeded sets uniform in $[-\pi, \pi]$ plus the sets needed for X3 (trial mode: 1 plus X3);
`numpy.random.default_rng(20261203 + 100000 Lx + 1000 case_index + set_index)`; the all-zero set is run as a
diagnostic (`skeleton_at_zero_same`), not as a criterion.  The H2 optimised angles are used only in the physics checks
of section 4, never inside a construction.

**Why a few random angles test "all angles".**  With X2 and X3 every matrix element of the circuit is a finite sum of
products of sines and cosines of the angles, as is the target.  Two such functions that differ are equal only on a set
of angles of measure zero, so a seeded random angle set detects a wrong circuit with probability 1 in exact
arithmetic.  This is a numerical argument, not a proof; the proof-level statement is certificate level T of section 4.

**Global phase.**  One phase per (case, angle set), possibly angle dependent, is free (the spin-network hop circuits
already carry one, accepted in H3).  A phase that differs between basis states or between the two sectors is an
error.  The phase is recorded.  That energy and fidelity do not see it is Lean theorem `phase_invariance` (section 4).

---------------------------------------------------------------------------------------------------------------------

## 3. The loop

**Roles.**  Coordinator = main session.  Proposer = agent `proposer`, one call per (round, task, live family), writing
ONE program.  Evaluator, archive, assembler, report = deterministic scripts built by executor-opus.  Prover =
executor-opus writing Lean.  Independent check = `tester`.

**Program contract** (as `five_encodings_skqd_v1/compress/specs/*.md`, adapted): one file
`compress_h/programs/<task>/<family>/NNN-<slug>.py`; docstring with one `SUMMARY:` line, one `WHY:` line (the
correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; constants `FAMILY`, `PARENT`, `KIND`
(`"segment"` or `"pass"`), `SEGMENTS` (which segments it builds), `RULES` (ids from `compress_h/lean_rules.json`);
`def build(ctx)` returning an IR list for `ctx.segment`, or for `KIND = "pass"` `def rewrite(ir, ctx)`.  `ctx` gives:
lattice, encoding, variant, sector, the per-factor angles, `ctx.parent_ir()` (the best archived circuit of the
segment), `ctx.term_ir(name, theta)` (the H3 term circuit), the term matrices and valid states, the reachable sets, and
read-only handles to `c2x4` (`proposals`, `hopframe`, `linsynth`, `sparsemux`, `reach`, `plaqfactor`, `peephole`) and
to `fenc.terms`.  An optional `NNN-<slug>.trace.json` lists the rewrite steps (level T, section 4); an optional
`NNN-<slug>.lean` proposes a lemma.  Evaluated programs are immutable (sha256 in the archive).  Forbidden: reading
exact amplitudes, energies or the H2 angles; branching on an angle value; measuring; approximations; reordering terms
that do not commute.

**Evaluator** (`src/hc_evaluate.py`, CLI `scripts/hc_run_candidate.py <program> --task T [--trial|--full]`): the design
of `fenc.compress.evaluate` (source scan and import whitelist, build in a worker subprocess with a wall limit, verdict
with a reason, finite-error rule) with the checks X1-X5 implemented on `h_circuits.simulate_pruned`, `h_ansatz` targets
and the c2x4 counting and rounding-bound functions (`c2x4.evaluate.counts`, `rounding_bound`).  It shares no
construction code with any program.  Reasons: `ok`, `contract`, `build_error`, `timeout`, `gate_set`, `wires`,
`skeleton`, `nonaffine`, `inexact`, `coverage`.

**Assembler** (`src/hc_assemble.py`): for each unit case, a shortest-path choice (dynamic programming over cut
positions) of archived valid segments that cover the unit with the smallest total $n_{2q}$; the 8 cheapest coverings are
finished with the adopted pass programs in round order, the cheapest finished one is kept and **re-verified end to end**
with X1-X5.  That segments exact on the valid states compose to an exact unit is Lean theorem
`compose_exact_on_invariant`.

**Acceptance rule** (applied by `scripts/hc_round.py --round N` in the fixed order task, family, number):
- A1 valid in full mode on every case the program declares;
- A2 strictly smaller key than the case's current best on at least one case (adoption is per case; cases where it is
  not better keep their parent);
- A3 wires within the limit of section 1;
- A4 every id in `RULES` is in the registry of a clean Lean build (section 4); otherwise status `pending-proof` and
  not adopted until the prover closes it;
- A5 the $-\ln P_0$ guard of section 1 (`P0_regression` otherwise);
- A6 the assembled units U1-U4 containing the newly adopted entries pass end to end; otherwise the newest entries are
  revoked one by one until they do, and each revocation is printed.

**Families** (seeded by the planner from section 0; one ideation call per task may add or replace up to 2, the
coordinator merges families with the same main idea):

| id | idea | grounded in | tasks |
|---|---|---|---|
| F1 `finish` | structural passes over assembled circuits (`KIND = "pass"`; the assembler applies an adopted pass to every unit, start units included): wider commutation rules than pp2, cancellation across term and layer boundaries, re-synthesis of CNOT runs across boundaries | finding 2 | bulk |
| F2 `diagfold` | absorb the two-body phases of the diagonal group into wires of the neighbouring frames that already carry the needed parity (end of the last plaquette, first hops of the next layer); at most the diagonal's 18 / 28 / 20 / 32 gates per layer | findings 2, 3 | bulk |
| F3 `frameshare` | consecutive terms that share a vertex, a link or an ancilla flag compute the shared basis change once (hop pairs, plaquette pairs, last hop | first plaquette); exact reordering of commuting terms to bring sharing terms together | findings 3, 4 | bulk |
| F4 `native2q` | use parametrised two-qubit gates: `cx`-rotation-`cx` on one pair as one `rzz`-type gate, controlled rotations as one gate; subject to X3 and to guard A5 | findings 7, 9 | bulk |
| F5 `termresynth` | new constructions for one term or one group where the per-term work stopped: the 2x4 middle plaquette (16-mask table, manual section 3b item 6 and section 8.8), spin-network plaquettes (210 of 511 and 385 of 883), joint synthesis of commuting terms with a tied angle | H3 counts | bulk |
| F6 `startreach` | layer 1 exact on the reachable set only (manual section 3i with the union of the reference sets as contract), the start preparation merged into the first hops, a smaller B=1 preparation (controlled rotations as single two-qubit gates) | findings 5, 6 | start |

**Rounds.**  Round 0 = seed (the H3 circuits re-emitted through the contract; must reproduce the baseline table).
Round $N \ge 1$: brief per (task, live family) from `scripts/hc_brief.py` (contract of this study first, then spec,
parent and its evaluation, 2-3 other entries, the last attempts, every `DISCOVERY:` so far); proposer calls (at most 3
at a time, one core each); `hc_round.py`; prover closes `pending-proof` items; level file (section 5); coordinator
relays it.  12 proposer calls per round at most (5 bulk families and 1 start family per encoding).  Stop
rule: section 1.  Path discipline: the global guard hook is not active at this repository root (no
`notes/STATUS.md`), so the coordinator compares `git status --porcelain` before and after every proposer call; a
proposer may write only under `compress_h/programs/`, `compress_h/ideation/`, `scratch/proposer/`.

**Archive layout** (as `fenc.compress.archive`): `compress_h/archive/<task>/entries/r<NN>-<family>-<NNN>.json`
(evaluation, key per case, reasons, provenance: git commit, command, seeds, machine, wall time), `index.json`,
`loop.json` (rounds, runs, retired families, verdict).  Invalid candidates are archived too.

**Freeze** (manual section 7.2: never let a pipeline chase a moving family): after the verdict the assembled circuits
are frozen as `compress_h/frozen/hc_v1/<encoding>_<lattice>/` with a header (cases, counts, skeleton and IR sha256,
entries used, contract class and valid use) and exposed by `src/hc_circuits.py`.

---------------------------------------------------------------------------------------------------------------------

## 4. Lean and the physics checks

**Project.**  New Lean project `noisy_encodings_skqd_v1/lean/` (library `CompressVqe`), toolchain and Mathlib pinned
as in the genie study (`leanprover/lean4:v4.35.0`, Mathlib `v4.35.0`).  The 11 files of
`2x4_compression_using_ai_v1/lean/Compress2x4/` are **vendored byte for byte** into `lean/Compress2x4/` (sha256 of each
copy compared with the original at every build; the manual's section 6.3 route), so the old project is neither edited
nor built into.  The built Mathlib is taken by a copy-on-write copy of the old `.lake` folder (the disk is btrfs:
7.3 GiB logical, no new blocks) together with a copy of its `lake-manifest.json`; `lean/.gitignore` excludes `.lake/`.

**What Lean proves and what it does not** (manual section 6.3, unchanged): Lean proves *rules* -- identities valid for
every register size and every angle.  That a particular circuit is an instance of a rule, each table, each
factorisation and each final equality stay numerical (section 2).  The printout must say which is which.

**Certificate level** (planner's label), stated for every adopted candidate:
- **T (trace)**: the candidate comes from an adopted circuit by the steps of its `.trace.json`; `src/hc_trace.py`
  replays them, checks the side condition of each step on the gate list (for example: the two controlled-NOT gates
  share no control-target conflict) and arrives at the candidate gate for gate.  Each step is an instance of a Lean
  theorem, so the candidate equals its parent for all angles by proof, given the parent.
- **N (construction + numerics)**: the identities of the construction are Lean theorems; that the circuit satisfies
  their hypotheses is checked numerically by X1-X5.

**Rules available from the vendored files** (names as in manual section 6.2): `kron_disjoint_comm`,
`cx_comm_diagonal_of_indep`, `cx_comm_cx`, `cx_comm_flip_target`, `cx_involutive`, `perm_conj_diagonal`,
`perm_eq_of_fun_eq`, `exp_sum_commuting`, `exp_conj_frame`, `exp_agree_on_invariant`, `cx_conj_yt`, `exp_conj_cx_yt`,
`walk_factors_comm`, `z_ry_z`, `cz_conj_ucr`, `neg_generator_conj`, `ucr_comm_ctrl_phase`, `relphase_cancel`,
`ry_add_two_pi`, `diagonal_mulVec_single`, `agree_on_reachable_n`, `circuit_exact_on_reachable`,
`telescoping_bound_mirror`, `pair_round_bound`.

**New theorems to state and prove in `lean/CompressVqe/`** (seed list; a family that needs another rule adds it):

| theorem | statement | used by |
|---|---|---|
| `compose_exact_on_invariant` | if $C_1$, $C_2$ equal $e^{i\varphi_1}U_1$, $e^{i\varphi_2}U_2$ on a subspace $V$ (valid states with ancillas zero) and $U_1 V \subseteq V$, then $C_2 C_1 = e^{i(\varphi_1+\varphi_2)} U_2 U_1$ on $V$ | assembler, every family |
| `exp_comm_indep_angles` | if $AB = BA$ then $e^{aA}e^{bB} = e^{bB}e^{aA}$ for all $a$, $b$ (independent angles) | F3 reorder |
| `comm_on_invariant` | circuits that equal commuting operators on an invariant subspace commute on it | F3 reorder |
| `conj_merge`, `conj_merge_through` | $W^\dagger A W\,W^\dagger B W = W^\dagger AB\,W$; with $M$ commuting with $W$: $W^\dagger A W\,M\,W^\dagger B W = W^\dagger A M B\,W$ | F3 |
| `rzz_as_cx_rz_cx`, `cry_as_rzz` | controlled-NOT, $R_z(\theta)$ on the target, controlled-NOT equals one $ZZ$ rotation by $\theta$; a controlled $R_y(\phi)$ equals $R_y(\phi/2)$ times one two-qubit rotation $e^{i(\phi/4) Z\otimes Y}$ | F4, F6 |
| `zz_on_parity_wire` | a $ZZ$ phase on qubits $i$, $j$ equals a one-qubit $R_z$ on a wire that carries $x_i \oplus x_j$ inside a CNOT network (corollary of `perm_conj_diagonal`) | F2 |
| `exact_on_span` | exactness on the reachable set of each reference gives exactness on every superposition of the references | F6, B=1 |
| `phase_invariance` | $\langle e^{i\varphi}\psi|H|e^{i\varphi}\psi\rangle = \langle\psi|H|\psi\rangle$ and $|\langle\chi|e^{i\varphi}\psi\rangle|^2 = |\langle\chi|\psi\rangle|^2$ | global phase |
| `product_over_components` (stretch) | a circuit whose two-qubit gates leave a set of qubits split into two unconnected parts maps a product state to a product state across that split | lower bound of section 1 |

**Lean done-check** (manual section 6.1, every round with new rules and at the freeze):
`export PATH=$HOME/.elan/bin:$PATH && cd noisy_encodings_skqd_v1/lean && lake build` exits 0; no `sorry` and no `admit`
in `lean/CompressVqe/` and `lean/Compress2x4/`; every `#print axioms` line names only `propext`, `Classical.choice`,
`Quot.sound`; the 11 vendored sha256 match.  `scripts/hc_lean_registry.py` writes the build log to
`results/hc/lean/build-r<NN>.log` and regenerates `compress_h/lean_rules.json` (rule id -> theorem names, file, one-line
statement, hypotheses that stay numerical) **from that log**; a rule that is not in a clean log cannot be cited.  If
`product_over_components` is not proved within its budget, the bound of section 1 is printed as "argument on paper,
not Lean".

**Physics checks** (numerical; `scripts/hc_verify_frozen.py` -> `results/hc/frozen/verify.json`, needs H2 finished):

| id | check | tolerance |
|---|---|---|
| P1 | sector preservation: weight of the output on valid states of the sector with ancillas zero, at the H2 optimised angles, every frozen U4 case | $1 - w$ at most 1e-10 |
| P2 | energy and fidelity $F_0$ of the compressed circuit against the H3 circuit, same simulator, same H2 angles; measured difference plus certified bounds | at most 1e-10 each |
| P3 | V8 of `PLAN-H-vqe.md` rerun on the frozen circuits (weight, fidelity with the sector-basis state, energy) | 1e-10, 1e-9, 1e-9 |
| P4 | X1-X5 once more on every frozen case with 5 fresh seeded angle sets | as section 2 |
| P5 | native conversion at optimisation level 0: native two-qubit count equals the IR count (manual section 3k) | exact |
| P6 | independent check by `tester`, own code, another engine (Aer double-precision statevector as manual section 5.3): all frozen 2x3 U4 cases; at 2x4 one U1 and one U4 case per encoding | X1 tolerance |

If the certified-bound part of P2 (not the measured difference) is what exceeds 1e-10 at 2x4, report both numbers
and return to the planner; do not loosen.

---------------------------------------------------------------------------------------------------------------------

## 5. The printout at each level

**Level** (planner's label) = the state of all units after a round.  `scripts/hc_report.py --round N [--print]` writes
`compress_h/levels/round-<NN>.json` and renders `compress_h/levels/round-<NN>.md` and the running
`compress_h/levels/LEVELS.md` **from JSON only** (archive entries, assembly records, Lean registry, build log; the
generator fails if a number or a theorem name is not found there).  Per round:

1. **Level table**: U1, U2, U3, U4 counts before -> after for every case (key, $-\ln P_0$ on both devices), and the
   gap to the bound of section 1.
2. **One entry per adopted candidate**:
   - (a) *what the proposer changed*: its `SUMMARY:` line, family, parent, segments, and the gate histogram before and
     after per case (computed);
   - (b) *why it is correct*: its `WHY:` line; certificate level T or N; for each rule id the Lean theorem names, file
     and one-line statement, with the sha256 of the build log; the hypotheses that stayed numerical; the numbers of
     X1-X5 (largest error, states and angle sets checked, pruning and rounding bounds, weight outside the valid states,
     skeleton hash, affine residual, coverage minimum, the global phase);
   - (c) *where the gates were saved and how many*: per segment and per unit before -> after, attributed to "inside a
     term", "term boundary", "layer boundary", "start" by the segment it replaced.
3. **One line per rejected candidate**: the reason code, the worst case and its error, or "no gain", `P0_regression`,
   `pending-proof` (with the missing rule), "revoked by A6".
4. **Loop state**: live and retired families, runs used, verdict so far, open lower-bound gap.

The coordinator relays `round-<NN>.md` to the owner unabridged after every round, and the final `LEVELS.md` with the
report.  Nothing in these files is typed by an agent except the `SUMMARY:`, `WHY:` and `DISCOVERY:` lines, which are
quoted as the proposer's words.

---------------------------------------------------------------------------------------------------------------------

## 6. Ordering with workstream H, and the angles

**Recommendation: H5, H6 and H7 wait for the frozen compressed circuits; H2, H3 and H4 are unaffected.**
- Reason: findings 5 and 8.  The noisy answer of every cell depends on the gate count, and so does its simulation cost;
  running 15 desktop core-hours (H4's prediction for H5, `results/h/noisy/timing.json`) plus the Perlmutter cells on
  circuits about to be replaced would spend them twice.
- The validity checks of H4 (N1-N3) and the cross-check cell N6 stay on the H3 circuits: they test the estimator, not
  the circuit.  They also give the "before" numbers of two cells at no extra cost.
- Before/after is otherwise shown without sampling: $P_0$ is exact for every cell from the engine, for the H3 and the
  frozen circuits alike.
- After the freeze: step HC9 re-times every cell on the frozen circuits (H4's timing pass, 60 s per cell) and reruns
  N1, because the desktop/Perlmutter split of H4 may move.
- Time box: if HC has no verdict 5 days after HC1 starts, freeze what is adopted (`BUDGET_REACHED`) and release H5-H7.

**Angles.**  A compressed circuit is the same unitary on the valid states (operator-exact) or prepares the same state
(start-exact) for all angles, so the H2 optimised angles stay valid without re-optimisation, and the noiseless energy
and fidelity are unchanged; P2 checks this to 1e-10.  **A proposal that changes the ansatz itself is out of scope**:
reordering terms that do not commute, dropping or merging factors so that the unitary changes, another layer order,
approximate circuits, pruning by angle value.  The evaluator rejects these by construction (they fail X1 at random
angles).  A proposer may record such an idea in a `DISCOVERY:` line; `hc_report.py` collects them in
`compress_h/levels/out_of_scope.md` for a possible later workstream, which would need H2 again and the owner's decision.

**How H consumes the result.**  `src/hc_circuits.py` offers `ansatz_ir(builder, ans, x)` with the return signature of
`h_circuits.ansatz_ir`, reading the frozen family; the H5-H7 scripts select the circuit source by one option
(`--circuits h3|hc_v1`, default `h3`).  That option is added by the H executor when H5 starts, not by HC.

---------------------------------------------------------------------------------------------------------------------

## 7. Builder steps

Rules for every agent on HC:
- Orient with graphify first (`graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify affected
  "<symbol>"` at the repository root) before grepping or reading many files; run `graphify update .` after changing
  code.  The graph is navigation, never evidence.
- HC writes only: `src/hc_*.py`, `scripts/hc_*.py`, `tests_hc/`, `compress_h/`, `lean/`, `results/hc/`,
  `scratch/proposer/`, and the report -- all under `noisy_encodings_skqd_v1/`.  Everything else is read-only, including
  `src/h_*.py`, `scripts/h_*.py`, `results/h/`, `src/skqd/`, `five_encodings_skqd_v1/`, `2x4_compression_using_ai_v1/`
  (its disk cache is redirected as `h_circuits._c2x4` does) and `~/Projects/su2qc-encoding`.
- No number typed into a report or a level file.  Every JSON carries git commit, command, seeds, machine, cores, wall
  time.  No expected value hard-coded in source.  No exception swallowed in numerical code.  No tolerance of sections 2
  and 4 changed by anyone but the planner.  Never the unpruned exact simulator on compressed circuits (manual 5.6).
- Desktop: one thread per process; every multi-process run in its own scope
  (`systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue -- taskset -c <cores> ...`);
  the 30-minute rule per run.  Cores: never 0-8 (another session) and never 18-19 (owner).  Until H2 ends on 9-12
  (about 3 hours from this writing) HC does file work and runs of at most 2 minutes at `nice -n 19` on 9-12 only; it
  does not touch 13-17 while an H timing or noisy run is active there.  After H2: cores 9-12 (2 for evaluations and
  proposers, 1 for Lean, 1 spare).

| step | what | agent | files | done-check (script-checkable) | budget (desktop core-hours are planner estimates unless marked) |
|---|---|---|---|---|---|
| HC0 | Lean project: vendored copy, copy-on-write `.lake`, empty `CompressVqe`, registry script | executor-opus | `lean/`, `scripts/hc_lean_registry.py` | `lake build` exits 0 without compiling Mathlib (wall under 15 min); 11 sha256 match; registry lists the vendored theorems with their axioms | 0.5 day; 0.3 |
| HC1 | Units, segments, cases; evaluator; `hc_run_candidate`; archive; self-test | executor-opus | `src/hc_units.py`, `src/hc_evaluate.py`, `src/hc_archive.py`, `scripts/hc_run_candidate.py`, `scripts/hc_selftest.py`, `tests_hc/` -> `results/hc/selftest.json` | (i) seed programs reproduce every count of `results/h/circuits/gate_counts.json` and pass X1-X5; (ii) each of these planted faults is rejected with the right reason: one wrong basis-state column, wrong in one sector only, a phase differing between the sectors, an ancilla left dirty, a gate dropped when an angle is small, a non-affine parameter, a three-qubit gate, an extra wire, exact on the start state at one angle set only; (iii) trial mode under 2 min, full mode under 30 min per task on one core (measured and recorded) | 1.5 days; 2 |
| HC2 | Structure report (manual step b, for the VQE order): reachable sets and blocks per term for every start, commuting pairs, wire overlaps, boundary gate patterns, run statistics at 2x3 and 2x4, splits of the B=1 start state, certificates of the baseline multiplexors; union-contract check of `c2x4.reach` | executor-opus, runs by runner-sonnet | `scripts/hc_structure.py`, `scripts/hc_certify.py` -> `results/hc/structure/*.json`, `results/hc/certify/baseline.json` | reproduces the planner probe values of section 0 (read from `results/hc/probe/*.json`, not typed); bound of section 1 for the 2x4 start decided | 0.5 day; 1 |
| HC3 | Specs, briefs, assembler, round and report scripts; seed round 0; ideation | executor-opus; `proposer` (ideation, one call per task) | `scripts/hc_spec.py`, `hc_brief.py`, `hc_round.py`, `hc_report.py`, `src/hc_assemble.py`, `src/hc_trace.py`, `compress_h/specs/`, `compress_h/ideation/` | `hc_spec.py --check` byte-identical on re-render; round 0 level file equals the baseline table; the trace checker accepts a replay of pp2 on one 2x3 layer and rejects a planted illegal swap | 1 day; 1 |
| HC4 | Seed theorems of section 4 | executor-opus (prover) | `lean/CompressVqe/*.lean` | Lean done-check of section 4; `product_over_components` may be missing (flag in registry) | 1 day; 1 |
| HC5 | The loop, rounds 1..5: briefs, proposer calls, `hc_round.py`, level file, relay | coordinator; `proposer` (one call per task and live family, at most 12 per round, 60 in all); runner-sonnet for runs | `compress_h/briefs/`, `programs/`, `archive/`, `levels/` | per round: `round-<NN>.json` exists, every submitted program has an archive entry, `git status` shows proposer writes only in the allowed folders; at the end `loop.json` carries a verdict for all 4 tasks | per proposer call at most 0.75 (trial iterations plus one full evaluation); per round at most 1 for `hc_round.py`; expected 20-30, cap 50 |
| HC6 | Lean per round: close `pending-proof` items, add rules, rebuild | executor-opus (prover) | `lean/CompressVqe/`, `compress_h/lean_rules.json`, `results/hc/lean/` | Lean done-check; every adopted entry's `RULES` in the registry | 2 attempts of at most 2 hours per rule; 0.5 per round |
| HC7 | Freeze `hc_v1`, certificates of new multiplexors, `hc_circuits.py` | executor-opus | `scripts/hc_freeze.py`, `src/hc_circuits.py`, `compress_h/frozen/hc_v1/` | freeze refuses on any sha or count mismatch; `hc_circuits.ansatz_ir` returns the frozen circuit for every U4 case | 0.5 day; 1 |
| HC8 | Physics checks P1-P5 at the H2 angles | runner-sonnet | `scripts/hc_verify_frozen.py` -> `results/hc/frozen/verify.json` | `"status": "PASS"` with P1-P5 each PASS | 2 (H3's whole verification took 1.19, measured, `results/h/circuits/verify.json`) |
| HC9 | Re-time the noisy cells on the frozen circuits, rerun N1; hand over to H5-H7 | runner-sonnet | `results/hc/frozen/timing.json` (H4's timing pass with `--circuits hc_v1`) | every cell of H4's table present with s per trajectory, peak memory, `where`; N1 PASS | 1 |
| HC10 | Independent check P6 | `tester` | `results/hc/tester/` | P6 PASS; one adopted level-T trace replayed with the tester's own checker; JSON provenance complete | 0.5 day; 4 |
| HC11 | Report | scribe-haiku runs the generator | report path from `~/.claude/bin/next-num noisy_encodings_skqd_v1/reports vqe compression`, generated by `scripts/hc_report.py --final` | every number found in a JSON under `results/hc/`, `compress_h/` or `results/h/`; verdict wording of section 1; `LEVELS.md` attached | 0.1 |

Order: HC0 and HC1 in parallel -> HC2 -> HC3 -> HC4 -> HC5 with HC6 after each round -> HC7 -> HC8 -> HC9 -> (HC10, HC11).
HC0, HC1 and HC3 are mostly writing and can start now within the core rule above.

**Cost.**  Desktop: about 35 core-hours expected, about 65 at the caps (planner estimates; the only measured inputs are
H3's 1.19 core-hours and the probe times of section 0).  Wall time on 4 cores about 4 days, set by agent turnaround,
not by CPU.  Model use: up to 60 proposer calls and 4 ideation calls (Opus 5.5, high), about 6 executor days.  No
Perlmutter time, no QPU time.  Disk: under 1 GiB new (the Mathlib copy shares its blocks).

**Escalation** (stop, write `results/hc/BLOCKED.json`, return to the planner; do not work around):
- HC1: the seed does not reproduce an H3 count or fails X1-X5 (a disagreement with H3 is a bug until proven otherwise),
  or a planted fault is accepted;
- HC0: `lake build` wants to compile Mathlib or to download (owner decision D6 first);
- a full evaluation exceeds 30 minutes: return to the planner; the checked states and tolerances are not reduced;
- a rule fails its 2 proof attempts and blocks more than 5 % of a round's gain (it may be false as a general statement
  and true only for these instances: then it is a numerical fact, not a rule, and the planner reclassifies it);
- an adopted entry fails P1-P6 or the tester's check: revoke it and its descendants, stop the loop -- an evaluator bug;
- a memory cap is hit twice.
Stop and ask the owner: a task ends `BUDGET_REACHED`; a family reports that more wires or an ansatz change would give
a gain it cannot reach otherwise; anything that would touch a read-only folder.

---------------------------------------------------------------------------------------------------------------------

## 8. Literature

Identifiers from the planner's memory unless marked; this session had no web access.  **Verify each against arXiv
before it is cited in a report** (step HC11).
- The loop: arXiv:2610.22367 (Gu, Kemeny, Yelin, Lukin; identifier taken from the genie manual, which records it as
  verified on 2026-10-26).
- Phase folding and rotation merging through CNOT networks: arXiv:1303.2042 (Amy, Maslov, Mosca), arXiv:1710.07345
  (Nam, Ross, Su, Childs, Maslov), arXiv:1906.01734 (Cowtan et al., phase gadgets).
- CNOT-network synthesis: arXiv:quant-ph/0302002 (Patel, Markov, Hayes; also in the manual, section 12.6).
- Three two-qubit gates suffice for any two-qubit unitary: arXiv:quant-ph/0308006 (Vatan, Williams),
  arXiv:quant-ph/0308033 (Shende, Markov, Bullock).
- Gate counts for three-qubit states of the kind of the B=1 start: arXiv:0711.4021 (Znidaric, Giraud, Georgeot).  Not
  relied on in section 1; only the connectivity bound is used there.
- Hamiltonian variational ansatz and the VQE references: `PLAN-H-vqe.md` section 7.

---------------------------------------------------------------------------------------------------------------------

## 9. Decisions that need the owner

| id | decision | planner's recommendation |
|---|---|---|
| HC-D1 | Objective = number of two-qubit gates, then two-qubit depth, then one-qubit gates; with the guard that the modelled fault-free probability on H2-2 and Helios-1 must not fall | yes.  The alternative (minimise the modelled error itself) ties the result to one noise model |
| HC-D2 | Allow start-exact circuits for layer 1 (exact for this start state and all angles, not for other inputs) | yes; it is the largest expected gain (finding 5: about minus 18 % at $L=3$, minus 53 % at $L=1$ for B=0 in duplicated flux, ESTIMATE) and exactly what a VQE circuit needs |
| HC-D3 | Meaning of "optimum level": loop fixed point plus certificates plus printed lower-bound gap; at most 5 rounds and 60 proposer calls | accept; a proof of a global minimum is not available by any known method |
| HC-D4 | H5, H6, H7 wait for the freeze, with a 5-day time box; H4's validity cells stay on the H3 circuits | yes |
| HC-D5 | No extra wires beyond the H3 registers | yes; revisit only if a family reports a blocked gain |
| HC-D6 | Lean: new project with a byte-identical copy of the old lemma files and a copy-on-write copy of the built Mathlib; if that copy does not build as is, allow a download of the public Mathlib build cache (several GiB, no project data sent) | yes to both |
| HC-D7 | Scope: duplicated flux and spin network, 2x3 and 2x4, HPD and HD, tied angles, $L \le 3$; per-term validity reported only; lsh and twelve not included | as stated |
| HC-D8 | Proposals that change the ansatz are out of scope and only logged | yes; adopting one means running H2 again |
| HC-D9 | Model budget: up to 60 proposer calls and 4 ideation calls at Opus 5.5 high, about 6 executor days | owner sets the cap |

---------------------------------------------------------------------------------------------------------------------

## Amendment A1 (2026-12-03 UTC) -- rulings on the HC1 block: angles at zero, the coverage check, the evaluation schedule

Written by the planner after `results/hc/BLOCKED.json` (HC0 PASS, HC1 BLOCKED; self-test `results/hc/selftest.json`).
Git commit at writing: b720efca (the HC code is untracked).  Sections 0-9 above are not edited.  Where this amendment and
an earlier section disagree, the amendment holds.  Three rulings (A1.1-A1.3), the revised HC1 done-checks (A1.4), the
next executor step (A1.5) and four new owner decisions HC-D10..HC-D13 (A1.6).

Rulings marked **OWNER SIGN-OFF** change what a check verifies.  The executor implements them now (none of them removes
a check, a checked state or a tolerance); the loop (step HC5) does not start before the owner has signed them.

Words used below, defined once:
- **Raw builder output**: the gate list that `h_circuits.get_builder(...).term_ir(name, theta)` returns for one term at
  one angle (the H3 circuit as it is).
- **Period** of a rotation gate: the angle after which the gate repeats ($4\pi$ for `rx ry rz rzz`, $2\pi$ for `p cp
  gphase`; `hc_evaluate.PARAM_GATES`).  "Modulo the period" = angles that differ by a multiple of it count as equal.
- **Sign pattern**: the choice of relative signs in the B=1 start state (2 patterns at 2x3, 4 at 2x4; `PLAN-H-vqe.md`
  section 2).  Each sign pattern has its own start circuit.
- **Column**: one checked input state of the exactness check X1; an operator-exact case at 2x4 has 1004 columns (500
  basis states and 2 superpositions per sector).  **Column batch**: 32 columns simulated together
  (`hc_evaluate.SIM_BATCH`).
- **Core-second, core-hour**: one logical CPU busy for one second or hour.  Cores 10 and 11 of this desktop are the two
  threads of one physical core, core 9 shares one with core 8 and core 12 with core 13; every time below was measured
  under that sharing.
- Labels that are the planner's own (not standard terms): "affine continuation", "structural zero", "count gate",
  "light case", "heavy case", "heavy queue", "$C_0$".  Each is defined where it first appears.

### A1.0 What was measured for these rulings

Planner probes, scripts and outputs in `results/hc/probe/` (`p1_*.py`, `p1_*.json`; each JSON carries its command,
commit, machine and cores); `OMP_NUM_THREADS=1`, one core each of 10-12, inside
`systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`.  They read the repository and write nothing outside
`results/hc/probe/`.  Feasibility probes, **not** HC results.  Seeds: none (no random number is drawn; the angle sets
of `p1_x4_coverage` are the plan's seeded sets of `hc_units.angle_set`).

1. **Where the spin-network term circuits change** (`p1_zero_2x3.json`, `p1_zero_2x4.json`; bisection on the angle to
   a factor 1.05).  The raw builder output of every spin-network hop term is one gate list for ordinary angles and
   another one below a threshold $\theta^*$ (the same for both signs of $\theta$).  Plaquette and diagonal terms never
   change.  Duplicated-flux terms never change (`results/hc/selftest/zero_scan.json`, 0 of 24 terms).

   | lattice | hops | $\theta^*$ (bracket) | two-qubit gates below $\theta^*$ / at ordinary angles |
   |---|---|---|---|
   | 2x3 | hop1, hop6 | 9.82e-10 .. 1.009e-09 | 22 / 23 (16 / 23 at exactly 0) |
   | 2x3 | hop0, hop2, hop3, hop5 | 6.15e-12 .. 6.32e-12 | same number |
   | 2x3 | hop4 | 1.241e-11 .. 1.275e-11 | same number |
   | 2x4 | hop1, hop9 | 9.82e-10 .. 1.009e-09 | 22 / 23 (16 / 23 at exactly 0) |
   | 2x4 | hop0, hop2, hop6, hop8 | 6.15e-12 .. 6.32e-12 | same number |
   | 2x4 | hop3, hop4, hop5, hop7 | 1.241e-11 .. 1.275e-11 | same number |

   The gate list also changes in a window just above $\theta = \pi$ (1.5e-12 to 3.1e-12 wide) and just above $2\pi$
   (6.1e-12 to 6.5e-12 wide; only the upper side was bisected; not hop4 at 2x3; not hop3, hop4, hop5, hop7 at 2x4), and
   at $4\pi$ (`zero_scan.json`).  The gate list at 0 and just below $\theta^*$ is **not** the ordinary list with gates
   left out (for no hop is it a subsequence of it; for hop1 it uses `ry` gates that the ordinary list does not
   contain): the builder switches to another synthesis.
2. **The raw builder output is not exact to 1e-10 inside the window of hop1 / hop6** (`p1_zero_2x3.json`,
   `p1_cont_2x3.json`; X1 error of the single term on all valid states of both 2x3 sectors, computed with
   `hc_evaluate.x1_operator`): for $|\theta| < \theta^* \approx 1.0\mathrm{e}{-9}$ the error equals $|\theta|$ --
   9.33e-10 at $\theta$ = 9.33e-10, 5.00e-10 at 5e-10, 1.50e-10 at 1.5e-10, 1.02e-12 at 1e-12, 2.4e-14 at exactly 0.
   The X1 tolerance is 1e-10.  The other five hops stay at or below 2.6e-12 inside their windows.  At 2x4 the same
   hop circuits appear (hop1, hop9: same gate counts and the same $\theta^*$); their X1 error was not computed.
   This is a property of the H3 spin-network circuits, found here for the first time.  It is of no physical
   consequence (an angle below 1e-9 is zero for every quoted number) but it contradicts "exact for all angles".
3. **One gate list for all angles exists and is exact** (`p1_cont_2x3.json`, `p1_cont_2x4.json`).  "Affine
   continuation" (planner's label): take the ordinary gate list of a term once (built at $\theta$ = 0.37), and give
   every rotation gate $j$ the parameter $p_j(\theta) = a_j + b_j\,\theta$, with $a_j$, $b_j$ fitted from the raw
   builder output at two ordinary angles (0.37, 0.38).  Measured: (i) at five other ordinary angles (0.91, -2.3, 1.7,
   3.0, -0.05) the continued circuit has the gate list of the raw one and the parameters agree modulo the period to
   1.04e-13 or better, for all 10 terms at 2x3 and all 14 at 2x4; the slopes $b_j$ come out as multiples of 1/32; (ii) at 2x3
   the X1 error of the continued circuit is at most 1.75e-12 at every one of 12 angles tried for every term (0.37,
   -2.3, 1e-2, 1e-8, 5e-10, 1.5e-10, 3e-12, 0, $\pi$, $\pi$ + 1e-12, $2\pi$, $4\pi$), including the angles where the
   raw output is off by 5.00e-10 and 1.50e-10.  The largest value, 1.75e-12 at $4\pi$, comes from the slope fitted
   over an interval of only 0.01; it grows with $|\theta|$ and a wider fit removes it.
4. **The duplicated-flux finishing pass** (`p1_pp2.json`): the finished duplicated-flux layers (HPD and HD at 2x3 and 2x4:
   859, 687, 1480 and 1107 two-qubit gates, the values of section 0) keep one gate list in all 48 tests each -- all
   three angles equal to $t$, or one kind at $t$ and the other two ordinary, for $t$ = 1e-2, 1e-4, 1e-6, 1e-8, 1e-10,
   1e-12, 1e-14, 0, $\pi/2$, $\pi$, $2\pi$, $4\pi$.  Duplicated flux needs no continuation.
5. **Coverage per sign pattern** (`p1_x4_coverage.json`; B=1, start + layer 1, the 10 seeded angle sets of the case;
   "slot" = one reachable state before one term; quantities of the sector basis, so the same for both encodings).
   The reachable sets are the same for every sign pattern (checked).  Largest amplitude of every slot over the 10 sets:

   | case | sign pattern | slots | at least 1e-6 | at most 1e-12 | in between | largest of the small ones | smallest of the others |
   |---|---|---|---|---|---|---|---|
   | 2x3 HPD | both | 1739 | 1739 | 0 | 0 | -- | 3.6e-04 |
   | 2x3 HD | both | 837 | 837 | 0 | 0 | -- | 1.4e-02 |
   | 2x4 HPD | (+,+), (-,+) | 36992 | 36986 | 6 | 0 | 9.2e-18 | 3.8e-05 |
   | 2x4 HPD | (+,-), (-,-) | 36992 | 36914 | 78 | 0 | 1.3e-17 | 3.8e-05 |
   | 2x4 HD | (+,+), (-,+) | 11407 | 11401 | 6 | 0 | 2.3e-17 | 4.8e-04 |
   | 2x4 HD | (+,-), (-,-) | 11407 | 11285 | 122 | 0 | 8.7e-18 | 4.8e-04 |

   So at 2x4 a few slots carry no amplitude at all for one sign pattern (at most 2.3e-17 in ten independent angle
   sets) while every other slot reaches at least 3.8e-05: two classes 12 orders of magnitude apart, nothing in
   between.  Every slot is populated in at least one sign pattern (0 slots uncovered in the union).  With 3 sets
   instead of 10 the 2x4 HPD case still has 502 slots uncovered in the union, so the extension to 10 sets is needed.
   The cause was not derived; exact cancellation between mirror-image contributions is the obvious candidate and is
   **not** claimed.
6. **Optimised angles of H2** (`p1_h2_small_angles.json`, from `results/h/noiseless/*.json`): in the two layer orders
   that HC compresses the smallest optimised hop angle is 5.7e-04 in magnitude (HPD, 108 levels) and 1.2e-01 (HD, 48
   levels).  In the package order (PKG, not compressed here) four $L=1$ results have hop angles of magnitude 2.5e-13,
   1.8e-11, 4.9e-11 and 2.5e-10, one of them (`2x3_B1sm_PKG_tied`, -2.517e-10) inside the window of finding 2.
7. **Timing, from the executor's self-test** (`results/hc/selftest.json`, check `iii_timing`; one core per run; seed
   programs, which declare every segment).  Core-seconds for 3 angle sets unless stated:

   | what | duplicated flux | spin network |
   |---|---|---|
   | trial, 26 cases at 2x3, 1 set | 76 to 133 | 169 to 212 (plan sets), 277 to 348 (with the proposed small sets) |
   | full, 26 cases at 2x3 | 263 | 584 |
   | full, 2x4: 14 terms / 15 pairs / 2 groups | 113 / 153 / 149 | 297 / 497 / 370 |
   | full, 2x4, one layer HD / HPD | 93 / 442 | 226 / one set alone 1145 |
   | full, 2x4, two layers HD | one set alone 1287 | one set not finished in 1800 |
   | full, 2x4, two layers HPD | one set not finished in 1800 | not attempted |
   | start task, full, 12 cases | 192 | 859 |

   Every start-exact case costs at most 25 s, one-off set-up included; the start-task times are almost all circuit
   building.  The
   cost sits in the operator-exact cases at 2x4 that are one layer long or longer, because there 1004 columns spread
   over the whole sector (largest sparse state 2.1 to 3.6 million entries per batch of 32 columns).

Not established: the X1 error of the raw spin-network circuits at 2x4 inside the windows; the cost of one angle set for
the three 2x4 two-layer cases that did not finish; the cause of the exact zeros of finding 5.

### A1.1 Ruling 1 -- angles at zero: `small_sets` is not signed as proposed; affine continuation instead  (**OWNER SIGN-OFF**, HC-D10)

**Ruling.**
1. The executor's `zero_policy = "small_sets"` is **not** signed as a replacement of the plan's sets.  Reasons:
   (a) it takes the zero set and everything below 1e-8 out of the skeleton check X2 exactly where finding 1 shows that
   the spin-network circuits stop being one circuit, and its smallest set (angles 1e-8 to 2e-8) sits a factor 10 above
   the largest threshold (1.0e-9): the seeds would pass because the check no longer looks there; (b) inside that
   window the raw circuits miss the X1 tolerance by up to a factor 9 (finding 2), so "exact for all angles" would be
   printed for circuits for which it is measurably false; (c) the argument of section 2 ("why a few random angles test
   all angles") needs ONE gate list with affine parameters at every angle -- a builder that switches gate lists gives
   it nothing to stand on inside the windows; (d) every candidate built on `ctx.term_ir`, and the frozen family, would
   inherit the windows.
2. Instead the circuit under test becomes the **affine continuation** of finding 3.  `Ctx.term_ir(name, theta)`
   (trusted side, `src/hc_context.py`) returns, for an encoding whose raw builder output changes its gate list
   anywhere in the zero scan (today: the spin network; duplicated flux keeps the raw builder output, bit for bit), the
   ordinary gate list with parameters $a_j + b_j\,\theta$.  The seeds use `ctx.term_ir` and so become continued
   circuits.  Requirements:
   - the law $(a_j, b_j)$ is built once per (encoding, lattice, term) from raw builder outputs at fixed ordinary
     reference angles: the slope from a close pair (0.37, 0.38; this fixes the multiple of the period), refined on a
     pair one radian apart, and verified at three or more further ordinary angles (same gate list; parameters equal
     modulo the period to 1e-12; every constant gate and every `unitary` matrix identical).  A term that fails this
     verification is an evaluator error (stop, `BLOCKED.json`), never a candidate verdict;
   - the reference angles are method parameters written once in the source, not expected values;
   - `ctx.term_ir_raw(name, theta)` gives the raw builder output for diagnostics; the specifications (HC3) say that a
     program built on it, or on a direct call of `fenc.terms.build_term` at the actual angle, will be rejected with
     reason `skeleton`;
   - `ctx.affine_continuation(fn)`: the same construction for a program's own numerical synthesis (`fn` maps an angle
     vector to a gate list; the helper evaluates it at reference points, fits, verifies at further points, and returns
     the gate list at the case's angles).  A family that synthesises numerically (F5 on the spin network) has no other
     way to satisfy X2.
3. **Angle sets after this ruling** (`ZERO_POLICY = "continued"`; nothing of the plan is removed):
   - X2 (skeleton): identical gate list over **every** built set: the X1 sets, the plan's four sets $0$, $x$, $y$,
     $x+y$, the sets $z$ (= set 2) and $x+y-z$, and for $k$ = 2, 4, 6, 8, 10, 12 the small set $s_k$ (every layer
     angle of magnitude between $10^{-k}$ and $2\cdot10^{-k}$, as `hc_units.x3_quads` builds it) and $s_k+x-z$.  The
     zero set **counts** for X2: the executor's reading stands.  The plan's sentence "the all-zero set is run as a
     diagnostic, not as a criterion" is hereby restricted to X1 (X1 is not evaluated at the zero set).
   - X3 (affine parameters, tolerance 1e-9 unchanged): the plan's test $p(x+y) + p(0) - p(x) - p(y) = 0$, and in
     addition $p(x) + p(y) - p(z) - p(x+y-z) = 0$ and $p(s_k) + p(x) - p(z) - p(s_k+x-z) = 0$ for the six $k$.
   - X1 (exactness, tolerance 1e-10 unchanged): the plan's sets, and in addition, in full mode, the set $s_{10}$
     (angles between 1e-10 and 2e-10: inside the window in which the raw spin-network circuits fail).  Trial mode is
     unchanged (1 random set).
   These are 18 builds per case for X2 / X3 (the plan had 4) and one more X1 set in full mode.
4. **Planted faults.**  F4 (dirty ancilla, spin network) must now be rejected as `inexact`, as the plan expects.  New:
   F10 "the raw spin-network builder output re-emitted without continuation" must be rejected with `skeleton`; F12 "a
   rotation whose parameter is set to 0 below 1e-3 while the gate is kept" must be rejected with `nonaffine`.
5. **What is printed.**  Level files and the final report state: HC circuits have one gate list for all angles; the
   H3 spin-network circuits they start from equal them at ordinary angles and differ from the exact operator by up to
   9.3e-10 for hop angles below 1.0e-9 in magnitude (finding 2, with the file).  No tolerance is mentioned as met by
   the raw circuits inside the windows.

**Why this is sound.**  With one gate list and affine parameters every matrix element of the circuit is an entire
function of the angles (a finite sum of products of sines and cosines), and so is the target.  "The circuit equals the
target up to one phase on the valid states" is equivalent to a set of polynomial identities between these functions
(all 2x2 minors of the pair of column sets vanish), and an identity between entire functions that holds on an open set
of angles holds for all angles.  So exactness at ordinary angles, which is what the random sets test, carries over to
the windows and to zero -- for the continued circuit, and only for it.  This is the argument of section 2, now without
an exception; it remains a numerical argument (random sets stand in for "an open set"), and finding 3 (ii) is the
direct measurement at 2x3.  The baseline table of section 0 does not move: the continued circuit is the H3 circuit
gate for gate at every ordinary angle, so every count and every skeleton hash of
`results/h/circuits/gate_counts.json` is reproduced (done-check (i) is rerun).

**Consequences outside HC** (reported, not acted on): the H3 spin-network circuits of the package-order contrast at
$L=1$ are evaluated at hop angles inside or near the windows (finding 6).  Any H check that compares those circuits
with the exact state at 1e-10 can show up to about 5e-10 there; no number of workstream H that is quoted to fewer than
nine digits is affected.  `src/h_*.py` and `five_encodings_skqd_v1` stay untouched; whether H wants the continued
circuits is the owner's call (HC-D10, last line).

**If the owner declines** (option B of HC-D10): `small_sets` as the executor proposed it, with the sentence "exactness
is claimed for angles of magnitude at least 1e-8 and not within 1e-8 of a multiple of $\pi$; inside, the circuits
differ from the target by up to 9.3e-10 (measured at 2x3)" in every level file and in the report.  The planner does not
recommend it.

### A1.2 Ruling 2 -- coverage check X4: across sign patterns, and stricter per pattern  (**OWNER SIGN-OFF**, HC-D11)

**Ruling.**  Agreed that a per-pattern reading of X4 can never pass at 2x4 (finding 5: 6 to 122 slots per pattern
carry exactly no amplitude), and that the check must look across the sign patterns of the case.  The executor's rule
alone is too loose, though: it would also accept a slot that is merely small (say 1e-8) in the pattern under test, as
long as another pattern -- another circuit -- populates it.  X4 is therefore, per start-exact case:
1. (across patterns, the executor's rule) every slot reaches amplitude at least 1e-6 in at least one (angle set, sign
   pattern); **and**
2. (per pattern, new) for every sign pattern every slot is either *covered* (at least 1e-6 in at least one angle set)
   or a **structural zero** (planner's label: at most 1e-12 in **every** angle set used, with at least 3 sets used).
   A slot in between flags the case.
Angle sets are added, up to 10, while 1 or 2 fails; a case that still fails is flagged with reason `coverage`, as
before.  The per-pattern counts of the three classes are written into every result.  The threshold 1e-12 is a new
constant of this check (`ZERO_MAX`); it sits in the measured gap (2.3e-17 against 3.8e-05) and loosens nothing: X1
still measures the whole error of the output state, and the constant only decides which slots may stay unexercised.

**Why this is sound.**  A start-exact circuit is one circuit per sign pattern, and its claim is only that it prepares
the ansatz state from $|0\ldots0\rangle$.  A slot whose amplitude vanishes identically for that pattern is never
entered by that circuit's state, so the circuit owes nothing there.  X4 exists to make sure that X1 has exercised the
circuit on every state it can enter; rule 2 says exactly that, and treats "never entered" as a measured fact (ten
independent angle sets) instead of assuming it.  X1 itself is unchanged: the output state of every sign pattern at
every angle set, 1e-10.  The reachable sets handed to programs (`ctx.reachable`) stay the sign-independent ones; a
program is not told about the structural zeros.

The other interpretations recorded by the executor (`hc_evaluate.INTERPRETATIONS`, items 2, 3, 4 and 6) are confirmed
as they stand.  Item 2 has one consequence for the printout: for B=1 cases the argument of section 2 covers the layer
angles only; exactness in the start angle $a$ rests on the X1 sets (each has its own $a$) unless
`affine_in_start_angle` holds, and the level file must say which of the two is the case.

### A1.3 Ruling 3 -- timing: parallel jobs, count gate, heavy queue, budgets

Nothing below reduces a checked state, an angle set or a tolerance.  What changes is how an evaluation is cut into
runs, on how many cores, and when the expensive part is run.  The limits of done-check (iii) ("trial under 2 min, full
under 30 min per task on one core") were planner targets, not physics criteria; they are replaced in A1.4.

1. **Jobs.**  One evaluation is a set of independent jobs (program, case, sign pattern, X1 angle set, block of column
   batches).  `hc_run_candidate.py` and `hc_round.py` get `--jobs N --cores LIST`: one worker process per listed core,
   one thread each, all inside one capped scope.  A block is sized from the timing table (item 6) to an expected 10
   minutes at most; **the 30-minute rule applies per job**; a seed job that reaches 30 minutes is a planner matter,
   not a verdict.  Finished jobs are kept as part files, so an evaluation can be stopped and resumed.
2. **The merge must not change X1.**  X1 allows ONE global phase per (case, angle set), common to all checked states of
   both sectors.  A phase per job or per batch would accept a circuit whose phase differs between basis states, which
   section 2 calls an error.  So the jobs write, per column, the output and the target on the valid states (scratch
   files, deleted after the merge), and the merge computes the one phase from the sum of all overlaps and then every
   error -- the same arithmetic as the single-process code.  Rebuilding an error from norms and overlaps
   ($\sqrt{\lVert v\rVert^2 + \lVert t\rVert^2 - 2\,\mathrm{Re}\ldots}$) is forbidden: it loses eight digits.  New
   planted fault F11: "a phase that differs between two basis states of one sector that fall into different jobs"
   must be rejected as `inexact`.
3. **Result cache.**  An X1 result is a function of (evaluator source hashes, case, sign pattern, angles, gate list,
   checked states, pruning constants, batch size).  A job whose key is already stored returns the stored result,
   marked `"cached"` with the original file.  Units that did not change between rounds are then not simulated again.
4. **Order inside one evaluation** (cheapest first, stop at the first failure): contract; builds of every declared
   case at both lattices; gate set, wires, X2, X3, cost keys, $-\ln P_0$; then the **count gate** (planner's label):
   X1 in full mode is run only on the cases where the candidate's key is strictly smaller than the current best of
   that case -- acceptance rule A2 is per case, and on every other case the parent stays whatever X1 says; then X1 at
   2x3; then X1 at 2x4 on the light cases; then the heavy cases go to the heavy queue.
   Acceptance rule A1 is restated accordingly: (a) the build-only checks pass on every declared case at both
   lattices; (b) X1 in trial mode passes on every declared 2x3 case; (c) X1-X5 in full mode pass on every case on
   which the program is adopted.  A failure of (a) or (b) rejects the program as a whole.  Every adopted circuit has
   passed everything the plan demands of it.
5. **Light and heavy cases** (planner's labels).  A case is *heavy* when one X1 angle set costs more than 300
   core-seconds; the evaluator decides by timing the first column batch and multiplying by the number of batches (this
   steers scheduling only, never a verdict).  By finding 7 the heavy cases are the operator-exact 2x4 runs of about
   one layer or more: among the seed cases the spin-network HPD layer (1145 s per set) and the four two-layer cases.
   Everything at 2x3, every 2x4 term, pair and group, the duplicated-flux 2x4 layers and every start-exact case are
   light.
6. **Timing table and $C_0$.**  The seed evaluation writes `results/hc/selftest/timing_table.json`: measured
   core-seconds per (task, case, angle set).  $C_0$ (planner's label) := the core-hours of one complete X1 check (3
   random sets and $s_{10}$) of the eight operator-exact 2x4 unit cases -- one layer and two layers, HPD and HD, both
   encodings -- measured on the seeds.  From finding 7, $C_0$ is **at least 6.7 core-hours** (93 + 442 + 226 s
   measured for three sets; 3 x 1145 s and 3 x 1287 s extrapolated from one set; 3 x 1800 s as a lower bound for each
   of the three cases that did not finish; these are the unfinished duplicated-flux circuits, the finished ones cost
   about the same, 79 and 472 s for the one-layer cases).  Planner ESTIMATE, not a result: 11 to 16 core-hours.
7. **Who runs what in a round.**
   - *Proposer calls* (at most 3 at a time, one core each: 10, 11, 12): trial mode only, plus
     `hc_run_candidate.py --counts` (builds and build-only checks at both lattices, no simulation) to see 2x4 gains.
     No full mode inside a proposer call.  Cap 0.25 core-hours per call (was 0.75).
   - *After the round's calls*, `hc_round.py --round N --jobs 3 --cores 10-12` (runner-sonnet; a fourth worker on core
     9 only when `ps -eo psr,pcpu,comm` shows that core idle): count gate; full mode on the light cases of every
     gated candidate (cap 0.6 core-hours per candidate; an all-segment seed needs 0.34 and 0.55); adoption per case in
     the fixed order; assembly; then acceptance rule A6, unchanged in content: every unit that changed is verified end
     to end -- all 2x3 units, the 2x4 start units U3 and U4, and through the **heavy queue** the 2x4 units U1 and U2.
     A candidate that declares a heavy case and wins it is verified on it in the same queue.
   - The heavy queue runs in the background on the same cores, resumable, and **must be empty before the next round's
     proposer calls start**.  An entry is "adopted" only when its units have passed A6; until then it is "tentative"
     and the level file of the round is not written.  The Lean work of the round (HC6) runs alongside on one core.
   - Revocation (A6) re-verifies only the units that contained the revoked entry.
8. **Budgets** (desktop core-hours; they replace the HC5 row of section 7 and the cost paragraph).
   - Heavy queue: at most $1.25\,C_0$ per round, hard stop at $2\,C_0$ (return to the planner); round 0 costs $C_0$;
     the check P4 at the freeze (5 fresh sets) about $1.7\,C_0$.  Whole loop at most $10\,C_0$.
   - Light evaluations: at most 7.2 per round at the caps (12 candidates), expected about 2.
   - Proposer trials: at most 15 in all (60 calls).
   - ESTIMATE for all of HC on the desktop: 120 to 190 core-hours, about 220 at the caps, against "35 expected, 65 at
     the caps" in section 7.  On cores 10-12 (plus 9 when idle) that is 2 to 3 days of machine time around the clock;
     the 5-day time box of section 6 stands and is now tight.
   - If the measured $C_0$ exceeds 20 core-hours: stop before round 1 and put HC-D12 to the owner.
9. **Trial mode of the spin network.**  The 169 to 348 s of finding 7 are mostly circuit building: the raw builder
   synthesises every hop numerically at every angle set.  With the affine continuation a term is built from its stored
   law, so the 18 builds of A1.1 cost almost nothing.  The trial target is restated in A1.4 for 3 workers and is to be
   measured, not assumed.

Perlmutter is **not** used by this ruling.  It is the fallback of owner decision HC-D12.

### A1.4 HC1 done-checks, revised (they replace the done-check cell of row HC1 in section 7)

All in `results/hc/selftest.json`, `"status": "PASS"` only if every one holds; expected values are read from the
files named, never typed.

| id | check |
|---|---|
| (i-a) | counts: the seed programs reproduce every count and skeleton hash of `results/h/circuits/gate_counts.json` (already PASS; rerun after the change of `Ctx.term_ir`) |
| (i-b) | continuation: for every spin-network term at 2x3 and 2x4 the law is verified at three or more ordinary angles (same gate list as the raw builder output, parameters equal modulo the period to 1e-12); the terms, thresholds and gate counts of `results/hc/probe/p1_zero_2x3.json` and `p1_zero_2x4.json` are reproduced |
| (i-c) | seeds: the four seed segment programs and the two duplicated-flux seed passes are `valid` with reason `ok` in full mode on every declared case at both lattices, the 2x4 two-layer cases included, under `ZERO_POLICY = "continued"` (18 X2 / X3 builds, X1 at the random sets and at $s_{10}$, largest error at most 1e-10); no job reached 30 minutes |
| (ii) | planted faults, each rejected with its reason: F1-F3 `inexact`, F4 `inexact`, F5 `skeleton`, F6 `nonaffine`, F7 `gate_set`, F8 `wires`, F9 `inexact`, F10 (raw spin-network builder output) `skeleton`, F11 (phase differing between jobs, run with 3 workers) `inexact`, F12 (parameter zeroed below 1e-3) `nonaffine` |
| (iii-a) | parallel = serial: on every 2x3 case of the four tasks and on the 2x4 one-layer HD case of each encoding, the run with 3 workers and the single-process run give the same verdicts and reasons, largest errors equal to 1e-15, global phases equal to 1e-12 |
| (iii-b) | time: trial mode of each task's all-segment seed at most 120 s of wall time with 3 workers on cores 10-12; trial mode of a one-term and of a one-pair program at most 60 s on one core; every job under 30 minutes; `timing_table.json` written; $C_0$ computed from it and written with the cores used |
| (iii-c) | cache: a second full evaluation of a seed returns the same verdicts, errors and keys from the cache in under 5 % of the first run's core-seconds |
| (iv) | coverage: for the four B=1 start + layer cases the per-pattern class counts equal those of `results/hc/probe/p1_x4_coverage.json`; no seed case has a slot in between; no seed case is flagged |
| (v) | `-ln P0` check `p0check` PASS (already PASS; rerun) |

On PASS the merge moves `results/hc/BLOCKED.json` to `results/hc/logs/BLOCKED-<utc>.json` (kept, not deleted).
Escalation as in section 7, plus: a continuation law that fails its verification; (iii-a) not met; a seed case
flagged by (iv); $C_0$ above 20 core-hours.

### A1.5 Next executor step

**Step HC1c (completion of HC1), executor-opus at high effort; runs by runner-sonnet.**  Orient with graphify first
(`graphify query`, `graphify explain`, `graphify affected "Ctx"`), run `graphify update .` after the code changes.
Writes only where section 7 allows.  No edit of `src/h_*.py`, `five_encodings_skqd_v1`, `2x4_compression_using_ai_v1`,
`~/Projects/su2qc-encoding`.  No commit by the executor.

1. `src/hc_context.py`: affine continuation in `Ctx.term_ir`, `Ctx.term_ir_raw`, `Ctx.affine_continuation` (A1.1).
2. `src/hc_units.py`, `src/hc_evaluate.py`: `ZERO_POLICY = "continued"` with the sets of A1.1 item 3 and X1 at
   $s_{10}$ in full mode; X4 with the two rules of A1.2 and `ZERO_MAX = 1e-12`; `INTERPRETATIONS` items 1 and 5
   replaced by the text of the rulings, citing this amendment.
3. `src/hc_evaluate.py`, `scripts/hc_run_candidate.py`: jobs, workers, merge, cache, `--counts`, count gate,
   light / heavy decision, heavy queue, `timing_table.json` (A1.3).
4. `scripts/hc_selftest.py`, `tests_hc/`: F10-F12, checks (i-b), (iii-a), (iii-b), (iii-c), (iv); merge.
5. Runs.  Cores **10, 11, 12** (three workers); core 9 only when idle; never 0-8, 13-17 (H5) or 18-19.  Every run:
   `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 systemd-run --user --scope -p MemoryMax=6G
   -p MemorySwapMax=0 -p OOMPolicy=continue -- taskset -c 10-12 python scripts/hc_selftest.py ... --jobs 3`.  Never
   `pkill -f` or `pgrep -f`.  Order: light checks first ((i-a), (i-b), (ii), (iii-a), (iv), (v), light part of
   (i-c)); then the heavy part of (i-c) in the background.
6. Budget: one day of writing; light runs about 1.5 core-hours; the heavy part of (i-c) is $C_0$ plus the two
   duplicated-flux two-layer cases a second time (the seed segment program and the seed pass are both checked):
   ESTIMATE 14 to 20 core-hours, 5 to 7 hours of wall time on three workers.  Hard stop for the heavy part: 30
   core-hours, then `BLOCKED.json`.
7. Done: `results/hc/selftest.json` with `"status": "PASS"`, every check of A1.4.

**While the heavy part runs** (file work, runs of at most 2 minutes at `nice -n 19`): step **HC2** as in section 7,
with one addition -- `scripts/hc_structure.py` also reproduces the zero scan and the thresholds of finding 1 for every
builder; and step **HC3** as in section 7, with these additions to the specifications and briefs: `ctx.term_ir` is the
continued circuit and `ctx.affine_continuation` exists; a gate list that depends on the value of an angle is rejected
(`skeleton`); proposer calls run trial mode and `--counts` only; segments of one layer or more at 2x4 are verified at
the end of the round; the round script implements A1.3 item 7.  HC2 and HC3 budgets as in section 7 (0.5 day and 1
core-hour; 1 day and 1 core-hour).  HC4 follows as planned.  **HC5 does not start** before HC1c is PASS and the owner
has decided HC-D10 and HC-D11.

### A1.6 Decisions that need the owner (continues the table of section 9)

| id | decision | planner's recommendation |
|---|---|---|
| HC-D10 | Angles at zero (A1.1).  Option A: the loop works on the affine continuation of the spin-network circuits; X2 / X3 on 18 angle sets down to 1e-12 and at zero; X1 also at one tiny-angle set.  Option B: the executor's `small_sets` (nothing tested below 1e-8) with the restriction printed everywhere.  Separate question: should workstream H also switch its spin-network circuits to the continued form (it would touch only the package-order $L=1$ contrast, finding 6)? | **A.**  For H: no change now; note the finding in the H report |
| HC-D11 | Coverage check X4 (A1.2): judged across the sign patterns of a B=1 case, and per pattern every slot must be populated or an exact zero (at most 1e-12 in every angle set, new constant) | **yes** |
| HC-D12 | Capacity for the heavy queue (A1.3).  Option A: desktop cores 10-12 (9 when idle), about 2 to 3 days of machine time.  Option B: when H5 ends, cores 13-17 join the heavy queue.  Option C: Perlmutter CPU nodes for the heavy queue and for P4 only (exact numpy simulator, parallel along case, angle set and column batch; needs an allowlisted job of the autopilot and the usual timing record) -- needs your approval.  Option D: keep per-round A6 at 2x4 for U1, U3, U4 but run the two-layer units U2 at 2x4 only at round 0, after the last round and at the freeze (every frozen circuit still passes every check; a late failure would cost rounds) | **A now, B as soon as H5 ends.**  C or D only if the measured $C_0$ exceeds 20 core-hours; then C before D |
| HC-D13 | Cost of HC rises from "35 expected, 65 at the caps" to an ESTIMATE of 120 to 190 desktop core-hours (220 at the caps), set by the 2x4 two-layer checks; the 5-day time box stays | accept; the alternative is fewer rounds |

**For the owner, HC-D10 in plain words.**  The spin-network circuits taken over from the earlier study are produced by
a routine that switches to a different, shorter gate list when a rotation angle is extremely small (below about one
billionth of a radian) or sits on a multiple of $\pi$.  Inside that sliver two of the hop circuits are off by up to
9.3e-10, nine times the accuracy of 1e-10 that this workstream promises "for every angle".  The executor proposed to
stop testing below 1e-8, which makes the starting circuits pass by not looking where they fail.  The planner ruled the
other way: the loop uses one fixed gate list per term for every angle -- the ordinary one, with every rotation angle
following the same straight-line rule in $\theta$ that it already follows at ordinary angles -- and tests are added
down to 1e-12 and at exactly zero instead of being removed.  Measured at 2x3, this fixed-list circuit is exact to
1.8e-12 at every angle tried, including where the original is off, and at ordinary angles it is the original circuit
gate for gate (difference at most 1.1e-13), with the same gate counts.  What you sign: (1) for the spin network the
loop starts from this fixed-list version, not from the routine's raw output; (2) the skeleton and straight-line checks
run on 18 angle sets instead of 4, and the exactness check gains one tiny-angle set.  No tolerance moves and no checked
state is dropped.

**For the owner, HC-D11 in plain words.**  For the B=1 start the circuit differs per choice of relative signs in the
start state.  The plan asked that every basis state the circuit can reach is actually visited with non-negligible
weight in at least one test, so that the exactness test has really exercised the circuit everywhere.  At 2x4 this
cannot hold sign choice by sign choice: for each choice a handful of reachable states (6 to 122 of up to 36992
state-and-position slots) receive exactly zero weight at all angles (at most 2.3e-17 in ten independent tests, against
at least 3.8e-05 for all others).  The ruling: such a state is accepted for that sign choice only if it is zero to
1e-12 in every test, and it must be visited under at least one other sign choice; anything in between fails.  This is
stricter than the executor's proposal and replaces a requirement that could not be met.  The exactness test itself
(the prepared state, every sign choice, every angle set, 1e-10) is unchanged.

### A1.7 Not changed by this amendment

Tolerances X1 1e-10, X3 1e-9, X4 1e-6; the checked states (all valid states at 2x3; 500 + 2 per sector at 2x4); the
number of random angle sets (3; trial 1) and their seeds; the objective and the guard of section 1; acceptance rules
A2-A6; the families; the stop rule (5 rounds, 60 proposer calls); section 4 (Lean, physics checks P1-P6); the freeze;
the order of steps; the escalation list (extended in A1.4).  The H3 circuits, `src/h_*.py`, the two earlier compression
studies and `~/Projects/su2qc-encoding` are not touched.

---------------------------------------------------------------------------------------------------------------------

## Amendment A2: build and assembly wall limits after the per-job isolation fix (2026-12-08)

Planner (Fable 5.2), written 2026-12-08 on commit `0ec27650` plus the uncommitted evaluator changes of that day (the
fixer's per-job module isolation, the builder's parallel assembly).  Asked by the coordinator before round 4 of 5; the
owner was not available.  This amendment changes **time limits and scheduling only**.  No tolerance, checked state,
angle set, seed, acceptance rule A1-A5 or convention moves (A2.11).  It adds one owner decision, HC-D14 (cost).

Words used below.  *Build job*: one call of a program's `build` / `rewrite` (or of an assembled chain of them) for
one case, one sign pattern and one angle set, inside a worker process.  *Cold build* (planner's label): a build job
that starts from freshly loaded program modules, so nothing computed for an earlier job can be reused; since the fix
every build job is cold.  *Worker-second* (planner's label): one second of wall-clock time of one worker process.
*Pooled limit* (planner's label): the rule in force until now, one wall limit per worker for all of its jobs together,
`150 + sum over its jobs of (5 + 3 * n_factors * (1 + chain length))` seconds in evaluation (`build_timeout_s`) and
`150 + 6 * n_factors + 5 * n_jobs` in assembly (`assembly_timeout_s`).  *Runaway guard*: a limit whose only purpose
is to stop a program that never finishes.

### A2.0 What was measured for these rulings

Machine for every row: omnicommander, i7-12700KF, one thread per process.  Logical CPUs 0-15 are the two threads of
8 performance cores, 16-19 are 4 efficiency cores (`lscpu -e`); the round uses 0-13.

| # | measurement | result | source |
|---|---|---|---|
| 1 | cost of the isolation fix, one worker, counts mode | evaluation 44 jobs 361 s -> 1553 s (4.3x); assembly 59 jobs 437 s -> 3147 s (7.2x) | `scratch/fixer/hc-worker-state/REPORT.md` |
| 2 | every archived evaluation of rounds 0-3 (38 entries: 35 `ok`, 2 `build_error`, 1 `timeout`), old regime | largest ratio of a worker's wall time to its pooled limit 0.27 (`spinnet-bulk/r01-termresynth-001`, 135 s of 502 s); largest worker wall time 869 s (`dupflux-bulk/r03-flagflow-003`, a whole worker with all its jobs) | fields `worker`, `build_timeout_s` of `compress_h/archive/*/entries/*.json` |
| 3 | the one `timeout` entry, `dupflux-bulk/r01-flagflow-001` | stopped after 4198 s of wall time (the smallest of its 8 worker limits; the message prints the largest, 6354 s); the other all-segment candidates of that round built the same 1342 jobs in 227 and 252 s | same entry; `r01-finish-001`, `r01-frameshare-001` |
| 4 | spin-network assembly, fixed evaluator, 14 workers | `TimeoutExpired` at 3060 s; limits of the 14 chunks 3060 to 3125 s | `scratch/builder/choose_spin_j14.log` |
| 5 | the same jobs timed one by one (coverings 0 and 7 of all 32 units, 64 of 256 jobs, 12 processes at once on CPUs 0-11) | sum 10403 s against a summed allowance of 10082 s; single job 0.1 s to 704.0 s (U4 2x4 B0 HPD L=2, covering 0); job time over its own allowance from below 0.01 to 4.73 (U3 2x4 B0 HPD L=1: 449.3 s against 95 s) | `scratch/builder/asmt_spin_*.json`, `asm_time.py` |
| 6 | duplicated-flux assembly, fixed evaluator, 14 workers, 256 jobs | 940.8 s of wall time; worker wall times 676 to 939 s, 11361 worker-seconds in all; startup 53 to 57 s per worker; chunk limits 3000 to 3065 s | `scratch/builder/choose_dup_j14.log` |
| 7 | three round-4 bulk candidates, two cold builds of every case | spin-network `termresynth/004`: 3970 s for all 792 jobs (mean x number of jobs) against 16038 s of summed allowance (0.25), largest job 37.2 s, job over allowance up to 3.38 (2x4 `plaq1>plaq2`, allowance 11 s); duplicated-flux `termresynth/004` 7662 s against 101750 s (0.08), largest job 54.3 s; `finish/004` 5666 s (0.06), largest job 27.3 s | `scratch/builder/out_sweep_*.json`, `time_build.py` |
| 8 | the same build job at two machine loads (spin-network `termresynth/004`, 2x4 HPD layer) | 30.3 and 30.6 s in the sweep; 44.8 to 49.5 s (8 builds) in the run with eight timing processes on CPUs 0-7: a factor 1.5 to 1.6 | `out_sweep_spin_*.json`, `out_spin_nf14.json` |
| 9 | planner, 2026-12-08: the two round-4 start candidates, which the builder had not timed; two cold builds per case, six processes at once on CPUs 12-17 | spin-network `startreach/004`: 2x4 B0 HPD 293.3 and 226.9 s, 2x4 B1 HPD 272.0 and 228.6 s (allowance 173 s each); 2x4 B0 HD 186.7 and 115.4 s (allowance 137 s); 2x3 B1 HPD 87.9 and 93.5 s (allowance 125 s).  Duplicated-flux `startreach/004`: 2x4 B0 HPD 95.5 and 94.2 s, 2x4 B1 HPD 190.1 and 178.4 s (allowance 173 s; both on efficiency cores 16 and 17, so slower than the round will see) | `results/hc/probe/p2_time_build_*.json` (run with `scratch/builder/time_build.py`), job counts `p2_cases_start.json` |
| 10 | planner: number of build jobs of the end-to-end verification of the 32 spin-network units, times row 5 | 887 jobs; **extrapolation, not a measurement**: 174951 worker-seconds (48.6 worker-hours) if every unit keeps covering 0, 138074 (38.4) with covering 7; the largest single case 19041 s | `results/hc/probe/p2_verify_est.py`, `p2_verify_est.json` |
| 11 | planner: the pooled limit applied to row 10 with today's chunking (whole cases, 14 workers) | **simulation on the covering-0 times**: 1 of 14 workers at 2.09 times its limit (U3 2x4 B1 HPD + U3 2x4 B0 HPD), a second at 0.98; longest worker 27395 s | `results/hc/probe/p2_sim_verify.py`, `p2_sim_verify.txt` |

### A2.1 Findings

1. **The pooled limit is not a property of the program.**  It is a sum over whatever jobs share a worker, so the
   verdict depends on `--jobs` and on which cheap cases happen to sit next to an expensive one.  The spin-network
   `termresynth/004` uses a quarter of its summed allowance (row 7) and still reaches 0.76 to 1.05 of the limit of one
   worker in the builder's replay (`scratch/builder/simulate_chunks.py`, figures as entered in
   `notes/HC-ROUND-LOG.md`), because that worker holds the 2x4 plaquette pairs.
2. **For the round-4 candidates the pooled limit lies inside the timing noise of the machine.**  The same build takes
   1.5 to 1.6 times longer under load (row 8); 0.76 to 1.05 is narrower than that.  A `timeout` verdict would be a
   coin flip, and a rejected candidate counts against its family's retirement (section 1) with two rounds left.
3. **The allowance per job does not track cost.**  Job time over allowance spans below 0.01 to 4.73 within one run
   (row 5).  The allowance charges 3 s per factor and chain element; the real cost sits in a few programs that redo
   angle-independent work in every cold build (the start-exact chains at 2x4, the 2x4 plaquette pairs).  No multiplier
   fixes that: one large enough for the start units (3 x 4.73, about 14) is meaningless for everything else.
4. **A candidate is charged for its parents.**  `PARENT = "best"` candidates fold the adopted chain in every build.
   Both round-4 start candidates are at or over the pooled limit for that reason (row 9): taking each case alone on a
   worker, the spin-network one needs 1.07, 1.43 and 1.47 times the pooled limit on its three 2x4 cases measured, the
   duplicated-flux one 1.05 times on 2x4 B1 HPD (efficiency core).  The chain programs they inherit were accepted in
   rounds 1-3, when their cost was paid once per worker.
5. **The largest exposure is a path the question did not name: the end-to-end verification (rule A6).**  It builds
   through `evaluate_program(assembly=...)` under `build_timeout_s`.  With the measured times one worker of the
   spin-network start units needs about twice its pooled limit (row 11).  `evaluate_program` then returns `timeout`
   with no case rows, `hc_assemble.verify` marks every unit of the call `valid: False`, and `hc_round.py` treats that
   as an A6 failure and revokes `max(mine)`, an entry of round 4 (whenever the units contain one), re-assembles, times
   out again, and so on through every round-4 entry of the encoding.  A time limit would be read as "inexact circuit"
   and the innocent would be revoked, which is the round-3 false positive in a new place.
6. **Start-up is framework time.**  The first seconds of a worker (imports, `warm_up`, audit guard; up to 57 s
   measured) run before any program is loaded.  Under the pooled limit an overrun there would be reported as the
   candidate's `timeout`.

### A2.2 Ruling 1 -- the isolation stays; no cheaper build in rounds 4 and 5

Every build job keeps its own fresh program modules (`JobModules`, fixer 2026-12-08).  Sharing modules again within
a case, a lattice or a unit is **not** signed.  Reason: which module-level caches of the archived programs are
keyed completely is not known and was not measured; the ones the fixer examined (`frameshare/003`, `diagfold/002`,
`diagfold/003`) were not.  With per-job isolation a
build is a function of the job and the program files alone, and that is what makes two things true that the loop
relies on: the circuit verified in A6 is the circuit the freeze will rebuild, and a failure can be pinned on a
program.  The price is machine time on the owner's desktop (A2.9), not correctness.  Two ideas are recorded and not
adopted now: a disk cache of build results keyed by program hashes and job (sound in principle now that a build is a
pure function, but an incomplete key is the very class of fault just repaired; it would need a tester-verified key),
and a framework-provided memo for round-5 programs (the cost sits in programs already adopted, which are immutable).

### A2.3 Ruling 2 -- the limits

The pooled limits decide nothing any more.  They are replaced, for **all three build paths** (candidate evaluation,
assembly in `hc_assemble.choose`, end-to-end verification), by limits per phase of a worker and per job.

**Phases of a build worker** (planner's labels): *startup* = process start until its first job begins; *job i* =
everything `_build_one` does for job `i`, the loading of the program modules included; *end* = after its last job
(writing `out.json` and `meta.json`, exit).

**Progress file.**  `_start_worker` passes one more path, `<worker temp dir>/progress.jsonl`.  `_worker` opens it
before `_install_guard` (next to `out.json` and `meta.json`, so the guard does not apply and a program cannot open
it) and writes one JSON line, flushed at once, when a phase begins: `{"phase": "job", "index": i, "t": T}`
immediately before `JobModules()` of job `i`, and `{"phase": "end", "t": T}` immediately before it writes `out.json`
(so also after a failure); `T = time.time()`.  The parent reads the last complete line (a last line without its
newline is ignored).  Parent and worker are on one host, so `now = time.time()` of the parent is on the same clock.
The decision is one pure function of (the parent's start time of the worker, the last line or none, now), so that
it can be tested without processes (T13).  A limit is hit only when the elapsed time is strictly greater.

| id | applies to | a limit is hit when | constant |
|---|---|---|---|
| L1 | every worker, every path | there is no line yet and $\mathrm{now} - s_k > T_{\mathrm{fw}}$, $s_k$ = the parent's start time of worker $k$ (the interpreter start is inside the limit) | $T_{\mathrm{fw}}$ = `BUILD_STARTUP_S` = 150 s (value unchanged) |
| L2 | every worker, every path | the last line is `job i` and $\mathrm{now} - t_i > T_{\mathrm{job}}$ | $T_{\mathrm{job}}$ = `BUILD_JOB_LIMIT_S` := `JOB_LIMIT_S` = 1800 s (new name, existing constant) |
| L3 | every worker, every path | the last line is `end`, the process is still alive and $\mathrm{now} - t_{\mathrm{end}} > T_{\mathrm{fw}}$ | 150 s |
| L4 | candidate evaluations only: `evaluate_program` called with `assembly=None` (round candidates, seeds, proposer trials through `hc_run_candidate.py`) | $\sum_k \left(e_k - s_k\right) > T_{\mathrm{tot}}$, the sum over the workers of the run, $s_k$ = the parent's start time of worker $k$, $e_k$ = the time the parent first saw it finished, or now while it runs | $T_{\mathrm{tot}}$ = `BUILD_TOTAL_LIMIT_S` := 172800 s (48 worker-hours; new constant) |

The polling interval stays 0.1 s.  On any hit every worker of the run is killed, as today.  The limits are read from
the module constants at call time (so a test can patch them).  There is **no** command-line flag, environment
variable or per-round argument for them: a limit that decides a verdict is changed by a plan amendment, not by the
person who launches a round.  The `timeout` argument of `run_assembly` and of `_run_worker` and the `timeouts`
argument of `run_builds` are removed (no caller passes one: `hc_assemble.py`, `hc_selftest.py` and the tests call
`run_assembly` without it).  `build_timeout_s` and `assembly_timeout_s` stay as pure functions with a corrected
docstring ("reference figure of the retired pooled limit; decides nothing"); `BUILD_PER_JOB_S` = 5 and
`BUILD_PER_FACTOR_S` = 3 keep their values and remain as chunk weights (A2.5) and in that reference figure.

**Why these numbers.**
- $T_{\mathrm{job}}$ = 1800 s is not new: it is the 30-minute rule that Amendment A1.3 item 1 already applies to
  every job of the loop ("a seed job that reaches 30 minutes is a planner matter, not a verdict").  A build job is a
  job.  The largest cold build measured is 704.0 s (row 5), 0.39 of the limit, taken with 12 processes running at
  once; with the load factor 1.6 of row 8 applied on top it would be 1130 s.  Every worker of rounds 0-3 finished
  *all* of its jobs in at most 869 s (row 2), so no archived program had a build job near 1800 s.  The limit is the
  same number for every encoding, task, lattice and unit: it cannot favour one of them.
- A hung job is therefore stopped after 1800 s plus one polling interval, wherever it sits; a hung start-up or exit
  after 150 s.  Nothing can block a round without bound: a run of $W$ workers and $n$ jobs uses at most
  $300\,W + 1800\,n$ worker-seconds, and a real hang ends the run at its first hit.
- $T_{\mathrm{tot}}$ exists because L2 alone would let a candidate that is slow but not hung use up to
  $1800\,n$ worker-seconds (671 worker-hours for the 1342 jobs of an all-segment bulk candidate).  48 worker-hours is
  3.4 hours of wall time on the round's 14 workers.  The largest need extrapolated for a round-4 candidate is
  7.0 worker-hours for the four cases measured of the spin-network `startreach/004` (127 of its 351 jobs; row 9 times
  the job counts of `p2_cases_start.json`; its other eight cases, not timed, are the 2x3 and start-only ones and the
  2x4 B1 HD layer); the bulk candidates of row 7 need 1.1 to 2.1 worker-hours.  It is a sum over workers and so does
  not depend on how the jobs are split (the start-up of each worker, at most 57 s measured, is inside it and is below
  0.5 % of the limit for 14 workers).
- L4 does not apply to assembly and verification.  They rebuild programs that already passed their own evaluation;
  their total is bounded by L2; and nothing can be "rejected" there (A2.4).  The spin-network verification alone is
  extrapolated at 38 to 49 worker-hours (row 10).

**The coordinator's options, for the record.**  A larger multiplier on the pooled limit: rejected (findings 1 and 3).
An explicit timeout per round passed through `choose`: rejected (a verdict-deciding number set at launch).  Chunks
weighted by each program's measured build time: not needed for the limit any more, because with L2 the split affects
wall time only; and cold build times do not exist for the entries of rounds 1-3.  A cheaper isolated build: A2.2.

### A2.4 Ruling 3 -- what a hit means on each path

A time limit carries no information about exactness.  It may reject the candidate that was being built.  It may
never revoke an entry.

| path | L2 or L4 hit | L1 or L3 hit |
|---|---|---|
| candidate evaluation | `valid: False`, reason `timeout`, message `build job <case> <tag> exceeded 1800 s` or `build total exceeded 172800 worker-s`, new field `timeout` (A2.7); archived as invalid, as today | `BuildFrameworkTimeout` propagates; nothing is archived; the round stops.  The coordinator runs the round again once (it resumes); a second occurrence goes to the planner |
| assembly (`run_assembly` inside `choose`) | `AssemblyTimeout`.  `hc_round.main` catches it beside `AssemblyError`, writes `compress_h/levels/assembly-rNN-FAILED.json` with `{"round", "assembly_timeout": <the record>, "provenance"}`, prints one line and returns 3.  `withdraw_assembly_crasher` is **not** called (the owner's crasher rule of 2026-12-07 is for a program that raises, and names it; a timeout names a job, not a guilty program) | as above |
| end-to-end verification (`hc_assemble.verify`) | `evaluate_program` returns reason `timeout`; `verify` reports the units with `evaluated: False`.  `hc_round.main` must test for this **before** it forms `bad`: if any unit of `todo` has `evaluated` false and reason `timeout`, it writes `assembly-rNN-FAILED.json` with `{"round", "verification_timeout": {"units": [...], "message": ...}, "provenance"}` and returns 3.  **No revocation.** | as above |

Exit code 3 is a planner matter, as it already is for the other A6 stops: the coordinator sends the FAILED file to
the planner and does not raise a limit, revoke an entry or drop a unit on its own.

New exception types in `src/hc_evaluate.py`:
- `BuildTimeout(Exception)` with `.kind` (`"job"` or `"total"`), `.index` (index in the run's job list; for
  `"total"` the lowest index among the jobs running at the hit), `.elapsed_s`, `.limit_s`.  Raised by `run_builds`
  and `_run_worker` in place of `subprocess.TimeoutExpired`.
- `BuildFrameworkTimeout(RuntimeError)` with `.phase` (`"startup"` or `"end"`), `.worker` (chunk number),
  `.elapsed_s`, `.limit_s`.  `evaluate_program` and `run_assembly` do not catch it.
- `AssemblyTimeout(RuntimeError)`, which must **not** derive from `AssemblyError`, with
  `.timeout = {"kind", "index", "case", "tag", "elapsed_s", "limit_s"}`.

### A2.5 Ruling 4 -- scheduling

1. **Evaluation chunks are formed from single jobs, not whole cases.**  `_chunks` gives each job the weight
   $w_j = 5 + 3\,\max(1, n_f)\,(1 + \text{chain length})$ (`BUILD_PER_JOB_S`, `BUILD_PER_FACTOR_S`; for an assembled
   job the chain is the concatenation of its pieces' chains, as `assembly_job` already sets it), takes the jobs by
   decreasing weight (ties: lower job index first), puts each on the chunk with the smallest load so far (ties:
   lowest chunk), and lists the job indices of a chunk in ascending order; at most `jobs` chunks, none empty.
   Whole cases were kept together for a memoisation that no longer exists.  Because the jobs of one case have equal
   weight they are dealt round the workers, so the split is even whatever the true cost per case is.  Extrapolated
   effect on the spin-network verification: the longest worker falls from 27395 s (row 11) towards
   174951 / 14, about 12500 s.  Safe because a build depends on the job alone (A2.2); test T10 checks it.
2. `assembly_chunks` is unchanged.
3. No cost-weighted chunks in rounds 4 and 5.  The per-job times are recorded from now on (A2.7).
4. Every evaluation worker may now warm up both lattices, as assembly workers already do.  Before round 4 the builder
   runs one 14-worker evaluation inside the round's scope (`MemoryMax=17G`) and records its `MemoryPeak`; if it does
   not fit, the number of workers is reduced, not a limit.

### A2.6 Ruling 5 -- rounds 1 to 3: nothing is re-evaluated

- **The one `timeout` verdict stands.**  `dupflux-bulk/r01-flagflow-001` (row 3) was stopped under the old, faster
   regime after 4198 s where two sister candidates needed 227 and 252 s for the same jobs.  Its own successor states
   the cause (`flagflow/002-flag-transition-local.py`, `DISCOVERY`): the choice of literals was a product over
   $3^{\text{pairs}}$, $3^{12}$ at 3.6 s per build for one layer and $3^{24}$ for a 2x4 two-layer case.  By the
   proposer's own figures that is $3.6 \times 3^{12}$ = 1.9e6 s (22 days) for one build job (a figure computed here
   from the docstring, not measured by the evaluator), a thousand times L2.  It fails the new rule as it failed the
   old one.  Its idea was resubmitted as 002 with a dynamic program and adopted in round 2, so nothing was lost.
- **No candidate of rounds 1-3 was disadvantaged by time.**  Their builds were faster than they would be now and
   were judged against the same formula; apart from the one above, the largest use of a worker's limit was 0.27
   (row 2).
- **No candidate of rounds 1-3 would fail the new limits either.**  Every worker finished all its jobs in at most
   869 s, so no single cold build can have needed 1800 s (a cold build of a job does a part of what its worker did);
   the caveat is a build that a wrongly keyed cache cut short, and the fixer's rebuild of all 64 kept units (112 of
   112 builds identical) found no such case.  The round-4 candidates face the same L2 and L4 as anything evaluated
   from now on, and no build measured so far uses more than 0.39 of L2.  The archived verdicts of validity rest on X1-X5
   of the built circuits, not on build time, and are not touched by this ruling.
- The archived entries keep their old fields (`build_timeout_s`); nothing in the archive is rewritten.

### A2.7 Records (machine-readable; a report line is generated from them, never typed)

- Worker `meta.json`: new key `job_s`, the wall seconds of each finished job (`_collect_worker`'s exact key check
  is extended by it).  `run_builds` returns it per chunk together with the chunk's job indices.
- Evaluation result: `build_limits` = `{"startup_s", "job_s", "total_s" (null when L4 is off)}`; `build_job_s` =
  `{case key: {"n", "sum_s", "max_s"}}`; `build_worker_s` (the L4 sum at the end); `build_pooled_reference_s`
  (150 x number of chunks + the sum of the $w_j$) in place of `build_timeout_s`, which is no longer written (no code
  outside `hc_evaluate.py` reads it); on a hit `timeout` = `{"kind", "case", "tag", "index", "elapsed_s",
  "limit_s"}`.
- `choose`: every candidate record gains `build_s`; `run_assembly`'s stats carry `job_s` per chunk.
- `hc_report.py`: the round page prints the `timeout` record of a rejected candidate and, per evaluated candidate,
  `build_worker_s` and the largest `max_s`.

### A2.8 Tests that must exist before round 4 is launched

New files `tests_hc/test_hc_build_limits.py` and `tests_hc/test_hc_round_timeouts.py`; limits are patched to a few
seconds on the module constants; a test program may wait either through a busy loop or by adding `time` to
`E.IMPORT_WHITELIST` in the test (test-only, the production whitelist is not changed).  Fixed seeds where anything
is random.  T8 must be shown to **fail on the code before this change** (there a `revoked` record appears) and pass
after it; it is run against a copy of the pre-change files, as the fixer did under
`scratch/fixer/hc-worker-state/head/`, never through `git stash` (the working tree holds other uncommitted work).

| id | test |
|---|---|
| T1 | a candidate whose build never returns in one job: reason `timeout`, `timeout["kind"] == "job"`, the case and tag of that job named, returned within the patched job limit plus 5 s, no worker process left alive |
| T2 | the retired rule is gone: with `build_timeout_s` and `assembly_timeout_s` patched to return 0.0, an ordinary 2x3 evaluation still ends with reason `ok` and an ordinary `run_assembly` still returns its IRs; `run_builds` has no `timeouts` parameter and `run_assembly` no `timeout` parameter |
| T3 | independence of the split: the programs of T1 and T2 give the same `valid` and `reason` with `jobs=1` and `jobs=3` |
| T4 | L4: with the total limit patched below the sum of the job times, reason `timeout`, kind `"total"`; the same jobs through `evaluate_program(assembly=...)` or `run_assembly` (L4 off) are not stopped |
| T5 | L1 / L3: with `BUILD_STARTUP_S` patched to 0.01 s `evaluate_program` raises `BuildFrameworkTimeout` (it does not return a result with reason `timeout`), and `hc_archive.add` on that program leaves the archive without a new entry |
| T6 | `run_assembly` with a pass that never returns, `n_workers=2`: `AssemblyTimeout`, not an `AssemblyError`; `.timeout["tag"]` is the job's tag; both workers gone |
| T7 | `hc_round.main` when `choose` raises `AssemblyTimeout`: returns 3, `assembly-rNN-FAILED.json` holds `assembly_timeout`, `withdraw_assembly_crasher` was not called, every `loop.json` is byte-identical before and after |
| T8 | `hc_round.main` when `verify` returns units with `evaluated: False`, reason `timeout`, in a round that has an adopted entry of its own: returns 3, the FAILED file holds `verification_timeout`, no `revoked` record, every `loop.json` byte-identical |
| T9 | records: `job_s` has one non-negative number per finished job and its sum is at most `worker_wall_s`; the result carries `build_limits`, `build_job_s`, `build_worker_s`, `build_pooled_reference_s` and no `build_timeout_s` |
| T10 | job-level chunks: for a plan of one case with 6 jobs and `n = 3`, three chunks of two jobs each, every job index once, each chunk ascending; for `n = 20`, six chunks of one job; a 2x3 case evaluated with `jobs=1` and `jobs=3` gives the same `ir_sha256`, skeleton hash and cost key for every build |
| T11 | unchanged and passing: `tests_hc/test_hc_worker_state.py` (isolation), `test_hc_assembly_parallel.py`, `test_hc_assembly_crasher.py`, `test_hc_worker_death.py`; the whole of `pytest -q tests_hc` (49 tests before this change) |
| T12 | constants: `BUILD_JOB_LIMIT_S == JOB_LIMIT_S == 1800.0`, `BUILD_STARTUP_S == 150.0`, `BUILD_TOTAL_LIMIT_S == 172800.0`, `BUILD_PER_JOB_S == 5.0`, `BUILD_PER_FACTOR_S == 3.0`, and the tolerances `TOL_X1 == 1e-10`, `TOL_X3 == 1e-9`, `COVER_MIN == 1e-6`, `ZERO_MAX == 1e-12` |
| T13 | the pure decision function of A2.3 at its boundaries, without processes: no line and elapsed exactly 150 s is no hit, 150.001 s is `("startup", ...)`; a `job` line at exactly 1800 s no hit, 1800.001 s `("job", ...)`; an `end` line likewise at 150 s; the L4 sum exactly at the limit no hit, above it a hit; L4 off (`None`) never hits |

No existing assertion is edited, removed or skipped.  The planted-fault checks of `scripts/hc_selftest.py` (F1-F12)
are not touched by this change and are not re-run for it; the parallel-equals-serial check (iii-a) of A1.4 is re-run
on the 2x3 cases of one task after T10 passes (it is the same statement on real programs).

### A2.9 Cost, and owner decision HC-D14

The fix makes every round dearer, and the round-4 figure below is an **ESTIMATE** assembled from the rows of A2.0,
not a result.

| part of round 4 | worker-hours | basis |
|---|---|---|
| spin-network assembly (`choose`, 256 jobs), per call | 11.6 | builder: 64 jobs timed, times 4 (row 5) |
| spin-network verification builds, if every unit is re-verified | 38 to 49 | row 10 |
| duplicated-flux assembly, per call | 3.2 | measured (row 6) |
| duplicated-flux verification builds | about 11 | 887 jobs at the mean of row 6; not measured |
| builds of the 10 candidates | about 25 | 14.9 from the five candidates timed, two of them only in part (rows 7 and 9); the other five assumed to cost what the timed bulk candidates cost |
| X1 simulation | not estimated here; the last resume of round 3, old regime, used 19.9 core-hours in all | `assembly-r03.json` |

That is roughly 90 to 100 worker-hours of builds, 7 hours of wall time on 14 workers if the split were perfect, plus
the simulation, plus another `choose` and verification for every revocation.  The level records of rounds 0-3 hold
74.7 core-hours (`assembly-r00..r03.json`, 268905 core-s); the stopped attempts of round 1, resumes 1 to 3 of
round 3 and the seed checks of HC1 are not in them, so the true total so far is higher and was not summed here.
Owner decision HC-D13 accepted 120 to 190 core-hours for all of HC, 220 at the caps, in a 5-day time box that began
on 2026-12-03.  Round 4 is expected to reach or pass the 190 and may reach the 220; round 5, the freeze and check P4
go beyond it, and the time box has run out.

| id | decision | planner's recommendation |
|---|---|---|
| HC-D14 | Cost after the isolation fix.  A: accept about 100 more core-hours per remaining round on the desktop (cores 0-13).  B: close the loop after round 4 with the verdict `BUDGET_REACHED`.  C: commission a tester-verified cache of build results before round 5 (A2.2) | **Round 4 runs now** under A: it is desktop time on the cores the owner released on 2026-12-07 ("use more resources, keep 2 threads free"), a round can be stopped and resumed at no loss, and waiting costs a night of idle machine.  This is a recommendation, not an owner decision: if the coordinator reads the 220 of HC-D13 as a hard cap, it holds round 4 and asks.  The choice between A, B and C is put to the owner **before round 5**, with the measured cost of round 4 |

**For the owner, in plain words.**  A proposed circuit program is run in a separate process with a stopwatch, so
that a program that never finishes cannot hold up a round.  Until now the stopwatch ran over a whole batch of builds
at once.  After yesterday's fix every build starts from scratch, builds take 4 to 7 times longer, and the batch
stopwatch would have stopped correct programs, and in one place would have made the round throw out this round's
improvements one after another for being "wrong" when they were only slow.  The new rule times each single build
(30 minutes at most; the slowest real one measured takes under 12 minutes), caps one candidate at 48 hours of
summed process time, and says that running out of time can reject the candidate being tested but can never remove
an already accepted improvement: in that case the round stops and asks.  No accuracy requirement changes.

### A2.10 Next executor step, and what the coordinator does

**Builder (executor-opus at high effort), one step.**  Orient with graphify first (`graphify explain
"noisy_encodings_skqd_v1/src/hc_evaluate.py::run_builds"`, `graphify affected "run_builds"`), run `graphify update .`
after the change if it fits in memory (it did not on 2026-12-05; say so if it still does not).  Files:
`src/hc_evaluate.py` (`_worker`, `_start_worker`, `_collect_worker`, `_run_worker`, `run_builds`, `run_assembly`,
`_chunks`, `evaluate_program`, the constants and three exception types), `src/hc_assemble.py` (`choose`: `build_s`),
`scripts/hc_round.py` (the two stops of A2.4), `scripts/hc_report.py` (A2.7), `tests_hc/` (A2.8).  Not `src/h_*.py`
(in particular not `src/h_chunk.py`), not `compress_h/programs/`, not the archive.  No commit by the builder.
Done-check: `pytest -q tests_hc` green with T1-T13; T8 shown red on a copy of the pre-change code; the
`MemoryPeak` of A2.5 item 4 recorded in `scratch/builder/`.

**Tester**, independently: reruns `pytest -q tests_hc`; reruns check (iii-a) on the 2x3 cases of `spinnet-start`;
confirms by `git diff` that no tolerance constant and no existing assertion changed.

**Coordinator.**  Round 4 is launched only after the tester's PASS, in the scope used for the last resume of
round 3 (14 workers, cores 0-13, `MemoryMax=17G`, `OOMPolicy=continue`; cores 18-19 stay free).  Exit code 3 with a
`*_timeout` record: to the planner, no manual revocation.  A revocation printed with reason `build_error` (below):
report it to the planner before the level record is used.  The round-5 prompts tell every proposer: each build job
starts from freshly loaded modules, so module-level caches do not survive from one build to the next; the limits are
1800 s per build job and 48 worker-hours per program; `hc_run_candidate.py` applies the same limits.

Escalation back to the planner: any L2 hit in assembly or verification; an L4 hit; a second
`BuildFrameworkTimeout`; T8 not red on the old code (then finding 5 is wrong and this amendment is to be
re-read); `MemoryPeak` above 17 GiB at fewer than 8 workers.

### A2.11 Not changed, and not decided here

Not changed: tolerances X1 1e-10, X3 1e-9, X4 1e-6, the structural zero 1e-12; the checked states, angle sets and
seeds; the objective, the guard of section 1 and acceptance rules A1-A5; rule A6 for a unit that **was evaluated**
and failed a check; the crasher rule of 2026-12-07 for a program that raises in `choose`; the stop rule (5 rounds, 60
proposer calls, retirement after two rounds); the memory limit of a build worker; the X1 job limits of A1.3; the
per-job isolation; `src/h_chunk.py`; the archive.

Not decided here (open planner items): (1) the choice of the entry to revoke in A6 (`max(mine)` is not evidence; a
search that tests which entry makes the unit fail is still to be specified); (2) a unit that could not be verified
because a build raised or its worker was killed (`evaluated: False`, reason `build_error`) still goes to A6 as a
failure, with the same risk of revoking an innocent entry as finding 5; this amendment closes that path for
`timeout` only, because the crasher rule is an owner decision; (3) the two ideas of A2.2.
