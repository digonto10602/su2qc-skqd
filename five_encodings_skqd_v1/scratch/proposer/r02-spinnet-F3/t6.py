import sys, time; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best, walsh_best2
ctx=load('2x3-hop5'); P=Prob(ctx,nanc=1)
base=[('ccx', 0, 2, 7), ('cx', 0, 3), ('cx', 2, 3), ('cx', 0, 4), ('cx', 2, 4), ('z', 6), ('cx', 5, 6), ('ch', 6, 5), ('x', 3), ('x', 4), ('mg', 3, 4, 6), ('x', 3), ('x', 4), ('cz', 3, 5), ('ch', 6, 5), ('s', 3)]
for extra in ([],[('cz',1,3)]):
    ops=base+extra
    rest,idx,g=P.pivot(ops)
    t=time.time(); r=walsh_best2(idx,g,len(rest)); 
    print(extra, 'rest',rest,'walk',r[0],'terms',len(r[2]), round(time.time()-t,2))
    for m,c in r[2]: print('   ',[rest[i] for i in range(len(rest)) if (m>>i)&1], round(c,4))
    # functional dependence
ops=base+[('cz',1,3)]
rest,idx,g=P.pivot(ops)
tab={}
for i,v in zip(idx.tolist(),g.tolist()):
    bits={w:(i>>k)&1 for k,w in enumerate(rest)}
    key=(bits[0],bits[2],bits[7],bits[1])
    tab.setdefault(key,{})[(bits[4],bits[5],bits[6])]=round(v,3)
for k in sorted(tab): print('a1,a2,f,w1',k, ' (Q,vx,vy)->g', sorted(tab[k].items()))
