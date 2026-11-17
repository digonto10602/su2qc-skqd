import sys, runpy, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import sim
_o = sim.apply
def ap(tc, K, C, A, n):
    k, c, a, s = _o(tc, K, C, A, n)
    return k, c, a, np.zeros(n)          # slack removed: pure distance of the surviving amplitudes
sim.apply = ap
sys.argv = ["ns.py", "3"]
runpy.run_path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/twelve_015_noslack_impl.py", run_name="__main__")
