"""One simulated path: mid-price, both quotes and inventory."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from mm.simulator import simulate
from mm.strategies import avellaneda_stoikov

FIGURES = Path(__file__).resolve().parent.parent / "figures"

T = 1.0
SEED = 42

strategy = avellaneda_stoikov(gamma=0.1, sigma=2, k=1.5, T=T)

result = simulate(strategy, 1, SEED)

# 201 points for S and inv, 200 for the quotes
time = np.linspace(0, T, len(result.S))
quote_time = time[:-1]

fig, (ax_price, ax_inv) = plt.subplots(2, 1, sharex=True, figsize=(10, 7))

ax_price.plot(time, result.S[:, 0], label="mid-price", color="black")
ax_price.plot(quote_time, result.p_b[:, 0],
              label="bid", color="tab:blue", linewidth=1)
ax_price.plot(quote_time, result.p_a[:, 0],
              label="ask", color="tab:red", linewidth=1)

ax_price.set_ylabel("Price")
ax_price.legend()

ax_inv.step(time, result.inv[:, 0], where="post", color="black")
ax_inv.axhline(0, color="gray", linewidth=0.8)
ax_inv.set_ylabel("Inventory")
ax_inv.set_xlabel("Time")

fig.tight_layout()
fig.savefig(FIGURES / "single_path.png", dpi=150)
