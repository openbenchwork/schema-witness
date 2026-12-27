# Goals

`schema-witness` uses a small goal ledger so autonomous runs have a clear finish line and
past goals are not silently rewritten.

## Files

- [`../../GOAL.md`](../../GOAL.md) — the **active** goal contract. Agents read this before
  doing autonomous work.
- [`LOG.md`](LOG.md) — permanent ledger of goals, status, dates, and evidence.
- [`../../STATUS.md`](../../STATUS.md) — current state of the repo and active goal.
- `reports/` — findings and reproducible evidence (created by the work).

## Rules

1. **One active goal at a time.** Update `GOAL.md` only with human approval before
   replacing it.
2. **Goals are finite.** Every goal has an explicit Definition of Done, constraints, and a
   hard stop. No open-ended “finish everything” goal.
3. **No moving goalposts.** Do not weaken acceptance criteria or tests to declare a goal
   done.
4. **Verify by artifact, not prose.** Completion requires tests/CI/artifacts; list
   evidence paths in `STATUS.md` and `LOG.md`.
5. **Archive, don't erase.** When a goal ends, set its status in `GOAL.md` and append a
   row to `LOG.md`. Move the old contract to `docs/goals/` only with human approval, then
   write the next `GOAL.md`.
6. **Blocked is a valid outcome.** Write `BLOCKED.md`, stop, and ask for a human decision
   instead of looping.
7. **No automatic public actions.** PyPI, public releases/tags, and upstream issues/PRs
   need explicit human approval.

## New goal template

```markdown
# Active goal — <short name>

- Goal ID: YYYY-MM-DD-<short-name>
- Status: active
- Created: YYYY-MM-DD UTC
- Repo: ...
- Tracking ledger: docs/goals/LOG.md
- Current status: STATUS.md

## Mission
...
## Definition of Done
1. ...
## Constraints
...
## Hard limit
...
```
