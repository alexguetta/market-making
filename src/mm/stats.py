"""Statistics: bootstrap confidence intervals and paired comparisons."""

import numpy as np


def mean_diff_ci(pnl_a, pnl_b):
    D = pnl_a - pnl_b
    std = np.std(D, ddof=1)
    avg = np.mean(D)
    half_width = 1.96 * std / np.sqrt(len(D))
    return avg - half_width, avg + half_width


def std_diff_ci(pnl_a, pnl_b, rounds, seed):
    rng = np.random.default_rng(seed)
    diffs = np.zeros(rounds)
    for i in range(rounds):
        idx = rng.integers(0, len(pnl_a), len(pnl_a))
        diffs[i] = np.std(pnl_a[idx], ddof=1) - np.std(pnl_b[idx], ddof=1)
    return np.percentile(diffs, [2.5, 97.5])
