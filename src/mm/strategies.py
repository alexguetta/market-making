"""Quoting strategies: symmetric benchmark and Avellaneda-Stoikov."""

import numpy as np


def symmetric(spread):
    delta = spread / 2

    def strategy(S, inv, t):
        return delta, delta

    return strategy


def avellaneda_stoikov(gamma, sigma, k, T):
    base_spread = (2 / gamma) * np.log(1 + gamma / k)

    def strategy(S, inv, t):
        r = S - inv * gamma * sigma**2 * (T - t)
        tot_spread = gamma * sigma**2 * (T - t) + base_spread
        p_b = r - tot_spread / 2
        p_a = r + tot_spread / 2
        return S - p_b, p_a - S

    return strategy


def with_jump_correction(strategy, jump, fraction=0.5):
    # each fill costs jump/2 on average, see Experiment 4 in the README
    shift = fraction * jump

    def corrected(S, inv, t):
        delta_b, delta_a = strategy(S, inv, t)
        return delta_b + shift, delta_a + shift

    return corrected
