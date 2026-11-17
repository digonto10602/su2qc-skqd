import sys, time, resource, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import skqd_run
name, Lx, g2, twoB, shots, seed = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
t = time.time(); out = skqd_run.run_cell(name, Lx, g2, twoB, shots, seed); dt = time.time() - t
print(f"run_cell {name} 2x{Lx} g2={g2} 2B={twoB} shots={shots} seed={seed}: {dt:.1f} s, peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1048576:.2f} GiB, "
      f"|B|={out['size']} route={out['route']} strings={out['strings']} error={out['error']:.3e} rH={out['rH']:.3e} recall={out['recall']:.4f}")
