"""Experiment 3: can A and k be recovered from fill data, and how much data does it take?"""

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from mm.calibration import generate_fills, estimate_A_k
from mm.simulator import simulate
from mm.stats import mean_diff_ci, std_diff_ci
from mm.strategies import avellaneda_stoikov

FIGURES = Path(__file__).resolve().parent.parent / "figures"

TRUE_A, TRUE_K = 140.0, 1.5
N_DELTAS = 10
TRIALS = [100, 1_000, 10_000, 100_000]  # per distance
N_REPEATS = 200

A_hat = np.zeros((len(TRIALS), N_REPEATS))
k_hat = np.zeros((len(TRIALS), N_REPEATS))

for i, n_trials in enumerate(TRIALS):
    for seed in range(N_REPEATS):
        deltas, fills = generate_fills(
            N_DELTAS, n_trials, seed, A=TRUE_A, k=TRUE_K)
        A_hat[i, seed], k_hat[i, seed] = estimate_A_k(deltas, fills, n_trials)

print(f"{'trials':>8}{'A mean':>9}{'A std':>8}{'k mean':>9}{'k std':>8}")
for i, n_trials in enumerate(TRIALS):
    print(f"{n_trials:>8}{A_hat[i].mean():>9.1f}{A_hat[i].std():>8.2f}"
          f"{k_hat[i].mean():>9.3f}{k_hat[i].std():>8.3f}")

# cost of a calibration error. The quotes don't depend on A, only on k
GAMMA, SIGMA, T = 0.1, 2.0, 1.0
N_PATHS, SEED = 10_000, 42
BOOT_ROUNDS = 2000

k_true_pnl = simulate(avellaneda_stoikov(
    GAMMA, SIGMA, TRUE_K, T), N_PATHS, SEED).PnL[-1]
print(f"\nTrue k = {TRUE_K}: mean PnL {k_true_pnl.mean():.2f}, "
      f"std {k_true_pnl.std(ddof=1):.2f}")

# 5th and 95th percentile of k_hat with the least data
print("Estimated k minus true k, 95% confidence intervals")
print(f"{'k used':>8}{'mean':>8}{'mean diff':>11}{'mean CI':>18}"
      f"{'std':>7}{'std diff':>10}{'std CI':>18}")
for k_used in np.percentile(k_hat[0], [5, 95]):
    pnl = simulate(avellaneda_stoikov(
        GAMMA, SIGMA, k_used, T), N_PATHS, SEED).PnL[-1]
    m_lo, m_hi = mean_diff_ci(pnl, k_true_pnl)
    s_lo, s_hi = std_diff_ci(pnl, k_true_pnl, BOOT_ROUNDS, SEED)
    mean_diff = pnl.mean() - k_true_pnl.mean()
    std_diff = pnl.std(ddof=1) - k_true_pnl.std(ddof=1)
    print(f"{k_used:>8.3f}{pnl.mean():>8.2f}{mean_diff:>11.2f}"
          f"{f'[{m_lo:.2f}, {m_hi:.2f}]':>18}"
          f"{pnl.std(ddof=1):>7.2f}{std_diff:>10.2f}"
          f"{f'[{s_lo:.2f}, {s_hi:.2f}]':>18}")

fig, (ax_A, ax_k) = plt.subplots(1, 2, figsize=(11, 4.5))
for ax, est, true, name in [(ax_A, A_hat, TRUE_A, "A"), (ax_k, k_hat, TRUE_K, "k")]:
    ax.boxplot(est.T, tick_labels=[f"{n:,}" for n in TRIALS], showfliers=False,
               medianprops=dict(color="black"))
    ax.axhline(true, color="#f47230", linewidth=1.5,
               label=f"true {name} = {true:g}")
    ax.set_xlabel("Trials per distance")
    ax.set_ylabel(f"Estimated {name}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
fig.suptitle(
    f"Calibration from fill data: {N_REPEATS} repeats per data size, {N_DELTAS} distances")
fig.tight_layout()
fig.savefig(FIGURES / "exp3_calibration.png", dpi=150)
