from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from mm.simulator import simulate
from mm.strategies import avellaneda_stoikov
from mm.strategies import symmetric


def print_summary(name, result):
    spread = (result.p_a - result.p_b).mean()
    pnl = result.PnL[-1]
    inv = result.inv[-1]
    print(f"{name:<20}{spread:>8.2f}{pnl.mean():>10.2f}{pnl.std():>10.2f}"
          f"{inv.mean():>10.2f}{inv.std():>10.2f}")


T = 1.0
SEED = 42

strategy1 = avellaneda_stoikov(gamma=0.1, sigma=2, k=1.5, T=T)

sim_res_as = simulate(strategy=strategy1, n_paths=10000, seed=SEED)

strategy2 = symmetric(np.mean(sim_res_as.p_a - sim_res_as.p_b))

sim_res_sym = simulate(strategy=strategy2, n_paths=10000, seed=SEED)

print(f"{'Strategy':<20}{'Spread':>8}{'Mean PnL':>10}{'Std PnL':>10}"
      f"{'Mean inv':>10}{'Std inv':>10}")
print_summary("Avellaneda-Stoikov", sim_res_as)
print_summary("Symmetric", sim_res_sym)

# with the paper's fill rule (lambda * dt), to compare with its Table 1
lin_as = simulate(strategy1, 10000, SEED, linear_fill=True)
lin_sym = simulate(symmetric(np.mean(lin_as.p_a - lin_as.p_b)), 10000, SEED,
                   linear_fill=True)
print("\nWith the paper's fill probability lambda * dt")
print_summary("Avellaneda-Stoikov", lin_as)
print_summary("Symmetric", lin_sym)

pnl_as = sim_res_as.PnL[-1]
pnl_sym = sim_res_sym.PnL[-1]
width = 5
low = np.floor(min(pnl_as.min(), pnl_sym.min()) / width) * width
high = np.ceil(max(pnl_as.max(), pnl_sym.max()) / width) * width
bins = np.arange(low, high + width, width)

fig, ax = plt.subplots(figsize=(10, 5))
ax.hist(pnl_as, bins=bins, rwidth=0.9, color="#257de0",
        label=f"Avellaneda-Stoikov (mean {pnl_as.mean():.1f}, "
              f"std {pnl_as.std():.1f})")
ax.hist(pnl_sym, bins=bins, rwidth=0.9, facecolor="none",
        edgecolor="#f47230", linewidth=2,
        label=f"Symmetric (mean {pnl_sym.mean():.1f}, "
              f"std {pnl_sym.std():.1f})")

ax.set_title("Final PnL over 10,000 paths, same average spread")
ax.set_xlabel("Final PnL")
ax.set_ylabel("Number of paths")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="upper right")

FIGURES = Path(__file__).resolve().parent.parent / "figures"
fig.tight_layout()
fig.savefig(FIGURES / "exp1_replication.png", dpi=150)
