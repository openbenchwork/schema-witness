from schema_witness.minimizer import minimize_tokens


def test_minimize_tokens_reduces_to_required_subsequence():
    token_ids = (1, 2, 3, 4, 5)
    # Witness only when tokens 3 and 5 are present; ddmin can drop 1, 2 and 4.
    def predicate(tokens):
        if 3 in tokens and 5 in tokens:
            return object()
        return None

    minimized, result = minimize_tokens(token_ids, predicate)
    assert result is not None
    assert minimized == (3, 5)
