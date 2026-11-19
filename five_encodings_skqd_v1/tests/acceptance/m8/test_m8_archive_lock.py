"""M8 -- integrity of the archived programs without relying on file modes (audit 006 N9); plan prompts/005 section 3.4; METHODS section 14
("Archive integrity").

Git stores only the executable bit, so the read-only mode that `archive --add` sets is lost on every clone.  The guarantee is the sha256 in
the entry; the mode is a local barrier against accidental edits, restored by `archive.lock`.

Interface under test (additions to `fenc.compress.archive`; `check` keeps its meaning and its exit code):
    archive.writable(task_id, root=None) -> [program path relative to the study folder]   archived programs that have a write bit, sorted
    archive.lock(task_id, root=None) -> [paths made read-only]     removes the write bits of every archived program; ArchiveError (nothing
                                                                   changed) unless archive.check(task_id, root) == []
    python -m fenc.compress.archive --task T --lock [--root DIR]   exit 0; exit 2 for an inconsistent archive
Tolerances: none (bytes, hashes, mode bits).
"""
import hashlib
import json
import stat

import pytest

from conftest import STUDY, fenc

TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
WRITE = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def _clone(tmp_path, task="twelve-hop", ids=("r00-seed-000", "r01-F1-001")):
    """A study folder as a fresh `git clone` leaves it: the archive of `task` restricted to `ids`, every program with mode 0644."""
    src = STUDY / "compress" / "archive" / task
    dst = tmp_path / "compress" / "archive" / task
    (dst / "entries").mkdir(parents=True)
    rows = [r for r in json.loads((src / "index.json").read_text()) if r["id"] in ids]
    assert len(rows) == len(ids)
    (dst / "index.json").write_text(json.dumps(rows))
    progs = []
    for r in rows:
        (dst / "entries" / f"{r['id']}.json").write_bytes((src / "entries" / f"{r['id']}.json").read_bytes())
        p = tmp_path / r["program"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((STUDY / r["program"]).read_bytes())
        p.chmod(0o644)
        progs.append(p)
    return tmp_path, progs, sorted(r["program"] for r in rows)


@pytest.mark.parametrize("task", TASKS)
def test_M8_K1_every_archived_program_has_the_recorded_sha256(task):
    """The integrity guarantee, on the committed tree and on any clone, whatever the file modes are."""
    archive = fenc("compress.archive")
    d = STUDY / "compress" / "archive" / task
    index = {r["id"]: r for r in json.loads((d / "index.json").read_text())}
    files = sorted((d / "entries").glob("*.json"))
    assert files and sorted(index) == [f.stem for f in files]
    for f in files:
        e = json.loads(f.read_text())
        sha = hashlib.sha256((STUDY / e["program"]).read_bytes()).hexdigest()
        assert sha == e["program_sha256"] == index[e["id"]]["program_sha256"], f"{task}/{e['id']}: the archived program was changed"
    assert archive.check(task) == []


def test_M8_K1_the_four_seed_programs_are_one_file():
    shas = {hashlib.sha256((STUDY / "compress" / "programs" / t / "seed" / "000-general.py").read_bytes()).hexdigest() for t in TASKS}
    assert len(shas) == 1


def test_M8_K2_a_fresh_clone_is_consistent_and_lock_restores_the_read_only_modes(tmp_path):
    archive = fenc("compress.archive")
    root, progs, rels = _clone(tmp_path)
    before = [p.read_bytes() for p in progs]
    assert archive.check("twelve-hop", root) == []                       # modes are not part of the integrity check
    assert archive.writable("twelve-hop", root) == rels
    assert archive.lock("twelve-hop", root) == rels
    assert all(not p.stat().st_mode & WRITE for p in progs) and all(p.stat().st_mode & stat.S_IRUSR for p in progs)
    assert archive.writable("twelve-hop", root) == [] and archive.lock("twelve-hop", root) == []      # idempotent
    assert [p.read_bytes() for p in progs] == before and archive.check("twelve-hop", root) == []
    with pytest.raises(ValueError):
        archive.writable("no-such-task", root)


def test_M8_K3_lock_never_seals_a_changed_program(tmp_path):
    archive = fenc("compress.archive")
    root, progs, rels = _clone(tmp_path)
    progs[1].write_text(progs[1].read_text() + "\n# edited after archiving\n")
    assert any("changed after archiving" in m for m in archive.check("twelve-hop", root))
    with pytest.raises(archive.ArchiveError):
        archive.lock("twelve-hop", root)
    assert archive.writable("twelve-hop", root) == rels                   # nothing was made read-only


def test_M8_K4_command_line(tmp_path, capsys):
    archive = fenc("compress.archive")
    root, progs, rels = _clone(tmp_path)
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 0          # writable files do not fail the check
    assert archive.main(["--task", "twelve-hop", "--lock", "--root", str(root)]) == 0
    assert all(not p.stat().st_mode & WRITE for p in progs)
    progs[0].chmod(0o644)
    progs[0].write_text(progs[0].read_text() + "\n# edited\n")
    assert archive.main(["--task", "twelve-hop", "--lock", "--root", str(root)]) == 2
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 1
