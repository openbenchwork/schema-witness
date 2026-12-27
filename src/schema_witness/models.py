from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

STATUSES = ("pass", "witness", "valid_rejected", "invalid_rejected", "unsupported")


def schema_sha256(schema: Any) -> str:
    payload = json.dumps(schema, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def classify_status(
    *,
    engine_accepts: bool,
    schema_valid: bool,
    unsupported_reasons: tuple[str, ...] = (),
) -> str:
    """Classify one engine/schema/candidate result.

    A witness is an output accepted by the engine that violates the schema.
    Unsupported schema features are kept separate so they are never reported as
    engine bugs.
    """
    if unsupported_reasons:
        return "unsupported"
    if engine_accepts:
        return "pass" if schema_valid else "witness"
    return "valid_rejected" if schema_valid else "invalid_rejected"


@dataclass(frozen=True)
class CandidateResult:
    """Result of one engine check against one schema and candidate text."""

    schema_sha256: str
    engine: str
    engine_version: str
    tokenizer: str
    candidate: str
    token_ids: tuple[int, ...]
    json_valid: bool
    schema_valid: bool
    engine_accepts: bool
    completed: bool
    failure_token_index: int | None
    failure_token_id: int | None
    failure_reason: str | None
    status: str
    witness: bool
    unsupported_reasons: tuple[str, ...] = ()
    validation_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
