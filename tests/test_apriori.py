import pandas as pd
import pytest

from bda_arm.reproduction.apriori import AprioriError, run_apriori


def test_complete_apriori_counts_and_inclusive_support_boundary():
    transactions = pd.DataFrame({
        "A": [1, 1, 1, 0, 0],
        "B": [1, 1, 0, 1, 0],
        "C": [1, 0, 0, 0, 1],
    }, dtype=bool)
    result = run_apriori(transactions, min_support=0.4)
    assert result.support_counts[("A",)] == 3
    assert result.support_counts[("B",)] == 3
    assert result.support_counts[("A", "B")] == 2
    assert ("A", "B", "C") not in result.support_counts
    assert result.summary["minimum_support_count"] == 2
    assert result.summary["max_len"] is None
    assert result.summary["downward_closure_validated"]


@pytest.mark.parametrize("bad", [
    pd.DataFrame({"A": [1, 0], "B": [0, None]}),
    pd.DataFrame({"A": [1, 0], "B": [0, 2]}),
])
def test_apriori_rejects_null_or_nonbinary_cells(bad):
    with pytest.raises(AprioriError):
        run_apriori(bad, min_support=0.5)


def test_apriori_forbids_itemset_length_truncation():
    with pytest.raises(AprioriError, match="max_len=None"):
        run_apriori(pd.DataFrame({"A": [1, 0], "B": [0, 1]}), max_len=2)
