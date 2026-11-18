"""call-order / cache independence: build all cases x angles in two fresh processes (forward vs reversed order, different first angle); compare gates."""
import fenc, sys, pathlib, json
from su2plaq.compress.evaluate import load_program
from fenc.compress import tasks as T
p = pathlib.Path(sys.argv[1]); rev = sys.argv[2] == "rev"
mod = load_program(p); task = T.get("spinnet-hop")
cases = task.cases("full"); ths = [0.37, -0.91, 1.7, 0.123, -2.9]
if rev: cases = cases[::-1]; ths = ths[::-1]
out = {}
for c in cases:
    for th in ths:
        qc = mod.build(c.context(th)).circuit()
        out[f"{c.key}|{th}"] = [(i.operation.name, [qc.find_bit(q).index for q in i.qubits], [round(float(x), 12) for x in i.operation.params]) for i in qc.data] + [round(float(qc.global_phase), 12), qc.num_qubits]
json.dump(out, open(sys.argv[3], "w"))
