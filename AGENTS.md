# AGENTS.md — schema-witness

## Project

Model-free, CPU-only verification and fuzzing for structured output in LLM inference engines.
Public open-source project under the `openbenchwork` GitHub org. License: Apache-2.0.

## Goal tracking

- Read [`GOAL.md`](GOAL.md) and [`STATUS.md`](STATUS.md) before autonomous work.
- Track every goal in [`docs/goals/LOG.md`](docs/goals/LOG.md); see
  [`docs/goals/README.md`](docs/goals/README.md) for the rules.
- One active goal at a time. Goals are finite: Definition of Done, constraints, hard stop.
- Do not weaken acceptance criteria or tests to declare a goal done.
- At completion/block: update `STATUS.md`, the ledger row, and `GOAL.md` status. Write
  `BLOCKED.md` if blocked.

## Core constraints

- **No model weights, no local inference models, no paid APIs** for building or testing.
  Tokenizers are allowed; the `gpt2` tokenizer is used for tests.
- **CPU-only.** Do not add CUDA/Triton-required runtime paths. XGrammar's CPU path is the first
  target.
- **Deterministic and replayable.** Keep schema, tokenizer, engine version, token IDs, and
  validation errors in every finding.
- **No automatic upstream issue filing or PRs.** Write reports under `reports/` or in PRs;
  a human reviews and files upstream.
- **Be precise about evidence.** Never claim that a test suite proves correctness. Never claim
  a witness without a saved reproduction. Separate:
  - unsupported schema feature,
  - valid output rejected,
  - invalid output accepted,
  - engine/runtime error.
- **No secrets** in code, docs, tests, or CI.
- Do not touch other projects on the machine (`oamd`, `xrtm`, `orb`, `ops`, etc.).
- Avoid heavy background work while OAMD's daily shift is running; keep tests and fuzzing
  short, low-priority, and governed by systemd cgroups when scheduled.

## Layout

- `src/schema_witness/models.py` — result/status models.
- `src/schema_witness/engines/` — engine adapters; `xgrammar.py` is the first.
- `src/schema_witness/validate.py` — independent JSON/JSON Schema validation.
- `src/schema_witness/cli.py` — `schema-witness check`.
- `tests/` — unit tests; XGrammar tests are skipped if the optional dep is absent.
- `docs/` — design, prior art, spike results.
- `examples/` — tiny schema and candidate examples.
- `GATE.md` / `experiments/check_gate.py` — automated local release gate; writes
  `reports/gate.json` and supports `--check` freshness verification.
- `reports/` — checked-in evidence reports; keep them path-free and deterministic.

## Commands

```bash
uv sync --extra dev
uv run ruff check .
uv run pytest -q
uv run python experiments/check_gate.py           # recompute reports/gate.json
uv run python experiments/check_gate.py --check   # CI freshness + pass check

uv sync --extra dev --extra xgrammar
uv run schema-witness check examples/quantity.schema.json --candidate '{"quantity": 1}'
```

## Development rules

- Keep the core importable without `xgrammar`; import the engine dependency lazily.
- Add a test for every behavior change. Engine tests may download the tokenizer; mark them
  `network` and let offline environments skip.
- Do not auto-generate an upstream issue from a finding. A finding is only a candidate witness
  until independently reproduced.
- Do not weaken thresholds or kill criteria in `GATE.md` / `experiments/check_gate.py` to
  pass the gate; recompute evidence from rows, keep `reports/gate.json` fresh, and rerun the
  gate whenever evidence changes.
- Small, reviewable commits with clear messages. Keep the project usable on a 14 GB CPU-only
  machine.
