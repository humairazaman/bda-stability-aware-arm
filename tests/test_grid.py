from fractions import Fraction

from bda_arm.reproduction import grid
from bda_arm.reproduction.grid import _passes_rule, _read_published_examples, _threshold_passes


def test_thresholds_use_exact_integer_cross_products():
    assert _threshold_passes(1, 100, "0.01", strict=False)
    assert not _threshold_passes(1, 100, "0.01", strict=True)
    assert _threshold_passes(2, 5, "0.4", strict=False)
    assert not _threshold_passes(2, 5, "0.4", strict=True)


def test_grid_rule_filters_support_and_confidence_exactly():
    rule = {"n_joint": 2, "population_count": 5, "n_antecedent": 4}
    assert _passes_rule(rule, "0.4", "0.5", strict=False)
    assert not _passes_rule(rule, "0.4", "0.5", strict=True)
    assert not _passes_rule(rule, "0.41", "0.5", strict=False)


def test_published_example_ledger_has_all_visually_verified_rows():
    rows = _read_published_examples()
    assert len(rows) == 30
    assert all(row["local_comparison_status"] == "NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK" for row in rows)
    assert rows[0]["published_rule_id"] == "V.1"
    assert rows[-1]["published_rule_id"] == "VII.10"


def test_threshold_figure_sums_severity_counts(tmp_path):
    counts = {
        (province, "primary_compound_f09", support, confidence, severity): {"pruned_rule_count": "1"}
        for province in grid.PROVINCES
        for support in grid.SUPPORTS
        for confidence in grid.CONFIDENCES
        for severity in ("FATAL", "MAJOR", "MINOR")
    }
    output = tmp_path / "grid.svg"
    grid._make_grid_figure(output, counts)
    assert output.is_file()
    assert output.stat().st_size > 0
