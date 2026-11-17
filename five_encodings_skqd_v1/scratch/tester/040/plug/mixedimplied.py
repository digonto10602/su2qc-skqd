# second mutation: 'lowered' stays right but the implied plaquette CX is computed with the raw package count (the original D1 defect)
import importlib.machinery as m
_orig = m.SourceFileLoader.exec_module
def patched(self, module):
    _orig(self, module)
    if getattr(module, "__name__", "") == "m6_report_script":
        o = module.package_plaquette_facts
        def f(D):
            out = o(D)
            for x in out: x["implied"] = x["package"] - (x["general"] - x["gen"]["cx"])
            return out
        module.package_plaquette_facts = f
m.SourceFileLoader.exec_module = patched
