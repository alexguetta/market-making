"""Experiment 5: adverse selection in real Binance trades, measured by markouts."""

import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from mm.calibration import jump_ratio
from mm.markouts import markouts, realized_sigma, realized_spreads, true_half_spread
from mm.realdata import DAYS, MAKER_FEE_BPS, SYMBOLS, download_day, load_agg_trades, merge_same_time
from mm.stats import block_bootstrap_mean_ci

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"

HORIZONS = [0.1, 1, 5, 30, 60, 300]  # seconds
PLATEAU = 60  # horizon passed on to the simulator
MAX_AGE_US = 60_000_000  # older mids count as stale
BOOT_ROUNDS, SEED = 1000, 42
N_SIZE_GROUPS = 5
COLORS = {"BTCUSDT": "#257de0", "WLDUSDT": "#f47230"}

results = {"fee_bps": MAKER_FEE_BPS, "plateau_s": PLATEAU, "max_age_s": MAX_AGE_US / 1e6,
           "horizons_s": HORIZONS, "days": DAYS, "pairs": {}, "robustness": {}}
curves = {}
size_rows = []
k = HORIZONS.index(PLATEAU)

print("impact = true half-spread - realized spread, in bps")
print(f"{'pair':<9}{'day':<10}{'trades':>10}{'used':>10}{'stale':>8}{'half-spr':>10}"
      + "".join(f"{f'{h}s':>8}" for h in HORIZONS) + f"{'sigma':>8}{'gap s':>8}{'ratio':>7}")

for symbol in SYMBOLS:
    results["pairs"][symbol] = {}
    for label, day in DAYS.items():
        trades = merge_same_time(load_agg_trades(download_day(symbol, day)))
        half, n_pairs = true_half_spread(trades)
        r, valid = realized_spreads(trades, HORIZONS, MAX_AGE_US)
        impact = half - r[valid]
        block = trades["time_us"][valid] // 60_000_000  # one block per minute

        mean_impact = impact.mean(axis=0)
        ci = np.array([block_bootstrap_mean_ci(impact[:, i], block, BOOT_ROUNDS, SEED)
                       for i in range(len(HORIZONS))])
        curves[symbol, label] = (mean_impact, ci)

        n = len(valid)
        sigma = realized_sigma(trades)
        gap = 86_400 / n
        ratio = jump_ratio(mean_impact[k], sigma, gap)

        results["pairs"][symbol][label] = {
            "date": day, "n_trades": int(n), "n_used": int(valid.sum()),
            "n_stale": int(n - valid.sum()), "half_spread_bps": half, "n_spread_pairs": n_pairs,
            "realized_spread_bps": r[valid].mean(axis=0).tolist(),
            "impact_bps": mean_impact.tolist(), "impact_ci_bps": ci.tolist(),
            "impact_plateau_bps": mean_impact[k], "sigma_bps_per_sqrt_s": sigma,
            "mean_gap_s": gap, "ratio": ratio,
        }
        print(f"{symbol:<9}{label:<10}{n:>10,}{valid.sum():>10,}{n - valid.sum():>8,}"
              f"{half:>10.4f}" + "".join(f"{x:>8.3f}" for x in mean_impact)
              + f"{sigma:>8.3f}{gap:>8.3f}{ratio:>7.2f}")

        if label != "normal":
            continue

        # by trade size
        notional = (trades["price"] * trades["qty"])[valid]
        edges = np.quantile(notional, np.linspace(0, 1, N_SIZE_GROUPS + 1))
        group = np.clip(np.searchsorted(edges, notional, side="right") - 1, 0, N_SIZE_GROUPS - 1)
        for g in range(N_SIZE_GROUPS):
            sel = group == g
            lo, hi = block_bootstrap_mean_ci(impact[sel, k], block[sel], BOOT_ROUNDS, SEED)
            size_rows.append((symbol, g + 1, edges[g], edges[g + 1], sel.sum(),
                              impact[sel, k].mean(), lo, hi))

        # robustness: random sides should give no markout, and a stricter
        # maximum age should not change the impact
        shuffled = dict(trades, sign=np.random.default_rng(SEED).permutation(trades["sign"]))
        m, _, ok = markouts(shuffled, HORIZONS, MAX_AGE_US)
        r5, ok5 = realized_spreads(trades, HORIZONS, 5_000_000)
        results["robustness"][symbol] = {
            "shuffled_markout_bps": m[ok].mean(axis=0).tolist(),
            "impact_plateau_max_age_5s_bps": half - r5[ok5, k].mean(),
            "share_used_max_age_5s": ok5.mean(),
        }

print(f"\nImpact after {PLATEAU} s by trade size, normal day, 95% block-bootstrap CI")
print(f"{'pair':<9}{'group':>6}{'notional from':>15}{'to':>15}{'trades':>9}{'impact':>9}{'CI':>18}")
for symbol, g, lo_edge, hi_edge, count, mean, lo, hi in size_rows:
    print(f"{symbol:<9}{g:>6}{lo_edge:>15,.2f}{hi_edge:>15,.2f}{count:>9,}{mean:>9.2f}"
          f"{f'[{lo:.2f}, {hi:.2f}]':>18}")
results["size_groups"] = [
    {"pair": s, "group": g, "notional_from": a, "notional_to": b, "n": int(c),
     "impact_bps": mu, "ci_bps": [lo, hi]}
    for s, g, a, b, c, mu, lo, hi in size_rows]

print("\nRobustness, normal day")
for symbol, rob in results["robustness"].items():
    print(f"{symbol}: markout with shuffled sides "
          + " ".join(f"{x:.3f}" for x in rob["shuffled_markout_bps"])
          + f"; impact at {PLATEAU} s with a 5 s maximum age "
          f"{rob['impact_plateau_max_age_5s_bps']:.3f} instead of "
          f"{results['pairs'][symbol]['normal']['impact_plateau_bps']:.3f} "
          f"({rob['share_used_max_age_5s']:.0%} of trades used)")

RESULTS.mkdir(exist_ok=True)
with open(RESULTS / "exp5.json", "w") as f:
    json.dump(results, f, indent=2)

fig, (ax_pairs, ax_days) = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
for symbol in SYMBOLS:
    color = COLORS[symbol]
    mean_impact, ci = curves[symbol, "normal"]
    ax_pairs.plot(HORIZONS, mean_impact, marker="o", color=color, label=f"{symbol} impact")
    ax_pairs.fill_between(HORIZONS, ci[:, 0], ci[:, 1], color=color, alpha=0.2, linewidth=0)
    edge = results["pairs"][symbol]["normal"]["half_spread_bps"] - MAKER_FEE_BPS
    ax_pairs.axhline(edge, color=color, linestyle="--", linewidth=1,
                     label=f"{symbol} half-spread minus fee")

    for label, style in [("quiet", ":"), ("volatile", "-")]:
        mean_impact, ci = curves[symbol, label]
        ax_days.plot(HORIZONS, mean_impact, marker="o", linestyle=style, color=color,
                     label=f"{symbol}, {label} day")
        ax_days.fill_between(HORIZONS, ci[:, 0], ci[:, 1], color=color, alpha=0.15, linewidth=0)

for ax, title in [(ax_pairs, f"Normal day ({DAYS['normal']})"),
                  (ax_days, f"Quiet ({DAYS['quiet']}) and volatile ({DAYS['volatile']}) day")]:
    ax.set_xscale("log")
    ax.axhline(0, color="gray", linewidth=0.8)
    ax.set_xlabel("Seconds after the trade")
    ax.set_title(title)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8)
ax_pairs.set_ylabel("Mean price impact (bps), loss for the passive side")
fig.suptitle("Adverse selection in Binance spot trades, 95% block-bootstrap bands")
fig.tight_layout()
fig.savefig(FIGURES / "exp5_markouts.png", dpi=150)
