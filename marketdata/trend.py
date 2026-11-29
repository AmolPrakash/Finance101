"""Moving average crossover (trend following). Rules are in docs/ma_crossover.md."""

import statistics
from dataclasses import dataclass
from typing import List

from finance101 import risk_return as rr

BARS_PER_YEAR = 7 * 248  # about 7 hourly bars a day, 248 trading days (approximate)


@dataclass
class Params:
    fast: int = 20
    slow: int = 100
    cost: float = 0.0005   # 0.05% per buy or sell


def sma(values: List[float], n: int) -> List[float]:
    """Simple moving average ending at each bar. None until n bars exist."""
    out, total = [None] * len(values), 0.0
    for i, v in enumerate(values):
        total += v
        if i >= n:
            total -= values[i - n]
        if i >= n - 1:
            out[i] = total / n
    return out


def positions(closes: List[float], p: Params) -> List[int]:
    """1 = hold the stock, 0 = cash. Decided at each bar's close from past data only."""
    f, s = sma(closes, p.fast), sma(closes, p.slow)
    return [1 if s[i] is not None and f[i] > s[i] else 0 for i in range(len(closes))]


def backtest(closes: List[float], p: Params = Params()) -> dict:
    """Run the strategy from the first bar where the slow average exists."""
    pos = positions(closes, p)
    start = p.slow - 1
    rets, prev, trades, episode = [], 0, [], 0.0
    for t in range(start, len(closes) - 1):
        r = pos[t] * (closes[t + 1] / closes[t] - 1) - p.cost * abs(pos[t] - prev)
        rets.append(r)
        if pos[t] and not prev:
            episode = r
        elif pos[t]:
            episode += r
        elif prev:                      # sold at t; r holds only the exit cost
            trades.append(episode + r)
        prev = pos[t]
    if prev:
        trades.append(episode)          # still holding at the end
    equity = [1.0]
    for r in rets:
        equity.append(equity[-1] * (1 + r))
    held = [closes[t + 1] / closes[t] - 1 for t in range(start, len(closes) - 1)]
    flat = statistics.pstdev(rets) == 0
    return {
        "total_return": equity[-1] - 1,
        "buy_and_hold": rr.cumulative_return(held),
        "sharpe": 0.0 if flat else rr.sharpe_ratio(rets, 0.0, BARS_PER_YEAR),
        "max_drawdown": rr.max_drawdown(equity),
        "trades": len(trades),
        "win_rate": sum(t > 0 for t in trades) / len(trades) if trades else 0.0,
        "time_in_market": sum(pos[start:-1]) / max(1, len(rets)),
    }
