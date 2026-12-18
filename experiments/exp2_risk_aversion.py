"""Experiment 2: the trade-off between mean PnL and risk as gamma changes."""

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from mm.simulator import simulate
from mm.strategies import avellaneda_stoikov, symmetric
from mm.stats import mean_diff_ci, std_diff_ci

FIGURES = Path(__file__).resolve().parent.parent / "figures"

GAMMAS = [0.0001, 0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 1]
N_PATHS = 10_000
SEED = 42
T = 1.0
BOOT_ROUNDS = 2000

as_mean, as_std = [], []
sym_mean, sym_std = [], []
# AS minus symmetric
mean_diff, mean_ci = [], []
std_diff, std_ci = [], []

print(f"{'gamma':>6}{'spread':>8}{'AS mean':>10}{'AS std':>8}"
      f"{'Sym mean':>10}{'Sym std':>9}")

for gamma in GAMMAS:
    as_result = simulate(avellaneda_stoikov(
        gamma=gamma, sigma=2, k=1.5, T=T), N_PATHS, SEED)
    spread = np.mean(as_result.p_a - as_result.p_b)
    sym_result = simulate(
        symmetric(spread), N_PATHS, SEED)
    pnl_as = as_result.PnL[-1]
    pnl_sym = sym_result.PnL[-1]

    as_mean.append(pnl_as.mean())
    as_std.append(pnl_as.std())
    sym_mean.append(pnl_sym.mean())
    sym_std.append(pnl_sym.std())
    print(f"{gamma:>6}{spread:>8.2f}{as_mean[-1]:>10.2f}{as_std[-1]:>8.2f}"
          f"{sym_mean[-1]:>10.2f}{sym_std[-1]:>9.2f}")

    mean_diff.append(np.mean(pnl_as - pnl_sym))
    mean_ci.append(mean_diff_ci(pnl_as, pnl_sym))
    std_diff.append(np.std(pnl_as, ddof=1) - np.std(pnl_sym, ddof=1))
    std_ci.append(std_diff_ci(pnl_as, pnl_sym, BOOT_ROUNDS, SEED))

print("\nAvellaneda-Stoikov minus symmetric, 95% confidence intervals")
print(f"{'gamma':>6}{'mean diff':>11}{'mean CI':>18}{'std diff':>11}{'std CI':>18}")
for gamma, md, (m_lo, m_hi), sd, (s_lo, s_hi) in zip(
        GAMMAS, mean_diff, mean_ci, std_diff, std_ci):
    print(f"{gamma:>6}{md:>11.2f}{f'[{m_lo:.2f}, {m_hi:.2f}]':>18}"
          f"{sd:>11.2f}{f'[{s_lo:.2f}, {s_hi:.2f}]':>18}")

fig, ax = plt.subplots(figsize=(9, 6))
ax.plot(as_std, as_mean, marker="o", color="#257de0",
        label="Avellaneda-Stoikov")
ax.plot(sym_std, sym_mean, marker="s", color="#f47230",
        label="Symmetric, same average spread")

# labels; the symmetric points for gamma <= 0.1 overlap, so they share one
label = dict(textcoords="offset points", fontsize=9, color="#555555")
for gamma, x, y in zip(GAMMAS, as_std, as_mean):
    if gamma < 0.01:
        shift = -14 if gamma == 0.001 else 6
        ax.annotate(f"γ={gamma}", (x, y), xytext=(shift, 12), ha="center",
                    **label)
    else:
        ax.annotate(f"γ={gamma}", (x, y), xytext=(8, -10), **label)
for gamma, x, y in zip(GAMMAS, sym_std, sym_mean):
    if gamma > 0.1:
        ax.annotate(f"γ={gamma}", (x, y), xytext=(8, -10), **label)
ax.annotate("γ≤0.1", (sym_std[0], sym_mean[0]), xytext=(8, -3), **label)
ax.margins(x=0.09, y=0.08)

ax.set_title("Mean PnL against risk for different risk aversion")
ax.set_xlabel("Standard deviation of final PnL")
ax.set_ylabel("Mean final PnL")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower right")

fig.tight_layout()
fig.savefig(FIGURES / "exp2_risk_aversion.png", dpi=150)
