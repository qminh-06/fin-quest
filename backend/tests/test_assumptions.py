import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

PROJECT_ROOT = Path(__file__).parents[2]


def test_versioned_assumptions_match_schema() -> None:
    assumptions = json.loads(
        (PROJECT_ROOT / "assumptions.vn.json").read_text(encoding="utf-8")
    )
    schema = json.loads(
        (PROJECT_ROOT / "docs" / "assumptions.vn.schema.json").read_text(
            encoding="utf-8"
        )
    )

    Draft202012Validator(
        schema, format_checker=FormatChecker()
    ).validate(assumptions)
