"""archive.writable / archive.lock of plan 005 section 3.4 (prototype)."""
import stat


def install():
    from .compress import archive as A

    W = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH

    def _programs(task_id, root=None):
        r = A._root(root)
        return [r / e["program"] for e in A.entries(task_id, root)]

    def writable(task_id, root=None):
        if task_id not in A.T.TASKS:
            A.T.get(task_id)
        r = A._root(root)
        return sorted(str(p.relative_to(r)) for p in _programs(task_id, root) if p.is_file() and p.stat().st_mode & W)

    def lock(task_id, root=None):
        if A.check(task_id, root):
            raise A.ArchiveError(f"archive of {task_id} is not consistent: nothing locked")
        r = A._root(root)
        out = writable(task_id, root)
        for rel in out:
            p = r / rel
            p.chmod(p.stat().st_mode & ~W)
        return out

    A.writable, A.lock = writable, lock
    real_main = A.main

    def main(argv=None):
        import sys
        argv = list(sys.argv[1:] if argv is None else argv)
        if "--lock" not in argv:
            return real_main(argv)
        task = argv[argv.index("--task") + 1]
        root = argv[argv.index("--root") + 1] if "--root" in argv else None
        try:
            done = lock(task, root)
        except A.ArchiveError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"archive of {task}: {len(done)} program(s) made read-only")
        return 0

    A.main = main
