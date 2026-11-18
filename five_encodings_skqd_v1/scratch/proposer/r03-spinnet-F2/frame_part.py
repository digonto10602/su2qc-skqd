

# ------------------------------------------------------------------ the class frame
def flag_wires(ctx, ends, cfg):
    """flag wire per 3-valent end: none in path mode ('P'), a data wire between the hop ends (tgt), or a
    clean ancilla."""
    n = ctx.n_data
    fw = {}
    na = 0
    for tag, v, o, beta, f in ends:
        if beta == 0.0 and cfg['pol'].get(tag) == 'P':
            fw[tag] = None
        elif beta == 0.0 and cfg['tgt'].get(tag) is not None:
            fw[tag] = cfg['tgt'][tag]
        else:
            fw[tag] = n + na
            na += 1
    return fw, na


def prefix(ctx, cfg):
    """theta-free class preparation: flags (real Margolus of a literal AND, or none in path mode),
    intertwiner C2Ry(f, L), in-place end parities q, L' = L xor q[lm0] (one CX, or in path mode the
    three-CX path L -> L^o_a -> L^o_b -> L^q that visits all four L-parities), M = q_x xor q_y."""
    lm = cfg['lm']
    L, vx, vy, ox, oy = roles(ctx)
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, cfg)
    ops = []
    for tag, v, o, beta, f in ends:
        if fw[tag] is None:
            continue
        pol = cfg['pol'].get(tag, (0, 0)) if beta == 0.0 else (0, 0)
        xs = [('x', o[0])] * pol[0] + [('x', o[1])] * pol[1]
        ops += xs + marg(o[0], o[1], fw[tag]) + xs
    for tag, v, o, beta, f in ends:
        if beta != 0.0:
            ops += c2ry(fw[tag], L, v, -2 * beta)
    q = {'x': ox[0] if len(ox) == 1 else None, 'y': oy[0] if len(oy) == 1 else None}
    pair = {}
    for tag, v, o, beta, f in ends:
        a, b = (o[0], o[1]) if cfg['orient'].get(tag, 0) == 0 else (o[1], o[0])
        ops.append(('cx', a, b))
        q[tag] = b
        pair[tag] = (a, b)
    ls = q[lm[0]]
    mt = q[lm[1]]
    ms = q['x'] if lm[1] == 'y' else q['y']
    if fw.get(lm[0], 0) is None:
        a, b = pair[lm[0]]
        ops += [('cx', a, L), ('cx', b, L), ('cx', a, L)]
    else:
        ops.append(('cx', ls, L))
    ops.append(('cx', ms, mt))
    return ops, nanc, mt


def m_vector(ctx, mspec, st):
    prods, lins = mspec
    ends = {e[0]: e for e in ends_info(ctx)}
    m = np.zeros(len(st), dtype=np.int64)
    sa = np.asarray(st, dtype=np.int64)
    for tag in prods:
        o = ends[tag][2]
        m ^= ((sa >> o[0]) & 1) & ((sa >> o[1]) & 1)
    for w in lins:
        m ^= (sa >> w) & 1
    return m


def frame_eval(ctx, cfg, st, h, light=False, maxw=2, ms=None, sup_labels=None, prune=True):
    """build the frame of cfg (variant cfg['vi']), and for each sign multiplier m in ms (default [cfg['m']])
    solve the rephasing phases, check the pivot form, fit the Walsh support and the open tour; returns the
    cheapest plan dict or None."""
    n = ctx.n_data
    L = ctx.roles['link']
    pre, nanc, mt = prefix(ctx, cfg)
    N = n + nanc
    ext = cfg.get('ext', ())
    W0 = ([('cx', a, b) for pos, a, b in ext if pos == 0] + pre + core_variants(ctx, mt)[cfg['vi']]
          + [('cx', a, b) for pos, a, b in ext if pos == 1])
    psi, funcs, cur = frame_points(st, N, W0)
    if cur[L] is None:
        return None
    keys = list(funcs.values())
    F = np.array(list(funcs), dtype=np.int64).T
    sa = np.asarray(st, dtype=np.int64)
    others = [w for w in range(N) if w != L]
    Lm = np.array(cur[L], dtype=np.int64)
    cls = [i for i, w in enumerate(others) if cur[w] is not None]
    ones = np.ones((len(st), 1), dtype=np.int64)
    ends = None
    best = None
    inv_mask = ~((1 << L) | (1 << ctx.roles['x']['vertex']) | (1 << ctx.roles['y']['vertex']))
    sec = sa & inv_mask
    us = np.unique(sec)
    extra = (sec[:, None] == us[None, :]).astype(np.int64)
    for mspec in (ms if ms is not None else [cfg['m']]):
        m = m_vector(ctx, mspec, st)
        fwd = {}
        if m.any():
            sol = phase_solve(F, extra, 4 * ((sa >> L) & 1) * m, prune)
            if sol is None:
                continue
            fwd = {keys[j]: c for j, c in sol.items()}
            W = insert_phases(W0, fwd)
            V = simulate(st, N, W)
        else:
            W = W0
            V = psi
        r = pivot_D(V, h, L)
        if r is None:
            continue
        typ, D = r
        if ends is None:
            ends = {0: {}}
            combs = [c_ for r_ in range(1, maxw + 1) for c_ in itertools.combinations(cls, r_)]
            tg = []
            for comb in combs:
                par = np.zeros(len(st), dtype=np.int64)
                for i in comb:
                    par ^= np.array(cur[others[i]], dtype=np.int64)
                tg.append(4 * (Lm & par))
            if combs:
                for comb, ok in zip(combs, solvable_many(F, ones, tg)):
                    if ok:
                        ends[sum(1 << i for i in comb)] = None
        Dr = {}
        for k_, val in D.items():
            Dr[sum(((k_ >> w) & 1) << i for i, w in enumerate(others))] = val
        if sup_labels is not None:
            sup_l, inv = sup_labels
            pos = {w: i for i, w in enumerate(others)}
            if any(inv[x] not in pos for s_ in sup_l for x in s_.split('+') if x):
                continue
            sets = [sum(1 << pos[inv[x]] for x in s_.split('+') if x) for s_ in sup_l]
            xs = sorted(Dr)
            bv = np.array([Dr[x] for x in xs])
            M = _parity_cols(xs, sets)
            sol = np.linalg.lstsq(M, bv, rcond=None)[0]
            if np.max(np.abs(M @ sol - bv)) > 1e-10:
                continue
            sup = {S: float(v) for S, v in zip(sets, sol) if abs(v) > 1e-12}
            wc, order, e = open_tour(list(sup), list(ends))
            cands = [((wc, len(sup)), sup, order, e)]
        else:
            cands = sparse_walsh(Dr, N - 1, list(ends), light)
            cands = [c for c in cands if c[0][0] <= cands[0][0][0] + 1][:4]
        for (wc, nt), sup, order, e in cands:
            estr = {}
            if e:
                par = np.zeros(len(st), dtype=np.int64)
                for i in range(len(others)):
                    if e >> i & 1:
                        par ^= np.array(cur[others[i]], dtype=np.int64)
                sol = phase_solve(F, ones, 4 * (Lm & par), prune)
                estr = {keys[j]: c for j, c in sol.items()}
            back = {}
            for k_, c in fwd.items():
                back[k_] = (back.get(k_, 0) - c) % 8
            for k_, c in estr.items():
                back[k_] = (back.get(k_, 0) + c) % 8
            Winv = insert_phases(inverse(W0), {k_: c for k_, c in back.items() if c % 8}, mirror=True)
            plan = dict(W=W, Winv=Winv, typ=typ, sup=sup, order=order, others=others, end=e, nanc=nanc, N=N,
                        cfg=dict(cfg, m=mspec))
            plan['cost'] = plan_cost(ctx, plan)
            if best is None or plan['cost'] < best['cost']:
                best = plan
    return best


def plan_ops(ctx, plan, theta):
    L = ctx.roles['link']
    return peephole(plan['W'] + rotation_ops(L, plan['typ'], plan['sup'], plan['order'], plan['others'],
                                             theta, plan['end']) + plan['Winv'])


def plan_cost(ctx, plan):
    ops = plan_ops(ctx, plan, 0.37)
    nt = sum(1 for o in ops if o[0] in ('t', 'tdg'))
    return (cx_cost(ops), len(plan['sup']), nt, len(ops))


def verify(ctx, plan, st, h, theta=0.37):
    """exact check of the emitted ops on the code columns against exp(-i theta h) (one global phase)."""
    ops = plan_ops(ctx, plan, theta)
    N = plan['N']
    V = simulate(st, N, ops)
    vals, vecs = np.linalg.eigh(h)
    U = (vecs * np.exp(-1j * theta * vals)) @ vecs.conj().T
    tgt = np.zeros_like(V)
    tgt[np.asarray(st), :] = U
    k = np.unravel_index(np.argmax(np.abs(tgt)), tgt.shape)
    if abs(V[k]) < 1e-9:
        return False
    ph = V[k] / tgt[k]
    return np.max(np.abs(V - ph * tgt)) < 1e-9
