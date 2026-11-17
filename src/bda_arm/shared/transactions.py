"""Stable transaction and one-hot contracts for shared paper/extension views."""

from __future__ import annotations

from typing import Iterable

from bda_arm.shared.preprocessing import PreprocessingError, build_items, one_hot_values

__all__ = ["build_items", "one_hot_values", "validate_transaction_view"]


def validate_transaction_view(
    category_tokens: dict[str, str | None],
    severity: str | None,
    vocabulary: Iterable[str],
    items: list[str],
    encoded: dict[str, int],
) -> None:
    """Validate identity, binary values, and one-class-token item-array parity."""
    expected = build_items(category_tokens, severity)
    if items != expected:
        raise PreprocessingError("Item array does not equal its source categories and single severity token")
    if len(items) != len(set(items)):
        raise PreprocessingError("Transaction items must be unique")
    vocab = list(vocabulary)
    if set(encoded) != set(vocab):
        raise PreprocessingError("One-hot columns differ from the frozen vocabulary")
    if any(value not in (0, 1) for value in encoded.values()):
        raise PreprocessingError("One-hot features must contain exact binary integers")
    active = {token for token, value in encoded.items() if value == 1}
    expected_predictors = {token for token in category_tokens.values() if token}
    if active != expected_predictors:
        raise PreprocessingError("One-hot predictor vector does not reconstruct category tokens")
    severity_items = [token for token in items if token.startswith("SEVERITY_")]
    if (severity is None and severity_items) or (severity is not None and severity_items != [f"SEVERITY_{severity}"]):
        raise PreprocessingError("Item array must contain exactly one class token when severity is available")
