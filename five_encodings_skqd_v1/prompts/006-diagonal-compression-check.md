# 006 — Diagonal-term compression check (owner request, after M8)

Date: 2026-11-22. Commit at start: 047348a6. Written by the coordinator from the owner's request (not a planner plan; no new
acceptance tests; the locked tests of fenc-acceptance-v4 stay in force and must stay green).

## Owner request (verbatim)
"check the diagonal term for compression with one agent, couplings are m=3/16 g^2 test with this only, keep the spin-network
hopping term and write the alternative that is 4 T shorter, push everything and let me know"

## Why
In variant `m7` the diagonal term (mass + electric energy, $m M + \tfrac{g^2}{2} E$) of the 12-qubit and spin-network encodings is
still the uncompressed general circuit. It holds 0–5.8 % of the step CX but 11.5–19.4 % of the step T
(`results/report/tables/T10_step_sources.csv`). The LSH diagonal was already compressed by the loop (`lsh-diag`, 504 → 2 CX).

## Scope
- Encodings: `twelve`, `spinnet` (the LSH diagonal is already the loop program; include it only as a reference row).
- Lattices 2x2, 2x3, 2x4. Couplings ONLY on $m = \tfrac{3}{16} g^2$: $(g^2, m) \in \{(4, 0.75), (2, 0.375)\}$.
- Angles: the 21 points of `fenc.angles.points(Lx)` (all on that line).
- One agent does the work (owner: "with one agent"); the coordinator verifies by running the tests and the script.

## Hard constraints
- ADD-ONLY: new files only. Do not edit any existing file (src, tests, scripts, results, compress/programs, reports).
  Exception: append a new section `## 15. Diagonal-term compression check (prompts/006)` at the end of `docs/METHODS.md`.
- `fenc.compress.tasks.TASKS` and the archive under `compress/programs/` are pinned by locked tests: do not register new tasks there
  and do not add files under `compress/programs/`.
- Variant `m7`, `results/angles`, `results/rerank`, `results/report` are not regenerated or changed.
- Exactness criterion (same as the evaluator, `fenc.compress.evaluate.target_error`): on every code word of BOTH sectors $2B=0,2$,
  the circuit equals $\exp(-i\theta H_{bb})$ up to ONE global phase, error $\le 10^{-10}$, at every one of the 21 points. Same entangling
  skeleton at every point (one-qubit gates may differ). Clean ancillas only, returned to $|0\rangle$. Gate set of the loop (see
  `compress/specs/lsh-diag.md`).
- No hard-coded expected numbers in source; float64/complex128; fixed seeds if anything is random.
- Cores: `taskset -c 9-11,13-17`; env `PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 PYTHONPATH=src`.

## Deliverables (new paths)
1. `src/fenc/diag_check.py`: targets (code words of both sectors per encoding and lattice, $H_{bb}$ from the `diag` group of
   `fenc.ks.groups(Lx, g2, m)`), the exactness check, and the cost of a circuit at a point (CX, rotations, T at
   $\epsilon=10^{-6}$, depth, wires) using the same counting as `fenc.angles` (`count`).
2. `src/fenc/terms/diag_compressed.py`: compressed diagonal builders `build(encoding, Lx, theta, g2, m) -> TermCircuit` for twelve and
   spinnet. Search two regimes and report both:
   (a) **no added CX** (the study's lexicographic key (CX, T, depth, wires) puts CX first): e.g. merge or drop rotations using
       relations the valid code words obey (constant bits, equal/complementary bits, Gauss-law linear relations; the minimum-support
       exact linear fit of $H_{bb}$ over the code words, up to one global phase);
   (b) **fewer T at the price of CX** (e.g. Hamming-weight phasing of equal-angle rotations, arXiv:1709.06648 / Gidney), with the CX
       and T trade-off stated.
   If no reduction exists in a regime, prove it (e.g. the rank / minimum-support argument) and say so; a negative result is a result.
3. `scripts/diag_check.py`: computes, for each encoding × lattice × regime, general vs compressed diagonal cost (CX, rotations,
   T min/mean/max over the 21 points, depth, wires), the exactness error at every point, and the projected `m7` step totals
   (step T mean over the 21 points from `results/angles/` minus the general diagonal plus the compressed one; CX likewise).
   Writes `results/diag_check/*.json` (git commit, dirty flag, parameters, machine, command) and renders
   `results/diag_check/diag_check_report.md` from them (no hand-typed numbers). The report also has a section
   "Spin-network hopping: adopted program and the 4-T-cheaper alternative" rendered from `results/rerank/spinnet-hop.json`:
   adopted `r05-F4-005` (kept, owner decision 2026-11-22), alternative `r05-F1-005` with its file path, key
   (CX, $\Sigma_T$, depth, wires), per-point T difference, and the statement that neither dominates.
   Refuse to write into `results/` from a dirty tree unless `--allow-dirty` (then mark it).
4. `tests/unit/test_diag_check.py`: exactness of every compressed builder at all 21 points (2x2 and 2x3 at least; 2x4 if under ~60 s),
   skeleton invariance, the cost function on a hand-checkable circuit, and the report renderer (no `{...}` placeholders left).

## Done-check
- `pytest -q tests/unit` all pass; `pytest -q tests/acceptance/m7 tests/acceptance/m8` all pass (locked tests untouched:
  `git diff --name-only fenc-acceptance-v4 -- tests/acceptance pytest.ini` empty).
- `python scripts/diag_check.py --allow-dirty --out scratch/builder9/diag_out` runs and every exactness error $\le 10^{-10}$.
- Final message: the numbers per encoding × lattice for both regimes, and the list of files added.
