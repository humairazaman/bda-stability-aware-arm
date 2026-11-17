"""Complete, deterministic Apriori runs and exact support recounts."""

from __future__ import annotations

import math
import resource
import time
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Mapping

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori


class AprioriError(ValueError):
    """Raised when the transaction matrix or itemset search fails validation."""


@dataclass
class AprioriResult:
    itemsets: list[tuple[str, ...]]
    support_counts: dict[tuple[str, ...], int]
    summary: dict


def validate_transaction_frame(transactions: pd.DataFrame) -> None:
    if transactions.empty or transactions.shape[1] == 0:
        raise AprioriError("Apriori needs a nonempty transaction matrix")
    if len(transactions.columns) != len(set(transactions.columns)):
        raise AprioriError("Transaction item labels must be unique")
    values = transactions.to_numpy(copy=False)
    if values.dtype != np.dtype(bool):
        if not np.isin(values, (0, 1, False, True)).all():
            raise AprioriError("Mining input must be exact binary/bool data")
    if pd.isna(values).any():
        raise AprioriError("Mining transactions cannot contain null cells")


def _column_bitsets(transactions: pd.DataFrame) -> dict[str, int]:
    masks: dict[str, int] = {}
    for token in sorted(transactions.columns):
        packed = np.packbits(transactions[token].to_numpy(dtype=np.uint8, copy=False), bitorder="little")
        masks[token] = int.from_bytes(packed.tobytes(), "little", signed=False)
    return masks


def exact_itemset_count(itemset: Iterable[str], masks: Mapping[str, int]) -> int:
    tokens = tuple(sorted(itemset))
    if not tokens:
        raise AprioriError("Empty itemsets are not valid")
    try:
        result = masks[tokens[0]]
        for token in tokens[1:]:
            result &= masks[token]
        return result.bit_count()
    except KeyError as exc:
        raise AprioriError(f"Unknown item in itemset: {exc.args[0]}") from exc


def run_apriori(
    transactions: pd.DataFrame,
    min_support: float = 0.01,
    max_len: int | None = None,
    low_memory: bool = True,
) -> AprioriResult:
    """Run a full Apriori search; no itemset-length or candidate truncation is used."""
    validate_transaction_frame(transactions)
    if not 0 < min_support <= 1:
        raise AprioriError("min_support must be in (0, 1]")
    if max_len is not None:
        raise AprioriError("This reproduction protocol requires max_len=None; length caps are prohibited")
    n_rows = len(transactions)
    exact_threshold = Fraction(str(min_support))
    candidate_cutoff = math.nextafter(float(min_support), -math.inf)
    started = time.monotonic()
    result = apriori(
        transactions.astype(bool, copy=False),
        min_support=candidate_cutoff,
        use_colnames=True,
        max_len=None,
        low_memory=low_memory,
        verbose=1,
    )
    masks = _column_bitsets(transactions)
    accepted: dict[tuple[str, ...], int] = {}
    for row in result.itertuples(index=False):
        itemset = tuple(sorted(str(token) for token in row.itemsets))
        count = exact_itemset_count(itemset, masks)
        if count * exact_threshold.denominator < exact_threshold.numerator * n_rows:
            continue
        library_support = float(row.support)
        exact_support = count / n_rows
        if abs(library_support - exact_support) > 1e-12:
            raise AprioriError(f"mlxtend support mismatch for {itemset}: {library_support} vs {exact_support}")
        accepted[itemset] = count
    itemsets = sorted(accepted, key=lambda value: (len(value), value))
    accepted_sets = {frozenset(items) for items in itemsets}
    for items in itemsets:
        if len(items) > 1:
            itemset = frozenset(items)
            for token in items:
                if frozenset(itemset - {token}) not in accepted_sets:
                    raise AprioriError(f"Downward-closure failure for {items}")
    lengths: dict[str, int] = {}
    for itemset in itemsets:
        key = str(len(itemset))
        lengths[key] = lengths.get(key, 0) + 1
    summary = {
        "status": "COMPLETE",
        "library": "mlxtend",
        "library_version": __import__("importlib.metadata", fromlist=["version"]).version("mlxtend"),
        "transaction_count": n_rows,
        "item_count": transactions.shape[1],
        "minimum_support": min_support,
        "minimum_support_exact": str(exact_threshold),
        "minimum_support_count": (exact_threshold.numerator * n_rows + exact_threshold.denominator - 1) // exact_threshold.denominator,
        "candidate_float_cutoff": candidate_cutoff,
        "max_len": None,
        "low_memory": low_memory,
        "frequent_itemset_count": len(itemsets),
        "itemset_counts_by_length": lengths,
        "elapsed_seconds": round(time.monotonic() - started, 6),
        "python_max_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 3),
        "support_recount": "exact intersection counts via packed integer bitsets",
        "downward_closure_validated": True,
        "completion": "full search; no truncation or maximum itemset length",
    }
    return AprioriResult(itemsets, accepted, summary)
