# Status — schema-witness

- **Active goal:** `2026-12-27-v0.1.0` — see [`GOAL.md`](GOAL.md)
- **Goal state:** active (not yet started autonomous run)
- **Last updated:** 2026-12-27 UTC
- **Repo:** https://github.com/openbenchwork/schema-witness
- **CI:** green on initial scaffold commit `5d398f1`

## Done

- Initial public scaffold (Apache-2.0, Python 3.12 `uv` package, CLI, tests, CI).
- Week-0 XGrammar CPU feasibility spike:
  - `xgrammar 0.2.9`, `torch 2.16.0+cpu`, `transformers 5.27.1`, `gpt2` tokenizer.
  - Model-free token-mask replay works.
  - Valid candidates pass; invalid minimum/additional-property candidates are rejected at
    specific token indices.
  - 11 local tests pass; GitHub Actions core and xgrammar jobs pass.
- Docs: design, initial prior-art notes, Week-0 spike report.

## In progress / next

- Complete real prior-art search (`docs/prior-art.md` is initial notes only).
- Build deterministic candidate generator and minimizer.
- Add second engine adapter or documented blocker.
- Run real witness search and write `reports/findings.md`.
- Prepare v0.1.0 release candidate and notes.

## Known limitations

- No real engine bug/witness found or claimed yet.
- Generator/minimizer/corpus are not implemented.
- `docs/prior-art.md` is not a completed search.
- No PyPI publication or public release has been made.

## Blocked / decisions needed

- None yet.
