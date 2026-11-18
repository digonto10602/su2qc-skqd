import sys, time
exec(open('s9.py').read().split("fixes=[()]")[0])
import itertools
t0=time.time()
nsf=len(inv(SFl))+1
singles=[(i,w) for i in range(nsf) for w in [X0,MP,M,QJ,Y0,A2]]
rv=(('rccx',0),('rccx',0))
which=sys.argv[1]
if which=='a':
    for sfix in [(('cz',2,6),),()]:
        for sz in [()]+[(s,) for s in singles]:
            f=lambda th: build2(th,rv,sfix,True,sz,(('sdg',M),('h',M)),-1)
            e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
            if e<1e-9: print(sfix,sz,cxcount(f(.3)),flush=True)
else:
    for sfix in [()]:
        for sz in itertools.combinations(singles,2):
            f=lambda th: build2(th,rv,sfix,True,sz,(('sdg',M),('h',M)),-1)
            e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
            if e<1e-9: print(sfix,sz,cxcount(f(.3)),flush=True)
print('time',time.time()-t0)
