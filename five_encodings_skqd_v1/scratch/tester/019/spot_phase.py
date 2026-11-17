import sys; sys.path.insert(0,"src")
import numpy as np
import fenc
from fenc import ks, terms, verify
from fenc.terms import TermCircuit
from fenc.codecs import get_codec
from skqd.krylov import references
from qiskit import QuantumCircuit
Lx,g2,m=2,4.0,0.75
M=ks.model(Lx); codec=get_codec("spinnet",Lx)
dt=ks.reference(Lx,g2,0)["dt"]; refs=[int(r) for r in references(M.basis,0)]
step=terms.build_step("spinnet",Lx,dt,g2)
e0,_=verify.step_error(codec,step,Lx,refs,dt,g2,m)
print("correct step, all refs:",e0)
# per-reference phase: P(alpha) on one codec qubit q; reference c gets e^{i alpha bit_q(key_c)}
keys=[int(codec.encode(r)[0][0]) for r in refs]
print("ref keys (bin):",[format(k,"013b") for k in keys])
for q in range(codec.n_qubits):
    bits=[(k>>q)&1 for k in keys]
    if 0<sum(bits)<len(bits): break
print("qubit",q,"bits per ref",bits)
alpha=0.3
qc=QuantumCircuit(1); qc.p(alpha,0)
ph=TermCircuit(qc,[q],0,{"kind":"phase_test","index":None})
e1,per=verify.step_error(codec,step+[ph],Lx,refs,dt,g2,m)
print("per-reference phase alpha=0.3 on bit-q (bits differ between refs): error =",e1,"per ref",np.round(per,4))
print("expected scale: |e^{i alpha}-1| =",abs(np.exp(1j*alpha)-1),"; error must be of this order, NOT ~1e-13")
# common phase on every reference (qubit that is set in all refs or a global-phase gate)
qc2=QuantumCircuit(1); qc2.global_phase=0.7
ph2=TermCircuit(qc2,[0],0,{"kind":"gp","index":None})
e2,_=verify.step_error(codec,step+[ph2],Lx,refs,dt,g2,m)
print("common global phase 0.7 on all refs: error =",e2,"(must be ~1e-13: one global phase is allowed)")
# direct combine test
rng=np.random.default_rng(19)
K=np.repeat(np.arange(3),4); 
out=(np.tile(np.arange(4),3).astype(np.int64),K.astype(np.int64),np.concatenate([np.exp(1j*p)*np.ones(4)/2 for p in (0.0,0.5,1.0)]))
ref=(np.tile(np.arange(4),3).astype(np.int64),K.astype(np.int64),np.ones(12,dtype=complex)/2)
d,per=verify.combine([verify.column_summaries(out,ref,3)],np.zeros(3))
print("direct combine, phases (0,0.5,1.0): max dist",d,"per",np.round(per,4),"-> global phase phi=0.5: |e^{i0.5}-1| =",abs(np.exp(.5j)-1))
