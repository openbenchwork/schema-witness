from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .engines import (
    EngineCompileError,
    EngineUnavailableError,
    LLGuidanceEngine,
    XGrammarEngine,
)
from .generator import generate_candidates
from .minimizer import minimize_witness
from .models import CandidateResult
from .reproducer import build_reproducer

ENGINE_NAMES = ("xgrammar", "llguidance")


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
    _add_engine_args(check, include_max_threads=True)
    check.add_argument("--candidate", action="append", default=[], help="candidate JSON text")
    check.add_argument(
        "--candidate-file",
        type=Path,
        help="file with one candidate per line (blank lines ignored)",
    )
    check.add_argument("--json", action="store_true", help="emit machine-readable JSON")

    find = subparsers.add_parser(
        "find",
        help="generate candidates and search for a schema/engine witness",
    )
    find.add_argument("schema", type=Path, help="path to a JSON Schema file")
    _add_engine_args(find, include_max_threads=True)
    find.add_argument(
        "--max-candidates",
        type=int,
        default=300,
        help="maximum generated candidates to test (default: 300)",
    )
    find.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    find.add_argument(
        "--repro-out",
        type=Path,
        help="write the minimized witness as a replayable JSON reproducer",
    )

    replay = subparsers.add_parser(
        "replay",
        help="replay a saved witness/reproducer JSON file",
    )
    replay.add_argument("witness", type=Path, help="path to a reproducer JSON file")
    replay.add_argument("--json", action="store_true", help="emit machine-readable JSON")

    seeded = subparsers.add_parser(
        "seeded",
        help="run the seeded-defect benchmark",
    )
    _add_engine_args(seeded, include_max_threads=False)
    seeded.add_argument("--json", action="store_true", help="emit machine-readable JSON")

    return parser


def _add_engine_args(parser: argparse.ArgumentParser, *, include_max_threads: bool) -> None:
    parser.add_argument("--engine", choices=list(ENGINE_NAMES), default="xgrammar")
    parser.add_argument(
        "--tokenizer",
        default="gpt2",
        help="Hugging Face tokenizer id (default: gpt2; tokenizer only, not a model)",
    )
    if include_max_threads:
        parser.add_argument(
            "--max-threads",
            type=int,
            default=1,
            help="XGrammar compiler threads (default: 1; keep low on shared machines)",
        )


def _load_schema(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _make_engine(args: argparse.Namespace) -> Any:
    if args.engine == "xgrammar":
        return XGrammarEngine(
            tokenizer_id=args.tokenizer,
            max_threads=getattr(args, "max_threads", 1),
        )
    return LLGuidanceEngine(tokenizer_id=args.tokenizer)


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
    if result.unsupported_reasons:
        lines.append(f"    unsupported={'; '.join(result.unsupported_reasons)}")
    return "\n".join(lines)


def _cmd_check(args: argparse.Namespace) -> int:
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
            print(
                f"error: could not read candidate file {args.candidate_file}: {exc}",
                file=sys.stderr,
            )
            return 2
    if not candidates:
        if sys.stdin.isatty():
            print("error: provide --candidate or pipe candidate text on stdin", file=sys.stderr)
            return 2
        stdin_text = sys.stdin.read()
        if not stdin_text.strip():
            print("error: stdin was empty", file=sys.stderr)
            return 2
        candidates = [stdin_text]

    try:
        engine = _make_engine(args)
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


def _cmd_find(args: argparse.Namespace) -> int:
    try:
        schema = _load_schema(args.schema)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: could not read schema {args.schema}: {exc}", file=sys.stderr)
        return 2

    try:
        engine = _make_engine(args)
    except EngineUnavailableError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: could not initialize {args.engine}: {exc}", file=sys.stderr)
        return 2

    reasons = engine.unsupported_reasons(schema) if hasattr(engine, "unsupported_reasons") else ()
    if reasons:
        payload = {
            "found": False,
            "unsupported": True,
            "unsupported_reasons": list(reasons),
            "schema": str(args.schema),
        }
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print("schema contains features this engine does not support exactly:")
            for reason in reasons:
                print(f"  - {reason}")
        return 2

    candidates = generate_candidates(schema, max_candidates=args.max_candidates)
    for index, candidate in enumerate(candidates, start=1):
        try:
            result = engine.check_text(schema, candidate.text)
        except EngineCompileError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if not result.witness:
            continue

        def predicate(tokens: tuple[int, ...]) -> CandidateResult | None:
            checked = engine.check_tokens(schema, tokens)
            return checked if checked.witness else None

        minimized = minimize_witness(result.token_ids, predicate)
        witness_result = minimized.result if minimized else result
        reproducer = build_reproducer(schema, witness_result)
        payload = {
            "found": True,
            "searched_candidates": index,
            "label": candidate.label,
            "original": result.to_dict(),
            "minimized": minimized.result.to_dict() if minimized else None,
            "minimized_token_ids": list(minimized.token_ids) if minimized else None,
            "original_token_count": len(result.token_ids),
            "schema": schema,
            "reproducer": reproducer,
        }
        if args.repro_out is not None:
            args.repro_out.parent.mkdir(parents=True, exist_ok=True)
            args.repro_out.write_text(json.dumps(reproducer, indent=2, ensure_ascii=False) + "\n")
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"FOUND witness after {index} candidates (label={candidate.label})")
            print(f"  candidate: {result.candidate!r}")
            print(f"  tokens: {len(result.token_ids)}")
            if minimized:
                print(
                    f"  minimized: {minimized.candidate!r} "
                    f"({len(minimized.token_ids)} tokens, removed {minimized.removed_tokens})"
                )
                print(f"  minimized tokens: {list(minimized.token_ids)}")
        return 0

    payload = {
        "found": False,
        "searched_candidates": len(candidates),
        "engine": engine.name,
        "engine_version": engine.version,
        "tokenizer": args.tokenizer,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"no witness found in {len(candidates)} candidates")
    return 1


def _cmd_replay(args: argparse.Namespace) -> int:
    try:
        data = json.loads(args.witness.read_text(encoding="utf-8"))
        rep = data.get("reproducer", data)
        schema = rep["schema"]
        engine_name = rep["engine"]
        tokenizer = rep.get("tokenizer", "gpt2")
        token_ids = [int(token) for token in rep["token_ids"]]
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"error: invalid reproducer {args.witness}: {exc}", file=sys.stderr)
        return 2

    try:
        if engine_name == "xgrammar":
            engine = XGrammarEngine(tokenizer_id=tokenizer, max_threads=1)
        elif engine_name == "llguidance":
            engine = LLGuidanceEngine(tokenizer_id=tokenizer)
        else:
            print(f"error: unsupported engine in reproducer: {engine_name}", file=sys.stderr)
            return 2
        result = engine.check_tokens(schema, token_ids)
    except EngineUnavailableError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except EngineCompileError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(_format_result(0, result))
    return 0 if result.witness else 1


def _cmd_seeded(args: argparse.Namespace) -> int:
    from .seeded import run_seeded_benchmark

    try:
        engine = _make_engine(args)
    except EngineUnavailableError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: could not initialize {args.engine}: {exc}", file=sys.stderr)
        return 2

    report = run_seeded_benchmark(engine=engine, tokenizer_id=args.tokenizer)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"seeded defects detected: {report['detected']}/{report['total']} "
            f"(threshold {report['threshold']}; passed={report['passed']})"
        )
        for result in report["results"]:
            status = "OK" if result["detected"] else "MISS"
            print(f"  {status} {result['id']}: {result['label'] or result['error'] or 'not detected'}")
    return 0 if report["passed"] else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return _cmd_check(args)
    if args.command == "find":
        return _cmd_find(args)
    if args.command == "replay":
        return _cmd_replay(args)
    if args.command == "seeded":
        return _cmd_seeded(args)
    parser.error(f"unknown command: {args.command}")
    return 2  # pragma: no cover
