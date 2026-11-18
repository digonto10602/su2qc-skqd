import sys, time
sys.argv=sys.argv[:1]
exec(open('s9.py').read().split("fixes=[()]")[0])
import itertools
fixes=[()]+[(('cz',a_,b_),) for a_,b_ in itertools.combinations([X0,Y0,MP,M,QJ,A2],2)]
RV=list(itertools.product(itertools.product(['rccx','rccxc'],[0,1]),repeat=2))
t0=time.time()
mode=sys.argv_mode if hasattr(sys,'argv_mode') else 'closed'
for rv in RV:
    for sfix in fixes:
        for ssgn,sb in [(-1,(('sdg',M),('h',M))),(1,(('s',M),('h',M)))]:
            f=lambda th: build2(th,rv,sfix,False,(),sb,ssgn)
            e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
            if e<1e-9: print(rv,sfix,ssgn,cxcount(f(.3)),flush=True)
print('time',time.time()-t0)
