# Tester report 022 -- M4 step 4.1 (archive loader and twelve compressed plaquette), mode `step`

- Date: 2026-11-17
- Git: `4b1ace11` (HEAD), working tree with uncommitted step-4.1 changes (`src/fenc/terms/archive.py`, `src/fenc/terms/twelve.py` modified; `tests/unit/test_terms_archive.py` new)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.1 (§5 M4 row 4.1, §3.1, §4.1; METHODS §4-§7)
- Related reports: `reports/tests/021-m4-step-4-0-stubs.md` (step 4.0). Builder note read: `scratch/builder4/step-4.1-notes.md`; everything below was measured independently.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 BLAS/OMP thread, `vendor/.../tools/pytest-safe -n 2`, absolute paths, one pytest call per acceptance folder. `PYTHONDONTWRITEBYTECODE=1` for all pytest calls; **unset** for the guard checks 4a-4b. Env file `scratch/tester/021/env.sh`; logs and scripts in `scratch/tester/022/`.
- Orientation: `graphify update .` then `graphify affected "plaquette_archive"` -> callers `build_term` (twelve) only; covered by the acceptance ids, the unit file and the regression runs below.

## Verdict: PASS

All five id groups of step 4.1 are green (13 test items, slow rows included), the independent physics check agrees to $\le 1.0\times10^{-13}$, CX $=111$ per plaquette on every plaquette of 2x2, 2x3, 2x4, lock and vendor intact, no regressions, and the audit-hook check shows no write under `vendor/`. Two notes (N1, N2) below, no failure.

## Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | empty | empty | exact | PASS |
| 1c | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (before and after all runs) | empty, rc 0 | empty, rc 0 both times | exact | PASS |
| 1d | `git status --porcelain --ignored -- five_encodings_skqd_v1/vendor`: new `.pyc` / `__pycache__` | none new | 39 `.pyc` in 13 `__pycache__` dirs, list + mtime + size identical before the first run and after the last run (`pyc_before.txt`, `pcdirs_before.txt`); all dated 2026-11-16 22:18 (before step 4.1), see N1 | exact | PASS |
| 2a | `m4/test_compressed.py::test_M4_C1_..._local_cover[2x*-plaq*-twelve]` (2x2: 1, 2x3: 2, 2x4: 3 slow rows) | 6 pass | 6 passed | $\le10^{-10}$ (locked) | PASS |
| 2b | `::test_M4_C2_second_angle_and_coupling[*-twelve]` | 2 pass | 2 passed (Lx 2, 3) | locked | PASS |
| 2c | `::test_M4_C3_negative_controls[twelve]` | pass | passed | locked | PASS |
| 2d | `::test_M4_A1_twelve_compressed_is_archive_r05_F4_005[*]` | 3 pass | 3 passed (Lx 2, 3, 4) | exact (gate lists) | PASS |
| 2e | `::test_M4_F2_plaquette_archive_default_is_the_compressed_variant` | pass | passed | locked | PASS |
| 2f | total of 2a-2e (`-k "(twelve and (C1 or C2 or C3 or A1)) or F2"`, 19 selected) | 13 pass; the other 6 selected are `F1[*]` of step 4.2 | 13 passed, 6 failed; the 6 failures are `NotImplementedError: plaquette_archive(outer='zero'): plan 003 step 4.2` (`F1` matched by `F2` in `r05_F2_005`, expected) | -- | PASS |
| 3a | compressed vs dense `scipy.linalg.expm(-i θ H_plaq)` on the sector block (B=0 and B=1), qiskit `Statevector` of the 16-wire circuit, 9 cases (table below) | $\le10^{-10}$ | max $9.67\times10^{-15}$ | $10^{-10}$ | PASS |
| 3b | compressed vs general twelve plaquette (34 wires), vendored sparse simulator, same cover | $\le10^{-10}$ | max $1.6\times10^{-15}$ | $10^{-10}$ | PASS |
| 3c | general vs exact (locked helper), reference | $\le10^{-10}$ | max $1.05\times10^{-13}$ | $10^{-10}$ | PASS |
| 3d | ancilla dirty norm of the compressed circuit | 0 | $0.0$ in all 9 cases | $10^{-12}$ | PASS |
| 3e | CX / rotations / fixed T / ancillas / wires per plaquette, 2x2 (1), 2x3 (2), 2x4 (3) plaquettes | 111 / 9 / 104 / 4 / 16 (plan §2: 111 CX, 9 rot, 104 fixed T, 4 anc; general 294) | 111 / 9 / 104 / 4 / 16 on all 6 plaquettes; general plaquette 294 CX (9 cases) | exact | PASS |
| 4a | `program_circuit` + `build_term` with `PYTHONDONTWRITEBYTECODE` **unset** (`sys.dont_write_bytecode = False`): `.pyc` list, mtimes, `__pycache__` dirs under `vendor/` | unchanged | identical to the baseline | exact | PASS |
| 4b | stronger: `sys.addaudithook` on `open` / `os.mkdir` / `os.rename` / `os.remove` / `os.rmdir` under `vendor/` while building a 2x2 and a 2x3 compressed plaquette (`audit_guard.py`) | no write | 24 opens under vendor (reads of the entry JSON, program `.py`, `su2plaq` modules), **0** write / create / rename / mkdir events | exact | PASS |
| 5a | m1 non-slow | green | 26 passed | -- | PASS |
| 5b | m2 non-slow | green | 43 passed | -- | PASS |
| 5c | m3 non-slow | green | 80 passed | -- | PASS |
| 5d | m3 slow, twelve rows (`-m slow -k twelve`) | green | 15 passed | -- | PASS |
| 5e | `tests/unit` | green | 261 passed (builder: 251 + 10 new) | -- | PASS |
| 5f | m4 non-slow | failures `NotImplementedError` only | 39 failed, 14 passed; 39 `E` lines, all `NotImplementedError` | exact | PASS |
| 5g | m5 non-slow | same | 48 failed, 3 passed; 48 `E` lines all `NotImplementedError` | exact | PASS |
| 5h | m7 non-slow | same | 79 failed; 79 `E` lines all `NotImplementedError` | exact | PASS |

Against report 021 (m4 non-slow: 49 failed / 4 passed; now 39 / 14): 10 non-slow rows turned green (twelve C1 x3, C2 x2, C3, A1 x3, F2 by count; not itemised per id here), no new failure.

## Independent physics check (`scratch/tester/022/phys_check.py`, `phys_check.json`, `phys_check.log`)

Method. For each case: local cover of every local label of the plaquette in sectors $2B\in\{0,2\}$ (`local_cover`; 2x2: all 58 columns; 2x3: seeded subset of 60 per plaquette, the acceptance tests use the full cover). Exact image: $U=\exp(-i\theta H_\square^{(B)})$ by dense `scipy.linalg.expm` of the sector block of $-M_{\rm plaq}/(2g^2)$ (the leak of $H_\square$ out of the sector was checked: $0.0$). (a) The compressed circuit (16 wires: 12 link qubits + 4 ancillas, outer wires removed) simulated by qiskit `Statevector` (not the vendored sparse simulator), ancillas projected on $|0\rangle$, one global phase, error $=\max_c\|\,U_{\rm circ}|{\rm enc}(c)\rangle - e^{i\phi}\sum_b U_{bc}|{\rm enc}(b)\rangle\|_2$. (b) The same columns through the general plaquette (`variant="general"`, 34 wires) and the compressed circuit with the vendored `run_batch`, difference up to one global phase. Angles $\theta=\Delta t(B{=}0)$ and $0.37\Delta t$ at $g^2=4$, $m=0.75$; $\theta=\Delta t$ at $g^2=2$, $m=0.375$ (compressed angle $\beta=\theta/2g^2$ enters the program).

| lattice, plaquette | $(g^2, m)$, $\theta$ | cover | (a) compressed vs expm | (b) general vs compressed | general vs expm | dirty ancilla | CX comp. / gen. |
|---|---|---|---|---|---|---|---|
| 2x2, 0 | 4, 0.75, $\Delta t=0.24501$ | 58 | $9.2\times10^{-15}$ | $6.4\times10^{-16}$ | $3.1\times10^{-14}$ | 0 | 111 / 294 |
| 2x2, 0 | 4, 0.75, $0.37\Delta t=0.09065$ | 58 | $8.5\times10^{-15}$ | $1.6\times10^{-15}$ | $3.2\times10^{-14}$ | 0 | 111 / 294 |
| 2x2, 0 | 2, 0.375, $0.41259$ | 58 | $8.9\times10^{-15}$ | $9.9\times10^{-16}$ | $3.1\times10^{-14}$ | 0 | 111 / 294 |
| 2x3, 0 | 4, 0.75, $0.15644$ | 60 | $9.0\times10^{-15}$ | $1.0\times10^{-15}$ | $9.9\times10^{-14}$ | 0 | 111 / 294 |
| 2x3, 0 | 4, 0.75, $0.05788$ | 60 | $9.4\times10^{-15}$ | $1.1\times10^{-15}$ | $1.0\times10^{-13}$ | 0 | 111 / 294 |
| 2x3, 0 | 2, 0.375, $0.25680$ | 60 | $9.7\times10^{-15}$ | $8.1\times10^{-16}$ | $9.9\times10^{-14}$ | 0 | 111 / 294 |
| 2x3, 1 | 4, 0.75, $0.15644$ | 60 | $9.3\times10^{-15}$ | $1.2\times10^{-15}$ | $1.0\times10^{-13}$ | 0 | 111 / 294 |
| 2x3, 1 | 4, 0.75, $0.05788$ | 60 | $9.1\times10^{-15}$ | $1.3\times10^{-15}$ | $1.1\times10^{-13}$ | 0 | 111 / 294 |
| 2x3, 1 | 2, 0.375, $0.25680$ | 60 | $9.3\times10^{-15}$ | $8.0\times10^{-16}$ | $1.0\times10^{-13}$ | 0 | 111 / 294 |

Max over the table: (a) $9.7\times10^{-15}$, (b) $1.6\times10^{-15}$, general vs exact $1.05\times10^{-13}$. All $\le10^{-10}$ by at least three orders of magnitude. `meta` of the compressed term: `variant=compressed`, `archive_id=r05-F4-005`, `outer=none`, `program_sha256=43d02e76...7a80d5` (equals the entry's). Plan §2 (111 CX, 9 rotations, 104 fixed T, 4 ancillas; general 294 CX): reproduced on every plaquette (`counts_all.txt`): 2x2 plaq 0; 2x3 plaq 0, 1; 2x4 plaq 0, 1, 2 all give 111 / 9 / 104 / 4 anc / 16 wires. The 12 link qubits are the leading wires (e.g. 2x3 plaq 1: qubits 9..20).

## Notes (non-blocking)

- N1. `vendor/` already contains 39 ignored `.pyc` files from 2026-11-16 22:18 (before this step; they include the pyc of the very program file `005-sched-heads-under-electric.py`). Consequence: check 4a alone cannot distinguish a loader that writes a pyc from one that does not (a pyc that exists and is current is not rewritten), which is what the builder's unit test `test_program_circuit_writes_nothing_into_the_vendored_tree` shares. Check 4b (audit hook) does not have this weakness and shows no write event. I did not delete anything (asked not to); the pre-existing pyc are not part of the sha256 list and not tracked by git (`!!`).
- N2. The 2x3 cover in my independent check is a seeded subset of 60 (time: the first attempt with 300 columns took more than 15 min on the qiskit simulator, stopped by me); the full 2x3 / 2x4 covers are in the locked C1 rows, which passed.
- Not in this step (as designed): `outer="zero"`/`"gauss"` and the `F1` ids -> `NotImplementedError` (step 4.2); compressed diag/hop and `N1`, `N2`, `S1` -> step 4.5. Previous report 021's lru_cache defect did not recur: `@functools.lru_cache(maxsize=None)` sits on `_hop_local_gates` (twelve.py:119).

## Commands

```
source scratch/tester/021/env.sh    # PATH, unset FENC_SRC, 1 thread, PYTHONDONTWRITEBYTECODE=1, PT=taskset -c 15-17 pytest-safe -n 2
$PT -q <abs>/tests/acceptance/m4/test_compressed.py -k "(twelve and (C1 or C2 or C3 or A1)) or F2" -p no:cacheprovider
$PT -q <abs>/tests/acceptance/m{1,2,3,4,5,7} -m "not slow" ;  $PT -q .../m3 -m slow -k twelve ;  $PT -q .../tests/unit
taskset -c 15-17 python scratch/tester/022/phys_check.py        # JSON: scratch/tester/022/phys_check.json (commit 4b1ace11, dirty tree)
unset PYTHONDONTWRITEBYTECODE; python scratch/tester/022/audit_guard.py
```
Deterministic tests; the only seeded object is `local_cover` (conftest `SEED`, cap 60). Raw numbers: `scratch/tester/022/phys_check.json` (commit `4b1ace11` + dirty tree, parameters per row).
