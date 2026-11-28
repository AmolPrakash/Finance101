"""Chart and table of every pairs trade, so you can see when and why each one happened.

    python -m marketdata.trade_report INFY.NS TCS.NS --db marketdata.db --out trades

Needs matplotlib (pip install matplotlib). Writes <out>.png and <out>.csv.
"""

import argparse
import csv
import math
import statistics
from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config, db, pairs

IST = timezone(timedelta(hours=5, minutes=30))
GREEN, RED, BLUE, ORANGE, GREY = "#2a9d4b", "#d1495b", "#2b6cb0", "#e08a1e", "#6b7280"


def when(ts):
    return datetime.fromtimestamp(ts, IST).strftime("%d %b %H:%M")


def describe(tr, a, b, p):
    """The 'why', in words."""
    if tr["side"] == 1:
        return (f"z = {tr['entry_z']:+.2f} (below -{p.entry_z}): spread too narrow, "
                f"{a} cheap vs {b} -> BUY {a}, SELL {b}")
    return (f"z = {tr['entry_z']:+.2f} (above +{p.entry_z}): spread too wide, "
            f"{a} expensive vs {b} -> SELL {a}, BUY {b}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--db", default=config.DB_PATH)
    ap.add_argument("--interval", default=config.INTERVAL)
    ap.add_argument("--out", default="trades")
    args = ap.parse_args()
    p = pairs.Params()
    A, B = args.a.replace(".NS", ""), args.b.replace(".NS", "")

    conn = db.connect(args.db)
    ts, ca, cb = pairs.align(db.load_closes(conn, args.a, args.interval), db.load_closes(conn, args.b, args.interval))
    pos, betas, zs = pairs.run_signals(ts, ca, cb, p)
    trades = pairs.trade_log(ts, ca, cb, p)
    s, n = p.lookback - 1, len(ts)
    la, lb = [math.log(x) for x in ca], [math.log(x) for x in cb]

    # per-bar spread, its 100-bar simple average and std (the same numbers the rules used)
    spread, mean, sd = [None] * n, [None] * n, [None] * n
    for t in range(s, n):
        w = slice(t - p.lookback + 1, t + 1)
        _, spread[t], mean[t], sd[t] = pairs.window_stats(la[w], lb[w])

    # simple moving average (equal weight, same 100 bars) of each stock's price
    sma = lambda c: [None] * s + [statistics.fmean(c[t - p.lookback + 1:t + 1]) for t in range(s, n)]
    sma_a, sma_b = sma(ca), sma(cb)

    x = list(range(s, n))                       # bar number, so weekends and nights don't leave gaps
    rebase = lambda c: [100 * v / c[s] for v in c[s:]]

    fig, ax = plt.subplots(3, 1, figsize=(14, 12), sharex=True, gridspec_kw={"height_ratios": [3, 3, 3]})
    ax[0].plot(x, rebase(ca), color=BLUE, lw=1.4, label=f"{A} price")
    ax[0].plot(x, rebase(cb), color=ORANGE, lw=1.4, label=f"{B} price")
    ax[0].plot(x, [100 * v / ca[s] for v in sma_a[s:]], color=BLUE, lw=1, ls="--", label=f"{A} 100-bar average")
    ax[0].plot(x, [100 * v / cb[s] for v in sma_b[s:]], color=ORANGE, lw=1, ls="--", label=f"{B} 100-bar average")
    ax[0].set_title(f"Prices (both start at 100). Triangles show what we bought (up) and sold (down)")
    gap = [100 * (spread[t] - mean[t]) for t in x]           # % points above/below its own average
    ax[1].plot(x, gap, color="black", lw=1.1, label="gap from its 100-bar average (% points)")
    ax[1].axhline(0, color=GREY, lw=1, label="the average (always 0 here)")
    ax[1].plot(x, [100 * p.entry_z * sd[t] for t in x], color=GREEN, lw=1, label=f"+/- {p.entry_z} std = entry line")
    ax[1].plot(x, [-100 * p.entry_z * sd[t] for t in x], color=GREEN, lw=1)
    ax[1].plot(x, [100 * p.exit_z * sd[t] for t in x], color=GREY, lw=1, ls=":", label=f"+/- {p.exit_z} std = exit line")
    ax[1].plot(x, [-100 * p.exit_z * sd[t] for t in x], color=GREY, lw=1, ls=":")
    ax[1].set_title(f"The spread, log({A}) - beta x log({B}), measured from its own 100-bar average. "
                    "The bet: this gap shrinks back to 0")
    ax[2].plot(x, zs[s:], color="black", lw=1.1)
    for lvl, st, c in [(p.entry_z, "-", GREEN), (-p.entry_z, "-", GREEN), (p.exit_z, ":", GREY),
                       (-p.exit_z, ":", GREY), (p.stop_z, "--", RED), (-p.stop_z, "--", RED)]:
        ax[2].axhline(lvl, color=c, ls=st, lw=1)
    ax[2].text(s + 2, p.entry_z + 0.08, "entry", color=GREEN, fontsize=9)
    ax[2].text(s + 2, p.exit_z + 0.08, "exit", color=GREY, fontsize=9)
    ax[2].text(s + 2, p.stop_z - 0.35, "stop", color=RED, fontsize=9)
    ax[2].set_title("z-score of the spread. Numbers mark the trades; see the table")
    ax[2].set_ylim(-5.5, 5.5)

    for i, tr in enumerate(trades, 1):
        e, xt = tr["entry_i"], tr["exit_i"] if tr["exit_i"] is not None else n - 1
        color = GREEN if tr["side"] == 1 else RED
        for axis in ax:
            axis.axvspan(e, xt, color=color, alpha=0.10)
        up_a = tr["side"] == 1   # long A / short B
        ax[0].scatter(e, 100 * ca[e] / ca[s], marker="^" if up_a else "v", color=GREEN if up_a else RED, s=55, zorder=5)
        ax[0].scatter(e, 100 * cb[e] / cb[s], marker="v" if up_a else "^", color=RED if up_a else GREEN, s=55, zorder=5)
        ax[2].scatter(e, zs[e], color=color, s=45, zorder=5)
        ax[2].annotate(str(i), (e, zs[e]), textcoords="offset points", xytext=(0, 9 if zs[e] > 0 else -15),
                       ha="center", fontsize=8, fontweight="bold")
        if tr["exit_i"] is not None:
            ax[2].scatter(xt, zs[xt], marker="x", color="black", s=35, zorder=5)
    for axis in ax:
        if axis is not ax[2]:
            axis.legend(loc="upper left", fontsize=8, ncol=2)
        axis.grid(alpha=0.25)
    ticks = list(range(s, n, 70))
    ax[2].set_xticks(ticks)
    ax[2].set_xticklabels([datetime.fromtimestamp(ts[t], IST).strftime("%d %b") for t in ticks])
    fig.suptitle(f"{A} vs {B} pairs trades. Green shade: bought {A}/sold {B}. Red shade: sold {A}/bought {B}. x = closed",
                 fontsize=13, y=0.995)
    fig.tight_layout()
    fig.savefig(args.out + ".png", dpi=130)

    with open(args.out + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trade", "opened_bar_start", "closed_bar_start", "bars_held", "action", "entry_z", "exit_z",
                    "hedge_ratio", "why_opened", "why_closed", "return_pct_after_costs"])
        for i, tr in enumerate(trades, 1):
            end = tr["exit_i"] if tr["exit_i"] is not None else n - 1
            act = f"BUY {A} / SELL {B}" if tr["side"] == 1 else f"SELL {A} / BUY {B}"
            w.writerow([i, when(ts[tr["entry_i"]]), when(ts[end]) if tr["exit_i"] is not None else "open",
                        end - tr["entry_i"], act, f"{tr['entry_z']:+.2f}",
                        f"{tr['exit_z']:+.2f}" if tr["exit_z"] is not None else "",
                        f"{tr['beta']:.2f}", describe(tr, A, B, p), tr["reason"], f"{tr['pnl'] * 100:+.2f}"])
    print(f"{len(trades)} trades -> {args.out}.png, {args.out}.csv")


main()
