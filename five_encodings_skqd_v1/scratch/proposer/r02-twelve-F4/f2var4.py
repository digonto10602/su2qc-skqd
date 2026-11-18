import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from f2var import *
from inframe import *
import itertools
pre=tau7+flags
import os
EVEN=os.environ.get("EVEN","1")=="1"
wires=[X0,X1,Y0,Y1,MP,M,QJ,A1,A2]
pairs=[pr for pr in itertools.combinations(wires,2) if MP in pr or QJ in pr]
for v in sys.argv[2:]:
    done=False
    for ncz in range(int(sys.argv[1])+1):
        for cz in itertools.combinations(pairs,ncz):
            sol=solve_inframe(pre,Wv(v),10,MP,QJ,wires,extra_cz=cz,want_even=EVEN)
            if sol[0] is not None or sol[1] in ("diff","align","irr"):
                print(v,ncz,cz,sol,flush=True); done=True; break
        if done: break
    if not done: print(v,"none")
