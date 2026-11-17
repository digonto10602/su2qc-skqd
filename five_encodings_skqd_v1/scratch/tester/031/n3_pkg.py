import sys, json, struct
sys.path.insert(0,"../../../src")
import fenc; from fenc import ks
run1=json.load(open("run1.json")); f=lambda h: struct.unpack(">d",bytes.fromhex(h))[0]
out={}
for Lx in (2,3):
    M=ks.model(Lx)
    for g2 in (4.0,2.0):
        for twoB in (0,2):
            pk=M.reference(g2,twoB,m=ks.POINTS[g2]); key=f"{Lx}|{g2}|{twoB}"; n=run1[key]
            out[key]=bool(f(n["E0"])==pk.E0 and f(n["emax"])==pk.emax and f(n["dt"])==pk.dt)
            r=ks.reference(Lx,g2,twoB); out[key]&= (r["energies"]==[float(e) for e in pk.energies])
print(out); print("all exactly equal:",all(out.values()))
json.dump(out,open("n3_pkg.json","w"))
