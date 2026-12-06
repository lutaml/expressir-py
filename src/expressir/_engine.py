"""Engine selection: the native PyO3 module when the wheel ships it,
the ctypes path over the C ABI otherwise.

Both engines expose the same functions with the same Python-level
signatures — JSON or text in and out, bools and ``None`` as native
values — and raise the same exceptions: the engine's message comes
out as ``ParseFailed`` on both. The native module (``expressir._native``,
built from expressir-rs's ``src/ffi/py_express.rs``) calls the same
``expr_*`` entry points the ctypes wrapper loads, so the two paths
cannot drift in behaviour; the native one drops the per-call ctypes
overhead and the hand-registered restypes.
"""

from __future__ import annotations

from ._ffi import ExpressirError, ParseFailed, call, engine_version as _ctypes_version, load

try:
    from . import _native as _pyo3  # type: ignore[attr-defined]
except ImportError:  # a source build, or a platform without the extension
    _pyo3 = None


class _NativeEngine:
    """The PyO3 module: typed calls, the GIL released inside the engine."""

    backend = "pyo3"

    @staticmethod
    def _run(fn, *args):
        try:
            return fn(*args)
        except RuntimeError as error:  # the engine's message (expr_last_error)
            raise ParseFailed(str(error)) from error

    def version(self) -> str:
        return _pyo3.version()

    def parse_schema(self, source: str) -> str:
        return self._run(_pyo3.parse_schema, source)

    def attach_remarks(self, wire_json: str, source: str, annotations: bool) -> str:
        return self._run(_pyo3.attach_remarks, wire_json, source, annotations)

    def format(self, wire_json: str, no_remarks: bool) -> str:
        return self._run(_pyo3.format, wire_json, no_remarks)

    def check(self, wire_json: str, dialect: str | None) -> str:
        return self._run(_pyo3.check, wire_json, dialect)

    def parse_population(self, source: str) -> str:
        return self._run(_pyo3.parse_population, source)

    def validate_population(self, entities_json: str, source: str) -> str:
        return self._run(_pyo3.validate_population, entities_json, source)

    def flatten_schema(self, wire_json: str, root_id: str, longform_name: str) -> str:
        return self._run(_pyo3.flatten_schema, wire_json, root_id, longform_name)

    def xref(self, schema_source: str, population_source: str) -> str:
        return self._run(_pyo3.xref, schema_source, population_source)

    def parse_population_recovering(self, source: str) -> str:
        return self._run(_pyo3.parse_population_recovering, source)


class _CtypesEngine:
    """The C ABI through ctypes: the source-build path."""

    backend = "ctypes"

    def version(self) -> str:
        return _ctypes_version()

    def parse_schema(self, source: str) -> str:
        return call(load().expr_parse_schema, source)

    def attach_remarks(self, wire_json: str, source: str, annotations: bool) -> str:
        return call(load().expr_attach_remarks, wire_json, source, "1" if annotations else "0")

    def format(self, wire_json: str, no_remarks: bool) -> str:
        return call(load().expr_format, wire_json, "1" if no_remarks else "0")

    def check(self, wire_json: str, dialect: str | None) -> str:
        return call(load().expr_check, wire_json, dialect)

    def parse_population(self, source: str) -> str:
        return call(load().expr_parse_population, source)

    def validate_population(self, entities_json: str, source: str) -> str:
        return call(load().expr_validate_population, entities_json, source)

    def flatten_schema(self, wire_json: str, root_id: str, longform_name: str) -> str:
        return call(load().expr_flatten_schema, wire_json, root_id, longform_name)

    def xref(self, schema_source: str, population_source: str) -> str:
        return call(load().expr_xref, schema_source, population_source)

    def parse_population_recovering(self, source: str) -> str:
        return call(load().expr_parse_population_recovering, source)


engine: _NativeEngine | _CtypesEngine = _NativeEngine() if _pyo3 is not None else _CtypesEngine()

BACKEND: str = engine.backend


def engine_version() -> str:
    return engine.version()


def available() -> bool:
    """Whether an engine can run: the native module imported, or the
    cdylib loads (a source build, or EXPRESSIR_CDYLIB)."""
    if _pyo3 is not None:
        return True
    try:
        load()
        return True
    except ExpressirError:
        return False


__all__ = ["BACKEND", "engine", "engine_version", "available"]
