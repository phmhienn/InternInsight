"""Check Phase 2 design artifacts without a running API. Run with Python 3.11+."""
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

DOCS = Path(__file__).resolve().parents[1] / "docs"
P2 = DOCS / "phase-2"


def read(path):
    return path.read_text(encoding="utf-8")


def check_fixtures():
    plan = read(DOCS / "09-TEST-PLAN.md")
    fixture = read(P2 / "sleep-4.csv").strip()
    assert fixture == plan.split("```csv\n", 1)[1].split("```", 1)[0].strip()
    rows = list(csv.DictReader(fixture.splitlines()))
    invalid = list(csv.DictReader(read(P2 / "sleep-missing-ch2.csv").splitlines()))
    assert len(rows) == 4
    assert invalid == [{k: v for k, v in row.items() if k != "ch2"} for row in rows]
    for column, expected in [("ch1", 3), ("ch2", math.sqrt(8))]:
        rms = math.sqrt(sum(float(row[column]) ** 2 for row in rows) / len(rows))
        assert math.isclose(rms, expected, abs_tol=1e-6)
    assert Counter(r["stage"] for r in rows) == {"-1": 1, "0": 1, "1": 2}
    print("Sleep: 4 rows, RMS 3 and sqrt(8), stage counts 1/1/2, missing ch2 fixture OK")


def check():
    check_fixtures()
    spec = yaml.safe_load(read(P2 / "openapi.yaml"))
    validate(spec)
    actual = {(verb.upper(), route) for route, path in spec["paths"].items()
              for verb in path if verb != "parameters"}
    expected = set()
    for methods, route in re.findall(r"^\| ([A-Z/]+) \| \x60([^\x60]+)\x60", read(DOCS / "05-REST-API.md"), re.M):
        for method in methods.split("/"):
            suffix = "/{id}" if (methods, method) == ("POST/PATCH", "PATCH") else ""
            expected.add((method, route + suffix))
    assert expected and expected == actual, expected ^ actual
    logical = set(re.findall(r"^\| ([a-z_]+) \|", read(DOCS / "03-DATABASE.md"), re.M))
    physical = set(re.findall(r"^CREATE TABLE (\w+)", read(P2 / "schema.sql"), re.M))
    assert logical and logical == physical, logical ^ physical
    for path in [DOCS.parent / "README.md", *DOCS.glob("*.md"), P2 / "verification.md"]:
        for link in re.findall(r"\]\(([^)]+)\)", read(path)):
            if ":" not in link and not link.startswith("#"):
                assert (path.parent / link.split("#")[0]).exists(), (path, link)
    print(f"{len(actual)} operations, {len(spec['paths'])} paths, {len(physical)} tables")

    def validator(schema):
        return Draft202012Validator({"components": spec["components"], **schema},
                                    format_checker=FormatChecker())

    examples = json.loads(read(P2 / "examples.json"))
    by_name = {ex["name"]: ex for ex in examples}
    for ex in examples:
        op = spec["paths"][ex["path"]][ex["method"].lower()]
        if "requestBody" in op:
            validator(op["requestBody"]["content"]["application/json"]["schema"]).validate(ex["body"])
        else:
            assert "body" not in ex
        response = op["responses"][str(ex["status"])]
        if "$ref" in response:
            response = spec["components"]["responses"][response["$ref"].split("/")[-1]]
        media = "application/problem+json" if ex["status"] >= 400 else "application/json"
        validator(response["content"][media]["schema"]).validate(ex["response"])
    for k in ("id", "key", "actor", "response"):
        assert by_name["complete"][k] == by_name["replay"][k]
    assert by_name["revoked"]["status"] == 404 and by_name["reviewForbidden"]["status"] == 403
    assert not any(by_name["qcBlocked"]["response"]["capabilities"].values())
    schemas = spec["components"]["schemas"]
    invalid = [
        ("SessionNew", {**by_name["create"]["body"], "uploadedBy": by_name["complete"]["id"]}),
        ("UploadNew", dict(purpose="RAW", filename="x.csv", schemaVersion="1",
                           byteSize=1073741825, mediaType="text/csv")),
        ("Metric", dict(code="sleep_score", value=0, unit=None,
                        status="NOT_COMPUTABLE", reasonCode="UNDEFINED")),
        ("ExportNew", {**by_name["preview"]["body"], "historical": True}),
    ]
    for key, body in invalid:
        assert not validator(schemas[key]).is_valid(body), key
    print(f"{len(examples)} examples valid, {len(invalid)} invalid inputs rejected")


if __name__ == "__main__":
    check()
