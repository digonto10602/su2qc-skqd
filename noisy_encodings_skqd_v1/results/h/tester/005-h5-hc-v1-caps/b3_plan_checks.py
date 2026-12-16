import os, sys, json
STUDY="/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path[:0]=[STUDY+"/src", STUDY+"/scripts"]
out={}
for k in ("H_CIRCUITS","H_QUEUE_SANDBOX","H_QUEUE_TIMING","H_QUEUE_N6","H_HCV1_WMAX"): os.environ.pop(k,None)
import h_queue as Q
Q._configure()
assert Q.CIRCUITS=="h3"
made=json.loads(json.dumps(Q.make_plan())); stored=Q.load(Q.PLAN)
mu, su = made.pop("utc"), stored.pop("utc")
out["h3_plan_equal_apart_utc"]= made==stored
out["h3_groups"]=len(stored["groups"]); out["h3_cells"]=len(stored["cells"])
# keys diff if any
if made!=stored: out["diff_keys"]=[k for k in set(made)|set(stored) if made.get(k)!=stored.get(k)]
# hc_v1
os.environ["H_CIRCUITS"]="hc_v1"; os.environ["H_QUEUE_TIMING"]=STUDY+"/results/hc/frozen/timing.json"; os.environ["H_QUEUE_N6"]="inherit"
Q._configure()
assert Q.CIRCUITS=="hc_v1", Q.CIRCUITS
plan=Q.load(Q.PLAN)
out["hc_plan_path"]=Q.PLAN
out["hc_plan_circuits"]=(plan.get("circuits"),plan.get("n6_mode"))
Q._plan_guard(plan)
out["hc_plan_guard"]="passed"
out["hc_groups"]=len(plan["groups"]); out["hc_cells"]=len(plan["cells"]);
out["caps_path"]=Q.CAPS; out["caps_exists"]=os.path.exists(Q.CAPS)
out["load_caps_none"]=Q.load_caps(plan) is None
out["cap_of_all_6"]=all(Q.cap_of(g["key"])==6.0 for g in plan["groups"])
out["last_group_key"]=[g["key"] for g in plan["groups"] if g["last"]]
out["has_ruling_group"]="dupflux__4__HPD__3" in [g["key"] for g in plan["groups"]]
print(json.dumps(out,indent=1))
