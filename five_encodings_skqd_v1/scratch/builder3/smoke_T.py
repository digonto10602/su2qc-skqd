import sys, numpy as np
sys.path.insert(0,'src')
import fenc
from fenc import sim, counts
from fenc.codecs import get_codec
from fenc.terms import lsh
for Lx in (2,3):
    cl=get_codec("lsh",Lx); cs=get_codec("spinnet",Lx)
    T=lsh.transcoder(Lx)
    sw=T.meta["spin_wire"]
    keys=np.array([int(cl.encode(k)[0][0]) for k in range(cl.basis.dim)],dtype=np.int64)
    exp=[]
    for k in range(cl.basis.dim):
        sk=int(cs.encode(k)[0][0]); o=0
        for q in range(cs.n_qubits):
            if (sk>>q)&1: o|=1<<sw[q]
        exp.append(o)
    cols=np.arange(len(keys))
    K,C,A,sl=sim.apply(T,keys,cols,np.ones(len(keys),complex),len(keys))
    assert (C==cols).all()
    print(Lx,"dim",len(keys),"keys ok",(K==np.array(exp)).all(),"amp err",np.abs(A-1).max(),"slack",sl.max(), "cx",counts.logical(T.circuit)["cx"])
