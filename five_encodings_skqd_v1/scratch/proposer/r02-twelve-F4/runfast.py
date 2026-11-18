import sys,itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from fast import *
from f2mrg import Wk, pre, wires, MP, QJ
for kinds in [("rccx",)*4,("mrg",)*4]:
    for sw in itertools.product((0,1),repeat=4):
        r=search(pre,Wk(kinds,sw),10,MP,QJ,wires,max_extra=int(sys.argv[1]))
        if isinstance(r,str): print(kinds,sw,r); continue
        tag=r[0]; 
        if tag=="free" or (tag=="one" and r[1]) or (tag=="two" and r[1]): print(kinds,sw,tag,r[1] if tag!="free" else "free",flush=True)
        else: print(kinds,sw,"none",flush=True)
