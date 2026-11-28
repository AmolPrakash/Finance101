import math
import random

import pytest

from marketdata import pairs


def _pair(n=600, seed=3):
    """B is a random walk. A = B plus a gap that snaps back toward zero (mean reverting)."""
    rnd = random.Random(seed)
    lb, gap, ts, a, b = 0.0, 0.0, [], [], []
    for t in range(n):
        lb += rnd.gauss(0, 0.004)
        gap = 0.7 * gap + rnd.gauss(0, 0.01)
        ts.append(t * 3600)
        b.append(100 * math.exp(lb))
        a.append(100 * math.exp(lb + gap))
    return ts, a, b


def test_hedge_ratio_recovers_slope():
    lb = [math.log(100 + i) for i in range(50)]
    la = [0.5 * x + 1 for x in lb]
    assert pairs.hedge_ratio(la, lb) == pytest.approx(0.5)


def test_half_life_mean_reverting_vs_trending():
    ts, a, b = _pair()
    gap = [math.log(x) - math.log(y) for x, y in zip(a, b)]
    assert pairs.half_life(gap) is not None and pairs.half_life(gap) < 10
    assert pairs.half_life([float(i) for i in range(100)]) is None  # pure trend


def test_no_lookahead():
    ts, a, b = _pair()
    full, _, _ = pairs.run_signals(ts, a, b, pairs.Params())
    cut, _, _ = pairs.run_signals(ts[:400], a[:400], b[:400], pairs.Params())
    assert full[:400] == cut  # cutting off the future does not change past decisions


def test_profits_on_mean_reverting_pair_and_costs_hurt():
    ts, a, b = _pair()
    free = pairs.backtest(ts, a, b, pairs.Params(cost=0.0))
    paid = pairs.backtest(ts, a, b, pairs.Params(cost=0.002))
    assert free["total_return"] > 0
    assert paid["total_return"] < free["total_return"]
    assert free["trades"] > 3


def test_buy_and_hold_and_align():
    assert pairs.buy_and_hold({10: 100.0, 20: 110.0, 30: 121.0}, 10, 30) == pytest.approx(0.21)
    ts, a, b = pairs.align({1: 1.0, 2: 2.0}, {2: 5.0, 3: 6.0})
    assert (ts, a, b) == ([2], [2.0], [5.0])


def test_trade_log_matches_backtest():
    ts, a, b = _pair()
    p = pairs.Params()
    trades = pairs.trade_log(ts, a, b, p)
    res = pairs.backtest(ts, a, b, p)
    assert len(trades) == res["trades"] > 3
    assert all(t["entry_i"] < (t["exit_i"] or len(ts)) for t in trades)
    # open trades have |z| beyond the entry line; sides match the sign of z
    assert all(t["side"] == (1 if t["entry_z"] < 0 else -1) and abs(t["entry_z"]) > p.entry_z for t in trades)
