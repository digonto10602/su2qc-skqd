"""Plan 004 step 7.0a: unknown task ids and modes are a ValueError before anything else; known ids stay stubs until steps 7.1 / 7.2."""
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


@pytest.mark.parametrize("task", tasks.TASKS)
def test_known_ids_are_still_stubs(task, tmp_path):
    with pytest.raises(NotImplementedError):
        tasks.get(task)
    with pytest.raises(NotImplementedError):
        evaluate.evaluate_program(tmp_path / "p.py", task)
    with pytest.raises(NotImplementedError):
        evaluate.embedded_terms(tmp_path / "p.py", task)


def test_bad_mode_is_a_value_error(tmp_path):
    with pytest.raises(ValueError):
        evaluate.evaluate_program(tmp_path / "p.py", "twelve-hop", mode="nope")
