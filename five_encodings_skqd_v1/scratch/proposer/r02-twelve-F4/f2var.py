import sys, math, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from dsolve import *
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2,A3=7,8,9
tau7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
def tof(kind,c1,c2,t,swap=False):
    if swap: c1,c2=c2,c1
    return (kind,c1,c2,t)
def Wv(v):
    k=["rccx" if b in "rR" else "ccx" for b in v]; sw=[b in "R" for b in v]
    return [("cx", A1, X0),
         ("cx", M, MP), ("x", X1), tof(k[0],X1, MP, M,sw[0]), ("x", X1),
         ("cx", M, X0), tof(k[1],QJ, X0, M,sw[1]), ("cx", M, X0),
         ("cx", X1, Y1), ("x", Y1), ("cx",MP,M), tof(k[2],Y1,M,MP,sw[2]), ("cx",MP,M), ("x", Y1), ("cx", X1, Y1),
         ("x", Y0), tof(k[3],QJ, Y0, M,sw[3]), ("x", Y0)]
if __name__=="__main__":
    for v in sys.argv[1:]:
        rows=chain_data(tau7+flags+Wv(v),10,MP,QJ)
        if rows is None: print(v,"not aligned"); continue
        print(v, solve(rows,10,MP,QJ,maxcz=3,wires=[X0,X1,Y0,Y1,MP,M,QJ,A1,A2]))
