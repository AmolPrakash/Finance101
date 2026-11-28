"""SQLite storage. One table of price bars, one row per symbol, interval and time."""

import sqlite3
from typing import Dict, Iterable, List, Tuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS bars (
    symbol   TEXT    NOT NULL,   -- e.g. 'TCS.NS'
    interval TEXT    NOT NULL,   -- e.g. '1h'
    ts       INTEGER NOT NULL,   -- bar start time, Unix seconds (UTC)
    open     REAL, high REAL, low REAL, close REAL,
    volume   INTEGER,
    PRIMARY KEY (symbol, interval, ts)
);
"""

Bar = Tuple[int, float, float, float, float, int]  # ts, o, h, l, c, volume


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def save_bars(conn: sqlite3.Connection, symbol: str, interval: str, bars: Iterable[Bar]) -> int:
    """Insert bars; re-running is safe because existing rows are replaced."""
    rows = [(symbol, interval, *b) for b in bars]
    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO bars VALUES (?,?,?,?,?,?,?,?)", rows)
    return len(rows)


def load_bars(conn: sqlite3.Connection, symbol: str, interval: str) -> List[Bar]:
    cur = conn.execute(
        "SELECT ts, open, high, low, close, volume FROM bars "
        "WHERE symbol=? AND interval=? ORDER BY ts", (symbol, interval))
    return cur.fetchall()


def load_closes(conn: sqlite3.Connection, symbol: str, interval: str) -> Dict[int, float]:
    """{timestamp: close price}, used to line up different symbols."""
    return {ts: c for ts, _, _, _, c, _ in load_bars(conn, symbol, interval)}
