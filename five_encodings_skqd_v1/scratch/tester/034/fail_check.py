import sys, json, importlib.util, pathlib
sys.path.insert(0,"src")
spec=importlib.util.spec_from_file_location("m5s","scripts/m5_skqd.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from fenc import skqd_run
calls=[]; orig=m.provenance
m.provenance=lambda *a,**k: (calls.append(1), orig(*a,**k))[1]
real=skqd_run.run_cell
def boom(name,Lx,g2,twoB,shots,seed,m=None,keep=False):
    if twoB==2 and shots==100 and seed==20261118: raise RuntimeError("tester-injected failure")
    return real(name,Lx,g2,twoB,shots,seed,m=m,keep=keep)
skqd_run.run_cell=boom
out=pathlib.Path("scratch/tester/034/fail")
rc=m.main(["--enc","spinnet","--lattice","2","--g2","4","--out",str(out)])
d=json.load(open(out/"skqd"/"spinnet_2x2_g4.json"))
print("exit code",rc,"| status",d["status"],"| records",len(d["records"]),"| failures",len(d["failures"]),"|",d["failures"][0]["twoB"],d["failures"][0]["shots"],d["failures"][0]["seed"],d["failures"][0]["reason"])
print("provenance() calls during a run:",len(calls))
rc2=m.main(["--what","summary","--out",str(out)])
s=json.load(open(out/"skqd"/"summary.json")); print("summary exit",rc2,"status",s["status"],"missing reasons containing 'failures:':",[x["reason"] for x in s["missing"] if x["reason"].startswith("failures")], "no_failed_or_partial_files:",s["checks"]["no_failed_or_partial_files"])
print("provenance() calls total (run + summary):",len(calls))
