import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from f2var import *
from inframe import *
import itertools
pre=tau7+flags
for v in sys.argv[1:]:
    for even in (True,False):
        sol=solve_inframe(pre,Wv(v),10,MP,QJ,[X0,X1,Y0,Y1,MP,M,QJ,A1,A2],want_even=even)
        print(v,"even" if even else "any",sol[0] if sol[0] is None else (len(sol[0]),sol), flush=True)
        if sol[0] is not None: break
