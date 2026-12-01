"""Small deterministic tests for regional association metric contracts."""

import pytest

from stability_aware_extension.regional_metrics import (
    RegionalMetricsError,
    candidate_batch_size,
    metric_values,
)


def test_exact_support_confidence_lift_and_coverage():
    assert metric_values(100, 20, 25, 10) == {
        "antecedent_coverage": 0.2,
        "support": 0.1,
        "confidence": 0.5,
        "lift": 2.0,
    }


def test_zero_denominators_are_explicitly_undefined():
    result = metric_values(100, 0, 25, 0)
    assert result["confidence"] is None
    assert result["lift"] is None
    assert result["support"] == 0.0


def test_zero_consequent_marginal_keeps_zero_confidence_and_undefined_lift():
    result = metric_values(100, 10, 0, 0)
    assert result["confidence"] == 0.0
    assert result["lift"] is None


@pytest.mark.parametrize("counts", [(100, 20, 25, 21), (100, 90, 80, 0), (10, -1, 2, 0)])
def test_invalid_contingency_tables_are_rejected(counts):
    with pytest.raises(RegionalMetricsError):
        metric_values(*counts)


def test_candidate_batches_respect_pair_budget():
    assert candidate_batch_size(250, 2_000_000, 8_252) == 242
    assert candidate_batch_size(250, 2_000_000, 5_544) == 250
    with pytest.raises(RegionalMetricsError):
        candidate_batch_size(0, 100, 10)
    with pytest.raises(RegionalMetricsError, match="one candidate"):
        candidate_batch_size(10, 5, 10)
