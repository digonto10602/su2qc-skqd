from sim import load
from mtest import *
st,h,eta=load('etap1')
st=[int(s) for s in st]
A2=7
ops=tauf+flagsA2(A2)+WB+[('ch',QJ,MP)]
# mask strong block: zero h on strong
hw=h.copy()
from analyze import new
for i in range(80):
    if (new[i]>>1)&7==2: hw[i,:]=0; hw[:,i]=0
r=analyze(ops,9,st,hw)
for x in r[:10]: print(x[:4], {k:round(v,3) for k,v in x[4].items()})
