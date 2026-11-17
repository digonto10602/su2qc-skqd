import sys, numpy as np, time
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc.codecs import get_codec
c=get_codec("lsh",4)
# all 37165 codewords rules-accepted (with codewords subset of rules set and |rules set|=37165 => equality)
print("all codewords rules_accept:", bool(c.rules_accept(c._codes).all()), len(c._codes))
for t in (0,2,-2):
    sel=c._codes[c.basis.sector(t)] if t>=0 else c._codes[c.basis.twoB==t]
    print("sector",t,"accepted with target:",int(c.accepts(sel,t).sum()),"of",len(sel),"support_count",c.support_count(t))
# chunking: 3*2^20+17 keys equals concatenated small calls
rng=np.random.default_rng(1); k=np.concatenate([rng.integers(0,1<<36,3*(1<<20)+17),c._codes])
t0=time.time(); a=c.accepts(k); print("big call", time.time()-t0, int(a.sum()))
b=np.concatenate([c.accepts(k[i:i+777777]) for i in range(0,len(k),777777)]); print("chunk-invariant",np.array_equal(a,b))
# sector rejection: wrong target
print("wrong-target accepted:", int(c.accepts(c._codes[c.basis.sector(0)],2).sum()))
