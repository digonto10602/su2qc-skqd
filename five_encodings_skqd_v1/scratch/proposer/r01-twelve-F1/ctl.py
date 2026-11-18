from common import *
from chains import get_chains
import itertools
c=ctxs()[1]
weak,strong=get_chains(c)
S=[int(s) for s in c.states]
def apply_cx(code, a, t): return code ^ (((code>>a)&1)<<t)
def frame_codes(seq):
    out={}
    for s in S:
        v=s
        for (a,t) in seq: v=apply_cx(v,a,t)
        out[s]=v
    return out
cls={}
for (cc,l1,l2,_,_) in weak:
    cls[cc]='C'; cls[l1]=('L',l2); cls[l2]=('L',l1)
A,B=strong[0]; cls[A]=('AB',B); cls[B]=('AB',A)
for m in strong[1]: cls[m]='M'
for s in S: cls.setdefault(s,'I')
# wires 0 wx(x0),1 Px(x1),2 Py(y0),3 wy(y1),4 mp,5 m,6 j
seq=[(0,1),(3,2),(5,0),(0,3),(4,3)]
F=frame_codes(seq)
inv={v:k for k,v in F.items()}
def bits(v): return ''.join(str((v>>w)&1) for w in range(7))
for q,name in [(5,'m'),(4,'mp'),(0,'wx')]:
    need=[];forbid=[]
    for s in S:
        v=F[s]; partner=inv.get(v^(1<<q))
        k=cls[s]
        if isinstance(k,tuple) and partner==k[1]: need.append(v)
        elif k=='M' and partner is not None and cls[partner]=='M': need.append(v)
        elif k=='I' and (partner is None or cls[partner]=='I'): pass
        else: forbid.append(v)
    print(name,'need',len(need),'forbid',len(forbid))
    # find single literal or 2-literal AND conditions over other bits
    others=[w for w in range(7) if w!=q]
    sols=[]
    for r in (1,2,3):
        for ws in itertools.combinations(others,r):
            for pol in itertools.product((0,1),repeat=r):
                f=lambda v: all(((v>>w)&1)==p for w,p in zip(ws,pol))
                if all(f(v) for v in need) and not any(f(v) for v in forbid):
                    sols.append((ws,pol))
        if sols: break
    print('  conditions', sols[:10])
