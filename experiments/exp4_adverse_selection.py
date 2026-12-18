"""Experiment 4: adverse selection. The price jumps against the market maker after every fill."""

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from mm.calibration import estimate_jump
from mm.simulator import simulate
from mm.stats import mean_diff_ci, std_diff_ci
from mm.strategies import avellaneda_stoikov, with_jump_correction

FIGURES = Path(__file__).resolve().parent.parent / "figures"

JUMPS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0]
GAMMA, SIGMA, K, T = 0.1, 2.0, 1.5, 1.0
N_PATHS, SEED = 10_000, 42
HISTORY_PATHS = 100  # data for estimating the jump, a new seed for each jump
FRACTIONS = [0, 0.25, 0.4, 0.5, 0.6, 0.75, 1.0]  # widening, as a fraction of the jump
BOOT_ROUNDS = 2000

original = avellaneda_stoikov(GAMMA, SIGMA, K, T)

no_jump = simulate(original, N_PATHS, SEED)
corrected_zero = simulate(with_jump_correction(original, 0.0), N_PATHS, SEED)
print("Correction with jump 0 identical to the original strategy:",
      np.array_equal(no_jump.PnL, corrected_zero.PnL))

orig_mean, orig_std, corr_mean, corr_std = [], [], [], []
rows = []
jump_hats = []

for i, jump in enumerate(JUMPS):
    history = simulate(original, HISTORY_PATHS, 100 + i, jump=jump)
    jump_hat, std_err = estimate_jump(history.S, history.inv)
    jump_hats.append(jump_hat)

    orig = simulate(original, N_PATHS, SEED, jump=jump)
    corr = simulate(with_jump_correction(original, jump_hat), N_PATHS, SEED, jump=jump)
    pnl_orig, pnl_corr = orig.PnL[-1], corr.PnL[-1]

    # loss should be jump/2 per fill + jump/2 * q_T^2
    fills = np.sum(np.diff(orig.inv, axis=0)**2, axis=0)
    predicted_loss = np.mean(jump / 2 * (fills + orig.inv[-1]**2))
    actual_loss = no_jump.PnL[-1].mean() - pnl_orig.mean()

    orig_mean.append(pnl_orig.mean())
    orig_std.append(pnl_orig.std(ddof=1))
    corr_mean.append(pnl_corr.mean())
    corr_std.append(pnl_corr.std(ddof=1))
    rows.append((jump, jump_hat, std_err, actual_loss, predicted_loss,
                 corr_mean[-1] - orig_mean[-1], mean_diff_ci(pnl_corr, pnl_orig),
                 corr_std[-1] - orig_std[-1],
                 std_diff_ci(pnl_corr, pnl_orig, BOOT_ROUNDS, SEED)))

print(f"\n{'jump':>5}{'orig mean':>11}{'orig std':>10}{'corr mean':>11}{'corr std':>10}")
for jump, om, os_, cm, cs in zip(JUMPS, orig_mean, orig_std, corr_mean, corr_std):
    print(f"{jump:>5}{om:>11.2f}{os_:>10.2f}{cm:>11.2f}{cs:>10.2f}")

print("\nEstimated jump, loss against no jump, and corrected minus original (95% CIs)")
print(f"{'jump':>5}{'estimate':>10}{'± 1.96 se':>11}{'loss':>8}{'J/2 formula':>13}"
      f"{'mean diff':>11}{'mean CI':>18}{'std diff':>10}{'std CI':>18}")
for (jump, jump_hat, se, loss, pred, md, (m_lo, m_hi), sd, (s_lo, s_hi)) in rows:
    print(f"{jump:>5}{jump_hat:>10.4f}{1.96 * se:>11.4f}{loss:>8.2f}{pred:>13.2f}"
          f"{md:>11.2f}{f'[{m_lo:.2f}, {m_hi:.2f}]':>18}"
          f"{sd:>10.2f}{f'[{s_lo:.2f}, {s_hi:.2f}]':>18}")

print("\nMean PnL when the quotes are widened by a fraction of the estimated jump")
print(f"{'jump':>5}" + "".join(f"{f:>8}" for f in FRACTIONS) + f"{'best':>7}")
for jump, jump_hat in zip(JUMPS, jump_hats):
    if jump not in (0.2, 0.5, 1.0):
        continue
    means = [simulate(with_jump_correction(original, jump_hat, f), N_PATHS, SEED,
                      jump=jump).PnL[-1].mean() for f in FRACTIONS]
    print(f"{jump:>5}" + "".join(f"{m:>8.2f}" for m in means)
          + f"{FRACTIONS[int(np.argmax(means))]:>7}")

fig, (ax_mean, ax_std) = plt.subplots(1, 2, figsize=(11, 4.5))
for ax, orig_values, corr_values, name in [
        (ax_mean, orig_mean, corr_mean, "Mean"),
        (ax_std, orig_std, corr_std, "Standard deviation of")]:
    ax.plot(JUMPS, orig_values, marker="o", color="#257de0",
            label="Avellaneda-Stoikov")
    ax.plot(JUMPS, corr_values, marker="s", color="#f47230",
            label="Corrected: quotes widened by estimated jump / 2")
    ax.set_xlabel("Price jump against the market maker after each fill")
    ax.set_ylabel(f"{name} final PnL")
    ax.spines[["top", "right"]].set_visible(False)
ax_mean.legend(frameon=False, loc="upper right")
fig.suptitle(f"Adverse selection, γ = {GAMMA}, {N_PATHS:,} paths per point")
fig.tight_layout()
fig.savefig(FIGURES / "exp4_adverse_selection.png", dpi=150)
