import sys, json, pathlib; sys.path.insert(0,"src")
import fenc
from fenc import ks
from fenc.codecs import get_codec
from skqd.circuits_ir import CircuitFactory
from skqd.krylov import references
st=json.load(open("../data/enc_compare/dedup_ir_counts.json"))["ir_gate_counts"]
for L in (2,3):
    M=ks.model(L); codec=get_codec("spinnet",L)
    for g2,tw in ((2.0,2),(4.0,0)):
        f=CircuitFactory(M,g2,{4.0:0.75,2.0:0.375}[g2],codec=codec.dedup)
        dt=ks.reference(L,g2,tw)["dt"]
        refs=[int(r) for r in references(M.basis,tw)]
        for ref in refs[-1:]:
            for k in (1,3):
                g=f.coarse_step(ref,k,k*dt) if False else f.coarse_step(ref,1,k*dt)
                cx=sum(1 for n,q,p in g if n=="cx")
                print(L,"g2",g2,"2B",tw,"ref",ref,"theta",round(k*dt,4),"IR cx",cx,"stored set",sorted({v['cx'] for kk,v in st.items() if kk.startswith(f"2x{L}|dedup|circuit|")}))
print("2x4 keys in file:",[k for k in st if k.startswith("2x4|dedup|circuit")][:3])
