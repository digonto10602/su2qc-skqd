import sys, json
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc import skqd_run as R
from fenc.params import SEEDS
pro=json.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/planner/proto_m5_grid_2x3_g4.json'))
print(pro['rows'].keys() if isinstance(pro['rows'],dict) else pro['rows'][0])
out=[]
for name in ("twelve","spinnet","lsh"):
    for seed in SEEDS:
        lo=R.run_cell(name,3,4.0,0,100,seed); hi=R.run_cell(name,3,4.0,0,10000,seed)
        r=dict(name=name,seed=seed,err100=lo["error"],err1e4=hi["error"],ratio=lo["error"]/hi["error"],recall1e4=hi["recall"],size100=lo["size"],size1e4=hi["size"],route=(lo["route"],hi["route"]))
        print(r, flush=True); out.append(r)
json.dump(out,open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/r4_margins.json','w'),indent=1)
