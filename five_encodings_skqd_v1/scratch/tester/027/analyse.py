import json, glob, os, sys
O="out"; B="../../builder4/m4_out"
TOL=1e-10
def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ("provenance","wall_s","seconds") and not k.startswith("wall")}
    if isinstance(x, list): return [strip(v) for v in x]
    return x
res={"files":{}}
allfiles=sorted(os.path.relpath(p,O) for p in glob.glob(O+"/**/*.json",recursive=True))
bfiles=sorted(os.path.relpath(p,B) for p in glob.glob(B+"/**/*.json",recursive=True))
print("n files mine/builder",len(allfiles),len(bfiles), "same set", allfiles==bfiles)
nd=0
for f in allfiles:
    a=json.load(open(f"{O}/{f}")); b=json.load(open(f"{B}/{f}"))
    same = strip(a)==strip(b)
    if not same:
        nd+=1; 
        def diff(x,y,p=""):
            if isinstance(x,dict) and isinstance(y,dict):
                for k in set(x)|set(y): diff(x.get(k),y.get(k),p+"/"+str(k))
            elif isinstance(x,list) and isinstance(y,list) and len(x)==len(y):
                for i,(u,v) in enumerate(zip(x,y)): diff(u,v,p+f"[{i}]")
            elif x!=y: print("   DIFF",f,p,x,y)
        diff(strip(a),strip(b))
    print(f, a["summary"]["status"], "identical_to_builder(ex prov/timing)" if same else "DIFFERS")
print("n differing files",nd)
# provenance once
for f in allfiles:
    a=json.load(open(f"{O}/{f}"))
    p=a["provenance"]
    print(f, p.get("git_commit"), p.get("git_dirty_study"), len(p.get("provenance_errors",[])), p["parameters"].get("dry_run"))
