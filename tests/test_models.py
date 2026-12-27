from schema_witness.models import classify_status, schema_sha256


def test_classify_status():
    assert classify_status(engine_accepts=True, schema_valid=True) == "pass"
    assert classify_status(engine_accepts=True, schema_valid=False) == "witness"
    assert classify_status(engine_accepts=False, schema_valid=True) == "valid_rejected"
    assert classify_status(engine_accepts=False, schema_valid=False) == "invalid_rejected"
    assert (
        classify_status(
            engine_accepts=True,
            schema_valid=False,
            unsupported_reasons=("pattern+length ignored",),
        )
        == "unsupported"
    )


def test_schema_sha256_is_stable_and_order_independent():
    first = schema_sha256({"type": "object", "properties": {"a": {"type": "integer"}}})
    second = schema_sha256({"properties": {"a": {"type": "integer"}}, "type": "object"})
    assert first == second
    assert len(first) == 64
