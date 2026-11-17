"""Tester 018: counts per step (fenc.counts.logical), lsh = spinnet + 2 T, order/group checks, wire widths."""
import json, pathlib, subprocess, sys
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, counts
from fenc.terms import build_step, build_term, term_sequence
import scipy.sparse as sp
EXPECT = {"twelve": {2: 2486, 3: 4428, 4: 6370}, "spinnet": {2: 298, 3: 1756, 4: 4370}, "lsh": {2: 370, 3: 1918, 4: 4622}}
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "theta": 0.3, "g2": 4.0, "counts": {}, "groups": {}, "wires": {}}
for Lx in (2, 3, 4):
    cx = {}
    for name in EXPECT:
        st = build_step(name, Lx, 0.3, 4.0)
        cx[name] = [counts.logical(t.circuit)["cx"] for t in st]
        wires = max(t.circuit.num_qubits for t in st)
        out["wires"][f"{name}{Lx}"] = wires
        tot = sum(cx[name])
        out["counts"][f"{name}{Lx}"] = dict(total=tot, expected=EXPECT[name][Lx], per_term=cx[name])
        print(name, Lx, tot, "expected", EXPECT[name][Lx], "max wires", wires, "OK" if tot == EXPECT[name][Lx] and wires <= 62 else "MISMATCH")
    T = counts.logical(build_step("lsh", Lx, 0.3, 4.0)[0].circuit)["cx"]; Td = cx["lsh"][-1]
    print(f"   lsh {sum(cx['lsh'])} == spinnet {sum(cx['spinnet'])} + 2*T {T}={sum(cx['spinnet'])+2*T}; T={T}, Tdag={Td}; mid terms equal spinnet terms: {cx['lsh'][1:-1]==cx['spinnet']}")
    out["counts"][f"lsh_identity{Lx}"] = dict(lsh=sum(cx["lsh"]), spinnet=sum(cx["spinnet"]), T=T, Tdag=Td, holds=sum(cx["lsh"]) == sum(cx["spinnet"]) + 2 * T and T == Td)
    # group = one link / plaquette
    M = ks.model(Lx); names = ks.group_names(Lx); G = ks.groups(Lx, 4.0, 0.75)
    nl, npq = M.lat.n_links, len(M.lat.plaquettes)
    exp_names = ["diag"] + [f"hop{l}" for l in range(nl)] + [f"plaq{p}" for p in range(npq)]
    t = M.terms
    ok = names == exp_names and len(G) == len(names)
    dev = []
    for l in range(nl): dev.append(abs(G[1 + l] - t.hop[l]).max())
    for p in range(npq): dev.append(abs(G[1 + nl + p] - (-t.plaq[p] / 8.0)).max())
    dev.append(abs(G[0] - (0.75 * t.mass + 2.0 * t.electric)).max())
    seq = term_sequence(Lx)
    seq_ok = seq == [("diag", 0)] + [("hop", l) for l in range(nl)] + [("plaq", p) for p in range(npq)]
    # each hop is a single link: nonzero hop group differs from every other
    print(f"   2x{Lx}: n_groups {len(names)} = 1+{nl}+{npq}; names order ok {ok}; term_sequence ok {seq_ok}; max |group - package term| {max(dev):.1e}")
    out["groups"][f"2x{Lx}"] = dict(n=len(names), names_ok=ok, seq_ok=seq_ok, max_dev=float(max(dev)))
(STUDY / "scratch/tester/018/step_018_counts.json").write_text(json.dumps(out, indent=1))
