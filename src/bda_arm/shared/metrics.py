"""Exact-count association metrics for S22 fixtures; no mining is performed here."""

from __future__ import annotations

from fractions import Fraction
from typing import Iterable


class MetricError(ValueError):
    """Raised when event counts cannot represent a valid population/rule."""


def validate_rule_sides(antecedent: Iterable[str], consequent: Iterable[str]) -> None:
    left, right = set(antecedent), set(consequent)
    if not left or not right:
        raise MetricError("Antecedent and consequent must both be nonempty")
    if left & right:
        raise MetricError("Antecedent and consequent must be disjoint")


def calculate_rule_metrics(
    antecedent_count: int,
    consequent_count: int,
    joint_count: int,
    population_count: int,
) -> dict[str, Fraction | None]:
    """Calculate support, confidence, and lift using joint counts and exact ratios."""
    counts = (antecedent_count, consequent_count, joint_count, population_count)
    if any(not isinstance(value, int) or value < 0 for value in counts):
        raise MetricError("Counts must be nonnegative integers")
    n_a, n_b, n_ab, total = counts
    if total == 0:
        raise MetricError("An empty population cannot be mined")
    if n_a > total or n_b > total or n_ab > min(n_a, n_b):
        raise MetricError("Marginal/joint counts violate population bounds")
    support = Fraction(n_ab, total)
    confidence = Fraction(n_ab, n_a) if n_a else None
    lift = Fraction(n_ab * total, n_a * n_b) if n_a and n_b else None
    return {
        "support": support,
        "confidence": confidence,
        "lift": lift,
        "n_antecedent": n_a,
        "n_consequent": n_b,
        "n_joint": n_ab,
        "population_count": total,
    }
