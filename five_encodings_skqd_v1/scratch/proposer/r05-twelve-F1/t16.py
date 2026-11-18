from search import *
import pickle, sys
best = pickle.load(open(sys.argv[1], 'rb'))
(T, L), cp, swap45, kinds, sw, phases, an_after, chc, path, g3 = best
print(T, L, cp, swap45, kinds, sw, an_after, chc)
ops = P4.P_ops(kinds, sw)
if swap45: ops[11], ops[12] = ops[12], ops[11]
for i, o in enumerate(ops): print(i, o)
g2 = merge_diag(g3)
d, ch = critical(g2)
print('critical', d)
print(' '.join('%s%s' % (g2[i][0], ''.join(map(str, wires(g2[i])))) for i in ch))
import collections
print(sorted(collections.Counter(w for g in g2 for w in wires(g)).items()))
