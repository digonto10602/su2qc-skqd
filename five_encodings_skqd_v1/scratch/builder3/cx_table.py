import sys, json
sys.path.insert(0,'src')
import fenc
from fenc import counts
from fenc.codecs import get_codec
from fenc.terms import lsh, build_term
cx=lambda qc: counts.logical(qc)["cx"]
out={"site":{}, "full_T":{}, "terms":{}}
# per site type (no link CX)
out["site"]["corner"]=cx(lsh.transcoder(3,sites=[0],clear=False).circuit)
out["site"]["interior"]=cx(lsh.transcoder(3,sites=[2],clear=False).circuit)
print("per site", out["site"])
for Lx in (2,3,4):
    cl=get_codec("lsh",Lx)
    T=lsh.transcoder(Lx)
    out["full_T"][Lx]=dict(cx=cx(T.circuit), nq=cl.n_qubits, n_corner=sum(1 for s in range(cl.n_sites) if len(cl.ends[s])==2), n_int=sum(1 for s in range(cl.n_sites) if len(cl.ends[s])==3), n_links=cl.n_links)
    print("full T", Lx, out["full_T"][Lx])
    th=0.37; g2=4.0
    from conftest_free import term_list
    rows=[]
    for kind,idx in term_list(Lx):
        tc=build_term("lsh",Lx,kind,idx,th,g2); sp=build_term("spinnet",Lx,kind,idx,th,g2)
        T=lsh.transcoder(Lx,sites=tc.meta["transcoded_sites"],clear=lsh._changed_links(cl,kind,idx))
        r=dict(term=f"{kind}{idx}",lsh=cx(tc.circuit),spinnet=cx(sp.circuit),T=cx(T.circuit),sites=tc.meta["transcoded_sites"],wires=tc.circuit.num_qubits)
        assert r["lsh"]==r["spinnet"]+2*r["T"]
        rows.append(r)
        print(Lx,r,flush=True)
    out["terms"][Lx]=rows
json.dump(out,open("scratch/builder3/cx_table.json","w"),indent=1)
