"""Small synthetic validation tests. These have not been run in this step."""

import pytest

from stability_aware_extension.input_audit import AuditError, canonical_rule_items, make_region_folds, validate_fold_records


def test_three_leave_one_region_out_folds_are_complete_and_disjoint():
    folds = make_region_folds(["BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"])
    assert len(folds) == 3
    for fold in folds:
        assert len(fold["discovery_regions"]) == 2
        assert fold["holdout_region"] not in fold["discovery_regions"]
        assert set(fold["discovery_regions"]) | {fold["holdout_region"]} == {"BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"}


def test_unknown_or_missing_region_prevents_fold_creation():
    with pytest.raises(AuditError):
        make_region_folds(["BANGKOK", "CHONBURI"])


def test_transaction_requires_one_matching_severity_item():
    assert canonical_rule_items(["ROAD_HIG", "SEVERITY_MINOR"], "MINOR") == ("ROAD_HIG", "SEVERITY_MINOR")
    with pytest.raises(AuditError):
        canonical_rule_items(["ROAD_HIG"], "MINOR")
    with pytest.raises(AuditError):
        canonical_rule_items(["SEVERITY_FATAL", "SEVERITY_MINOR"], "MINOR")


def test_duplicate_source_row_id_fails_validation():
    record = {"source_row_id": "r1", "source_event_id": None, "region": "BANGKOK", "severity_label": "MINOR", "items": ["ROAD_HIG", "SEVERITY_MINOR"]}
    with pytest.raises(AuditError):
        validate_fold_records([record, record], {"BANGKOK": 2})


def test_cross_region_event_identity_is_reported_as_leakage():
    records = [
        {"source_row_id": "r1", "source_event_id": "same", "region": "BANGKOK", "severity_label": "MINOR", "items": ["ROAD_HIG", "SEVERITY_MINOR"]},
        {"source_row_id": "r2", "source_event_id": "same", "region": "CHONBURI", "severity_label": "FATAL", "items": ["ROAD_RUR", "SEVERITY_FATAL"]},
        {"source_row_id": "r3", "source_event_id": "other", "region": "NAKHON_RATCHASIMA", "severity_label": "MAJOR", "items": ["ROAD_EXP", "SEVERITY_MAJOR"]},
    ]
    summary = validate_fold_records(records, {"BANGKOK": 1, "CHONBURI": 1, "NAKHON_RATCHASIMA": 1})
    assert summary["cross_region_duplicate_event_ids"] == ["same"]
    assert summary["status"] == "FAIL"
