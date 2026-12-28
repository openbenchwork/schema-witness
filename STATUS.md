# Status — schema-witness

- **Active goal:** `2026-12-27-v0.1.0` — **done** (v0.1.0 released)
- **Last updated:** 2026-12-28 UTC
- **Repo:** https://github.com/openbenchwork/schema-witness
- **Package version:** `0.1.0` (GitHub tag/release `v0.1.0`; not published to PyPI)
- **Release gate:** **passed** (`gate_passed: true`) — [`GATE.md`](GATE.md),
  [`reports/gate.json`](reports/gate.json)
- **CI:** workflow runs `ruff`, non-network tests, and gate freshness on `main`/PRs, plus
  network engine tests and seeded benchmarks; tags `v*` trigger CI
- **Ledger:** [`docs/goals/LOG.md`](docs/goals/LOG.md)

## Definition of Done — evidence

| # | Item | Evidence |
|---|---|---|
| 1 | Working package + CLI | `check`, `find`, `replay`, `seeded`; Python 3.12; examples work |
| 2 | XGrammar + second engine | `src/schema_witness/engines/{xgrammar,llguidance}.py`; engine tests |
| 3 | Deterministic generator | `generator.py`; tests cover bounds, required, nested, arrays, patterns, oneOf branches, whitespace |
| 4 | Minimizer + reproducer | `minimizer.py`, `reproducer.py`; `find --repro-out`; `replay witness.json` |
| 5 | Strict status separation | `pass`, `witness`, `valid_rejected`, `invalid_rejected`, `unsupported`; tests; gate checks report stats |
| 6 | Seeded defects ≥19/20 | **20/20 XGrammar**, **20/20 llguidance** (`reports/seeded_*.json`); gate recomputes **20/20** both, 0 errors |
| 7 | Public corpus ≥100 | `corpus/schemas/` (100), `corpus/manifest.json`, `tests/test_corpus.py`; gate confirms 100 and manifest agreement |
| 8 | Real witness search | 100 schemas × 14,520 candidates per engine; **0 accepted-invalid witnesses**; `reports/witness_search.json` has repo-relative `corpus/schemas`; negative result documented; gate covered both engines |
| 9 | Verification | Local final commit: `ruff` pass; `pytest` **39 passed** (27 non-network); `experiments/check_gate.py --check` fresh/passed; `uv build` succeeds; CI includes gate freshness and `v*` tags |
| 10 | Release notes + publication | `RELEASE_NOTES.md`, `CHANGELOG.md`; GitHub release/tag `v0.1.0` published 2026-12-28 under explicit approval; no PyPI upload; no upstream issue/PR |

## Findings

- **No real engine bug/witness found** by this generator and corpus on XGrammar 0.2.9 or
  llguidance 1.11.0. The automated gate verifies evidence consistency, not engine
  correctness.
- **XGrammar unsupported/approximate features:** `pattern` + `minLength`/`maxLength`,
  `multipleOf`, non-disjoint `oneOf` fallback — classified `unsupported` (not bug claims).
- **Trailing newline/whitespace** after a complete JSON document is rejected by both
  engines (`valid_rejected`); recorded, not counted as a witness.
- **Prior art overlaps directly:** `alk0x1/maskcheck`, `Flotrpy/sieve-df`,
  `Dera219/grammar-conformance`, and `JSONSchemaBench`. This project is **not novel**;
  see [`docs/prior-art.md`](docs/prior-art.md) and
  [`reports/findings.md`](reports/findings.md).

## Human decisions / boundaries

1. GitHub release/tag `v0.1.0` was published under explicit approval after the automated
   gate passed. PyPI publication and upstream issue/PR filing were **not** performed.
2. Prior-art positioning/announcement remains a human decision: do not claim novelty;
   contributing the seeded harness/corpus to `maskcheck` or `sieve-df` remains an option.
3. Any future observation about engines (trailing whitespace, unsupported pattern+length) is
   manual human review only; never auto-file upstream.

## Blocked / next

No technical blocker. v0.1.0 is released with a fresh passing gate; future evidence or
threshold changes require explicit review, not weakening of `GATE.md` criteria.
