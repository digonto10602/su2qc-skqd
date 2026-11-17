import sys, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc.terms import twelve
import fenc.terms as T
def run():
    t=time.perf_counter()
    for th in (0.37, -0.91, 1.7):
        for rep in range(3):
            for Lx in (2,3):
                T.build_step("twelve", Lx, th, 4.0)
    return time.perf_counter()-t
a=run(); b=run()
print("first", a, "second", b)
# time of one uncached call
t=time.perf_counter(); twelve._hop_local_gates(1j, 0.37); print("uncached _hop_local_gates call", time.perf_counter()-t)
