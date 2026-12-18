"""Experiment 6: the adverse-selection simulator with jumps measured in real trades."""

import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from mm.calibration import simulator_jump
from mm.simulator import simulate
from mm.stats import mean_diff_ci
from mm.strategies import avellaneda_stoikov, with_jump_correction

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "figures"

GAMMA, SIGMA, K, T = 0.1, 2.0, 1.5, 1.0  # as in Experiment 4
N_PATHS, SEED = 10_000, 42
FRACTIONS = [0, 0.25, 0.5, 0.75, 1.0]
DAY = "normal"
COLORS = {"BTCUSDT": "#257de0", "WLDUSDT": "#f47230"}


def count_fills(result):
    # a step with a buy and a sell leaves inv unchanged but moves the cash
    d_inv = np.diff(result.inv, axis=0)
    d_cash = np.diff(result.cash, axis=0)
    return np.abs(d_inv).sum(axis=0) + 2 * ((d_inv == 0) & (d_cash != 0)).sum(axis=0)


with open(ROOT / "results" / "exp5.json") as f:
    measured = json.load(f)

original = avellaneda_stoikov(GAMMA, SIGMA, K, T)
no_jump = simulate(original, N_PATHS, SEED)
mean_fill_gap = T / count_fills(no_jump).mean()
print(f"Without jumps: {count_fills(no_jump).mean():.1f} fills per path, "
      f"mean gap {mean_fill_gap:.4f}, sigma * sqrt(gap) {SIGMA * np.sqrt(mean_fill_gap):.3f}")

recovered = {}
print(f"\n{'pair':<9}{'ratio':>7}{'jump':>7}{'lost':>7}"
      + "".join(f"{f'w={f}':>21}" for f in FRACTIONS))
for symbol, days in measured["pairs"].items():
    ratio = days[DAY]["ratio"]
    jump = simulator_jump(ratio, SIGMA, mean_fill_gap)
    pnl_orig = simulate(original, N_PATHS, SEED, jump=jump).PnL[-1]
    lost = no_jump.PnL[-1].mean() - pnl_orig.mean()

    rows = []
    for fraction in FRACTIONS:
        pnl_corr = simulate(with_jump_correction(original, jump, fraction),
                            N_PATHS, SEED, jump=jump).PnL[-1]
        lo, hi = mean_diff_ci(pnl_corr, pnl_orig)
        gain = pnl_corr.mean() - pnl_orig.mean()
        rows.append((gain / lost, lo / lost, hi / lost))
    recovered[symbol] = (jump, lost, rows)

    print(f"{symbol:<9}{ratio:>7.2f}{jump:>7.3f}{lost:>7.2f}"
          + "".join(f"{f'{r:.1%} [{lo:.1%}, {hi:.1%}]':>21}" for r, lo, hi in rows))

print("\nRecovered share of the lost mean PnL (corrected minus original) / lost")
for symbol, (jump, lost, rows) in recovered.items():
    best = int(np.argmax([r for r, _, _ in rows]))
    half = FRACTIONS.index(0.5)
    print(f"{symbol}: widening by half the jump recovers {rows[half][0]:.1%}, "
          f"the best widening ({FRACTIONS[best]} of the jump) recovers {rows[best][0]:.1%}")

fig, ax = plt.subplots(figsize=(8, 5))
for symbol, (jump, lost, rows) in recovered.items():
    r = np.array(rows) * 100
    ax.errorbar(FRACTIONS, r[:, 0], yerr=[r[:, 0] - r[:, 1], r[:, 2] - r[:, 0]],
                marker="o", capsize=3, color=COLORS[symbol],
                label=f"{symbol}: jump {jump:.2f}, {lost:.1f} of mean PnL lost")
ax.axhline(0, color="gray", linewidth=0.8)
ax.set_xlabel("Quotes widened by this fraction of the jump")
ax.set_ylabel("Share of the lost mean PnL recovered (%)")
ax.set_title(f"Simulator with jumps measured on {measured['days'][DAY]}, γ = {GAMMA}")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(FIGURES / "exp6_recalibrated.png", dpi=150)
