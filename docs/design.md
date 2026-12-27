# Design notes

## Goal

Find **model-free, deterministic counterexamples** to structured-output guarantees in LLM
inference engines.

A claim such as "this engine enforces this JSON Schema" is universal: every token sequence it
permits should decode to JSON satisfying the schema. One permitted sequence that decodes to a
violation is enough to refute the claim.

## Core objects

- **Schema**: a JSON Schema (Draft 2020-12 first).
- **Engine adapter**: compiles the schema with the real grammar engine and exposes token-mask
  walking and acceptance. XGrammar is first; llguidance/outlines/llama.cpp grammars are next.
- **Tokenizer**: fixed tokenizer used to map candidate text to token IDs. The tool never loads
  model weights.
- **Candidate**: a concrete JSON text, usually generated from a schema and mutated near
  boundaries.
- **Witness**: a candidate that the engine accepts, but whose decoded JSON is invalid against
  the schema. It must include a reproducible minimal token path.

## Result statuses

| Status | Engine accepts | JSON Schema valid | Meaning |
|---|---|---|---|
| `pass` | yes | yes | Expected behavior for this candidate |
| `witness` | yes | no | Counterexample to the enforcement claim |
| `valid_rejected` | no | yes | Valid output rejected/incomplete — also a defect candidate |
| `invalid_rejected` | no | no | Expected rejection of invalid output |
| `unsupported` | any | any | Known engine approximation/ignored feature — reported separately, never a witness |

Implemented engines: XGrammar and llguidance. Unsupported schema features are reported in
`unsupported_reasons` and must not be counted as engine bugs.

## Model-free path

1. Compile the schema with the engine.
2. Tokenize candidate JSON with the chosen tokenizer (no model weights).
3. Walk the candidate token by token, comparing the engine's permitted-token mask with
   `accept_token`.
4. After the final token, require `is_completed()`; otherwise the engine did not accept the
   candidate as a finished output.
5. Validate the decoded text independently with `jsonschema`.
6. Classify and preserve the exact token IDs, engine version, tokenizer, schema hash, and
   validation error.
7. Later: minimize candidates and generate them from schema mutations/boundaries.

## Why model-free is not a shortcut

The engine's grammar compiler, tokenizer, masks, and matcher are the actual contract. A model
sample only tells us one stochastic path through them; a direct token-mask walk is deterministic
and can be replayed in CI on CPU.

## Non-goals

- Proving an engine correct for all inputs.
- Measuring model quality or latency.
- Hosted-API behavior that cannot be inspected locally.
- Automatically filing upstream issues or PRs.
- Prompt tuning.

## Near-term milestones

- **Week 0:** prove XGrammar mask replay on CPU; classify candidates; document results.
- **Week 1:** deterministic candidate generator from schema features and token boundaries;
  prior-art check.
- **Week 2:** minimize failures into standalone reproducers; cross-version comparison.
- **Week 3:** 50–200 schema corpus; CLI/CI reports; crash-safe job state.
- **Week 4:** pytest plugin, GitHub Action, public regression corpus, release.
