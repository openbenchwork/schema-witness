# schema-witness corpus

100 deterministic, API-shaped JSON Schemas for structured-output engine testing.

- `schemas/NNN_<category>_<variant>.json` — one schema per file.
- `manifest.json` — count, file names, categories, titles.
- `scripts/build_corpus.py` — deterministic generator (`uv run python scripts/build_corpus.py`).
- No `$ref`, remote schemas, or known-unsupported features are intentionally required;
  schemas use common object/array/string/number/enum/bound/pattern keywords.
- Some schemas combine `pattern` with `minLength`/`maxLength`; XGrammar currently warns
  and ignores length there. `schema-witness` classifies those results as `unsupported`
  rather than witnesses.

The corpus is for regression testing and reproducible witness searches. It is not a
claim that these schemas cover the full JSON Schema specification; JSONSchemaBench is
the larger community benchmark for that.
