# Moving average crossover: a simple trend strategy

## The idea in one minute

Pairs trading bets that a gap will **close** (mean reversion). This strategy bets
the opposite kind of thing: that a price which has started moving in one direction
**keeps going** (a **trend**, also called momentum).

You compare two averages of the same stock's price:

- a **fast** average of the last 20 bars (reacts quickly), and
- a **slow** average of the last 100 bars (reacts slowly).

When the fast one rises **above** the slow one, the recent price is stronger than the
longer-term price, so an uptrend may be starting. **Buy.** When it falls back below,
the trend may be over. **Sell and wait in cash.**

## Words you need

| Term | Simple meaning |
|---|---|
| **Simple moving average (SMA)** | The plain average of the last N prices. It moves forward one bar at a time. |
| **Golden cross / death cross** | Fast average crosses above (golden) or below (death) the slow one. |
| **Trend following** | Buying what is rising and selling what is falling. It wins in long, steady moves and loses in choppy, sideways markets. |
| **Whipsaw** | A false signal: you buy, the price reverses, you sell at a loss, then it reverses again. |
| **Buy and hold** | The baseline to beat: buy once and do nothing. |

## The rules

1. Every bar, compute SMA(fast) and SMA(slow) of the close, using only past data.
2. If SMA(fast) > SMA(slow): hold the stock. Otherwise: hold cash.
3. A position decided at the close of bar t earns the return of bar t+1.
4. Pay 0.05% on every buy and every sell.

Long only. Ordinary investors in India generally can't short in the cash market
(as far as I know), so the strategy goes to cash instead.

## Pseudocode

```text
for each bar t:
    fast = average(close[t-19 .. t])
    slow = average(close[t-99 .. t])
    position[t] = 1 if fast > slow else 0
    return[t+1] = position[t] * (close[t+1] / close[t] - 1)
    return[t+1] -= cost * |position[t] - position[t-1]|
```

## Honest warnings

- It **lags**: by the time the averages cross, part of the move is already gone.
- In a sideways market it **whipsaws**, and costs eat the account.
- The window lengths (20 and 100) are common choices, not tuned. If we tried many
  and reported the best one, the result would be overfit (fitted to the past by luck).
  Below we report every setting we tried.
- A few months of data is a small sample, and the stocks were all tested on the
  same period.
