from __future__ import annotations

import hashlib

from bda_arm.reproduction import final_report


def test_grid_completion_requires_full_grid_and_zero_incomplete() -> None:
    assert final_report.grid_completion(240, 240, 0)["complete"] is True
    assert final_report.grid_completion(239, 240, 0)["complete"] is False
    assert final_report.grid_completion(240, 240, 1)["complete"] is False


def test_verify_index_accepts_matching_file(tmp_path, monkeypatch) -> None:
    payload = b"verified artifact\n"
    file_path = tmp_path / "item.csv"
    file_path.write_bytes(payload)
    monkeypatch.setattr(final_report, "ROOT", tmp_path)
    result = final_report.verify_index([{"path": "item.csv", "size_bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}])
    assert result["mismatch_count"] == 0
    assert result["indexed_files"] == 1


def test_verify_index_detects_missing_and_changed_files(tmp_path, monkeypatch) -> None:
    (tmp_path / "changed.csv").write_text("changed", encoding="utf-8")
    monkeypatch.setattr(final_report, "ROOT", tmp_path)
    result = final_report.verify_index([
        {"path": "absent.csv", "size_bytes": 0, "sha256": "0" * 64},
        {"path": "changed.csv", "size_bytes": 1, "sha256": "0" * 64},
    ])
    assert result["mismatch_count"] == 2
    assert {item["problem"] for item in result["mismatches"]} == {"missing", "fingerprint_mismatch"}


def test_csv_reader_preserves_column_order_and_text(tmp_path) -> None:
    path = tmp_path / "small.csv"
    path.write_text("year,count\n2024,001\n", encoding="utf-8")
    assert final_report.read_csv(path) == [{"year": "2024", "count": "001"}]
