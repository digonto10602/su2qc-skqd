import json, numpy as np, glob, os, sys
P="planner/"; S="tester/034/out/skqd/"
recs={}
for f in glob.glob(S+"*_2x*_g*.json"):
    if f.endswith("summary.json"): continue
    for r in json.load(open(f))["records"]:
        recs[(r["name"],r["Lx"],r["g2"],r["twoB"],r["shots"],r["seed"])]=r
out={}
tot=0; shaeq=0; sizeeq=0; maxdE=0; worst=None; per={}
for f in sorted(glob.glob(P+"proto_m5_grid_2x*_g*.json")):
    d=json.load(open(f)); Lx=d["Lx"]; g2=d["g2"]
    for key,row in d["rows"].items():
        a,b,c=key.split("|"); twoB=int(a[3:]); shots=int(b[2:]); name=c
        for i,seed in enumerate(d["seeds"]):
            r=recs[(name,Lx,g2,twoB,shots,seed)]
            tot+=1
            e1=r["sha" if False else "indices_sha256"][:12]==row["sha"][i]
            e2=r["size"]==row["size"][i]
            dE=abs(r["error"]-row["err"][i])
            k=(name,Lx,g2)
            p=per.setdefault(k,[0,0,0,0.0,0.0]); p[0]+=1; p[1]+=e1; p[2]+=e2; p[3]=max(p[3],dE); p[4]=max(p[4],abs(r["recall"]-row["recall"][i]))
            shaeq+=e1; sizeeq+=e2
            if dE>maxdE: maxdE=dE; worst=(name,Lx,g2,twoB,shots,seed,r["error"],row["err"][i])
print("prototype records compared",tot,"sha12 equal",shaeq,"size equal",sizeeq,"max |d error|",maxdE,worst)
for k,v in sorted(per.items()): print(k,"n=%d sha_eq=%d size_eq=%d max|dErr|=%.2e max|dRecall|=%.2e"%tuple(v))
