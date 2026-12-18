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


def block_bootstrap_mean_ci(values, block_id, rounds, seed):
    # resample whole blocks, nearby trades are correlated
    _, idx = np.unique(block_id, return_inverse=True)
    sums = np.bincount(idx, weights=values)
    counts = np.bincount(idx)
    n_blocks = len(sums)

    rng = np.random.default_rng(seed)
    means = np.zeros(rounds)
    for i in range(rounds):
        pick = rng.integers(0, n_blocks, n_blocks)
        means[i] = sums[pick].sum() / counts[pick].sum()
    return np.percentile(means, [2.5, 97.5])
