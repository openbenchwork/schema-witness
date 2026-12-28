#!/usr/bin/env python3
"""Local release gate for schema-witness evidence.

Recomputes the criteria in GATE.md from checked-in evidence rows/files and writes a
deterministic, path-free ``reports/gate.json``. ``--check`` verifies that the checked-in
gate report matches a fresh recomputation and fails closed on missing or tampered data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GATE_PATH = Path("reports/gate.json")
SEEDED_FILES = {
    "xgrammar": Path("reports/seeded_xgrammar.json"),
    "llguidance": Path("reports/seeded_llguidance.json"),
}
WITNESS_PATH = Path("reports/witness_search.json")
MANIFEST_PATH = Path("corpus/manifest.json")
CORPUS_DIR = Path("corpus/schemas")
FINDINGS_PATH = Path("reports/findings.md")

SEEDED_TOTAL = 20
SEEDED_DETECTED_MIN = 19
CORPUS_MIN_SCHEMAS = 100
WITNESS_MIN_SCHEMAS = 100
ACCEPTED_INVALID_MAX = 0
EXPECTED_CORPUS_LABEL = "corpus/schemas"
TOKENIZER_LABEL = "gpt2"

ALLOWED_STATUSES = {
    "pass",
    "witness",
    "valid_rejected",
    "invalid_rejected",
    "unsupported",
    "compile_error",
}
WITNESS_REPLAY_FIELDS = ("file", "label", "candidate", "token_ids", "validation_error")

ABSOLUTE_PATH_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9._-])/(?:home|Users|root|tmp|mnt|private|var/folders)/"),
    re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:\\"),
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return _sha256_bytes(path.read_bytes())


def _read_json(root: Path, rel: Path) -> tuple[Any | None, str | None]:
    path = root / rel
    if not path.is_file():
        return None, "missing"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, type(exc).__name__


def _corpus_files(root: Path) -> list[Path]:
    corpus_dir = root / CORPUS_DIR
    if not corpus_dir.is_dir():
        return []
    return sorted(path for path in corpus_dir.glob("*.json") if path.is_file())


def _corpus_tree_hash(files: list[Path], root: Path) -> str | None:
    if not files:
        return None
    digest = hashlib.sha256()
    for path in files:
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256_bytes(path.read_bytes()).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def _evidence_hashes(root: Path) -> dict[str, str | None]:
    files = _corpus_files(root)
    return {
        "corpus/manifest.json": _sha256_file(root / MANIFEST_PATH),
        "corpus/schemas": _corpus_tree_hash(files, root),
        "reports/findings.md": _sha256_file(root / FINDINGS_PATH),
        "reports/seeded_llguidance.json": _sha256_file(root / SEEDED_FILES["llguidance"]),
        "reports/seeded_xgrammar.json": _sha256_file(root / SEEDED_FILES["xgrammar"]),
        "reports/witness_search.json": _sha256_file(root / WITNESS_PATH),
    }


def _scan_reports_for_absolute_paths(root: Path) -> list[str]:
    reports_dir = root / "reports"
    if not reports_dir.is_dir():
        return ["reports"]
    hits: set[str] = set()
    for path in sorted(reports_dir.rglob("*")):
        if not path.is_file() or path.suffix not in {".json", ".md"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in ABSOLUTE_PATH_PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                hits.add(f"{path.relative_to(root).as_posix()}:{line}")
    return sorted(hits)


def _evaluate_seeded(engine: str, data: Any | None, load_error: str | None) -> dict[str, Any]:
    observed: dict[str, Any] = {
        "engine": engine,
        "total_rows": 0,
        "detected_rows": 0,
        "error_rows": 0,
        "unique_ids": 0,
        "rows_missing_artifacts": 0,
        "report_total": None,
        "report_detected": None,
        "report_threshold": None,
        "report_passed": None,
    }
    issues: list[str] = []
    if load_error is not None or not isinstance(data, dict):
        issues.append(f"evidence {load_error or 'not an object'}")
        return _criterion(
            f"seeded_{engine}",
            f"Seeded defects detected >= {SEEDED_DETECTED_MIN}/{SEEDED_TOTAL} on {engine}",
            f"detected >= {SEEDED_DETECTED_MIN} of {SEEDED_TOTAL} rows; row/report consistency",
            observed,
            False,
            issues,
        )

    rows = data.get("results")
    if not isinstance(rows, list):
        issues.append("results is not a list")
        rows = []
    row_dicts = [row for row in rows if isinstance(row, dict)]
    if len(row_dicts) != len(rows):
        issues.append("non-object result row")

    detected_rows = [
        row for row in row_dicts if row.get("detected") is True and row.get("error") is None
    ]
    error_rows = [row for row in row_dicts if row.get("error") is not None]
    ids = [row.get("id") for row in row_dicts if isinstance(row.get("id"), str) and row.get("id")]

    missing_artifacts = 0
    for row in detected_rows:
        has_tokens = isinstance(row.get("token_count"), int) and row["token_count"] > 0
        has_min_tokens = (
            isinstance(row.get("minimized_token_count"), int)
            and row["minimized_token_count"] > 0
        )
        has_candidate = isinstance(row.get("candidate"), str) and bool(row.get("candidate"))
        has_min_candidate = isinstance(row.get("minimized_candidate"), str) and bool(
            row.get("minimized_candidate")
        )
        if not (has_tokens and has_min_tokens and has_candidate and has_min_candidate):
            missing_artifacts += 1

    observed.update(
        {
            "total_rows": len(rows),
            "detected_rows": len(detected_rows),
            "error_rows": len(error_rows),
            "unique_ids": len(set(ids)),
            "rows_missing_artifacts": missing_artifacts,
            "report_total": data.get("total"),
            "report_detected": data.get("detected"),
            "report_threshold": data.get("threshold"),
            "report_passed": data.get("passed"),
        }
    )

    if len(rows) != SEEDED_TOTAL:
        issues.append(f"total_rows {len(rows)} != {SEEDED_TOTAL}")
    if len(detected_rows) < SEEDED_DETECTED_MIN:
        issues.append(f"detected_rows {len(detected_rows)} < {SEEDED_DETECTED_MIN}")
    if len(error_rows) != 0:
        issues.append(f"error_rows={len(error_rows)}")
    if len(ids) != len(rows) or len(set(ids)) != len(rows):
        issues.append("row ids are missing or non-unique")
    if missing_artifacts:
        issues.append(f"detected rows missing replay artifacts={missing_artifacts}")
    if data.get("total") != len(rows):
        issues.append("report total disagrees with rows")
    if data.get("detected") != len(detected_rows):
        issues.append("report detected disagrees with recomputed rows")
    if data.get("threshold") != SEEDED_DETECTED_MIN:
        issues.append("report threshold disagrees with gate threshold")
    if data.get("passed") is not (len(detected_rows) >= SEEDED_DETECTED_MIN):
        issues.append("report passed flag disagrees with recomputed threshold")

    return _criterion(
        f"seeded_{engine}",
        f"Seeded defects detected >= {SEEDED_DETECTED_MIN}/{SEEDED_TOTAL} on {engine}",
        f"detected >= {SEEDED_DETECTED_MIN} of {SEEDED_TOTAL} rows; row/report consistency",
        observed,
        not issues,
        issues,
    )


def _evaluate_corpus(root: Path, manifest: Any | None, load_error: str | None) -> dict[str, Any]:
    files = _corpus_files(root)
    file_names = [path.name for path in files]
    observed: dict[str, Any] = {
        "schema_files": len(file_names),
        "manifest_count": None,
        "manifest_entries": 0,
        "manifest_matches_files": False,
        "missing_files": [],
        "extra_files": [],
        "invalid_schema_files": [],
    }
    issues: list[str] = []
    if load_error is not None or not isinstance(manifest, dict):
        issues.append(f"manifest {load_error or 'not an object'}")
        return _criterion(
            "corpus",
            f"Public regression corpus >= {CORPUS_MIN_SCHEMAS} schemas; manifest agrees",
            f"schema files >= {CORPUS_MIN_SCHEMAS}; manifest count/entries/files match",
            observed,
            False,
            issues,
        )

    entries = manifest.get("schemas")
    if not isinstance(entries, list):
        issues.append("manifest schemas is not a list")
        entries = []
    entry_files: list[str] = []
    malformed_entries = 0
    for entry in entries:
        if not isinstance(entry, dict):
            malformed_entries += 1
            continue
        name = entry.get("file")
        if not isinstance(name, str) or not name:
            malformed_entries += 1
            continue
        entry_files.append(name)
        if not isinstance(entry.get("category"), str) or not entry.get("category"):
            malformed_entries += 1
        if not isinstance(entry.get("title"), str) or not entry.get("title"):
            malformed_entries += 1

    missing_files = sorted(set(entry_files) - set(file_names))
    extra_files = sorted(set(file_names) - set(entry_files))
    invalid_schema_files: list[str] = []
    for path in files:
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            invalid_schema_files.append(path.name)
            continue
        if not isinstance(schema, dict):
            invalid_schema_files.append(path.name)

    matches = (
        not missing_files
        and not extra_files
        and len(entry_files) == len(file_names)
        and len(set(entry_files)) == len(entry_files)
    )
    observed.update(
        {
            "schema_files": len(file_names),
            "manifest_count": manifest.get("count"),
            "manifest_entries": len(entries),
            "manifest_matches_files": matches,
            "missing_files": missing_files,
            "extra_files": extra_files,
            "invalid_schema_files": invalid_schema_files,
        }
    )
    if len(file_names) < CORPUS_MIN_SCHEMAS:
        issues.append(f"schema_files {len(file_names)} < {CORPUS_MIN_SCHEMAS}")
    if manifest.get("count") != len(file_names):
        issues.append("manifest count disagrees with schema files")
    if len(entries) != len(file_names):
        issues.append("manifest entries disagree with schema files")
    if not matches:
        issues.append("manifest files disagree with schema files")
    if malformed_entries:
        issues.append(f"malformed manifest entries={malformed_entries}")
    if invalid_schema_files:
        issues.append(f"invalid schema files={len(invalid_schema_files)}")

    return _criterion(
        "corpus",
        f"Public regression corpus >= {CORPUS_MIN_SCHEMAS} schemas; manifest agrees",
        f"schema files >= {CORPUS_MIN_SCHEMAS}; manifest count/entries/files match",
        observed,
        not issues,
        issues,
    )


def _witness_has_replay_fields(witness: Any) -> bool:
    if not isinstance(witness, dict):
        return False
    for field in WITNESS_REPLAY_FIELDS:
        if field not in witness or witness[field] is None:
            return False
    if not isinstance(witness.get("file"), str) or not witness["file"]:
        return False
    if not isinstance(witness.get("label"), str) or not witness["label"]:
        return False
    if not isinstance(witness.get("candidate"), str) or not witness["candidate"]:
        return False
    token_ids = witness.get("token_ids")
    if not isinstance(token_ids, list) or not token_ids:
        return False
    if not all(isinstance(token, int) and not isinstance(token, bool) for token in token_ids):
        return False
    if not isinstance(witness.get("validation_error"), str) or not witness["validation_error"]:
        return False
    return True


def _evaluate_witness_engine(
    engine: str,
    data: Any | None,
    load_error: str | None,
    corpus_files: list[str],
) -> dict[str, Any]:
    observed: dict[str, Any] = {
        "engine": engine,
        "engine_version": None,
        "tokenizer": None,
        "corpus": None,
        "schemas_tested": None,
        "corpus_schemas": len(corpus_files),
        "candidates_tested": None,
        "stats": {},
        "witnesses_claimed": 0,
        "witness_status_count": 0,
        "accepted_invalid_witnesses": 0,
        "valid_rejected_examples": 0,
        "compile_errors": 0,
        "replay_missing": 0,
    }
    issues: list[str] = []
    description = (
        f"Real witness search on {engine}: >= {WITNESS_MIN_SCHEMAS} schemas, "
        f"{ACCEPTED_INVALID_MAX} accepted-invalid witnesses, honest status separation"
    )
    threshold = (
        f"schemas_tested >= {WITNESS_MIN_SCHEMAS} and == corpus schemas; "
        f"accepted_invalid_witnesses <= {ACCEPTED_INVALID_MAX}; stat sums/fields consistent"
    )
    if load_error is not None or not isinstance(data, dict):
        issues.append(f"witness search evidence {load_error or 'not an object'}")
        return _criterion(
            f"witness_search_{engine}", description, threshold, observed, False, issues
        )

    entry = data.get(engine)
    if not isinstance(entry, dict):
        issues.append(f"missing engine entry {engine}")
        return _criterion(
            f"witness_search_{engine}", description, threshold, observed, False, issues
        )

    stats_raw = entry.get("stats")
    stats: dict[str, int] = {}
    if not isinstance(stats_raw, dict):
        issues.append("stats is not an object")
    else:
        for key, value in stats_raw.items():
            if key not in ALLOWED_STATUSES:
                issues.append(f"unknown status {key!r}")
                continue
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                issues.append(f"non-integer status count {key!r}")
                continue
            stats[key] = value

    witnesses = entry.get("witnesses")
    if not isinstance(witnesses, list):
        issues.append("witnesses is not a list")
        witnesses = []
    valid_rejected_examples = entry.get("valid_rejected_examples")
    if not isinstance(valid_rejected_examples, list):
        issues.append("valid_rejected_examples is not a list")
        valid_rejected_examples = []
    compile_errors = entry.get("compile_errors")
    if not isinstance(compile_errors, list):
        issues.append("compile_errors is not a list")
        compile_errors = []

    replay_missing = sum(1 for witness in witnesses if not _witness_has_replay_fields(witness))
    known_corpus_files = set(corpus_files)
    for witness in witnesses:
        if isinstance(witness, dict) and witness.get("file") not in known_corpus_files:
            issues.append("witness references unknown corpus file")
    for example in valid_rejected_examples:
        if isinstance(example, dict) and example.get("file") not in known_corpus_files:
            issues.append("valid_rejected example references unknown corpus file")

    schemas_tested = entry.get("schemas_tested")
    candidates_tested = entry.get("candidates_tested")
    corpus_label = entry.get("corpus")
    witness_status_count = stats.get("witness", 0)
    if "witness" not in stats and witnesses:
        issues.append("witness result rows missing from stats")
    if len(witnesses) != witness_status_count:
        issues.append("witness list length disagrees with stats['witness']")
    if stats.get("witness", 0) != 0:
        issues.append(f"witness status count={stats.get('witness')}")
    if len(witnesses) != 0:
        issues.append(f"accepted-invalid witnesses={len(witnesses)}")
    if replay_missing:
        issues.append(f"witness entries missing replayable artifacts={replay_missing}")
    if entry.get("engine") != engine:
        issues.append("engine field mismatch")
    if not isinstance(entry.get("engine_version"), str) or not entry.get("engine_version"):
        issues.append("engine_version missing")
    if entry.get("tokenizer") != TOKENIZER_LABEL:
        issues.append(f"tokenizer {entry.get('tokenizer')!r} != {TOKENIZER_LABEL!r}")
    corpus_safe = (
        isinstance(corpus_label, str)
        and bool(corpus_label)
        and not Path(corpus_label).is_absolute()
        and not corpus_label.startswith("~")
        and ".." not in Path(corpus_label).parts
    )
    if not corpus_safe:
        issues.append("corpus path is not a safe relative path")
    elif corpus_label != EXPECTED_CORPUS_LABEL:
        issues.append(f"corpus path {corpus_label!r} != {EXPECTED_CORPUS_LABEL!r}")
    observed_corpus = corpus_label if corpus_safe else None
    if not isinstance(schemas_tested, int) or isinstance(schemas_tested, bool):
        issues.append("schemas_tested is not an integer")
        schemas_tested = None
    else:
        if schemas_tested < WITNESS_MIN_SCHEMAS:
            issues.append(f"schemas_tested {schemas_tested} < {WITNESS_MIN_SCHEMAS}")
        if schemas_tested != len(corpus_files):
            issues.append("schemas_tested disagrees with corpus schema count")
    if not isinstance(candidates_tested, int) or isinstance(candidates_tested, bool):
        issues.append("candidates_tested is not an integer")
        candidates_tested = None
    else:
        if candidates_tested <= 0:
            issues.append("candidates_tested must be positive")
        if schemas_tested is not None and candidates_tested < schemas_tested:
            issues.append("candidates_tested < schemas_tested")
        if isinstance(stats_raw, dict) and sum(stats.values()) != candidates_tested:
            issues.append("status stats sum disagrees with candidates_tested")
    if stats.get("compile_error", 0) != 0 or len(compile_errors) != 0:
        issues.append("compile errors present")
    if stats.get("valid_rejected", 0) < len(valid_rejected_examples):
        issues.append("more valid_rejected examples than valid_rejected results")

    observed.update(
        {
            "engine": entry.get("engine"),
            "engine_version": entry.get("engine_version"),
            "tokenizer": entry.get("tokenizer"),
            "corpus": observed_corpus,
            "schemas_tested": schemas_tested,
            "candidates_tested": candidates_tested,
            "stats": dict(sorted(stats.items())),
            "witnesses_claimed": len(witnesses),
            "witness_status_count": witness_status_count,
            "accepted_invalid_witnesses": len(witnesses),
            "valid_rejected_examples": len(valid_rejected_examples),
            "compile_errors": len(compile_errors),
            "replay_missing": replay_missing,
        }
    )
    return _criterion(
        f"witness_search_{engine}", description, threshold, observed, not issues, issues
    )


def _criterion(
    criterion_id: str,
    description: str,
    threshold: str,
    observed: dict[str, Any],
    passed: bool,
    issues: list[str],
) -> dict[str, Any]:
    return {
        "id": criterion_id,
        "description": description,
        "threshold": threshold,
        "observed": observed,
        "passed": bool(passed),
        "issues": issues,
    }


def build_report(root: Path = ROOT) -> dict[str, Any]:
    """Recompute the gate from evidence files under ``root``; never raises on bad data."""
    root = Path(root)
    seeded_data: dict[str, Any | None] = {}
    seeded_errors: dict[str, str | None] = {}
    for engine, rel in SEEDED_FILES.items():
        data, error = _read_json(root, rel)
        seeded_data[engine] = data
        seeded_errors[engine] = error

    manifest, manifest_error = _read_json(root, MANIFEST_PATH)
    witness_data, witness_error = _read_json(root, WITNESS_PATH)
    corpus_files = [path.name for path in _corpus_files(root)]
    hashes = _evidence_hashes(root)

    seeded_criteria = [
        _evaluate_seeded(engine, seeded_data[engine], seeded_errors[engine])
        for engine in ("xgrammar", "llguidance")
    ]
    corpus_criterion = _evaluate_corpus(root, manifest, manifest_error)
    witness_criteria = [
        _evaluate_witness_engine(engine, witness_data, witness_error, corpus_files)
        for engine in ("xgrammar", "llguidance")
    ]

    required_presence = {
        "corpus": bool(corpus_files),
        "corpus/manifest.json": hashes["corpus/manifest.json"] is not None,
        "reports/findings.md": hashes["reports/findings.md"] is not None,
        "reports/seeded_llguidance.json": hashes["reports/seeded_llguidance.json"] is not None,
        "reports/seeded_xgrammar.json": hashes["reports/seeded_xgrammar.json"] is not None,
        "reports/witness_search.json": hashes["reports/witness_search.json"] is not None,
    }
    missing_or_invalid = []
    for engine, rel in SEEDED_FILES.items():
        if seeded_errors[engine] is not None:
            missing_or_invalid.append(f"{rel.as_posix()}: {seeded_errors[engine]}")
    if manifest_error is not None:
        missing_or_invalid.append(f"{MANIFEST_PATH.as_posix()}: {manifest_error}")
    if witness_error is not None:
        missing_or_invalid.append(f"{WITNESS_PATH.as_posix()}: {witness_error}")
    for key, label in (("corpus", "corpus/schemas"), ("reports/findings.md", "reports/findings.md")):
        if not required_presence[key]:
            missing_or_invalid.append(f"{label}: missing")
    absolute_path_hits = _scan_reports_for_absolute_paths(root)
    if absolute_path_hits:
        missing_or_invalid.append("reports contain absolute paths")

    integrity_observed = {
        "required_presence": dict(sorted(required_presence.items())),
        "missing_or_invalid": missing_or_invalid,
        "absolute_path_hits": absolute_path_hits,
    }
    integrity_issues = list(missing_or_invalid)
    if absolute_path_hits:
        integrity_issues.append(f"absolute_path_hits={len(absolute_path_hits)}")
    integrity_criterion = _criterion(
        "evidence_integrity",
        "Required evidence present, parseable, and reports are path-free",
        "no missing/corrupt evidence; no machine-specific absolute paths in reports",
        integrity_observed,
        not integrity_issues,
        integrity_issues,
    )

    criteria = [*seeded_criteria, corpus_criterion, *witness_criteria, integrity_criterion]
    seeded_by_engine = {item["id"].removeprefix("seeded_"): item for item in seeded_criteria}
    witness_by_engine = {
        item["id"].removeprefix("witness_search_"): item for item in witness_criteria
    }

    seeded_kill_hits: list[str] = []
    for engine, criterion in seeded_by_engine.items():
        observed = criterion["observed"]
        if (
            observed["total_rows"] != SEEDED_TOTAL
            or observed["detected_rows"] < SEEDED_DETECTED_MIN
            or not criterion["passed"]
        ):
            seeded_kill_hits.append(
                f"{engine}: detected={observed['detected_rows']}/{observed['total_rows']}"
            )
    kills = [
        {
            "id": "seeded_engine_below_threshold",
            "description": (
                f"Any engine detects < {SEEDED_DETECTED_MIN}/{SEEDED_TOTAL} seeded defects "
                "or seeded rows are missing/inconsistent"
            ),
            "triggered": bool(seeded_kill_hits),
            "detail": seeded_kill_hits,
        },
        {
            "id": "corpus_below_threshold_or_manifest_mismatch",
            "description": (
                f"Corpus has < {CORPUS_MIN_SCHEMAS} schemas or manifest disagrees with files"
            ),
            "triggered": not corpus_criterion["passed"],
            "detail": corpus_criterion["issues"],
        },
        {
            "id": "witness_coverage_shortfall",
            "description": (
                f"Witness search covers < {WITNESS_MIN_SCHEMAS} schemas, disagrees with corpus "
                "count, or has missing/corrupt results"
            ),
            "triggered": any(
                not criterion["passed"]
                or criterion["observed"]["schemas_tested"] is None
                or criterion["observed"]["schemas_tested"] < WITNESS_MIN_SCHEMAS
                or criterion["observed"]["schemas_tested"]
                != criterion["observed"]["corpus_schemas"]
                for criterion in witness_by_engine.values()
            ),
            "detail": [
                f"{engine}: schemas_tested={criterion['observed']['schemas_tested']}"
                for engine, criterion in witness_by_engine.items()
                if not criterion["passed"]
            ],
        },
        {
            "id": "unreplayable_witness_claim",
            "description": "A claimed witness lacks replayable schema/token/validation fields",
            "triggered": any(
                criterion["observed"]["replay_missing"] > 0
                for criterion in witness_by_engine.values()
            ),
            "detail": [
                f"{engine}: replay_missing={criterion['observed']['replay_missing']}"
                for engine, criterion in witness_by_engine.items()
                if criterion["observed"]["replay_missing"] > 0
            ],
        },
        {
            "id": "accepted_invalid_witness_present",
            "description": f"More than {ACCEPTED_INVALID_MAX} accepted-invalid witnesses claimed",
            "triggered": any(
                criterion["observed"]["accepted_invalid_witnesses"] > ACCEPTED_INVALID_MAX
                for criterion in witness_by_engine.values()
            ),
            "detail": [
                f"{engine}: accepted_invalid={criterion['observed']['accepted_invalid_witnesses']}"
                for engine, criterion in witness_by_engine.items()
                if criterion["observed"]["accepted_invalid_witnesses"] > ACCEPTED_INVALID_MAX
            ],
        },
        {
            "id": "machine_absolute_path_in_reports",
            "description": "Reports contain machine-specific absolute paths",
            "triggered": bool(absolute_path_hits),
            "detail": absolute_path_hits,
        },
        {
            "id": "required_evidence_missing_or_corrupt",
            "description": "Required evidence file is missing, unreadable, or invalid JSON",
            "triggered": any(
                error is not None
                for error in [
                    *seeded_errors.values(),
                    manifest_error,
                    witness_error,
                ]
            )
            or not required_presence["corpus"]
            or not required_presence["reports/findings.md"],
            "detail": missing_or_invalid,
        },
    ]

    unsupported_counts = {
        engine: witness_by_engine[engine]["observed"]["stats"].get("unsupported", 0)
        for engine in ("xgrammar", "llguidance")
    }
    acceptance_counts = {
        engine: witness_by_engine[engine]["observed"]["stats"].get("pass", 0)
        for engine in ("xgrammar", "llguidance")
    }
    flags = {
        "negative_result_is_not_correctness_proof": True,
        "seeded_defects_are_synthetic_not_engine_bugs": True,
        "accepted_invalid_witnesses_claimed": sum(
            witness_by_engine[engine]["observed"]["accepted_invalid_witnesses"]
            for engine in ("xgrammar", "llguidance")
        ),
        "pass_results_by_engine": acceptance_counts,
        "unsupported_results_by_engine": unsupported_counts,
        "prior_art_overlap_documented": (root / "docs" / "prior-art.md").is_file(),
    }

    gate_passed = all(item["passed"] for item in criteria) and not any(
        item["triggered"] for item in kills
    )
    return {
        "schema_version": 1,
        "gate": "schema-witness-v0.1.0",
        "gate_passed": gate_passed,
        "thresholds": {
            "seeded_total": SEEDED_TOTAL,
            "seeded_detected_min": SEEDED_DETECTED_MIN,
            "corpus_min_schemas": CORPUS_MIN_SCHEMAS,
            "witness_search_min_schemas": WITNESS_MIN_SCHEMAS,
            "accepted_invalid_witnesses_max": ACCEPTED_INVALID_MAX,
        },
        "criteria": criteria,
        "kills": kills,
        "flags": flags,
        "evidence_hashes": hashes,
    }


def _render(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_report(root: Path = ROOT, report: dict[str, Any] | None = None) -> dict[str, Any]:
    root = Path(root)
    report = report if report is not None else build_report(root)
    path = root / GATE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_render(report), encoding="utf-8")
    return report


def check_fresh(root: Path = ROOT) -> tuple[bool, str]:
    root = Path(root)
    path = root / GATE_PATH
    if not path.is_file():
        return False, f"{GATE_PATH.as_posix()} missing; run check_gate.py"
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, f"{GATE_PATH.as_posix()} invalid: {type(exc).__name__}"
    current = build_report(root)
    if stored != current:
        return False, f"{GATE_PATH.as_posix()} is stale or tampered; rerun check_gate.py"
    if current.get("gate_passed") is not True:
        failed = [
            item["id"] for item in current["criteria"] if not item["passed"]
        ] + [item["id"] for item in current["kills"] if item["triggered"]]
        return False, f"gate failed: {', '.join(failed)}"
    return True, "gate fresh and passed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="schema-witness local release gate")
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify reports/gate.json is fresh and passing without writing",
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()

    if args.check:
        ok, message = check_fresh(root)
        print(message)
        return 0 if ok else 1

    report = write_report(root)
    failed = [item["id"] for item in report["criteria"] if not item["passed"]]
    triggered = [item["id"] for item in report["kills"] if item["triggered"]]
    print(f"gate_passed={str(report['gate_passed']).lower()}")
    print(f"wrote {GATE_PATH.as_posix()} under {root.name}")
    if failed:
        print(f"failed criteria: {', '.join(failed)}")
    if triggered:
        print(f"triggered kills: {', '.join(triggered)}")
    return 0 if report["gate_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
