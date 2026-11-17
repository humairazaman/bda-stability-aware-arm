"""Class association rule generation with exact joint-count metrics."""

from __future__ import annotations

import hashlib
from fractions import Fraction
from itertools import combinations
from typing import Iterable, Iterator, Mapping

from bda_arm.shared.metrics import calculate_rule_metrics


class CARError(ValueError):
    """Raised for incomplete itemset metrics or invalid CAR policies."""


def iter_class_rules(
    itemset_counts: Mapping[tuple[str, ...], int],
    population_count: int,
    family: str,
) -> Iterator[dict]:
    """Yield all proper partitions with one severity token in the consequent."""
    if family not in {"compound_rhs", "severity_only_rhs"}:
        raise CARError(f"Unsupported CAR family: {family}")
    if population_count <= 0:
        raise CARError("CAR population must be nonempty")
    class_tokens = {token for itemset in itemset_counts for token in itemset if token.startswith("SEVERITY_")}
    support_map = {frozenset(items): count for items, count in itemset_counts.items()}
    ordered_itemsets = sorted((tuple(sorted(items)) for items in itemset_counts), key=lambda items: (len(items), items))
    for union in ordered_itemsets:
        classes = [token for token in union if token in class_tokens]
        if len(classes) != 1:
            continue
        severity = classes[0]
        predictors = tuple(token for token in union if token != severity)
        if not predictors:
            continue
        if family == "severity_only_rhs":
            partitions = [(predictors, (severity,))]
        else:
            partitions = []
            # Any nonempty predictor subset may be the antecedent; the remainder,
            # including the class item, is the compound RHS.
            for size in range(1, len(predictors) + 1):
                for lhs in combinations(predictors, size):
                    rhs = tuple(sorted(set(union) - set(lhs)))
                    if severity not in rhs:
                        continue
                    partitions.append((tuple(lhs), rhs))
        for lhs, rhs in partitions:
            lhs_key, rhs_key = frozenset(lhs), frozenset(rhs)
            if lhs_key & rhs_key or not lhs_key or not rhs_key:
                raise CARError("Generated CAR sides must be nonempty and disjoint")
            n_a = support_map.get(lhs_key)
            n_b = support_map.get(rhs_key)
            n_joint = support_map.get(frozenset(union))
            if n_a is None or n_b is None or n_joint is None:
                raise CARError("Complete frequent itemsets must include both rule marginals and joint support")
            metrics = calculate_rule_metrics(n_a, n_b, n_joint, population_count)
            canonical_lhs = tuple(sorted(lhs))
            canonical_rhs = tuple(sorted(rhs))
            identity = "=>".join(("&".join(canonical_lhs), "&".join(canonical_rhs)))
            rule_id = hashlib.sha256(f"{family}\0{identity}".encode("utf-8")).hexdigest()
            yield {
                "rule_id": rule_id,
                "family": family,
                "antecedent": canonical_lhs,
                "consequent": canonical_rhs,
                "severity": severity,
                "union": tuple(sorted(union)),
                "n_antecedent": n_a,
                "n_consequent": n_b,
                "n_joint": n_joint,
                "population_count": population_count,
                "support": metrics["support"],
                "confidence": metrics["confidence"],
                "lift": metrics["lift"],
            }


def passes_confidence(rule: Mapping, threshold: float = 0.4, inclusive: bool = True) -> bool:
    confidence = rule["confidence"]
    if confidence is None:
        return False
    boundary = Fraction(str(threshold))
    return confidence >= boundary if inclusive else confidence > boundary


def passes_lift(rule: Mapping, threshold: float = 1.0, strict: bool = True) -> bool:
    lift = rule["lift"]
    if lift is None:
        return False
    boundary = Fraction(str(threshold))
    return lift > boundary if strict else lift >= boundary
