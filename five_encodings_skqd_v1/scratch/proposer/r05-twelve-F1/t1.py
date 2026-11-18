from common import *
for ctx in ctxs():
    S, h1, comps, cent = prep(ctx)
    print(ctx.case, len(S), [len(c) for c in comps])
    hint = P4.HINTS[0]
    ops = P4.P_ops(hint['kinds'], hint['sw'])
    pos, ph = P4.trace(ops, S)
    fin = pos[-1]
    for ci, c in enumerate(comps):
        print(ci, 'in ', [format(int(S[i]), '07b')[::-1] + ('*' if i in cent else '') for i in c])
        print('   out', [format(int(fin[i]), '07b')[::-1] for i in c], np.round([h1[c[0], j] for j in c if abs(h1[c[0], j]) > 1e-12], 3))
    iso = [i for i in range(len(S)) if all(i not in c for c in comps)]
    print('isolated in ', sorted(format(int(S[i]), '07b')[::-1] for i in iso))
    print('isolated out', sorted(format(int(fin[i]), '07b')[::-1] for i in iso))
    break
