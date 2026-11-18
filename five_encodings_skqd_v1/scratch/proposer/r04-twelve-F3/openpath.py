import random, pickle, itertools
def pc(x): return bin(x).count('1')
def cost(p): return sum(pc(a ^ b) for a, b in zip(p, p[1:]))
def opt_open(pts, s, e, restarts=40, seed=0):
    rng = random.Random(seed); best = None
    pts = [m for m in pts]
    for r in range(restarts):
        p = [s] + rng.sample(pts, len(pts)) + [e]
        improved = True
        while improved:
            improved = False
            n = len(p)
            for i in range(1, n - 2):
                for j in range(i + 1, n - 1):
                    d = pc(p[i-1] ^ p[j]) + pc(p[i] ^ p[j+1]) - pc(p[i-1] ^ p[i]) - pc(p[j] ^ p[j+1])
                    if d < 0: p[i:j+1] = p[i:j+1][::-1]; improved = True
            for L in (1, 2, 3):
                for i in range(1, len(p) - L):
                    seg = p[i:i+L]; rest = p[:i] + p[i+L:]; base = cost(p)
                    for j in range(1, len(rest)):
                        for sg in (seg, seg[::-1]):
                            q = rest[:j] + sg + rest[j:]
                            if cost(q) < base: p = q; base = cost(q); improved = True
        c = cost(p)
        if best is None or c < best[0]: best = (c, p)
    return best
if __name__ == '__main__':
    out = pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/tours.pkl', 'rb'))
    res = []
    for c, n, pi, g1, g2, sup, p in out[:60]:
        for s, e in itertools.product((2, 4, 6), repeat=2):
            b = opt_open(sup, s, e, restarts=10)
            res.append((b[0], c, n, pi, g1, g2, s, e, b[1], sup))
    res.sort(key=lambda r: r[0])
    for r in res[:10]: print(r[:8])
    pickle.dump(res[:50], open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/open.pkl', 'wb'))
