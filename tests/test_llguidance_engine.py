import pytest

from schema_witness.engines.llguidance import LLGuidanceEngine

pytestmark = pytest.mark.network

MIN_SCHEMA = {
    "type": "object",
    "properties": {"quantity": {"type": "integer", "minimum": 1}},
    "required": ["quantity"],
    "additionalProperties": False,
}


@pytest.fixture(scope="module")
def engine():
    pytest.importorskip("llguidance")
    try:
        return LLGuidanceEngine(tokenizer_id="gpt2")
    except Exception as exc:
        pytest.skip(f"llguidance engine unavailable: {exc}")


def test_valid_candidate_is_accepted_and_valid(engine):
    result = engine.check_text(MIN_SCHEMA, '{"quantity":1}')
    assert result.status == "pass"
    assert result.engine == "llguidance"
    assert result.engine_accepts is True
    assert result.schema_valid is True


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
    assert result.failure_token_index is not None
