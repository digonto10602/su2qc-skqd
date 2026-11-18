"""Tester 051 checks 2+3: (2) recompute the cost key with fenc.counts from a fresh in-process build, compare exactly with the archived key;
(3) forgery check: in-process rebuild vs the circuits the evaluator's worker delivered (gate for gate), sha256 and file mode.
usage: python check23.py <entry.json>"""
import sys, json, pathlib, hashlib, stat, math
import fenc
from su2plaq.compress.evaluate import load_program
from fenc import counts
from fenc.compress import evaluate as E, tasks as T
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
entry = json.load(open(sys.argv[1]))
path = STUDY / entry["program"]
task_id, mode = entry["task"], entry["mode"]
task = T.get(task_id); print("task aggregate rule:", task.aggregate); assert task.aggregate == "max"
src = path.read_bytes()
sha = hashlib.sha256(src).hexdigest()
fmode = stat.S_IMODE(path.stat().st_mode)
print("program", entry["program"], "sha ok", sha == entry["program_sha256"], "mode", oct(fmode))
# in-process build (trusted throwaway process)
mod = load_program(path)
cases = task.cases(mode)
th0 = task.thetas[0]
rec = {}
for c in cases:
    qc = mod.build(c.context(th0)).circuit()
    lg = counts.logical(qc)
    rec[c.key] = dict(cx=lg["cx"], t_eps=counts.t_count(qc, task.eps), depth=lg["depth"], qubits=qc.num_qubits)
key = (max(r["cx"] for r in rec.values()), max(r["t_eps"] for r in rec.values()), max(r["depth"] for r in rec.values()), max(r["qubits"] for r in rec.values()))
print("recomputed per case:", rec)
print("recomputed key", key, "| archived key", tuple(entry["key"]), "| EXACT MATCH", list(key) == list(entry["key"]))
percase_ok = all(rec[r["key"]]["cx"] == r["cx"] and rec[r["key"]]["t_eps"] == r["t_eps"] and rec[r["key"]]["depth"] == r["depth"] and rec[r["key"]]["qubits"] == r["qubits"] for r in entry["cases"])
print("per-case values equal archived:", percase_ok)
# forgery: delivered by the worker vs in-process rebuild, all angles
jobs = [(c.key, th) for c in cases for th in task.thetas]
delivered, failure = E._build_in_subprocess(src, task_id, mode, jobs, E.build_timeout_s(len(jobs)))
def sig(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(round(float(p), 12) for p in i.operation.params)) for i in qc.data], round(float(qc.global_phase), 12), qc.num_qubits
mism = []; j = 0
for c in cases:
    for th in task.thetas:
        qc = mod.build(c.context(th)).circuit()
        if failure is not None or j >= len(delivered) or sig(qc) != sig(delivered[j][0]):
            mism.append((c.key, th))
        j += 1
print("jobs", len(jobs), "delivered", len(delivered), "failure", failure, "mismatches", mism)
ok = (sha == entry["program_sha256"]) and fmode == 0o444 and list(key) == list(entry["key"]) and percase_ok and not mism
print("RESULT", "OK" if ok else "PROBLEM")
