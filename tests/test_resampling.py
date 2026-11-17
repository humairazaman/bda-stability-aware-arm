import numpy as np
import pytest

from bda_arm.reproduction.resampling import (
    ResamplingError,
    run_smotetomek_diagnostic,
    verify_staged_composite_parity,
)


def fixture_matrix():
    X = np.zeros((23, 6), dtype=np.float64)
    for row in range(23):
        X[row, row % 2] = 1
        X[row, 2 + ((row // 2) % 2)] = 1
        X[row, 4 + (row % 2)] = 1
    y = np.asarray(["FATAL"] * 9 + ["MAJOR"] * 8 + ["MINOR"] * 6)
    groups = {"factor_a": [0, 1], "factor_b": [2, 3], "factor_c": [4, 5]}
    return X, y, groups


def test_sampler_flags_fractional_synthetic_values_without_coercion():
    X, y, groups = fixture_matrix()
    result = run_smotetomek_diagnostic(X, y, [f"i{i}" for i in range(6)], groups,
                                      [f"row-{i}" for i in range(len(y))])
    assert result.diagnostics["synthetic_rows_before_tomek"] > 0
    assert result.diagnostics["cleaned_validity"]["fractional_cells"] > 0
    assert result.diagnostics["release_status"] == "DIAGNOSTIC_ONLY"
    assert not np.isin(result.X_cleaned, [0, 1]).all()


def test_staged_sampler_matches_composite_configuration():
    X, y, _ = fixture_matrix()
    assert verify_staged_composite_parity(X, y)["staged_composite_exact_parity"]


def test_sampler_rejects_invalid_input_and_duplicate_row_ids():
    X, y, groups = fixture_matrix()
    X[0, 0] = 0.5
    with pytest.raises(ResamplingError, match="exact binary"):
        run_smotetomek_diagnostic(X, y, [f"i{i}" for i in range(6)], groups,
                                  [f"row-{i}" for i in range(len(y))])
    X, y, groups = fixture_matrix()
    ids = [f"row-{i}" for i in range(len(y))]
    ids[-1] = ids[0]
    with pytest.raises(ResamplingError, match="unique"):
        run_smotetomek_diagnostic(X, y, [f"i{i}" for i in range(6)], groups, ids)
