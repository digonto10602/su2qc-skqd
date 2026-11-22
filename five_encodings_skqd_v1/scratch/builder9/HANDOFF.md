# HANDOFF — prompts/006 diagonal-term compression check (builder9, stopped on coordinator request)

Date: 2026-11-22. Commit at start: 047348a6. Stopped before running any test, script or the new modules.

Environment used for every command below (from the study folder):
`taskset -c 9-11,13-17 env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src python <file>`

## 1. Numbers actually computed (all from scratch probes, not from the new modules)

### `scratch/builder9/explore.py`: code words of both sectors 2B = 0, 2; affine fit of H_bb on [1, register bits]
| enc | Lx | qubits | distinct code words | rank [1,bits] | null dim | linear-fit residual | constant bits |
|---|---|---|---|---|---|---|---|
| twelve | 2 | 20 | 538 | 17 | 4 | 1.7e-14 | none |
| twelve | 3 | 33 | 48 811 | 28 | 6 | 8.0e-14 | none |
| twelve | 4 | 46 | 4 500 118 | 39 | 8 | 2.8e-13 | none |
| spinnet | 2 | 8 | 58 | 9 | 0 | 1.13 | none |
| spinnet | 3 | 13 | 1103 | 14 | 0 | 1.89 | none |
| spinnet | 4 | 18 | 21 777 | 19 | 0 | 2.79 | none |
Twelve 2x4 key enumeration took 29 s. For twelve the null dimension equals N_s (4/6/8). My expectation (NOT yet checked numerically) is that this space is spanned by the vertex relations G^z_x = 0. For spinnet, H_bb is not affine in the bits (residual O(1)), so CX are needed.

### `scratch/builder9/explore2.py`: spinnet, local parity dictionary (all parities of subsets of {b_x} ∪ links(x))
2x2: 24 columns, rank 17, null 8. 2x3: 51 columns, null 14. 2x4: 78 columns, null 20.
Implication: exact enumeration of the minimum support is feasible only at 2x2 (C(24,8) = 7.4e5). 2x3 and 2x4 need MILP or no claim.

### `scratch/builder9/tsel.py`: pygridsynth T(eps = 1e-6) of rz(phi + k pi/4), k = 0..7
The count has period pi/2 in phi, but T(phi) and T(phi + pi/4) can differ. For example phi = 0.2775: 64 / 58; phi = 0.1845: 64 / 62; phi = -0.3412: 62 / 62.
Implication: emitting `t . rz(phi - pi/4)` saves up to 5 T on one rotation. This is a counting artefact that applies to ANY rotation, not a diagonal-specific compression. Also checked: `RCCXGate` squared equals the identity, so rccx is self-inverse.

### Reference values read from committed files (not recomputed)
- twelve m7 diag at 2x2, gen:0.37: 0 CX, 12 rotations, 768 T. The 21-point stats over the term: T min/mean/max 712 / 752.4 / 776. The m7 step is 431 CX with T mean 5667.3 (`results/angles/m7_twelve_2x2.json`).
- spinnet m7 diag at 2x2: 8 CX, 12 rotations, 768 T at gen:0.37. The step is 139 CX with T mean 3890.4.
- lsh m7 diag at 2x2: 2 CX, T mean 440.3.
- spinnet-hop rerank (`results/rerank/spinnet-hop.json`):
  - adopted r05-F4-005 has key_multi (843, 445024, 92, 11);
  - alternative r05-F1-005 (`compress/programs/spinnet-hop/F1/005-yframe-depth.py`) has key_multi (843, 445020, 118, 11);
  - so F1 is 4 T lower in Sigma_T but has depth 118 against 92. Neither dominates. adopted_dominated_by is [].

## 2. Established analytically (by hand, to be written into METHODS §15; not yet machine-verified)
- **twelve, regime (a): no reduction.** A 0-CX circuit is a tensor product of one-qubit gates, so on code words it is a phase function c + Σ φ_k b_k. With α = θ m irrational relative to π, the number of non-Clifford rotations equals the minimum support of h' + V, where V is the real null space above.
  - If V is spanned by the vertex relations G^z_x, then every end bit (q_m / q_m') is private to one relation, and each relation has opposite-sign coefficients on n_x0 and n_x1.
  - A counting argument then gives the minimum = 2N_s + N_l = 12 / 19 / 26 rotations (the general circuit). It needs the q_j coefficient 3g²/8 ≠ m/2; on m = 3g²/16 the ratio is 2.
  - Remaining check: compare the null space with the G^z span numerically, and brute-force at 2x2 and 2x3.
  - The only (a) gain is T-select (see §1).
- **spinnet, regime (a) idea (rotations 5 → 2 per 3-valent vertex at the same 6 CX).** On all bits n_x = f + 2b − 2bf = b + (b ⊕ f). So a 3-valent site needs only `p` on b and `p` on p_x = b ⊕ l1 ⊕ l2 ⊕ l3 (3 CX compute + 3 uncompute). 2-valent sites stay as in the package (f + 2b).
  - Expected rotation counts: 12 / 19 / 26 against the general 12 / 25 / 38. CX unchanged: 8 / 20 / 32.
  - 2x2 therefore has no rotation reduction. The proof planned for it: exact enumeration over the local dictionary, plus a MILP over all 255 parities. NOT RUN.
- **Regime (b) idea (both encodings).** On m = 3g²/16, every angle is ±α or 2α. Hamming-weight phasing (Gidney arXiv:1709.06648) sums the terms with full/half adders: carries into fresh ancillas, rccx, mirror uncompute. The rough cost is 16 CX + 8 T per full adder and 8 CX + 8 T per half adder; each full adder saves one rotation (~60 T).
  - twelve: mode-bit parity is 0 on code words (Gauss law), so column 0 gets no rotation.
  - Hand estimate for twelve 2x2: about 144 CX, about 4 rotations, about 340 T, against 0 CX and 768 T. This is an estimate, NOT computed.

## 3. State of the new source files (NEITHER has been imported or run)
- `src/fenc/diag_check.py`, written:
  - `codewords`, `patterns`, `pattern_energies`, `target`, `exactness` (via `compress.evaluate.target_error`);
  - `cost` (`angles.count` + level-0 depth + wires), `skeleton`, `gate_violations`, `general`;
  - `null_basis`, `min_support_enum`, `min_support_milp` (scipy milp/HiGHS);
  - `twelve_relations`, `twelve_bound`, `spinnet_terms`, `spinnet_bound`.
  - UNTESTED, may contain bugs. In particular, check the signs of `twelve_relations` against METHODS §4 G^z, the row reduction in `min_support_milp`, and memory use at twelve 2x4 (4.5 M keys).
- `src/fenc/terms/diag_compressed.py`, written:
  - `build(encoding, Lx, theta, g2, m, regime="a"|"b", tselect=True, variant=None|"tree"|"tree-fa"|"links")`;
  - `emit_phase` (exact p(λ), global phase tracked, T-select over k = 0..7);
  - a classical `_Prog` that tracks bit values on the patterns, and `_weighted_sum` (adder tree; drops constant bits; merges equal or complementary bits);
  - twelve/spinnet builders, ancilla-clean assertion.
  - Already fixed: undo of the spinnet copy segment only (`undo_from(st, copies_end)`).
  - UNTESTED. The adder dedupe loop and the FA/HA wiring need the exactness check.

## 4. Remaining steps of prompts/006
1. Import both modules. Run `exactness` and `cost` on twelve/spinnet 2x2 for regimes a, b (all variants) at a few points. Fix bugs. Confirm `general` cost equals the m7 diag row of `results/angles`.
2. Run `twelve_bound` (enumeration 2x2, 2x3; premises only at 2x4) and `spinnet_bound` (local 2x2 enumeration; "all" MILP at 2x2; local MILP at 2x3/2x4 if fast). Record what is proven and what is only a numerical certificate.
3. Write `scripts/diag_check.py`:
   - per encoding × lattice × regime: general vs compressed CX, rotations, T min/mean/max over `angles.points(Lx)`, depth, wires; the error at every point; skeleton invariance; gate-set check;
   - projected m7 step: per point `step_T − diag_T + compressed_T` from `results/angles/m7_*`, and the same for CX;
   - the LSH reference row from `results/angles`; the spinnet-hop section from `results/rerank/spinnet-hop.json`;
   - provenance via `fenc.provenance`; refuse a dirty tree unless `--allow-dirty` (mark it);
   - write JSON plus `diag_check_report.md` rendered from the JSON. Use a process pool on 8 cores; twelve 2x4 code words take ~30 s per process.
4. Write `tests/unit/test_diag_check.py`: exactness of each builder at all 21 points (2x2, 2x3), skeleton invariance, `cost` on a hand-checkable circuit (compare with `angles.count`), and no `{...}` left in the rendered report.
5. Append `## 15. Diagonal-term compression check (prompts/006)` to `docs/METHODS.md`: equations, the twelve proof, the spinnet n_x = b + p identity, HW phasing with source arXiv:1709.06648, and the T-select caveat.
6. `pytest -q tests/unit`, `pytest -q tests/acceptance/m7 tests/acceptance/m8`, `git diff --name-only fenc-acceptance-v4 -- tests/acceptance pytest.ini` (must be empty), `python scripts/diag_check.py --allow-dirty --out scratch/builder9/diag_out`, then `graphify update .`.
