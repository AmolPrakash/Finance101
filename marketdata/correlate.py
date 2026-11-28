"""Which stocks move together? Correlation of returns between symbols.

Correlation runs from -1 (always opposite) through 0 (unrelated) to +1 (always
together). We use returns, not prices: two trending prices look correlated even
when their day-to-day moves have nothing in common.
"""

import statistics
from itertools import combinations
from typing import Dict, List, Tuple


def aligned_returns(closes: Dict[str, Dict[int, float]]) -> Dict[str, List[float]]:
    """Simple returns on timestamps where every symbol has a bar (so they line up)."""
    common = sorted(set.intersection(*(set(c) for c in closes.values())))
    out = {}
    for sym, series in closes.items():
        prices = [series[t] for t in common]
        out[sym] = [prices[i] / prices[i - 1] - 1 for i in range(1, len(prices))]
    return out


def correlation_pairs(returns: Dict[str, List[float]]) -> List[Tuple[float, str, str]]:
    """All pairs as (correlation, a, b), highest first."""
    pairs = [(statistics.correlation(returns[a], returns[b]), a, b)
             for a, b in combinations(sorted(returns), 2)]
    return sorted(pairs, reverse=True)


def pick_pairs(pairs: List[Tuple[float, str, str]]):
    """Most positively and least (most negatively) correlated pair."""
    return pairs[0], pairs[-1]
