# schema-witness

**Find concrete counterexamples to structured-output guarantees in LLM inference engines.**

`schema-witness` is a model-free, CPU-only verifier and fuzzer for constrained decoding. It
compiles a JSON Schema with the real grammar engine, walks the engine's permitted token masks,
validates the resulting text independently, and reports a replayable witness when the engine
accepts an output that violates the schema.

> **Status: pre-alpha / Week 0 feasibility spike.** APIs, CLI flags, and report formats will
> change. No engine bug is claimed yet; we are proving the model-free testing mechanism first.
>
> **Active goal:** [`GOAL.md`](GOAL.md) (`2026-12-27-v0.1.0`) · **Current state:**
> [`STATUS.md`](STATUS.md) · **Goal ledger:** [`docs/goals/LOG.md`](docs/goals/LOG.md)

## Why

Structured output is now infrastructure: agents depend on valid tool arguments, JSON records,
and constrained enums. But the guarantee belongs to the grammar engine, not to the model. A
schema can be partially ignored, compiled differently across releases, or break at token
boundaries. When that happens, it looks like "the model is bad at tools."

A model-level benchmark cannot tell you whether the decoder enforced the schema. A token-level
counterexample can:

- **It is deterministic** — no model weights, no sampling randomness.
- **It is minimal** — schema, engine version, tokenizer, token path, and validation error.
- **It is replayable** — anyone can reproduce it on CPU.
- **It is a bug report and a regression test at once.**

Passing tests increase confidence; a single accepted invalid sequence disproves the guarantee.
We keep those claims separate and conservative.

## Current capability

This initial commit implements the feasibility path:

- compile a JSON Schema with XGrammar (CPU);
- check whether a candidate text is accepted by the real token mask/matcher;
- independently validate the decoded text with `jsonschema`;
- classify the result as `pass`, `witness`, `valid_rejected`, or `invalid_rejected`;
- print the failing token index/id when the engine rejects a sequence.

It does **not** yet generate and minimize counterexamples automatically. That is the next
milestone.

## Install and try

Requires Python 3.12 (managed by `uv`).

```bash
uv sync --extra dev --extra xgrammar
uv run schema-witness check examples/quantity.schema.json \
  --candidate '{"quantity": 1}'
```

Try an invalid candidate:

```bash
uv run schema-witness check examples/quantity.schema.json \
  --candidate '{"quantity": 0}'
```

Or check several candidates from a file:

```bash
uv run schema-witness check examples/quantity.schema.json \
  --candidate-file examples/candidates.txt
```

The first run downloads the small `gpt2` tokenizer (not model weights) unless it is cached.

## Status model

| Status | Meaning |
|---|---|
| `pass` | Engine accepts the output; JSON validates against the schema |
| `witness` | Engine accepts the output; JSON is invalid or violates the schema |
| `valid_rejected` | JSON validates against the schema, but engine rejects or leaves it incomplete |
| `invalid_rejected` | Invalid output rejected by the engine — the expected behavior |

We keep **unsupported schema features** distinct from **incorrect enforcement** in later
milestones; do not report an unsupported feature as an engine bug.

## Principles

- **Model-free:** no model weights, no inference server, no paid APIs.
- **CPU-only:** usable on edge machines, CI runners, and laptops.
- **Deterministic:** fixed tokenizer, schema, engine version, and seeds.
- **Human-reviewed reports:** the agent must never auto-file upstream issues or PRs.
- **Finite evidence, not proof:** a passing suite is not a proof of correctness.

## Scope

Initial engines: **XGrammar** on CPU. Planned adapters: `llguidance`, `outlines`, and
`llama.cpp` grammars.

Not in scope: model-quality scores, hosted API behavior, prompt tuning, and automatic
publication.

## Development

```bash
uv sync --extra dev
uv run ruff check .
uv run pytest -q

# Engine tests (optional; downloads gpt2 tokenizer):
uv sync --extra dev --extra xgrammar
uv run pytest -q
```

See [`docs/design.md`](docs/design.md), [`docs/prior-art.md`](docs/prior-art.md), and
[`docs/week0-spike.md`](docs/week0-spike.md).

## License

Apache-2.0.
