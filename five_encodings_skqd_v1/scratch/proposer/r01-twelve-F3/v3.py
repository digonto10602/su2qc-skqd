from endlib import *
seq = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2), ('cch',1,1,3,1,0)]
print('L'); show('L', seq)
seqR = [('cx',1,0), ('cx',2,1),('ccx',0,1,1,1,2),('cx',2,1), ('cx',1,2), ('cch',0,1,3,1,1)]
print('R'); show('R', seqR)
