import json,glob,sys,pathlib
D=pathlib.Path("scratch/builder3/m3_counts_out")
from collections import Counter
res=[]
bad=[]
for enc in ("twelve","spinnet","lsh"):
  for L in (2,3,4):
    c=json.load(open(D/f"counts/general_{enc}_2x{L}.json")); v=json.load(open(D/f"verify/general_{enc}_2x{L}.json"))
    nl={2:4,3:7,4:10}[L]; npl={2:1,3:2,4:3}[L]
    nterms=1+nl+npl
    hopfac=2 if enc=="twelve" else 1
    exp_rows=1+nl*hopfac+npl
    ok=len(c["terms"])==exp_rows
    keys={"term","kind","index","hop_construction","default","construction","logical","data_qubits","ancillas","wires","T_1e-6","cz_all_to_all"}
    ok&=all(keys<=set(r) for r in c["terms"])
    ok&=all(set(r["logical"])=={"cx","n_rot","t_fixed","depth","qubits"} for r in c["terms"])
    ok&=all(set(r["cz_all_to_all"]["per_seed"])=={"7","8","9"} for r in c["terms"])
    ok&=all(r["construction"] for r in c["terms"])
    ok&=all(r["T_1e-6"]>=r["logical"]["t_fixed"] for r in c["terms"])
    names=Counter((r["kind"],r["construction"],r["hop_construction"]) for r in c["terms"])
    stl=[s["label"] for s in c["steps"]]
    ok&=stl==(["step","step_hop_block"] if enc=="twelve" else ["step"])
    for s in c["steps"]:
        ok&=s["n_circuits"]==nterms and s["logical_additive"] and set(s["cz"])>={"min","median","max"} and s["cz_mode"] in("whole_step","sum_of_terms")
        ok&=set(s["cz"]["per_seed"])=={"7","8","9"}
    # verify
    nv_t = len(v["terms"]); 
    exp_v = 2*exp_rows  # two points
    ok&=nv_t==exp_v
    kmax=4 if L<=3 else 1
    exp_steps=2*2*kmax
    ok&=len(v["steps"])==exp_steps
    ok&=all(r["error"]<=1e-10 for r in v["terms"]+v["steps"])
    ok&=v["summary"]["status"]=="PASS" and c["summary"]["status"]=="PASS" and not v["provenance"]["parameters"]["dry_run"] and not c["provenance"]["parameters"]["dry_run"]
    # step refs count
    refs=Counter((s["twoB"],len(s["references"])) for s in v["steps"])
    print(enc,L,"rows",len(c["terms"]),"/",exp_rows,"vrows",nv_t,"/",exp_v,"vsteps",len(v["steps"]),"/",exp_steps,"refs",dict(refs),"ok",ok)
    print("   constructions",dict(names))
    print("   steps",[(s["label"],s["logical_whole_step"]["cx"],s["T_1e-6"],s["cz"]["median"],s["cz_mode"],s["cz_attempt"]["seeds"].get("7"),s["ancillas"],s["wires"]) for s in c["steps"]])
    cols=[(r["g2"],r["term"],r["n_columns"]) for r in v["terms"] if r["term"] in("diag","hop0","plaq0") ]
    print("   cols",cols[:6], "max term err",max(r["error"] for r in v["terms"]),"max step err",max(r["error"] for r in v["steps"]))
    if not ok: bad.append((enc,L))
print("BAD",bad)
