import numpy as np
import pytest

from bda_arm.reproduction.balanced_sensitivity import (
    SensitivityError,
    balance_random_oversampler,
    unambiguous_mdy_month,
    validate_categorical_matrix,
    _factor_groups_from_mapping,
)


def _fixture():
    X = np.asarray([
        [1, 0, 1, 0],
        [0, 1, 0, 1],
        [1, 0, 0, 1],
        [0, 1, 1, 0],
        [1, 0, 1, 0],
        [0, 1, 0, 1],
    ], dtype=np.uint8)
    y = np.asarray(["FATAL", "MAJOR", "MINOR", "MINOR", "MINOR", "MINOR"])
    ids = np.asarray([f"row-{index}" for index in range(len(y))])
    return X, y, ids, ["road:a", "road:b", "weather:a", "weather:b"], {"road": [0, 1], "weather": [2, 3]}


def test_random_oversampler_balances_without_creating_new_rows_and_repeats_exactly():
    X, y, ids, tokens, groups = _fixture()
    first = balance_random_oversampler(X, y, ids, random_state=42)
    second = balance_random_oversampler(X, y, ids, random_state=42)
    X_bal, y_bal, indices, metadata = first
    validate_categorical_matrix(X_bal, y_bal, ids[indices], tokens, groups, require_unique_source_ids=False)
    assert np.array_equal(X_bal, second[0])
    assert np.array_equal(y_bal, second[1])
    assert np.array_equal(indices, second[2])
    assert metadata["balanced_class_counts"] == {"FATAL": 4, "MAJOR": 4, "MINOR": 4}
    assert np.array_equal(X_bal, X[indices])
    assert np.array_equal(y_bal, y[indices])


def test_validator_rejects_fractional_values_and_invalid_factor_cardinality():
    X, y, ids, tokens, groups = _fixture()
    fractional = X.astype(float)
    fractional[0, 0] = 0.25
    with pytest.raises(SensitivityError, match="exact binary"):
        validate_categorical_matrix(fractional, y, ids, tokens, groups)
    invalid_factor = X.copy()
    invalid_factor[0, 1] = 1
    with pytest.raises(SensitivityError, match="cardinality"):
        validate_categorical_matrix(invalid_factor, y, ids, tokens, groups)


def test_validator_requires_class_outside_valid_predictor_matrix():
    X, y, ids, tokens, groups = _fixture()
    with pytest.raises(SensitivityError, match="class label"):
        validate_categorical_matrix(X, ["UNKNOWN"] * len(y), ids, tokens, groups)


def test_recovery_vocabulary_keeps_new_identity_categories_in_their_observed_factor():
    mapping = {
        "ROAD_RAW_ab12": {"factor": "road"},
        "WEATHER_RAW_cd34": {"factor": "weather"},
    }
    assert _factor_groups_from_mapping(mapping, ["ROAD_RAW_ab12", "WEATHER_RAW_cd34"]) == {
        "road": [0], "weather": [1]
    }
    with pytest.raises(SensitivityError, match="Invalid category vocabulary"):
        _factor_groups_from_mapping({"ROAD_RAW_ab12": {"factor": "month"}}, ["ROAD_RAW_ab12"])


@pytest.mark.parametrize(("raw", "year", "expected"), [
    ("1/13/2022", 2022, 1),
    ("12/30/2023", 2023, 12),
    ("02/29/2024", 2024, 2),
    ("1/2/2022", 2022, None),
    ("13/1/2022", 2022, None),
    ("2/30/2022", 2022, None),
    ("1/13/2021", 2022, None),
    (None, 2022, None),
])
def test_unambiguous_mdy_recovery(raw, year, expected):
    assert unambiguous_mdy_month(raw, year) == expected
