import sys, itertools, time
from common import *
from harness import load
m=load('proto5.py')

def tour_cost(seq):
    cur=frozenset(); c=0
    for S in seq: c+=len(S^cur); cur=S
    return c+len(cur)

def held_karp(sets):
    n=len(sets)
    INF=10**9
    d=[[len(a^b) for b in sets] for a in sets]
    d0=[len(a) for a in sets]
    dp={}
    for i in range(n): dp[(1<<i,i)]=d0[i]
    for mask in range(1,1<<n):
        for i in range(n):
            if (mask,i) not in dp: continue
            v=dp[(mask,i)]
            for j in range(n):
                if mask>>j&1: continue
                k=(mask|1<<j,j); nv=v+d[i][j]
                if nv<dp.get(k,INF): dp[k]=nv
    full=(1<<n)-1
    return min(dp[(full,i)]+d0[i] for i in range(n))

def two_opt(sets):
    seq=list(sets)
    # greedy start like phase_poly
    cur=frozenset(); rem=list(sets); seq=[]
    while rem:
        j=min(range(len(rem)),key=lambda i:(len(rem[i]^cur),sorted(rem[i])))
        cur=rem.pop(j); seq.append(cur)
    best=tour_cost(seq); improved=True
    while improved:
        improved=False
        for i in range(len(seq)):
            for j in range(i+1,len(seq)):
                t=seq[:i]+seq[i:j+1][::-1]+seq[j+1:]
                c=tour_cost(t)
                if c<best: best=c; seq=t; improved=True
    return best

for c in TASK.cases('full'):
    ctx=c.context(0.37); sc,pre,fops,terms,imag,nanc=m.plan(ctx)
    sets=[S for S,_ in terms]
    g=m.pp_cx(terms)
    t=time.time()
    hk=held_karp(sets) if len(sets)<=12 else None
    to=two_opt(sets)
    print(c.key,len(sets),'greedy',g,'HK',hk,'2opt',to,f'{time.time()-t:.1f}s')
