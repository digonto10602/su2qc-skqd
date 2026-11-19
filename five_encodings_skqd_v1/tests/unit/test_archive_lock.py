"""Plan 005 step 8.1 (D31): fenc.compress.archive.writable / lock / --lock and the extra line of --check.  The integrity guarantee is the sha256;
the read-only mode is a local barrier that a clone loses (git stores only the executable bit)."""
import json
import pathlib
import stat

import pytest

from fenc.compress import archive, tasks

STUDY = pathlib.Path(__file__).resolve().parents[2]
WRITE = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def _clone(tmp_path, task="twelve-hop", ids=("r00-seed-000", "r01-F1-001")):
    """The archive of `task` restricted to `ids`, as a fresh clone leaves it (every program mode 0644)."""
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


@pytest.mark.parametrize("task", tasks.TASKS)
def test_the_committed_archive_passes_check_whatever_its_modes(task):
    assert archive.check(task) == []                         # modes are not part of the integrity check
    assert all(r.endswith(".py") for r in archive.writable(task))


def test_lock_is_idempotent_and_changes_modes_only(tmp_path):
    root, progs, rels = _clone(tmp_path)
    before = [p.read_bytes() for p in progs]
    assert archive.lock("twelve-hop", root) == rels
    assert archive.lock("twelve-hop", root) == [] and archive.writable("twelve-hop", root) == []
    assert [p.read_bytes() for p in progs] == before
    assert all(p.stat().st_mode & stat.S_IRUSR and not p.stat().st_mode & WRITE for p in progs)


@pytest.mark.parametrize("mode", [0o664, 0o646, 0o666, 0o620])
def test_a_group_or_other_writable_program_is_listed(tmp_path, mode):
    root, progs, rels = _clone(tmp_path)
    for p in progs:
        p.chmod(0o444)
    progs[1].chmod(mode)
    assert archive.writable("twelve-hop", root) == [str(progs[1].relative_to(root))]
    archive.lock("twelve-hop", root)
    assert archive.writable("twelve-hop", root) == []


def test_lock_refuses_an_inconsistent_archive_and_changes_nothing(tmp_path):
    root, progs, rels = _clone(tmp_path)
    progs[0].write_text(progs[0].read_text() + "\n# edited\n")
    with pytest.raises(archive.ArchiveError, match="changed after archiving"):
        archive.lock("twelve-hop", root)
    assert archive.writable("twelve-hop", root) == rels


def test_unknown_task_is_a_value_error(tmp_path):
    with pytest.raises(ValueError):
        archive.writable("no-such-task", tmp_path)
    with pytest.raises(ValueError):
        archive.lock("no-such-task", tmp_path)


def test_command_line_lock_and_the_extra_line_of_check(tmp_path, capsys):
    root, progs, rels = _clone(tmp_path)
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "consistent (2 entries)" in out and "2 archived program(s) writable" in out
    assert archive.main(["--task", "twelve-hop", "--lock", "--root", str(root)]) == 0
    assert "2 program(s) made read-only" in capsys.readouterr().out
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 0
    assert "0 archived program(s) writable" in capsys.readouterr().out
    progs[0].chmod(0o644)
    progs[0].write_text(progs[0].read_text() + "\n# edited\n")
    assert archive.main(["--task", "twelve-hop", "--lock", "--root", str(root)]) == 2
    assert archive.main(["--task", "twelve-hop", "--check", "--root", str(root)]) == 1
    assert archive.main(["--task", "no-such-task", "--lock"]) == 2
