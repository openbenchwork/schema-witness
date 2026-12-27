from __future__ import annotations

from typing import Any, Protocol

from ..models import CandidateResult


class EngineUnavailableError(RuntimeError):
    """The optional engine dependency is not installed."""


class EngineCompileError(RuntimeError):
    """The engine could not compile the schema."""


class SchemaEngine(Protocol):
    name: str
    version: str
    tokenizer_id: str

    def check_text(self, schema: Any, text: str) -> CandidateResult:
        """Return the engine's acceptance and independent validation for one candidate."""
        ...
