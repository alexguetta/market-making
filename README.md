# market-making

Simulation and statistical analysis of inventory-aware market making (Avellaneda–Stoikov), with parameter calibration and adverse selection, tested on real Binance trades.

## Questions

1. Does inventory-aware quoting reduce risk, and at what cost in mean P&L? How does the answer depend on risk aversion?
2. Can the order-arrival parameters be calibrated from fill data and recovered accurately?
3. How does the strategy perform when fills carry adverse selection, and how can it be corrected?
4. How large is adverse selection in real trades, and how much does the correction recover at that size?

## Key results

- **Experiment 1.** At γ = 0.1 the Avellaneda–Stoikov strategy cuts the standard deviation of P&L from 12.8 to 6.4, against a symmetric strategy with the same average spread, while mean P&L falls from 61.0 to 57.1.
- **Experiment 2.** The reduction in risk levels off at γ ≈ 0.1, while the cost in mean P&L keeps growing, from 3.8 at γ = 0.1 to 13–15 at γ ≥ 0.5, with 95% confidence intervals from paired comparisons.
- **Experiment 3.** A and k can be estimated from fills alone. The error falls like one over the square root of the data. Even with the least data, a typical calibration error (5th to 95th percentile) changes mean P&L by at most 4%.
- **Experiment 4.** With adverse selection each fill costs half the jump, not the whole jump. Profit falls by 3.9 for every 0.1 of jump. The jump can be estimated from 100 sessions with a 95% interval of ±0.003. Widening the quotes by half of it is close to the best widening, and recovers up to 9 of the 39 lost at J = 1.
- **Experiments 5 and 6.** We measure price impact in Binance trades over three days (1.9 million trades). On the normal day (0.6 million), the passive side loses 0.72 bps (BTC-USDT) and 1.55 bps (WLD-USDT) within 60 seconds, more than the half-spread it earns. With jumps of that size in the simulator, widening by half the jump recovers 17% and 13% of the lost P&L.

## Model

The model follows Avellaneda and Stoikov (2008), in discrete time with steps of length dt.

**Mid-price.** An arithmetic random walk: S(t + dt) = S(t) + σ·√dt·Z, with Z standard normal. In Experiment 4 the price also jumps after every fill (see there).

**Quotes and fills.** At every step the market maker quotes a bid at S − δ_b and an ask at S + δ_a. Market orders reach a quote at distance δ as a Poisson process with intensity λ(δ) = A·exp(−kδ), so a quote is filled during a step with probability 1 − exp(−λ(δ)·dt). Each fill is one unit. Buys lower the cash by the bid price and raise the inventory q by one; sells do the opposite.

**Profit.** P&L = cash + q·S: the cash plus the inventory valued at the mid-price. We report the P&L at the end of the session, T.

**Avellaneda–Stoikov strategy.** The quotes are centred on a reservation price that leans against the inventory, r = S − q·γ·σ²·(T − t), with a total spread of γ·σ²·(T − t) + (2/γ)·ln(1 + γ/k). When the market maker is long, both quotes move down, so it sells more easily and buys less. γ is the risk aversion.

![One simulated path: mid-price, both quotes and inventory](figures/single_path.png)

On this path the quotes move down whenever the inventory is positive and up whenever it is negative, which pulls the inventory back towards zero.

**Symmetric benchmark.** Quotes at S ± s/2, where s is the average spread of the Avellaneda–Stoikov strategy at the same γ. The two strategies then differ only in their inventory control.

**Parameters**, as in the paper: S(0) = 100, T = 1, dt = 0.005 (200 steps), σ = 2, A = 140, k = 1.5, γ = 0.1 unless stated, q(0) = 0. Every experiment uses 10,000 paths with seed 42. Strategies that are compared run on the same random numbers (common random numbers), so path *i* of each sees the same prices and order draws, and the comparison is made path by path.

### Modelling decisions

**Quotes that cross the mid-price.** With large inventory, the Avellaneda–Stoikov quotes can cross the mid-price (negative δ). We do not clip them: the fill intensity simply exceeds A, the fill probability stays below 1, and the trade executes at the quoted price. This keeps the strategy identical to the paper's formulas.

**Order arrivals and fill probability.** Orders arrive as a Poisson process with intensity λ(δ) = A·exp(−kδ), so the waiting time until the next order is exponential. The probability of at least one arrival during a step is therefore 1 − exp(−λ·dt). The paper uses its small-dt approximation λ·dt. We use the exact form because it always stays between 0 and 1, while λ·dt can exceed 1 when a quote crosses the mid-price. Each side fills at most one unit per step, so a second arrival within the same step is lost; a smaller dt reduces this effect.

The Poisson assumption means that arrivals are independent of each other. It keeps the model tractable but is a simplification: in real markets orders tend to cluster, which self-exciting models such as Hawkes processes capture.

## Results

### Experiment 1: replicating the paper

10,000 paths per strategy on the same random numbers, with γ = 0.1. The symmetric strategy quotes the average spread of the Avellaneda–Stoikov strategy (1.49).

| Strategy | Mean P&L | Std P&L | Mean final inventory | Std final inventory |
|---|---|---|---|---|
| Avellaneda–Stoikov | 57.1 | 6.4 | 0.01 | 2.95 |
| Symmetric | 61.0 | 12.8 | -0.01 | 7.99 |

![Final P&L of both strategies](figures/exp1_replication.png)

**Finding:** inventory-aware quoting cuts the standard deviation of P&L by about 50%, at the cost of about 6% of mean P&L.

**Difference from the paper.** Our mean P&L is lower than in Table 1 of the paper. The paper fills an order with probability λ·dt, while we use the exact Poisson probability of at least one arrival, 1 − exp(−λ·dt). At the average quote distance this is 20.4% per step instead of 22.9%, so there are about 11% fewer fills and less spread is earned. Re-running our simulator with λ·dt (printed by the same script) closes the gap:

| Strategy | Paper (1,000 paths): mean / std | Ours with λ·dt: mean / std | Ours: mean / std |
|---|---|---|---|
| Avellaneda–Stoikov | 65.0 / 6.6 | 64.9 / 6.5 | 57.1 / 6.4 |
| Symmetric | 68.4 / 12.7 | 68.2 / 13.3 | 61.0 / 12.8 |

The conclusion does not depend on this choice: the standard deviation falls by about half in all three cases.

### Experiment 2: risk aversion

We repeat the comparison for risk aversion γ from 0.0001 to 1, with 10,000 paths per strategy at each value. The symmetric strategy always quotes the average spread of the Avellaneda–Stoikov strategy at the same γ.

![Mean P&L against its standard deviation for different risk aversion](figures/exp2_risk_aversion.png)

**Finding:** a small amount of risk aversion removes about half of the risk at a small cost. Raising γ from 0.0001 to 0.1 cuts the standard deviation of P&L by 51% (12.9 to 6.4), while mean P&L falls by only 6% (60.5 to 57.1).

Beyond that point the trade-off turns unfavourable. Raising γ further from 0.1 to 1 lowers the standard deviation by only another 27% (6.4 to 4.6), but halves mean P&L (57.1 to 28.3): the spread widens from 1.49 to 3.03 and far fewer orders are filled. The useful range is around γ = 0.05–0.1, where the curve bends.

As γ approaches zero the inventory adjustment vanishes, and both strategies give nearly the same result, as the model predicts.

**How certain are these differences?** Both strategies run on the same random numbers, so path *i* of one and path *i* of the other see the same prices and the same order draws. We therefore compare them path by path, as paired differences (Avellaneda–Stoikov minus symmetric). The 95% confidence interval for the difference in mean P&L uses the normal approximation, D̄ ± 1.96·s/√n. For the difference in standard deviation there is no simple formula, so we use a paired bootstrap: 2,000 resamples of path indices, drawn with replacement and applied to both strategies at once.

| γ | Mean difference | Mean 95% CI | Std difference | Std 95% CI |
|---:|---:|:---:|---:|:---:|
| 0.0001 | −0.00 | [−0.01, 0.01] | −0.11 | [−0.13, −0.09] |
| 0.001 | −0.04 | [−0.07, −0.00] | −0.77 | [−0.83, −0.72] |
| 0.01 | −0.30 | [−0.44, −0.17] | −3.98 | [−4.17, −3.80] |
| 0.05 | −1.91 | [−2.11, −1.71] | −6.06 | [−6.31, −5.82] |
| 0.1 | −3.83 | [−4.05, −3.62] | −6.44 | [−6.69, −6.18] |
| 0.25 | −8.46 | [−8.67, −8.24] | −6.56 | [−6.80, −6.31] |
| 0.5 | −13.09 | [−13.30, −12.88] | −6.43 | [−6.65, −6.21] |
| 0.75 | −14.65 | [−14.85, −14.46] | −6.10 | [−6.31, −5.90] |
| 1 | −13.76 | [−13.94, −13.58] | −5.92 | [−6.10, −5.74] |

**Finding:** the reduction in risk levels off at about 6.4 from γ = 0.1 onwards, while the cost in mean P&L keeps growing, from 3.8 at γ = 0.1 to about 13–15 at γ ≥ 0.5. No interval is wider than about 0.5, far less than the effects measured, so 10,000 paths are enough. Only at γ = 0.0001 does the interval for the mean include zero: there the two strategies are practically the same.

The intervals are narrowest at small γ. This does not mean that low risk aversion is measured with more confidence: every interval is at the same 95% level. Their width depends on how much the path-by-path difference varies. When γ is small the two strategies quote almost the same prices, so on most paths the difference is close to zero.

### Experiment 3: calibrating A and k

In practice A and k are unknown: a market maker sees only whether its quotes were filled. We quote at 10 fixed distances from the mid-price, from 0 to 2, and count the fills at each one. The fill rate at a distance gives the intensity there, by inverting p = 1 − e^(−λ·dt). Since ln λ = ln A − k·δ, a straight line through the points gives k from its slope and A from its intercept. We repeat the calibration 200 times, each with fresh data, for 100 to 100,000 trials per distance.

![Estimated A and k against the amount of fill data](figures/exp3_calibration.png)

| Trials per distance | Mean of Â | Std of Â | Mean of k̂ | Std of k̂ |
|---:|---:|---:|---:|---:|
| 100 | 141.8 | 20.05 | 1.544 | 0.188 |
| 1,000 | 140.2 | 5.88 | 1.506 | 0.058 |
| 10,000 | 140.0 | 1.87 | 1.501 | 0.018 |
| 100,000 | 140.0 | 0.62 | 1.500 | 0.006 |

**Finding:** both parameters are recovered, and the error shrinks like one over the square root of the data: ten times more trials make the standard deviation of k̂ about √10 ≈ 3.2 times smaller (0.188, 0.058, 0.018, 0.006). With only 100 trials per distance the estimates are also slightly biased upwards (k̂ = 1.544 on average instead of 1.5).

**What a calibration error costs.** The Avellaneda–Stoikov quotes depend on k but not on A, so only k̂ matters for trading. We run the strategy (γ = 0.1, 10,000 paths) with a low and a high estimate from the smallest data size, the 5th and 95th percentiles of k̂, and compare each with the true k path by path, on the same random numbers. Confidence intervals are 95%, computed as in Experiment 2.

| k used | Mean P&L | Difference from true k | 95% CI | Std P&L | Difference from true k | 95% CI |
|---:|---:|---:|:---:|---:|---:|:---:|
| 1.5 (true) | 57.12 | | | 6.35 | | |
| 1.277 | 57.43 | +0.30 | [0.24, 0.36] | 6.80 | +0.44 | [0.39, 0.50] |
| 1.872 | 54.79 | −2.33 | [−2.39, −2.27] | 5.74 | −0.61 | [−0.67, −0.55] |

**Finding:** even with the least data, a calibration error moves the strategy only slightly along the risk–reward trade-off and does not break it. An estimate of k that is too low widens the spread, which adds 0.3 to mean P&L and 0.44 to its standard deviation. One that is too high narrows the spread, which costs 2.3 of mean P&L (4%) and lowers the standard deviation by 0.6. All the differences are real: no interval includes zero.

### Experiment 4: adverse selection

Some orders come from traders who know where the price is going. We model this with a permanent jump: after the market maker buys, the mid-price drops by J, and after it sells, the mid-price rises by J. We vary J from 0 to 1, against a half-spread of about 0.75 at γ = 0.1, with 10,000 paths per value.

![Mean and standard deviation of final P&L against the size of the jump](figures/exp4_adverse_selection.png)

**Profit erosion.** Every 0.1 of jump costs the Avellaneda–Stoikov strategy 3.9 of mean P&L: 57.1 with no jump, 37.7 at J = 0.5 and 18.4 at J = 1. The loss follows a simple formula. Summing the jumps over a session gives a cost of J/2 per fill, plus J/2 · q_T² for the final inventory q_T. It is only half the jump per fill because a fill that brings the inventory back towards zero moves the price in the market maker's favour: buying and then selling one unit costs J in total. The formula matches the simulated loss to within 0.01 at every J.

**Estimating the jump.** The market maker does not know J, but it sees the price and its own inventory. In each step the price change is −J times the inventory change plus noise, so a least-squares line through the origin estimates J. Each J is estimated from its own 100 past sessions of the uncorrected strategy, with a 95% interval of ±0.0033. The eight estimates miss the true J by 0.0005 to 0.0034, in line with that interval.

**Correcting the strategy.** Since each fill costs J/2, we move both quotes J/2 further from the mid-price. This restores the edge per fill that the strategy was designed for. With J = 0 the correction is exactly zero and the corrected strategy is identical to the original, path for path; the script checks this.

| J | Original mean | Corrected mean | Mean difference | Mean 95% CI | Original std | Corrected std | Std difference | Std 95% CI |
|---:|---:|---:|---:|:---:|---:|---:|---:|:---:|
| 0 | 57.12 | 57.12 | −0.01 | [−0.01, −0.00] | 6.35 | 6.35 | −0.00 | [−0.01, 0.00] |
| 0.1 | 53.25 | 53.72 | 0.47 | [0.43, 0.51] | 6.15 | 6.35 | 0.20 | [0.16, 0.24] |
| 0.2 | 49.37 | 50.38 | 1.02 | [0.96, 1.07] | 6.03 | 6.40 | 0.36 | [0.31, 0.42] |
| 0.3 | 45.49 | 47.14 | 1.65 | [1.58, 1.71] | 6.00 | 6.51 | 0.51 | [0.45, 0.58] |
| 0.4 | 41.61 | 43.95 | 2.33 | [2.26, 2.41] | 6.04 | 6.59 | 0.54 | [0.47, 0.62] |
| 0.5 | 37.74 | 40.85 | 3.11 | [3.02, 3.20] | 6.18 | 6.69 | 0.51 | [0.42, 0.61] |
| 0.75 | 28.04 | 33.65 | 5.61 | [5.49, 5.72] | 6.84 | 7.08 | 0.24 | [0.10, 0.38] |
| 1 | 18.35 | 27.32 | 8.97 | [8.81, 9.12] | 7.86 | 7.41 | −0.45 | [−0.66, −0.25] |

At J = 0 the correction uses the estimate −0.0014 rather than exactly zero, which explains the tiny difference of −0.01 in that row.

**Is half the jump the right widening?** We also widen the quotes by other fractions of the estimated jump. Mean P&L:

| J | 0 | 0.25 | 0.4 | 0.5 | 0.6 | 0.75 | 1 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | 49.37 | 50.01 | 50.27 | 50.38 | 50.46 | **50.50** | 50.34 |
| 0.5 | 37.74 | 40.13 | 40.75 | **40.85** | 40.76 | 40.28 | 38.86 |
| 1 | 18.35 | 25.71 | 27.17 | **27.32** | 26.99 | 25.74 | 22.45 |

For J = 0.5 and J = 1 half the jump is the best of these fractions, and widening by the full jump overcorrects, giving 38.86 instead of 40.85 at J = 0.5. For the small jump J = 0.2 a slightly wider correction does marginally better, by 0.12. Half the jump is therefore close to the best widening, not only a reasonable choice.

**Finding:** adverse selection erodes profit linearly, by 3.9 for every 0.1 of jump, and widening the quotes by half the estimated jump recovers part of it: 3.1 of the 19.4 lost at J = 0.5, and 9.0 of the 38.8 lost at J = 1. The rest cannot be avoided by quoting wider, since wider quotes also mean fewer fills. The correction raises the standard deviation slightly for moderate jumps, and lowers it for the largest one.

### Experiment 5: adverse selection in real Binance trades

Every trade has a passive side, the limit order that was hit. Here we measure how much that side loses as the price moves after the trade.

**Data.** Binance spot aggregated trades for BTC-USDT and a less liquid pair, WLD-USDT. `experiments/choose_pair.py` checks 15 candidates on the normal day for two conditions: at least 100,000 trades, and a tick of at least 1 bp of the price, so the spread can never be tighter than that. Only WLD-USDT passes: 128,725 trades and a tick of 0.0001 on a price of 0.58, 1.7 bps. On BTC-USDT the tick is 0.0012 bps. The days are chosen by `experiments/choose_days.py` from BTC-USDT daily candles, September to November 2026, by (high − low) / open: the smallest range (12 September, 0.58%), the median (21 October, 2.73%) and the largest (21 November, 9.95%). Trades with the same time and side are merged, leaving 1.87 million trades.

**Method.** Buys print at the ask and sells at the bid, so the mid at time t is estimated from the last buy and the last sell strictly before t. Right after a fast move one of the two is out of date, which makes the spread measured at the trade too wide. So the half-spread is measured separately, from buys and sells less than 10 ms apart at different prices, which hit the two sides of the same book. It comes to half a tick on the normal day: 0.0006 bps on BTC-USDT and 0.86 bps on WLD-USDT. For a trade at price p with side s (+1 if the buyer was the aggressor):

```
realized spread after τ = s · (p − mid(t + τ)) / p      (what the passive side keeps, bps)
impact after τ          = half-spread − realized spread  (what it loses to the move)
```

Neither uses the mid at the moment of the trade. A trade is used only if none of its later mids is older than 60 seconds, so all horizons use the same trades. This drops at most 0.34% of the trades, except for WLD-USDT on the volatile day (2.9%) and the quiet day (11.5%). Confidence intervals use a block bootstrap with one-minute blocks, because nearby trades are correlated.

**Fee.** 1.1 bps, the VIP 9 maker fee on Binance spot (0.825 bps when paid in BNB), from the Binance fee schedule on 18 December 2026. VIP 9 is the highest tier and this is the lowest fee, so most traders pay more.

![Mean price impact against time after the trade, for both pairs and the three days](figures/exp5_markouts.png)

Normal day, in bps:

| Pair | Half-spread | Impact 1 s | 5 s | 30 s | 60 s (95% CI) | 300 s (95% CI) | Realized spread 60 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC-USDT | 0.0006 | 0.36 | 0.64 | 0.80 | 0.72 [0.47, 0.97] | 0.91 [0.50, 1.30] | −0.72 |
| WLD-USDT | 0.86 | 0.42 | 0.98 | 1.39 | 1.55 [0.91, 2.40] | 2.22 [1.04, 3.41] | −0.70 |

Impact after 60 seconds by trade size on the normal day, in five equal groups by notional (USDT). Few trades have exactly the same size, so the groups come out equal:

| Group | BTC-USDT notional | Impact (95% CI) | WLD-USDT notional | Impact (95% CI) |
|---:|---|---:|---|---:|
| 1 | 0.83 – 29 | 0.35 [0.24, 0.46] | 0.06 – 18 | 1.73 [1.24, 2.16] |
| 2 | 29 – 167 | 0.54 [0.38, 0.72] | 18 – 23 | 2.09 [−0.59, 5.69] |
| 3 | 167 – 379 | 0.94 [0.18, 1.67] | 23 – 197 | 1.30 [0.70, 1.98] |
| 4 | 379 – 1,664 | 0.75 [0.50, 0.99] | 197 – 332 | 0.69 [0.02, 1.35] |
| 5 | 1,664 – 7.0 M | 1.03 [0.66, 1.45] | 332 – 317 k | 1.95 [1.54, 2.37] |

**Findings:**
- The passive side loses money even before the fee: after a minute the realized spread is −0.72 bps on BTC-USDT and −0.70 bps on WLD-USDT, and the 1.1 bps fee comes on top.
- Three days show no clear trend with volatility. On the quiet, normal and volatile day the 60-second impact is 0.23, 0.72 and 0.71 bps for BTC-USDT, and 1.90, 1.55 and 3.66 bps for WLD-USDT.
- On BTC-USDT bigger trades are more informed (0.35 bps for the smallest fifth, 1.03 for the largest); on WLD-USDT there is no clear pattern.

**Robustness.** With the sides of the trades shuffled at random, the markout is at most 0.08 bps in absolute value at every horizon for both pairs, so the results do not come from the drift of the day. With a maximum age of 5 seconds instead of 60, the 60-second impact on BTC-USDT is 0.73 instead of 0.72; on WLD-USDT it is 1.70 instead of 1.55, but only 34% of its trades pass that rule.

The simulator needs one number per pair, where the curve levels off. We take 60 seconds: on BTC-USDT the values at 30, 60 and 300 seconds overlap within their intervals, and on WLD-USDT the curve still rises slowly but the intervals get very wide after 60 seconds.

### Experiment 6: the simulator recalibrated to real data

To move the impact into the simulator we scale it by the typical price move between two trades, σ·√gap. Here σ is the realized volatility from one-minute mid changes and gap is the mean time between trades:

```
ratio = impact / (σ · √gap)
```

On the normal day the ratio is 2.82 for BTC-USDT (σ = 0.60 bps/√s, gap 0.18 s) and 1.06 for WLD-USDT (σ = 1.79, gap 0.67 s). In the simulator, jump = ratio · σ·√gap with σ = 2 and gap the mean time between fills without jumps (85.5 fills per path). This gives a jump of 0.61 for BTC-USDT and 0.23 for WLD-USDT, against a half-spread of about 0.75.

We then rerun Experiment 4 with these jumps, widening the quotes by 0, ¼, ½, ¾ or all of the jump, with 10,000 paths on the same random numbers:

```
lost      = mean(no jump) − mean(jump, original)
recovered = (mean(jump, corrected) − mean(jump, original)) / lost
```

![Share of the lost mean P&L recovered, against the widening](figures/exp6_recalibrated.png)

| Pair | Jump | Mean P&L lost | ¼ | ½ | ¾ | Full jump |
|---|---:|---:|---:|---:|---:|---:|
| BTC-USDT | 0.61 | 23.7 | 13.9% | **17.4%** [17.0, 17.8] | 13.6% | 5.6% |
| WLD-USDT | 0.23 | 8.9 | 8.7% | 13.4% [12.7, 14.1] | **14.2%** [13.4, 15.0] | 11.0% |

The intervals are paired 95% intervals of the gain divided by the loss, with the loss treated as fixed.

**Finding:** with the adverse selection measured in real trades, the strategy loses 41% of its mean P&L on BTC-USDT and 16% on WLD-USDT. Widening the quotes by half the jump recovers 17.4% and 13.4% of that loss; it is the best widening for BTC-USDT, while for WLD-USDT, with its smaller jump, three quarters does slightly better (14.2%).

## Limitations

- **Price dynamics.** The mid-price is an arithmetic random walk with constant, known volatility and no drift. Real prices have changing volatility and heavier tails, and σ would also have to be estimated.
- **Order flow.** Arrivals are Poisson and independent of each other and of the price. Real orders cluster in time, which self-exciting models such as Hawkes processes capture. Each fill is one unit, at most one per side per step, and fill probability depends only on the distance from the mid-price: there is no queue position, tick size, latency or fee.
- **Adverse selection.** The jump is fixed, permanent and the same for every fill. In real markets the impact is random, partly temporary and depends on who is trading. Our estimate also relies on the jump being the only link between fills and price moves.
- **Calibration.** Quoting at chosen distances to collect data has a cost that we ignore. The straight-line fit gives every distance the same weight, although far distances have fewer fills and noisier rates, and with little data distances without fills are dropped; both contribute to the small bias seen with 100 trials.
- **End of the session.** Inventory left at T is valued at the mid-price, with no cost of liquidating it. This favours the symmetric strategy, which ends with much larger inventory.
- **Real data.** Two pairs and three days are a small sample. The mid comes from the last trade on each side rather than the order book, so it can lag; the half-spread is measured separately for this reason, but later mids are still estimates. The impact treats the mid at the trade as the trade price minus the half-spread, so for a large order that walks through several price levels it comes out somewhat too low. Queue position is ignored. Consecutive trades in the same direction, such as one large order split up, count as separate trades, so the 60-second impact also includes the trades that followed and probably overstates the impact of a single trade. The fee is the top-tier one. The ratio used to move the impact into the simulator is one choice among several. It preserves the impact relative to volatility, not relative to the spread. This is why the simulated market maker still makes money while the passive side in the data loses: on BTC-USDT the impact is far larger than the half-spread (0.72 against 0.0006 bps), but in the simulator a fill costs half the jump, about 0.31, against a half-spread of about 0.75.
- **Scope.** All results are for one parameter set, the paper's. The Avellaneda–Stoikov quotes are the paper's approximate solution, not the exact optimum of the discrete model simulated here.

## Project structure

```
src/mm/simulator.py     simulation of prices, fills, cash, inventory and P&L
src/mm/strategies.py    symmetric and Avellaneda–Stoikov quotes, adverse-selection correction
src/mm/stats.py         paired confidence intervals: normal formula and bootstrap
src/mm/calibration.py   estimation of A, k and the adverse-selection jump from data
src/mm/realdata.py      download, loading and merging of Binance trades
src/mm/markouts.py      mid-price from trades, half-spread, realized spread and volatility
experiments/            one script per experiment, each writes its figure to figures/
results/exp5.json       numbers from Experiment 5, read by Experiment 6
tests/                  automated checks of every stage, none of them uses the network
```

## Reproducing

```bash
./setup.sh
source .venv/bin/activate
pytest                                       # 45 tests, about a second
```

Each experiment runs with one command, prints its tables and saves its figure in `figures/`. Each takes a few seconds, and the same seed always gives the same numbers.

```bash
python experiments/single_path.py            # one path: prices, quotes, inventory
python experiments/exp1_replication.py       # Experiment 1
python experiments/exp2_risk_aversion.py     # Experiment 2
python experiments/exp3_calibration.py       # Experiment 3
python experiments/exp4_adverse_selection.py # Experiment 4
python experiments/choose_days.py            # the three days for Experiment 5
python experiments/choose_pair.py            # the second pair for Experiment 5
python experiments/exp5_real_markouts.py     # Experiment 5, downloads about 50 MB to data/ once
python experiments/exp6_recalibrated.py      # Experiment 6, uses results/exp5.json
```

## Reference

Avellaneda, M. & Stoikov, S. (2008). High-frequency trading in a limit order book. *Quantitative Finance*, 8(3), 217–224.


