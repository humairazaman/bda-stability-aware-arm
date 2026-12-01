import pytest

from stability_aware_extension.temporal_2025 import (
    TemporalValidationError,
    build_transaction,
    exact_id_overlap,
    exact_metrics,
    metric_status,
    parse_2025_date,
    source_row_id,
    validate_expected_counts,
    _load_methods,
    _method_plot_labels,
    _is_valid_png,
)
from stability_aware_extension.spark_mining import canonical_rule_id


def _mapping():
    return {
        "regions": {"กรุงเทพมหานคร": "BANGKOK", "ชลบุรี": "CHONBURI", "นครราชสีมา": "NAKHON_RATCHASIMA"},
        "factors": {
            "time": {}, "month": {}, "road": {"values": {"ทางหลวง": "ROAD_HIG"}},
            "vehicle": {}, "location": {}, "collision": {}, "cause": {},
            "weather": {"values": {"แจ่มใส": "WEATHER_CLE"}},
        },
    }


def _valid_row():
    return {
        "จังหวัด": "กรุงเทพมหานคร", "วันที่เกิดเหตุ": "45658", "เวลา": "09:30",
        "ผู้เสียชีวิต": "0", "ผู้บาดเจ็บสาหัส": "1", "ผู้บาดเจ็บเล็กน้อย": "0",
        "สายทางหน่วยงาน": "ทางหลวง", "รถคันที่1": "รถยนต์", "บริเวณที่เกิดเหตุ": "A",
        "ลักษณะการเกิดเหตุ": "B", "มูลเหตุสันนิษฐาน": "C", "สภาพอากาศ": "แจ่มใส", "ACC_CODE": "E1",
    }


def test_excel_serial_date_adapter_and_year_gate():
    assert parse_2025_date("45658") == (1, "valid", "2025-01-01")
    assert parse_2025_date("2025.5")[1] == "invalid_excel_serial"
    assert parse_2025_date("2024-12-31")[1] == "filename_year_mismatch"
    assert parse_2025_date("")[1] == "missing"


def test_2025_transaction_reuses_frozen_factor_tokens_and_provenance():
    result = build_transaction(_valid_row(), 7, {"expected_source_sha256": "a" * 64}, _mapping())
    assert result["eligible"] is True
    assert result["province"] == "BANGKOK"
    assert result["occurrence_date"] == "2025-01-01"
    assert "TIME_T4" in result["items"]
    assert "SEVERITY_MAJOR" in result["items"]
    assert result["source_row_id"] == source_row_id("a" * 64, 7)


def test_missing_required_vehicle_does_not_impute_or_enter_transactions():
    row = _valid_row()
    row["รถคันที่1"] = ""
    result = build_transaction(row, 1, {"expected_source_sha256": "a" * 64}, _mapping())
    assert result["eligible"] is False
    assert "missing_required_vehicle" in result["reason"]


def test_row_accounting_requires_expected_counts():
    expected = {"raw_rows": 10, "eligible_by_region": {"BANGKOK": 2, "CHONBURI": 1, "NAKHON_RATCHASIMA": 1}, "eligible_total": 4}
    validate_expected_counts(10, expected["eligible_by_region"], expected)
    with pytest.raises(TemporalValidationError, match="eligible count drift"):
        validate_expected_counts(10, {"BANGKOK": 3, "CHONBURI": 1, "NAKHON_RATCHASIMA": 1}, expected)


def test_rule_metrics_and_retention_use_integer_counts():
    assert exact_metrics(100, 20, 30, 15) == {"support": 0.15, "confidence": 0.75, "lift": 2.5}
    floor = {"min_antecedent_count": 20, "min_joint_count": 5, "min_support_numerator": 2, "min_support_denominator": 1000}
    assert metric_status(100, 20, 30, 15, floor)["retained"] is True
    assert metric_status(100, 20, 30, 5, floor)["retained"] is False


def test_exact_event_id_overlap_is_reported_without_inference():
    assert exact_id_overlap(["a", "b", "b", ""], {"b", "c"}) == ["b"]


def test_stable_source_row_ids_are_deterministic_and_ordinal_specific():
    assert source_row_id("f" * 64, 1) == source_row_id("f" * 64, 1)
    assert source_row_id("f" * 64, 1) != source_row_id("f" * 64, 2)


def test_locked_rule_membership_is_checked_against_canonical_rule_ids():
    antecedent = ["ROAD_HIG"]
    consequent = ["SEVERITY_MINOR"]
    rule_id = canonical_rule_id(antecedent, consequent)
    folds = {}
    audit = {}
    for fold in ("holdout_bangkok", "holdout_chonburi", "holdout_nakhon_ratchasima"):
        folds[fold] = {
            "summary": {"k_eff_four_methods": 1, "k_eff_three_rankers": 1},
            "four_method_selected_rule_ids": {name: [rule_id] for name in ("stability", "pooled_confidence", "pooled_lift", "confidence_filter_support")},
            "three_ranker_selected_rule_ids": {name: [rule_id] for name in ("stability", "pooled_confidence", "pooled_lift")},
        }
        audit[fold + "\0" + rule_id] = {
            "antecedent": '["ROAD_HIG"]', "consequent": '["SEVERITY_MINOR"]', "severity_label": "MINOR",
        }
    methods, candidates = _load_methods({"folds": folds}, audit)
    assert set(methods) == set(folds)
    assert candidates["holdout_bangkok"][rule_id]["severity"] == "MINOR"
    folds["holdout_bangkok"]["four_method_selected_rule_ids"]["stability"] = ["0" * 64]
    with pytest.raises(TemporalValidationError, match="absent from selection audit"):
        _load_methods({"folds": folds}, audit)


def test_plot_labels_do_not_parse_a_removed_group_prefix():
    assert _method_plot_labels(["stability", "pooled_confidence_filter"]) == ["stability", "pooled\nconfidence\nfilter"]


def test_png_validator_checks_signature_and_dimensions(tmp_path):
    good = tmp_path / "good.png"
    good.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + (2).to_bytes(4, "big") + (3).to_bytes(4, "big"))
    bad = tmp_path / "bad.png"
    bad.write_bytes(b"\x89PNG\r\n\x1a\n" + b"short")
    assert _is_valid_png(good)
    assert not _is_valid_png(bad)
