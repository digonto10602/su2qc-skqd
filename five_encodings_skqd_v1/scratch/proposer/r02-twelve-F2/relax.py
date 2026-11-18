from model import *
def par(x): return bin(x).count("1")&1
def tauof(p): return ((p>>1)&1,(p>>2)&1,(p>>3)&1)
LOCM=(1|16|32|64)
def span(vecs):
    rows=[]
    for x in vecs:
        for r in rows:
            if x^r<x: x^=r
        if x: rows.append(x); rows.sort(reverse=True)
    return rows
def red(x,rows):
    for r in sorted(rows,reverse=True):
        if x^r<x: x^=r
    return x
def block_sep(P, nchain=12):
    """per-block separation: common linear direction space Lin (span of all within-block chain differences);
    returns (dimLin, offsets dict tau->coset rep, ok)"""
    blocks={}
    for k in range(nchain):
        for idx in (k,12+k,24+k):
            blocks.setdefault(tauof(P[idx]),[]).append(P[idx])
    diffs=[]
    for t,pts in blocks.items():
        diffs+= [p^pts[0] for p in pts[1:]]
    rows=span(diffs)
    # check iso points of each block
    reps={}
    for t,pts in blocks.items():
        reps[t]=red(pts[0]&LOCM,rows)  # local coset representative
    for i in range(36,60):
        p=P[i]; t=tauof(p)
        if t in reps and red(p&LOCM,rows)==reps[t]: return len(rows),None
    return len(rows),reps

def block_sep2(P, Es):
    """centers+brights (bright = center^Es) per-block coset with common Lin2; D must be outside Lin2;
    all chain points' coset (Lin2+D) must exclude iso. returns (codim, reps) or None"""
    blocks={}
    for k in range(12):
        c=P[24+k]; b=c^Es
        if b not in (P[k],P[12+k]): return None
        blocks.setdefault(tauof(c),[]).extend([c,b])
    diffs=[]
    for t,pts in blocks.items(): diffs+=[p^pts[0] for p in pts[1:]]
    rows=span(diffs)
    D=P[0]^P[12]
    if red(D,rows)==0: return None
    rows2=span(rows+[D])
    reps={t:red(pts[0]&LOCM,rows2) for t,pts in blocks.items()}
    for i in range(36,60):
        p=P[i]; t=tauof(p)
        if red(p&LOCM,rows2)==reps[t]: return None
    reps1={t:red(pts[0]&LOCM,rows) for t,pts in blocks.items()}
    return 4-len(rows), reps1
