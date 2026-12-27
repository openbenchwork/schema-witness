from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator


@dataclass(frozen=True)
class ValidationResult:
    json_valid: bool
    schema_valid: bool
    error: str | None = None


def validate_json_text(schema: Any, text: str) -> ValidationResult:
    """Independently parse and validate a candidate string against JSON Schema."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        return ValidationResult(json_valid=False, schema_valid=False, error=f"invalid JSON: {exc}")

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(parsed), key=lambda error: list(error.path))
    if errors:
        return ValidationResult(
            json_valid=True,
            schema_valid=False,
            error=errors[0].message,
        )
    return ValidationResult(json_valid=True, schema_valid=True)
