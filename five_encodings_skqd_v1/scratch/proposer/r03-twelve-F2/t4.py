from occ import *
A2,A3=7,8
flags=flagsA2(A2)+[('rccx',A2,QJ,A3)]
ops=tauf+flags+WB+[('s',X0),('ch',A2,X0),('ch',QJ,MP),('ch',A3,MP),('sdg',M),('ch',A3,M)]
print('A2=1 rows, key (x0,Y0,MP,M,QJ)')
occupancy(ops,10,[X0,Y0,MP,M,QJ],cond=lambda r:(r>>7)&1)
print('A2=0 rows key (MP,M,QJ)')
occupancy(ops,10,[MP,M,QJ],cond=lambda r:not (r>>7)&1)
