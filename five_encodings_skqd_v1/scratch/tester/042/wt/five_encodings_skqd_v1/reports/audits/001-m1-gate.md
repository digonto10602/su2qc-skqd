# Audit 001 — M1 gate: KS references through the package (`fenc.ks`, `scripts/m1_references.py`)

- Date: 2026-11-16
- Git commit (HEAD): `8e2553d1`
- Commit range audited: `fenc-acceptance-v1..8e2553d1` (commits `44571a3f` steps 1.1–1.2, `8e2553d1` steps 1.3–1.4), study folder only
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` (§1, §4.1, §5 M1, §7 T1–T3); conventions `docs/METHODS.md` §1–2, §12
- Related reports: `reports/research/001-ks-encodings-ladder.md`, `reports/tests/001-m1-steps-1-1-1-2.md`, `reports/tests/002-m1-gate-full.md` (tester full, PASS 19/19 + 31 unit)
- Auditor raw numbers: `scratch/auditor/a1_arpack.{py,json}`, `scratch/auditor/a2_discrimination.{py,json}`, `scratch/auditor/a3_rerun_head.{py,json}`

## 1. What was asked

Review the M1 diff for physics or numerics errors that the tests would not catch. The items to check were: Hamiltonian normalisation; the parameter points (and how $g^2=2$ at 2×2 and 2×4 relates to the stored `truncation_2x2` and `derived` entries); the sector convention $2B$; the definitions of $W$ and $\Delta t$; the order of the term groups; the coarse Krylov family; reproducibility of ARPACK (the sparse Lanczos eigensolver) at 2×4; what `full_space_check` actually proves; provenance; hard-coded numbers; silently caught exceptions; and whether the locked M1 tests can pass trivially.

## 2. Actions

1. I read `src/fenc/{ks,params,paths,provenance}.py`, `scripts/m1_references.py`, `tests/unit/*`, the locked `tests/acceptance/m1/test_ks_reference.py` and its `conftest.py`, and the package's `skqd/exact.py`, `skqd/krylov.py`, `skqd/hamiltonian.py` (`Terms.H`, `Terms.groups`), `skqd/fullspace.py` and `scripts/gate_E3.py` (the script that wrote `data/references.json`). Graphify was used first to locate `term_groups`, `SectorReference` and `FullSpace`.
2. **ARPACK check** (`a1_arpack.py`, cores 9–17, 1 thread). I ran it on the four 2×4 cells.
   - Missed degenerate levels: I computed the 16 lowest eigenvalues with a large Krylov space (`ncv=80`, `tol=1e-13`).
   - Start-vector spread: I repeated the package's own settings (`k=6`, `tol=1e-10`; `tol=1e-8` for $E_{\max}$) with 5 seeded start vectors, and compared against a tight $E_{\max}$ (`tol=1e-14`).
3. **Discrimination check** (`a2_discrimination.py`): could the locked checks see a wrong mass at $g^2=2$, a wrong group order (reversed; plaquette first; hop0↔hop1 swapped), or the other sector's $\Delta t$?
4. **Traceability check** (`a3_rerun_head.py`): I reran `scripts/m1_references.py` from a clean `git archive 8e2553d1` export (package `src/`, `data/references.json`, study `src/`, `scripts/`, vendor `src/`) and compared the output with the committed `results/models/ks_references.json`.
5. I checked the $g^2=2$ cross-checks against `gate_E3.py` and recomputed $M_B$ and $\Delta_0$ from the committed JSON.

## 3. Checklist

| Item | Verdict | Where / evidence |
|---|---|---|
| Hamiltonian terms match METHODS §1 term by term | OK | `skqd/hamiltonian.py:62-77`: $H=m\,M+\tfrac{g^2}{2}E+\sum_\ell H_{{\rm hop}_\ell}-\tfrac{1}{2g^2}\sum_P(W_P+W_P^\dagger)$. Builder `:166` uses $-\tfrac12\eta$ and `:206` uses $W+W^\dagger$. FullSpace (`fullspace.py:79-106`, independent link/fermion construction) has the same factors and the mass sign $(-1)^{x_1+x_2}$. `fenc.ks` re-derives nothing and calls the package. |
| Parameter points $(4,0.75)$, $(2,0.375)$ on $m=3g^2/16$ | OK | `params.py:8`; `exact.py:28-30`. The stored `truncation_2x2["2.0"]` and `derived["2x4\|g2=2.0"]` come from `Model.reference(g2, twoB)` with `m=None`, so `mass_default(2)=0.375` (`gate_E3.py:84-86, 129-131`; `exact.py:99-103`). Committed JSON gives a 2×2 $E_0$ difference of exactly $0$; 2×4 $M_B$ at $g^2=2$: $5.3\cdot10^{-15}$. With $m=0.75$ instead, R2 would miss by $1.19$ (2×2) and $0.68$ (2×4) (`a2_discrimination.json`). |
| Sector convention $2B=\sum_x(n_x-n_x^{\rm vac})$ | OK | `references.json` keys and dimensions 38/20, 677/426, 12843/8934 match for all 8 stored cells (`ks_references.json` `all_dims_equal: true`). G1 checks that $H$ conserves $2B$. |
| $W=E_{\max}-E_0$ of the sector, $\Delta t=\pi/W$ | OK | `exact.py:48-54`. `ks.reference` passes them through unchanged; R1 checks $\lvert\Delta t-\pi/W\rvert\le10^{-14}$. |
| Time-evolution sign and order | OK | `krylov.apply_groups` applies $e^{-i\theta H_\gamma}$ (`expm_multiply(-1j*theta*H)`), first group first, in the order diag, hop$_0$…, plaq$_0$… (`hamiltonian.py:70-77`, dict insertion order). This matches METHODS §1. S1 checks it against an independent dense `expm` product. A wrong order changes the state by $1.9\cdot10^{-4}$–$1.55$, far above the $10^{-11}$ tolerance (`a2`). |
| Coarse family = package family | OK | `ks.py:75-82`: $\lvert\psi_{r,k}\rangle=S(k\Delta t)\lvert b_r\rangle$, $k=1..4$, references from `krylov.references`. This equals `krylov.coarse_states` without its $k=0$ entry (references are added to the subspace in M5, METHODS §11). Using the other sector's $\Delta t$ would change the state by $\ge0.077$ (`a2`). |
| Basis / index conventions | N/A at M1 | No qubit layer yet. Labels are the package's. |
| Truncation $j_{\max}=\tfrac12$ | OK | `Model(Lx)` default. The $j_{\max}=1$ shift is in the package's `truncation_2x2` (not this milestone's job). |
| Normalisation, real expectation values | OK | `eigh`/`eigsh` energies are real. S1 checks the step norm to $10^{-12}$. |
| Precision float64/complex128 | OK | Throughout; no lower-precision path. |
| ARPACK reproducibility at 2×4 | NOTE (N1) | `eigsh` gets `rng=None`, which in scipy 1.18 means a fresh generator from OS entropy, so results are not bit-reproducible. Measured: spread of the 6 levels $\le4.3\cdot10^{-14}$; $E_{\max}$ spread $\le1.1\cdot10^{-13}$ against the tight value; $\Delta t$ spread $\le1.1\cdot10^{-15}$. No missed degeneracy: the 16 lowest levels are non-degenerate (smallest gap $6.0\cdot10^{-3}$), and the `k=6` levels equal the `k=16` levels to $\le6.0\cdot10^{-14}$ (`a1_arpack.json`). Adequate for T1/T2. |
| Tests test the claim (not trivially) | OK, with NOTE (N4) | S1 (independent dense `expm`), R2 (stored values from another gate), F1 (independent full-space route) and the G1 structural parts can all fail; see the discrimination column above. K1 and the "groups equal `term_groups`" part of G1 compare the wrapper with the same package call, so they are interface-conformance checks, not physics. R1 is a regression check of the package against its own stored output, not an independent calculation. |
| What `full_space_check` proves | OK, with NOTE (N3) | See §4 N3. |
| Hard-coded expected numbers in source | OK | None in `src/fenc` or the script. `n_stored == 8` in the script's status is a structural count, not a physics value. |
| Silently caught exceptions | NOTE (N5) | `provenance.py:13-17` turns git failures into `"unknown"`. This is provenance, not numerics, and it is visible in the output. No `except` in `ks.py` except a re-raise (`ks.py:30-33`). |
| Seeds fixed and recorded | NOTE (N1) | No stochastic step besides the ARPACK start vector; `seeds: null`. |
| Provenance: commit + command + parameters | NOTE (N2) | The JSON records `git_commit 44571a3f`, `git_dirty_study: true`, which is the parent of the commit that holds the code. The committed code at `8e2553d1` reproduces the JSON: 2×2 and 2×3 bit for bit, 2×4 to $6.0\cdot10^{-14}$ (`a3_rerun_head.json`). The data are traceable, but the record says otherwise. |
| Lock intact | OK | `git diff --stat fenc-acceptance-v1..8e2553d1 -- tests/acceptance pytest.ini` is empty. |

## 4. Issues

No BLOCKING issue. All items below are **NON-BLOCKING**.

**N1 — ARPACK start vector neither seeded nor recorded** (`../src/skqd/exact.py:72-75`, called through `fenc/ks.py:38`; `results/models/ks_references.json` `provenance.seeds: null`). At 2×4 the package calls `eigsh(..., tol=1e-10)` and `eigsh(..., which="LA", tol=1e-8)` with no `v0` or `rng`, and scipy 1.18 then draws OS entropy. The measured effect is at most $6\cdot10^{-14}$ in energies and $10^{-15}$ in $\Delta t$, $10^{4}$ times below T1 ($10^{-10}$). T2's bound of $2\cdot10^{-7}$ on $W$ is never approached, because ARPACK converges far beyond its `tol`. A seed would only buy bit-reproducibility, and the package is read-only, so the seed cannot be set from here. *Fix:* in provenance, record `"eigensolver": "scipy eigsh, rng=None (OS entropy), dim > 4000; reproducible to 6e-14 (audit 001)"` instead of `seeds: null`. Optionally store the run-to-run spread as a field.

**N2 — The results JSON records the parent commit with a dirty tree** (`scripts/m1_references.py:79-82`, `src/fenc/provenance.py:28`; `ks_references.json` `git_commit 44571a3f`, `git_dirty_study true`). The script ran before the code was committed. As written, the JSON's provenance points to a commit that does not contain `scripts/m1_references.py`. The numbers *are* reproduced by the committed code (audit run a3, max $6.0\cdot10^{-14}$), so nothing is wrong physically. But the rule "every number traceable to a commit" is met only through this audit, not through the record. The record also has no hash of the comparison target `../data/references.json`, and `git_dirty_package_src` does not cover `../data/`. *Fix (before tagging `fenc-milestone-1`):* rerun `python scripts/m1_references.py` on the clean tree, then commit, so the JSON carries `8e2553d1` (or later) with `git_dirty_study: false`. In `provenance()`, add the sha256 of `data/references.json` and of the producing script, and a dirty flag for `../data`.

**N3 — Scope of `full_space_check`** (`src/fenc/ks.py:85-113`, locked test F1). What it proves at 2×2:
- The Gauss-law kernel of the 160 000-dimensional unconstrained space (no Gauss law imposed) has dimension 82, with the stated sector split.
- The package's dressed states (states built from the vertex tensors) are exact singlets.
- $D^\dagger H_{\rm full}D=H_{\rm dressed}$ at **one** parameter point $(4,0.75)$.

What it does not prove:
- That each term ($M$, $E$, $H_{\rm hop}$, $W_P$) separately agrees. $H$ is affine in $(m, g^2, 1/g^2)$, so two compensating errors at one point are possible in principle. The tester's negative controls (0.04–1.41, `reports/tests/002`) make this very unlikely.
- Orthonormality of $D$ and invariance of ${\rm span}(D)$. The tester measured both separately ($4.4\cdot10^{-16}$, $8.9\cdot10^{-16}$), but neither is in the returned dict.
- Anything at 2×3 or 2×4.

Also, the function accepts any `Lx` without a guard. At $L_x=3$ the space is $5^7\cdot4^6\approx3.2\cdot10^8$ states, which would exhaust the shared 24 GB slice. *Fix:* raise `ValueError` for `Lx != 2`. Add `orthonormality`, `leakage` and per-term deviations (evaluate `FullSpace.hamiltonian` at a second point, or term by term) to the returned dict. Changing the locked F1 test is a planner decision; adding fields to the return value is not.

**N4 — Two locked checks are conformance checks, not physics checks** (`tests/acceptance/m1/test_ks_reference.py`, `test_M1_K1_*` and the equality part of `test_M1_G1_*`). Both compare `fenc.ks` with the same package call that `fenc.ks` makes (`term_groups`, `apply_groups`), so they cannot detect a physics error that lives in the package. That is the intended scope of "through the package (read-only)". The physics legs are S1, R1/R2 against stored data, F1, and the package's own gates E1–E3. Nothing here is trivially true: each check fails under the perturbations measured in `a2`. *Suggestion for the planner (not required):* R2 could also compare the stored $\Delta_0$ (`derived["2x4|g2=*"]["D0"]`). It currently agrees to $1.2\cdot10^{-14}$ ($g^2=2$) and $2.7\cdot10^{-14}$ ($g^2=4$), and it is the only stored check on the second level at 2×4 with $g^2=2$. The 2×2, $2B=2$, $g^2=2$ cell has no stored value anywhere. It rests on the same builder matrices that F1 validates.

**N5 — Minor code notes.**
- `provenance._git` (`provenance.py:13-17`) maps any git failure to `"unknown"`. It would be better to record the error text.
- `m1_references.py:56-58`: `zip(r["energies"], s["energies"][:6])` would silently compare fewer levels if a stored list were shorter (all 10 stored KS cells have 6 today).
- The script's `status` (`:66-71`) depends only on the energies. `all_dims_equal` and the T2 bounds on $W$ ($10^{-6}$) and $\Delta t$ ($10^{-8}$) are computed but not required.
- `ks.groups`/`ks.model` return `lru_cache`d mutable sparse matrices. An in-place operation by a later caller (M3/M5) would corrupt every later use. Callers should copy, or the wrapper should return copies.

## 5. What the result means

The M1 layer encodes the package's physics correctly:
- **Normalisation and parameter points:** the package conventions. $g^2=2$ uses $m=0.375$, exactly as the stored `truncation_2x2` and `derived` values were produced, so those comparisons are like-for-like.
- **Order and family:** the term-group order is diag → hop → plaq with the first group acting first, and the coarse family is the package's.
- **Reproducibility:** the 2×4 ARPACK numbers reproduce to $\le6\cdot10^{-14}$, which needs no fix beyond recording it.

The open items are about provenance and scope, not physics.

## 6. Problems and assumptions

- I did not rerun the slow F1 test (the tester ran it twice, 246 s and 241 s). I relied on the tester's orthonormality, leakage and negative-control numbers.
- The audit reran the script from a `git archive` export in the session scratchpad, not in the repository. The export contained the package `src/` at `8e2553d1`, which is identical to the package commit `1c95aafe` for `src/` since nothing in the diff touches it.
- The working tree now holds uncommitted M2 edits (`src/fenc/codecs/spinnet.py`, `tests/unit/test_skeleton.py`, new `tests/unit/test_codec_spinnet.py`). They are outside this audit and do not touch `fenc.ks`.

## Verdict

**PASS WITH NOTES.** No blocking issue. Recommended before the tag `fenc-milestone-1`: N2 (regenerate `results/models/ks_references.json` on a clean committed tree) and the provenance field of N1.
