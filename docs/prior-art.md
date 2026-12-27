# Prior art — search results (2026-12-27)

**Status:** completed initial search. This project is **not novel as a category**.
The prior art directly overlaps with `schema-witness`; do not claim novelty in the
README, release notes, or upstream reports. The release candidate is an independent
Python implementation, corpus, seeded-defect harness, and negative result — not a new
idea.

## Searches run

- Web: `JSONSchemaBench structured output constrained decoding benchmark`
- Web: `xgrammar JSON Schema tests pattern minLength multipleOf oneOf support`
- Web: `llguidance JSON schema grammar tests correctness counterexample token mask`
- GitHub repository search: `constrained decoding JSON Schema token mask`
- GitHub repository search: `structured output json schema token mask engine test`
- Inspected README/RESEARCH/findings of `alk0x1/maskcheck` and `Flotrpy/sieve-df`
  via the GitHub API.

## Direct competitors

### `alk0x1/maskcheck` (Apache-2.0, Python)

- Created 2026-08-26; last push 2026-09-01; 0 stars at check.
- README: "Check constrained-decoding engines against your JSON Schemas."
- Has a research harness with **8 distinct conformance findings**, 3 engines
  (XGrammar, llguidance, Outlines), 5 released versions plus XGrammar main.
- Properties: **soundness**, **completeness**, **viability**; reference oracle;
  token-mask walk; shrink; standalone witness blocks; CLI + CI usage.
- `RESEARCH.md` reports completeness findings (negative zero, exponent forms,
  CR whitespace, escaped fixed strings, property-order defaults, constrained string
  characters) and an Outlines soundness finding.
- Lay out: `fuzzer/engines`, `generators`, `oracle`, `properties`, `corpus`, `shrink`,
  `findings`, `report`, CLI `maskcheck`.
- **Overlap:** very high — same problem, same engines, Python, model-free, CPU-only,
  witness/reproducer output, CI use. Much of `schema-witness`'s design is a smaller
  subset of this project.

### `Flotrpy/sieve-df` (MIT, Rust)

- Created 2026-12-04; last push 2026-12-25; 5 stars at check.
- "Coverage-guided differential fuzzer for LLM structured-output engines" — checks
  token masks against JSON Schema; **no model weights**.
- Engines: llguidance, outlines-core, XGrammar, optional llama.cpp grammar sampler.
- Finds contradictions, dead ends, engine disagreements, invalid EOS outputs,
  crashes/hangs; shrinks to minimal schema + token path; markdown issue drafts;
  replay/CI; coverage-guided fuzz targets.
- `docs/findings.md` tracks 5+ pinned bugs (outlines-core quotes/minimum/pattern, etc.)
  plus unpinned candidates.
- **Overlap:** very high, and broader/more mature than this repo. Our simple random
  candidate generator is weaker than coverage-guided fuzzing; our `find` CLI is
  narrower.

### `Dera219/grammar-conformance`

- Created 2026-12-06; differential conformance testing of xgrammar, llguidance,
  outlines-core against JSON Schema, including token-mask consistency.
- Another direct entrant in the same space.

### Adjacent work

- **JSONSchemaBench** (Geng et al., arXiv:2501.10868; EPFL/guidance-ai): ~10K real-world
  schemas, measures schema coverage and generation efficiency across constrained-decoding
  engines. It is a benchmark, not a per-token witness generator, but it is the standard
  corpus/benchmark context.
- **Hypothesis-jsonschema**, Pydantic, jsonschema, engine test suites — schema-driven data
  generation or completed-output validation, not cross-engine token-level witnesses.
- **XGrammar/llguidance/llama.cpp issues** already document some related limitations
  (e.g., pattern + minLength/maxLength warnings; `multipleOf` unsupported).

## What remains genuinely ours in this repo

Not a new category; at most small, incremental contributions:

- A tiny, auditable **Python candidate generator** (valid + one-constraint near-misses)
  and **token-level delta-debugging minimizer**.
- A **20-case seeded-defect benchmark** that tests the detector itself (20/20 detected on
  XGrammar and llguidance) and distinguishes unsupported features from witnesses.
- A **100-schema API-shaped corpus** (JSON files, no nonstandard keywords) and a
  reproducible **negative witness-search report** on pinned engines.
- Clear documentation of an explicit negative result and unsupported-feature handling.

These are useful as tests/contributions, but they do **not** justify claiming
`schema-witness` is novel or better than `maskcheck` / `sieve-df`.

## Recommendation before publishing

1. Do **not** announce `schema-witness` as a new discovery tool.
2. Consider contributing the seeded-defect harness and corpus to `maskcheck` (Python,
   Apache-2.0) or `sieve-df` (Rust, MIT) after human review, rather than competing.
3. If keeping a standalone repo, position it as a small independent Python reference /
   regression corpus, or identify a sharper gap not covered by maskcheck/sieve-df
   (e.g., a specific pytest plugin or a different engine feature) before v0.1.0.

## Known limitations observed in our own search

- XGrammar warns and ignores `minLength`/`maxLength` when combined with `pattern`;
  our corpus includes such schemas and the tool now classifies them `unsupported`
  instead of witnesses.
- XGrammar warns/ignores `multipleOf` for numbers; this is classified unsupported.
- XGrammar warns when `oneOf` branches are not provably disjoint and falls back to
  `anyOf` semantics; `schema-witness` classifies non-provably-disjoint `oneOf` as
  unsupported rather than a witness.
- Both engines reject a JSON document with a trailing newline/whitespace after
  completion (`valid_rejected` in our runs); this is a shared strictness behavior and
  should be reported as a limitation/observation, not silently treated as a witness.
- Corpus witness search found **0 accepted-invalid witnesses** on XGrammar 0.2.9
  and llguidance 1.11.0 (see `reports/findings.md`); prior projects already found
  bugs with larger/fuzzed search, so our negative result is limited to our generator
  and corpus.
