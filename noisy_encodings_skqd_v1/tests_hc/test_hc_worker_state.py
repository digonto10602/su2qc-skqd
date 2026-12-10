"""Workstream HC: a build job must not depend on the jobs built before it in the same build worker.

Round 3 (scratch/fixer/hc-worker-state/REPORT.md): the build worker loaded the program under test and every chain
program once and reused the module objects for all its jobs.  frameshare-003's module-level cache `_DC` has a key
("slide", name, pos, ...) without the lattice, so a 2x3 build earlier in the same worker changed the later 2x4 build of
the unit U4 2x4 B1 HPD L=3: a different, inexact circuit (X1 1.27 instead of 1.6e-13), and A6 revoked an entry.

Toy programs here carry the same defect on purpose: a module-level cache keyed by the term name only (not the
lattice).  Built in one worker in both orders, every job must give the circuit it gives alone.
"""
from __future__ import annotations

import pathlib
import sys

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

TASK = "dupflux-bulk"
HEAD = '''"""worker-state test program

SUMMARY: test
WHY: test
"""
FAMILY = "test"
PARENT = None
KIND = "{kind}"
SEGMENTS = ["term:hop0"]
RULES = []
_CACHE = {{}}                                  # keyed by the term name only: the lattice is missing on purpose
'''
SEGMENT = HEAD.format(kind="segment") + '''

def build(ctx):
    name = ctx.factors[0]["name"]
    if name not in _CACHE:
        _CACHE[name] = ctx.Lx
    return [("p", [0], float(_CACHE[name]))]   # the angle records the lattice the cached value came from
'''
PASS = HEAD.format(kind="pass") + '''

def rewrite(ir, ctx):
    if "n" not in _CACHE:
        _CACHE["n"] = ctx.Lx
    return list(ir) + [("rz", [1], float(_CACHE["n"]))]
'''


def _case(Lx):
    return next(c for c in U.task_cases(TASK, Lx) if [nm for _, nm in c.factors] == ["hop0"])


def _assembly_job(case, chain, passes):
    spec = {"pieces": [{"task": TASK, "case": case.key, "lo": 0, "hi": 1, "start": False, "chain": chain}],
            "passes": passes}
    return E.assembly_job({"case": case.key, "tag": "worker-state test", "signs": [],
                           "angles": U.angle_set(case, 0)}, case, spec)


def _segment_jobs(case):
    cov = E.coverage(case, U.N_RANDOM_SETS["trial"])
    return [j for j, _ in E._jobs_for(case, "trial", cov["sets"][:1], [])][:1]


def _lattice_marks(irs):
    return [[g[2] for g in ir if g[0] in ("p", "rz")] for ir in irs]


def test_job_modules_are_fresh_and_released(tmp_path):
    prog = tmp_path / "seg.py"
    prog.write_text(SEGMENT)
    a, b = E.JobModules(), E.JobModules()
    m1 = a.load(str(prog), "hc_worker_state_probe")
    m1._CACHE["hop0"] = 99
    a.release()
    assert "hc_worker_state_probe" not in sys.modules
    m2 = b.load(str(prog), "hc_worker_state_probe")
    assert m2 is not m1 and m2._CACHE == {}                    # a new module object, no state from the first load
    assert m2.build.__code__.co_filename == str(prog)          # raising_element finds program frames by path
    b.release()


def test_assembly_build_independent_of_earlier_jobs_in_the_worker(tmp_path):
    c3, c4 = _case(3), _case(4)
    seg, ps = tmp_path / "seg.py", tmp_path / "pass.py"
    seg.write_text(SEGMENT)
    ps.write_text(PASS)
    chain = [E.chain_element(seg, "segment")]
    passes = [E.chain_element(ps, "pass")]
    j3, j4 = _assembly_job(c3, chain, passes), _assembly_job(c4, chain, passes)
    with open(tmp_path / "marker.py", "w") as fh:
        fh.write('"""assembly-only worker run\n\nSUMMARY: none\nWHY: none\n"""\n')
    # two workers in one call: worker 0 builds 2x3 then 2x4, worker 1 builds 2x4 then 2x3
    irs, failure, _ = E.run_builds(tmp_path / "marker.py", {"kind": "assemble"}, TASK, [j3, j4, j4, j3],
                                   [[0, 1], [2, 3]])
    assert failure is None
    marks = _lattice_marks([E.ir_from_json(js) for js in irs])
    assert marks == [[3.0, 3.0], [4.0, 4.0], [4.0, 4.0], [3.0, 3.0]], marks    # every build sees its own lattice
    assert irs[0] == irs[3] and irs[1] == irs[2]                                # order in the worker is irrelevant


def test_program_under_test_build_independent_of_earlier_jobs_in_the_worker(tmp_path):
    c3, c4 = _case(3), _case(4)
    prog = tmp_path / "seg.py"
    prog.write_text(SEGMENT)
    j3, j4 = _segment_jobs(c3), _segment_jobs(c4)
    jobs = j3 + j4 + j4 + j3
    n3, n4 = len(j3), len(j4)
    chunks = [list(range(n3 + n4)), list(range(n3 + n4, 2 * (n3 + n4)))]
    irs, failure, _ = E.run_builds(prog, {"kind": "segment"}, TASK, jobs, chunks)
    assert failure is None
    marks = _lattice_marks([E.ir_from_json(js) for js in irs])
    assert marks == [[3.0]] * n3 + [[4.0]] * n4 + [[4.0]] * n4 + [[3.0]] * n3, marks
