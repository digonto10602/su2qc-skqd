

# ------------------------------------------------------------------ memo (verified hints) and fallback search
def _lab(ctx, cfg):
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, cfg)
    lab = label_map(ctx, ends, {t: w for t, w in fw.items() if w is not None})
    return lab


def cfg_from_entry(ctx, entry):
    """memo entry (lm, orient, pol, tgt labels, variant, m = (prod tags, lin labels)) -> cfg in wires."""
    lm, orient, pol, tgt_l, vi, (prods, lins_l) = entry[:6]
    ends = ends_info(ctx)
    lab0 = label_map(ctx, ends)
    inv0 = {v: k for k, v in lab0.items() if k < ctx.n_data}
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    if set(orient) != set(tags3) or any(t not in norot for t in list(pol) + list(tgt_l)):
        return None
    if any(x not in inv0 for x in list(tgt_l.values()) + list(lins_l)) or any(t not in tags3 for t in prods):
        return None
    return dict(lm=tuple(lm), orient=dict(orient), pol={k: (v if v == 'P' else tuple(v)) for k, v in pol.items()},
                tgt={k: inv0[x] for k, x in tgt_l.items()}, vi=vi,
                m=(tuple(prods), tuple(inv0[x] for x in lins_l)))


def _try_memo(ctx, st, h):
    ends = ends_info(ctx)
    sig = signature(ctx, ends, label_map(ctx, ends))
    cands = []
    for entry in MEMO.get(sig, []):
        cfg = cfg_from_entry(ctx, entry)
        if cfg is None:
            continue
        lab = _lab(ctx, cfg)
        inv = {v: k for k, v in lab.items()}
        sup_l = entry[6]
        if any(x not in inv for s in sup_l for x in s.split('+') if x):
            continue
        p = frame_eval(ctx, cfg, st, h, sup_labels=(sup_l, inv))
        if p is not None:
            cands.append(p)
    cands.sort(key=lambda p: p['cost'])
    for p in cands:
        if verify(ctx, p, st, h):
            return p
    return None


def _search(ctx, st, h):
    """general fallback (bounded): path mode at intertwiner-free 3-valent ends (else a clean literal flag),
    L' from the x end first, four core variants, sign multipliers from the end products; light Walsh fits.
    Widens to the other L' choice, the other variants and finally every core variant only if nothing fits."""
    ends = ends_info(ctx)
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    ms = [((), ())] + [((t,), ()) for t in tags3]
    pols = [('P',) * len(norot), ((0, 0),) * len(norot)] if norot else [()]
    pref = (337, 436, 438, 99) if ends else VARIANTS_2
    rest = tuple(v for v in VARIANTS_3 if v not in pref) if ends else ()
    for lms, vis in (((('x', 'y'),), pref), ((('y', 'x'),), pref), ((('x', 'y'), ('y', 'x')), rest)):
        best = None
        for pol in pols:
            for lm in lms:
                if pol and pol[0] == 'P' and lm[0] not in norot:
                    continue
                for vi in vis:
                    cfg = dict(lm=lm, orient={t: 0 for t in tags3}, pol=dict(zip(norot, pol)), tgt={}, vi=vi,
                               m=((), ()))
                    p = frame_eval(ctx, cfg, st, h, light=True, ms=ms)
                    if p is not None and (best is None or p['cost'] < best['cost']):
                        best = p
            if best is not None and verify(ctx, best, st, h):
                return best
            best = None
    for vi in range(len(core_variants(ctx, 0))):
        cfg = dict(lm=('x', 'y'), orient={t: 0 for t in tags3}, pol={}, tgt={}, vi=vi, m=((), ()))
        p = frame_eval(ctx, cfg, st, h, light=True)
        if p is not None and verify(ctx, p, st, h):
            return p
    raise RuntimeError('no frame variant gives the link-pivot form')


def plan(ctx):
    key = (ctx.task, ctx.case)
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    p = _try_memo(ctx, st, h) if USE_MEMO else None
    if p is None:
        p = _search(ctx, st, h)
    _CACHE[key] = p
    return p


def build(ctx):
    p = plan(ctx)
    ops = plan_ops(ctx, p, float(ctx.theta))
    b = ctx.new_builder()
    n = ctx.n_data
    nanc = p['nanc']
    anc = b.alloc(nanc) if nanc else []
    wmap = list(range(n)) + list(anc)
    for op in ops:
        n_ = op[0]
        if n_ == 'rz':
            b.rz(op[2], wmap[op[1]])
        elif n_ in ('cx', 'cz', 'ch'):
            getattr(b, n_)(wmap[op[1]], wmap[op[2]])
        else:
            getattr(b, n_)(wmap[op[1]])
    if nanc:
        b.free(anc)
    return b
