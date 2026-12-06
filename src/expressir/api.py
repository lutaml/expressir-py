"""The expressir core surface, one function per engine entry point.

Every tier (rust, C, wasm, python) exposes the same operations over the
model-hash wire JSON; this module is the python projection. The engine
underneath is selected in ``_engine`` (the native PyO3 module when the
wheel ships it, the ctypes path otherwise) — the functions here only
turn wires into dicts and lists.
"""

from __future__ import annotations

import json

from ._engine import engine


def _wire(wire: dict | str) -> str:
    return wire if isinstance(wire, str) else json.dumps(wire)


def parse_schema(source: str) -> dict:
    """Parses an EXPRESS schema into the model-hash wire JSON."""
    return json.loads(engine.parse_schema(source))


def attach_remarks(wire: dict | str, source: str, annotations: bool = False) -> dict:
    """Attaches tagged + untagged remarks to a wire."""
    return json.loads(engine.attach_remarks(_wire(wire), source, annotations))


def format(wire: dict | str, no_remarks: bool = False) -> str:
    """Formats a wire to EXPRESS text."""
    return engine.format(_wire(wire), no_remarks)


def check(wire: dict | str, dialect: str | None = None) -> list:
    """Runs the checker over a wire; returns the findings array."""
    return json.loads(engine.check(_wire(wire), dialect))


def parse_population(source: str) -> dict:
    """Parses an ISO-10303-21 population into its structural inventory."""
    return json.loads(engine.parse_population(source))


def validate_population(entities: list[str], source: str) -> dict:
    """Validates a population's records against an entity inventory."""
    return json.loads(engine.validate_population(json.dumps(list(entities)), source))


def flatten_schema(repository_wire: dict | str, root_id: str, longform_name: str) -> str:
    """Runs the SHTOLO longform over a resolved repository wire (#636).

    The full stage order returns the longform schema wire JSON.
    """
    return engine.flatten_schema(_wire(repository_wire), root_id, longform_name)


def xref(schema_source: str, population_source: str) -> str:
    """Renders the eengine-style cross-reference report (--xref parity).

    The report text over an EXPRESS schema and a Part 21 population.
    """
    return engine.xref(schema_source, population_source)


def parse_population_recovering(source: str) -> dict:
    """Parses an ISO-10303-21 population through the recovery envelope (#627).

    The population inventory on well-formed input; the failure
    forensics on malformed input.
    """
    return json.loads(engine.parse_population_recovering(source))


__all__ = [
    "attach_remarks",
    "check",
    "flatten_schema",
    "format",
    "parse_population",
    "parse_population_recovering",
    "parse_schema",
    "validate_population",
    "xref",
]
