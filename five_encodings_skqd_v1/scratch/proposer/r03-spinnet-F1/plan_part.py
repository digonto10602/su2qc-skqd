

# ------------------------------------------------------------------ plan and build
def frame_eval(ctx, opt, st, hz, effort=1, sg_only=None, sup=None):
    """all (cost, data) candidates of one frame option over its free sign options."""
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
    sgs = sign_options(ctx, ops, nanc, st, hz, funcs)
    out = []
    fcx = 2 * cx_cost(ops)
    for si, aph in enumerate(sgs):
        if sg_only is not None and si != sg_only:
            continue
        ops2 = frame_with_phases(ops, aph)
        pf = pivot_fixed(run(start(st), ops2), L, ntot, hz, len(st))
        if pf is None:
            continue
        fixed, rest_, imag = pf
        if sup is not None:
            terms = fit_support(fixed, rest_, sup)
            if terms is None:
                continue
            wc, order, end = open_walk([m for m, _ in terms], ends)
        else:
            wc, terms, order, end = walsh_open(fixed, rest_, ends, effort)
        out.append(((fcx + wc, len(terms), nanc), dict(opt=opt, si=si, ops=ops, nanc=nanc, aph=aph, terms=terms,
                                                         order=order, end=end, imag=imag, S=S, funcs=funcs, H=H)))
    return out


def assemble(ctx, d, theta):
    L = ctx.roles['link']
    bph = stray_phases(d['H'], d['S'], L, d['funcs'], d['end'])
    if bph is None:
        return None
    w = frame_with_phases(d['ops'], d['aph'])
    wi = frame_inverse(d['ops'], d['aph'], bph)
    return w + r_ops_open(L, d['terms'], d['imag'], theta, d['order'], d['end']) + wi
