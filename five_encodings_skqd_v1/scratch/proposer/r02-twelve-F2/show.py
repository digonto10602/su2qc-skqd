import pickle,sys
from model import *
from relax import block_sep
exec(open("search2.py").read().split("pairs=[")[0])
sols=pickle.load(open("sols3c.pkl","rb"))
idx=int(sys.argv[1]) if len(sys.argv)>1 else 0
s=sols[idx]; print(s)
(g1,g2,v),(h1,h2,vv),(g3,v3)=s[3],s[4],s[5]
P1=apply(P0,g1,g2,v); P2=apply(P1,h1,h2,vv)
P3=[p^v3 if ((p>>6)&1)==0 and (par(g3[0]&p)^g3[1]) else p for p in P2]
def loc(p): return f"{p&1}{(p>>4)&1}{(p>>5)&1}|{(p>>6)&1}"
for P in (P0,P3):
  for k in range(12):
    t=((P[24+k]>>1)&1,(P[24+k]>>2)&1,(P[24+k]>>3)&1)
    print(t,"C",loc(P[24+k]),"L",loc(P[k]),loc(P[12+k]),"D",loc(P[k]^P[12+k]),"E",loc(P[24+k]^P[k]),loc(P[24+k]^P[12+k]))
  print("iso")
  from collections import defaultdict
  d=defaultdict(list)
  for i in range(36,60): d[((P[i]>>1)&1,(P[i]>>2)&1,(P[i]>>3)&1)].append(loc(P[i]))
  for t in sorted(d): print(t,d[t])
  print('-----')
