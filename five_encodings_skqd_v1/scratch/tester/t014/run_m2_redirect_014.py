import importlib.util, pathlib, sys
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("m2_decoder_t014", STUDY / "scripts" / "m2_decoder.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
mod.OUT = STUDY / "scratch" / "tester" / "t014" / "decoder_out"
rc = mod.main(); print("rc", rc); sys.exit(rc)
