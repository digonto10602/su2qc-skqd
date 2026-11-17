"""Tester 017 item 3: CX identity  CX(lsh term) = CX(spinnet term) + 2 CX(T(touched sites, changed links)) for every term at 2x2, 2x3, 2x4, with the touched
sites and changed links derived HERE from the lattice (not from the builder's meta); T per corner / interior; full T; gate set; wires; no unitary/mcx>=3."""
import json, pathlib, sys, subprocess
STUDY = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, counts
from fenc.codecs import get_codec
from fenc.terms import build_term, lsh
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "rows": [], "T": []}
allops = set(); bad = 0
for Lx in (2, 3, 4):
    cl = get_codec("lsh", Lx); lat = cl.lat
    corners = [s for s in range(cl.n_sites) if len(cl.ends[s]) == 2]; interiors = [s for s in range(cl.n_sites) if len(cl.ends[s]) == 3]
    tc_ = counts.logical(lsh.transcoder(Lx, sites=[corners[0]], clear=False).circuit)["cx"]
    ti_ = counts.logical(lsh.transcoder(Lx, sites=[interiors[0]], clear=False).circuit)["cx"] if interiors else None
    Tfull = counts.logical(lsh.transcoder(Lx).circuit)["cx"]
    nl = lat.n_links
    expected_full = 8 * len(corners) + 21 * len(interiors) + nl     # own composition rule: per-site + one CX per link
    out["T"].append(dict(Lx=Lx, T_corner=tc_, T_interior=ti_, T_full=Tfull, n_corner=len(corners), n_interior=len(interiors), n_links=nl, composition=expected_full))
    print(f"2x{Lx}: T corner={tc_} interior={ti_} full={Tfull} (8*{len(corners)}+21*{len(interiors)}+{nl}={expected_full}) qubits={cl.n_qubits}")
    tot = {"lsh": 0, "spin": 0}
    for name in ks.group_names(Lx):
        kind, idx = ("diag", 0) if name == "diag" else (("hop", int(name[3:])) if name.startswith("hop") else ("plaq", int(name[4:])))
        if kind == "diag": sites, clear = list(range(cl.n_sites)), []
        elif kind == "hop":
            x, y, _ = lat.links[idx]; sites, clear = list(range(x, y + 1)), [idx]
        else:
            pl = lat.plaquettes[idx]; sites = sorted(pl[c] for c in ("c00", "c10", "c11", "c01")); clear = [pl[k] for k in "brtl"]
        a = build_term("lsh", Lx, kind, idx, 0.37, 4.0, 0.75); b = build_term("spinnet", Lx, kind, idx, 0.37, 4.0, 0.75)
        T = lsh.transcoder(Lx, sites=sites, clear=clear)
        ca, cb, cT = counts.logical(a.circuit), counts.logical(b.circuit), counts.logical(T.circuit)
        ok = ca["cx"] == cb["cx"] + 2 * cT["cx"]
        ops = set(a.circuit.count_ops()); allops |= ops
        mcx = [k for k in ops if k.startswith("mcx") or k == "unitary"]
        nctrl_bad = [k for k in ops if k not in {"x","z","s","sdg","h","p","cp","cx","ccx","rccx","cz","cry","ry","rz","t","tdg"}]
        r = dict(Lx=Lx, term=name, cx_lsh=ca["cx"], cx_spin=cb["cx"], cx_T=cT["cx"], identity_ok=bool(ok), wires=a.circuit.num_qubits, n_anc=a.n_anc, n_sites_T=len(sites),
                 meta_sites_match=a.meta["transcoded_sites"] == sites, n_rot_lsh=ca["n_rot"], n_rot_spin=cb["n_rot"], ops=sorted(ops), forbidden=mcx + nctrl_bad)
        bad += (not ok) + len(r["forbidden"]) + (a.circuit.num_qubits > 62) + (not r["meta_sites_match"]) + (ca["n_rot"] != cb["n_rot"])
        out["rows"].append(r); tot["lsh"] += ca["cx"]; tot["spin"] += cb["cx"]
        print(f"  {name:6s} lsh={ca['cx']:5d} spin={cb['cx']:5d} 2T={2*cT['cx']:4d} id={ok} wires={a.circuit.num_qubits} sitesT={len(sites)} rot {ca['n_rot']}/{cb['n_rot']}")
    print(f"  totals (one application of every term): lsh {tot['lsh']} spin {tot['spin']}")
    out["rows"].append(dict(Lx=Lx, total=tot))
print("gate set union:", sorted(allops), "bad:", bad)
out["gate_union"] = sorted(allops); out["bad"] = bad
(STUDY / "scratch/tester/lsh_017_counts.json").write_text(json.dumps(out, indent=1))
