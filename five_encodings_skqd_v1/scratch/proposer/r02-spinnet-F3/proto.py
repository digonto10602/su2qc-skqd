import sys, time, math; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best

def ccry(t, c, v, phi):
    a = phi / 4
    return [("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v), ("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v)]

def analyse(ctx):
    r = ctx.roles; L = r["link"]
    st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
    ends = {}
    for s in ("x", "y"):
        o = [w for w in r[s]["links"] if w != L]
        ends[s] = dict(v=r[s]["vertex"], o=o)
    def fix_angle(s):
        v = ends[s]["v"]; o = ends[s]["o"]
        for j, sj in enumerate(st):
            if (sj >> L) & 1 or not all((sj >> w) & 1 for w in o):
                continue
            for i, si in enumerate(st):
                if abs(h[i, j]) > 1e-12 and (si >> L) & 1 and not (si >> v) & 1:
                    p = si | (1 << v)
                    if p in st:
                        w0, w1 = h[i, j], h[st.index(p), j]
                        if abs(w1) < 1e-12:
                            continue
                        ph = w0 / abs(w0)
                        return math.atan2((w1 / ph).real, (w0 / ph).real)
        return None
    for s in ("x", "y"):
        e = ends[s]
        e["sq"] = fix_angle(s) if len(e["o"]) == 2 else None
    allo = set(ends["x"]["o"]) | set(ends["y"]["o"])
    btw = [w for grp in r["between"] for w in grp]
    pure = [w for w in btw if w not in allo and w != L]
    return L, ends, pure, btw

def frames(ctx):
    L, ends, pure, btw = analyse(ctx)
    n = ctx.n_data
    vx, vy = ends["x"]["v"], ends["y"]["v"]
    anc = n
    pre = []
    flags = {}
    for s in ("x", "y"):
        e = ends[s]
        if len(e["o"]) == 2:
            flags[s] = anc; anc += 1
            pre.append(("ccx", e["o"][0], e["o"][1], flags[s]))
            if e["sq"] is not None:
                pre += ccry(flags[s], L, e["v"], -2 * e["sq"])
    nt = anc
    ox, oy = ends["x"]["o"], ends["y"]["o"]
    out = []
    fl = list(flags.values())
    for Ls in ("x", "y"):
        oL = ends[Ls]["o"]
        for qw in ox + oy:
            st = [("cx", w, L) for w in oL]
            st += [("cx", w, qw) for w in ox + oy if w != qw]
            zopts = [[], [("z", vy)]]
            for w in ox + oy + fl:
                zopts += [[("cz", w, vy)], [("z", vy), ("cz", w, vy)]]
            extra = [[]]
            if fl:
                for f in fl:
                    for v in (vx, vy):
                        for t in (vx, vy):
                            if t != v:
                                extra.append([("cz", L, v), ("ch", f, t)])
                                extra.append([("ch", f, t)])
                                extra.append([("x", f), ("ch", f, t), ("x", f)])
                        extra.append([("cz", L, v)])
                        extra.append([("cz", f, v)])
            for vorient, zz, tgt, pl, pq, pt, sgn, ph, ex, exo in itertools.product(
                    (0, 1), zopts, (vx, vy), (0, 1), (0, 1), (0, 1),
                    ([],), ([("s", L)] if np.abs(np.asarray(ctx.h).imag).max() > 1e-9 else [],), extra, (0, 1)):
                a, b = (vx, vy) if vorient == 0 else (vy, vx)
                V = zz + [("cx", a, b), ("ch", b, a)]
                xs = ([("x", L)] if pl else []) + ([("x", qw)] if pq else []) + ([("x", tgt)] if pt else [])
                M = xs + [("mg", L, qw, tgt)] + xs
                body = (V + ex + M) if exo == 0 else (V + M + ex)
                out.append((pre + st + body + sgn + ph, nt))
    return out

def evaluate(key, verbose=False):
    ctx = load(key)
    best = None
    cache = {}
    t0 = time.time()
    fr = frames(ctx)
    nt = fr[0][1]
    L, ends, pure, btw = analyse(ctx)
    P = Prob(ctx, nanc=nt - ctx.n_data)
    for ops, _ in fr:
        out = P.pivot(ops)
        if out is None:
            continue
        rest, idx, g = out
        k = (tuple(idx.tolist()), tuple(np.round(g, 9).tolist()))
        if k not in cache:
            cache[k] = walsh_best(idx, g, len(rest))
        r = cache[k]
        if r is None:
            continue
        if pure:
            ops2 = ops + [("cz", w, L) for w in pure]
            out2 = P.pivot(ops2)
            k2 = (tuple(out2[1].tolist()), tuple(np.round(out2[2], 9).tolist()))
            if k2 not in cache:
                cache[k2] = walsh_best(out2[1], out2[2], len(out2[0]))
            if cache[k2] is not None and cache[k2][0] + 2 * len(pure) < r[0]:
                r = (cache[k2][0] + 2 * len(pure),) + tuple(cache[k2][1:])
        tot = 2 * (cxcost(ops) - 3 * sum(1 for o in ops if o[0]=='ccx')) + r[0]
        if best is None or tot < best[0]:
            best = (tot, cxcost(ops), r[0], len(r[2]), ops)
    print(key, best[:4] if best else None, round(time.time() - t0, 1))
    if verbose and best: print(best[4])
    return best

if __name__ == "__main__":
    for k in sys.argv[1:]:
        evaluate(k)
