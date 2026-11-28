"""Download bars from Yahoo Finance's public chart endpoint (standard library only).

This is an unofficial endpoint, so it can change or rate-limit you. For
learning it is fine; for real trading use a licensed data source.
"""

import json
import urllib.parse
import urllib.request
from typing import List

from .db import Bar

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


def parse_chart(payload: dict) -> List[Bar]:
    """Turn Yahoo's JSON into bars. Bars with missing prices (halts) are skipped."""
    chart = payload["chart"]
    if chart.get("error"):
        raise ValueError(f"Yahoo error: {chart['error']}")
    result = chart["result"][0]
    quote = result["indicators"]["quote"][0]
    bars = []
    for i, ts in enumerate(result.get("timestamp") or []):
        o, h, l, c = (quote[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c):
            continue
        bars.append((ts, o, h, l, c, quote["volume"][i] or 0))
    return bars


def fetch_bars(symbol: str, interval: str, range_: str, timeout: int = 20) -> List[Bar]:
    query = urllib.parse.urlencode({"interval": interval, "range": range_})
    url = URL.format(symbol=urllib.parse.quote(symbol)) + "?" + query
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return parse_chart(json.load(resp))
