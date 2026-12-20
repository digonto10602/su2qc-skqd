"""Gate counts (CX, T estimate), shot plans and device prices of every SKQD campaign cell at 2x3 and 2x4, for
explain/skqd_costs_2x3_2x4.html.  Every number on the page comes from the JSON written here; nothing is typed into
the HTML.

Two modes (run from the repository root, coding env, qiskit 2.5.2):

  1. counts -- the only new computation: every plan circuit (k <= 4) of every cell is transpiled all-to-all
     (no coupling map) to the basis {cx, rz, h, x, s, sdg, t, tdg, sx}, optimization_level 3, seed_transpiler 7,
     final measurements removed, and counted.  Stored in explain/data/skqd_costs.json under "gate_counts" with its own
     provenance; the build mode keeps that block unchanged.

       OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c 14-17 \
         systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 python explain/data/skqd_costs.py counts

     Circuits: class A dupflux and the m7 cells are the packaged logical circuits that the IBM / IonQ costs were
     computed from (noisy_encodings_skqd_v1/packages/<path in results/b1/ibm_build/<cell>.json>); class B dupflux has
     no IBM package, so its circuits come from families.get_family (2x3/2x4_compression_using_ai_v1, read-only), as in
     explain/data/cz_counts_dupflux.py.

  2. build (default) -- reads the result files below, aggregates per (cell, sector), writes
     explain/data/skqd_costs.json and replaces the single <script id="costs-data"> block of the page.

       python explain/data/skqd_costs.py

T count: a FORMULA ESTIMATE (owner's choice, no synthesis run):
  T(eps) = T_exact + N_rot * ceil(3 log2(1/eps)),
  T_exact = number of t / tdg gates + number of rz whose angle is an odd multiple of pi/4 (each equals T or T^dagger
  times a Clifford, up to a global phase); N_rot = number of rz / rx / ry whose angle is not a multiple of pi/4;
  rotations at multiples of pi/2 are Clifford (0 T).  3 log2(1/eps) is the leading term of the Ross-Selinger T count
  per z-rotation at operator-norm error eps (arXiv:1403.2975, as cited in five_encodings_skqd_v1/docs/METHODS.md).

Nothing outside explain/ is written; every other folder is imported or read only.
"""
import copy
import datetime
import gzip
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time

sys.dont_write_bytecode = True
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STUDY = os.path.join(ROOT, "noisy_encodings_skqd_v1")
OUT = os.path.join(ROOT, "explain", "data", "skqd_costs.json")
PAGE = os.path.join(ROOT, "explain", "skqd_costs_2x3_2x4.html")
REL = lambda p: os.path.relpath(p, ROOT)  # noqa: E731

SRC = {
    "shot_plan": os.path.join(STUDY, "results", "plan", "shot_plan.json"),
    "shot_plan_e": os.path.join(STUDY, "results", "plan", "shot_plan_e.json"),
    "costs_ibm_ionq": os.path.join(STUDY, "results", "b1", "costs_ibm_ionq.json"),
    "cost_counts_dir": os.path.join(STUDY, "results", "b1", "cost_counts"),
    "ibm_build_dir": os.path.join(STUDY, "results", "b1", "ibm_build"),
    "b2_costs": os.path.join(STUDY, "results", "b2", "costs.json"),
    "b2_build_dir": os.path.join(STUDY, "results", "b2", "build"),
    "ionq_dupflux_costs": os.path.join(ROOT, "explain", "data", "ionq_dupflux_costs.json"),
    "cz_counts_dupflux": os.path.join(ROOT, "explain", "data", "cz_counts_dupflux.json"),
    "t_count_citation": os.path.join(ROOT, "five_encodings_skqd_v1", "docs", "METHODS.md"),
    "report_ibm_ionq": os.path.join(STUDY, "reports", "003-ibm-ionq-costs.md"),
    "report_quantinuum": os.path.join(STUDY, "reports", "004-quantinuum-packages.md"),
    "report_infeasible": os.path.join(STUDY, "reports", "006-infeasible-cells.md"),
}

# cell order on the page; plan = which shot-plan file holds the cell (b2_common.plan_file logic)
CELLS = [
    {"id": "dupflux_classA_2x3", "label": "dupflux class A", "lattice": "2x3", "encoding": "dupflux", "variant": "classA",
     "plan": "shot_plan", "b2": "dupflux_classA", "circuits": "ibm_package"},
    {"id": "dupflux_classB_2x3", "label": "dupflux class B", "lattice": "2x3", "encoding": "dupflux", "variant": "classB",
     "plan": "shot_plan_e", "b2": "dupflux_classB", "circuits": "family",
     "families": ["compressed_circuit_llm_2x3_classB", "compressed_circuit_llm_2x3_classB_k5"]},
    {"id": "spinnet_m7_2x3", "label": "spinnet m7", "lattice": "2x3", "encoding": "spinnet", "variant": "m7",
     "plan": "shot_plan", "b2": "spinnet_m7", "circuits": "ibm_package"},
    {"id": "lsh_m7_2x3", "label": "lsh m7", "lattice": "2x3", "encoding": "lsh", "variant": "m7",
     "plan": "shot_plan", "b2": "lsh_m7", "circuits": "ibm_package"},
    {"id": "twelve_m7_2x3", "label": "twelve m7", "lattice": "2x3", "encoding": "twelve", "variant": "m7",
     "plan": "shot_plan", "b2": "twelve_m7", "circuits": "ibm_package"},
    {"id": "dupflux_classA_v2_2x4", "label": "dupflux class A v2", "lattice": "2x4", "encoding": "dupflux",
     "variant": "classA_v2", "plan": "shot_plan", "b2": "dupflux_classA_v2", "circuits": "ibm_package"},
    {"id": "dupflux_classB_v2_2x4", "label": "dupflux class B v2", "lattice": "2x4", "encoding": "dupflux",
     "variant": "classB_v2", "plan": "shot_plan_e", "b2": "dupflux_classB_v2", "circuits": "family",
     "families": ["compressed_circuit_llm_2x4_classB_v2"]},
    {"id": "spinnet_m7_2x4", "label": "spinnet m7", "lattice": "2x4", "encoding": "spinnet", "variant": "m7",
     "plan": "shot_plan", "b2": "spinnet_m7", "circuits": "ibm_package"},
    {"id": "lsh_m7_2x4", "label": "lsh m7", "lattice": "2x4", "encoding": "lsh", "variant": "m7",
     "plan": "shot_plan", "b2": "lsh_m7", "circuits": "ibm_package"},
    {"id": "twelve_m7_2x4", "label": "twelve m7", "lattice": "2x4", "encoding": "twelve", "variant": "m7",
     "plan": "shot_plan", "b2": "twelve_m7", "circuits": "ibm_package"},
]
SECTORS = ["B=0", "B=1"]
B1SEC = {"B=0": "B0", "B=1": "B1"}

COUNT_BASIS = ["cx", "rz", "h", "x", "s", "sdg", "t", "tdg", "sx"]
COUNT_LEVEL = 3
COUNT_SEED = 7
ANGLE_TOL = 1e-9                       # |theta/(pi/4) - nearest integer| below this = multiple of pi/4
T_PER_ROT_COEFF = 3.0                  # owner-chosen formula: ceil(3 log2(1/eps)) T per non-Clifford rotation
EPS = [1e-3, 1e-10]

PLAN_DEVICES = ["quantinuum_h2_2", "quantinuum_helios_1", "ionq_forte", "ionq_tempo", "ibm_heron_r2_fez",
                "ibm_heron_r3_boston"]


def load(p):
    with open(p) as fh:
        return json.load(fh)


def git_short():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def plan_rows(cell):
    sp = load(SRC[cell["plan"]])
    rows = [r for r in sp["rows"] if r["cell"] == cell["id"] and r["role"] == "plan"]
    if not rows:
        raise RuntimeError(f"{cell['id']}: no plan rows in {cell['plan']}")
    return rows


# ================================================================================================ counts mode
def t_per_rotation(eps):
    return int(math.ceil(T_PER_ROT_COEFF * math.log2(1.0 / eps)))


def classify(tq):
    """CX, exact T and non-Clifford rotations of a circuit already in COUNT_BASIS."""
    ops = {k: int(v) for k, v in tq.count_ops().items()}
    extra = set(ops) - set(COUNT_BASIS) - {"barrier"}
    if extra:
        raise ValueError(f"gates outside the counting basis: {sorted(extra)}")
    n_rot = n_odd = n_cliff = 0
    for ins in tq.data:
        if ins.operation.name in ("rz", "rx", "ry"):
            m = float(ins.operation.params[0]) / (math.pi / 4)
            r = round(m)
            if abs(m - r) > ANGLE_TOL:
                n_rot += 1
            elif r % 2:
                n_odd += 1
            else:
                n_cliff += 1
    n_t = ops.get("t", 0) + ops.get("tdg", 0)
    return {"cx": ops.get("cx", 0), "t_gates": n_t, "rz_odd_pi4": n_odd, "rz_clifford": n_cliff,
            "t_exact": n_t + n_odd, "n_rot": n_rot, "n_1q": sum(v for k, v in ops.items() if k != "cx"),
            "depth_cx": int(tq.depth(lambda i: i.operation.num_qubits == 2)), "ops": ops}


def cell_circuits(cell, plan_ids):
    """[(circuit_id, QuantumCircuit without final measurements, source string)] in plan order."""
    from qiskit import qpy
    out = []
    if cell["circuits"] == "ibm_package":
        b = load(os.path.join(SRC["ibm_build_dir"], f"{cell['id']}.json"))
        recs = {r["circuit_id"]: r for r in b["records"]}
        for cid in plan_ids:
            p = os.path.join(STUDY, "packages", recs[cid]["files"]["logical"])
            with gzip.open(p, "rb") as fh:
                qc = qpy.load(fh)[0]
            out.append((cid, qc.remove_final_measurements(inplace=False), REL(p)))
        return out
    sys.path.insert(0, os.path.join(STUDY, "scripts"))
    import p0_common as P0
    P0.add_paths()
    import families as F
    have = {}
    for fam in cell["families"]:
        for cid, qc, md in F.get_family(fam):
            have[cid] = (copy.deepcopy(qc), fam)
    for cid in plan_ids:
        qc, fam = have[cid]
        out.append((cid, qc.remove_final_measurements(inplace=False), f"families.get_family('{fam}')"))
    return out


def counts_mode():
    import qiskit
    from qiskit import transpile
    t0 = time.time()
    per = {}
    for cell in CELLS:
        rows = [r for r in plan_rows(cell) if r["device"] == "ibm_heron_r2_fez"]
        ids = [r["circuit"] for r in rows]
        sec = {r["circuit"]: r["sector"] for r in rows}
        lst = []
        tc = time.time()
        for cid, qc, src in cell_circuits(cell, ids):
            t1 = time.time()
            tq = transpile(qc, basis_gates=COUNT_BASIS, optimization_level=COUNT_LEVEL, seed_transpiler=COUNT_SEED)
            c = classify(tq)
            c.update({"circuit": cid, "sector": sec[cid], "n_wires": qc.num_qubits,
                      "logical_n_2q": sum(1 for i in qc.data if i.operation.num_qubits == 2),
                      "source": src, "wall_s": round(time.time() - t1, 3)})
            lst.append(c)
        per[cell["id"]] = lst
        print(cell["id"], len(lst), "circuits", f"{time.time() - tc:.1f}s",
              "cx", min(x["cx"] for x in lst), "-", max(x["cx"] for x in lst),
              "n_rot", min(x["n_rot"] for x in lst), "-", max(x["n_rot"] for x in lst), flush=True)
    block = {
        "method": {"basis": COUNT_BASIS, "optimization_level": COUNT_LEVEL, "seed_transpiler": COUNT_SEED,
                   "coupling_map": None, "final_measurements_removed": True, "angle_tolerance_rad_over_pi4": ANGLE_TOL,
                   "circuits": "plan circuits (role 'plan', k <= 4) of each cell's shot-plan file"},
        "per_circuit": per,
        "provenance": {"git": git_short(), "utc": utc(), "qiskit": qiskit.__version__, "python": sys.version.split()[0],
                       "wall_s": round(time.time() - t0, 1), "affinity": sorted(os.sched_getaffinity(0)),
                       "command": "taskset -c 14-17 systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 "
                                  "python explain/data/skqd_costs.py counts"},
    }
    data = load(OUT) if os.path.exists(OUT) else {}
    data["gate_counts"] = block
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)
    print("wrote gate_counts to", OUT, f"({time.time() - t0:.0f} s)")


# ================================================================================================ build mode
def mmm(v):
    v = list(v)
    return {"min": min(v), "mean": statistics.mean(v), "max": max(v), "n": len(v)}


def add_tree(items):
    """Element-wise sum of equally shaped dicts of numbers (strings must agree and are kept)."""
    items = list(items)
    out = {}
    for k, v in items[0].items():
        vs = [it[k] for it in items]
        if isinstance(v, dict):
            out[k] = add_tree(vs)
        elif isinstance(v, str):
            out[k] = v if all(x == v for x in vs) else "; ".join(sorted(set(vs)))
        else:
            out[k] = sum(vs)
    return out


def formula_constants():
    """Read the price constants and probe the HQC formula of b2_common so no coefficient is typed here."""
    sys.path.insert(0, os.path.join(STUDY, "scripts"))
    import b1_costs as C
    import b2_common as B2
    hq = {"per_1q": B2.hqc_per_shot(1, 0, 0), "per_2q": B2.hqc_per_shot(0, 1, 0), "per_m": B2.hqc_per_shot(0, 0, 1)}
    base = B2.hqc_circuit(0, 0, 0, 1)["hqc"]
    # linearity check of the probed form against an arbitrary point
    n1, n2, nm, sh = 137, 41, 23, 25000
    want = base * math.ceil(sh / B2.HQC_LIMITS["H2"]["max_shots_per_job"]) + sh * (hq["per_1q"] * n1 + hq["per_2q"] * n2
                                                                                  + hq["per_m"] * nm)
    got = B2.hqc_circuit(n1, n2, nm, sh, B2.HQC_LIMITS["H2"]["max_shots_per_job"])["hqc"]
    if abs(want - got) > 1e-9 * got:
        raise RuntimeError("b2_common.hqc_circuit is not the probed linear form")
    return {
        "usable_inv_f_max": C.USABLE_INV_F,
        "hqc": {"base_per_job": base, "per_1q": hq["per_1q"], "per_2q": hq["per_2q"], "per_m": hq["per_m"],
                "divisor": 1.0 / hq["per_1q"], "w2q": hq["per_2q"] / hq["per_1q"], "wm": hq["per_m"] / hq["per_1q"],
                "usd_per_hqc": list(B2.USD_PER_HQC), "limits": B2.HQC_LIMITS},
        "sources": {"usable_inv_f_max": "noisy_encodings_skqd_v1/scripts/b1_costs.py USABLE_INV_F",
                    "hqc": "noisy_encodings_skqd_v1/scripts/b2_common.py hqc_per_shot, hqc_circuit, USD_PER_HQC, HQC_LIMITS"},
    }


def build_mode():
    if not os.path.exists(OUT) or "gate_counts" not in load(OUT):
        raise RuntimeError("no gate_counts block in explain/data/skqd_costs.json: run the counts mode first "
                           "(see the module docstring)")
    gc = load(OUT)["gate_counts"]
    K = formula_constants()
    b1 = load(SRC["costs_ibm_ionq"])
    b2 = load(SRC["b2_costs"])
    ionq_e = load(SRC["ionq_dupflux_costs"])
    czd = load(SRC["cz_counts_dupflux"])
    P = b1["prices"]
    if b2["usd_per_hqc"] != K["hqc"]["usd_per_hqc"]:
        raise RuntimeError("results/b2/costs.json usd_per_hqc differs from b2_common.USD_PER_HQC")
    if ionq_e["prices"] != P:
        raise RuntimeError("ionq_dupflux_costs.json prices differ from costs_ibm_ionq.json prices")
    meth = open(SRC["t_count_citation"]).read()
    if "arXiv:1403.2975 (Ross, Selinger" not in meth:
        raise RuntimeError("Ross-Selinger citation not found in five_encodings_skqd_v1/docs/METHODS.md")
    tper = {str(e): t_per_rotation(e) for e in EPS}
    m = re.search(r"N_noisy = ceil\(N_noiseless / f, (\d+)\)", load(SRC["shot_plan"])["what"])
    if m is None:
        raise RuntimeError("rounding step of the noisy shot rule not found in shot_plan.json 'what'")
    shot_round = int(m.group(1))

    cells_out, counts, shots, usd, notpriced, totals = [], {}, {}, {}, [], {}
    for cell in CELLS:
        cid = cell["id"]
        rows = plan_rows(cell)
        pc = gc["per_circuit"][cid]
        ids_counts = sorted(x["circuit"] for x in pc)
        ids_plan = sorted({r["circuit"] for r in rows})
        if ids_counts != ids_plan:
            raise RuntimeError(f"{cid}: gate_counts circuits differ from the plan circuits")
        n_wires = sorted({r["n_wires"] for r in rows})
        cells_out.append({**{k: cell[k] for k in ("id", "label", "lattice", "encoding", "variant")},
                          "n_wires": n_wires, "n_data": sorted({r["n_data_qubits"] for r in rows}),
                          "shot_plan_file": REL(SRC[cell["plan"]]), "circuit_source": pc[0]["source"].split("/B")[0]
                          if cell["circuits"] == "ibm_package" else pc[0]["source"]})
        # ---------------------------------------------------------------- gate counts
        cc = None
        cpath = os.path.join(SRC["cost_counts_dir"], f"{cid}.json")
        if os.path.exists(cpath):
            cc = {r["circuit_id"]: r for r in load(cpath)["rows"]}
        counts[cid], shots[cid], usd[cid] = {}, {}, {}
        for s in SECTORS:
            xs = [x for x in pc if x["sector"] == s]
            d = {"n_circuits": len(xs), "cx": mmm(x["cx"] for x in xs), "n_rot": mmm(x["n_rot"] for x in xs),
                 "t_exact": mmm(x["t_exact"] for x in xs), "t_gates": mmm(x["t_gates"] for x in xs),
                 "rz_odd_pi4": mmm(x["rz_odd_pi4"] for x in xs), "logical_n_2q": mmm(x["logical_n_2q"] for x in xs),
                 "depth_cx": mmm(x["depth_cx"] for x in xs)}
            d["T_est"] = {str(e): mmm(x["t_exact"] + x["n_rot"] * tper[str(e)] for x in xs) for e in EPS}
            ids = [x["circuit"] for x in xs]
            if cc is not None:
                d["ibm_fakefez_cz_routed"] = mmm(cc[i]["ibm_fakefez"]["cz"] for i in ids)
                d["ibm_fakefez_physical_qubits"] = mmm(cc[i]["ibm_fakefez"]["physical_qubits_used"] for i in ids)
                d["ionq_zz"] = mmm(cc[i]["ionq_native"]["n_2q_zz"] for i in ids)
                d["src_ibm_ionq_counts"] = REL(cpath)
            elif cid in ionq_e["cells"]:
                d["ionq_zz"] = mmm(ionq_e["cells"][cid][s]["zz"])
                d["src_ionq_counts"] = REL(SRC["ionq_dupflux_costs"])
            qz = []
            for i in ids:
                rec = load(os.path.join(SRC["b2_build_dir"], cid, i + ".json"))
                qz.append(rec["native_counts"]["n_zz"])
            d["quantinuum_zzphase"] = mmm(qz)
            d["src_quantinuum_counts"] = REL(os.path.join(SRC["b2_build_dir"], cid)) + "/<circuit>.json native_counts.n_zz"
            counts[cid][s] = d
        # existing all-to-all CZ (dupflux only, both sectors together)
        fam = {"dupflux_classA_2x3": "compressed_circuit_llm_2x3_classA",
               "dupflux_classB_2x3": "compressed_circuit_llm_2x3_classB",
               "dupflux_classA_v2_2x4": "compressed_circuit_llm_2x4_classA_v2",
               "dupflux_classB_v2_2x4": "compressed_circuit_llm_2x4_classB_v2"}.get(cid)
        if fam:
            z = czd[fam]
            counts[cid]["cz_all_to_all_existing"] = {"min": z["cz_min"], "mean": z["cz_mean"], "max": z["cz_max"],
                                                     "n": z["n"], "src": REL(SRC["cz_counts_dupflux"]) + f" [{fam}]"}
        # ---------------------------------------------------------------- shots
        for s in SECTORS:
            rs = [r for r in rows if r["sector"] == s]
            n0 = {r["circuit"]: r["N_noiseless"] for r in rs}
            dev = {}
            for dv in PLAN_DEVICES:
                rd = [r for r in rs if r["device"] == dv]
                dev[dv] = {"N_noisy": sum(int(r["N_noisy"]) for r in rd), "max_inv_f": max(r["inv_f"] for r in rd),
                           "min_f": min(r["f"] for r in rd),
                           "usable": max(r["inv_f"] for r in rd) <= K["usable_inv_f_max"]}
            shots[cid][s] = {"n_circuits": len(n0), "N_noiseless": sum(n0.values()),
                             "N_noiseless_per_circuit": mmm(n0.values()), "devices": dev,
                             "src": REL(SRC[cell["plan"]])}
        # ---------------------------------------------------------------- USD
        for s in SECTORS:
            sh = shots[cid][s]
            U = {}
            b1rows = [r for r in b1["rows"] if r["cell"] == cid and r["sector"] == B1SEC[s]]

            def pick(provider, route, dev_has, col):
                h = [r for r in b1rows if r["provider"] == provider and r["route"] == route and dev_has in r["device"]
                     and r["column"] == col]
                if len(h) != 1:
                    raise RuntimeError((cid, s, provider, route, dev_has, col, len(h)))
                return h[0]
            src_b1 = REL(SRC["costs_ibm_ionq"])
            # IBM
            for key, dev_has, pdev in (("ibm_r2", "Heron r2", "ibm_heron_r2_fez"), ("ibm_r3", "Heron r3", "ibm_heron_r3_boston")):
                for route, rk in (("Pay-As-You-Go", "payg"), ("Flex", "flex")):
                    k = f"{key}_{rk}"
                    if not b1rows:
                        U[k] = {"na": "not priced: the class B circuits have no FakeFez (Heron) transpile, so no "
                                      "IBM QPU time exists for them (results/b1 covers class A and the m7 cells only)"}
                        continue
                    a, b = pick("IBM", route, dev_has, "a_noiseless"), pick("IBM", route, dev_has, "b_device")
                    if a["shots_total"] != sh["N_noiseless"] or b["shots_total"] != sh["devices"][pdev]["N_noisy"]:
                        raise RuntimeError(f"{cid} {s} {k}: shot totals differ between plan and costs_ibm_ionq.json")
                    U[k] = {"a": a["usd"], "b": b["usd"], "b_usable": b["usable"], "qpu_s_a": a["qpu_seconds"],
                            "qpu_s_b": b["qpu_seconds"], "src": src_b1}
            # IonQ Forte (Forte-1; Forte-Enterprise-1 has the same prices)
            if b1rows:
                az_a, az_b = pick("IonQ", "Azure Quantum PAYG", "Forte-1", "a_noiseless"), pick("IonQ", "Azure Quantum PAYG", "Forte-1", "b_device")
                bk_a, bk_b = pick("IonQ", "Amazon Braket", "Forte-1", "a_noiseless"), pick("IonQ", "Amazon Braket", "Forte-1", "b_device")
                fits = az_a["fits_forte_36"]
                nf = {"na": f"does not fit: {max(cells_out[-1]['n_wires'])} qubits > Forte's {P['forte_qubits']}"}
                use = bk_b["usable"]
                U["forte_azure_debias"] = ({"a": az_a["usd_debiasing_on_default"], "b": az_b["usd_debiasing_on_default"],
                                            "b_usable": use, "src": src_b1} if fits else nf)
                U["forte_azure_nodebias"] = ({"a": az_a["usd_debiasing_off"], "b": az_b["usd_debiasing_off"],
                                              "b_usable": use, "src": src_b1} if fits else nf)
                U["forte_braket"] = ({"a": bk_a["usd"], "b": bk_b["usd"], "b_usable": use, "src": src_b1} if fits else nf)
                U["forte_braket_mitig"] = ({"a": bk_a["usd_with_error_mitigation"], "b": bk_b["usd_with_error_mitigation"],
                                            "b_usable": use, "src": src_b1} if fits else nf)
            else:
                e = ionq_e["cells"][cid][s]
                if e["shots_a"] != sh["N_noiseless"] or e["shots_b"] != sh["devices"]["ionq_forte"]["N_noisy"]:
                    raise RuntimeError(f"{cid} {s}: shot totals differ between plan and ionq_dupflux_costs.json")
                if max(e["wires"]) > P["forte_qubits"]:
                    raise RuntimeError(f"{cid}: class B does not fit Forte (unexpected)")
                src_e = REL(SRC["ionq_dupflux_costs"])
                use = e["usable_b"]
                U["forte_azure_debias"] = {"a": e["azure_on_a"], "b": e["azure_b"], "b_usable": use, "src": src_e}
                U["forte_azure_nodebias"] = {"a": e["azure_off_a"], "b": None, "b_usable": use, "src": src_e,
                                             "b_na": "not computed in ionq_dupflux_costs.json (debiasing-on only)"}
                U["forte_braket"] = {"a": e["braket_a"], "b": e["braket_b"], "b_usable": use, "src": src_e}
                U["forte_braket_mitig"] = {"a": e["braket_mit_a"], "b": None, "b_usable": use, "src": src_e,
                                           "b_na": "not computed in ionq_dupflux_costs.json"}
            U["forte_tempo"] = {"na": "no public price for IonQ Tempo (costs_ibm_ionq.json: usd null)"}
            # Quantinuum
            for key, dname, pdev in (("h2_2", "H2-2", "quantinuum_h2_2"), ("helios_1", "Helios-1", "quantinuum_helios_1")):
                h = [r for r in b2["table"] if r["device"] == dname and r["encoding_variant"] == cell["b2"]
                     and r["lattice"] == cell["lattice"] and r["sector"] == s and r["role"] == "plan"]
                if len(h) != 1:
                    raise RuntimeError((cid, s, dname, len(h)))
                h = h[0]
                if h["N_noiseless"] != sh["N_noiseless"] or h["shots"] != sh["devices"][pdev]["N_noisy"]:
                    raise RuntimeError(f"{cid} {s} {dname}: shot totals differ between plan and b2 costs.json")
                lim = K["hqc"]["limits"]["H2" if dname == "H2-2" else "Helios"]
                fit = h["max_qubits"] <= lim["qubits"] and (lim["max_hqc_per_shot"] is None
                                                            or h["max_hqc_per_shot"] <= lim["max_hqc_per_shot"])
                if not fit:
                    U[key] = {"na": f"exceeds a {dname} limit (qubits or HQC per shot)"}
                    continue
                U[key] = {"a": [h["hqc_at_N_noiseless"] * x for x in b2["usd_per_hqc"]], "b": h["usd_range"],
                          "a_derived": "hqc_at_N_noiseless x usd_per_hqc (both read from results/b2/costs.json)",
                          "hqc_a": h["hqc_at_N_noiseless"], "hqc_b": h["hqc"], "jobs_b": h["jobs"],
                          "b_usable": sh["devices"][pdev]["usable"], "max_qubits": h["max_qubits"],
                          "max_hqc_per_shot": h["max_hqc_per_shot"], "src": REL(SRC["b2_costs"])}
            usd[cid][s] = U
            for k, v in U.items():
                if "na" in v:
                    notpriced.append({"cell": cid, "sector": s, "line": k, "reason": v["na"]})
        # ---------------------------------------------------------------- campaign totals (exact, per-circuit N_c)
        totals[cid] = {}
        for s in SECTORS:
            xs = {x["circuit"]: x for x in pc if x["sector"] == s}
            rs = [r for r in rows if r["sector"] == s]
            n0 = {}
            for r in rs:
                if n0.setdefault(r["circuit"], r["N_noiseless"]) != r["N_noiseless"]:
                    raise RuntimeError(f"{cid} {r['circuit']}: N_noiseless differs between devices")
            if sorted(n0) != sorted(xs):
                raise RuntimeError(f"{cid} {s}: plan circuits differ from gate_counts circuits")
            tc = {e: {c: x["t_exact"] + x["n_rot"] * tper[e] for c, x in xs.items()} for e in tper}
            totals[cid][s] = {
                "n_circuits": len(xs),
                "cx_total": sum(x["cx"] for x in xs.values()),
                "T_total": {e: sum(tc[e].values()) for e in tper},
                "cx_exec_noiseless": sum(n0[c] * xs[c]["cx"] for c in xs),
                "T_exec_noiseless": {e: sum(n0[c] * tc[e][c] for c in xs) for e in tper},
                "cx_exec_noisy": {dv: sum(int(r["N_noisy"]) * xs[r["circuit"]]["cx"] for r in rs if r["device"] == dv)
                                  for dv in PLAN_DEVICES},
                "shots_source": "per-circuit N_noiseless and N_noisy of " + REL(SRC[cell["plan"]]),
            }
        totals[cid]["cell"] = add_tree(totals[cid][s] for s in SECTORS)
    lat_totals = {}
    for lat in sorted({c["lattice"] for c in CELLS}):
        lat_totals[lat] = add_tree(totals[c["id"]]["cell"] for c in CELLS if c["lattice"] == lat)
        lat_totals[lat]["cells"] = [c["id"] for c in CELLS if c["lattice"] == lat]
        lat_totals[lat]["label"] = "sum if every encoding were run"

    lines = [
        {"key": "ibm_r2_payg", "provider": "IBM", "device": "Heron r2 (ibm_fez)", "route": "Pay-As-You-Go", "plan": "ibm_heron_r2_fez", "formula": "ibm"},
        {"key": "ibm_r2_flex", "provider": "IBM", "device": "Heron r2 (ibm_fez)", "route": "Flex", "plan": "ibm_heron_r2_fez", "formula": "ibm"},
        {"key": "ibm_r3_payg", "provider": "IBM", "device": "Heron r3 (ibm_boston)", "route": "Pay-As-You-Go", "plan": "ibm_heron_r3_boston", "formula": "ibm"},
        {"key": "ibm_r3_flex", "provider": "IBM", "device": "Heron r3 (ibm_boston)", "route": "Flex", "plan": "ibm_heron_r3_boston", "formula": "ibm"},
        {"key": "forte_azure_debias", "provider": "IonQ", "device": "Forte-1", "route": "Azure, debiasing on (default)", "plan": "ionq_forte", "formula": "azure"},
        {"key": "forte_azure_nodebias", "provider": "IonQ", "device": "Forte-1", "route": "Azure, debiasing off", "plan": "ionq_forte", "formula": "azure"},
        {"key": "forte_braket", "provider": "IonQ", "device": "Forte-1", "route": "Amazon Braket", "plan": "ionq_forte", "formula": "braket"},
        {"key": "forte_braket_mitig", "provider": "IonQ", "device": "Forte-1", "route": "Amazon Braket, error mitigation", "plan": "ionq_forte", "formula": "braket"},
        {"key": "forte_tempo", "provider": "IonQ", "device": "Tempo", "route": "none public", "plan": "ionq_tempo", "formula": None},
        {"key": "h2_2", "provider": "Quantinuum", "device": "H2-2", "route": "HQC", "plan": "quantinuum_h2_2", "formula": "hqc"},
        {"key": "helios_1", "provider": "Quantinuum", "device": "Helios-1", "route": "HQC", "plan": "quantinuum_helios_1", "formula": "hqc"},
    ]
    data = {
        "cells": cells_out, "sectors": SECTORS, "plan_devices": PLAN_DEVICES, "price_lines": lines,
        "t_formula": {"coeff": T_PER_ROT_COEFF, "eps": EPS, "t_per_rotation": tper, "angle_tol": ANGLE_TOL,
                      "citation": "arXiv:1403.2975", "citation_file": REL(SRC["t_count_citation"])},
        "gate_counts": gc, "counts": counts, "shots": shots, "usd": usd, "not_priced": notpriced,
        "totals": totals, "lattice_totals": lat_totals,
        "prices": P, "constants": K,
        "shot_rule": {"round_to": shot_round, "src": REL(SRC["shot_plan"]) + " 'what'"},
        "sources": {k: REL(v) for k, v in SRC.items()},
        "provenance": {"git": git_short(), "command": "python explain/data/skqd_costs.py", "utc": utc(),
                       "counts_command": gc["provenance"]["command"], "counts_git": gc["provenance"]["git"],
                       "counts_utc": gc["provenance"]["utc"],
                       "b1_costs_git": b1["provenance"]["git"]["commit"], "b2_costs_git": b2["provenance"]["git"]["commit"],
                       "pricing_file": b1["pricing_file"]},
    }
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)

    with open(PAGE) as fh:
        html = fh.read()
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    new, n = re.subn(r'(<script id="costs-data" type="application/json">).*?(</script>)',
                     lambda m: m.group(1) + blob + m.group(2), html, flags=re.S)
    if n != 1:
        raise RuntimeError(f'data block <script id="costs-data"> found {n} times in {REL(PAGE)} (must be exactly 1)')
    with open(PAGE, "w") as fh:
        fh.write(new)
    print("wrote", REL(OUT), "and injected into", REL(PAGE))
    for c in CELLS:
        t = totals[c["id"]]["cell"]
        print(f"TOTAL {c['id']:24s} circuits {t['n_circuits']} cx_total {t['cx_total']} T1e-10_total {t['T_total']['1e-10']} "
              f"cx_exec_noiseless {t['cx_exec_noiseless']}")
    for lat, t in lat_totals.items():
        print(f"LATTICE {lat} ({t['label']}) circuits {t['n_circuits']} cx_total {t['cx_total']} "
              f"T1e-10_total {t['T_total']['1e-10']} cx_exec_noiseless {t['cx_exec_noiseless']}")
    # short console summary
    for c in CELLS:
        for s in SECTORS:
            g, u, sh = counts[c["id"]][s], usd[c["id"]][s], shots[c["id"]][s]
            f = lambda k: ("n/a" if "na" in u[k] else  # noqa: E731
                           (f"{u[k]['b'][0]:.3g}" if isinstance(u[k]["b"], list) else
                            ("n/a" if u[k]["b"] is None else f"{u[k]['b']:.3g}")))
            print(f"{c['id']:24s} {s} cx {g['cx']['mean']:.0f} T1e-10 {g['T_est']['1e-10']['mean']:.0f} "
                  f"N0 {sh['N_noiseless']} H2 {sh['devices']['quantinuum_h2_2']['N_noisy']} "
                  f"usd_b h2 {f('h2_2')} hel {f('helios_1')} forte_az {f('forte_azure_debias')} ibm_payg {f('ibm_r2_payg')}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "counts":
        counts_mode()
    elif len(sys.argv) == 1:
        build_mode()
    else:
        raise SystemExit("usage: python explain/data/skqd_costs.py [counts]")
