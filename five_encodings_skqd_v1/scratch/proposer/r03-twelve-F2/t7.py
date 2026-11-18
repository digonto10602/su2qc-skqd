from occ import *
A2=7
sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
ops=tauf+flagsA2(A2)+sfr
print('A2=1 rows key (Y0, x0, mp, m, qj)')
occupancy(ops,8,[Y0,X0,MP,M,QJ],cond=lambda r:(r>>7)&1)
