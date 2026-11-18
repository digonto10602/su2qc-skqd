from cubes import *
import sys
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
import muxfit
muxfit.W=W
g=P.frame()
weak,strong,zero,free=classify(g)
lam=lam_of(g)
L={s:lam[s][0] for s in weak+strong+zero}
sup=muxfit.irl1(L,iters=30,restarts=10); print('full',len(sup))
L2={s:lam[s][0] for s in weak+zero}
sup2=muxfit.irl1(L2,iters=30,restarts=10); print('strong free',len(sup2), sup2)
p,c=muxfit.tour(sup2,restarts=100); print('tour',c)
L3={s:lam[s][0] for s in weak+zero}; L3[strong[0]]=0
sup3=muxfit.irl1(L3,iters=30,restarts=10); print('strong zero',len(sup3))
