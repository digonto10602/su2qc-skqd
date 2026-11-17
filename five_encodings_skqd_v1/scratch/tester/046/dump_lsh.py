import sys, json, hashlib, pathlib
import fenc
from fenc import terms, ks
from fenc.terms import lsh
print("fenc from", pathlib.Path(fenc.__file__).parents[1], file=sys.stderr)
def ops(qc):
    return [(i.operation.name, [qc.find_bit(q).index for q in i.qubits], [repr(float(p)) if isinstance(p,(int,float)) else repr(p) for p in i.operation.params]) for i in qc.data], repr(float(qc.global_phase)), qc.num_qubits
out = {}
for Lx in (2, 3, 4):
    names = ks.group_names(Lx)
    for variant in ("general", "compressed"):
        for n in names:
            kind, idx = ("diag", 0) if n == "diag" else (("hop", int(n[3:])) if n.startswith("hop") else ("plaq", int(n[4:])))
            tc = terms.build_term("lsh", Lx, kind, idx, 0.37, 4.0, 0.75, variant)
            out[f"{variant}-2x{Lx}-{n}"] = [ops(tc.circuit), list(tc.qubits), tc.n_anc, sorted(map(str, tc.meta))]
        for g2, m in ((4.0, 0.75), (2.0, 0.375)):
            step = terms.build_step("lsh", Lx, 0.2, g2, m, variant)
            out[f"step-{variant}-2x{Lx}-g{g2}"] = [[ops(t.circuit), list(t.qubits), t.n_anc] for t in step]
    for dag in (False, True):
        tc = lsh.transcoder(Lx, dagger=dag)
        out[f"transcoder-2x{Lx}-{dag}"] = [ops(tc.circuit), list(tc.qubits), tc.n_anc]
    # the plan dict gates
    p = lsh._plan(Lx, None, True)
    out[f"plan-gates-2x{Lx}"] = [repr(p["gates"]), repr(p["phase"]), repr(p["spin"]), repr(p["data"])]
s = json.dumps(out, sort_keys=True)
print(len(out), "objects; sha256", hashlib.sha256(s.encode()).hexdigest())
json.dump(out, open(sys.argv[1], "w"))
