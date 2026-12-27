# schema-witness v0.1.0 release candidate

**Status:** release candidate prepared, **not published**. No public GitHub release/tag,
PyPI upload, or upstream issue/PR has been created.

## What is included

- Python 3.12 package + CLI (`schema-witness check`, `find`, `seeded`).
- CPU-only engine adapters: **XGrammar 0.2.9** and **llguidance 1.11.0**.
- Deterministic candidate generator for schema boundaries and near-misses.
- Token-level delta-debugging minimizer with replayable token IDs.
- Strict status model including `unsupported` features separate from witnesses.
- Seeded-defect benchmark: **20/20** detected on both engines.
- 100-schema API-shaped corpus and witness-search script.
- Reports: [`reports/findings.md`](reports/findings.md),
  [`reports/witness_search.json`](reports/witness_search.json),
  [`reports/seeded_xgrammar.json`](reports/seeded_xgrammar.json),
  [`reports/seeded_llguidance.json`](reports/seeded_llguidance.json).
- Documentation: design, prior art, Week-0 spike, goal ledger.

## Verification

- `uv run ruff check .` — pass
- `uv run pytest -q` — **23 passed**
- GitHub Actions: core job + CPU engine job (XGrammar + llguidance, network-marked tests)
- Seeded benchmark: XGrammar 20/20, llguidance 20/20
- Corpus witness search: 100 schemas × 14,520 candidates per engine; **0 accepted-invalid
  witnesses**; XGrammar 6,064 `unsupported` results from known pattern+length and
  `multipleOf` limitations

## Known limitations

- No real engine bug/witness was found in this release candidate. The negative result is
  limited to our deterministic generator and corpus.
- Both engines reject trailing newline/whitespace after a completed JSON document;
  recorded as `valid_rejected`, not a witness.
- Prior art overlaps directly (`maskcheck`, `sieve-df`, `grammar-conformance`,
  `JSONSchemaBench`). **Do not announce this as a novel tool.**
- No PyPI publication or public release has been made.

## Human decisions pending

1. Whether to publish this as an independent reference implementation/corpus, or
   contribute the seeded harness/corpus to `maskcheck` / `sieve-df`.
2. Whether to approach maintainers about any observations (trailing whitespace,
   unsupported pattern+length, generator comparison) — manual review only.
3. No public release/tag/PyPI or upstream filing without explicit approval.
