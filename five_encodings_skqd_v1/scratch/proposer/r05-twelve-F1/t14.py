from search import *
import pickle
best = pickle.load(open('best_0.pkl', 'rb'))
L, cp, swap45, kinds, sw, phases, an_after, path, g3 = best
print(L, swap45, kinds, sw, phases, an_after)
ops = P4.P_ops(kinds, sw)
if swap45: ops[11], ops[12] = ops[12], ops[11]
for i, o in enumerate(ops): print(i, o)
fr = frame(ops, phases, an_after)
print('T raw frame', sum(g[0] in ('t','tdg') for g in fr))
fr2 = drop_tail_diag(fr)
print('T after drop', sum(g[0] in ('t','tdg') for g in fr2))
m = merge_diag(fr2)
print('T after merge', sum(g[0] in ('t','tdg') for g in m))
import collections
c1 = collections.Counter(g[1] for g in fr2 if g[0] in ('t','tdg')); c2 = collections.Counter(g[1] for g in m if g[0] in ('t','tdg'))
print(c1, c2)
w = [k for k in c1 if c1[k] != c2[k]][0]
print('wire', w)
print([g for g in fr2 if w in wires(g)])
print([g for g in m if w in wires(g)])
