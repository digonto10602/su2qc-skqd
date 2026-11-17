"""Plan 004 step 7.0a / plan 003 steps 7.1-7.2: unknown task ids and modes are a ValueError before anything else; all four tasks are implemented
(tests/unit/test_compress_evaluator.py, test_compress_lsh_tasks.py)."""
import pytest

from fenc.compress import evaluate, tasks


@pytest.mark.parametrize("bad", ["no-such-task", "", "Twelve-Hop", "twelve"])
def test_unknown_task_id_is_a_value_error(bad, tmp_path):
    with pytest.raises(ValueError, match="TASKS"):
        tasks.get(bad)
    with pytest.raises(ValueError):
        evaluate.evaluate_program(tmp_path / "does-not-exist.py", bad)          # task id is checked before the file is read
    with pytest.raises(ValueError):
        evaluate.embedded_terms(tmp_path / "does-not-exist.py", bad)


def test_every_task_id_is_implemented():
    assert tuple(tasks.IMPLEMENTED) == tuple(tasks.TASKS)
    for t in tasks.TASKS:
        task = tasks.get(t)
        assert task.id == t and task.cases("trial") and task.cases("full")


@pytest.mark.parametrize("task", tasks.TASKS)
def test_bad_mode_is_a_value_error(task, tmp_path):
    with pytest.raises(ValueError):
        evaluate.evaluate_program(tmp_path / "p.py", task, mode="nope")
    with pytest.raises(ValueError):
        evaluate.embedded_terms(tmp_path / "p.py", task, mode="nope")
