import os, sys, json
os.environ.update({"H_CIRCUITS":"hc_v1","H_QUEUE_SANDBOX":"/tmp/claude-1000/s/777463290331/scratchpad/sbcopy1","H_QUEUE_TIMING":"/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1/results/hc/frozen/timing.json"})
sys.path[:0]=["/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1/src","/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1/scripts"]
import h_queue as Q
plan=Q.load(Q.PLAN); state=Q.load(Q.STATE)
old=json.load(open("/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1/results/h/noisy_hc_v1/h5_summary.json"))
S=Q.write_summary(plan,state)
print("sandbox summary path", Q.SUMMARY)
print("core_hours_used new", S["core_hours_used"], "old(live summary)", old["core_hours_used"])
print("this_tree", S["core_hours_used_this_tree"], "n6_inherited", S["n6_inherited_core_hours"])
print({k:(round(v["used_core_h"],3), v["cap_core_h"]) for k,v in S["groups"].items() if v["cap_core_h"]!=6.0 or v["used_core_h"]>2})
print("caps", S["caps"])
print("status", S["status"], S["cells_ok"], S["cells_total"])
print("old keys preserved:", all(k in S for k in old if k!="provenance"), "same status/cells:", (old["status"],old["cells_ok"])==(S["status"],S["cells_ok"]))
