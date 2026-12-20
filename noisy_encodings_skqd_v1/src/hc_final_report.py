"""Workstream HC, step HC11: the final report of the VQE circuit compression (plan section 7 row HC11).

Called by `python scripts/hc_report.py --final --out <report path>`.

Rules enforced here (nothing is written if one fails):
  1. Every number of the report is produced by a formatter of class `Numbers` from a value that is either
     (a) a numeric leaf of a JSON file under results/hc/, compress_h/ or results/h/, recorded as (file, JSON pointer),
     or (b) a derivation (difference, percentage saving, ratio, sum, list length, count of named leaves) whose operands
     are such leaves, recorded with the operation and every operand's (file, JSON pointer).  After rendering, the
     text is scanned: every numeric token must be one that the formatters produced, and appear no more often than
     it was produced.  Excluded from the scan, because they are names and not quantities: code spans (file names,
     keys, hashes), link targets, arXiv identifiers, dates, lattice labels such as 2x3, sector labels B=0 / B=1,
     layer labels L=3, device names, tokens glued to letters (U1, P4, X1, HC11), heading and list numbering, and
     references "section N" to the plan.  The map token -> source is written to the check record
     (default results/hc/final/report_check.json) and re-verified from disk by `verify_records`.
  2. Every noisy VQE number (energy, its standard error, yield, fault-free probability of a noisy VQE cell) is
     followed by "(optimistic for VQE)".
  3. Verdict wording of plan section 1: a task verdict is written "loop fixed point" (FIXED_POINT) or
     "budget reached" (BUDGET_REACHED); the words optimal / optimum / optimality appear only in a sentence that
     also carries one of these two qualifiers (`optimal_violations`).
  4. Every arXiv identifier (taken from plan section 8) carries exactly one mark: "(verified on arXiv <date>)" when
     results/hc/final/arxiv_verified.json lists it with found = true (date = the record's checked_utc), otherwise
     "(identifier not yet re-verified)".  No number of the report is read from that record or from the report's own
     check record.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import os
import re
import subprocess
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                     # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)                                     # su2qc-skqd

ALLOWED_ROOTS = ("results/hc/", "compress_h/", "results/h/")
OPT = "(optimistic for VQE)"
UNVERIFIED = "(identifier not yet re-verified)"
VERIFIED = "(verified on arXiv {date})"
ARXIV_VERIFIED = "results/hc/final/arxiv_verified.json"         # the coordinator's arXiv API check (not a number source)
QUALIFIERS = ("loop fixed point", "budget reached")
VERDICT_WORDS = {"FIXED_POINT": "loop fixed point", "BUDGET_REACHED": "budget reached"}
DEV = {"quantinuum_h2_2": "H2-2", "quantinuum_helios_1": "Helios-1"}
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
ENC = {"dupflux": "duplicated flux", "spinnet": "spin network"}
TASKS = ("dupflux-bulk", "dupflux-start", "spinnet-bulk", "spinnet-start")
PLAN = "notes/PLAN-HC-vqe-compression.md"
CHECK_OUT = "results/hc/final/report_check.json"
LEVELS_MD = "compress_h/levels/LEVELS.md"

R_LEVELS = "compress_h/levels"
LOOP = "compress_h/archive/{task}/loop.json"
LEAN = "compress_h/lean_rules.json"
FREEZE = "results/hc/frozen/freeze.json"
VERIFY = "results/hc/frozen/verify.json"
CERT = "results/hc/certify/hc_v1.json"
SPLITS = "results/hc/structure/splits_2x{Lx}.json"
TIMING_HC = "results/hc/frozen/timing.json"
TIMING_H3 = "results/h/noisy/timing.json"
VALIDITY_HC = "results/hc/frozen/validity.json"
P6 = "results/hc/tester/p6_summary.json"
P6_TRACE = "results/hc/tester/p6_trace.json"
H5_HC = "results/h/noisy_hc_v1/h5_summary.json"
H5_H3 = "results/h/noisy/h5_summary.json"
CMP = "results/h/compare/vqe_vs_skqd.json"


def die(msg):
    raise SystemExit(f"hc_report --final: {msg}")


# --------------------------------------------------------------------------------------------- JSON pointers
def _esc(k) -> str:
    return str(k).replace("~", "~0").replace("/", "~1")


def pointer(keys) -> str:
    return "".join("/" + _esc(k) for k in keys)


def resolve(obj, ptr: str):
    if ptr == "":
        return obj
    for part in ptr.split("/")[1:]:
        k = part.replace("~1", "/").replace("~0", "~")
        if isinstance(obj, list):
            obj = obj[int(k)]
        else:
            obj = obj[k]
    return obj


class Val:
    """A value together with its trace: {"file", "pointer", "value"} for a JSON leaf, or {"op", "operands",
    "value"} for a derivation from leaves."""
    __slots__ = ("value", "trace")

    def __init__(self, value, trace):
        self.value, self.trace = value, trace


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _apply(op, vals):
    if op == "sub":
        return vals[0] - vals[1]
    if op == "pct_saving":
        return 100.0 * (vals[0] - vals[1]) / vals[0]
    if op == "ratio":
        return vals[0] / vals[1]
    if op == "sum":
        return sum(vals)
    raise ValueError(op)


# --------------------------------------------------------------------------------------------- numbers
class Numbers:
    def __init__(self, study=STUDY):
        self.study = study
        self._cache = {}
        self.records = []                            # one per rendered token
        self.noisy_uses = 0

    # ---- reading
    def load(self, rel):
        if not rel.startswith(ALLOWED_ROOTS):
            die(f"{rel}: not under {ALLOWED_ROOTS}; the report may read numbers only from there")
        if rel in (CHECK_OUT, ARXIV_VERIFIED):
            die(f"{rel}: the report's own records are not number sources")
        if rel not in self._cache:
            with open(os.path.join(self.study, rel)) as fh:
                self._cache[rel] = json.load(fh)
        return self._cache[rel]

    def raw(self, rel, *keys):
        """A JSON value of any type (strings, lists, flags) without a number trace."""
        return resolve(self.load(rel), pointer(keys))

    def ref(self, rel, *keys) -> Val:
        """Any JSON value with its trace (used as the operand of a count)."""
        v = self.raw(rel, *keys)
        return Val(v, {"file": rel, "pointer": pointer(keys), "value": v})

    def get(self, rel, *keys) -> Val:
        v = self.raw(rel, *keys)
        if not _is_num(v):
            die(f"{rel} {pointer(keys)}: {v!r} is not a number")
        return Val(v, {"file": rel, "pointer": pointer(keys), "value": v})

    # ---- derivations
    def _der(self, op, operands):
        for o in operands:
            if not _is_num(o.value):
                die(f"operand of {op} is not a number: {o.trace}")
        v = _apply(op, [o.value for o in operands])
        return Val(v, {"op": op, "operands": [o.trace for o in operands], "value": v})

    def sub(self, a, b):
        return self._der("sub", [a, b])

    def pct(self, start, best):
        return self._der("pct_saving", [start, best])

    def ratio(self, a, b):
        return self._der("ratio", [a, b])

    def total(self, vals):
        return self._der("sum", list(vals))

    def length(self, rel, *keys):
        v = self.raw(rel, *keys)
        if not isinstance(v, (list, dict)):
            die(f"{rel} {pointer(keys)} is not a list")
        return Val(len(v), {"op": "len", "operands": [{"file": rel, "pointer": pointer(keys)}], "value": len(v)})

    def count(self, refs):
        refs = list(refs)
        return Val(len(refs), {"op": "count", "operands": [r.trace for r in refs], "value": len(refs)})

    # ---- formatters
    def _reg(self, s, val, noisy):
        if not isinstance(val, Val):
            die(f"formatter got a bare value {val!r}; every number needs a source")
        v = val.value
        if v is None or not _is_num(v) or (isinstance(v, float) and not math.isfinite(v)):
            die(f"value {v!r} ({val.trace}) is not a finite number")
        self.records.append({"token": s, "value": v, "noisy": noisy, "trace": val.trace})
        return s

    def _lab(self, s, noisy):
        if noisy:
            self.noisy_uses += 1
            return f"{s} {OPT}"
        return s

    @staticmethod
    def _need(*vals):
        for v in vals:
            if not isinstance(v, Val):
                die(f"formatter got a bare value {v!r}; every number needs a source")

    def i(self, val, noisy=False):
        self._need(val)
        if float(val.value) != round(float(val.value)):
            die(f"{val.trace}: {val.value!r} is not an integer")
        return self._lab(self._reg(f"{int(round(val.value))}", val, noisy), noisy)

    def f(self, val, d, noisy=False):
        self._need(val)
        return self._lab(self._reg(f"{val.value:.{d}f}", val, noisy), noisy)

    def e(self, val, sig=3, noisy=False):
        self._need(val)
        m, ex = f"{val.value:.{sig - 1}e}".split("e")
        return self._lab(self._reg(m if int(ex) == 0 else f"{m}e{int(ex)}", val, noisy), noisy)

    def pm(self, val, se, d, noisy=False):
        self._need(val, se)
        a = self._reg(f"{val.value:.{d}f}", val, noisy)
        b = self._reg(f"{se.value:.{d}f}", se, noisy)
        return self._lab(f"{a} ± {b}", noisy)

    def key(self, rel, *keys, n=3):
        """A cost key [n_2q, depth_2q, n_1q] rendered as (a, b, c)."""
        return "(" + ", ".join(self.i(self.get(rel, *keys, j)) for j in range(n)) + ")"


def verify_records(records, study=STUDY) -> list:
    """Re-read every source from disk; return a list of problems (empty when every number traces)."""
    cache, bad = {}, []

    def leaf(t):
        f = t["file"]
        if not f.startswith(ALLOWED_ROOTS):
            raise ValueError(f"{f} outside the allowed roots")
        if f not in cache:
            with open(os.path.join(study, f)) as fh:
                cache[f] = json.load(fh)
        return resolve(cache[f], t["pointer"])

    def value(t):
        if "file" in t:
            return leaf(t)
        if t["op"] == "len":
            return len(leaf(t["operands"][0]))
        if t["op"] == "count":
            for o in t["operands"]:
                if leaf(o) != o["value"]:
                    raise ValueError(f"count operand changed: {o}")
            return len(t["operands"])
        return _apply(t["op"], [value(o) for o in t["operands"]])

    for r in records:
        try:
            v = value(r["trace"])
        except (KeyError, IndexError, ValueError, OSError, TypeError) as ex:
            bad.append(f"{r['token']}: {type(ex).__name__}: {ex}")
            continue
        if not _is_num(v) or float(v) != float(r["value"]):
            bad.append(f"{r['token']}: source gives {v!r}, recorded {r['value']!r}")
    return bad


# --------------------------------------------------------------------------------------------- text checks
NUM_RE = re.compile(r"(?<![A-Za-z0-9_.^{}\\/:#'])(-?\d+(?:\.\d+)?(?:e-?\d+)?)(?![A-Za-z0-9_]|\.\d)")


def strip_names(text):
    t = re.sub(r"`[^`\n]*`", " ", text)                                  # code spans
    t = re.sub(r"\]\([^)]*\)", "] ", t)                                  # link targets
    t = re.sub(r"arXiv:(\d{4}\.\d{4,5}|[a-z-]+/\d{7})", " ", t)          # arXiv identifiers
    t = re.sub(r"\b\d{4}-\d{2}-\d{2}(T[0-9:]+Z)?\b", " ", t)             # dates
    t = re.sub(r"\b\d+x\d+\b", " ", t)                                   # lattice labels
    t = re.sub(r"\bB=[01]\b", " ", t)                                    # sector labels
    t = re.sub(r"\bL=\d\b", " ", t)                                      # layer labels of unit ids
    t = re.sub(r"\b(H2-2|Helios-1)\b", " ", t)                           # device names
    t = re.sub(r"\$\d+(?=\\)", "$", t)                                    # LaTeX coefficient of a symbol, $2\sigma
    t = re.sub(r"(?m)^(#+\s*)\d+(\.\d+)*\.?", r"\1", t)                  # heading numbering
    t = re.sub(r"(?m)^(\s*)\d+\.\s", r"\1", t)                           # list numbering
    t = re.sub(r"\bsections? \d+(?:\.\d+)?(?:(?:, | and )\d+(?:\.\d+)?)*", " ", t)   # section references
    return t


def scan(text, records):
    """Numeric tokens of the text that no formatter produced (or more often than produced)."""
    tokens = NUM_RE.findall(strip_names(text))
    seen = Counter(tokens)
    made = Counter(r["token"] for r in records)
    bad = [f"{tok} (x{n}, rendered x{made.get(tok, 0)})" for tok, n in sorted(seen.items()) if n > made.get(tok, 0)]
    return tokens, bad


OPT_WORD = re.compile(r"(?i)\boptim(al|um|ality|ally)\b")


def sentences(text):
    for line in text.split("\n"):
        for s in re.split(r"(?<=[.;!?])\s+", line):
            yield s


def optimal_violations(text) -> list:
    """Sentences that use optimal / optimum / optimality without 'loop fixed point' or 'budget reached'."""
    out = []
    for s in sentences(text):
        if OPT_WORD.search(s) and not any(q in s.lower() for q in QUALIFIERS):
            out.append(s.strip())
    return out


# --------------------------------------------------------------------------------------------- helpers
def git_short():
    return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()


def sha256_rel(rel):
    h = hashlib.sha256()
    with open(os.path.join(STUDY, rel), "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def plan_text():
    with open(os.path.join(STUDY, PLAN)) as fh:
        return fh.read()


def plan_section(txt, head, nxt):
    return txt.split(head, 1)[1].split(nxt, 1)[0]


def arxiv_marks(path=None):
    """({identifier: mark}, record) from the coordinator's arXiv check; ({}, None) when the record does not exist.
    Only entries with found = true get the verified mark; its date is the record's checked_utc (YYYY-MM-DD)."""
    p = path or os.path.join(STUDY, ARXIV_VERIFIED)
    if not os.path.exists(p):
        return {}, None
    with open(p) as fh:
        rec = json.load(fh)
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})T[0-9:]+Z", rec["checked_utc"])
    if not m:
        die(f"{p}: checked_utc {rec['checked_utc']!r} is not an ISO UTC time")
    date = m.group(1)
    return {aid: VERIFIED.format(date=date) for aid, e in rec["entries"].items() if e.get("found") is True}, rec


def plan_literature(txt, marks=None):
    """Bullets of plan section 8 that carry arXiv identifiers (each identifier followed by its mark), and the
    identifiers in order."""
    marks = marks or {}
    sec = plan_section(txt, "## 8. Literature", "\n## 9.")
    bullets, ids = [], []
    for b in re.split(r"\n- ", sec)[1:]:
        b = " ".join(b.split()).rstrip("-").strip()
        found = re.findall(r"arXiv:(\d{4}\.\d{4,5}|[a-z-]+/\d{7})", b)
        if not found:
            continue
        ids += [f for f in found if f not in ids]
        bullets.append(re.sub(r"arXiv:(\d{4}\.\d{4,5}|[a-z-]+/\d{7})",
                              lambda mm: f"arXiv:{mm.group(1)} {marks.get(mm.group(1), UNVERIFIED)}", b))
    return bullets, ids


def plan_new_theorems(txt):
    sec = plan_section(txt, "**New theorems to state and prove", "**Lean done-check**")
    names = []
    for line in sec.split("\n"):
        m = re.match(r"\| (`[^|]*`)", line)
        if m:
            names += re.findall(r"`([A-Za-z_]+)`", m.group(1))
    return names


def cell_key(c):
    return (c["encoding"], c["lattice"], c["device"], c["sector"], c["variant"], c["L"])


# --------------------------------------------------------------------------------------------- report
def build(N: Numbers, arxiv_record=None):
    """Render the report; returns (markdown text, facts dict for the caller and the tests)."""
    txt = plan_text()
    out = []
    w = out.append
    facts = {}

    loops = {t: N.load(LOOP.format(task=t)) for t in TASKS}
    last_rounds = {t: loops[t]["rounds"][-1]["round"] for t in TASKS}
    if len(set(last_rounds.values())) != 1:
        die(f"tasks end in different rounds: {last_rounds}")
    last = next(iter(last_rounds.values()))
    R0 = f"{R_LEVELS}/round-00.json"
    RL = f"{R_LEVELS}/round-{last:02d}.json"
    rl = N.load(RL)
    if N.raw(FREEZE, "sources", "level_record") != RL or N.raw(FREEZE, "status") != "PASS":
        die(f"{FREEZE} does not freeze {RL} with status PASS")
    t0 = loops[TASKS[0]]
    lastv = N.get(LOOP.format(task=TASKS[0]), "rounds", len(t0["rounds"]) - 1, "round")
    firstv = N.get(LOOP.format(task=TASKS[0]), "rounds", 0, "round")
    verdicts = {t: loops[t]["verdict"] for t in TASKS}
    for t, v in verdicts.items():
        if v not in VERDICT_WORDS:
            die(f"{t}: verdict {v!r} is neither FIXED_POINT nor BUDGET_REACHED")
    facts["verdicts"] = verdicts

    # ------------------------------------------------------------------ header
    gc = git_short()
    w("# 013: Compression of the VQE ansatz circuits (workstream HC): final report")
    w("")
    w(f"- Date: {datetime.datetime.now(datetime.timezone.utc).date().isoformat()}")
    w(f"- Git commit: `{gc}` (the HC and H result files are partly untracked on top of it)")
    w("- Prompt in force: `notes/PLAN-HC-vqe-compression.md`, step HC11 (section 7 table), with sections 1, 5 and 8; "
      "study plan `notes/PLAN.md`; workstream H plan `notes/PLAN-H-vqe.md`")
    w("- Generated by `scripts/hc_report.py --final` (`src/hc_final_report.py`); every number below comes from a JSON "
      "file under `results/hc/`, `compress_h/` or `results/h/`.  The token-by-token map (file + JSON pointer, or the "
      f"derivation from such keys) is `{CHECK_OUT}`.")
    w("- Related reports: [`reports/012-vqe.md`](012-vqe.md) (VQE on the original circuits, compared with SKQD), "
      "[`reports/tests/003-hc-freeze.md`](tests/003-hc-freeze.md) (freeze), "
      "[`reports/tests/004-h5-hc-v1-path.md`](tests/004-h5-hc-v1-path.md) and "
      "[`reports/tests/005-h5-hc-v1-caps.md`](tests/005-h5-hc-v1-caps.md) (noisy VQE on the compressed circuits), "
      "[`reports/tests/006-hc10-p6.md`](tests/006-hc10-p6.md) (independent check P6), "
      "[`reports/fixes/001-hc-round5-startup.md`](fixes/001-hc-round5-startup.md); the cap ruling "
      "`prompts/001-h5-hc-v1-group-cap-ruling.md`; the coordinator's log `notes/HC-ROUND-LOG.md`")
    w("")

    # ------------------------------------------------------------------ 1. what was asked
    w("## 1. What was asked")
    w("")
    w("The owner asked to put the VQE ansatz circuits of workstream H through a compression loop, to check the "
      "physics, to prove the rewriting rules in Lean, and to print at each level why every accepted compression is "
      "correct.  The owner's words \"to the optimum level\" are defined by plan section 1 as an operational "
      "verdict per task, loop fixed point (every line of ideas retired) or budget reached (round or run limit hit), "
      "because a proven global minimum is not available by any method used here.  Step HC11 asks for this report, generated "
      "from JSON only, with the verdict wording of section 1, the best count next to the best proven lower bound, the "
      "certificate levels, the physics checks, the timing and the noisy VQE on the compressed circuits, and the level "
      "file `compress_h/levels/LEVELS.md` attached.")
    w("")
    w("Words used below (defined once):")
    w("")
    w("- **Two-qubit gate**: an entangling gate on two qubits (`cx`, `cz`, `cp`, `rzz` in the circuit lists); each "
      "becomes one native ZZ gate on the Quantinuum devices.  Their number is $n_{2q}$; the **two-qubit depth** is "
      "the number of layers of two-qubit gates when gates on disjoint qubits run in parallel.  A **cost key** is "
      "($n_{2q}$, two-qubit depth, number of one-qubit gates), compared in that order.")
    w("- **Ansatz**: the parametrised VQE circuit of workstream H (start state, then layers of factors "
      "$e^{-i\\theta H_\\gamma}$).  **HPD** layer: hops, plaquettes, diagonal; **HD**: the same without plaquettes.")
    w("- **Unit** (planner's label): a piece of an ansatz circuit whose count is tracked: U1 one layer, U2 two "
      "consecutive layers, U3 start state plus first layer, U4 start state plus two or three layers.  **Task**: one "
      "line of proposals with its own specification (`dupflux-bulk`, `spinnet-bulk` build layers; `dupflux-start`, "
      "`spinnet-start` build the start state plus first layer).  **Family**: a line of ideas within a task.")
    w("- **Operator-exact** / **start-exact** (planner's labels): the circuit equals the ansatz unitary on every valid "
      "state for all angles / prepares the ansatz state from the all-zero input for all angles, up to one global "
      "phase.")
    w("- **$-\\ln P_0$**: minus the logarithm of the fault-free probability $P_0$ of a circuit in the device noise "
      "model (H2-2 or Helios-1); the plan's guard: an adopted candidate must not raise it.")
    w("- **Lower bound**: a number of two-qubit gates below which no exact circuit can exist; **gap** = best count "
      "minus lower bound.")
    w("- **Certificate level** (planner's label): T = the candidate follows from its parent by a recorded list of "
      "rewrite steps, each an instance of a Lean theorem; N = the identities used are Lean theorems, but that the "
      "circuit satisfies their hypotheses is checked numerically (checks X1-X5).")
    w("- **Lean**: the proof assistant Lean with the library Mathlib; a statement that compiles there without "
      "`sorry` is machine-checked mathematics.  **MILP**: a mixed-integer linear program, solved numerically.")
    w("")

    # ------------------------------------------------------------------ 2. verdict
    w("## 2. Verdict")
    w("")
    allsame = len(set(verdicts.values())) == 1
    if allsame:
        vw = VERDICT_WORDS[next(iter(verdicts.values()))]
        w(f"**Verdict for every task: {vw}** (`{next(iter(verdicts.values()))}` in each "
          f"`compress_h/archive/<task>/loop.json`), after round {N.i(lastv)}.")
    else:
        w("**Verdicts differ between tasks** (each from `compress_h/archive/<task>/loop.json`):")
    w("")
    vlines = []
    runs = []
    for t in TASKS:
        lf = LOOP.format(task=t)
        lp = loops[t]
        rv = N.get(lf, "runs_used")
        runs.append(rv)
        live = [f for f, x in lp["families"].items() if not x["retired"]]
        ret = [f for f, x in lp["families"].items() if x["retired"]]
        line = (f"- `{t}`: **{VERDICT_WORDS[lp['verdict']]}** (`{lp['verdict']}`), last round "
                f"{N.i(N.get(lf, 'rounds', len(lp['rounds']) - 1, 'round'))}, proposer runs used {N.i(rv)}; families "
                f"still live: {', '.join(f'`{f}`' for f in live) or 'none'}; retired: "
                f"{', '.join(f'`{f}`' for f in ret) or 'none'}")
        vlines.append(line)
        w(line)
    facts["verdict_lines"] = vlines
    w("")
    w(f"Proposer runs used by all four tasks together: {N.i(N.total(runs))} (`/runs_used` of the four `loop.json`).  "
      "The loop stopped at the round limit of plan section 1, not because every family was retired, so no task "
      "reached a loop fixed point.  The family `seed` holds the round-zero baseline programs.  Plan section 7 makes a "
      "task that ends with budget reached a point to ask the owner; the owner approved the rounds that were run, and "
      "the coordinator's log records that no further round is launched without the owner's decision.")
    w("")
    w("No circuit count in this report is claimed optimal beyond the qualifier budget reached: every count below is "
      "the best one found when the loop stopped.")
    w("")
    w("Best count next to the best proven lower bound, per encoding and lattice (details in sections 4 and 5):")
    w("")
    sb = rl["start_bounds"]
    blines = []
    for enc in ("dupflux", "spinnet"):
        for Lx in (3, 4):
            cell = f"{enc} 2x{Lx}"
            uid = f"U4 2x{Lx} B1 HPD L=3"
            s0 = N.get(R0, "level", enc, uid, "after", "cost_key", 0)
            s1 = N.get(RL, "level", enc, uid, "after", "cost_key", 0)
            lb = N.get(SPLITS.format(Lx=Lx), "encodings", enc, "lower_bound_2q_min_over_records")
            if sb[cell]["B1_start_lower_bound_2q"] != [lb.value]:
                die(f"{RL} start_bounds[{cell}] and {SPLITS.format(Lx=Lx)} disagree")
            bk = N.get(RL, "start_bounds", cell, "B1_start_best_key", 0)
            line = (f"- {ENC[enc]} 2x{Lx}: largest unit `{uid}` {N.i(s0)} -> {N.i(s1)} two-qubit gates, best "
                    f"proven lower bound: none (no bound for a layer was proven or recorded); B=1 start circuit "
                    f"{N.i(bk)} two-qubit gates against the proven lower bound {N.i(lb)}, gap {N.i(N.sub(bk, lb))}; "
                    f"proof status: {sb[cell]['proof']}")
            blines.append(line)
            w(line)
    facts["bound_lines"] = blines
    w("")
    w(f"Sources: `{RL}` `/level/<encoding>/<unit>/after/cost_key/0` (best), `{R0}` same pointer (start), "
      f"`results/hc/structure/splits_2x<Lx>.json` `/encodings/<encoding>/lower_bound_2q_min_over_records` (bound), "
      f"`{RL}` `/start_bounds/<cell>/B1_start_best_key/0`.")
    w("")

    # ------------------------------------------------------------------ 3. what was compressed
    w("## 3. What was compressed")
    w("")
    nunits = {enc: N.length(RL, "level", enc) for enc in rl["level"]}
    nfrozen = N.length(FREEZE, "circuits")
    w(f"Two encodings (duplicated flux class A / A v2 and spin network m7), lattices 2x3 and 2x4, layer variants HPD "
      f"and HD, tied angles.  Units per encoding: {', '.join(f'{ENC[e]} {N.i(v)}' for e, v in nunits.items())} "
      f"(`{RL}` `/level/<encoding>`).  The frozen family `hc_v1` holds {N.i(nfrozen)} circuits "
      f"(`{FREEZE}` `/circuits`; one per unit and B=1 sign pattern), status `{N.raw(FREEZE, 'status')}`.")
    w("")
    w("| task | kind | cases with an adopted circuit | source |")
    w("|---|---|---|---|")
    for t in TASKS:
        lf = LOOP.format(task=t)
        kind = "operator-exact segments (layers)" if t.endswith("bulk") else "start-exact segments (start + first layer)"
        w(f"| `{t}` | {kind} | {N.i(N.length(lf, 'adopted'))} | `{lf}` `/adopted` |")
    w("")
    w("Units are assembled from the archived segments of all four tasks (shortest covering, then the adopted passes) "
      "and re-verified end to end; U1 and U2 are operator-exact, U3 and U4 start-exact.")
    w("")

    # ------------------------------------------------------------------ 4. loop outcome and per-unit counts
    w("## 4. Loop outcome per round and the counts per unit")
    w("")
    w("### 4.1 Rounds")
    w("")
    w("| round | adopted entries | certificate level T | certificate level N | rejected | revoked in the round record "
      "| source |")
    w("|---|---|---|---|---|---|---|")
    level_counts = {"T": 0, "N": 0}
    for n in range(0, last + 1):
        rf = f"{R_LEVELS}/round-{n:02d}.json"
        r = N.load(rf)
        ad = r["adopted"]
        lvT = [N.ref(rf, "adopted", k, "certificate_level") for k, a in enumerate(ad) if a["certificate_level"] == "T"]
        lvN = [N.ref(rf, "adopted", k, "certificate_level") for k, a in enumerate(ad) if a["certificate_level"] == "N"]
        if len(lvT) + len(lvN) != len(ad):
            die(f"{rf}: a certificate level other than T or N")
        level_counts["T"] += len(lvT)
        level_counts["N"] += len(lvN)
        w(f"| {N.i(N.get(rf, 'round'))} | {N.i(N.length(rf, 'adopted'))} | {N.i(N.count(lvT))} | "
          f"{N.i(N.count(lvN))} | {N.i(N.length(rf, 'rejected'))} | {N.i(N.length(rf, 'revocations'))} | `{rf}` |")
    facts["level_counts"] = level_counts
    w("")
    rev = []
    for t in TASKS:
        for k, x in enumerate(loops[t].get("revoked") or []):
            rev.append(f"`{x['id']}` (`{t}`, round {N.i(N.get(LOOP.format(task=t), 'revoked', k, 'round'))})")
    w("Revoked after adoption (from `/revoked` of the `loop.json` files; some round records lost these entries, "
      "see the coordinator's log): " + ("; ".join(rev) if rev else "none") + ".  The per-entry "
      "printout (what each proposer changed, why it is correct, where the gates were saved) is the attached level "
      "file (section 10).")
    w("")
    w("### 4.2 Two-qubit gates per unit: start, best, lower bound")
    w("")
    w(f"Start = the level of round {N.i(firstv)} (the original circuits of step H3; for U1, U3, U4 that record "
      f"equals the H3 baseline table, `{R0}` `/baseline_check/status` = `{N.raw(R0, 'baseline_check', 'status')}` on "
      f"{N.i(N.get(R0, 'baseline_check', 'n_compared'))} units; U2 has no H3 entry and starts from the first "
      f"assembly).  Best = the level after round {N.i(lastv)} = the frozen family `hc_v1`.  Lower bound: for no unit "
      "was a lower bound proven or recorded (plan section 1 (ii) knows only trivial bounds for layers), so the gap is "
      "not defined; the only proven bounds are those of the start circuit (section 4.3).  $-\\ln P_0$ is the guard "
      "quantity of the noise model, start -> best.")
    w("")
    w("| encoding | unit | $n_{2q}$ start | $n_{2q}$ best | saving | saving (%) | two-qubit depth start -> best | "
      "$-\\ln P_0$ H2-2 start -> best | $-\\ln P_0$ Helios-1 start -> best | best proven lower bound | gap |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    savings = []
    for enc, units in rl["level"].items():
        for uid in units:
            s0 = N.get(R0, "level", enc, uid, "after", "cost_key", 0)
            s1 = N.get(RL, "level", enc, uid, "after", "cost_key", 0)
            d0 = N.get(R0, "level", enc, uid, "after", "cost_key", 1)
            d1 = N.get(RL, "level", enc, uid, "after", "cost_key", 1)
            p = []
            for dev in DEVICES:
                a = N.raw(R0, "level", enc, uid, "after", "minus_ln_P0").get(dev)
                b = N.raw(RL, "level", enc, uid, "after", "minus_ln_P0").get(dev)
                p.append((N.f(N.get(R0, "level", enc, uid, "after", "minus_ln_P0", dev), 4) if a is not None
                          else "n/a") + " -> " +
                         (N.f(N.get(RL, "level", enc, uid, "after", "minus_ln_P0", dev), 4) if b is not None
                          else "n/a"))
            sv = N.sub(s0, s1)
            savings.append((enc, uid, sv.value))
            w(f"| {ENC[enc]} | `{uid}` | {N.i(s0)} | {N.i(s1)} | {N.i(sv)} | {N.f(N.pct(s0, s1), 1)} | "
              f"{N.i(d0)} -> {N.i(d1)} | {p[0]} | {p[1]} | none proven | not defined |")
    facts["savings"] = savings
    w("")
    w(f"Source: `{R0}` and `{RL}`, pointers `/level/<encoding>/<unit>/after/cost_key/0` ($n_{{2q}}$), `.../1` "
      "(depth), `/level/<encoding>/<unit>/after/minus_ln_P0/<device>`; saving = start - best, saving (%) = "
      "`100 * (start - best) / start`.")
    w("")
    w("### 4.3 Start circuits: the only proven lower bounds")
    w("")
    w("A start circuit prepares the reference state of a sector before the first layer.  For B=0 it is the vacuum "
      "(a product state, one-qubit gates only).  For B=1 the start state is a superposition of a few basis strings "
      "that differ on a few qubits; if it is not a product state across any split of those qubits, any circuit needs "
      "at least one two-qubit gate fewer than the number of those qubits, because the gates must connect them (plan section 1 "
      "(i); the split test is numerical, `results/hc/structure/splits_2x<Lx>.json`).  The Lean theorem planned for "
      "this argument, `product_over_components`, is "
      + ("in" if "product_over_components" in N.raw(LEAN, "rules") else "**not** in")
      + " the rule registry `compress_h/lean_rules.json`, so the bound is an argument on paper, not Lean.")
    w("")
    w("| task | case | key start (first round) | key best | best adopted entry | proven lower bound ($n_{2q}$; paper argument with a numerical split test, not Lean) "
      "| gap |")
    w("|---|---|---|---|---|---|---|")
    for t in ("dupflux-start", "spinnet-start"):
        lf = LOOP.format(task=t)
        lp = loops[t]
        enc = t.split("-")[0]
        for Lx in (3, 4):
            for B in ("B0", "B1"):
                case = f"2x{Lx}:{B}:start"
                seed_dec = lp["rounds"][0]["decisions"]
                se, sj = next((e, j) for e, ds in seed_dec.items() for j, d in enumerate(ds) if d["case"] == case)
                best = lp["adopted"][case][-1]
                ri = next(i for i, r in enumerate(lp["rounds"]) if best in r["entries"])
                bj = next(j for j, d in enumerate(lp["rounds"][ri]["decisions"][best]) if d["case"] == case)
                if lp["rounds"][ri]["decisions"][best][bj]["decision"] != "adopted":
                    die(f"{lf}: {best} is the last adopted entry of {case} but its decision is not 'adopted'")
                kb = N.get(lf, "rounds", ri, "decisions", best, bj, "key", 0)
                ks = N.key(lf, "rounds", 0, "decisions", se, sj, "key")
                kbs = N.key(lf, "rounds", ri, "decisions", best, bj, "key")
                if B == "B1":
                    lb = N.get(SPLITS.format(Lx=Lx), "encodings", enc, "lower_bound_2q_min_over_records")
                    lbs, gap = N.i(lb), N.i(N.sub(kb, lb))
                elif kb.value == 0:
                    lbs, gap = "none needed (no two-qubit gate is used)", "none"
                else:
                    lbs, gap = "none proven", "not defined"
                w(f"| `{t}` | `{case}` | {ks} | {kbs} | `{best}` | {lbs} | {gap} |")
    w("")
    w("Sources: `compress_h/archive/<task>/loop.json` `/rounds/<i>/decisions/<entry>/<j>/key` (keys: $n_{2q}$, "
      "two-qubit depth, one-qubit gates) and `/adopted/<case>` (best entry); "
      "`results/hc/structure/splits_2x<Lx>.json` `/encodings/<encoding>/lower_bound_2q_min_over_records`.")
    w("")

    # ------------------------------------------------------------------ 5. certificates
    w("## 5. Certificates")
    w("")
    w("### 5.1 Certificate level of the adopted entries")
    w("")
    nT = level_counts["T"]
    w("Every adopted entry of rounds "
      f"{N.i(firstv)} to {N.i(lastv)} carries certificate level "
      + ("N; none is level T" if nT == 0 else "T or N as counted in section 4.1")
      + " (`compress_h/levels/round-<NN>.json` `/adopted/<k>/certificate_level`, counts in the table of section "
      "4.1).  No program submitted a `.trace.json`; level N means the rewrite identities are Lean theorems while the "
      "fact that a circuit satisfies their hypotheses rests on the numerical checks X1-X5 (and on the physics checks "
      "of section 6).")
    w("")
    w("### 5.2 Lean rule registry")
    w("")
    used = {}
    for n in range(0, last + 1):
        rf = f"{R_LEVELS}/round-{n:02d}.json"
        for k, a in enumerate(N.load(rf)["adopted"]):
            for j, ru in enumerate(a["rules"]):
                used.setdefault(ru["id"], N.ref(rf, "adopted", k, "rules", j, "id"))
    reg = N.raw(LEAN, "rules")
    missing_used = sorted(set(used) - set(reg))
    if missing_used:
        die(f"adopted entries cite rules missing from {LEAN}: {missing_used}")
    names = plan_new_theorems(txt)
    have = [x for x in names if x in reg]
    lack = [x for x in names if x not in reg]
    w(f"`{LEAN}`: build status `{N.raw(LEAN, 'build_status')}`, toolchain `{N.raw(LEAN, 'lean_toolchain')}`, "
      f"{N.i(N.get(LEAN, 'n_rules'))} rules (`/n_rules`), each with its `#print axioms` line "
      f"({N.i(N.get(LEAN, 'audit_file', 'n_print_axioms'))} lines in `{N.raw(LEAN, 'audit_file', 'file')}`); build "
      f"log `{N.raw(LEAN, 'build_log')}` with sha256 `{N.raw(LEAN, 'build_log_sha256')}`.  Distinct rules cited by "
      f"adopted entries: {N.i(N.count(used.values()))} (first citation of each in "
      "`compress_h/levels/round-<NN>.json` `/adopted/<k>/rules/<j>/id`), all in the registry.  Seed theorems of "
      f"plan section 4 present in the registry: {', '.join(f'`{x}`' for x in have) or 'none'}; not present: "
      f"{', '.join(f'`{x}`' for x in lack) or 'none'}.")
    w("")
    w("What Lean proves here: the rules, as identities for every register size and every angle.  What stays "
      "numerical: that a particular circuit is an instance of a rule, every multiplexor table, every factorisation, "
      "and every final equality (checks X1-X5, P1-P6).")
    w("")
    w("### 5.3 Minimum-support certificates of the multiplexors (inside the construction class)")
    w("")
    S = lambda *k: N.get(CERT, "summary", *k)                          # noqa: E731
    w("A multiplexor here is a block of controlled rotations described by a table of Walsh terms (a sum of parity "
      "functions of the control qubits); the certificate is a MILP bound stating that no table with fewer terms "
      "(smaller support) realises the same target for that control set and frame.  It bounds the construction, not "
      f"the circuit.  `{CERT}` (status `{N.raw(CERT, 'status')}`): {N.i(S('n_circuits'))} circuits, "
      f"{N.i(S('n_multiplexor_occurrences'))} multiplexor occurrences, {N.i(S('n_distinct_tables'))} distinct "
      f"tables, {N.i(S('n_distinct_certified'))} certified; support equal to the MILP bound for "
      f"{N.i(S('n_distinct_certified_optimal_support'))} tables; {N.i(N.length(CERT, 'summary', 'gap_support'))} "
      f"tables keep a gap; the solver hit its time or iteration limit on "
      f"{N.i(S('n_distinct_milp_not_optimal_status'))} tables (there the bound is the solver's best bound, still "
      "valid as a bound).")
    w("")
    w("| table (sha256 prefix) | origin | support used | MILP lower bound | gap | solver |")
    w("|---|---|---|---|---|---|")
    for k, g in enumerate(N.raw(CERT, "summary", "gap_support")):
        u = N.get(CERT, "summary", "gap_support", k, "support_used")
        b = N.get(CERT, "summary", "gap_support", k, "support_lb")
        st = "finished (bound proven)" if g["milp_status"] == "MILP optimal" else "time or iteration limit"
        w(f"| `{g['milp_key'][:12]}` | {g['origin']} | {N.i(u)} | {N.i(b)} | {N.i(N.sub(u, b))} | {st} |")
    w("")
    w(f"Source: `{CERT}` `/summary` and `/summary/gap_support/<k>/support_used`, `.../support_lb`.")
    w("")

    # ------------------------------------------------------------------ 6. physics checks
    w("## 6. Physics checks P1-P6")
    w("")
    V = lambda *k: N.get(VERIFY, *k)                                    # noqa: E731
    C = lambda *k: N.raw(VERIFY, "checks", *k)                          # noqa: E731
    w(f"`{VERIFY}` (step HC8), overall status: `{N.raw(VERIFY, 'status')}`; {N.f(V('core_hours'), 1)} core-hours.  "
      f"`{P6}` (step HC10, tester's own code, Aer double-precision statevector), verdict "
      f"`{N.raw(P6, 'verdict')}`.")
    w("")
    w("| id | what | checked | worst value | tolerance | status |")
    w("|---|---|---|---|---|---|")
    w(f"| P1 | weight outside the sector at the H2 angles (from a certified lower bound of the sector weight $w$) | {N.i(V('checks', 'P1', 'n'))} of "
      f"{N.i(V('checks', 'P1', 'n_expected'))} start-exact circuits | {N.e(V('checks', 'P1', 'worst', 'v'))} | "
      f"{N.e(V('tolerances', 'P1'), 1)} | {C('P1', 'status')} |")
    w(f"| P2 | energy and $F_0$ of the compressed circuit against the H3 circuit, measured difference + bound | "
      f"{N.i(V('checks', 'P2', 'n'))} circuits | energy {N.e(V('checks', 'P2', 'worst_dE_total', 'dE_total'))}, "
      f"$F_0$ {N.e(V('checks', 'P2', 'worst_dF0_total', 'dF0_total'))} | {N.e(V('tolerances', 'P2'), 1)} | "
      f"{C('P2', 'status')} (bound pending sign-off, below) |")
    w(f"| P3 | check V8 of workstream H on the frozen circuits: weight outside the sector, infidelity, energy difference | "
      f"{N.i(V('checks', 'P3', 'n'))} circuits | "
      f"{N.e(V('checks', 'P3', 'worst_weight', 'one_minus_weight_conservative'))}, "
      f"{N.e(V('checks', 'P3', 'worst_fidelity', 'one_minus_fidelity_conservative'))}, "
      f"{N.e(V('checks', 'P3', 'worst_energy', 'abs_dE_conservative'))} | "
      f"{N.e(V('tolerances', 'P3', 'weight'), 1)}, {N.e(V('tolerances', 'P3', 'fidelity'), 1)}, "
      f"{N.e(V('tolerances', 'P3', 'energy'), 1)} | {C('P3', 'status')} |")
    w(f"| P4 | X1-X5 again with fresh seeded angle sets | {N.i(V('checks', 'P4', 'n'))} of "
      f"{N.i(V('checks', 'P4', 'n_expected'))} unit cases | X1 {N.e(V('checks', 'P4', 'worst_X1', 'max_error'))}, "
      f"X5 {N.e(V('checks', 'P4', 'max_X5'))} | X1 {N.e(V('tolerances', 'P4', 'X1'), 1)} | "
      f"{C('P4', 'status')}; full P4 `{C('P4', 'p4_subset', 'full_P4_status')}` |")
    w(f"| P5 | native two-qubit count after conversion at optimisation level zero equals the circuit count | "
      f"{N.i(V('checks', 'P5', 'n_circuits'))} circuits | {N.i(V('checks', 'P5', 'n_equal'))} equal | exact | "
      f"{C('P5', 'status')} |")
    w(f"| P6 | independent check, tester's own code on Aer | {N.i(N.get(P6, 'n_aer_runs'))} Aer runs, "
      f"{N.i(N.get(P6, 'n_case_rows'))} case rows | distance {N.e(N.get(P6, 'worst_l2_over_all'))}; "
      f"{N.i(N.get(P6, 'n_aer_runs_pass'))} runs pass | {N.e(N.get(P6, 'tolerance_X1'), 1)} | "
      f"{N.raw(P6, 'verdict')} |")
    w("")
    w(f"Sources: `{VERIFY}` `/checks/P1/worst/v`, `/checks/P2/worst_dE_total/dE_total`, "
      "`/checks/P2/worst_dF0_total/dF0_total`, `/checks/P3/worst_*`, `/checks/P4/worst_X1/max_error`, "
      f"`/checks/P4/max_X5`, `/checks/P5/n_equal`, `/tolerances/*`; `{P6}` `/n_aer_runs`, `/n_aer_runs_pass`, "
      "`/n_case_rows`, `/worst_l2_over_all`, `/tolerance_X1`.")
    w("")
    w("Open items and caveats of the physics checks:")
    w("")
    p4m = N.length(VERIFY, "checks", "P4", "missing")
    w(f"- **P4 ran only on the owner's subset** ({N.i(N.get(VERIFY, 'checks', 'P4', 'p4_subset', 'n_cases'))} cases: "
      "every 2x3 unit case of both encodings plus, at 2x4, one U1 and one U4 case per encoding; owner decision "
      f"recorded in `/checks/P4/p4_subset/rule`).  {N.i(p4m)} 2x4 cases are not run (`/checks/P4/missing`); the "
      f"projected cost of all cases is {N.f(V('checks', 'P4', 'projection_scaled_by_measured_core_h'), 1)} "
      f"core-hours (record-based projection scaled by the measured ratio "
      f"{N.f(V('checks', 'P4', 'measured_over_projected'), 3)}), against "
      f"{N.f(V('checks', 'P4', 'p4_subset', 'core_h'), 1)} core-hours spent on the subset.  This is planner decision "
      "HC-D12 (plan Amendment A1.6), still open.")
    pb = lambda *k: N.get(VERIFY, "P2_bound_pending_signoff", *k)       # noqa: E731
    w(f"- **P2 bound pending the planner's sign-off.**  P2 passes with the bound $2\\sigma\\delta + \\rho\\delta^2$ "
      f"(worst energy bound {N.e(pb('worst_dE_bound_used'))}, tolerance {N.e(pb('tolerance'), 1)}); the cruder "
      f"V8-style bound recorded beside it reaches {N.e(pb('worst_dE_bound_crude_v8'))} and would exceed the "
      "tolerance.  Tolerance changed: "
      f"{'no' if N.raw(VERIFY, 'P2_bound_pending_signoff', 'tolerance_changed') is False else 'YES'} "
      "(`/P2_bound_pending_signoff`).")
    tr = N.raw(P6_TRACE, "trace")
    w(f"- **P6, level-T trace.**  The done-check asks to replay one adopted level-T trace; there is none "
      f"({N.i(N.get(P6_TRACE, 'trace', 'adopted_level_T_traces_found_in_compress_h'))} adopted level-T traces, "
      f"`{P6_TRACE}` `/trace/adopted_level_T_traces_found_in_compress_h`).  The tester replayed the only level-T "
      f"trace on disk, `{N.raw(P6_TRACE, 'provenance', 'trace_file')}` (the baseline finishing pass on one 2x3 HPD "
      f"layer): {N.i(N.get(P6_TRACE, 'trace', 'n_steps'))} steps, replay accepted "
      f"`{N.raw(P6_TRACE, 'own_checker', 'replay_accepted')}`, {N.i(N.get(P6_TRACE, 'own_checker', 'parent_n_2q'))} "
      f"-> {N.i(N.get(P6_TRACE, 'own_checker', 'candidate_n_2q'))} two-qubit gates.  The coordinator accepted this "
      f"as meeting the intent (`notes/HC-ROUND-LOG.md`); the record's note: `{tr['note']}`.")
    w("- **P6 has no certified bound.**  X1 is defined as distance + ancilla norm + certified pruning bound + "
      "rounding bound; Aer gives no certified rounding bound, so P6 reports the measured distance only "
      "(`reports/tests/006-hc10-p6.md`, list of caveats).  It is a measurement, not a bound.")
    w(f"- P6 recounted {N.i(N.get(P6, 'recount_112', 'ok'))} of {N.i(N.get(P6, 'recount_112', 'files'))} frozen "
      f"files; planted faults detected: `{N.raw(P6, 'negative_controls', 'all_planted_faults_detected')}`; "
      f"{N.f(N.get(P6, 'core_hours', 'total_upper_bound'), 2)} core-hours (upper bound, `/core_hours`).")
    w("")

    # ------------------------------------------------------------------ 7. HC9 timing
    w("## 7. Timing of the noisy cells on the compressed circuits (step HC9)")
    w("")
    w("A faulty trajectory is one run of the noise simulation in which at least one fault was drawn; its cost sets "
      "the cost of a noisy cell.  `s/traj` = seconds per faulty trajectory of the engine that the timing pass chose "
      "(one core).  H3 = original circuits (`results/h/noisy/timing.json`), hc_v1 = compressed circuits "
      f"(`{TIMING_HC}`).")
    w("")
    w("| encoding | lattice | variant | layers | $n_{2q}$ B=0, H3 -> hc_v1 | engine H3 -> hc_v1 | s/traj H3 | "
      "s/traj hc_v1 | ratio hc_v1 / H3 | predicted core-h hc_v1 | peak RSS hc_v1 (MiB) | where |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    h3cells = N.raw(TIMING_H3, "cells")
    slower = []
    for k, c in enumerate(N.raw(TIMING_HC, "cells")):
        j = next(j for j, x in enumerate(h3cells) if (x["encoding"], x["lattice"], x["variant"], x["L"]) ==
                 (c["encoding"], c["lattice"], c["variant"], c["L"]))
        a = N.get(TIMING_H3, "cells", j, "s_per_trajectory")
        b = N.get(TIMING_HC, "cells", k, "s_per_trajectory")
        if b.value > a.value:
            slower.append(f"`{c['encoding']} {c['lattice']} {c['variant']} L={c['L']}`")
        eng3 = h3cells[j].get("engine_chosen", h3cells[j].get("engine"))
        w(f"| {ENC[c['encoding']]} | {c['lattice']} | {c['variant']} | {N.i(N.get(TIMING_HC, 'cells', k, 'L'))} | "
          f"{N.i(N.get(TIMING_H3, 'cells', j, 'n_2q', 'B=0'))} -> {N.i(N.get(TIMING_HC, 'cells', k, 'n_2q', 'B=0'))} | "
          f"{eng3} -> {c.get('engine_chosen', c.get('engine'))} | "
          f"{N.e(a)} | {N.e(b)} | {N.f(N.ratio(b, a), 2)} | {N.f(N.get(TIMING_HC, 'cells', k, 'predicted_core_h'), 3)} "
          f"| {N.f(N.get(TIMING_HC, 'cells', k, 'peak_rss_MiB'), 0)} | {c['where']} |")
    facts["timing_slower"] = slower
    w("")
    w(f"Source: `{TIMING_H3}` and `{TIMING_HC}` `/cells/<k>/s_per_trajectory`, `/cells/<k>/n_2q/B=0`, "
      "`/cells/<k>/predicted_core_h`, `/cells/<k>/peak_rss_MiB`, `/cells/<k>/where`; ratio = hc_v1 / H3.  Predicted "
      f"desktop cost of H5 on hc_v1: {N.f(N.get(TIMING_HC, 'H5_desktop_predicted_core_h'), 2)} ± "
      f"{N.f(N.get(TIMING_HC, 'H5_desktop_predicted_core_h_se'), 2)} core-hours (`/H5_desktop_predicted_core_h`, "
      "standard error `/H5_desktop_predicted_core_h_se`); the timing pass itself used "
      f"{N.f(N.get(TIMING_HC, 'core_hours_used'), 2)} core-hours; status `{N.raw(TIMING_HC, 'status')}`.  Cells "
      "where the compressed circuit costs more seconds per faulty trajectory than the original despite fewer gates: "
      + (", ".join(slower) if slower else "none") + ".  No record here analyses the cause; the compressed circuits "
      "have no term boundaries, so the noise engine cuts them into blocks by a generic rule "
      "(`reports/tests/004-h5-hc-v1-path.md`), which is a candidate explanation, not a measured one.")
    w("")
    w(f"Rerun of N1 on hc_v1 (`{VALIDITY_HC}`): with every fault probability set to zero the estimator returns the "
      f"noiseless result; largest deviation of $Y$ from one {N.e(N.get(VALIDITY_HC, 'checks', 'N1', 'max_abs_Y_minus_1'))}, largest "
      f"energy difference {N.e(N.get(VALIDITY_HC, 'checks', 'N1', 'max_abs_E_PS_minus_noiseless'))}, tolerance "
      f"{N.e(N.get(VALIDITY_HC, 'checks', 'N1', 'tolerance'), 1)}, status "
      f"`{N.raw(VALIDITY_HC, 'checks', 'N1', 'status')}`; N2, N3 and the commuting-set check are inherited from the "
      f"H3 circuits as plan section 6 prescribes (overall `{N.raw(VALIDITY_HC, 'status')}`).")
    w("")

    # ------------------------------------------------------------------ 8. H5 noisy VQE
    w("## 8. Noisy VQE on the compressed circuits against the original circuits and SKQD")
    w("")
    w("**Every noisy VQE number in this section carries the label \"optimistic for VQE\"**: the noisy energies assume "
      "an ideal measurement of the hop and plaquette sets (no basis-rotation circuits), no readout error, and shot "
      "noise only by formula (plan `notes/PLAN-H-vqe.md` section 4).  $E_{PS} - E_0$ is the post-selected noisy "
      "energy minus the exact ground-state energy of the sector, in units of the hopping coefficient "
      f"(`{CMP}` `/units`); $Y$ the post-selection yield; $P_0$ the fault-free probability of the cell's circuit.  "
      "The VQE angles are the H2 angles of the original circuits; the compressed circuits are exact, so the noiseless "
      "energy is unchanged (P2) and only the noise differs.")
    w("")
    s5 = lambda *k: N.get(H5_HC, *k)                                    # noqa: E731
    w(f"Run record `{H5_HC}`: status `{N.raw(H5_HC, 'status')}`, {N.i(s5('cells_ok'))} of {N.i(s5('cells_total'))} "
      f"cells ok, {N.f(s5('core_hours_used'), 2)} core-hours (`/core_hours_used`, inside the run total "
      f"{N.f(s5('caps', 'run_total_core_h'), 1)} of the cap ruling `prompts/001-h5-hc-v1-group-cap-ruling.md`, "
      "`/caps`); N6 is `"
      f"{N.raw(H5_HC, 'N6', 'status')}` and inherited from the H3 run (`/N6_mode` = `{N.raw(H5_HC, 'N6_mode')}`).  "
      f"The original run (`{H5_H3}`) used {N.f(N.get(H5_H3, 'core_hours_used'), 2)} desktop core-hours plus "
      f"{N.f(N.get(H5_H3, 'perlmutter', 'node_hours_total'), 3)} Perlmutter node-hours.")
    w("")

    # H3 cells and hc_v1 cells
    h3 = N.raw(CMP, "vqe_noisy_cells")
    h3idx = {cell_key(c): k for k, c in enumerate(h3)}
    hc_rows = N.raw(H5_HC, "rows")
    hc = []
    for k, r in enumerate(hc_rows):
        cf = r["cell"]
        c = N.load(cf)
        key = cell_key(c)
        if key not in h3idx:
            die(f"{cf}: no H3 cell with key {key}")
        j = h3idx[key]
        ac = h3[j]["angles_case"]
        if f"/{ac}.json" not in c["angles_source"]:
            die(f"{cf}: angles {c['angles_source']!r} are not those of the H3 cell ({ac})")
        if c["status"] != "COMPLETE":
            die(f"{cf}: status {c['status']}")
        hc.append({"file": cf, "key": key, "h3": j, "partner": h3[j]["holds_partner_state"]})
    if len(hc) != len(h3):
        die(f"{H5_HC} has {len(hc)} cells, {CMP} has {len(h3)}")

    w("### 8.1 Per cell")
    w("")
    w("| encoding | lattice | device | sector | variant | layers | $n_{2q}$ H3 -> hc_v1 | $P_0$ H3 | $P_0$ hc_v1 | "
      "$E_{PS} - E_0$ H3 | $E_{PS} - E_0$ hc_v1 | partner state |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    order = sorted(range(len(hc)), key=lambda i: (hc[i]["key"][1], hc[i]["key"][0], hc[i]["key"][2],
                                                  hc[i]["key"][3], hc[i]["key"][4], hc[i]["key"][5]))
    for i in order:
        x = hc[i]
        j, cf = x["h3"], x["file"]
        enc, lat, dev, sec, var, L = x["key"]
        w(f"| {ENC[enc]} | {lat} | {DEV[dev]} | {sec} | {var} | {N.i(N.get(cf, 'L'))} | "
          f"{N.i(N.get(CMP, 'vqe_noisy_cells', j, 'n_2q'))} -> {N.i(N.get(cf, 'n_2q'))} | "
          f"{N.f(N.get(CMP, 'vqe_noisy_cells', j, 'P0'), 4, noisy=True)} | {N.f(N.get(cf, 'P0'), 4, noisy=True)} | "
          f"{N.pm(N.get(CMP, 'vqe_noisy_cells', j, 'E_PS_minus_E0'), N.get(CMP, 'vqe_noisy_cells', j, 'se_E_PS'), 4, noisy=True)} | "
          f"{N.pm(N.get(cf, 'E_PS_minus_E0'), N.get(cf, 'se_E_PS'), 4, noisy=True)} | "
          f"{'yes' if x['partner'] else 'no'} |")
    w("")
    lower = [N.ref(x["file"], "E_PS_minus_E0") for x in hc
             if N.raw(x["file"], "E_PS_minus_E0") < h3[x["h3"]]["E_PS_minus_E0"]]
    notlower = [f"`{x['file'].split('cells/')[1][:-5]}`" for x in hc
                if not N.raw(x["file"], "E_PS_minus_E0") < h3[x["h3"]]["E_PS_minus_E0"]]
    w(f"The compressed circuit gives the lower $E_{{PS}} - E_0$ in {N.i(N.count(lower))} of "
      f"{N.i(N.length(H5_HC, 'rows'))} cells; the others: {', '.join(notlower) if notlower else 'none'} (compare their "
      "standard errors in the table).  It gives the higher $P_0$ in every cell"
      + ("" if all(N.raw(x["file"], "P0") > h3[x["h3"]]["P0"] for x in hc) else " except some (see the table)")
      + ".")
    facts["hc_not_lower"] = notlower
    w("")
    w(f"Sources: H3 = `{CMP}` `/vqe_noisy_cells/<k>/n_2q`, `/P0`, `/E_PS_minus_E0`, `/se_E_PS`, "
      "`/holds_partner_state`; hc_v1 = the cell files named in "
      f"`{H5_HC}` `/rows/<k>/cell` (`results/h/noisy_hc_v1/cells/<encoding>/<lattice>/<device>/<cell>.json`), keys "
      "`/n_2q`, `/P0`, `/E_PS_minus_E0`, `/se_E_PS`.  \"partner state\": the noiseless angles hold more weight on "
      "the exact first excited state of the sector than on the ground state (B=1: the baryon's near-degenerate "
      "partner); a hc_v1 cell inherits the flag of the H3 cell with the same angles (checked: same angle file).")
    w("")

    # best cells
    def best(cells, ground_only):
        pool = [c for c in cells if not (ground_only and c["partner"])]
        return min(pool, key=lambda c: c["E"]) if pool else None

    h3_list = [{"key": cell_key(c), "E": c["E_PS_minus_E0"], "partner": c["holds_partner_state"], "j": k,
                "file": c["file"]} for k, c in enumerate(h3)]
    hc_list = [{"key": x["key"], "E": N.raw(x["file"], "E_PS_minus_E0"), "partner": x["partner"], "file": x["file"]}
               for x in hc]
    cmp2x3 = {(r["device"], r["sector"]): k for k, r in enumerate(N.raw(CMP, "comparison_2x3"))}
    nb = N.raw(CMP, "vqe_noisy_best")
    differ = []
    best_pairs = []
    w("### 8.2 Best cell per lattice, device and sector, under both rules")
    w("")
    w("Original rule (`" + nb[next(iter(nb))]["overall"]["rule"] + "`, as in `reports/012-vqe.md`): the lowest $E_{PS} - E_0$ "
      "among all complete cells.  Ground-state-only rule (`" + nb[next(iter(nb))]["ground_state_only_rule"] + "`): "
      "the same, but only cells whose noiseless angles hold the ground state.  The two rules differ where the lowest "
      "noisy energy belongs to a partner-state cell, i.e. a cell whose low energy is that of the wrong state.  The "
      "selection over the H3 cells reproduces `/vqe_noisy_best` of the comparison record (checked by the generator).")
    w("")
    w("| lattice | device | sector | rule | best H3 cell | $E_{PS} - E_0$ H3 | best hc_v1 cell | $E_{PS} - E_0$ hc_v1 | "
      "SKQD $E_R - E_0$ (noisy, same device) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for bk in nb:
        lat, dev, sec = bk.split("|")
        for rule, go, rk in (("original", False, "overall"), ("ground state only", True, "overall_ground_state_only")):
            sel = lambda L: [c for c in L if (c["key"][1], c["key"][2], c["key"][3]) == (lat, dev, sec)]  # noqa: E731
            b3, bh = best(sel(h3_list), go), best(sel(hc_list), go)
            if b3 is None or b3["file"] != nb[bk][rk]["file"]:
                die(f"{bk} {rule}: own selection {b3 and b3['file']} != {CMP} /vqe_noisy_best/{bk}/{rk}/file")
            if go and (bk, "H3") not in differ and b3["file"] != nb[bk]["overall"]["file"]:
                differ.append((bk, "H3"))
            if go and bh is not None:
                bo = best(sel(hc_list), False)
                if bo["file"] != bh["file"]:
                    differ.append((bk, "hc_v1"))
            d3 = f"{ENC[b3['key'][0]]} {b3['key'][4]}, {N.i(N.get(CMP, 'vqe_noisy_cells', b3['j'], 'L'))} layer(s)"
            e3 = N.pm(N.get(CMP, "vqe_noisy_cells", b3["j"], "E_PS_minus_E0"),
                      N.get(CMP, "vqe_noisy_cells", b3["j"], "se_E_PS"), 4, noisy=True)
            if bh is None:
                dh, eh = "none", "n/a"
            else:
                dh = f"{ENC[bh['key'][0]]} {bh['key'][4]}, {N.i(N.get(bh['file'], 'L'))} layer(s)"
                eh = N.pm(N.get(bh["file"], "E_PS_minus_E0"), N.get(bh["file"], "se_E_PS"), 4, noisy=True)
            skv = None
            if lat == "2x3" and (dev, sec) in cmp2x3 and "skqd" in N.raw(CMP, "comparison_2x3", cmp2x3[(dev, sec)]):
                q = cmp2x3[(dev, sec)]
                skv = N.raw(CMP, "comparison_2x3", q, "skqd", "E_R_minus_E0")
                sk = (N.e(N.get(CMP, "comparison_2x3", q, "skqd", "E_R_minus_E0")) + " (bootstrap sd "
                      + N.e(N.get(CMP, "comparison_2x3", q, "skqd", "bootstrap_sd")) + ")")
            else:
                sk = "no noisy SKQD energy in the comparison record"
            best_pairs.append((bh["E"] if bh else float("inf"), b3["E"], skv))
            w(f"| {lat} | {DEV[dev]} | {sec} | {rule} | {d3}{' (partner state)' if b3['partner'] else ''} | {e3} | "
              f"{dh}{' (partner state)' if bh and bh['partner'] else ''} | {eh} | {sk} |")
    facts["rules_differ"] = differ
    w("")
    allbetter = all(r[0] < r[1] for r in best_pairs)
    skqd_below = all(r[2] is None or r[2] < r[0] for r in best_pairs)
    w("Reading: in "
      + ("every row" if allbetter else "not every row")
      + " the best compressed-circuit cell has a lower $E_{PS} - E_0$ than the best original-circuit cell; at 2x3 "
      "the noisy SKQD energy error is "
      + ("below the best noisy VQE energy error in every row" if skqd_below else "not below the best noisy VQE "
                                                                                   "energy error in every row")
      + " (the VQE numbers being optimistic for VQE).  Under the original rule at 2x3 B=1 the lowest noisy energies "
      "belong to partner-state cells for both circuit families; the ground-state-only rule moves the best cell to "
      "a ground-state cell with a higher energy, which is the honest comparison with SKQD.")
    facts["best_all_better"], facts["skqd_below"] = allbetter, skqd_below
    w("")
    dl = sorted({bk for bk, _ in differ})
    w("The two rules pick different cells at: " + (", ".join(f"`{x}`" for x in dl) if dl else "nowhere") + ".  "
      f"Sources: `{CMP}` `/vqe_noisy_cells/<k>/E_PS_minus_E0`, `/se_E_PS`, `/L`, `/vqe_noisy_best`, "
      "`/comparison_2x3/<k>/skqd/E_R_minus_E0`, `/comparison_2x3/<k>/skqd/bootstrap_sd`; hc_v1 cell files as in "
      "section 8.1.  SKQD here is the noisy SKQD of the campaign (duplicated flux class A circuits, "
      f"{N.i(N.get(CMP, 'skqd_n_2q_per_circuit_2x3', 'n_2q'))} two-qubit gates per circuit at 2x3, "
      "`/skqd_n_2q_per_circuit_2x3/n_2q`); at 2x4 the comparison record has no noisy SKQD energy.")
    w("")

    # ------------------------------------------------------------------ 9. literature
    w("## 9. Literature")
    w("")
    marks, rec = arxiv_marks(arxiv_record)
    bullets, ids = plan_literature(txt, marks)
    facts["arxiv_ids"] = ids
    facts["arxiv_marks"] = {aid: marks.get(aid, UNVERIFIED) for aid in ids}
    unver = [aid for aid in ids if aid not in marks]
    facts["arxiv_unverified"] = unver
    if rec is None:
        w("From plan section 8.  No arXiv check record exists (`" + ARXIV_VERIFIED + "`): every identifier below is "
          f"marked \"{UNVERIFIED}\" and must be checked against arXiv before the mark is removed.")
    else:
        w("From plan section 8.  The coordinator checked the identifiers against the arXiv API (method `"
          + rec["method"] + "`, at `" + rec["checked_utc"] + "`; record `" + ARXIV_VERIFIED + "`, title and authors "
          "as returned under `/entries/<id>`).  An identifier that the record lists with `found` true is marked "
          "\"(verified on arXiv <date of the check>)\"; "
          + ("every cited identifier is in that case." if not unver else
             "the identifiers " + ", ".join(f"`{x}`" for x in unver) + " are not, and keep the mark \""
             + UNVERIFIED + "\" until they are checked."))
    w("")
    for b in bullets:
        w(f"- {b}")
    w("")

    # ------------------------------------------------------------------ 10. attachment
    w("## 10. Attachment: the level file")
    w("")
    rounds_md = sorted(f for f in os.listdir(os.path.join(STUDY, R_LEVELS)) if re.fullmatch(r"round-\d\d\.md", f))
    w(f"The plan attaches `{LEVELS_MD}` (link: [`LEVELS.md`](../{LEVELS_MD})), sha256 "
      f"`{sha256_rel(LEVELS_MD)}`.  It is the concatenation of the per-round printouts "
      f"{', '.join(f'`{x}`' for x in rounds_md)}, each rendered by `scripts/hc_report.py --round N` from its "
      "`round-<NN>.json` only; it carries, per adopted candidate, the proposer's own SUMMARY and WHY lines, the Lean "
      "rules with their statements, the X1-X5 numbers, and the savings per case.  It is attached by reference (not "
      "copied here) because of its size; its quoted proposer lines are the proposers' words, not verdicts of this "
      "report.")
    w("")

    # ------------------------------------------------------------------ 11. problems
    w("## 11. Problems, assumptions and open items")
    w("")
    w("- **Lower bounds.**  No lower bound for any unit (U1-U4) exists in any record: plan section 1 (ii) knows only "
      "trivial bounds for layers and no script computed one.  The best count next to a proven lower bound can "
      "therefore be given only for the B=1 start circuit (section 4.3), and that bound is an argument on paper, not "
      "Lean.")
    w("- **Verdict needs the owner.**  Every task ends with budget reached; plan section 7 makes that a stop-and-ask "
      "point.  Live families remain (section 2).")
    w("- **P4** covers the owner's subset only (HC-D12 open); **P2** uses a bound that awaits the planner's sign-off; "
      "**P6** replayed a baseline trace because no adopted entry is level T, and gives a measured distance, not a "
      "certified bound (section 6).")
    w("- **Noisy VQE numbers are optimistic for VQE** (ideal measurement, no readout error) and depend on the noise "
      "model; $P_0$ in the timing and the guard comes from the same model.")
    w("- **Timing.**  Some compressed circuits are slower per faulty trajectory than the originals (section 7); the "
      "cause is not analysed in any record.")
    if facts["arxiv_unverified"]:
        w("- **Literature identifiers not yet re-verified**: "
          + ", ".join(f"`{x}`" for x in facts["arxiv_unverified"]) + " (section 9).")
    w("")
    return "\n".join(out), facts


def generate(out_path, check_out=CHECK_OUT, write=True, arxiv_record=None):
    """Build, check, and (if every check passes) write the report and its check record."""
    N = Numbers()
    text, facts = build(N, arxiv_record)
    tokens, bad = scan(text, N.records)
    if bad:
        die("numbers in the text that no formatter produced: " + ", ".join(bad))
    probs = verify_records(N.records)
    if probs:
        die("numbers that do not trace to their JSON source: " + "; ".join(probs[:10]))
    viol = optimal_violations(text)
    if viol:
        die(f"'optimal' without the qualifier of plan section 1: {viol}")
    if not any(q in text for q in QUALIFIERS):
        die("the verdict wording of plan section 1 is missing")
    if text.count(OPT) < N.noisy_uses:
        die("a noisy VQE number lacks its label")
    for aid in facts["arxiv_ids"]:
        if not re.search(re.escape(f"arXiv:{aid} ") + r"(\(identifier not yet re-verified\)|"
                         r"\(verified on arXiv \d{4}-\d{2}-\d{2}\))", text):
            die(f"arXiv:{aid} carries neither {UNVERIFIED} nor the verified mark")
        if f"arXiv:{aid} {facts['arxiv_marks'][aid]}" not in text:
            die(f"arXiv:{aid} does not carry its mark {facts['arxiv_marks'][aid]}")
    check = {"what": "HC11 number check of the final report: every numeric token, its JSON source (file + JSON "
                     "pointer) or its derivation from such sources",
             "report": os.path.relpath(os.path.abspath(out_path), STUDY) if out_path else None,
             "allowed_roots": list(ALLOWED_ROOTS),
             "n_tokens_in_text": len(tokens), "n_records": len(N.records), "n_noisy_labelled": N.noisy_uses,
             "verdicts": facts["verdicts"], "arxiv_ids": facts["arxiv_ids"], "arxiv_marks": facts["arxiv_marks"],
             "arxiv_record": ARXIV_VERIFIED if arxiv_record is None else arxiv_record,
             "status": "PASS", "records": N.records}
    if write:
        import hc_common as C
        os.makedirs(os.path.dirname(os.path.join(STUDY, check_out)), exist_ok=True)
        with open(out_path, "w") as fh:
            fh.write(text)
        check["provenance"] = C.provenance(step="HC11")
        C.dump(check, os.path.join(STUDY, check_out))
    return text, facts, check, N
