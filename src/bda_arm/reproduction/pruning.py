"""Deterministic rule dominance pruning for the independent paper reconstruction."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Mapping, Sequence

from bda_arm.shared.metrics import MetricError, calculate_rule_metrics, validate_rule_sides


class PruningError(ValueError):
    """Raised for malformed rules or inconsistent metric populations."""


@dataclass
class PruningResult:
    retained: list[dict]
    trace: list[dict]
    summary: dict


def _tokens(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        out = tuple(token for token in value.split("&") if token)
    else:
        out = tuple(str(token) for token in value)  # type: ignore[arg-type]
    if not out or len(out) != len(set(out)):
        raise PruningError("Rule sides must be nonempty and contain unique tokens")
    return tuple(sorted(out))


def _prepare(rule: Mapping) -> dict:
    try:
        lhs = _tokens(rule["antecedent"])
        rhs = _tokens(rule["consequent"])
        validate_rule_sides(lhs, rhs)
        n_a = int(rule["n_antecedent"])
        n_b = int(rule["n_consequent"])
        n_joint = int(rule["n_joint"])
        population = int(rule["population_count"])
        rule_id = str(rule["rule_id"])
    except (KeyError, TypeError, ValueError, MetricError) as exc:
        raise PruningError(f"Invalid rule record: {exc}") from exc
    metrics = calculate_rule_metrics(n_a, n_b, n_joint, population)
    if not rule_id:
        raise PruningError("rule_id must be nonempty")
    return {
        **dict(rule),
        "antecedent": lhs,
        "consequent": rhs,
        "rule_id": rule_id,
        "n_antecedent": n_a,
        "n_consequent": n_b,
        "n_joint": n_joint,
        "population_count": population,
        "support": metrics["support"],
        "confidence": metrics["confidence"],
        "lift": metrics["lift"],
    }


def _dominates(candidate: Mapping, target: Mapping, strict_lift: bool) -> bool:
    if candidate["antecedent"] != target["antecedent"]:
        return False
    candidate_rhs = set(candidate["consequent"])
    target_rhs = set(target["consequent"])
    if not target_rhs < candidate_rhs:
        return False
    # All rules in a province/cell share N and the same antecedent count, but
    # cross-multiplication keeps this correct if those assumptions later change.
    candidate_conf_ge = (
        candidate["n_joint"] * target["n_antecedent"]
        >= target["n_joint"] * candidate["n_antecedent"]
    )
    left = candidate["n_joint"] * candidate["population_count"] * target["n_antecedent"] * target["n_consequent"]
    right = target["n_joint"] * target["population_count"] * candidate["n_antecedent"] * candidate["n_consequent"]
    lift_ok = left > right if strict_lift else left >= right
    return candidate_conf_ge and lift_ok


def _order_key(rule: Mapping) -> tuple:
    confidence = rule["confidence"]
    lift = rule["lift"]
    return (
        -(confidence if confidence is not None else Fraction(-1)),
        -(lift if lift is not None else Fraction(-1)),
        -len(rule["consequent"]),
        rule["antecedent"],
        rule["consequent"],
        rule["rule_id"],
    )


def prune_rules(rules: Iterable[Mapping], *, strict_lift: bool = False) -> PruningResult:
    """Keep maximal nondominated rules and return one trace record per input.

    Primary [D-F] policy: for the same antecedent, a strict consequent superset
    dominates when confidence and lift are both no lower. ``strict_lift`` is the
    predeclared V9 sensitivity that requires strictly higher lift. Comparisons
    use exact count ratios, not serialized float metrics.
    """
    prepared = [_prepare(rule) for rule in rules]
    ids = [rule["rule_id"] for rule in prepared]
    if len(ids) != len(set(ids)):
        raise PruningError("Input rule_id values must be unique")

    by_sides: dict[tuple[tuple[str, ...], tuple[str, ...]], list[dict]] = {}
    for rule in prepared:
        by_sides.setdefault((rule["antecedent"], rule["consequent"]), []).append(rule)
    canonical: list[dict] = []
    duplicate_rows: list[tuple[dict, str]] = []
    for side_key in sorted(by_sides):
        same_sides = sorted(by_sides[side_key], key=lambda r: r["rule_id"])
        reference = same_sides[0]
        metric_signature = tuple(reference[key] for key in (
            "n_antecedent", "n_consequent", "n_joint", "population_count"
        ))
        for duplicate in same_sides[1:]:
            if tuple(duplicate[key] for key in (
                "n_antecedent", "n_consequent", "n_joint", "population_count"
            )) != metric_signature:
                raise PruningError("Duplicate rule sides have inconsistent exact counts")
            duplicate_rows.append((duplicate, reference["rule_id"]))
        canonical.append(reference)

    dominated_by: dict[str, list[dict]] = {rule["rule_id"]: [] for rule in canonical}
    groups: dict[tuple[str, ...], list[dict]] = {}
    for rule in canonical:
        groups.setdefault(rule["antecedent"], []).append(rule)
    for group in groups.values():
        ordered = sorted(group, key=lambda r: r["rule_id"])
        for target in ordered:
            for candidate in ordered:
                if candidate is target:
                    continue
                if _dominates(candidate, target, strict_lift):
                    dominated_by[target["rule_id"]].append(candidate)

    retained = [rule for rule in canonical if not dominated_by[rule["rule_id"]]]
    retained.sort(key=_order_key)
    retained_ids = {rule["rule_id"] for rule in retained}
    trace: list[dict] = []
    for rule in canonical:
        dominators = dominated_by[rule["rule_id"]]
        if not dominators:
            trace.append({
                "rule_id": rule["rule_id"], "antecedent": rule["antecedent"],
                "consequent": rule["consequent"], "status": "RETAINED",
                "reason": "MAXIMAL_UNDOMINATED_RULE", "dominating_rule_id": "",
            })
            continue
        retained_dominators = [candidate for candidate in dominators if candidate["rule_id"] in retained_ids]
        if not retained_dominators:
            raise PruningError(f"Dominance chain has no retained witness for {rule['rule_id']}")
        witness = min(retained_dominators, key=_order_key)
        trace.append({
            "rule_id": rule["rule_id"], "antecedent": rule["antecedent"],
            "consequent": rule["consequent"], "status": "PRUNED",
            "reason": "DOMINATED_BY_STRICT_CONSEQUENT_SUPERSET",
            "dominating_rule_id": witness["rule_id"],
        })
    for duplicate, representative_id in duplicate_rows:
        trace.append({
            "rule_id": duplicate["rule_id"], "antecedent": duplicate["antecedent"],
            "consequent": duplicate["consequent"], "status": "PRUNED",
            "reason": "DUPLICATE_RULE_SIDES", "dominating_rule_id": representative_id,
        })
    trace.sort(key=lambda row: (row["antecedent"], row["consequent"], row["rule_id"]))
    return PruningResult(
        retained=retained,
        trace=trace,
        summary={
            "input_rows": len(prepared),
            "unique_rule_sides": len(canonical),
            "duplicate_side_rows": len(duplicate_rows),
            "pruned_dominated_rows": sum(row["reason"] == "DOMINATED_BY_STRICT_CONSEQUENT_SUPERSET" for row in trace),
            "retained_rows": len(retained),
            "strict_lift_sensitivity": strict_lift,
            "complete_fixed_set_comparison": True,
            "deterministic_output_order": "confidence DESC, lift DESC, consequent length DESC, antecedent ASC, consequent ASC, rule_id ASC",
            "metric_arithmetic": "exact integer cross-products from joint counts",
        },
    )
