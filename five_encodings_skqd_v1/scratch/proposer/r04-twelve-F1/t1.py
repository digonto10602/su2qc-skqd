from common import *
cs = ctxs()
for ctx in cs:
    S, h1, comps, cent = prep(ctx)
    print(ctx.case, ctx.eta, len(S), len(comps), [len(c) for c in comps])
    for c in comps:
        print('  ', [format(int(S[i]),'07b')[::-1] for i in c], 'cent', [format(int(S[i]),'07b')[::-1] for i in c if i in cent], np.round([h1[c[0],j] for j in c if abs(h1[c[0],j])>1e-12],3))
    break
