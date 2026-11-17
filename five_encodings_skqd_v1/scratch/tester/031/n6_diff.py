import json
a=json.load(open("results/verify/twelve_r05_F2_005_2x2.json"))
b=json.load(open("scratch/tester/031/out/verify/twelve_r05_F2_005_2x2.json"))
def strip(d):
    if isinstance(d,dict): return {k:strip(v) for k,v in d.items() if k!="provenance" and "wall" not in k and not k.endswith("_s")}
    if isinstance(d,list): return [strip(x) for x in d]
    return d
def diff(x,y,p=""):
    out=[]
    if type(x)!=type(y): return [(p,x,y)]
    if isinstance(x,dict):
        for k in set(x)|set(y):
            if k not in x or k not in y: out.append((p+"/"+k,"missing"))
            else: out+=diff(x[k],y[k],p+"/"+k)
    elif isinstance(x,list):
        if len(x)!=len(y): return [(p,"len")]
        for i,(u,v) in enumerate(zip(x,y)): out+=diff(u,v,p+f"[{i}]")
    elif x!=y: out.append((p,x,y,abs(x-y) if isinstance(x,float) else None))
    return out
d=diff(strip(a),strip(b))
print("n diffs",len(d)); print(d[:10])
print(list(a.keys())); print(a.get("summary"))
print([r["none"]["refused"] for r in b["rows"]], [r["none"]["message"][:80] for r in b["rows"]][:1])
