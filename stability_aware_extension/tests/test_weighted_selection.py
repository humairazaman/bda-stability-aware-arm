"""Contract tests for the discovery-size-weighted mean sensitivity."""

import pytest

from stability_aware_extension.weighted_selection import (
    WeightedSelectionError,
    apply_weighted_stability,
    weighted_discovery_mean,
)


def test_discovery_size_weighted_mean_uses_region_transaction_counts():
    assert weighted_discovery_mean([0.5, 0.7], [100, 300]) == pytest.approx(0.65)


def test_equal_region_sizes_match_the_unweighted_mean():
    assert weighted_discovery_mean([0.4, 0.8], [500, 500]) == pytest.approx(0.6)


def test_undefined_regional_confidence_produces_undefined_weighted_mean():
    assert weighted_discovery_mean([0.4, None], [100, 300]) is None


@pytest.mark.parametrize(
    ("confidences", "regional_n"),
    [([0.5], [10, 20]), ([0.5, 0.6], [10, 0]), ([float("nan"), 0.6], [10, 20])],
)
def test_invalid_weight_vectors_or_confidences_are_rejected(confidences, regional_n):
    with pytest.raises(WeightedSelectionError):
        weighted_discovery_mean(confidences, regional_n)


def test_weighted_stability_score_subtracts_lambda_times_confidence_range():
    candidate = {
        "regional_n": "[100, 300]",
        "regional_confidence": "[0.5, 0.7]",
        "confidence_range": 0.2,
        "stability_score": 0.5,
    }
    result = apply_weighted_stability(candidate, 0.5)
    assert result["weighted_mean_discovery_confidence"] == pytest.approx(0.65)
    assert result["stability_score"] == pytest.approx(0.55)
    assert candidate["stability_score"] == 0.5
