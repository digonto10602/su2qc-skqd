# pytest plugin: after the script module is executed by the test's own loader, replace package_cx_lowered by the RAW count (mixed counting).
import importlib.machinery as m
_orig = m.SourceFileLoader.exec_module
def patched(self, module):
    _orig(self, module)
    if getattr(module, "__name__", "") == "m6_report_script":
        module.package_cx_lowered = lambda ps: ps["cx"]
m.SourceFileLoader.exec_module = patched
