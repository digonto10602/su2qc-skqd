"""Tester 053 check 5e: core unitary on the 80 valid codes vs exp(-i theta h) (own dense expm), up to one global phase; ancilla returns to 0; 7 angles x 3 cases."""
import fenc, sys, pathlib
import numpy as np
from scipy.linalg import expm
from qiskit.quantum_info import Operator
from su2plaq.compress.evaluate import load_program
from fenc import counts
from fenc.compress import tasks as T
mod = load_program(pathlib.Path(sys.argv[1])); task = T.get("twelve-hop")
worst = 0; anc_worst = 0
for c in task.cases("full"):
    for th in [0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1]:
        ctx = c.context(th); qc = mod.build(ctx).circuit()
        S = np.asarray(ctx.states); H = np.asarray(ctx.h)
        U = Operator(qc).data            # little-endian, data wires 0..6, ancilla wire 7
        V = U[:, S]                       # outputs for inputs |s>|anc=0>
        out = V[S, :]                     # restrict to valid codes, ancilla 0
        leak = 1 - np.linalg.norm(V, axis=0)**2 ; anc_worst = max(anc_worst, np.abs(1 - np.sum(np.abs(out)**2, axis=0)).max())
        T_ = expm(-1j*th*H)
        k = np.unravel_index(np.argmax(np.abs(T_)), T_.shape); ph = out[k]/T_[k]
        err = np.abs(out - ph*T_).max(); worst = max(worst, err)
    lg = counts.logical(mod.build(c.context(0.37)).circuit())
    print(c.key, "cx", lg["cx"], "depth", lg["depth"], "t_fixed", lg["t_fixed"])
print("worst max-entry deviation of core unitary on 80 codes (7 angles x 3 cases):", worst, "; worst leakage out of (valid codes, ancilla 0):", anc_worst)
