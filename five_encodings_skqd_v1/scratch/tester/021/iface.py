import inspect, sys
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import params, skqd_run, decoder_stats
from fenc.compress import tasks, evaluate, archive, brief, spec, run_candidate
from fenc.terms import archive as tarch, twelve, spinnet, lsh
import fenc.terms as T
print("SHOTS", params.SHOTS, len(params.SHOTS), params.SHOTS == (10,30,100,300,1000,3000,10000,30000,100000))
print("VARIANTS", params.VARIANTS, params.VARIANTS == ("general","compressed","m7"))
print("ARCHIVE", params.ARCHIVE, params.ARCHIVE == {"twelve":"r05-F4-005","spinnet":"r02-F1-002"})
print("SEEDS", params.SEEDS)
print("TASKS", tasks.TASKS, tasks.TASKS == ("twelve-hop","spinnet-hop","lsh-transcoder","lsh-diag"))
for f in (skqd_run.circuit_rng, skqd_run.sample, skqd_run.subspace, skqd_run.solve, skqd_run.run_cell, decoder_stats.single_flip,
          twelve.plaquette_archive, tarch.entry, tarch.program_circuit, tasks.get, evaluate.evaluate_program,
          T.build_term, T.build_step):
    g = getattr(f, "__wrapped__", f)
    print(getattr(f,"__module__",""), g.__name__, inspect.signature(g))
print("hop_local_gates cached:", hasattr(twelve._hop_local_gates, "cache_info"), "plaquette_archive cached:", hasattr(twelve.plaquette_archive,"cache_info"))
for mod in (archive, brief, spec, run_candidate):
    print(mod.__name__, "main" in dir(mod), inspect.signature(mod.main))
for f in (tasks.get, ):
    try: f("bogus")
    except Exception as e: print("tasks.get bogus ->", type(e).__name__)
