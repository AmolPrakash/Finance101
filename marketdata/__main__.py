"""Command line: python -m marketdata download | correlate | show SYMBOL | pairs A B | trend"""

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


def cmd_pairs(args):
    from . import pairs
    conn = db.connect(args.db)
    ts, a, b = pairs.align(db.load_closes(conn, args.a, args.interval), db.load_closes(conn, args.b, args.interval))
    p = pairs.Params(args.lookback, args.entry, args.exit, args.stop, args.cost)
    if len(ts) <= p.lookback + 10:
        sys.exit("Not enough overlapping bars. Run `python -m marketdata download` first.")
    r = pairs.backtest(ts, a, b, p)
    bench = pairs.buy_and_hold(db.load_closes(conn, config.INDEX, args.interval), r["first_ts"], r["last_ts"])
    print(f"Pairs backtest: {args.a} vs {args.b} ({r['bars']} hourly bars, cost {p.cost:.2%} per side)")
    print(f"  total return    {r['total_return']:+.2%}")
    print(f"  annualized      {r['annualized_return']:+.2%}")
    print(f"  sharpe ratio    {r['sharpe']:.2f}")
    print(f"  max drawdown    {r['max_drawdown']:.2%}")
    print(f"  trades          {r['trades']}  (win rate {r['win_rate']:.0%})")
    print(f"  time in market  {r['time_in_market']:.0%}")
    if bench is not None:
        print(f"  Nifty 50 buy and hold, same period: {bench:+.2%}")


def cmd_trend(args):
    from . import trend
    p = trend.Params(args.fast, args.slow, args.cost)
    conn = db.connect(args.db)
    print(f"SMA {p.fast}/{p.slow} crossover, long only, cost {p.cost:.2%} per side")
    print(f"{'symbol':<14}{'strategy':>9}{'buy&hold':>9}{'sharpe':>7}{'maxDD':>8}{'trades':>7}")
    for sym in [config.INDEX, *config.CANDIDATES]:
        closes = [b[4] for b in db.load_bars(conn, sym, args.interval)]
        if len(closes) <= p.slow + 10:
            print(f"{sym:<14} not enough data"); continue
        r = trend.backtest(closes, p)
        print(f"{sym:<14}{r['total_return']:>+9.1%}{r['buy_and_hold']:>+9.1%}{r['sharpe']:>7.2f}"
              f"{r['max_drawdown']:>8.1%}{r['trades']:>7}")


def main():
    p = argparse.ArgumentParser(prog="marketdata")
    p.add_argument("--db", default=config.DB_PATH)
    p.add_argument("--interval", default=config.INTERVAL)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download"); d.add_argument("--range", default=config.RANGE); d.set_defaults(fn=cmd_download)
    sub.add_parser("correlate").set_defaults(fn=cmd_correlate)
    s = sub.add_parser("show"); s.add_argument("symbol"); s.add_argument("-n", type=int, default=10); s.set_defaults(fn=cmd_show)
    q = sub.add_parser("pairs"); q.add_argument("a"); q.add_argument("b")
    q.add_argument("--lookback", type=int, default=100); q.add_argument("--entry", type=float, default=1.5)
    q.add_argument("--exit", type=float, default=0.5); q.add_argument("--stop", type=float, default=4.0)
    q.add_argument("--cost", type=float, default=0.0005); q.set_defaults(fn=cmd_pairs)
    t = sub.add_parser("trend"); t.add_argument("--fast", type=int, default=20)
    t.add_argument("--slow", type=int, default=100); t.add_argument("--cost", type=float, default=0.0005)
    t.set_defaults(fn=cmd_trend)
    args = p.parse_args()
    args.fn(args)


main()
