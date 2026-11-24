# 001 - Why Qiskit Aer returns wrong `save_amplitudes` values under cache blocking

Date: 2026-11-24.  Git commit: `9a33dddb` (the folder `aer_readback_bug_v1/` is new and uncommitted; nothing outside it was modified).  Prompt in force: the coordinator's fixer brief of 2026-11-24 (root-cause the readback bug of `compressed_noiseless_v1/reports/002-noiseless-compressed-2x4-gpu.md`, sections 2 and 5); there is no `prompts/` file for it.  Related: `compressed_noiseless_v1/reports/002-noiseless-compressed-2x4-gpu.md` (where the bug was found), `gpu_env_v1/reports/001-gpu-env-validation.md` (the 28-qubit settings).

Every number below is copied from a JSON file in `aer_readback_bug_v1/results/` (named next to it) or from the command output that wrote it.

## 1. What was asked

Find the mechanism by which Qiskit Aer 0.15.1 (env `skqd-gpu`) returns wrong values from `save_amplitudes` / `save_amplitudes_squared` when cache blocking is on; explain why at 28 qubits exactly 10 of the 75 class-A v2 circuits (`B0_ref281_k1..k5`, `B1_ref103_k1..k5`) and none of the 75 class-B v2 circuits were hit; test the explanation by prediction; check Aer 0.17.2 (env `coding`); give a verified workaround; say whether any project number could have been affected.

Words used below.  *Cache blocking*: an Aer mode that cuts the $2^n$-amplitude statevector into *chunks* of $2^B$ amplitudes ($B$ = `blocking_qubits`) so that each gate is applied chunk by chunk.  Only gates whose qubits lie in the lowest $B$ bit positions (the *chunk qubits*) can be applied that way, so Aer's *cache-blocking pass* (a transpiler step inside Aer, C++) inserts *chunk swaps*: exchanges of a high bit position with a chunk bit position, which physically move a qubit's data into the chunk.  *Layout* $\sigma$: the map logical qubit $\to$ physical bit position after these swaps.  *Fusion*: an Aer pass that merges consecutive gates into larger matrices before cache blocking.  *Involution*: a permutation equal to its own inverse ($\sigma^2=\mathrm{id}$), i.e. one made of disjoint pair exchanges only.  *Executor*: the Aer C++ object that runs the blocked op list on the chunks.

## 2. What was done

1. Read the Aer 0.15.1 source (`git clone --depth 1 --branch 0.15.1`, read only, in the session scratchpad; also tag 0.17.2 and `main` at commit `cb25c05`, 2026-11-23).
2. Wrote `aer_readback_bug_v1/scripts/blocking_model.py`: a line-by-line Python port of the cache-blocking pass (`src/transpile/cacheblocking.hpp`) and of the executor's qubit-map bookkeeping.  Given only an op list, it predicts what `save_amplitudes` returns.
3. Minimal reproducer + one-factor-at-a-time study + 300 random circuits (`scripts/repro_minimal.py`), in both Aer versions.
4. All 55 compressed 2x3 class-A circuits at $B=17,18,19$: Aer readback vs exact state vs the model fed with Aer's own fused op list (`fusion_verbose=True`) (`scripts/validate_model_2x3.py`); repeated at $B=18$ in Aer 0.17.2.
5. 28 qubits: one GPU run per reference (30 runs, 1002 s of GPU, production settings + `fusion_verbose`, shots = 1) to obtain the fused op lists (`scripts/probe_2x4_gpu.py`); a **prediction** of pass/fail and of the readback values for all 150 production circuits written to `results/2x4/predictions.json` *before* any production record was read (`scripts/predict_2x4.py`); then the comparison (`predict_2x4.py --compare`).
6. Two workarounds verified on the 55 2x3 circuits (`scripts/workaround_2x3.py`).

All CPU work on cores 14-17; the GPU probe in a user scope capped at 8 GiB host memory.

## 3. Results

### 3.1 The mechanism (source citations, Aer 0.15.1)

There are two bookkeeping copies of the layout, and only one is right.

* The **transpiler** keeps the correct layout `qubitMap_` (logical $\to$ physical).  On a chunk swap it updates it *by value* (`cacheblocking.hpp:584-594`), and when it emits the `save_amplitudes` op it even rewrites the op's qubit list through the correct map (`cacheblocking.hpp:688-693`).  `save_amps` / `save_amps_sq` are explicitly exempted from the "restore the original qubit order first" step that every other non-gate op (e.g. `save_statevector`, sampled `measure`) gets (`cacheblocking.hpp:664-673`, restore at `:685-686`).  So the save is executed with the qubits still permuted.
* The **executor** keeps its own map `qubit_map_` and updates it on each chunk swap with
  `std::swap(qubit_map_[q0], qubit_map_[q1]);` (`parallel_state_executor.hpp:1141`, in `apply_chunk_swap`), where `q0, q1` are **physical** positions.  That swaps the entries *at index* $q_0,q_1$ (right composition, $m\leftarrow m\circ\tau$) instead of exchanging the logical qubits that *sit at* $q_0,q_1$ ($\sigma\leftarrow\tau\circ\sigma$).
* `apply_save_amplitudes` (`statevector_executor.hpp:800-845`) ignores the op's (correctly mapped) qubit list and reads the chunk at `mapped_index(op.int_params[i])` (`:810`, `:830`), which moves bit $i$ of the requested index to bit `qubit_map_[i]` (`parallel_state_executor.hpp:391-402`).

With chunk swaps $\tau_1,\dots,\tau_r$ (each a transposition of two physical positions) the true layout and the executor map are
$$\sigma=\tau_r\circ\cdots\circ\tau_1,\qquad m=\tau_1\circ\cdots\circ\tau_r=\sigma^{-1}.$$
The physical statevector holds $\psi_{\rm phys}\big(\sum_l b_l 2^{\sigma(l)}\big)=\psi\big(\sum_l b_l2^l\big)$.  For a requested index $x=\sum_i x_i2^i$ Aer returns $\psi_{\rm phys}\big(\sum_i x_i2^{m(i)}\big)$, which is
$$A(x)=\psi(x'),\qquad x'_l=x_{\sigma^2(l)} .$$
So the readback is a **bit permutation by $\sigma^{2}$** of the true state: exact when $\sigma$ is an involution (identity, or disjoint pair swaps), wrong as soon as the layout at the save contains a cycle of length $\ge 3$.  A layout that is a single swap or two disjoint swaps hides the bug completely, which is why most circuits pass.

A second, independent defect: `restore_qubits_order` inserts in-chunk *ordinary* `swap` gates (`cacheblocking.hpp:439`, `:467`, `insert_swap(..., false)`); they are executed as gates and never reach `qubit_map_` at all.  So if anything forces a restore before the `save_amplitudes` (e.g. a `save_statevector` in front of it), the physical order is back to identity but `qubit_map_` is not, and the readback is still wrong (factor study below).  A third, read-only finding not reachable here: `apply_multi_chunk_swap` updates `std::swap(qubit_map_[qubits[i * 2]], qubit_map_[qubits[i * 2] + 1])` (`parallel_state_executor.hpp:1351`), apparently meant to be `qubits[i * 2 + 1]`; that path is used only with several MPI processes (single process: `distributed_proc_bits_ = 0`, so `:786-799` always calls `apply_chunk_swap`).  Untested (no MPI here).

Only `save_amplitudes`, `save_amplitudes_squared` (statevector) and the density-matrix `save_amplitudes_sq` call `mapped_index` (grep over `src/`).  Measurement sampling runs after a restore and reads physical positions, `save_statevector` / `save_statevector_dict` run after a restore, and `save_expval` uses the op's mapped qubits: none of them is affected, which matches report 002 (samples shot-for-shot identical, `save_statevector_dict` right).

### 3.2 Minimal reproducer

```python
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

qc = QuantumCircuit(3)
for q, (a, b, c) in enumerate([(0.3, 0.7, 1.1), (1.3, 0.2, 0.5), (0.9, 1.7, 0.4)]):
    qc.u(a, b, c, q)
qc.rxx(0.8, 0, 2)          # needs qubit 2 in the chunk  -> chunk swap (1,2)
qc.rxx(1.1, 1, 2)          # needs logical 1, now at bit 2 -> chunk swap (0,2): layout is a 3-cycle
for q, (a, b, c) in enumerate([(0.6, 0.1, 0.9), (0.4, 1.9, 0.3), (1.2, 0.8, 0.6)]):
    qc.u(a, b, c, q)
psi = Statevector(qc).data
c = qc.copy(); c.save_amplitudes(list(range(8)), label="amp"); c.measure_all()
for blk in (None, 2):
    kw = dict(method="statevector", precision="double", zero_threshold=1e-13)
    if blk: kw.update(blocking_enable=True, blocking_qubits=blk)
    amp = np.asarray(AerSimulator(**kw).run(c, shots=16, seed_simulator=7).result().data(0)["amp"])
    print(blk, np.abs(amp - psi).max())
```

Result (`results/repro_minimal_aer0.15.1.json`, key `minimal`): unblocked $\max_x|A(x)-\psi(x)|=6.2\times10^{-17}$; blocked ($B=2$) $0.642$.  The readback is $A(x)=\psi(P(x))$ with bit map $P=[2,0,1]$ (bit $i\to P[i]$).  The model gives the blocked op list `swap_chunk[1,2]`, `swap_chunk[0,2]`, `save_amplitudes[2,0,1]`, true layout $\sigma=[2,0,1]$, executor map $[1,2,0]=\sigma^{-1}$, and predicts the 8 returned values to $1.2\times10^{-16}$.  Note that the transpiler hands the save op the qubit list $[2,0,1]=\sigma$, the right answer, which the executor does not use.

One factor at a time (same file, key `factors`; numbers are $\max|A-\psi|$):

| Change | Result | Reading |
|---|---|---|
| no measurement after the save (`save_statevector` instead) | 0.642 | the measurements are not the trigger |
| `save_amplitudes_squared` | 0.337 (on $|\psi|^2$) | same code path |
| requested indices in a scrambled order | 0.642 | index order irrelevant |
| `save_statevector` placed *before* `save_amplitudes` | 0.642; model $1.2\times10^{-16}$ | restore makes $\sigma=\mathrm{id}$ but leaves $m=(1\,2)$: second defect |
| only one chunk swap (layout a single pair swap) | $8.8\times10^{-17}$ | involution: bug hidden |
| no chunk swap needed | 0 | no permutation |

Random circuits (key `random`): 300 circuits, $n=4..6$, $B=2..n-1$, random `rxx`, `rzz`, `cx` and 1-qubit gates.  125 readbacks wrong; the model predicts pass/fail correctly in 300/300 and every returned value to $10^{-12}$ in 300/300; executor map $=\sigma^{-1}$ in 300/300; "wrong $\Leftrightarrow$ layout not an involution" holds in 300/300.

### 3.3 The 2x3 circuits (20 qubits)

`results/validate_model_2x3_aer0.15.1.json` (CPU, fp64, fusion on as in production; wall 395 s):

| $B$ | Aer readback wrong (of 55) | model predicts wrong | pass/fail agreement | worst $|A_{\rm Aer}-A_{\rm model}|$ | worst $|A_{\rm report\,002}-A_{\rm model}|$ |
|---|---|---|---|---|---|
| 17 | 55 | 55 | 55/55 | $2.29\times10^{-15}$ | $2.29\times10^{-15}$ (`cpu_amp_b17`) |
| 18 | 50 | 50 | 55/55 | $2.37\times10^{-15}$ | $2.45\times10^{-15}$ (`amp_b18`, GPU) |
| 19 | 45 | 45 | 55/55 | $2.37\times10^{-15}$ | $2.37\times10^{-15}$ (`cpu_amp_b19`) |

The model, fed with nothing but Aer's fused op list, reproduces every stored readback of report 002 (CPU and GPU) to rounding.  At $B=18$ the 5 correct circuits are all of reference `B0_ref86`, layout $(2\,18)(5\,19)$, an involution; the wrong ones have e.g. $(2\,18)(5\,19\,17)$, whose $\sigma^2$ is a 3-cycle on bits $\{5,17,19\}$ (report 002 saw "bits 5 and 19 exchanged", which is that 3-cycle seen on states where bit 17 rarely differs).  In every 2x3 reference the preparation sets qubit 19 (`results/structure_2x3_classA.json`), a qubit outside an 18- or 17-qubit chunk, which is why almost all 2x3 circuits are hit.

### 3.4 Aer 0.17.2

The three relevant files (`cacheblocking.hpp`, `parallel_state_executor.hpp`, `statevector_executor.hpp`) are byte-identical between tags 0.15.1 and 0.17.2 (`diff`), and `main` at `cb25c05` still has the same lines (`parallel_state_executor.hpp:1145` and `:1355`, `statevector_executor.hpp:814`).  Measured in env `coding` (qiskit 2.5.2, qiskit-aer 0.17.2, CPU): the minimal reproducer gives the same 0.642 and model agreement $1.2\times10^{-16}$, the 300 random circuits give the same 125 wrong / 300 predicted (`results/repro_minimal_aer0.17.2.json`), and the 55 2x3 circuits at $B=18$ give 50 wrong, 55/55 predicted, worst model difference $2.37\times10^{-15}$ (`results/validate_model_2x3_aer0.17.2.json`).  **The bug is present in 0.17.2 and not fixed upstream.**

### 3.5 The 28-qubit pattern, predicted before checking

With $n=28$, $B=26$ only bits 26 and 27 lie outside the chunk, so every chunk swap is $(j,26)$ or $(j,27)$.  The gate structure of a reference's circuits is identical for $k=1..5$ (sha256 of names + qubits, `results/structure_2x4_classA_v2.json`, `..._classB_v2.json`), and the fused op lists of `B0_ref281_k1` vs `_k3` (class A) and `B1_ref103_k1` vs `_k4` (class B) are identical (323 and 184 ops; `results/2x4/*/fused_ops/`).  So one probe per reference fixes the swap sequence for all its $k$.

Prediction (`results/2x4/predictions.json`, created 2026-11-24 before the comparison; fail = model readback fails the production bar $10^{-10}$):

| Family | References | Chunk swaps before the save | Layout $\sigma$ | Predicted |
|---|---|---|---|---|
| class A v2 | 13 of 15 | $(4,26),(5,27)$ | $(4\,26)(5\,27)$, involution | pass |
| class A v2 | `B0_ref281` | $(17,26),(2,26),(5,27)$ | $(2\,26\,17)(5\,27)$ | **fail**, $\max|\delta\psi|$ 0.967 at $k=1$ |
| class A v2 | `B1_ref103` | $(14,27),(17,26),(2,27),(5,26)$ | $(2\,27\,14)(5\,26\,17)$ | **fail**, 0.965 at $k=1$ |
| class B v2 | all 15 | $(4,27),(5,26)$ or $(4,26),(5,27)$ | involution | pass |

Check against the production records of report 002 (`results/2x4/prediction_vs_production.json`): class A 75/75 agree (predicted fail list = production fail list, the 10 circuits named in the brief), class B 75/75 agree (0 fails).  The production readback values are reproduced by the prediction to $3.40\times10^{-14}$ (class A, including the 10 wrong ones, e.g. `B0_ref281_k1`: production $\max|\delta\psi|=0.967$, production minus prediction $2.5\times10^{-15}$) and $2.97\times10^{-14}$ (class B), phase aligned.  The probe readbacks equal the production readbacks exactly (difference 0.0, 16 circuits per family): Aer is deterministic here.

Why these two references.  They are the only two whose reference preparation flips a qubit outside the chunk: `x[26]` in `B0_ref281`, `x[27]` in `B1_ref103` (all other references flip only qubits $\le 25$; `structure_2x4_classA_v2.json`).  In class A, fusion merges that X with the other preparation X's into an early unitary (fused op 1 is `unitary[21,23,26]` in `B0_ref281` and `unitary[21,24,27]` in `B1_ref103`), so qubit 26 must enter the chunk at the very start, displacing logical 17; when 17 is needed again it comes back through a second swap with the same outside bit, which closes a 3-cycle.  For the other 13 references no non-diagonal op needs bit 26 or 27 inside the chunk until fused op 165 (`cx[25,26]`), then one swap each, a disjoint pair: the bug is present but invisible.  In class B the same `x[26]` / `x[27]` is fused into a later unitary together with the coarse-step gates (first op needing bit 26 or 27: fused op 50-72 in every class-B reference, e.g. op 64 `unitary[20,25,26]` in `B0_ref281`), so the swaps again come out as one disjoint pair per outside bit.  The `identify_readback_permutation.py` search of report 002 could not find this because it tried only products of at most two *disjoint* transpositions, each containing 26 or 27; the actual readback maps $\sigma^{2}$ are a 3-cycle on bits $\{2,17,26\}$ (`B0_ref281`) and two 3-cycles on $\{2,14,27\}$ and $\{5,17,26\}$ (`B1_ref103`).

### 3.6 Workarounds, verified on the 55 2x3 circuits at $B=18$

`results/workaround_2x3_b18_CPU.json` (CPU, fp64, production bar):

* **W1, corrected index map (keeps blocking and `save_amplitudes`).**  Run 1 with `fusion_verbose=True` (metadata only, no extra simulation); feed `metadata["fusion"]["output_ops"]` to `blocking_model.py` to get the bit map $c=\sigma^{-1}\circ m$ that Aer applies to every requested index (Aer returns $\psi(c(x))$).  If $c$ fixes every requested index, run 1's readback is right; otherwise run again with the indices $c^{-1}(x)$.  The pass ignores index values, so $c$ is unchanged in run 2 (asserted: true for all).  Result: plain readback 5/55 pass; W1 55/55 pass, worst $\max|\delta\psi|=2.71\times10^{-14}$; a second run was needed for 50 circuits.  Cost at 28 qubits: one extra run (about 43 s class A, 19 s class B on the RTX 3070, `results/probe_2x4_gpu.log`) for each affected circuit only, and the check "does $c$ fix the indices" is free.  It relies on the Python port matching the installed Aer; it does for 0.15.1 and 0.17.2 on every circuit tried here.
* **W2, `save_statevector` (or `save_statevector_dict`) under blocking.**  55/55 pass, worst $2.73\times10^{-14}$.  Simple and correct (a restore is inserted before it), but it copies the full $2^n$ state: fine at 20 qubits (16 MiB), and at 28 qubits it exceeded the 8 GiB host cap in report 002.
* **W3, an independent engine** (CUDA-Q `nvidia` fp64, as report 002 already did for the 10 circuits).
* **Not a workaround:** changing `blocking_qubits` (3.3: 17 and 19 are as bad or worse), putting a `save_statevector` or other restoring op before `save_amplitudes` (3.2: still wrong), reordering indices, dropping the measurements.

## 4. What the result means

The bug is a bookkeeping error in Aer's chunk executor, not a numerical one: the state is simulated correctly, but `save_amplitudes` looks it up through the inverse of the true qubit layout.  Readbacks are therefore exact whenever the layout at the save is an involution and $O(1)$ wrong otherwise, and which case occurs is a deterministic function of the fused gate list and `blocking_qubits` only.  A Python port of the pass reproduces every Aer readback examined (300 random circuits, $3\times55$ 2x3 runs in 0.15.1, 55 in 0.17.2, 150 production 2x4 circuits) to rounding, and predicted the 10 failing 28-qubit circuits from the op lists alone.

**Could a project number have been affected?**  No number of record, as far as this study can see.  (i) The samples, and therefore every SKQD energy, certificate and recall in report 002, come from measurement sampling, which is not affected (mechanism, 3.1) and was shown shot-for-shot identical at 2x3 in report 002.  (ii) Every blocked readback in report 002 was checked against the exact state; the bug cannot make a wrong readback pass, because a pass means the returned values equal the exact ones to $10^{-10}$, and the 10 that failed were replaced by CUDA-Q.  The new prediction confirms that the 140 that passed had involutive layouts, i.e. were genuinely right.  (iii) The only other blocked Aer readback in the repository is `gpu_env_v1/scripts/time_2x4.py` (`B0_ref102`, class A v1), which passed its exact-state check ($4.50\times10^{-14}$, $1.24\times10^{-14}$; `gpu_env_v1/reports/001-gpu-env-validation.md`).  (iv) Other `save_amplitudes` users (`scripts/gate_S2_2x4.py`, `scripts/quantinuum_lattice_tests.py`) do not set blocking; Aer turns blocking on by itself only on a GPU whose memory is smaller than the state (`parallel_state_executor.hpp:215-219`), which a 28-qubit fp64 state (4 GiB) does not trigger on a Perlmutter A100.  Any future GPU run with a state larger than GPU memory would be blocked automatically and is exposed.

## 5. Problems and assumptions

* The model is a port of the pass as read from source, not Aer itself; its evidence is the agreement numbers above.  Not ported: Pauli/reset splitting, Kraus/initialize branches and MPI multi-chunk swaps (none occur in these circuits; the port raises if they do).
* The 28-qubit prediction used one fused op list per reference (k = 1), justified by identical gate structure for every $k$ and two direct fused-list comparisons; it was not probed for all 150 circuits (that would be about 80 min of GPU).
* The prediction file was written before the comparison, but the production pass/fail list was known to the author from the brief; the stronger evidence is that the predicted *values* match the production readbacks to $3.4\times10^{-14}$.
* GPU probe: 30 + 2 runs, 1002 s total, shared desktop GPU (other processes held about 3.2 GiB), single run each, no timing error bars.
* `graphify update .` was not run: it would rewrite `graphify-out/`, and this task is add-only.  The bug lives in Aer, not in package code; nothing in `src/` changed.
* Not reported upstream (as instructed).  A fix in Aer would be to use the op's mapped qubit list in `apply_save_amplitudes`, or to update `qubit_map_` by value in `apply_chunk_swap` and record the in-chunk restore swaps; not built or tested here.
* Size: `results/2x4/predicted_readback/` (150 `.npy`, about 89 MB) and `results/2x4/*/probe_readback/` are regenerable by the commands below and probably should not be committed.

## 6. How to run

```
cd /home/digimonk/Projects/su2qc-skqd
taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/repro_minimal.py          # also with envs/coding
PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/validate_model_2x3.py --blocks 17 18 19
PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/coding/bin/python -B aer_readback_bug_v1/scripts/validate_model_2x3.py --blocks 18 --threads 2
PYTHONPATH=$PWD/src ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/circuit_structure.py 4 classA_v2   # 4 classB_v2, 3 classA
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 --quiet env PYTHONPATH=$PWD/src taskset -c 14-17 \
  ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/probe_2x4_gpu.py --extra 2x4_classA_v2:B0_ref281_k3 2x4_classB_v2:B1_ref103_k4
PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/predict_2x4.py
PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/predict_2x4.py --compare
PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/workaround_2x3.py --block 18 --threads 2
```
