# schema-witness

**Model-free, CPU-only structured-output verification and fuzzing for LLM inference engines.**

`schema-witness` compiles a JSON Schema with the real grammar engine, checks token-level
acceptance and independent JSON Schema validation, generates deterministic valid/near-miss
candidates, and minimizes failures into replayable token witnesses.

> **Status: v0.1.0 (released 2026-12-28, GitHub tag/release only; not on PyPI).**
> Automated gate passed — see [`GATE.md`](GATE.md) and [`reports/gate.json`](reports/gate.json).
> See [`RELEASE_NOTES.md`](RELEASE_NOTES.md), [`STATUS.md`](STATUS.md), and
> [`GOAL.md`](GOAL.md). Apache-2.0.
>
> **Prior art:** this category is not novel. [`alk0x1/maskcheck`](https://github.com/alk0x1/maskcheck)
> and [`Flotrpy/sieve-df`](https://github.com/Flotrpy/sieve-df) cover much of the same
> soundness/completeness/differential-fuzzing space (plus `Dera219/grammar-conformance`).
> See [`docs/prior-art.md`](docs/prior-art.md); do not claim novelty.

## What works

- **Engines:** XGrammar and llguidance, both CPU-only, no model weights.
- **Checks:** `pass`, `witness` (engine accepts invalid output), `valid_rejected`,
  `invalid_rejected`, and `unsupported` (known engine approximation/limitation).
- **Generator:** deterministic valid values and near-misses for type, required,
  additionalProperties, enum, const, numeric bounds, array bounds/items, string
  length/pattern, nested objects, and whitespace/token-boundary variants.
- **Minimizer:** delta-debugging over token IDs to a smaller replayable witness.
- **Seeded benchmark:** 20 deliberately weakened-schema defects; 20/20 detected on both
  XGrammar and llguidance in the current pinned release.
- **Public corpus:** 100 deterministic API-shaped schemas in [`corpus/`](corpus/).
- **Witness search:** [`scripts/run_witness_search.py`](scripts/run_witness_search.py)
  runs the corpus through real engines and records findings.
- **Reports:** [`reports/findings.md`](reports/findings.md),
  [`reports/witness_search.json`](reports/witness_search.json), and
  [`reports/gate.json`](reports/gate.json).
- **Local release gate:** [`GATE.md`](GATE.md) and `experiments/check_gate.py` recompute
  seeded, corpus, witness-search, and report-integrity criteria from checked-in rows
  (currently `gate_passed: true`; 0 accepted-invalid witnesses).

## Install and try

Requires Python 3.12 (managed by `uv`).

```bash
uv sync --extra dev --extra xgrammar --extra llguidance

# Check one candidate:
uv run schema-witness check examples/quantity.schema.json \
  --candidate '{"quantity": 1}'

# Search generated candidates for a witness:
uv run schema-witness find examples/quantity.schema.json --engine xgrammar

# Run the 20-case seeded-defect benchmark:
uv run schema-witness seeded --engine xgrammar
uv run schema-witness seeded --engine llguidance
```

The first run downloads the small `gpt2` tokenizer (not model weights) unless cached.

## Status model

| Status | Meaning |
|---|---|
| `pass` | Engine accepts the output; JSON validates against the schema |
| `witness` | Engine accepts the output; JSON is invalid or violates the schema |
| `valid_rejected` | JSON validates, but engine rejects or leaves it incomplete |
| `invalid_rejected` | Invalid output rejected by the engine — expected behavior |
| `unsupported` | Known engine approximation/ignored feature; **not** counted as a bug |

Unsupported features are kept separate from bugs. Passing finite tests is not a proof of
correctness; one replayable witness disproves an enforcement claim.

## Principles

- **Model-free:** no model weights, no inference server, no paid APIs.
- **CPU-only:** usable on edge machines, CI runners, and laptops.
- **Deterministic:** fixed tokenizer, schema, engine version, seeds, token IDs.
- **Human-reviewed reports:** never auto-file upstream issues or PRs.
- **Finite evidence, not proof.**

## Development

```bash
uv sync --extra dev
uv run ruff check .
uv run pytest -q
uv run python experiments/check_gate.py --check

# Full engine tests + seeded benchmark (downloads gpt2 tokenizer):
uv sync --extra dev --extra xgrammar --extra llguidance
uv run pytest -q
```

See [`docs/design.md`](docs/design.md), [`docs/prior-art.md`](docs/prior-art.md),
[`docs/week0-spike.md`](docs/week0-spike.md), [`GATE.md`](GATE.md),
[`CHANGELOG.md`](CHANGELOG.md), and [`RELEASE_NOTES.md`](RELEASE_NOTES.md).

## License

Apache-2.0.
