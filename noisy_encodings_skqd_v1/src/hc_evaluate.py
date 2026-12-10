"""Workstream HC, step HC1: the deterministic evaluator of candidate programs (plan section 2 criteria X1-X5, section 3).

Plan in force: notes/PLAN-HC-vqe-compression.md (sections 1-3).  Design of five_encodings_skqd_v1 fenc.compress.evaluate
(source scan and import whitelist, build in a worker subprocess with a wall limit, verdict with a reason, finite-error
rule), with the checks X1-X5 of this plan.  It shares no construction code with any program: targets come from the
h_ansatz projector exponentials (sector basis), circuits are simulated by skqd.sparse_sim with certified pruning.

evaluate_program(path, task, mode) ->
  1. contract: static scan of the source (nothing executed): docstring with exactly one `SUMMARY:` line, one `WHY:` line,
     at most 3 `DISCOVERY:` lines; literal constants FAMILY (str), PARENT (None or an archive entry id, or "best"),
     KIND ("segment" | "pass"), SEGMENTS (non-empty list of str, hc_units aliases), RULES (list of str);
     `def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass); imports only from IMPORT_WHITELIST; no name in
     FORBIDDEN_NAMES.  Every SEGMENTS entry must be a segment of the task (hc_units.cases_for).
  2. build: in a worker subprocess (`python hc_evaluate.py --worker ...`), wall limits per phase and per job (plan
     Amendment A2.3: L1 start-up, L2 one build job, L3 exit, L4 the candidate's total worker-seconds; no pooled limit),
     after an
     audit guard is installed (no file writes outside the worker's temp/cache dirs, no process spawning, no sockets,
     no reading of results/h/ or results/hc/ -- the H2 angles and energies stay out of reach).  A program exception is
     `build_error`; an over-long build job (L2) or an over-long candidate (L4) `timeout`; a start-up or exit that
     takes too long (L1, L3) raises BuildFrameworkTimeout (never a verdict); a worker that dies without a report (killed by the system, normally
     out of memory; address-space limit HC_BUILD_MEM_GIB, default 4 GiB) and an X1 pool worker that dies are
     `build_error` with "worker killed (signal N), likely out of memory".  Only data (JSON gate lists) comes back;
     the parent never imports a program.
  3. per case (reason precedence: gate_set, wires, skeleton, nonaffine, inexact, coverage), cheapest first
     (Amendment A1.3 item 4): every build-only check on every case, then the count gate, then X1 at 2x3, then X1 at
     2x4 on the light cases, then the heavy cases (run last, or deferred to the heavy queue):
     gate_set  every gate in the plan's set (2q: cx cz cp rzz; 1q: x h s sdg p rz ry rx, constant 1q `unitary`;
               `gphase`), right arity, finite numeric parameters (a non-finite parameter is `inexact`);
     wires     every qubit index in [0, wire limit) (plan section 1: the H3 register of the case);
     skeleton  X2: identical (name, qubits) list at every built angle set within each sign pattern: the X1 sets and,
               under ZERO_POLICY "continued" (Amendment A1.1), the 18 sets x, y, z, 0, x+y, x+y-z, s_k, s_k+x-z
               (k = 2, 4, ..., 12); `skeleton_at_zero_same` and `skeleton_same_across_sign_patterns` are reported;
     nonaffine X3: p(x+y) + p(0) - p(x) - p(y), p(x) + p(y) - p(z) - p(x+y-z) and p(s_k) + p(x) - p(z) - p(s_k+x-z)
               vanish modulo the gate's period (4 pi for rx ry rz rzz, 2 pi for p cp gphase) to 1e-9 for every
               parameter, over the layer angles; every `unitary` the same matrix at all sets (1e-9).  For B1 starts
               the start angle a is held at its set-0 value; affinity in a is reported (`affine_in_start_angle`);
     inexact   X1: error = || P_valid U|s> e^{-i phi} - target_s ||_2 + || (1 - P_valid) U|s> ||_2 (weight outside the
               valid states, dirty ancillas included, summed directly) + certified pruning bound + rounding bound,
               maximised over the checked inputs s and the X1 sets (random sets, and s_10 in full mode), <= 1e-10;
               ONE global phase phi per (case, angle set) common to all checked states of both sectors
               (operator-exact), one per circuit (start-exact: one output state per sign pattern).  The columns of
               one X1 unit run as jobs (blocks of column batches) and are merged with that one phase (x1_merge);
     coverage  X4 (start-exact only; Amendment A1.2): rule 1 across sign patterns, rule 2 per pattern (covered or a
               structural zero <= 1e-12 in >= 3 sets); sets are added (index 3..9) up to 10; otherwise flagged.
     X5 (weight outside the valid states, summed directly over the strings) is reported per case.
  4. cost key per case: (n_2q, two-qubit depth, n_1q) on the IR (worst sign pattern), and -ln P0 on quantinuum_h2_2 and
     quantinuum_helios_1 (h_noisy.engine_P0 on the noise events of traj_sparse.ir_events, i.e. what
     h_noisy.make_engine("base", ...) builds, without its clean simulation; checked equal in the self-test).
  5. X1 results are cached by key (x1_key: code hash, case, sign pattern, angles, gate list, batch size) in CACHE_DIR;
     jobs keep scratch files in SCRATCH_DIR until the merge (resumable); heavy units can go to QUEUE_DIR.

Simulation (X1).  Columns are simulated jointly: index qubits above the register carry the column label, the sparse
state starts as sum_j |in_j>|j>/sqrt(N) (manual section 3a), in batches of SIM_BATCH columns.  Operator-exact inputs
are first reduced to their distinct patterns on the qubits the circuit touches and lifted afterwards (the circuit acts
as identity elsewhere; H3's verifier does the same).  Every 32 gates amplitudes with |a| < TAU_COL / sqrt(N) are removed
(TAU_COL = 1e-14 relative to a unit column) and, per column, the removed norm times sqrt(N) is summed over the events:
the certified pruning bound of that column (Lean telescoping_bound_mirror).  The rounding bound is
c2x4.evaluate.rounding_bound of the gate list AS THE SIMULATOR EXECUTES IT (cz -> cp(pi) and s / sdg -> p(+-pi/2),
because sparse_sim applies cz as the phase exp(i pi), which is not exactly -1; each gphase is costed as one
non-permutation one-qubit gate); it holds per column because the index qubits are never acted on, so every column
undergoes the same floating-point operations as in a separate run, up to the common scale 1/sqrt(N), and the standard
model of rounding is homogeneous.

INTERPRETATIONS of the plan made here (recorded in every result under `interpretations`): see INTERPRETATIONS below.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import pathlib
import resource
import signal
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
for _p in (HERE, os.path.join(STUDY, "scripts"), os.path.join(ROOT, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hc_units as U                                              # noqa: E402

TOL_X1 = 1e-10                    # plan section 2, X1
TOL_X3 = 1e-9                     # plan section 2, X3
COVER_MIN = 1e-6                  # plan section 2, X4
TAU_COL = 1e-14                   # pruning threshold relative to a unit column (verifier parameter, as H3's V8_TAU)
PRUNE_EVERY = 32                  # pruning interval (campaign engine: every 32 gates)
SIM_BATCH = 32                    # columns per joint simulation (measured: fastest of 8 / 32 / 128 / all at 2x3)
TWO_Q = ("cx", "cz", "cp", "rzz")
ONE_Q = ("x", "h", "s", "sdg", "p", "rz", "ry", "rx", "unitary")
FREE = ("gphase",)
PARAM_GATES = {"p": 2 * np.pi, "rz": 4 * np.pi, "ry": 4 * np.pi, "rx": 4 * np.pi, "cp": 2 * np.pi, "rzz": 4 * np.pi,
               "gphase": 2 * np.pi}
NOPARAM = ("x", "h", "s", "sdg", "cx", "cz")
REASONS = ("ok", "contract", "build_error", "timeout", "gate_set", "wires", "skeleton", "nonaffine", "inexact",
           "coverage")
CASE_REASON_ORDER = ("gate_set", "wires", "skeleton", "nonaffine", "inexact", "coverage")
IMPORT_WHITELIST = {"numpy", "scipy", "math", "cmath", "itertools", "functools", "collections", "fractions", "typing",
                    "dataclasses", "operator", "heapq", "bisect", "__future__"}
FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "vars"}
BUILD_STARTUP_S = 150.0           # Amendment A2.3 L1 (first progress line) and L3 (exit after the last): framework time
BUILD_PER_JOB_S = 5.0             # chunk weight (A2.5) and reference figure of the retired pooled limit
BUILD_PER_FACTOR_S = 3.0          # per factor of the segment (measured H3 term builds: 0.02-1.2 s); chunk weight
BUILD_MEM_ENV = "HC_BUILD_MEM_GIB"  # address-space limit (RLIMIT_AS) of a build worker, GiB; "0" / "none" = off
BUILD_MEM_GIB_DEFAULT = 4.0       # an over-large build then fails inside its worker (MemoryError -> build_error);
                                  # measured 2026-12-05: round-1 / seed build workers peak at 2.8 GiB virtual
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
ZERO_POLICY = "continued"         # Amendment A1.1 item 3 (in force): X2 / X3 on 18 sets incl. 0 and s_2..s_12, X1 + s_10
ZERO_MAX = 1e-12                  # Amendment A1.2: structural zero of X4 (at most this in every angle set, >= 3 sets)
ZERO_MIN_SETS = 3                 # Amendment A1.2: a structural zero needs at least 3 angle sets
HEAVY_S = 300.0                   # Amendment A1.3 item 5: a case is heavy when one X1 angle set costs more (core-s)
BLOCK_TARGET_S = 600.0            # Amendment A1.3 item 1: a block of column batches is sized to about 10 minutes
JOB_LIMIT_S = 1800.0              # the 30-minute rule, per job (Amendment A1.3 item 1)
BUILD_JOB_LIMIT_S = JOB_LIMIT_S   # Amendment A2.3 L2: one build job (the loading of its program modules included)
BUILD_TOTAL_LIMIT_S = 172800.0    # Amendment A2.3 L4: worker-seconds of ONE candidate evaluation (48 worker-hours)
BUILD_POLL_S = 0.1                # polling interval of the parent while build workers run
CACHE_DIR = os.path.join(STUDY, "results", "hc", "cache", "x1")
SCRATCH_DIR = os.path.join(STUDY, "results", "hc", "scratch")
QUEUE_DIR = os.path.join(STUDY, "results", "hc", "queue")
INTERPRETATIONS = [
    "Angles at zero (Amendment A1.1, owner decision HC-D10 = A): the spin-network term circuit under test is the "
    "affine continuation of the H3 circuit (hc_context.Ctx.term_ir): one gate list for every angle, parameters "
    "a_j + b_j theta fitted from the raw builder output at 0.37 / 0.38 / 1.37 and verified at five further ordinary "
    "angles to 1e-12 modulo the period; duplicated flux keeps the raw builder output bit for bit.  X2 compares the "
    "skeleton over every built set (the X1 sets and the 18 sets x, y, z, 0, x+y, x+y-z, s_k, s_k+x-z for k = 2, 4, "
    "..., 12; the zero set counts).  X3 tests the quads (x+y, 0, x, y), (x, y, z, x+y-z) and (s_k, x, z, s_k+x-z).  "
    "X1 is not evaluated at the zero set; in full mode it is also evaluated at s_10.  The raw H3 spin-network circuits "
    "equal the continued ones at ordinary angles and differ from the exact operator by up to 9.3e-10 for hop angles "
    "below 1.0e-9 in magnitude (results/hc/probe/p1_zero_2x3.json, p1_cont_2x3.json).",
    "X3 is tested over the layer angles (the tied angles of the segment).  For B1 starts the start angle a is held "
    "fixed in the X3 sets; affinity in a is reported as a diagnostic (affine_in_start_angle) and not required, "
    "because the H3 start circuit (h_circuits.sparse_prep_ir) sets its ry angles by atan2 of the amplitudes; "
    "exactness in a then rests on the X1 sets (each has its own a) unless affine_in_start_angle holds.",
    "Start-exact: one global phase per circuit (one sign pattern at one angle set); each sign pattern is its own "
    "circuit.  X2 is required within a sign pattern; equality across sign patterns is reported.",
    "Operator-exact X1 error uses the 2-norm of the column difference on the valid states plus the 2-norm of the "
    "part outside the valid states (non-codeword strings and nonzero ancillas, summed directly); this bounds the "
    "plan's 'distance to the target + norm on non-zero ancillas' from above.",
    "X4 coverage (Amendment A1.2, owner decision HC-D11): per start-exact case, (1) every slot (reachable state "
    "before a factor) reaches amplitude >= 1e-6 in at least one (angle set, sign pattern), and (2) for every sign "
    "pattern every slot is covered (>= 1e-6 in at least one set) or a structural zero (<= ZERO_MAX = 1e-12 in every "
    "set used, at least 3 sets); a slot in between flags the case.  Sets are added up to 10 while (1) or (2) fails.  "
    "The per-pattern class counts are reported.",
    "Case index for the angle seed: position in hc_units.task_cases (task, lattice); seeds of different lattices can "
    "coincide for case indices >= 100 (plan formula 20261203 + 100000 Lx + 1000 case_index + set_index).",
    "Jobs (Amendment A1.3): one X1 unit = (case, sign pattern, angle set); its simulated columns are cut into blocks "
    "of column batches that run as independent jobs; every job writes, per column, the output and the target on the "
    "valid states, and the merge computes the ONE global phase of the unit from the sum of all overlaps and then "
    "every error with the single-process arithmetic.  Light / heavy (one set above 300 core-s, estimated from the "
    "first column batch) steers scheduling only.",
]


# ================================================================================================ contract (static)
class ContractError(ValueError):
    pass


def _literal(node):
    return ast.literal_eval(node)


def scan_source(source: str) -> dict:
    """Header of a program: SUMMARY / WHY / DISCOVERY lines and the literal constants.  Nothing is executed."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ContractError(f"syntax error: {exc}") from exc
    doc = ast.get_docstring(tree) or ""
    lines = [l.strip() for l in doc.splitlines()]
    summ = [l[len("SUMMARY:"):].strip() for l in lines if l.startswith("SUMMARY:")]
    why = [l[len("WHY:"):].strip() for l in lines if l.startswith("WHY:")]
    disc = [l[len("DISCOVERY:"):].strip() for l in lines if l.startswith("DISCOVERY:")]
    if len(summ) != 1 or not summ[0]:
        raise ContractError("the docstring needs exactly one non-empty 'SUMMARY:' line")
    if len(why) != 1 or not why[0]:
        raise ContractError("the docstring needs exactly one non-empty 'WHY:' line")
    if len(disc) > 3:
        raise ContractError("at most 3 'DISCOVERY:' lines")
    consts, funcs = {}, {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            nm = node.targets[0].id
            if nm in ("FAMILY", "PARENT", "KIND", "SEGMENTS", "RULES"):
                try:
                    consts[nm] = _literal(node.value)
                except ValueError as exc:
                    raise ContractError(f"{nm} must be a literal") from exc
        elif isinstance(node, ast.FunctionDef):
            funcs[node.name] = [a.arg for a in node.args.args]
    for nm in ("FAMILY", "PARENT", "KIND", "SEGMENTS", "RULES"):
        if nm not in consts:
            raise ContractError(f"constant {nm} is missing")
    if not isinstance(consts["FAMILY"], str) or not consts["FAMILY"]:
        raise ContractError("FAMILY must be a non-empty string")
    if consts["PARENT"] is not None and not isinstance(consts["PARENT"], str):
        raise ContractError("PARENT must be None or a string (an archive entry id or 'best')")
    if consts["KIND"] not in ("segment", "pass"):
        raise ContractError("KIND must be 'segment' or 'pass'")
    if (not isinstance(consts["SEGMENTS"], list) or not consts["SEGMENTS"] or
            not all(isinstance(s, str) for s in consts["SEGMENTS"])):
        raise ContractError("SEGMENTS must be a non-empty list of strings")
    if not isinstance(consts["RULES"], list) or not all(isinstance(s, str) for s in consts["RULES"]):
        raise ContractError("RULES must be a list of strings")
    if consts["KIND"] == "segment" and funcs.get("build") != ["ctx"]:
        raise ContractError("KIND 'segment' needs 'def build(ctx)'")
    if consts["KIND"] == "pass" and funcs.get("rewrite") != ["ir", "ctx"]:
        raise ContractError("KIND 'pass' needs 'def rewrite(ir, ctx)'")
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                raise ContractError("relative imports are not allowed")
            names = [node.module or ""]
        for nm in names:
            if nm.split(".")[0] not in IMPORT_WHITELIST:
                raise ContractError(f"import of {nm!r} is not allowed (allowed: {sorted(IMPORT_WHITELIST)})")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise ContractError(f"use of {node.id!r} is not allowed")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr.endswith("__"):
            raise ContractError(f"dunder attribute access {node.attr!r} is not allowed")
    return {"summary": summ[0], "why": why[0], "discoveries": disc, **{k.lower(): v for k, v in consts.items()}}


# ================================================================================================ IR (de)serialisation
def ir_to_json(ir) -> list:
    out = []
    for g in ir:
        if not isinstance(g, (tuple, list)) or len(g) != 3:
            raise TypeError(f"gate {g!r} is not a (name, qubits, parameter) triple")
        nm, qs, p = g
        if not isinstance(nm, str):
            raise TypeError(f"gate name {nm!r} is not a string")
        qs = [int(q) for q in qs]
        if p is None:
            pj = None
        else:
            a = np.asarray(p)
            if a.ndim == 0:
                if np.iscomplexobj(a) and float(np.imag(a)) != 0.0:
                    raise TypeError(f"{nm}: complex scalar parameter")
                pj = float(np.real(a))
            else:
                a = a.astype(complex)
                pj = {"re": a.real.tolist(), "im": a.imag.tolist()}
        out.append([nm, qs, pj])
    return out


def ir_from_json(js) -> list:
    out = []
    for nm, qs, p in js:
        if isinstance(p, dict):
            p = np.asarray(p["re"], float) + 1j * np.asarray(p["im"], float)
        out.append((nm, list(qs), p))
    return out


def skeleton(ir) -> list:
    return [[nm, [int(q) for q in qs]] for nm, qs, _ in ir]


def skeleton_sha256(ir) -> str:
    return hashlib.sha256(json.dumps(skeleton(ir), separators=(",", ":")).encode()).hexdigest()


def ir_sha256(ir) -> str:
    return hashlib.sha256(json.dumps(ir_to_json(ir), separators=(",", ":")).encode()).hexdigest()


# ================================================================================================ costs
def counts(ir) -> dict:
    """n_2q, two-qubit depth (longest chain of two-qubit gates; one-qubit gates as wires), n_1q, histogram."""
    level, depth2, n1, n2, hist = {}, 0, 0, 0, {}
    for nm, qs, _ in ir:
        hist[nm] = hist.get(nm, 0) + 1
        if nm in TWO_Q:
            n2 += 1
            a, b = qs
            lv = max(level.get(a, 0), level.get(b, 0)) + 1
            level[a] = level[b] = lv
            depth2 = max(depth2, lv)
        elif nm in ONE_Q:
            n1 += 1
    return {"n_2q": n2, "depth_2q": depth2, "n_1q": n1, "n_gates": len(ir), "gate_hist": dict(sorted(hist.items()))}


def strip_gphase(ir):
    """(ir without the zero-qubit gphase gates, sum of their phases, number of gphase gates removed)."""
    out, total, n = [], 0.0, 0
    for g in ir:
        if g[0] == "gphase":
            total += float(g[2])
            n += 1
        else:
            out.append(g)
    return out, total, n


def apply_passes_keeping_gphase(ir, rewrites) -> list:
    """Assembly path only.  Apply each rewrite (callable ir -> ir) in turn to a list that carries NO zero-qubit
    gphase gate (the programs' scanners read qs[-1] of every gate): the gphase gates are removed before every pass
    (a pass may itself emit some), their phases are accumulated, and ONE ("gphase", [], total) is appended after
    the last pass iff any gphase was seen, so the circuit stays exactly equal, global phase included.  With no
    rewrites the list is returned untouched.  counts() / cost_key() ignore gphase (only n_gates and the histogram
    see it), so no cost key changes."""
    ir = list(ir)
    total, seen = 0.0, 0
    for rw in rewrites:
        ir, ph, n = strip_gphase(ir)
        total, seen = total + ph, seen + n
        ir, ph, n = strip_gphase(list(rw(ir)))
        total, seen = total + ph, seen + n
    if seen:
        ir.append(("gphase", [], total))
    return ir


def cost_key(c: dict) -> list:
    return [c["n_2q"], c["depth_2q"], c["n_1q"]]


_P0 = {}


def minus_ln_p0(ir, n_wires: int) -> dict:
    """-ln P0 on the two Quantinuum devices: h_noisy.engine_P0 applied to a traj_sparse.Engine whose noise events are
    built exactly as in its constructor (ts.ir_events), without the constructor's clean simulation."""
    if not _P0:
        import h_noisy as HN
        _P0.update(HN=HN, ts=HN.ts)
    HN, ts = _P0["HN"], _P0["ts"]
    out = {}
    for dev in DEVICES:
        E = ts.Engine.__new__(ts.Engine)
        E.gates, E.n, E.device = list(ir), int(n_wires), dev
        E.events, E.budget = ts.ir_events(list(ir), int(n_wires), dev)
        E.ev_p = np.array([sum(p for _, p in e[3]) for e in E.events])
        P0 = HN.engine_P0(E)
        out[dev] = {"P0": P0, "minus_ln_P0": -math.log(P0) if P0 > 0 else float("inf"), "n_events": len(E.events)}
    return out


# ================================================================================================ structural checks
def gate_set_violations(ir) -> list:
    bad = []
    for k, (nm, qs, p) in enumerate(ir):
        if nm in TWO_Q:
            ok = len(qs) == 2 and qs[0] != qs[1]
        elif nm in ONE_Q:
            ok = len(qs) == 1
        elif nm in FREE:
            ok = len(qs) == 0
        else:
            ok = False
        if ok and nm == "unitary":
            a = np.asarray(p) if p is not None else None
            ok = a is not None and a.shape == (2, 2)
            if ok:
                ok = float(np.abs(a.conj().T @ a - np.eye(2)).max()) <= 1e-9 if np.all(np.isfinite(a)) else True
        elif ok and nm in PARAM_GATES:
            ok = p is not None and np.ndim(p) == 0
        elif ok and nm in NOPARAM:
            ok = p is None
        if not ok:
            bad.append(f"gate {k}: {nm} on {list(qs)} with parameter {'None' if p is None else np.shape(p)}")
    return bad


def wire_violations(ir, limit: int) -> list:
    return sorted({int(q) for _, qs, _ in ir for q in qs if not 0 <= int(q) < limit})


def nonfinite(ir) -> bool:
    for nm, qs, p in ir:
        if p is not None and not np.all(np.isfinite(np.asarray(p, dtype=complex))):
            return True
    return False


def affine_residual(irs: dict, quads=(("x+y", "zero", "x", "y"),)) -> dict:
    """X3 on builds with one skeleton: for every quad (p1, p2, m1, m2) max |p(p1) + p(p2) - p(m1) - p(m2)| (mod period;
    default the plan's p(x+y) + p(0) - p(x) - p(y)) and the largest change of a `unitary` matrix between the sets."""
    worst, worst_u, where = 0.0, 0.0, None
    for q in quads:
        r = _affine_quad([irs[n] for n in q])
        if r["worst"] > worst:
            worst = r["worst"]
        if r["worst_u"] > worst_u:
            worst_u = r["worst_u"]
        if where is None and r["where"] is not None:
            where = f"sets {q[0]} + {q[1]} - {q[2]} - {q[3]}: {r['where']}"
    return {"max_residual": worst, "max_unitary_change": worst_u, "first_violation": where, "quads": [list(q) for q in quads],
            "pass": worst <= TOL_X3 and worst_u <= TOL_X3}


def _affine_quad(g4) -> dict:
    worst, worst_u, where = 0.0, 0.0, None
    for k, ((nm, qs, pa), (_, _, pb), (_, _, pc), (_, _, pd)) in enumerate(zip(*g4)):
        if nm == "unitary":
            d = max(float(np.abs(np.asarray(q) - np.asarray(pa)).max()) for q in (pb, pc, pd))
            if d > worst_u:
                worst_u = d
                if d > TOL_X3 and where is None:
                    where = f"gate {k}: unitary on {qs} differs between sets by {d:.3e}"
            continue
        if nm not in PARAM_GATES:
            continue
        per = PARAM_GATES[nm]
        r = float(pa) + float(pb) - float(pc) - float(pd)
        r = abs((r + per / 2) % per - per / 2)
        if r > worst:
            worst = r
            if r > TOL_X3 and where is None:
                where = f"gate {k}: {nm} on {qs} residual {r:.3e}"
    return {"worst": worst, "worst_u": worst_u, "where": where}


# ================================================================================================ simulation (X1)
def sim_ir(ir) -> list:
    """The IR as the simulator executes it (s, sdg -> p(+-pi/2); everything else unchanged)."""
    out = []
    for nm, qs, p in ir:
        if nm == "s":
            out.append(("p", list(qs), np.pi / 2))
        elif nm == "sdg":
            out.append(("p", list(qs), -np.pi / 2))
        else:
            out.append((nm, list(qs), p))
    return out


def rounding_bound(ir) -> dict:
    """c2x4.evaluate.rounding_bound on the executed list, with cz costed as cp(pi) (sparse_sim multiplies by
    exp(i pi)) and each gphase as one non-permutation one-qubit gate (see the module docstring)."""
    import h_circuits as HC
    HC._c2x4()                                                    # c2x4 import with its disk cache redirected
    from c2x4 import evaluate as CE
    lst = []
    for nm, qs, p in sim_ir(ir):
        if nm == "cz":
            lst.append(("cp", list(qs), np.pi))
        elif nm == "gphase":
            lst.append(("p", [0], float(p)))
        else:
            lst.append((nm, list(qs), p))
    rb = CE.rounding_bound(lst)
    rb["source"] = "c2x4.evaluate.rounding_bound (cz as cp(pi), gphase as one 1q non-permutation gate)"
    return rb


def simulate_columns(ir, n_wires: int, inputs: list, tau_col: float = TAU_COL, batch: int = SIM_BATCH):
    """Joint pruned simulation of unit input vectors [(idx int64, amp complex)] -> (outputs [(strings sorted,
    amps)], prune bound per column (certified, see module docstring), stats)."""
    from skqd.sparse_sim import SparseState, apply_ir
    g = sim_ir(ir)
    outs, bounds = [None] * len(inputs), np.zeros(len(inputs))
    st_max, n_events, t0 = 0, 0, time.time()
    mask = (np.int64(1) << np.int64(n_wires)) - 1
    for b0 in range(0, len(inputs), batch):
        cols = list(range(b0, min(len(inputs), b0 + batch)))
        N = len(cols)
        na = max(1, int(math.ceil(math.log2(N)))) if N > 1 else 1
        if n_wires + na > 62:
            raise ValueError("register plus column qubits exceed 62")
        idx = np.concatenate([np.asarray(inputs[c][0], np.int64) | (np.int64(j) << np.int64(n_wires))
                              for j, c in enumerate(cols)])
        amp = np.concatenate([np.asarray(inputs[c][1], complex) for c in cols]) / math.sqrt(N)
        o = np.argsort(idx, kind="stable")
        st = SparseState(n_wires + na, idx=idx[o], amp=amp[o])
        tau = tau_col / math.sqrt(N)
        acc = np.zeros(N)
        for k in range(0, len(g), PRUNE_EVERY):
            apply_ir(st, g[k:k + PRUNE_EVERY])
            st.to_sparse()
            st_max = max(st_max, int(st.max_support))
            small = np.abs(st.amp) < tau
            if small.any():
                col = (st.idx[small] >> np.int64(n_wires)).astype(np.int64)
                acc += np.sqrt(np.bincount(col, weights=np.abs(st.amp[small]) ** 2, minlength=N)[:N])
                st.idx, st.amp = st.idx[~small], st.amp[~small]
                n_events += 1
            st.max_support = int(st.idx.size)
        st.to_sparse()
        col = (st.idx >> np.int64(n_wires)).astype(np.int64)
        strings = st.idx & mask
        amp = st.amp * math.sqrt(N)
        cuts = np.searchsorted(col, np.arange(N + 1))
        for j, c in enumerate(cols):
            outs[c] = (strings[cuts[j]:cuts[j + 1]], amp[cuts[j]:cuts[j + 1]])
        bounds[cols] = acc * math.sqrt(N)
    return outs, bounds, {"max_support": st_max, "prune_events": n_events, "sim_wall_s": time.time() - t0,
                          "n_columns": len(inputs), "batch": batch, "tau_col": tau_col, "every": PRUNE_EVERY}


def _isin_sorted(x, sorted_ref):
    pos = np.searchsorted(sorted_ref, x)
    pos = np.minimum(pos, len(sorted_ref) - 1)
    return sorted_ref[pos] == x


class Comparison:
    """Accumulates (output, target) column pairs; errors with one common phase are computed at the end."""

    def __init__(self, valid_sorted):
        self.valid = valid_sorted
        self.rows = []

    def add(self, label, sector_key, strings, amps, tcodes, tvals, prune_bound):
        inval = ~_isin_sorted(strings, self.valid)
        outside2 = float(np.sum(np.abs(amps[inval]) ** 2))
        vs, vv = strings[~inval], amps[~inval]
        o = np.argsort(tcodes)
        tc, tv = np.asarray(tcodes, np.int64)[o], np.asarray(tvals, complex)[o]
        nz = tv != 0
        tc, tv = tc[nz], tv[nz]
        pos = np.searchsorted(vs, tc)
        posc = np.minimum(pos, max(len(vs) - 1, 0))
        hit = (pos < len(vs)) & (vs[posc] == tc) if len(vs) else np.zeros(len(tc), bool)
        tal = np.zeros(len(vv), complex)
        tal[posc[hit]] = tv[hit]
        self.rows.append({"label": label, "sector": sector_key, "v": vv, "t": tal,
                          "unmatched_t2": float(np.sum(np.abs(tv[~hit]) ** 2)), "outside2": outside2,
                          "overlap": complex(np.vdot(tal, vv)), "prune": float(prune_bound)})

    @staticmethod
    def _err(r, ph):
        d = r["v"] * np.exp(-1j * ph) - r["t"]
        return math.sqrt(float(np.sum(np.abs(d) ** 2)) + r["unmatched_t2"])

    def result(self, rb: float, groups=None) -> dict:
        """groups: list of row-index lists that share one phase (default: all rows one group)."""
        groups = groups or [list(range(len(self.rows)))]
        per, phases = [None] * len(self.rows), []
        for gidx in groups:
            ov = sum(self.rows[i]["overlap"] for i in gidx)
            ph = float(np.angle(ov)) if abs(ov) > 0 else 0.0
            phases.append(ph)
            for i in gidx:
                per[i] = ph
        errs, errs_raw, errs_sec = [], [], []
        sec_ph = {}
        for sk in sorted({r["sector"] for r in self.rows}):
            ov = sum(r["overlap"] for r in self.rows if r["sector"] == sk)
            sec_ph[sk] = float(np.angle(ov)) if abs(ov) > 0 else 0.0
        for i, r in enumerate(self.rows):
            tail = math.sqrt(r["outside2"]) + r["prune"] + rb
            errs.append(self._err(r, per[i]) + tail)
            errs_raw.append(self._err(r, 0.0) + tail)
            errs_sec.append(self._err(r, sec_ph[r["sector"]]) + tail)
        errs = np.array(errs)
        bad = [self.rows[i]["label"] for i in np.flatnonzero(~(errs <= TOL_X1))]
        by_sec = {}
        for sk in sorted({r["sector"] for r in self.rows}):
            ii = [i for i, r in enumerate(self.rows) if r["sector"] == sk]
            by_sec[sk] = {"max_error": float(np.max(errs[ii])), "n_columns": len(ii),
                          "max_error_own_sector_phase": float(np.max(np.array(errs_sec)[ii])),
                          "phase": sec_ph[sk]}
        finite = bool(np.all(np.isfinite(errs)))
        return {"max_error": float(np.max(errs)) if finite else float("nan"),
                "max_error_phase_included": float(np.max(errs_raw)),
                "max_error_per_sector_phase": float(np.max(errs_sec)),
                "n_columns": len(self.rows), "n_columns_failing": len(bad), "failing_columns_first": bad[:5],
                "max_outside_weight_X5": float(max(r["outside2"] for r in self.rows)),
                "max_prune_bound": float(max(r["prune"] for r in self.rows)), "rounding_bound": rb,
                "global_phases": phases, "per_sector": by_sec, "finite": finite}


# ================================================================================================ parent-side problem data
_PB = {}
_INPUTS = {}


def problem(enc: str, Lx: int) -> dict:
    """Codes of the basis, valid states of both sectors, n_wires (H3 builder, read only)."""
    key = (enc, int(Lx))
    if key not in _PB:
        import h_circuits as HC
        b = HC.get_builder(enc, Lx)
        codes = np.asarray(b.codes, np.int64)
        secs = {tb: U.sector(Lx, tb) for tb in (0, 2)}
        valid = np.sort(np.concatenate([codes[secs[tb].idx] for tb in (0, 2)]))
        _PB[key] = {"codes": codes, "valid": valid, "n_wires": int(b.n_wires), "n_data": int(b.n_data),
                    "sec_codes": {tb: codes[secs[tb].idx] for tb in (0, 2)}}
    return _PB[key]


def operator_inputs(case: U.Case):
    """Checked inputs of an operator-exact case: per sector the positions, the superpositions and their seeds."""
    if case.Lx not in _INPUTS:
        _INPUTS[case.Lx] = {tb: U.checked_states(case.Lx, tb) for tb in (0, 2)}
    return _INPUTS[case.Lx]


# ================================================================================================ X1 units (A1.3)
def x1_plan(case: U.Case, ir) -> dict:
    """Simulated columns and checked rows of one X1 unit.  Operator-exact inputs are reduced to their distinct patterns
    on the qubits the circuit touches (the circuit acts as identity elsewhere) and lifted afterwards; row =
    (kind, label, sector key, column index, bits to lift, twoB, position or superposition index)."""
    pb = problem(case.encoding, case.Lx)
    if case.klass == "start":
        return {"cols": [(np.array([0], np.int64), np.array([1.0 + 0j]))],
                "meta": [("start", None, f"B={case.twoB // 2}", 0, 0, case.twoB, 0)], "touched": None}
    S = sorted({int(q) for _, qs, _ in ir for q in qs})
    maskS = int(sum(1 << q for q in S))
    cols, meta, pat_col = [], [], {}
    inputs = operator_inputs(case)
    for tb in (0, 2):
        pos, sups, _ = inputs[tb]
        sc = pb["sec_codes"][tb]
        for p in pos:
            c = int(sc[p])
            pat = c & maskS
            if pat not in pat_col:
                pat_col[pat] = len(cols)
                cols.append((np.array([pat], np.int64), np.array([1.0 + 0j])))
            meta.append(("basis", f"B={tb // 2} s={int(p)}", f"B={tb // 2}", pat_col[pat], c & ~maskS, tb, int(p)))
        o = np.argsort(sc)
        for j, cvec in enumerate(sups):
            cols.append((sc[o], cvec[o]))
            meta.append(("super", f"B={tb // 2} superposition {j}", f"B={tb // 2}", len(cols) - 1, 0, tb, j))
    return {"cols": cols, "meta": meta, "touched": S}


def x1_block(case: U.Case, ir, angles: dict, signs, plan: dict, c0: int, c1: int, batch: int) -> tuple:
    """Simulate the columns [c0, c1) (c0 a multiple of `batch`, so the batches are those of a single-process run) and
    return (rows, stats): one Comparison row per checked input whose column lies in the block, with its row index."""
    pb = problem(case.encoding, case.Lx)
    outs, bounds, stats = simulate_columns(ir, case.wire_limit, plan["cols"][c0:c1], batch=batch)
    mine = [(mi, m) for mi, m in enumerate(plan["meta"]) if c0 <= m[3] < c1]
    tgt = {}
    if case.klass == "start":
        v = U.start_vector(case.Lx, case.start, signs, angles.get("a"))
        tv = U.apply_factors(case.Lx, case.twoB, U.factor_thetas(case, angles), v)
        nz = np.flatnonzero(tv)
        tgt[0] = (pb["sec_codes"][case.twoB][nz], tv[nz])
    else:
        thetas = U.factor_thetas(case, angles)
        inputs = operator_inputs(case)
        for tb in (0, 2):
            sc = pb["sec_codes"][tb]
            rows_b = [(mi, m) for mi, m in mine if m[0] == "basis" and m[5] == tb]
            if rows_b:
                E_ = np.zeros((len(sc), len(rows_b)), complex)
                E_[[m[6] for _, m in rows_b], np.arange(len(rows_b))] = 1.0
                T = U.apply_factors(case.Lx, tb, thetas, E_)
                for j, (mi, _) in enumerate(rows_b):
                    nzt = np.flatnonzero(T[:, j])
                    tgt[mi] = (sc[nzt], T[nzt, j])
            for mi, m in mine:
                if m[0] == "super" and m[5] == tb:
                    tgt[mi] = (sc, U.apply_factors(case.Lx, tb, thetas, inputs[tb][1][m[6]]))
    cmp = Comparison(pb["valid"])
    idx = []
    for mi, (kind, label, sk, ci, rest, tb, _) in mine:
        s, a = outs[ci - c0]
        if kind == "basis" and rest:
            s = s | np.int64(rest)
            o = np.argsort(s, kind="stable")
            s, a = s[o], a[o]
        if kind == "start":
            label = f"start signs={list(signs)}"
        tc, tv = tgt[mi]
        cmp.add(label, sk, s, a, tc, tv, bounds[ci - c0])
        idx.append(mi)
    for r, mi in zip(cmp.rows, idx):
        r["mi"] = mi
    return cmp.rows, stats


def save_rows(path, rows):
    """Scratch file of one job: per row the output and the target on the valid states (never norms alone)."""
    lens = np.array([len(r["v"]) for r in rows], np.int64)
    cat = (lambda k: np.concatenate([r[k] for r in rows]) if rows else np.zeros(0, complex))
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "wb") as fh:
        np.savez(fh, mi=np.array([r["mi"] for r in rows], np.int64), lens=lens, v=cat("v"), t=cat("t"),
                 unmatched_t2=np.array([r["unmatched_t2"] for r in rows]),
                 outside2=np.array([r["outside2"] for r in rows]),
                 overlap=np.array([r["overlap"] for r in rows], complex),
                 prune=np.array([r["prune"] for r in rows]),
                 label=np.array([r["label"] for r in rows], dtype=str),
                 sector=np.array([r["sector"] for r in rows], dtype=str))
    os.replace(tmp, path)


def load_rows(path) -> list:
    with np.load(path, allow_pickle=False) as z:
        cuts = np.concatenate([[0], np.cumsum(z["lens"])])
        v, t = z["v"], z["t"]
        return [{"mi": int(z["mi"][i]), "v": v[cuts[i]:cuts[i + 1]], "t": t[cuts[i]:cuts[i + 1]],
                 "unmatched_t2": float(z["unmatched_t2"][i]), "outside2": float(z["outside2"][i]),
                 "overlap": complex(z["overlap"][i]), "prune": float(z["prune"][i]), "label": str(z["label"][i]),
                 "sector": str(z["sector"][i])} for i in range(len(z["mi"]))]


def x1_merge(block_rows: list, rb: float, valid_sorted, n_rows: int) -> dict:
    """ONE global phase per unit from the sum of all overlaps (rows in the single-process order), then every error;
    the error with one phase per job is reported as a diagnostic (max_error_phase_per_job)."""
    rows, owner = [], []
    for j, br in enumerate(block_rows):
        rows += br
        owner += [j] * len(br)
    o = sorted(range(len(rows)), key=lambda i: rows[i]["mi"])
    cmp = Comparison(valid_sorted)
    cmp.rows = [rows[i] for i in o]
    own = [owner[i] for i in o]
    if [r["mi"] for r in cmp.rows] != list(range(n_rows)):
        raise RuntimeError("X1 merge: the rows of the jobs do not cover the checked inputs exactly once")
    res = cmp.result(rb)
    groups = [[i for i, w in enumerate(own) if w == j] for j in sorted(set(own))]
    res["max_error_phase_per_job"] = cmp.result(rb, groups=groups)["max_error"]
    res["n_jobs"] = len(block_rows)
    return res


def _code_hash() -> str:
    """sha256 of the code that decides an X1 result (functions of this module and hc_units, files of the simulator,
    the targets and the rounding bound): part of every cache key."""
    import inspect
    h = hashlib.sha256()
    for f in (sim_ir, rounding_bound, simulate_columns, _isin_sorted, Comparison, x1_plan, x1_block, x1_merge,
              U.checked_states, U.apply_factors, U.start_vector, U.start_object, U.factor_thetas):
        h.update(inspect.getsource(f).encode())
    import h_ansatz
    import h_noiseless
    from skqd import sparse_sim
    for m in (h_ansatz, h_noiseless, sparse_sim):
        h.update(pathlib.Path(m.__file__).read_bytes())
    h.update(json.dumps([TOL_X1, TAU_COL, PRUNE_EVERY, U.N_STATES_2X4, U.N_SUPER_2X4, U.SEED_STATES,
                         U.SEED_SUPER]).encode())
    return h.hexdigest()


_CODE_HASH = []


def x1_key(case: U.Case, signs, angles: dict, ir, batch: int) -> str:
    if not _CODE_HASH:
        _CODE_HASH.append(_code_hash())
    d = {"code": _CODE_HASH[0], "encoding": case.encoding, "class": case.klass, "case": case.key,
         "signs": [int(s) for s in signs], "angles": {k: repr(float(v)) for k, v in sorted(angles.items())
                                                      if not k.startswith("_")},
         "ir": ir_sha256(ir), "batch": int(batch)}
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def _cache_path(key):
    return os.path.join(CACHE_DIR, key[:2], f"{key}.json")


def cache_get(key):
    p = _cache_path(key)
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        d = json.load(fh)
    r = dict(d["result"])
    r["cached"] = os.path.relpath(p, STUDY)
    return r


def cache_put(key, result, origin):
    import hc_common as C
    C.dump({"key": key, "result": result, "origin": origin, "provenance": C.provenance()}, _cache_path(key))


def _x1_job(spec):
    """Pool / in-process job: one block of one X1 unit -> scratch file + timing.  The job first writes its process id
    to <out>.pid, so that a pool worker killed by the system (out of memory) is traced to the job it was running."""
    with open(spec["out"] + ".pid", "w") as fh:
        fh.write(str(os.getpid()))
    t0, c0 = time.time(), time.process_time()
    case = U.get_case(spec["task"], spec["case"])
    ir = ir_from_json(spec["ir"])
    plan = x1_plan(case, ir)
    rows, stats = x1_block(case, ir, spec["angles"], tuple(spec["signs"]), plan, spec["c0"], spec["c1"],
                           spec["batch"])
    save_rows(spec["out"], rows)
    return {"out": spec["out"], "block": spec["block"], "wall_s": time.time() - t0,
            "cpu_s": time.process_time() - c0, "max_support": stats["max_support"],
            "prune_events": stats["prune_events"], "n_columns": spec["c1"] - spec["c0"], "pid": os.getpid(),
            "core": sorted(os.sched_getaffinity(0))}


def _pin(q):
    core = q.get()
    if core is not None:
        os.sched_setaffinity(0, {int(core)})


class _Sync:
    """In-process stand-in of a pool (the single-process run)."""

    def submit(self, fn, *a):
        import concurrent.futures as cf
        f = cf.Future()
        f.set_result(fn(*a))
        return f

    def shutdown(self, *a, **k):
        pass


def make_pool(jobs, cores):
    if jobs <= 1:
        return _Sync()                              # X1 in this process (its affinity is the caller's choice)
    import concurrent.futures as cf
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    for k in range(jobs):
        q.put(None if not cores else int(cores[k % len(cores)]))
    return cf.ProcessPoolExecutor(max_workers=jobs, mp_context=ctx, initializer=_pin, initargs=(q,))


def _kill_pool(ex):
    procs = getattr(ex, "_processes", None) or {}
    ex.shutdown(wait=False, cancel_futures=True)
    for p in list(procs.values()):
        p.terminate()


def _pool_broken(f) -> bool:
    from concurrent.futures.process import BrokenProcessPool
    return f.done() and not f.cancelled() and isinstance(f.exception(), BrokenProcessPool)


def killed_message(returncode) -> str:
    """Detail string of a worker process that died without a report (build worker or X1 pool worker)."""
    if returncode is not None and returncode < 0:
        return f"worker killed (signal {-returncode}), likely out of memory; return code {returncode}"
    return f"worker died without a report; return code {returncode}"


def _killed_jobs(lost, procs, out_of) -> dict:
    """The pool broke: which of the lost (key, block) jobs ran in a process that died by itself?  Each job wrote its
    pid to <out>.pid; a worker the pool terminated on breaking ends with -SIGTERM, the dead one with its own code.
    -> {(key, block): returncode}; empty when no lost job can be traced (the caller then fails loudly)."""
    dead = {}
    for p in procs.values():
        p.join(timeout=5)
        if p.exitcode not in (None, 0, -signal.SIGTERM):
            dead[p.pid] = p.exitcode
    out = {}
    for key, bi in lost:
        pf = out_of(key, bi) + ".pid"
        if os.path.exists(pf):
            pid = int(pathlib.Path(pf).read_text().strip() or -1)
            if pid in dead:
                out[(key, bi)] = dead[pid]
    return out


def run_x1_units(units, jobs=1, cores=None, heavy_mode="run", block_batches=None, fail_fast=False, use_cache=True,
                 log=None, origin=None, stop_on_kill=False) -> tuple:
    """Run X1 units {key, task, case (key), ir (IR), angles, signs, set, batch, order} as jobs.  Returns
    ({key: result | {'queued': entry path}}, timing rows).  Batch 0 of every unit runs first and is timed; the
    unit is heavy when (batch-0 core-seconds) x (number of batches) > HEAVY_S; the remaining batches form blocks of
    about BLOCK_TARGET_S (or `block_batches`); light blocks are scheduled before heavy ones.  Scratch files live in
    SCRATCH_DIR/<key>/ until the merge, so a stopped run resumes; heavy units go to QUEUE_DIR/pending/ when
    heavy_mode == 'defer'.  A job exception propagates (never swallowed).  A pool worker that dies (killed by the
    system, normally for memory) breaks the pool: the unit whose job ran in the dead process gets the result
    {'worker_killed': True, 'returncode', 'message', 'block'} (never cached), its other blocks are dropped, the jobs of
    other units that were in flight are run again in a new pool, and the run continues (stops when stop_on_kill).  A
    broken pool that cannot be traced to one job raises."""
    import concurrent.futures as cf
    import heapq
    import hc_common as C
    say = log or (lambda *_: None)
    results, timing, st = {}, [], {}
    ready = []
    for u in units:
        case = U.get_case(u["task"], u["case"])
        rec = {"key": u["key"], "task": u["task"], "case": u["case"], "signs": list(u["signs"]), "set": u["set"],
               "lattice": f"2x{case.Lx}", "klass": case.klass}
        if use_cache:
            hit = cache_get(u["key"])
            if hit is not None:
                results[u["key"]] = hit
                timing.append({**rec, "cached": hit["cached"], "core_s": 0.0, "wall_s": 0.0, "n_jobs": 0})
                continue
        plan = x1_plan(case, u["ir"])
        ncol = len(plan["cols"])
        nb = -(-ncol // u["batch"])
        sdir = os.path.join(SCRATCH_DIR, u["key"])
        os.makedirs(sdir, exist_ok=True)
        pj = os.path.join(sdir, "plan.json")
        blocks = C.load(pj)["blocks"] if os.path.exists(pj) else [[0, min(u["batch"], ncol)]]
        s = {"u": u, "case": case, "plan_n_cols": ncol, "n_rows": len(plan["meta"]), "n_batches": nb, "blocks": [tuple(b) for b in blocks],
             "planned": os.path.exists(pj), "done": {}, "sdir": sdir, "rec": rec, "heavy": None,
             "rb": rounding_bound(u["ir"])["rounding_bound"], "valid": problem(case.encoding, case.Lx)["valid"]}
        if s["planned"]:
            s["heavy"] = C.load(pj)["heavy"]
            s["batch0_cpu_s"] = C.load(pj)["batch0_cpu_s"]
        for bi, (a, b) in enumerate(s["blocks"]):
            f = os.path.join(sdir, f"block{bi:04d}.npz")
            if os.path.exists(f) and os.path.exists(f + ".json"):
                s["done"][bi] = C.load(f + ".json")
                s["done"][bi]["resumed"] = True
        st[u["key"]] = s
    def push(key, bi):
        s = st[key]
        pr = 0 if bi == 0 else (2 if s["heavy"] else 1)
        heapq.heappush(ready, (pr, s["u"]["order"], bi, key))

    def spec(key, bi):
        s = st[key]
        u = s["u"]
        a, b = s["blocks"][bi]
        return {"task": u["task"], "case": u["case"], "ir": ir_to_json(u["ir"]), "angles": u["angles"],
                "signs": list(u["signs"]), "c0": a, "c1": b, "batch": u["batch"], "block": bi,
                "out": os.path.join(s["sdir"], f"block{bi:04d}.npz")}

    def plan_rest(key):
        s = st[key]
        t0 = s["done"][0]["cpu_s"]
        s["batch0_cpu_s"] = t0
        s["heavy"] = bool(t0 * s["n_batches"] > HEAVY_S)
        rest = s["n_batches"] - 1
        k = block_batches or max(1, min(int(BLOCK_TARGET_S // max(t0, 1e-6)), -(-rest // max(1, jobs))))
        bsz = s["u"]["batch"]
        ncol = s["plan_n_cols"]
        start = s["blocks"][0][1]
        while start < ncol:
            end = min(ncol, start + k * bsz)
            s["blocks"].append((start, end))
            start = end
        s["planned"] = True
        C.dump({"blocks": [list(b) for b in s["blocks"]], "heavy": s["heavy"], "batch0_cpu_s": t0,
                "n_batches": s["n_batches"], "unit": {k_: v for k_, v in s["rec"].items()}},
               os.path.join(s["sdir"], "plan.json"))
        say(f"  X1 unit {s['rec']['case']} signs={s['rec']['signs']} set={s['rec']['set']}: batch0 {t0:.1f} core-s x "
            f"{s['n_batches']} batches -> {'HEAVY' if s['heavy'] else 'light'}, {len(s['blocks'])} blocks")

    def finish(key):
        s = st[key]
        brs = [load_rows(os.path.join(s["sdir"], f"block{bi:04d}.npz")) for bi in range(len(s["blocks"]))]
        res = x1_merge(brs, s["rb"], s["valid"], s["n_rows"])
        jr = [s["done"][bi] for bi in range(len(s["blocks"]))]
        res["jobs"] = [{k_: v for k_, v in j.items() if k_ != "out"} for j in jr]
        res["max_support"] = max(j["max_support"] for j in jr)
        res["n_simulated_columns"] = s["plan_n_cols"]
        core = sum(j["cpu_s"] for j in jr)
        wall = sum(j["wall_s"] for j in jr)
        res["core_s"], res["wall_s"] = core, wall
        cache_put(key, res, {**(origin or {}), **s["rec"]})
        for bi in range(len(s["blocks"])):
            for f in (f"block{bi:04d}.npz", f"block{bi:04d}.npz.json", f"block{bi:04d}.npz.pid"):
                p = os.path.join(s["sdir"], f)
                if os.path.exists(p):
                    os.unlink(p)
        for f in ("plan.json",):
            p = os.path.join(s["sdir"], f)
            if os.path.exists(p):
                os.unlink(p)
        os.rmdir(s["sdir"])
        results[key] = res
        timing.append({**s["rec"], "cached": None, "core_s": core, "wall_s": wall, "n_jobs": len(jr),
                       "max_job_wall_s": max(j["wall_s"] for j in jr), "batch0_cpu_s": s.get("batch0_cpu_s"),
                       "n_batches": s["n_batches"], "est_core_s": (s.get("batch0_cpu_s") or 0) * s["n_batches"],
                       "heavy": s["heavy"], "resumed_blocks": sum(1 for j in jr if j.get("resumed")),
                       "max_error": res["max_error"]})
        return res

    def queue(key):
        s = st[key]
        os.makedirs(os.path.join(QUEUE_DIR, "pending"), exist_ok=True)
        p = os.path.join(QUEUE_DIR, "pending", f"{key}.json")
        u = s["u"]
        C.dump({"key": key, "task": u["task"], "case": u["case"], "signs": list(u["signs"]), "set": u["set"],
                "angles": u["angles"], "batch": u["batch"], "order": u["order"], "ir": ir_to_json(u["ir"]),
                "origin": origin, "est_core_s": s["batch0_cpu_s"] * s["n_batches"]}, p)
        results[key] = {"queued": os.path.relpath(p, STUDY)}
        timing.append({**s["rec"], "queued": True, "est_core_s": s["batch0_cpu_s"] * s["n_batches"],
                       "heavy": True})

    for key, s in st.items():
        if s["planned"] and s["heavy"] and heavy_mode == "defer":
            queue(key)
            continue
        if all(bi in s["done"] for bi in range(len(s["blocks"]))) and s["planned"]:
            finish(key)
            continue
        if 0 in s["done"] and not s["planned"]:
            plan_rest(key)
        for bi in range(len(s["blocks"])):
            if bi not in s["done"]:
                push(key, bi)
    if not ready:
        return results, timing
    ex = make_pool(jobs, cores)
    inflight, stop, procs = {}, None, {}
    try:
        while (ready or inflight) and stop is None:
            while ready and len(inflight) < max(1, jobs):
                _, _, bi, key = heapq.heappop(ready)
                inflight[ex.submit(_x1_job, spec(key, bi))] = (key, bi)
                procs.update(getattr(ex, "_processes", None) or {})
            done, _ = cf.wait(list(inflight), return_when=cf.FIRST_COMPLETED)
            if any(_pool_broken(f) for f in done):
                cf.wait(list(inflight))                     # a broken pool fails every job in flight
                done = set(inflight)
            lost = []
            for f in done:
                key, bi = inflight.pop(f)
                if _pool_broken(f):
                    lost.append((key, bi, f))
                    continue
                r = f.result()
                C.dump(r, r["out"] + ".json")
                s = st[key]
                s["done"][bi] = r
                if r["wall_s"] >= JOB_LIMIT_S:
                    say(f"  WARNING: job {s['rec']['case']} block {bi} took {r['wall_s']:.0f} s >= {JOB_LIMIT_S:.0f}")
                if bi == 0 and not s["planned"]:
                    plan_rest(key)
                    if s["heavy"] and heavy_mode == "defer":
                        queue(key)
                        continue
                    for b2 in range(1, len(s["blocks"])):
                        push(key, b2)
                if s["planned"] and all(b in s["done"] for b in range(len(s["blocks"]))):
                    res = finish(key)
                    if fail_fast and not (np.isfinite(res["max_error"]) and res["max_error"] <= TOL_X1):
                        stop = key
            if lost:                                        # a pool worker died (process death, not an exception)
                mt = getattr(ex, "_executor_manager_thread", None)
                _kill_pool(ex)
                if mt is not None:
                    mt.join(timeout=60)                     # it reaps the workers: their exit codes are final
                kills = _killed_jobs([(k, b) for k, b, _ in lost], procs,
                                     lambda k, b: os.path.join(st[k]["sdir"], f"block{b:04d}.npz"))
                if not kills:
                    raise lost[0][2].exception()            # not traceable to one job: fail loudly
                for (key, bi), rc in sorted(kills.items()):
                    if key in results:
                        continue
                    msg = killed_message(rc)
                    results[key] = {"worker_killed": True, "returncode": rc, "message": msg, "block": bi}
                    timing.append({**st[key]["rec"], "worker_killed": True, "returncode": rc, "block": bi})
                    say(f"  X1 unit {st[key]['rec']['case']} signs={st[key]['rec']['signs']} "
                        f"set={st[key]['rec']['set']} block {bi}: {msg}")
                    if stop_on_kill and stop is None:
                        stop = key
                gone = {k for (k, _) in kills}
                ready[:] = [t for t in ready if t[3] not in gone]
                heapq.heapify(ready)
                for key, bi, _ in lost:
                    if key not in gone:
                        push(key, bi)                       # innocent job of the broken pool: run it again
                procs = {}
                if ready and stop is None:
                    ex = make_pool(jobs, cores)
    except BaseException:
        _kill_pool(ex)
        raise
    if stop is not None:
        _kill_pool(ex)
    else:
        ex.shutdown(wait=True)
    return results, timing


def run_queue(jobs=1, cores=None, block_batches=None, log=None) -> list:
    """Run every pending heavy-queue entry (resumable); each finished entry moves to QUEUE_DIR/done/ with its result
    summary, and its X1 result is in the cache under its key.  An entry whose pool worker was killed (memory) stays
    pending and is returned with max_error nan and its 'worker_killed' message."""
    import hc_common as C
    pend = sorted(pathlib.Path(QUEUE_DIR, "pending").glob("*.json")) if os.path.isdir(
        os.path.join(QUEUE_DIR, "pending")) else []
    ents = [C.load(p) for p in pend]
    units = [{"key": e["key"], "task": e["task"], "case": e["case"], "ir": ir_from_json(e["ir"]),
              "angles": e["angles"], "signs": tuple(e["signs"]), "set": e["set"], "batch": e["batch"],
              "order": e["order"]} for e in ents]
    res, timing = run_x1_units(units, jobs, cores, "run", block_batches, False, True, log, {"queue": True})
    out = []
    for p, e in zip(pend, ents):
        r = res[e["key"]]
        if r.get("worker_killed"):
            out.append({"key": e["key"], "case": e["case"], "max_error": float("nan"),
                        "worker_killed": r["message"]})
            continue
        os.makedirs(os.path.join(QUEUE_DIR, "done"), exist_ok=True)
        C.dump({**{k: v for k, v in e.items() if k != "ir"}, "max_error": r["max_error"],
                "pass": bool(np.isfinite(r["max_error"]) and r["max_error"] <= TOL_X1), "core_s": r.get("core_s")},
               os.path.join(QUEUE_DIR, "done", p.name))
        p.unlink()
        out.append({"key": e["key"], "case": e["case"], "max_error": r["max_error"]})
    return out


# ================================================================================================ X4 coverage (A1.2)
def coverage(case: U.Case, n_random: int) -> dict:
    """X4 (Amendment A1.2): the X1 set indices to use (random sets 0..n_random-1, extended up to MAX_SETS while rule 1
    or 2 fails) and the coverage record.  Rule 1: every slot (reachable state before a factor; the reachable sets are
    sign independent, checked) has amplitude >= COVER_MIN in at least one (set, sign pattern).  Rule 2: per sign
    pattern every slot is covered (>= COVER_MIN in a set) or a structural zero (<= ZERO_MAX in every set used, with
    at least ZERO_MIN_SETS sets); a slot in between flags the case."""
    if case.klass != "start":
        return {"sets": list(range(n_random)), "applies": False}
    sps = case.sign_patterns()
    Ss = {sp: U.reachable_sets(case.Lx, case.start, sp, case.factors) for sp in sps}
    S = Ss[sps[0]]
    same = all(all(np.array_equal(a, b) for a, b in zip(S, Ss[sp])) for sp in sps)
    if not same:
        raise RuntimeError(f"{case.key}: reachable sets differ between sign patterns (X4 assumes they do not)")
    per = {sp: [np.zeros(len(s)) for s in S] for sp in sps}

    def classes(n_used):
        out = {}
        for sp in sps:
            allv = np.concatenate(per[sp]) if S else np.zeros(0)
            cov = allv >= COVER_MIN
            zero = (allv <= ZERO_MAX) & (n_used >= ZERO_MIN_SETS)
            out[sp] = {"covered": int(cov.sum()), "structural_zero": int(zero.sum()),
                       "between": int((~cov & ~zero).sum()), "n_slots": int(allv.size),
                       "largest_structural_zero": float(allv[zero].max()) if zero.any() else None,
                       "smallest_covered": float(allv[cov].min()) if cov.any() else None,
                       "between_first": sorted(float(x) for x in allv[~cov & ~zero])[:5],
                       "structural_zero_per_factor": [int(np.sum((p <= ZERO_MAX) & (n_used >= ZERO_MIN_SETS)))
                                                      for p in per[sp]]}
        union = [np.max([per[sp][k] for sp in sps], axis=0) for k in range(len(S))]
        un = int(sum(int(np.sum(u < COVER_MIN)) for u in union))
        return out, un

    n_used = 0
    for si in range(U.MAX_SETS):
        if si >= n_random:
            cl, un = classes(n_used)
            if un == 0 and all(c["between"] == 0 for c in cl.values()):
                break
        ang = U.angle_set(case, si)
        th = U.factor_thetas(case, ang)
        for sp in sps:
            psi = U.start_vector(case.Lx, case.start, sp, ang.get("a"))
            for k in range(len(S)):
                per[sp][k] = np.maximum(per[sp][k], np.abs(psi[S[k]]))
                if k < len(th):
                    psi = U.apply_factors(case.Lx, case.twoB, [th[k]], psi)
        n_used = si + 1
    cl, un = classes(n_used)
    rule1, rule2 = un == 0, all(c["between"] == 0 for c in cl.values())
    best = [np.max([per[sp][k] for sp in sps], axis=0) for k in range(len(S))]
    return {"sets": list(range(max(n_random, n_used))), "applies": True, "n_sets_used": max(n_random, n_used),
            "covered": bool(rule1 and rule2), "rule1_union_covered": rule1, "rule2_per_pattern_no_between": rule2,
            "union_uncovered_slots": un, "min_best_amplitude": min(float(b.min()) for b in best if len(b)),
            "reachable_sizes": [int(len(s)) for s in S], "reachable_same_for_all_patterns": same,
            "zero_max": ZERO_MAX, "cover_min": COVER_MIN,
            "per_sign_pattern": [{"signs": list(sp), **cl[sp]} for sp in sps]}


# ================================================================================================ worker
class BuildTimeout(Exception):
    """A build limit that may reject the candidate being built (Amendment A2.3 / A2.4): kind "job" = L2 (one build job
    ran longer than BUILD_JOB_LIMIT_S), kind "total" = L4 (the worker-seconds of the evaluation exceeded
    BUILD_TOTAL_LIMIT_S).  `.index` is the index in the run's job list (for "total": the lowest index among the jobs
    running at the hit, a worker still in start-up counting as about to run the first job of its chunk), `.elapsed_s`
    the time that exceeded `.limit_s` (for "total": the sum of worker-seconds), `.worker_s` the L4 sum at the hit."""

    def __init__(self, kind, index, elapsed_s, limit_s, worker_s=None):
        super().__init__(f"build {kind} limit: {elapsed_s:.1f} s > {limit_s:g} s (job index {index})")
        self.kind, self.index, self.elapsed_s, self.limit_s, self.worker_s = kind, index, elapsed_s, limit_s, worker_s


class BuildFrameworkTimeout(RuntimeError):
    """L1 / L3: a build worker's start-up (phase "startup") or its exit after the last job (phase "end") took longer
    than BUILD_STARTUP_S.  Framework time, not the candidate's: evaluate_program and run_assembly do not catch it, so
    nothing is archived and no verdict is formed (Amendment A2.4)."""

    def __init__(self, phase, worker, elapsed_s, limit_s):
        super().__init__(f"build worker {worker}: {phase} took {elapsed_s:.1f} s > {limit_s:g} s")
        self.phase, self.worker, self.elapsed_s, self.limit_s = phase, worker, elapsed_s, limit_s


def _job_weight(n_factors, chain_len) -> float:
    """Chunk weight of a build job and the term of the retired pooled limit's reference figure (Amendment A2.5)."""
    return float(BUILD_PER_JOB_S + BUILD_PER_FACTOR_S * max(1, int(n_factors)) * (1 + int(chain_len)))


def build_timeout_s(jobs, cases_by_key) -> float:
    """Reference figure of the RETIRED pooled limit (150 s plus the weights of the jobs); it decides nothing since
    Amendment A2.3 (the limits are L1-L4, see worker_limit_hit / total_limit_hit)."""
    return float(BUILD_STARTUP_S + sum(_job_weight(len(cases_by_key[j["case"]].factors), len(j["chain"]))
                                       for j in jobs))


def read_progress(path):
    """The last COMPLETE line of a worker's progress file as a dict ({"phase": "job", "index", "t"} or {"phase": "end",
    "t"}), None if there is none (a last line without its newline is ignored)."""
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError:
        return None
    end = data.rfind(b"\n")
    if end < 0:
        return None
    for line in reversed(data[:end].split(b"\n")):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("phase") in ("job", "end"):
            return rec
    return None


def worker_limit_hit(start, last, now):
    """Amendment A2.3 L1-L3, one pure decision for one RUNNING worker: `start` = the parent's start time of the worker,
    `last` = its last progress line or None, `now` = the parent's clock.  Returns None, or (phase, elapsed_s,
    limit_s) with phase "startup" (L1: no line yet, limit BUILD_STARTUP_S), "job" (L2: last line `job`, limit
    BUILD_JOB_LIMIT_S) or "end" (L3: last line `end`, limit BUILD_STARTUP_S).  A limit is hit only when the elapsed
    time is strictly greater."""
    if last is None:
        phase, el, lim = "startup", now - start, BUILD_STARTUP_S
    elif last["phase"] == "job":
        phase, el, lim = "job", now - last["t"], BUILD_JOB_LIMIT_S
    else:
        phase, el, lim = "end", now - last["t"], BUILD_STARTUP_S
    return (phase, el, lim) if el > lim else None


def total_limit_hit(spans, now, limit):
    """Amendment A2.3 L4, one pure decision: `spans` = [(s_k, e_k or None)] (s_k the parent's start time of worker k,
    e_k the time the parent first saw it finished, None while it runs), `limit` = the limit in worker-seconds or None
    (L4 off: never hits).  Returns None or ("total", worker-seconds, limit) when the sum is strictly above it."""
    if limit is None:
        return None
    tot = sum((now if e is None else e) - s for s, e in spans)
    return ("total", tot, limit) if tot > limit else None


def build_mem_limit_bytes():
    """RLIMIT_AS of a build worker in bytes (env HC_BUILD_MEM_GIB, default BUILD_MEM_GIB_DEFAULT), None = no limit."""
    v = os.environ.get(BUILD_MEM_ENV, "").strip().lower()
    gib = BUILD_MEM_GIB_DEFAULT if v == "" else (0.0 if v in ("none", "off") else float(v))
    return int(gib * 2 ** 30) if gib > 0 else None


_PR_SET_PDEATHSIG = 1                                           # <linux/prctl.h>


def _libc_prctl():
    """libc's prctl (Linux), loaded in the PARENT so that the forked child does not dlopen; None elsewhere."""
    if not sys.platform.startswith("linux"):
        return None
    import ctypes
    return ctypes.CDLL(None, use_errno=True).prctl


def _die_with_parent(prctl, parent_pid):
    """In the forked child, before exec (preexec_fn): the kernel sends SIGKILL to the child when its parent dies
    (PR_SET_PDEATHSIG; it survives the exec), and the child exits at once if the parent died before the call.
    Why: _kill_workers runs only on a Python exception in the parent; a parent ended by a signal (SIGTERM = exit 143,
    SIGKILL, the OOM killer) left its build worker running pinned to its core.  On 2026-12-10 such an orphan (the
    proposer's `--counts` run of spinnet-bulk frameshare/005, parent ended by SIGTERM at 11:57:20) kept core 1 busy
    and the round-5 build worker pinned to core 1 then failed L1 (startup 150.1 s > 150 s)."""
    if prctl is None:
        return
    if prctl(_PR_SET_PDEATHSIG, int(signal.SIGKILL), 0, 0, 0) != 0:
        os._exit(70)                                             # cannot guarantee the property: do not run
    if os.getppid() != parent_pid:
        os._exit(70)


def _start_worker(source_path, header, task, jobs, core=None):
    """Start one build worker (sandboxed subprocess) on `jobs`; returns a handle for _collect_worker.  The worker is
    killed by the kernel when the parent process dies (_die_with_parent), so it never outlives its round."""
    td = tempfile.TemporaryDirectory(prefix="hc-build-")
    d = pathlib.Path(td.name)
    prog, spec, out, meta, work = d / "program.py", d / "jobs.json", d / "out.json", d / "meta.json", d / "cwd"
    progress = d / "progress.jsonl"
    prog.write_bytes(pathlib.Path(source_path).read_bytes())
    spec.write_text(json.dumps({"task": task, "kind": header["kind"], "jobs": jobs}))
    work.mkdir()
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    lim = build_mem_limit_bytes()
    if lim:
        env["HC_BUILD_MEM_LIMIT_BYTES"] = str(lim)
    prctl, parent_pid = _libc_prctl(), os.getpid()

    def pre():
        _die_with_parent(prctl, parent_pid)
        if core is not None:
            os.sched_setaffinity(0, {int(core)})
        if lim:
            _, hard = resource.getrlimit(resource.RLIMIT_AS)
            resource.setrlimit(resource.RLIMIT_AS, (lim if hard == resource.RLIM_INFINITY else min(lim, hard), hard))

    t0 = time.time()                                           # s_k of Amendment A2.3: the interpreter start is inside
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", str(prog), str(spec), str(out),
                          str(meta), str(progress)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=env, cwd=str(work), preexec_fn=pre)
    return {"td": td, "p": p, "out": out, "meta": meta, "progress": progress, "n_jobs": len(jobs), "t0": t0,
            "e": None}


def _collect_worker(h):
    """-> (irs list (json) per job, failure dict or None, stats)."""
    p, out, meta = h["p"], h["out"], h["meta"]
    so, se = p.communicate()
    try:
        if not meta.exists() or meta.stat().st_size == 0:     # the worker died (signal, e.g. the OOM killer)
            return [], {"index": 0, "reason": "build_error", "returncode": p.returncode,
                        "message": f"build {killed_message(p.returncode)}: "
                                   f"{(se or so or '').strip()[-800:]}"}, {"returncode": p.returncode}
        try:
            m = json.loads(meta.read_text())
            irs = json.loads(out.read_text()) if out.exists() and out.stat().st_size else []
            if (set(m) != {"n_ok", "failure", "worker_wall_s", "startup_s", "job_s"} or len(irs) != m["n_ok"]
                    or len(m["job_s"]) != m["n_ok"]):
                raise ValueError("inconsistent worker report")
            if m["failure"] is None and m["n_ok"] != h["n_jobs"]:
                raise ValueError("no failure reported but jobs are missing")
        except Exception as exc:  # noqa: BLE001  (a malformed worker report is a build_error, reported with its text)
            return [], {"index": 0, "reason": "build_error", "message": f"malformed worker report: {exc}"}, {}
        return irs, m["failure"], {"worker_wall_s": m["worker_wall_s"], "startup_s": m["startup_s"],
                                   "job_s": m["job_s"]}
    finally:
        h["td"].cleanup()


def _kill_workers(hs):
    for h in hs:
        if h["p"].poll() is None:
            h["p"].kill()
        h["p"].communicate()
        h["td"].cleanup()


def _lowest_running_index(hs, chunks) -> int:
    """Lowest run-level job index among the jobs running now (a worker in start-up counts as about to run the first job
    of its chunk, one in its end phase runs none); 0 if nothing is running."""
    idx = []
    for k, h in enumerate(hs):
        if h["p"].poll() is not None or not chunks[k]:
            continue
        last = read_progress(h["progress"])
        if last is None:
            idx.append(chunks[k][0])
        elif last["phase"] == "job":
            idx.append(chunks[k][min(int(last["index"]), len(chunks[k]) - 1)])
    return min(idx) if idx else 0


def _wait_workers(hs, chunks, total_limit, while_waiting=None):
    """Wait for every worker of `hs`, applying the limits L1-L3 (each worker) and, when `total_limit`, L4 (the sum over
    the workers; BUILD_TOTAL_LIMIT_S).  The module constants are read at call time.  Raises BuildTimeout (L2, L4) or
    BuildFrameworkTimeout (L1, L3) WITHOUT killing anything (the caller does)."""
    pending = set(range(len(hs)))
    if while_waiting is not None:
        while_waiting()
    while pending:
        now = time.time()
        for k in sorted(pending):
            h = hs[k]
            if h["p"].poll() is not None:
                h["e"] = time.time()
                pending.discard(k)
                continue
            last = read_progress(h["progress"])
            hit = worker_limit_hit(h["t0"], last, now)
            if hit is not None:
                phase, el, lim = hit
                if phase == "job":
                    raise BuildTimeout("job", chunks[k][min(int(last["index"]), len(chunks[k]) - 1)], el, lim,
                                       sum((now if g["e"] is None else g["e"]) - g["t0"] for g in hs))
                raise BuildFrameworkTimeout(phase, k, el, lim)
        hit = total_limit_hit([(g["t0"], g["e"]) for g in hs], now, BUILD_TOTAL_LIMIT_S if total_limit else None)
        if hit is not None:
            _, tot, lim = hit
            raise BuildTimeout("total", _lowest_running_index(hs, chunks), tot, lim, tot)
        if pending:
            time.sleep(BUILD_POLL_S)


def run_builds(source_path, header, task, jobs, chunks, cores=None, while_waiting=None, total_limit=False):
    """Build `jobs` in parallel workers: chunks = lists of job indices (ascending within a chunk; one worker each).
    Returns (irs per job (json, None where not built), failure (the one with the smallest job index) or None,
    stats per chunk: worker_wall_s, startup_s, job_s (wall seconds of each finished job, in chunk order), n_jobs,
    job_index (the chunk's job indices), worker_s (the parent's start of the worker to the time it first saw it
    finished)).  Limits (Amendment A2.3): L1-L3 per worker; L4 (the total over the workers) only when `total_limit`.
    Raises BuildTimeout (L2 / L4) or BuildFrameworkTimeout (L1 / L3); all workers are killed first."""
    hs = [_start_worker(source_path, header, task, [jobs[i] for i in ch],
                        None if not cores else cores[k % len(cores)]) for k, ch in enumerate(chunks)]
    try:
        _wait_workers(hs, chunks, total_limit, while_waiting)
    except BaseException:
        _kill_workers(hs)
        raise
    irs, fails, stats = [None] * len(jobs), [], []
    for ch, h in zip(chunks, hs):
        got, fail, stt = _collect_worker(h)
        for i, js in zip(ch, got):
            irs[i] = js
        if fail is not None:
            fails.append({**fail, "index": ch[min(fail["index"], len(ch) - 1)]})
        stats.append({**stt, "n_jobs": len(ch), "job_index": list(ch), "worker_s": h["e"] - h["t0"]})
    failure = min(fails, key=lambda f: f["index"]) if fails else None
    return irs, failure, stats


def _run_worker(source_path, header, task, jobs, core=None, total_limit=False):
    """One build worker, waited for: run_builds on one chunk.  Returns (irs, failure, stats of the worker)."""
    irs, failure, stats = run_builds(source_path, header, task, jobs, [list(range(len(jobs)))],
                                     None if core is None else [core], total_limit=total_limit)
    return irs, failure, stats[0]


def job_seconds(stats, n) -> list:
    """Wall seconds per build job, by run-level job index (None where unknown), from the stats of run_builds (a list
    of chunk stats) or of _run_worker / run_assembly (one dict)."""
    out = [None] * n
    for s in ([stats] if isinstance(stats, dict) else stats):
        for i, t in zip(s.get("job_index", []), s.get("job_s", [])):
            out[i] = t
    return out


_DENY_PREFIXES = ("shutil.", "socket.", "subprocess.", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "pty.",
                  "ctypes.", "urllib.", "http.client", "ftplib.", "smtplib.", "telnetlib.", "webbrowser.")
_DENY_EVENTS = {"os.system", "os.remove", "os.rename", "os.rmdir", "os.chmod", "os.chown", "os.link", "os.symlink",
                "os.truncate", "os.utime", "os.putenv", "os.unsetenv", "os.setxattr", "os.removexattr", "os.mkfifo",
                "os.mknod", "os.kill", "os.killpg", "os.chroot", "os.chdir", "os.fchdir", "os.setuid", "os.setgid"}
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


def _install_guard(write_prefixes, read_deny_prefixes):
    """Audit hook of the build worker (after fenc / su2plaq's guard): writes only under `write_prefixes`, no process
    spawning, sockets or file-system changes, no reading under `read_deny_prefixes`.  Not a security sandbox (an
    audit hook inside the interpreter); the coordinator's git-status comparison is the real protection."""
    wp = tuple(os.path.realpath(p) + os.sep for p in write_prefixes)
    rp = tuple(os.path.realpath(p) + os.sep for p in read_deny_prefixes)

    def hook(event, args):
        if event == "open":
            path, mode, flags = args
            if isinstance(path, int):
                return
            try:
                real = os.path.realpath(os.fspath(path))
            except (TypeError, ValueError):
                raise PermissionError(f"open of an unresolvable path {path!r}") from None
            writing = bool(flags & _WRITE_FLAGS) if isinstance(flags, int) else False
            if isinstance(mode, str) and any(c in mode for c in "wax+"):
                writing = True
            if writing and not real.startswith(wp):
                raise PermissionError(f"programs may not write files (open {path!r})")
            if real.startswith(rp):
                raise PermissionError(f"programs may not read {path!r}")
        elif event == "os.mkdir":
            real = os.path.realpath(os.fspath(args[0]))
            if not real.startswith(wp):
                raise PermissionError(f"programs may not create directories ({args[0]!r})")
        elif event in _DENY_EVENTS or event.startswith(_DENY_PREFIXES):
            raise PermissionError(f"programs may not use {event}")

    sys.addaudithook(hook)


class _Failure(Exception):
    def __init__(self, reason, message, index, program=None):
        super().__init__(message)
        self.reason, self.index, self.program = reason, index, program


def raising_element(exc, elements):
    """The chain element (dict with 'path', 'sha256', 'kind') whose program file holds the INNERMOST frame of exc's
    traceback, or None when no frame lies in one of `elements` (the raise came from the framework, not a program).
    Programs are loaded from their path (_load_module), so a frame's co_filename is the element's path."""
    by_path = {os.path.abspath(str(el["path"])): el for el in elements}
    hit, tb = None, exc.__traceback__
    while tb is not None:
        el = by_path.get(os.path.abspath(tb.tb_frame.f_code.co_filename))
        if el is not None:
            hit = el
        tb = tb.tb_next
    return None if hit is None else {"path": str(hit["path"]), "sha256": hit["sha256"], "kind": hit.get("kind")}


def _load_module(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class JobModules:
    """The program modules of ONE build job.  Every load executes the file into a NEW module object (the compiled code
    object is reused within the worker, keyed by path and file content; code objects are immutable), so module-level
    state of a program -- caches such as `_PLANS`, `_DC`, `_RED`, keyed or not by lattice, sign pattern or angles --
    never carries from one job to the next.  `release()` removes the job's module names from sys.modules.

    Why: the build worker used to load the program under test and every chain program ONCE and reuse them for all its
    jobs; a chain cache keyed without the lattice (frameshare-003 / diagfold-002/003 `("slide", name, pos, ...)` in
    `_DC`) then handed a 2x3 result to a later 2x4 build, and the round-3 end-to-end check of U4 2x4 B1 HPD L=3 built
    (and X1-rejected) a different circuit than a clean build (scratch/fixer/hc-worker-state/REPORT.md)."""

    _code = {}                                       # (abs path, sha256 of the source) -> code object (per process)

    def __init__(self):
        self.names = []

    def load(self, path, name):
        import importlib.util
        data = pathlib.Path(path).read_bytes()
        ck = (os.path.abspath(str(path)), hashlib.sha256(data).hexdigest())
        spec = importlib.util.spec_from_file_location(name, path)
        code = self._code.get(ck)
        if code is None:
            code = compile(data, spec.origin, "exec", dont_inherit=True)   # co_filename = path (raising_element)
            self._code[ck] = code
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        self.names.append(name)
        exec(code, mod.__dict__)
        return mod

    def release(self):
        for n in self.names:
            sys.modules.pop(n, None)
        self.names = []


def _build_one(job, prog, i, j, jm, HCX, irs):
    """Build job j (index i) of a worker's job list with the module objects of `jm` (fresh for this job) and append its
    IR (json) to irs; a failure raises _Failure (index i)."""
    import traceback
    mod = None
    if job["kind"] != "assemble":
        try:
            mod = jm.load(prog, "hc_program_under_test")
        except BaseException as exc:  # noqa: BLE001  (module-level code of a program may raise anything)
            raise _Failure("build_error", f"import: {type(exc).__name__}: {exc}", i) from exc
    chains = {}                                       # chain modules of THIS job (Ctx._module fills it via jm.load)
    try:
        if j.get("type") == "assemble":
            ctxs = [HCX.Ctx(pc["task"], pc, chains, jm.load) for pc in j["pieces"]]
            ir = []
            for c in ctxs:
                ir += c.parent_ir()
            ir = apply_passes_keeping_gphase(
                ir, [(lambda x, el=el: ctxs[0]._module(el).rewrite(x, ctxs[0])) for el in j["passes"]])
        elif job["kind"] == "segment":
            ir = mod.build(HCX.Ctx(job["task"], j, chains, jm.load))
        else:
            ctx = HCX.Ctx(job["task"], j, chains, jm.load)
            ir = mod.rewrite(ctx.parent_ir(), ctx)
        irs.append(ir_to_json(list(ir)))
    except BaseException as exc:  # noqa: BLE001  (reported, never hidden)
        oom = (f" (out of memory: build worker address-space limit "
               f"{int(os.environ.get('HC_BUILD_MEM_LIMIT_BYTES', 0)) / 2 ** 30:g} GiB, env {BUILD_MEM_ENV})"
               if isinstance(exc, MemoryError) else "")
        culprit = None
        if j.get("type") == "assemble":       # which chain element of the pieces / which pass raised
            culprit = raising_element(exc, [e for pc in j["pieces"] for e in pc["chain"]] + list(j["passes"]))
        raise _Failure("build_error", f"{j['case']} {j['tag']}: {type(exc).__name__}: {exc}{oom}\n"
                                      f"{traceback.format_exc()[-600:]}", i, culprit) from exc


def _worker(prog, spec_path, out_path, meta_path, progress_path):
    """Entry point of the build worker.  Heavy imports and the report files (out, meta, progress) are opened BEFORE the
    guard.  The progress file gets one flushed JSON line when a phase begins (Amendment A2.3): {"phase": "job",
    "index": i, "t": time.time()} immediately before the program modules of job i are loaded, {"phase": "end", "t"}
    immediately before out.json is written (also after a failure); the parent applies the limits L1-L3 to it."""
    import traceback
    t0 = time.time()
    out_fh, meta_fh, prog_fh = open(out_path, "w"), open(meta_path, "w"), open(progress_path, "w")

    def note(rec):
        prog_fh.write(json.dumps(rec) + "\n")
        prog_fh.flush()

    irs, failure, job_s = [], None, []
    startup = None
    try:
        job = json.loads(pathlib.Path(spec_path).read_text())
        import hc_context as HCX
        need = set()
        for j in job["jobs"]:
            for pc in (j["pieces"] if j.get("type") == "assemble" else [dict(j, task=job["task"])]):
                need.add((pc["task"], int(pc["case"].split(":", 1)[0][2:])))
        for t, Lx in sorted(need):
            HCX.warm_up(t, [Lx])
        startup = time.time() - t0
        import h_circuits as HC
        HC._c2x4()
        priv = HC._C2X4.get("private_cache") if HC._C2X4 else None
        _install_guard([os.environ.get("TMPDIR", tempfile.gettempdir())] + ([priv] if priv else []),
                       [os.path.join(STUDY, "results"), os.path.join(STUDY, "compress_h", "archive")])
        for i, j in enumerate(job["jobs"]):
            # every job gets fresh module objects of the program and of every chain program (JobModules): its build
            # depends on the job alone, never on the jobs built before it in this worker
            tj = time.time()
            note({"phase": "job", "index": i, "t": tj})
            jm = JobModules()
            try:
                _build_one(job, prog, i, j, jm, HCX, irs)
            finally:
                jm.release()
            job_s.append(time.time() - tj)
    except _Failure as exc:
        failure = {"index": len(irs), "reason": exc.reason, "message": str(exc)}
        if exc.program is not None:
            failure["program"] = exc.program
    except BaseException as exc:  # noqa: BLE001  (a failure of the worker itself)
        failure = {"index": len(irs), "reason": "build_error",
                   "message": f"worker: {type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"}
    note({"phase": "end", "t": time.time()})
    out_fh.write(json.dumps(irs))
    out_fh.close()
    meta_fh.write(json.dumps({"n_ok": len(irs), "failure": failure, "worker_wall_s": time.time() - t0,
                              "startup_s": startup, "job_s": job_s}))
    meta_fh.close()
    prog_fh.close()


def chain_element(path, kind=None) -> dict:
    """{'path', 'sha256', 'kind'} of an archived (or seed) program, the unit of a parent chain."""
    path = os.path.abspath(str(path))
    data = pathlib.Path(path).read_bytes()
    if kind is None:
        kind = scan_source(data.decode())["kind"]
    return {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "kind": kind}


class AssemblyError(RuntimeError):
    """run_assembly's failure; `.failure` is the worker's failure record ({'index', 'reason', 'message'} and, when
    the raise came from a chain element or pass program, 'program': {'path', 'sha256', 'kind'}).  The text is the
    one RuntimeError carried before, so callers that only read the message are unaffected."""

    def __init__(self, failure):
        super().__init__(f"assembly failed: {failure['reason']}: {failure['message']}")
        self.failure = failure


class AssemblyTimeout(RuntimeError):
    """An assembly build job exceeded BUILD_JOB_LIMIT_S (L2).  Deliberately NOT an AssemblyError: a time limit names a
    job, not a guilty program, so the crasher rule of scripts/hc_round.py must not see it (Amendment A2.4).
    `.timeout` = {"kind", "index", "case", "tag", "elapsed_s", "limit_s"}."""

    def __init__(self, timeout):
        super().__init__(f"assembly build job {timeout['case']} {timeout['tag']} exceeded "
                         f"{_fmt_s(timeout['limit_s'])} s")
        self.timeout = timeout


def _fmt_s(x) -> str:
    return f"{x:.0f}" if x >= 1 else f"{x:g}"


def _assembly_n_factors(j) -> int:
    return sum(len(U.get_case(pc["task"], pc["case"]).factors) + 1 for pc in j["pieces"])


def assembly_timeout_s(jobs) -> float:
    """Reference figure of the RETIRED pooled limit of one assembly worker; it decides nothing since Amendment A2.3
    (BUILD_STARTUP_S / BUILD_JOB_LIMIT_S apply, see worker_limit_hit)."""
    n_f = sum(_assembly_n_factors(j) for j in jobs)
    return float(BUILD_STARTUP_S + BUILD_PER_FACTOR_S * 2 * n_f + BUILD_PER_JOB_S * len(jobs))


def assembly_chunks(jobs, n):
    """Split the assembly jobs into at most n chunks (lists of job indices, each ascending), balanced by the
    number of factors (largest job first onto the lightest chunk; ties: lowest chunk).  n <= 1 -> one chunk."""
    n = max(1, min(int(n), len(jobs)))
    if n == 1:
        return [list(range(len(jobs)))]
    w = [(_assembly_n_factors(j) + 1, i) for i, j in enumerate(jobs)]
    chunks, load = [[] for _ in range(n)], [0] * n
    for wt, i in sorted(w, key=lambda t: (-t[0], t[1])):
        k = min(range(n), key=lambda q: (load[q], q))
        chunks[k].append(i)
        load[k] += wt
    return [sorted(c) for c in chunks if c]


def run_assembly(jobs, n_workers=1, cores=None):
    """Build assembled circuits in worker processes: jobs = [{'type': 'assemble', 'tag', 'pieces': [{'task', 'case',
    'angles', 'signs', 'chain'}], 'passes': [chain elements of KIND pass]}] -> (list of IR lists in the order of
    `jobs`, stats).  Each piece is the fold of its chain (ctx.parent_ir of hc_context), the pieces are concatenated in
    order, then the passes rewrite the whole list (their ctx is the first piece's).  Used by the self-test to reproduce
    the H3 counts; step HC3's assembler is built on it.

    n_workers > 1 splits the jobs over that many worker processes (assembly_chunks), worker k on core
    cores[k % len(cores)] when `cores` is given.  The wall limits are those of Amendment A2.3 (L1-L3 per worker and
    per job; L4 does not apply here), read from the module constants; there is no argument to change them.  A job over
    BUILD_JOB_LIMIT_S raises AssemblyTimeout (not an AssemblyError), a start-up / exit over BUILD_STARTUP_S raises
    BuildFrameworkTimeout.  Every job is built from fresh program modules (JobModules), so the IRs do not depend on the
    split.  A failure in any chunk raises AssemblyError with the failure of the smallest failing job index (same
    record as the one-worker run).  stats: one dict (one worker) or a list of dicts (see run_builds), each with
    `job_s` and `job_index`."""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as fh:
        fh.write('"""assembly-only worker run\n\nSUMMARY: none\nWHY: none\n"""\n')
        dummy = fh.name
    try:
        task = jobs[0]["pieces"][0]["task"]
        chunks = assembly_chunks(jobs, n_workers)
        try:
            if len(chunks) == 1:
                core = cores[0] if cores else None
                irs, failure, stats = _run_worker(dummy, {"kind": "assemble"}, task, jobs, core)
            else:
                irs, failure, stats = run_builds(dummy, {"kind": "assemble"}, task, jobs, chunks, cores)
        except BuildTimeout as exc:
            j = jobs[exc.index]
            raise AssemblyTimeout({"kind": exc.kind, "index": exc.index, "case": j["case"], "tag": j["tag"],
                                   "elapsed_s": exc.elapsed_s, "limit_s": exc.limit_s}) from exc
    finally:
        os.unlink(dummy)
    if failure is not None:
        raise AssemblyError(failure)
    return [ir_from_json(js) for js in irs], stats


# ================================================================================================ evaluate
def _result(task, mode, path, sha, valid, reason, message="", **kw):
    out = dict(task=task, mode=mode, program=str(path), program_sha256=sha, valid=bool(valid), reason=reason,
               message=message, cases=[], summary=None, zero_policy=None, only_segments=None, only_lattices=None,
               why=None, discoveries=[], family=None, parent=None,
               kind=None, segments=None, rules=None, interpretations=INTERPRETATIONS,
               tolerances={"X1": TOL_X1, "X3": TOL_X3, "X4": COVER_MIN, "X4_zero_max": ZERO_MAX, "tau_col": TAU_COL})
    out.update(kw)
    return out


def x1_sets_for(case, mode, cov_sets):
    """[(set label, angles)] of X1: the coverage-extended random sets, and in full mode s_10 (Amendment A1.1)."""
    out = [(si, U.angle_set(case, si)) for si in cov_sets]
    if mode == "full":
        out.append((f"s{U.X1_SMALL_SCALE}", U.x1_small_set(case)))
    return out


def _jobs_for(case, mode, cov_sets, chain, zero_policy=None):
    """[(job dict, role)] for one case: X1 builds (every sign pattern x X1 set), X2 / X3 builds, a-affinity builds."""
    zero_policy = zero_policy or ZERO_POLICY
    jobs = []
    sps = case.sign_patterns()
    for sp in sps:
        for si, ang in x1_sets_for(case, mode, cov_sets):
            jobs.append(({"case": case.key, "signs": list(sp), "angles": ang, "chain": chain,
                          "tag": f"set{si} signs={list(sp)}"}, ("x1", tuple(sp), si)))
    x3, _ = U.x3_quads(case, zero_policy)
    for nm, ang in x3.items():
        jobs.append(({"case": case.key, "signs": list(sps[0]), "angles": ang, "chain": chain, "tag": f"X3 {nm}"},
                     ("x3", tuple(sps[0]), nm)))
    if case.has_a():
        for nm, ang in U.a_affinity_sets(case).items():
            jobs.append(({"case": case.key, "signs": list(sps[0]), "angles": ang, "chain": chain,
                          "tag": f"a-affinity {nm}"}, ("aff", tuple(sps[0]), nm)))
    return jobs


def assembly_job(job: dict, case, spec: dict) -> dict:
    """The build job of an assembled unit (see evaluate_program, `assembly`): one piece per entry of spec["pieces"],
    with the unit's angles relabelled to the piece (labels L<off+1>:<kind> re-based to the piece's first layer; the
    start piece keeps offset 0, the sign pattern and the start angle a)."""
    pieces = []
    for p in spec["pieces"]:
        fac = case.factors[int(p["lo"]):int(p["hi"])]
        o = 0 if p.get("start") else fac[0][0]
        ang = {U.factor_label(off - o, nm): float(job["angles"][U.factor_label(off, nm)]) for off, nm in fac}
        if p.get("start") and "a" in job["angles"]:
            ang["a"] = float(job["angles"]["a"])
        pieces.append({"task": p["task"], "case": p["case"], "angles": ang,
                       "signs": list(job["signs"]) if p.get("start") else [], "chain": [dict(e) for e in p["chain"]],
                       "tag": job["tag"]})
    return {"type": "assemble", "case": job["case"], "tag": job["tag"], "signs": list(job["signs"]),
            "angles": job["angles"], "chain": [e for p in pieces for e in p["chain"]], "pieces": pieces,
            "passes": [dict(e) for e in spec["passes"]]}


def _chunks(plan, n, all_jobs=None):
    """Split the build jobs into at most n chunks, from SINGLE jobs (Amendment A2.5 item 1).  Job j weighs
    w_j = BUILD_PER_JOB_S + BUILD_PER_FACTOR_S * max(1, n_factors) * (1 + chain length) (the chain length from
    `all_jobs[j]["chain"]`, 0 when all_jobs is not given); the jobs are taken by decreasing weight (ties: lower job
    index first) and each goes to the chunk with the smallest load so far (ties: lowest chunk); the indices of a chunk
    are listed in ascending order; none is empty.  plan = [(case, cov, first job index, number of jobs, roles)]."""
    n_all = sum(p[3] for p in plan)
    if n <= 1:
        return [list(range(n_all))]
    w = []
    for case, _cov, j0, nj, _roles in plan:
        for i in range(j0, j0 + nj):
            w.append((_job_weight(len(case.factors), 0 if all_jobs is None else len(all_jobs[i]["chain"])), i))
    load, out = [0.0] * n, [[] for _ in range(n)]
    for wt, i in sorted(w, key=lambda t: (-t[0], t[1])):
        k = min(range(n), key=lambda q: (load[q], q))
        load[k] += wt
        out[k].append(i)
    return [sorted(c) for c in out if c]


def _build_job_stats(stats, all_jobs) -> dict:
    """{case key: {"n", "sum_s", "max_s"}} of the finished build jobs of an evaluation (stats of run_builds)."""
    out = {}
    for i, t in enumerate(job_seconds(stats, len(all_jobs))):
        if t is None:
            continue
        r = out.setdefault(all_jobs[i]["case"], {"n": 0, "sum_s": 0.0, "max_s": 0.0})
        r["n"] += 1
        r["sum_s"] += t
        r["max_s"] = max(r["max_s"], t)
    return out


def _cpu_now():
    import resource
    a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime


def evaluate_program(path, task: str, mode: str = "trial", chains=None, fail_fast: bool = False,
                     with_p0: bool = True, only_segments=None, zero_policy=None, only_lattices=None, jobs: int = 1,
                     cores=None, best_keys=None, heavy: str = "run", use_cache: bool = True, block_batches=None,
                     block_columns=None, log=None, cases=None, assembly=None) -> dict:
    """Evaluate a program file on a task (see the module docstring and Amendment A1.3).
    cases: explicit hc_units.Case list instead of the program's SEGMENTS (the assembler's unit cases).
    assembly: {case key: {"pieces": [{"task", "case", "lo", "hi", "start", "chain"}], "passes": [chain elements]}}:
      every build of that case is the concatenation of the pieces (each the fold of its chain at the case's angles,
      relabelled to the piece: factors lo..hi-1 of the case, layer offsets re-based) followed by the passes
      (hc_assemble; plan section 3 "Assembler", acceptance rule A6).  The program file is then only a marker.
    mode: 'trial' (2x3), 'full' (2x3 and 2x4), 'counts' (2x3 and 2x4, builds and build-only checks, no simulation).
    chains: {case key: [chain elements]} = the parent circuit of each case (default: the H3 baseline).
    only_segments / only_lattices: restrict the cases (the result says so and is never archived).
    jobs, cores: build workers and X1 workers, one per listed core (one thread each).
    best_keys: {case key: cost key or None} = the current best per case -> count gate: in full mode X1 runs only on
      the cases whose key is strictly smaller (and, at 2x3, X1 at the trial set on the others: acceptance rule A1(b)).
    heavy: 'run' (heavy X1 units run here, after the light ones) or 'defer' (they go to the heavy queue).
    use_cache: X1 results by key (CACHE_DIR).  block_batches / block_columns: job sizing for tests (block_columns
      changes the simulation batch; such results are keyed by it)."""
    zero_policy = zero_policy or ZERO_POLICY
    t0, cpu0 = time.time(), _cpu_now()
    say = log or (lambda *_: None)
    path = pathlib.Path(path)
    source = path.read_bytes()
    sha = hashlib.sha256(source).hexdigest()
    if task not in U.TASKS:
        raise ValueError(f"unknown task {task!r}; tasks = {sorted(U.TASKS)}")
    if mode not in U.MODES + ("counts",):
        raise ValueError(f"unknown mode {mode!r}")
    cmode = "full" if mode == "counts" else mode
    batch = int(block_columns or SIM_BATCH)
    try:
        head = scan_source(source.decode())
    except (ContractError, UnicodeDecodeError) as exc:
        return _result(task, mode, path, sha, False, "contract", f"{type(exc).__name__}: {exc}",
                       wall_s=time.time() - t0)
    common = {k: head[k] for k in ("summary", "why", "discoveries", "family", "parent", "kind", "segments", "rules")}
    try:
        cases = list(cases) if cases is not None else U.cases_for(task, cmode, head["segments"])
    except (ValueError, KeyError) as exc:
        return _result(task, mode, path, sha, False, "contract", f"SEGMENTS: {exc}", wall_s=time.time() - t0,
                       **common)
    common["zero_policy"] = zero_policy
    if only_segments:
        sub = {c.key for c in U.cases_for(task, cmode, list(only_segments))}
        cases = [c for c in cases if c.key in sub]
        common["only_segments"] = list(only_segments)
    if only_lattices:
        cases = [c for c in cases if c.Lx in {int(x) for x in only_lattices}]
        common["only_lattices"] = [int(x) for x in only_lattices]
    common.update(jobs=jobs, cores=list(cores) if cores else None, heavy_mode=heavy, block_batches=block_batches,
                  block_columns=block_columns, count_gate=best_keys is not None)
    chains = chains or {}
    n_rand = U.N_RANDOM_SETS[cmode]
    import hc_context as HCX
    enc = U.TASKS[task][0]
    for Lx in sorted({c.Lx for c in cases}):
        if HCX.continued(enc) and not os.path.exists(os.path.join(HCX.LAW_DIR, f"{enc}_2x{Lx}.json")):
            HCX.ensure_laws(enc, Lx)                    # fitted and stored once, before the build workers start
    plan, all_jobs = [], []
    for case in cases:
        cov = coverage(case, n_rand)
        chain = [dict(el) for el in chains.get(case.key, [])]
        jr = _jobs_for(case, cmode, cov["sets"], chain, zero_policy)
        if assembly is not None:
            jr = [(assembly_job(j, case, assembly[case.key]), r) for j, r in jr]
        plan.append((case, cov, len(all_jobs), len(jr), [r for _, r in jr]))
        all_jobs += [j for j, _ in jr]
    by_key = {c.key: c for c in cases}
    chunks = _chunks(plan, max(1, jobs), all_jobs)
    weights = [_job_weight(len(by_key[j["case"]].factors), len(j["chain"])) for j in all_jobs]
    limits = {"startup_s": BUILD_STARTUP_S, "job_s": BUILD_JOB_LIMIT_S,
              "total_s": BUILD_TOTAL_LIMIT_S if assembly is None else None}   # L4 only for candidate evaluations
    pooled_ref = BUILD_STARTUP_S * len(chunks) + sum(weights)
    t_b = time.time()
    say(f"{task} {mode} {path.name}: {len(cases)} cases, {len(all_jobs)} builds in {len(chunks)} workers")
    try:
        def prep():                                          # parent-side set-up while the build workers run
            for Lx in sorted({c.Lx for c in cases}):
                problem(enc, Lx)
                if U.TASKS[task][1] == "operator" and mode != "counts":
                    operator_inputs(by_key[next(c.key for c in cases if c.Lx == Lx)])
        irs_js, failure, wstats = run_builds(path, head, task, all_jobs, chunks, cores, while_waiting=prep,
                                             total_limit=assembly is None)
    except BuildTimeout as exc:
        fj = all_jobs[exc.index]
        msg = (f"build job {fj['case']} {fj['tag']} exceeded {_fmt_s(exc.limit_s)} s" if exc.kind == "job" else
               f"build total exceeded {_fmt_s(exc.limit_s)} worker-s")
        return _result(task, mode, path, sha, False, "timeout", msg, wall_s=time.time() - t0, build_limits=limits,
                       build_worker_s=exc.worker_s, build_pooled_reference_s=pooled_ref, n_build_jobs=len(all_jobs),
                       timeout={"kind": exc.kind, "case": fj["case"], "tag": fj["tag"], "index": exc.index,
                                "elapsed_s": exc.elapsed_s, "limit_s": exc.limit_s}, **common)
    build_wall = time.time() - t_b
    bt = dict(build_limits=limits, build_job_s=_build_job_stats(wstats, all_jobs),
              build_worker_s=sum(s["worker_s"] for s in wstats), build_pooled_reference_s=pooled_ref)
    say(f"  builds done in {build_wall:.1f} s")
    if failure is not None:
        fj = all_jobs[failure["index"]] if failure["index"] < len(all_jobs) else None
        return _result(task, mode, path, sha, False, failure["reason"], failure["message"], wall_s=time.time() - t0,
                       n_build_jobs=len(all_jobs), build_wall_s=build_wall, worker=wstats, **bt,
                       failing_job=None if fj is None else {"case": fj["case"], "tag": fj["tag"]},
                       core_s=_cpu_now() - cpu0, **common)
    irs = [ir_from_json(js) for js in irs_js]
    rows, x1_units = [], []
    t_c = time.time()
    # ---- pass 1: build-only checks (cheapest first)
    for case, cov, j0, nj, roles in plan:
        tc = time.time()
        builds = {r: irs[j0 + k] for k, r in enumerate(roles)}
        row = {"key": case.key, "case": case.describe(), "chain": chains.get(case.key, []), "coverage": cov,
               "checks": {}, "_builds": builds}
        reason, msg = None, ""
        allb = list(builds.values())
        bad = [v for ir in allb for v in gate_set_violations(ir)]
        row["checks"]["gate_set"] = {"violations_first": bad[:5], "pass": not bad}
        if bad:
            reason, msg = "gate_set", f"{case.key}: {bad[0]}"
        wv = sorted({q for ir in allb for q in wire_violations(ir, case.wire_limit)})
        row["checks"]["wires"] = {"limit": case.wire_limit, "out_of_range_wires": wv, "pass": not wv}
        if wv and reason is None:
            reason, msg = "wires", f"{case.key}: wires {wv} outside 0..{case.wire_limit - 1}"
        sk = {}
        for (role, sp, nm), ir in builds.items():
            if zero_policy == "small_sets" and role == "x3" and nm == "zero":
                continue                                   # diagnostic only under the unsigned proposal
            sk.setdefault(sp, set()).add(skeleton_sha256(ir))
        x3b = {nm: ir for (role, sp, nm), ir in builds.items() if role == "x3"}
        _, quads = U.x3_quads(case, zero_policy)
        sk_ok = all(len(v) == 1 for v in sk.values())
        ref = skeleton_sha256(x3b["x"])
        odd = sorted({str(nm) for (role, sp, nm), ir in builds.items() if skeleton_sha256(ir) != ref
                      and sp == tuple(case.sign_patterns()[0])})
        row["checks"]["skeleton"] = {"distinct_per_sign_pattern": {str(list(k)): len(v) for k, v in sk.items()},
                                     "skeleton_at_zero_same": skeleton_sha256(x3b["zero"]) == ref,
                                     "skeleton_same_across_sign_patterns": len(set().union(*sk.values())) == 1,
                                     "n_sets_compared": len(builds), "sets_differing_from_x": odd[:12],
                                     "pass": sk_ok}
        if not sk_ok and reason is None:
            reason, msg = "skeleton", (f"{case.key}: gate skeleton differs between angle sets (sets differing from "
                                       f"x: {odd[:6]})")
        if sk_ok and not bad:
            af = affine_residual(x3b, quads)
            row["checks"]["affine"] = af
            if not af["pass"] and reason is None:
                reason, msg = "nonaffine", f"{case.key}: {af['first_violation']}"
            if case.has_a():
                ab = {nm: ir for (role, sp, nm), ir in builds.items() if role == "aff"}
                same = len({skeleton_sha256(ir) for ir in ab.values()}) == 1
                row["checks"]["affine_in_start_angle"] = (affine_residual(ab) if same else
                                                          {"pass": False, "first_violation": "skeleton changes with a"})
        if not bad:
            ck = {}
            for (role, sp, si), ir in builds.items():
                if role == "x1" and si == cov["sets"][0]:
                    c = counts(ir)
                    c["skeleton_sha256"] = skeleton_sha256(ir)
                    c["ir_sha256"] = ir_sha256(ir)
                    if with_p0 and not wv:
                        c["P0"] = minus_ln_p0(ir, case.wire_limit)
                    ck[str(list(sp))] = c
            worst_sp = max(ck, key=lambda k: cost_key(ck[k]))
            row["costs"] = ck
            row["cost_key"] = cost_key(ck[worst_sp])
        else:
            row["cost_key"] = None
        row["_reason"], row["_msg"] = reason, msg
        row["wall_s"] = time.time() - tc
        rows.append(row)
        if reason is not None and fail_fast:
            break
    build_fail = next((r for r in rows if r["_reason"] is not None), None)
    # ---- pass 2: X1 (count gate, then 2x3, then 2x4 light, heavy last or deferred)
    run_x1 = mode != "counts" and not (fail_fast and build_fail is not None)
    order = 0
    for row in rows:
        case = by_key[row["key"]]
        row["x1_status"] = "not_run"
        if not run_x1 or not row["checks"]["gate_set"]["pass"] or not row["checks"]["wires"]["pass"]:
            continue
        gated = True
        if best_keys is not None and mode == "full":
            bk = best_keys.get(case.key)
            gated = bk is None or (row["cost_key"] is not None and list(row["cost_key"]) < list(bk))
            row["count_gate"] = {"best_key": bk, "key": row["cost_key"], "gated_in": gated}
        if gated:
            sets = [si for (role, sp, si) in row["_builds"] if role == "x1"]
            row["x1_status"] = "full" if mode == "full" else "trial"
        elif case.Lx == 3:
            sets = [si for (role, sp, si) in row["_builds"] if role == "x1" and not str(si).startswith("s")][:1]
            sets = list(dict.fromkeys(sets))
            row["x1_status"] = "trial_only_count_gate"
        else:
            row["x1_status"] = "skipped_count_gate"
            continue
        row["_units"] = []
        for (role, sp, si), ir in row["_builds"].items():
            if role != "x1" or si not in sets:
                continue
            ang = U.x1_small_set(case) if str(si).startswith("s") else U.angle_set(case, si)
            if nonfinite(ir):
                row["_units"].append({"nonfinite": True, "set": si, "signs": list(sp)})
                continue
            u = {"key": x1_key(case, sp, ang, ir, batch), "task": task, "case": case.key, "ir": ir,
                 "angles": {k: v for k, v in ang.items() if not k.startswith("_")}, "signs": tuple(sp), "set": si,
                 "batch": batch, "order": order, "seed": ang.get("_seed")}
            order += 1
            row["_units"].append(u)
            x1_units.append(u)
    t_x = time.time()
    origin = {"program": str(path), "program_sha256": sha, "task": task, "mode": mode}
    x1res, x1timing = run_x1_units(x1_units, jobs, cores, heavy, block_batches, fail_fast, use_cache, say, origin,
                                   stop_on_kill=True) if x1_units else ({}, [])
    x1_wall = time.time() - t_x
    program_reason, program_msg, pending, killed = None, "", [], []
    for row in rows:
        case = by_key[row["key"]]
        reason, msg = row.pop("_reason"), row.pop("_msg")
        row.pop("_builds")
        units = row.pop("_units", None)
        if units is not None:
            per, queued, dead = [], [], []
            for u in units:
                if u.get("nonfinite"):
                    per.append({"set": u["set"], "signs": u["signs"], "max_error": float("nan"), "finite": False})
                    continue
                r = x1res.get(u["key"])
                if r is None:
                    continue                                       # not reached (fail-fast stop)
                if "queued" in r:
                    queued.append(u["key"])
                    continue
                if r.get("worker_killed"):                         # X1 pool worker died (memory): no X1 value
                    dead.append({**r, "set": u["set"], "signs": list(u["signs"]), "x1_key": u["key"]})
                    continue
                per.append({**r, "set": u["set"], "signs": list(u["signs"]), "angle_seed": u["seed"],
                            "x1_key": u["key"]})
            done = len(per) == len(units)
            errs = [r["max_error"] for r in per]
            worst = float("nan") if (not per or not all(np.isfinite(errs))) else max(errs)
            row["checks"]["X1"] = {"max_error": worst, "per_set": per, "tolerance": TOL_X1, "complete": done,
                                   "queued": queued, "pass": bool(done and np.isfinite(worst) and worst <= TOL_X1)}
            row["checks"]["X5"] = {"max_outside_weight": max((r.get("max_outside_weight_X5", float("nan"))
                                                              for r in per), default=None)}
            if queued:
                pending += queued
                row["x1_status"] += "+queued"
            bad_x1 = per and (not np.isfinite(worst) or worst > TOL_X1)
            if bad_x1 and reason is None:
                w = max(per, key=lambda r: r["max_error"] if np.isfinite(r["max_error"]) else float("inf"))
                reason, msg = "inexact", (f"{case.key}: error {worst:.3e} > {TOL_X1:g} (set {w['set']}, signs "
                                          f"{w['signs']}, failing columns {w.get('n_columns_failing')}"
                                          f", first {w.get('failing_columns_first')})")
            if dead:
                row["checks"]["X1"]["worker_killed"] = dead
                d0 = dead[0]
                kmsg = f"{case.key}: X1 set {d0['set']} signs {d0['signs']} block {d0['block']}: {d0['message']}"
                killed.append(kmsg)
                if reason is None:
                    reason, msg = "build_error", kmsg
        cov = row["coverage"]
        if cov.get("applies") and not cov["covered"] and reason is None:
            reason, msg = "coverage", (f"{case.key}: X4 fails after {cov['n_sets_used']} sets (union uncovered "
                                       f"{cov['union_uncovered_slots']}, per-pattern between "
                                       f"{[p['between'] for p in cov['per_sign_pattern']]})")
        row["valid"] = reason is None
        row["reason"] = "ok" if reason is None else reason
        row["message"] = "" if reason is None else msg
        if reason is not None and program_reason is None:
            program_reason, program_msg = reason, msg
    if killed:                                  # a dead worker is a program-level build_error (precedes case reasons)
        program_reason, program_msg = "build_error", killed[0]
    valid = program_reason is None
    return _result(task, mode, path, sha, valid, "ok" if valid else program_reason, program_msg, cases=rows,
                   n_cases=len(cases), n_cases_evaluated=len(rows), **bt,
                   n_build_jobs=len(all_jobs), build_wall_s=build_wall, checks_wall_s=t_x - t_c, x1_wall_s=x1_wall,
                   worker=wstats, wall_s=time.time() - t0, core_s=_cpu_now() - cpu0, x1_units=x1timing,
                   x1_pending=pending, tentative=bool(pending), **({"x1_worker_killed": killed} if killed else {}),
                   keys={r["key"]: r["cost_key"] for r in rows}, **common)


def resolve_pending(result: dict) -> dict:
    """Fill the queued X1 units of an evaluation from the cache (after run_queue) and recompute the verdicts."""
    import copy
    r = copy.deepcopy(result)
    left = []
    prog_reason, prog_msg = None, ""
    for row in r["cases"]:
        x1 = row["checks"].get("X1")
        if x1 and x1.get("queued"):
            still = []
            for k in x1["queued"]:
                hit = cache_get(k)
                if hit is None:
                    still.append(k)
                else:
                    x1["per_set"].append({**hit, "x1_key": k})
            x1["queued"] = still
            left += still
            errs = [p["max_error"] for p in x1["per_set"]]
            x1["max_error"] = float("nan") if not all(np.isfinite(errs)) else max(errs)
            x1["complete"] = not still
            x1["pass"] = bool(not still and np.isfinite(x1["max_error"]) and x1["max_error"] <= TOL_X1)
            if not still and not x1["pass"] and row["reason"] == "ok":
                row["valid"], row["reason"] = False, "inexact"
                row["message"] = f"{row['key']}: error {x1['max_error']:.3e} > {TOL_X1:g} (heavy queue)"
        if row["reason"] != "ok" and prog_reason is None:
            prog_reason, prog_msg = row["reason"], row["message"]
    r["x1_pending"], r["tentative"] = left, bool(left)
    r["valid"] = prog_reason is None
    r["reason"], r["message"] = ("ok", "") if prog_reason is None else (prog_reason, prog_msg)
    return r


if not _CODE_HASH:                     # at import: a later edit of the source files cannot change a running process's keys
    _CODE_HASH.append(_code_hash())


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python hc_evaluate.py --worker <program> <jobs.json> <out.json> <meta.json> "
                         "<progress.jsonl>")
