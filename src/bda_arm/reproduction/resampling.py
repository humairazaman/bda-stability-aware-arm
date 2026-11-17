"""Audited SMOTE-Tomek diagnostics for the frozen independent protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
from imblearn.combine import SMOTETomek
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import TomekLinks
from threadpoolctl import threadpool_limits


class ResamplingError(ValueError):
    """Raised when a sampler input or diagnostic fails its contract."""


@dataclass
class ResamplingResult:
    X_smote: np.ndarray
    y_smote: np.ndarray
    X_cleaned: np.ndarray
    y_cleaned: np.ndarray
    retained_smote_indices: np.ndarray
    diagnostics: dict


def class_counts(y: Sequence[str]) -> dict[str, int]:
    labels, counts = np.unique(np.asarray(y, dtype=str), return_counts=True)
    return {str(label): int(count) for label, count in zip(labels, counts, strict=True)}


def validate_original_matrix(
    X: np.ndarray,
    y: Sequence[str],
    feature_tokens: Sequence[str],
    factor_groups: Mapping[str, Sequence[int]],
    min_class_count: int = 6,
) -> None:
    matrix = np.asarray(X)
    labels = np.asarray(y, dtype=str)
    if matrix.ndim != 2 or labels.ndim != 1 or matrix.shape[0] != labels.shape[0]:
        raise ResamplingError("X must be a 2-D matrix aligned row-for-row with one-dimensional y")
    if matrix.shape[1] != len(feature_tokens) or matrix.shape[0] == 0:
        raise ResamplingError("Feature names do not match a nonempty X matrix")
    if not np.isfinite(matrix).all():
        raise ResamplingError("Original X contains non-finite values")
    if not np.isin(matrix, (0, 1)).all():
        raise ResamplingError("Original X must contain exact binary values")
    if len(set(labels.tolist())) < 2:
        raise ResamplingError("At least two classes are required")
    counts = class_counts(labels)
    if min(counts.values()) < min_class_count:
        raise ResamplingError(f"Every class needs at least {min_class_count} rows for k_neighbors=5: {counts}")
    for factor, indices in factor_groups.items():
        columns = np.asarray(list(indices), dtype=int)
        if not len(columns):
            raise ResamplingError(f"Factor {factor} has no feature columns")
        sums = matrix[:, columns].sum(axis=1)
        if not np.isin(sums, (0, 1)).all():
            raise ResamplingError(f"Original factor {factor} violates its zero-or-one validity constraint")


def _categorical_validity(
    X: np.ndarray,
    factor_groups: Mapping[str, Sequence[int]],
) -> dict:
    finite = np.isfinite(X)
    binary = finite & np.isin(X, (0, 1))
    fractional = finite & (X > 0) & (X < 1)
    out = {
        "rows": int(X.shape[0]),
        "columns": int(X.shape[1]),
        "finite": bool(finite.all()),
        "exact_binary": bool(binary.all()),
        "nonbinary_cells": int((~binary).sum()),
        "fractional_cells": int(fractional.sum()),
        "rows_with_fractional_cells": int(fractional.any(axis=1).sum()),
        "factor_cardinality_violations": {},
    }
    for factor, indices in factor_groups.items():
        totals = X[:, np.asarray(list(indices), dtype=int)].sum(axis=1)
        bad = ~np.isclose(totals, 0.0, rtol=0, atol=0) & ~np.isclose(totals, 1.0, rtol=0, atol=0)
        out["factor_cardinality_violations"][factor] = int(bad.sum())
    out["factor_valid"] = all(value == 0 for value in out["factor_cardinality_violations"].values())
    out["valid_for_categorical_mining"] = out["finite"] and out["exact_binary"] and out["factor_valid"]
    return out


def _make_samplers(random_state: int, k_neighbors: int):
    smote = SMOTE(sampling_strategy="auto", random_state=random_state, k_neighbors=k_neighbors)
    tomek = TomekLinks(sampling_strategy="all", n_jobs=1)
    combined = SMOTETomek(
        sampling_strategy="auto",
        random_state=None,
        smote=SMOTE(sampling_strategy="auto", random_state=random_state, k_neighbors=k_neighbors),
        tomek=TomekLinks(sampling_strategy="all", n_jobs=1),
    )
    return smote, tomek, combined


def verify_staged_composite_parity(
    X: np.ndarray,
    y: Sequence[str],
    random_state: int = 42,
    k_neighbors: int = 5,
) -> dict:
    """Assert that configured SMOTE then Tomek matches configured composite output."""
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=str)
    smote, tomek, combined = _make_samplers(random_state, k_neighbors)
    with threadpool_limits(limits=1):
        staged_X, staged_y = smote.fit_resample(X, y)
        cleaned_X, cleaned_y = tomek.fit_resample(staged_X, staged_y)
        combined_X, combined_y = combined.fit_resample(X, y)
    if not np.array_equal(staged_X, combined_X) or not np.array_equal(staged_y, combined_y):
        raise ResamplingError("Staged SMOTE output differs from composite SMOTETomek SMOTE stage")
    if not np.array_equal(cleaned_X, combined_X, equal_nan=True) or not np.array_equal(cleaned_y, combined_y):
        raise ResamplingError("Staged SMOTE→Tomek does not match configured composite SMOTETomek")
    indices = np.asarray(tomek.sample_indices_, dtype=np.int64)
    if len(indices) != len(cleaned_y) or not np.array_equal(staged_X[indices], cleaned_X):
        raise ResamplingError("Tomek retained-index lineage does not reconstruct its output")
    return {"staged_composite_exact_parity": True, "cleaned_retained_indices_verified": True}


def run_smotetomek_diagnostic(
    X: np.ndarray,
    y: Sequence[str],
    feature_tokens: Sequence[str],
    factor_groups: Mapping[str, Sequence[int]],
    row_ids: Sequence[str],
    random_state: int = 42,
    k_neighbors: int = 5,
) -> ResamplingResult:
    """Run frozen SMOTE→Tomek independently and classify output validity."""
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=str)
    row_ids_array = np.asarray(row_ids, dtype=str)
    if len(row_ids_array) != len(y) or len(set(row_ids_array.tolist())) != len(row_ids_array):
        raise ResamplingError("Input source-row IDs must be unique and aligned with y")
    validate_original_matrix(X, y, feature_tokens, factor_groups, min_class_count=k_neighbors + 1)
    smote, tomek, _ = _make_samplers(random_state, k_neighbors)
    with threadpool_limits(limits=1):
        X_smote, y_smote = smote.fit_resample(X, y)
        X_clean, y_clean = tomek.fit_resample(X_smote, y_smote)
    # Supported imbalanced-learn behavior keeps X's original rows as the output prefix.
    if not np.array_equal(X_smote[: len(X)], X) or not np.array_equal(y_smote[: len(y)], y):
        raise ResamplingError("SMOTE output does not preserve originals as a validated prefix")
    retained = np.asarray(tomek.sample_indices_, dtype=np.int64)
    if len(retained) != len(y_clean) or not np.array_equal(X_smote[retained], X_clean):
        raise ResamplingError("Tomek retained indices do not match cleaned X")
    validity = _categorical_validity(X_clean, factor_groups)
    smote_validity = _categorical_validity(X_smote, factor_groups)
    original_counts = class_counts(y)
    smote_counts = class_counts(y_smote)
    cleaned_counts = class_counts(y_clean)
    diagnostics = {
        "random_state": random_state,
        "k_neighbors": k_neighbors,
        "sampling_strategy": "auto",
        "tomek_sampling_strategy": "all",
        "input_dtype": str(X.dtype),
        "original_rows": len(y),
        "smote_rows": len(y_smote),
        "cleaned_rows": len(y_clean),
        "synthetic_rows_before_tomek": len(y_smote) - len(y),
        "retained_original_rows_after_tomek": int((retained < len(y)).sum()),
        "retained_synthetic_rows_after_tomek": int((retained >= len(y)).sum()),
        "original_class_counts": original_counts,
        "smote_class_counts": smote_counts,
        "cleaned_class_counts": cleaned_counts,
        "smote_validity": smote_validity,
        "cleaned_validity": validity,
        "release_status": "VALID_FOR_MINING" if validity["valid_for_categorical_mining"] else "DIAGNOSTIC_ONLY",
        "synthetic_parent_indices": "NOT_EXPOSED_BY_SAMPLER; not inferred",
    }
    return ResamplingResult(X_smote, y_smote, X_clean, y_clean, retained, diagnostics)
