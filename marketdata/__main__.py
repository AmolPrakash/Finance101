"""Command line: python -m marketdata download | correlate | show SYMBOL"""

import argparse
import sys

from . import config, db
from .correlate import aligned_returns, correlation_pairs, pick_pairs
from .yahoo import fetch_bars


def cmd_download(args):
    conn = db.connect(args.db)
    for sym in [config.INDEX, *config.CANDIDATES]:
        try:
            n = db.save_bars(conn, sym, args.interval, fetch_bars(sym, args.interval, args.range))
            print(f"{sym:<14} saved {n} bars")
        except Exception as e:  # keep going if one symbol fails
            print(f"{sym:<14} FAILED: {e}", file=sys.stderr)


def cmd_correlate(args):
    conn = db.connect(args.db)
    closes = {s: db.load_closes(conn, s, args.interval) for s in config.CANDIDATES}
    closes = {s: c for s, c in closes.items() if len(c) > 2}
    if len(closes) < 2:
        sys.exit("Not enough data. Run `python -m marketdata download` first.")
    pairs = correlation_pairs(aligned_returns(closes))
    print("All pairs, highest correlation first:")
    for corr, a, b in pairs:
        print(f"  {corr:+.2f}  {a} / {b}")
    hi, lo = pick_pairs(pairs)
    print(f"\nMost correlated : {hi[1]} / {hi[2]} ({hi[0]:+.2f})")
    print(f"Least correlated: {lo[1]} / {lo[2]} ({lo[0]:+.2f})")
    print(f"Benchmark index : {config.INDEX}")


def cmd_show(args):
    for ts, o, h, l, c, v in db.load_bars(db.connect(args.db), args.symbol, args.interval)[-args.n:]:
        print(ts, o, h, l, c, v)


def main():
    p = argparse.ArgumentParser(prog="marketdata")
    p.add_argument("--db", default=config.DB_PATH)
    p.add_argument("--interval", default=config.INTERVAL)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download"); d.add_argument("--range", default=config.RANGE); d.set_defaults(fn=cmd_download)
    sub.add_parser("correlate").set_defaults(fn=cmd_correlate)
    s = sub.add_parser("show"); s.add_argument("symbol"); s.add_argument("-n", type=int, default=10); s.set_defaults(fn=cmd_show)
    args = p.parse_args()
    args.fn(args)


main()
