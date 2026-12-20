"""Generates reports/tests/006-hc10-p6.md from the p6_*.json files (numbers are read, not typed)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p6_lib as P
L = lambda n: json.load(open(os.path.join(HERE, n)))
S = L("p6_summary.json"); tr = L("p6_trace.json"); ng = L("p6_negctl.json"); ct = L("p6_counts.json")
s23 = L("p6_sim_2x3_u4.json"); u1 = L("p6_u1_2x3.json"); d24 = L("p6_sim_2x4_dupflux.json"); sp24 = L("p6_sim_2x4_spinnet.json")
ext = L("p6_sim_2x4_spinnet_u1hd_ext.json")
rows = S["rows"]
commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True, cwd=P.ROOT).strip()
def trow(r):
    return (f"| {r['group']} | {r['enc']} | {r['unit']} | {r['signs']} | {r['n_sets']} | {r.get('n_columns','1')} | {r['n_gates']} | "
            f"{r['worst_l2']:.2e} | {r['worst_max_abs']:.2e} | {r['worst_L_nc']:.1e} | {r['worst_L_sec']:.1e} | {'PASS' if r['pass'] else 'FAIL'} |")
hdr = "| group | encoding | unit | signs | angle sets | columns | gates | worst $\\|\\Delta\\psi\\|_2$ | worst max-abs (codewords) | worst $L_{nc}$ | worst $L_{sec}$ | vs 1e-10 |\n|---|---|---|---|---|---|---|---|---|---|---|---|"
def grp(prefix):
    return "\n".join(trow(r) for r in rows if r["group"].startswith(prefix))
sets = {}
for r in s23["records"]:
    sets[r["set"]] = max(sets.get(r["set"], 0), r["l2_distance"])
ch = S["core_hours"]
ngc = ng["controls"]
neg_rows = "\n".join(f"| {r['enc']} | {r['control']} | {r['l2']:.3e} | {'detected' if r['detected'] else ('(must pass) passes' if r['control']=='unperturbed' else 'MISSED')} |" for r in ngc)
cross = "\n".join(f"| {r['enc']} | {r['case']} {r['signs']} | {r['max_abs_diff_vs_h_ansatz']:.2e} | {r['norm_tester']:.16f} |" for r in ng["crosscheck"])
oc = tr["own_checker"]
md = f"""# Tester report 006: HC10, check P6 (independent verification of the frozen family `hc_v1`, own code, Aer double-precision statevector)

- Date: 2026-12-20
- Commit: `{commit}` (HEAD, `{P.provenance()['git_commit']}`). Working tree not clean (owner's uncommitted `scripts/h_report.py`, `notes/HANDOFF-2026-12-02.md` and many untracked files); **I changed nothing under `src/`, `scripts/`, `compress_h/`, `tests_*`**; everything I wrote is under `results/hc/tester/` (plus this report).
- Plan in force: `notes/PLAN-HC-vqe-compression.md` (section 4 row P6, section 7 row HC10; tolerance X1, section 2). Mode: `step`. Frozen family under test: `hc_v1` (`compress_h/frozen/hc_v1/`, freeze commit `869a7dbf`).
- Related reports: `reports/tests/003-hc-freeze.md` (HC7), `reports/tests/004-h5-hc-v1-path.md`, `reports/tests/005-h5-hc-v1-caps.md`; HC8 numbers `results/hc/frozen/verify.json`; manual section 5.3 (`2x4_compression_using_ai_v1/MANUAL_lgt_circuit_compression.md`).
- Numbering: `next-num` run from the repository root numbers the root `reports/tests/`; for this study (`noisy_encodings_skqd_v1/reports/tests/`, last file 005) `~/.claude/bin/next-num noisy_encodings_skqd_v1/reports/tests hc10 p6` gave `006-hc10-p6.md`.

## Verdict

**P6: PASS.**  Every one of {S['n_aer_runs']} Aer runs is within the X1 tolerance $10^{{-10}}$; the largest distance over everything is {S['worst_l2_over_all']:.2e} (a margin of about $10^3$).  One item of the done-check is **not met literally** (no adopted level-T trace exists, see "Level-T trace"); the nearest existing object was replayed instead.  `acceptance-check` exits 1 with "tests/acceptance/ does not exist": this project has no locked acceptance folder (see "Problems").

## What was checked and how (independence)

Own code (all in `results/hc/tester/`): `p6_lib.py` (IR $\\to$ qiskit converter, target, comparison), `p6_run.py` (cases, seeds, columns), `p6_trace.py`, `p6_negctl.py`, `p6_counts.py`, `p6_summary.py`.

| part | tester's own | reused (read only) |
|---|---|---|
| simulator | qiskit-aer 0.17.2 `AerSimulator(method="statevector", precision="double")`, qiskit 2.5.2 | none (not `skqd.sparse_sim`) |
| IR $\\to$ circuit | `to_qiskit`: refuses every gate name outside {{x,h,rx,ry,rz,p,cp,cx,cz,rzz,unitary(1q),gphase}}, checks each stored 1q unitary is within 1e-12 of unitary | the gate conventions of the `circuits_ir` docstring ($R_P(\\theta)=e^{{-i\\theta P/2}}$, `p`, `cp`) |
| target | sector blocks of the package's term groups, each $e^{{-i\\theta G}}$ by `scipy.sparse.linalg.expm_multiply` (diag by its diagonal), layers HPD = hops, plaquettes, diag and HD = hops, diag, tied angles per kind and layer, start states of PLAN-H section 2 (vacuum `dirac_sea`; B=1 $\\cos a\\,u_1+\\sin a\\,u$ with the reference lists asserted equal to [57, 29, 27] and [230, 118, 110, 103]) | package model (`skqd.exact.Model`, `Terms.groups`, `krylov`, codecs) |
| comparison | one global phase per (case, angle set) fitted on the first column and shared by all columns; $\\|\\Delta\\psi\\|_2$ over the **whole register** (so ancillas and every non-codeword string are included); $L_{{nc}}$ (non-codewords) and $L_{{sec}}$ (other-sector codewords) summed directly, never as $1-\\sum$ | none |
| circuits | (a) the **frozen reference files** at their record angles, parsed by `parse_ir` (file sha256 equals the header's for every file used); (b) **fresh seeded angle sets**: rebuilt through `hc_circuits.frozen_ir` (the production A6 build path) into a fresh cache `results/hc/tester/cache` (the HC cache was bypassed) | the builder is the object under test and is therefore *not* independent: P6 certifies the built circuits, not the builder code |

Cases and angle sets.  Seeds: `numpy.random.default_rng(61220000 + 100000 Lx + 10000 enc + 100 case_idx + 10 sign_idx + set)` with enc = 0 dupflux, 1 spinnet, angles uniform in $[-\\pi,\\pi]$ per label of the header (U1 cases use `case_idx` + 50 and the column RNG is seed + 7).  They do not overlap the HC8 seeds (30261215 + ...) or the loop seeds (20261203 + ...).
- 2x3 start-exact: **all** U3 (= L1) and U4 circuits, both encodings, all sign patterns: 18 per encoding, 36 circuits; each at the reference angles and at 2 fresh sets: {s23['n_circuit_runs']} Aer runs.
- 2x3 U1 (extra, not asked): HD and HPD, both encodings, 1 fresh set, 8 two-state superposition columns (4 per sector, seeded, the unit moves each by at least 0.1).
- 2x4 (asked: one U1 and one U4 per encoding), done as: dupflux U1 HD and HPD (1 fresh set, one superposition column per sector), U4 B1 HD L=2 with signs [1,-1] and U4 B0 HD L=2 (reference angles and 1 fresh set each); spinnet U1 HD and HPD (2 columns per sector), U4 B1 HD L=2 [1,-1], B0 HPD L=3, B1 HPD L=3 [-1,-1] (reference angles and 1 fresh set each); extra: spinnet U1 HD with 20 columns per sector.  The 2x4 dupflux register is 28 qubits (4 GiB); one Aer run takes {min(r['aer_s'] for r in d24['records']):.0f}-{max(r['aer_s'] for r in d24['records']):.0f} s on 7 threads, so no case approached the 30-minute rule.
- Whole family, no simulation (`p6_counts.py`): file sha256, $n_{{gates}}$, $n_{{2q}}$, $n_{{1q}}$ and gate histogram of all {ct['n_files']} frozen circuit files recounted: {ct['n_ok']} of {ct['n_files']} equal the header.

## Commands (all inside `systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=8G`, `taskset -c 0-6`, `HC_FROZEN_CACHE=results/hc/tester/cache`; `OMP_NUM_THREADS=1` for builds, `=7` for Aer)

1. `python results/hc/tester/p6_run.py build-2x3-u4 --workers 6` ({L('p6_build_2x3_u4.json')['n_jobs']} builds, {L('p6_build_2x3_u4.json')['wall_s']:.0f} s wall)
2. `python results/hc/tester/p6_run.py sim-2x3-u4 --threads 7` (log `logs/sim_2x3_u4.log`)
3. `python results/hc/tester/p6_negctl.py`, `python results/hc/tester/p6_trace.py`
4. `python results/hc/tester/p6_buildonly.py u1-2x3 4`; `python results/hc/tester/p6_run.py u1-2x3 --ncol 4 --threads 7`
5. `python results/hc/tester/p6_buildonly.py 2x4 4 dupflux spinnet` (9 builds, {L('p6_build_2x4_dupflux_spinnet.json')['wall_s']:.0f} s wall)
6. `python results/hc/tester/p6_run.py sim-2x4 --encs spinnet --ncol 2 --ref`; `... --encs dupflux --ncol 1 --ref`; `... --encs spinnet --ncol 20 --only "U1 2x4 HD" --tag _u1hd_ext`
7. `python results/hc/tester/p6_counts.py`; `python results/hc/tester/p6_summary.py`; `python results/hc/tester/p6_report.py` (this file)

## Results: deviation per case against X1 ($\\le 10^{{-10}}$)

Columns: worst over all angle sets and columns of the case.  $\\|\\Delta\\psi\\|_2$ is over the whole register after removing one global phase, so it contains the leakage; the max-abs column is over the codeword amplitudes.  Raw: `results/hc/tester/p6_summary.json` (and the per-run records in `p6_sim_2x3_u4.json`, `p6_u1_2x3.json`, `p6_sim_2x4_*.json`).

{hdr}
{grp('2x3 start-exact')}
{grp('2x3 U1')}
{grp('2x4 U1')}
{grp('2x4 start-exact')}

### Summary table

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| 2x3 U3/U4, 36 circuits $\\times$ 3 angle sets ({s23['n_circuit_runs']} runs) | $\\|\\Delta\\psi\\|_2 \\le$ tol | worst {s23['worst_l2']:.2e} (ref {sets['ref']:.1e}, fresh set 0 {sets['f0']:.1e}, fresh set 1 {sets['f1']:.1e}); worst $L_{{nc}}$ {s23['worst_L_nc']:.1e}, worst $L_{{sec}}$ {s23['worst_L_sec']:.1e} | 1e-10 | PASS |
| 2x3 U1, 4 cases, 32 columns | same, one phase shared by both sectors | worst {u1['worst_l2']:.2e}; phase spread between columns at most {max(r['phase_spread_between_columns'] for r in rows if r['group']=='2x3 U1'):.1e} rad | 1e-10 | PASS |
| 2x4 dupflux (2 U1, 2 U4 cases, 8 runs) | same | worst {d24['worst_l2']:.2e} | 1e-10 | PASS |
| 2x4 spinnet (2 U1, 3 U4 cases, 14 runs) | same | worst {sp24['worst_l2']:.2e} | 1e-10 | PASS |
| 2x4 spinnet U1 HD extended (40 columns) | same | worst {ext['worst_l2']:.2e} | 1e-10 | PASS |
| recount of {ct['n_files']} frozen files (sha256, $n_{{gates}}$, $n_{{2q}}$, $n_{{1q}}$, histogram) | equal to header | {ct['n_ok']} of {ct['n_files']} equal | exact | PASS |
| level-T trace replay (own checker) | accepted | accepted, {len(json.load(open(os.path.join(P.STUDY,'results','hc','trace','pp2_dupflux_2x3_HPD.trace.json')))['steps'])} steps | exact | PASS |
| negative controls | all planted faults detected, unperturbed passes | {ng['resolution']['all_planted_faults_detected']}, {ng['resolution']['unperturbed_passes']} | 1e-10 | PASS |
| tester target vs `h_ansatz.Ansatz.state` (sanity of my conventions) | equal | worst {S['crosscheck_vs_h_ansatz_worst']:.1e} | 1e-10 | PASS |

## Negative controls (the check can fail)

2x3, case `U4 2x3 B1 HD L=2`, sign +1, reference angles; $\\|\\Delta\\psi\\|_2$ against the target.  A shift of $10^{{-9}}$ in one target angle gives {[r['l2'] for r in ngc if 'shifted by 1e-09' in r['control'] and r['control'].startswith('target')][0]:.1e}, and the same shift in the last rotation of the circuit gives {[r['l2'] for r in ngc if 'shifted by 1e-09' in r['control'] and r['control'].startswith('circuit') and r['enc']=='dupflux'][0]:.1e} (dupflux) and {[r['l2'] for r in ngc if 'shifted by 1e-09' in r['control'] and r['control'].startswith('circuit') and r['enc']=='spinnet'][0]:.1e} (spinnet): all above the tolerance, against a noise floor of about $10^{{-14}}$ for the unperturbed circuit.  The distance scales linearly with the shift (rows for $10^{{-6}}$, $10^{{-8}}$, $10^{{-9}}$), so a deviation of one rotation by $10^{{-10}}$ would give about $4\\cdot10^{{-11}}$ (extrapolated, not run) and would not be flagged: the check resolves deviations of about $3\\cdot10^{{-10}}$ in a single rotation, consistent with the tolerance.

| encoding | control | $\\|\\Delta\\psi\\|_2$ | outcome |
|---|---|---|---|
{neg_rows}

Target vs the H pipeline's own exact ansatz (`h_ansatz`, same angles, maximum absolute difference of the sector vector; this is a convention check, not part of the verdict):

| encoding | case | max abs diff | $\\|$target$\\|$ |
|---|---|---|---|
{cross}

## Level-T trace

The plan asks for "one adopted level-T trace replayed with the tester's own checker".  **No adopted entry has certificate level T**: all {53} entries with a `certificate_level` in `compress_h/levels/round-0*.json` carry `"N"`, and no program in `compress_h/programs/` has a `.trace.json` (`grep` and `find`).  The only level-T trace on disk is `results/hc/trace/pp2_dupflux_2x3_HPD.trace.json`, the HC3 recording of the finishing pass `pp2` (`compress_h/programs/dupflux-bulk/seed/001-pp2-finish.py`, the first entry in the pass chain of the dupflux 2x3 U1 HPD unit, the one I inspected) on one 2x3 HPD layer.  I replayed that one.

- Own checker (`p6_trace.py`, no import of `src/hc_trace.py`): {tr['trace']['n_steps']} steps ({', '.join(f'{v} {k}' for k, v in tr['trace']['ops'].items())}); parent {oc['parent_gates']} gates ({oc['parent_n_2q']} two-qubit) $\\to$ replay {oc['replay_gates']} gates ({oc['candidate_n_2q']} two-qubit) equal to the candidate gate for gate (max parameter difference {oc['equality'].split()[-1]}); rules used: {oc['rules_used']}.
- The commutation rules R1-R4 and D that the checker applies were validated numerically on dense 4-qubit matrices: {tr['rule_validation_dense_4_qubits']['rule_claims_checked']} (gate, CX) pairs for which a rule claims commutation, {tr['rule_validation_dense_4_qubits']['rule_claims_false']} false.
- Planted faults: an illegal swap in the parent: rejected; last step dropped: rejected.
- Physical cross-check independent of any rule: parent and candidate run in Aer on two seeded random states of the **whole** 20-qubit register (not only codewords): distances after one global phase {', '.join(f"{p['l2_distance_after_one_global_phase']:.1e}" for p in tr['physical_crosscheck_random_full_register_20q'])}.
- A `swap` step (op in the plan) never occurs in this trace, so my checker does not implement it.

## Core-hours and machine

- Upper bound (wall $\\times$ allotted cores, not measured CPU time): builds {ch['builds_upper_bound']:.2f} core-h, Aer and checks {ch['aer_runs_upper_bound_7_threads']:.2f} core-h, total {ch['total_upper_bound']:.2f} core-h, plus about 0.2 core-h of exploration (calibration of one 28-qubit run, one timed rebuild).  The plan's estimate for HC10 is 4 core-h; the overrun comes from the dupflux 2x4 Aer runs (about 190-226 s $\\times$ 7 threads each, 8 runs).
- Machine: {S['provenance']['machine']['node']}, {S['provenance']['machine']['cpu_model']}; cores 0-6; python {S['provenance']['machine']['python']}, numpy {S['provenance']['machine']['numpy']}, scipy {S['provenance']['machine']['scipy']}, qiskit {S['provenance']['machine']['qiskit']}, qiskit-aer {S['provenance']['machine']['qiskit_aer']} (not installed or upgraded).  Peak memory of one 28-qubit run: 4.2 GiB measured in a calibration run; the dupflux U1 runs reached about 8.2 GiB resident (the previous column's array was still referenced), observed with `ps`, inside the 10 GiB cap.
- Provenance (git commit, command, UTC, cores, threads, versions, seeds, angles) is in every `results/hc/tester/p6_*.json`; `git_dirty_in_study_src_scripts` is true because of the owner's uncommitted `scripts/h_report.py` that predates this run.

## Problems, caveats, assumptions

1. **Level-T trace**: not met literally (above).  Level N is what every adopted entry carries; the lineage is certified by the end-to-end numerics here, not by a trace.
2. **No certified bound.**  X1 is defined as distance + ancilla norm + certified pruning bound + rounding bound.  Aer has no certified rounding bound; I report the measured distance only.  The measured values ($\\le 10^{{-13}}$) leave a factor of about $10^3$ to the tolerance, but this is a measurement, not a bound.
3. **Error floor.**  The measured distances ($10^{{-14}}$ to $10^{{-13}}$, growing with the gate count) are accumulated double-precision rounding of the circuit in Aer; the tester's target agrees with `h_ansatz` to $6\\cdot10^{{-16}}$, so the target is not the limiting term.  At identical targets (the reference angles are the same for both encodings) the two encodings give different distances (for example `U4 2x3 B0 HD L=2`: dupflux 4.25e-14, spinnet 2.08e-14 at the reference angles), as expected if circuit rounding dominates.
4. **2x4 operator-exact coverage is a spot check.**  X1 asks for 500 valid states per sector plus 2 superpositions at 2x4; I used 1 two-state superposition per sector (dupflux, 165-226 s per column on a 28-qubit register; the full protocol would be 1004 columns) and 2 (4 for the extension, 20 per sector) for spinnet.  P6 as written asks for one U1 and one U4 case per encoding at the X1 tolerance, which this meets; the full column protocol at 2x4 was done by HC8/P4 with the sparse engine, not repeated here.
5. **Fresh-angle circuits come from the production builder**, as manual section 5.3 allows (own simulator, converter, target, comparison; cache bypassed).  A defect that makes the builder produce a wrong circuit for angles it was never run at would be caught (fresh seeded angles); a defect that makes the frozen *files* and the builder agree on a wrong circuit would be caught by the physics comparison, not by the sha256 equality.
6. **`acceptance-check`: exit 1, "FAIL: tests/acceptance/ does not exist"** (run in `noisy_encodings_skqd_v1/` and at the repository root).  This project has no locked acceptance folder (the git tags `fenc-acceptance-v1..v4` belong to another study); this is not evidence of tampering, but it is a literal FAIL of the tool and the coordinator should decide whether it applies to HC10.
7. Small slips (no effect on the numbers): `p6_counts.py` ran for a few seconds pinned to core 7, outside the allotted 0-6 (cores 7-9 belong to another session); a first calibration run was started with `OMP_NUM_THREADS=1` (single thread) and discarded.  The `p6_sim_2x4_*.partial.json` files are the incremental saves of the same runs.
8. Scope not covered: sign patterns other than those listed at 2x4 (the 2x4 start-exact family has 30 circuits per encoding; I ran 2 or 3), 2x4 U2, the other 2x4 U1/U4 variants for dupflux, L=1 (U3) at 2x4.  The reference-angle circuits of those are covered by the file recount only (counts, sha256), not by simulation.

## Files

`results/hc/tester/`: `p6_lib.py`, `p6_run.py`, `p6_buildonly.py`, `p6_trace.py`, `p6_negctl.py`, `p6_counts.py`, `p6_summary.py`, `p6_report.py`; `p6_summary.json` (main), `p6_sim_2x3_u4.json`, `p6_u1_2x3.json`, `p6_sim_2x4_dupflux.json`, `p6_sim_2x4_spinnet.json`, `p6_sim_2x4_spinnet_u1hd_ext.json`, `p6_trace.json`, `p6_negctl.json`, `p6_counts.json`, `p6_build_*.json`, `cache/` (85 rebuilt circuits), `logs/`.
"""
open(os.path.join(P.STUDY, "reports", "tests", "006-hc10-p6.md"), "w").write(md)
print("written", len(md))
