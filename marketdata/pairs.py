"""A simple pairs trading strategy and backtest. Rules are explained in docs/pairs_trading.md.

Idea: two related stocks drift apart, then come back. When the gap (the spread)
is unusually wide, bet on it closing.
"""

import bisect
import math
import statistics
from dataclasses import dataclass
from typing import Dict, List, Optional

from finance101 import risk_return as rr

BARS_PER_YEAR = 7 * 248  # about 7 hourly bars a day, 248 NSE trading days (approximate)


@dataclass
class Params:
    lookback: int = 100    # bars used for hedge ratio, mean and std
    entry_z: float = 1.5   # open a trade when |z| passes this
    exit_z: float = 0.5    # close when |z| falls under this
    stop_z: float = 4.0    # give up when |z| goes past this
    cost: float = 0.0005   # 0.05% of traded value per side (rough guess for India)


def hedge_ratio(log_a: List[float], log_b: List[float]) -> float:
    """Regression slope of A on B: how much B moves for each move in A."""
    return statistics.linear_regression(log_b, log_a).slope


def window_stats(log_a: List[float], log_b: List[float]):
    """(beta, last spread, mean of spread, std of spread) over one window.

    The mean is a plain (equal-weight) average of the spread over the window.
    """
    beta = hedge_ratio(log_a, log_b)
    spread = [a - beta * b for a, b in zip(log_a, log_b)]
    return beta, spread[-1], statistics.fmean(spread), statistics.pstdev(spread)


def zscore_at(log_a: List[float], log_b: List[float]):
    """(z, beta) for the LAST bar of the window, using only the window's own data."""
    beta, last, mean, sd = window_stats(log_a, log_b)
    if sd == 0:
        return None, beta
    return (last - mean) / sd, beta


def half_life(spread: List[float]) -> Optional[float]:
    """Bars for a gap to close halfway. Short = fast mean reversion. None = no reversion.

    Regress the change in the spread on its previous level; a negative slope
    means the spread is pulled back toward its average.
    """
    prev, change = spread[:-1], [spread[i + 1] - spread[i] for i in range(len(spread) - 1)]
    slope = statistics.linear_regression(prev, change).slope
    return -math.log(2) / math.log(1 + slope) if -1 < slope < 0 else None


def run_signals(ts, close_a, close_b, p: Params):
    """Decide a position at the close of every bar: +1 long spread, -1 short spread, 0 flat.

    Returns lists (position, beta, z), one entry per bar. Only past data is used.
    """
    la = [math.log(x) for x in close_a]
    lb = [math.log(x) for x in close_b]
    n = len(ts)
    pos, betas, zs = [0] * n, [0.0] * n, [None] * n
    current, blocked = 0, False
    for t in range(p.lookback - 1, n):
        z, beta = zscore_at(la[t - p.lookback + 1:t + 1], lb[t - p.lookback + 1:t + 1])
        betas[t], zs[t] = beta, z
        if z is None:
            pos[t] = current
            continue
        if blocked and abs(z) < p.entry_z:
            blocked = False
        if current == 0:
            if not blocked and z > p.entry_z:
                current = -1       # spread too wide: short A, long B
            elif not blocked and z < -p.entry_z:
                current = 1        # spread too narrow: long A, short B
        elif abs(z) < p.exit_z:
            current = 0            # back to normal: take profit
        elif abs(z) > p.stop_z:
            current, blocked = 0, True   # stop loss
        pos[t] = current
    return pos, betas, zs


def bar_returns(ts, close_a, close_b, p: Params, pos, betas) -> List[float]:
    """Return earned in each bar from `p.lookback - 1` on. A position set at bar t earns bar t+1.

    Costs are charged on the bar after any change of position.
    """
    la = [math.log(x) for x in close_a]
    lb = [math.log(x) for x in close_b]
    rets, prev = [], 0
    for t in range(p.lookback - 1, len(ts) - 1):
        gross = 1 + abs(betas[t])
        r = pos[t] * ((la[t + 1] - la[t]) - betas[t] * (lb[t + 1] - lb[t])) / gross
        rets.append(r - p.cost * abs(pos[t] - prev))
        prev = pos[t]
    return rets


def trade_log(ts, close_a, close_b, p: Params = Params()) -> List[dict]:
    """One dict per trade: when and why it opened and closed, and what it earned.

    side +1 = long A / short B (z was below -entry_z); -1 = short A / long B.
    Indexes are positions in `ts`. pnl is the sum of bar returns, costs included.
    """
    pos, betas, zs = run_signals(ts, close_a, close_b, p)
    rets = bar_returns(ts, close_a, close_b, p, pos, betas)
    start = p.lookback - 1
    trades, cur = [], None
    for t in range(start, len(ts)):
        prev = pos[t - 1] if t > start else 0
        if pos[t] == prev:
            continue
        if prev != 0:   # close
            cur.update(exit_i=t, exit_z=zs[t],
                       reason="stop-loss" if abs(zs[t]) > p.stop_z else "gap closed",
                       pnl=sum(rets[cur["entry_i"] - start:t - start + 1]))
            trades.append(cur)
            cur = None
        if pos[t] != 0:  # open
            cur = {"side": pos[t], "entry_i": t, "entry_z": zs[t], "beta": betas[t]}
    if cur:
        cur.update(exit_i=None, exit_z=None, reason="still open", pnl=sum(rets[cur["entry_i"] - start:]))
        trades.append(cur)
    return trades


def backtest(ts, close_a, close_b, p: Params = Params()) -> dict:
    """Run the strategy and report results. A position set at bar t earns bar t+1."""
    pos, betas, zs = run_signals(ts, close_a, close_b, p)
    start = p.lookback - 1
    rets = bar_returns(ts, close_a, close_b, p, pos, betas)
    trades = [t["pnl"] for t in trade_log(ts, close_a, close_b, p)]
    equity = [1.0]
    for r in rets:
        equity.append(equity[-1] * (1 + r))
    return {
        "bars": len(rets),
        "total_return": equity[-1] - 1,
        "annualized_return": rr.annualized_return(rets, BARS_PER_YEAR) if equity[-1] > 0 else -1.0,
        "sharpe": rr.sharpe_ratio(rets, 0.0, BARS_PER_YEAR) if statistics.pstdev(rets) > 0 else 0.0,
        "max_drawdown": rr.max_drawdown(equity),
        "trades": len(trades),
        "win_rate": sum(t > 0 for t in trades) / len(trades) if trades else 0.0,
        "time_in_market": sum(1 for x in pos[start:-1] if x) / max(1, len(rets)),
        "first_ts": ts[start],
        "last_ts": ts[-1],
        "cost_drag": p.cost,
    }


def buy_and_hold(index_closes: Dict[int, float], first_ts: int, last_ts: int) -> Optional[float]:
    """Return of simply holding the index over the same period (for comparison)."""
    keys = sorted(index_closes)
    if not keys:
        return None
    i, j = bisect.bisect_left(keys, first_ts), bisect.bisect_right(keys, last_ts) - 1
    if i >= len(keys) or j < i:
        return None
    return index_closes[keys[j]] / index_closes[keys[i]] - 1


def align(closes_a: Dict[int, float], closes_b: Dict[int, float]):
    """Keep only timestamps where both stocks have a bar."""
    ts = sorted(set(closes_a) & set(closes_b))
    return ts, [closes_a[t] for t in ts], [closes_b[t] for t in ts]
