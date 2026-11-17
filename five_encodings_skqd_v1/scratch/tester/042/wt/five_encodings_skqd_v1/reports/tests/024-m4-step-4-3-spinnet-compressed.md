# Tester report 024 -- M4 step 4.3 (spin-network compressed plaquette `r02-F1-002` in the wrapper) + follow-up N1 of report 023, mode `step`

- Date: 2026-11-17
- Git: `b78294a4` (HEAD), working tree with uncommitted step-4.3 changes (`src/fenc/terms/{twelve,archive,spinnet,spinnet_wrap}.py`, `tests/unit/test_terms_archive.py`; `git status` shows no other file under `src/` or `tests/` modified)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.3 (§5 M4 row 4.3; §4.1; §3.1; §2; METHODS §4-§7)
- Related reports: `reports/tests/023-m4-step-4-2-gauss-rewiring.md` (step 4.2, follow-up N1 handled here), `reports/tests/022-m4-step-4-1-twelve-compressed.md`. Builder note read: `scratch/builder4/step-4.3-notes.md`; every number below was measured by me.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 BLAS/OMP thread, `PYTHONDONTWRITEBYTECODE=1`, pytest through `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2`, one pytest call per acceptance folder (`scratch/tester/021/env.sh`). Scripts, logs and raw JSON: `scratch/tester/024/`.
- Orientation: `graphify update .`; `graphify affected "build_wrapped"` -> `build_term`, `_plaquette_compressed` (spinnet); `graphify affected "plaquette_archive"` -> `build_term` (twelve). All callers are covered by the acceptance ids, the unit file and the regression runs below.

## Verdict: PASS

All 31 requested ids are green (slow 2x4 rows included). The compressed spin-network plaquette equals $e^{-i\theta H_{\rm plaq}}$ to $\le1.0\times10^{-15}$ in my own Qiskit-statevector simulation (2x2 p0, 2x3 p0, p1, 2x4 p0, p1, p2; both $(g^2,m)$ points; $\theta\in\{\Delta t,0.37\Delta t\}$; columns from both sectors), agrees with the general wrapped circuit to $\le8.3\times10^{-16}$ wherever I could run both, and $-\theta$ is rejected ($\ge2.1\times10^{-2}$). CX = 35 / 105 / 105 / 105 / 175 / 105, as plan §2. The `inner_span` / `inner_wires` meta are exactly as §4.1 specifies, the general variant is bit-identical to HEAD, and all 14 injected N1-violating patterns are refused. No regression; m4/m5/m7 failures are `NotImplementedError` only. No failure. Two observations (O1, O2) below, neither blocking.

## Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1a | `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | empty | empty | exact | PASS |
| 1c | `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` (start and end of session) | silent, rc 0 | silent, rc 0 both times; `find vendor -name '*.pyc'` = 39 before and after (as in reports 022/023) | exact | PASS |
| 2a | `m4/test_compressed.py` spinnet ids: C1 `[2x2,2x3 p0,p1,2x4 p0,p1,p2-spinnet]` (6), C2 `[2-spinnet, 3-spinnet]` (2), C3 `[spinnet]` (1), A2 `[2,3,4]` (3) | 12 pass | all pass (part of 2c) | locked | PASS |
| 2b | steps 4.1-4.2 ids: C1/C2/C3 `twelve` (9), A1 `[2,3,4]` (3), F1 (6 rows), F2 (1) | 19 pass | all pass (part of 2c) | locked | PASS |
| 2c | one call, `-m "slow or not slow" -k "(spinnet and (C1 or C2 or C3 or A2)) or (twelve and (C1 or C2 or C3 or A1)) or F2 or F1"` | 31 pass | **31 passed in 34.4 s** (`m4_ids.log`) | -- | PASS |
| 3a | compressed spin-network plaquette vs exact $e^{-i\theta H_{\rm plaq}}$ (Qiskit `Statevector`, idle wires dropped; exact columns by `expm_multiply` of the package operator), 2x2 p0 (all 58 cover columns), 2x3 p0 (60 of 577), 2x3 p1 (30 of 577), 2x4 p0 (60 of 744), 2x4 p1 (120 of 3442; 6-column run also kept), 2x4 p2 (60 of 744), $(g^2,m)\in\{(4,0.75),(2,0.375)\}$, $\theta\in\{\Delta t,0.37\Delta t\}$, columns from sectors $2B=0$ and $2B=2$ | $\le10^{-10}$ | max over all 28 configurations **$1.0\times10^{-15}$** (2x2 $\le6.7\times10^{-16}$; 2x3 $\le7.4\times10^{-16}$; 2x4 $\le1.0\times10^{-15}$) | $10^{-10}$ | PASS |
| 3b | dirty-ancilla norm of the compressed circuit | 0 | $\le4.0\times10^{-17}$ in all 28 configurations | $10^{-12}$ | PASS |
| 3c | compressed vs the general wrapped circuit, same columns, same simulator (2x2 p0, 2x3 p0, 2x3 p1; 2x4 not run: the general circuit has 25 wires, $2^{25}$ complex amplitudes per column) | $\le10^{-10}$ | max $8.3\times10^{-16}$ (12 configurations); general vs exact $\le5.8\times10^{-16}$ | $10^{-10}$ | PASS |
| 3d | negative control: the same circuits against $e^{+i\theta H_{\rm plaq}}$ (sign flipped) | $\ge10^{-3}$ | min $2.1\times10^{-2}$ (2x4 p1, $0.37\Delta t$, $g^2=4$), max $4.1\times10^{-1}$ (2x2, $g^2=2$, $\Delta t$) | $10^{-3}$ | PASS |
| 3e | CX of compressed (n three-valent corners 0/2/2/2/4/2) | 35 / 105 / 105 / 105 / 175 / 105 | 35 / 105 / 105 / 105 / 175 / 105 (2x2 p0; 2x3 p0,p1; 2x4 p0,p1,p2); general 58 / 128 / 128 / 128 / 198 / 128 | exact | PASS |
| 3f | $T(10^{-6})$ (`fenc.counts.t_count`), compressed > general, equal to the builder's table | builder: 830 / 1172 / 1420 / 1182 / 1758 / 1430 vs 306 / 628 / 876 / 630 / 1206 / 878 | **identical**: compressed 830 / 1172 / 1420 / 1182 / 1758 / 1430, general 306 / 628 / 876 / 630 / 1206 / 878; compressed > general on every plaquette (ratio 1.46 to 2.71); plan §2 ranges 306-1206 -> 830-1758 reproduced; `t_fixed` 16 / 96 / 96 / 96 / 176 / 96 (general 56 / 136 / 136 / 136 / 216 / 136); $n_{\rm rot}$ 13 / 17 / 21 / 17 / 25 / 21; 7 ancillas (general 13); wires 11 / 15 / 15 / 15 / 19 / 15 | exact | PASS |
| 4a | `strip_outer(qc, 8, 8)` vs the program built independently by `module.build(default_spec("spinnet","step").with_angles(0, -beta))` (loaded from the vendored file by my own importlib code): instruction order, names, wire map ($i\to i$ for $i<8$, $i\to i-8$ for $i\ge16$), parameters, global phase (program 0.0 = stripped 0.0), returned ancilla count (see note) | identical | identical for all 6 plaquettes x 3 $(g^2,\theta)$ pairs (incl. $\theta<0$); no instruction touches wires 8-15 | exact | PASS |
| 4b | angle mapping $\theta\to(\alpha,\beta_{\rm spec})=(0,-\theta/2g^2)$ | the program's `rz(2c*spec.beta)` with $c\in\{\pm\tfrac14,\pm\tfrac12,\pm\tfrac34,1\}$ | rz angles / $(-\beta)$ with $\beta=\theta/2g^2$ take exactly the values $\{-\tfrac34,-\tfrac12,-\tfrac14,\tfrac14,\tfrac12,\tfrac34,1\}$ (the vendored program: `rz(float(2*c)*spec.beta)` with $c\in\{\tfrac12,-\tfrac14,\tfrac14,-\tfrac18,-\tfrac38,\tfrac38,\tfrac18\}$); sign and factor 2 are confirmed physically by 3a (error $10^{-15}$) and 3d (the opposite sign gives $\ge2\times10^{-2}$); the vendored spec states the sign of $\beta$ is a convention at $j_{\max}=\tfrac12$, so only the physical check decides, and it passes at two angles and two couplings | exact | PASS |
| 4c | `meta["inner_span"]`: `tc.circuit.data[start:stop]` equals the program circuit with its outer wires removed, gate for gate with the wire map of `inner_wires` (zero-angle `p`/`rz` kept) | equal | equal for 6 plaquettes x 3 $(g^2,\theta)$; the part before `start` has length equal to the part after `stop`, and both equal the general circuit's wrapper fragment and its inverse (`ops[:start]`, `ops[stop:]` identical to the general variant's) | exact | PASS |
| 4d | `meta["inner_wires"]` | 8 inner data wires then the program's ancillas; first four = links b, r, t, l; the 4 corner qubits and the ancillas on clean wires | length $8+n_{\rm anc}^{\rm prog}$ (9: one program ancilla), all distinct; `[tc.qubits[w] for w in wires[:4]] == [pl[b], pl[r], pl[t], pl[l]]`; `wires[4:]` $\ge$ `len(tc.qubits)` for every plaquette; e.g. 2x2: `[0..7, 10]`; 2x4 p1: `[0,1,2,3,12,13,14,15,18]` | exact | PASS |
| 4e | other meta: `variant == "compressed"`, `archive_id == "r02-F1-002"`, `program_sha256` = archive entry's | as stated | all as stated; sha256 prefix `750151e9ad417de7` | exact | PASS |
| 4f | general variant unchanged: HEAD's `spinnet_wrap.py` (`git show HEAD:...`, loaded by importlib) vs the working tree, `build_wrapped(Lx, P, theta, g2)` for 6 plaquettes x 2 points | identical ops, qubits, `n_anc`, global phase, meta | identical in 12 of 12; meta keys `construction, encoding, g2, gauge_const, gauge_links, index, interior_corners, kind, sign_choice, theta, variant` (no `inner_span`/`inner_wires`); `build_term(... "general")` differs from `build_wrapped` only by the `"m"` key that HEAD's `build_term` already adds (the general branch of `spinnet.py` is unchanged in the diff) | exact | PASS |
| 4g | N1 refusals (`scratch/tester/024/n1_probe.py`, hand-built 31-wire programs injected through a patched `archive.program_circuit`, `outer="gauss"`, `r05-F2-005`): lone `cx(13,5)`; lone read followed by unrelated gate; different targets `cx(13,5) cx(15,6)`; non-adjacent `cx(13,5) h(5) cx(15,5)` and `cx(13,5) x(7) cx(15,5)`; same wire twice; cross corner `cx(13,5) cx(21,5)`; `cx(13,5) cx(14,5)`; outer target `cx(5,13)`; pair plus trailing lone read; `13,15,13` onto one target; pair onto an outer target `cx(13,22) cx(15,22)`; `cz(13,5) cz(15,5)`; `cx(13,5) cx(15,5) cx(15,5)` | `ValueError` for all 14 | **14 of 14 `ValueError`** (message: "... instruction on outer wires [...] that the Gauss-law rewiring does not cover (it needs adjacent cx pairs onto one target from wires 13/15 or 21/23)") | -- | PASS |
| 4h | N1 accepted patterns: `cx(13,t) cx(15,t)`, `cx(15,t) cx(13,t)`, `cx(21,t) cx(23,t)`, `cx(23,t) cx(21,t)`, two pairs plus other gates | pair -> cx's from the mapped qubits (13 -> {25}, 15 -> {26, 2}, 21 -> {31}, 23 -> {32} on 2x3 p1) onto the same target, nothing else changed | e.g. `cx(13,5) cx(15,5)` -> `cx(12,5) cx(13,5) cx(14,5)` (wires after reindexing); `cx(21,5) cx(23,5)` -> `cx(15,5) cx(16,5)`; order kept; other gates untouched | -- | PASS |
| 4i | outer-blind entry with `outer="gauss"` (`r05-F4-005`) | `ValueError` | `ValueError`: "reads no outer wire: outer='gauss' has nothing to rewire (use outer='none')"; `outer="none"` builds (12 qubits, 4 ancillas), `"zero"` builds (12 qubits, 20 ancillas) | -- | PASS |
| 5a | m1 (whole folder, default selection incl. slow rows) | green | 27 passed | -- | PASS |
| 5b | m2 | green | 47 passed | -- | PASS |
| 5c | m3 (whole folder) | green | 125 passed | -- | PASS |
| 5d | m3 slow spinnet rows (`-m slow -k spinnet`) | green | 15 passed | -- | PASS |
| 5e | `tests/unit` | green | **298 passed** (277 at report 023 + 21 new) | -- | PASS |
| 5f | m4 whole folder | only `NotImplementedError` | 33 failed, 35 passed (report 023: 45 failed, 23 passed; the 12 spinnet ids moved to green); 33 `FAILED`, 0 `E` lines other than `NotImplementedError` (19 LSH "no compressed LSH circuit", 7 twelve variants other than 'general', 7 spinnet variants other than 'general' (diag/hop compressed: step 4.5)) | exact | PASS |
| 5g | m5 | only `NotImplementedError` | 54 failed, 3 passed; 54 `FAILED`, 0 other `E` lines | exact | PASS |
| 5h | m7 | only `NotImplementedError` | 126 failed; 126 `FAILED`, 0 other `E` lines | exact | PASS |

Note on 4a: the strip routine's returned ancilla count is $n_{\rm prog}-n_{\rm data}-n_{\rm outer}$ = 1 for this program (17 wires - 8 - 8); `inner_wires` has $8+1=9$ entries, as table 4d says.

## Observations (not failures)

- **O1 (conservative N1 rule).** The gauss rewiring now refuses a pair of reads that is separated in the instruction list by an unrelated gate (`cx(13,5) x(7) cx(15,5)`), although the two `cx` would commute with it. This only matters for future archive entries; the only entry that reads outer wires (`r05-F2-005`) has the pairs adjacent (report 023, `look_program.py`), and refusing is the safe side. Mention for the builder's docstring: the docstring already says "ADJACENT".
- **O2 (coverage).** The Qiskit simulation uses a seeded subset of the local cover (rng seed 20261117) for 2x3 (30-60 of 577) and 2x4 (60-120 of 744/3442) because the Qiskit statevector costs $2^{15}$-$2^{19}$ amplitudes per column; the full covers (577 / 3442 / 400-capped) are covered by the locked C1/C2/C3 ids, which use the vendored sparse simulator and passed. 2x4 general-vs-compressed in Qiskit was not run (25-wire general circuit); the general circuit's exactness at 2x4 is covered by the m3 slow rows (15 passed).

## Commands

```
source scratch/tester/021/env.sh     # PATH, unset FENC_SRC, 1 thread, no bytecode, $PT = taskset -c 15-17 pytest-safe -n 2
bash scratch/tester/024/ids.sh       # 2c, 5a-5h  (logs: m4_ids.log m1.log m2.log m3.log m3_slow_spinnet.log unit.log m4.log m5.log m7.log)
taskset -c 17 python scratch/tester/024/phys_check.py 58 2:0                       # 3a-3d  -> phys_2x0.json
taskset -c 17 python scratch/tester/024/phys_check.py 60 3:0                       #        -> phys_3x0.json
taskset -c 16 env GEN=1 python scratch/tester/024/phys_check.py 30 3:1             #        -> phys_3x1.json
TAG=_gen0 GEN=0 taskset -c 17 python scratch/tester/024/phys_check.py 120 4:1      #        -> phys_gen0_4x1.json  (and 6 columns: phys_4x1_6cols.json)
TAG=_gen0 GEN=0 taskset -c 17 python scratch/tester/024/phys_check.py 60 4:0 4:2   #        -> phys_gen0_4x0_4x2.json
python scratch/tester/024/counts_check.py          # 3e, 3f -> counts.json
python scratch/tester/024/review_compressed.py     # 4a-4e
python scratch/tester/024/general_cmp.py           # 4f
python scratch/tester/024/n1_probe.py              # 4g-4i
python scratch/tester/024/summ.py                  # prints the table of 3a-3d from the phys*.json
```

Raw numbers: `scratch/tester/024/phys_*.json`, `counts.json` (commit `b78294a4`, working tree with uncommitted step-4.3 changes; seed 20261117 for the column subsets). All lattices use `conftest.local_cover` (default seed 20261116) before subsetting. `scratch/tester/024/phys_2x3p0.log` and `phys_2x3p1.log` are logs of the first, interleaved runs (the 60-column 2x3 p1 re-run was stopped on purpose; the 30-column file `phys_3x1.json` is the one used).
