from __future__ import annotations

import json
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Sequence

from ..models import CandidateResult, classify_status, schema_sha256
from ..validate import validate_json_text
from .base import EngineCompileError, EngineUnavailableError


class LLGuidanceEngine:
    """CPU-only adapter around llguidance's JSON Schema matcher."""

    name = "llguidance"

    def __init__(self, tokenizer_id: str = "gpt2") -> None:
        try:
            import llguidance as lg
            from llguidance.hf import from_tokenizer
            from transformers import AutoTokenizer
        except ImportError as exc:  # pragma: no cover - optional extra
            raise EngineUnavailableError(
                "llguidance engine requires the optional dependency: "
                "install with `uv sync --extra llguidance`"
            ) from exc

        self._lg = lg
        self.tokenizer_id = tokenizer_id
        try:
            self.version = version("llguidance")
        except PackageNotFoundError:  # pragma: no cover
            self.version = "unknown"

        hf_tokenizer = AutoTokenizer.from_pretrained(tokenizer_id, use_fast=True)
        self._tokenizer = from_tokenizer(hf_tokenizer)
        self._vocab_size = int(self._tokenizer.vocab_size)
        self._eos_token = int(self._tokenizer.eos_token)
        self._grammar_cache: dict[str, str] = {}

    def encode(self, text: str) -> tuple[int, ...]:
        try:
            return tuple(int(token) for token in self._tokenizer.tokenize_str(text))
        except Exception as exc:
            raise EngineCompileError(f"tokenizer failed on candidate: {exc}") from exc

    def decode(self, token_ids: Sequence[int]) -> str:
        try:
            return str(self._tokenizer.decode_str([int(token) for token in token_ids]))
        except Exception as exc:
            raise EngineCompileError(f"tokenizer failed to decode token ids: {exc}") from exc

    def check_text(
        self,
        schema: Any,
        text: str,
        *,
        validation_schema: Any | None = None,
    ) -> CandidateResult:
        tokens = self.encode(text)
        return self.check_tokens(
            schema,
            tokens,
            validation_schema=validation_schema,
            candidate_text=text,
        )

    def _grammar(self, schema: Any) -> str:
        key = schema_sha256(schema)
        grammar = self._grammar_cache.get(key)
        if grammar is None:
            try:
                grammar = self._lg.LLMatcher.grammar_from_json_schema(json.dumps(schema))
            except Exception as exc:
                raise EngineCompileError(f"llguidance could not compile schema: {exc}") from exc
            self._grammar_cache[key] = grammar
        return grammar

    def check_tokens(
        self,
        schema: Any,
        token_ids: Sequence[int],
        *,
        validation_schema: Any | None = None,
        candidate_text: str | None = None,
    ) -> CandidateResult:
        grammar = self._grammar(schema)
        try:
            matcher = self._lg.LLMatcher(self._tokenizer, grammar)
        except Exception as exc:
            raise EngineCompileError(f"llguidance could not create matcher: {exc}") from exc

        tokens = tuple(int(token) for token in token_ids)
        text = candidate_text if candidate_text is not None else self.decode(tokens)

        accepted_all = True
        completed = False
        failure_token_index: int | None = None
        failure_token_id: int | None = None
        failure_reason: str | None = None

        for index, token_id in enumerate(tokens):
            if token_id < 0 or token_id >= self._vocab_size:
                allowed = False
            else:
                try:
                    bitmask = matcher.compute_bitmask()
                    allowed = bool((bitmask[token_id // 8] >> (token_id % 8)) & 1)
                except Exception:
                    allowed = False

            if not allowed:
                accepted_all = False
                failure_token_index = index
                failure_token_id = token_id
                failure_reason = "token_not_allowed"
                break

            try:
                consumed = matcher.consume_token(token_id)
            except Exception:
                consumed = False
            if consumed is False:
                accepted_all = False
                failure_token_index = index
                failure_token_id = token_id
                failure_reason = "token_rejected"
                break

        if accepted_all:
            try:
                completed = bool(matcher.is_accepting())
            except Exception:
                completed = False
            if not completed:
                failure_reason = "incomplete"

        engine_accepts = accepted_all and completed
        checked_schema = validation_schema if validation_schema is not None else schema
        validation = validate_json_text(checked_schema, text)
        status = classify_status(engine_accepts=engine_accepts, schema_valid=validation.schema_valid)

        return CandidateResult(
            schema_sha256=schema_sha256(checked_schema),
            engine=self.name,
            engine_version=self.version,
            tokenizer=self.tokenizer_id,
            candidate=text,
            token_ids=tokens,
            json_valid=validation.json_valid,
            schema_valid=validation.schema_valid,
            engine_accepts=engine_accepts,
            completed=completed,
            failure_token_index=failure_token_index,
            failure_token_id=failure_token_id,
            failure_reason=failure_reason,
            status=status,
            witness=status == "witness",
            validation_error=validation.error,
        )
