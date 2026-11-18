import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from gen import *
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2=7,8
def T(k,c1,c2,t): return (k,c1,c2,t)
kinds=["ccx","rccx","ccx","rccx"]
W=[("cx", A1, X0),
   ("cx", M, MP), ("x", X1), T(kinds[0],X1, MP, M), ("x", X1),
   ("cx", M, X0), T(kinds[1],QJ, X0, M), ("cx", M, X0),
   ("cx", X1, Y1), ("x", Y1), ("cx",MP,M), T(kinds[2],Y1,M,MP), ("cx",MP,M), ("x", Y1), ("cx", X1, Y1),
   ("x", Y0), T(kinds[3],QJ, Y0, M), ("x", Y0)]
ph={(0, 4): 4, (0, 6): 4, (1, 0): 2, (2, 4): 2, (4, 5): 4, (6, 0): 2, (12, 4): 2}
wf=flat_w(W,ph,[(1,6)])
write("progs/crcr.py",wf,MP,{(0,0,0):1},[M,MP,A2],"test crcr")
