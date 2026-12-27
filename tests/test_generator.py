from schema_witness.generator import generate_candidates

SCHEMA = {
    "type": "object",
    "properties": {"quantity": {"type": "integer", "minimum": 1}},
    "required": ["quantity"],
    "additionalProperties": False,
}


def test_generator_is_deterministic_and_covers_boundaries():
    first = generate_candidates(SCHEMA)
    second = generate_candidates(SCHEMA)
    assert first == second
    texts = {candidate.text for candidate in first}
    labels = {candidate.label for candidate in first}
    assert '{"quantity":1}' in texts
    assert '{"quantity": 1}' in texts
    assert '{"quantity":0}' in texts
    assert '{"quantity":0}\n' in texts
    assert "mutate:quantity:below_minimum" in labels
    assert "missing_required:quantity" in labels
    assert "extra_property" in labels


def test_generator_respects_max_candidates():
    candidates = generate_candidates(SCHEMA, max_candidates=2)
    assert len(candidates) == 2


def test_generator_handles_arrays_and_nested_objects():
    schema = {
        "type": "object",
        "properties": {
            "items": {"type": "array", "items": {"type": "integer", "minimum": 1}, "minItems": 2},
            "meta": {
                "type": "object",
                "properties": {"name": {"type": "string", "minLength": 3}},
                "required": ["name"],
                "additionalProperties": False,
            },
        },
        "required": ["items", "meta"],
        "additionalProperties": False,
    }
    labels = {candidate.label for candidate in generate_candidates(schema, max_candidates=200)}
    assert "mutate:items:below_min_items" in labels
    assert "mutate:meta:mutate:name:below_min_length" in labels
