# Prior art — working notes

**Status:** initial notes, not a completed search. Re-verify before making novelty claims.

## Known adjacent tools

- **JSONSchemaBench** — structured-generation benchmark and schema coverage. Measures
  schema/model behavior; not a per-token counterexample generator.
- **Hypothesis-jsonschema** — generates JSON instances from schemas. Useful for candidate
  generation, but does not exercise an inference engine's token masks.
- **Engine test suites** (XGrammar, llguidance, outlines, llama.cpp, vLLM, SGLang) — unit and
  integration tests for one implementation. They are not an independent cross-engine witness
  suite.
- **Pydantic / jsonschema validators** — validate completed outputs; they do not know whether
  the decoder should have permitted the output.
- **BFCL / tool-call benchmarks** — measure model/tool-use quality; model-dependent.
- **Structured-output libraries** (Instructor, Guidance, BAML, etc.) — wrap backends; they need
  compatibility evidence rather than just completed-output validation.

## Open questions for the search

1. Does any tool expose independent token-mask replay plus JSON Schema validation?
2. Do existing projects already minimize and publish token-level counterexamples?
3. Which engine APIs expose grammar states/masks without loading weights?
4. What license/patent/trademark constraints exist for a public corpus?

## Intended search

- GitHub code/search for token-mask + JSON Schema + counterexample/reproducer.
- PyPI packages for structured-output verification.
- XGrammar/llguidance/outlines/llama.cpp issue trackers and tests.
- Papers/benchmarks on constrained decoding correctness and JSON schema coverage.

Record queries, dates, and findings in this file before claiming novelty.
