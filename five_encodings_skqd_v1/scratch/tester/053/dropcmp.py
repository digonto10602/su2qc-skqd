import fenc, pathlib, numpy as np
from qiskit.quantum_info import Operator
from su2plaq.compress.evaluate import load_program
from fenc.compress import tasks as T
a = load_program(pathlib.Path("compress/programs/twelve-hop/F1/005-merged-ch-tdepth.py")); b = load_program(pathlib.Path("scratch/tester/053/neg/nodrop_F1.py"))
task = T.get("twelve-hop")
for c in task.cases("full"):
    ctx = c.context(0.37)
    qa = a.build(ctx).circuit(); qb = b.build(ctx).circuit()
    ga = [(i.operation.name, tuple(qa.find_bit(q).index for q in i.qubits)) for i in qa.data]
    gb = [(i.operation.name, tuple(qb.find_bit(q).index for q in i.qubits)) for i in qb.data]
    Ua = Operator(qa).data; Ub = Operator(qb).data
    k = np.unravel_index(np.argmax(np.abs(Ua)), Ua.shape); ph = Ub[k]/Ua[k]
    print(c.key, "n gates", len(ga), len(gb), "identical gate lists", ga == gb, "full 256x256 unitary max dev (up to phase)", np.abs(Ub-ph*Ua).max())
