# Research 003 — pattern-complete covers for the verification of term circuits and for the M7 evaluator

- **Date:** 2026-11-17
- **Git commit at writing:** `5cc3b73b` (su2qc-skqd, master; M1–M6 closed, tag `fenc-milestone-6` at `7aded1b4`)
- **Prompt in force:** `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (locked `fenc-acceptance-v2`); this note supports its amendment `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md`
- **Related:** `reports/audits/003-m3-m4-gate.md` (note N1 and its evidence A2–A4), `reports/research/002-skqd-protocol-and-hopping-compression.md` (R002 §c.3, the evaluator design this note amends), `reports/tests/013`, `017`, `019` (full-basis checks), `docs/METHODS.md` §8 and §14
- **Author:** planner. All numbers below come from the scripts and logs named next to them, run on the committed production code (`src/fenc`, read only), conda env `coding`, one BLAS thread, `taskset -c 15-17`. Paths are relative to `five_encodings_skqd_v1/`.

Words used. *Label* = the package's name of a physical basis state. *Sector* = fixed baryon number $B$; all checks use $2B\in\{0,2\}$. *Codec* = map between labels and bit strings; *unit codec* = one bit string (code word) per label (`spinnet`, `lsh`); `twelve` encodes a label as a superposition of bit strings. *Term circuit* = circuit for $e^{-i\theta H_\gamma}$ of one Hamiltonian term $\gamma$ (a hop over one link, a plaquette, the diagonal part); it acts on the data qubits `tc.qubits` (called $Q$ here) and on ancillas. *Data pattern* (my label) = the bits a bit string shows on $Q$. *Label cover* (the study's "local cover") = one basis state per distinct local label of the term. *Pattern-complete cover* (my label) = a set of basis states that shows every data pattern occurring in the sectors. *Column* = one basis state used as input of the check. *Negative control* = a deliberately wrong circuit that a sound check must reject. *Evaluator* = the deterministic program of the M7 loop that decides whether a proposed circuit is valid.

## 1. What was asked and what was decided

Asked (audit 003 N1): the production "local cover" of `src/fenc/verify.py` gives one input per local label. The *operator* depends on that label only, but the *circuit* also reads qubits the label does not fix. Is that a real gap, what closes it, at what cost, and what must the M7 evaluator use?

Decided:
1. The gap is real and is closed by construction with a **pattern-complete cover** (§4, option B). It contains the label cover, so no column verified so far is dropped.
2. For `twelve` the cover is label-based (occupations $n_z$ of the sites between the ends of a hop, instead of their parity). This replaces the audit's "label key plus structural CZ argument": it needs no assumption about the circuit, costs at most 1.5 times the columns, and makes the column error of every basis state *equal* to that of a cover state (§3).
3. The evaluator's local problems are already pattern complete *if built as plan 003 says*; this is now locked by tests, and the lattice run of mode `full` uses the pattern-complete cover (§6).
4. Sampling columns (the 400-column cap of the 2×4 test rows) is kept where it is but is not relied on for circuits written by the proposer (§7, literature).

## 2. How large the gap is (script `scratch/planner/p004/proto_patterns.py` → `proto_patterns_2x2_2x3.json`, `proto_patterns_2x4.json`)

For every hopping and plaquette term of the general circuits: the data patterns shown by `verify.local_cover` against those shown by all basis states of both sectors (for `twelve`: over all bit strings, by the product structure of the encoding, checked against brute force over `codec.encode` at 2×2 and 2×3); then `verify.term_error` on the pattern-complete cover at both parameter points $(g^2,m)=(4,0.75),(2,0.375)$, $\theta=\Delta t_{B=0}$.

| encoding | lattice | hop terms | label cover misses patterns (terms) | worst term: shown / all patterns | hop columns, label → pattern cover | max error, hops (both points) | max error, plaquettes | slowest hop / plaquette run |
|---|---|---|---|---|---|---|---|---|
| `twelve` | 2×2 | 4 | 2 (hop0, hop2) | `hop2` 163 / 181 | 160 → 176 (+16) | $5.8\cdot10^{-14}$ | $3.1\cdot10^{-14}$ | 0.06 s / 0.02 s |
| `twelve` | 2×3 | 7 | 4 (hop0, hop2, hop3, hop5) | `hop5` 197 / 256 | 846 → 1106 (+260) | $1.7\cdot10^{-13}$ | $1.2\cdot10^{-13}$ | 0.09 s / 0.19 s |
| `twelve` | 2×4 | 10 | 6 (hop0, hop2, hop3, hop5, hop6, hop8) | `hop6` 192 / 256 | 1716 → 2368 (+652) | $2.4\cdot10^{-13}$ | $6.1\cdot10^{-13}$ | 4.77 s / 30.44 s |
| `spinnet` | 2×2 | 4 | 0 | `hop0` 34 / 34 | 160 → 160 (+0) | $2.1\cdot10^{-15}$ | $4.9\cdot10^{-15}$ | 0.35 s / 0.00 s |
| `spinnet` | 2×3 | 7 | 2 (hop2, hop3) | `hop2` 85 / 156 | 846 → 988 (+142) | $9.7\cdot10^{-15}$ | $1.2\cdot10^{-14}$ | 0.05 s / 0.10 s |
| `spinnet` | 2×4 | 10 | 4 (hop2, hop3, hop5, hop6) | `hop2` 78 / 156 | 1716 → 2210 (+494) | $1.6\cdot10^{-14}$ | $2.0\cdot10^{-14}$ | 5.04 s / 28.23 s |
| `lsh` | 2×2 | 4 | 2 (hop0, hop2) | `hop2` 40 / 46 | 160 → 168 (+8) | $4.4\cdot10^{-15}$ | $8.6\cdot10^{-15}$ | 0.01 s / 0.01 s |
| `lsh` | 2×3 | 7 | 4 (hop0, hop2, hop3, hop5) | `hop3` 94 / 251 | 846 → 1208 (+362) | $1.2\cdot10^{-14}$ | $1.7\cdot10^{-14}$ | 0.07 s / 0.11 s |
| `lsh` | 2×4 | 10 | 6 (hop0, hop2, hop3, hop5, hop6, hop8) | `hop6` 78 / 255 | 1716 → 2838 (+1122) | $1.7\cdot10^{-14}$ | $2.5\cdot10^{-14}$ | 6.67 s / 28.59 s |

Reading.
- The label cover misses data patterns for 18 of the 42 hopping terms of the unit codecs and for 12 of the 21 of `twelve`. All 30 are $x$-links, which jump over one site (site index $2x_1+x_2$: an $x$-link joins sites $x$ and $x+2$). The $y$-link hops and all plaquettes are complete under the label cover (their data qubits are fixed by the labels of the touched vertices).
- This reproduces the audit: 18 unit-codec cases, `spinnet` 2×4 `hop3` 170 of 340, `lsh` 2×4 `hop5` 192 of 556, `lsh` 2×2 `hop0` 44 of 46; 2128 added columns per parameter point for the unit codecs (audit A3: 4256 over two points); `twelve` 2×3 unreached 21 / 23 / 43 / 59 patterns for hop0 / 2 / 3 / 5 (audit A4). The largest error on the added columns is $1.7\cdot10^{-14}$ (unit codecs) as in A3.
- Today's circuits are exact on every pattern: largest hop error $1.7\cdot10^{-14}$ (unit codecs), $2.4\cdot10^{-13}$ (`twelve`); the per-term values equal the committed `results/verify/general_*.json` values to the digits printed (e.g. `spinnet` 2×4 `hop3` $1.58\cdot10^{-14}$), i.e. the added columns do not raise any term's maximum.
- Cost: all hop terms of all encodings and lattices at both points take 138 s on one core; with the plaquettes (unchanged covers) 370 s. Building a cover takes $\le0.1$ s for the unit codecs.

## 3. Why a pattern-complete cover is enough — the statement and its measurement

Unit codecs. Write the code word of label $b$ as (pattern $p(b)$ on $Q$, other bits $e(b)$). If the encoded term is *local on $Q$*,

- (L1) $[H_\gamma]_{b'b}\neq0\Rightarrow e(b')=e(b)$ and $b'$ lies in the sectors,
- (L2) $[H_\gamma]_{b'b}=h_{p(b')p(b)}$ for one matrix $h$ on the patterns,
- (L3) closure: $h_{p'p(b)}\neq0\Rightarrow(p',e(b))$ is a code word of the sectors,

then by induction on powers of $H_\gamma$
$$e^{-i\theta H_\gamma}|{\rm enc}(b)\rangle=\big(e^{-i\theta h}|p(b)\rangle\big)\otimes|e(b)\rangle ,$$
and since the circuit acts on $Q$ and ancillas only, the column distance
$$d_\varphi(b)=\big\|U_{\rm circ}|p(b)\rangle|0\rangle-e^{i\varphi}\,e^{-i\theta h}|p(b)\rangle|0\rangle\big\|_2+\text{removed norm}$$
depends on $b$ through $p(b)$ only. A cover that shows every pattern therefore has the same maximum as the whole sector, for every phase $\varphi$. L1–L3 hold for every hop and plaquette term of `spinnet` and `lsh` on the three lattices (locked test `tests/acceptance/m3/test_pattern_cover.py::test_M3_P1_*`, helper `conftest.term_locality`; all six rows, 2×4 included, pass in `scratch/planner/p004/logs/final_prod_m3_full.log`). L3 is stronger than what the package's `reference_sim.localize` asserts (it checks the blocks on the local states *present* in an environment); it is needed for the induction and it holds.

`twelve`, hop $x\to y$ over the sites $z$. $|{\rm enc}(b)\rangle=|j\rangle\otimes\bigotimes_v|T_v\rangle$; $Q$ = modes of $x$, $y$, $z$ and the three qubits of the link, on which the qubit-level hopping operator acts (METHODS §4). Splitting each vertex tensor into its part on $Q$ and the rest, $|T_v\rangle=\sum_\sigma|\phi^v_\sigma\rangle_Q|\sigma\rangle$, and using that the spectator parts are orthonormal,
$$d_\varphi(b)^2=\sum_{\sigma_x,\sigma_y}\sum_wP_z(w)\,\Big\|D\;\phi^x_{\sigma_x}\otimes\phi^y_{\sigma_y}\otimes|j_\ell\rangle\otimes|w\rangle\Big\|^2,\qquad D=U_{\rm circ}-e^{i\varphi}e^{-i\theta K_Q},$$
(the removed norm has the same form). $P_z(w)$ = weight of the mode pattern $w$ of a site between. The Gauss law fixes $w$ once $n_z$ and the spectator link bits are given, so $P_z$ depends on $n_z$ only: measured over every vertex, every local label and the three lattices (`proto_equal_columns.py` → `proto_equal_columns.json`, key `mode_pattern_weights_min_max`): $n=0$: pattern 00 with weight $1$; $n=2$: 11 with weight $1$; $n=1$: 01 and 10 with weight $0.5$ each (min/max over all cases $0.49999999999999967$ / $0.5000000000000003$). Hence $d_\varphi(b)$ depends on $b$ only through the local labels of $x$, $y$ and the occupations $n_z$ — not through the parity alone, because $n_z=0$ shows 00 and $n_z=2$ shows 11.

Measured directly (same script; wrong circuits so that the distances are not all zero; one phase fitted on *all* basis states of both sectors):

| encoding, term | wrong circuit | basis states | groups | spread of $d_\varphi$ inside a group | max $d_\varphi$, all states | max on the label cover | max on the pattern cover |
|---|---|---|---|---|---|---|---|
| `spinnet` 2×3 `hop2` | angle $1.3\theta$ | 1103 | 156 patterns | 0 | 0.0469 | 0.0469 | 0.0469 |
| `spinnet` 2×3 `hop2` | sign flip of one missed pattern | 1103 | 156 | 0 | 2.000 | $5.1\cdot10^{-15}$ | 2.000 |
| `lsh` 2×3 `hop3` | angle $1.3\theta$ | 1103 | 251 patterns | 0 | 0.0469 | 0.0469 | 0.0469 |
| `lsh` 2×3 `hop3` | sign flip | 1103 | 251 | 0 | 2.000 | $4.2\cdot10^{-15}$ | 2.000 |
| `twelve` 2×3 `hop5` | angle $1.3\theta$ | 1103 | 117 keys | $1.2\cdot10^{-13}$ | 0.0469 | 0.0469 | 0.0469 |
| `twelve` 2×3 `hop5` | sign flip | 1103 | 117 | $1.2\cdot10^{-13}$ | 1.000 | $1.4\cdot10^{-13}$ | 1.000 |
| `twelve` 2×2 `hop2` | sign flip | 58 | 46 | 0 | 1.000 | $5.7\cdot10^{-14}$ | 1.000 |
| `lsh` 2×2 `hop0` | sign flip | 58 | 46 patterns | 0 | 2.000 | $3.8\cdot10^{-15}$ | 2.000 |

The label cover is blind to the sign flip (it reports rounding noise); the pattern cover reports exactly the sector maximum. A generic error (wrong angle) is seen by both — which is why the M3/M4 checks and negative controls never exposed the gap.

## 4. Methods compared

| | A. label cover + argument about the circuit | **B. pattern-complete cover (chosen)** | C. every basis state of both sectors | D. random columns |
|---|---|---|---|---|
| what is tested | one state per local label | one state per data pattern (unit) / per key incl. $n_z$ (`twelve`) | all 58 / 1103 / 21777 states | a seeded subset |
| guarantee | none for qubits the label does not fix; needs a per-circuit argument (e.g. "only CZ touch the between qubits") that a proposer-written circuit need not satisfy | exact: $\max_{\rm cover}d_\varphi=\max_{\rm sectors}d_\varphi$, given L1–L3 (tested) or the product form of the `twelve` encoding | exact by definition | probabilistic; a defect on one pattern is seen with probability ≈ (columns showing it) / (columns) |
| columns at 2×4, worst term | 340 | 704 (`lsh` `hop5`) | 21777 | 400 (cap of the 2×4 test rows) |
| cost per hop term at 2×4 | 0.16–5.11 s (`wall_s` of the committed `results/verify/general_*_2x4.json`, circuit build included) | 0.32–6.67 s (§2, `term_error` only) | 214–411 s measured for the diagonal term of one encoding with the generic reference route (55 chunks of 400; `p004/logs/proto4_m7_slow.log`, W7 before the diagonal shortcut); a hop exponential is denser | as A |
| fit | in place | one function + three call sites; evaluator and tests reuse it | too slow for the evaluator's inner loop (tens of minutes per candidate) | in place (kept for the old 2×4 test rows only) |

B has C's guarantee at A's cost. C stays as a cross-check where it is cheap (locked: all basis states at 2×2 and 2×3 for the hops over a site; a seeded sample outside the cover at 2×4).

## 5. The negative control (construction)

`conftest.corrupt_on_pattern(tc, p)`: the circuit `tc` preceded by a sign flip of exactly one data pattern $p$ — X gates on the wires where $p$ has a 0, a ladder of Toffoli gates into $k-2$ fresh ancillas, one CZ, the ladder undone, the X gates undone ($k$ = number of data wires; gates of the allowed set only; the ancillas return to $|0\rangle$). It equals `tc` on every input that does not show $p$ and is wrong by the factor $-1$ on those that do. With $p$ a pattern the label cover misses, the locked tests require: error $\le10^{-10}$ on the label cover (the gap, made visible) and $\ge10^{-3}$ on the pattern cover; with $p$ a pattern the label cover shows, $\ge10^{-3}$ on the label cover (the gadget itself works). Measured for **every** pattern that a label cover misses at 2×2 and 2×3 (`p004/proto_control_values.py` → `proto_control_values.json`; 681 controls: 512 for the unit codecs, 169 for `twelve`): the label cover reports at most $1.7\cdot10^{-13}$ (rounding of the unmodified circuit); the pattern cover reports 2.0 for the unit codecs (the affected column is exactly minus the reference) and between 0.707 and 2.0 for `twelve` (the pattern carries part of the state's weight). $10^{-3}$ is the control threshold used throughout the study (plan 003 T10, T17); the smallest detected value is 700 times above it and the largest undetected one $6\cdot10^{2}$ times below the pass threshold $10^{-10}$.

## 6. The M7 evaluator

- `spinnet-hop`: plan 003 takes the local problem from `skqd.circuits_ir.localize(model, terms.hop[l], support, codec=DedupCodec)`. I read the function (`src/skqd/reference_sim.py:114`): `states` = all distinct patterns of the support over the code words of the **whole** basis, and it asserts L1, L2 and the block form. So the local check of plan 003 is pattern complete by itself (156 states for 2×3 `hop2`, where the label cover shows 85). The weak point was only the lattice run of mode `full` and the tester's per-round check, both on the label cover.
- `twelve-hop`: the 80 valid local codes are every pattern a physical bit string shows on the 7 local qubits (locked test E10, brute force at 2×2 and 2×3). The candidate never touches the mode qubits of a site between the ends: the evaluator adds the CZ layers.
- Prototype (`scratch/planner/fenc_proto4/`, overlay on production: `verify.pattern_cover`, evaluator with the lattice run on the pattern cover and the record `lattice`, variant `m7` = `compressed`): all 243 tests of `tests/acceptance/m7` pass, slow ones included, in 231 s on three cores (`p004/logs/final2_proto4_m7_full.log`); on the committed production code the same 243 tests fail, 225 with `NotImplementedError` and 18 with the missing name `fenc.verify.pattern_cover` (`p004/logs/final2_prod_m7_full.log`). In particular a program equal to the seed except for a sign flip of one spin-network pattern that the label cover misses is `inexact` in mode `trial` (error 2.0), while the same circuit passes the locked lattice check on the label cover.
- Cost of mode `full` with the pattern cover on the seed (overlay, three test workers on three cores): `spinnet-hop` 26–47 s inside the test that checks the record (E12) and 77–94 s inside E9 (which also recomputes the production counts); plan 003 measured 52 s with the label cover. `twelve-hop` is unchanged at seconds.

## 7. Literature

L. Burgholzer, R. Wille, *The Power of Simulation for Equivalence Checking in Quantum Computing*, 57th Design Automation Conference (DAC) 2020; read in full from https://iic.jku.at/files/eda/2020_dac_power_of_simulation_equivalence_Checking_quantum_computing.pdf (journal version: *Advanced Equivalence Checking for Quantum Circuits*, arXiv:2004.08420, IEEE TCAD, DOI 10.1109/TCAD.2020.3032630 — abstract read only).

- Sec. III-B: comparing two circuits column by column (simulating both on a computational basis state $|i\rangle$) proves non-equivalence as soon as one column differs.
- Sec. IV-A: with the *difference* $D=U^\dagger U'$, a single-qubit defect changes all columns (Example 7), a defect controlled on all other $n-1$ qubits changes at most two (Example 8, "certainly a worst case scenario"), and a defect with $c$ controls changes $2^{n-c}$ columns.
- Sec. IV-B, V: $r=10$ random basis states find typical design errors, "although no guarantee".

Use here: the defects the study must exclude are exactly the worst case of that paper — a hop circuit synthesised or proposed on its local basis states can be wrong on a single pattern. Random or label-chosen columns detect it only by luck; the complete set of occurring patterns detects it always. Nothing else is taken from the paper (no number, no algorithm).

## 8. Other checks made for the plan

- **Hooks and the proposer's folder.** `~/.claude/settings.json` registers `~/.claude/hooks/guard.py` (Edit / Write / Bash) and two `graphify hook-guard` hooks (they add a reminder, they do not block). I ran `guard.py` by hand with a made-up tool call (agent `proposer`, tool `Write`), once with the project root = the repository and once = the study folder:
  - repository root (the working directory of the session that started this planner; the hook's own `CLAUDE_PROJECT_DIR` is not visible to an agent, so I cannot say which case the coordinator's session is in): `notes/STATUS.md` does not exist there, the guard exits at "physics loop not active here" and decides nothing — the proposer may write `compress/programs/<task>/<family>/NNN-slug.py`, **and nothing confines it** (the same call for `src/fenc/verify.py` is also allowed);
  - study folder: `compress/programs/…`, `compress/ideation/…`, `scratch/…` allowed, `src/fenc/verify.py` denied.
  In neither case is the proposer blocked. In both cases shell redirections are not inspected (the guard checks shell commands only for `tests/acceptance`). `.claude/settings.local.json` of the repository has no hook; its permission list allows `python *`. Consequence for the coordinator: plan 004 §8.
- **`~/.claude/bin/next-num`** resolves the folder against the git top level, i.e. the repository root, not the study folder: `next-num reports/research …` answered `reports/research/001-…` and created an empty `reports/research/` at the repository root (removed again by me with `rmdir`). Numbers inside the study must be taken from the study's own folders (this note is 003).
- **`scripts/m6_report.py`** as committed (`32a9e16e`): `VARIANTS = ("general", "compressed")`; reads *every* JSON under `results/{models,decoder,counts,verify,skqd}`; `--check` has no mode flag; the render command and the script's sha256 are printed in the report. Consequences for step 7.6: plan 004 §5.

## 9. Index (all under `scratch/planner/`)

`p004/proto_patterns.py` → `p004/proto_patterns_2x2_2x3.json`, `p004/proto_patterns_2x4.json` (§2) · `p004/proto_equal_columns.py` → `p004/proto_equal_columns.json` (§3) · `p004/proto_control_values.py` → `p004/proto_control_values.json` (§5) · `p004/proto_matrix_elements.py` → `p004/proto_matrix_elements.json` (smallest non-zero matrix elements: hop 0.177, plaquette 0.031 at $g^2=4$; tolerance T22 of the plan) · `p004/time_twelve_encode.py` (brute-force string enumeration: 1103 labels, 77 931 strings, 0.1 s at 2×3; 21 777 labels, 11 989 398 strings, 3.5 s at 2×4) · `fenc_proto4/` (overlay; `README.md` there) · `p004/run_evidence.sh` → `p004/logs/final_prod_m{1..5}_full.log` (the `m1`–`m5` folders on production, slow included: 27 + 47 + 244 + 68 + 57 passed) · `p004/run_evidence2.sh` → `p004/logs/final2_collect_all.log`, `final2_collect_slow.log` (686 tests, 219 slow), `final2_prod_m7_full.log`, `final2_proto4_m7_full.log` · `p004/logs/acceptance_files.sha256` (the five acceptance files as tested) · `p004/logs/dev_*.log`, `proto4_m7_*.log`, `final_prod_m7_full.log`, `final_proto4_m7_full.log` (earlier runs, before test E13 was added; kept for the timing of W7 before the diagonal shortcut).
