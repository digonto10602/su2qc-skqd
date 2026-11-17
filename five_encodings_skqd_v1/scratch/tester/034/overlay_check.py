import sys, json, pathlib
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/planner/fenc_proto3")
import fenc
from fenc import skqd_run
print(skqd_run.__file__)
d=json.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/034/out/skqd/twelve_2x4_g4.json"))
pr=json.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/planner/proto_m5_grid_2x4_g4.json"))["rows"]["2B=0|S=10000|twelve"]
for i,seed in enumerate((20261116,)):
    o=skqd_run.run_cell("twelve",4,4.0,0,10000,seed)
    r=[x for x in d["records"] if x["twoB"]==0 and x["shots"]==10000 and x["seed"]==seed][0]
    print("overlay-now sha==production:", o["indices_sha256"]==r["indices_sha256"], "overlay-now sha==proto json:", o["indices_sha256"][:12]==pr["sha"][i], "size", o["size"], r["size"], pr["size"][i], "err", o["error"], r["error"], pr["err"][i])
