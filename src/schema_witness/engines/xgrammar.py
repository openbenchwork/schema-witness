from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from typing import Any

from ..models import CandidateResult, classify_status, schema_sha256
from ..validate import validate_json_text
from .base import EngineCompileError, EngineUnavailableError


class XGrammarEngine:
    """CPU-only adapter around XGrammar's JSON Schema grammar matcher."""

    name = "xgrammar"

    def __init__(self, tokenizer_id: str = "gpt2", max_threads: int = 1) -> None:
        try:
            import xgrammar as xg
            from transformers import AutoTokenizer
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise EngineUnavailableError(
                "xgrammar engine requires the optional dependency: "
                "install with `uv sync --extra xgrammar`"
            ) from exc

        self._xg = xg
        self.tokenizer_id = tokenizer_id
        try:
            self.version = version("xgrammar")
        except PackageNotFoundError:  # pragma: no cover
            self.version = "unknown"

        self._tokenizer = AutoTokenizer.from_pretrained(tokenizer_id)
        self._tokenizer_info = xg.TokenizerInfo.from_huggingface(self._tokenizer)
        self._compiler = xg.GrammarCompiler(self._tokenizer_info, max_threads=max_threads)
        self._vocab_size = int(self._tokenizer_info.vocab_size)

    def check_text(self, schema: Any, text: str) -> CandidateResult:
        try:
            compiled = self._compiler.compile_json_schema(
                schema,
                any_whitespace=True,
                strict_mode=True,
            )
        except Exception as exc:
            raise EngineCompileError(f"xgrammar could not compile schema: {exc}") from exc

        try:
            tokens = tuple(int(token) for token in self._tokenizer.encode(text, add_special_tokens=False))
        except Exception as exc:
            raise EngineCompileError(f"tokenizer failed on candidate: {exc}") from exc

        matcher = self._xg.GrammarMatcher(compiled)
        mask = self._xg.allocate_token_bitmask(1, self._vocab_size)

        accepted_all = True
        completed = False
        failure_token_index: int | None = None
        failure_token_id: int | None = None
        failure_reason: str | None = None

        for index, token_id in enumerate(tokens):
            matcher.fill_next_token_bitmask(mask)
            row = mask[0]
            if token_id < 0 or token_id >= self._vocab_size:
                allowed = False
            else:
                word = int(row[token_id // 32].item())
                allowed = bool((word >> (token_id % 32)) & 1)

            if not allowed:
                accepted_all = False
                failure_token_index = index
                failure_token_id = token_id
                failure_reason = "token_not_allowed"
                break

            if not matcher.accept_token(token_id):
                accepted_all = False
                failure_token_index = index
                failure_token_id = token_id
                failure_reason = "token_rejected"
                break

        if accepted_all:
            completed = bool(matcher.is_completed())
            if not completed:
                failure_reason = "incomplete"

        engine_accepts = accepted_all and completed
        validation = validate_json_text(schema, text)
        status = classify_status(engine_accepts=engine_accepts, schema_valid=validation.schema_valid)

        return CandidateResult(
            schema_sha256=schema_sha256(schema),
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
        )
