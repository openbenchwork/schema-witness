from __future__ import annotations

import json
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Sequence

from ..models import CandidateResult, classify_status, schema_sha256
from ..validate import validate_json_text
from .base import EngineCompileError, EngineUnavailableError


def _resolve_schema(schema: Any, root: Any) -> Any:
    if not isinstance(schema, dict):
        return schema
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/"):
        node = root
        try:
            for part in ref[2:].split("/"):
                node = node[part.replace("~1", "/").replace("~0", "~")]
            return _resolve_schema(node, root)
        except (KeyError, TypeError):
            return schema
    return schema


def _value_set(schema: dict[str, Any]) -> set[str] | None:
    if "const" in schema:
        return {json.dumps(schema["const"], sort_keys=True)}
    if isinstance(schema.get("enum"), list):
        return {json.dumps(item, sort_keys=True) for item in schema["enum"]}
    return None


def _type_set(schema: dict[str, Any]) -> set[str] | None:
    value = schema.get("type")
    if isinstance(value, str):
        return {value}
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return set(value)
    return None


def _branches_disjoint(a: Any, b: Any, root: Any) -> bool:
    a = _resolve_schema(a, root)
    b = _resolve_schema(b, root)
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    a_values = _value_set(a)
    b_values = _value_set(b)
    if a_values is not None and b_values is not None and a_values.isdisjoint(b_values):
        return True
    a_types = _type_set(a)
    b_types = _type_set(b)
    if a_types is not None and b_types is not None and a_types.isdisjoint(b_types):
        if ("number" in a_types and "integer" in b_types) or (
            "integer" in a_types and "number" in b_types
        ):
            return False
        return True
    a_props = a.get("properties")
    b_props = b.get("properties")
    if isinstance(a_props, dict) and isinstance(b_props, dict):
        a_req = set(a.get("required", [])) if isinstance(a.get("required"), list) else set()
        b_req = set(b.get("required", [])) if isinstance(b.get("required"), list) else set()
        for name in set(a_props) & set(b_props):
            if name not in a_req or name not in b_req:
                continue
            av = _resolve_schema(a_props[name], root)
            bv = _resolve_schema(b_props[name], root)
            if not isinstance(av, dict) or not isinstance(bv, dict):
                continue
            a_values = _value_set(av)
            b_values = _value_set(bv)
            if a_values is not None and b_values is not None and a_values.isdisjoint(b_values):
                return True
    return False


def _oneof_provably_disjoint(branches: list[Any], root: Any) -> bool:
    for i, first in enumerate(branches):
        for second in branches[i + 1 :]:
            if not _branches_disjoint(first, second, root):
                return False
    return True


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
        self._compiled_cache: dict[str, Any] = {}

    def unsupported_reasons(self, schema: Any) -> tuple[str, ...]:
        """Known XGrammar approximations/ignored features, kept out of bug claims."""
        reasons: list[str] = []

        def walk(node: Any) -> None:
            if not isinstance(node, dict):
                return
            if "pattern" in node and ("minLength" in node or "maxLength" in node):
                reason = "pattern combined with minLength/maxLength is not supported by xgrammar (ignored)"
                if reason not in reasons:
                    reasons.append(reason)
            if "multipleOf" in node:
                reason = "multipleOf is not supported by xgrammar (ignored)"
                if reason not in reasons:
                    reasons.append(reason)
            one_of = node.get("oneOf")
            if isinstance(one_of, list) and len(one_of) > 1 and not _oneof_provably_disjoint(one_of, schema):
                reason = "oneOf branches are not provably disjoint; xgrammar may fall back to anyOf semantics"
                if reason not in reasons:
                    reasons.append(reason)
            for key in ("properties", "$defs", "definitions", "patternProperties"):
                value = node.get(key)
                if isinstance(value, dict):
                    for child in value.values():
                        walk(child)
            for key in ("items", "additionalProperties", "contains", "not"):
                value = node.get(key)
                if isinstance(value, dict):
                    walk(value)
            for key in ("prefixItems", "allOf", "anyOf", "oneOf"):
                value = node.get(key)
                if isinstance(value, list):
                    for child in value:
                        walk(child)

        walk(schema)
        return tuple(reasons)

    def encode(self, text: str) -> tuple[int, ...]:
        try:
            return tuple(int(token) for token in self._tokenizer.encode(text, add_special_tokens=False))
        except Exception as exc:
            raise EngineCompileError(f"tokenizer failed on candidate: {exc}") from exc

    def decode(self, token_ids: Sequence[int]) -> str:
        try:
            return str(self._tokenizer.decode(list(token_ids), skip_special_tokens=False))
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

    def check_tokens(
        self,
        schema: Any,
        token_ids: Sequence[int],
        *,
        validation_schema: Any | None = None,
        candidate_text: str | None = None,
    ) -> CandidateResult:
        schema_key = schema_sha256(schema)
        compiled = self._compiled_cache.get(schema_key)
        if compiled is None:
            try:
                compiled = self._compiler.compile_json_schema(
                    schema,
                    any_whitespace=True,
                    strict_mode=True,
                )
            except Exception as exc:
                raise EngineCompileError(f"xgrammar could not compile schema: {exc}") from exc
            self._compiled_cache[schema_key] = compiled

        tokens = tuple(int(token) for token in token_ids)
        text = candidate_text if candidate_text is not None else self.decode(tokens)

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
        unsupported_reasons = self.unsupported_reasons(schema)
        checked_schema = validation_schema if validation_schema is not None else schema
        validation = validate_json_text(checked_schema, text)
        status = classify_status(
            engine_accepts=engine_accepts,
            schema_valid=validation.schema_valid,
            unsupported_reasons=unsupported_reasons,
        )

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
            unsupported_reasons=unsupported_reasons,
            validation_error=validation.error,
        )
