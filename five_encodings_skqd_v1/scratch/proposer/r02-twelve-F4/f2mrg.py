import sys,os; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import itertools
from f2var import *
from inframe import *
pre=tau7+flags
wires=[X0,X1,Y0,Y1,MP,M,QJ,A1,A2]
pairs=[pr for pr in itertools.combinations(wires,2) if MP in pr or QJ in pr]
def Wk(kinds,sw):
    def T(i,c1,c2,t):
        if sw[i]: c1,c2=c2,c1
        return (kinds[i],c1,c2,t)
    return [("cx", A1, X0),
         ("cx", M, MP), ("x", X1), T(0,X1, MP, M), ("x", X1),
         ("cx", M, X0), T(1,QJ, X0, M), ("cx", M, X0),
         ("cx", X1, Y1), ("x", Y1), ("cx",MP,M), T(2,Y1,M,MP), ("cx",MP,M), ("x", Y1), ("cx", X1, Y1),
         ("x", Y0), T(3,QJ, Y0, M), ("x", Y0)]
if __name__=="__main__":
  maxcz=int(sys.argv[1])
  for kinds in itertools.product(["mrg","rccx"],repeat=4):
    for sw in itertools.product((0,1),repeat=4):
      done=False; print("try",kinds,sw,flush=True)
      for ncz in range(maxcz+1):
          for cz in itertools.combinations(pairs,ncz):
              r=solve_inframe(pre,Wk(kinds,sw),10,MP,QJ,wires,extra_cz=cz)
              if r[0] is not None:
                  print(kinds,sw,ncz,cz,r,flush=True); done=True; break
          if done: break
