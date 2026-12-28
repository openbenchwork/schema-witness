import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "check_gate", ROOT / "experiments" / "check_gate.py"
)
assert _SPEC is not None and _SPEC.loader is not None
check_gate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_gate)


@pytest.fixture
def gate_root(tmp_path):
    for name in ("reports", "corpus"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / "docs", tmp_path / "docs")
    return tmp_path


def _criterion(report, criterion_id):
    return next(item for item in report["criteria"] if item["id"] == criterion_id)


def _kill(report, kill_id):
    return next(item for item in report["kills"] if item["id"] == kill_id)


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def test_checked_in_gate_is_fresh_and_passes():
    report = check_gate.build_report(ROOT)
    assert report["gate_passed"] is True
    assert all(item["passed"] for item in report["criteria"])
    assert not any(item["triggered"] for item in report["kills"])
    stored = _read(ROOT / "reports" / "gate.json")
    assert stored == report
    ok, message = check_gate.check_fresh(ROOT)
    assert ok, message

    seeded_x = _criterion(report, "seeded_xgrammar")["observed"]
    seeded_l = _criterion(report, "seeded_llguidance")["observed"]
    assert seeded_x["detected_rows"] >= 19
    assert seeded_l["detected_rows"] >= 19
    corpus = _criterion(report, "corpus")["observed"]
    assert corpus["schema_files"] >= 100
    assert corpus["manifest_matches_files"] is True
    for engine in ("xgrammar", "llguidance"):
        witness = _criterion(report, f"witness_search_{engine}")["observed"]
        assert witness["schemas_tested"] >= 100
        assert witness["accepted_invalid_witnesses"] == 0
        assert witness["corpus"] == "corpus/schemas"
    for digest in report["evidence_hashes"].values():
        assert isinstance(digest, str) and len(digest) == 64


def test_freshness_detects_tampered_witness_report(gate_root):
    check_gate.write_report(gate_root)
    ok, message = check_gate.check_fresh(gate_root)
    assert ok, message

    path = gate_root / "reports" / "witness_search.json"
    data = _read(path)
    data["xgrammar"]["schemas_tested"] = 99
    _write(path, data)

    ok, message = check_gate.check_fresh(gate_root)
    assert not ok
    assert "stale or tampered" in message
    fresh = check_gate.build_report(gate_root)
    assert fresh["gate_passed"] is False
    assert _criterion(fresh, "witness_search_xgrammar")["passed"] is False
    assert _kill(fresh, "witness_coverage_shortfall")["triggered"] is True


def test_freshness_detects_tampered_gate_report(gate_root):
    check_gate.write_report(gate_root)
    path = gate_root / "reports" / "gate.json"
    data = _read(path)
    data["criteria"][0]["observed"]["detected_rows"] = 99
    _write(path, data)

    ok, message = check_gate.check_fresh(gate_root)
    assert not ok
    assert "stale or tampered" in message


def test_seeded_tamper_below_threshold_fails_gate(gate_root):
    path = gate_root / "reports" / "seeded_xgrammar.json"
    data = _read(path)
    changed = 0
    for row in data["results"]:
        if row["detected"] and changed < 2:
            row["detected"] = False
            changed += 1
    _write(path, data)

    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    criterion = _criterion(report, "seeded_xgrammar")
    assert criterion["passed"] is False
    assert criterion["observed"]["detected_rows"] == 18
    assert _kill(report, "seeded_engine_below_threshold")["triggered"] is True

    check_gate.write_report(gate_root, report)
    ok, message = check_gate.check_fresh(gate_root)
    assert not ok
    assert "gate failed" in message


@pytest.mark.parametrize(
    "missing",
    [
        "reports/seeded_llguidance.json",
        "reports/witness_search.json",
        "corpus/manifest.json",
        "reports/findings.md",
    ],
)
def test_missing_evidence_fails_closed(gate_root, missing):
    (gate_root / missing).unlink()

    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    assert _kill(report, "required_evidence_missing_or_corrupt")["triggered"] is True
    assert report["evidence_hashes"][missing] is None
    check_gate.write_report(gate_root, report)
    ok, _ = check_gate.check_fresh(gate_root)
    assert not ok


def test_corrupt_evidence_fails_closed(gate_root):
    path = gate_root / "reports" / "seeded_xgrammar.json"
    path.write_text("{not json", encoding="utf-8")

    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    criterion = _criterion(report, "seeded_xgrammar")
    assert criterion["passed"] is False
    assert any("JSONDecodeError" in issue for issue in criterion["issues"])
    assert _kill(report, "required_evidence_missing_or_corrupt")["triggered"] is True


def test_missing_gate_json_fails_check(gate_root):
    (gate_root / "reports" / "gate.json").unlink()
    ok, message = check_gate.check_fresh(gate_root)
    assert not ok
    assert "missing" in message


def test_corpus_shortfall_and_manifest_mismatch_fail_gate(gate_root):
    (gate_root / "corpus" / "schemas" / "100_job_10.json").unlink()
    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    criterion = _criterion(report, "corpus")
    assert criterion["passed"] is False
    assert criterion["observed"]["schema_files"] == 99
    assert criterion["observed"]["manifest_matches_files"] is False
    assert _kill(report, "corpus_below_threshold_or_manifest_mismatch")["triggered"] is True


def test_absolute_path_in_reports_triggers_kill_without_echoing_path(gate_root):
    path = gate_root / "reports" / "witness_search.json"
    data = _read(path)
    data["xgrammar"]["corpus"] = "/home/example/corpus/schemas"
    _write(path, data)

    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    assert _kill(report, "machine_absolute_path_in_reports")["triggered"] is True
    assert _criterion(report, "evidence_integrity")["passed"] is False
    assert _criterion(report, "witness_search_xgrammar")["observed"]["corpus"] is None
    assert "/home/example" not in json.dumps(report)


def test_unreplayable_witness_claim_triggers_kill(gate_root):
    path = gate_root / "reports" / "witness_search.json"
    data = _read(path)
    data["xgrammar"]["stats"]["witness"] = 1
    data["xgrammar"]["witnesses"] = [{"file": "001_order_1.json"}]
    _write(path, data)

    report = check_gate.build_report(gate_root)
    assert report["gate_passed"] is False
    assert _kill(report, "unreplayable_witness_claim")["triggered"] is True
    assert _criterion(report, "witness_search_xgrammar")["observed"]["replay_missing"] == 1
    assert _criterion(report, "witness_search_xgrammar")["observed"][
        "accepted_invalid_witnesses"
    ] == 1
