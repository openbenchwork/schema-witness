# Changelog

## [0.1.0] - 2026-12-28

First public release (GitHub tag/release `v0.1.0`; not published to PyPI).

### Added

- Model-free, CPU-only structured-output verifier/fuzzer for LLM inference engines.
- XGrammar 0.2.9 and llguidance 1.11.0 adapters over a deterministic `gpt2` tokenizer.
- Deterministic candidate generator and token-level delta-debugging minimizer with replayable
  token witnesses.
- Strict status model: `pass`, `witness`, `valid_rejected`, `invalid_rejected`, `unsupported`.
- 20-case seeded-defect benchmark: 20/20 detected on both pinned engines.
- 100-schema public regression corpus with manifest and CI coverage.
- Real witness search over 100 schemas × 14,520 candidates per engine: 0 accepted-invalid
  witnesses; negative result documented in `reports/findings.md`.
- Automated local release gate (`GATE.md`, `experiments/check_gate.py`, `reports/gate.json`)
  recomputing criteria/kills from evidence rows, with freshness/tamper/missing tests.
- CI gate freshness check and `v*` tag trigger.

### Fixed

- `scripts/run_witness_search.py` now records a repo-relative corpus path
  (`corpus/schemas`) instead of a machine-specific absolute path; `reports/witness_search.json`
  was regenerated from the real engines.

### Known limitations

- Negative witness-search result is limited to this deterministic generator and 100-schema
  corpus; it is not a correctness proof.
- XGrammar classifies pattern+length and `multipleOf` limitations as `unsupported` (6,064
  results), not bugs.
- Both engines reject trailing newline/whitespace after a complete document; recorded as
  `valid_rejected`.
- Prior art overlaps directly (`maskcheck`, `sieve-df`, `grammar-conformance`,
  `JSONSchemaBench`); this project claims no novelty.
- PyPI publication and upstream issue/PR filing were not performed.
