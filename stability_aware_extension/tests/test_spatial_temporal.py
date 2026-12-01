import pytest

from stability_aware_extension.spatial_temporal import SpatialTemporalError, assemble_spatial_rows, classify_spatial, temporal_axis_decision


POLICY = {
    "regions_required": 3,
    "min_antecedent_count_per_region": 20,
    "min_joint_count_per_region": 5,
    "min_support_numerator": 2,
    "min_support_denominator": 1000,
    "confidence_range_max_inclusive": 0.1,
}


def _region(region, joint, consequent=500, antecedent=100, n=1000):
    return {
        "region": region,
        "n_region": str(n),
        "antecedent_count": str(antecedent),
        "consequent_count": str(consequent),
        "joint_count": str(joint),
        "support": str(joint / n),
        "confidence": str(joint / antecedent),
        "lift": str(joint * n / (antecedent * consequent)),
    }


def test_spatial_classification_uses_inclusive_point_one_boundary():
    rows = [_region("BANGKOK", 60), _region("CHONBURI", 70), _region("NAKHON_RATCHASIMA", 65)]
    result = classify_spatial(rows, POLICY)
    assert result["state"] == "STABLE"
    assert result["confidence_range"] == pytest.approx(0.1)


def test_spatial_axis_is_unstable_above_range_or_when_any_lift_is_not_positive():
    too_wide = [_region("BANGKOK", 60), _region("CHONBURI", 81), _region("NAKHON_RATCHASIMA", 65)]
    assert classify_spatial(too_wide, POLICY)["state"] == "UNSTABLE"
    weak_lift = [_region("BANGKOK", 50), _region("CHONBURI", 50), _region("NAKHON_RATCHASIMA", 50)]
    assert classify_spatial(weak_lift, POLICY)["state"] == "UNSTABLE"


def test_spatial_axis_requires_all_three_regions_and_evidence_floor():
    assert classify_spatial([_region("BANGKOK", 60)], POLICY)["state"] == "INSUFFICIENT_EVIDENCE"
    low_evidence = [_region("BANGKOK", 4), _region("CHONBURI", 60), _region("NAKHON_RATCHASIMA", 65)]
    assert classify_spatial(low_evidence, POLICY)["state"] == "INSUFFICIENT_EVIDENCE"


def test_mismatched_full_year_and_ytd_windows_are_not_temporally_classified():
    state, reason = temporal_axis_decision("FULL_YEAR_2025", "PARTIAL_YTD_JAN_OCT_2026", False)
    assert state == "INSUFFICIENT_EVIDENCE"
    assert "matched_window" in reason


def test_spatial_join_uses_two_discovery_regions_plus_separate_holdout_evaluation():
    discovery=[_region("CHONBURI",60),_region("NAKHON_RATCHASIMA",65)]
    holdout={"holdout_region":"BANGKOK","n_holdout":"1000","antecedent_count":"100",
             "consequent_count":"500","joint_count":"70","support":"0.07","confidence":"0.7","lift":"1.4"}
    joined=assemble_spatial_rows(discovery,holdout,"BANGKOK")
    assert {row["region"] for row in joined}=={"BANGKOK","CHONBURI","NAKHON_RATCHASIMA"}
    assert classify_spatial(joined,POLICY)["state"]=="STABLE"


def test_spatial_join_rejects_heldout_data_in_discovery_source():
    discovery=[_region("BANGKOK",60),_region("CHONBURI",65)]
    with pytest.raises(SpatialTemporalError,match="held-out province"):
        assemble_spatial_rows(discovery,None,"BANGKOK")
