import pytest

from stability_aware_extension.sensitivity_campaign import (
    CampaignError,
    aggregate_retention,
    retention_rows,
)


def _summary_rows():
    rows = []
    for fold in ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"):
        for method in (
            "stability",
            "pooled_confidence",
            "pooled_lift",
            "confidence_filter_support",
        ):
            rows.append({
                "method": f"four_method:{method}",
                "holdout_region": fold,
                "k_eff_denominator": "2",
                "selected_count": "2",
                "retained_count": "1",
                "retention_fraction_of_k_eff": "0.5",
                "evaluable_count": "2",
                "support_floor_qualified_count": "1",
                "predictive_antecedent_coverage": "0.25",
                "status": "PASS",
            })
    return rows


def test_retention_rows_requires_complete_three_fold_four_method_grid():
    rows = retention_rows("weighted", "Weighted mean", _summary_rows(), "K=25")
    assert len(rows) == 12
    assert {row["holdout_region"] for row in rows} == {
        "BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"
    }
    assert {row["method"] for row in rows} == {
        "stability", "pooled_confidence", "pooled_lift", "confidence_filter_support"
    }


def test_retention_rows_rejects_incomplete_or_invalid_denominators():
    with pytest.raises(CampaignError, match="Incomplete method-by-fold"):
        retention_rows("weighted", "Weighted mean", _summary_rows()[:-1], "K=25")
    rows = _summary_rows()
    rows[0]["k_eff_denominator"] = "0"
    with pytest.raises(CampaignError, match="Invalid selection/evaluation denominator"):
        retention_rows("weighted", "Weighted mean", rows, "K=25")


def test_aggregate_retention_uses_descriptive_equal_fold_mean():
    rows = retention_rows("weighted", "Weighted mean", _summary_rows(), "K=25")
    rows[0]["retained_count"] = 2
    rows[0]["retention_fraction"] = 1.0
    summary = aggregate_retention(rows)
    stability = next(row for row in summary if row["method"] == "stability")
    assert stability["fold_count"] == 3
    assert stability["mean_retention_fraction"] == pytest.approx(2 / 3)
    assert stability["interpretation"] == "descriptive equal-fold mean; no inferential claim"


def test_aggregate_retention_rejects_missing_fold():
    rows = retention_rows("weighted", "Weighted mean", _summary_rows(), "K=25")
    with pytest.raises(CampaignError, match="Expected three distinct geographic fold values"):
        aggregate_retention(rows[:-1])
