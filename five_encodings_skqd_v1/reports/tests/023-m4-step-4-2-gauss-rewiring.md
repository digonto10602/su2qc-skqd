# Tester report 023 -- M4 step 4.2 (`r05-F2-005`, outer `zero` / `gauss`), mode `step`

- Date: 2026-11-17
- Git: `e1793b3a` (HEAD), working tree with uncommitted step-4.2 changes (`src/fenc/terms/twelve.py`, `tests/unit/test_terms_archive.py`; no other file under `src/` or `tests/` differs from HEAD)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.2 (§5 M4 row 4.2; §3.1 last bullet; §4.1; §2 note on `r05-F2-005`; METHODS §4-§7)
- Related reports: `reports/tests/022-m4-step-4-1-twelve-compressed.md` (step 4.1). Builder note read: `scratch/builder4/step-4.2-notes.md`; all numbers below were measured independently.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17` (one core per long job), 1 BLAS/OMP thread, `PYTHONDONTWRITEBYTECODE=1`, pytest through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`, one pytest call per acceptance folder. Env file `scratch/tester/021/env.sh`; my scripts and logs are in `scratch/tester/023/`.
- Orientation: `graphify update .`, `graphify affected "plaquette_archive"` -> only `build_term` (twelve) calls it; covered by the acceptance ids, the unit file and the regression runs below.

## Verdict: PASS

All six `F1` rows (2x4 slow rows included) and the 13 step-4.1 rows are green. The Gauss-law parity that the rewiring relies on holds on **every key of every valid encoded state** of both sectors (2x2, 2x3, 2x4: $12.0\times10^{6}$ keys per 2x4 plaquette, 0 violations). `gauss` reproduces $e^{-i\theta H_{\rm plaq}}$ to $\le1.4\times10^{-13}$ (locked helper) and $\le8.7\times10^{-15}$ (independent Qiskit statevector) at both $(g^2,m)$ points and two angles; `zero` errs by $5.6\times10^{-3}$ to $2.1\times10^{-1}$ ($\ge 1\times10^{-3}$ everywhere). CX counts equal the builder's claim. No regression. Three notes (N1-N3) on robustness and one on a process deviation (N4); no failure.

## Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | empty | empty | exact | PASS |
| 1c | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (start and end of the session) | silent, rc 0 | silent, rc 0 both times; `find vendor -name '*.pyc'` = 39 before and after (same as report 022), 13 ignored `__pycache__` dirs unchanged | exact | PASS |
| 1d | `~/.claude/bin/acceptance-check` | -- | prints `FAIL: tests/acceptance/ does not exist` when run from the repo root: the tool does not fit this subfolder (STATUS: "use plan 002 §9 commands"); 1a-1c are those commands | -- | N/A (see N3) |
| 2a | `m4/test_compressed.py::test_M4_F1_archive_best_r05_F2_005_needs_the_gauss_law_rewiring[2x2-plaq0, 2x3-plaq0, 2x3-plaq1, 2x4-plaq0, 2x4-plaq1, 2x4-plaq2]` (slow rows included) | 6 pass | 6 passed | locked ($\le10^{-10}$ gauss, $\ge10^{-3}$ zero) | PASS |
| 2b | step-4.1 ids: `C1[*-twelve]` (6), `C2[*-twelve]` (2), `C3[twelve]` (1), `A1[2,3,4]` (3), `F2` (1) | 13 pass | 13 passed | locked | PASS |
| 2c | total of 2a+2b in one call: `pytest-safe -n 2 -q m4/test_compressed.py -k "(twelve and (C1 or C2 or C3 or A1)) or F2" -m "slow or not slow"` | 19 pass | **19 passed** in 45.4 s (`scratch/tester/023/m4_ids.log`) | -- | PASS |
| 3a | Gauss parity of the rewired qubits: for every basis state of sector $2B=0$ and $2B=2$ and every key of `codec.encode`, $\bigoplus_{q\in{\rm map}(13)\cup{\rm map}(15)}\!b_q = j_b\oplus j_l$ and $\bigoplus_{q\in{\rm map}(21)\cup{\rm map}(23)}\!b_q = j_r\oplus j_t$, with $j$ taken from the **basis label**, not from codec bits (details below) | 0 violations | 0 violations in 6 plaquettes: 2x2 p0 (58 states, 538 keys), 2x3 p0,p1 (1103 states, 77 931 keys each), 2x4 p0,p1,p2 (21 777 states, 11 989 398 keys each) | exact | PASS |
| 3a' | discrimination of 3a (control): drop the third-link $q_j$ from wire 15 (2x3 p1) / feed wire 15 again with the mode-0 qubit | many violations | 38 376 / 13 920 violations (true map: 0) | -- | PASS |
| 3b | `outer="gauss"` vs dense $e^{-i\theta H_{\rm plaq}}$ (Qiskit `Statevector`, idle wires dropped, see below), 2x2 p0 (20 columns), 2x3 p0 and p1 (3 columns), 2x4 p1 (2 columns), $(g^2,m)\in\{(4,0.75),(2,0.375)\}$, $\theta\in\{\Delta t,0.37\Delta t\}$ | $\le10^{-10}$ | max $8.65\times10^{-15}$ over 16 configurations | $10^{-10}$ | PASS |
| 3b' | same circuits through the locked helper `term_error` (vendored sparse simulator; covers 20 / 30 / 30 / 20 columns) | $\le10^{-10}$ | 2x2 p0: $2.5\times10^{-14}$; 2x3 p0: $6.6\times10^{-14}$; 2x3 p1: $5.1\times10^{-14}$; 2x4 p1: $1.42\times10^{-13}$ | $10^{-10}$ | PASS |
| 3c | `outer="zero"` error (same configurations) | $\ge10^{-3}$ | Qiskit SV: min $5.63\times10^{-3}$ (2x4 p1, $0.37\Delta t$, $g^2=4$), max $2.06\times10^{-1}$ (2x2 p0, $g^2=2$, $\Delta t$); locked helper reproduces the 2x2 and 2x3 p0 numbers to 4 digits; at $\theta=\Delta t$, $g^2=4$: 2x2 $6.12\times10^{-2}$, 2x3 $3.91\times10^{-2}$, 2x4 $2.87\times10^{-2}$ (plan: 0.029-0.061) | $\ge10^{-3}$ | PASS |
| 3d | ancilla dirty norm of the `gauss` and `zero` circuits | 0 | $0.0$ in all 16 configurations | $10^{-12}$ | PASS |
| 3e | CX of `gauss` / `zero` | 111 + 2 per 3-valent corner among c00, c11 / 111 | `zero` 111 everywhere; `gauss` 2x2 p0: 111; 2x3 p0, p1: 113, 113; 2x4 p0, p1, p2: 113, **115**, 113 (builder: 111/113/113/113/115/113) | exact | PASS |
| 3f | wire counts: `zero` 31 wires, 12 qubits, $n_{\rm anc}=19$; `gauss` $12+n_e+3$ wires, $n_{\rm anc}=3$, $n_e=4+$(number of 3-valent corners) | as stated | 2x2: 16 qubits / 19 wires; 2x3: 17 / 20; 2x4 p1: 18 / 21 (all as stated) | exact | PASS |
| 4a | refusal of a non-`cx` gate on an outer wire (injected into the program via a patched `archive.program_circuit`): `cz(13,3)`, `cx(3,13)` (outer target), `h(13)`, `cx(14,5)` (outer wire not in `GAUSS_READS`), `cx(13,15)`, `ccx(13,15,5)`, `rz(21)` | `ValueError` for `gauss` | `ValueError` ("... instruction on outer wires [...] that the Gauss-law rewiring does not cover") in all 7; `none` raises too; `zero` builds (by definition) | -- | PASS |
| 5a | m1 (whole folder, slow included) | green | 27 passed | -- | PASS |
| 5b | m2 | green | 47 passed | -- | PASS |
| 5c | m3 (whole folder, slow included in the default selection of this call) | green | 125 passed | -- | PASS |
| 5d | m3 slow twelve rows (`-m slow -k twelve`) | green | 15 passed | -- | PASS |
| 5e | `tests/unit` | green | 277 passed (builder 261 + 16 new) | -- | PASS |
| 5f | m4 whole folder | only `NotImplementedError` | 45 failed, 23 passed; 45 `E` lines, all `NotImplementedError` (22 spinnet step 4.3, 16 LSH, 7 "twelve variants other than 'general'" = `build_step` / hopping etc. of step 4.4+) | exact | PASS |
| 5g | m5 | only `NotImplementedError` | 54 failed, 3 passed; 54 `E` lines, all `NotImplementedError` | exact | PASS |
| 5h | m7 | only `NotImplementedError` | 126 failed; 126 `E` lines, all `NotImplementedError` | exact | PASS |

The default selection of my regression calls included the slow rows (the counts are higher than the non-slow counts of report 022: 26 / 43 / 80 non-slow there); the non-slow set is a subset, so 5a-5c cover the requested "m1, m2, m3 non-slow" and more.

## What was verified, and how (check 3)

**Independent derivation of the parity (not from the builder's map).**
From the vendored spec `compress/specs/twelve-step.md` and program `twelve/F2/005-outer-t2-peephole.py`: data wires 0-2 = link $b$, 3-5 = $r$, 6-8 = $t$, 9-11 = $l$; outer link $k$ has $q_j$ on wire $13+2k$; the program's corner 0 frame is `frame(1, 10, 2, tau0)` (legs $b.q_m$, $l.q_m$) and its corner 2 frame is `frame(3, 6, 5, 8)` (legs $r.q_{m'}$, $t.q_{m'}$); it forms $t_0=q_{13}\oplus q_{15}$ and $t_2=q_{21}\oplus q_{23}$, and the archive report states $t_c=j_A\oplus j_B=j_{o_A}\oplus j_{o_B}$. So the archive expects, on wires (13,15) and (21,23),
$$t_0 = j_b\oplus j_l,\qquad t_2 = j_r\oplus j_t .$$
On the ladder, corner c00 is the vertex touching links $b,l$ and c11 the vertex touching $r,t$ (asserted from `lat.ends()` for every plaquette in `parity_check.py`). Physically: at a vertex with fluxes $j_a,j_b,j_{\rm third}\in\{0,\tfrac12\}$ and $n_x\in\{0,1,2\}$ quarks, a singlet exists only if the number of spin-$\tfrac12$ objects is even, i.e. $j_a\oplus j_b\oplus j_{\rm third}\oplus(n_{x,0}\oplus n_{x,1})=0$, which is what `gauss_rewiring` encodes. The check reads $j$ from `basis.labels[c][0]` and the rewired bits from the keys of `codec.encode(c)`; the bits of the third link and the modes differ between keys of the same state, and the parity still never fails (`parity_check.py`, `parity_check.json`).

**Program structure.** In the original program the outer reads are exactly the four adjacent pairs `cx(13,28) cx(15,28)` (instr. 6-7), `cx(15,28) cx(13,28)` (245-246) onto the same target, and `cx(21,5) cx(23,5)` (128-129, 144-145), i.e. the program uses only the XORs, so replacing each read by the XOR of the sources is exact (`look_program.py`). No other instruction touches an outer wire.

**Simulation.** `phys_check.py` (2x2, 2x3) and `phys_check_sparse.py` (2x4; identical except that the exact columns come from `scipy.sparse.linalg.expm_multiply` instead of dense `expm`, because the dense $2\times10^{4}$-dimensional block needed 12 GB; the first dense attempt was killed) apply the circuit with Qiskit `Statevector` after dropping idle wires (zero: 31 wires reduced to 19), group input keys by environment, require all non-data wires back in $|0\rangle$ (dirty norm), and compare to $e^{-i\theta H_{\rm plaq}}$ of the package operator (`conftest.term_operator`) on the encoded column, modulo one global phase. The 2x2 row uses a full 20-column local cover; 2x3 uses 3 of 30 columns and 2x4 p1 2 of 20 columns in Qiskit (the Statevector cost per input key is $2^{19}$-$2^{21}$ amplitudes), while the locked helper runs the larger covers (30 and 20 columns) with the vendored sparse simulator; the "zero SV" values for 2x3 p1 and 2x4 p1 are smaller than the helper's because they take the maximum over fewer columns.

Raw numbers: `scratch/tester/023/phys_check_2x0.json` (2x2 p0), `phys_check_3x0.json`, `phys_check_3x1.json`, `phys_check_4x1.json`, `parity_check.json` (commit `e1793b3a`, working tree with the uncommitted step-4.2 changes; no random seed except the `conftest` `local_cover` default). Logs: `phys_2x2.log`, `phys_2x3p0.log`, `phys_2x3p1.log`, `phys_2x4p1.log`, `review_probe.log`, `m*.log`, `unit.log`.

Per-configuration summary (error of `gauss` / `zero` against exact; Qiskit SV; helper in brackets for `gauss`):

| lattice, plaq | $(g^2,m)$ | $\theta$ | `gauss` err | `zero` err | CX gauss / zero |
|---|---|---|---|---|---|
| 2x2 p0 | (4, 0.75) | $\Delta t=0.2450$ | $8.3\times10^{-15}$ ($2.5\times10^{-14}$) | $6.12\times10^{-2}$ | 111 / 111 |
| 2x2 p0 | (4, 0.75) | $0.37\Delta t$ | $7.6\times10^{-15}$ ($2.4\times10^{-14}$) | $2.27\times10^{-2}$ | 111 / 111 |
| 2x2 p0 | (2, 0.375) | $\Delta t$ | $8.1\times10^{-15}$ ($2.4\times10^{-14}$) | $2.06\times10^{-1}$ | 111 / 111 |
| 2x2 p0 | (2, 0.375) | $0.37\Delta t$ | $8.6\times10^{-15}$ ($2.5\times10^{-14}$) | $7.63\times10^{-2}$ | 111 / 111 |
| 2x3 p0 (c11 3-valent) | (4, 0.75) | $\Delta t=0.1564$ | $7.6\times10^{-15}$ ($6.6\times10^{-14}$) | $3.91\times10^{-2}$ | 113 / 111 |
| 2x3 p0 | (4, 0.75) | $0.37\Delta t$ | $7.4\times10^{-15}$ ($6.5\times10^{-14}$) | $1.45\times10^{-2}$ | 113 / 111 |
| 2x3 p0 | (2, 0.375) | $\Delta t$ | $7.6\times10^{-15}$ ($6.4\times10^{-14}$) | $1.28\times10^{-1}$ | 113 / 111 |
| 2x3 p0 | (2, 0.375) | $0.37\Delta t$ | $8.1\times10^{-15}$ ($6.4\times10^{-14}$) | $4.75\times10^{-2}$ | 113 / 111 |
| 2x3 p1 (c00 3-valent) | (4, 0.75) | $\Delta t$ | $7.7\times10^{-15}$ ($5.1\times10^{-14}$) | $2.39\times10^{-2}$ (helper $3.91\times10^{-2}$) | 113 / 111 |
| 2x3 p1 | (4, 0.75) | $0.37\Delta t$ | $7.5\times10^{-15}$ ($4.9\times10^{-14}$) | $8.86\times10^{-3}$ | 113 / 111 |
| 2x3 p1 | (2, 0.375) | $\Delta t$ | $7.7\times10^{-15}$ ($5.0\times10^{-14}$) | $7.86\times10^{-2}$ | 113 / 111 |
| 2x3 p1 | (2, 0.375) | $0.37\Delta t$ | $8.2\times10^{-15}$ ($5.0\times10^{-14}$) | $2.91\times10^{-2}$ | 113 / 111 |
| 2x4 p1 (both corners 3-valent) | (4, 0.75) | $\Delta t=0.1147$ | $8.2\times10^{-15}$ ($1.38\times10^{-13}$) | $1.52\times10^{-2}$ (helper $2.87\times10^{-2}$) | 115 / 111 |
| 2x4 p1 | (4, 0.75) | $0.37\Delta t$ | $7.7\times10^{-15}$ ($1.37\times10^{-13}$) | $5.63\times10^{-3}$ | 115 / 111 |
| 2x4 p1 | (2, 0.375) | $\Delta t$ | $8.0\times10^{-15}$ ($1.38\times10^{-13}$) | $4.88\times10^{-2}$ | 115 / 111 |
| 2x4 p1 | (2, 0.375) | $0.37\Delta t$ | $8.1\times10^{-15}$ ($1.42\times10^{-13}$) | $1.81\times10^{-2}$ | 115 / 111 |

## Code review of the rewiring (check 4)

Read `gauss_rewiring` and the `plaquette_archive` rewrite in `git diff src/fenc/terms/twelve.py`.

- **Wire mapping is derived, not hard-coded per plaquette.** Only the four wire numbers are constants (`GAUSS_READS = {"c00": (13, 15), "c11": (21, 23)}`); the rest comes from `lat.plaquettes[index]["c00"|"c11"]`, `lat.ends()[x]` and the codec mode offset. It gives the right map, and 0 parity violations, for all six plaquettes of 2x2, 2x3, 2x4 including 2x4 p1 where both corners are 3-valent (`review_probe.log`: extra qubits 4, 5, 5, 5, 6, 5; map e.g. 2x4 p1 = {13:[34], 15:[35,2], 21:[40], 23:[41,26]}). For $L_x\ge5$ the plaquettes are 2x4-like (each corner has at most one third link), so the rule extends; I did not build 2x5/2x6 (the codec/basis construction of a 2x5, 2x6 model was too heavy for the session and the plan stops at 2x4).
- **Refusal.** Any instruction on an outer wire other than `cx(outer in wire_map -> non-outer)` raises `ValueError` (check 4a, 7 injected cases). Good.
- **N1 (minor, not a failure).** `outer="gauss"` is not tied to `entry_id`. For the outer-blind `r05-F4-005` it still appends the four (five/six) read qubits to `tc.qubits` and a `n_anc=4` / 20-wire circuit, although the program never touches an outer wire (`review_probe.log`: "r05-F4-005 gauss: qubits 16 n_anc 4 wires 20"); harmless but pointless, and a future entry that reads wires 13/15/21/23 *individually* (not in adjacent same-target pairs) would be silently mis-rewired, because the code does not check that each read is paired (the correctness argument "only the XOR is used" holds for `r05-F2-005` only, verified above). Suggest the builder either document "valid for `r05-F2-005` only" in the docstring or add a pairing assertion.
- **N2 (minor, test strength).** The unit test `test_gauss_law_parity_behind_the_rewiring` samples 60 states x 40 keys per sector and re-derives the same $j_a\oplus j_b=n\oplus j_{\rm third}$ identity as the code; my exhaustive check (3a, with $j$ from the basis labels and the archive's own corner mapping) is the stronger statement and could be adopted as a unit test.
- **N3.** `~/.claude/bin/acceptance-check` does not fit this subfolder (as noted in STATUS); lock integrity is established by 1a-1c.
- **N4 (process).** Two of my probe runs briefly ran without `taskset` (a first launch of `review_probe.py` before I killed it, ~2 min on unrestricted cores; and two `pkill -f` calls whose patterns matched my own shell, which killed only my own shell and one earlier 2x3 job that was restarted with a smaller cover). No write under `vendor/` or `src/` occurred (1c, `git status` of `src`/`tests` shows exactly the builder's two files).

## Commands run

```
source scratch/tester/021/env.sh          # PATH, FENC_SRC unset, 1 thread, PYTHONDONTWRITEBYTECODE=1, $PT = taskset -c 15-17 pytest-safe -n 2
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)
$PT -q -p no:cacheprovider $R/tests/acceptance/m4/test_compressed.py -k "(twelve and (C1 or C2 or C3 or A1)) or F2" -m "slow or not slow" -rA   # 19 passed
python scratch/tester/023/look_program.py
taskset -c 15-17 python scratch/tester/023/parity_check.py
taskset -c 15  python scratch/tester/023/phys_check.py 20 2:0
SVN=3 taskset -c 16 python scratch/tester/023/phys_check.py 30 3:0 ; ... 3:1
SVN=2 taskset -c 17 python scratch/tester/023/phys_check_sparse.py 20 4:1
taskset -c 15 python -u scratch/tester/023/review_probe.py
bash scratch/tester/023/regress.sh   # $PT on m1, m2, m3, m3 -m slow -k twelve, tests/unit, m4, m5, m7
```
