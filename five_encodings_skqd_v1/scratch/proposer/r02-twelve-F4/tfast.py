import sys,itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from fast import *
from f2mrg import Wk, pre, wires, MP, QJ
r=search(pre,Wk(("ccx","rccx","ccx","rccx"),(0,0,0,0)),10,MP,QJ,wires,max_extra=1)
print(r[0], r[1] if r[0]!="free" else r[1][1])
