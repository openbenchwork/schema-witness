# GATE.md — automated local release gate

The v0.1.0 gate is executed by [`experiments/check_gate.py`](experiments/check_gate.py). It
recomputes every criterion below from checked-in evidence rows/files (not from prose or
hardcoded pass flags), writes a deterministic, path-free
[`reports/gate.json`](reports/gate.json), and fails closed on missing, corrupt, or tampered
evidence. Thresholds are not weakened to make a release pass.

```bash
uv run python experiments/check_gate.py           # recompute and write reports/gate.json
uv run python experiments/check_gate.py --check   # CI freshness + passing check
```

CI runs `--check` in the `core` job on `main`, pull requests, and `v*` tags.

## Criteria

| ID | Criterion | Threshold (unchanged) | Evidence | Observed for v0.1.0 |
|---|---|---|---|---|
| `seeded_xgrammar` | Seeded defects detected on XGrammar, recomputed from result rows (`detected is true and error is null`); row ids/artifacts and report totals consistent | `detected >= 19` of `20` rows; 20 unique rows; 0 errors | [`reports/seeded_xgrammar.json`](reports/seeded_xgrammar.json) | **20/20** detected, 0 errors, 20 unique ids, 0 missing artifacts |
| `seeded_llguidance` | Seeded defects detected on llguidance, same row/report consistency checks | `detected >= 19` of `20` rows; 20 unique rows; 0 errors | [`reports/seeded_llguidance.json`](reports/seeded_llguidance.json) | **20/20** detected, 0 errors, 20 unique ids, 0 missing artifacts |
| `corpus` | Public regression corpus is present, parseable, and agrees with its manifest | `>= 100` schema files; manifest `count`, entries, and file names match exactly | [`corpus/manifest.json`](corpus/manifest.json), [`corpus/schemas/`](corpus/schemas/) | **100** schema files; manifest 100 entries; exact match; 0 invalid schemas |
| `witness_search_xgrammar` | Real witness search over the corpus on XGrammar; honest status separation; no accepted-invalid witness claims | `schemas_tested >= 100` and equals corpus count; `accepted_invalid_witnesses <= 0`; stats sum equals `candidates_tested`; allowed statuses only; no compile errors; corpus path relative | [`reports/witness_search.json`](reports/witness_search.json) | 100 schemas, 14,520 candidates, **0 witnesses**; pass 180, valid_rejected 60, invalid_rejected 8,216, unsupported 6,064; corpus `corpus/schemas` |
| `witness_search_llguidance` | Real witness search over the corpus on llguidance; same field/status/separation checks | `schemas_tested >= 100` and equals corpus count; `accepted_invalid_witnesses <= 0`; stats sum equals `candidates_tested`; allowed statuses only; no compile errors; corpus path relative | [`reports/witness_search.json`](reports/witness_search.json) | 100 schemas, 14,520 candidates, **0 witnesses**; pass 300, valid_rejected 100, invalid_rejected 14,120; corpus `corpus/schemas` |
| `evidence_integrity` | Required evidence files present and parseable; reports free of machine-specific absolute paths; SHA-256 hashes recorded for corpus and reports | No missing/corrupt evidence; no `/home/...`, `/Users/...`, `/tmp/...`, or drive-letter absolute paths in `reports/` | All reports plus `corpus/schemas/` aggregate hash | All present/valid; 0 absolute-path hits; hashes in `reports/gate.json` |

## Kill criteria

Any triggered kill sets `gate_passed: false` (fail closed). A release must not be pushed,
tagged, or published when `gate_passed` is false.

| Kill ID | Trigger |
|---|---|
| `seeded_engine_below_threshold` | Any seeded engine recomputes to `< 19/20`, has != 20 rows, errors, or inconsistent seeded report rows/totals |
| `corpus_below_threshold_or_manifest_mismatch` | Corpus has `< 100` schema files, unreadable/invalid schemas, or manifest disagrees with files |
| `witness_coverage_shortfall` | Witness search covers `< 100` schemas, disagrees with corpus count, or results are missing/corrupt |
| `unreplayable_witness_claim` | Any claimed witness lacks replayable fields (`file`, `label`, `candidate`, non-empty `token_ids`, `validation_error`) |
| `accepted_invalid_witness_present` | More than `0` accepted-invalid witnesses claimed in either engine's witness-search report |
| `machine_absolute_path_in_reports` | Reports contain machine-specific absolute paths |
| `required_evidence_missing_or_corrupt` | Any required report/manifest/findings file is missing, unreadable, or invalid JSON |

## Current result

`reports/gate.json` is the canonical machine-readable result. For the v0.1.0 release commit
the recomputed result is **`gate_passed: true`**, with all six criteria passing and all seven
kills untriggered. `experiments/check_gate.py --check` verifies that the checked-in
`reports/gate.json` matches a fresh recomputation over the current evidence, catching stale
or tampered reports.

## Honest interpretation

The gate verifies evidence consistency and the project's local measurable Definition of Done;
it does **not** prove engine correctness, generalize beyond this deterministic generator and
100-schema corpus, or establish novelty. The witness search is a negative result on the
pinned XGrammar 0.2.9 and llguidance 1.11.0 versions; seeded defects are synthetic harness
checks, not engine bug claims. See [`reports/findings.md`](reports/findings.md) and
[`docs/prior-art.md`](docs/prior-art.md).
