import sys, time, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, fenc.ks as ks
from fenc.terms import spinnet_wrap as W
from fenc import counts
for Lx in (2, 3, 4):
    for P in range(Lx - 1):
        t = time.time(); w = W.solve(Lx, P)
        tc = W.build_wrapped(Lx, P, 0.2, 4.0)
        print(Lx, P, "interior", w["interior"], "choice", w["choice"], "const", w["const"], "links", w["links"], "CX", counts.logical(tc.circuit)["cx"], "wires", tc.circuit.num_qubits, f"{time.time()-t:.1f}s", flush=True)
