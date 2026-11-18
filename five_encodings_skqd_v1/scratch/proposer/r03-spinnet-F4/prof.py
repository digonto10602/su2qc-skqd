from base import *
import exp, cProfile, pstats
k='2x3-hop4'
c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
d=('x', ('pp', 'anc'), 0, 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 1, None, ('m4', 'm4'))
d2=('x', ('pp', 'anc'), 0, 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (1, 2, 0), 1, None, ('m4', 'm4'))
t=time.time()
for i in range(20): c.evaluate(d2,maxs=1)
print('fail eval', (time.time()-t)/20)
t=time.time()
for i in range(5): r=c.evaluate(d,maxs=1)
print('ok eval', (time.time()-t)/5, r[0])
lib._WF.clear(); lib._GC.clear()
cProfile.run('c.evaluate(d,maxs=1)','p.out')
pstats.Stats('p.out').sort_stats('cumtime').print_stats(12)
