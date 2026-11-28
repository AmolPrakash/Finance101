# Pairs trading: a simple version

## The idea in one minute

Pick two stocks that usually move together, like TCS and Infosys (both Indian IT
companies). Most days their prices drift up and down side by side. Sometimes they
drift **apart** for a while, then come back. Pairs trading bets on the coming back.

- When the gap is **unusually wide**, buy the stock that is "too cheap" and sell
  (short) the one that is "too expensive".
- When the gap returns to normal, close both trades and keep the difference.

You are not betting that the market goes up or down. You are betting only on the
**gap** between the two stocks. This is called being **market neutral**.

## Words you need

| Term | Simple meaning |
|---|---|
| **Spread** | The gap between the two stocks, measured after adjusting for size (see hedge ratio). |
| **Hedge ratio** (beta) | How many units of stock B cancel out one unit of stock A. Found by a regression of A on B. |
| **Mean reversion** | A value that strays far from its average tends to come back. The whole strategy rests on this. |
| **Z-score** | How many standard deviations today's spread is from its recent average. +2 means "unusually wide", 0 means "normal". |
| **Short** | Selling a stock you don't own, hoping to buy it back cheaper. |
| **Cointegration** | A stricter test that two prices stay tied together over time. Correlation alone can be fooled by two prices that both trend upward. |
| **Backtest** | Running the rules on past data to see how they would have done. |

## The rules (this is the strategy we test)

1. Work with **log prices**, so a move of 1% means the same thing at any price level.
2. Every bar, look back over the last **100 bars** (about 14 trading days of hourly data).
3. Find the **hedge ratio** `beta` by regressing log(A) on log(B) over that window.
4. **Spread** = log(A) - beta x log(B).
5. **Z-score** = (today's spread - window average) / window standard deviation.
6. Trade on the z-score:
   - z above **+1.5**: spread is too wide. **Short A, buy B.**
   - z below **-1.5**: spread is too narrow. **Buy A, short B.**
   - |z| back under **0.5**: spread is normal again. **Close both.**
   - |z| above **4**: something broke (news, results). **Stop out**, and stay out until z calms down.
7. Pay trading costs every time the position changes.

These numbers (100, 1.5, 0.5) are common textbook starting points, not tuned values.

## What "the mean" is here, and its time frame

- The mean is **of the spread**, not of each stock. The rules never average TCS or
  Infosys on their own. They average the *gap between them*.
- It is a **simple moving average** over a **rolling window of the last 100 hourly
  bars**, which is about 14 trading days (about 7 bars a day).
  - **Simple** means every bar in the window has the same weight. An
    *exponential* average would weight recent bars more. We do not use that.
  - **Moving / rolling** means the window slides forward one bar at a time, so the
    mean, the standard deviation and the hedge ratio are all recalculated from
    scratch at every bar, using only the past 100 bars up to now.
- Yes, a mean reversion bet always has a time frame. "Back to normal" has to mean
  normal *over some period*. The **half-life** (`pairs.half_life`) measures how
  fast a gap closes: the bars it takes to close halfway. For INFY/TCS it was about
  3 to 25 bars in different windows (half a day to 3.5 days), and about 46 bars
  over the whole period. The window should be several times longer than the
  half-life. 100 bars is a common starting point, not a tuned value.
- The window length changes the results. A shorter window adapts quickly but makes
  the hedge ratio noisy (it ranged from 0.16 to 1.87 for INFY/TCS). A longer window
  is steadier but reacts slowly when the relationship changes.

## Pseudocode

```text
for each new bar t:
    window = last 100 bars up to t

    beta   = regression slope of log(A) on log(B) over window
    spread = log(A) - beta * log(B)           # one number per bar in window
    z      = (spread[t] - mean(spread)) / std(spread)

    if we hold nothing:
        if z >  +1.5:  position = -1          # short A, long B
        if z <  -1.5:  position = +1          # long A, short B
    else if we hold something:
        if |z| < 0.5:  position = 0           # spread normal again: take profit
        if |z| > 4.0:  position = 0           # stop loss, wait for calm
                       blocked = true         # no new trade until |z| < 1.5

    # position decided at the close of bar t earns the NEXT bar's return:
    pnl[t+1] = position * (ret_A[t+1] - beta * ret_B[t+1]) / (1 + |beta|)
    pnl[t+1] -= cost * |position change|      # costs on every change
```

The division by `1 + |beta|` turns the result into a return on the total money
used across both legs.

## Honest warnings

- **Pairs stop working.** Companies change. A pair that was tied together for years
  can split for good. That is the stop-loss's job.
- **Costs matter.** Each trade pays brokerage, taxes and the bid/ask gap, and this
  strategy trades often. Many backtests look great until costs are added.
- **A short test proves little.** About 120 trading days is a small sample. A good
  or bad result here is a first look, not evidence.
- **Choosing the pair with the same data is cheating a little.** We picked pairs
  using correlation on the same six months we test on. That flatters the result.
- **Shorting stocks in India** is, as far as I know, limited for ordinary investors
  in the cash market (intraday only). Futures are the usual route. This test ignores that.

## Sources

- [Databento: Build a pairs trading strategy in Python](https://databento.com/blog/build-a-pairs-trading-strategy-in-python)
  (the +/-1.5 entry and 0.5 exit thresholds, regression hedge ratio)
