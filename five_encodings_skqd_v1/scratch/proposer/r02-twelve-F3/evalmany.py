import sys
sys.path.insert(0, 'scratch/proposer/r02-twelve-F3')
import evalmux, muxfit
C = [((0,3,0,3,3,1), [('p',19,0),('p',19,0)]), ((0,3,0,3,3,2), [('p',19,0),('p',19,0)]),
     ((0,3,3,3,3,1), [('p',0,6),('p',0,6),('cs',11,1,4)]), ((0,3,3,3,3,2), [('p',0,6),('p',0,6),('cs',11,1,4)]),
     ((3,3,0,3,3,1), [('p',19,0),('p',19,0),('cs',3,1,5)]), ((3,3,0,3,3,2), [('p',19,0),('p',19,0),('cs',3,1,5)])]
for v, f in C:
    lam = evalmux.lam_of(evalmux.load(v, f))
    best = None
    for seed in range(8):
        sup = muxfit.irl1(lam, restarts=4, seed=seed)
        p, c = muxfit.tour(sup, restarts=40, seed=seed)
        if best is None or c < best[0]: best = (c, len(sup), sup, p)
    print(v, f, best[0], best[1], best[2], best[3], flush=True)
