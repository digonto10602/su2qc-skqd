from base import *
import itertools, pickle
out={}
for k in D:
    c=case(k)
    (desc,sup),r=lib.choose(c)
    cost,F,nq,terms,ph=r
    S=[frozenset(t) for t,_ in terms]
    w0=lib._tourcost(S)
    wires=sorted(set().union(*S))
    best=(w0,())
    def sub(S,a,b):
        # CX(a->b) applied before walk: new z_b' = z_b ^ z_a. Z_S in old = Z_{S'} in new: if b in S, toggles a.
        return [ (s ^ {a}) if b in s else s for s in S]
    for a,b in itertools.permutations(wires,2):
        S1=sub(S,a,b); c1=2+lib._tourcost(S1)
        if c1<best[0]: best=(c1,((a,b),))
    print(k, 'terms',len(S),'walk',w0,'best1',best, 'lab', {w:c.labels(nq).get(w) for w in wires}, flush=True)
    out[k]=(S,terms)
pickle.dump(out,open('terms.pkl','wb'))
