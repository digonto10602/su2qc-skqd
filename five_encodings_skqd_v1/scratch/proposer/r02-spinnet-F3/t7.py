import sys, time; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best2
ctx=load('2x3-hop5'); P=Prob(ctx,nanc=0)
core=[('z', 6), ('cx', 5, 6), ('ch', 6, 5), ('x', 3), ('x', 4), ('mg', 3, 4, 6), ('x', 3), ('x', 4), ('cz', 3, 5), ('ch', 6, 5), ('s', 3)]
variants={
 'mgw1+4cx':[('mg',0,2,1),('cx', 0, 3), ('cx', 2, 3), ('cx', 0, 4), ('cx', 2, 4)],
 'mgw1+p':[('mg',0,2,1),('cx',0,2),('cx',2,3),('cx',2,4)],
 'mgw1+p2':[('mg',0,2,1),('cx',2,0),('cx',0,3),('cx',0,4)],
}
for nm,pre in variants.items():
    ops=pre+core
    out=P.pivot(ops)
    if out is None: print(nm,'invalid'); continue
    rest,idx,g=out
    r=walsh_best2(idx,g,len(rest))
    print(nm,'frame',cxcost(ops),'walk',r[0],'terms',len(r[2]),'total',2*cxcost(ops)+r[0])
