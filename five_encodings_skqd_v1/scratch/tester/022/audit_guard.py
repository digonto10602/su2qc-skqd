"""Audit-hook check: any open()/os.open with a write/create flag, mkdir, rename or remove under vendor/ is recorded."""
import sys, os
V = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/vendor"
hits, opens = [], []
def hook(ev, args):
    if ev == "open":
        p, mode, flags = args
        if isinstance(p, (str, bytes)) and str(p).startswith(V):
            opens.append(str(p))
            w = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if w: hits.append((ev, str(p), mode, flags))
    elif ev in ("os.mkdir", "os.rename", "os.remove", "os.rmdir", "shutil.copyfile") and any(str(a).startswith(V) for a in args if isinstance(a, (str, bytes))):
        hits.append((ev, args))
sys.addaudithook(hook)
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
t = C.fenc("terms")
for Lx in (2, 3):
    tc = t.build_term("twelve", Lx, "plaq", 0, 0.3, 4.0, variant="compressed")
print("dont_write_bytecode =", sys.dont_write_bytecode, "| files opened under vendor:", len(opens), "| write/create/rename/mkdir events under vendor:", len(hits))
print("opened .py program files:", sorted({o.split('vendor/su2qc-encoding-0eb4b72/')[1] for o in opens if "compress/programs" in o or "compress/archive" in o}))
print(hits[:5])
