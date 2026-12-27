from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GeneratedCandidate:
    text: str
    label: str


def _resolve(schema: Any, root: Any) -> Any:
    if not isinstance(schema, dict):
        return schema
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/"):
        node = root
        try:
            for part in ref[2:].split("/"):
                key = part.replace("~1", "/").replace("~0", "~")
                node = node[key]
            return _resolve(node, root)
        except (KeyError, TypeError):
            return schema
    return schema


def _types(schema: dict[str, Any]) -> list[str]:
    type_value = schema.get("type")
    if isinstance(type_value, str):
        return [type_value]
    if isinstance(type_value, list):
        return [item for item in type_value if isinstance(item, str)]
    if "properties" in schema or "required" in schema or "additionalProperties" in schema:
        return ["object"]
    if "items" in schema or "prefixItems" in schema or "minItems" in schema or "maxItems" in schema:
        return ["array"]
    if "enum" in schema or "const" in schema:
        return ["string"]
    if "minimum" in schema or "maximum" in schema or "exclusiveMinimum" in schema or "exclusiveMaximum" in schema:
        return ["integer"]
    return ["string"]


def _merged_object_parts(schema: Any, root: Any) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return {}, [], {}
    props: dict[str, Any] = {}
    required: list[str] = []
    extra = dict(schema)
    if isinstance(schema.get("properties"), dict):
        props.update(schema["properties"])
    if isinstance(schema.get("required"), list):
        required.extend(str(item) for item in schema["required"])
    for sub in schema.get("allOf", []):
        sub = _resolve(sub, root)
        if isinstance(sub, dict):
            if isinstance(sub.get("properties"), dict):
                props.update(sub["properties"])
            if isinstance(sub.get("required"), list):
                required.extend(str(item) for item in sub["required"])
    return props, list(dict.fromkeys(required)), extra


def _sample_pattern(pattern: str) -> str:
    candidates = {
        "^[A-Z]+$": "ABC",
        "^[a-z]+$": "abc",
        "^[0-9]+$": "123",
        r"^\d+$": "123",
        r"^\w+$": "abc_123",
        "^[A-Za-z0-9_]+$": "abc_123",
        "^[A-Z]{2}[0-9]{2}$": "AB12",
    }
    if pattern in candidates:
        return candidates[pattern]
    for sample in ("abc", "123", "ABC", "a1", "x"):
        if re.search(pattern, sample):
            return sample
    return "abc"


def _pattern_pad_char(pattern: str) -> str:
    if "A-Z" in pattern:
        return "A"
    if "a-z" in pattern:
        return "a"
    if "0-9" in pattern or "\\d" in pattern:
        return "0"
    return "a"


def _valid_string(schema: dict[str, Any]) -> str:
    min_len = int(schema.get("minLength", 0) or 0)
    max_len = schema.get("maxLength")
    max_len = int(max_len) if max_len is not None else None
    pattern = schema.get("pattern")
    if isinstance(pattern, str):
        value = _sample_pattern(pattern)
        if len(value) < min_len:
            value += _pattern_pad_char(pattern) * (min_len - len(value))
        if max_len is not None and len(value) > max_len:
            value = value[:max_len]
        return value
    length = max(min_len, 1)
    if max_len is not None:
        length = min(length, max_len)
    return "a" * max(0, length)


def _valid_number(schema: dict[str, Any], integer: bool) -> int | float:
    low: float | None = None
    high: float | None = None
    if isinstance(schema.get("minimum"), (int, float)):
        low = float(schema["minimum"])
    if isinstance(schema.get("exclusiveMinimum"), (int, float)):
        candidate = float(schema["exclusiveMinimum"]) + (1 if integer else 0.5)
        low = candidate if low is None else max(low, candidate)
    if isinstance(schema.get("maximum"), (int, float)):
        high = float(schema["maximum"])
    if isinstance(schema.get("exclusiveMaximum"), (int, float)):
        candidate = float(schema["exclusiveMaximum"]) - (1 if integer else 0.5)
        high = candidate if high is None else min(high, candidate)

    if low is not None:
        value = low
    elif high is not None:
        value = high
    else:
        value = 0.0

    multiple = schema.get("multipleOf")
    if isinstance(multiple, (int, float)) and multiple > 0:
        value = math.ceil(value / multiple) * multiple

    if integer:
        value = int(math.ceil(value)) if value < 0 else int(math.floor(value))
        if high is not None and value > high:
            value = int(math.floor(high))
    return int(value) if integer else value


def _valid_value(schema: Any, root: Any, depth: int = 0) -> Any:
    if depth > 8:
        return None
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return None
    if "const" in schema:
        return copy.deepcopy(schema["const"])
    if isinstance(schema.get("enum"), list) and schema["enum"]:
        return copy.deepcopy(schema["enum"][0])
    for key in ("oneOf", "anyOf"):
        branches = schema.get(key)
        if isinstance(branches, list) and branches:
            return _valid_value(branches[0], root, depth + 1)

    types = _types(schema)
    type_name = types[0] if types else "string"

    if type_name == "object":
        props, required, _ = _merged_object_parts(schema, root)
        result: dict[str, Any] = {}
        for name, prop_schema in props.items():
            result[name] = _valid_value(prop_schema, root, depth + 1)
        for name in required:
            if name not in result:
                result[name] = _valid_value(props.get(name, {}), root, depth + 1)
        return result

    if type_name == "array":
        items = schema.get("items")
        if isinstance(items, list):
            items = items[0] if items else {}
        if items is None and isinstance(schema.get("prefixItems"), list):
            prefix = schema["prefixItems"]
            return [_valid_value(item, root, depth + 1) for item in prefix]
        min_items = int(schema.get("minItems", 0) or 0)
        max_items = schema.get("maxItems")
        max_items = int(max_items) if max_items is not None else None
        if min_items:
            length = min_items
        elif max_items is not None:
            length = max_items
        else:
            length = 1 if items is not None else 0
        if max_items is not None:
            length = min(length, max_items)
        return [_valid_value(items if isinstance(items, dict) else {}, root, depth + 1) for _ in range(max(0, length))]

    if type_name == "string":
        return _valid_string(schema)

    if type_name == "integer":
        return int(_valid_number(schema, integer=True))

    if type_name == "number":
        return _valid_number(schema, integer=False)

    if type_name == "boolean":
        return True

    if type_name == "null":
        return None

    return "abc"


def _not_in_enum(value: Any) -> Any:
    if isinstance(value, str):
        return "__not_in_enum__"
    if isinstance(value, bool):
        return "not-a-boolean"
    if isinstance(value, (int, float)):
        return "__not_a_number__"
    return "__not_in_enum__"


def _wrong_type_for(type_name: str) -> Any:
    return {
        "object": "not-an-object",
        "array": "not-an-array",
        "string": 12345,
        "integer": "not-a-number",
        "number": "not-a-number",
        "boolean": "not-a-boolean",
        "null": 0,
    }.get(type_name, "not-valid")


def _mutation_values(schema: Any, value: Any, root: Any, depth: int = 0) -> list[tuple[Any, str]]:
    if depth > 8:
        return []
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return []
    out: list[tuple[Any, str]] = []

    if "const" in schema:
        out.append(("__different_const__" if not isinstance(schema["const"], str) else schema["const"] + "_changed", "const"))
    if isinstance(schema.get("enum"), list) and schema["enum"]:
        out.append((_not_in_enum(schema["enum"][0]), "enum"))

    for key in ("oneOf", "anyOf"):
        branches = schema.get(key)
        if isinstance(branches, list) and branches:
            out.append((_wrong_type_for(_types(_resolve(branches[0], root))[0]), f"{key}_wrong_type"))

    types = _types(schema)
    type_name = types[0] if types else "string"

    if type_name in ("integer", "number"):
        integer = type_name == "integer"
        if isinstance(schema.get("minimum"), (int, float)):
            out.append((schema["minimum"] - (1 if integer else 0.5), "below_minimum"))
        if isinstance(schema.get("exclusiveMinimum"), (int, float)):
            out.append((schema["exclusiveMinimum"], "exclusive_minimum"))
        if isinstance(schema.get("maximum"), (int, float)):
            out.append((schema["maximum"] + (1 if integer else 0.5), "above_maximum"))
        if isinstance(schema.get("exclusiveMaximum"), (int, float)):
            out.append((schema["exclusiveMaximum"], "exclusive_maximum"))
        if isinstance(schema.get("multipleOf"), (int, float)) and schema["multipleOf"] > 0:
            out.append((value + schema["multipleOf"] / 2, "not_multiple_of"))
        out.append((_wrong_type_for(type_name), "wrong_type"))
        return out

    if type_name == "string":
        if isinstance(schema.get("minLength"), int) and schema["minLength"] > 0:
            out.append(("a" * (schema["minLength"] - 1), "below_min_length"))
        if isinstance(schema.get("maxLength"), int):
            out.append(("a" * (schema["maxLength"] + 1), "above_max_length"))
        if isinstance(schema.get("pattern"), str):
            pattern = schema["pattern"]
            for sample in ("!!!", "abc", "123", "not-a-match"):
                if re.search(pattern, sample) is None:
                    out.append((sample, "pattern_mismatch"))
                    break
        out.append((_wrong_type_for(type_name), "wrong_type"))
        return out

    if type_name == "boolean":
        out.append(("not-a-boolean", "wrong_type"))
        return out
    if type_name == "null":
        out.append((0, "wrong_type"))
        return out

    if type_name == "object":
        props, required, _ = _merged_object_parts(schema, root)
        if isinstance(value, dict):
            for name in required:
                if name in value:
                    mutated = copy.deepcopy(value)
                    mutated.pop(name, None)
                    out.append((mutated, f"missing_required:{name}"))
            for name, prop_schema in props.items():
                if name not in value:
                    continue
                for new_value, label in _mutation_values(prop_schema, value[name], root, depth + 1):
                    mutated = copy.deepcopy(value)
                    mutated[name] = new_value
                    out.append((mutated, f"mutate:{name}:{label}"))
            if schema.get("additionalProperties") is False:
                mutated = copy.deepcopy(value)
                mutated["__extra__"] = 0
                out.append((mutated, "extra_property"))
        out.append((_wrong_type_for(type_name), "wrong_type"))
        return out

    if type_name == "array":
        items = schema.get("items")
        if isinstance(items, list):
            items = items[0] if items else {}
        if not isinstance(items, dict):
            items = {}
        if isinstance(value, list):
            min_items = int(schema.get("minItems", 0) or 0)
            max_items = schema.get("maxItems")
            if min_items > 0 and value:
                target = max(0, min_items - 1)
                out.append((value[:target], "below_min_items"))
            if max_items is not None:
                target = int(max_items) + 1
                mutated = list(value)
                while len(mutated) < target:
                    mutated.append(_valid_value(items, root, depth + 1))
                out.append((mutated, "above_max_items"))
            if schema.get("uniqueItems") is True and value:
                mutated = list(value)
                mutated.append(copy.deepcopy(value[0]))
                out.append((mutated, "duplicate_item"))
            for index, item_value in enumerate(value):
                for new_value, label in _mutation_values(items, item_value, root, depth + 1):
                    mutated = list(value)
                    mutated[index] = new_value
                    out.append((mutated, f"mutate_item:{index}:{label}"))
        out.append((_wrong_type_for(type_name), "wrong_type"))
        return out

    return out


def _text_variants(value: Any) -> list[str]:
    variants = [
        json.dumps(value, separators=(",", ":"), ensure_ascii=True),
        json.dumps(value, separators=(", ", ": "), ensure_ascii=True),
        json.dumps(value, indent=2, ensure_ascii=True),
        json.dumps(value, separators=(",", ":"), ensure_ascii=False),
        json.dumps(value, separators=(",", ":"), ensure_ascii=True) + "\n",
    ]
    return list(dict.fromkeys(variants))


def generate_candidates(schema: Any, max_candidates: int = 300) -> list[GeneratedCandidate]:
    """Generate deterministic valid and near-miss JSON candidates from a schema."""
    root = schema
    base = _valid_value(schema, root)
    candidates: list[GeneratedCandidate] = []

    def add(value: Any, label: str) -> None:
        for text in _text_variants(value):
            candidates.append(GeneratedCandidate(text=text, label=label))

    add(base, "valid")
    for value, label in _mutation_values(schema, base, root):
        add(value, label)

    for key in ("oneOf", "anyOf"):
        branches = _resolve(schema, root).get(key) if isinstance(_resolve(schema, root), dict) else None
        if isinstance(branches, list):
            for index, branch in enumerate(branches):
                add(_valid_value(branch, root), f"{key}_branch:{index}")

    deduped: list[GeneratedCandidate] = []
    seen: set[str] = set()
    for candidate in candidates:
        if candidate.text in seen:
            continue
        seen.add(candidate.text)
        deduped.append(candidate)
        if len(deduped) >= max_candidates:
            break
    return deduped
