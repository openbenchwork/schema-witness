# schema-witness v0.1.0

**Status:** released 2026-12-28 as GitHub tag/release `v0.1.0`. **Not published to PyPI.**
No upstream issue/PR has been filed.

**Release gate:** **passed** (`gate_passed: true`) — see [`GATE.md`](GATE.md) and
[`reports/gate.json`](reports/gate.json). The gate recomputes all criteria and kill
conditions from evidence rows/files and verifies report freshness, integrity, and path-free
output.

## What is included

- Python 3.12 package + CLI (`schema-witness check`, `find`, `replay`, `seeded`).
- CPU-only engine adapters: **XGrammar 0.2.9** and **llguidance 1.11.0**.
- Deterministic candidate generator for schema boundaries and near-misses.
- Token-level delta-debugging minimizer with replayable token IDs and reproducer replay.
- Strict status model including `unsupported` features separate from witnesses.
- Seeded-defect benchmark: **20/20** detected on both engines (threshold ≥19/20).
- 100-schema API-shaped corpus whose manifest agrees with the checked-in schema files.
- Real witness search: 100 schemas × 14,520 candidates per engine, **0 accepted-invalid
  witnesses**; the negative result and coverage limits are documented.
- Reports: [`reports/findings.md`](reports/findings.md),
  [`reports/witness_search.json`](reports/witness_search.json),
  [`reports/seeded_xgrammar.json`](reports/seeded_xgrammar.json),
  [`reports/seeded_llguidance.json`](reports/seeded_llguidance.json),
  [`reports/gate.json`](reports/gate.json).
- Documentation: design, prior art, Week-0 spike, goal ledger, and automated gate.

## Gate and verification

Local verification on the release commit:

- `uv run ruff check .` — pass
- `uv run pytest -q` — **39 passed** (27 non-network tests also pass under CI core)
- `uv run python experiments/check_gate.py --check` — gate fresh and passed
- Seeded benchmark: XGrammar **20/20**, llguidance **20/20**
- Corpus: **100** schema files, manifest matches
- Witness search: XGrammar 100 schemas / 14,520 candidates / **0 witnesses** (pass 180,
  valid_rejected 60, invalid_rejected 8,216, unsupported 6,064); llguidance 100 schemas /
  14,520 candidates / **0 witnesses** (pass 300, valid_rejected 100, invalid_rejected 14,120)
- `uv build` — wheel and sdist built successfully

GitHub Actions runs `ruff`, non-network tests, and the gate freshness check on `main`/PRs,
plus the network engine tests and seeded benchmarks; tags matching `v*` trigger CI.

## Known limitations

- **No real engine bug/witness was found** by this generator and corpus on these pinned
  versions. The negative result is limited to our deterministic generator and 100-schema
  corpus; it is **not** proof that either engine is correct.
- XGrammar reports `pattern` + `minLength`/`maxLength`, `multipleOf`, and non-disjoint
  `oneOf` approximation as `unsupported` (6,064 results), not bugs; see
  [`reports/findings.md`](reports/findings.md).
- Both engines reject trailing newline/whitespace after a completed JSON document; recorded
  as `valid_rejected`, not a witness.
- Prior art overlaps directly (`maskcheck`, `sieve-df`, `grammar-conformance`,
  `JSONSchemaBench`). **Do not claim novelty**; this is an independent implementation and
  corpus with an honest negative result. See [`docs/prior-art.md`](docs/prior-art.md).
- No PyPI publication and no upstream issue/PR filing. Prior-art positioning/announcement
  and any upstream contribution remain human decisions.
