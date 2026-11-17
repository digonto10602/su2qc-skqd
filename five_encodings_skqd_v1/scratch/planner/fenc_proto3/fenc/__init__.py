"""Planner prototype overlay (prompts/003): production `src/fenc` + throw-away additions.  NOT production code."""
import pathlib

_REAL = pathlib.Path(__file__).resolve().parents[4] / "src" / "fenc"
__path__.append(str(_REAL))          # modules not overridden in this folder are the production ones

from . import paths  # noqa: E402

paths.ensure()

from . import _m4  # noqa: E402

_m4.install()

from . import _m5_decoder  # noqa: E402

_m5_decoder.install()
