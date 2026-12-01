import pytest

from stability_aware_extension.matched_temporal import (
    MatchedTemporalError,
    classify_temporal,
    combine_axes,
    evidence_metrics,
    in_date_window,
    month_window_match,
    quadrant_counts,
    validate_locked_fold,
)


def test_date_window_is_inclusive_and_year_specific():
    assert in_date_window("2025-01-01", "2025-01-01", "2025-10-31")
    assert in_date_window("2025-10-31", "2025-01-01", "2025-10-31")
    assert not in_date_window("2025-11-01", "2025-01-01", "2025-10-31")
    assert not in_date_window("2026-01-01", "2025-01-01", "2025-10-31")


def test_month_coverage_requires_all_periods_to_match():
    expected = set(range(1, 11))
    assert month_window_match({"2025": expected, "2026": expected.copy()}, expected)
    assert not month_window_match({"2025": expected, "2026": set(range(1, 10))}, expected)
    assert not month_window_match({}, expected)


def test_frozen_lock_requires_four_unique_equal_k_method_lists():
    fold = {
        "four_method_selected_rule_ids": {
            "stability": ["a", "b"],
            "pooled_confidence": ["c", "d"],
            "confidence_filter_support": ["e", "f"],
            "lift": ["g", "h"],
        },
        "summary": {"k_eff_four_methods": 2},
    }
    assert validate_locked_fold(fold) == fold["four_method_selected_rule_ids"]
    fold["four_method_selected_rule_ids"]["stability"] = ["a", "a"]
    with pytest.raises(MatchedTemporalError, match="lock size or rule ID uniqueness"):
        validate_locked_fold(fold)


def test_evidence_metrics_and_temporal_stability_classification():
    floor = {
        "min_antecedent_count": 20,
        "min_joint_count": 5,
        "min_support_numerator": 2,
        "min_support_denominator": 1000,
    }
    metrics = evidence_metrics(1000, 100, 200, 40, floor)
    assert metrics["support"] == pytest.approx(0.04)
    assert metrics["confidence"] == pytest.approx(0.4)
    assert metrics["lift"] == pytest.approx(2.0)
    stable = classify_temporal(
        {"historical": metrics, "2025": metrics, "2026": metrics}, 0.1
    )
    assert stable["state"] == "STABLE"
    assert combine_axes("STABLE", stable["state"]) == (
        "REGIONALLY_STABLE_TEMPORALLY_STABLE",
        "CLASSIFIED",
    )


def test_quadrant_and_insufficient_evidence_classification():
    assert combine_axes("UNSTABLE", "UNSTABLE") == (
        "REGIONALLY_UNSTABLE_TEMPORALLY_UNSTABLE",
        "CLASSIFIED",
    )
    assert combine_axes("STABLE", "INSUFFICIENT_EVIDENCE") == (
        None,
        "INSUFFICIENT_EVIDENCE",
    )
    counts = quadrant_counts(
        [
            {"quadrant": "REGIONALLY_STABLE_TEMPORALLY_STABLE"},
            {"quadrant": "REGIONALLY_UNSTABLE_TEMPORALLY_STABLE"},
            {"quadrant": None},
            {},
        ]
    )
    assert counts["REGIONALLY_STABLE_TEMPORALLY_STABLE"] == 1
    assert counts["REGIONALLY_UNSTABLE_TEMPORALLY_STABLE"] == 1
    assert counts["INSUFFICIENT_EVIDENCE"] == 2


def test_sparse_period_forces_insufficient_temporal_state():
    enough = {
        "n": 1000,
        "antecedent_count": 100,
        "consequent_count": 200,
        "joint_count": 40,
        "confidence": 0.4,
        "lift": 2.0,
        "evidence_qualified": True,
        "evaluable": True,
        "evaluation_status": "RETAINED",
    }
    sparse = dict(enough, evidence_qualified=False, evaluation_status="BELOW_EVIDENCE_FLOOR")
    result = classify_temporal(
        {"historical": enough, "2025": enough, "2026": sparse}, 0.1
    )
    assert result["state"] == "INSUFFICIENT_EVIDENCE"
