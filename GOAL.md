# Active goal — schema-witness v0.1.0

- **Goal ID:** `2026-12-27-v0.1.0`
- **Status:** done
- **Created:** 2026-12-27 UTC
- **Completed:** 2026-12-27 UTC (release candidate prepared; not published)
- **Repo:** https://github.com/openbenchwork/schema-witness
- **Owner:** autonomous OpenCode session
- **Tracking ledger:** [`docs/goals/LOG.md`](docs/goals/LOG.md)
- **Current status:** [`STATUS.md`](STATUS.md)
- **Final findings:** `reports/findings.md`

## Mission

Take `schema-witness` from its current pre-alpha scaffold (commit `5d398f1`, Week-0
XGrammar spike, 11 tests, CI green) to a complete, publicly usable **v0.1.0 release
candidate**.

`schema-witness` is a model-free, CPU-only verifier/fuzzer for structured-output
guarantees in LLM inference engines. It compiles a JSON Schema with the real grammar
engine, checks token-level acceptance, independently validates the decoded text, and
produces deterministic, replayable witnesses. No model weights, GPU, or paid APIs.

Read `README.md`, `AGENTS.md`, `docs/design.md`, `docs/prior-art.md`, and
`docs/week0-spike.md` before starting.

## Definition of Done

All items must be verified by running commands and checking artifacts — not by prose.
The agent must not mark this goal met if any item is missing.

1. **Working package and CLI** on Python 3.12 with CPU-only dependencies. Existing
   examples work: `schema-witness check examples/quantity.schema.json --candidate ...`.
2. **XGrammar adapter is complete** for the documented schema subset, and at least one
   second engine adapter (`llguidance` or `outlines`) is implemented and tested. If a
   second engine is genuinely blocked, document the exact API/packaging blocker and ship
   a compatibility report instead.
3. **Deterministic candidate generator** covers: type, required, additionalProperties,
   enum, const, minimum/maximum, oneOf/anyOf, arrays, nested objects, pattern/regex where
   supported, Unicode/escapes, and token-boundary/whitespace mutations. It must not rely
   on random model outputs.
4. **Minimizer** produces a standalone minimal witness/reproducer containing the schema,
   engine version, tokenizer, token IDs, decoded text, validation error, and a one-command
   replay.
5. **Status separation is strict:** `pass`, `witness`, `valid_rejected`,
   `invalid_rejected`, and `unsupported/compile_error` remain distinct. Never report an
   unsupported feature as an engine bug. Never claim correctness from a finite test suite.
6. **Seeded-defect harness** detects at least 19/20 deliberately injected constraint
   defects and reproduces every reported finding.
7. **Public regression corpus** has at least 100 realistic schemas, versioned in the repo
   or a documented artifact, with CI coverage.
8. **Real witness search** is run against current pinned XGrammar and the second
   engine/versions. If a real reproducible discrepancy is found, save the minimized
   reproducer and report. If none is found, publish an honest negative result with coverage
   and limitations. Never fabricate or exaggerate a witness.
9. **Verification green** on the final commit: `uv run ruff check .`, `uv run pytest -q`,
   CLI examples, and full GitHub Actions CI. `STATUS.md`, `reports/findings.md`, and release
   notes contain final results, limitations, and next steps.
10. **Prepare v0.1.0 release candidate and release notes.** Do **not** publish to PyPI,
    create a public GitHub release/tag, or file upstream issues/PRs without explicit human
    approval.

## Constraints

- Work only in `/home/moy/workspaces/projects/schema-witness`. Do not modify or inspect
  sibling projects (especially not `oamd`). Do not touch workspace-level docs or other repos.
- No Claude, no Codex, no paid LLM APIs, no model weights, no inference server. CPU-only.
  No secrets in files or logs.
- No automatic upstream issue/PR filing. Findings go in `reports/` for human review.
- Do not weaken tests, acceptance criteria, or this Definition of Done. Do not move
  goalposts. Do not claim a witness without a replayable reproducer.
- Resource discipline: keep fuzz/test jobs low-priority; use systemd cgroups
  (`Nice=10`, `CPUQuota<=300%`, `MemoryMax<=4G`) for long-running jobs; do not overload the
  machine while OAMD's daily shift is running.
- Commit small changes with clear messages. Push to `origin/main` only when the relevant
  checks pass. Never force-push.
- If blocked by an external decision, unavailable dependency/API, or three failed
  approaches to the same problem: write `BLOCKED.md` with evidence, update `STATUS.md`,
  set this goal status to `blocked` (and log it), pause, and ask for a human decision.
  Do not loop indefinitely.
- **Hard limit:** stop after 21 days or when all Definition of Done items are met,
  whichever comes first. Leave a clear handoff in `STATUS.md` and `docs/goals/LOG.md`.

## Work order

1. Audit current scaffold and prior-art notes. Complete a real prior-art search and record
   sources in `docs/prior-art.md` before claiming novelty.
2. Build generator + minimizer + seeded-defect harness; keep the XGrammar adapter green.
3. Add the second engine adapter or a documented blocker report.
4. Run the real witness search and produce `reports/findings.md`.
5. Finish docs, tests, CI, release notes, `STATUS.md`, and `docs/goals/LOG.md`.
6. Update this file's status and leave the final handoff.

## Completion / handoff protocol

- Update `STATUS.md` with: what is done, what is not, evidence paths, and next decision.
- Update `docs/goals/LOG.md` row for `2026-12-27-v0.1.0` to `done` or `blocked` with date
  and evidence.
- Set `Status:` at the top of this file to `done` or `blocked`; do not delete this goal's
  contract when starting a future goal (archive it under `docs/goals/` with the human's
  approval).
- Leave the repo clean and CI green (or document exactly why not).
