from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass
from typing import Any

from .engines.base import EngineCompileError
from .engines.xgrammar import XGrammarEngine
from .generator import generate_candidates
from .minimizer import minimize_witness


@dataclass(frozen=True)
class SeededDefect:
    id: str
    description: str
    schema: dict[str, Any]
    mutated_schema: dict[str, Any]


@dataclass(frozen=True)
class SeededResult:
    id: str
    description: str
    detected: bool
    candidate: str | None = None
    label: str | None = None
    token_count: int | None = None
    minimized_token_count: int | None = None
    minimized_candidate: str | None = None
    error: str | None = None


def _with_prop(prop_schema: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {"value": prop_schema},
        "required": ["value"],
        "additionalProperties": False,
    }


def _nested_prop(inner: dict[str, Any]) -> dict[str, Any]:
    return _with_prop({"type": "object", "properties": {"n": inner, "code": inner}, "required": ["n"], "additionalProperties": False})


def _mutate_prop(schema: dict[str, Any], mutator: Any) -> dict[str, Any]:
    mutated = copy.deepcopy(schema)
    mutator(mutated["properties"]["value"])
    return mutated


def _nested_mutator(inner_mutator: Any) -> Any:
    def mutate(prop: dict[str, Any]) -> None:
        inner_mutator(prop["properties"]["n"])

    return mutate


def build_seeded_defects() -> list[SeededDefect]:
    defects: list[SeededDefect] = []

    def add(defect_id: str, description: str, schema: dict[str, Any], mutated: dict[str, Any]) -> None:
        defects.append(SeededDefect(defect_id, description, schema, mutated))

    min_schema = _with_prop({"type": "integer", "minimum": 1})
    add("minimum", "minimum ignored", min_schema, _mutate_prop(min_schema, lambda p: p.pop("minimum", None)))

    max_schema = _with_prop({"type": "integer", "maximum": 10})
    add("maximum", "maximum ignored", max_schema, _mutate_prop(max_schema, lambda p: p.pop("maximum", None)))

    enum_schema = _with_prop({"type": "string", "enum": ["new", "done"]})
    add("enum", "enum ignored", enum_schema, _mutate_prop(enum_schema, lambda p: p.pop("enum", None)))

    const_schema = _with_prop({"type": "string", "const": "v1"})
    add("const", "const ignored", const_schema, _mutate_prop(const_schema, lambda p: p.pop("const", None)))

    required_schema = {
        "type": "object",
        "properties": {"a": {"type": "integer"}, "b": {"type": "string"}},
        "required": ["a", "b"],
        "additionalProperties": False,
    }
    required_mutated = copy.deepcopy(required_schema)
    required_mutated.pop("required", None)
    add("required", "required ignored", required_schema, required_mutated)

    additional_schema = {
        "type": "object",
        "properties": {"value": {"type": "integer"}},
        "required": ["value"],
        "additionalProperties": False,
    }
    additional_mutated = copy.deepcopy(additional_schema)
    additional_mutated["additionalProperties"] = True
    add("additional_properties", "additionalProperties:false ignored", additional_schema, additional_mutated)

    type_schema = _with_prop({"type": "integer"})
    add("type", "property type ignored", type_schema, _mutate_prop(type_schema, lambda p: p.pop("type", None)))

    nested_min_schema = _nested_prop({"type": "integer", "minimum": 1})
    nested_min_mutated = copy.deepcopy(nested_min_schema)
    nested_min_mutated["properties"]["value"]["properties"]["n"].pop("minimum", None)
    add("nested_minimum", "nested minimum ignored", nested_min_schema, nested_min_mutated)

    min_items_schema = _with_prop({"type": "array", "items": {"type": "string"}, "minItems": 2})
    add("min_items", "minItems ignored", min_items_schema, _mutate_prop(min_items_schema, lambda p: p.pop("minItems", None)))

    max_items_schema = _with_prop({"type": "array", "items": {"type": "string"}, "maxItems": 2})
    add("max_items", "maxItems ignored", max_items_schema, _mutate_prop(max_items_schema, lambda p: p.pop("maxItems", None)))

    min_length_schema = _with_prop({"type": "string", "minLength": 4})
    add("min_length", "minLength ignored", min_length_schema, _mutate_prop(min_length_schema, lambda p: p.pop("minLength", None)))

    max_length_schema = _with_prop({"type": "string", "maxLength": 3})
    add("max_length", "maxLength ignored", max_length_schema, _mutate_prop(max_length_schema, lambda p: p.pop("maxLength", None)))

    exclusive_min_schema = _with_prop({"type": "number", "exclusiveMinimum": 0})
    add(
        "exclusive_minimum",
        "exclusiveMinimum ignored",
        exclusive_min_schema,
        _mutate_prop(exclusive_min_schema, lambda p: p.pop("exclusiveMinimum", None)),
    )

    exclusive_max_schema = _with_prop({"type": "number", "exclusiveMaximum": 10})
    add(
        "exclusive_maximum",
        "exclusiveMaximum ignored",
        exclusive_max_schema,
        _mutate_prop(exclusive_max_schema, lambda p: p.pop("exclusiveMaximum", None)),
    )

    pattern_schema = _with_prop({"type": "string", "pattern": "^[a-z]+$"})
    add("pattern", "pattern ignored", pattern_schema, _mutate_prop(pattern_schema, lambda p: p.pop("pattern", None)))

    array_item_type_schema = _with_prop({"type": "array", "items": {"type": "integer"}})
    array_item_type_mutated = copy.deepcopy(array_item_type_schema)
    array_item_type_mutated["properties"]["value"]["items"].pop("type", None)
    add(
        "array_item_type",
        "array item type ignored",
        array_item_type_schema,
        array_item_type_mutated,
    )

    nested_required_schema = _nested_prop({"type": "integer"})
    nested_required_schema["properties"]["value"]["required"] = ["n"]
    nested_required_mutated = copy.deepcopy(nested_required_schema)
    nested_required_mutated["properties"]["value"].pop("required", None)
    add("nested_required", "nested required ignored", nested_required_schema, nested_required_mutated)

    nested_pattern_schema = _nested_prop({"type": "string", "pattern": "^[a-z]+$"})
    nested_pattern_mutated = copy.deepcopy(nested_pattern_schema)
    nested_pattern_mutated["properties"]["value"]["properties"]["n"].pop("pattern", None)
    add("nested_pattern", "nested pattern ignored", nested_pattern_schema, nested_pattern_mutated)

    array_item_min_schema = _with_prop({"type": "array", "items": {"type": "integer", "minimum": 1}})
    array_item_min_mutated = copy.deepcopy(array_item_min_schema)
    array_item_min_mutated["properties"]["value"]["items"].pop("minimum", None)
    add("array_item_minimum", "array item minimum ignored", array_item_min_schema, array_item_min_mutated)

    nested_type_schema = _nested_prop({"type": "integer"})
    nested_type_mutated = copy.deepcopy(nested_type_schema)
    nested_type_mutated["properties"]["value"]["properties"]["n"].pop("type", None)
    add("nested_type", "nested property type ignored", nested_type_schema, nested_type_mutated)

    return defects


def run_seeded_benchmark(
    engine: XGrammarEngine | None = None,
    *,
    tokenizer_id: str = "gpt2",
    max_candidates: int = 300,
) -> dict[str, Any]:
    engine = engine or XGrammarEngine(tokenizer_id=tokenizer_id, max_threads=1)
    results: list[SeededResult] = []

    for defect in build_seeded_defects():
        candidates = generate_candidates(defect.schema, max_candidates=max_candidates)
        found = False
        for candidate in candidates:
            try:
                check = engine.check_text(
                    defect.mutated_schema,
                    candidate.text,
                    validation_schema=defect.schema,
                )
            except EngineCompileError as exc:
                results.append(SeededResult(defect.id, defect.description, False, error=str(exc)))
                found = True
                break
            if not check.witness:
                continue

            def predicate(tokens: tuple[int, ...], *, mut: dict[str, Any] = defect.mutated_schema, original: dict[str, Any] = defect.schema):
                result = engine.check_tokens(mut, tokens, validation_schema=original)
                return result if result.witness else None

            minimized = minimize_witness(check.token_ids, predicate)
            results.append(
                SeededResult(
                    id=defect.id,
                    description=defect.description,
                    detected=True,
                    candidate=check.candidate,
                    label=candidate.label,
                    token_count=len(check.token_ids),
                    minimized_token_count=len(minimized.token_ids) if minimized else None,
                    minimized_candidate=minimized.candidate if minimized else None,
                )
            )
            found = True
            break
        if not found:
            results.append(SeededResult(defect.id, defect.description, False))

    detected = sum(1 for result in results if result.detected and result.error is None)
    return {
        "total": len(results),
        "detected": detected,
        "threshold": 19,
        "passed": detected >= 19,
        "results": [asdict(result) for result in results],
    }


def main() -> None:
    report = run_seeded_benchmark()
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
