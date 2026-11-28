import pytest

from marketdata import db
from marketdata.correlate import aligned_returns, correlation_pairs, pick_pairs
from marketdata.yahoo import parse_chart


def test_parse_chart_skips_missing_bars():
    payload = {"chart": {"error": None, "result": [{
        "timestamp": [1, 2, 3],
        "indicators": {"quote": [{
            "open": [10, None, 12], "high": [11, None, 13], "low": [9, None, 11],
            "close": [10.5, None, 12.5], "volume": [100, None, 300]}]}}]}}
    assert parse_chart(payload) == [(1, 10, 11, 9, 10.5, 100), (3, 12, 13, 11, 12.5, 300)]


def test_db_roundtrip_and_replace():
    conn = db.connect(":memory:")
    db.save_bars(conn, "X.NS", "1h", [(1, 1, 2, 0.5, 1.5, 10)])
    db.save_bars(conn, "X.NS", "1h", [(1, 1, 2, 0.5, 1.7, 10)])  # same key: replaced
    assert db.load_bars(conn, "X.NS", "1h") == [(1, 1, 2, 0.5, 1.7, 10)]


def test_correlation_picks():
    up = {t: 100 * 1.01 ** t * (1 + 0.01 * (-1) ** t) for t in range(1, 30)}
    same = {t: p * 2 for t, p in up.items()}               # moves with `up`
    flip = {t: 200 / (p / 100) for t, p in up.items()}     # moves against `up`
    pairs = correlation_pairs(aligned_returns({"A": up, "B": same, "C": flip}))
    hi, lo = pick_pairs(pairs)
    assert hi[0] == pytest.approx(1.0) and {hi[1], hi[2]} == {"A", "B"}
    assert lo[0] < -0.9
