# Findings — v0.1.0 (evidence 2026-12-27; released 2026-12-28)

This is the evidence report for goal `2026-12-27-v0.1.0`. The automated release gate
([`../GATE.md`](../GATE.md), [`../reports/gate.json`](gate.json)) recomputes these rows and
passes (`gate_passed: true`).

**Bottom line:** the seeded harness passes 20/20 on both engines; the public-corpus
witness search found **0 accepted-invalid witnesses** on XGrammar 0.2.9 and
llguidance 1.11.0. The prior-art search found closely overlapping projects, so this is
an independent implementation and negative result, **not a novel discovery claim**.

## Environment

- Python 3.12.13 (uv)
- XGrammar **0.2.9** (CPU; `torch 2.16.0+cpu`; `transformers 5.27.1`)
- llguidance **1.11.0** (CPU)
- Tokenizer: `gpt2` tokenizer only; no model weights, no GPU, no paid APIs
- Corpus: 100 schemas (`corpus/schemas/`)

## Seeded-defect benchmark

Synthetic defects deliberately weaken one schema constraint seen by the engine while the
original schema validates the output. These are **not** claims of real engine bugs; they
test the generator/minimizer/classification pipeline.

| Engine | Detected | Total | Min report |
|---|---:|---:|---|
| XGrammar 0.2.9 | **20** | 20 | [`reports/seeded_xgrammar.json`](seeded_xgrammar.json) |
| llguidance 1.11.0 | **20** | 20 | [`reports/seeded_llguidance.json`](seeded_llguidance.json) |

Every detected case was minimized to a token sequence and replayed by the engine.

## Real witness search — 100-schema corpus

Script: `scripts/run_witness_search.py`; raw results:
[`reports/witness_search.json`](witness_search.json).

| Engine | Schemas | Candidates tested | pass | valid_rejected | invalid_rejected | unsupported | witnesses |
|---|---:|---:|---:|---:|---:|---:|---:|
| XGrammar 0.2.9 | 100 | 14,520 | 180 | 60 | 8,216 | 6,064 | **0** |
| llguidance 1.11.0 | 100 | 14,520 | 300 | 100 | 14,120 | 0 | **0** |

### Observations, not bug claims

1. **No accepted-invalid witness was found.** No real bug or novelty is claimed.
2. **Trailing whitespace is rejected by both engines.** All recorded `valid_rejected`
   examples are valid JSON with a trailing newline; the engines reject token `198`
   (`"\n"`) after a complete document. This is a shared strictness behavior, not a
   witness, and is recorded in `valid_rejected_examples`.
3. **XGrammar ignores string length when `pattern` is present.** XGrammar emits:
   `Warning: pattern combined with minLength/maxLength is not supported; ignoring
   minLength/maxLength`. It also warns that `multipleOf` is unsupported for numbers and
   falls back to `anyOf` semantics for non-provably-disjoint `oneOf`. `schema-witness`
   classifies these as `unsupported`, not `witness`/bugs.
4. **Coverage is generator-limited.** The generator produces deterministic valid and
   one-constraint near-miss candidates; a clean run means "not found by this generator on
   this corpus", not "the engine is correct." Prior projects use larger/fuzzed searches
   and have found real bugs.

## Prior art — critical

A search on 2026-12-27 found direct, significant overlap (details and links in
[`docs/prior-art.md`](../docs/prior-art.md)):

- `alk0x1/maskcheck` — Python, Apache-2.0; soundness/completeness/viability; reference
  oracle; witness shrinkage; 8 findings across XGrammar/llguidance/Outlines.
- `Flotrpy/sieve-df` — Rust, MIT; coverage-guided differential fuzzer; 4 engines
  including llama.cpp; shrinking, replay, fuzz targets, findings.
- `Dera219/grammar-conformance` — differential conformance testing across XGrammar,
  llguidance, and outlines-core.
- `JSONSchemaBench` (arXiv:2501.10868) — 10K-schema structured-output benchmark.

Therefore:

- **Do not claim novelty** for the idea, method, or tool category.
- This v0.1.0 release is useful as an independent Python reference/corpus and seeded
  test harness only.
- Before any public announcement, a human should decide whether to contribute the seeded
  harness/corpus to `maskcheck` or `sieve-df` instead of presenting a competing tool.

## Reproduce

```bash
uv sync --extra dev --extra xgrammar --extra llguidance
uv run ruff check .
uv run pytest -q
uv run schema-witness seeded --engine xgrammar --json
uv run schema-witness seeded --engine llguidance --json
uv run python scripts/run_witness_search.py --engine xgrammar
uv run python scripts/run_witness_search.py --engine llguidance
```

The first tokenizer run downloads the `gpt2` tokenizer (not weights). CI uses the same
CPU-only dependencies.
