import pytest

from bda_arm.reproduction.pruning import PruningError, prune_rules


def rule(rule_id, lhs, rhs, n_joint, n_b, n_a=100, population=1000):
    return {
        "rule_id": rule_id,
        "antecedent": lhs,
        "consequent": rhs,
        "n_antecedent": n_a,
        "n_consequent": n_b,
        "n_joint": n_joint,
        "population_count": population,
    }


def test_published_example_confidence_tie_higher_lift_superset_dominates():
    # Same LHS and confidence; the compound RHS has higher lift.
    rules = [
        rule("base", ["A"], ["SEVERITY_FATAL"], 89, 500, 100, 1000),
        rule("published-like", ["A"], ["HIG", "SEVERITY_FATAL"], 89, 90, 100, 1000),
    ]
    result = prune_rules(rules)
    assert [r["rule_id"] for r in result.retained] == ["published-like"]
    assert next(row for row in result.trace if row["rule_id"] == "base")["dominating_rule_id"] == "published-like"


def test_equal_metrics_do_not_prevent_strict_superset_dominance():
    rules = [
        rule("short", ["A"], ["SEVERITY_FATAL"], 80, 200),
        rule("long", ["A"], ["HIG", "SEVERITY_FATAL"], 80, 200),
    ]
    assert [r["rule_id"] for r in prune_rules(rules).retained] == ["long"]
    # Required V9: equal lift is not enough to remove the subset.
    assert {r["rule_id"] for r in prune_rules(rules, strict_lift=True).retained} == {"short", "long"}


def test_incomparable_consequents_and_different_lhs_are_retained():
    rules = [
        rule("left", ["A"], ["B", "SEVERITY_FATAL"], 70, 150),
        rule("right", ["A"], ["C", "SEVERITY_FATAL"], 70, 150),
        rule("other-lhs", ["A", "X"], ["B", "C", "SEVERITY_FATAL"], 20, 100),
    ]
    assert {r["rule_id"] for r in prune_rules(rules).retained} == {"left", "right", "other-lhs"}


def test_duplicate_sides_are_deduplicated_with_stable_provenance():
    first = rule("z-copy", ["A"], ["SEVERITY_FATAL"], 80, 200)
    second = rule("a-copy", ["A"], ["SEVERITY_FATAL"], 80, 200)
    result = prune_rules([first, second])
    assert [r["rule_id"] for r in result.retained] == ["a-copy"]
    trace = next(row for row in result.trace if row["rule_id"] == "z-copy")
    assert trace["reason"] == "DUPLICATE_RULE_SIDES"
    assert trace["dominating_rule_id"] == "a-copy"


def test_dominance_chain_uses_fixed_set_and_retained_transitive_witness():
    rules = [
        rule("r1", ["A"], ["SEVERITY_FATAL"], 60, 200),
        rule("r2", ["A"], ["B", "SEVERITY_FATAL"], 70, 150),
        rule("r3", ["A"], ["B", "C", "SEVERITY_FATAL"], 80, 100),
    ]
    result = prune_rules(rules)
    assert [r["rule_id"] for r in result.retained] == ["r3"]
    assert {row["dominating_rule_id"] for row in result.trace if row["status"] == "PRUNED"} == {"r3"}


def test_overlapping_rule_sides_are_rejected():
    with pytest.raises(PruningError, match="disjoint"):
        prune_rules([rule("bad", ["A"], ["A", "SEVERITY_FATAL"], 3, 5)])


def test_duplicate_sides_with_inconsistent_counts_are_rejected():
    with pytest.raises(PruningError, match="inconsistent"):
        prune_rules([
            rule("one", ["A"], ["SEVERITY_FATAL"], 80, 200),
            rule("two", ["A"], ["SEVERITY_FATAL"], 79, 200),
        ])
