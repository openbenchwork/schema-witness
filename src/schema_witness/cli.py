from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .engines import EngineCompileError, EngineUnavailableError, XGrammarEngine
from .models import CandidateResult


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="schema-witness",
        description="Find token-level counterexamples to structured-output guarantees.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser(
        "check",
        help="check candidate text against a schema using an engine",
    )
    check.add_argument("schema", type=Path, help="path to a JSON Schema file")
    check.add_argument(
        "--engine",
        choices=["xgrammar"],
        default="xgrammar",
        help="grammar engine adapter (default: xgrammar)",
    )
    check.add_argument(
        "--tokenizer",
        default="gpt2",
        help="Hugging Face tokenizer id (default: gpt2; tokenizer only, not a model)",
    )
    check.add_argument(
        "--candidate",
        action="append",
        default=[],
        help="candidate JSON text; repeat for multiple candidates; reads stdin if omitted",
    )
    check.add_argument(
        "--candidate-file",
        type=Path,
        help="file with one candidate per line (blank lines ignored)",
    )
    check.add_argument(
        "--max-threads",
        type=int,
        default=1,
        help="XGrammar compiler threads (default: 1; keep low on shared machines)",
    )
    check.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    return parser


def _load_schema(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _format_result(index: int, result: CandidateResult) -> str:
    lines = [
        f"[{index}] {result.status.upper()}",
        f"    engine={result.engine} {result.engine_version} tokenizer={result.tokenizer}",
        (
            f"    accepted={result.engine_accepts} completed={result.completed} "
            f"tokens={len(result.token_ids)} json_valid={result.json_valid} "
            f"schema_valid={result.schema_valid}"
        ),
    ]
    if result.failure_reason:
        lines.append(
            f"    failure={result.failure_reason} index={result.failure_token_index} "
            f"token_id={result.failure_token_id}"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command != "check":  # pragma: no cover - argparse currently has one command
        parser.error(f"unknown command: {args.command}")

    try:
        schema = _load_schema(args.schema)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: could not read schema {args.schema}: {exc}", file=sys.stderr)
        return 2

    candidates = list(args.candidate)
    if args.candidate_file is not None:
        try:
            candidates.extend(
                line.strip()
                for line in args.candidate_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
        except OSError as exc:
            print(f"error: could not read candidate file {args.candidate_file}: {exc}", file=sys.stderr)
            return 2
    if not candidates:
        if sys.stdin.isatty():
            parser.error("provide --candidate or pipe candidate text on stdin")
        stdin_text = sys.stdin.read()
        if not stdin_text.strip():
            parser.error("stdin was empty")
        candidates = [stdin_text]

    try:
        engine = XGrammarEngine(tokenizer_id=args.tokenizer, max_threads=args.max_threads)
    except EngineUnavailableError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: could not initialize {args.engine}: {exc}", file=sys.stderr)
        return 2

    results: list[CandidateResult] = []
    for candidate in candidates:
        try:
            results.append(engine.check_text(schema, candidate))
        except EngineCompileError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps([result.to_dict() for result in results], indent=2, ensure_ascii=False))
    else:
        for index, result in enumerate(results):
            print(_format_result(index, result))

    findings = {"witness", "valid_rejected"}
    return 1 if any(result.status in findings for result in results) else 0
