"""Prototype (plan 003 M7, research 002 section c): structure and present cost of the hopping targets.
  spinnet-hop: per link of the three lattices -- support size, number of local codewords, connected components of the local
               generator (size histogram), distinct |couplings|, CX / rotations / T(1e-6) of the production circuit;
  twelve-hop : the 7-wire core for eta = i, +1, -1 -- CX / rotations / fixed T / T(1e-6) / wires;
  lsh        : transcoder site maps (CX per corner / interior site) and the diagonal term through the transcoder.
Production code only (src/fenc); nothing is built here.  -> proto_m7_structure.json"""
import json, sys, pathlib, collections
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
import numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as csgraph
import fenc
from fenc import counts, ks
from fenc.codecs import get_codec
from fenc.terms import build_term
from skqd.circuits_ir import localize

TH = 0.37
out = {"theta": TH, "spinnet": {}, "twelve": {}, "lsh": {}}
for Lx in (2, 3, 4):
    M = ks.model(Lx); codec = get_codec("spinnet", Lx); ends = M.lat.ends()
    for l in range(M.lat.n_links):
        sup = sorted(int(q) for q in codec.dedup.support("hop", l))
        states, h, _ = localize(M, M.terms.hop[l], sup, codec=codec.dedup)
        h = np.asarray(h)
        A = np.abs(h) > 1e-12; np.fill_diagonal(A, False)
        nc, lab = csgraph.connected_components(sp.csr_matrix(A), directed=False)
        sizes = collections.Counter(np.bincount(lab).tolist())
        mags = sorted({round(float(abs(v)), 6) for v in h[A]})
        tc = build_term("spinnet", Lx, "hop", l, TH, 4.0)
        lg = counts.logical(tc.circuit)
        x, y, d = M.lat.links[l]
        row = dict(x=int(x), y=int(y), dir=d, valence=[len(ends[x]), len(ends[y])], between=list(range(x + 1, y)), n_wires=len(sup),
                   n_states=len(states), components={int(k): int(v) for k, v in sorted(sizes.items())}, couplings=mags,
                   spectrum=sorted({round(float(e), 6) for e in np.linalg.eigvalsh(h)}),
                   cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], t_1e6=counts.t_count(tc.circuit), depth=lg["depth"])
        out["spinnet"][f"2x{Lx}-hop{l}"] = row
        print(f"spinnet 2x{Lx} hop{l} ({d}, sites {x}->{y}, valence {row['valence']}, between {row['between']}): wires {len(sup)} states {len(states)} "
              f"components {row['components']} |couplings| {mags} CX {lg['cx']} rot {lg['n_rot']} T1e-6 {row['t_1e6']}", flush=True)
from fenc.terms.twelve_hop_structured import hop_core
for name, eta in (("i", 1j), ("+1", 1.0), ("-1", -1.0)):
    qc = hop_core(eta, TH); lg = counts.logical(qc)
    out["twelve"][f"eta={name}"] = dict(cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], t_1e6=counts.t_count(qc), depth=lg["depth"], wires=qc.num_qubits)
    print("twelve hop core eta", name, out["twelve"][f"eta={name}"], flush=True)
for Lx in (2, 3, 4):
    M = ks.model(Lx)
    tc = build_term("twelve", Lx, "hop", 0, TH, 4.0); lg0 = counts.logical(tc.circuit)
    xl = next(l for l, (_, _, d) in enumerate(M.lat.links) if d == "x"); yl = next(l for l, (_, _, d) in enumerate(M.lat.links) if d == "y")
    out["twelve"][f"2x{Lx}"] = {d: counts.logical(build_term("twelve", Lx, "hop", l, TH, 4.0).circuit)["cx"] for d, l in (("x", xl), ("y", yl))}
    from fenc.terms import lsh
    T = lsh.transcoder(Lx); d = build_term("lsh", Lx, "diag", 0, TH, 4.0); ds = build_term("spinnet", Lx, "diag", 0, TH, 4.0)
    out["lsh"][f"2x{Lx}"] = dict(transcoder_cx=counts.logical(T.circuit)["cx"], diag_cx=counts.logical(d.circuit)["cx"], diag_spinnet_cx=counts.logical(ds.circuit)["cx"],
                                 n_sites=M.lat.n_sites, n_links=M.lat.n_links)
    print(f"2x{Lx}: twelve hop CX x/y {out['twelve'][f'2x{Lx}']}; lsh {out['lsh'][f'2x{Lx}']}", flush=True)
json.dump(out, open(HERE / "proto_m7_structure.json", "w"), indent=1)
