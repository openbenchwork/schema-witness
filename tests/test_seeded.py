import pytest

from schema_witness.seeded import run_seeded_benchmark

pytestmark = pytest.mark.network


def test_seeded_defect_benchmark_meets_threshold():
    report = run_seeded_benchmark(max_candidates=300)
    missed = [result for result in report["results"] if not result["detected"]]
    errors = [result for result in report["results"] if result["error"]]
    assert report["total"] == 20
    assert not errors, errors
    assert report["detected"] >= 19, missed
    assert report["passed"] is True
