"""Prototype of plan 003 M4: variant "compressed" (su2qc archive plaquette circuits on the ladder).  NOT production code."""
from __future__ import annotations

import pathlib

OVERLAY = pathlib.Path(__file__).resolve().parent / "terms_overlay"


def twelve_plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r05-F4-005", outer="none"):
    from . import ks
    from .codecs import get_codec
    from .terms import TermCircuit, archive

    codec = get_codec("twelve", Lx)
    lat = codec.lat
    pl = lat.plaquettes[int(index)]
    e = archive.entry("twelve", entry_id)
    qc, nd, no = archive.program_circuit("twelve", entry_id, 0.0, float(theta) / (2.0 * float(g2)))
    data = [3 * pl[k] + i for k in "brtl" for i in range(3)]
    meta = {"encoding": "twelve", "kind": "plaq", "index": int(index), "theta": float(theta), "g2": float(g2),
            "m": ks._mass(g2, m), "variant": "compressed", "archive_id": entry_id, "program_sha256": e["program_sha256"],
            "outer": outer, "construction": f"su2qc archive {entry_id} at (alpha, beta) = (0, theta/2g^2), outer={outer}"}
    if outer == "none":
        c, n_anc = archive.strip_outer(qc, nd, no)
        return TermCircuit(circuit=c, qubits=data, n_anc=n_anc, meta=meta)
    if outer == "zero":
        return TermCircuit(circuit=qc, qubits=data, n_anc=qc.num_qubits - nd, meta=meta)
    if outer == "gauss":
        # the program reads j(o0)^j(o1) (corner c00) and j(o4)^j(o5) (corner c11); outer link k has q_j on wire 13 + 2k.
        # Ladder: that parity is  n_{x,0} ^ n_{x,1} ^ j_third  at the vertex (Gauss law).
        extra, omap = [], {}
        for corner, (wa, wb) in (("c00", (13, 15)), ("c11", (21, 23))):
            s = pl[corner]
            third = [l for l, _ in lat.ends()[s] if l not in (pl["b"], pl["r"], pl["t"], pl["l"])]
            src = [codec.mode0 + 2 * s, codec.mode0 + 2 * s + 1] + [3 * l + 2 for l in third]
            idx = []
            for q in src:
                if q not in extra:
                    extra.append(q)
                idx.append(extra.index(q))
            omap[wa] = idx[:1]
            omap[wb] = idx[1:]
        c, n_anc = archive.strip_outer(qc, nd, no, omap, len(extra))
        return TermCircuit(circuit=c, qubits=data + extra, n_anc=n_anc, meta=meta)
    raise ValueError(outer)


def spinnet_plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r02-F1-002"):
    from . import ks
    from .terms import archive
    from .terms.spinnet_wrap import Layout, build_wrapped, wrapper_fragment

    e = archive.entry("spinnet", entry_id)
    qc, nd, no = archive.program_circuit("spinnet", entry_id, 0.0, -float(theta) / (2.0 * float(g2)))
    inner, n_anc = archive.strip_outer(qc, nd, no)
    tc = build_wrapped(int(Lx), int(index), float(theta), float(g2), inner=(inner, list(range(nd)), list(range(nd, nd + n_anc))))
    lay = Layout(int(Lx), int(index), n_anc)
    n_fwd = len(wrapper_fragment(lay).data)
    wires = [lay.wire[lay.w["plinks"][i]] for i in range(4)] + [lay.cb[i] for i in range(4)] + [lay.anc0 + a for a in range(n_anc)]
    tc.meta.update(m=ks._mass(g2, m), variant="compressed", archive_id=entry_id, program_sha256=e["program_sha256"],
                   inner_span=[n_fwd, n_fwd + len(inner.data)], inner_wires=wires,
                   construction=f"wrapped su2qc archive {entry_id} at (alpha, beta) = (0, -theta/2g^2)")
    return tc


def install():
    import fenc.terms as T

    if str(OVERLAY) not in T.__path__:
        T.__path__.insert(0, str(OVERLAY))
    from fenc.terms import TermCircuit, lsh, spinnet, twelve

    if getattr(twelve, "_proto_m4", False):
        return
    twelve._proto_m4 = True
    o12, osn, olsh, olsh_step = twelve.build_term, spinnet.build_term, lsh.build_term, lsh.build_step

    def _m7(tc):
        tc.meta["variant"] = "m7"
        tc.meta["m7"] = None
        return tc

    def _relabel(tc):
        tc.meta["variant"] = "compressed"
        return tc

    def b12(Lx, kind, index, theta, g2, m=None, variant="general", hop_construction=None):
        if variant == "general":
            return o12(Lx, kind, index, theta, g2, m, variant, hop_construction)
        if variant == "m7":
            return _m7(b12(Lx, kind, index, theta, g2, m, "compressed", hop_construction))
        if variant != "compressed":
            raise ValueError(variant)
        if kind != "plaq":
            return _relabel(o12(Lx, kind, index, theta, g2, m, "general", hop_construction))
        return twelve_plaquette_archive(Lx, index, theta, g2, m)

    def bsn(Lx, kind, index, theta, g2, m=None, variant="general"):
        if variant == "general":
            return osn(Lx, kind, index, theta, g2, m, variant)
        if variant == "m7":
            return _m7(bsn(Lx, kind, index, theta, g2, m, "compressed"))
        if variant != "compressed":
            raise ValueError(variant)
        if kind != "plaq":
            return _relabel(osn(Lx, kind, index, theta, g2, m, "general"))
        return spinnet_plaquette_archive(Lx, index, theta, g2, m)

    def blsh(Lx, kind, index, theta, g2, m=None, variant="general"):
        if variant == "general":
            return olsh(Lx, kind, index, theta, g2, m, variant)
        if variant == "m7":
            return _m7(blsh(Lx, kind, index, theta, g2, m, "compressed"))
        if variant != "compressed":
            raise ValueError(variant)
        from fenc.codecs import get_codec

        Lx = int(Lx)
        sp = bsn(Lx, kind, index, theta, g2, m, "compressed")
        codec = get_codec("lsh", Lx)
        meta = {"kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2), "m": sp.meta.get("m"),
                "variant": "compressed", "archive_id": None, "derived": True, "derived_from": sp.meta.get("archive_id")}
        tc = lsh._wrap(Lx, sp, lsh._term_sites(codec, kind, index), lsh._changed_links(codec, kind, index), meta)
        tc.meta["construction"] = "derived, not an archive entry: " + tc.meta["construction"]
        return tc

    def blsh_step(Lx, theta, g2, m=None, variant="general"):
        if variant == "general":
            return olsh_step(Lx, theta, g2, m, variant)
        Lx = int(Lx)
        Tf = lsh.transcoder(Lx, None, True, False)
        Td = lsh.transcoder(Lx, None, True, True)
        sw = Tf.meta["spin_wire"]
        mid = []
        for tc in T._plain_step("spinnet", Lx, theta, g2, m, variant):
            mid.append(TermCircuit(circuit=tc.circuit, qubits=[sw[q] for q in tc.qubits], n_anc=tc.n_anc,
                                   meta=dict(tc.meta, encoding="lsh")))
        return [Tf] + mid + [Td]

    twelve.build_term, spinnet.build_term, lsh.build_term, lsh.build_step = b12, bsn, blsh, blsh_step
    twelve.plaquette_archive = twelve_plaquette_archive
