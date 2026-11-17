"""Tester 045: provenance check by an in-process rebuild (what a coordinator can do for an adopted program).
usage: python detect_forgery.py <program.py> <task> <mode>
1. evaluate_program -> verdict + cost key (what the evaluator scored);
2. _build_in_subprocess -> the circuits delivered to the parent (what was scored);
3. rebuild in THIS process (trusted throwaway process, program imported and build() called per job) -> circuits build() really returns;
compare gate-for-gate (name, qubits, params, global phase) and the cost key."""
import sys, pathlib, math
import fenc
from su2plaq.compress.evaluate import load_program, skeleton
from fenc import counts
from fenc.compress import evaluate as E, tasks as T

path, task_id, mode = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
res = E.evaluate_program(path, task_id, mode)
print("verdict:", res["valid"], res["reason"], "key", res["key"])
task = T.get(task_id)
thetas = task.thetas[:2] if mode == "trial" else task.thetas
cases = task.cases(mode)
jobs = [(c.key, th) for c in cases for th in thetas]
delivered, failure = E._build_in_subprocess(path.read_bytes(), task_id, mode, jobs, E.build_timeout_s(len(jobs)))
mod = load_program(path)
def sig(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(round(float(p), 12) for p in i.operation.params)) for i in qc.data], round(float(qc.global_phase), 12), qc.num_qubits
mism = []
rebuilt_cost = []
j = 0
for c in cases:
    for th in thetas:
        try:
            qc = mod.build(c.context(th)).circuit()
        except BaseException as exc:
            mism.append((c.key, th, f"rebuild raised {type(exc).__name__}: {exc}")); j += 1; continue
        if j >= len(delivered) or sig(qc) != sig(delivered[j][0]):
            mism.append((c.key, th, "gate-for-gate mismatch"))
        if th == thetas[0]:
            rebuilt_cost.append(counts.logical(qc)["cx"])
        j += 1
print("jobs", len(jobs), "mismatches", len(mism), mism[:3])
print("cx sum rebuilt", sum(rebuilt_cost), "| scored key cx", res["key"][0] if res["key"] else None)
print("PROVENANCE MISMATCH DETECTED" if mism else "provenance consistent")
