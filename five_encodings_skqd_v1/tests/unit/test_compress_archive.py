"""Plan 003 step 7.2 / plan 004 section 4: fenc.compress.archive, spec and brief (a temporary study folder; the committed seed entries are checked
against the evaluator's own numbers)."""
import hashlib
import json
import math
import pathlib
import shutil
import stat

import pytest

from fenc.compress import archive, brief, evaluate, run_candidate, spec, tasks

STUDY = pathlib.Path(__file__).resolve().parents[2]
SEED_SRC = STUDY / "compress" / "programs" / "twelve-hop" / "seed" / "000-general.py"
TASKS = tasks.TASKS


def _strict(path):
    def boom(c):
        raise ValueError(f"non-strict JSON constant {c}")

    return json.loads(pathlib.Path(path).read_text(), parse_constant=boom)


def _root(tmp_path, task="twelve-hop", family="seed", name="000-general.py", text=None):
    prog = tmp_path / "compress" / "programs" / task / family / name
    prog.parent.mkdir(parents=True)
    prog.write_text(SEED_SRC.read_text() if text is None else text)
    return tmp_path, prog


def _fake(**kw):
    base = dict(task="twelve-hop", mode="full", program="x", program_sha256="", valid=True, reason="ok", message="", error=1e-14, cases=[], lattice=[],
                metrics={"cx": 1}, key=[10, 20, 30, 7], summary="s", family="seed", parent=None, discoveries=[], build_timeout_s=75.0, n_build_jobs=9,
                wall_s=0.1)
    base.update(kw)
    return lambda path, task, mode: dict(base, program=str(path), mode=mode, program_sha256=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest())


# ---------------------------------------------------------------------------------------------- committed seed entries
@pytest.mark.parametrize("task", TASKS)
def test_committed_seed_entry_is_valid_strict_json_and_consistent(task):
    e = _strict(STUDY / "compress" / "archive" / task / "entries" / "r00-seed-000.json")
    assert e["id"] == "r00-seed-000" and e["round"] == 0 and e["family"] == "seed" and e["mode"] == "full" and e["task"] == task
    assert e["valid"] is True and e["reason"] == "ok" and e["error"] <= 1e-10 and e["error_finite"] is True and e["nonfinite_fields"] == []
    assert e["program"] == f"compress/programs/{task}/seed/000-general.py"
    assert e["program_sha256"] == hashlib.sha256((STUDY / e["program"]).read_bytes()).hexdigest()
    assert e["n_build_jobs"] == len(tasks.get(task).cases("full")) * len(tasks.get(task).thetas)
    assert e["build_timeout_s"] == evaluate.build_timeout_s(e["n_build_jobs"])
    assert e["lattice"] and all(r["error"] <= 1e-10 and r["cover"] == "pattern" for r in e["lattice"])
    assert max(r["error"] for r in e["lattice"]) <= e["error"] <= 1e-10
    assert "git_commit" in e["provenance"] and e["provenance"]["parameters"]["round"] == 0
    assert archive.check(task) == []


def test_committed_seed_keys_are_the_counts_keys():
    keys = {t: _strict(STUDY / "compress" / "archive" / t / "entries" / "r00-seed-000.json")["key"] for t in TASKS}
    assert keys["twelve-hop"][0] == 544 and keys["spinnet-hop"][0] == 5596 and keys["lsh-transcoder"][0] == 8 + 21 and keys["lsh-diag"][0] == 72 + 168 + 264


def test_committed_seed_programs_are_read_only_and_identical():
    """Changed by the planner (plan prompts/005 section 3.4, audit 006 N9; the name is kept so that old reports still point at it).
    Before: `not st_mode & S_IWUSR` on the four seed programs.  Git stores only the executable bit (`git ls-files -s` shows 100644 for all 48
    archived programs), so that assertion tested the working copy it ran in, not the committed files: it failed on every fresh clone and would
    have passed on an edited seed whose mode was reset.  Now: the content guarantee itself, for EVERY archived program of the four tasks (the
    bytes have the sha256 recorded in the entry and in the index), plus the identity of the four seeds.  The read-only mode is a local barrier
    against accidental edits; it is tested where a test controls the mode (`test_add_writes_entry_and_index_and_locks_the_program` below,
    tests/acceptance/m8/test_m8_archive_lock.py) and restored on a clone by `python -m fenc.compress.archive --task T --lock`."""
    shas = set()
    for t in TASKS:
        p = STUDY / "compress" / "programs" / t / "seed" / "000-general.py"
        shas.add(hashlib.sha256(p.read_bytes()).hexdigest())
        index = {r["id"]: r for r in _strict(STUDY / "compress" / "archive" / t / "index.json")}
        files = sorted((STUDY / "compress" / "archive" / t / "entries").glob("*.json"))
        assert files and sorted(index) == [f.stem for f in files]
        for f in files:
            e = _strict(f)
            got = hashlib.sha256((STUDY / e["program"]).read_bytes()).hexdigest()
            assert got == e["program_sha256"] == index[e["id"]]["program_sha256"], f"{t}/{e['id']}: archived program changed"
    assert len(shas) == 1


# ---------------------------------------------------------------------------------------------- add / index / check / close
def test_add_writes_entry_and_index_and_locks_the_program(tmp_path):
    root, prog = _root(tmp_path)
    e = archive.add("twelve-hop", prog, 0, root)                          # a real full-mode evaluation (seconds)
    assert e["id"] == "r00-seed-000" and e["valid"] and e["key"][0] == 544 and e["n_build_jobs"] == 9 and e["build_timeout_s"] == 75.0
    assert e["program"] == "compress/programs/twelve-hop/seed/000-general.py" and len(e["program_sha256"]) == 64 and not e["program"].startswith("/")
    ent = _strict(root / "compress/archive/twelve-hop/entries/r00-seed-000.json")
    assert ent["id"] == e["id"] and ent["key"] == e["key"] and ent["program_sha256"] == e["program_sha256"] and ent["lattice"] == e["lattice"]
    idx = _strict(root / "compress/archive/twelve-hop/index.json")
    assert [r["id"] for r in idx] == ["r00-seed-000"] and idx[0]["key"] == e["key"] and idx[0]["entry"].endswith("r00-seed-000.json")
    assert not prog.stat().st_mode & stat.S_IWUSR                        # immutable from now on
    assert archive.check("twelve-hop", root) == []
    assert archive.best("twelve-hop", root=root)["id"] == "r00-seed-000" and archive.best("twelve-hop", "nope", root) is None


def test_duplicate_program_and_duplicate_entry_are_refused(tmp_path):
    root, prog = _root(tmp_path)
    archive.add("twelve-hop", prog, 0, root, evaluate=_fake())
    with pytest.raises(archive.ArchiveError, match="already archived"):
        archive.add("twelve-hop", prog, 1, root, evaluate=_fake())
    copy = prog.parent / "001-copy.py"
    copy.write_text(prog.read_text() + "\n# changed\n")
    ent = archive.add("twelve-hop", copy, 0, root, evaluate=_fake())
    assert ent["id"] == "r00-seed-001"
    again = prog.parent / "001-other.py"                                  # same round, family and NNN as an existing entry
    again.write_text(prog.read_text() + "\n# other\n")
    with pytest.raises(archive.ArchiveError, match="exists"):
        archive.add("twelve-hop", again, 0, root, evaluate=_fake())


def test_bad_locations_names_and_family_are_refused(tmp_path):
    root, prog = _root(tmp_path)
    for bad in (tmp_path / "elsewhere.py", prog.parent):
        bad.parent.mkdir(exist_ok=True)
        if bad.suffix:
            bad.write_text("x")
        with pytest.raises(archive.ArchiveError):
            archive.add("twelve-hop", bad, 0, root, evaluate=_fake())
    wrong_name = prog.parent / "seed-one.py"
    wrong_name.write_text("x")
    with pytest.raises(archive.ArchiveError, match="NNN-slug"):
        archive.add("twelve-hop", wrong_name, 0, root, evaluate=_fake())
    other = prog.parent.parent / "F1" / "000-x.py"
    other.parent.mkdir()
    other.write_text("x")
    with pytest.raises(archive.ArchiveError, match="FAMILY"):
        archive.add("twelve-hop", other, 1, root, evaluate=_fake(family="seed"))
    with pytest.raises(ValueError):
        archive.add("no-such-task", prog, 0, root)


def test_non_finite_error_is_stored_as_null_with_a_flag(tmp_path):
    root, prog = _root(tmp_path)
    nan = float("nan")
    e = archive.add("twelve-hop", prog, 0, root, evaluate=_fake(valid=False, reason="inexact", error=nan,
                                                                  cases=[{"key": "eta=i", "error": nan, "cx": None}], lattice=[{"error": float("inf")}]))
    assert e["error"] is None and e["error_finite"] is False
    assert e["nonfinite_fields"] == ["$.error", "$.cases[0].error", "$.lattice[0].error"] and e["cases"][0]["error"] is None
    text = (root / "compress/archive/twelve-hop/entries/r00-seed-000.json").read_text()
    assert "NaN" not in text and "Infinity" not in text
    ent = _strict(root / "compress/archive/twelve-hop/entries/r00-seed-000.json")
    assert ent["error"] is None and ent["error_finite"] is False
    row = _strict(root / "compress/archive/twelve-hop/index.json")[0]
    assert row["error"] is None and row["error_finite"] is False and row["valid"] is False
    assert archive.best("twelve-hop", root=root) is None


def test_strictify_and_dump_strict():
    import numpy as np

    obj, bad = archive.strictify({"a": np.float64("nan"), "b": [1.0, np.inf, np.int64(3)], "c": np.array([1.0, np.nan]), "d": (True, None)})
    assert bad == ["$.a", "$.b[1]", "$.c[1]"] and obj == {"a": None, "b": [1.0, None, 3], "c": [1.0, None], "d": [True, None]}
    with pytest.raises(ValueError):
        archive.dump_strict("/dev/null", {"x": math.nan})


def test_check_detects_a_changed_program_and_a_broken_index(tmp_path):
    root, prog = _root(tmp_path)
    archive.add("twelve-hop", prog, 0, root, evaluate=_fake())
    assert archive.check("twelve-hop", root) == []
    prog.chmod(0o644)
    prog.write_text(prog.read_text() + "# edited\n")
    assert any("changed after archiving" in p for p in archive.check("twelve-hop", root))
    idx = root / "compress/archive/twelve-hop/index.json"
    rows = json.loads(idx.read_text())
    idx.write_text(json.dumps([]))
    assert any("not listed" in p for p in archive.check("twelve-hop", root))
    rows[0]["valid"] = False
    idx.write_text(json.dumps(rows))
    assert any("differs" in p for p in archive.check("twelve-hop", root))
    (root / "compress/archive/twelve-hop/entries/r00-seed-000.json").unlink()
    assert any("no entry file" in p for p in archive.check("twelve-hop", root))


def test_close_writes_loop_json(tmp_path):
    root, prog = _root(tmp_path)
    archive.add("twelve-hop", prog, 0, root, evaluate=_fake())
    f1 = root / "compress/programs/twelve-hop/F1/000-a.py"
    f1.parent.mkdir()
    f1.write_text(SEED_SRC.read_text().replace("seed", "F1"))
    archive.add("twelve-hop", f1, 2, root, evaluate=_fake(family="F1", key=[9, 20, 30, 7]))
    loop = archive.close("twelve-hop", "a", 5, root)
    assert loop == _strict(root / "compress/archive/twelve-hop/loop.json")
    assert loop["stop_reason"] == "a" and loop["proposer_runs"] == 5 and loop["rounds"] == 2 and loop["families"] == ["F1"]
    with pytest.raises(archive.ArchiveError):
        archive.close("twelve-hop", "z", 1, root)
    assert archive.best("twelve-hop", root=root)["id"] == "r02-F1-000"          # smaller key wins


def test_archive_cli(tmp_path, capsys):
    root, prog = _root(tmp_path)
    assert archive.main(["--task", "no-such", "--check"]) == 2
    assert archive.main(["--task", "twelve-hop", "--add", str(prog), "--root", str(root)]) == 2               # --round missing
    assert archive.main(["--task", "twelve-hop", "--add", str(tmp_path / "nope.py"), "--round", "0", "--root", str(root)]) == 2
    assert archive.main(["--task", "twelve-hop", "--close", "--root", str(root)]) == 2
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 0
    assert "consistent" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------- spec
def test_spec_renders_twice_identical_and_matches_the_committed_file():
    a, b = spec.render("twelve-hop"), spec.render("twelve-hop")
    assert a == b and (STUDY / "compress" / "specs" / "twelve-hop.md").read_text() == a
    assert "`gate_set`" in a and "(544, 1932, 975, 12)" in a and "eta=i" in a and "Jordan-Wigner" in a


@pytest.mark.parametrize("task", ("lsh-transcoder", "lsh-diag"))
def test_committed_lsh_specs_are_current(task):
    assert (STUDY / "compress" / "specs" / f"{task}.md").read_text() == spec.render(task)


def test_spec_cli(tmp_path):
    assert spec.main(["--task", "no-such"]) == 2
    assert spec.main(["--task", "lsh-transcoder", "--out", str(tmp_path)]) == 0
    assert spec.main(["--task", "lsh-transcoder", "--out", str(tmp_path), "--check"]) == 0
    (tmp_path / "lsh-transcoder.md").write_text("edited")
    assert spec.main(["--task", "lsh-transcoder", "--out", str(tmp_path), "--check"]) == 1


# ---------------------------------------------------------------------------------------------- brief
def test_every_brief_has_this_studys_contract(tmp_path):
    root, prog = _root(tmp_path)
    archive.add("twelve-hop", prog, 0, root, evaluate=_fake())
    for text in (brief.render("twelve-hop", ideation=True, root=root), brief.render("twelve-hop", 1, "F1", root=root)):
        assert "## This study's contract" in text
        for name in brief.FORBIDDEN_NAMES:
            assert name in text                                                       # the su2qc-encoding names it overrides are named
        assert "python -m fenc.compress.run_candidate <program.py> --task twelve-hop --trial" in text and "PYTHONPATH=src" in text
        assert "def build(ctx)" in text and "ctx.new_builder()" in text and "SUMMARY:" in text and "FAMILY" in text
        for folder in ("compress/ideation/", "scratch/proposer/"):
            assert f"{root}/{folder}" in text
        for never in ("src/", "tests/", "prompts/", "reports/", "results/"):
            assert f"`{never}`" in text
        assert "every bit pattern a physical state can show on your wires" in text and "graphify query" in text
    r1 = brief.render("twelve-hop", 1, "F1", root=root)
    assert f"{root}/compress/programs/twelve-hop/F1/" in r1 and "/F1/000-<slug>.py" in r1


def test_round_brief_data_comes_from_the_archive(tmp_path):
    root, prog = _root(tmp_path)
    archive.add("twelve-hop", prog, 0, root, evaluate=_fake())
    for i, (fam, key, valid, disc) in enumerate([("F1", [9, 1, 1, 1], True, ["DISCOVERY: a"]), ("F1", [8, 1, 1, 1], False, []),
                                                 ("F2", [7, 1, 1, 1], True, ["DISCOVERY: b"]), ("F2", [6, 1, 1, 1], True, []),
                                                 ("F3", [5, 1, 1, 1], True, []), ("F4", [4, 1, 1, 1], True, [])]):
        p = root / "compress/programs/twelve-hop" / fam / f"{i:03d}-x.py"
        p.parent.mkdir(exist_ok=True)
        p.write_text(f"# {i}\n")
        archive.add("twelve-hop", p, 1, root, evaluate=_fake(family=fam, key=key, valid=valid, reason="ok" if valid else "inexact",
                                                              summary=f"try {i}", discoveries=disc))
    text = brief.render("twelve-hop", 2, "F1", root=root)
    parent = text.split("## Parent program")[1].split("## Other archive")[0]
    assert "r01-F1-000" in parent and "r01-F1-001" not in parent                       # the family's best VALID program
    other = text.split("## Other archive entries")[1].split("## Last attempts")[0]
    assert [x for x in ("F2", "F3", "F4") if f"`{x}`" in other] == ["F2", "F3", "F4"] and other.index("r01-F4-005") < other.index("r01-F3-004") < other.index("r01-F2-003")
    assert "F1" not in other and "(4, 1, 1, 1)" in other
    last = text.split("## Last attempts of family `F1`")[1].split("## DISCOVERY")[0]
    assert "r01-F1-000" in last and "r01-F1-001" in last and "inexact" in last
    disc = text.split("## DISCOVERY lines so far")[1]
    assert "DISCOVERY: a" in disc and "DISCOVERY: b" in disc
    assert f"{root}/compress/programs/twelve-hop/F1/002-<slug>.py" in text               # next free NNN: 000, 001 are used


def test_brief_without_a_valid_parent_and_the_cli(tmp_path, capsys):
    root, prog = _root(tmp_path)
    assert "No seed entry is archived yet" in brief.render("twelve-hop", ideation=True, root=root)
    assert "No valid parent exists yet" in brief.render("twelve-hop", 1, "F1", root=root)
    assert brief.main(["--task", "twelve-hop", "--ideation", "--root", str(root)]) == 0
    assert (root / "compress/briefs/twelve-hop/ideation.md").is_file()
    assert brief.main(["--task", "twelve-hop", "--round", "3", "--family", "F2", "--root", str(root)]) == 0
    assert (root / "compress/briefs/twelve-hop/r03-F2.md").is_file()
    assert brief.main(["--task", "no-such", "--ideation"]) == 2
    assert brief.main(["--task", "twelve-hop"]) == 2
    assert brief.main(["--task", "twelve-hop", "--ideation", "--round", "1"]) == 2
    assert brief.main(["--task", "twelve-hop", "--round", "1", "--family", "../x", "--root", str(root)]) == 2


def test_run_candidate_runs_a_committed_seed(capsys):
    assert run_candidate.main([str(SEED_SRC), "--task", "lsh-transcoder"]) == 0
    assert "key (cx, t_eps, depth, qubits) = (29, 27, 33, 6)" in capsys.readouterr().out


def test_add_refuses_when_the_evaluated_file_is_not_the_hashed_one(tmp_path):
    """Plan 004 / report 046 N2: the sha256 taken before the evaluation must equal the evaluation's own; otherwise nothing is archived."""
    root, prog = _root(tmp_path)
    real = _fake()

    def swapped(path, task, mode):
        return dict(real(path, task, mode), program_sha256="0" * 64)

    with pytest.raises(archive.ArchiveError, match="different file"):
        archive.add("twelve-hop", prog, 0, root, evaluate=swapped)
    assert not (root / "compress/archive/twelve-hop").exists() and prog.stat().st_mode & stat.S_IWUSR       # nothing written, program not locked
    archive.add("twelve-hop", prog, 0, root, evaluate=real)                                                 # the honest evaluation is archived


def test_transcoder_spec_says_the_task_has_no_angle():
    text = spec.render("lsh-transcoder")
    assert "The task has no angle" in text and "identical duplicates" in text and "skeleton check is trivially satisfied" in text
