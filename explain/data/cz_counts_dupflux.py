"""CZ counts of the dupflux plan circuits (k <= 4), class A/B at 2x3 and class A_v2/B_v2 at 2x4, all-to-all
connectivity: qiskit transpile, optimization_level 3, basis cz rz sx x, seed_transpiler 7, final measurements removed.
Run from the repo root: python explain/data/cz_counts_dupflux.py explain/data/cz_counts_dupflux.json
"""
import os, sys, json, statistics as st
ROOT="/home/digimonk/Projects/su2qc-skqd"
sys.path.insert(0, os.path.join(ROOT,"noisy_encodings_skqd_v1","src"))
import a_common  # noqa sets paths
import families as F
from qiskit import transpile
out={}
for fam in ["compressed_circuit_llm_2x3_classA","compressed_circuit_llm_2x3_classB",
            "compressed_circuit_llm_2x4_classA_v2","compressed_circuit_llm_2x4_classB_v2"]:
    cz=[];d2=[];lg=[]
    for cid,qc,md in F.get_family(fam):
        if int(md["k"])>4: continue
        u=qc.remove_final_measurements(inplace=False)
        lg.append(sum(1 for i in u.data if i.operation.num_qubits==2))
        t=transpile(u,basis_gates=["cz","rz","sx","x"],optimization_level=3,seed_transpiler=7)
        n=t.count_ops().get("cz",0); cz.append(n)
        d2.append(t.depth(lambda i:i.operation.num_qubits==2))
    out[fam]=dict(n=len(cz),logical_2q=[min(lg),max(lg)],cz_min=min(cz),cz_max=max(cz),cz_mean=st.mean(cz),cz_total=sum(cz),depth_cz=[min(d2),max(d2)])
    print(fam,out[fam],flush=True)
json.dump(out,open(sys.argv[1],"w"),indent=1)
