import json

import pytest

from schema_witness import __version__, cli
from schema_witness.models import CandidateResult, schema_sha256


def test_version(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert __version__ in capsys.readouterr().out


class _WitnessEngine:
    name = "fake"
    version = "0.0"
    tokenizer_id = "fake"

    def _result(self, schema, text, tokens):
        return CandidateResult(
            schema_sha256=schema_sha256(schema),
            engine=self.name,
            engine_version=self.version,
            tokenizer=self.tokenizer_id,
            candidate=text,
            token_ids=tuple(tokens),
            json_valid=True,
            schema_valid=False,
            engine_accepts=True,
            completed=True,
            failure_token_index=None,
            failure_token_id=None,
            failure_reason=None,
            status="witness",
            witness=True,
        )

    def check_text(self, schema, text, *, validation_schema=None):
        return self._result(schema, text, (1, 2))

    def check_tokens(self, schema, tokens, *, validation_schema=None, candidate_text=None):
        return self._result(schema, candidate_text or "witness", tokens)

    def unsupported_reasons(self, schema):
        return ()


def test_find_reports_minimized_witness(monkeypatch, tmp_path, capsys):
    schema = {"type": "object", "properties": {"value": {"type": "integer"}}, "required": ["value"]}
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(schema), encoding="utf-8")
    monkeypatch.setattr(cli, "_make_engine", lambda args: _WitnessEngine())

    rc = cli.main(["find", str(schema_path), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["found"] is True
    assert payload["minimized"]["token_ids"]
    assert payload["original"]["status"] == "witness"
