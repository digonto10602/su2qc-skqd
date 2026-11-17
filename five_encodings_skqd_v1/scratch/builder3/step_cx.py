import sys, json
sys.path.insert(0,'src')
import fenc
from fenc import counts
from fenc.terms import build_step
out={}
for Lx in (2,3,4):
    for name in ("twelve","spinnet","lsh"):
        st=build_step(name,Lx,0.3,4.0)
        c=[counts.logical(t.circuit)["cx"] for t in st]
        out[f"{name}_2x{Lx}"]=dict(cx=sum(c),n_circuits=len(st),max_wires=max(t.circuit.num_qubits for t in st),T_each=c[0] if name=="lsh" else None)
        print(name,Lx,out[f"{name}_2x{Lx}"],flush=True)
json.dump(out,open("scratch/builder3/step_cx.json","w"),indent=1)
