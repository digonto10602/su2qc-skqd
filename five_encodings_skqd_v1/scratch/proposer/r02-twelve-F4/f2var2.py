import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from f2var import *
import itertools
res=[]
for v in itertools.product("cRr",repeat=4):
    v="".join(v)
    if v.count("c")>int(sys.argv[1]): continue
    rows=chain_data(tau7+flags+Wv(v),10,MP,QJ)
    if rows is None: print(v,"na"); continue
    s=solve(rows,10,MP,QJ,maxcz=int(sys.argv[2]),wires=[X0,X1,Y0,Y1,MP,M,QJ,A1,A2])
    cost=None if s is None else s[0]+3*v.count("c")
    print(v, cost, s, flush=True)
