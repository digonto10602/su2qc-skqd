import json,sys,random
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/034")
from spot import own_record
import glob
R=[]
for f in sorted(glob.glob("out/skqd/twelve_2x*_g*.json")): R+=json.load(open(f))["records"]
rng=random.Random(7)
sel=[r for r in R if r["Lx"]==3]; sel=rng.sample(sel,6)
sel+=rng.sample([r for r in R if r["Lx"]==4 and r["shots"]<=300],4)
sel+=rng.sample([r for r in R if r["Lx"]==4 and r["shots"]==1000],2)
ok=0
for r in sel:
    o=own_record(r["name"],r["Lx"],r["g2"],r["twoB"],r["shots"],r["seed"])
    eq=o["sha"]==r["indices_sha256"]; ok+=eq
    print(r["Lx"],r["g2"],r["twoB"],r["shots"],r["seed"],"size",o["size"],r["size"],"sha_eq",eq,"dER %.1e"%(o["ER"]-r["ER"]),flush=True)
print("sha equal",ok,"/",len(sel))
