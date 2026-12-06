"""expressir — Python runtime for the EXPRESS/Part-21 core.

Drives the expressir-rs engine through its C ABI: schema parse,
remark attach, format, check, and the ISO 10303-21 population — the
same engine the ruby, rust, wasm, and TypeScript runtimes use.
"""

from ._engine import BACKEND, engine_version
from ._ffi import ExpressirError, ParseFailed, load
from .api import (
    attach_remarks,
    check,
    flatten_schema,
    format,
    parse_population,
    parse_population_recovering,
    parse_schema,
    validate_population,
    xref,
)

try:
    from importlib.metadata import PackageNotFoundError, version

    __version__ = version("expressir")
except PackageNotFoundError:  # running from a source checkout
    __version__ = "0.0.0.dev0"

__all__ = [
    "BACKEND",
    "ExpressirError",
    "ParseFailed",
    "attach_remarks",
    "check",
    "engine_version",
    "flatten_schema",
    "format",
    "load",
    "parse_population",
    "parse_population_recovering",
    "parse_schema",
    "validate_population",
    "__version__",
]
