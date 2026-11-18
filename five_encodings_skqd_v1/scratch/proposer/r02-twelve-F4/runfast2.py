import sys,itertools,pickle; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from fast import *
from wtest2 import expand, find_d, tau7, flags, wires, QJ
good=pickle.load(open("wsols.pkl","rb"))
for tot,cost,(k,K),seq in good[int(sys.argv[2]):int(sys.argv[3])]:
    d=find_d(seq); nt=sum(1 for g in seq if g[0]=="tof")
    print("SOL",cost,K,d,seq,flush=True)
    for kind in ("mrg","rccx"):
        for orient in itertools.product((0,1),repeat=nt):
            r=search(tau7+flags,expand(seq,orient,[kind]*nt),9,d,QJ,wires,max_extra=int(sys.argv[1]))
            if isinstance(r,str): print(kind,orient,r); continue
            tag=r[0]
            if tag=="free" or r[1]: print("  HIT",kind,orient,tag,(r[1][1] if tag=="free" else r[1][0][:2]),flush=True)
