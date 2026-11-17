import sys, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import ks, skqd_run
from fenc.codecs import get_codec
for Lx in (2,3,4):
    c = get_codec("twelve", Lx); M = ks.model(Lx)
    cl, mem = skqd_run._classes(Lx)
    sizes=[len(m) for m in mem]
    print(Lx, "dim", M.basis.dim, "nq", c.n_qubits, "classes", len(mem), "max members", max(sizes), "sectors", [len(M.basis.sector(b)) for b in (0,2)], flush=True)
