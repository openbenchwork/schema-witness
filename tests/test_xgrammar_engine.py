import pytest

from schema_witness.engines.xgrammar import XGrammarEngine

pytestmark = pytest.mark.network

MIN_SCHEMA = {
    "type": "object",
    "properties": {"quantity": {"type": "integer", "minimum": 1}},
    "required": ["quantity"],
    "additionalProperties": False,
}

ONE_OF_SCHEMA = {
    "oneOf": [
        {
            "type": "object",
            "properties": {"kind": {"const": "a"}, "a": {"type": "integer"}},
            "required": ["kind", "a"],
            "additionalProperties": False,
        },
        {
            "type": "object",
            "properties": {"kind": {"const": "b"}, "b": {"type": "string"}},
            "required": ["kind", "b"],
            "additionalProperties": False,
        },
    ]
}


@pytest.fixture(scope="module")
def engine():
    pytest.importorskip("xgrammar")
    try:
        return XGrammarEngine(tokenizer_id="gpt2", max_threads=1)
    except Exception as exc:  # tokenizer download/network or xgrammar runtime issue
        pytest.skip(f"xgrammar engine unavailable: {exc}")


def test_valid_candidate_is_accepted_and_valid(engine):
    result = engine.check_text(MIN_SCHEMA, '{"quantity":1}')
    assert result.status == "pass"
    assert result.engine_accepts is True
    assert result.json_valid is True
    assert result.schema_valid is True
    assert result.failure_reason is None


def test_valid_candidate_with_whitespace_is_accepted(engine):
    result = engine.check_text(MIN_SCHEMA, '{"quantity": 1}')
    assert result.status == "pass"
    assert result.engine_accepts is True


def test_too_small_value_is_rejected_by_engine(engine):
    result = engine.check_text(MIN_SCHEMA, '{"quantity":0}')
    assert result.status == "invalid_rejected"
    assert result.engine_accepts is False
    assert result.schema_valid is False
    assert result.failure_token_index is not None
    assert result.failure_token_id is not None


def test_additional_property_is_rejected_by_engine(engine):
    result = engine.check_text(MIN_SCHEMA, '{"quantity":1,"x":2}')
    assert result.status == "invalid_rejected"
    assert result.engine_accepts is False
    assert result.schema_valid is False
    assert result.failure_token_index is not None


@pytest.mark.parametrize("candidate", ['{"kind":"a","a":1}', '{"kind":"b","b":"x"}'])
def test_oneof_valid_arm_is_accepted(engine, candidate):
    result = engine.check_text(ONE_OF_SCHEMA, candidate)
    assert result.status == "pass"
    assert result.engine_accepts is True
    assert result.schema_valid is True


def test_pattern_with_length_is_classified_unsupported(engine):
    schema = {"type": "string", "pattern": "^[a-z]+$", "minLength": 3}
    result = engine.check_text(schema, '"aa"')
    assert result.status == "unsupported"
    assert result.witness is False
    assert result.unsupported_reasons


def test_overlapping_oneof_is_classified_unsupported(engine):
    schema = {"oneOf": [{"type": "integer"}, {"type": "number"}]}
    result = engine.check_text(schema, "0")
    assert result.status == "unsupported"
    assert result.witness is False
    assert result.unsupported_reasons
