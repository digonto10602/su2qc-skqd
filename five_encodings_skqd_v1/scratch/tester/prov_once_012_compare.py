import json, glob, pathlib, sys, subprocess
SP=pathlib.Path(sys.argv[1]); A=pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/results")
B=SP/"wt_26/five_encodings_skqd_v1/results"
# main tree committed results: use git show HEAD of master-at-7ca13a1f to be sure they are the committed ones
def committed(rel):
    return json.loads(subprocess.check_output(["git","-C","/home/digimonk/Projects/su2qc-skqd","show",f"7ca13a1f:five_encodings_skqd_v1/results/{rel}"]))
out={"files":{}}
ts=set(); allok=True
def eq(a,b,path=""):
    # decoder: exact equality of everything except wall_s*
    if isinstance(a,dict):
        assert a.keys()==b.keys(),(path,a.keys()^b.keys())
        return all(eq(a[k],b[k],path+"/"+k) for k in a if not k.startswith("wall_s"))
    return a==b
for f in sorted(glob.glob(str(B/"decoder/*.json"))):
    n=pathlib.Path(f).name; w=json.load(open(f)); c=committed("decoder/"+n)
    p=w["provenance"]; ts.add(p["timestamp_utc"])
    same=eq(w["sectors"],c["sectors"])
    r=dict(git_dirty_study=p["git_dirty_study"],dirty_src=p["git_dirty_package_src"],dirty_data=p["git_dirty_data"],errs=p["provenance_errors"],status=w["status"],counts_identical=same,commit=p["git_commit"],ts=p["timestamp_utc"],old_dirty=c["provenance"]["git_dirty_study"],param_enc=p["parameters"].get("encoding"))
    out["files"]["decoder/"+n]=r
    allok&=(p["git_dirty_study"] is False and not p["provenance_errors"] and same and w["status"]=="DONE")
w=json.load(open(B/"models/ks_references.json")); c=committed("models/ks_references.json")
p=w["provenance"]
md=0
for k in w["cells"]:
    a,b=w["cells"][k],c["cells"][k]
    assert a["dim"]==b["dim"]
    md=max(md,max(abs(x-y) for x,y in zip(a["energies"],b["energies"])),abs(a["emax"]-b["emax"]),abs(a["W"]-b["W"]),abs(a["dt"]-b["dt"]))
out["files"]["models/ks_references.json"]=dict(git_dirty_study=p["git_dirty_study"],dirty_src=p["git_dirty_package_src"],dirty_data=p["git_dirty_data"],errs=p["provenance_errors"],status=w["summary"]["status"],max_abs_diff_vs_committed=md,ts=p["timestamp_utc"],commit=p["git_commit"],old_dirty=c["provenance"]["git_dirty_study"])
out["decoder_n_timestamps"]=len(ts); out["m1_ok"]=(p["git_dirty_study"] is False and not p["provenance_errors"] and md<=1e-12 and w["summary"]["status"]=="PASS")
out["decoder_ok"]=allok and len(ts)==1
print(json.dumps(out,indent=1))
json.dump(out,open(SP/"cmp26.json","w"),indent=1)
