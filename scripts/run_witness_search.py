#!/usr/bin/env python3
"""Run the public corpus against real CPU-only engines and record findings."""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

from schema_witness.engines import LLGuidanceEngine, XGrammarEngine
from schema_witness.generator import generate_candidates
from schema_witness.minimizer import minimize_witness

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / "corpus" / "schemas"
DEFAULT_OUT = ROOT / "reports" / "witness_search.json"


def _corpus_path_label(corpus_dir: Path) -> str:
    """Return a repo-relative, machine-independent corpus path for reports."""
    resolved = corpus_dir.resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return f"external/{corpus_dir.name}"


def _engine(name: str, tokenizer: str):
    if name == "xgrammar":
        return XGrammarEngine(tokenizer_id=tokenizer, max_threads=1)
    return LLGuidanceEngine(tokenizer_id=tokenizer)


def run_search(
    engine_name: str,
    corpus_dir: Path,
    *,
    tokenizer: str = "gpt2",
    max_candidates: int = 300,
    limit: int | None = None,
) -> dict[str, Any]:
    engine = _engine(engine_name, tokenizer)
    files = sorted(corpus_dir.glob("*.json"))
    if limit is not None:
        files = files[:limit]
    started = time.monotonic()
    stats: Counter[str] = Counter()
    witnesses: list[dict[str, Any]] = []
    valid_rejected: list[dict[str, Any]] = []
    compile_errors: list[dict[str, Any]] = []
    candidates_tested = 0
    schemas_tested = 0

    for path in files:
        schemas_tested += 1
        schema = json.loads(path.read_text(encoding="utf-8"))
        try:
            candidates = generate_candidates(schema, max_candidates=max_candidates)
        except Exception as exc:
            compile_errors.append({"file": path.name, "stage": "generate", "error": str(exc)})
            continue
        for index, candidate in enumerate(candidates, start=1):
            candidates_tested += 1
            try:
                result = engine.check_text(schema, candidate.text)
            except Exception as exc:
                compile_errors.append(
                    {"file": path.name, "stage": "check", "error": str(exc), "label": candidate.label}
                )
                stats["compile_error"] += 1
                break
            stats[result.status] += 1
            if result.status == "witness":
                def predicate(tokens: tuple[int, ...]) -> Any:
                    checked = engine.check_tokens(schema, tokens)
                    return checked if checked.witness else None

                minimized = minimize_witness(result.token_ids, predicate)
                witnesses.append(
                    {
                        "file": path.name,
                        "label": candidate.label,
                        "candidate": result.candidate,
                        "token_count": len(result.token_ids),
                        "token_ids": list(result.token_ids),
                        "minimized_candidate": minimized.candidate if minimized else None,
                        "minimized_token_count": len(minimized.token_ids) if minimized else None,
                        "minimized_token_ids": list(minimized.token_ids) if minimized else None,
                        "validation_error": result.failure_reason,
                        "searched_candidates": index,
                    }
                )
                break
            if result.status == "valid_rejected" and len(valid_rejected) < 10:
                valid_rejected.append(
                    {
                        "file": path.name,
                        "label": candidate.label,
                        "candidate": result.candidate,
                        "token_count": len(result.token_ids),
                        "failure_token_index": result.failure_token_index,
                        "failure_token_id": result.failure_token_id,
                        "failure_reason": result.failure_reason,
                    }
                )

    return {
        "engine": engine.name,
        "engine_version": engine.version,
        "tokenizer": tokenizer,
        "corpus": _corpus_path_label(corpus_dir),
        "schemas_tested": schemas_tested,
        "candidates_tested": candidates_tested,
        "duration_seconds": round(time.monotonic() - started, 2),
        "stats": dict(stats),
        "witnesses": witnesses,
        "valid_rejected_examples": valid_rejected,
        "compile_errors": compile_errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["xgrammar", "llguidance"], required=True)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--tokenizer", default="gpt2")
    parser.add_argument("--max-candidates", type=int, default=300)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    report = run_search(
        args.engine,
        args.corpus,
        tokenizer=args.tokenizer,
        max_candidates=args.max_candidates,
        limit=args.limit,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists():
        try:
            existing = json.loads(args.out.read_text())
        except json.JSONDecodeError:
            existing = {}
    else:
        existing = {}
    existing[args.engine] = report
    args.out.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n")
    print(
        f"{args.engine}: {report['schemas_tested']} schemas, "
        f"{report['candidates_tested']} candidates, stats={report['stats']}, "
        f"witnesses={len(report['witnesses'])}, compile_errors={len(report['compile_errors'])}, "
        f"{report['duration_seconds']}s"
    )


if __name__ == "__main__":
    main()
