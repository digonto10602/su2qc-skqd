import sys, itertools; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from scan import *
def run(phx,phy,wv,prex):
    ops,p=frame_ops(phx,phy,wv); tw=[q for q in Q if q!=p]
    def taus(s): return tuple(bit(s,w) for w in tw)
    # class per block
    cls={}
    for c,ls in weak:
        Cs=apply(ops,int(S[c])); L=[apply(ops,int(S[l])) for l in ls]
        cls[taus(Cs)]={1<<p:'w',1<<M:'m',1<<MP:'mp'}[L[0]^L[1]]
    def pipe(s):
        s=apply(ops,int(s)); t=taus(s)
        if t in prex:
            for wire in prex[t]: s^=1<<wire
        s^=bit(s,M)<<MP
        if cls.get(t)=='m': s^=bit(s,MP)<<M
        if bit(s,QJ):  # swap w,m
            a,b=bit(s,p),bit(s,M)
            if a!=b: s^=(1<<p)|(1<<M)
        if cls.get(t)=='w':
            a,b=bit(s,MP),bit(s,M)
            if a!=b: s^=(1<<MP)|(1<<M)
        return s,t
    off={}
    for c,ls in weak:
        Cs,t=pipe(S[c]); L=[pipe(S[l])[0] for l in ls]
        if bit(Cs,MP) or bit(Cs,QJ): return None
        dw=[bit(x,p)^bit(Cs,p) for x in L]; dm=[bit(x,M)^bit(Cs,M) for x in L]
        if dw[0]!=dw[1] or dm[0]!=dm[1] or bit(L[0],MP)==bit(L[1],MP): return None
        o=(dw[0],dm[0])
        if t in off and off[t]!=o: return None
        off[t]=o
    return off,cls
res=[]
choices=[(),(X0,),(M,),(MP,),(X0,M),(X0,MP),(M,MP),(X0,M,MP)]
for phx in (X0,X1):
  for phy in (Y0,Y1):
    for wv in odd:
        ops,p=frame_ops(phx,phy,wv)
        try: base=run(phx,phy,wv,{})
        except Exception as e: continue
        if base is None: continue
        off,cls=base; blocks=sorted(off)
        # per block try pre-X choices (replace X0 by pivot p)
        per={}
        for b in blocks:
            per[b]=[]
            for ch in choices:
                ch2=tuple(p if w==X0 else w for w in ch)
                r=run(phx,phy,wv,{b:ch2})
                if r is None: continue
                per[b].append((ch2,r[0][b]))
        # find assignment minimizing: offsets zero count etc
        for combo in itertools.product(*[per[b] for b in blocks]):
            offs={b:combo[i][1] for i,b in enumerate(blocks)}
            nw=sum(o[0] for o in offs.values()); nm=sum(o[1] for o in offs.values())
            fw=affine_ok({b:o[0] for b,o in offs.items()}); fm=affine_ok({b:o[1] for b,o in offs.items()})
            pre={b:combo[i][0] for i,b in enumerate(blocks)}
            # cost of pre-X flags: per wire, the set of blocks with that wire flipped must be affine (cheap) 
            prefl={w:affine_ok({b:int(w in pre[b]) for b in blocks}) for w in (p,M,MP)}
            npre=sum(1 for w in prefl if prefl[w] is None)
            score=(0 if nw==0 else (1 if fw else 2))+(0 if nm==0 else (1 if fm else 2))+npre*1.5
            res.append((score,phx,phy,wv,pre,offs))
res.sort(key=lambda r:r[0])
for r in res[:15]: print(r)
