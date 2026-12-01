"""Synthetic contract tests for discovery-only rule ranking and selection."""

import pytest

from stability_aware_extension.selection import SelectionError, pool_rule, rank_and_select


def region_row(region, n, a, y, j, rule_id="rule-1"):
    return {
        "fold_id": "holdout_x",
        "rule_id": rule_id,
        "antecedent": '["ROAD_RUR"]',
        "consequent": '["SEVERITY_FATAL"]',
        "severity_label": "FATAL",
        "source_id": "source-test",
        "step11_artifact_id": "artifact-test",
        "region": region,
        "n_region": str(n),
        "antecedent_count": str(a),
        "consequent_count": str(y),
        "joint_count": str(j),
        "antecedent_coverage": str(a / n),
        "support": str(j / n),
        "confidence": "null" if not a else str(j / a),
        "lift": "null" if not a or not y else str(j * n / (a * y)),
    }


FLOOR = {
    "min_antecedent_count": 20,
    "min_joint_count": 5,
    "min_support_numerator": 2,
    "min_support_denominator": 1000,
}


def test_pooled_counts_and_stability_score_use_discovery_regions():
    rows = [region_row("A", 1000, 100, 100, 20), region_row("B", 1000, 100, 80, 10)]
    pooled = pool_rule(rows, 0.5, FLOOR)
    assert pooled["pooled_joint_count"] == 30
    assert pooled["pooled_confidence"] == 0.15
    assert pooled["confidence_range"] == 0.1
    assert pooled["stability_score"] == pytest.approx(0.1)
    assert pooled["primary_eligible"] is True


def test_primary_pool_requires_evidence_and_lift_above_one_in_both_regions():
    rows = [region_row("A", 1000, 100, 500, 20), region_row("B", 1000, 100, 500, 10)]
    pooled = pool_rule(rows, 0.5, FLOOR)
    assert pooled["primary_eligible"] is False
    assert "regional_lift_not_above_one_or_undefined" in pooled["exclusion_reason"]


def test_exactly_two_region_rows_are_required():
    rows = [region_row("A", 1000, 100, 100, 20)]
    with pytest.raises(SelectionError, match="exactly one row"):
        pool_rule(rows, 0.5, FLOOR)


def test_four_method_budget_and_three_ranker_budget_are_reported_separately():
    candidates = []
    for index in range(5):
        candidates.append({
            "rule_id": f"r{index}",
            "primary_eligible": True,
            "stability_score": 0.9 - index * 0.1,
            "regional_lift": "[1.2,1.3]",
            "pooled_support": 0.1,
            "pooled_confidence": 0.5,
            "pooled_lift": 1.1,
        })
    candidates[0]["pooled_confidence"] = 0.3
    _, selection = rank_and_select(candidates, 4, 0.4)
    summary = selection["summary"]
    assert summary["availability"]["confidence_filter_support"] == 4
    assert summary["k_eff_four_methods"] == 4
    assert summary["k_eff_three_rankers"] == 4
    assert len(selection["four_method_selected_rule_ids"]["pooled_confidence"]) == 4


def test_zero_shared_budget_is_marked_infeasible():
    _, selection = rank_and_select([], 25, 0.4)
    assert selection["summary"]["k_eff_four_methods"] == 0
    assert selection["summary"]["four_method_comparison_feasible"] is False


def test_baseline_ties_end_with_ascending_rule_id():
    rows = []
    for rule_id in ("z", "a"):
        rows.append({
            "rule_id": rule_id,
            "primary_eligible": True,
            "stability_score": 0.5,
            "regional_lift": "[1.2,1.2]",
            "pooled_support": 0.1,
            "pooled_confidence": 0.5,
            "pooled_lift": 1.2,
        })
    _, selection = rank_and_select(rows, 1, 0.4)
    assert selection["four_method_selected_rule_ids"]["pooled_confidence"] == ["a"]
