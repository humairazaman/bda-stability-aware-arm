"""Synthetic contract tests for discovery-only FP-Growth preparation.

These tests are prepared for owner execution and have not been run by Codex.
"""

import pytest

from stability_aware_extension.spark_mining import (
    ITEMSET_OUTPUT_COLUMNS,
    MiningError,
    canonical_rule_id,
    minimum_count,
    validate_candidate_record,
    validate_fold,
    validate_model_columns,
    validate_output_columns,
)


REGIONS = ["BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"]


def test_fold_partition_rejects_holdout_in_discovery():
    good = {
        "fold_id": "holdout_bangkok",
        "discovery_regions": ["CHONBURI", "NAKHON_RATCHASIMA"],
        "holdout_region": "BANGKOK",
        "discovery_rows": 5544,
        "holdout_rows": 5112,
    }
    assert validate_fold(good, REGIONS)["discovery_regions"] == ["CHONBURI", "NAKHON_RATCHASIMA"]
    bad = {**good, "discovery_regions": ["BANGKOK", "CHONBURI"]}
    with pytest.raises(MiningError, match="disjoint complete partition"):
        validate_fold(bad, REGIONS)


def test_candidate_contract_rejects_heldout_region_metadata():
    row = {
        "discovery_regions": ["CHONBURI", "NAKHON_RATCHASIMA"],
        "antecedent": ["ROAD_RUR"],
        "consequent": ["SEVERITY_FATAL"],
        "support": 0.02,
        "confidence": 0.4,
        "lift": 1.2,
    }
    validate_candidate_record(row, "BANGKOK")
    with pytest.raises(MiningError, match="leaked"):
        validate_candidate_record({**row, "discovery_regions": ["BANGKOK", "CHONBURI"]}, "BANGKOK")


def test_rule_id_is_deterministic_under_item_ordering():
    first = canonical_rule_id(["WEATHER_RAIN", "ROAD_RUR"], ["SEVERITY_FATAL"])
    second = canonical_rule_id(["ROAD_RUR", "WEATHER_RAIN"], ["SEVERITY_FATAL"])
    assert first == second
    assert len(first) == 64


def test_inclusive_support_count_uses_decimal_boundary():
    assert minimum_count(0.02, 5544) == 111
    assert minimum_count(0.01, 8252) == 83
    with pytest.raises(MiningError):
        minimum_count(0.0, 10)


def test_installed_fpgrowth_and_saved_output_schemas_are_checked():
    validate_model_columns(
        ["items", "freq"],
        ["antecedent", "consequent", "confidence", "lift"],
    )
    validate_output_columns(
        ["run_id", "fold_id", "items", "freq", "support"],
        {"run_id", "fold_id", "items", "freq", "support"},
        "synthetic itemset",
    )
    with pytest.raises(MiningError, match="association-rule"):
        validate_model_columns(["items", "freq"], ["antecedent", "consequent", "confidence"])


def test_final_itemset_artifact_schema_includes_fold_and_provenance_metadata():
    output_columns = {
        "run_id", "fold_id", "source_id", "step11_artifact_id", "discovery_regions",
        "holdout_region", "items", "freq", "support", "min_support", "n_discovery",
    }
    validate_output_columns(output_columns, ITEMSET_OUTPUT_COLUMNS, "itemset")
    with pytest.raises(MiningError, match="itemset output schema missing"):
        validate_output_columns({"items", "freq"}, ITEMSET_OUTPUT_COLUMNS, "itemset")
