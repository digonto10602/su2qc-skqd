import sys,time
from common import *
from harness import load
m=load('proto5.py')
orig=m.sparse_walsh; stats=[]
def sw(fixed,rest):
    t=time.time(); r=orig(fixed,rest); stats.append((time.time()-t,len(fixed),len(r))); return r
m.sparse_walsh=sw
orun=m._run; rt=[0.0]
def run(psi,ops,n):
    t=time.time(); r=orun(psi,ops,n); rt[0]+=time.time()-t; return r
m._run=run
osr=m.solve_R_A; srt=[0.0]
def sr(*a, **k):
    t=time.time(); r=osr(*a, **k); srt[0]+=time.time()-t; return r
m.solve_R_A=sr
c=[c for c in TASK.cases('full') if c.key==sys.argv[1]][0]
t=time.time(); b=m.plan(c.context(0.37)); print('total',time.time()-t,'score',b[0])
print('sim',rt[0],'solveR',srt[0],'walsh calls',len(stats),'walsh time',sum(x[0] for x in stats),'max',max(stats) if stats else None)
