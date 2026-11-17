import sys, itertools
sys.path.insert(0,'scratch/builder3')
from search_site import *
# phases of rccx(c1,c2,t) on input (c1,c2,t) bits: exponent of i
RPH={(1,1,0):1,(1,0,1):2,(1,1,1):3}
def run(gl, codes):
    """return final images and phase exponents (mod 4) per code"""
    out=[]
    for s in codes:
        p=0
        for g in gl:
            name,q=g[0],g[1]
            if name=='x': s^=1<<q[0]
            elif name=='cx': s^=((s>>q[0])&1)<<q[1]
            elif name=='ccx': s^=(((s>>q[0])&(s>>q[1]))&1)<<q[2]
            elif name=='rccx':
                c1,c2,t=q; key=((s>>c1)&1,(s>>c2)&1,(s>>t)&1)
                p+=RPH.get(key,0); s^=(((s>>c1)&(s>>c2))&1)<<t
        out.append((s,p%4))
    return out
def fixable(res, nw, maxcz=0):
    imgs=[r[0] for r in res]; ph=[r[1] for r in res]
    pairs=list(itertools.combinations(range(nw),2))
    for ncz in range(maxcz+1):
        for czs in itertools.combinations(pairs,ncz):
            for beta in itertools.product(range(4),repeat=nw):
                ok=True; base=None
                for s,p in zip(imgs,ph):
                    v=p
                    for w in range(nw): v-=beta[w]*((s>>w)&1)
                    for (u,w) in czs: v-=2*((s>>u)&1)*((s>>w)&1)
                    v%=4
                    if base is None: base=v
                    elif v!=base: ok=False;break
                if ok: return czs,beta
    return None
def variants(gl):
    idx=[i for i,g in enumerate(gl) if g[0]=='ccx']
    for choice in itertools.product(range(3),repeat=len(idx)):
        out=list(gl)
        for i,c in zip(idx,choice):
            c1,c2,t=gl[i][1]
            if c==1: out[i]=('rccx',(c1,c2,t))
            elif c==2: out[i]=('rccx',(c2,c1,t))
        yield choice,out
def cost(gl):
    return sum({'x':0,'cx':1,'ccx':6,'rccx':3}[g[0]] for g in gl)
if __name__=='__main__':
    corner=[('cx',(2,0)),('cx',(2,1)),('ccx',(0,1,2)),('cx',(2,0)),('cx',(0,1))]
    rows=corner_table(); codes=[to_int(r[0]) for r in rows]
    for ch,gl in variants(corner):
        res=run(gl,codes); f=fixable(res,3,maxcz=1)
        print(ch,cost(gl),f)
