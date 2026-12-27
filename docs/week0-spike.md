# Week 0 feasibility spike — 2026-12-27

**Question:** Can we exercise XGrammar's real token masks and JSON Schema enforcement on CPU
without model weights, and classify accepted/rejected candidates deterministically?

**Environment:**

- Python 3.12.13 (uv-managed)
- `xgrammar==0.2.9`
- `torch==2.16.0+cpu`
- `transformers==5.27.1`
- Tokenizer: `gpt2` tokenizer (not weights)
- No model weights, no GPU, no paid APIs

**Schema:**

```json
{
  "type": "object",
  "properties": {"quantity": {"type": "integer", "minimum": 1}},
  "required": ["quantity"],
  "additionalProperties": false
}
```

**Results:**

| Candidate | Engine accepts | JSON valid | Schema valid | Status |
|---|---:|---:|---:|---|
| `{"quantity":1}` | yes | yes | yes | `pass` |
| `{"quantity": 1}` | yes | yes | yes | `pass` |
| `{"quantity":0}` | no | yes | no | `invalid_rejected` |
| `{"quantity":1,"x":2}` | no | yes | no | `invalid_rejected` |

The rejected candidates failed at a specific token (`failure_token_index`/`failure_token_id`),
not merely at final parsing. A separate `oneOf` schema compiled and accepted both valid arms:

- `{"kind":"a","a":1}`
- `{"kind":"b","b":"x"}`

**What this proves:**

- XGrammar can compile JSON Schemas on CPU without model weights.
- We can traverse the real permitted-token mask and `accept_token` state deterministically.
- Independent `jsonschema` validation can classify engine acceptance vs schema validity.
- The architecture in `docs/design.md` is viable for a CPU-only, model-free verifier.

**What this does not prove:**

- No engine bug or witness was found in this spike.
- We have not yet generated and minimized counterexamples or tested multiple engines/versions.
- Passing a finite candidate set is not a correctness proof.

**Next gate:** build a deterministic candidate generator (schema boundaries/mutations/token
boundaries) and see whether it produces real reproducible witness candidates on current
engines. Prior-art search must be completed before any public novelty claim.

**Update 2026-12-27:** generator, minimizer, seeded harness, 100-schema corpus,
llguidance adapter, and prior-art search are complete; see `reports/findings.md` and
`docs/prior-art.md`. Prior art directly overlaps; do not claim novelty.
