import pytest

from marketdata import trend


def test_sma():
    assert trend.sma([1, 2, 3, 4, 5], 3) == [None, None, 2, 3, 4]


def test_uptrend_holds_and_downtrend_stays_out():
    up = [100 + i for i in range(200)]
    down = [300 - i for i in range(200)]
    p = trend.Params(fast=5, slow=20, cost=0.0)
    assert trend.positions(up, p)[-1] == 1
    assert trend.positions(down, p)[-1] == 0
    assert trend.backtest(up, p)["total_return"] > 0
    assert trend.backtest(down, p)["total_return"] == 0   # stayed in cash


def test_no_lookahead():
    prices = [100 + (i % 17) * 2 + i * 0.1 for i in range(300)]
    p = trend.Params(5, 30)
    assert trend.positions(prices, p)[:200] == trend.positions(prices[:200], p)


def test_costs_reduce_return_and_trades_counted():
    prices = [100 + (6 if (i // 10) % 2 else 0) + i * 0.05 for i in range(300)]  # choppy
    free = trend.backtest(prices, trend.Params(3, 15, 0.0))
    paid = trend.backtest(prices, trend.Params(3, 15, 0.01))
    assert paid["total_return"] < free["total_return"]
    assert free["trades"] >= 3
