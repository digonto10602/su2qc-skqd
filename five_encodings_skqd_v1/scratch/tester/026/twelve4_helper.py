"""twelve 2x4 via the locked helper (own sparse simulator exceeds 8 GB: 6.8e7 keys)."""
import sys, json, time, resource
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from skqd.krylov import references
M = C.skqd_model(4); rows = []
for pi in (0, 1):
    g2, m = C.POINTS[pi]
    for twoB in (0, 2):
        refs = [int(r) for r in references(M.basis, twoB)][:1]
        for var in ("compressed", "general"):
            t0 = time.time(); e = C.step_error("twelve", 4, twoB, refs, (1,), g2, m, variant=var)
            row = dict(enc="twelve", Lx=4, g2=g2, m=m, twoB=twoB, variant=var, k=1, ref=refs[0], err_vs_package_coarse_step=e, seconds=time.time() - t0, peak_rss_GiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20)
            rows.append(row); print(json.dumps(row), flush=True)
json.dump(rows, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026/phys_twelve_4_helper.json", "w"), indent=1)
