

# ------------------------------------------------------------------ plan and build
def frame_eval(ctx, opt, st, hz, effort=1, iters=3, maxdim=7):
    """all (cost, data) candidates of one frame option over its free sign options (open walks)."""
    L = ctx.roles['link']
    ops, nanc = gen_ops(ctx, opt)
    ntot = ctx.n_data + nanc
    if pivot_fixed(run(start(st), ops), L, ntot, hz, len(st)) is None:
        return []
    S = boundary_set(ctx, ops, nanc, st)
    funcs = wire_functions(S, ops, ntot)
    H = stray_solver(S, L, funcs)
    rest = [q for q in range(ntot) if q != L]
    ends = stray_space(H, S, L, rest)
    sgs = sign_options(ctx, ops, nanc, st, hz, funcs, maxdim=maxdim)
    out = []
    fcx = 2 * cx_cost(ops)
    for aph in sgs:
        ops2 = frame_with_phases(ops, aph)
        pf = pivot_fixed(run(start(st), ops2), L, ntot, hz, len(st))
        if pf is None:
            continue
        fixed, rest_, imag = pf
        wc, terms, order, end = walsh_open(fixed, rest_, ends, effort, iters)
        out.append(((fcx + wc, len(terms), nanc, sum(k % 2 for _, _, k in aph)),
                    dict(ops=ops, nanc=nanc, aph=aph, terms=terms, order=order, end=end, imag=imag, S=S,
                         funcs=funcs, H=H)))
    out.sort(key=lambda r: r[0])
    return out


def assemble(ctx, d, theta):
    L = ctx.roles['link']
    bph = stray_phases(d['H'], d['S'], L, d['funcs'], d['end'])
    if bph is None:
        return None
    w = frame_with_phases(d['ops'], d['aph'])
    wi = frame_inverse(d['ops'], d['aph'], bph)
    return w + r_ops_open(L, d['terms'], d['imag'], theta, d['order'], d['end']) + wi


def checked(ctx, d, st):
    try:
        if assemble(ctx, d, 0.37) is None:
            return False
        return exact_ok(ctx, lambda th: assemble(ctx, d, th), d['nanc'], st)
    except (KeyError, IndexError, ValueError, TypeError, AssertionError):
        return False


def verify_hint(ctx, hint, st, hz):
    """re-derive a hinted frame from ctx, re-fit its Walsh support, re-solve the stray phases, check exactly."""
    L = ctx.roles['link']
    try:
        ops, nanc = gen_ops(ctx, hint['opt'])
        ntot = ctx.n_data + nanc
        ops2 = frame_with_phases(ops, hint['aph'])
        pf = pivot_fixed(run(start(st), ops2), L, ntot, hz, len(st))
        if pf is None:
            return None
        fixed, rest, imag = pf
        terms = fit_support(fixed, rest, hint['sup'])
        if terms is None:
            return None
        S = boundary_set(ctx, ops, nanc, st)
        funcs = wire_functions(S, ops, ntot)
        H = stray_solver(S, L, funcs)
        _, order, end = open_walk([m for m, _ in terms], [hint['end']])
        d = dict(ops=ops, nanc=nanc, aph=hint['aph'], terms=terms, order=order, end=end, imag=imag, S=S,
                 funcs=funcs, H=H)
    except (KeyError, IndexError, ValueError, TypeError, AssertionError):
        return None
    return d if checked(ctx, d, st) else None


def p4_variants(ctx, opt):
    """frames where an intertwiner-free 3-valent end drops its flag and the L-parity path visits all four
    parities of (L, o1, o2) (the recoupling sign then becomes T phases found by sign_options)."""
    L, vx, vy, xo, yo, btw = analyse(ctx)
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    out = []
    for i, (v, oth) in enumerate(ends):
        if vecs[v] is not None and abs(vecs[v][1]) > 1e-12:
            continue
        if len(oth) != 2:
            continue
        side = 'x' if v == vx else 'y'
        for mt in oth:
            o = dict(opt)
            fl = list(o['fl'])
            fl[i] = ('none',)
            o['fl'] = tuple(fl)
            o['p4'] = 1
            o['pf'] = 1
            o['mt'] = (side, mt)
            out.append(o)
    return out


FALLBACK_TRIES = 600
FALLBACK_KEEP = 3


def general(ctx, st, hz, seeds):
    """general search: hinted frame options (if any) and the frame space in a fixed order, cheap closed-walk
    ranking, then free signs + open walk on the best few, each verified exactly."""
    L = ctx.roles['link']
    pool = []
    seen = set()

    def consider(opt):
        k = repr(sorted(opt.items()))
        if k in seen:
            return
        seen.add(k)
        try:
            ops, nanc = gen_ops(ctx, opt)
        except (KeyError, IndexError, ValueError, TypeError):
            return
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        if pf is None:
            return
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        pool.append(((2 * cx_cost(ops) + wc, len(terms), nanc), opt))

    for o in seeds:
        consider(o)
        for o2 in p4_variants(ctx, o):
            consider(o2)
    tries = 0
    for opt in _fallback_order(ctx):
        tries += 1
        if tries > FALLBACK_TRIES and pool:
            break
        consider(opt)
        if tries <= 64:
            for o2 in p4_variants(ctx, opt):
                consider(o2)
    pool.sort(key=lambda r: r[0])
    # free signs + open walks on the best few (p4 frames are ranked by frame cost: their closed fit is dense)
    p4s = sorted([r for r in pool if r[1].get('p4')], key=lambda r: r[0])[:1]
    short = pool[:FALLBACK_KEEP] + [r for r in p4s if r not in pool[:FALLBACK_KEEP]]
    cands = []
    for sc, opt in short:
        for r in frame_eval(ctx, opt, st, hz, effort=0, iters=1, maxdim=5)[:3]:
            cands.append(r)
    cands.sort(key=lambda r: r[0])
    for sc, d in cands:
        if checked(ctx, d, st):
            return d
    # last resort: closed walk, no free phases (the round-2 construction)
    for sc, opt in pool:
        ops, nanc = gen_ops(ctx, opt)
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        S = boundary_set(ctx, ops, nanc, st)
        funcs = wire_functions(S, ops, ctx.n_data + nanc)
        nz = [m for m, _ in terms if m]
        _, order = hk_walk(nz) if len(nz) <= 11 else greedy_walk(nz)
        d = dict(ops=ops, nanc=nanc, aph=[], terms=terms, order=order, end=0, imag=imag, S=S, funcs=funcs,
                 H=stray_solver(S, L, funcs))
        if checked(ctx, d, st):
            return d
    raise AssertionError("no valid frame")


_CACHE = {}
USE_HINTS = True


def plan(ctx):
    key = ctx.case
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    hz = hnz(np.asarray(ctx.h))
    d = None
    hints = HINTS3.get(key, []) if USE_HINTS else []
    for hint in hints:
        d = verify_hint(ctx, hint, st, hz)
        if d is not None:
            break
    if d is None:
        d = general(ctx, st, hz, [h['opt'] for h in hints])
    _CACHE[key] = d
    return d


def emit(b, ops):
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(b, n_)(a[0], a[1])
        else:
            getattr(b, n_)(*a)


def build(ctx):
    d = plan(ctx)
    b = ctx.new_builder()
    nanc = d['nanc']
    anc = b.alloc(nanc) if nanc else []
    assert list(anc) == list(range(ctx.n_data, ctx.n_data + nanc)), anc
    emit(b, assemble(ctx, d, ctx.theta))
    if nanc:
        b.free(anc)
    return b
