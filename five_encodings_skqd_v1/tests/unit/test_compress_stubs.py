"""Plan 004 step 7.0a / plan 003 step 7.1: unknown task ids and modes are a ValueError before anything else; the two LSH tasks stay stubs
until plan 003 step 7.2 (the implemented tasks are tested in test_compress_evaluator.py)."""
import pytest

from fenc.compress import evaluate, tasks

LSH = ("lsh-transcoder", "lsh-diag")


@pytest.mark.parametrize("bad", ["no-such-task", "", "Twelve-Hop", "twelve"])
def test_unknown_task_id_is_a_value_error(bad, tmp_path):
    with pytest.raises(ValueError, match="TASKS"):
        tasks.get(bad)
    with pytest.raises(ValueError):
        evaluate.evaluate_program(tmp_path / "does-not-exist.py", bad)          # task id is checked before the file is read
    with pytest.raises(ValueError):
        evaluate.embedded_terms(tmp_path / "does-not-exist.py", bad)


@pytest.mark.parametrize("task", LSH)
def test_lsh_tasks_are_still_stubs(task, tmp_path):
    assert task in tasks.TASKS and task not in tasks.IMPLEMENTED
    with pytest.raises(NotImplementedError):
        tasks.get(task)
    with pytest.raises(NotImplementedError):
        evaluate.evaluate_program(tmp_path / "p.py", task)
    with pytest.raises(NotImplementedError):
        evaluate.embedded_terms(tmp_path / "p.py", task)


@pytest.mark.parametrize("task", tasks.TASKS)
def test_bad_mode_is_a_value_error(task, tmp_path):
    with pytest.raises(ValueError):
        evaluate.evaluate_program(tmp_path / "p.py", task, mode="nope")
    with pytest.raises(ValueError):
        evaluate.embedded_terms(tmp_path / "p.py", task, mode="nope")
