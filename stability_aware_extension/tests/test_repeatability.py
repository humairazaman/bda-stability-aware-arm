"""Pure tests for canonical logical fingerprints and count comparison."""

from stability_aware_extension.repeatability import compare_fold_summaries, logical_fingerprint


def test_logical_fingerprint_ignores_record_order_but_not_content():
    first = [{"rule_id": "b", "count": 2}, {"rule_id": "a", "count": 1}]
    second = list(reversed(first))
    digest_a, count_a = logical_fingerprint(first, ("rule_id",))
    digest_b, count_b = logical_fingerprint(second, ("rule_id",))
    digest_c, _ = logical_fingerprint([{**first[0], "count": 3}, first[1]], ("rule_id",))
    assert digest_a == digest_b
    assert count_a == count_b == 2
    assert digest_a != digest_c


def test_fold_summary_comparison_detects_count_changes():
    reference = {"fold_id": "holdout_bangkok", "discovery_rows": 5544, "holdout_rows": 5112,
                 "min_support": 0.01, "minimum_support_count": 56, "frequent_itemset_count": 100, "candidate_rule_count": 20}
    assert compare_fold_summaries(reference, dict(reference))["counts_and_settings_match"] is True
    changed = {**reference, "candidate_rule_count": 21}
    result = compare_fold_summaries(reference, changed)
    assert result["counts_and_settings_match"] is False
    assert result["differences"]["candidate_rule_count"]["rerun"] == 21
