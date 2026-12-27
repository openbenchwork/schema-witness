from __future__ import annotations

from typing import Any

from .models import CandidateResult


def build_reproducer(schema: Any, result: CandidateResult) -> dict[str, Any]:
    """Build a self-contained replayable witness document."""
    return {
        "schema": schema,
        "engine": result.engine,
        "engine_version": result.engine_version,
        "tokenizer": result.tokenizer,
        "token_ids": list(result.token_ids),
        "decoded_text": result.candidate,
        "status": result.status,
        "validation_error": result.validation_error,
        "replay_command": "uv run schema-witness replay witness.json",
    }
