"""Gate 3 - realism benchmarks on the whole raw sample built from every spec (definitions: datagen/realism.yaml)."""
import pytest

from datagen.build import build
from datagen.realism import evaluate, report


@pytest.fixture(scope="module")
def results():
    cfg, *_ = build(None, quiet=True)
    return evaluate(cfg)


def test_no_benchmark_fails(results):
    failed = [r for r in results if r.status == "fail"]
    assert not failed, "\n" + report(failed)


def test_core_rhythm_benchmarks_have_enough_data(results):
    core = {"weekend_order_share", "night_order_share", "evening_order_share", "night_visit_share", "evening_visit_share"}
    thin = [r.metric for r in results if r.metric in core and r.status == "insufficient"]
    assert not thin, f"too little data to judge: {thin}"


def test_gate_can_fail(results, tmp_path):
    """A benchmark whose expected range excludes the data must fail (weekend share cannot be 60-90%)."""
    spec = tmp_path / "realism.yaml"
    spec.write_text("benchmarks:\n  - {id: X01, metric: weekend_order_share, kind: proportion, expect: [0.6, 0.9], min_n: 30, why: test}\n")
    assert [r.status for r in evaluate(spec_path=spec)] == ["fail"]
