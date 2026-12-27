# Status — schema-witness

- **Active goal:** `2026-12-27-v0.1.0` — **done** (release candidate prepared)
- **Last updated:** 2026-12-27 UTC
- **Repo:** https://github.com/openbenchwork/schema-witness
- **Package version:** `0.1.0` (release candidate; not published)
- **CI:** GitHub Actions core + engines jobs green on the release-candidate code
- **Ledger:** [`docs/goals/LOG.md`](docs/goals/LOG.md)

## Definition of Done — evidence

| # | Item | Evidence |
|---|---|---|
| 1 | Working package + CLI | `check`, `find`, `replay`, `seeded`; Python 3.12; examples work |
| 2 | XGrammar + second engine | `src/schema_witness/engines/{xgrammar,llguidance}.py`; engine tests |
| 3 | Deterministic generator | `generator.py`; tests cover bounds, required, nested, arrays, patterns, oneOf branches, whitespace |
| 4 | Minimizer + reproducer | `minimizer.py`, `reproducer.py`; `find --repro-out`; `replay witness.json` |
| 5 | Strict status separation | `pass`, `witness`, `valid_rejected`, `invalid_rejected`, `unsupported`; tests |
| 6 | Seeded defects ≥19/20 | **20/20 XGrammar**, **20/20 llguidance** (`reports/seeded_*.json`) |
| 7 | Public corpus ≥100 | `corpus/schemas/` (100), `corpus/manifest.json`, `tests/test_corpus.py` |
| 8 | Real witness search | 100 schemas × 14,520 candidates per engine; **0 accepted-invalid witnesses**; `reports/witness_search.json`; negative result documented |
| 9 | Verification | `ruff` pass; `pytest` **26 passed**; CI core + engines green; reports/status updated |
| 10 | Release notes, no publication | `RELEASE_NOTES.md`; no PyPI/GitHub release/tag/upstream filing |

## Findings

- **No real engine bug/witness found** by this generator and corpus on XGrammar 0.2.9 or
  llguidance 1.11.0.
- **XGrammar unsupported/approximate features:** `pattern` + `minLength`/`maxLength`,
  `multipleOf`, non-disjoint `oneOf` fallback — classified `unsupported` (not bug claims).
- **Trailing newline/whitespace** after a complete JSON document is rejected by both
  engines (`valid_rejected`); recorded, not counted as a witness.
- **Prior art overlaps directly:** `alk0x1/maskcheck`, `Flotrpy/sieve-df`,
  `Dera219/grammar-conformance`, and `JSONSchemaBench`. This project is **not novel**;
  see [`docs/prior-art.md`](docs/prior-art.md) and
  [`reports/findings.md`](reports/findings.md).

## Human decisions pending

1. Whether to publish this as an independent Python reference/corpus or contribute the
   seeded harness/corpus to `maskcheck` / `sieve-df`.
2. Whether to announce any observations (trailing whitespace, unsupported pattern+length)
   — manual human review; never auto-file.
3. No PyPI upload, public release/tag, or upstream issue/PR without explicit approval.

## Blocked / next

No technical blocker for the v0.1.0 release candidate. Next step is human release/prior-art
decision; do not start a new goal until decided.
