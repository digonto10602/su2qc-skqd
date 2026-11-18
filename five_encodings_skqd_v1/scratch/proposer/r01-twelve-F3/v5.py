from endlib import *
seqL = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2), ('cch',1,1,3,1,0), ('cx',0,2),('cx',1,3),('cx',3,0)]
def sw(it):
    m={0:1,1:0,2:2,3:3}
    nm=it[0]
    if nm in ('cx','ch'): return (nm,m[it[1]],m[it[2]])
    if nm in ('ccx','cch'): return (nm,m[it[1]],it[2],m[it[3]],it[4],m[it[5]])
seqR = [('z',2)]+[sw(i) for i in seqL]
print('R'); show('R', seqR)
