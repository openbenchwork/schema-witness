from schema_witness.models import CandidateResult, schema_sha256
from schema_witness.reproducer import build_reproducer


def test_reproducer_contains_replay_fields():
    schema = {"type": "object"}
    result = CandidateResult(
        schema_sha256=schema_sha256(schema),
        engine="xgrammar",
        engine_version="0.2.9",
        tokenizer="gpt2",
        candidate="{}",
        token_ids=(1, 2),
        json_valid=True,
        schema_valid=False,
        engine_accepts=True,
        completed=True,
        failure_token_index=None,
        failure_token_id=None,
        failure_reason=None,
        status="witness",
        witness=True,
        validation_error="schema error",
    )
    rep = build_reproducer(schema, result)
    assert rep["schema"] == schema
    assert rep["engine"] == "xgrammar"
    assert rep["token_ids"] == [1, 2]
    assert rep["decoded_text"] == "{}"
    assert rep["validation_error"] == "schema error"
    assert "replay" in rep["replay_command"]
