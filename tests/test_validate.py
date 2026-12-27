from schema_witness.validate import validate_json_text

SCHEMA = {
    "type": "object",
    "properties": {"quantity": {"type": "integer", "minimum": 1}},
    "required": ["quantity"],
    "additionalProperties": False,
}


def test_valid_json_and_schema():
    result = validate_json_text(SCHEMA, '{"quantity": 1}')
    assert result.json_valid is True
    assert result.schema_valid is True
    assert result.error is None


def test_invalid_json():
    result = validate_json_text(SCHEMA, '{"quantity":')
    assert result.json_valid is False
    assert result.schema_valid is False
    assert result.error


def test_valid_json_but_schema_violation():
    result = validate_json_text(SCHEMA, '{"quantity": 0}')
    assert result.json_valid is True
    assert result.schema_valid is False
    assert result.error
