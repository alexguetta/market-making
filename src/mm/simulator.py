"""Simulator: mid-price paths, order arrivals (fills), cash and inventory."""

from dataclasses import dataclass
import numpy as np


@dataclass
class SimulationResult:
    S: np.ndarray
    inv: np.ndarray
    cash: np.ndarray
    PnL: np.ndarray
    p_b: np.ndarray
    p_a: np.ndarray


def fill_probability(delta, A, k, dt, linear=False):
    intensity = A * np.exp(-k * delta)
    if linear:  # the paper's approximation, only used to compare with it
        return intensity * dt
    return 1 - np.exp(-intensity * dt)


def simulate(strategy, n_paths, seed, S0=100.0, T=1.0, dt=0.005,
             sigma=2.0, A=140.0, k=1.5, q0=0, jump=0.0, linear_fill=False):
    rng = np.random.default_rng(seed)
    n_steps = int(round(T / dt))

    S = np.zeros((n_steps + 1, n_paths))
    S[0] = S0
    inv = np.zeros((n_steps + 1, n_paths))
    inv[0] = q0
    cash = np.zeros((n_steps + 1, n_paths))
    p_a = np.zeros((n_steps, n_paths))
    p_b = np.zeros((n_steps, n_paths))

    for i in range(n_steps):
        t = i * dt
        delta_b, delta_a = strategy(S[i], inv[i], t)
        p_b[i] = S[i] - delta_b
        p_a[i] = S[i] + delta_a
        prob_b = fill_probability(delta_b, A, k, dt, linear_fill)
        prob_a = fill_probability(delta_a, A, k, dt, linear_fill)
        U_b = rng.random(n_paths)
        U_a = rng.random(n_paths)
        cash[i+1] = cash[i] - \
            np.where(U_b < prob_b, p_b[i], 0) + \
            np.where(U_a < prob_a, p_a[i], 0)
        inv[i+1] = inv[i] + (U_b < prob_b) - (U_a < prob_a)
        Z = rng.standard_normal(n_paths)
        # adverse selection: the price moves against each fill
        S[i+1] = S[i] + sigma * np.sqrt(dt) * Z - jump * (inv[i+1] - inv[i])

    PnL = cash + inv * S
    return SimulationResult(S, inv, cash, PnL, p_b, p_a)
