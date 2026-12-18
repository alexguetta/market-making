"""Calibration: estimating A, k and the adverse-selection jump from fill data."""

import numpy as np

from mm.simulator import fill_probability


def generate_fills(n_deltas, n_trials, seed, delta_min=0.0, delta_max=2.0,
                   A=140.0, k=1.5, dt=0.005):
    rng = np.random.default_rng(seed)
    deltas = np.linspace(delta_min, delta_max, n_deltas)
    probs = fill_probability(deltas, A, k, dt)

    # One row per distance, one column per trial
    U = rng.random((n_deltas, n_trials))
    fill_counts = (U < probs[:, None]).sum(axis=1)
    return deltas, fill_counts


def estimate_A_k(deltas, fill_counts, n_trials, dt=0.005):
    p_hat = fill_counts / n_trials

    # A distance with no fills, or fills on every trial, has no finite log
    usable = (p_hat > 0) & (p_hat < 1)
    if usable.sum() < 2:
        raise ValueError("need at least two distances with some fills, but not only fills")

    lambda_hat = -np.log(1 - p_hat[usable]) / dt
    slope, intercept = np.polyfit(deltas[usable], np.log(lambda_hat), 1)
    return np.exp(intercept), -slope


def estimate_jump(S, inv):
    # dS = -jump * d_inv + noise, least squares through the origin
    x = np.diff(inv, axis=0).ravel()
    dS = np.diff(S, axis=0).ravel()
    sxx = np.sum(x**2)
    if sxx == 0:
        raise ValueError("no fills in the data, so the jump cannot be estimated")

    jump_hat = -np.sum(x * dS) / sxx
    residuals = dS + jump_hat * x
    std_err = np.sqrt(np.sum(residuals**2) / (len(dS) - 1) / sxx)
    return jump_hat, std_err


def jump_ratio(markout_bps, sigma_bps_per_sqrt_s, mean_gap_s):
    # markout in units of the typical price move between two trades
    return markout_bps / (sigma_bps_per_sqrt_s * np.sqrt(mean_gap_s))


def simulator_jump(ratio, sigma, mean_fill_gap):
    return ratio * sigma * np.sqrt(mean_fill_gap)
