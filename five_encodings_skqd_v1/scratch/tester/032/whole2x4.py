import sys, json, time, resource
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
g2, twoB = float(sys.argv[1]), int(sys.argv[2])
idx = [int(i) for i in ks.model(4).basis.sector(twoB)]
t = time.time(); o = skqd_run.solve(4, g2, twoB, idx); dt = time.time() - t
o.update(wall_s=dt, maxrss_GiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, g2=g2, twoB=twoB)
print(json.dumps(o))
json.dump(o, open(f"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/032/whole2x4_g{g2}_B{twoB}.json", "w"), indent=1)
