import importlib.util, numpy as np, scipy.linalg as sl
from qiskit.quantum_info import Operator
import fenc.compress.tasks as T
spec = importlib.util.spec_from_file_location('p', '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F3/004-z8-allrccx-fold.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t = T.get('twelve-hop')
for c in t.cases('full'):
    for th in (0.37, -0.91, 1.7):
        ctx = c.context(th)
        b = m.build(ctx); U = Operator(b.circuit()).data
        S = np.asarray(ctx.states); n = U.shape[0]
        X = U[:, S]  # ancilla 0 columns
        tgt = sl.expm(-1j * th * np.asarray(ctx.h))
        sub = X[S, :]; leak = np.linalg.norm(X) ** 2 - np.linalg.norm(sub) ** 2
        ph = np.vdot(tgt.ravel(), sub.ravel()); ph /= abs(ph)
        print(c.key, th, 'err', np.abs(sub - ph * tgt).max(), 'leak', abs(leak))
