import json
from pathlib import Path

import pytest

from stability_aware_extension.temporal_2026 import (
    _cross_temporal,
    build_transaction,
    parse_date_2026,
    source_row_id,
)


def _config():
    return {
        "source_schema": {
            "year_column": "ปีที่เกิดเหตุ", "date_column": "วันที่เกิดเหตุ", "time_column": "เวลา",
            "province_column": "จังหวัด", "fatality_column": "จำนวนผู้เสียชีวิต",
            "serious_injury_column": "จำนวนผู้บาดเจ็บสาหัส", "minor_injury_column": "จำนวนผู้บาดเจ็บเล็กน้อย",
            "road_column": "สายทางหน่วยงาน", "vehicle_column": "รถคันที่1",
            "location_column": "บริเวณที่เกิดเหตุ/ลักษณะทาง", "collision_column": "ลักษณะการเกิดอุบัติเหตุ",
            "cause_column": "มูลเหตุสันนิษฐาน", "weather_column": "สภาพอากาศ",
        },
        "province_aliases": {"กรุงเทพมหานคร": "BANGKOK", "ชลบุรี": "CHONBURI", "นครราชสีมา": "NAKHON_RATCHASIMA"},
        "expected_source_sha256": "a" * 64,
        "historical_source_id": "source-id",
    }


def _row():
    return {
        "ปีที่เกิดเหตุ": "2569", "วันที่เกิดเหตุ": "1/1/2026", "เวลา": "09:30", "จังหวัด": "กรุงเทพมหานคร",
        "จำนวนผู้เสียชีวิต": "0", "จำนวนผู้บาดเจ็บสาหัส": "1", "จำนวนผู้บาดเจ็บเล็กน้อย": "0",
        "สายทางหน่วยงาน": "ทางหลวง", "รถคันที่1": "รถยนต์",
        "บริเวณที่เกิดเหตุ/ลักษณะทาง": "A", "บริเวณที่เกิดเหตุอื่น": "B",
        "ลักษณะการเกิดอุบัติเหตุ": "ชนท้าย", "มูลเหตุสันนิษฐาน": "C", "สภาพอากาศ": "แจ่มใส",
    }


def _mapping():
    return {"factors": {
        "road": {"values": {"ทางหลวง": "ROAD_HIG"}}, "weather": {"values": {"แจ่มใส": "WEATHER_CLE"}},
        "vehicle": {}, "location": {}, "collision": {}, "cause": {},
    }}


def test_strict_day_month_year_2026_parser():
    assert parse_date_2026("1/1/2026") == ("2026-01-01", "valid")
    assert parse_date_2026("31/10/2026") == ("2026-10-31", "valid")
    assert parse_date_2026("2026-01-01")[1] == "unsupported_or_wrong_year"
    assert parse_date_2026("31/11/2026")[1] == "invalid_date"
    assert parse_date_2026("1/1/2025")[1] == "unsupported_or_wrong_year"


def test_2026_adapter_preserves_provenance_and_reports_missing_event_id():
    result = build_transaction(_row(), 23, _config(), _mapping())
    assert result["eligible"] is True
    assert result["occurrence_date"] == "2026-01-01"
    assert result["severity"] == "MAJOR"
    assert result["province"] == "BANGKOK"
    assert result["source_event_id"] is None
    assert result["event_identity_status"] == "UNAVAILABLE_NO_ACC_CODE"
    assert result["evaluation_fold_id"] == "holdout_bangkok"
    assert result["source_row_id"] == source_row_id("a" * 64, 23)
    assert "ROAD_HIG" in result["items"]
    assert "SEVERITY_MAJOR" in result["items"]


def test_incomplete_outcomes_and_required_vehicle_are_excluded_not_imputed():
    row = _row()
    row["รถคันที่1"] = ""
    result = build_transaction(row, 1, _config(), _mapping())
    assert result["eligible"] is False
    assert "missing_required_vehicle" in result["reason"]
    row = _row()
    row["จำนวนผู้บาดเจ็บเล็กน้อย"] = ""
    result = build_transaction(row, 1, _config(), _mapping())
    assert result["eligible"] is False
    assert "unclassified_severity" in result["reason"]


def test_repeated_values_do_not_change_stable_row_id():
    assert source_row_id("b" * 64, 7) == source_row_id("b" * 64, 7)
    assert source_row_id("b" * 64, 7) != source_row_id("b" * 64, 8)


def test_config_pins_partial_year_and_missing_event_identity():
    path=Path(__file__).parents[1]/"configs/temporal_2026_v1.json"
    config=json.loads(path.read_text(encoding="utf-8"))
    assert config["coverage"]["label"] == "PARTIAL_YTD_JAN_OCT_2026"
    assert config["coverage"]["acquisition_date"] == "UNKNOWN"
    assert config["source_schema"]["event_id_column"] is None
    assert config["event_identity"]["status"] == "UNAVAILABLE_NO_ACC_CODE"


def test_cross_year_comparison_does_not_claim_unmatched_windows_are_comparable(tmp_path):
    with (tmp_path / "historical_vs_2025.csv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("fold_id,method,rule_id,temporal_2025_retained,support_2025,confidence_2025,lift_2025\n")
        stream.write("holdout_bangkok,four_method:stability,r1,True,0.1,0.5,1.2\n")
    current = [{"fold_id":"holdout_bangkok","method":"four_method:stability","rule_id":"r1",
                "temporal_2026_retained":False,"support_2026":0.08,"confidence_2026":0.4,"lift_2026":1.1}]
    result = _cross_temporal(tmp_path, current)[0]
    assert result["comparison_window_status"] == "NOT_COMPARABLE_2025_FULL_YEAR_VS_2026_JAN_OCT"
    assert result["retention_2026_minus_2025"] is None
    assert result["support_delta_2026_minus_2025"] is None
