"""Term circuits of the loop-string-hadron encoding 'lsh' (plan 002 section 3.3, step 3.7; METHODS section 6).

Every LSH circuit is  T^dagger C_spinnet T  with a PHASE-FREE TRANSCODER T that maps a valid LSH code to the spin-network code
(`skqd.codec_dedup.DedupCodec`, link bit l at one wire, vertex bit of site s at one wire) and leaves the remaining wires at 0 (full
register; see `clear` below); C_spinnet is the committed spin-network term circuit (`fenc.terms.spinnet`, general variant).

Transcoder structure (acts per site, then one CX per link):
  site map   a reversible circuit of x, cx, rccx, ccx (no ancilla) on the 3 (corner) or 6 (interior) wires of the site that sends every
             site-valid local code (flux cap; the virtual Abelian Gauss law at an interior site) to the "flux form"
                corner    (n_l, n_i, n_o)  ->  f1 on wire 0, f2 on wire 1, v on wire 2
                interior  (l12,l2v,lv1,n_l,n_i,n_o)  ->  f2 on wire 1, f1 on wire 2, f3 on wire 3, v on wire 4, wires 0 and 5 = 0
             with f_i = flux (0 or 1) of the i-th link end and v = the DedupCodec vertex bit (n/2 when the flux parity is even, 0 when one flux
             end, iota = [N_v = 2] when three flux ends).  The circuits were found by a meet-in-the-middle search over x/cx/ccx on the valid codes
             (scratch/builder3/{search_site,mitm_interior,rccx_opt,search_phase}.py), their ccx replaced by the relative-phase Toffoli rccx
             wherever the accumulated phase over the valid codes is a diagonal Clifford (S / Z) function of the output bits; the module
             COMPUTES that function and the leftover global phase (`_profile`), removes the first by S/Sdg/Z gates and the second by the circuit's
             global phase, so that T|code> = +|spin-network code> exactly.  rccx is its own inverse, hence T^dagger is the reversed list.
  link copy  a link has a flux wire at both end sites; the spin-network bit is the flux wire of the first end site in the transcoded set, and
             one CX per link with both ends in the set (`clear=True`: all such links; or an iterable of link indices) zeroes the second copy
             ("other wires 0").  The copy MUST be cleared for every link the term changes (otherwise T^dagger sees a stale copy); the term circuits
             clear exactly the links the spin-network term can change (hop: its link; plaq: its four links; diag: none), the full transcoder of
             the tests clears all.
Term circuits transcode only the sites the spin-network term touches: diag all sites; hop (x, y) the sites x..y (the sites strictly between carry
the Jordan-Wigner parity in their link bits); plaq its four corners.  Ancillas: none in T; the n_anc of the spin-network circuit follow the data wires and
are |0> before and after key by key.  A reference preparation is X on the codeword bits (the codec is unit).
"""
from __future__ import annotations

import functools
import itertools

from qiskit import QuantumCircuit

from ..codecs import get_codec
from . import TermCircuit

# --------------------------------------------------------------------------------------------- site maps (local wires)
# gate = (name, local wires); names x, cx, rccx (controls, target), ccx
_CORNER = dict(
    n_wires=3,
    gates=[("x", (1,)), ("rccx", (1, 2, 0)), ("x", (1,)), ("cx", (0, 2)), ("cx", (2, 1)), ("rccx", (0, 1, 2))],
    flux_wires=(0, 1), v_wire=2,
)
_INTERIOR = dict(
    n_wires=6,
    gates=[("cx", (0, 2)), ("cx", (0, 1)), ("cx", (4, 5)), ("rccx", (3, 5, 0)), ("rccx", (5, 4, 3)), ("rccx", (5, 3, 4)),
           ("cx", (3, 5)), ("cx", (2, 5)), ("cx", (1, 5)), ("ccx", (1, 2, 0))],
    flux_wires=(2, 1, 3), v_wire=4,
)
_RCCX_PHASE = {(1, 1, 0): 1, (1, 0, 1): 2, (1, 1, 1): 3}      # exponent of i of Qiskit's rccx on the input (c1, c2, t), c1 = first control


def _valid_codes(kind: str):
    """[(local code as int with bit w = wire w, (f..., v))]: the site-valid local codes and their flux form (METHODS section 6)."""
    out = []
    if kind == "corner":
        for a, b, c in itertools.product((0, 1), repeat=3):                       # (n_l, n_i, n_o)
            NL, NR = a + c * (1 - b), a + b * (1 - c)
            if NL > 1 or NR > 1:
                continue
            n = b + c
            out.append((a | b << 1 | c << 2, ((NL, NR), n // 2 if NL == NR else 0)))
    else:
        for l12, l2v, lv1, a, b, c in itertools.product((0, 1), repeat=6):
            N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
            NL, NR = a + c * (1 - b), a + b * (1 - c)
            if N1 > 1 or N2 > 1 or NR > 1 or NL != Nv:
                continue
            f = (N1, N2, NR)
            n = b + c
            v = n // 2 if sum(f) % 2 == 0 else (0 if sum(f) == 1 else int(Nv == 2))
            out.append((l12 | l2v << 1 | lv1 << 2 | a << 3 | b << 4 | c << 5, (f, v)))
    return out


def _run(gates, code: int):
    """Classical simulation of a gate list on one code: (image, exponent of i accumulated by the rccx gates)."""
    s, p = code, 0
    for name, q in gates:
        if name == "x":
            s ^= 1 << q[0]
        elif name == "cx":
            s ^= ((s >> q[0]) & 1) << q[1]
        else:
            c1, c2, t = q
            if name == "rccx":
                p += _RCCX_PHASE.get(((s >> c1) & 1, (s >> c2) & 1, (s >> t) & 1), 0)
            s ^= (((s >> c1) & (s >> c2)) & 1) << t
    return s, p % 4


@functools.lru_cache(maxsize=None)
def _profile(kind: str):
    """(beta, base): the exponents (mod 4) of the S-type gates P(-beta_w pi/2) that make the rccx phases of the site map uniform over the valid
    codes, and the uniform leftover exponent (the site map's global phase is then -base pi/2).  Also checks that the map sends every valid code to its
    flux form.  Raises RuntimeError if the phases cannot be made uniform by one-qubit diagonal gates."""
    d = _CORNER if kind == "corner" else _INTERIOR
    codes = _valid_codes(kind)
    nw = d["n_wires"]
    res = []
    for code, (f, v) in codes:
        img, p = _run(d["gates"], code)
        want = v << d["v_wire"]
        for w, x in zip(d["flux_wires"], f):
            want |= x << w
        if img != want:
            raise RuntimeError(f"lsh site map {kind}: code {code:0{nw}b} -> {img:0{nw}b}, expected {want:0{nw}b}")
        res.append((img, p))
    for beta in itertools.product(range(4), repeat=nw):
        vals = {(p - sum(b * ((img >> w) & 1) for w, b in enumerate(beta))) % 4 for img, p in res}
        if len(vals) == 1:
            return beta, vals.pop()
    raise RuntimeError(f"lsh site map {kind}: rccx phases are not a one-qubit diagonal function of the output")


def _site_kind(codec, s: int) -> str:
    return "corner" if len(codec.ends[s]) == 2 else "interior"


# --------------------------------------------------------------------------------------------- the transcoder
def _plan(Lx: int, sites, clear):
    """Gate list (global LSH wires), global phase (radians) and the spin-network wire map of T on the given sites."""
    import math

    codec = get_codec("lsh", Lx)
    sites = sorted(set(range(codec.n_sites)) if sites is None else {int(s) for s in sites})
    clear_all = clear is True
    clear_set = set() if clear is False or clear is None or clear_all else {int(l) for l in clear}
    gates, phase = [], 0.0
    fwire, vwire = {}, {}
    for s in sites:
        kind, o = _site_kind(codec, s), codec.offset[s]
        d = _CORNER if kind == "corner" else _INTERIOR
        for name, q in d["gates"]:
            gates.append((name, tuple(o + w for w in q)))
        beta, base = _profile(kind)
        for w, b in enumerate(beta):
            if b % 4:
                gates.append((("sdg", "z", "s")[b % 4 - 1], (o + w,)))
        phase -= base * math.pi / 2
        for i, w in enumerate(d["flux_wires"]):
            fwire[(s, i)] = o + w
        vwire[s] = o + d["v_wire"]
    spin = {}
    link_cx = []
    nl = codec.n_links
    for l, (x, y, _d) in enumerate(codec.lat.links):
        ends = {}
        for s in (x, y):
            if s in vwire:
                for i, (ll, _r) in enumerate(codec.ends[s]):
                    if ll == l:
                        ends[s] = fwire[(s, i)]
        if not ends:
            continue
        owner = x if x in ends else y
        spin[l] = ends[owner]
        if clear_all or l in clear_set:
            for s, w in ends.items():
                if s != owner:
                    gates.append(("cx", (ends[owner], w)))
                    link_cx.append(("cx", (ends[owner], w)))
    for s, w in vwire.items():
        spin[nl + s] = w
    data = sorted(w for s in sites for w in range(codec.offset[s], codec.offset[s] + (3 if _site_kind(codec, s) == "corner" else 6)))
    return dict(gates=gates, phase=phase, spin=spin, data=data, sites=sites, link_cx=link_cx,
                site_kind={s: (_site_kind(codec, s), codec.offset[s]) for s in sites})


def _emit(qc, gates, wire_of, dagger: bool):
    for name, q in (reversed(gates) if dagger else gates):
        qs = [wire_of[w] for w in q]
        if name == "x":
            qc.x(*qs)
        elif name == "z":
            qc.z(*qs)
        elif name == "s":
            (qc.sdg if dagger else qc.s)(*qs)
        elif name == "sdg":
            (qc.s if dagger else qc.sdg)(*qs)
        elif name == "cx":
            qc.cx(*qs)
        elif name == "ccx":
            qc.ccx(*qs)
        elif name == "rccx":
            qc.rccx(*qs)                     # self-inverse
        else:
            raise ValueError(name)


def transcoder(Lx: int, sites=None, clear=True, dagger: bool = False) -> TermCircuit:
    """T (or T^dagger) on the LSH wires of `sites` (None = all sites): data wires = those LSH wires (sorted); no ancilla.
    meta['spin_wire'] = {spin-network qubit (link l -> l, vertex s -> N_l + s): LSH register wire holding it after T}.
    With clear=True the second copy of the flux of every link with both ends in `sites` is zeroed by a CX."""
    p = _plan(int(Lx), sites, clear)
    wire_of = {w: i for i, w in enumerate(p["data"])}
    qc = QuantumCircuit(len(p["data"]))
    _emit(qc, p["gates"], wire_of, bool(dagger))
    qc.global_phase = -p["phase"] if dagger else p["phase"]
    return TermCircuit(circuit=qc, qubits=list(p["data"]), n_anc=0,
                       meta={"encoding": "lsh", "kind": "transcoder_dagger" if dagger else "transcoder", "sites": list(p["sites"]),
                             "clear": clear if isinstance(clear, bool) else sorted(int(l) for l in clear), "spin_wire": dict(p["spin"]),
                             "construction": "per-site flux-form map (x, cx, rccx, ccx) + link-copy CX"})


# --------------------------------------------------------------------------------------------- site maps as data (M7, plan 004)
SITE_WIRES = {"corner": 3, "interior": 6}


def _map_wires(site_maps):
    return [(SITE_WIRES[kind], qc) for kind, qc in site_maps.items()]


def site_map_targets(kind: str):
    """[(valid local code, flux-form code)]: the permutation a site map must realise on the valid codes (METHODS section 6): integer = bit w is wire w."""
    d = _CORNER if kind == "corner" else _INTERIOR
    out = []
    for code, (f, v) in _valid_codes(kind):
        want = v << d["v_wire"]
        for w, x in zip(d["flux_wires"], f):
            want |= x << w
        out.append((int(code), int(want)))
    return out


def site_map_circuit(kind: str) -> QuantumCircuit:
    """The production site map of `kind` ("corner": 3 wires, "interior": 6) as a stand-alone circuit on its own wires (the gates, the S / Z phase
    gates and the global phase of `_plan`, so that it maps every valid code to +|flux form>)."""
    import math

    d = _CORNER if kind == "corner" else _INTERIOR
    qc = QuantumCircuit(d["n_wires"])
    wire_of = {w: w for w in range(d["n_wires"])}
    gates = list(d["gates"])
    beta, base = _profile(kind)
    for w, b in enumerate(beta):
        if b % 4:
            gates.append((("sdg", "z", "s")[b % 4 - 1], (w,)))
    _emit(qc, gates, wire_of, False)
    qc.global_phase = -base * math.pi / 2
    return qc


def _emit_site_maps(qc, p, site_maps, wire_of, k, dagger: bool):
    """T (or T^dagger) of the plan `p` with the circuits `site_maps` as site maps (ancillas on the wires after the k data wires, clean before and
    after each map).  T: every site map, then the link-copy CX; T^dagger: the CX in reverse, then the inverse site maps."""
    def maps(inverse):
        for s in (reversed(p["sites"]) if inverse else p["sites"]):
            kind, o = p["site_kind"][s]
            sm = site_maps[kind]
            nw = SITE_WIRES[kind]
            if sm.num_qubits < nw:
                raise ValueError(f"site map {kind!r} has {sm.num_qubits} wires, needs at least {nw}")
            qc.compose(sm.inverse() if inverse else sm, qubits=[wire_of[o + w] for w in range(nw)] + list(range(k, k + sm.num_qubits - nw)),
                       inplace=True)

    if not dagger:
        maps(False)
        for name, q in p["link_cx"]:
            qc.cx(*[wire_of[w] for w in q])
    else:
        for name, q in reversed(p["link_cx"]):
            qc.cx(*[wire_of[w] for w in q])
        maps(True)


def transcoder_from_site_maps(Lx: int, site_maps, sites=None, clear=True, dagger: bool = False) -> TermCircuit:
    """Like `transcoder`, with the circuits `site_maps` ({"corner": ..., "interior": ...}, wires 0..n-1 of the site and clean ancillas after) as
    site maps.  Data wires = the LSH wires of `sites` (sorted); n_anc = the most ancillas any site map needs."""
    p = _plan(int(Lx), sites, clear)
    wire_of = {w: i for i, w in enumerate(p["data"])}
    k = len(p["data"])
    n_anc = max([0] + [qc_.num_qubits - nw for nw, qc_ in _map_wires(site_maps)])
    qc = QuantumCircuit(k + n_anc)
    _emit_site_maps(qc, p, site_maps, wire_of, k, bool(dagger))
    return TermCircuit(circuit=qc, qubits=list(p["data"]), n_anc=n_anc,
                       meta={"encoding": "lsh", "kind": "transcoder_dagger" if dagger else "transcoder", "sites": list(p["sites"]),
                             "spin_wire": dict(p["spin"]), "construction": "site maps supplied (M7 program) + link-copy CX"})


def _term_sites(codec, kind: str, index: int):
    lat = codec.lat
    if kind == "diag":
        return list(range(codec.n_sites))
    if kind == "hop":
        x, y, _ = lat.links[int(index)]
        return list(range(x, y + 1))
    if kind == "plaq":
        pl = lat.plaquettes[int(index)]
        return sorted(pl[c] for c in ("c00", "c10", "c11", "c01"))
    raise ValueError(kind)


def _changed_links(codec, kind: str, index: int):
    """Links whose flux the term can change (their second copy must be cleared)."""
    if kind == "diag":
        return []
    if kind == "hop":
        return [int(index)]
    pl = codec.lat.plaquettes[int(index)]
    return [int(pl[k]) for k in "brtl"]


def _wrap(Lx: int, sp: TermCircuit, sites, clear, meta: dict, site_maps=None) -> TermCircuit:
    """T^dagger C T for the spin-network TermCircuit `sp`, T on `sites` with the link-copy CX of the links in `clear`.  `site_maps` (M7,
    plan 004): None = the production site maps; else {"corner": QuantumCircuit on 3 wires + ancillas, "interior": ... on 6 + ancillas} that
    replace them (T^dagger is the inverse circuit of each; the link-copy CX are unchanged)."""
    codec = get_codec("lsh", Lx)
    p = _plan(int(Lx), sites, clear)
    nl = codec.n_links
    for l in clear:
        x, y, _d = codec.lat.links[l]
        if x not in p["sites"] or y not in p["sites"]:
            raise AssertionError(f"changed link {l} has an end outside the transcoded sites {p['sites']}: its second copy would go stale")
    for q in sp.qubits:
        if q not in p["spin"]:
            raise AssertionError(f"spin-network qubit {q} ({'link' if q < nl else 'vertex'}) of the term is not covered by the transcoded sites {p['sites']}")
    wire_of = {w: i for i, w in enumerate(p["data"])}
    k = len(p["data"])
    n_anc = sp.n_anc if site_maps is None else max([sp.n_anc] + [qc_.num_qubits - nw for nw, qc_ in _map_wires(site_maps)])
    qc = QuantumCircuit(k + n_anc)
    if site_maps is None:
        _emit(qc, p["gates"], wire_of, False)
        qc.global_phase += p["phase"]
    else:
        _emit_site_maps(qc, p, site_maps, wire_of, k, False)
    qc.compose(sp.circuit, qubits=[wire_of[p["spin"][q]] for q in sp.qubits] + list(range(k, k + sp.n_anc)), inplace=True)
    if site_maps is None:
        _emit(qc, p["gates"], wire_of, True)
        qc.global_phase -= p["phase"]
    else:
        _emit_site_maps(qc, p, site_maps, wire_of, k, True)
    meta = dict(meta, encoding="lsh", transcoded_sites=list(p["sites"]), inner=dict(sp.meta),
                construction="T^dagger C_spinnet T (T: per-site flux-form maps + CX clearing the second copy of each changed link)"
                + ("" if site_maps is None else "; site maps supplied (M7 program)"))
    return TermCircuit(circuit=qc, qubits=list(p["data"]), n_anc=n_anc, meta=meta)


def build_term(Lx, kind, index, theta, g2, m=None, variant="general", site_maps=None):
    """variant "general": T^dagger C_spinnet(general) T.  `site_maps` (M7, plan 004): replace the production site maps of T by the given circuits
    (see `_wrap`).  variant "compressed", kind "plaq": T^dagger C_spinnet(compressed) T, a
    DERIVED row (plan 003 section 3.1: su2qc-encoding has no LSH archive entry): the same transcoder around the compressed
    spin-network plaquette of `fenc.terms.spinnet`; meta["derived"] is True, meta["archive_id"] is None; meta["inner"] is the
    spin-network term's meta (its inner_span / inner_wires index the spin-network circuit, not this one).  Compressed diag / hop:
    the general circuit gate for gate with meta["variant"] = "compressed" (plan 003 step 4.5).  "m7": `fenc.terms.m7.lsh_term` (loop programs where cheaper)."""
    if variant == "compressed" and kind != "plaq":
        # the compressed variant changes the plaquette only (plan 003 step 4.5): the general circuit, gate for gate
        tc = build_term(Lx, kind, index, theta, g2, m, "general", site_maps)
        tc.meta["variant"] = "compressed"
        return tc
    if variant == "m7":
        from . import m7

        if site_maps is not None:
            raise ValueError("variant 'm7' takes its site maps from the loop archive (fenc.terms.m7); site_maps= is for the evaluator's variant 'compressed'")
        return m7.lsh_term(Lx, kind, index, theta, g2, m)
    if variant not in ("general", "compressed"):
        raise ValueError(f"unknown lsh variant {variant!r}; use 'general', 'compressed' or 'm7'")
    from . import build_term as _build

    Lx = int(Lx)
    sp = _build("spinnet", Lx, kind, index, theta, g2, m, variant)
    codec = get_codec("lsh", Lx)
    meta = {"kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2), "m": sp.meta.get("m"), "variant": variant}
    if variant == "compressed":
        meta.update({"derived": True, "archive_id": None, "derived_from": "spinnet compressed plaquette " + str(sp.meta.get("archive_id"))})
    return _wrap(Lx, sp, _term_sites(codec, kind, index), _changed_links(codec, kind, index), meta, site_maps)


def build_prepare(Lx, basis_index):
    """|0...0> -> |enc(basis state)>: X on the codeword bits of the LSH register (unit codec, no transcoder needed)."""
    codec = get_codec("lsh", Lx)
    keys, _amps = codec.encode(int(basis_index))
    key = int(keys[0])
    n = codec.n_qubits
    qc = QuantumCircuit(n)
    for q in range(n):
        if (key >> q) & 1:
            qc.x(q)
    return TermCircuit(circuit=qc, qubits=list(range(n)), n_anc=0,
                       meta={"encoding": "lsh", "kind": "prepare", "basis_index": int(basis_index),
                             "construction": "X on the codeword bits"})


def build_step(Lx, theta, g2, m=None, variant="general"):
    """[T, spin-network terms on the transcoded wires (group order), T^dagger]: the transcoder once at each end.  T is the full-register
    transcoder with every link copy cleared; a spin-network term keeps its own ancillas; its data qubits are the LSH wires that hold the
    spin-network bits after T (`transcoder(...).meta['spin_wire']`)."""
    from . import _plain_step

    if variant == "m7":
        from . import m7

        return m7.lsh_step(Lx, theta, g2, m)
    if variant not in ("general", "compressed"):
        raise ValueError(f"unknown lsh step variant {variant!r}; use 'general', 'compressed' or 'm7'")
    Lx = int(Lx)
    T = transcoder(Lx, None, True, False)
    Td = transcoder(Lx, None, True, True)
    sw = T.meta["spin_wire"]
    T.meta["variant"] = variant
    Td.meta["variant"] = variant
    T.meta["step_construction"] = "transcoder once at the start"
    Td.meta["step_construction"] = "transcoder^dagger once at the end"
    mid = []
    for tc in _plain_step("spinnet", Lx, theta, g2, m, variant):
        # for the compressed plaquette the meta keys inner_span / inner_wires keep indexing THIS circuit (the spin-network one, which
        # is used unchanged between T and T^dagger); they are not shifted
        meta = dict(tc.meta, encoding="lsh", step_construction="spin-network term on the transcoded wires",
                    construction="C_spinnet between T and T^dagger of the step: " + str(tc.meta.get("construction")))
        if variant == "compressed" and tc.meta.get("kind") == "plaq":
            meta.update(derived=True, archive_id=None, derived_from="spinnet compressed plaquette " + str(tc.meta.get("archive_id")))
        mid.append(TermCircuit(circuit=tc.circuit, qubits=[sw[q] for q in tc.qubits], n_anc=tc.n_anc, meta=meta))
    return [T] + mid + [Td]
