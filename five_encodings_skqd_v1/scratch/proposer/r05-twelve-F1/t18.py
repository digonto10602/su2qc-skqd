from lib import *
import pickle
best = pickle.load(open('best_2.pkl', 'rb'))
g3 = best[-1]
g2 = merge_diag(g3)
rng = random.Random(0)
for noise in (0.3, 1.0, 2.0, 4.0):
    t0 = time.time(); g4, L = schedule_r(g2, rng, noise, 40)
    print(noise, L, depth(g4, 8), check(ctx, g4)[0], round(time.time() - t0, 1))
