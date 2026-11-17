import json, struct
d=json.load(open("../../../results/models/ks_references.json"))["cells"]
r=json.load(open("run1.json")); f=lambda h: struct.unpack(">d",bytes.fromhex(h))[0]
out={}
for k,c in d.items():
    L=int(c["Lx"]); key=f"{L}|{c['g2']}|{c['twoB']}"
    n=r[key]
    out[k]={"rel_E0":abs(f(n["E0"])-c["E0"])/abs(c["E0"]),"rel_emax":abs(f(n["emax"])-c["emax"])/abs(c["emax"]),"rel_dt":abs(f(n["dt"])-c["dt"])/c["dt"],"abs_dt":abs(f(n["dt"])-c["dt"]), "abs_E0":abs(f(n["E0"])-c["E0"]),"abs_emax":abs(f(n["emax"])-c["emax"])}
    print(k,{a:f"{b:.2e}" for a,b in out[k].items()})
print("max abs dt",max(v["abs_dt"] for v in out.values()),"max rel dt",max(v["rel_dt"] for v in out.values()))
print("max abs E0",max(v["abs_E0"] for v in out.values()),"max abs emax",max(v["abs_emax"] for v in out.values()))
json.dump(out,open("n3_json.json","w"),indent=1)
