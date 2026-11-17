import json, sys, numpy as np, scipy.sparse.linalg as sla
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from skqd.exact import Model
S="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/"
A=json.load(open(S+"results/models/ks_references.json")); B=json.load(open(S+"scratch/tester/ks_references_rerun.json"))
stored=json.load(open("/home/digimonk/Projects/su2qc-skqd/data/references.json"))["references"]
res={"commit":"44571a3f+uncommitted","cells":{}}
mx_rr=0; mx_st=0
for k,c in A["cells"].items():
    d=B["cells"][k]
    rr=max(max(abs(a-b) for a,b in zip(c["energies"],d["energies"])),abs(c["emax"]-d["emax"]),abs(c["W"]-d["W"]),abs(c["dt"]-d["dt"]))
    mx_rr=max(mx_rr,rr)
    row={"rerun_maxdiff":rr,"dim":c["dim"],"dim_rerun":d["dim"]}
    if k in stored:
        s=stored[k]
        dd=max(abs(a-b) for a,b in zip(c["energies"],s["energies"][:6]))
        row["committed_vs_stored_6lvl"]=dd; mx_st=max(mx_st,dd)
        row["committed_vs_stored_emax"]=abs(c["emax"]-s["emax"]); row["dim_stored"]=s["dim"]
        # recomputed diff field equals what I compute
        row["diff_field_consistent"]=abs(c["vs_stored"]["max_diff_energies"]-dd)<1e-18
    else:
        assert c["vs_stored"] is None
    # independent: fresh Model, eigsh both ends
    Lx=c["Lx"]; M=Model(Lx); H=M.terms.H(c["g2"],c["m"]).tocsr(); idx=M.basis.sector(c["twoB"]); Hs=H[idx][:,idx]
    if Hs.shape[0]<1500:
        w=np.linalg.eigvalsh(Hs.toarray()); lo=w[:6]; hi=w[-1]
    else:
        lo=np.sort(sla.eigsh(Hs,k=6,which="SA",return_eigenvectors=False,tol=1e-13)); hi=sla.eigsh(Hs,k=1,which="LA",return_eigenvectors=False,tol=1e-13)[0]
    row["independent_E_6lvl_maxdiff"]=float(np.max(np.abs(lo-np.array(c["energies"])))); row["independent_emax_diff"]=float(abs(hi-c["emax"]))
    row["m_used"]=c["m"]; row["dt_minus_pi_over_W"]=abs(c["dt"]-np.pi/c["W"])
    res["cells"][k]=row
    print(k,{a:(f"{b:.2e}" if isinstance(b,float) else b) for a,b in row.items()})
res["max_rerun_diff"]=mx_rr; res["max_committed_vs_stored"]=mx_st
res["provenance_committed"]=A["provenance"]; res["summary_committed"]=A["summary"]
json.dump(res,open(S+"scratch/tester/check_refs.json","w"),indent=1)
print("max rerun diff",mx_rr,"max vs stored",mx_st)
print(json.dumps(A["provenance"],indent=1)); print(A["summary"]); print(B["provenance"]["git_commit"],B["provenance"]["package_commit"])
