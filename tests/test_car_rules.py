from fractions import Fraction

from bda_arm.reproduction.car_rules import iter_class_rules, passes_confidence, passes_lift


def test_car_consequents_metrics_and_severity_only_sensitivity():
    counts = {
        ("A",): 3, ("B",): 2, ("SEVERITY_FATAL",): 2,
        ("A", "B"): 1, ("A", "SEVERITY_FATAL"): 2,
        ("B", "SEVERITY_FATAL"): 1,
        ("A", "B", "SEVERITY_FATAL"): 1,
    }
    primary = list(iter_class_rules(counts, 5, "compound_rhs"))
    severity_only = list(iter_class_rules(counts, 5, "severity_only_rhs"))
    direct = next(rule for rule in severity_only if rule["antecedent"] == ("A",))
    assert direct["support"] == Fraction(2, 5)
    assert direct["confidence"] == Fraction(2, 3)
    assert direct["lift"] == Fraction(5, 3)
    assert passes_confidence(direct, 0.6)
    assert passes_lift(direct, 1.0, strict=True)
    compound = next(rule for rule in primary
                    if rule["antecedent"] == ("A",)
                    and rule["consequent"] == ("B", "SEVERITY_FATAL"))
    assert compound["n_joint"] == 1
    assert all(not any(token.startswith("SEVERITY_") for token in rule["antecedent"])
               for rule in primary + severity_only)


def test_rule_metrics_use_joint_count_and_exact_boundaries():
    rule = {"confidence": Fraction(2, 5), "lift": Fraction(1, 1)}
    assert passes_confidence(rule, 0.4, inclusive=True)
    assert not passes_lift(rule, 1.0, strict=True)
