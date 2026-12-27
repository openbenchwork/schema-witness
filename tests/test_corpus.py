import json
from pathlib import Path

from jsonschema import Draft202012Validator

from schema_witness.generator import generate_candidates

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus" / "schemas"


def test_corpus_has_100_valid_schemas_and_candidates():
    files = sorted(CORPUS.glob("*.json"))
    assert len(files) >= 100
    for path in files:
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        candidates = generate_candidates(schema, max_candidates=10)
        assert candidates, path.name
