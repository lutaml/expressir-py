"""The C ABI binding tests: load, version, and the six surfaces.

The cdylib is built by CI from the expressir-rs submodule; locally
point EXPRESSIR_CDYLIB at it. Tests skip with the load error message
when the engine is absent.
"""

import json
import pathlib

import pytest

import expressir
from expressir import BACKEND
from expressir._engine import available
from expressir._ffi import ExpressirError

SCHEMA = (
    "SCHEMA demo;\n"
    "ENTITY e;\n"
    "  a : STRING;\n"
    "  (*\"demo.e\" the note *)\n"
    "END_ENTITY;\n"
    "END_SCHEMA;\n"
)
POPULATION = (
    "ISO-10303-21;\nHEADER;\nFILE_NAME('x');\nENDSEC;\n"
    "DATA;\n#1=E('v');\nENDSEC;\nEND-ISO-10303-21;\n"
)


pytestmark = pytest.mark.skipif(
    not available(),
    reason="no engine: build the native module (cargo build --release "
    "--features pyo3 in expressir-rs) or the cdylib (EXPRESSIR_CDYLIB)",
)


def test_engine_version_is_reported():
    assert expressir.engine_version()


def test_engine_backend_is_one_of_the_two_paths():
    assert BACKEND in ("pyo3", "ctypes")


def test_parse_schema_returns_the_model_wire():
    wire = expressir.parse_schema(SCHEMA)
    schema = wire["schemas"][0]
    assert schema["id"] == "demo"
    assert schema["entities"][0]["id"] == "e"


def test_attach_format_round_trip():
    wire = expressir.parse_schema(SCHEMA)
    attached = expressir.attach_remarks(wire, SCHEMA)
    text = expressir.format(attached)
    assert "SCHEMA demo;" in text
    stripped = expressir.format(attached, no_remarks=True)
    assert "END_ENTITY;" in stripped


def test_check_returns_a_findings_array():
    wire = expressir.parse_schema(SCHEMA)
    findings = expressir.check(wire)
    assert isinstance(findings, list)


def test_parse_population_inventory():
    inventory = expressir.parse_population(POPULATION)
    keywords = {record["keyword"] for record in inventory["records"]}
    assert keywords == {"E"}


def test_validate_population_verdict():
    verdict = expressir.validate_population(["E"], POPULATION)
    assert verdict["valid"] is True
    bad = expressir.validate_population(["NotE"], POPULATION)
    assert bad["valid"] is False


def test_parse_failure_raises_with_the_last_error():
    with pytest.raises(ExpressirError):
        expressir.parse_schema("not express at all")


def test_flatten_schema_runs_the_longform():
    repo_wire = {
        "schemas": [
            {
                "id": "mim",
                "file": "/x/mim.exp",
                "interfaces": [
                    {
                        "_class": "Expressir::Model::Declarations::Interface",
                        "kind": "USE",
                        "schema": {
                            "_class": "Expressir::Model::References::SimpleReference",
                            "id": "arm",
                        },
                    }
                ],
            },
            {"id": "arm", "file": "/x/arm.exp", "interfaces": []},
        ]
    }
    longform = expressir.flatten_schema(repo_wire, "mim", "mim_long")
    parsed = json.loads(longform)
    assert parsed["id"] == "mim_long"


def test_parse_population_recovering_envelope():
    ok = expressir.parse_population_recovering(POPULATION)
    assert ok["ok"] is True
    assert ok["population"]["records"][0]["keyword"] == "E"

    junked = POPULATION.replace(
        "ENDSEC;\nEND-ISO-10303-21;",
        "\n#9999=JUNK(%%%);\nENDSEC;\nEND-ISO-10303-21;",
    )
    bad = expressir.parse_population_recovering(junked)
    assert bad["ok"] is False
    assert bad["error"]["offset"] >= 0
    assert bad["consumed_upto"] == bad["error"]["offset"]


def test_xref_renders_the_report():
    schema = (
        "SCHEMA xg;\n"
        "ENTITY base;\n  id : STRING;\nEND_ENTITY;\n"
        "ENTITY product\n  SUBTYPE OF (base);\n  note : STRING;\nEND_ENTITY;\n"
        "ENTITY holder;\n  part : product;\nEND_ENTITY;\n"
        "END_SCHEMA;\n"
    )
    population = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('XG'));\nENDSEC;\n"
        "DATA;\n#1=BASE('b1');\n#2=PRODUCT('p1','n');\n#3=HOLDER(#2);\n"
        "ENDSEC;\nEND-ISO-10303-21;\n"
    )
    report = expressir.xref(schema, population)
    assert report.startswith("/* Schemata: XG */")
    assert "BASE.id: 'b1'" in report
    assert "refs: #3<HOLDER>" in report
